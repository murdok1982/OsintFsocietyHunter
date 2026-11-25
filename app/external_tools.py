"""Integraciones opcionales con herramientas externas, sin shell y con límites.

Las herramientas se detectan en runtime. Si no están instaladas, los adaptadores
continúan con sus alternativas Python. Nunca se pasa input de usuario como comando.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

MAX_OUTPUT = 2_000_000
DEFAULT_TIMEOUT = 20.0


def tool_path(name: str) -> str | None:
    if name not in {"exiftool", "tesseract", "subfinder", "amass", "tika"}:
        return None
    return shutil.which(name)


def available(name: str) -> bool:
    return tool_path(name) is not None


def _run(name: str, args: list[str], *, timeout: float = DEFAULT_TIMEOUT,
         input_bytes: bytes | None = None) -> tuple[int, bytes, bytes] | None:
    path = tool_path(name)
    if not path:
        return None
    with tempfile.TemporaryDirectory(prefix="ofh-tool-") as tmp:
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": tmp,
            "TMPDIR": tmp,
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
        }
        try:
            result = subprocess.run(
                [path, *args],
                input=input_bytes,
                capture_output=True,
                timeout=timeout,
                cwd=tmp,
                env=env,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
    return result.returncode, result.stdout[:MAX_OUTPUT], result.stderr[:2000]


def _write_temp(tmp: str, filename: str, data: bytes) -> Path:
    from .security import sanitize_filename

    suffix = Path(sanitize_filename(filename, "file")).suffix[:10]
    path = Path(tmp) / ("input" + suffix)
    path.write_bytes(data)
    return path


def exiftool_metadata(data: bytes, filename: str = "archivo") -> dict:
    """Metadatos adicionales vía ExifTool. Devuelve {} si no está disponible."""
    if not available("exiftool") or not data:
        return {}
    with tempfile.TemporaryDirectory(prefix="ofh-exif-") as tmp:
        path = _write_temp(tmp, filename, data)
        result = _run("exiftool", ["-json", "-n", "-G1", str(path)], timeout=15)
    if not result or result[0] != 0:
        return {}
    try:
        payload = json.loads(result[1].decode("utf-8", "replace") or "[]")
    except ValueError:
        return {}
    if not isinstance(payload, list) or not payload:
        return {}
    raw = payload[0] if isinstance(payload[0], dict) else {}
    out = {}
    for key, value in raw.items():
        clean_key = str(key).split(":")[-1]
        if clean_key in ("SourceFile", "Directory", "ExifToolVersion"):
            continue
        if isinstance(value, (str, int, float, bool)) and str(value).strip():
            out[clean_key] = value
    return out


def tesseract_text(data: bytes, filename: str = "imagen.png", lang: str = "eng") -> str:
    """OCR opcional. Devuelve texto o cadena vacía."""
    if not available("tesseract") or not data:
        return ""
    with tempfile.TemporaryDirectory(prefix="ofh-ocr-") as tmp:
        path = _write_temp(tmp, filename, data)
        result = _run("tesseract", [str(path), "stdout", "-l", lang], timeout=30)
    if not result or result[0] != 0:
        return ""
    return result[1].decode("utf-8", "replace")[:100_000].strip()


def subfinder_subdomains(domain: str) -> list[str]:
    if not available("subfinder"):
        return []
    result = _run("subfinder", ["-d", domain, "-silent", "-timeout", "10"], timeout=35)
    if not result or result[0] != 0:
        return []
    return _parse_hosts(result[1].decode("utf-8", "replace"), domain)


def amass_subdomains(domain: str) -> list[str]:
    if not available("amass"):
        return []
    result = _run("amass", ["enum", "-passive", "-d", domain, "-timeout", "2"], timeout=45)
    if not result or result[0] != 0:
        return []
    return _parse_hosts(result[1].decode("utf-8", "replace"), domain)


def _parse_hosts(text: str, domain: str) -> list[str]:
    hosts = set()
    for line in text.splitlines():
        value = line.strip().lower().rstrip(".")
        if not value or " " in value or len(value) > 253:
            continue
        if value == domain or value.endswith("." + domain):
            hosts.add(value)
    return sorted(hosts)[:1000]
