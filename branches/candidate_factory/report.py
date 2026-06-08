"""Candidate Factory v1 report.

Aggregates local evidence sources into one normalized hypothesis portfolio.
Presentation/synthesis restrictions:
- no existing theranostic or peptide-HLA scoring is changed;
- no safety gate is relaxed;
- LAB-READY is never assigned automatically;
- rows are hypothesis records for expert review only.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .candidate_schema import record_from_row

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent
REPORTS_DIR = HERE / "reports"
DATA_DIR = HERE / "data"
SEED_CSV = HERE / "examples" / "seed_candidates.csv"
SUMMARY_PATH = REPORTS_DIR / "candidate_factory_summary.json"
PORTFOLIO_PATH = REPORTS_DIR / "candidate_factory_portfolio.csv"
HTML_PATH = REPORTS_DIR / "candidate_factory_report.html"

THERA_DIR = PROJECT_ROOT / "branches" / "theranostics"
THERA_SUMMARY = THERA_DIR / "reports" / "theranostic_summary.json"
REAL_TARGETS = THERA_DIR / "examples" / "real_targets.csv"
APA_GEO = THERA_DIR / "examples" / "apa_geo_GSE64957.csv"
HPA_CROSS = THERA_DIR / "examples" / "hpa_crosscheck.csv"


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _as_float(value: Any) -> float | None:
    try:
        return float(value)
    except Exception:
        return None


def _status_from_window(fold: float | None, surface: str = "") -> str:
    if fold is None:
        return "AMBER-HYPOTHESIS"
    if fold <= 0:
        return "RED"
    return "AMBER-HYPOTHESIS"


def _add(rows: list[dict], seen: set[str], raw: dict[str, Any]) -> None:
    rec = record_from_row(raw).to_dict()
    cid = rec.get("candidate_id") or f"CF-{rec.get('source_dataset')}-{rec.get('gene_or_peptide')}"
    if not cid or cid in seen:
        return
    seen.add(cid)
    rows.append(rec)


def _source_seed(rows: list[dict], seen: set[str]) -> None:
    for raw in _read_csv(SEED_CSV):
        if any((value or "").strip() for value in raw.values()):
            _add(rows, seen, raw)


def _source_theranostic_summary(rows: list[dict], seen: set[str]) -> None:
    data = _read_json(THERA_SUMMARY)
    for row in data.get("candidate_rows", []) or []:
        gene = str(row.get("gene") or row.get("candidate_id") or "").upper()
        if not gene:
            continue
        statuses = [str(row.get(k, "")).upper() for k in ("imaging_status", "delivery_status", "silencing_status", "ablation_status")]
        safety = str(row.get("safety_color", "")).upper()
        if safety in {"RED", "BLACK"} and not any(s == "AMBER" for s in statuses):
            final = "RED"
        elif any(s == "AMBER" for s in statuses):
            final = "AMBER-HYPOTHESIS"
        else:
            final = "AMBER-HYPOTHESIS"
        _add(rows, seen, {
            "candidate_id": f"CF-THERA-{gene}",
            "modality": "theranostic_screen",
            "gene_or_peptide": gene,
            "source_dataset": "theranostic_summary",
            "evidence_level": "existing_theranostic_branch",
            "surface_status": str(row.get("surface_accessible", "unknown")),
            "apa_vs_zgzf": str(row.get("apa_vs_normal_log2", "unknown")),
            "healthy_tissue_risk": safety or "unknown",
            "ligand_status": str(row.get("ligand_evidence", "unknown")),
            "main_blocker": str(row.get("main_blocker") or "Requires expert review."),
            "next_evidence_needed": "Review theranostic branch blockers; add protein/localization/off-target evidence.",
            "final_status": final,
            "notes": f"imaging={row.get('imaging_status')}; delivery={row.get('delivery_status')}; silencing={row.get('silencing_status')}; ablation={row.get('ablation_status')}",
        })


def _source_real_targets(rows: list[dict], seen: set[str]) -> None:
    for row in _read_csv(REAL_TARGETS):
        gene = str(row.get("gene") or "").upper()
        if not gene:
            continue
        fold = _as_float(row.get("apa_vs_normal_log2"))
        surface = str(row.get("surface_accessible") or "unknown")
        subloc = str(row.get("subcellular_location") or "unknown")
        final = _status_from_window(fold, surface)
        risk_parts = []
        for field in ("heart_expression", "kidney_expression", "liver_expression", "cns_expression", "normal_adrenal_expression"):
            val = str(row.get(field) or "")
            if val:
                risk_parts.append(f"{field}={val}")
        _add(rows, seen, {
            "candidate_id": f"CF-REALTARGET-{gene}",
            "modality": "surfaceome_safety_screen",
            "gene_or_peptide": gene,
            "source_dataset": "real_targets_GTEx_UniProt_GSE",
            "evidence_level": "integrated_local_targets",
            "surface_status": f"surface_accessible={surface}; loc={subloc}",
            "apa_vs_zgzf": str(row.get("apa_vs_normal_log2") or "unknown"),
            "healthy_tissue_risk": "; ".join(risk_parts) or "unknown",
            "ligand_status": "see_theranostics_ligand_table",
            "main_blocker": "Needs cross-source confirmation before promotion; current row is a factory hypothesis.",
            "next_evidence_needed": "Confirm surface/protein evidence and normal-tissue risk; then pass existing safety gates.",
            "final_status": final,
            "notes": "Read from branches/theranostics/examples/real_targets.csv",
        })


def _source_apa_geo(rows: list[dict], seen: set[str]) -> None:
    for row in _read_csv(APA_GEO):
        gene = str(row.get("gene") or "").upper()
        if not gene:
            continue
        fold = _as_float(row.get("apa_vs_normal_log2"))
        _add(rows, seen, {
            "candidate_id": f"CF-GSE64957-{gene}",
            "modality": "apa_zgzf_expression_window",
            "gene_or_peptide": gene,
            "source_dataset": "GSE64957_APA_vs_ZGZF",
            "evidence_level": str(row.get("window_decision") or "GSE64957_RNA"),
            "surface_status": "unknown_pending_surfaceome",
            "apa_vs_zgzf": str(row.get("apa_vs_normal_log2") or "unknown"),
            "healthy_tissue_risk": "unknown_pending_GTEx_HPA",
            "ligand_status": "unknown_pending_ligand_search",
            "main_blocker": str(row.get("reason") or "RNA differential evidence only."),
            "next_evidence_needed": "Cross with HPA/surfaceome, UniProt localization and GTEx safety.",
            "final_status": _status_from_window(fold),
            "notes": str(row.get("notes") or ""),
        })


def _source_hpa(rows: list[dict], seen: set[str]) -> None:
    for row in _read_csv(HPA_CROSS):
        gene = str(row.get("gene") or "").upper()
        if not gene:
            continue
        pm = str(row.get("hpa_plasma_membrane") or "unknown")
        final = "AMBER-HYPOTHESIS" if pm == "yes" else "RED" if pm == "no" else "AMBER-HYPOTHESIS"
        _add(rows, seen, {
            "candidate_id": f"CF-HPA-{gene}",
            "modality": "hpa_surfaceome_crosscheck",
            "gene_or_peptide": gene,
            "source_dataset": "HPA_crosscheck",
            "evidence_level": "HPA_subcellular_RNA_crosscheck",
            "surface_status": f"hpa_plasma_membrane={pm}; {row.get('hpa_subcellular_main', '')}",
            "apa_vs_zgzf": "not_assessed_here",
            "healthy_tissue_risk": f"hpa_adrenal_rna={row.get('hpa_adrenal_rna', '')}",
            "ligand_status": "not_assessed_here",
            "main_blocker": str(row.get("hpa_note") or "HPA cross-check requires interpretation."),
            "next_evidence_needed": "Use only as supporting localization/RNA evidence; not sufficient for therapy.",
            "final_status": final,
            "notes": "HPA API cross-check; not full IHC evidence.",
        })


def _source_extra_factory_csv(rows: list[dict], seen: set[str]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(DATA_DIR.glob("*.csv")):
        for raw in _read_csv(path):
            if not raw.get("candidate_id"):
                gene = str(raw.get("gene_or_peptide") or raw.get("gene") or "").upper()
                raw["candidate_id"] = f"CF-EXTRA-{path.stem}-{gene}"
            raw.setdefault("source_dataset", path.stem)
            raw.setdefault("final_status", "AMBER-HYPOTHESIS")
            _add(rows, seen, raw)


def build_portfolio() -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    _source_seed(rows, seen)
    _source_theranostic_summary(rows, seen)
    _source_real_targets(rows, seen)
    _source_apa_geo(rows, seen)
    _source_hpa(rows, seen)
    _source_extra_factory_csv(rows, seen)
    return rows


def _counts(rows: list[dict]) -> dict:
    generated = len(rows)
    red = sum(1 for row in rows if row.get("final_status") == "RED")
    amber = sum(1 for row in rows if row.get("final_status") == "AMBER-HYPOTHESIS")
    green = sum(1 for row in rows if row.get("final_status") == "GREEN-COMPUTATIONAL")
    expert = sum(1 for row in rows if row.get("final_status") == "EXPERT-REVIEW-READY")
    lab_test = sum(1 for row in rows if row.get("final_status") == "LAB-TEST-CANDIDATE")
    return {
        "generated": generated,
        "primary": 0,
        "reserve": amber + green + expert + lab_test,
        "documented": generated,
        "excluded": red,
        "red": red,
        "amber": amber,
        "green_computational": green,
        "expert_review_ready": expert,
        "lab_test_candidate": lab_test,
        "lab_ready": 0,
    }


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    if not fields:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _html(rows: list[dict], counts: dict, generated_at: str) -> str:
    trs = []
    for row in rows[:200]:
        trs.append(
            "<tr>"
            f"<td>{row.get('gene_or_peptide','')}</td>"
            f"<td>{row.get('modality','')}</td>"
            f"<td>{row.get('source_dataset','')}</td>"
            f"<td>{row.get('final_status','')}</td>"
            f"<td>{row.get('apa_vs_zgzf','')}</td>"
            f"<td>{row.get('surface_status','')}</td>"
            f"<td>{row.get('healthy_tissue_risk','')}</td>"
            f"<td>{row.get('main_blocker','')}</td>"
            "</tr>"
        )
    return f"""<!doctype html><html lang='es'><head><meta charset='utf-8'>
<title>Candidate Factory v1</title></head><body>
<h1>Candidate Factory v1</h1>
<p><b>Salida computacional generadora de hipótesis. No lab-ready. No cambia gates ni scoring.</b></p>
<p>Generado: {generated_at}</p>
<p>Generados: {counts['generated']} | AMBER: {counts['amber']} | RED: {counts['red']} | PRIMARY: 0 | Lab-ready: 0</p>
<table border='1' cellpadding='4' cellspacing='0'>
<thead><tr><th>Gen/Péptido</th><th>Modalidad</th><th>Fuente</th><th>Estado</th><th>APA vs ZG/ZF</th><th>Superficie</th><th>Riesgo tejido sano</th><th>Bloqueo</th></tr></thead>
<tbody>{''.join(trs)}</tbody></table></body></html>"""


def write_reports() -> dict[str, str]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = build_portfolio()
    counts = _counts(rows)
    generated_at = datetime.now().isoformat(timespec="seconds")
    _write_csv(PORTFOLIO_PATH, rows)
    summary = {
        "module": "Candidate Factory v1 expanded local-source mode",
        "generated_at": generated_at,
        "mode": "local_source_hypothesis_portfolio",
        "sources_checked": [
            str(SEED_CSV), str(THERA_SUMMARY), str(REAL_TARGETS), str(APA_GEO), str(HPA_CROSS), str(DATA_DIR / "*.csv"),
        ],
        "counts": counts,
        "candidate_rows": rows,
        "main_blocker": "Factory now reads local sources, but broad external evidence/surfaceome/protein validation remains incomplete.",
        "next_action": "Add broader APA/ZG/ZF and surfaceome CSVs into branches/candidate_factory/data/ or run the upstream theranostic data steps, then rerun Candidate Factory.",
        "lab_ready_allowed": False,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(_html(rows, counts, generated_at), encoding="utf-8")
    return {"summary": str(SUMMARY_PATH), "portfolio": str(PORTFOLIO_PATH), "html": str(HTML_PATH)}


def build_branch_status() -> dict:
    if not SUMMARY_PATH.exists():
        write_reports()
    try:
        data = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    except Exception:
        data = {"counts": {}, "candidate_rows": []}
    counts = data.get("counts", {}) or {}
    rows = data.get("candidate_rows", []) or []
    best = ""
    for row in rows:
        if row.get("final_status") != "RED":
            best = row.get("gene_or_peptide", "")
            break
    return {
        "status": "DATA_AVAILABLE" if rows else "NOT_STARTED",
        "readiness_score": 45.0 if rows else 0.0,
        "candidate_counts": {
            "generated": int(counts.get("generated", 0)),
            "primary": 0,
            "reserve": int(counts.get("reserve", 0)),
            "documented": int(counts.get("documented", 0)),
            "excluded": int(counts.get("excluded", 0)),
        },
        "safety": {
            "green": int(counts.get("green_computational", 0)),
            "amber": int(counts.get("amber", 0)),
            "red": int(counts.get("red", 0)),
            "black": 0,
        },
        "best_candidate": best,
        "main_blocker": data.get("main_blocker", "Candidate Factory not run."),
        "next_action": data.get("next_action", "Run Candidate Factory v1."),
        "last_change": data.get("generated_at", ""),
        "evidence_completeness": 35.0 if rows else 0.0,
        "validation_requirement": "External evidence and expert review required; no automatic lab-ready status.",
    }


if __name__ == "__main__":
    print(json.dumps(write_reports(), indent=2, ensure_ascii=False))
