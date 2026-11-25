import asyncio
import io
import zipfile

import httpx
import pytest

from app import security
from app.security import UnsafeURLError, UploadRejected, assert_public_url, safe_get, validate_upload


def _public_resolver(host, port):
    if host in ("internal.example", "localtest.example"):
        return ("127.0.0.1",)
    return ("93.184.216.34",)


def test_ssrf_blocks_private_targets(monkeypatch):
    monkeypatch.setattr(security, "_resolve_host", _public_resolver)
    blocked = [
        "file:///etc/passwd",
        "ftp://example.com/file",
        "http://localhost/",
        "http://127.0.0.1:80/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/",
        "http://[fd00::1]/",
        "http://user:pass@example.com/",
        "http://example.com:22/",
        "http://metadata.google.internal/",
        "http://localtest.example/",
        "javascript:alert(1)",
    ]
    for url in blocked:
        with pytest.raises((UnsafeURLError, ValueError), match="."):
            asyncio.run(assert_public_url(url))


def test_ssrf_allows_public_url(monkeypatch):
    monkeypatch.setattr(security, "_resolve_host", _public_resolver)
    result = asyncio.run(assert_public_url("https://example.com/path"))
    assert result.host == "example.com"
    assert result.addresses == ("93.184.216.34",)


def test_redirect_revalidation(monkeypatch):
    monkeypatch.setattr(security, "_resolve_host", _public_resolver)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "public.example":
            return httpx.Response(302, headers={"location": "http://internal.example/secret"})
        return httpx.Response(200, text="secreto interno")

    transport = httpx.MockTransport(handler)

    async def run():
        async with httpx.AsyncClient(transport=transport, follow_redirects=True) as client:
            return await safe_get(client, "http://public.example/start")

    with pytest.raises(UnsafeURLError):
        asyncio.run(run())


def test_upload_validation():
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 128
    assert validate_upload(png, "foto.png", kind="image") == "png"

    with pytest.raises(UploadRejected):
        validate_upload(b"MZ" + b"0" * 128, "malware.exe", kind="image")
    with pytest.raises(UploadRejected):
        validate_upload(png, "foto.png", kind="image", max_bytes=10)
    with pytest.raises(UploadRejected):
        validate_upload(b"plain text", "foto.png", kind="image")

    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("bomb.txt", b"\0" * 5_000_000)
    with pytest.raises(UploadRejected, match="ZIP bomb|ratio"):
        validate_upload(bomb.getvalue(), "bomb.zip", kind="document")


def test_security_headers_and_csrf(client, case):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Request-ID"]

    csrf = client.post(f"/api/cases/{case['id']}/entities", json={"value": "x", "type": "username"})
    assert csrf.status_code == 403
    assert csrf.json()["request_id"]


def test_sanitize_helpers():
    assert security.sanitize_filename("../../etc/passwd") == "passwd"
    assert security.sanitize_filename("a b/c?.txt") == "c_.txt"
    assert security.sanitize_text("a\x00b\nc", 10) == "a b c"
    assert security.detect_kind(b"%PDF-1.7") == "pdf"
    assert security.detect_kind(b"MZ\x90\x00") == "executable"
