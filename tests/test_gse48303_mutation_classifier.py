"""Tests for the real GSE48303 driver-mutation classifier (PHASE 2 proof of concept).

All offline: a tiny fake series-matrix (temp .gz) for the parser, and synthetic matrices for the
leakage-free evaluation. No network, no real download needed.
"""
from __future__ import annotations

import gzip

import numpy as np

from branches.molecular_concept_constructor import gse48303_mutation_classifier as mc


def test_normalize_label_maps_driver_genes():
    assert mc.normalize_label("genotype/variation: KCNJ5 mutant") == "KCNJ5"
    assert mc.normalize_label("genotype/variation: CACNA1D mutant") == "CACNA1D"
    assert mc.normalize_label("ATP1A1 mutant") == "ATP1A1"
    assert mc.normalize_label("wild type") == "WILD_TYPE"
    assert mc.normalize_label("something else") == "OTHER"


def test_parse_series_matrix_tmp(tmp_path):
    p = tmp_path / "fake_series_matrix.txt.gz"
    content = (
        '!Sample_geo_accession\tGSM1\tGSM2\tGSM3\tGSM4\n'
        '!Sample_title\t"KCNJ5 a"\t"CACNA1D a"\t"KCNJ5 b"\t"ATP1A1 a"\n'
        '!Sample_characteristics_ch1\t"genotype/variation: KCNJ5 mutant"\t'
        '"genotype/variation: CACNA1D mutant"\t"genotype/variation: KCNJ5 mutant"\t'
        '"genotype/variation: ATP1A1 mutant"\n'
        '!series_matrix_table_begin\n'
        '"ID_REF"\tGSM1\tGSM2\tGSM3\tGSM4\n'
        '"p1"\t1.0\t2.0\t1.1\t3.0\n'
        '"p2"\t0.5\t0.6\t0.4\t0.7\n'
        '!series_matrix_table_end\n'
    )
    with gzip.open(p, "wt", encoding="utf-8") as fh:
        fh.write(content)
    parsed = mc.parse_series_matrix(p)
    assert parsed["labels"] == ["KCNJ5", "CACNA1D", "KCNJ5", "ATP1A1"]
    assert parsed["X"].shape == (4, 2)            # 4 samples x 2 probes
    assert parsed["sample_ids"] == ["GSM1", "GSM2", "GSM3", "GSM4"]


def _synthetic(separable: bool, seed: int = 0):
    rng = np.random.default_rng(seed)
    y = np.array(["A", "A", "A", "A", "B", "B", "B", "B", "C", "C", "C", "C"])
    X = rng.normal(size=(12, 60))
    if separable:
        for cls, shift_col in (("A", 0), ("B", 1), ("C", 2)):
            X[y == cls, shift_col] += 8.0          # strong class-specific signal
    return X, y


def test_loo_beats_chance_on_separable_data():
    X, y = _synthetic(separable=True)
    acc = mc.accuracy(y, mc.loo_predictions(X, y, k_features=10))
    assert acc >= 0.8, f"separable data should be classifiable, got {acc}"


def test_permutation_flags_random_data_as_no_signal():
    X, y = _synthetic(separable=False, seed=1)
    perm = mc.permutation_test(X, y, k_features=10, n_perm=40, seed=1)
    assert perm["p_value"] > 0.05, "pure noise must not look significant"
