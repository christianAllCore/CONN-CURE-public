"""Contracts for apa_blood_urine_signature_mutation_discovery_pipeline (honest, scalable, no human-use)."""
from __future__ import annotations

from branches.molecular_concept_constructor import apa_blood_urine_signature_mutation_discovery_pipeline as p


# 1-3: steroids / dynamic / CT alone cannot return EXACT
def test_steroids_only_not_exact() -> None:
    r = p.classify_sample({"steroid_kcnj5_pattern_strong": True})
    assert r["exact_detected"] is False
    assert r["classification"] in ("HIGH_PROBABILITY_KCNJ5", "MODERATE_PROBABILITY_KCNJ5")


def test_dynamic_only_not_exact() -> None:
    r = p.classify_sample({"dynamic_challenge_only": True})
    assert r["exact_detected"] is False
    assert p.GUARD["dynamic_can_confirm_exact_mutation"] is False
    # the dynamic-score helper hard-codes exact_mutation_possible=False
    assert p.dynamic_signature_score(1, 1, 1, 1, 1)["exact_mutation_possible"] is False


def test_ct_only_not_exact() -> None:
    r = p.classify_sample({"ct_only": True})
    assert r["exact_detected"] is False
    assert p.GUARD["ct_can_confirm_exact_mutation"] is False


# 4: germline positive is not somatic
def test_germline_not_somatic() -> None:
    r = p.classify_sample({"germline_familial_positive": True})
    assert r["germline_confirms_somatic"] is False
    assert r["exact_detected"] is False
    assert "familial" in r["germline_note"].lower()


# 5: sEV/LNA-ddPCR positive -> EXACT_RESEARCH_ONLY
def test_sev_ddpcr_positive_exact_research_only() -> None:
    r = p.classify_sample({"sev_lna_ddpcr_positive": True})
    assert r["classification"] == "EXACT_MUTATION_DETECTED_RESEARCH_ONLY"
    assert r["exact_detected"] is True
    r2 = p.classify_sample({"sev_lna_ddpcr_positive": True, "clinically_validated": True})
    assert r2["classification"] == "EXACT_MUTATION_CONFIRMED_CLINICAL"


# 6: no FFPE/tissue labels -> EXPLORATORY_ONLY
def test_no_labels_is_exploratory() -> None:
    ro = p.run(p.make_synthetic_cohort(80, with_labels=True), mode="exploratory",
               label_col="KCNJ5_G151R", do_feature_search=True, max_combinations=400)
    assert ro["has_tissue_labels"] is False
    assert ro["result"]["exploratory_only"] is True
    assert "EXPLORATORY_ONLY" in ro["result"]["secondary_flags"]


# 7: few samples -> SMALL_N_WARNING
def test_small_n_warning() -> None:
    r = p.classify_sample({"steroid_kcnj5_pattern": True, "n_per_class": 8, "has_tissue_labels": True})
    assert "SMALL_N_WARNING" in r["secondary_flags"]


# 8: medication confounding detected
def test_medication_confounding_detected() -> None:
    df = p.make_synthetic_cohort(60)
    flags = p.detect_medication_confounding(df)
    assert "any_medication_confounder" in flags.columns
    assert bool(flags["any_medication_confounder"].any()) is True


# 9: feature search uses cross-validation
def test_feature_search_uses_cv() -> None:
    df = p.make_synthetic_cohort(100, with_labels=True)
    norm = p.normalize_units(df)
    fdf, feats = p.generate_features(norm)
    s = p.feature_search(fdf, feats, fdf["KCNJ5_G151R"], max_combinations=300, max_subset=2)
    assert s["used_cv"] is True
    assert s["n_splits"] >= 2
    assert len(s["top_feature_sets"]) >= 1
    assert all("cv_auc" in t for t in s["top_feature_sets"])


# 10-11: cohort template + data dictionary generated
def test_init_template_generates_cohort_and_dictionary(tmp_path) -> None:
    tpl = p.init_template(tmp_path)
    from pathlib import Path
    assert Path(tpl["cohort_template"]).exists()
    assert Path(tpl["data_dictionary"]).exists()
    assert Path(tpl["unit_map"]).exists()


# 12: no vector, no dose, no therapy, no human-use
def test_no_vector_dose_therapy_humanuse() -> None:
    g = p.GUARD
    assert g["proposes_dose"] is False and g["proposes_human_use"] is False
    assert g["designs_vector"] is False and g["proposes_self_experiment"] is False


# 13: high score does not enable treatment/attack
def test_high_score_does_not_enable_treatment() -> None:
    r = p.classify_sample({"steroid_kcnj5_pattern_strong": True, "has_tissue_labels": True,
                           "internally_validated": True, "n_per_class": 200, "externally_validated": True})
    assert r["classification"] == "HIGH_PROBABILITY_KCNJ5"
    assert r["enables_treatment"] is False and r["enables_vector"] is False


# 14: a negative in blood/sEV does not exclude the mutation
def test_negative_does_not_exclude() -> None:
    r = p.classify_sample({"sev_negative": True})
    assert r["negative_excludes_mutation"] is False
    assert p.GUARD["negative_excludes_mutation"] is False


# 15: reports generate
def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(p, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(p, "EXEC_MD", tmp_path / "docs" / "APA_BLOOD_SIGNATURE_MUTATION_DISCOVERY_EXECUTIVE.md")
    ro = p.run(p.make_synthetic_cohort(80), mode="exploratory", do_feature_search=True, max_combinations=200)
    out = p.write_reports(ro, tmp_path / "reports")
    from pathlib import Path
    for f in ("blood_signature_data_dictionary.csv", "blood_signature_feature_search_results.csv",
              "blood_signature_validation_report.md", "blood_signature_red_team.md",
              "blood_signature_patient_level_predictions.csv", "BLOOD_SIGNATURE_EXECUTIVE.md"):
        assert (tmp_path / "reports" / f).exists()
    assert (tmp_path / "docs" / "APA_BLOOD_SIGNATURE_MUTATION_DISCOVERY_EXECUTIVE.md").exists()
    assert Path(out["features_file"]).exists()
