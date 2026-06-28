"""Tests for the real ChEMBL CYP11B2/CYP11B1 selectivity adapter (PHASE 2).

Pure-logic tests run offline (no network). One optional smoke test hits ChEMBL and is skipped
when there is no network, so the autopilot loop never fails just because it is offline.
"""
from __future__ import annotations

import pytest

from branches.molecular_concept_constructor import chembl_real_adapter as ad


def test_aggregate_median_potency_filters_and_medians():
    acts = [
        {"molecule_chembl_id": "M1", "standard_value": "10", "standard_units": "nM", "standard_relation": "="},
        {"molecule_chembl_id": "M1", "standard_value": "30", "standard_units": "nM", "standard_relation": None},
        {"molecule_chembl_id": "M1", "standard_value": "20", "standard_units": "nM", "standard_relation": "="},
        {"molecule_chembl_id": "M2", "standard_value": "5", "standard_units": "uM", "standard_relation": "="},   # bad units
        {"molecule_chembl_id": "M3", "standard_value": "100", "standard_units": "nM", "standard_relation": ">"},  # censored
        {"molecule_chembl_id": "M4", "standard_value": "-1", "standard_units": "nM", "standard_relation": "="},   # non-positive
        {"molecule_chembl_id": "M5", "standard_value": None, "standard_units": "nM", "standard_relation": "="},   # missing
    ]
    agg = ad.aggregate_median_potency(acts)
    assert set(agg) == {"M1"}, "only M1 has valid exact nM measurements"
    assert agg["M1"]["median_nM"] == 20.0  # median(10, 20, 30)
    assert agg["M1"]["n"] == 3


def test_compute_selectivity_direction_score_and_ranking():
    b2 = {"A": {"median_nM": 10.0, "n": 2}, "B": {"median_nM": 100.0, "n": 1}}
    b1 = {"A": {"median_nM": 10000.0, "n": 1}}  # only A has a counter-target measurement
    rows = ad.compute_selectivity(b2, b1)
    by = {r["molecule_chembl_id"]: r for r in rows}

    assert by["A"]["has_counter_target_data"] is True
    assert by["A"]["selectivity_b1_over_b2"] == 1000.0          # 10000 / 10
    assert abs(by["A"]["pic50_cyp11b2"] - 8.0) < 1e-6           # 9 - log10(10)
    assert abs(by["A"]["selectivity_score"] - 11.0) < 1e-6      # 8 + log10(1000)

    assert by["B"]["has_counter_target_data"] is False
    assert by["B"]["selectivity_b1_over_b2"] is None
    assert abs(by["B"]["selectivity_score"] - 6.0) < 1e-6       # pIC50(7) - 1 penalty, no counter data

    assert rows[0]["molecule_chembl_id"] == "A", "molecules with real selectivity rank first"


def test_candidate_rows_schema_truth_and_no_overclaim():
    b2 = {"X": {"median_nM": 5.0, "n": 1}}
    b1 = {"X": {"median_nM": 50000.0, "n": 1}}
    rows = ad.build_candidate_rows(ad.compute_selectivity(b2, b1))
    r = rows[0]
    for field in ad.ROW_FIELDS:
        assert field in r, f"missing column {field}"
    assert r["truth_level"] == ad.TRUTH_REAL
    assert r["inference_source"] == ad.SRC_REAL
    assert "CYP11B2" in r["provenance"] and "CYP11B1" in r["provenance"]
    blob = " ".join(str(v) for v in r.values()).lower()
    for forbidden in ("cure", "treatment", "vaccine", "lab-ready", "lab_ready", "safe and effective"):
        assert forbidden not in blob, f"overclaim leaked: {forbidden}"


def test_no_counter_target_cannot_claim_selectivity():
    b2 = {"Z": {"median_nM": 1.0, "n": 1}}
    rows = ad.build_candidate_rows(ad.compute_selectivity(b2, {}))
    r = rows[0]
    assert r["has_counter_target_data"] is False
    assert r["selectivity_b1_over_b2"] is None
    assert "no counter-target data" in r["blockers"]


def test_chembl_network_smoke_optional():
    try:
        tid = ad.resolve_human_target("CYP11B2", timeout=20)
    except Exception:  # noqa: BLE001 - offline / EBI down: don't fail the suite
        pytest.skip("no network access to ChEMBL")
    assert tid and tid.startswith("CHEMBL"), f"unexpected target id {tid!r}"
