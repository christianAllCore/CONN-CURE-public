"""CLI runner for Phase A research workflow profiles.

The runner is deliberately conservative: it loads a profile, writes a safe
summary, ensures the ledger exists, and returns DATA_GAP_BLOCKED or
NOT_IMPLEMENTED for profiles that are not implemented yet.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .adapters import describe_existing_flow
from .constants import PROFILE_DIR, PROFILE_IDS
from .evidence_ledger import append_record, ensure_ledger_exists
from .guards import enforce_lab_ready_false, normalize_status
from .schema import LedgerRecord
from .status import build_summary, write_summary


def load_profile(profile_id: str) -> dict[str, Any]:
    """Load one profile JSON by id."""
    normalized = profile_id.strip().upper()
    if normalized not in PROFILE_IDS:
        raise FileNotFoundError(f"unknown profile: {profile_id}")
    path = PROFILE_DIR / f"{normalized}.json"
    if not path.exists():
        raise FileNotFoundError(f"profile file missing: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("profile_id") != normalized:
        raise ValueError(f"profile_id mismatch in {path}")
    return data


def run_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Run the minimal safe behavior for a profile."""
    profile_id = profile["profile_id"]
    if profile_id == "BASELINE_SAFE":
        flow = describe_existing_flow()
        return enforce_lab_ready_false({
            "final_status": "BASELINE_SAFE",
            "web_lab_review_ready": False,
            "generated_candidates": 0,
            "notes": [
                "Baseline documented only; core was not executed.",
                "multiagente_conn was not modified.",
                "research_workflows is opt-in infrastructure.",
                *flow["commands"],
            ],
        })
    return enforce_lab_ready_false({
        "final_status": normalize_status(profile.get("default_result_status")),
        "web_lab_review_ready": False,
        "generated_candidates": 0,
        "notes": [
            f"{profile_id} is not implemented in Phase A.",
            "No evidence was generated.",
            "No candidates were promoted.",
            f"Next phase: {profile.get('next_phase')}",
        ],
    })


def write_phase_a_record(profile: dict[str, Any], result: dict[str, Any]) -> None:
    """Append a single infrastructure-only ledger row."""
    append_record(LedgerRecord(
        candidate_id=f"PHASE_A_{profile['profile_id']}",
        route_type=profile.get("route_type", "infrastructure"),
        source_module="research_workflows.shared.profile_runner",
        missing_evidence="Profile is infrastructure-only in Phase A",
        recommended_next_action=str(profile.get("next_phase", "future phase")),
        final_status=result.get("final_status", profile.get("default_result_status")),
        lab_ready=False,
        web_lab_review_ready=False,
    ))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a safe research_workflows profile")
    parser.add_argument("--profile", required=True, help="Profile id to run")
    args = parser.parse_args(argv)

    try:
        profile = load_profile(args.profile)
        ensure_ledger_exists()
        result = run_profile(profile)
        write_phase_a_record(profile, result)
        summary = build_summary(profile, result)
        write_summary(summary)
    except Exception as exc:  # noqa: BLE001 - CLI should report clearly
        sys.stderr.write(f"[research_workflows] ERROR: {exc}\n")
        return 2

    sys.stdout.write(f"[research_workflows] profile={profile['profile_id']}\n")
    sys.stdout.write(f"[research_workflows] status={summary['final_status']}\n")
    sys.stdout.write("[research_workflows] lab_ready=False\n")
    for note in summary.get("notes", []):
        sys.stdout.write(f"- {note}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
