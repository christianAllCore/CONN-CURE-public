"""Contracts for apa_blood_signature_to_neoantigen_bridge (honest confidence tiering, no human-use)."""
from __future__ import annotations

from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as b


def _row(**kw):
    r = {c: "" for c in b.INPUT_COLUMNS}
    r.update(kw)
    return r


def test_probabilistic_kcnj5_not_confirmed() -> None:
    c = b.classify(_row(mutation_prediction_class="HIGH_PROBABILITY_KCNJ5", predicted_gene="KCNJ5",
                        kcnj5_likelihood_score="0.8"))
    assert c["mutation_tier"] == b.T_PROB
    assert c["mutation_tier"] not in (b.T_EXACT_BLOOD, b.T_EXACT_TISSUE)
    assert c["exact_mutation"] is False


def test_steroid_only_not_exact() -> None:
    c = b.classify(_row(steroid_signature_score="0.9", kcnj5_likelihood_score="0.7"))
    assert c["exact_mutation"] is False
    assert c["mutation_tier"] in (b.T_PROB, b.T_NO)


def test_sev_ddpcr_positive_exact_research_only() -> None:
    c = b.classify(_row(predicted_gene="KCNJ5", predicted_mutation="G151R",
                        sev_lna_ddpcr_positive="true", molecular_signal_result="positive"))
    assert c["mutation_tier"] == b.T_EXACT_BLOOD
    assert "PATIENT_SPECIFIC_PREDICTED_PANEL" in c["neoantigen_output_tiers"]


def test_ffpe_label_confirmed_by_tissue() -> None:
    c = b.classify(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                        hla_a_1="A*02:01"))
    assert c["mutation_tier"] == b.T_EXACT_TISSUE
    assert "TISSUE_CONFIRMED_PREDICTED_PANEL" in c["neoantigen_output_tiers"]


def test_missing_hla_needs_typing() -> None:
    c = b.classify(_row(tissue_gene="KCNJ5", tissue_mutation="L168R", ffpe_mutation_label="KCNJ5_L168R"))
    assert c["hla_status"] == "NEEDS_HLA_TYPING"
    assert "NEEDS_HLA_TYPING" in c["neoantigen_output_tiers"]


def test_hla_present_no_ms_presentation_unproven() -> None:
    c = b.classify(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                        hla_a_1="A*02:01", hla_b_1="B*07:02"))
    assert c["confidence_tier"] == b.T_PRES_UNPROVEN
    assert c["presentation_status"] == "PRESENTATION_UNPROVEN"


def test_ms_positive_presented_validated() -> None:
    c = b.classify(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                        hla_a_1="A*02:01", presentation_ms_status="positive"))
    assert c["confidence_tier"] == b.T_PRESENTED
    assert "PRESENTED_CANDIDATE" in c["neoantigen_output_tiers"]


def test_tcell_positive_recognized() -> None:
    c = b.classify(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                        hla_a_1="A*02:01", presentation_ms_status="positive", tcell_assay_status="positive"))
    assert c["confidence_tier"] == b.T_TCELL
    assert "FUNCTIONAL_T_CELL_CANDIDATE" in c["neoantigen_output_tiers"]


def test_no_netmhcpan_not_fabricated() -> None:
    bind = b.binding_for("CPEGIILRL", "A*02:01")
    assert bind["binding_status"] == "NEEDS_NETMHCPAN"
    assert bind["binding_score"] == "NA"
    assert b.GUARD["fabricates_binding"] is False


def test_no_sequence_needs_sequence_not_invented() -> None:
    # KCNJ5 G151R is NOT in ALREADY_IN_PROJECT and no local sequence -> NEEDS_SEQUENCE
    pep = b.generate_mutation_spanning_peptides("KCNJ5", "G151R", protein_sequence=None)
    assert pep["status"] == "NEEDS_SEQUENCE"
    assert pep["peptides"] == []
    assert b.GUARD["invents_sequence"] is False


def test_indel_support_limited() -> None:
    pep = b.generate_mutation_spanning_peptides("ATP2B3", "L425_V426del", protein_sequence="MABCDEFGHIK")
    assert pep["status"] == "INDEL_SUPPORT_LIMITED"


def test_no_therapy_vector_dose_humanuse_cure() -> None:
    g = b.GUARD
    assert not any((g["proposes_therapy"], g["proposes_vector"], g["proposes_dose"],
                   g["proposes_human_use"], g["declares_cure"], g["detection_enables_attack"]))
    c = b.classify(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                        hla_a_1="A*02:01", presentation_ms_status="positive", tcell_assay_status="positive"))
    assert c["enables_therapy"] is False and c["enables_attack"] is False and c["lab_ready"] is False


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(b, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(b, "EXEC_MD", tmp_path / "docs" / "APA_BLOOD_TO_NEOANTIGEN_BRIDGE_EXECUTIVE.md")
    out = b.write_reports(b.make_synthetic_cohort(), tmp_path / "reports")
    for f in ("blood_to_neoantigen_patient_summary.csv", "blood_to_neoantigen_candidates.csv",
              "blood_to_neoantigen_validation_gates.csv", "BLOOD_TO_NEOANTIGEN_EXECUTIVE.md"):
        assert (tmp_path / "reports" / f).exists()
    assert (tmp_path / "docs" / "APA_BLOOD_TO_NEOANTIGEN_BRIDGE_EXECUTIVE.md").exists()
    assert out["patients"] == 7


def test_template_generates(tmp_path) -> None:
    from pathlib import Path
    tpl = b.init_template(tmp_path)
    assert Path(tpl["csv"]).exists() and Path(tpl["data_dictionary"]).exists()


def test_patient_specific_requires_exact_or_tissue() -> None:
    prob = b.classify(_row(mutation_prediction_class="HIGH_PROBABILITY_KCNJ5", predicted_gene="KCNJ5",
                           kcnj5_likelihood_score="0.9"))
    assert "PROBABILISTIC_GENE_PANEL" in prob["neoantigen_output_tiers"]
    assert "PATIENT_SPECIFIC_PREDICTED_PANEL" not in prob["neoantigen_output_tiers"]
    assert "TISSUE_CONFIRMED_PREDICTED_PANEL" not in prob["neoantigen_output_tiers"]
    exact = b.classify(_row(predicted_gene="KCNJ5", predicted_mutation="G151R", sev_lna_ddpcr_positive="true"))
    assert "PATIENT_SPECIFIC_PREDICTED_PANEL" in exact["neoantigen_output_tiers"]


def test_smoke_cohort_tiers() -> None:
    proc = b.process_cohort(b.make_synthetic_cohort())
    tier = {s["patient_id"]: s["mutation_tier"] for s in proc["summaries"]}
    assert tier["A"] == b.T_NO
    assert tier["B"] == b.T_PROB
    assert tier["C"] == b.T_EXACT_BLOOD
    assert tier["D"] == b.T_EXACT_TISSUE
    assert tier["E"] == b.T_EXACT_TISSUE
    # F and G are tissue-confirmed at mutation level; their escalation is in confidence_tier
    out = {s["patient_id"]: s for s in proc["summaries"]}
    assert "PRESENTED_CANDIDATE" in out["F"]["neoantigen_output_tier"]
    assert "FUNCTIONAL_T_CELL_CANDIDATE" in out["G"]["neoantigen_output_tier"]
