from __future__ import annotations

from .common import *

OUT_MD = DOCS_DIR / "V30_EXPERT_REVIEW_PACKET.md"
OUT_CSV = RESULTS_DIR / "t06_expert_review_packet.csv"
OUT_JSON = RESULTS_DIR / "t06_expert_review_packet.json"


def run(limit: int = 12) -> dict:
    rows = top(amber_candidates(load_candidates()), limit)

    packet = []
    for idx, r in enumerate(rows, start=1):
        packet.append({
            "rank": idx,
            "candidate_id": cid(r),
            "modality": r.get("modality", ""),
            "gene": r.get("gene", ""),
            "status": r.get("status", ""),
            "score": r.get("score", ""),
            "hypothesis": f"{cid(r)} is an AMBER computational hypothesis in the {r.get('modality','')} modality for {r.get('gene','')}.",
            "main_blocker": short(blocker(r), 320),
            "minimum_evidence_required": short(next_evidence(r), 320),
            "success_criteria": success_criteria(r),
            "discard_criteria": stop_criteria(r),
            "expert_question": expert_question(r),
            "confidentiality_note": "Non-confidential review item; do not include private sequences, private links, passwords, or unpublished proprietary details.",
        })

    lines = [
        "# CONN-CURE v30.1 - Expert Review Packet",
        "",
        f"Generated: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "## Purpose",
        "",
        "This packet converts the top AMBER computational hypotheses into falsifiable expert-review questions. It does not claim cure, treatment, validation, or lab-readiness.",
        "",
        "## Executive summary",
        "",
        f"- AMBER items included: **{len(packet)}**",
        "- GREEN_COMPUTATIONAL: **0**",
        "- LAB_READY: **0**",
        "- Primary use: non-confidential expert review and minimum-evidence planning.",
        "",
        "## Review table",
        "",
        "| rank | candidate_id | modality | gene | score | main blocker | minimum evidence | expert question |",
        "|---:|---|---:|---:|---:|---|---|---|",
    ]
    for r in packet:
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            r["rank"], r["candidate_id"], r["modality"], r["gene"], r["score"],
            short(r["main_blocker"], 130), short(r["minimum_evidence_required"], 130), short(r["expert_question"], 150),
        ))

    lines.extend([
        "",
        "## Candidate-by-candidate falsification plan",
        "",
    ])
    for r in packet:
        lines.extend([
            f"### {r['rank']}. {r['candidate_id']} - {r['gene']} ({r['modality']})",
            "",
            f"- **Hypothesis:** {r['hypothesis']}",
            f"- **Main blocker:** {r['main_blocker']}",
            f"- **Minimum evidence required:** {r['minimum_evidence_required']}",
            f"- **Success criterion:** {r['success_criteria']}",
            f"- **Discard criterion:** {r['discard_criteria']}",
            f"- **Expert question:** {r['expert_question']}",
            f"- **Confidentiality:** {r['confidentiality_note']}",
            "",
        ])

    lines.extend([
        "## Boundary statement",
        "",
        "This packet is intentionally conservative. It is a request for expert falsification, not a proposal for human use, synthesis, self-experimentation, or clinical action.",
        "",
    ])

    fields = list(packet[0].keys()) if packet else [
        "rank", "candidate_id", "modality", "gene", "status", "score", "hypothesis",
        "main_blocker", "minimum_evidence_required", "success_criteria", "discard_criteria",
        "expert_question", "confidentiality_note",
    ]
    write_csv(OUT_CSV, packet, fields)
    write_json(OUT_JSON, {"generated_at": now(), "task_id": "V30-T06", "rows": packet})
    write_md(OUT_MD, "\n".join(lines) + "\n")
    return {"task_id": "V30-T06", "rows": len(packet), "markdown": str(OUT_MD.relative_to(PROJECT_ROOT)), "csv": str(OUT_CSV.relative_to(PROJECT_ROOT)), "json": str(OUT_JSON.relative_to(PROJECT_ROOT))}
