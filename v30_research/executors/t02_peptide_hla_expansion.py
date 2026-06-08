from __future__ import annotations

from .common import *

OUT_MD = RESULTS_DIR / "t02_peptide_hla_expansion_queue.md"
OUT_CSV = RESULTS_DIR / "t02_peptide_hla_expansion_queue.csv"
OUT_JSON = RESULTS_DIR / "t02_peptide_hla_expansion_queue.json"


def run() -> dict:
    rows = amber_candidates(load_candidates())
    focus = [r for r in rows if "peptide" in modality(r)]
    focus = top(focus, 50)

    queue = []
    for r in focus:
        queue.append({
            "candidate_id": cid(r),
            "gene": r.get("gene", ""),
            "score": r.get("score", ""),
            "expansion_mode": "controlled_variant_windows_only",
            "window_policy": "8-11 aa windows around recurrent APA somatic variant; no random permutation",
            "hla_context": "Ecuador/LatAm HLA scenario table required before prioritization",
            "processing_context": "processing/TAP/proteasomal plausibility review required",
            "presentation_blocker": "natural APA peptide-HLA presentation not demonstrated",
            "self_similarity_review": "required before expert packet",
            "main_blocker": short(blocker(r), 260),
            "success_criteria": success_criteria(r),
            "stop_criteria": stop_criteria(r),
            "expert_question": expert_question(r),
        })

    lines = [
        "# V30-T02 - Peptide-HLA Expansion Queue",
        "",
        f"Generated: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "This executor intentionally does not invent peptide sequences. It creates a controlled expansion queue anchored to recurrent APA variants and requires HLA/population/context review.",
        "",
        "| candidate_id | gene | score | expansion mode | success | stop |",
        "|---|---:|---:|---|---|---|",
    ]
    for r in queue:
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            r["candidate_id"], r["gene"], r["score"], r["expansion_mode"],
            short(r["success_criteria"], 120), short(r["stop_criteria"], 120),
        ))

    fields = list(queue[0].keys()) if queue else [
        "candidate_id", "gene", "score", "expansion_mode", "window_policy",
        "hla_context", "processing_context", "presentation_blocker",
        "self_similarity_review", "main_blocker", "success_criteria", "stop_criteria",
        "expert_question",
    ]
    write_csv(OUT_CSV, queue, fields)
    write_json(OUT_JSON, {"generated_at": now(), "task_id": "V30-T02", "rows": queue})
    write_md(OUT_MD, "\n".join(lines) + "\n")
    return {"task_id": "V30-T02", "rows": len(queue), "markdown": str(OUT_MD.relative_to(PROJECT_ROOT)), "csv": str(OUT_CSV.relative_to(PROJECT_ROOT)), "json": str(OUT_JSON.relative_to(PROJECT_ROOT))}
