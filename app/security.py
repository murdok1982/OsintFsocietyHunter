"""Política de seguridad de red, validación de archivos y utilidades de sanitización.

Toda salida HTTP hacia URLs no confiables debe pasar por :func:`assert_public_url`
y, preferiblemente, por :func:`safe_get` para revalidar cada redirección.
"""

from __future__ import annotations

import asyncio
import io
import ipaddress
import re
import socket
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse

import httpx

MAX_URL_LENGTH = 2048
MAX_REDIRECTS = 4
DEFAULT_PORTS = {80, 443, 8080, 8443}

# Hostnames que nunca deben resolverse desde la aplicación.
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata",
    "metadata.google.internal",
    "metadata.google.com",
    "instance-data",
    "instance-data.ec2.internal",
    "metadata.azure.com",
    "169.254.169.254.nip.io",
}

BLOCKED_SUFFIXES = (".local", ".localhost", ".internal", ".intranet", ".lan", ".home.arpa")

METADATA_IPS = {
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("100.100.100.200"),
    ipaddress.ip_address("fd00:ec2::254"),
}

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")

IMAGE_MAGIC = {
    "png": b"\x89PNG\r\n\x1a\n",
    "jpeg": b"\xff\xd8\xff",
    "gif": b"GIF8",
    "bmp": b"BM",
    "tiff_le": b"II*\x00",
    "tiff_be": b"MM\x00*",
    "webp": b"RIFF",
}

EXECUTABLE_MAGIC = (b"MZ", b"\x7fELF", b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xce")


class UnsafeURLError(ValueError):
    """La URL solicitada no cumple la política de salida de red."""


class UploadRejected(ValueError):
    """El archivo subido no supera la validación de seguridad."""


@dataclass(frozen=True)
class ValidatedURL:
    url: str
    host: str
    port: int
    addresses: tuple[str, ...]


def _is_public_ip(raw: str) -> bool:
    try:
        ip = ipaddress.ip_address(raw)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ip in METADATA_IPS:
        return False
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return False
    # Rangos especiales que ipaddress no siempre marca como privados.
    for net in (
        ipaddress.ip_network("0.0.0.0/8"),
        ipaddress.ip_network("100.64.0.0/10"),
        ipaddress.ip_network("192.0.0.0/24"),
        ipaddress.ip_network("198.18.0.0/15"),
        ipaddress.ip_network("240.0.0.0/4"),
        ipaddress.ip_network("64:ff9b::/96"),
        ipaddress.ip_network("100::/64"),
    ):
        if ip.version == net.version and ip in net:
            return False
    return True


def _resolve_host(host: str, port: int) -> tuple[str, ...]:
    """Resuelve un host a todas sus direcciones. Aislado para poder testear."""
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    out: list[str] = []
    for info in infos:
        addr = info[4][0]
        if addr not in out:
            out.append(addr)
    return tuple(out)


async def resolve_host(host: str, port: int) -> tuple[str, ...]:
    return await asyncio.wait_for(asyncio.to_thread(_resolve_host, host, port), timeout=8.0)


async def assert_public_url(url: str, *, allowed_ports: Iterable[int] | None = None) -> ValidatedURL:
    """Valida una URL contra SSRF: esquema, credenciales, host, puerto y todas sus IPs."""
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
    if not host or host in BLOCKED_HOSTNAMES or any(host.endswith(s) for s in BLOCKED_SUFFIXES):
        raise UnsafeURLError("Host interno o reservado bloqueado")

    try:
        port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    except ValueError as exc:
        raise UnsafeURLError("Puerto no válido") from exc
    ports = set(allowed_ports or DEFAULT_PORTS)
    if port not in ports:
        raise UnsafeURLError(f"Puerto {port} no permitido por la política de salida")

    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None

    if literal is not None:
        addresses = (str(literal),)
    else:
        try:
            addresses = await resolve_host(host, port)
        except (socket.gaierror, OSError, asyncio.TimeoutError) as exc:
            raise UnsafeURLError(f"No se pudo resolver el host: {exc}") from exc

    if not addresses:
        raise UnsafeURLError("El host no resolvió a ninguna dirección")
    for addr in addresses:
        if not _is_public_ip(addr):
            raise UnsafeURLError(f"La URL resuelve a una dirección no pública ({addr})")

    return ValidatedURL(url=url, host=host, port=port, addresses=addresses)


async def safe_get(
    client: httpx.AsyncClient,
    url: str,
    *,
    max_redirects: int = MAX_REDIRECTS,
    **kwargs,
) -> httpx.Response:
    """GET con revalidación SSRF en cada salto de redirección."""
    current = url
    history: list[str] = []
    kwargs.pop("follow_redirects", None)
    for _ in range(max_redirects + 1):
        await assert_public_url(current)
        history.append(current)
        response = await client.get(current, follow_redirects=False, **kwargs)
        if response.status_code in (301, 302, 303, 307, 308):
            location = response.headers.get("location")
            if not location:
                response.extensions["osint_history"] = history
                return response
            current = urljoin(str(response.url), location)
            continue
        response.extensions["osint_history"] = history
        return response
    raise UnsafeURLError("Demasiadas redirecciones")


def sanitize_filename(name: str, fallback: str = "archivo") -> str:
    base = Path(str(name or "")).name
    base = _SAFE_FILENAME_RE.sub("_", base).strip("._")[:120]
    return base or fallback


def detect_kind(data: bytes) -> str:
    if not data:
        return "empty"
    for kind, magic in IMAGE_MAGIC.items():
        if data.startswith(magic):
            if kind == "webp" and data[8:12] != b"WEBP":
                continue
            return kind
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        return "zip"
    if data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "ole"
    if data.startswith(EXECUTABLE_MAGIC):
        return "executable"
    return "unknown"


def validate_upload(
    data: bytes,
    filename: str,
    *,
    kind: str = "image",
    max_bytes: int = 40 * 1024 * 1024,
    max_zip_entries: int = 2000,
    max_zip_uncompressed: int = 250 * 1024 * 1024,
    max_zip_ratio: int = 120,
) -> str:
    """Valida tamaño, tipo real y protección básica contra ZIP bombs.

    Devuelve el tipo detectado. No descomprime ni ejecuta contenido.
    """
    if not data:
        raise UploadRejected("Archivo vacío")
    if len(data) > max_bytes:
        raise UploadRejected(f"Archivo demasiado grande (máx. {max_bytes // (1024 * 1024)} MB)")
    detected = detect_kind(data)
    if detected == "executable":
        raise UploadRejected("No se permiten ejecutables")

    allowed = {
        "image": {"png", "jpeg", "gif", "bmp", "tiff_le", "tiff_be", "webp"},
        "pdf": {"pdf"},
        "document": {"pdf", "zip", "ole", "unknown"},
        "any": {"png", "jpeg", "gif", "bmp", "tiff_le", "tiff_be", "webp", "pdf", "zip", "ole", "unknown"},
    }[kind]
    if detected not in allowed:
        suffix = sanitize_filename(filename).rsplit(".", 1)[-1].lower()
        raise UploadRejected(f"El contenido real ({detected}) no coincide con lo esperado ({suffix or kind})")

    if detected == "zip":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                infos = archive.infolist()
                if len(infos) > max_zip_entries:
                    raise UploadRejected("El archivo comprimido tiene demasiadas entradas")
                total = sum(max(0, i.file_size) for i in infos)
                compressed = sum(max(0, i.compress_size) for i in infos) or 1
                if total > max_zip_uncompressed:
                    raise UploadRejected("El archivo comprimido expandiría demasiado")
                if total / compressed > max_zip_ratio:
                    raise UploadRejected("Posible ZIP bomb: ratio de compresión excesivo")
        except zipfile.BadZipFile as exc:
            raise UploadRejected("Archivo comprimido corrupto") from exc
    return detected


def sanitize_text(value: str, limit: int = 500) -> str:
    text = _CONTROL_RE.sub(" ", str(value or ""))
    return " ".join(text.split())[:limit]


class RateLimiter:
    """Token bucket en memoria, suficiente para un proceso local."""

    def __init__(self, rate_per_minute: int = 240, burst: int | None = None):
        self.rate = max(1, rate_per_minute)
        self.burst = burst or self.rate
        self._buckets: dict[str, tuple[float, float]] = {}

    def allow(self, key: str = "local") -> bool:
        now = time.monotonic()
        tokens, updated = self._buckets.get(key, (float(self.burst), now))
        tokens = min(float(self.burst), tokens + (now - updated) * (self.rate / 60.0))
        if tokens < 1.0:
            self._buckets[key] = (tokens, now)
            return False
        self._buckets[key] = (tokens - 1.0, now)
        if len(self._buckets) > 2048:
            self._buckets = {k: v for k, v in self._buckets.items() if now - v[1] < 300}
        return True

    def retry_after(self) -> int:
        return max(1, int(60 / self.rate))
