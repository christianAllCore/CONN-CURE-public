"""Contracts for the CONN-CURE GUI orchestrator + GUI integration of the translational path."""
from __future__ import annotations

from branches.molecular_concept_constructor import apa_conn_cure_gui_orchestrator as orch
from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as br


# ---- audit / GUI integration
def test_all_main_modules_in_audit() -> None:
    names = {r["module_name"] for r in orch.audit_gui_integration()}
    for expected in ("apa_blood_urine_signature_mutation_discovery_pipeline",
                     "apa_blood_signature_to_neoantigen_bridge",
                     "apa_neoantigen_sequence_and_prediction_preparer",
                     "apa_master_mutation_to_peptide_permutator",
                     "apa_noninvasive_mutation_inference_engine",
                     "apa_natural_product_analog_discovery_engine"):
        assert expected in names


def test_master_is_full_path_connected() -> None:
    row = {r["module_name"]: r for r in orch.audit_gui_integration()}["apa_master_mutation_to_peptide_permutator"]
    assert row["status"] == "FULL_PATH_CONNECTED"
    assert row["connected_to_process_center"] is True


def test_translational_path_section_exists_in_gui() -> None:
    from gui import process_center_panel as pcp
    titles_en = [g["title_en"] for g in pcp.PROCESS_GROUPS]
    titles_es = [g["title_es"] for g in pcp.PROCESS_GROUPS]
    assert any("CONN-CURE Translational Path" in t for t in titles_en)
    assert any("Ruta Translacional CONN-CURE" in t for t in titles_es)


def test_process_center_lists_master_and_orchestrator() -> None:
    from gui import process_center_panel as pcp
    mods = {pcp.ProcessCenterPanel._norm_step(s)[2]
            for g in pcp.PROCESS_GROUPS for s in g["steps"]}
    assert any("apa_master_mutation_to_peptide_permutator" in m for m in mods)
    assert any("apa_conn_cure_gui_orchestrator" in m for m in mods)
    assert any("apa_blood_signature_to_neoantigen_bridge" in m for m in mods)
    assert any("apa_neoantigen_sequence_and_prediction_preparer" in m for m in mods)


def test_language_selector_and_help_strings_exist() -> None:
    import gui.i18n as i18n
    assert i18n.ES.get("pc_btn_help_step") and i18n.EN.get("pc_btn_help_step")
    assert i18n.ES.get("menu_toggle_lang") and i18n.EN.get("menu_toggle_lang")  # language toggle exists


def test_every_translational_step_has_bilingual_help() -> None:
    from gui import process_center_panel as pcp
    tp = [g for g in pcp.PROCESS_GROUPS if "Translational Path" in g["title_en"]][0]
    for s in tp["steps"]:
        es, en, module, args, he, hn = pcp.ProcessCenterPanel._norm_step(s)
        assert es and en and module and he and hn  # label + help in both languages


# ---- orchestrator status / NEEDS_*
def test_full_dry_run_builds_status_and_audit(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(orch, "STATUS_JSON", tmp_path / "conn_cure_pipeline_status.json")
    monkeypatch.setattr(orch, "FULL_PATH_AUDIT", tmp_path / "CONN_CURE_GUI_FULL_PATH_AUDIT.md")
    monkeypatch.setattr(orch, "INTEGRATION_AUDIT", tmp_path / "CONN_CURE_GUI_INTEGRATION_AUDIT.md")
    monkeypatch.setattr(orch.master, "REPORTS", tmp_path / "rep")
    monkeypatch.setattr(orch.master, "EXEC_MD", tmp_path / "docs" / "exec.md")
    monkeypatch.setattr(orch, "REPORTS", tmp_path / "rep")
    out = orch.run(mode="full-dry-run")
    assert (tmp_path / "conn_cure_pipeline_status.json").exists()
    assert (tmp_path / "CONN_CURE_GUI_FULL_PATH_AUDIT.md").exists()
    assert out["status"]["gui_connected"] is True


def test_status_json_generated() -> None:
    st = orch.build_status()
    assert "final_readiness_tier" in st and "needs" in st
    assert st["final_readiness_tier"][-1] == "NOT_THERAPY_READY"


def test_missing_hla_in_needs() -> None:
    # synthetic cohort has an exact-tissue patient without HLA -> NEEDS_HLA_TYPING
    st = orch.build_status()
    assert "NEEDS_HLA_TYPING" in st["needs"]


def test_missing_fasta_or_sequence_in_needs() -> None:
    st = orch.build_status()
    assert "NEEDS_FASTA" in st["needs"] or "NEEDS_SEQUENCE" in st["needs"]
    assert st["sequence_status"] == "MISSING_FASTA"


def test_no_netmhcpan_in_needs() -> None:
    st = orch.build_status()
    assert "NEEDS_NETMHCPAN" in st["needs"] and st["netmhcpan_status"] == "NEEDS_NETMHCPAN"


def test_no_blast_in_needs() -> None:
    st = orch.build_status()
    assert "NEEDS_BLAST" in st["needs"] and st["blast_status"] == "NEEDS_BLAST"


def test_no_ffpe_no_molecular_not_exact() -> None:
    rows = [{c: "" for c in __import__("branches.molecular_concept_constructor.apa_master_mutation_to_peptide_permutator",
                                       fromlist=["x"]).MASTER_COLUMNS}]
    rows[0]["patient_id"] = "X"
    rows[0]["aldosterone"] = "12"
    st = orch.build_status(rows=rows, cohort_loaded=True)
    assert st["mutation_detection_status"] not in (br.T_EXACT_BLOOD, br.T_EXACT_TISSUE)


def test_sev_positive_can_be_exact_research_only() -> None:
    from branches.molecular_concept_constructor import apa_master_mutation_to_peptide_permutator as m
    row = {c: "" for c in m.MASTER_COLUMNS}
    row.update({"patient_id": "C", "predicted_gene": "KCNJ5", "predicted_mutation": "G151R",
                "sev_lna_ddpcr_positive": "true"})
    st = orch.build_status(rows=[row], cohort_loaded=True)
    assert st["mutation_detection_status"] == br.T_EXACT_BLOOD


def test_ffpe_can_be_confirmed_by_tissue() -> None:
    from branches.molecular_concept_constructor import apa_master_mutation_to_peptide_permutator as m
    row = {c: "" for c in m.MASTER_COLUMNS}
    row.update({"patient_id": "D", "ffpe_mutation_label": "KCNJ5_L168R", "tissue_gene": "KCNJ5",
                "tissue_mutation": "L168R"})
    st = orch.build_status(rows=[row], cohort_loaded=True)
    assert st["mutation_detection_status"] == br.T_EXACT_TISSUE


def test_settings_roundtrip(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(orch, "CONFIG", tmp_path / "config" / "conn_cure_gui_settings.json")
    path = orch.save_settings({"default_language": "en", "default_mode": "country-ready"})
    from pathlib import Path
    assert Path(path).exists()
    s = orch.load_settings()
    assert s["default_language"] == "en" and s["default_mode"] == "country-ready"


def test_no_therapy_vector_dose_humanuse_cure() -> None:
    g = orch.GUARD
    assert not any((g["proposes_therapy"], g["proposes_vector"], g["proposes_dose"],
                   g["proposes_human_use"], g["declares_cure"]))
    assert g["allows_green_status"] is False and g["lab_ready_allowed"] is False
