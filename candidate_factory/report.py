from collections import Counter
from datetime import datetime
from .common import short_text

DISCLAIMER = (
    "CONN-CURE v29.3 Candidate Factory is a computational hypothesis portfolio only. "
    "GREEN_COMPUTATIONAL means the item passed current computational filters. "
    "It is not lab-ready, not clinically ready, not a treatment recommendation, "
    "and not biological validation."
)

def build_markdown(candidates):
    rows = [c.normalize().to_row() for c in candidates]
    counts = Counter(r["status"] for r in rows)
    modalities = Counter(r["modality"] for r in rows)
    ranked = sorted(
        rows,
        key=lambda r: (
            {"EXPERT_REVIEW_READY": 0, "GREEN_COMPUTATIONAL": 1, "AMBER_HYPOTHESIS": 2, "RED": 3}.get(r["status"], 9),
            -_score(r.get("score", "")),
        ),
    )

    lines = []
    lines.append("# CONN-CURE v29.3 — Candidate Factory Report")
    lines.append("")
    lines.append(f"Generated: {datetime.now().isoformat(timespec='seconds')}")
    lines.append("")
    lines.append(f"> {DISCLAIMER}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Total candidates/hypotheses consolidated: **{len(rows)}**")
    lines.append(f"- RED: **{counts.get('RED', 0)}**")
    lines.append(f"- AMBER_HYPOTHESIS: **{counts.get('AMBER_HYPOTHESIS', 0)}**")
    lines.append(f"- GREEN_COMPUTATIONAL: **{counts.get('GREEN_COMPUTATIONAL', 0)}**")
    lines.append(f"- EXPERT_REVIEW_READY: **{counts.get('EXPERT_REVIEW_READY', 0)}**")
    lines.append("- Automatic LAB_READY: **0**")
    lines.append("")
    lines.append("## Modalities")
    lines.append("")
    for k, v in sorted(modalities.items()):
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## Top reviewable items")
    lines.append("")
    lines.append("| candidate_id | modality | gene | status | score | main blocker | next evidence |")
    lines.append("|---|---:|---:|---:|---:|---|---|")
    top = [r for r in ranked if r["status"] != "RED"][:10]
    if not top:
        lines.append("| - | - | - | - | - | No non-RED item found | Add/refresh evidence sources |")
    else:
        for r in top:
            lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(
                short_text(r.get("candidate_id", "")),
                short_text(r.get("modality", "")),
                short_text(r.get("gene", "")),
                short_text(r.get("status", "")),
                short_text(r.get("score", "")),
                short_text(r.get("main_blocker", "")),
                short_text(r.get("next_required_evidence", "")),
            ))
    lines.append("")
    lines.append("## Interpretation")
    lines.append("")
    lines.append("This report separates generation from falsification. Factories consolidate computational hypotheses from existing evidence; the safety/falsification gate demotes anything with missing or risky evidence.")
    lines.append("")
    lines.append("## Recommended local refresh commands")
    lines.append("")
    lines.append("```bash")
    lines.append("python -m candidate_factory.dataset_validator")
    lines.append("python -m branches.theranostics.fetch_gtex")
    lines.append("python -m branches.theranostics.fetch_uniprot")
    lines.append("python -m branches.theranostics.geo_apa")
    lines.append("python -m branches.theranostics.report")
    lines.append("python -m candidate_factory.portfolio_builder")
    lines.append("python -m dynamic_map.status_builder")
    lines.append("python scripts/v29_2_update_dynamic_status_runtime.py")
    lines.append("```")
    return "\n".join(lines)

def _score(value):
    try:
        return float(str(value).strip())
    except Exception:
        return 0.0
