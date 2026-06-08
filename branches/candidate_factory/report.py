"""Candidate Factory v1 minimal report."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from .candidate_schema import record_from_row

HERE = Path(__file__).resolve().parent
REPORTS_DIR = HERE / "reports"
SEED_CSV = HERE / "examples" / "seed_candidates.csv"
SUMMARY_PATH = REPORTS_DIR / "candidate_factory_summary.json"
PORTFOLIO_PATH = REPORTS_DIR / "candidate_factory_portfolio.csv"


def _read_seed_rows(path: Path = SEED_CSV) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def build_portfolio() -> list[dict]:
    rows = []
    for raw in _read_seed_rows():
        if any((value or "").strip() for value in raw.values()):
            rows.append(record_from_row(raw).to_dict())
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


def write_reports() -> dict[str, str]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = build_portfolio()
    counts = _counts(rows)
    if rows:
        fields = list(rows[0].keys())
        with PORTFOLIO_PATH.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    else:
        PORTFOLIO_PATH.write_text("", encoding="utf-8")
    summary = {
        "module": "Candidate Factory v1 minimal",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "mode": "hypothesis_portfolio_only",
        "counts": counts,
        "candidate_rows": rows,
        "main_blocker": "Minimal factory uses seed hypotheses only; broader genome-wide and surfaceome integration is pending.",
        "next_action": "Add broader APA/ZG/ZF and surfaceome inputs, then rerun without relaxing safety gates.",
        "lab_ready_allowed": False,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"summary": str(SUMMARY_PATH), "portfolio": str(PORTFOLIO_PATH)}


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
        "readiness_score": 35.0 if rows else 0.0,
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
        "evidence_completeness": 25.0 if rows else 0.0,
        "validation_requirement": "External evidence and expert review required; no automatic lab-ready status.",
    }


if __name__ == "__main__":
    print(json.dumps(write_reports(), indent=2))
