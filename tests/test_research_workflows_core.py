"""Tests for research_workflows Phase A safe scaffold."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE_DIR = ROOT / "research_workflows" / "profiles"
LEDGER = ROOT / "research_workflows" / "reports" / "evidence_ledger.csv"
SUMMARY = ROOT / "research_workflows" / "reports" / "summary.json"


def run_profile(profile: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "research_workflows.shared.profile_runner", "--profile", profile],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def test_profiles_exist_and_loadable():
    expected = {
        "BASELINE_SAFE",
        "DATASET_HUNTER",
        "HYPOTHESIS_EXPANSION_COUNCIL",
        "IMMUNOPEPTIDOMICS_MS_COUNCIL",
        "PET_MOLECULAR_IMAGING_COUNCIL",
        "THERANOSTIC_FEASIBILITY_COUNCIL",
        "ABLATION_FEASIBILITY_COUNCIL",
        "WEBLAB_REDTEAM",
    }
    found = {p.stem for p in PROFILE_DIR.glob("*.json")}
    assert expected <= found
    for profile_id in expected:
        data = json.loads((PROFILE_DIR / f"{profile_id}.json").read_text(encoding="utf-8"))
        assert data["profile_id"] == profile_id
        assert data["lab_ready_policy"] == "always_false"


def test_baseline_safe_runs_without_core_execution():
    proc = run_profile("BASELINE_SAFE")
    assert proc.returncode == 0, proc.stderr
    assert "profile=BASELINE_SAFE" in proc.stdout
    assert "lab_ready=False" in proc.stdout
    assert "python main.py" in proc.stdout


def test_unimplemented_profiles_fail_soft():
    proc = run_profile("DATASET_HUNTER")
    assert proc.returncode == 0, proc.stderr
    assert "DATA_GAP_BLOCKED" in proc.stdout
    assert "No evidence was generated" in proc.stdout


def test_missing_profile_fails_clearly():
    proc = run_profile("DOES_NOT_EXIST")
    assert proc.returncode != 0
    assert "unknown profile" in proc.stderr


def test_ledger_has_required_columns_and_no_lab_ready():
    run_profile("BASELINE_SAFE")
    with LEDGER.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert "lab_ready" in reader.fieldnames
        assert "web_lab_review_ready" in reader.fieldnames
        rows = list(reader)
    assert rows
    assert all(str(row["lab_ready"]).lower() in {"false", "0"} for row in rows)


def test_summary_lab_ready_always_false():
    run_profile("WEBLAB_REDTEAM")
    data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert data["lab_ready"] is False
    assert data["lab_ready_count"] == 0
    assert data["web_lab_review_ready"] is False


def test_weblab_review_ready_is_not_lab_ready():
    from research_workflows.shared.guards import ensure_no_lab_ready
    out = ensure_no_lab_ready({"web_lab_review_ready": True, "lab_ready": True})
    assert out["web_lab_review_ready"] is True
    assert out["lab_ready"] is False
    assert out["lab_ready_count"] == 0


def test_no_new_research_workflows_logic_under_branches():
    branch_paths = list((ROOT / "branches").glob("**/*research_workflows*"))
    assert branch_paths == []
