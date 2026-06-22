"""Contracts for apa_master_mutation_to_peptide_permutator (honest master orchestrator)."""
from __future__ import annotations

from branches.molecular_concept_constructor import apa_master_mutation_to_peptide_permutator as m
from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as br


def _row(**kw):
    r = {c: "" for c in m.MASTER_COLUMNS}
    r.update(kw)
    return r


def _cohort():
    return {p["patient_id"]: p for p in [pp["summary"] for pp in
            [m.process_patient(r) for r in m.make_synthetic_cohort()]]}


def test_no_evidence_is_exploratory() -> None:
    p = m.process_patient(_row(patient_id="A", aldosterone="12", renin="1.2"))
    assert p["summary"]["analysis_mode"] == "EXPLORATORY_ONLY"
    assert p["summary"]["mutation_tier"] == br.T_NO


def test_steroids_only_not_exact() -> None:
    p = m.process_patient(_row(mutation_prediction_class="HIGH_PROBABILITY_KCNJ5", predicted_gene="KCNJ5",
                               kcnj5_likelihood_score="0.9"))
    assert p["classification"]["exact_mutation"] is False


def test_sev_ddpcr_exact_research_only() -> None:
    p = m.process_patient(_row(predicted_gene="KCNJ5", predicted_mutation="G151R",
                               sev_lna_ddpcr_positive="true"))
    assert p["summary"]["mutation_tier"] == br.T_EXACT_BLOOD


def test_ffpe_confirmed_by_tissue() -> None:
    p = m.process_patient(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                               hla_a_1="A*02:01"))
    assert p["summary"]["mutation_tier"] == br.T_EXACT_TISSUE


def test_kcnj5_probable_gene_panel() -> None:
    p = m.process_patient(_row(mutation_prediction_class="HIGH_PROBABILITY_KCNJ5", predicted_gene="KCNJ5",
                               kcnj5_likelihood_score="0.9"))
    assert "PROBABILISTIC_GENE_PANEL" in p["summary"]["neoantigen_output_tier"]
    assert "PATIENT_SPECIFIC_PREDICTED_PANEL" not in p["summary"]["neoantigen_output_tier"]


def test_exact_plus_hla_patient_specific() -> None:
    p = m.process_patient(_row(predicted_gene="KCNJ5", predicted_mutation="G151R",
                               sev_lna_ddpcr_positive="true", hla_a_1="A*02:01", hla_b_1="B*07:02"))
    assert "PATIENT_SPECIFIC_PREDICTED_PANEL" in p["summary"]["neoantigen_output_tier"]


def test_missing_hla_needs_typing() -> None:
    p = m.process_patient(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R"))
    assert p["summary"]["hla_status"] == "NEEDS_HLA_TYPING"


def test_no_sequence_needs_sequence() -> None:
    # KCNJ5 G151R not in known peptides + no local FASTA -> NEEDS_SEQUENCE
    p = m.process_patient(_row(predicted_gene="KCNJ5", predicted_mutation="G151R",
                               sev_lna_ddpcr_positive="true", hla_a_1="A*02:01"))
    assert p["summary"]["peptide_status"] == "NEEDS_SEQUENCE"


def test_no_netmhcpan() -> None:
    p = m.process_patient(_row(predicted_gene="KCNJ5", predicted_mutation="G151R",
                               sev_lna_ddpcr_positive="true", hla_a_1="A*02:01"))
    assert p["summary"]["binding_status"] == "NEEDS_NETMHCPAN"


def test_no_blast() -> None:
    p = m.process_patient(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                               hla_a_1="A*02:01"))
    assert p["summary"]["blast_status"] == "NEEDS_BLAST"


def test_no_ms_presentation_unproven() -> None:
    p = m.process_patient(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                               hla_a_1="A*02:01"))
    assert p["summary"]["presentation_status"] == "PRESENTATION_UNPROVEN"


def test_ms_positive_presented_candidate() -> None:
    p = m.process_patient(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                               hla_a_1="A*02:01", presentation_ms_status="positive"))
    assert "PRESENTED_CANDIDATE" in p["summary"]["neoantigen_output_tier"]


def test_tcell_positive_functional() -> None:
    p = m.process_patient(_row(ffpe_mutation_label="KCNJ5_L168R", tissue_gene="KCNJ5", tissue_mutation="L168R",
                               hla_a_1="A*02:01", presentation_ms_status="positive", tcell_assay_status="positive"))
    assert "FUNCTIONAL_T_CELL_CANDIDATE" in p["summary"]["neoantigen_output_tier"]


def test_recurrence_does_not_assume_same_adenoma() -> None:
    rec = m.classify_recurrence(_row(surgery_history="true", adrenalectomy_side="left", recurrence_status="true",
                                     contralateral_adrenal_features="right_nodule"))
    assert rec["assumes_same_adenoma_regrew"] is False
    assert "POSSIBLE_CONTRALATERAL_NEW_APA" in rec["hypotheses"]
    assert m.GUARD["assumes_same_adenoma_regrew"] is False


def test_recurrence_classifies_hypotheses() -> None:
    rec = m.classify_recurrence(_row(surgery_history="true", recurrence_status="true",
                                     contralateral_adrenal_features="bilateral_nodules",
                                     biochemical_remission_initial="true"))
    assert rec["hypotheses"] and set(rec["hypotheses"]) <= m.RECURRENCE_HYPS


def test_hyperplasia_not_treated_as_single_apa() -> None:
    f = m.classify_disease_form(_row(bilateral_nodularity="true", aldosterone="55", arr="70"))
    assert f["disease_form"] == "LIKELY_BILATERAL_HYPERPLASIA"


def test_country_ready_levels_1_to_4(tmp_path) -> None:
    files = m.country_ready(tmp_path)
    assert all(f"level{i}_template" in files for i in (1, 2, 3, 4))
    from pathlib import Path
    assert Path(files["pathway"]).exists()


def test_red_team_detects_medication_confounding() -> None:
    rows = m.make_synthetic_cohort()  # patient F is on finerenone without washout
    ro = m.run(rows)
    assert "RISK" in ro["red_team"]["confuses_medication_with_mutation"]


def test_red_team_detects_small_n() -> None:
    ro = m.run(m.make_synthetic_cohort())
    assert ro["red_team"]["small_n_detected"] == "YES"


def test_no_therapy_vector_dose_humanuse_cure() -> None:
    g = m.GUARD
    assert not any((g["proposes_therapy"], g["proposes_vector"], g["proposes_dose"], g["proposes_vaccine"],
                   g["proposes_human_use"], g["proposes_tissue_destruction"], g["declares_cure"]))


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(m, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(m, "EXEC_MD", tmp_path / "docs" / "APA_MASTER_MUTATION_TO_PEPTIDE_EXECUTIVE.md")
    out = m.write_reports(m.run(m.make_synthetic_cohort()), tmp_path / "reports")
    from pathlib import Path
    for f in ("master_patient_summary.csv", "master_mutation_signature_scores.csv",
              "master_disease_form_scores.csv", "master_top_variable_combinations.csv",
              "master_neoantigen_candidates.csv", "master_validation_gates.csv",
              "master_country_ready_pathway.md", "master_recurrence_hyperplasia_report.md",
              "master_red_team_report.md", "APA_MASTER_MUTATION_TO_PEPTIDE_EXECUTIVE.md"):
        assert (tmp_path / "reports" / f).exists()
    assert (tmp_path / "docs" / "APA_MASTER_MUTATION_TO_PEPTIDE_EXECUTIVE.md").exists()
    assert out["patients"] == 8


def test_templates_generate(tmp_path) -> None:
    from pathlib import Path
    files = m.init_templates(tmp_path)
    assert Path(files["master_input_template"]).exists()
    assert Path(files["pathway"]).exists()


def test_smoke_cohort_expected_outcomes() -> None:
    s = {p["summary"]["patient_id"]: p["summary"] for p in
         [m.process_patient(r) for r in m.make_synthetic_cohort()]}
    rec = {r["patient_id"]: m.classify_recurrence(r) for r in m.make_synthetic_cohort()}
    assert s["A"]["mutation_tier"] == br.T_NO
    assert s["B"]["mutation_tier"] == br.T_PROB
    assert s["C"]["mutation_tier"] == br.T_EXACT_BLOOD
    assert s["D"]["mutation_tier"] == br.T_EXACT_TISSUE and s["D"]["hla_status"] == "NEEDS_HLA_TYPING"
    assert s["E"]["disease_form"] == "LIKELY_BILATERAL_HYPERPLASIA"
    assert rec["F"]["assumes_same_adenoma_regrew"] is False and rec["F"]["hypotheses"]
    assert "PRESENTED_CANDIDATE" in s["G"]["neoantigen_output_tier"]
    assert "FUNCTIONAL_T_CELL_CANDIDATE" in s["H"]["neoantigen_output_tier"]
