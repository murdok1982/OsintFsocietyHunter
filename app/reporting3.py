"""Motor 15 — Intelligence Reporting 3.0.

Plantilla de 21 secciones, citas verificables, paquete reproducible y formatos
HTML/Markdown/JSON/CSV/PDF sin dependencias comerciales.
"""

from __future__ import annotations

import csv
import io
import json
import re
import time
from typing import Any

from . import cti, custody, doc_guard, entity_resolution, evaluation, geoint3, graph_intel, privacy, reasoning
from .agents import list_agents, runs as ai_runs
from .correlation import correlate
from .db import db
from .reports import _PDF, _h, _iso, build_bundle, render_csv as legacy_csv
from .source_registry import catalog, reliability, coverage_report
from .temporal_intel import contradictions, list_relations

SECTIONS = [
    "Portada",
    "Clasificación y finalidad",
    "Resumen ejecutivo",
    "Alcance",
    "Metodología",
    "Fuentes consultadas",
    "Cobertura de recopilación",
    "Entidades",
    "Relaciones",
    "Cronología",
    "GEOINT",
    "Inteligencia de infraestructura",
    "Hipótesis",
    "Evidencias de apoyo",
    "Evidencias contradictorias",
    "Evaluación de confianza",
    "Limitaciones",
    "Riesgos de sesgo",
    "Conclusiones",
    "Próximos pasos",
    "Anexos y cadena de custodia",
]


def build(case_id: int, *, actor: str = "local-analyst") -> dict:
    base = build_bundle(case_id)
    policy = privacy.get_policy(case_id)
    candidates = entity_resolution.list_candidates(case_id, limit=100)
    hypotheses = reasoning.list_hypotheses(case_id)
    geo = geoint3.export(case_id, max_precision="city", pseudonymize=False)
    graph = graph_intel.analyze(case_id)
    indicators = cti.list_indicators(case_id)
    temporal = list_relations(case_id, limit=200)
    documents = doc_guard.list_documents(case_id, limit=100)
    checkpoints = custody.list_checkpoints(case_id)
    chain = custody.verify_chain(case_id)
    access = custody.access_log(case_id, limit=50)
    agents = ai_runs(case_id, limit=30)
    source_states = catalog()
    report = {
        **base,
        "format": "ofh-intelligence-report/3.0",
        "sections": SECTIONS,
        "classification": {
            "tlp": "AMBER",
            "purpose": policy.get("purpose") or "No declarada",
            "legal_basis": policy.get("legal_basis") or "No declarada",
            "sensitivity": policy.get("sensitivity", "unknown"),
            "review_status": policy.get("review_status", "pending"),
            "note": "Informe local; no debe distribuirse fuera del alcance autorizado",
        },
        "sources_3": {
            "catalog": [{k: a[k] for k in ("id", "title", "category", "state", "state_reason")}
                        for a in source_states],
            "states": {},
            "reliability": [],
            "coverage": coverage_report(case_id, [a["id"] for a in source_states]),
        },
        "entity_resolution": {
            "candidates": candidates,
            "stats": entity_resolution.stats(case_id),
            "policy": "Ningún candidato confirma identidad sin revisión humana",
        },
        "graph_intel": {
            "counts": graph["counts"],
            "communities": graph["communities"],
            "pagerank": graph["pagerank"],
            "betweenness": graph["betweenness"],
            "anomalies": graph["anomalies"],
            "weak_relationships": graph["weak_relationships"],
            "note": graph["note"],
        },
        "temporal": {
            "relations": temporal,
            "contradictions": contradictions(case_id),
            "policy": "event_time, published_at y observed_at se mantienen separados",
        },
        "geoint_3": geo,
        "infrastructure": {
            "snapshots": __import__("app.infra_intel", fromlist=["snapshot_history"]).snapshot_history(case_id),
            "note": "Las consultas de infraestructura requieren acción explícita del analista",
        },
        "cti": {
            "indicators": indicators,
            "summary": cti.summary(case_id),
            "mitre": cti.mitre_mapping([label for item in indicators for label in item.get("labels", [])]),
        },
        "documents": documents,
        "hypotheses_3": hypotheses,
        "confidence_model": {
            "kind": "heuristic",
            "note": "Las confianzas son heurísticas explicadas; no son probabilidades calibradas salvo que el "
                    "laboratorio de evaluación indique lo contrario",
            "evaluation": evaluation.history(limit=5),
        },
        "bias_risks": _bias_risks(hypotheses, candidates, source_states),
        "next_steps": reasoning.next_steps(case_id),
        "custody": {
            "checkpoints": checkpoints,
            "chain": chain,
            "access_log": access,
            "signing": custody.signing_status(),
        },
        "ai_runs": agents,
        "agents": [{"id": a["id"], "name": a["name"], "budget_tokens": a["budget_tokens"]} for a in list_agents()],
        "reproducibility": {
            "case_id": case_id,
            "generated_at": time.time(),
            "schema_version": db.schema_version(),
            "database_path": str(db.path),
            "packages": ["evidence-package", "case-json", "report-html"],
            "note": "El paquete de evidencias incluye manifiesto y firma; el informe no sustituye la evidencia original",
        },
    }
    for state in source_states:
        key = state["state"]
        report["sources_3"]["states"][key] = report["sources_3"]["states"].get(key, 0) + 1
    for source in source_states[:25]:
        report["sources_3"]["reliability"].append(reliability(source["id"]))
    return report


def _bias_risks(hypotheses: list[dict], candidates: list[dict], sources: list[dict]) -> list[dict]:
    risks = []
    dependent = [h for h in hypotheses if any("dependencia" in b.lower() for b in h.get("biases", []))]
    if dependent:
        risks.append({"risk": "Dependencia de fuente única", "count": len(dependent),
                      "mitigation": "Buscar corroboración independiente antes de concluir"})
    homonyms = [c for c in candidates if (c.get("features") or {}).get("homonym_risk")]
    if homonyms:
        risks.append({"risk": "Homónimos", "count": len(homonyms),
                      "mitigation": "No confirmar identidad por alias; exigir identificador fuerte o revisión humana"})
    not_run = [s for s in sources if s["state"] in {"NOT_CONFIGURED", "NOT_CHECKED"}]
    if not_run:
        risks.append({"risk": "Cobertura incompleta", "count": len(not_run),
                      "mitigation": "Documentar fuentes no consultadas y sus límites"})
    if not risks:
        risks.append({"risk": "Sin riesgos destacados detectados", "count": 0,
                      "mitigation": "Mantener revisión humana"})
    return risks


def render_markdown(report: dict) -> str:
    meta = report["meta"]
    lines = [
        f"# {meta['report_title']}", "",
        f"**Caso:** {report['case']['name']}  ",
        f"**Generado:** {_iso(meta['generated_at'])}  ",
        f"**Clasificación:** {report['classification']['tlp']} · {report['classification']['sensitivity']}  ",
        f"**Finalidad:** {report['classification']['purpose']}", "",
        "## 1. Resumen ejecutivo", "", report["summary"], "",
        "## 2. Alcance", "",
        f"Entidades: {report['scope']['counts']['entities']} · Relaciones: {report['scope']['counts']['edges']} · "
        f"Evidencias: {report['scope']['counts']['evidence']}", "",
        "## 3. Metodología", "",
        *[f"- {m}" for m in report["methodology"]], "",
        "## 4. Fuentes consultadas", "",
        *[f"- {s['title']} (`{s['id']}`): {s['state']} — {s['state_reason']}" for s in report["sources_3"]["catalog"]],
        "",
        "## 5. Cobertura de recopilación", "",
        f"- Solicitadas: {report['sources_3']['coverage']['requested']}",
        f"- Completadas: {report['sources_3']['coverage']['completed']}",
        f"- Cobertura: {report['sources_3']['coverage']['coverage']:.0%}",
        "",
        "## 6. Entidades", "",
        *[f"- `{e['type']}` {e['value']}" for e in report["graph"]["entities"][:100]], "",
        "## 7. Relaciones", "",
        *[f"- {r['src']} → {r['dst']} · {r['type']} · confianza {r['confidence']:.2f} · {r['status']}"
          for r in report["correlations"][:100]], "",
        "## 8. Cronología", "",
        *[f"- {e['date_iso']} · {e['kind']} · {e['label']}" for e in report["timeline"]["events"][:100]], "",
        "## 9. GEOINT", "",
        f"- Puntos: {report['geoint_3']['metadata']['count']} (precisión máxima: {report['geoint_3']['metadata']['max_precision']})",
        f"- Política: {report['geoint_3']['metadata']['policy'][0]}", "",
        "## 10. Inteligencia de infraestructura", "",
        f"- Snapshots registrados: {len(report['infrastructure']['snapshots'])}",
        *[f"- IOC `{i['type']}` {i['value']} · TLP:{i['tlp']} · {i['lifecycle']}"
          for i in report["cti"]["indicators"][:50]], "",
        "## 11. Hipótesis", "",
        *[f"- **{h['statement']}**  \n  Estado: {h['status']} · Confianza heurística: {h['confidence']:.2f}  \n  "
          f"Apoyo: {', '.join(e['id'][:8] for e in h['support']) or 'sin evidencia directa'}  \n  "
          f"Refutación: {', '.join(e['id'][:8] for e in h['contradict']) or 'ninguna'}"
          for h in report["hypotheses_3"][:50]], "",
        "## 12. Confianza y limitaciones", "",
        f"- Modelo: {report['confidence_model']['note']}",
        *[f"- {item}" for item in report["limitations"]], "",
        "## 13. Riesgos de sesgo", "",
        *[f"- {r['risk']}: {r['count']} — {r['mitigation']}" for r in report["bias_risks"]], "",
        "## 14. Conclusiones", "", report["conclusions"], "",
        "## 15. Próximos pasos", "", *[f"- {s}" for s in report["next_steps"]], "",
        "## 16. Anexos y cadena de custodia", "",
        f"- Checkpoints: {len(report['custody']['checkpoints'])} · cadena válida: "
        f"{report['custody']['chain']['ok']} · firma: {report['custody']['signing']['algorithm']}",
        f"- Advertencia: un hash correcto no prueba la veracidad de la fuente.",
    ]
    return "\n".join(lines)


def render_html(report: dict) -> str:
    meta = report["meta"]

    def table(headers: list[str], rows: list[list[str]]) -> str:
        head = "".join(f"<th>{_h(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    source_rows = [[_h(s["title"]), f"<code>{_h(s['id'])}</code>", _h(s["state"]), _h(s["state_reason"])]
                   for s in report["sources_3"]["catalog"]]
    relation_rows = [[_h(r["src"]), _h(r["dst"]), _h(r["type"]), f"{r['confidence']:.2f}", _h(r["status"])]
                     for r in report["correlations"][:200]]
    hypothesis_rows = []
    for h in report["hypotheses_3"][:100]:
        support = ", ".join(f'<code>{_h(e["id"][:8])}</code>' for e in h["support"]) or "ninguna"
        contradict = ", ".join(f'<code>{_h(e["id"][:8])}</code>' for e in h["contradict"]) or "ninguna"
        hypothesis_rows.append([_h(h["statement"]), _h(h["status"]), f"{h['confidence']:.2f}", support, contradict])
    ioc_rows = [[_h(i["type"]), f"<code>{_h(i['value'])}</code>", _h(i["tlp"]), _h(i["lifecycle"]),
                 f"{i['confidence']:.2f}"] for i in report["cti"]["indicators"][:200]]
    sections = []
    sections.append(f"<h2>Resumen ejecutivo</h2><p>{_h(report['summary'])}</p>")
    sections.append("<h2>Clasificación y finalidad</h2>" + table(
        ["Campo", "Valor"],
        [[_h(k), _h(v)] for k, v in report["classification"].items() if k != "note"]))
    sections.append(f"<h2>Alcance</h2><p>Entidades {report['scope']['counts']['entities']} · "
                    f"Relaciones {report['scope']['counts']['edges']} · Evidencias {report['scope']['counts']['evidence']}</p>")
    sections.append("<h2>Metodología</h2><ul>" + "".join(f"<li>{_h(m)}</li>" for m in report["methodology"]) + "</ul>")
    sections.append("<h2>Fuentes consultadas</h2>" + table(["Fuente", "ID", "Estado", "Motivo"], source_rows))
    sections.append("<h2>Cobertura</h2><p>Cobertura declarada: "
                    f"{report['sources_3']['coverage']['coverage']:.0%} de las fuentes solicitadas.</p>")
    sections.append("<h2>Entidades</h2>" + table(
        ["Tipo", "Valor"], [[_h(e["type"]), _h(e["value"])] for e in report["graph"]["entities"][:300]]))
    sections.append("<h2>Relaciones</h2>" + table(["Origen", "Destino", "Tipo", "Confianza", "Estado"], relation_rows))
    sections.append("<h2>Cronología</h2>" + table(
        ["Fecha", "Tipo", "Evento"],
        [[_h(e["date_iso"]), _h(e["kind"]), _h(e["label"])] for e in report["timeline"]["events"][:300]]))
    sections.append("<h2>GEOINT</h2><p>"
                    f"{report['geoint_3']['metadata']['count']} puntos; precisión máxima "
                    f"{_h(report['geoint_3']['metadata']['max_precision'])}. "
                    f"{_h(report['geoint_3']['metadata']['policy'][0])}</p>")
    sections.append("<h2>Inteligencia de infraestructura y CTI</h2>" + table(
        ["Tipo", "Valor", "TLP", "Ciclo", "Confianza"], ioc_rows))
    sections.append("<h2>Hipótesis</h2>" + table(
        ["Hipótesis", "Estado", "Confianza", "Apoyo", "Refutación"], hypothesis_rows))
    sections.append("<h2>Evidencias de apoyo y contradictorias</h2>" + table(
        ["ID", "Fuente", "Método", "Verificación", "Confianza"],
        [[f"<code>{_h(e['id'][:8])}</code>", _h(e["source"]), _h(e["method"]), _h(e["verification"]),
          f"{e['confidence']:.2f}"] for e in report["evidence"][:300]]))
    sections.append("<h2>Riesgos de sesgo</h2>" + table(
        ["Riesgo", "Casos", "Mitigación"],
        [[_h(r["risk"]), str(r["count"]), _h(r["mitigation"])] for r in report["bias_risks"]]))
    sections.append("<h2>Limitaciones</h2><ul>" + "".join(f"<li>{_h(x)}</li>" for x in report["limitations"]) + "</ul>")
    sections.append(f"<h2>Conclusiones</h2><p>{_h(report['conclusions'])}</p>")
    sections.append("<h2>Próximos pasos</h2><ul>" + "".join(f"<li>{_h(s)}</li>" for s in report["next_steps"]) + "</ul>")
    sections.append("<h2>Anexos y cadena de custodia</h2><p>"
                    f"Checkpoints: {len(report['custody']['checkpoints'])} · "
                    f"cadena válida: {report['custody']['chain']['ok']} · "
                    f"firma: {_h(report['custody']['signing']['algorithm'])}. "
                    "Un hash correcto no prueba la veracidad de la fuente.</p>")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_h(meta['report_title'])} — {_h(report['case']['name'])}</title>
<style>
body{{font:14px/1.6 system-ui,Segoe UI,sans-serif;background:#080D16;color:#EAF1FA;margin:0;padding:32px}}
main{{max-width:1100px;margin:auto}}h1{{color:#FF8A00}}h2{{color:#00A8FF;border-bottom:1px solid #25374B;padding-bottom:6px;margin-top:32px}}
table{{width:100%;border-collapse:collapse;margin:10px 0;font-size:12px}}
th,td{{border:1px solid #25374B;padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:#172437}}code{{color:#FFC857}}.meta{{color:#9AAAC0}}
@media(max-width:640px){{body{{padding:14px}}table{{font-size:11px}}}}
</style></head><body><main>
<h1>{_h(meta['report_title'])}</h1>
<p class="meta">Caso: {_h(report['case']['name'])} · Generado: {_h(_iso(meta['generated_at']))} ·
TLP: {_h(report['classification']['tlp'])} · Sensibilidad: {_h(report['classification']['sensitivity'])}</p>
{''.join(sections)}
</main></body></html>"""


def render_pdf(report: dict) -> bytes:
    pdf = _PDF()
    pdf.heading("Resumen ejecutivo")
    pdf.line(report["summary"])
    pdf.heading("Clasificación y finalidad")
    pdf.line(f"TLP: {report['classification']['tlp']} · Sensibilidad: {report['classification']['sensitivity']}")
    pdf.line(f"Finalidad: {report['classification']['purpose']}")
    pdf.heading("Alcance")
    pdf.line(f"Entidades: {report['scope']['counts']['entities']} · Relaciones: {report['scope']['counts']['edges']} · "
             f"Evidencias: {report['scope']['counts']['evidence']}")
    pdf.heading("Metodología")
    for item in report["methodology"]:
        pdf.line(f"- {item}")
    pdf.heading("Fuentes consultadas")
    for source in report["sources_3"]["catalog"][:40]:
        pdf.line(f"- {source['title']}: {source['state']} ({source['state_reason']})")
    pdf.heading("Relaciones")
    for rel in report["correlations"][:60]:
        pdf.line(f"- {rel['src']} -> {rel['dst']} · {rel['type']} · {rel['confidence']:.2f}")
    pdf.heading("Cronología")
    for event in report["timeline"]["events"][:80]:
        pdf.line(f"- {event['date_iso']} · {event['kind']} · {event['label']}")
    pdf.heading("GEOINT")
    pdf.line(f"{report['geoint_3']['metadata']['count']} puntos; precisión máxima "
             f"{report['geoint_3']['metadata']['max_precision']}")
    pdf.heading("Hipótesis")
    for hyp in report["hypotheses_3"][:25]:
        pdf.line(f"{hyp['id'][:8]}: {hyp['statement']}")
        pdf.line(f"  Estado: {hyp['status']} · Confianza heurística: {hyp['confidence']:.2f}")
    pdf.heading("Riesgos de sesgo")
    for risk in report["bias_risks"]:
        pdf.line(f"- {risk['risk']}: {risk['count']} — {risk['mitigation']}")
    pdf.heading("Limitaciones")
    for item in report["limitations"]:
        pdf.line(f"- {item}")
    pdf.heading("Conclusiones")
    pdf.line(report["conclusions"])
    pdf.heading("Próximos pasos")
    for step in report["next_steps"]:
        pdf.line(f"- {step}")
    pdf.heading("Anexos y cadena de custodia")
    pdf.line(f"Checkpoints: {len(report['custody']['checkpoints'])} · cadena válida: "
             f"{report['custody']['chain']['ok']} · firma: {report['custody']['signing']['algorithm']}")
    return pdf.build(report["meta"]["report_title"], report["case"]["name"])


def render_csv(report: dict) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(["section", "type", "id", "value", "confidence", "status"])
    for entity in report["graph"]["entities"][:5000]:
        writer.writerow(["entities", entity["type"], entity["id"], entity["value"], "", ""])
    for rel in report["correlations"][:5000]:
        writer.writerow(["relations", rel["type"], rel["id"], f"{rel['src']}->{rel['dst']}",
                         rel["confidence"], rel["status"]])
    for ev in report["evidence"][:5000]:
        writer.writerow(["evidence", ev["method"], ev["id"], ev["source"], ev["confidence"], ev["verification"]])
    for ioc in report["cti"]["indicators"][:5000]:
        writer.writerow(["cti", ioc["type"], ioc["id"], ioc["value"], ioc["confidence"], ioc["lifecycle"]])
    for hyp in report["hypotheses_3"][:1000]:
        writer.writerow(["hypotheses", "hypothesis", hyp["id"], hyp["statement"], hyp["confidence"], hyp["status"]])
    return buffer.getvalue()


def render(case_id: int, fmt: str = "html") -> tuple[bytes, str, str]:
    fmt = (fmt or "html").lower()
    if fmt not in {"html", "md", "json", "csv", "pdf"}:
        raise ValueError("Formato no válido")
    report = build(case_id)
    case_name = re.sub(r"[^A-Za-z0-9._-]+", "_", report["case"]["name"])[:50] or "caso"
    base = f"osint3_{case_name}"
    if fmt == "json":
        return (json.dumps(report, ensure_ascii=False, indent=2, default=str).encode("utf-8"),
                "application/json; charset=utf-8", f"{base}.json")
    if fmt == "md":
        return render_markdown(report).encode("utf-8"), "text/markdown; charset=utf-8", f"{base}.md"
    if fmt == "html":
        return render_html(report).encode("utf-8"), "text/html; charset=utf-8", f"{base}.html"
    if fmt == "csv":
        return render_csv(report).encode("utf-8"), "text/csv; charset=utf-8", f"{base}.csv"
    return render_pdf(report), "application/pdf", f"{base}.pdf"
