from __future__ import annotations

from .common import *

OUT_MD = RESULTS_DIR / "t05_synthetic_binder_prerequisites.md"
OUT_CSV = RESULTS_DIR / "t05_synthetic_binder_prerequisites.csv"
OUT_JSON = RESULTS_DIR / "t05_synthetic_binder_prerequisites.json"


def run() -> dict:
    rows = amber_candidates(load_candidates())
    focus = [r for r in rows if "surface" in modality(r) or "theranostic" in modality(r)]
    focus = top(focus, 20)

    prereq = []
    for r in focus:
        blocked = True
        prereq.append({
            "candidate_id": cid(r),
            "gene": r.get("gene", ""),
            "modality": r.get("modality", ""),
            "score": r.get("score", ""),
            "binder_design_status": "BLOCKED_UNTIL_TARGET_VALIDATED" if blocked else "READY_FOR_DESIGN_BRIEF",
            "required_before_design": "APA-vs-normal differential expression; surface accessibility; functional neutrality; off-target review",
            "negative_design_targets": "normal adrenal ZG/ZF; related human receptors/proteins; critical tissues",
            "manufacturability_review": "only after biological target passes",
            "toxicity_review": "computational review cannot prove safety",
            "success_criteria": success_criteria(r),
            "stop_criteria": stop_criteria(r),
        })

    lines = [
        "# V30-T05 - Synthetic Binder Prerequisites",
        "",
        f"Generated: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "This executor intentionally blocks binder design until target biology is credible.",
        "",
        "| candidate_id | gene | status | required before design |",
        "|---|---:|---|---|",
    ]
    for r in prereq:
        lines.append("| {} | {} | {} | {} |".format(
            r["candidate_id"], r["gene"], r["binder_design_status"], short(r["required_before_design"], 140),
        ))

    fields = list(prereq[0].keys()) if prereq else [
        "candidate_id", "gene", "modality", "score", "binder_design_status",
        "required_before_design", "negative_design_targets", "manufacturability_review",
        "toxicity_review", "success_criteria", "stop_criteria",
    ]
    write_csv(OUT_CSV, prereq, fields)
    write_json(OUT_JSON, {"generated_at": now(), "task_id": "V30-T05", "rows": prereq})
    write_md(OUT_MD, "\n".join(lines) + "\n")
    return {"task_id": "V30-T05", "rows": len(prereq), "markdown": str(OUT_MD.relative_to(PROJECT_ROOT)), "csv": str(OUT_CSV.relative_to(PROJECT_ROOT)), "json": str(OUT_JSON.relative_to(PROJECT_ROOT))}
