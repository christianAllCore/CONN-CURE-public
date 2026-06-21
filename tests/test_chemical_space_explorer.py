"""Contracts for the chemical_space_explorer (honest RDKit triage, no docking)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import chemical_space_explorer as cse

_LATAM = {"HIGH_LATAM_FEASIBILITY", "MEDIUM_LATAM_FEASIBILITY",
          "LOW_LATAM_FEASIBILITY", "NOT_LATAM_FEASIBLE_NOW"}
_FORBIDDEN_KEYS = {"dose", "SMILES", "smiles", "synthesis_route", "payload_recipe"}


def test_no_actionable_output_and_never_lab_ready() -> None:
    blob = json.dumps(cse.build_summary())
    for r in cse.build_catalog():
        assert r["lab_ready"] is False
        assert r["constructible_now"] is False
        assert r["clinical_recommendation"] is False
        assert not (_FORBIDDEN_KEYS & set(r.keys()))
    # No public input SMILES leaks into the serialized output.
    for smi in cse._INPUT_SMILES.values():
        if smi:
            assert smi not in blob


def test_no_green_and_htr4_only_capped() -> None:
    s = cse.build_summary()
    assert s["green_allowed"] is False and s["counts"]["green"] == 0
    for r in s["candidates"]:
        assert "GREEN" not in str(r["status"]).upper()
        if r["target_logic"].get("HTR4") == "risk_marker_only":
            assert r["status"] in {"AMBER_LOW", "DATA_GAP_BLOCKED", "RED_BLOCKED_TOXICITY"}


def test_docking_is_tool_missing_and_cannot_make_lab_ready() -> None:
    for r in cse.build_catalog():
        assert r["computational_evidence"]["docking_status"] == "TOOL_MISSING"
        assert r["lab_ready"] is False


def test_environment_reports_missing_tools_and_unconfigured_sources() -> None:
    env = cse.detect_environment()
    assert env["smina"]["status"] == "NOT_INSTALLED"
    assert env["sources"]["ZINC22"] == "NOT_CONFIGURED"
    assert env["sources"]["Enamine_REAL"] == "NOT_CONFIGURED"


def test_latam_is_categorical_never_decimal() -> None:
    for r in cse.build_catalog():
        assert r["latam_feasibility"] in _LATAM


def test_herg_red_forces_red_and_cortisol_gap_blocks() -> None:
    rows = {r["candidate_id"]: r for r in cse.build_catalog()}
    # Cisapride: withdrawn for QT -> hERG RED -> must be RED.
    assert rows["cisapride_htr4_riskmarker"]["status"] == "RED_BLOCKED_TOXICITY"
    # Metformin: steroidogenesis axis + cortisol DATA_GAP -> cannot progress.
    assert rows["metformin_mtor"]["status"] == "DATA_GAP_BLOCKED"


def test_rdkit_actually_runs_on_known_structures() -> None:
    rows = {r["candidate_id"]: r for r in cse.build_catalog()}
    rd = rows["cinnarizine_cav13"]["computational_evidence"]["rdkit_filters"]
    assert rd["status"] == "COMPUTED"
    assert isinstance(rd["mol_weight"], (int, float)) and rd["mol_weight"] > 0
    assert "bbb_risk_heuristic" in rd
    # Compounds without an embedded public structure degrade gracefully.
    mac = rows["clarithromycin_kcnj5"]["computational_evidence"]["rdkit_filters"]
    assert mac["status"] == "DATA_GAP_NO_PUBLIC_STRUCTURE"


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cse, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(cse, "SUMMARY_JSON", tmp_path / "reports" / "chemical_space_explorer.json")
    monkeypatch.setattr(cse, "HTML_PATH", tmp_path / "reports" / "chemical_space_explorer.html")
    monkeypatch.setattr(cse, "DOCS", tmp_path / "docs")
    out = cse.write_reports()
    assert (tmp_path / "reports" / "chemical_space_explorer.json").exists()
    assert (tmp_path / "reports" / "chemical_space_explorer.html").exists()
    assert out["candidates"] >= 5
