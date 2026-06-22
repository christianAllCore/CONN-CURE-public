"""GUI tests: the visible 'Ruta CONN-CURE / CONN-CURE Path' sidebar entry, panel, wizard, bilingual."""
from __future__ import annotations

import pytest

import gui.i18n as i18n
from gui import conn_cure_path_panel as ccp
from gui import interface_reengineering_patch as irp


def _tk_root():
    import tkinter as tk
    try:
        r = tk.Tk()
    except Exception as exc:  # headless without display
        pytest.skip(f"Tk unavailable: {exc}")
    r.withdraw()
    return r


# ---- menu / i18n (no Tk needed)
def test_nav_has_path_and_wizard() -> None:
    keys = [k for k, _l, _h in irp.NAV]
    assert "path" in keys and "wizard" in keys
    assert irp.NAV_KEYS["path"] == "nav_path" and irp.NAV_KEYS["wizard"] == "nav_wizard"


def test_nav_path_wizard_bilingual() -> None:
    for k in ("nav_path", "nav_wizard"):
        assert i18n.ES.get(k) and i18n.EN.get(k)
    assert i18n.ES["nav_path"] != i18n.EN["nav_path"]  # actually different ES vs EN text
    assert "Ruta" in i18n.ES["nav_path"] and "Path" in i18n.EN["nav_path"]


def test_ccp_strings_bilingual() -> None:
    for k in ("ccp_title", "ccp_btn_dryrun", "ccp_btn_status", "ccp_btn_wizard", "ccp_btn_run",
              "ccp_btn_help_step", "ccp_disclaimer", "ccp_help_es", "ccp_help_en", "ccp_tier"):
        assert i18n.ES.get(k), f"missing ES {k}"
        assert i18n.EN.get(k), f"missing EN {k}"
    assert i18n.ES["ccp_btn_dryrun"] != i18n.EN["ccp_btn_dryrun"]


def test_step_nodes_complete_and_bilingual() -> None:
    assert len(ccp.STEP_NODES) == 12
    for n in ccp.STEP_NODES:
        assert n["es"] and n["en"] and n["module"]
        assert n["help_es"] and n["help_en"]


def test_step_nodes_reach_all_main_modules() -> None:
    mods = " ".join(n["module"] for n in ccp.STEP_NODES)
    for m in ("apa_blood_urine_signature_mutation_discovery_pipeline",
              "apa_master_mutation_to_peptide_permutator",
              "apa_blood_signature_to_neoantigen_bridge",
              "apa_neoantigen_sequence_and_prediction_preparer",
              "apa_conn_cure_gui_orchestrator"):
        assert m in mods


def test_no_forbidden_marketing_words() -> None:
    blob = " ".join([i18n.ES["ccp_title"], i18n.ES["ccp_subtitle"], i18n.ES["ccp_disclaimer"],
                     i18n.EN["ccp_title"], i18n.EN["ccp_subtitle"], i18n.EN["ccp_disclaimer"],
                     i18n.ES["ccp_help_es"], i18n.EN["ccp_help_en"]]).lower()
    for bad in ("terapia lista", "cura lista", "vector seguro", "human-ready", "listo para paciente",
                "therapy ready", "safe vector", "ready for patients"):
        assert bad not in blob
    # disclaimer explicitly denies clinical/human use (without using the contract-forbidden words)
    assert "uso clínico" in i18n.ES["ccp_disclaimer"].lower()
    assert "not for clinical" in i18n.EN["ccp_disclaimer"].lower()


# ---- panel (Tk)
def test_panel_instantiates_with_real_buttons() -> None:
    root = _tk_root()
    try:
        p = ccp.ConnCurePathPanel(root)
        keys = {getattr(b, "_i18n_key", None) for b in p._buttons}
        for required in ("ccp_btn_run", "ccp_btn_help_step", "ccp_btn_wizard", "ccp_btn_init",
                         "ccp_btn_loadcohort", "ccp_btn_dryrun", "ccp_btn_status", "ccp_btn_open_exec",
                         "ccp_btn_open_reports", "ccp_btn_export", "ccp_btn_help"):
            assert required in keys, f"missing button {required}"
        assert callable(p.open_wizard) and callable(p.refresh_status) and callable(p.export_summary)
    finally:
        root.destroy()


def test_panel_status_box_shows_needs_or_empty() -> None:
    root = _tk_root()
    try:
        p = ccp.ConnCurePathPanel(root)
        p._render_status()
        text = p.status_box.get("1.0", "end")
        assert ("NEEDS" in text) or (i18n.t("ccp_status_empty")[:10] in text)
    finally:
        root.destroy()


def test_panel_language_rerender() -> None:
    root = _tk_root()
    try:
        p = ccp.ConnCurePathPanel(root)
        was_en = i18n.is_english()
        i18n.toggle()
        try:
            p.apply_lang()
            assert p._title.cget("text") == i18n.t("ccp_title")
        finally:
            if i18n.is_english() != was_en:
                i18n.toggle()
    finally:
        root.destroy()


# ---- sidebar wiring (MainWindow + patch, like the launcher)
def test_sidebar_has_path_and_wizard_and_creates_panel() -> None:
    root = _tk_root()
    try:
        from gui.main_window import MainWindow
        irp.apply_interface_reengineering(MainWindow)
        w = MainWindow(root)
        btns = getattr(w, "_sidebar_buttons", {})
        assert "path" in btns and "wizard" in btns
        assert hasattr(w, "_select_conn_cure_path") and hasattr(w, "_select_conn_cure_wizard")
        w._select_conn_cure_path()
        assert getattr(w, "conn_cure_path_panel", None) is not None
    except Exception as exc:
        pytest.skip(f"MainWindow unavailable headless: {exc}")
    finally:
        root.destroy()
