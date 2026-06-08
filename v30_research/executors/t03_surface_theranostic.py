from __future__ import annotations

from .common import *

OUT_MD = RESULTS_DIR / "t03_surface_theranostic_risk_matrix.md"
OUT_CSV = RESULTS_DIR / "t03_surface_theranostic_risk_matrix.csv"
OUT_JSON = RESULTS_DIR / "t03_surface_theranostic_risk_matrix.json"


def _route(row):
    rb = risk_bucket(row)
    if rb == "HARD_FUNCTIONAL_ENDOCRINE_RISK":
        return "diagnostic_or_stratification_only_until_expert_review"
    if "theranostic" in modality(row):
        return "separate_imaging_from_delivery_or_therapy"
    if "surface" in modality(row):
        return "surface_target_review_before_binder_or_delivery"
    return "review_required"


def run() -> dict:
    rows = amber_candidates(load_candidates())
    focus = [r for r in rows if "surface" in modality(r) or "theranostic" in modality(r)]
    focus = top(focus, 30)

    matrix = []
    for r in focus:
        matrix.append({
            "candidate_id": cid(r),
            "gene": r.get("gene", ""),
            "modality": r.get("modality", ""),
            "score": r.get("score", ""),
            "route": _route(r),
            "risk_bucket": risk_bucket(r),
            "diagnostic_allowed": "yes, as hypothesis only" if "theranostic" in modality(r) or risk_bucket(r) != "HARD_FUNCTIONAL_ENDOCRINE_RISK" else "expert review required",
            "delivery_blocker": "blocked until APA-vs-normal surface evidence and functional neutrality",
            "therapy_blocker": "blocked by default; requires external biological evidence",
            "success_criteria": success_criteria(r),
            "stop_criteria": stop_criteria(r),
            "expert_question": expert_question(r),
        })

    lines = [
        "# V30-T03 - Surface / Theranostic Risk Matrix",
        "",
        f"Generated: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "| candidate_id | gene | modality | route | risk | therapy blocker |",
        "|---|---:|---:|---|---|---|",
    ]
    for r in matrix:
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            r["candidate_id"], r["gene"], r["modality"], r["route"], r["risk_bucket"], short(r["therapy_blocker"], 120),
        ))

    fields = list(matrix[0].keys()) if matrix else [
        "candidate_id", "gene", "modality", "score", "route", "risk_bucket",
        "diagnostic_allowed", "delivery_blocker", "therapy_blocker",
        "success_criteria", "stop_criteria", "expert_question",
    ]
    write_csv(OUT_CSV, matrix, fields)
    write_json(OUT_JSON, {"generated_at": now(), "task_id": "V30-T03", "rows": matrix})
    write_md(OUT_MD, "\n".join(lines) + "\n")
    return {"task_id": "V30-T03", "rows": len(matrix), "markdown": str(OUT_MD.relative_to(PROJECT_ROOT)), "csv": str(OUT_CSV.relative_to(PROJECT_ROOT)), "json": str(OUT_JSON.relative_to(PROJECT_ROOT))}
