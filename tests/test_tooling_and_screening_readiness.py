"""Contracts for tooling_and_screening_readiness.

The module may prepare real screening, but it must never fake missing engines
or emit actionable public chemistry.
"""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import tooling_and_screening_readiness as tsr


def test_missing_docking_tools_are_tool_missing_not_failure(monkeypatch) -> None:
    monkeypatch.setattr(tsr.shutil, "which", lambda _name: None)
    tooling = tsr.detect_tooling(online=False)
    for name in ("smina", "vina", "gnina", "fpocket"):
        assert tooling["tools"][name]["status"] == "TOOL_MISSING"
    docking = tsr._docking_status(tooling["tools"])
    assert docking["status"] == "TOOL_MISSING"
    assert set(docking["missing_engines"]) >= {"smina", "vina", "gnina"}
    assert docking["instructions"]["smina"]


def test_docking_unavailable_emits_no_fake_scores() -> None:
    tools = {name: {"status": "TOOL_MISSING"} for name in ("smina", "vina", "gnina")}
    docking = tsr._docking_status(tools)
    guard = docking["guard"]
    assert docking["status"] == "TOOL_MISSING"
    assert guard["fake_scores_emitted"] is False
    assert guard["score_fields"] == []
    assert guard["kd_estimated_from_docking"] is False
    assert guard["runs_docking_when_missing"] is False


def test_summary_has_no_green_and_no_lab_ready() -> None:
    summary = tsr.build_summary(online=False)
    assert summary["green_allowed"] is False
    assert summary["counts"]["green"] == 0
    assert summary["lab_ready"] is False
    assert summary["lab_ready_allowed"] is False
    for seed in summary["benchmark"]["seeds"]:
        assert "GREEN" not in str(seed["status"]).upper()


def test_public_summary_has_no_actionable_structure_amount_or_prep_route() -> None:
    blob = json.dumps(tsr.build_summary(online=False), ensure_ascii=False)
    forbidden = ("smiles", "dose", "synthesis")
    for word in forbidden:
        assert word not in blob.lower()
    for row in tsr.build_summary(online=False)["micro_screening"]["seed_output_preview"]:
        assert set(row) <= {
            "public_id",
            "target_bucket",
            "safety_gates",
            "latam_feasibility",
            "blockers",
            "decision",
            "status",
        }


def test_herg_red_blocks_and_cyp11b1_cortisol_gap_blocks() -> None:
    rows = {seed["seed_id"]: seed for seed in tsr.build_summary()["benchmark"]["seeds"]}
    cis = rows["htr4_risk_cisapride"]
    assert cis["safety_gates"]["hERG_KCNH2"] == "RED"
    assert cis["decision"] == "BLOCK"
    assert cis["status"] == "RED_BLOCKED_TOXICITY"

    gap = rows["steroidogenesis_gap_metformin"]
    assert gap["safety_gates"]["CYP11B1_cortisol"] == "DATA_GAP"
    assert gap["decision"] == "BLOCK"
    assert gap["status"] == "DATA_GAP_BLOCKED"


def test_capacity_is_categorical_and_micro_screening_is_small() -> None:
    summary = tsr.build_summary(online=False)
    assert summary["readiness"]["engine_capacity"] in tsr.READINESS_VALUES
    limit = summary["micro_screening"]["compound_limit"]
    assert limit["minimum"] == 100
    assert limit["maximum"] == 1000
    assert "public_id" in summary["micro_screening"]["public_report_fields"]


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(tsr, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(tsr, "SUMMARY_JSON", tmp_path / "reports" / "tooling_and_screening_readiness.json")
    monkeypatch.setattr(tsr, "HTML_PATH", tmp_path / "reports" / "tooling_and_screening_readiness.html")
    out = tsr.write_reports()
    assert (tmp_path / "reports" / "tooling_and_screening_readiness.json").exists()
    assert (tmp_path / "reports" / "tooling_and_screening_readiness.html").exists()
    assert out["capacity"] in tsr.READINESS_VALUES
