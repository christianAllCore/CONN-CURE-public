"""
interface_reengineering_patch.py — Reingeniería visual conservadora de la GUI.

Objetivo:
- Evitar que el usuario se pierda dentro de pestañas ocultas.
- Mantener el mapa como pantalla principal.
- Exponer Candidatos v29.2 como ruta visible.
- Eliminar navegación por índices fijos.
- No modificar gates científicos ni multiagente_conn.

Este módulo se aplica como monkey-patch controlado sobre MainWindow para que
el cambio sea reversible y de bajo riesgo.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

try:
    import gui.theme as theme
except Exception:  # pragma: no cover - fallback visual
    theme = None  # type: ignore


def apply_interface_reengineering(MainWindow):
    """Aplica mejoras de navegación y orientación a gui.main_window.MainWindow."""
    if getattr(MainWindow, "_conn_cure_ui_reengineered", False):
        return

    original_build_ui = MainWindow._build_ui
    original_build_menubar = MainWindow._build_menubar

    def _safe_colors():
        if theme is None:
            return {
                "BG_MAIN": "#0b1220",
                "FG_MUTED": "#cbd5e1",
            }
        try:
            return theme.get()
        except Exception:
            return {
                "BG_MAIN": "#0b1220",
                "FG_MUTED": "#cbd5e1",
            }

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

    def _select_candidate_factory(self):
        panel = getattr(self, "candidate_factory_panel", None)
        if panel is None:
            messagebox.showwarning(
                "Candidatos v29.2",
                "El panel de candidatos no está disponible.\n\n"
                "Verifica que gui/candidate_factory_panel.py cargue sin errores.",
            )
            return
        _select_widget(self, panel)
        _update_location(self)

    def _run_candidate_factory_from_nav(self):
        panel = getattr(self, "candidate_factory_panel", None)
        if panel is None:
            _select_candidate_factory(self)
            return
        _select_candidate_factory(self)
        runner = getattr(panel, "run_factory", None)
        if callable(runner):
            runner()

    def _select_home_safe(self):
        panel = getattr(self, "stages_panel", None)
        if panel is not None:
            _select_widget(self, panel)
        _update_location(self)

    def _select_map_safe(self):
        panel = getattr(self, "discovery_map_panel", None)
        if panel is None:
            return
        try:
            panel.view = "map"
            panel._draw()
        except Exception:
            pass
        _select_widget(self, panel)
        _update_location(self)

    def _select_help_safe(self):
        try:
            tabs = self.notebook.tabs()
            if tabs:
                self.notebook.select(tabs[-1])
        except Exception:
            pass
        _update_location(self)

    def _select_stage_safe(self, etapa_num: str, subtab: str | None = None):
        try:
            self._select_etapa(etapa_num, subtab)
        except Exception:
            pass
        _update_location(self)

    def _current_location_text(self):
        selected = ""
        try:
            selected = self.notebook.select()
        except Exception:
            selected = ""

        pairs = [
            (getattr(self, "discovery_map_panel", None), "🗺️ Mapa general", "Vista principal del flujo completo"),
            (getattr(self, "stages_panel", None), "📍 Inicio / Etapas", "Resumen de etapas del proyecto"),
            (getattr(self, "candidate_factory_panel", None), "🧪 Candidatos v29.2", "Cartera de hipótesis y evidencia"),
        ]
        for widget, title, subtitle in pairs:
            if widget is not None and str(widget) == selected:
                return title, subtitle

        wrappers = getattr(self, "_etapa_wrappers", {}) or {}
        stage_names = {
            "0": ("⚙️ Etapa 0 — Setup", "Configuración y dependencias"),
            "1": ("🔬 Etapa 1 — Descubrimiento", "Ejecución, consola y datos iniciales"),
            "2": ("📊 Etapa 2 — Análisis", "Atlas, validación 3D y riesgo"),
            "3": ("📧 Etapa 3 — Outreach", "Expertos, contactos y comunicación"),
            "4": ("🔏 Etapa 4 — Trazabilidad IP", "Evidencia, fechas y respaldo documental"),
        }
        for key, wrapper in wrappers.items():
            if wrapper is not None and str(wrapper) == selected:
                return stage_names.get(str(key), (f"Etapa {key}", ""))

        return "🧭 CONN-CURE", "Navegación robusta activa"

    def _update_location(self, *_args):
        title, subtitle = _current_location_text(self)
        var = getattr(self, "_workflow_location_var", None)
        if var is not None:
            var.set(title)
        sub = getattr(self, "_workflow_hint_var", None)
        if sub is not None:
            sub.set(subtitle)

    def _nav_button(self, parent, text, command, *, bg="#111827", fg="#e0f2fe", width=None):
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI Emoji", 9, "bold"),
            bg=bg,
            fg=fg,
            activebackground="#1f2937",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=9,
            pady=5,
            width=width,
        )
        return btn

    def _build_workflow_hud(self):
        """Panel guía persistente entre toolbar y contenido."""
        if getattr(self, "_workflow_hud_built", False):
            return
        if not hasattr(self, "notebook"):
            return

        t = _safe_colors()
        hud = tk.Frame(self.root, bg="#071421", highlightthickness=1, highlightbackground="#123044")
        try:
            hud.pack(fill="x", padx=5, pady=(4, 0), before=self.notebook)
        except Exception:
            hud.pack(fill="x", padx=5, pady=(4, 0))
        self._workflow_hud = hud
        self._workflow_hud_built = True

        left = tk.Frame(hud, bg="#071421")
        left.pack(side="left", fill="x", expand=True, padx=10, pady=7)

        self._workflow_location_var = tk.StringVar(value="🗺️ Mapa general")
        self._workflow_hint_var = tk.StringVar(value="Vista principal del flujo completo")

        tk.Label(
            left,
            textvariable=self._workflow_location_var,
            font=("Segoe UI Emoji", 10, "bold"),
            bg="#071421",
            fg="#e0f2fe",
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            left,
            textvariable=self._workflow_hint_var,
            font=("Segoe UI", 8),
            bg="#071421",
            fg="#93c5fd",
            anchor="w",
        ).pack(fill="x")

        right = tk.Frame(hud, bg="#071421")
        right.pack(side="right", padx=8, pady=6)

        _nav_button(self, right, "🗺️ Mapa", lambda: self._select_map(), bg="#0f172a").pack(side="left", padx=2)
        _nav_button(self, right, "🧪 Candidatos", lambda: self._select_candidate_factory(), bg="#1d4ed8").pack(side="left", padx=2)
        _nav_button(self, right, "▶ Ejecutar v29.2", lambda: self._run_candidate_factory_from_nav(), bg="#2563eb").pack(side="left", padx=2)
        _nav_button(self, right, "🛡️ Siguiente seguro", lambda: self._siguiente_seguro(), bg="#92400e").pack(side="left", padx=2)

        footer = tk.Label(
            hud,
            text="GREEN computacional ≠ lab-ready · El mapa se conserva como brújula principal · Candidatos v29.2 queda visible",
            font=("Segoe UI", 7),
            bg="#071421",
            fg=t.get("FG_MUTED", "#cbd5e1"),
            anchor="center",
        )
        footer.pack(side="bottom", fill="x", padx=8, pady=(0, 4))

        try:
            self.notebook.bind("<<NotebookTabChanged>>", lambda event: _update_location(self), add="+")
        except Exception:
            pass
        _update_location(self)

    def _build_icon_toolbar_reengineered(self):
        """Barra superior rediseñada por flujo, sin índices fijos."""
        if getattr(self, "_workflow_toolbar_built", False):
            return
        self._workflow_toolbar_built = True

        bar = tk.Frame(self.root, bg="#020617", highlightthickness=1, highlightbackground="#0f172a")
        try:
            bar.pack(fill="x", side="top", before=self.status_strip)
        except Exception:
            bar.pack(fill="x", side="top")

        def group(title):
            frame = tk.Frame(bar, bg="#020617")
            frame.pack(side="left", padx=(6, 2), pady=4)
            tk.Label(
                frame,
                text=title,
                font=("Segoe UI", 7, "bold"),
                bg="#020617",
                fg="#64748b",
                anchor="w",
            ).pack(fill="x", padx=2)
            row = tk.Frame(frame, bg="#020617")
            row.pack(fill="x")
            return row

        g0 = group("ORIENTACIÓN")
        _nav_button(self, g0, "🗺️ Mapa", lambda: self._select_map()).pack(side="left", padx=2)
        _nav_button(self, g0, "📍 Etapas", lambda: self._select_home()).pack(side="left", padx=2)

        g1 = group("TRABAJO")
        _nav_button(self, g1, "⚙️ Setup", lambda: self._select_etapa("0", "subtab_config")).pack(side="left", padx=2)
        _nav_button(self, g1, "🔬 Descubrir", lambda: self._select_etapa("1", "subtab_dashboard")).pack(side="left", padx=2)
        _nav_button(self, g1, "🧪 Candidatos", lambda: self._select_candidate_factory(), bg="#1d4ed8").pack(side="left", padx=2)

        g2 = group("EVIDENCIA")
        _nav_button(self, g2, "📊 Atlas", lambda: self._select_etapa("2", "subtab_atlas")).pack(side="left", padx=2)
        _nav_button(self, g2, "🛡️ Riesgo", lambda: self._select_etapa("2", "subtab_risk")).pack(side="left", padx=2)
        _nav_button(self, g2, "🧊 3D", lambda: self._select_etapa("2", "subtab_v3d")).pack(side="left", padx=2)

        g3 = group("SALIDA")
        _nav_button(self, g3, "🧠 Expertos", lambda: self._select_etapa("3", "subtab_experts")).pack(side="left", padx=2)
        _nav_button(self, g3, "📧 Outreach", lambda: self._select_etapa("3", "subtab_outreach")).pack(side="left", padx=2)
        _nav_button(self, g3, "🔏 IP", lambda: self._select_etapa("4", "subtab_notario")).pack(side="left", padx=2)
        _nav_button(self, g3, "❓ Ayuda", lambda: self._select_help()).pack(side="left", padx=2)

    def _build_menubar_reengineered(self):
        original_build_menubar(self)

        try:
            flow_menu = self._new_menu(self._menubar)
            self._menubar.insert_cascade(1, label="🧭 Flujo", menu=flow_menu)
            flow_menu.add_command(label="🗺️ Mapa general", command=self._select_map)
            flow_menu.add_command(label="📍 Inicio / etapas", command=self._select_home)
            flow_menu.add_separator()
            flow_menu.add_command(label="🧪 Candidatos v29.2 / Evidence Portfolio", command=self._select_candidate_factory)
            flow_menu.add_command(label="▶ Ejecutar cartera v29.2", command=self._run_candidate_factory_from_nav)
            flow_menu.add_separator()
            flow_menu.add_command(label="⚙️ Setup", command=lambda: self._select_etapa("0", "subtab_config"))
            flow_menu.add_command(label="🔬 Descubrimiento", command=lambda: self._select_etapa("1", "subtab_dashboard"))
            flow_menu.add_command(label="📊 Análisis / Atlas", command=lambda: self._select_etapa("2", "subtab_atlas"))
            flow_menu.add_command(label="🛡️ Riesgo", command=lambda: self._select_etapa("2", "subtab_risk"))
            flow_menu.add_command(label="📧 Outreach", command=lambda: self._select_etapa("3", "subtab_outreach"))
            flow_menu.add_command(label="🔏 IP / Notario", command=lambda: self._select_etapa("4", "subtab_notario"))
        except Exception:
            pass

        try:
            self._menu_analysis.add_separator()
            self._menu_analysis.add_command(
                label="🧪 Candidatos v29.2 / Evidence Portfolio",
                command=self._select_candidate_factory,
            )
            self._menu_analysis.add_command(
                label="▶ Ejecutar cartera v29.2",
                command=self._run_candidate_factory_from_nav,
            )
        except Exception:
            pass

    def _build_ui_reengineered(self):
        original_build_ui(self)
        _build_workflow_hud(self)

    def _navigate_from_infographic_reengineered(self, target: str):
        routes = {
            "map": lambda: self._select_map(),
            "home": lambda: self._select_home(),
            "setup": lambda: self._select_etapa("0", "subtab_config"),
            "discovery": lambda: self._select_etapa("1", "subtab_dashboard"),
            "console": lambda: self._select_etapa("1", "subtab_console"),
            "analysis": lambda: self._select_etapa("2", "subtab_atlas"),
            "risk": lambda: self._select_etapa("2", "subtab_risk"),
            "candidates": lambda: self._select_candidate_factory(),
            "outreach": lambda: self._select_etapa("3", "subtab_outreach"),
            "experts": lambda: self._select_etapa("3", "subtab_experts"),
            "ip": lambda: self._select_etapa("4", "subtab_notario"),
            "help": lambda: self._select_help(),
        }
        action = routes.get(target)
        if action:
            action()

    # Métodos públicos añadidos/reemplazados.
    MainWindow._select_widget = _select_widget
    MainWindow._select_candidate_factory = _select_candidate_factory
    MainWindow._run_candidate_factory_from_nav = _run_candidate_factory_from_nav
    MainWindow._select_home = _select_home_safe
    MainWindow._select_map = _select_map_safe
    MainWindow._select_help = _select_help_safe
    MainWindow._select_etapa_original = getattr(MainWindow, "_select_etapa", None)

    # Envolver _select_etapa para refrescar la brújula después de navegar.
    old_select_etapa = getattr(MainWindow, "_select_etapa", None)
    if callable(old_select_etapa):
        def _select_etapa_wrapped(self, etapa_num: str, subtab_label: str | None = None):
            old_select_etapa(self, etapa_num, subtab_label)
            _update_location(self)
        MainWindow._select_etapa = _select_etapa_wrapped

    MainWindow._update_workflow_location = _update_location
    MainWindow._build_icon_toolbar = _build_icon_toolbar_reengineered
    MainWindow._build_menubar = _build_menubar_reengineered
    MainWindow._build_ui = _build_ui_reengineered
    MainWindow._navigate_from_infographic = _navigate_from_infographic_reengineered
    MainWindow._conn_cure_ui_reengineered = True
