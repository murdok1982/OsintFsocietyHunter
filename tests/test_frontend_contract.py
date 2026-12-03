import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"


def test_frontend_contract(client):
    html = client.get("/").text
    for asset in ("platform.css", "platform.js", "logo.svg"):
        assert asset in html
    for view in ("dashboardView", "evidenceView", "intelligenceView", "aiView", "reportsView", "sourcesView", "intel3View"):
        assert f'id="{view}"' in html
    for nav in ("Panel", "Evidencias", "Correlación", "IA local", "Informes", "Fuentes",
                "Fiabilidad", "Identidad", "Custodia", "Hipótesis", "Agentes", "Privacidad", "Evaluación"):
        assert nav in html
    assert "OsintFsocietyHunter" in html
    assert 'meta name="osint-token"' in html
    assert 'aria-label="Navegación principal' in html


def test_design_tokens_and_responsive_css():
    css = (WEB / "style.css").read_text(encoding="utf-8") + (WEB / "platform.css").read_text(encoding="utf-8")
    for token in ("#080D16", "#101927", "#172437", "#25374B", "#FF8A00", "#00A8FF",
                  "#20C997", "#FFC857", "#FF5263", "#EAF1FA", "#9AAAC0"):
        assert token.lower() in css.lower()
    for cls in (".rail", ".metric-grid", ".panel", ".error-banner", ".skeleton-grid", "body.platform-focus"):
        assert cls in css
    assert "@media (max-width: 620px)" in css
    assert "@media (max-width: 900px)" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "focus-visible" in css


def test_platform_js_contract():
    js = (WEB / "platform.js").read_text(encoding="utf-8")
    for fn in ("renderDashboard", "renderEvidence", "renderIntelligence", "renderAI", "renderReports", "renderSources"):
        assert f"function {fn}" in js or f"async function {fn}" in js
    assert "TODO" not in js
    assert "FIXME" not in js
    assert "innerHTML" in js and "esc(" in js

    app_js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "osint:case" in app_js
    assert "platform-view" in app_js


def test_no_external_script_dependencies():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
    assert scripts
    assert all(not src.startswith(("http://", "https://", "//")) for src in scripts)
