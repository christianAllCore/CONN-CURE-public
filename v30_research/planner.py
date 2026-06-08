from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Tuple

from .agent_roles import get_groups, flatten_roles

PROJECT_ROOT = Path(__file__).resolve().parents[1]
V29_JSON = PROJECT_ROOT / "candidate_factory" / "results" / "candidate_portfolio.json"
V29_CSV = PROJECT_ROOT / "candidate_factory" / "results" / "candidate_registry.csv"
RESULTS = PROJECT_ROOT / "v30_research" / "results"
JSON_OUT = RESULTS / "v30_research_plan.json"
MD_OUT = RESULTS / "v30_research_plan.md"
CSV_OUT = RESULTS / "v30_research_tasks.csv"
DOC_REPORT = PROJECT_ROOT / "docs" / "V30_RESEARCH_AGENT_GROUPS_REPORT.md"

DISCLAIMER = (
    "CONN-CURE v30 is a computational research-planning layer. "
    "It expands and falsifies hypotheses; it does not create lab-ready, "
    "clinically ready, or treatment-ready candidates."
)


def _safe_float(value, default=0.0) -> float:
    try:
        return float(str(value).strip())
    except Exception:
        return default


def _load_json_candidates() -> List[dict]:
    if not V29_JSON.exists():
        return []
    try:
        payload = json.loads(V29_JSON.read_text(encoding="utf-8"))
        return list(payload.get("candidates", []))
    except Exception:
        return []


def _load_csv_candidates() -> List[dict]:
    if not V29_CSV.exists():
        return []
    try:
        with V29_CSV.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    except Exception:
        return []


def load_v29_candidates() -> Tuple[List[dict], str]:
    candidates = _load_json_candidates()
    if candidates:
        return candidates, str(V29_JSON.relative_to(PROJECT_ROOT))
    candidates = _load_csv_candidates()
    if candidates:
        return candidates, str(V29_CSV.relative_to(PROJECT_ROOT))
    return [], "missing_v29_candidate_factory_outputs"


def _short(text, n=140) -> str:
    s = str(text or "").replace("\n", " ").strip()
    return s if len(s) <= n else s[: n - 3] + "..."


def _task(task_id, group_id, agent_ids, candidate_ids, objective, evidence_required, success_criteria, stop_criteria, output_artifact, status="PENDING_EVIDENCE"):
    return {
        "task_id": task_id,
        "group_id": group_id,
        "agent_ids": agent_ids,
        "candidate_ids": candidate_ids,
        "objective": objective,
        "evidence_required": evidence_required,
        "success_criteria": success_criteria,
        "stop_criteria": stop_criteria,
        "output_artifact": output_artifact,
        "status": status,
    }


def _top(rows: Iterable[dict], n: int = 8) -> List[dict]:
    return sorted(rows, key=lambda r: _safe_float(r.get("score", 0)), reverse=True)[:n]


def _candidate_ids(rows: Iterable[dict], n: int = 8) -> List[str]:
    return [str(r.get("candidate_id", "")).strip() for r in _top(rows, n) if r.get("candidate_id")]


def build_plan(candidates: List[dict]) -> dict:
    now = datetime.now().isoformat(timespec="seconds")
    counts = Counter(str(c.get("status", "")).strip() or "UNKNOWN" for c in candidates)
    modalities = Counter(str(c.get("modality", "")).strip() or "unknown" for c in candidates)

    amber = [c for c in candidates if str(c.get("status", "")).upper() == "AMBER_HYPOTHESIS"]
    red = [c for c in candidates if str(c.get("status", "")).upper() == "RED"]
    peptide = [c for c in amber if "peptide" in str(c.get("modality", "")).lower()]
    surface = [c for c in amber if "surface" in str(c.get("modality", "")).lower()]
    ther = [c for c in amber if "theranostic" in str(c.get("modality", "")).lower()]
    mc2r = [c for c in amber if str(c.get("gene", "")).upper() == "MC2R" or "MC2R" in str(c.get("candidate_id", "")).upper()]

    tasks = [
        _task("V30-T01", "atlas_proteome", ["V30-A16", "V30-A17", "V30-A18"], _candidate_ids(surface + ther, 8),
              "Build APA-vs-ZG/ZF/adrenal-normal evidence matrix for top AMBER surface/theranostic items.",
              ["replicated APA expression evidence", "protein-level evidence", "subcellular localization"],
              ["APA signal clearly higher than normal adrenal zones", "surface/extracellular accessibility supported"],
              ["normal adrenal expression comparable to APA", "intracellular/non-accessible target without validated modality"],
              "v30_research/results/atlas_surface_evidence_matrix.md"),
        _task("V30-T02", "peptide_hla", ["V30-A19", "V30-A20", "V30-A21", "V30-A22"], _candidate_ids(peptide, 10),
              "Expand peptide-HLA hypotheses with controlled variant windows and evidence-gap tracking.",
              ["recurrent APA somatic variants", "mutant-vs-wildtype peptide windows", "HLA scenario table", "self-similarity review"],
              ["biologically anchored mutant window", "no obvious self-similarity blocker", "clear MS/expert review question"],
              ["random/unanchored permutation", "self-similarity or healthy tissue concern", "no plausible presentation route"],
              "v30_research/results/peptide_hla_expansion_queue.md"),
        _task("V30-T03", "surface_theranostic", ["V30-A23", "V30-A24", "V30-A25", "V30-A26"], _candidate_ids(surface + ther, 10),
              "Separate imaging/diagnostic hypotheses from therapeutic/delivery hypotheses and keep endocrine risk explicit.",
              ["target accessibility", "ligand agonism/antagonism/neutrality evidence", "adrenal-zone off-target review"],
              ["diagnostic-only path is clearly separated", "functional endocrine risk is reviewed", "off-target adrenal risk is bounded"],
              ["agonism risk unresolved", "APA-vs-normal window weak", "normal adrenal target risk high"],
              "v30_research/results/surface_theranostic_risk_matrix.md"),
        _task("V30-T04", "surface_theranostic", ["V30-A24", "V30-A26", "V30-A31", "V30-A33"], _candidate_ids(mc2r, 5),
              "MC2R special review: keep ACTH receptor biology as a hard blocker until expert evidence says otherwise.",
              ["ACTH/MC2R functional physiology review", "adrenal ZF/ZG expression context", "ligand neutrality or antagonist evidence"],
              ["external expert agrees MC2R can be diagnostic-only or safely bounded", "no therapeutic claim is made"],
              ["any risk of ACTH-like activation", "cortisol/adrenal steroidogenesis concern remains unresolved"],
              "v30_research/results/mc2r_functional_endocrine_risk_review.md", status="BLOCKED_UNTIL_EXPERT_REVIEW"),
        _task("V30-T05", "synthetic_binder", ["V30-A27", "V30-A28", "V30-A29", "V30-A30"], _candidate_ids(surface + ther, 5),
              "Prepare binder-design prerequisites only; do not design or optimize a therapeutic binder until target biology passes.",
              ["validated surface target", "structure/site hypothesis", "negative design against human/adrenal off-targets"],
              ["target is accessible and differential", "negative design checklist has no hard blocker"],
              ["target biology weak", "surface accessibility missing", "off-target risk unresolved"],
              "v30_research/results/synthetic_binder_prerequisites.md", status="BLOCKED_UNTIL_TARGET_VALIDATED"),
        _task("V30-T06", "critical_council", ["V30-A31", "V30-A32", "V30-A33", "V30-A34", "V30-A35"], _candidate_ids(amber, 10),
              "Convert the top AMBER items into a compact expert-review packet with falsification criteria.",
              ["top AMBER table", "main blocker", "next required evidence", "non-confidential summary"],
              ["each item has success/failure criteria", "no confidential sequences or proprietary claims included"],
              ["no falsifiable question", "overclaiming", "missing tissue/protein/MS evidence"],
              "docs/V30_EXPERT_REVIEW_PACKET.md"),
    ]

    return {
        "schema_version": "v30.0",
        "generated_at": now,
        "purpose": "Research-agent group plan for candidate expansion and falsification.",
        "disclaimer": DISCLAIMER,
        "source": {
            "v29_source": str(V29_JSON.relative_to(PROJECT_ROOT)) if V29_JSON.exists() else str(V29_CSV.relative_to(PROJECT_ROOT)) if V29_CSV.exists() else "missing",
            "total_candidates": len(candidates),
            "counts": dict(counts),
            "modalities": dict(modalities),
            "interpretation": "0 GREEN/LAB_READY means no safe automatic candidate; AMBER items remain reviewable hypotheses.",
        },
        "groups": [g.to_dict() for g in get_groups()],
        "roles": [r.to_dict() for r in flatten_roles()],
        "tasks": tasks,
        "top_amber": [
            {
                "candidate_id": c.get("candidate_id", ""),
                "modality": c.get("modality", ""),
                "gene": c.get("gene", ""),
                "score": c.get("score", ""),
                "main_blocker": _short(c.get("main_blocker", "")),
                "next_required_evidence": _short(c.get("next_required_evidence", "")),
            }
            for c in _top(amber, 12)
        ],
        "red_count": len(red),
        "lab_ready_policy": "V30 is not allowed to assign LAB_READY. External tissue/protein/MS/expert evidence is required.",
    }


def render_markdown(plan: dict) -> str:
    lines = []
    lines.append("# CONN-CURE v30 - Research Agent Groups / Candidate Expansion")
    lines.append("")
    lines.append(f"Generated: {plan['generated_at']}")
    lines.append("")
    lines.append(f"> {plan['disclaimer']}")
    lines.append("")
    src = plan["source"]
    lines.append("## Source status from v29.3")
    lines.append("")
    lines.append(f"- Total candidates/hypotheses: **{src['total_candidates']}**")
    for k, v in sorted(src["counts"].items()):
        lines.append(f"- {k}: **{v}**")
    lines.append("")
    lines.append("**Interpretation:** 0 GREEN/LAB_READY is not a software failure. It means the current computational gate refuses to promote hypotheses without external evidence.")
    lines.append("")
    lines.append("## V30 agent groups")
    lines.append("")
    for group in plan["groups"]:
        lines.append(f"### {group['name']}")
        lines.append("")
        lines.append(group["goal"])
        lines.append("")
        for role in group["roles"]:
            lines.append(f"- **{role['agent_id']} - {role['name']}**: {role['objective']}")
        lines.append("")
    lines.append("## V30 work packages")
    lines.append("")
    lines.append("| task_id | group | agents | candidates | status | objective |")
    lines.append("|---|---|---|---|---|---|")
    for t in plan["tasks"]:
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            t["task_id"], t["group_id"], ", ".join(t["agent_ids"]),
            _short(", ".join(t["candidate_ids"]), 80), t["status"], _short(t["objective"], 120)))
    lines.append("")
    lines.append("## Top AMBER hypotheses for review")
    lines.append("")
    if not plan["top_amber"]:
        lines.append("No AMBER hypotheses found. Run Candidate Factory first.")
    else:
        lines.append("| candidate_id | modality | gene | score | blocker | next evidence |")
        lines.append("|---|---:|---:|---:|---|---|")
        for c in plan["top_amber"]:
            lines.append("| {} | {} | {} | {} | {} | {} |".format(
                c["candidate_id"], c["modality"], c["gene"], c["score"], c["main_blocker"], c["next_required_evidence"]))
    lines.append("")
    lines.append("## Closure rule")
    lines.append("")
    lines.append("V30 does not turn AMBER into GREEN by prompt. It creates falsifiable evidence requests. A candidate may only become stronger after external tissue/protein/MS/expert evidence, and even then it is not automatically LAB_READY.")
    lines.append("")
    return "\n".join(lines)


def write_outputs(plan: dict) -> dict:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "docs").mkdir(parents=True, exist_ok=True)

    JSON_OUT.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    md = render_markdown(plan)
    MD_OUT.write_text(md, encoding="utf-8")
    DOC_REPORT.write_text(md, encoding="utf-8")

    with CSV_OUT.open("w", encoding="utf-8", newline="") as f:
        fieldnames = ["task_id", "group_id", "agent_ids", "candidate_ids", "status", "objective", "output_artifact"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for t in plan["tasks"]:
            writer.writerow({
                "task_id": t["task_id"], "group_id": t["group_id"],
                "agent_ids": ";".join(t["agent_ids"]), "candidate_ids": ";".join(t["candidate_ids"]),
                "status": t["status"], "objective": t["objective"], "output_artifact": t["output_artifact"],
            })

    return {
        "json": str(JSON_OUT.relative_to(PROJECT_ROOT)),
        "markdown": str(MD_OUT.relative_to(PROJECT_ROOT)),
        "csv": str(CSV_OUT.relative_to(PROJECT_ROOT)),
        "report": str(DOC_REPORT.relative_to(PROJECT_ROOT)),
    }


def run_v30_plan() -> dict:
    candidates, source = load_v29_candidates()
    plan = build_plan(candidates)
    plan["source"]["loaded_from"] = source
    outputs = write_outputs(plan)
    plan["outputs"] = outputs
    return plan


def main() -> int:
    plan = run_v30_plan()
    print("=" * 72)
    print("CONN-CURE v30 Research Agent Groups")
    print("=" * 72)
    print(DISCLAIMER)
    print()
    print(f"Source candidates: {plan['source']['total_candidates']}")
    print(f"Counts: {plan['source']['counts']}")
    print(f"Tasks: {len(plan['tasks'])}")
    print()
    print("Outputs:")
    for k, v in plan["outputs"].items():
        print(f"  {k}: {v}")
    print()
    print("LAB_READY policy: prohibited in v30 without external evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
