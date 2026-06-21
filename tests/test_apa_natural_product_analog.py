"""Contracts for apa_natural_product_analog_discovery_engine (preclinical, no consumption)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import apa_natural_product_analog_discovery_engine as n


def _by_name():
    return {c["compound"]: c for c in n.build_candidates()}


def test_no_consumption_no_dose_no_green_do_not_self_use() -> None:
    s = n.build_summary()
    assert s["green_allowed"] is False and s["lab_ready_allowed"] is False
    assert n.GUARD["recommends_consumption"] is False
    assert n.GUARD["proposes_dose"] is False
    for c in s["candidates"]:
        assert c["do_not_self_use"] is True
        assert "DO_NOT_SELF_USE" in c["flags"]
        assert c["clinical_recommendation"] is False


def test_licorice_is_safety_risk_not_candidate() -> None:
    c = _by_name()["glycyrrhetinic_acid"]
    assert c["classification"] == "SAFETY_RISK_HIGH"
    assert c["natural_analog_preclinical_score"] == 0
    assert "WORSENS" in c["aldosterone_relevance"] or "HIGH" in str(c["potassium_risk"]).upper()


def test_diuretic_is_confounder_not_aldosterone() -> None:
    c = _by_name()["dandelion_extract"]
    assert c["classification"] == "DIURETIC_CONFUNDER"
    assert n.GUARD["bp_equals_aldosterone"] is False


def test_general_bp_only_not_priority() -> None:
    c = _by_name()["berberine"]
    assert c["classification"] in ("GENERAL_BP_ONLY", "NOT_APA_RELEVANT")
    assert c["natural_analog_preclinical_score"] == 0


def test_flavonoid_is_invitro_hypothesis_not_treatment() -> None:
    c = _by_name()["luteolin"]
    assert c["classification"] in ("NEEDS_IN_VITRO_VALIDATION", "TARGET_PREDICTION_ONLY", "STRUCTURAL_ANALOG_ONLY")
    assert "GREEN" not in c["classification"].upper()
    assert "HAC15" in c["next_in_vitro_assay"] or "H295R" in c["next_in_vitro_assay"]


def test_rdkit_tanimoto_actually_computed() -> None:
    # at least one natural product gets a real numeric Tanimoto vs a seed (RDKit installed)
    vals = [c["tanimoto_score"] for c in n.build_candidates() if isinstance(c["tanimoto_score"], (int, float))]
    assert vals and 0.0 <= max(vals) <= 1.0


def test_no_smiles_emitted_in_output() -> None:
    blob = json.dumps(n.build_summary())
    for d in n.SEED_DRUGS + n.NATURAL_PRODUCTS:
        if d.get("smiles"):
            assert d["smiles"] not in blob


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(n, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(n, "EXEC_MD", tmp_path / "docs" / "APA_NATURAL_PRODUCT_EXECUTIVE.md")
    out = n.write_reports()
    for f in ("SEED_DRUGS.csv", "NATURAL_ANALOG_CANDIDATES.csv", "NATURAL_PRODUCTS_REJECTED.csv"):
        assert (tmp_path / "reports" / f).exists()
    assert (tmp_path / "docs" / "APA_NATURAL_PRODUCT_EXECUTIVE.md").exists()
    assert out["candidates"] >= 8
