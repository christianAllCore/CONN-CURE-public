"""report.py — Reportes del modelo predictivo APA + estado para el mapa.

Salidas (re-ejecutable):
  reports/apa_model_summary.json
  reports/apa_model_candidate_validation.csv
  reports/apa_model_report.html
"""
from __future__ import annotations
import csv
import html
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

from .validate import validate_candidates

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY = REPORTS / "apa_model_summary.json"
CSV_OUT = REPORTS / "apa_model_candidate_validation.csv"
HTML_OUT = REPORTS / "apa_model_report.html"

CSV_COLUMNS = [
    "gene", "final_status", "candidate_validation_score", "apa_specificity",
    "model_coef", "model_importance", "normal_adrenal_penalty",
    "whole_body_offtarget_penalty", "surface_evidence",
    "cross_dataset_consistency", "why_status", "next_evidence_needed",
]

DISCLAIMER = (
    "Señal in silico. Capa de RE-RANKING computacional (modelo transparente "
    "APA vs adrenal normal, GSE64957, regresión logística regularizada, "
    "leave-one-patient-out CV). NO valida para laboratorio; el estado máximo es "
    "GREEN_COMPUTATIONAL / EXPERT_REVIEW_READY. No cambia gates ni asigna lab-ready."
)


def analyze() -> dict:
    return validate_candidates()


def _counts(cands: list[dict]) -> dict:
    c = Counter(r["final_status"] for r in cands)
    return {
        "generated": len(cands),
        "RED": c.get("RED", 0),
        "AMBER-HYPOTHESIS": c.get("AMBER-HYPOTHESIS", 0),
        "GREEN-COMPUTATIONAL": c.get("GREEN-COMPUTATIONAL", 0),
        "EXPERT-REVIEW-READY": c.get("EXPERT-REVIEW-READY", 0),
        "lab_ready": 0,
    }


def write_reports(result: Optional[dict] = None) -> dict:
    result = result or analyze()
    REPORTS.mkdir(parents=True, exist_ok=True)
    model = result["model"]
    cands = result["candidates"]
    counts = _counts(cands)
    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": DISCLAIMER,
        "model": model,
        "counts": counts,
        "candidates": cands,
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                       encoding="utf-8")
    with CSV_OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in cands:
            w.writerow(r)
    HTML_OUT.write_text(_html(model, counts, cands), encoding="utf-8")
    return {"summary": str(SUMMARY), "csv": str(CSV_OUT), "html": str(HTML_OUT),
            "counts": counts}


def _color(status: str) -> str:
    return {"RED": "#c0392b", "AMBER-HYPOTHESIS": "#d68910",
            "GREEN-COMPUTATIONAL": "#1e8449",
            "EXPERT-REVIEW-READY": "#2471a3"}.get(status, "#555")


def _html(model: dict, counts: dict, cands: list[dict]) -> str:
    auc = model.get("cv_auc")
    head = (f"AUC CV (leave-one-patient-out): {auc:.3f} · "
            if isinstance(auc, (int, float)) else "modelo no disponible · ")
    rows = []
    for r in cands:
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['gene'])}</td>"
            f"<td style='color:{_color(r['final_status'])};font-weight:bold'>{r['final_status']}</td>"
            f"<td>{r['candidate_validation_score']}</td>"
            f"<td>{r['apa_specificity']}</td>"
            f"<td>{r['model_coef']}</td>"
            f"<td>{r['normal_adrenal_penalty']}</td>"
            f"<td>{r['whole_body_offtarget_penalty']}</td>"
            f"<td>{r['surface_evidence']}</td>"
            f"<td>{html.escape(r['next_evidence_needed'])}</td>"
            "</tr>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>APA Predictive Model</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:13px;text-align:left}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}</style></head><body>"
        "<h2>APA Predictive Model — re-ranking computacional</h2>"
        f"<p class='dis'>{html.escape(DISCLAIMER)}</p>"
        f"<p>{head}APA={model.get('n_apa')} vs normal(ZG/ZF)={model.get('n_normal')} "
        f"· pacientes={model.get('n_patients')} · "
        f"RED={counts['RED']} AMBER={counts['AMBER-HYPOTHESIS']} "
        f"GREEN_COMP={counts['GREEN-COMPUTATIONAL']} EXPERT={counts['EXPERT-REVIEW-READY']} "
        f"· lab-ready=0</p>"
        "<table><tr><th>Gen</th><th>Estado</th><th>Score</th><th>APA spec.</th>"
        "<th>coef</th><th>penal. adrenal normal</th><th>off-target</th>"
        "<th>superficie</th><th>Siguiente evidencia</th></tr>"
        + "".join(rows) + "</table></body></html>")


def build_branch_status() -> dict:
    """Bloque resumido para dynamic_map/status_builder.

    LEE el reporte cacheado (rapido): NO re-entrena en cada refresh del mapa.
    El entrenamiento ocurre al correr `python -m branches.apa_predictive_model`.
    """
    if not SUMMARY.exists():
        return {
            "status": "NOT_STARTED",
            "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0, "excluded": 0},
            "readiness_score": 0.0, "best_candidate": None,
            "main_blocker": ("Modelo predictivo APA aun no corrido. Ejecuta el paso "
                             "'Re-ranking predictivo APA (modelo)'."),
            "next_action": "python -m branches.apa_predictive_model",
        }
    try:
        data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"status": "NOT_STARTED", "candidate_counts": {"generated": 0,
                "primary": 0, "reserve": 0, "excluded": 0}, "readiness_score": 0.0,
                "best_candidate": None, "main_blocker": "reporte ilegible",
                "next_action": "re-correr el modelo"}
    cands = data.get("candidates", [])
    counts = data.get("counts", {})
    model = data.get("model", {})
    best = cands[0]["gene"] if cands else None
    reserve = (counts["GREEN-COMPUTATIONAL"] + counts["EXPERT-REVIEW-READY"]
               + counts["AMBER-HYPOTHESIS"])
    auc = model.get("cv_auc")
    auc_txt = f"AUC CV {auc:.2f}" if isinstance(auc, (int, float)) else "modelo no disponible"
    # Estado de replicacion REAL leido de los CSV (sin texto obsoleto "2do faltante").
    from .cross_dataset import load_second_dataset, load_third_dataset
    has2, has3 = bool(load_second_dataset()), bool(load_third_dataset())
    repl_status = ("triple_active" if (has2 and has3) else
                   "second_only" if has2 else "third_only" if has3 else "none")
    missing = ([] if has2 else ["GSE156931"]) + ([] if has3 else ["GSE60042"])
    if repl_status == "triple_active":
        repl = ("cross-dataset replication ACTIVE (GSE156931 + GSE60042). "
                "Remaining blockers: IHC/protein/surface, MS for peptide-HLA, expert review.")
    else:
        repl = f"cross-dataset replication {repl_status} — missing: {', '.join(missing) or 'none'}."
    return {
        "status": "DATA_AVAILABLE" if model.get("model_available") else "NOT_STARTED",
        "candidate_counts": {"generated": counts["generated"], "primary": 0,
                             "reserve": reserve, "excluded": counts["RED"]},
        "readiness_score": round(float(auc) * 100, 1) if isinstance(auc, (int, float)) else 0.0,
        "best_candidate": best,
        "dataset_replication": {"GSE156931": has2, "GSE60042": has3,
                                "triple_active": has2 and has3,
                                "replication_status": repl_status, "missing": missing},
        "main_blocker": (
            f"Modelo APA-vs-normal transparente ({auc_txt}, leave-one-patient-out). "
            f"Re-ranking COMPUTACIONAL; 0 lab-ready. {repl}"),
        "next_action": (
            "Cheapest-first: IHC de HTR4 en APA vs adrenal normal (ver "
            "docs/WETLAB_SPEND_DECISION_MATRIX.md). NO lab-ready; revision experta."),
    }


def run_default() -> dict:
    return write_reports()
