"""Tests del Network Security Gateway (SSRF, rebinding, redirects, límites)."""

from __future__ import annotations

import asyncio

import pytest

from app.netgate import GatewayPolicy, NetGateway
from app.security import UnsafeURLError


async def _resolver_public(host, port):
    return ("93.184.216.34",)


async def _resolver_private(host, port):
    return ("10.0.0.7",)


@pytest.mark.parametrize("url", [
    "http://localhost/",
    "http://127.0.0.1/",
    "http://10.1.2.3/",
    "http://169.254.169.254/latest/meta-data/",
    "file:///etc/passwd",
    "http://[::1]/",
    "http://[fc00::1]/",
    "http://user:pass@example.com/",
    "http://example.com:22/",
])
async def test_validate_blocks_dangerous_targets(url):
    gateway = NetGateway(resolver=_resolver_public)
    with pytest.raises(UnsafeURLError):
        await gateway.validate(url)


async def test_validate_blocks_dns_rebinding():
    gateway = NetGateway(resolver=_resolver_private)
    with pytest.raises(UnsafeURLError):
        await gateway.validate("https://evil.example/")


async def test_validate_accepts_public_ip():
    gateway = NetGateway(resolver=_resolver_public)
    _, host, port, addresses = await gateway.validate("https://public.example/path?q=1")
    assert host == "public.example"
    assert port == 443
    assert addresses == ("93.184.216.34",)


def _reader_for(payload: bytes) -> asyncio.StreamReader:
    reader = asyncio.StreamReader()
    reader.feed_data(payload)
    reader.feed_eof()
    return reader


class _Writer:
    def __init__(self):
        self.data = b""
        self.closed = False

    def write(self, data):
        self.data += data

    async def drain(self):
        return None

    def close(self):
        self.closed = True

    async def wait_closed(self):
        return None


async def test_fetch_uses_approved_ip_and_caps_body():
    calls = []

    async def connector(address, port, **kwargs):
        calls.append((address, port, kwargs))
        body = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nContent-Type: text/plain\r\n\r\nhi"
        return _reader_for(body), _Writer()

    gateway = NetGateway(GatewayPolicy(max_bytes=1024), connector=connector, resolver=_resolver_public)
    response = await gateway.fetch("GET", "https://public.example/")
    assert response.status == 200
    assert response.text == "hi"
    assert calls[0][0] == "93.184.216.34"
    assert calls[0][2]["server_hostname"] == "public.example"


async def test_fetch_rejects_oversized_response():
    async def connector(address, port, **kwargs):
        body = b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\n0123456789"
        return _reader_for(body), _Writer()

    gateway = NetGateway(GatewayPolicy(max_bytes=5), connector=connector, resolver=_resolver_public)
    with pytest.raises(UnsafeURLError):
        await gateway.fetch("GET", "https://public.example/")


async def test_redirect_to_private_is_blocked_before_connect():
    calls = []

    async def connector(address, port, **kwargs):
        calls.append(address)
        body = b"HTTP/1.1 302 Found\r\nLocation: http://127.0.0.1/\r\nContent-Length: 0\r\n\r\n"
        return _reader_for(body), _Writer()

    gateway = NetGateway(connector=connector, resolver=_resolver_public)
    with pytest.raises(UnsafeURLError):
        await gateway.fetch("GET", "https://public.example/")
    assert calls == ["93.184.216.34"]


async def test_rate_limit_per_host():
    async def connector(address, port, **kwargs):
        body = b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n"
        return _reader_for(body), _Writer()

    policy = GatewayPolicy(max_requests_per_minute=1, max_burst=1)
    gateway = NetGateway(policy, connector=connector, resolver=_resolver_public)
    await gateway.fetch("GET", "https://public.example/")
    with pytest.raises(UnsafeURLError):
        await gateway.fetch("GET", "https://public.example/")


async def test_httpx_transport_is_governed():
    from app.netgate import build_client

    async def connector(address, port, **kwargs):
        body = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nContent-Type: text/plain\r\n\r\nok"
        return _reader_for(body), _Writer()

    gw = NetGateway(connector=connector, resolver=_resolver_public)
    import app.netgate as netgate

    old = netgate.gateway
    netgate.gateway = gw
    try:
        async with build_client() as client:
            response = await client.get("https://public.example/")
            assert response.text == "ok"
            with pytest.raises(Exception):
                await client.get("http://127.0.0.1/")
    finally:
        netgate.gateway = old
