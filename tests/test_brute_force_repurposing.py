"""Contracts for the approved-drug repurposing matrix (no SMILES, no cure, no GREEN)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import brute_force_repurposing_matrix as bf
from branches.molecular_concept_constructor import chemical_space_explorer as cse

_LATAM = {"HIGH_LATAM_FEASIBILITY", "MEDIUM_LATAM_FEASIBILITY",
          "LOW_LATAM_FEASIBILITY", "NOT_LATAM_FEASIBLE_NOW"}


def test_no_smiles_no_green_no_lab_ready() -> None:
    summary = bf.build_summary()
    blob = json.dumps(summary)
    assert summary["green_allowed"] is False and summary["counts"]["green"] == 0
    # No public input SMILES (approved-drug structures) leak into the output.
    for smi in list(cse._INPUT_SMILES.values()) + list(bf._EXTRA_SMILES.values()):
        if smi:
            assert smi not in blob
    for r in bf.build_matrix():
        assert r["lab_ready"] is False
        assert r["constructible_now"] is False
        assert r["clinical_recommendation"] is False
        assert "GREEN" not in str(r["status"]).upper()
        assert "smiles" not in {k.lower() for k in r.keys()}
        assert r["latam_feasibility"] in _LATAM


def test_iron_gates_block_correctly() -> None:
    rows = {r["name"]: r for r in bf.build_matrix()}
    # Gate 3: cisapride withdrawn for QT -> hERG RED -> RED.
    assert rows["cisapride"]["status"] == "RED_BLOCKED_TOXICITY"
    # Gate 1: metyrapone suppresses cortisol (CYP11B1 RED) -> RED (anti-cortisol control).
    assert rows["metyrapone"]["status"] == "RED_BLOCKED_TOXICITY"
    # Gate 1: metformin steroidogenesis axis + cortisol DATA_GAP -> blocked.
    assert rows["metformin"]["status"] == "DATA_GAP_BLOCKED"
    # Cav1.3 leads survive as AMBER_REVIEW.
    assert rows["cinnarizine"]["status"] == "AMBER_REVIEW"


def test_opportunity_index_is_bounded_ordinal_not_affinity() -> None:
    assert bf.GUARD["fabricates_affinity_or_kd"] is False
    assert bf.GUARD["opportunity_index_is_triage_ordinal_not_affinity"] is True
    for r in bf.build_matrix():
        assert isinstance(r["opportunity_index"], int)
        assert 0 <= r["opportunity_index"] <= 100
        # RED candidates cannot rank as opportunities.
        if r["status"] == "RED_BLOCKED_TOXICITY":
            assert r["opportunity_index"] == 0


def test_rdkit_runs_and_chembl_offline_is_not_fabricated() -> None:
    rows = {r["name"]: r for r in bf.build_matrix(online=False)}
    assert rows["cinnarizine"]["rdkit_status"] == "COMPUTED"
    assert isinstance(rows["cinnarizine"]["gate2_tpsa"], (int, float))
    # Offline: ChEMBL id is honestly unresolved, never invented.
    for r in rows.values():
        assert r["chembl_id"] == "RESOLVE_ONLINE"


def test_reports_and_csv_generate_without_smiles(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(bf, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(bf, "SUMMARY_JSON", tmp_path / "reports" / "brute_force_repurposing_matrix.json")
    monkeypatch.setattr(bf, "HTML_PATH", tmp_path / "reports" / "brute_force_repurposing_matrix.html")
    monkeypatch.setattr(bf, "CSV_PATH", tmp_path / "reports" / "brute_force_repurposing_matrix.csv")
    out = bf.write_reports()
    assert (tmp_path / "reports" / "brute_force_repurposing_matrix.json").exists()
    csv_text = (tmp_path / "reports" / "brute_force_repurposing_matrix.csv").read_text(encoding="utf-8")
    assert "name" in csv_text and "opportunity_index" in csv_text
    for smi in list(cse._INPUT_SMILES.values()) + list(bf._EXTRA_SMILES.values()):
        if smi:
            assert smi not in csv_text
    assert out["compounds"] >= 6
