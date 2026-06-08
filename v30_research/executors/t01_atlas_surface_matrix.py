from __future__ import annotations

from .common import *

OUT_MD = RESULTS_DIR / "t01_atlas_surface_evidence_matrix.md"
OUT_CSV = RESULTS_DIR / "t01_atlas_surface_evidence_matrix.csv"
OUT_JSON = RESULTS_DIR / "t01_atlas_surface_evidence_matrix.json"


def run() -> dict:
    rows = amber_candidates(load_candidates())
    focus = [r for r in rows if "surface" in modality(r) or "theranostic" in modality(r)]
    focus = top(focus, 20)

    matrix = []
    for r in focus:
        matrix.append({
            "candidate_id": cid(r),
            "modality": r.get("modality", ""),
            "gene": r.get("gene", ""),
            "score": r.get("score", ""),
            "risk_bucket": risk_bucket(r),
            "apa_vs_normal_requirement": "replicated APA vs ZG/ZF/adrenal-normal expression comparison",
            "protein_requirement": "IHC/proteomics/surface confirmation required",
            "accessibility_requirement": "surface/extracellular accessibility must be supported",
            "main_blocker": short(blocker(r), 260),
            "next_evidence": short(next_evidence(r), 260),
            "success_criteria": success_criteria(r),
            "stop_criteria": stop_criteria(r),
        })

    lines = [
        "# V30-T01 - Atlas / Proteoma / Tejido APA Evidence Matrix",
        "",
        f"Generated: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "This executor does not fetch new datasets. It converts the v29.3 AMBER surface/theranostic portfolio into a concrete evidence matrix for APA-vs-normal validation.",
        "",
        "| candidate_id | gene | modality | score | risk_bucket | required evidence | stop criterion |",
        "|---|---:|---:|---:|---|---|---|",
    ]
    for r in matrix:
        lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            r["candidate_id"], r["gene"], r["modality"], r["score"], r["risk_bucket"],
            short(r["apa_vs_normal_requirement"] + "; " + r["protein_requirement"], 140),
            short(r["stop_criteria"], 140),
        ))

    write_csv(OUT_CSV, matrix, list(matrix[0].keys()) if matrix else [
        "candidate_id", "modality", "gene", "score", "risk_bucket",
        "apa_vs_normal_requirement", "protein_requirement", "accessibility_requirement",
        "main_blocker", "next_evidence", "success_criteria", "stop_criteria",
    ])
    write_json(OUT_JSON, {"generated_at": now(), "task_id": "V30-T01", "rows": matrix})
    write_md(OUT_MD, "\n".join(lines) + "\n")
    return {"task_id": "V30-T01", "rows": len(matrix), "markdown": str(OUT_MD.relative_to(PROJECT_ROOT)), "csv": str(OUT_CSV.relative_to(PROJECT_ROOT)), "json": str(OUT_JSON.relative_to(PROJECT_ROOT))}
