"""Contrato del Command Center 3.0 (workbenches y estados UX)."""

from __future__ import annotations

import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"


def test_intel_js_contract():
    js = (WEB / "intel.js").read_text(encoding="utf-8")
    for tab in ("sources", "entities", "temporal", "graph", "geoint", "cti", "custody",
                "hypotheses", "agents", "privacy", "evaluation", "reports"):
        assert f'{tab}:' in js
    # Estados UX obligatorios
    assert "i3Skeleton" in js
    assert "i3ShowError" in js
    assert "i3Empty" in js
    assert "/api/v3/" in js
    # Sin contenido ficticio
    assert "TODO" not in js
    assert "FIXME" not in js
    assert "lorem ipsum" not in js.lower()


def test_workbench_accessibility():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert 'aria-label="Workbenches 3.0"' in html
    assert html.count('class="rail-item rail-intel"') >= 8
    css = (WEB / "platform.css").read_text(encoding="utf-8")
    assert ".workbench-tabs" in css
    assert "focus-visible" in css
    assert "@media (max-width: 720px)" in css


def test_no_fake_panels_in_intel():
    js = (WEB / "intel.js").read_text(encoding="utf-8")
    assert "datos de ejemplo" not in js.lower()
    assert "mock" not in js.lower()
    # Toda vista declara fetch real o acción explícita
    assert "I3_LOADERS" in js and js.count("i3Api(") >= 10


def test_responsive_workbench_css():
    css = (WEB / "platform.css").read_text(encoding="utf-8")
    assert ".data-table" in css
    assert ".grid-form" in css
    assert ".code-block" in css
    assert re.search(r"\.workbench-tabs\s*\{[^}]*flex-wrap", css, re.S)
