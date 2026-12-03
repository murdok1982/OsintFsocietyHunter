"""Tests del informe 3.0 de 21 secciones y sus garantías."""

from __future__ import annotations

from app import reporting3
from app.db import db


def _prepare(client, auth, name):
    from tests.utils_v3 import add_edge, add_entity, add_evidence, make_case

    case = make_case(client, auth, name)
    a = add_entity(case["id"], "username", "report_a")
    b = add_entity(case["id"], "username", "report_b")
    add_edge(case["id"], a["id"], b["id"], "relacionado", "test")
    add_evidence(case["id"], content={"nota": "evidencia <script>alert(1)</script>"}, entity_id=a["id"],
                 source="fuente <b>")
    return case


def test_report_has_21_sections_and_evidence_refs(client, auth):
    case = _prepare(client, auth, "informe3")
    report = reporting3.build(case["id"])
    assert len(report["sections"]) == 21
    assert report["format"] == "ofh-intelligence-report/3.0"
    assert report["classification"]["tlp"] == "AMBER"
    assert report["reproducibility"]["schema_version"] >= 4
    assert "custody" in report
    assert report["confidence_model"]["kind"] == "heuristic"
    assert report["next_steps"]


def test_markdown_contains_material_sections(client, auth):
    case = _prepare(client, auth, "informe3-md")
    report = reporting3.build(case["id"])
    markdown = reporting3.render_markdown(report)
    for heading in ("Resumen ejecutivo", "Hipótesis", "Riesgos de sesgo", "Próximos pasos",
                    "Anexos y cadena de custodia"):
        assert heading in markdown
    assert "no prueba la veracidad de la fuente" in markdown


def test_html_escapes_evidence_content(client, auth):
    case = _prepare(client, auth, "informe3-html")
    report = reporting3.build(case["id"])
    html = reporting3.render_html(report)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html or "&lt;" in html
    assert report["meta"]["case_name"] in html


def test_all_formats(client, auth):
    case = _prepare(client, auth, "informe3-formatos")
    for fmt, prefix in (("json", b"{"), ("md", b"#"), ("html", b"<!doctype"), ("csv", b'"section"'),
                        ("pdf", b"%PDF")):
        payload, media, filename = reporting3.render(case["id"], fmt)
        assert payload.startswith(prefix), (fmt, payload[:20])
        assert filename.endswith("." + fmt)
        assert media


def test_no_duplicate_evidence_in_report(client, auth):
    case = _prepare(client, auth, "informe3-dedup")
    report = reporting3.build(case["id"])
    ids = [e["id"] for e in report["evidence"]]
    assert len(ids) == len(set(ids))
