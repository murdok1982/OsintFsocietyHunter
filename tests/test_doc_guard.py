"""Tests del aislamiento de documentos y rechazos de seguridad."""

from __future__ import annotations

import io
import zipfile

import pytest

from app.doc_guard import inspect_bytes
from app.security import UploadRejected


def _docx(text: str = "Hola documento", extra: dict | None = None) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml",
                   f'<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                   f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>")
        z.writestr("docProps/core.xml",
                   '<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                   'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>Analista</dc:creator>'
                   '<dc:title>Prueba</dc:title></cp:coreProperties>')
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return buffer.getvalue()


def test_inspect_docx_extracts_text_and_metadata():
    result = inspect_bytes(_docx("Contenido de prueba"), "prueba.docx")
    assert result["status"] == "ok"
    assert "Contenido de prueba" in result["text"]
    assert result["metadata"]["creator"] == "Analista"
    assert len(result["sha256"]) == 64


def test_reject_executable():
    with pytest.raises(UploadRejected):
        inspect_bytes(b"MZ\x90\x00" + b"\x00" * 100, "malware.exe")


def test_reject_macro_document():
    data = _docx(extra={"word/vbaProject.bin": b"macro"})
    result = inspect_bytes(data, "macro.docx")
    assert result["status"] == "rejected"
    assert "macro" in result["error"].lower()


def test_reject_zip_bomb():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"\x00" * (5 * 1024 * 1024))
    with pytest.raises(UploadRejected):
        inspect_bytes(buffer.getvalue(), "bomb.docx")


def test_reject_xxe():
    data = _docx(extra={"word/extra.xml": b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><x>&e;</x>'})
    result = inspect_bytes(data, "xxe.docx")
    assert result["status"] == "rejected"
    assert "DTD" in result["error"] or "entidades" in result["error"]


def test_text_file_is_analyzed():
    result = inspect_bytes(b"texto plano de prueba", "nota.txt")
    assert result["status"] == "ok"
    assert result["kind"] == "text"
    assert result["ocr"] == "DISABLED"
