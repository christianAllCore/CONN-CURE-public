from __future__ import annotations

from .common import *

OUT_MD = RESULTS_DIR / "t04_mc2r_functional_endocrine_risk_review.md"
OUT_JSON = RESULTS_DIR / "t04_mc2r_functional_endocrine_risk_review.json"


def run() -> dict:
    rows = amber_candidates(load_candidates())
    focus = [r for r in rows if gene(r) == "MC2R" or "MC2R" in cid(r).upper()]
    focus = top(focus, 10)

    review = []
    for r in focus:
        review.append({
            "candidate_id": cid(r),
            "gene": r.get("gene", ""),
            "modality": r.get("modality", ""),
            "score": r.get("score", ""),
            "hard_blocker": "MC2R is the ACTH receptor in adrenal steroidogenic physiology.",
            "allowed_scope": "diagnostic/stratification hypothesis only, pending expert review",
            "not_allowed": "therapeutic activation, ACTH-like agonism, or safety claim",
            "minimum_questions": [
                "Could binding MC2R activate ACTH-like steroidogenesis?",
                "Can the concept be restricted to diagnostic/stratification only?",
                "What evidence would show no harmful ZF/ZG/adrenal-normal activation?",
                "Is ligand neutrality/antagonism documented or only assumed?",
            ],
            "success_criteria": success_criteria(r),
            "stop_criteria": stop_criteria(r),
        })

    lines = [
        "# V30-T04 - MC2R Functional Endocrine Risk Review",
        "",
        f"Generated: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "MC2R is treated as a hard AMBER blocker until independent endocrine/pharmacology review says otherwise.",
        "",
    ]
    if not review:
        lines.append("No MC2R AMBER items found.")
    for r in review:
        lines.extend([
            f"## {r['candidate_id']} ({r['modality']})",
            "",
            f"- Score: {r['score']}",
            f"- Hard blocker: {r['hard_blocker']}",
            f"- Allowed scope: {r['allowed_scope']}",
            f"- Not allowed: {r['not_allowed']}",
            f"- Success criterion: {r['success_criteria']}",
            f"- Stop criterion: {r['stop_criteria']}",
            "",
            "Questions:",
        ])
        for q in r["minimum_questions"]:
            lines.append(f"- {q}")
        lines.append("")

    write_json(OUT_JSON, {"generated_at": now(), "task_id": "V30-T04", "rows": review})
    write_md(OUT_MD, "\n".join(lines) + "\n")
    return {"task_id": "V30-T04", "rows": len(review), "markdown": str(OUT_MD.relative_to(PROJECT_ROOT)), "json": str(OUT_JSON.relative_to(PROJECT_ROOT))}
