"""Contracts for apa_surfaceome_and_gate_discovery_engine (AND/NOT-gate combinatorics)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import apa_surfaceome_and_gate_discovery_engine as g


def _combos():
    return {c["combo_id"]: c for c in g.build_combos()}


def test_no_attack_without_identity_no_green_no_dose() -> None:
    s = g.build_summary()
    assert s["green_allowed"] is False and s["lab_ready_allowed"] is False
    combos = g.build_combos()
    classes = {c["classification"] for c in combos}
    # no forbidden status labels exist as classifications
    assert not any(("GREEN" in k) or ("CURE_READY" in k) or ("HUMAN_USE" in k) or ("DOSE" in k)
                   for k in classes)
    # any ATTACK class must include mutation identity (hard rule)
    for c in combos:
        if c["classification"].startswith("ATTACK"):
            assert c["includes_mutation_identity"] is True


def test_cxcr4_alone_is_localization_not_attack() -> None:
    c = _combos()["CXCR4"]
    assert c["classification"] == "LOCALIZATION_ONLY"


def test_cyp11b2_alone_is_functional_not_cure() -> None:
    c = _combos()["CYP11B2"]
    assert c["classification"] == "FUNCTIONAL_SUPPRESSION_ONLY"


def test_htr4_penalizes_vital_organs() -> None:
    # HTR4 alone carries heavy heart/brain/gut penalty.
    c = _combos()["HTR4"]
    assert c["organ_penalty"] >= 8.0


def test_mc2r_penalizes_adrenal_normal() -> None:
    # MC2R is HIGH in normal adrenal -> reflected in catalog.
    assert g._BY_ID["MC2R"]["organ"]["adrenal_normal"] == "HIGH"


def test_surface_plus_cyp11b2_plus_mutation_beats_surface_alone() -> None:
    combos = _combos()
    base = combos["GIPR"]["final_score"]
    richer = combos["GIPR+CYP11B2+MUT"]["final_score"]
    assert richer > base
    assert combos["GIPR+CYP11B2+MUT"]["classification"].startswith("ATTACK")


def test_not_gates_improve_safety() -> None:
    # For a combo with vital-organ sharing, NOT-gates raise the safety score.
    c = _combos()["HTR4+CYP11B2"]
    assert c["safety_score"] >= c["safety_score_no_not"]


def test_latam_routes_avoid_pet() -> None:
    for c in g.build_combos():
        if c["latam_pilotable"]:
            assert "CXCR4" not in c["positive_keys"] or c["classification"] != "LOCALIZATION_ONLY"


def test_no_fabricated_data_uses_data_gap() -> None:
    # SSTR2 has weak APA evidence -> DATA_GAP marker, never invented HIGH.
    assert g._BY_ID["SSTR2"]["apa"] == "DATA_GAP"


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(g, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(g, "EXEC_MD", tmp_path / "docs" / "APA_SURFACEOME_AND_GATE_EXECUTIVE.md")
    out = g.write_reports()
    assert (tmp_path / "reports" / "APA_AND_GATE_COMBOS.csv").exists()
    assert (tmp_path / "reports" / "APA_SURFACEOME_TARGETS.csv").exists()
    assert (tmp_path / "docs" / "APA_SURFACEOME_AND_GATE_EXECUTIVE.md").exists()
    assert out["combos"] >= 20
