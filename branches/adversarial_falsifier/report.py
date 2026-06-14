"""report.py — Reportes del agente adversarial + estado para el mapa.

Salidas (re-ejecutable):
  reports/falsification_summary.json
  reports/falsification_table.csv
  reports/falsification_report.html
"""
from __future__ import annotations
import csv
import html
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

from .falsifier import FALSIFICATION_TESTS, falsify

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY = REPORTS / "falsification_summary.json"
CSV_OUT = REPORTS / "falsification_table.csv"
HTML_OUT = REPORTS / "falsification_report.html"

CSV_COLUMNS = ["gene", "falsification_verdict", "killed_by", "weakened_by",
               "surface_evidence", "apa_specificity", "cross_dataset_consistency"]

DISCLAIMER = (
    "Señal in silico. Agente ADVERSARIAL (red-team): intenta REFUTAR cada hipótesis "
    "con pruebas de falsación computacionales. 'SURVIVES-SCRUTINY' significa que no "
    "fue refutada in silico, NO que esté validada. NO valida para laboratorio; nunca "
    "asigna lab-ready. Reusa las señales por-gen del modelo APA; no cambia gates."
)


def _counts(cands: list[dict]) -> dict:
    c = Counter(r["falsification_verdict"] for r in cands)
    return {
        "generated": len(cands),
        "SURVIVES-SCRUTINY": c.get("SURVIVES-SCRUTINY", 0),
        "WEAKENED": c.get("WEAKENED", 0),
        "LIKELY-FALSE": c.get("LIKELY-FALSE", 0),
        "lab_ready": 0,
    }


def write_reports(result: Optional[dict] = None) -> dict:
    result = result or falsify()
    REPORTS.mkdir(parents=True, exist_ok=True)
    cands = result.get("candidates", [])
    counts = _counts(cands)
    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": DISCLAIMER,
        "available": result.get("available", False),
        "reason": result.get("reason", ""),
        "global_caveats": result.get("global_caveats", []),
        "tests_catalog": [{"test_id": t, "description": d, "resolved_by": r}
                          for (t, d, r) in FALSIFICATION_TESTS],
        "counts": counts,
        "candidates": cands,
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                       encoding="utf-8")
    with CSV_OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in cands:
            row = dict(r)
            row["killed_by"] = ", ".join(r.get("killed_by", []))
            row["weakened_by"] = ", ".join(r.get("weakened_by", []))
            w.writerow(row)
    HTML_OUT.write_text(_html(summary, counts, cands), encoding="utf-8")
    return {"summary": str(SUMMARY), "csv": str(CSV_OUT), "html": str(HTML_OUT),
            "counts": counts}


def _color(v: str) -> str:
    return {"LIKELY-FALSE": "#c0392b", "WEAKENED": "#d68910",
            "SURVIVES-SCRUTINY": "#1e8449"}.get(v, "#555")


def _html(summary: dict, counts: dict, cands: list[dict]) -> str:
    if not summary.get("available"):
        return ("<!doctype html><html><head><meta charset='utf-8'>"
                "<title>Adversarial Agent</title></head>"
                "<body style='font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:18px'>"
                "<h2>Agente adversarial — sin candidatos</h2>"
                f"<p style='color:#facc15'>{html.escape(DISCLAIMER)}</p>"
                f"<p>{html.escape(summary.get('reason',''))}</p></body></html>")
    rows = []
    for r in cands:
        killed = ", ".join(r.get("killed_by", [])) or "—"
        weak = ", ".join(r.get("weakened_by", [])) or "—"
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(r['gene']))}</td>"
            f"<td style='color:{_color(r['falsification_verdict'])};font-weight:bold'>{r['falsification_verdict']}</td>"
            f"<td>{html.escape(killed)}</td>"
            f"<td>{html.escape(weak)}</td>"
            f"<td>{html.escape(str(r.get('surface_evidence')))}</td>"
            f"<td>{html.escape(str(r.get('cross_dataset_consistency')))}</td>"
            "</tr>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Adversarial Agent</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:13px;text-align:left}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}</style></head><body>"
        "<h2>Agente adversarial (red-team) — intentar refutar</h2>"
        f"<p class='dis'>{html.escape(DISCLAIMER)}</p>"
        f"<p>SOBREVIVEN={counts['SURVIVES-SCRUTINY']} · DEBILITADAS={counts['WEAKENED']} "
        f"· PROBABLES-FALSAS={counts['LIKELY-FALSE']} · lab-ready=0</p>"
        "<table><tr><th>Gen</th><th>Veredicto</th><th>La mata</th><th>La debilita</th>"
        "<th>Superficie</th><th>Cross-dataset</th></tr>"
        + "".join(rows) + "</table></body></html>")


def build_branch_status() -> dict:
    """Bloque resumido para dynamic_map/status_builder. LEE el reporte cacheado."""
    if not SUMMARY.exists():
        return {
            "status": "NOT_STARTED",
            "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0, "excluded": 0},
            "readiness_score": 0.0, "best_candidate": None,
            "main_blocker": ("Agente adversarial aún no corrido. Ejecuta el paso "
                             "'Refutar hipótesis (red-team)'."),
            "next_action": "python -m branches.adversarial_falsifier",
        }
    try:
        data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"status": "NOT_STARTED", "candidate_counts": {"generated": 0,
                "primary": 0, "reserve": 0, "excluded": 0}, "readiness_score": 0.0,
                "best_candidate": None, "main_blocker": "reporte ilegible",
                "next_action": "re-correr el agente"}
    cands = data.get("candidates", [])
    counts = data.get("counts", {})
    if not data.get("available"):
        return {"status": "DATA_GAP",
                "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0, "excluded": 0},
                "readiness_score": 0.0, "best_candidate": None,
                "main_blocker": data.get("reason", "Sin candidatos validados"),
                "next_action": "Generar real_targets.csv / correr modelo APA primero."}
    survivors = [c for c in cands if c["falsification_verdict"] == "SURVIVES-SCRUTINY"]
    best = survivors[0]["gene"] if survivors else (cands[0]["gene"] if cands else None)
    n = max(1, counts.get("generated", 1))
    # readiness aquí = % que sobrevive al escrutinio (no lab-readiness).
    readiness = round(100.0 * counts.get("SURVIVES-SCRUTINY", 0) / n, 1)
    return {
        "status": "DATA_AVAILABLE",
        "candidate_counts": {"generated": counts.get("generated", 0), "primary": 0,
                             "reserve": counts.get("SURVIVES-SCRUTINY", 0)
                             + counts.get("WEAKENED", 0),
                             "excluded": counts.get("LIKELY-FALSE", 0)},
        "readiness_score": readiness,
        "best_candidate": best,
        "main_blocker": (
            f"{counts.get('LIKELY-FALSE', 0)} hipótesis refutadas in silico; "
            f"{counts.get('SURVIVES-SCRUTINY', 0)} sobreviven al escrutinio (NO "
            "validadas). Para cerrar pruebas pendientes: IHC superficie, contraste "
            "vs adrenal normal y 2do dataset independiente."),
        "next_action": (
            "Enfocar evidencia externa en las hipótesis que SOBREVIVEN; descartar "
            "primero las refutadas. Sobrevivir no es lab-ready."),
    }


def run_default() -> dict:
    return write_reports()
