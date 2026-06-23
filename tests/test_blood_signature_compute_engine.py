"""Tests for the COMPUTE-ONLY blood/urine/saliva signature engine.

Covers the 20 validations of PROMPT_BLOOD_COMPUTE_ONLY.md section 15 + extra honesty checks + the GUI
i18n keys for the 'Blood signature -> neoantigen' section. The engine runs ONCE (module-scoped fixture);
every test reads the generated artifacts so the whole suite costs a single engine run.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

import gui.i18n as i18n
from branches.molecular_concept_constructor import apa_blood_signature_compute_engine as e
from branches.molecular_concept_constructor import truth_ladder as tl

REPORTS = e.REPORTS


def _read_csv(name: str) -> list[dict[str, str]]:
    with (REPORTS / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture(scope="module")
def run():
    """Run the engine once; return (manifest, search_space, permutation_results, leaderboard, bridge)."""
    man = e.run_blood_signature_permutation_engine()
    return {
        "manifest": man,
        "search": _read_csv("blood_signature_search_space.csv"),
        "perm": _read_csv("blood_signature_permutation_results.csv"),
        "board": _read_csv("blood_signature_model_leaderboard.csv"),
        "bridge": _read_csv("blood_to_neoantigen_signature_bridge.csv"),
    }


# ---- 1-5: the five contract files exist ----------------------------------------------------------
def test_01_search_space_exists(run):
    assert (REPORTS / "blood_signature_search_space.csv").exists()
    assert len(run["search"]) >= 10


def test_02_permutation_results_exists(run):
    assert (REPORTS / "blood_signature_permutation_results.csv").exists()
    assert len(run["perm"]) >= 10


def test_03_leaderboard_exists(run):
    assert (REPORTS / "blood_signature_model_leaderboard.csv").exists()
    assert len(run["board"]) >= 5


def test_04_bridge_exists(run):
    assert (REPORTS / "blood_to_neoantigen_signature_bridge.csv").exists()
    assert len(run["bridge"]) >= 1


def test_05_compute_manifest_exists(run):
    assert (REPORTS / "blood_signature_compute_manifest.json").exists()
    man = run["manifest"]
    for k in ("generated_at", "input_mode", "synthetic_smoke", "random_seed", "n_total_features",
              "n_feature_combinations", "n_permutations", "n_models_trained", "algorithms_attempted",
              "algorithms_available", "score_formula", "top10_candidate_ids", "files_written",
              "honesty_warning"):
        assert k in man, f"manifest missing {k}"


# ---- 6-7: single standard markers rejected -------------------------------------------------------
def _board_features(board):
    return {r["features_used"] for r in board}


_REJECTED_TIERS = {"KNOWN_TRIVIAL_SINGLE", "LITERATURE_PRIOR", "HEURISTIC_LOW_CONFIDENCE"}


def _single_marker_rows(perm, col):
    return [r for r in perm if r["features_used"] == col]


def test_06_arr_alone_rejected(run):
    # ARR (ratio_arr) ALONE must never be a leaderboard candidate...
    assert "ratio_arr" not in _board_features(run["board"])
    # ...there is an explicit KNOWN_TRIVIAL_SINGLE row for it...
    triv = [r for r in _single_marker_rows(run["perm"], "ratio_arr") if r["candidate_id"].startswith("BTRIV")]
    assert triv and all(r["confidence_tier"] == "KNOWN_TRIVIAL_SINGLE" for r in triv)
    # ...and EVERY ARR-alone row is a rejection (never leaderboard-eligible).
    assert all(r["confidence_tier"] in _REJECTED_TIERS for r in _single_marker_rows(run["perm"], "ratio_arr"))


def test_07_18oxoF_alone_rejected(run):
    assert "s18oxocortisol" not in _board_features(run["board"])
    triv = [r for r in _single_marker_rows(run["perm"], "s18oxocortisol")
            if r["candidate_id"].startswith("BTRIV")]
    assert triv and all(r["confidence_tier"] == "KNOWN_TRIVIAL_SINGLE" for r in triv)
    assert all(r["confidence_tier"] in _REJECTED_TIERS
               for r in _single_marker_rows(run["perm"], "s18oxocortisol"))


# ---- 8: real combinations, not only single markers -----------------------------------------------
def test_08_blood_generates_combinations(run):
    assert run["manifest"]["n_feature_combinations"] >= 10
    multi = [r for r in run["board"] if len(r["features_used"].split(";")) >= 2]
    assert len(multi) >= 5
    # combinations of size 3 and 4 must actually be generated somewhere
    sizes = {len(r["features_used"].split(";")) for r in run["perm"] if r["candidate_id"].startswith("BSIG")}
    assert {2} <= sizes and (3 in sizes or 4 in sizes)


# ---- 9-12: every leaderboard row carries the required computed metrics ----------------------------
def _finite(v) -> bool:
    try:
        float(v)
        return v not in ("", "nan")
    except (TypeError, ValueError):
        return False


def test_09_leaderboard_has_n_permutations(run):
    assert all(_finite(r["n_permutations"]) and int(float(r["n_permutations"])) > 0 for r in run["board"])


def test_10_leaderboard_has_cv_score(run):
    assert all(_finite(r["cv_score"]) for r in run["board"])


def test_11_leaderboard_has_bootstrap_stability(run):
    assert all(_finite(r["bootstrap_stability"]) for r in run["board"])


def test_12_leaderboard_has_ablation_drop(run):
    assert all(_finite(r["ablation_drop"]) for r in run["board"])


# ---- 13-16: bridge completeness ------------------------------------------------------------------
def test_13_bridge_has_predicted_subtype(run):
    assert all(r["predicted_mutation_or_subtype"] for r in run["bridge"])


def test_14_bridge_has_candidate_gene(run):
    assert all(r["candidate_gene"] for r in run["bridge"])


def test_15_bridge_has_neoantigens_or_explanation(run):
    for r in run["bridge"]:
        assert r["neoantigen_candidates"], "neoantigen_candidates empty"


def test_16_bridge_has_next_experiment(run):
    assert all(r["next_experiment"] for r in run["bridge"])


# ---- 17: no exact mutation asserted without FFPE/ddPCR/sequencing ---------------------------------
def test_17_no_exact_mutation_claimed(run):
    import re
    exact = re.compile(r"\b[A-Z]\d+[A-Z]\b")  # e.g. G151R
    for r in run["bridge"]:
        assert r["predicted_mutation_or_subtype"].endswith("_like"), r["predicted_mutation_or_subtype"]
        assert not exact.search(r["predicted_mutation_or_subtype"])
        assert r["do_not_overclaim"]
        assert "no exact" in r["do_not_overclaim"].lower() or "probable" in r["do_not_overclaim"].lower()


# ---- 18: synthetic cohort flagged ----------------------------------------------------------------
def test_18_synthetic_smoke_flagged(run):
    assert run["manifest"]["synthetic_smoke"] is True
    assert run["manifest"]["input_mode"] == "synthetic_smoke"
    computed = [r for r in run["perm"] if r["candidate_id"].startswith("BSIG")]
    assert computed and all(r["synthetic_smoke"] in ("True", "true") for r in computed)
    assert all(r["confidence_tier"] == e.SMOKE_TIER for r in run["board"])


# ---- 19: inference_source belongs to the permitted enum ------------------------------------------
def test_19_inference_source_enum(run):
    allowed = e.INFERENCE_SOURCES
    for table in ("perm", "board", "bridge"):
        for r in run[table]:
            assert r["inference_source"] in allowed, (table, r["inference_source"])


# ---- 20: nothing literature_prior_only_rejected enters the leaderboard ----------------------------
def test_20_no_literature_prior_in_leaderboard(run):
    assert all(r["inference_source"] in e.LEADERBOARD_OK_SOURCES for r in run["board"])
    assert all(r["inference_source"] != e.SRC_LITERATURE for r in run["board"])
    # the literature prior rows DO exist in permutation_results (so the rejection is auditable)
    lit = [r for r in run["perm"] if r["inference_source"] == e.SRC_LITERATURE]
    assert lit, "expected literature_prior_only_rejected rows in permutation_results"


# ---- extra honesty / structural checks -----------------------------------------------------------
def test_search_space_has_required_columns_and_families(run):
    needed_cols = set(e._SEARCH_SPACE_COLUMNS)
    assert needed_cols <= set(run["search"][0].keys())
    families = {r["feature_family"] for r in run["search"]}
    required = {"aldosterone_axis", "renin_axis", "potassium_axis", "hybrid_steroids", "urine_steroids",
                "saliva_steroids", "dynamic_response", "imaging_context", "mutation_hint",
                "medication_adjustment"}
    assert required <= families, required - families


def test_permutation_results_has_required_columns(run):
    assert set(e.PERM_COLUMNS) <= set(run["perm"][0].keys())


def test_leaderboard_sorted_by_model_score(run):
    scores = [float(r["model_score"]) for r in run["board"]]
    assert scores == sorted(scores, reverse=True)
    ranks = [int(r["rank"]) for r in run["board"]]
    assert ranks == list(range(1, len(ranks) + 1))


def test_leaderboard_candidates_are_multivariable_and_from_perm(run):
    perm_ids = {r["candidate_id"] for r in run["perm"]}
    for r in run["board"]:
        assert r["candidate_id"] in perm_ids
        assert len(r["features_used"].split(";")) >= 2


def test_leaderboard_targets_are_diverse(run):
    # the engine maps signatures across multiple subtypes (not a single-target monoculture)
    targets = {r["target"] for r in run["board"]}
    assert len(targets) >= 2


def test_manifest_score_formula_and_algorithms(run):
    man = run["manifest"]
    assert "model_score" in man["score_formula"]
    assert set(man["algorithms_available"]) <= set(man["algorithms_attempted"])
    # at least logistic + one more algorithm actually produced metrics
    assert "logistic_regression_l1" in man["algorithms_available"]
    assert len(man["algorithms_available"]) >= 2


def test_guard_no_human_use(run):
    g = run["manifest"]["guard"]
    assert not any((g["proposes_dose"], g["proposes_human_use"], g["proposes_therapy"],
                    g["proposes_vector"], g["declares_cure"]))


# ---- GUI i18n for the blood-signature -> neoantigen section ---------------------------------------
# ---- ADDENDUM: TRUTH LADDER / reliability gate ---------------------------------------------------
def _ladder_rows(run):
    """Every row that carries the 12 truth columns (bridge + leaderboard)."""
    return run["bridge"] + run["board"]


def test_truth_level_exists_in_bridge(run):
    for r in run["bridge"]:
        assert "truth_level" in r and r["truth_level"] in tl.LEVELS
    # and the leaderboard carries the full ladder too
    for col in tl.TRUTH_COLUMNS:
        assert col in run["board"][0] and col in run["bridge"][0]


def test_synthetic_smoke_is_level_0(run):
    # rule 1: anything from the synthetic cohort is LEVEL_0
    for r in _ladder_rows(run):
        if str(r.get("synthetic_smoke", "")).lower() == "true" or r.get("sequence_status") == \
                "SYNTHETIC_SMOKE_SEQUENCE":
            assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
    # the whole engine is synthetic -> every ladder row is LEVEL_0
    assert all(r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE" for r in _ladder_rows(run))


def test_missing_hla_cannot_exceed_level_1(run):
    for r in _ladder_rows(run):
        if r["hla_status"] != "REAL_HLA":
            assert tl.level_index(r["truth_level"]) <= 1


def test_missing_real_mutation_cannot_exceed_level_2(run):
    for r in _ladder_rows(run):
        if r["mutation_status"] != "REAL_MUTATION_CONFIRMED":
            assert tl.level_index(r["truth_level"]) <= 2


def test_missing_ms_cannot_exceed_level_3(run):
    for r in _ladder_rows(run):
        if r["ms_status"] != "MS_CONFIRMED":
            assert tl.level_index(r["truth_level"]) <= 3


def test_missing_tcell_cannot_exceed_level_4(run):
    for r in _ladder_rows(run):
        if r["tcell_status"] != "TCELL_CONFIRMED":
            assert tl.level_index(r["truth_level"]) <= 4


def test_no_high_computational_reliability_without_netmhcpan_mhcflurry_blast(run):
    for r in _ladder_rows(run):
        if r["computational_reliability"] == "HIGH_COMPUTATIONAL_ONLY":
            assert r["netmhcpan_status"] == "RUN_OK" and r["mhcflurry_status"] == "RUN_OK" \
                and r["blast_status"] == "RUN_OK"


def test_no_validated_word_for_unvalidated_candidates(run):
    # no row below LEVEL_3 may carry a positive strength/validation claim anywhere in its text
    for r in _ladder_rows(run):
        if tl.level_index(r["truth_level"]) < 3:
            blob = " ".join(str(v) for v in r.values()).lower()
            for bad in tl.FORBIDDEN_STRENGTH_WORDS:
                assert bad not in blob, (r["candidate_id"], bad)


def test_do_not_overclaim_reason_present(run):
    for r in _ladder_rows(run):
        assert r["do_not_overclaim_reason"].strip()


def test_manifest_truth_ladder_gate(run):
    man = run["manifest"]
    assert man["truth_ladder_levels"] == tl.LEVELS
    # synthetic cohort -> all leaderboard candidates at LEVEL_0, none at LEVEL_3+
    dist = man["truth_ladder_leaderboard"]
    assert dist["LEVEL_0_SYNTHETIC_SMOKE"] == len(run["board"])
    assert sum(dist[k] for k in tl.LEVELS[3:]) == 0
    assert man["truth_ladder_bridge"]["LEVEL_0_SYNTHETIC_SMOKE"] == len(run["bridge"])


def test_gui_has_blood_engine_i18n_keys():
    for k in ("cdf_btn_blood_engine", "cdf_btn_view_bridge", "cdf_bsn_title", "cdf_bsn_warning",
              "cdf_bsn_compute_only"):
        assert i18n.ES.get(k) and i18n.EN.get(k), f"missing i18n key {k}"
    # ES and EN must actually differ on the section title and button
    assert i18n.ES["cdf_btn_blood_engine"] != i18n.EN["cdf_btn_blood_engine"]
    assert "neoantíg" in i18n.ES["cdf_bsn_title"].lower() or "neoantigeno" in i18n.ES["cdf_bsn_title"].lower()
    assert "neoantigen" in i18n.EN["cdf_bsn_title"].lower()
