import csv
import io
import json


REQUIRED = ("Resumen ejecutivo", "Metodología", "Evidencias", "Limitaciones", "Hipótesis", "Conclusiones")


def _case_with_content(client, auth, case):
    entity = client.post(
        f"/api/cases/{case['id']}/entities",
        json={"value": "<script>alert(1)</script>", "type": "username"},
        headers=auth,
    )
    assert entity.status_code == 200
    client.post(
        f"/api/cases/{case['id']}/evidence",
        json={
            "source": "Fuente <b>hostil</b>",
            "method": "manual",
            "content": "<img src=x onerror=alert(1)> =1+1",
            "notes": "contenido con <script>",
            "confidence": 0.5,
        },
        headers=auth,
    )
    return case


def test_all_report_formats(client, auth, case):
    _case_with_content(client, auth, case)
    json_report = client.get(f"/api/cases/{case['id']}/report?format=json&type=full")
    assert json_report.status_code == 200
    bundle = json.loads(json_report.content)
    for key in ("summary", "objective", "scope", "methodology", "sources", "evidence", "correlations", "timeline",
                "graph", "confidence", "limitations", "hypotheses", "conclusions", "annexes"):
        assert key in bundle
    assert bundle["meta"]["platform"].startswith("OsintFsocietyHunter")

    html_report = client.get(f"/api/cases/{case['id']}/report?format=html")
    assert html_report.status_code == 200
    text = html_report.text
    for section in REQUIRED:
        assert section in text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in text
    assert "<img src=x onerror=alert(1)>" not in text
    assert "onerror=alert(1)" not in text

    md_report = client.get(f"/api/cases/{case['id']}/report?format=md")
    assert md_report.status_code == 200
    assert md_report.text.startswith("# ")
    for section in ("Metodología", "Evidencias", "Limitaciones", "Hipótesis", "Conclusiones"):
        assert section in md_report.text

    csv_report = client.get(f"/api/cases/{case['id']}/report?format=csv")
    assert csv_report.status_code == 200
    rows = list(csv.reader(io.StringIO(csv_report.text)))
    assert rows[0][0] == "section"
    sections = {row[0] for row in rows[1:]}
    assert {"meta", "summary", "evidence", "correlation", "timeline", "hypothesis"} <= sections
    assert any("<b>hostil" in cell for row in rows for cell in row)

    pdf_report = client.get(f"/api/cases/{case['id']}/report?format=pdf")
    assert pdf_report.status_code == 200
    assert pdf_report.content.startswith(b"%PDF-")
    assert b"%%EOF" in pdf_report.content
    assert b"FSOCIETY HUNTER" in pdf_report.content
    assert len(pdf_report.content) > 5000


def test_report_type_and_validation(client, case):
    assert client.get(f"/api/cases/{case['id']}/report?format=geoint").status_code == 422
    assert client.get(f"/api/cases/{case['id']}/report?type=invented").status_code == 422
    types = client.get("/api/reports/types").json()
    assert len(types["types"]) == 10
    assert set(types["formats"]) == {"json", "md", "html", "csv", "pdf"}
