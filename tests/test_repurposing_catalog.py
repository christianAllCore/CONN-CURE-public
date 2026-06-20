"""Contracts for the generic-drug repurposing hypothesis catalog (Hypothesis 9)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import repurposing
from branches.molecular_concept_constructor import engine


def test_repurposing_is_honest_and_never_lab_ready() -> None:
    summary = repurposing.build_summary()
    guard = summary["honesty_guard"]
    # The three corrections must be hard-coded as guards.
    assert guard["fabricates_lincs_synergy"] is False
    assert guard["runs_immunogenicity_on_small_molecules"] is False
    assert guard["predicts_cortisol_depletion_percent"] is False
    assert guard["relaxes_gates"] is False
    assert summary["lab_ready_allowed"] is False
    assert summary["counts"]["lab_ready"] == 0

    gates = []
    for row in summary["hypotheses"]:
        assert row["lab_ready"] is False
        assert row["constructible_now"] is False
        assert row["modality"] == "small_molecule_repurposing"
        # No fabricated synergy, ever.
        assert row["lincs_synergy"] == "DATA_GAP_BLOCKED"
        # netMHCpan does not apply to small molecules.
        assert row["immunogenicity"] == "NOT_APPLICABLE_SMALL_MOLECULE"
        # Every entry has a conceptual selectivity gate, never a predicted number.
        assert row["selectivity_gate"]
        assert "%" not in row["selectivity_gate"]
        assert "nM" not in row["selectivity_gate"]
        assert row["status"] in {"AMBER_REVIEW", "AMBER_LOW", "RED_BLOCKED"}
        gates.append(row["selectivity_gate"])
    # The B2-vs-B1 kill-criterion must still be present on the metabolic entries.
    assert any("B2-vs-B1" in g for g in gates)


def test_macrolide_kcnj5_is_catalogued_as_strongest_grounded() -> None:
    rows = {r["candidate_id"]: r for r in repurposing.build_repurposing_catalog()}
    mac = rows["macrolide_kcnj5_mutant_block"]
    assert mac["status"].startswith("AMBER")
    assert mac["family"] == "mutation_targeted"
    assert "KCNJ5" in mac["mechanism_hypothesis"] or "KCNJ5" in mac["selectivity_gate"]


def test_repurposing_combination_is_blocked_without_lincs() -> None:
    rows = {r["candidate_id"]: r for r in repurposing.build_repurposing_catalog()}
    combo = rows["metformin_plus_ccb_combo"]
    # The "1+1=5" synergy claim must be RED until real data exist.
    assert combo["status"] == "RED_BLOCKED"
    assert combo["lincs_synergy"] == "DATA_GAP_BLOCKED"


def test_repurposing_is_serializable_and_embedded_in_constructor() -> None:
    json.dumps(repurposing.build_summary())
    # The constructor surfaces the catalog so the existing GUI route shows it.
    constructor = engine.build_summary()
    assert "repurposing" in constructor
    assert constructor["repurposing"]["counts"]["total"] >= 3
    json.dumps(constructor)


def test_repurposing_writes_reports(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(repurposing, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(repurposing, "SUMMARY_JSON", tmp_path / "reports" / "repurposing_catalog.json")
    monkeypatch.setattr(repurposing, "HTML_PATH", tmp_path / "reports" / "repurposing_catalog.html")
    out = repurposing.write_reports()
    assert out["hypotheses"] >= 3
    assert (tmp_path / "reports" / "repurposing_catalog.json").exists()
    assert (tmp_path / "reports" / "repurposing_catalog.html").exists()
