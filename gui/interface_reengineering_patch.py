"""
interface_reengineering_patch.py — Reingeniería visual limpia.

Corrige la versión anterior: no crea barras horizontales extra.
La navegación pasa a un sidebar izquierdo colapsable y el mapa sigue siendo home.
No modifica multiagente_conn, gates, scoring ni lógica científica.

Regla visual:
- Sidebar izquierdo = navegación.
- Botones superiores = ejecución principal.
- Menú superior = herramientas avanzadas.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

import gui.i18n as i18n

# key de navegación -> clave i18n (bilingüe ES/EN). El texto se resuelve en runtime.
NAV_KEYS = {
    "map": "nav_map", "findings": "nav_findings", "path": "nav_path", "wizard": "nav_wizard", "factory": "nav_factory",
    "needs": "nav_needs", "reports": "nav_reports", "home": "nav_home",
    "candidates": "nav_candidates", "processes": "nav_processes", "v30": "nav_v30", "setup": "nav_setup",
    "discovery": "nav_discovery", "atlas": "nav_atlas", "risk": "nav_risk",
    "v3d": "nav_v3d", "experts": "nav_experts", "outreach": "nav_outreach",
    "ip": "nav_ip", "help": "nav_help",
}
NAV = [(k, NAV_KEYS[k], NAV_KEYS[k]) for k in (
    "map", "findings", "path", "wizard", "factory", "needs", "reports", "home", "candidates", "processes", "v30",
    "setup", "discovery", "atlas", "risk", "v3d", "experts", "outreach", "ip", "help")]


def _nav_label(key: str) -> str:
    return i18n.t(NAV_KEYS.get(key, key))


def apply_interface_reengineering(MainWindow):
    if getattr(MainWindow, "_sidebar_ui_patch_v3", False):
        return

    original_build_ui = MainWindow._build_ui
    original_build_menubar = MainWindow._build_menubar
    original_select_etapa = getattr(MainWindow, "_select_etapa", None)
    original_select_map = getattr(MainWindow, "_select_map", None)
    original_select_home = getattr(MainWindow, "_select_home", None)
    original_select_help = getattr(MainWindow, "_select_help", None)

    def _select_widget(self, widget):
        if widget is None:
            return False
        try:
            for tab_id in self.notebook.tabs():
                if str(widget) == tab_id:
                    self.notebook.select(tab_id)
                    return True
        except Exception:
            return False
        return False

    def _set_active(self, key):
        self._active_nav_key = key
        collapsed = bool(getattr(self, "_sidebar_collapsed", False))
        buttons = getattr(self, "_sidebar_buttons", {}) or {}
        for k, btn in buttons.items():
            label = _nav_label(k)
            text = label[:1] if collapsed else label
            bg = "#1d4ed8" if k == key else "#0f172a"
            fg = "#ffffff" if k == key else "#dbeafe"
            try:
                btn.configure(text=text, bg=bg, fg=fg)
            except Exception:
                pass

    def _ensure_process_center(self):
        panel = getattr(self, "process_center_panel", None)
        if panel is not None:
            return panel
        try:
            from gui.process_center_panel import ProcessCenterPanel
            panel = ProcessCenterPanel(self.notebook)
            self.process_center_panel = panel
            try:
                idx = 3 if self.notebook.index("end") >= 3 else self.notebook.index("end")
                self.notebook.insert(idx, panel, text="🧭 " + i18n.t("nav_processes"))
            except Exception:
                self.notebook.add(panel, text="🧭 " + i18n.t("nav_processes"))
            return panel
        except Exception as exc:
            messagebox.showwarning(
                i18n.t("nav_processes"),
                f"El Centro de Procesos no está disponible: {exc}",
            )
            return None

    def _select_process_center(self):
        panel = _ensure_process_center(self)
        if panel is None:
            return
        _select_widget(self, panel)
        _set_active(self, "processes")

    def _ensure_conn_cure_path(self):
        panel = getattr(self, "conn_cure_path_panel", None)
        if panel is not None:
            return panel
        try:
            from gui.conn_cure_path_panel import ConnCurePathPanel
            panel = ConnCurePathPanel(self.notebook)
            self.conn_cure_path_panel = panel
            self.notebook.add(panel, text=i18n.t("nav_path"))
            return panel
        except Exception as exc:
            messagebox.showwarning(i18n.t("nav_path"), f"CONN-CURE Path: {exc}")
            return None

    def _select_conn_cure_path(self):
        panel = _ensure_conn_cure_path(self)
        if panel is None:
            return
        _select_widget(self, panel)
        _set_active(self, "path")

    def _select_conn_cure_wizard(self):
        panel = _ensure_conn_cure_path(self)
        if panel is None:
            return
        _select_widget(self, panel)
        _set_active(self, "wizard")
        try:
            panel.open_wizard()
        except Exception:
            pass

    def _ensure_current_findings(self):
        panel = getattr(self, "current_findings_panel", None)
        if panel is not None:
            return panel
        try:
            from gui.current_findings_panel import CurrentFindingsPanel
            panel = CurrentFindingsPanel(self.notebook)
            self.current_findings_panel = panel
            self.notebook.add(panel, text=i18n.t("nav_findings"))

            def _retab_findings(panel=panel):
                try:
                    self.notebook.tab(panel, text=i18n.t("nav_findings"))
                except Exception:
                    pass

            try:
                i18n.on_change(_retab_findings)
            except Exception:
                pass
            return panel
        except Exception as exc:
            messagebox.showwarning(i18n.t("nav_findings"), f"Current findings: {exc}")
            return None

    def _select_current_findings(self):
        panel = _ensure_current_findings(self)
        if panel is None:
            return
        _select_widget(self, panel)
        _set_active(self, "findings")
        try:
            panel.refresh()
        except Exception:
            pass

    def _ensure_candidate_factory(self):
        panel = getattr(self, "candidate_factory_discovery_panel", None)
        if panel is not None:
            return panel
        try:
            from gui.candidate_factory_discovery_panel import CandidateFactoryDiscoveryPanel
            panel = CandidateFactoryDiscoveryPanel(self.notebook)
            self.candidate_factory_discovery_panel = panel
            self.notebook.add(panel, text=i18n.t("nav_factory"))
            return panel
        except Exception as exc:
            messagebox.showwarning(i18n.t("nav_factory"), f"Candidate Factory: {exc}")
            return None

    def _select_candidate_factory_discovery(self):
        panel = _ensure_candidate_factory(self)
        if panel is None:
            return
        _select_widget(self, panel)
        _set_active(self, "factory")

    def _select_conn_cure_needs(self):
        panel = _ensure_conn_cure_path(self)
        if panel is None:
            return
        _select_widget(self, panel)
        _set_active(self, "needs")
        try:
            panel.refresh_status()
        except Exception:
            pass

    def _select_conn_cure_reports(self):
        panel = _ensure_conn_cure_path(self)
        if panel is None:
            return
        _select_widget(self, panel)
        _set_active(self, "reports")
        try:
            panel.open_reports_folder()
        except Exception:
            pass

    def _select_candidate_factory(self):
        panel = getattr(self, "candidate_factory_panel", None)
        if panel is None:
            messagebox.showwarning(
                i18n.t("ir_candidates_v"),
                "El panel de candidatos no está disponible.",
            )
            return
        _select_widget(self, panel)
        _set_active(self, "candidates")

    def _run_candidate_factory_from_nav(self):
        panel = getattr(self, "candidate_factory_panel", None)
        if panel is None:
            _select_candidate_factory(self)
            return
        _select_candidate_factory(self)
        fn = getattr(panel, "run_factory", None)
        if callable(fn):
            fn()

    def _select_map_clean(self):
        if callable(original_select_map):
            original_select_map(self)
        else:
            _select_widget(self, getattr(self, "discovery_map_panel", None))
        _set_active(self, "map")

    def _select_home_clean(self):
        if callable(original_select_home):
            original_select_home(self)
        else:
            _select_widget(self, getattr(self, "stages_panel", None))
        _set_active(self, "home")

    def _select_help_clean(self):
        if callable(original_select_help):
            original_select_help(self)
        else:
            try:
                tabs = self.notebook.tabs()
                if tabs:
                    self.notebook.select(tabs[-1])
            except Exception:
                pass
        _set_active(self, "help")

    def _select_etapa_clean(self, etapa_num, subtab_label=None):
        if callable(original_select_etapa):
            original_select_etapa(self, etapa_num, subtab_label)
        nav = {"0": "setup", "1": "discovery", "2": "atlas", "3": "experts", "4": "ip"}.get(str(etapa_num), "map")
        if etapa_num == "2" and subtab_label and "risk" in subtab_label:
            nav = "risk"
        if etapa_num == "2" and subtab_label and "v3d" in subtab_label:
            nav = "v3d"
        if etapa_num == "3" and subtab_label and "outreach" in subtab_label:
            nav = "outreach"
        _set_active(self, nav)

    def _go(self, key):
        routes = {
            "map": lambda: self._select_map(),
            "findings": lambda: self._select_current_findings(),
            "path": lambda: self._select_conn_cure_path(),
            "wizard": lambda: self._select_conn_cure_wizard(),
            "factory": lambda: self._select_candidate_factory_discovery(),
            "needs": lambda: self._select_conn_cure_needs(),
            "reports": lambda: self._select_conn_cure_reports(),
            "home": lambda: self._select_home(),
            "candidates": lambda: self._select_candidate_factory(),
            "processes": lambda: self._select_process_center(),
            "v30": lambda: self._select_v30_research(),
            "setup": lambda: self._select_etapa("0", "subtab_config"),
            "discovery": lambda: self._select_etapa("1", "subtab_dashboard"),
            "atlas": lambda: self._select_etapa("2", "subtab_atlas"),
            "risk": lambda: self._select_etapa("2", "subtab_risk"),
            "v3d": lambda: self._select_etapa("2", "subtab_v3d"),
            "experts": lambda: self._select_etapa("3", "subtab_experts"),
            "outreach": lambda: self._select_etapa("3", "subtab_outreach"),
            "ip": lambda: self._select_etapa("4", "subtab_notario"),
            "help": lambda: self._select_help(),
        }
        action = routes.get(key)
        if action:
            action()

    def _toggle_sidebar(self):
        self._sidebar_collapsed = not bool(getattr(self, "_sidebar_collapsed", False))
        sb = getattr(self, "_nav_sidebar", None)
        if sb is not None:
            sb.configure(width=56 if self._sidebar_collapsed else 185)
        _set_active(self, getattr(self, "_active_nav_key", "map"))

    def _install_sidebar(self):
        if getattr(self, "_sidebar_installed", False):
            return
        if not hasattr(self, "notebook"):
            return
        self._sidebar_installed = True
        self._sidebar_collapsed = False
        self._sidebar_buttons = {}
        _ensure_process_center(self)

        try:
            self.notebook.pack_forget()
        except Exception:
            pass

        sb = tk.Frame(self.root, bg="#020617", width=185, highlightthickness=1, highlightbackground="#1e293b")
        sb.pack(side="left", fill="y", padx=(5, 0), pady=5)
        sb.pack_propagate(False)
        self._nav_sidebar = sb

        tk.Button(
            sb,
            text="☰",
            command=lambda: _toggle_sidebar(self),
            font=("Segoe UI", 10, "bold"),
            bg="#0f172a",
            fg="#93c5fd",
            activebackground="#1e293b",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
        ).pack(fill="x", padx=6, pady=(8, 6))

        for key, label, _hint in NAV:
            btn = tk.Button(
                sb,
                text=_nav_label(key),
                command=lambda k=key: _go(self, k),
                font=("Segoe UI", 8, "bold"),
                anchor="w",
                bg="#0f172a",
                fg="#dbeafe",
                activebackground="#1e293b",
                activeforeground="#ffffff",
                relief="flat",
                bd=0,
                cursor="hand2",
                padx=12,
                pady=8,
            )
            btn.pack(fill="x", padx=6, pady=2)
            self._sidebar_buttons[key] = btn

        self._sidebar_safeflow_btn = tk.Button(
            sb,
            text=i18n.t("nav_safe_flow"),
            command=lambda: self._select_process_center(),
            font=("Segoe UI", 8, "bold"),
            bg="#16a34a",
            fg="#ffffff",
            activebackground="#15803d",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=8,
            pady=7,
        )
        self._sidebar_safeflow_btn.pack(fill="x", padx=8, pady=(8, 3))

        tk.Button(
            sb,
            text="▶ v29.3",
            command=lambda: self._run_candidate_factory_from_nav(),
            font=("Segoe UI", 8, "bold"),
            bg="#2563eb",
            fg="#ffffff",
            activebackground="#1d4ed8",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=8,
            pady=7,
        ).pack(fill="x", padx=8, pady=(3, 8))

        try:
            self.notebook.pack(side="left", fill="both", expand=True, padx=(4, 5), pady=5)
        except Exception:
            self.notebook.pack(fill="both", expand=True, padx=5, pady=5)
        _set_active(self, "map")

        # Re-etiquetar la barra lateral EN VIVO al cambiar idioma (ES <-> EN).
        def _relabel_sidebar():
            _set_active(self, getattr(self, "_active_nav_key", "map"))
            try:
                self._sidebar_safeflow_btn.configure(text=i18n.t("nav_safe_flow"))
            except Exception:
                pass
        try:
            i18n.on_change(_relabel_sidebar)
        except Exception:
            pass

    def _remove_duplicate_top_menus(self):
        labels_to_remove = {"flujo", "navegación", "navegacion", "ejecución", "ejecucion"}
        menubar = getattr(self, "_menubar", None)
        if menubar is None:
            return
        try:
            end = menubar.index("end")
        except Exception:
            return
        if end is None:
            return
        for idx in range(int(end), -1, -1):
            try:
                label = str(menubar.entrycget(idx, "label") or "")
            except Exception:
                continue
            clean = label.replace("&", "").strip().lower()
            if clean in labels_to_remove:
                try:
                    menubar.delete(idx)
                except Exception:
                    pass

    def _build_menubar_clean(self):
        original_build_menubar(self)
        _remove_duplicate_top_menus(self)
        try:
            self._menu_analysis.add_separator()
            self._menu_analysis.add_command(label=i18n.t("ir_process_center"), command=self._select_process_center)
            self._menu_analysis.add_command(label=i18n.t("ir_candidates_v"), command=self._select_candidate_factory)
            self._menu_analysis.add_command(label=i18n.t("ir_run_cf"), command=self._run_candidate_factory_from_nav)
        except Exception:
            pass

    def _build_ui_clean(self):
        original_build_ui(self)
        _install_sidebar(self)
        try:
            _remove_duplicate_top_menus(self)
        except Exception:
            pass

    def _no_horizontal_toolbar(self):
        return None

    def _navigate_from_infographic_clean(self, target):
        route = {
            "map": "map",
            "findings": "findings",
            "home": "home",
            "setup": "setup",
            "discovery": "discovery",
            "console": "discovery",
            "analysis": "atlas",
            "risk": "risk",
            "candidates": "candidates",
            "processes": "processes",
            "v30": "v30",
            "outreach": "outreach",
            "experts": "experts",
            "ip": "ip",
            "help": "help",
        }.get(target)
        if route:
            _go(self, route)

    MainWindow._select_widget = _select_widget
    MainWindow._select_process_center = _select_process_center
    MainWindow._select_current_findings = _select_current_findings
    MainWindow._select_conn_cure_path = _select_conn_cure_path
    MainWindow._select_conn_cure_wizard = _select_conn_cure_wizard
    MainWindow._select_conn_cure_needs = _select_conn_cure_needs
    MainWindow._select_conn_cure_reports = _select_conn_cure_reports
    MainWindow._select_candidate_factory_discovery = _select_candidate_factory_discovery
    MainWindow._select_candidate_factory = _select_candidate_factory
    MainWindow._run_candidate_factory_from_nav = _run_candidate_factory_from_nav
    MainWindow._select_map = _select_map_clean
    MainWindow._select_home = _select_home_clean
    MainWindow._select_help = _select_help_clean
    MainWindow._select_etapa = _select_etapa_clean
    MainWindow._build_menubar = _build_menubar_clean
    MainWindow._build_icon_toolbar = _no_horizontal_toolbar
    MainWindow._build_ui = _build_ui_clean
    MainWindow._navigate_from_infographic = _navigate_from_infographic_clean
    MainWindow._sidebar_ui_patch_v3 = True
