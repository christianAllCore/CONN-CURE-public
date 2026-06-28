"""Offline tests for the Kaggle and NVIDIA BioNeMo (ESMFold) real adapters (PHASE 2).

Pure-logic only (no network): dataset relevance/dedup for Kaggle, pLDDT parsing for ESMFold.
"""
from __future__ import annotations

from branches.molecular_concept_constructor import kaggle_real_adapter as kg
from branches.molecular_concept_constructor import nvidia_bionemo_adapter as nv


def test_kaggle_score_and_dedup_and_sort():
    raw = {
        "aldosterone": [
            {"ref": "u/apa", "title": "Adrenal aldosterone cohort", "subtitle": "steroid panel"},
            {"ref": "u/apa", "title": "dup", "subtitle": "dup"},  # duplicate ref -> dropped
        ],
        "misc": [
            {"ref": "u/cats", "title": "Cat images", "subtitle": "cute"},
        ],
    }
    rows = kg.normalize_datasets(raw)
    refs = [r["kaggle_ref"] for r in rows]
    assert refs.count("u/apa") == 1, "duplicate refs must be collapsed"
    assert rows[0]["kaggle_ref"] == "u/apa", "the on-topic dataset must rank first"
    assert rows[0]["relevance_score"] >= 2.0  # 'adrenal'+'aldosteron'+'steroid'
    assert rows[-1]["relevance_score"] == 0.0  # cats: no match
    assert "***redacted***" in rows[0]["provenance"], "kaggle token must never appear in provenance"


def test_kaggle_score_dataset_keywords():
    sc = kg.score_dataset("Cushing and cortisol study", "endocrine")
    assert sc["relevance_score"] >= 3.0
    assert "cushing" in sc["matched_terms"] and "cortisol" in sc["matched_terms"]


def test_esmfold_mean_plddt_parsing():
    pdb = "\n".join([
        "ATOM      1  CA  MET A   1      0.000   0.000   0.000  1.00 90.00           C",
        "ATOM      2  CB  MET A   1      1.000   0.000   0.000  1.00 10.00           C",  # not CA -> ignored
        "ATOM      3  CA  LYS A   2      3.800   0.000   0.000  1.00 70.00           C",
        "TER",
    ])
    out = nv.mean_plddt(pdb)
    assert out["n_residues"] == 2, "only CA atoms count"
    assert out["mean_plddt"] == 80.0  # mean(90, 70)
    assert out["confidence_band"] == "confident"


def test_esmfold_empty_pdb_is_unknown():
    out = nv.mean_plddt("HEADER only\nTER\n")
    assert out["mean_plddt"] is None
    assert out["confidence_band"] == "UNKNOWN"
