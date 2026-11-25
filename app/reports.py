"""Generador de informes profesionales sin dependencias comerciales.

Formatos: JSON, Markdown, HTML, CSV y PDF (escritor propio, texto Helvetica).
Nunca presenta una inferencia como hecho: las hipótesis y limitaciones son
secciones obligatorias.
"""

from __future__ import annotations

import csv
import html
import io
import json
import re
import time
from datetime import datetime, timezone
from typing import Iterable

from .config import APP_MOTTO, APP_NAME, APP_TAGLINE
from .correlation import correlate
from .db import db
from .evidence import evidence_summary
from .geoint import collect_locations
from .timeline import collect_timeline

REPORT_TYPES = {
    "identity": "Identity Intelligence",
    "domain": "Domain Intelligence",
    "infrastructure": "Infrastructure Intelligence",
    "socmint": "SOCMINT",
    "geoint": "GEOINT",
    "threat": "Threat Intelligence",
    "timeline": "Timeline Intelligence",
    "document": "Document Intelligence",
    "executive": "Executive Intelligence",
    "full": "Full Investigation Report",
}

FORMATS = ("json", "md", "html", "csv", "pdf")


def _iso(ts) -> str:
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except (TypeError, ValueError, OSError):
        return ""


def _safe_url(url: str | None) -> str | None:
    if isinstance(url, str) and re.match(r"^https?://", url, re.I):
        return url
    return None


def _confidence_distribution(entities: Iterable[dict]) -> dict:
    buckets = {"Alta (>=70)": 0, "Media (40-69)": 0, "Baja (<40)": 0, "Sin puntuar": 0}
    for entity in entities:
        value = (entity.get("attrs") or {}).get("Confianza")
        if not isinstance(value, (int, float)):
            buckets["Sin puntuar"] += 1
        elif value >= 70:
            buckets["Alta (>=70)"] += 1
        elif value >= 40:
            buckets["Media (40-69)"] += 1
        else:
            buckets["Baja (<40)"] += 1
    return buckets


def build_bundle(case_id: int, report_type: str = "full") -> dict:
    case = db.get_case(case_id)
    if not case:
        raise ValueError("Caso no encontrado")
    graph = db.graph(case_id)
    counts = db.case_counts(case_id)
    correlation = correlate(case_id)
    geoint = collect_locations(case_id)
    timeline = collect_timeline(case_id)
    evidence = db.list_evidence(case_id, limit=500)
    evidence_stats = evidence_summary(case_id)
    runs = db.recent_runs(case_id, limit=100)
    module_stats = db.module_stats(case_id)
    roots = [e for e in graph["entities"] if e.get("root")][:20]
    accounts = [e for e in graph["entities"] if e["type"] == "account"]
    confirmed = [a for a in accounts if (a.get("attrs") or {}).get("_verdict") == "confirmada"]
    discarded = [a for a in accounts if (a.get("attrs") or {}).get("_verdict") == "descartada"]
    anomalies = correlation.get("anomalies", [])
    hypotheses = correlation.get("hypotheses", [])
    relations = correlation.get("relations", [])
    limitations = [
        "Los resultados dependen de fuentes públicas y de su disponibilidad en el momento de la recopilación.",
        "Una coincidencia de alias, nombre o infraestructura no confirma que dos identidades pertenezcan a la misma persona.",
        "La geolocalización de direcciones IP es aproximada (ciudad/proveedor) y no representa la ubicación exacta de una persona.",
        "Las fechas pueden ser declaradas por la fuente, estar ausentes o referirse a la publicación y no al evento.",
        "Los metadatos documentales pueden ser alterados o haber sido eliminados por la aplicación de origen.",
        "Las fuentes gratuitas imponen límites de consulta y pueden devolver resultados parciales.",
        "La IA, cuando se usa, es asistiva y puede equivocarse; sus inferencias requieren verificación humana.",
    ]
    summary = (
        f"Se analizó el caso «{case['name']}» con {counts['entities']} entidades, {counts['edges']} relaciones, "
        f"{counts['evidence']} evidencias y {counts['runs']} ejecuciones de fuentes. "
        f"Hay {len(accounts)} cuentas detectadas, {len(confirmed)} confirmadas por el analista "
        f"y {len(discarded)} descartadas. La correlación produjo {len(relations)} relaciones candidatas, "
        f"{len(correlation.get('communities', []))} comunidades y {len(anomalies)} anomalías. "
        "Ninguna identidad se considera confirmada automáticamente."
    )
    conclusions = (
        "La evidencia disponible permite sostener las observaciones marcadas como hechos, pero no autoriza "
        "a atribuir identidades no verificadas. Las hipótesis deben contrastarse con nuevas fuentes y revisión humana. "
        "Los hallazgos con baja confianza o contradicciones explícitas no deben usarse como base de decisiones."
    )
    return {
        "meta": {
            "platform": f"{APP_NAME} — {APP_TAGLINE}",
            "report_type": report_type,
            "report_title": REPORT_TYPES.get(report_type, REPORT_TYPES["full"]),
            "case_id": case_id,
            "case_name": case["name"],
            "generated_at": time.time(),
            "generated_at_iso": _iso(time.time()),
            "classification": "Uso responsable · fuentes públicas",
        },
        "case": case,
        "summary": summary,
        "objective": case.get("notes") or "Identificar, correlacionar y verificar entidades relacionadas con el objetivo del caso.",
        "scope": {
            "roots": [{"type": r["type"], "value": r["value"], "label": r.get("label")} for r in roots],
            "entity_types": counts["by_type"],
            "counts": counts,
        },
        "methodology": [
            "Recopilación mediante adaptadores OSINT independientes y fuentes públicas.",
            "Normalización y deduplicación de entidades por tipo y valor canónico.",
            "Correlación explicable por alias, infraestructura, fotos y relaciones observadas.",
            "Evidencias append-only con SHA-256 y procedencia.",
            "Análisis geoespacial y temporal con precisión y tipo de fecha.",
            "Verificación humana de identidades y estados de evidencia.",
        ],
        "sources": {
            "modules": module_stats,
            "evidence_sources": sorted({e["source"] for e in evidence}),
            "runs": runs,
        },
        "evidence": evidence,
        "evidence_stats": evidence_stats,
        "correlations": relations,
        "correlation_summary": correlation.get("summary", {}),
        "communities": correlation.get("communities", []),
        "central_nodes": correlation.get("central_nodes", []),
        "anomalies": anomalies,
        "hypotheses": hypotheses,
        "geoint": {
            "count": geoint["metadata"]["count"],
            "by_precision": geoint["metadata"]["by_precision"],
            "features": geoint["features"][:200],
            "policy": geoint["metadata"]["policy"],
        },
        "timeline": {
            "summary": timeline["summary"],
            "events": timeline["events"][:500],
            "policy": timeline["policy"],
        },
        "graph": {
            "entities": graph["entities"][:2000],
            "edges": graph["edges"][:4000],
            "counts": {"entities": len(graph["entities"]), "edges": len(graph["edges"])},
        },
        "confidence": {
            "accounts": _confidence_distribution(accounts),
            "evidence": evidence_stats.get("by_verification", {}),
        },
        "limitations": limitations,
        "conclusions": conclusions,
        "annexes": {
            "policy": "No se presenta una inferencia como hecho. Las relaciones son candidatas salvo verificación humana.",
            "evidence_verification": evidence_stats,
            "runs": runs[:50],
        },
    }


# ------------------------------------------------------------------ Markdown


def _md(value) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ")


def render_markdown(bundle: dict) -> str:
    meta = bundle["meta"]
    lines = [
        f"# {meta['platform']}",
        f"## {meta['report_title']} — {meta['case_name']}",
        "",
        f"**Generado:** {meta['generated_at_iso']}  ",
        f"**Caso:** {bundle['case']['id']} · {bundle['case']['name']}  ",
        f"**Clasificación:** {meta['classification']}",
        "",
        "## 1. Resumen ejecutivo",
        "",
        bundle["summary"],
        "",
        "## 2. Objetivo",
        "",
        bundle["objective"],
        "",
        "## 3. Alcance",
        "",
        f"- Entidades: {bundle['scope']['counts']['entities']}",
        f"- Relaciones: {bundle['scope']['counts']['edges']}",
        f"- Evidencias: {bundle['scope']['counts']['evidence']}",
        f"- Objetivos raíz: {len(bundle['scope']['roots'])}",
        "",
        "## 4. Metodología",
        "",
        *[f"- {item}" for item in bundle["methodology"]],
        "",
        "## 5. Fuentes",
        "",
        "| Módulo | Estado | Ejecuciones | Última |",
        "| :--- | :--- | ---: | :--- |",
    ]
    for row in bundle["sources"]["modules"][:60]:
        lines.append(f"| {_md(row.get('module'))} | {_md(row.get('status'))} | {row.get('n')} | {_iso(row.get('last'))} |")
    lines += ["", "## 6. Evidencias", "", "| ID | Fuente | Método | Entidad | Verificación | Confianza |", "| :--- | :--- | :--- | :--- | :--- | ---: |"]
    for item in bundle["evidence"][:100]:
        lines.append(
            f"| `{item['id'][:8]}…` | {_md(item['source'])} | {_md(item['method'])} | {_md(item.get('entity_id'))} | "
            f"{_md(item['verification'])} | {item['confidence']:.2f} |"
        )
    lines += ["", "## 7. Correlaciones", "", "| Origen | Destino | Tipo | Confianza | Estado | Justificación |", "| :--- | :--- | :--- | ---: | :--- | :--- |"]
    for rel in bundle["correlations"][:100]:
        lines.append(
            f"| {_md(rel['src'])} | {_md(rel['dst'])} | {_md(rel['type'])} | {rel['confidence']:.2f} | "
            f"{_md(rel['status'])} | {_md(rel['explanation'])} |"
        )
    lines += ["", "## 8. Cronología", "", "| Fecha | Tipo | Evento | Entidad | Procedencia |", "| :--- | :--- | :--- | :--- | :--- |"]
    for event in bundle["timeline"]["events"][:120]:
        lines.append(
            f"| {event['date_iso']} | {_md(event['date_type'])} | {_md(event['label'])} | {_md(event['entity_label'])} | "
            f"{_md(event['provenance'].get('source'))} |"
        )
    lines += [
        "",
        "## 9. Grafo y centralidad",
        "",
        f"- Nodos: {bundle['graph']['counts']['entities']} · Aristas: {bundle['graph']['counts']['edges']}",
        "",
        "| Entidad | Tipo | Grado | Centralidad | Comunidad |",
        "| :--- | :--- | ---: | ---: | ---: |",
    ]
    for node in bundle["central_nodes"][:20]:
        lines.append(f"| {_md(node['label'])} | {_md(node['type'])} | {node['degree']} | {node['centrality']:.5f} | {node.get('community') or ''} |")
    lines += ["", "## 10. Indicadores de confianza", "", "| Nivel | Cuentas |", "| :--- | ---: |"]
    for key, value in bundle["confidence"]["accounts"].items():
        lines.append(f"| {key} | {value} |")
    lines += ["", "## 11. Limitaciones", "", *[f"- {item}" for item in bundle["limitations"]], ""]
    lines += ["## 12. Hipótesis", ""]
    for hyp in bundle["hypotheses"][:30]:
        lines += [
            f"### {hyp['id']} · {hyp['statement']}",
            f"- **Estado:** {hyp['status']} ({hyp['verification']}) · **Confianza:** {hyp['confidence']:.2f}",
            f"- **Apoyo:** {', '.join(hyp.get('support') or []) or 'sin evidencia directa'}",
            f"- **Contradicciones:** {', '.join(hyp.get('contradictions') or []) or 'ninguna registrada'}",
            f"- **Nota:** {hyp.get('note','')}",
            "",
        ]
    lines += ["## 13. Conclusiones", "", bundle["conclusions"], "", "## 14. Anexos", "", f"- {bundle['annexes']['policy']}", ""]
    return "\n".join(lines)


# ------------------------------------------------------------------ HTML


def _h(value) -> str:
    return html.escape(str(value or ""), quote=True)


def _link(url: str | None, text: str) -> str:
    safe = _safe_url(url)
    if safe:
        return f'<a href="{_h(safe)}" rel="noopener noreferrer" target="_blank">{_h(text)}</a>'
    return _h(text)


def render_html(bundle: dict) -> str:
    meta = bundle["meta"]
    def table(headers: list[str], rows: list[list[str]], cls: str = "") -> str:
        head = "".join(f"<th>{_h(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
        return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'

    evidence_rows = [
        [f'<code>{_h(i["id"][:8])}…</code>', _h(i["source"]), _h(i["method"]), _h(i.get("entity_id") or ""),
         _h(i["verification"]), f'{i["confidence"]:.2f}']
        for i in bundle["evidence"][:200]
    ]
    relation_rows = [
        [_h(r["src"]), _h(r["dst"]), _h(r["type"]), f'{r["confidence"]:.2f}', _h(r["status"]), _h(r["explanation"])]
        for r in bundle["correlations"][:200]
    ]
    timeline_rows = [
        [_h(e["date_iso"]), _h(e["date_type"]), _h(e["label"]), _h(e["entity_label"]), _h(e["provenance"].get("source"))]
        for e in bundle["timeline"]["events"][:250]
    ]
    central_rows = [
        [_h(n["label"]), _h(n["type"]), str(n["degree"]), f'{n["centrality"]:.5f}', str(n.get("community") or "")]
        for n in bundle["central_nodes"][:30]
    ]
    source_rows = [
        [_h(r.get("module")), _h(r.get("status")), str(r.get("n")), _iso(r.get("last"))]
        for r in bundle["sources"]["modules"][:80]
    ]
    hypotheses = "".join(
        f'<article class="hyp"><h3>{_h(h["id"])} · {_h(h["statement"])}</h3>'
        f'<p><b>Estado:</b> {_h(h["status"])} ({_h(h["verification"])}) · <b>Confianza:</b> {h["confidence"]:.2f}</p>'
        f'<p><b>Apoyo:</b> {_h(", ".join(h.get("support") or []) or "sin evidencia directa")}</p>'
        f'<p><b>Contradicciones:</b> {_h(", ".join(h.get("contradictions") or []) or "ninguna registrada")}</p>'
        f'<p class="note">{_h(h.get("note", ""))}</p></article>'
        for h in bundle["hypotheses"][:30]
    )
    limitations = "".join(f"<li>{_h(x)}</li>" for x in bundle["limitations"])
    methodology = "".join(f"<li>{_h(x)}</li>" for x in bundle["methodology"])
    confidence_rows = "".join(f"<tr><td>{_h(k)}</td><td>{v}</td></tr>" for k, v in bundle["confidence"]["accounts"].items())
    roots = "".join(f"<li><b>{_h(r['type'])}</b>: {_h(r['value'])}</li>" for r in bundle["scope"]["roots"])
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_h(meta['report_title'])} · {_h(meta['case_name'])}</title>
<style>
:root{{--bg:#080D16;--panel:#101927;--panel2:#172437;--border:#25374B;--text:#EAF1FA;--muted:#9AAAC0;--accent:#FF8A00;--accent2:#00A8FF;--ok:#20C997;--warn:#FFC857;--err:#FF5263}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:14px/1.55 Inter,"Segoe UI",system-ui,sans-serif}}
.cover{{min-height:70vh;display:flex;flex-direction:column;justify-content:center;padding:64px 8vw;border-bottom:1px solid var(--border);background:radial-gradient(ellipse at 20% 10%,rgba(255,138,0,.12),transparent 55%),radial-gradient(ellipse at 90% 30%,rgba(0,168,255,.10),transparent 50%)}}
.cover .kicker{{color:var(--accent2);letter-spacing:.22em;text-transform:uppercase;font-size:12px}}.cover h1{{font-size:clamp(32px,5vw,58px);margin:10px 0 6px;letter-spacing:-.02em}}.cover h2{{color:var(--accent);font-weight:600;margin:0 0 22px}}.cover .meta{{color:var(--muted);font-family:"JetBrains Mono",monospace;font-size:12px}}
main{{max-width:1180px;margin:0 auto;padding:36px 24px 80px}}section{{margin:34px 0 46px}}h2{{font-size:22px;border-bottom:1px solid var(--border);padding-bottom:8px;margin:0 0 16px}}h3{{font-size:16px;color:var(--accent)}}
table{{width:100%;border-collapse:collapse;font-size:12px;margin:10px 0;background:var(--panel);border:1px solid var(--border)}}th,td{{padding:7px 9px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}}th{{background:var(--panel2);color:var(--accent2);font-size:11px;text-transform:uppercase;letter-spacing:.06em}}code{{color:var(--accent);font-family:"JetBrains Mono",monospace;font-size:11px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}}.card{{background:var(--panel);border:1px solid var(--border);border-top:2px solid var(--accent);border-radius:10px;padding:14px}}.card b{{display:block;font-size:24px;color:var(--accent)}}.card span{{color:var(--muted);font-size:12px}}
.hyp{{background:var(--panel);border:1px solid var(--border);border-left:3px solid var(--warn);border-radius:8px;padding:12px 16px;margin:12px 0}}.note{{color:var(--muted)}}ul{{padding-left:22px}}footer{{margin-top:50px;color:var(--muted);font-size:11px;border-top:1px solid var(--border);padding-top:14px}}a{{color:var(--accent2)}}@media print{{body{{background:#fff;color:#111}}.cover{{background:#fff}}.card,table,.hyp{{background:#fff;color:#111}}th{{background:#eee;color:#111}}}}
</style></head><body>
<header class="cover">
<div class="kicker">OsintFsocietyHunter · Advanced Intelligence Platform</div>
<h1>{_h(meta['report_title'])}</h1>
<h2>{_h(meta['case_name'])}</h2>
<div class="meta">Generado: {_h(meta['generated_at_iso'])}<br>Caso #{meta['case_id']} · {_h(meta['classification'])}</div>
</header>
<main>
<section><h2>1. Resumen ejecutivo</h2><p>{_h(bundle['summary'])}</p>
<div class="cards">
<div class="card"><b>{bundle['scope']['counts']['entities']}</b><span>Entidades</span></div>
<div class="card"><b>{bundle['scope']['counts']['edges']}</b><span>Relaciones</span></div>
<div class="card"><b>{bundle['scope']['counts']['evidence']}</b><span>Evidencias</span></div>
<div class="card"><b>{len(bundle['hypotheses'])}</b><span>Hipótesis</span></div>
</div></section>
<section><h2>2. Objetivo</h2><p>{_h(bundle['objective'])}</p></section>
<section><h2>3. Alcance</h2><ul>{roots}</ul></section>
<section><h2>4. Metodología</h2><ul>{methodology}</ul></section>
<section><h2>5. Fuentes</h2>{table(['Módulo','Estado','Ejecuciones','Última'],source_rows)}</section>
<section><h2>6. Evidencias</h2>{table(['ID','Fuente','Método','Entidad','Verificación','Confianza'],evidence_rows)}</section>
<section><h2>7. Correlaciones</h2>{table(['Origen','Destino','Tipo','Confianza','Estado','Justificación'],relation_rows)}</section>
<section><h2>8. Cronología</h2>{table(['Fecha','Tipo','Evento','Entidad','Procedencia'],timeline_rows)}</section>
<section><h2>9. Grafo y centralidad</h2>{table(['Entidad','Tipo','Grado','Centralidad','Comunidad'],central_rows)}</section>
<section><h2>10. Indicadores de confianza</h2><table><thead><tr><th>Nivel</th><th>Cuentas</th></tr></thead><tbody>{confidence_rows}</tbody></table></section>
<section><h2>11. Limitaciones</h2><ul>{limitations}</ul></section>
<section><h2>12. Hipótesis</h2>{hypotheses or '<p class="note">No se generaron hipótesis con la evidencia disponible.</p>'}</section>
<section><h2>13. Conclusiones</h2><p>{_h(bundle['conclusions'])}</p></section>
<section><h2>14. Anexos</h2><p>{_h(bundle['annexes']['policy'])}</p></section>
<footer>{_h(meta['platform'])} · {_h(meta['generated_at_iso'])} · Documento generado automáticamente; requiere revisión humana.</footer>
</main></body></html>"""


# ------------------------------------------------------------------ CSV


def render_csv(bundle: dict) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(["section", "type", "id", "label", "detail", "confidence", "source", "date"])
    writer.writerow(["meta", "report", "", bundle["meta"]["report_title"], bundle["meta"]["case_name"], "", "", bundle["meta"]["generated_at_iso"]])
    writer.writerow(["summary", "executive", "", "Resumen", bundle["summary"], "", "", ""])
    for item in bundle["evidence"][:500]:
        writer.writerow(["evidence", item["verification"], item["id"], item["source"], item["method"], item["confidence"], item["source"], _iso(item["collected_at"])])
    writer.writerow(["correlation", "summary", "", "Relaciones correlacionadas", str(len(bundle["correlations"])), "", "correlation-engine", ""])
    for rel in bundle["correlations"][:1000]:
        writer.writerow(["correlation", rel["type"], rel["id"], f"{rel['src']} -> {rel['dst']}", rel["explanation"], rel["confidence"], ",".join(rel.get("sources") or []), ""])
    for event in bundle["timeline"]["events"][:1000]:
        writer.writerow(["timeline", event["kind"], event["id"], event["entity_label"], event["label"], event["confidence"], event["provenance"].get("source", ""), event["date_iso"]])
    for hyp in bundle["hypotheses"][:200]:
        writer.writerow(["hypothesis", hyp["status"], hyp["id"], hyp["statement"], "; ".join(hyp.get("support") or []), hyp["confidence"], "correlation", ""])
    for anomaly in bundle["anomalies"][:200]:
        writer.writerow(["anomaly", anomaly["kind"], anomaly["entity_id"], anomaly["kind"], anomaly["explanation"], anomaly["score"], "correlation", ""])
    return buffer.getvalue()


# ------------------------------------------------------------------ PDF (sin dependencias)


class _PDF:
    PAGE_W = 595
    PAGE_H = 842
    MARGIN = 48

    def __init__(self) -> None:
        self.pages: list[list[tuple[str, int, bool, str]]] = [[]]
        self.y = self.PAGE_H - self.MARGIN

    def _new_page(self) -> None:
        self.pages.append([])
        self.y = self.PAGE_H - self.MARGIN

    def _ensure(self, height: int) -> None:
        if self.y - height < self.MARGIN + 22:
            self._new_page()

    @staticmethod
    def _encode(text: str) -> str:
        return str(text).encode("cp1252", "replace").decode("cp1252")

    @staticmethod
    def _escape(text: str) -> str:
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def line(self, text: str, size: int = 10, bold: bool = False, color: str = "0 0 0") -> None:
        for raw in str(text).splitlines() or [""]:
            width = max(20, int((self.PAGE_W - 2 * self.MARGIN) / (size * 0.52)))
            chunks = [raw[i:i + width] for i in range(0, len(raw), width)] or [""]
            for chunk in chunks:
                self._ensure(size + 5)
                self.pages[-1].append((chunk, size, bold, color))
                self.y -= size + 5

    def heading(self, text: str) -> None:
        self._ensure(34)
        self.y -= 8
        self.line(text, 15, True, "0.10 0.46 0.71")
        self.line("", 4)

    def space(self, points: int) -> None:
        self.y -= points

    def build(self, title: str, subtitle: str) -> bytes:
        # Portada
        self.y = self.PAGE_H - 170
        self.line("OSINT", 26, True, "1.00 0.54 0.00")
        self.line("FSOCIETY HUNTER", 19, True, "0.00 0.66 1.00")
        self.line(APP_TAGLINE, 10, True, "0.00 0.66 1.00")
        self.space(20)
        self.line(title, 22, True, "0.05 0.10 0.18")
        self.line(subtitle, 13, False, "0.25 0.32 0.42")
        self.space(10)
        self.line(APP_MOTTO, 9, True, "0.40 0.50 0.62")
        self.space(18)
        self.line("Documento generado automáticamente. Requiere revisión humana.", 9, False, "0.35 0.40 0.48")
        self._new_page()

        page_objects: list[bytes] = []
        content_objects: list[bytes] = []
        for idx, page in enumerate(self.pages, start=1):
            ops = ["q 1 1 1 rg 0 0 595 842 re f Q"]
            y = self.PAGE_H - self.MARGIN
            for text, size, bold, color in page:
                safe = self._escape(self._encode(text))
                font = "F2" if bold else "F1"
                ops.append(f"{color} rg BT /{font} {size} Tf {self.MARGIN} {y} Td ({safe}) Tj ET")
                y -= size + 5
            # Footer
            footer = self._escape(f"{APP_NAME} · {title} · Página {idx}/{len(self.pages)}")
            ops.append(f"0.45 0.50 0.58 rg BT /F1 8 Tf {self.MARGIN} 28 Td ({footer}) Tj ET")
            content = "\n".join(ops).encode("cp1252", "replace")
            content_objects.append(content)

        objects: list[bytes] = []
        def obj(data: bytes) -> int:
            objects.append(data)
            return len(objects)

        catalog = obj(b"<< /Type /Catalog /Pages 2 0 R >>")
        pages_obj = obj(b"")  # placeholder
        font1 = obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        font2 = obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        page_ids = []
        for content in content_objects:
            cid = obj(f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream")
            pid = obj(
                f"<< /Type /Page /Parent {pages_obj} 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 {font1} 0 R /F2 {font2} 0 R >> >> /Contents {cid} 0 R >>".encode()
            )
            page_ids.append(pid)
        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[pages_obj - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode()

        out = io.BytesIO()
        out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for i, data in enumerate(objects, start=1):
            offsets.append(out.tell())
            out.write(f"{i} 0 obj\n".encode())
            out.write(data)
            out.write(b"\nendobj\n")
        xref = out.tell()
        out.write(f"xref\n0 {len(objects)+1}\n".encode())
        out.write(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            out.write(f"{offset:010d} 00000 n \n".encode())
        out.write(f"trailer\n<< /Size {len(objects)+1} /Root {catalog} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
        return out.getvalue()


def render_pdf(bundle: dict) -> bytes:
    pdf = _PDF()
    meta = bundle["meta"]
    pdf.heading("Resumen ejecutivo")
    pdf.line(bundle["summary"])
    pdf.heading("Objetivo")
    pdf.line(bundle["objective"])
    pdf.heading("Alcance")
    pdf.line(f"Entidades: {bundle['scope']['counts']['entities']} · Relaciones: {bundle['scope']['counts']['edges']} · Evidencias: {bundle['scope']['counts']['evidence']}")
    for root in bundle["scope"]["roots"][:20]:
        pdf.line(f"- {root['type']}: {root['value']}")
    pdf.heading("Metodología")
    for item in bundle["methodology"]:
        pdf.line(f"- {item}")
    pdf.heading("Fuentes")
    for row in bundle["sources"]["modules"][:40]:
        pdf.line(f"- {row.get('module')}: {row.get('status')} ({row.get('n')} ejecuciones)")
    pdf.heading("Evidencias")
    for item in bundle["evidence"][:60]:
        pdf.line(f"- [{item['id'][:8]}] {item['source']} · {item['method']} · {item['verification']} · confianza {item['confidence']:.2f}")
    pdf.heading("Correlaciones")
    for rel in bundle["correlations"][:60]:
        pdf.line(f"- {rel['src']} -> {rel['dst']} · {rel['type']} · {rel['confidence']:.2f} · {rel['status']}")
        pdf.line(f"  {rel['explanation']}")
    pdf.heading("Cronología")
    for event in bundle["timeline"]["events"][:80]:
        pdf.line(f"- {event['date_iso']} · {event['kind']} · {event['label']}")
    pdf.heading("Grafo y centralidad")
    for node in bundle["central_nodes"][:25]:
        pdf.line(f"- {node['label']} ({node['type']}) · grado {node['degree']} · centralidad {node['centrality']:.5f}")
    pdf.heading("Indicadores de confianza")
    for key, value in bundle["confidence"]["accounts"].items():
        pdf.line(f"- {key}: {value}")
    pdf.heading("Limitaciones")
    for item in bundle["limitations"]:
        pdf.line(f"- {item}")
    pdf.heading("Hipótesis")
    for hyp in bundle["hypotheses"][:20]:
        pdf.line(f"{hyp['id']}: {hyp['statement']}")
        pdf.line(f"  Estado: {hyp['status']} · Confianza: {hyp['confidence']:.2f}")
        pdf.line(f"  Apoyo: {', '.join(hyp.get('support') or []) or 'sin evidencia directa'}")
        pdf.line(f"  Contradicciones: {', '.join(hyp.get('contradictions') or []) or 'ninguna'}")
    pdf.heading("Conclusiones")
    pdf.line(bundle["conclusions"])
    pdf.heading("Anexos")
    pdf.line(bundle["annexes"]["policy"])
    return pdf.build(meta["report_title"], meta["case_name"])


# ------------------------------------------------------------------ API


def render_report(case_id: int, fmt: str = "html", report_type: str = "full") -> tuple[bytes, str, str]:
    fmt = (fmt or "html").lower()
    if fmt not in FORMATS:
        raise ValueError("Formato no válido")
    bundle = build_bundle(case_id, report_type)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", bundle["case"]["name"])[:50] or "caso"
    base = f"osint_{safe_name}_{report_type}"
    if fmt == "json":
        data = json.dumps(bundle, ensure_ascii=False, indent=2, default=str).encode("utf-8")
        return data, "application/json; charset=utf-8", f"{base}.json"
    if fmt == "md":
        return render_markdown(bundle).encode("utf-8"), "text/markdown; charset=utf-8", f"{base}.md"
    if fmt == "html":
        return render_html(bundle).encode("utf-8"), "text/html; charset=utf-8", f"{base}.html"
    if fmt == "csv":
        return render_csv(bundle).encode("utf-8"), "text/csv; charset=utf-8", f"{base}.csv"
    return render_pdf(bundle), "application/pdf", f"{base}.pdf"
