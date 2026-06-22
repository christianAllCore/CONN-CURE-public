"""Anti-false-progress: end-to-end GUI dry-run + audit + the 4 new sidebar entries.

These tests verify GUI ENTRIES and a REAL executed path (subprocess), not just internal modules.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import gui.i18n as i18n
from gui import interface_reengineering_patch as irp
from branches.molecular_concept_constructor import apa_conn_cure_gui_orchestrator as orch


# ---- the 4 new sidebar entries (menu must contain them, ES + EN)
def test_sidebar_has_four_conn_cure_entries() -> None:
    keys = [k for k, _l, _h in irp.NAV]
    for k in ("path", "wizard", "needs", "reports"):
        assert k in keys, f"missing sidebar key {k}"


def test_menu_labels_bilingual_path_wizard_needs_reports() -> None:
    assert "Ruta CONN-CURE" in i18n.ES["nav_path"] and "CONN-CURE Path" in i18n.EN["nav_path"]
    assert "Asistente" in i18n.ES["nav_wizard"] and "Wizard" in i18n.EN["nav_wizard"]
    assert "NEEDS" in i18n.ES["nav_needs"] and "NEEDS" in i18n.EN["nav_needs"]
    assert "Reportes" in i18n.ES["nav_reports"] and "Reports" in i18n.EN["nav_reports"]


# ---- end-to-end executed path (the core anti-false-progress proof)
def test_full_path_gui_dry_run_executes_real_commands() -> None:
    out = orch.e2e_full_path_dry_run()  # runs the literal button commands as subprocesses
    assert out["overall"] == "REAL_GUI_PATH_EXECUTED", out["overall"]
    assert out["all_ok"] is True
    assert all(r["ok"] for r in out["actions"])
    assert len(out["actions"]) == 7  # the 7 button commands


def test_full_path_generates_required_artifacts() -> None:
    out = orch.e2e_full_path_dry_run()
    for art in out["artifacts"]:
        assert Path(art).exists(), f"missing artifact {art}"
    # status json has real content
    sj = json.loads((orch.REPORTS / "conn_cure_pipeline_status.json").read_text(encoding="utf-8"))
    assert "needs" in sj and "final_readiness_tier" in sj
    assert sj["final_readiness_tier"][-1] == "NOT_THERAPY_READY"
    # patient summary non-empty
    ps = (orch.REPORTS / "full_path_patient_summary.csv").read_text(encoding="utf-8")
    assert len(ps.splitlines()) >= 2


def test_gui_actions_log_records_each_button() -> None:
    orch.e2e_full_path_dry_run()
    log = (orch.REPORTS / "full_path_gui_actions_log.csv").read_text(encoding="utf-8")
    assert "python -m" in log
    for module_word in ("apa_blood_urine_signature", "apa_master_mutation_to_peptide",
                        "apa_blood_signature_to_neoantigen", "apa_neoantigen_sequence"):
        assert module_word in log


# ---- anti-false-progress audit (evidence-based classification)
def test_anti_false_progress_audit_classifies_real() -> None:
    a = orch.write_anti_false_progress_audit()
    assert a["has_path_screen"] is True and a["has_wizard"] is True
    assert a["classification"] in ("REAL_GUI_PROGRAM", "PARTIAL_GUI_PROGRAM")
    assert a["classification"] == "REAL_GUI_PROGRAM"  # given path+wizard+13/13 ready
    assert Path(a["audit_file"]).exists()


def test_audit_doc_lists_required_modules() -> None:
    text = orch.ANTI_FALSE_AUDIT.read_text(encoding="utf-8")
    for mod in ("blood signature pipeline", "master permutator", "blood -> neoantigen bridge",
                "sequence/HLA preparer", "NetMHCpan job preparer", "BLAST job preparer",
                "recurrence/hyperplasia logic", "country-ready pathway", "NEEDS_* status viewer",
                "GUI wizard"):
        assert mod in text


# ---- honesty
def test_no_forbidden_claims_in_full_path_exec() -> None:
    text = orch.FULL_PATH_EXEC.read_text(encoding="utf-8").lower()
    for bad in ("cura lista", "terapia lista", "vector seguro", "human-ready", "listo para clinica"):
        assert bad not in text
    assert "no produce uso clinico" in text or "ninguna salida = terapia" in text


def test_guard_no_therapy() -> None:
    g = orch.GUARD
    assert not any((g["proposes_therapy"], g["proposes_vector"], g["proposes_dose"],
                   g["proposes_human_use"], g["declares_cure"]))


# ---- MainWindow wiring (entries actually create the panel)
def test_mainwindow_has_four_select_methods() -> None:
    try:
        import tkinter as tk
        from gui.main_window import MainWindow
        irp.apply_interface_reengineering(MainWindow)
        r = tk.Tk(); r.withdraw()
    except Exception as exc:
        pytest.skip(f"Tk unavailable: {exc}")
    try:
        w = MainWindow(r)
        btns = getattr(w, "_sidebar_buttons", {})
        for k in ("path", "wizard", "needs", "reports"):
            assert k in btns
        for m in ("_select_conn_cure_path", "_select_conn_cure_wizard",
                  "_select_conn_cure_needs", "_select_conn_cure_reports"):
            assert hasattr(w, m)
    finally:
        r.destroy()
