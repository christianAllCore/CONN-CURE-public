from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gui.discovery_map_panel import (  # noqa: E402
    DiscoveryMapPanel,
    ROUTE_FLOW_LABELS_ES,
    ROUTE_STAGE,
)


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_discovery_map_background_is_plain_black() -> None:
    panel_src = _read("gui/discovery_map_panel.py")
    bg_src = inspect.getsource(DiscoveryMapPanel._draw_background)
    watermark_src = inspect.getsource(DiscoveryMapPanel._draw_map_watermark)

    assert 'bg="#000000"' in panel_src
    assert 'fill="#000000"' in bg_src
    assert "map_canvas_panel.png" not in panel_src
    assert "return" in watermark_src

    for forbidden in (
        "create_oval",
        "create_arc",
        "map_canvas",
        "#02050b",
        "#030914",
        "#04101b",
        "#061827",
        "#164568",
    ):
        assert forbidden not in bg_src


def test_discovery_map_route_boxes_do_not_overlap() -> None:
    panel = DiscoveryMapPanel.__new__(DiscoveryMapPanel)
    sizes = [
        (980, 470),
        (1180, 540),
        (1280, 560),
        (1365, 573),
        (1440, 620),
        (1600, 760),
    ]

    for width, height in sizes:
        top = 118 if height < 660 else 132
        bottom = height - 38
        boxes = panel._region_layout(width, height, top, bottom)
        assert len(boxes) == 9

        expanded = {
            key: (x - 12, y - 12, x + w + 12, y + h + 12)
            for key, (x, y, w, h) in boxes.items()
        }
        items = list(expanded.items())
        overlaps = []
        for idx, (a_key, a) in enumerate(items):
            for b_key, b in items[idx + 1:]:
                separated = (
                    a[2] <= b[0]
                    or b[2] <= a[0]
                    or a[3] <= b[1]
                    or b[3] <= a[1]
                )
                if not separated:
                    overlaps.append((a_key, b_key))

        assert overlaps == [], f"{width}x{height}: {overlaps}"


def test_main_map_is_process_flow_not_clickable_boxes() -> None:
    map_src = inspect.getsource(DiscoveryMapPanel._draw_map_screen)
    flow_src = inspect.getsource(DiscoveryMapPanel._draw_clean_flow_map)
    icon_src = inspect.getsource(DiscoveryMapPanel._draw_flow_route_icon)

    assert "_draw_clean_flow_map" in map_src
    for forbidden in (
        "_draw_map_regions",
        "_draw_route_region",
        "_draw_top_actions",
        "_draw_action_button",
        "_draw_map_compass",
        "_draw_process_nav",
        "_draw_flow_apa_core",
    ):
        assert forbidden not in map_src
        assert forbidden not in flow_src

    for forbidden in ("self._card(", "_draw_route_frame_asset", "route_frame"):
        assert forbidden not in flow_src
        assert forbidden not in icon_src

    assert len(ROUTE_FLOW_LABELS_ES) == 16
    assert ROUTE_FLOW_LABELS_ES["universal_targets"][0] == "Blancos comunes"
    assert ROUTE_FLOW_LABELS_ES["apa_normal_safety_gate"][0] == "Filtro safety"
    assert ROUTE_FLOW_LABELS_ES["diagnostic_stratification"][0] == "Triage subtipo"
    assert ROUTE_FLOW_LABELS_ES["neoantigen_catalog"][0] == "Neoantigenos"
    assert ROUTE_FLOW_LABELS_ES["molecular_concept_constructor"][0] == "Constructor"
    assert ROUTE_FLOW_LABELS_ES["apa_immunopeptidome_signature"][1] == "despues de HLA"
    assert ROUTE_FLOW_LABELS_ES["experimental_feasibility"][0] == "Revision"
    assert "_flow_route_layout" in flow_src
    assert "_draw_secondary_route_strip" in flow_src
    assert "_draw_flow_dependencies" in flow_src
    assert "_show_route_hover" in icon_src
    # El titulo "FLUJO APA v2" y el panel "GUIA VISUAL" se quitaron a pedido
    # del usuario (2026-06-06): el mapa no debe volver a mostrarlos.
    assert "FLUJO APA v2" not in flow_src
    assert "_draw_visual_guide" not in flow_src
    assert not hasattr(DiscoveryMapPanel, "_draw_visual_guide")


def test_main_flow_route_labels_do_not_overlap() -> None:
    panel = DiscoveryMapPanel.__new__(DiscoveryMapPanel)
    panel.status = {
        "routes": [
            {"route_id": rid, "status": "NOT_STARTED", "readiness_score": 0}
            for rid in ROUTE_STAGE
        ]
    }

    for width, height in ((980, 470), (1180, 540), (1365, 573), (1600, 760)):
        layout = panel._flow_route_layout(width, height)
        assert len(layout) == 9
        boxes = []
        for route, x, y, lane_width in layout:
            boxes.append((
                route["route_id"],
                x - lane_width // 2,
                y - 44,
                x + lane_width // 2,
                y + 104,
            ))

        overlaps = []
        for idx, a in enumerate(boxes):
            for b in boxes[idx + 1:]:
                separated = (
                    a[3] <= b[1]
                    or b[3] <= a[1]
                    or a[4] <= b[2]
                    or b[4] <= a[2]
                )
                if not separated:
                    overlaps.append((a[0], b[0]))
        assert overlaps == [], f"{width}x{height}: {overlaps}"


def test_route_screen_is_process_not_dense_info_panel() -> None:
    route_src = inspect.getsource(DiscoveryMapPanel._draw_route_screen)

    assert "route_process_title" in route_src
    assert "_draw_route_step_flow" in route_src
    assert "_draw_route_decision_panel" in route_src
    assert "_draw_route_action_bar" in route_src
    # El panel de decisión sigue existiendo; ahora su título es bilingüe (i18n key).
    assert "map_route_decision" in inspect.getsource(DiscoveryMapPanel._draw_route_decision_panel)
    assert "route_btn_" in inspect.getsource(DiscoveryMapPanel._draw_route_button)
    for forbidden in (
        "_info_box",
        "_draw_top_actions",
        "_draw_process_nav",
        "_draw_action_button",
        "Snapshot",
    ):
        assert forbidden not in route_src


def test_active_route_view_uses_bilingual_keys_not_fixed_spanish() -> None:
    step_src = inspect.getsource(DiscoveryMapPanel._draw_route_step_flow)
    decision_src = inspect.getsource(DiscoveryMapPanel._draw_route_decision_panel)
    hover_src = inspect.getsource(DiscoveryMapPanel._show_route_hover)
    brief_src = _read("gui/brief_no_confidencial.py")

    for key in (
        "route_step_input",
        "route_step_evidence",
        "route_step_blocker",
        "route_step_output",
    ):
        assert key in step_src
    for fixed in ("Entrada", "Evidencia", "Bloqueo", "Salida", "prediccion in silico"):
        assert fixed not in step_src

    for key in (
        "route_col_meaning",
        "route_col_missing",
        "route_col_safe_action",
        "route_status_label",
        "route_candidates_label",
    ):
        assert key in decision_src
    for fixed in ("Que significa", "Que falta", "Accion segura", "Estado:", "Candidatos:"):
        assert fixed not in decision_src

    assert "route_hover_what" in hover_src
    assert "route_hover_action" in hover_src
    assert "Que es:" not in hover_src
    assert 'i18n.t("br_brief_visual")' in brief_src
    assert 'dmp.L("route_btn_stop_go")' in brief_src
    assert '"ladder"' in brief_src
    assert "route_btn_update_map" in brief_src
    assert "route_btn_back_flow" in brief_src


def test_process_center_runs_map_route_commands_from_gui() -> None:
    pc_src = _read("gui/process_center_panel.py")
    cf_patch = _read("gui/candidate_factory_gui_patch.py")
    map_src = _read("gui/discovery_map_panel.py")

    assert "def run_route" in pc_src
    assert "ROUTE_EXEC_STEPS" in pc_src
    assert "ROUTE_EXEC_ALIASES" in pc_src
    assert "def run_steps" in pc_src
    assert "pc_script_missing" in pc_src
    assert "kind == \"module\"" in pc_src
    assert "CONN_CURE_LANG" in pc_src
    assert "branches.diagnostic_stratification" in pc_src
    assert "branches.neoantigen_catalog" in pc_src
    assert "branches.molecular_concept_constructor" in pc_src
    assert "CREATE_NO_WINDOW" in pc_src
    assert "ROUTE_FLOW_LABELS_EN" in cf_patch
    assert "ROUTE_EXEC_NOTE_EN" in cf_patch
    assert "_STEP_LABEL_EN" in cf_patch
    assert "branches.aggressive_hypothesis_search" in map_src
    assert "Aggressive hypothesis search" in map_src
    assert "branches.aggressive_hypothesis_search" in cf_patch
    assert "branches.molecular_concept_constructor" in cf_patch
    assert "route_btn_stop_go" in map_src
    assert "diagnostic_stratification.html" in map_src
    assert "neoantigen_catalog.html" in map_src
    assert "molecular_concept_constructor.html" in map_src
    assert "CONN_CURE_LANG" in map_src
    assert "def _open_validation_ladder" in map_src
    assert "open_validation_ladder" in map_src
    assert "format_ladder" in map_src


def test_candidate_factory_dynamic_text_is_bilingual() -> None:
    from gui import candidate_factory_panel as cfp

    load_src = inspect.getsource(cfp.CandidateFactoryPanel.load_evidence_matrix)
    select_src = inspect.getsource(cfp.CandidateFactoryPanel._on_select)
    open_src = inspect.getsource(cfp.CandidateFactoryPanel._open)
    apply_src = inspect.getsource(cfp.CandidateFactoryPanel.apply_lang)

    assert "CF_TEXT" in _read("gui/candidate_factory_panel.py")
    assert "MATRIX_LABELS_EN" in _read("gui/candidate_factory_panel.py")
    assert "_configure_matrix_headings" in apply_src
    for src in (load_src, select_src, open_src):
        assert "_cf_text(" in src
    assert "Status (computational)" in cfp.MATRIX_LABELS_EN.values()


def test_validation3d_action_logs_are_bilingual() -> None:
    from gui.validation3d_panel import Validation3DPanel

    load_src = inspect.getsource(Validation3DPanel._cargar_candidatos)
    af_src = inspect.getsource(Validation3DPanel._accion_alphafold_server)
    import_src = inspect.getsource(Validation3DPanel._accion_importar_pdb)
    lang_src = inspect.getsource(Validation3DPanel._apply_lang)
    file_src = _read("gui/validation3d_panel.py")

    assert "V3D_TEXT" in file_src
    assert '_txt("source"' in load_src
    assert '_txt("af_generated"' in af_src
    assert '_txt("filetype_structure"' in import_src
    assert '_txt("filetype_all"' in import_src
    assert '_txt("source"' in lang_src
    assert 'text=f"Fuente:' not in load_src


def test_main_window_relabels_tabs_by_widget_not_fixed_index() -> None:
    main_window = _read("gui/main_window.py")

    assert "def _retab" in main_window
    assert "_info_frame" in main_window
    assert "process_center_panel" in main_window
    assert 'enumerate(["tab_discovery_map"' not in main_window


def test_visible_gui_text_avoids_forbidden_research_claim_words() -> None:
    forbidden = re.compile(
        r"\b(cure|cura|treatment|tratamiento|validated|validado|proven|probado|"
        r"vaccine|vacuna|terapia|terapeutica|terapeutico|therapeutic concept)\b",
        re.IGNORECASE,
    )
    active_sources = [
        "gui/dashboard_panel.py",
        "gui/i18n.py",
        "gui/candidate_factory_panel.py",
        "gui/brief_no_confidencial.py",
        "gui/research_roles_panel.py",
        "gui/stages_panel.py",
        "gui/main_window.py",
        "gui/experts_panel.py",
        "gui/outreach_panel.py",
        "gui/route_guidance.py",
        "gui/validation_ladders.py",
        "gui/v34_3_explicit_navigation_help_registry.py",
    ]
    for rel in active_sources:
        for lineno, line in enumerate(_read(rel).splitlines(), start=1):
            if "CONN-CURE" in line or "conn-cure" in line:
                continue
            assert forbidden.search(line) is None, f"{rel}:{lineno}: {line.strip()}"


def test_top_menus_are_grouped_cascades_not_flat_headers() -> None:
    main_window = _read("gui/main_window.py")

    assert "def _new_menu" in main_window
    assert 'font=("Segoe UI Emoji", 9)' in main_window
    assert "def _add_menu_group" in main_window
    assert 'self._add_menu_group(self._menu_validation, "🔵 Asistente Maestro"' in main_window
    assert 'self._add_menu_group(self._menu_validation, "🟢 Binding & Stability"' in main_window
    assert 'self._add_menu_group(self._menu_cycle, "🟢 Ciclos"' in main_window
    assert 'self._add_menu_group(self._menu_analysis, "🔵 Exploracion local"' in main_window
    assert 'self._add_menu_group(self._menu_safety, "🔴 Adrenal / off-target"' in main_window
    assert 'self._menu_validation.add_command(label=i18n.t("mi_vl_hdr_maestro")' not in main_window
    assert 'state="disabled"' not in inspect.getsource(
        __import__("gui.main_window", fromlist=["MainWindow"]).MainWindow._build_menubar
    )


def test_submenus_are_hidden_in_content_and_moved_to_menubar() -> None:
    drawer = _read("gui/drawer_notebook.py")
    etapa = _read("gui/etapa_wrapper.py")
    explainer = _read("gui/discovery_explainer_panel.py")
    experts = _read("gui/experts_panel.py")
    main_window = _read("gui/main_window.py")
    i18n = _read("gui/i18n.py")

    assert "navigation_visible: bool = True" in drawer
    assert "self.navigation_visible = bool(navigation_visible)" in drawer
    assert "_stair_offset" in drawer
    assert "N{self.level}" in drawer
    assert "\\u2198\\ufe0f" in drawer

    assert "level=2" in etapa
    assert "navigation_visible=False" in etapa
    assert "start_open=False" in etapa

    assert "level=3" in explainer
    assert "navigation_visible=False" in explainer
    assert "def select_tab" in explainer

    assert "level=3" in experts
    assert "navigation_visible=False" in experts
    assert "def select_tab" in experts

    assert "menu_navigation" in i18n
    assert "def _build_navigation_menu" in main_window
    assert "self._menubar.add_cascade" in main_window
    assert "dx_tab_tour" in main_window
    assert "dx_tab_visual" in main_window
    assert "experts_subtab_tracker" in main_window
    assert "experts_subtab_roadmap" in main_window
    assert "_select_discovery_explainer_subtab" in main_window
    assert "_select_experts_subtab" in main_window


def test_visible_notebooks_are_consolidated() -> None:
    # Contrato: la app PRINCIPAL usa un solo notebook de navegacion (main_window)
    # + el drawer. Los modales de AYUDA (v34_*_help) son Toplevel separados y
    # pueden tener su propio notebook con pestanas sin competir con la navegacion.
    occurrences = []
    for path in (ROOT / "gui").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        if "ttk.Notebook(" in text:
            occurrences.append(path.name)

    main_app = sorted(n for n in occurrences if "help" not in n.lower())
    assert main_app == ["drawer_notebook.py", "main_window.py"], occurrences
