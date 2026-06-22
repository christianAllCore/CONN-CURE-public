"""
responsive_sidebar_patch.py — Ajuste responsivo compacto.

Se carga después de interface_reengineering_patch.py.
Objetivo: evitar que Outreach/Candidatos/Expertos queden aplastados.
No toca lógica científica ni lógica de envío.
"""
from __future__ import annotations

import gui.i18n as i18n

SIDEBAR_EXPANDED = 185
SIDEBAR_COLLAPSED = 56
DENSE_KEYS = set()
# key -> clave i18n (bilingüe). El texto se resuelve en cada _set_sidebar.
LABEL_KEYS = {
    "map": "nav_map", "path": "nav_path", "wizard": "nav_wizard", "factory": "nav_factory",
    "needs": "nav_needs", "reports": "nav_reports", "home": "nav_home",
    "candidates": "nav_candidates", "processes": "nav_processes", "v30": "nav_v30", "setup": "nav_setup",
    "discovery": "nav_discovery", "atlas": "nav_atlas", "risk": "nav_risk",
    "v3d": "nav_v3d", "experts": "nav_experts", "outreach": "nav_outreach",
    "ip": "nav_ip", "help": "nav_help",
}


def apply_responsive_sidebar_patch(MainWindow):
    if getattr(MainWindow, "_responsive_sidebar_patch", False):
        return

    old_build_ui = MainWindow._build_ui
    old_select_etapa = getattr(MainWindow, "_select_etapa", None)
    old_select_candidate_factory = getattr(MainWindow, "_select_candidate_factory", None)
    old_select_map = getattr(MainWindow, "_select_map", None)
    old_select_home = getattr(MainWindow, "_select_home", None)
    old_select_help = getattr(MainWindow, "_select_help", None)

    def _set_sidebar(self, key):
        collapsed = bool(getattr(self, "_sidebar_collapsed", False)) and key in DENSE_KEYS
        self._sidebar_collapsed = collapsed
        self._sidebar_current_key = key   # para re-etiquetar al cambiar idioma
        sb = getattr(self, "_nav_sidebar", None)
        if sb is not None:
            try:
                sb.configure(width=SIDEBAR_COLLAPSED if collapsed else SIDEBAR_EXPANDED)
            except Exception:
                pass
        buttons = getattr(self, "_sidebar_buttons", {}) or {}
        for k, btn in buttons.items():
            label = i18n.t(LABEL_KEYS.get(k, k))
            try:
                btn.configure(
                    text=label[:1] if collapsed else label,
                    bg="#1d4ed8" if k == key else "#0f172a",
                    fg="#ffffff" if k == key else "#dbeafe",
                    anchor="w",
                    padx=12,
                    pady=8,
                )
            except Exception:
                pass

    def _optimize_outreach(self):
        panel = getattr(self, "outreach_panel", None)
        if panel is None:
            return
        try:
            panel.rowconfigure(2, weight=1)
            panel.rowconfigure(3, weight=2)
            panel.columnconfigure(0, weight=1)
        except Exception:
            pass
        try:
            panel._list_frame_lf.grid_configure(sticky="nsew", padx=4, pady=1)
            panel._list_frame_lf.rowconfigure(0, weight=1)
            panel._list_frame_lf.columnconfigure(0, weight=1)
        except Exception:
            pass
        try:
            tree = panel._tree
            tree.configure(height=5)
            tree.column("sel", width=26, minwidth=24, stretch=False)
            tree.column("prio", width=34, minwidth=28, stretch=False)
            tree.column("nombre", width=300, minwidth=180, stretch=True)
            tree.column("email", width=360, minwidth=220, stretch=True)
            tree.column("lang", width=70, minwidth=55, stretch=False)
            tree.column("estado", width=92, minwidth=70, stretch=False)
        except Exception:
            pass
        try:
            panel._prev_frame_lf.grid_configure(sticky="nsew", padx=4, pady=1)
            panel._preview_text.configure(height=12)
        except Exception:
            pass
        try:
            for btn in (panel._btn_add, panel._btn_edit, panel._btn_del, panel._btn_selall, panel._btn_desel):
                btn.configure(padx=5, pady=2, font=("Arial", 7))
                btn.pack_configure(padx=2)
        except Exception:
            pass

    def _apply_key(self, key):
        _set_sidebar(self, key)
        if key == "outreach":
            _optimize_outreach(self)

    def _detect_selected(self):
        try:
            selected = self.notebook.select()
        except Exception:
            return
        pairs = [
            ("map", getattr(self, "discovery_map_panel", None)),
            ("path", getattr(self, "conn_cure_path_panel", None)),
            ("home", getattr(self, "stages_panel", None)),
            ("candidates", getattr(self, "candidate_factory_panel", None)),
            ("processes", getattr(self, "process_center_panel", None)),
            ("v30", getattr(self, "v30_research_panel", None)),
            ("experts", getattr(self, "experts_panel", None)),
            ("outreach", getattr(self, "outreach_panel", None)),
        ]
        for key, widget in pairs:
            if widget is not None and str(widget) == selected:
                _apply_key(self, key)
                return

    def _build_ui(self):
        old_build_ui(self)
        try:
            sb = getattr(self, "_nav_sidebar", None)
            if sb is not None:
                sb.configure(width=SIDEBAR_EXPANDED)
        except Exception:
            pass
        try:
            self.notebook.bind("<<NotebookTabChanged>>", lambda _e: _detect_selected(self), add="+")
        except Exception:
            pass
        # Re-etiquetar la barra lateral al cambiar idioma (ES <-> EN).
        try:
            i18n.on_change(lambda: _set_sidebar(self, getattr(self, "_sidebar_current_key", "map")))
        except Exception:
            pass
        _apply_key(self, "map")

    def _select_candidate_factory(self):
        if callable(old_select_candidate_factory):
            old_select_candidate_factory(self)
        _apply_key(self, "candidates")

    def _select_map(self):
        if callable(old_select_map):
            old_select_map(self)
        _apply_key(self, "map")

    def _select_home(self):
        if callable(old_select_home):
            old_select_home(self)
        _apply_key(self, "home")

    def _select_help(self):
        if callable(old_select_help):
            old_select_help(self)
        _apply_key(self, "help")

    def _select_etapa(self, etapa_num, subtab_label=None):
        if callable(old_select_etapa):
            old_select_etapa(self, etapa_num, subtab_label)
        key = {"0": "setup", "1": "discovery", "2": "atlas", "3": "experts", "4": "ip"}.get(str(etapa_num), "map")
        if str(etapa_num) == "2" and subtab_label and "risk" in str(subtab_label):
            key = "risk"
        if str(etapa_num) == "2" and subtab_label and "v3d" in str(subtab_label):
            key = "v3d"
        if str(etapa_num) == "3" and subtab_label and "outreach" in str(subtab_label):
            key = "outreach"
        _apply_key(self, key)

    MainWindow._build_ui = _build_ui
    MainWindow._select_candidate_factory = _select_candidate_factory
    MainWindow._select_map = _select_map
    MainWindow._select_home = _select_home
    MainWindow._select_help = _select_help
    MainWindow._select_etapa = _select_etapa
    MainWindow._responsive_sidebar_patch = True
