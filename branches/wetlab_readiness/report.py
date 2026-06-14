"""report.py — Reportes del agente de preparación pre-wet-lab + estado para el mapa.

Salidas (re-ejecutable):
  reports/readiness_summary.json
  reports/readiness_scorecards.csv
  reports/readiness_report.html
"""
from __future__ import annotations
import csv
import html
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

from .readiness import triage

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY = REPORTS / "readiness_summary.json"
CSV_OUT = REPORTS / "readiness_scorecards.csv"
HTML_OUT = REPORTS / "readiness_report.html"

CSV_COLUMNS = ["gene", "lead_priority_tier", "lead_priority_score",
               "readiness_verdict", "axis_linkage_score", "incoming_verdict",
               "cheapest_first_question", "suggested_reviewer", "evidence_missing"]

DISCLAIMER = (
    "Señal in silico. Agente de TRIAGE pre-wet-lab: ordena qué evidencia EXTERNA "
    "falta por hipótesis para no gastar una oportunidad experimental cara en el "
    "candidato equivocado. El veredicto NUNCA es 'READY'; máximo "
    "'NEEDS-EXTERNAL-EVIDENCE'. Define la PREGUNTA, no el protocolo (sin dosis, sin "
    "síntesis, sin pasos de laboratorio). No valida ni asigna lab-ready."
)


def _counts(cands: list[dict]) -> dict:
    c = Counter(r["readiness_verdict"] for r in cands)
    t = Counter(r.get("lead_priority_tier") for r in cands)
    return {
        "generated": len(cands),
        "NEEDS-EXTERNAL-EVIDENCE": c.get("NEEDS-EXTERNAL-EVIDENCE", 0),
        "WEAK-DEFER": c.get("WEAK-DEFER", 0),
        "LEAD-FOR-REVIEW": t.get("LEAD-FOR-REVIEW", 0),
        "WATCH": t.get("WATCH", 0),
        "DEFER": t.get("DEFER", 0),
        "lab_ready": 0,
    }


def write_reports(result: Optional[dict] = None) -> dict:
    result = result or triage()
    REPORTS.mkdir(parents=True, exist_ok=True)
    cands = result.get("candidates", [])
    counts = _counts(cands)
    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": DISCLAIMER,
        "available": result.get("available", False),
        "reason": result.get("reason", ""),
        "global_caveats": result.get("global_caveats", []),
        "external_evidence_catalog": result.get("external_evidence_catalog", {}),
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
            row["evidence_missing"] = " | ".join(r.get("evidence_missing", []))
            w.writerow(row)
    HTML_OUT.write_text(_html(summary, counts, cands), encoding="utf-8")
    return {"summary": str(SUMMARY), "csv": str(CSV_OUT), "html": str(HTML_OUT),
            "counts": counts}


def _color(v: str) -> str:
    return {"WEAK-DEFER": "#7f8c8d",
            "NEEDS-EXTERNAL-EVIDENCE": "#d68910"}.get(v, "#555")


def _html(summary: dict, counts: dict, cands: list[dict]) -> str:
    if not summary.get("available"):
        return ("<!doctype html><html><head><meta charset='utf-8'>"
                "<title>Wet-lab Readiness Agent</title></head>"
                "<body style='font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:18px'>"
                "<h2>Agente de preparación pre-wet-lab — sin candidatos</h2>"
                f"<p style='color:#facc15'>{html.escape(DISCLAIMER)}</p>"
                f"<p>{html.escape(summary.get('reason',''))}</p></body></html>")
    rows = []
    for r in cands:
        miss = " | ".join(r.get("evidence_missing", []))
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(r['gene']))}</td>"
            f"<td style='color:{_tier_color(r.get('lead_priority_tier'))};font-weight:bold'>{r.get('lead_priority_tier')}</td>"
            f"<td><b>{r.get('lead_priority_score')}</b></td>"
            f"<td>{r.get('axis_linkage_score')}</td>"
            f"<td style='color:{_color(r['readiness_verdict'])}'>{r['readiness_verdict']}</td>"
            f"<td>{html.escape(str(r['cheapest_first_question']))}</td>"
            f"<td>{html.escape(str(r['suggested_reviewer']))}</td>"
            f"<td>{html.escape(miss)}</td>"
            "</tr>")
    caveats = summary.get("global_caveats", [])
    caveat_html = ""
    if caveats:
        caveat_html = ("<div style='background:#1f2937;border:1px solid #f59e0b;"
                       "padding:10px;margin:12px 0;border-radius:6px'>"
                       "<b>Caveat GLOBAL (afecta a todos por igual, no cambia el "
                       "ranking relativo):</b><br>" + html.escape(" · ".join(caveats))
                       + "</div>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Wet-lab Readiness Agent</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:12px;text-align:left;vertical-align:top}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}</style></head><body>"
        "<h2>Agente de preparación pre-wet-lab — prioridad para revisión experta</h2>"
        f"<p class='dis'>{html.escape(DISCLAIMER)}</p>"
        f"<p>LEAD-FOR-REVIEW={counts.get('LEAD-FOR-REVIEW',0)} · WATCH={counts.get('WATCH',0)} "
        f"· DEFER={counts.get('DEFER',0)} · lab-ready=0</p>"
        + caveat_html +
        "<table><tr><th>Gen</th><th>Prioridad</th><th>Lead score</th>"
        "<th>Co-expr (eje)</th><th>Refutación</th>"
        "<th>Pregunta más barata primero</th><th>Revisor sugerido</th>"
        "<th>Evidencia externa faltante</th></tr>"
        + "".join(rows) + "</table>"
        "<p class='dis'>Lead score = prioridad para REVISIÓN EXPERTA (evidencia a "
        "favor × supervivencia a la refutación), NO probabilidad de éxito ni "
        "lab-readiness.</p></body></html>")


def _tier_color(tier: str) -> str:
    return {"LEAD-FOR-REVIEW": "#1e8449", "WATCH": "#d68910",
            "DEFER": "#7f8c8d"}.get(tier, "#555")


def build_branch_status() -> dict:
    """Bloque resumido para dynamic_map/status_builder. LEE el reporte cacheado."""
    if not SUMMARY.exists():
        return {
            "status": "NOT_STARTED",
            "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0, "excluded": 0},
            "readiness_score": 0.0, "best_candidate": None,
            "main_blocker": ("Agente de preparación pre-wet-lab aún no corrido. "
                             "Ejecuta el paso 'Triage pre-wet-lab'."),
            "next_action": "python -m branches.wetlab_readiness",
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
                "main_blocker": data.get("reason", "Sin candidatos para triage"),
                "next_action": "Correr modelo APA + agente adversarial primero."}
    # Ordenado por prioridad: el primero es el lead para revision.
    best = cands[0]["gene"] if cands else None
    top = cands[0].get("lead_priority_score", 0.0) if cands else 0.0
    leads = counts.get("LEAD-FOR-REVIEW", 0)
    watch = counts.get("WATCH", 0)
    return {
        "status": "DATA_AVAILABLE",
        "candidate_counts": {"generated": counts.get("generated", 0), "primary": 0,
                             "reserve": leads + watch,
                             "excluded": counts.get("DEFER", 0)},
        "readiness_score": float(top),
        "best_candidate": best,
        "main_blocker": (
            f"Lista corta priorizada: {leads} lead(s) + {watch} en watch para "
            "revisión experta. Ninguna es lab-ready (por diseño). El paso siguiente "
            "NO es más cómputo: es evidencia EXTERNA en orden de costo creciente "
            "(2do dataset → contraste vs adrenal normal → IHC superficie → MS)."),
        "next_action": (
            "Llevar al experto la 'pregunta más barata primero' del lead "
            "(mayor lead_priority_score); NO declarar validado."),
    }


def run_default() -> dict:
    return write_reports()
