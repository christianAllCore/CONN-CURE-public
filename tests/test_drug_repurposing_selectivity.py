"""Contracts for the drug repurposing + selectivity falsifier engine."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import drug_repurposing_selectivity_engine as eng

_LATAM = {
    "HIGH_LATAM_FEASIBILITY", "MEDIUM_LATAM_FEASIBILITY",
    "LOW_LATAM_FEASIBILITY", "NOT_LATAM_FEASIBLE_NOW",
}
_FORBIDDEN_KEYS = {"dose", "SMILES", "smiles", "synthesis_route", "payload_recipe",
                   "administration_protocol"}


def test_no_candidate_is_actionable_or_lab_ready() -> None:
    for r in eng.build_catalog():
        assert r["lab_ready"] is False
        assert r["constructible_now"] is False
        assert r["clinical_recommendation"] is False
        assert r["requires_expert_review"] is True
        assert not (_FORBIDDEN_KEYS & set(r.keys()))
        assert set(eng.FORBIDDEN_OUTPUTS) <= set(r["forbidden_outputs_suppressed"])


def test_small_molecules_never_immunogenicity_or_fabricated_synergy() -> None:
    for r in eng.build_catalog():
        assert r["immunogenicity"] == "NOT_APPLICABLE_SMALL_MOLECULE"
        assert r["lincs_synergy"] == "DATA_GAP_BLOCKED"


def test_no_green_anywhere_and_htr4_only_capped() -> None:
    summary = eng.build_summary()
    assert summary["green_allowed"] is False
    assert summary["counts"]["green"] == 0
    for r in summary["candidates"]:
        assert "GREEN" not in str(r["status"]).upper()
        # HTR4-only concepts can never be better than AMBER_LOW.
        if r["target_relation"].get("HTR4") == "risk_only":
            assert r["status"] in {"AMBER_LOW", "DATA_GAP_BLOCKED", "RED_BLOCKED_TOXICITY"}


def test_cortisol_uncertainty_blocks_progression() -> None:
    for r in eng.build_catalog():
        rel = r["target_relation"]
        if rel.get("CYP11B1") == "risk":
            assert r["status"] == "RED_BLOCKED_TOXICITY"
        # If it touches steroidogenesis with unknown cortisol effect, it must be blocked.
        if rel.get("CYP11B2") in {"desired_downstream", "indirect", "direct"} and \
                rel.get("CYP11B1") == "unknown":
            assert r["status"] in {"DATA_GAP_BLOCKED", "RED_BLOCKED_TOXICITY"}


def test_latam_feasibility_is_categorical_never_decimal() -> None:
    for r in eng.build_catalog():
        assert r["latam_feasibility"] in _LATAM


def test_gates_demote_statin_and_keep_strong_leads() -> None:
    rows = {r["candidate_id"]: r for r in eng.build_catalog()}
    # Statin endangers cortisol -> RED (Gate D/E fired).
    assert rows["statin_cholesterol_substrate"]["status"] == "RED_BLOCKED_TOXICITY"
    # The two best-grounded, LATAM-cheap leads survive as AMBER_REVIEW.
    for cid in ("macrolide_kcnj5_mutant_block", "ccb_cav13_cacna1d"):
        assert rows[cid]["status"] == "AMBER_REVIEW"
        assert rows[cid]["latam_feasibility"] == "HIGH_LATAM_FEASIBILITY"
        assert rows[cid]["evidence"], "must carry real retrieved evidence"


def test_summary_and_branch_status_serializable() -> None:
    json.dumps(eng.build_summary())
    st = eng.build_branch_status()
    json.dumps(st)
    assert st["safety"]["green"] == 0
    assert st["safety"]["red"] >= 1
