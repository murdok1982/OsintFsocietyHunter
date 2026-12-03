"""Worker aislado de documentos. Se ejecuta en un subproceso con límites.

No importa FastAPI ni la base de datos: recibe una ruta y escribe JSON.
Nunca ejecuta macros, scripts ni contenido activo.
"""

from __future__ import annotations

import io
import json
import os
import sys
import zipfile
from pathlib import Path

MAX_ENTRIES = 2000
MAX_UNCOMPRESSED = 250 * 1024 * 1024
MAX_RATIO = 120
MAX_TEXT = 2_000_000
MAX_PDF_PAGES = 500

MACRO_MARKERS = ("vbaproject.bin", "vbaproject", "macros.bin", "_vba_project")
ACTIVE_MARKERS = ("/javascript", "/js", "/launch", "/embeddedfile", "/richmedia")


def _limits() -> None:
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
        resource.setrlimit(resource.RLIMIT_AS, (768 * 1024 * 1024, 768 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024 * 1024, 32 * 1024 * 1024))
    except (ImportError, ValueError, OSError):
        pass


def _safe_xml(data: bytes) -> str:
    lowered = data[:4096].lower()
    if b"<!doctype" in lowered or b"<!entity" in lowered:
        raise ValueError("XML con DTD/entidades externas rechazado")
    import xml.etree.ElementTree as ET

    root = ET.fromstring(data)
    return "".join(root.itertext())


def _zip_info(z: zipfile.ZipFile) -> tuple[list[str], dict]:
    infos = z.infolist()
    if len(infos) > MAX_ENTRIES:
        raise ValueError("Demasiadas entradas en el archivo")
    total = sum(max(0, i.file_size) for i in infos)
    compressed = sum(max(0, i.compress_size) for i in infos) or 1
    if total > MAX_UNCOMPRESSED:
        raise ValueError("El archivo expandiría demasiado")
    if total / compressed > MAX_RATIO:
        raise ValueError("Posible ZIP bomb")
    names = [i.filename for i in infos]
    for name in names:
        lowered = name.lower()
        if any(marker in lowered for marker in MACRO_MARKERS):
            raise ValueError("Documento con macros rechazado")
        if lowered.endswith((".exe", ".dll", ".js", ".vbs", ".ps1", ".bat", ".cmd", ".scr")):
            raise ValueError("El documento contiene contenido ejecutable")
    return names, {"entries": len(infos), "uncompressed": total, "compressed": compressed}


def _ooxml(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        names, stats = _zip_info(z)
        for name in names:
            if name.lower().endswith(".xml"):
                head = z.read(name)[:4096].lower()
                if b"<!doctype" in head or b"<!entity" in head:
                    raise ValueError("XML con DTD/entidades externas rechazado")
        text_parts = []
        for name in names:
            if name.lower().endswith(".xml") and (
                "document" in name.lower() or "slide" in name.lower() or "sheet" in name.lower()
                or name.lower() == "xl/sharedstrings.xml"
            ):
                text_parts.append(_safe_xml(z.read(name)))
        core = {}
        if "docProps/core.xml" in names:
            raw = z.read("docProps/core.xml")
            if b"<!doctype" not in raw[:4096].lower():
                import xml.etree.ElementTree as ET

                root = ET.fromstring(raw)
                for child in root:
                    core[child.tag.split("}")[-1]] = (child.text or "").strip()
        return {"kind": "ooxml", "entries": names[:200], "stats": stats,
                "text": "\n".join(text_parts)[:MAX_TEXT], "metadata": core}


def _pdf(path: Path) -> dict:
    raw = path.read_bytes()
    lowered = raw.lower()
    if any(marker.encode() in lowered for marker in ACTIVE_MARKERS):
        raise ValueError("PDF con contenido activo rechazado")
    metadata = {}
    text = ""
    pages = 0
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw), strict=False)
        pages = len(reader.pages)
        if pages > MAX_PDF_PAGES:
            raise ValueError("PDF con demasiadas páginas")
        info = reader.metadata or {}
        metadata = {str(k).lstrip("/"): str(v)[:2000] for k, v in dict(info).items()}
        parts = []
        for page in reader.pages[: min(pages, 50)]:
            try:
                parts.append(page.extract_text() or "")
            except Exception:  # noqa: BLE001 - página dañada no debe tumbar el worker
                continue
        text = "\n".join(parts)
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001
        return {"kind": "pdf", "metadata": metadata, "text": "", "pages": pages,
                "warning": f"Extracción parcial: {type(exc).__name__}"}
    return {"kind": "pdf", "metadata": metadata, "text": text[:MAX_TEXT], "pages": pages}


def _ole(path: Path) -> dict:
    try:
        import olefile
    except ImportError:
        return {"kind": "ole", "metadata": {}, "text": "", "warning": "olefile no disponible"}
    if not olefile.isOleFile(str(path)):
        return {"kind": "ole", "metadata": {}, "text": "", "warning": "OLE inválido"}
    with olefile.OleFileIO(str(path)) as ole:
        streams = ["/".join(entry) for entry in ole.listdir()]
        if any("vba" in s.lower() or "macro" in s.lower() for s in streams):
            raise ValueError("Documento OLE con macros rechazado")
        meta = ole.get_metadata()
        return {
            "kind": "ole",
            "metadata": {
                "author": str(meta.author or ""),
                "title": str(meta.title or ""),
                "created": str(meta.create_time or ""),
                "last_saved": str(meta.last_saved_time or ""),
                "software": str(meta.creating_application or ""),
            },
            "text": "",
            "streams": streams[:200],
        }


def inspect(path: Path) -> dict:
    data = path.read_bytes()
    kind = "unknown"
    if data.startswith(b"%PDF-"):
        kind = "pdf"
    elif data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        kind = "zip"
    elif data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        kind = "ole"
    elif data[:4] in (b"\x7fELF", b"MZ") or data.startswith(b"\xca\xfe\xba\xbe"):
        raise ValueError("Ejecutable rechazado")
    if kind == "pdf":
        result = _pdf(path)
    elif kind == "zip":
        result = _ooxml(path)
    elif kind == "ole":
        result = _ole(path)
    else:
        try:
            text = data.decode("utf-8")
            result = {"kind": "text", "metadata": {}, "text": text[:MAX_TEXT]}
        except UnicodeDecodeError:
            result = {"kind": "binary", "metadata": {}, "text": "",
                      "warning": "Contenido binario no analizable"}
    result["size"] = len(data)
    result["sha256"] = __import__("hashlib").sha256(data).hexdigest()
    return result


def main() -> int:
    if len(sys.argv) != 3:
        return 2
    _limits()
    path, out = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        result = inspect(path)
        out.write_text(json.dumps({"ok": True, "result": result}, ensure_ascii=False, default=str),
                       encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        out.write_text(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}), encoding="utf-8")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
