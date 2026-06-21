"""Contracts for apa_noninvasive_mutation_inference_engine (honest liquid-biopsy/steroid inference)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import apa_noninvasive_mutation_inference_engine as m


def test_steroid_profile_cannot_confirm_exact_mutation() -> None:
    r = m.build_inference({"steroid_18oxo_high": True, "steroid_panel_kcnj5_pattern": True})
    assert r["classification"] == "HIGH_PROBABILITY_KCNJ5"
    assert r["exact_confirmed"] is False


def test_clinical_and_ct_cannot_confirm_exact_mutation() -> None:
    assert m.build_inference({"clinical_kcnj5_pattern": True})["exact_confirmed"] is False
    assert m.build_inference({"ct_nodule": True})["exact_confirmed"] is False


def test_germline_is_not_somatic() -> None:
    r = m.build_inference({"germline_familial_positive": True})
    assert r["exact_confirmed"] is False
    assert "familial" in r["germline_note"].lower()
    assert m.GUARD["germline_equals_somatic"] is False


def test_ddpcr_positive_is_exact_but_research_only() -> None:
    r = m.build_inference({"ddpcr_positive": True})
    assert r["classification"] == "EXACT_MUTATION_CONFIRMED"
    assert r["status"] == "RESEARCH_ONLY"
    assert r["research_use_only"] is True
    # only clinical validation lifts it out of research-only
    r2 = m.build_inference({"ddpcr_positive": True, "clinically_validated": True})
    assert r2["status"] == "CLINICALLY_VALIDATED"


def test_kcnj5_hotspots_rank_highest_for_ddpcr() -> None:
    ranked = m._hotspot_priority_rank()
    top_two = {ranked[0]["mutation"], ranked[1]["mutation"]}
    assert top_two == {"G151R", "L168R"}
    for h in ranked[:2]:
        assert h["gene"] == "KCNJ5" and h["ddpcr_suitable"] is True


def test_plasma_cfDNA_low_sensitivity_research_only() -> None:
    bm = {x["method"]: x for x in m.LIQUID_BIOPSY}
    assert bm["peripheral_plasma_cfDNA"]["status"] == "RESEARCH_ONLY"
    assert "LOW" in bm["peripheral_plasma_cfDNA"]["sensitivity"].upper()


def test_sev_lna_ddpcr_is_early_evidence_not_speculative() -> None:
    bm = {x["method"]: x for x in m.LIQUID_BIOPSY}
    sev = bm["plasma_small_EV_exosomes"]
    assert sev["status"] == "RESEARCH_ONLY_WITH_EARLY_EVIDENCE"
    assert sev["status"] != "SPECULATIVE"
    # reported metrics recorded (as reported, with caveats)
    assert sev["reported_LOD"] == "<=0.05% MAF"
    assert sev["reported_sensitivity"] == "~64.58%"
    assert sev["reported_specificity"] == "~96.88%"
    assert sev["evidence_year"] == 2026
    assert "FFPE" in sev["validation_needed"]
    # honesty caveats preserved
    assert "NEGATIVE" in sev["limits"].upper() and "clinical standard" in sev["limits"].lower()


def test_sev_lna_ddpcr_positive_is_exact_but_research_only() -> None:
    r = m.build_inference({"sev_lna_ddpcr_positive": True})
    assert r["classification"] == "EXACT_MUTATION_CONFIRMED"
    assert r["status"] == "RESEARCH_ONLY"
    assert r["research_use_only"] is True


def test_exact_detection_ranking_puts_sev_first_steroid_last() -> None:
    rk = m.RANKING_EXACT_DETECTION
    assert rk[0]["rank"] == "A" and "exosom" in rk[0]["method"].lower()
    assert rk[0]["status"] == "RESEARCH_ONLY_WITH_EARLY_EVIDENCE"
    assert rk[-1]["rank"] == "D" and "steroid" in rk[-1]["method"].lower()
    assert rk[-1]["status"] == "INFERENCE_ONLY"


def test_no_vector_no_dose_no_human_use() -> None:
    assert m.GUARD["designs_vector"] is False
    assert m.GUARD["proposes_dose"] is False
    g = m.vector_safety_gate("design a vector to inject and treat")
    assert g["decision"] == "NOT_DESIGNED_FOR_HUMAN_USE"


def test_known_mutation_is_not_a_safe_vector() -> None:
    g = m.vector_safety_gate()
    assert g["known_mutation_means_safe_vector"] is False
    assert len(g["requirements_before_any_attack_concept"]) >= 5
    assert g["decision"] == "CANDIDATE_PERSONALIZATION_ONLY"


def test_no_green_lab_ready_false() -> None:
    s = m.build_summary()
    assert s["green_allowed"] is False and s["lab_ready_allowed"] is False


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(m, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(m, "EXEC_MD", tmp_path / "docs" / "APA_NONINVASIVE_MUTATION_EXECUTIVE.md")
    out = m.write_reports()
    for f in ("LIQUID_BIOPSY_METHODS.csv", "STEROID_FINGERPRINTS.csv", "MUTATION_HOTSPOT_PANEL.csv",
              "VECTOR_SAFETY_GATE.md"):
        assert (tmp_path / "reports" / f).exists()
    assert (tmp_path / "docs" / "APA_NONINVASIVE_MUTATION_EXECUTIVE.md").exists()
    assert out["methods"] >= 7
