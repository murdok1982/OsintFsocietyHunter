"""Network Security Gateway — única puerta de salida HTTP de la plataforma.

Diseño
------
1. Toda petición valida esquema, host, puerto y **todas** las direcciones DNS.
2. La conexión TCP se abre contra la IP aprobada (no se vuelve a resolver), evitando
   DNS rebinding entre la validación y el connect.
3. TLS usa SNI/Host del nombre original, por lo que la verificación de certificado
   sigue siendo válida aunque la IP esté fijada.
4. Los redirects se siguen manualmente y se revalidan en cada salto.
5. Se imponen límites de bytes, tiempo, tamaño de cabeceras y rate limit por host.

El transporte `PinnedAsyncTransport` permite que cualquier `httpx.AsyncClient`
construido por el motor pase por esta política sin cambiar los módulos existentes.
"""

from __future__ import annotations

import asyncio
import gzip
import ipaddress
import json
import ssl
import time
import zlib
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Iterable, Mapping
from urllib.parse import urljoin, urlparse

import httpx

from .security import (
    MAX_REDIRECTS,
    MAX_URL_LENGTH,
    UnsafeURLError,
    _CONTROL_RE,
    _is_public_ip,
    resolve_host,
)

DEFAULT_MAX_BYTES = 4 * 1024 * 1024
MAX_HEADER_BYTES = 64 * 1024
USER_AGENT = (
    "OsintFsocietyHunter/3.0 (+local investigation workspace; "
    "contact: local-analyst) Python-httpx"
)

# Perfiles de puertos: una API no necesita 8080; un sitio público tampoco.
PROFILES: dict[str, set[int]] = {
    "public": {80, 443},
    "api": {443, 80},
    "custom": {80, 443, 8080, 8443},
}


@dataclass(frozen=True)
class GatewayPolicy:
    allowed_ports: frozenset[int] = frozenset({80, 443})
    max_redirects: int = MAX_REDIRECTS
    max_bytes: int = DEFAULT_MAX_BYTES
    timeout: float = 20.0
    max_requests_per_minute: int = 240
    max_burst: int = 80
    user_agent: str = USER_AGENT

    @classmethod
    def profile(cls, name: str = "public", **overrides) -> "GatewayPolicy":
        ports = PROFILES.get(name, PROFILES["public"])
        return cls(allowed_ports=frozenset(ports), **overrides)


@dataclass
class GatewayResponse:
    status: int
    headers: dict[str, str]
    body: bytes
    url: str
    history: list[str] = field(default_factory=list)
    elapsed: float = 0.0

    @property
    def text(self) -> str:
        charset = "utf-8"
        ctype = self.headers.get("content-type", "")
        for part in ctype.split(";"):
            part = part.strip()
            if part.lower().startswith("charset="):
                charset = part.split("=", 1)[1].strip().strip('"') or "utf-8"
                break
        try:
            return self.body.decode(charset, errors="replace")
        except LookupError:
            return self.body.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.text)

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


class _Bucket:
    __slots__ = ("tokens", "updated", "rate", "burst")

    def __init__(self, rate: float, burst: int):
        self.tokens = float(burst)
        self.updated = time.monotonic()
        self.rate = max(1.0, rate)
        self.burst = max(1, burst)

    def allow(self) -> bool:
        now = time.monotonic()
        self.tokens = min(float(self.burst), self.tokens + (now - self.updated) * (self.rate / 60.0))
        self.updated = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


def _split_headers(raw: bytes) -> tuple[int, dict[str, str], int]:
    head, _, rest = raw.partition(b"\r\n\r\n")
    if not head:
        raise UnsafeURLError("Respuesta HTTP inválida")
    lines = head.split(b"\r\n")
    status_parts = lines[0].split(b" ", 2)
    if len(status_parts) < 2 or not status_parts[0].startswith(b"HTTP/"):
        raise UnsafeURLError("Línea de estado HTTP inválida")
    try:
        status = int(status_parts[1])
    except ValueError as exc:
        raise UnsafeURLError("Código de estado HTTP inválido") from exc
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if b":" not in line:
            continue
        name, _, value = line.partition(b":")
        key = name.decode("latin-1").strip().lower()
        val = value.decode("latin-1").strip()
        if key in headers:
            headers[key] = f"{headers[key]}, {val}"
        else:
            headers[key] = val
    return status, headers, len(head) + 4


def _decompress(body: bytes, encoding: str) -> bytes:
    enc = (encoding or "").lower().strip()
    if not enc or enc == "identity":
        return body
    try:
        if enc == "gzip":
            return gzip.decompress(body)
        if enc == "deflate":
            return zlib.decompress(body)
    except (OSError, zlib.error) as exc:
        raise UnsafeURLError("Contenido comprimido inválido") from exc
    # Codificaciones no soportadas: se devuelven tal cual para no romper la fuente.
    return body


def _chunked(body: bytes, max_bytes: int) -> bytes:
    out = bytearray()
    pos = 0
    while True:
        end = body.find(b"\r\n", pos)
        if end < 0:
            break
        try:
            size = int(body[pos:end].split(b";", 1)[0], 16)
        except ValueError as exc:
            raise UnsafeURLError("Chunk HTTP inválido") from exc
        pos = end + 2
        if size == 0:
            break
        if len(out) + size > max_bytes:
            raise UnsafeURLError("Respuesta supera el límite permitido")
        out += body[pos:pos + size]
        pos += size + 2
    return bytes(out)


class NetGateway:
    """Gateway reutilizable, con conexión fijada a IPs aprobadas."""

    def __init__(
        self,
        policy: GatewayPolicy | None = None,
        connector: Callable[..., Awaitable[tuple[asyncio.StreamReader, asyncio.StreamWriter]]] | None = None,
        resolver: Callable[[str, int], Awaitable[tuple[str, ...]]] | None = None,
    ):
        self.policy = policy or GatewayPolicy.profile("public")
        self._connector = connector or asyncio.open_connection
        self._resolver = resolver or resolve_host
        self._buckets: dict[str, _Bucket] = {}
        self.requests: list[dict] = []  # auditoría en memoria (sin cuerpos)

    # ---------- validación ----------
    async def validate(self, url: str, allowed_ports: Iterable[int] | None = None) -> tuple[str, str, int, tuple[str, ...]]:
        if not isinstance(url, str):
            raise UnsafeURLError("La URL debe ser texto")
        url = url.strip()
        if not url or len(url) > MAX_URL_LENGTH:
            raise UnsafeURLError("URL vacía o demasiado larga")
        if any(c.isspace() for c in url) or _CONTROL_RE.search(url):
            raise UnsafeURLError("La URL contiene espacios o caracteres de control")
        parsed = urlparse(url)
        if parsed.scheme.lower() not in ("http", "https"):
            raise UnsafeURLError("Solo se permiten URLs http o https")
        if not parsed.hostname:
            raise UnsafeURLError("URL sin host")
        if parsed.username or parsed.password:
            raise UnsafeURLError("No se permiten credenciales embebidas en la URL")
        host = parsed.hostname.lower().rstrip(".")
        if host in {"localhost", "metadata", "instance-data"} or host.endswith(
            (".local", ".localhost", ".internal", ".intranet", ".lan", ".home.arpa")
        ):
            raise UnsafeURLError("Host interno o reservado bloqueado")
        try:
            port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
        except ValueError as exc:
            raise UnsafeURLError("Puerto no válido") from exc
        ports = set(allowed_ports or self.policy.allowed_ports)
        if port not in ports:
            raise UnsafeURLError(f"Puerto {port} no permitido por la política de salida")
        try:
            literal = ipaddress.ip_address(host)
            addresses: tuple[str, ...] = (str(literal),)
        except ValueError:
            try:
                addresses = await self._resolver(host, port)
            except (OSError, asyncio.TimeoutError) as exc:
                raise UnsafeURLError(f"No se pudo resolver el host: {exc}") from exc
        if not addresses:
            raise UnsafeURLError("El host no resolvió a ninguna dirección")
        for addr in addresses:
            if not _is_public_ip(addr):
                raise UnsafeURLError(f"La URL resuelve a una dirección no pública ({addr})")
        return url, host, port, addresses

    def _bucket(self, host: str) -> _Bucket:
        bucket = self._buckets.get(host)
        if bucket is None:
            bucket = _Bucket(self.policy.max_requests_per_minute, self.policy.max_burst)
            self._buckets[host] = bucket
        return bucket

    # ---------- transporte ----------
    async def _open(self, address: str, host: str, port: int, use_tls: bool, timeout: float):
        kwargs: dict[str, Any] = {"limit": self.policy.max_bytes * 2}
        if use_tls:
            ctx = ssl.create_default_context()
            kwargs["ssl"] = ctx
            kwargs["server_hostname"] = host
        return await asyncio.wait_for(
            self._connector(address, port, **kwargs), timeout=timeout
        )

    async def fetch(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        body: bytes | None = None,
        timeout: float | None = None,
        allow_redirects: bool = True,
        max_bytes: int | None = None,
        max_redirects: int | None = None,
    ) -> GatewayResponse:
        timeout = float(timeout or self.policy.timeout)
        limit = int(max_bytes or self.policy.max_bytes)
        redirects = int(max_redirects if max_redirects is not None else self.policy.max_redirects)
        current = url
        history: list[str] = []
        started = time.monotonic()
        method = method.upper()
        base_headers = {
            "User-Agent": self.policy.user_agent,
            "Accept": "*/*",
            "Accept-Encoding": "identity",
            "Connection": "close",
        }
        if headers:
            for key, value in headers.items():
                if str(key).lower() in {"host", "connection", "content-length", "transfer-encoding"}:
                    continue
                base_headers[str(key)] = str(value)

        for hop in range(redirects + 1):
            validated_url, host, port, addresses = await self.validate(current)
            if not self._bucket(host).allow():
                raise UnsafeURLError(f"Rate limit local excedido para {host}")
            address = addresses[0]
            use_tls = validated_url.lower().startswith("https://")
            parsed = urlparse(validated_url)
            path = parsed.path or "/"
            if parsed.query:
                path += "?" + parsed.query
            request_headers = dict(base_headers)
            request_headers["Host"] = host if port in (80, 443) else f"{host}:{port}"
            payload = body or b""
            if method in {"POST", "PUT", "PATCH"}:
                request_headers.setdefault("Content-Length", str(len(payload)))
            head = f"{method} {path} HTTP/1.1\r\n" + "".join(
                f"{k}: {v}\r\n" for k, v in request_headers.items()
            ) + "\r\n"
            reader = writer = None
            try:
                deadline = time.monotonic() + timeout
                reader, writer = await self._open(address, host, port, use_tls, timeout)
                writer.write(head.encode("latin-1") + payload)
                await asyncio.wait_for(writer.drain(), timeout=max(0.1, deadline - time.monotonic()))

                raw_head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=max(0.1, deadline - time.monotonic()))
                if len(raw_head) > MAX_HEADER_BYTES:
                    raise UnsafeURLError("Cabeceras HTTP demasiado grandes")
                status, resp_headers, header_len = _split_headers(raw_head)
                chunks = bytearray()
                while True:
                    if len(chunks) > limit:
                        raise UnsafeURLError("Respuesta supera el límite permitido")
                    remaining = max(0.1, deadline - time.monotonic())
                    block = await asyncio.wait_for(reader.read(65536), timeout=remaining)
                    if not block:
                        break
                    chunks += block
                    if len(chunks) > limit + 1024:
                        raise UnsafeURLError("Respuesta supera el límite permitido")
                    if "content-length" in resp_headers:
                        try:
                            expected = int(resp_headers["content-length"])
                        except ValueError:
                            expected = -1
                        if expected >= 0 and len(chunks) >= expected:
                            break
                raw_body = bytes(chunks)
                if "content-length" in resp_headers:
                    try:
                        raw_body = raw_body[: int(resp_headers["content-length"])]
                    except ValueError:
                        pass
                elif resp_headers.get("transfer-encoding", "").lower() == "chunked":
                    raw_body = _chunked(raw_body, limit)
                raw_body = _decompress(raw_body, resp_headers.get("content-encoding", ""))
                if len(raw_body) > limit:
                    raise UnsafeURLError("Respuesta supera el límite permitido")
            except asyncio.TimeoutError as exc:
                raise UnsafeURLError(f"Timeout de red para {host}") from exc
            except (ConnectionError, ssl.SSLError) as exc:
                raise UnsafeURLError(f"Fallo de conexión con {host}: {exc}") from exc
            finally:
                if writer is not None:
                    try:
                        writer.close()
                        await writer.wait_closed()
                    except (ConnectionError, ssl.SSLError, asyncio.TimeoutError):
                        pass

            history.append(validated_url)
            if allow_redirects and status in (301, 302, 303, 307, 308):
                location = resp_headers.get("location")
                if location:
                    if hop >= redirects:
                        raise UnsafeURLError("Demasiadas redirecciones")
                    current = urljoin(validated_url, location)
                    if status == 303 or (status in (301, 302) and method == "POST"):
                        method = "GET"
                        body = None
                    continue
            self.requests.append({
                "at": time.time(),
                "host": host,
                "port": port,
                "method": method,
                "status": status,
                "bytes": len(raw_body),
                "redirects": len(history) - 1,
            })
            self.requests = self.requests[-200:]
            return GatewayResponse(
                status=status,
                headers=resp_headers,
                body=raw_body,
                url=validated_url,
                history=history,
                elapsed=time.monotonic() - started,
            )
        raise UnsafeURLError("Demasiadas redirecciones")

    async def get_json(self, url: str, **kwargs) -> tuple[int, Any]:
        response = await self.fetch("GET", url, **kwargs)
        try:
            return response.status, response.json()
        except (ValueError, UnicodeDecodeError):
            return response.status, None

    async def post_json(self, url: str, payload: Any, **kwargs) -> tuple[int, Any]:
        headers = dict(kwargs.pop("headers", {}) or {})
        headers.setdefault("Content-Type", "application/json")
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        response = await self.fetch("POST", url, headers=headers, body=body, **kwargs)
        try:
            return response.status, response.json()
        except (ValueError, UnicodeDecodeError):
            return response.status, None


gateway = NetGateway()


class PinnedAsyncTransport(httpx.AsyncBaseTransport):
    """Transporte httpx que delega cada petición en el gateway.

    Con `follow_redirects=False` a nivel de cliente, httpx no sigue saltos.
    Si un módulo pide seguir redirects, httpx vuelve a llamar a este transporte
    con la nueva URL, que se revalida de nuevo.
    """

    def __init__(self, gw: NetGateway | None = None):
        self.gateway = gw or gateway

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        body = await request.aread()
        headers = {k: v for k, v in request.headers.items() if k.lower() != "host"}
        try:
            response = await self.gateway.fetch(
                request.method,
                str(request.url),
                headers=headers,
                body=body or None,
                timeout=request.extensions.get("timeout", {}).get("read")
                if isinstance(request.extensions.get("timeout"), dict) else None,
            )
        except UnsafeURLError as exc:
            raise httpx.ConnectError(str(exc), request=request) from exc
        return httpx.Response(
            status_code=response.status,
            headers=response.headers,
            content=response.body,
            extensions={"osint_history": response.history, "osint_elapsed": response.elapsed},
            request=request,
        )

    async def aclose(self) -> None:
        return None


def build_client(policy: GatewayPolicy | None = None) -> httpx.AsyncClient:
    """Cliente httpx gobernado, sin redirects automáticos."""
    gw = NetGateway(policy) if policy else gateway
    return httpx.AsyncClient(
        transport=PinnedAsyncTransport(gw),
        timeout=httpx.Timeout(25.0, connect=10.0),
        follow_redirects=False,
        headers={"User-Agent": gw.policy.user_agent, "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"},
        limits=httpx.Limits(max_connections=64, max_keepalive_connections=32),
    )
