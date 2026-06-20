"""
main_window.py — Ventana principal del CONN-CURE Control Center.

Layout:
  ┌────────────────────────────────────────────────────────────┐
  │ [🧬 CONN-CURE]  barra de título             [ES/EN] [🌙]  │
  ├────────────────────────────────────────────────────────────┤
  │ [▶ Iniciar] [⏸ Pausar] [⏹ Detener] [↺ Nuevo] | Estado●  │
  ├────────────────────────────────────────────────────────────┤
  │ [Dashboard] [Consola] [Configuración] [Ayuda]              │
  ├────────────────────────────────────────────────────────────┤
  │              contenido del tab activo                      │
  ├────────────────────────────────────────────────────────────┤
  │ Ciclo N │ $XX.XX │ Score XX% │ Uptime 00:00:00 │ [🔽 Tray]│
  └────────────────────────────────────────────────────────────┘
"""
import json
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

import gui.theme as theme
import gui.i18n  as i18n

from gui.runner          import ConnCureRunner
from gui.config_manager  import ConfigManager
from gui.config_panel    import ConfigPanel
from gui.console_panel   import ConsolePanel
from gui.dashboard_panel import DashboardPanel
from gui.outreach_panel  import OutreachPanel
from gui.kaggle_panel    import KagglePanel
from gui.validation3d_panel import Validation3DPanel
from gui.molecular_atlas_panel import MolecularAtlasPanel
from gui.timestamps_panel import TimestampsPanel
from gui.risk_calibration_panel import RiskCalibrationPanel
from gui.experts_panel import ExpertsPanel
from gui.stages_panel import StagesPanel
from gui.etapa_wrapper import EtapaWrapper
from gui.breadcrumb_bar import BreadcrumbBar
from gui.status_strip import StatusStrip
from gui.discovery_explainer_panel import DiscoveryExplainerPanel
from gui.discovery_map_panel import DiscoveryMapPanel
from gui.candidate_factory_panel import CandidateFactoryPanel
from gui.v30_research_panel import V30ResearchPanel
from gui.tray_manager    import TrayManager, tray_disponible

BTN_COMMON = {
    "relief": "flat", "font": ("Arial", 9, "bold"),
    "padx": 10, "pady": 5, "cursor": "hand2", "borderwidth": 0,
}
STATUS_COLORS = {
    "corriendo": "#2e7d32",
    "detenido":  "#888888",
    "error":     "#c62828",
    "running":   "#2e7d32",
    "stopped":   "#888888",
}
REFRESH_MS = 2000


class MainWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        self._style = ttk.Style(root)
        self._style.theme_use("clam")

        # Paths
        self.gui_dir     = Path(__file__).parent
        self.project_dir = self.gui_dir.parent / "multiagente_conn"

        # Sub-sistemas
        self.cfg_mgr = ConfigManager(self.project_dir)
        self.runner  = ConnCureRunner(
            project_dir=self.project_dir,
            on_status_change=self._on_status_change,
        )
        self.tray = TrayManager(root=self.root, on_quit=self._on_quit)

        self._setup_window()
        self._build_ui()
        self.tray.setup()
        self._start_refresh_loop()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)

        # Registrar callbacks de tema/idioma
        theme.on_change(self._apply_theme)
        i18n.on_change(self._apply_lang)

    # ── Configuración de ventana ──────────────────────────────────────────────

    def _setup_window(self):
        self.root.title("🧬 CONN-CURE — Control Center")
        self.root.geometry("1100x720")
        self.root.minsize(850, 570)
        t = theme.get()
        self.root.configure(bg=t["BG_MAIN"])
        theme.apply_ttk(self._style)

    # ── Construcción UI ───────────────────────────────────────────────────────

    def _build_ui(self):
        t = theme.get()

        # ── Menubar (toda la funcionalidad organizada) ──────────────────────
        self._build_menubar()

        # ── Header ───────────────────────────────────────────────────────────
        self._header = tk.Frame(self.root, bg=t["BG_HDR"], height=48)
        self._header.pack(fill="x", side="top")
        self._header.pack_propagate(False)

        self._lbl_control_center = tk.Label(self._header, text=i18n.t("mw_control_center"),
                 font=("Arial", 14, "bold"),
                 bg=t["BG_HDR"], fg=t["FG_HDR"])
        self._lbl_control_center.pack(side="left", padx=15, pady=10)

        self._lbl_subtitle = tk.Label(
            self._header, text=i18n.t("app_subtitle"),
            font=("Arial", 9), bg=t["BG_HDR"], fg=t["FG_HDR2"])
        self._lbl_subtitle.pack(side="left", padx=5, pady=10)

        # Botones de idioma y tema (derecha del header)
        tc = theme.get()["BTN_TOGGLE"]
        self._btn_theme = tk.Button(
            self._header,
            text=i18n.t("btn_theme_dark"),
            command=self._toggle_theme,
            font=("Arial", 8, "bold"), relief="flat", padx=8, pady=3,
            cursor="hand2", borderwidth=0,
            **tc,
        )
        self._btn_theme.pack(side="right", padx=(3, 10), pady=10)

        self._btn_lang = tk.Button(
            self._header,
            text=i18n.t("btn_lang"),
            command=self._toggle_lang,
            font=("Arial", 8, "bold"), relief="flat", padx=8, pady=3,
            cursor="hand2", borderwidth=0,
            **tc,
        )
        self._btn_lang.pack(side="right", padx=3, pady=10)

        self._btn_email = tk.Button(
            self._header,
            text=i18n.t("mw_blueprint"),
            command=self._send_blueprint_dialog,
            font=("Arial", 8, "bold"), relief="flat", padx=8, pady=3,
            cursor="hand2", borderwidth=0,
            bg="#1565c0", fg="white", activebackground="#1976d2", activeforeground="white",
        )
        self._btn_email.pack(side="right", padx=3, pady=10)

        # ── Barra de control ─────────────────────────────────────────────────
        self._ctrl = tk.Frame(self.root, bg=t["BG_CTRL"], pady=6)
        self._ctrl.pack(fill="x", side="top")

        self.btn_start = self._btn(self._ctrl, i18n.t("btn_start"),
                                   self._iniciar_continuo, theme.get()["BTN_START"])
        self.btn_start.pack(side="left", padx=(8, 3))

        self.btn_one = self._btn(self._ctrl, i18n.t("btn_one"),
                                 self._iniciar_un_ciclo, theme.get()["BTN_ONE"])
        self.btn_one.pack(side="left", padx=3)

        self.btn_next_gate = self._btn(self._ctrl, i18n.t("btn_next_gate"),
                                       self._siguiente_seguro, theme.get()["BTN_NEW"])
        self.btn_next_gate.pack(side="left", padx=3)

        self.btn_green_plus = self._btn(self._ctrl, i18n.t("btn_green_plus"),
                                        self._auditoria_green_plus, theme.get()["BTN_NEW"])
        self.btn_green_plus.pack(side="left", padx=3)

        # ── Botones de analisis: ya NO se crean como botones en el toolbar ──
        # Todos accesibles desde el menubar arriba (menu Analisis / Seguridad).
        # Se crean sin pack para que las referencias existan (para state mgmt).
        self.btn_historico  = self._btn(self._ctrl, i18n.t("btn_historico"),
                                        self._analisis_historico, theme.get()["BTN_NEW"])
        self.btn_expander   = self._btn(self._ctrl, i18n.t("btn_expander"),
                                        self._epitope_expander, theme.get()["BTN_NEW"])
        self.btn_mhc        = self._btn(self._ctrl, i18n.t("btn_mhc"),
                                        self._validar_mhc, theme.get()["BTN_NEW"])
        self.btn_netmhcpan  = self._btn(self._ctrl, i18n.t("btn_netmhcpan"),
                                        self._validar_netmhcpan, theme.get()["BTN_NEW"])
        self.btn_categorize = self._btn(self._ctrl, i18n.t("btn_categorize"),
                                        self._categorizar, theme.get()["BTN_NEW"])
        self.btn_cyp11b1    = self._btn(self._ctrl, i18n.t("btn_cyp11b1"),
                                        self._check_cyp11b1, theme.get()["BTN_NEW"])
        self.btn_steroido   = self._btn(self._ctrl, i18n.t("btn_steroido"),
                                        self._check_steroidogenesis, theme.get()["BTN_NEW"])
        # NO se .pack() ninguno — solo existen como referencia para state mgmt

        self.btn_resolve_amber = self._btn(self._ctrl, i18n.t("btn_resolve_amber"),
                                           self._resolver_amber, theme.get()["BTN_NEW"])
        # Ruta unica: SIGUIENTE SEGURO detecta AMBER y ejecuta el resolver.
        # Se conserva el handler como respaldo interno, pero no se muestra otro boton.

        self.btn_stop = self._btn(self._ctrl, i18n.t("btn_stop"),
                                  self._detener, theme.get()["BTN_STOP"])
        self.btn_stop.pack(side="left", padx=3)
        self.btn_stop.config(state="disabled")

        ttk.Separator(self._ctrl, orient="vertical").pack(
            side="left", fill="y", padx=8, pady=4)

        self.btn_new = self._btn(self._ctrl, i18n.t("btn_new"),
                                 self._nuevo_ciclo, theme.get()["BTN_NEW"])
        self.btn_new.pack(side="left", padx=3)

        # Estado (derecha)
        self._status_dot = tk.Label(self._ctrl, text="●", font=("Arial", 14),
                                    fg="#888", bg=t["BG_CTRL"])
        self._status_dot.pack(side="right", padx=(0, 5))
        self._status_label = tk.Label(self._ctrl, text=i18n.t("st_stopped"),
                                      font=("Arial", 9, "bold"),
                                      fg="#888", bg=t["BG_CTRL"])
        self._status_label.pack(side="right", padx=5)
        self._lbl_status = tk.Label(self._ctrl, text=i18n.t("lbl_status"),
                                    font=("Arial", 9), bg=t["BG_CTRL"],
                                    fg=t["FG_MUTED"])
        self._lbl_status.pack(side="right")

        # Selector de modo
        ttk.Separator(self._ctrl, orient="vertical").pack(
            side="right", fill="y", padx=8, pady=4)
        self._lbl_mode = tk.Label(self._ctrl, text=i18n.t("lbl_mode"),
                                  font=("Arial", 8), bg=t["BG_CTRL"],
                                  fg=t["FG_MUTED"])
        self._lbl_mode.pack(side="right")
        self._modo_var = tk.StringVar(value="continuo")
        self._rb_cont = ttk.Radiobutton(self._ctrl, text=i18n.t("mode_cont"),
                                        variable=self._modo_var, value="continuo")
        self._rb_cont.pack(side="right", padx=3)
        self._rb_one  = ttk.Radiobutton(self._ctrl, text=i18n.t("mode_one"),
                                        variable=self._modo_var, value="un_ciclo")
        self._rb_one.pack(side="right", padx=3)

        # ── Notebook (tabs) + Breadcrumb ────────────────────────────────────
        # NUEVO DISENO (2026-06-04): 7 pestanas top-level agrupadas por etapa.
        # Cada etapa contiene:
        #   - Header coloreado
        #   - Info-panel "que hace" + "que afecta" + acciones seguras vs criticas
        #   - Sub-notebook con sub-paneles
        # Encima del notebook hay un breadcrumb que dice donde esta el usuario.

        try:
            self._style.layout("MapRoot.TNotebook.Tab", [])
            self._style.configure("MapRoot.TNotebook", tabmargins=0, borderwidth=0)
        except Exception:
            pass
        self.notebook = ttk.Notebook(self.root, style="MapRoot.TNotebook")

        # 🧭 INICIO — Dashboard de flujo del proyecto
        self.discovery_map_panel = DiscoveryMapPanel(
            self.notebook,
            navigate=self._navigate_from_infographic,
        )
        self.notebook.add(self.discovery_map_panel, text=i18n.t("tab_discovery_map"))

        # Inicio queda como pantalla secundaria accesible desde el infograma.
        self.stages_panel = StagesPanel(self.notebook, notebook_ref=self.notebook,
                                         project_dir=self.project_dir)
        self.notebook.add(self.stages_panel, text=i18n.t("tab_stages"))

        # === v29.2: Candidate Factory / Evidence Portfolio ===
        try:
            self.candidate_factory_panel = CandidateFactoryPanel(self.notebook)
            self.notebook.add(self.candidate_factory_panel, text=i18n.t("tab_candidates"))
        except Exception:
            pass

        # === Roles de investigacion (orquestacion visible) ===
        try:
            from gui.research_roles_panel import ResearchRolesPanel
            self.research_roles_panel = ResearchRolesPanel(self.notebook)
            self.notebook.add(self.research_roles_panel, text=i18n.t("tab_roles"))
        except Exception:
            pass


        # === v30: Research Agent Groups / Candidate Expansion ===
        try:
            self.v30_research_panel = V30ResearchPanel(self.notebook)
            self.notebook.add(self.v30_research_panel, text=i18n.t("tab_v30"))
        except Exception:
            pass

        # === ETAPA 0: SETUP ===
        e0 = EtapaWrapper(
            self.notebook, num="0", icon="⚙️",
            title_key="etapa0_title", subtitle_key="etapa0_subtitle",
            what_does_key="etapa0_what_does",
            what_affects_key="etapa0_what_affects",
            safe_keys=["etapa0_safe_1", "etapa0_safe_2", "etapa0_safe_3"],
            critical_keys=["etapa0_critical_1", "etapa0_critical_2",
                           "etapa0_critical_3"],
        )
        self.config_panel = ConfigPanel(e0.sub_notebook, self.cfg_mgr)
        e0.add_tab(self.config_panel, "subtab_config")
        self.notebook.add(e0, text=i18n.t("tab_etapa0"))

        # === ETAPA 1: DESCUBRIMIENTO COMPUTACIONAL ===
        e1 = EtapaWrapper(
            self.notebook, num="1", icon="🔬",
            title_key="etapa1_title", subtitle_key="etapa1_subtitle",
            what_does_key="etapa1_what_does",
            what_affects_key="etapa1_what_affects",
            safe_keys=["etapa1_safe_1", "etapa1_safe_2", "etapa1_safe_3"],
            critical_keys=["etapa1_critical_1", "etapa1_critical_2",
                           "etapa1_critical_3"],
        )
        # Como funciona — sub-pestana 1 con diagrama del pipeline + botones explicados
        self.discovery_explainer = DiscoveryExplainerPanel(e1.sub_notebook)
        e1.add_tab(self.discovery_explainer, "subtab_discovery_explainer")
        self.dashboard = DashboardPanel(e1.sub_notebook, self.cfg_mgr)
        e1.add_tab(self.dashboard, "subtab_dashboard")
        self.console = ConsolePanel(e1.sub_notebook)
        e1.add_tab(self.console, "subtab_console")
        self.kaggle_panel = KagglePanel(e1.sub_notebook, self.project_dir)
        e1.add_tab(self.kaggle_panel, "subtab_kaggle")
        self.notebook.add(e1, text=i18n.t("tab_etapa1"))

        # === ETAPA 2: ANALISIS Y PRIORIZACION ===
        e2 = EtapaWrapper(
            self.notebook, num="2", icon="📊",
            title_key="etapa2_title", subtitle_key="etapa2_subtitle",
            what_does_key="etapa2_what_does",
            what_affects_key="etapa2_what_affects",
            safe_keys=["etapa2_safe_1", "etapa2_safe_2", "etapa2_safe_3",
                       "etapa2_safe_4", "etapa2_safe_5"],
            critical_keys=["etapa2_critical_1"],
        )
        self.atlas_panel = MolecularAtlasPanel(
            e2.sub_notebook, self.project_dir,
            notebook=self.notebook,
            console_panel=self.console,
        )
        e2.add_tab(self.atlas_panel, "subtab_atlas")
        self.v3d_panel = Validation3DPanel(e2.sub_notebook, self.project_dir)
        e2.add_tab(self.v3d_panel, "subtab_v3d")
        self.risk_panel = RiskCalibrationPanel(e2.sub_notebook, self.project_dir)
        e2.add_tab(self.risk_panel, "subtab_risk")
        self.notebook.add(e2, text=i18n.t("tab_etapa2"))

        # === ETAPA 3: OUTREACH CIENTIFICO ===
        e3 = EtapaWrapper(
            self.notebook, num="3", icon="📧",
            title_key="etapa3_title", subtitle_key="etapa3_subtitle",
            what_does_key="etapa3_what_does",
            what_affects_key="etapa3_what_affects",
            safe_keys=["etapa3_safe_1", "etapa3_safe_2", "etapa3_safe_3",
                       "etapa3_safe_4", "etapa3_safe_5"],
            critical_keys=["etapa3_critical_1", "etapa3_critical_2",
                           "etapa3_critical_3"],
        )
        self.experts_panel = ExpertsPanel(e3.sub_notebook, self.project_dir)
        e3.add_tab(self.experts_panel, "subtab_experts")
        self.outreach_panel = OutreachPanel(
            e3.sub_notebook, self.cfg_mgr, self.project_dir)
        e3.add_tab(self.outreach_panel, "subtab_outreach")
        self.notebook.add(e3, text=i18n.t("tab_etapa3"))

        # === ETAPA 4: TRAZABILIDAD IP ===
        e4 = EtapaWrapper(
            self.notebook, num="4", icon="🔏",
            title_key="etapa4_title", subtitle_key="etapa4_subtitle",
            what_does_key="etapa4_what_does",
            what_affects_key="etapa4_what_affects",
            safe_keys=["etapa4_safe_1", "etapa4_safe_2", "etapa4_safe_3",
                       "etapa4_safe_4", "etapa4_safe_5"],
            critical_keys=["etapa4_critical_1"],
        )
        self.timestamps_panel = TimestampsPanel(e4.sub_notebook, self.project_dir)
        e4.add_tab(self.timestamps_panel, "subtab_notario")
        self.notebook.add(e4, text=i18n.t("tab_etapa4"))

        # Guardar referencias a wrappers para el StagesPanel
        self._etapa_wrappers = {
            "0": e0, "1": e1, "2": e2, "3": e3, "4": e4,
        }
        # Re-conectar StagesPanel con las nuevas referencias
        self.stages_panel.etapa_wrappers = self._etapa_wrappers

        # ℹ️ Ayuda
        info_frame = self._build_info_tab()
        self._info_frame = info_frame
        self.notebook.add(info_frame, text=i18n.t("tab_help"))

        # ── Status Strip persistente + Breadcrumb arriba del notebook ─────
        # Orden de packing (top → bottom):
        #   1. StatusStrip (score/ciclo/fase del proyecto, siempre visible)
        #   2. BreadcrumbBar (donde estoy)
        #   3. Notebook (contenido)
        self.status_strip = StatusStrip(self.root)
        self.status_strip.pack(fill="x")
        self._btn_global_map = tk.Button(
            self.status_strip,
            text=i18n.t("mw_back_map"),
            command=self._select_map,
            font=("Segoe UI", 8, "bold"),
            bg="#071421",
            fg="#7dd3fc",
            activebackground="#0b2236",
            activeforeground="#e0f2fe",
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=1,
            borderwidth=0,
        )
        self._btn_global_map.pack(side="right", padx=(4, 8), pady=5)
        self.breadcrumb = BreadcrumbBar(self.root, self.notebook)
        # Breadcrumb visual oculto: el mapa v2 contiene la navegacion principal.
        # Se mantiene el objeto para compatibilidad con apply_lang/callbacks.
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)

        # ── Barra de ICONOS a color (navegacion) — los menus nativos de Tk en
        #    Windows salen monocromos; estos botones SI muestran emoji a color.
        self._build_icon_toolbar()

        # ── Barra de estado inferior ─────────────────────────────────────────
        self._statusbar = tk.Frame(self.root, bg=t["BG_SB"], height=28)
        self._statusbar.pack(fill="x", side="bottom")
        self._statusbar.pack_propagate(False)

        self._sb_vars = {}
        self._sb_labels = {}   # etiquetas separadas para traducir
        for key, i18n_key, default in [
            ("ciclo",  "sb_ciclo",  "—"),
            ("score",  "sb_score",  "—"),
            ("gasto",  "sb_gasto",  "$0.00"),
            ("uptime", "sb_uptime", "—"),
        ]:
            var = tk.StringVar(value=default)
            self._sb_vars[key] = var
            lbl = tk.Label(self._statusbar,
                           text=f"{i18n.t(i18n_key)}: ",
                           font=("Arial", 8), bg=t["BG_SB"], fg=t["FG_MUTED"])
            lbl.pack(side="left", padx=(12, 0))
            self._sb_labels[key] = (lbl, i18n_key)
            val_lbl = tk.Label(self._statusbar, textvariable=var,
                               font=("Arial", 8, "bold"),
                               bg=t["BG_SB"], fg=t["FG_MUTED"])
            val_lbl.pack(side="left", padx=(0, 4))
            ttk.Separator(self._statusbar, orient="vertical").pack(
                side="left", fill="y", pady=4)

        # Hot-reload info label
        self._lbl_hotreload = tk.Label(
            self._statusbar,
            text="",  # se rellena en _apply_lang
            font=("Arial", 7), bg=t["BG_SB"], fg="#1565c0",
            anchor="w",
        )
        self._lbl_hotreload.pack(side="left", padx=8)

        tray_txt = i18n.t("sb_tray") if tray_disponible() else i18n.t("sb_min")
        self._btn_tray = tk.Button(
            self._statusbar, text=tray_txt,
            command=self._minimizar_tray,
            font=("Arial", 8), bg=t["BG_SB"], fg=t["FG_MUTED"],
            relief="flat", cursor="hand2")
        self._btn_tray.pack(side="right", padx=8)

        self._apply_lang()   # pone texto hotreload

    # ── Menubar ──────────────────────────────────────────────────────────

    def _new_menu(self, parent):
        """Menu nativo con fuente emoji para reducir iconos tipo ASCII."""
        try:
            return tk.Menu(
                parent,
                tearoff=0,
                font=("Segoe UI Emoji", 9),
                activebackground="#dbeafe",
                activeforeground="#0f172a",
            )
        except tk.TclError:
            return tk.Menu(parent, tearoff=0)

    def _add_menu_group(self, parent, group_key: str, items: list[tuple[str, object]]):
        group = self._new_menu(parent)
        for label_key, command in items:
            group.add_command(label=i18n.t(label_key), command=command)
        parent.add_cascade(label=i18n.t(group_key), menu=group)
        return group

    def _build_menubar(self):
        """Construye el menubar superior. Clasificacion:
           Archivo | Navegacion | Ejecucion | Analisis ($0) |
           Validacion inmunologica | Seguridad | Ver | Ayuda
        """
        self._menubar = self._new_menu(self.root)
        self.root.config(menu=self._menubar)

        # ── Menu Archivo ──
        self._menu_file = self._new_menu(self._menubar)
        self._menubar.add_cascade(label=i18n.t("menu_file"), menu=self._menu_file)
        self._menu_file.add_command(label=i18n.t("menu_settings"),
                                    command=lambda: self._select_etapa("0", "config"))
        self._menu_file.add_separator()
        self._menu_file.add_command(label=i18n.t("mi_file_anexo"),
                                    command=self._generar_anexo_v28_5_1_A)
        self._menu_file.add_separator()
        self._menu_file.add_command(label=i18n.t("menu_quit"),
                                    command=self._on_close_button)

        self._build_navigation_menu()

        # ── Menu Ejecucion (lanza/detiene ciclos — consume API Anthropic) ──
        self._menu_cycle = self._new_menu(self._menubar)
        self._menubar.add_cascade(label=i18n.t("menu_cycle"), menu=self._menu_cycle)
        self._add_menu_group(self._menu_cycle, "🟢 Ciclos", [
            ("mi_run_continuous", self._iniciar_continuo),
            ("mi_run_one", self._iniciar_un_ciclo),
            ("mi_run_new", self._nuevo_ciclo),
        ])
        self._add_menu_group(self._menu_cycle, "🟠 Control seguro", [
            ("mi_run_safe", self._siguiente_seguro),
            ("mi_run_green_plus", self._auditoria_green_plus),
            ("mi_run_stop", self._detener),
        ])

        # ── Menu Analisis ($0 — operaciones locales sobre datos generados) ──
        self._menu_analysis = self._new_menu(self._menubar)
        self._menubar.add_cascade(label=i18n.t("menu_analysis"), menu=self._menu_analysis)
        self._add_menu_group(self._menu_analysis, "🔵 Exploracion local", [
            ("mi_an_historical", self._analisis_historico),
            ("mi_an_expander", self._epitope_expander),
        ])
        self._add_menu_group(self._menu_analysis, "🟣 Scoring y priorizacion", [
            ("mi_an_categorize", self._categorizar),
            ("mi_an_integrate", self._integrar_score),
        ])

        # ── Menu Validacion inmunologica (organizado por sub-categoria) ──
        self._menu_validation = self._new_menu(self._menubar)
        self._menubar.add_cascade(label=i18n.t("menu_validation"), menu=self._menu_validation)

        self._add_menu_group(self._menu_validation, "🔵 Asistente Maestro", [
            ("mi_vl_maestro_dash", self._maestro_dashboard),
            ("mi_vl_maestro_crit", self._maestro_critical),
            ("mi_vl_maestro_pend", self._maestro_pending),
        ])
        self._add_menu_group(self._menu_validation, "🟢 Binding & Stability", [
            ("mi_vl_mhcflurry", self._validar_mhc),
            ("mi_vl_netmhcpan", self._validar_netmhcpan),
        ])
        self._add_menu_group(self._menu_validation, "🟣 Inmunogenicidad", [
            ("mi_vl_immuno", self._validar_inmunogenicidad),
            ("mi_vl_prime", self._validar_prime),
            ("mi_vl_nettcr", self._asistente_nettcr),
        ])
        self._add_menu_group(self._menu_validation, "🟡 Evidencia experimental", [
            ("mi_vl_iedb", self._iedb_lookup),
        ])
        self._add_menu_group(self._menu_validation, "🔴 Seguridad biologica", [
            ("mi_vl_blast", self._blast_human),
            ("mi_vl_segbio", self._seguridad_biologica),
        ])
        self._add_menu_group(self._menu_validation, "🌎 Cobertura HLA", [
            ("mi_vl_popcov", self._iedb_popcov),
        ])
        self._add_menu_group(self._menu_validation, "🧊 Estructura / dinamica", [
            ("mi_vl_md", self._md_estabilidad_pmhc),
            ("mi_vl_md_kaggle", self._md_kaggle_gen),
            ("mi_vl_md_upload", self._md_kaggle_upload),
            ("mi_vl_md_status", self._kaggle_status),
            ("mi_vl_md_asistente", self._asistente_kaggle),
        ])
        self._add_menu_group(self._menu_validation, "🧪 Modelos experimentales", [
            ("mi_vl_h2pan", self._validar_neth2pan),
        ])
        self._add_menu_group(self._menu_validation, "🔗 Pipeline integrado", [
            ("mi_vl_extra_abc", self._validacion_avanzada_abc),
        ])

        # ── Menu Seguridad ──
        self._menu_safety = self._new_menu(self._menubar)
        self._menubar.add_cascade(label=i18n.t("menu_safety"), menu=self._menu_safety)
        self._add_menu_group(self._menu_safety, "🔴 Adrenal / off-target", [
            ("mi_sf_cyp11b1", self._check_cyp11b1),
            ("mi_sf_steroido", self._check_steroidogenesis),
        ])
        self._add_menu_group(self._menu_safety, "🟠 Gates pendientes", [
            ("mi_sf_amber", self._resolver_amber),
        ])

        # ── Menu Ver ──
        self._menu_view = self._new_menu(self._menubar)
        self._menubar.add_cascade(label=i18n.t("menu_view"), menu=self._menu_view)
        self._menu_view.add_command(label=i18n.t("menu_refresh_dashboard"),
                                    command=self._refrescar_dashboard)
        self._menu_view.add_separator()
        self._menu_view.add_command(label=i18n.t("menu_toggle_theme"),
                                    command=self._toggle_theme)
        self._menu_view.add_command(label=i18n.t("menu_toggle_lang"),
                                    command=self._toggle_lang)

        # ── Menu Ayuda ──
        self._menu_help = self._new_menu(self._menubar)
        self._menubar.add_cascade(label=i18n.t("menu_help"), menu=self._menu_help)
        self._menu_help.add_command(label=i18n.t("menu_about"),
                                    command=self._select_help)

    def _build_navigation_menu(self):
        """Menu superior de navegacion por mapa, etapas y subniveles."""
        self._menu_navigation = self._new_menu(self._menubar)
        self._menubar.add_cascade(
            label=i18n.t("menu_navigation"),
            menu=self._menu_navigation,
        )

        self._menu_navigation.add_command(
            label=i18n.t("tab_discovery_map"),
            command=self._select_map,
        )
        self._menu_navigation.add_command(
            label=i18n.t("tab_stages"),
            command=self._select_home,
        )
        self._menu_navigation.add_command(
            label=i18n.t("tab_v30"),
            command=self._select_v30_research,
        )
        self._menu_navigation.add_separator()

        stage0 = self._new_menu(self._menu_navigation)
        stage0.add_command(
            label=i18n.t("subtab_config"),
            command=lambda: self._select_etapa("0", "subtab_config"),
        )
        self._menu_navigation.add_cascade(
            label=i18n.t("tab_etapa0"),
            menu=stage0,
        )

        stage1 = self._new_menu(self._menu_navigation)
        how_menu = self._new_menu(stage1)
        for key in (
            "dx_tab_tour",
            "dx_tab_flow",
            "dx_tab_buttons",
            "dx_tab_innov",
            "dx_tab_prompt",
            "dx_tab_visual",
        ):
            how_menu.add_command(
                label=i18n.t(key),
                command=lambda k=key: self._select_discovery_explainer_subtab(k),
            )
        stage1.add_cascade(
            label=i18n.t("subtab_discovery_explainer"),
            menu=how_menu,
        )
        stage1.add_command(
            label=i18n.t("subtab_dashboard"),
            command=lambda: self._select_etapa("1", "subtab_dashboard"),
        )
        stage1.add_command(
            label=i18n.t("subtab_console"),
            command=lambda: self._select_etapa("1", "subtab_console"),
        )
        stage1.add_command(
            label=i18n.t("subtab_kaggle"),
            command=lambda: self._select_etapa("1", "subtab_kaggle"),
        )
        self._menu_navigation.add_cascade(
            label=i18n.t("tab_etapa1"),
            menu=stage1,
        )

        stage2 = self._new_menu(self._menu_navigation)
        stage2.add_command(
            label=i18n.t("subtab_atlas"),
            command=lambda: self._select_etapa("2", "subtab_atlas"),
        )
        stage2.add_command(
            label=i18n.t("subtab_v3d"),
            command=lambda: self._select_etapa("2", "subtab_v3d"),
        )
        stage2.add_command(
            label=i18n.t("subtab_risk"),
            command=lambda: self._select_etapa("2", "subtab_risk"),
        )
        self._menu_navigation.add_cascade(
            label=i18n.t("tab_etapa2"),
            menu=stage2,
        )

        stage3 = self._new_menu(self._menu_navigation)
        experts_menu = self._new_menu(stage3)
        for key in (
            "experts_subtab_tracker",
            "experts_subtab_models",
            "experts_subtab_roadmap",
        ):
            experts_menu.add_command(
                label=i18n.t(key),
                command=lambda k=key: self._select_experts_subtab(k),
            )
        stage3.add_cascade(
            label=i18n.t("subtab_experts"),
            menu=experts_menu,
        )
        stage3.add_command(
            label=i18n.t("subtab_outreach"),
            command=lambda: self._select_etapa("3", "subtab_outreach"),
        )
        self._menu_navigation.add_cascade(
            label=i18n.t("tab_etapa3"),
            menu=stage3,
        )

        stage4 = self._new_menu(self._menu_navigation)
        stage4.add_command(
            label=i18n.t("subtab_notario"),
            command=lambda: self._select_etapa("4", "subtab_notario"),
        )
        self._menu_navigation.add_cascade(
            label=i18n.t("tab_etapa4"),
            menu=stage4,
        )

        self._menu_navigation.add_separator()
        self._menu_navigation.add_command(
            label=i18n.t("tab_help"),
            command=self._select_help,
        )

    def _apply_lang_menubar(self):
        """Reconstruye el menubar al cambiar idioma (mas robusto que entryconfig)."""
        try:
            self._build_menubar()
        except Exception:
            pass

    def _select_etapa(self, etapa_num: str, subtab_label: str | None = None):
        """Selecciona una etapa top-level por numero, resistente a nuevos tabs."""
        wrapper = getattr(self, "_etapa_wrappers", {}).get(etapa_num)
        if wrapper is None:
            return
        for tab_id in self.notebook.tabs():
            if str(wrapper) == tab_id:
                self.notebook.select(tab_id)
                break
        if subtab_label:
            wrapper.select_tab(subtab_label)

    def _select_map(self):
        panel = getattr(self, "discovery_map_panel", None)
        if panel is None:
            return
        try:
            panel.view = "map"
            panel._draw()
        except Exception:
            pass
        for tab_id in self.notebook.tabs():
            if str(panel) == tab_id:
                self.notebook.select(tab_id)
                break

    def _select_home(self):
        panel = getattr(self, "stages_panel", None)
        if panel is None:
            return
        for tab_id in self.notebook.tabs():
            if str(panel) == tab_id:
                self.notebook.select(tab_id)
                break

    def _select_v30_research(self):
        panel = getattr(self, "v30_research_panel", None)
        if panel is None:
            return
        for tab_id in self.notebook.tabs():
            if str(panel) == tab_id:
                self.notebook.select(tab_id)
                break

    def _select_help(self):
        tabs = self.notebook.tabs()
        if tabs:
            self.notebook.select(tabs[-1])

    def _select_discovery_explainer_subtab(self, subtab_label: str):
        self._select_etapa("1", "subtab_discovery_explainer")
        panel = getattr(self, "discovery_explainer", None)
        if panel is not None and hasattr(panel, "select_tab"):
            panel.select_tab(subtab_label)

    def _select_experts_subtab(self, subtab_label: str):
        self._select_etapa("3", "subtab_experts")
        panel = getattr(self, "experts_panel", None)
        if panel is not None and hasattr(panel, "select_tab"):
            panel.select_tab(subtab_label)

    def _navigate_from_infographic(self, target: str):
        """Navegacion principal desde links dibujados en el infograma."""
        routes = {
            "map": lambda: self._select_map(),
            "home": lambda: self._select_home(),
            "setup": lambda: self._select_etapa("0", "config"),
            "discovery": lambda: self._select_etapa("1", "dashboard"),
            "console": lambda: self._select_etapa("1", "console"),
            "analysis": lambda: self._select_etapa("2", "atlas"),
            "risk": lambda: self._select_etapa("2", "risk"),
            "outreach": lambda: self._select_etapa("3", "outreach"),
            "experts": lambda: self._select_etapa("3", "experts"),
            "ip": lambda: self._select_etapa("4", "notario"),
            "v30": lambda: self._select_v30_research(),
            "help": lambda: self._select_help(),
        }
        action = routes.get(target)
        if action:
            action()

    def _send_blueprint_dialog(self):
        import webbrowser, urllib.parse, glob as _glob

        # Buscar el blueprint HTML más reciente
        reportes = self.project_dir / "results" / "reportes"
        archivos = sorted(
            reportes.glob("CONN_CURE_Blueprint_*.html"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        ) if reportes.exists() else []
        blueprint_path = str(archivos[0]) if archivos else "(No encontrado — ejecuta un ciclo primero)"

        t = theme.get()
        dlg = tk.Toplevel(self.root)
        dlg.title("📧 Enviar Blueprint — CONN-CURE")
        dlg.geometry("680x620")
        dlg.configure(bg=t["BG_MAIN"])
        dlg.grab_set()

        # ── Destinatarios ────────────────────────────────────────────────────
        DESTINATARIOS = [
            ("Hyperaldosteronism Group (Dr. Grim et al.)", "main@hyperaldosteronism.groups.io"),
            ("Dr. Paolo Mulatero — Turin, Italia",         "paolo.mulatero@unito.it"),
        ]

        SUBJECT = ("AMBER computational dossier for Conn's Syndrome "
                   "research hypothesis")

        BODY = (
            "Dear colleagues,\n\n"
            "My name is Christian Zamora Flores, a researcher from Ecuador.\n\n"
            "I have developed a multi-agent AI system that analyzed peer-reviewed "
            "papers on Primary Aldosteronism and generated a preliminary in silico "
            "research hypothesis for non-surgical APA localization/review.\n\n"
            "The current dossier is AMBER, not synthesis-ready:\n"
            "  • only safety-audited strict epitope candidates are core candidates\n"
            "  • Baxdrostat is treated as an active comparator / bridge context\n"
            "  • Pembrolizumab is only an immuno-oncology analogy, not a recommendation\n\n"
            "The attached blueprint includes:\n"
            "  • safety gate status and blocked epitope rationale\n"
            "  • literature and ClinicalTrials.gov context\n"
            "  • a validation plan for independent expert review\n\n"
            "I am seeking expert feedback on:\n"
            "  1. Whether this hypothesis is biologically plausible\n"
            "  2. Known limitations I may have missed\n"
            "  3. Potential collaborators interested in wet-lab validation\n\n"
            "I share this privately before any public publication, to receive "
            "expert guidance first.\n\n"
            "Respectfully,\n"
            "Christian Zamora Flores\n"
            "Ecuador\n"
            "ale.zam.flo@gmail.com"
        )

        def _copy(text):
            dlg.clipboard_clear()
            dlg.clipboard_append(text)

        def _open_mailto(to_addr):
            url = (f"mailto:{to_addr}"
                   f"?subject={urllib.parse.quote(SUBJECT)}"
                   f"&body={urllib.parse.quote(BODY)}")
            webbrowser.open(url)

        # ── UI ───────────────────────────────────────────────────────────────
        tk.Label(dlg, text=i18n.t("bp_title"),
                 font=("Arial", 13, "bold"), bg=t["BG_MAIN"], fg=t["FG_MAIN"]
                 ).pack(pady=(14, 4))

        tk.Label(dlg,
                 text=i18n.t("bp_steps"),
                 font=("Arial", 9), bg=t["BG_MAIN"], fg=t["FG_MUTED"], justify="left"
                 ).pack(padx=18, anchor="w")

        # Blueprint path
        bp_frame = tk.Frame(dlg, bg=t["BG_MAIN"])
        bp_frame.pack(fill="x", padx=18, pady=(8, 0))
        tk.Label(bp_frame, text=i18n.t("bp_file"), font=("Arial", 8, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MUTED"]).pack(side="left")
        bp_var = tk.StringVar(value=blueprint_path)
        bp_entry = tk.Entry(bp_frame, textvariable=bp_var, font=("Consolas", 7),
                            bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                            relief="flat", state="readonly", width=60)
        bp_entry.pack(side="left", padx=(6, 4), fill="x", expand=True)
        tk.Button(bp_frame, text=i18n.t("ui_copy_path"), font=("Arial", 7),
                  command=lambda: _copy(blueprint_path),
                  bg="#37474f", fg="white", relief="flat", cursor="hand2"
                  ).pack(side="left")

        ttk.Separator(dlg, orient="horizontal").pack(fill="x", padx=18, pady=10)

        # Destinatarios
        tk.Label(dlg, text=i18n.t("bp_recipients"), font=("Arial", 9, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MAIN"]).pack(padx=18, anchor="w")

        for nombre, email in DESTINATARIOS:
            row = tk.Frame(dlg, bg=t["BG_MAIN"])
            row.pack(fill="x", padx=18, pady=3)
            tk.Label(row, text=f"  {nombre}", font=("Arial", 8),
                     bg=t["BG_MAIN"], fg=t["FG_MAIN"], width=38, anchor="w"
                     ).pack(side="left")
            tk.Label(row, text=email, font=("Consolas", 8),
                     bg=t["BG_MAIN"], fg="#64b5f6").pack(side="left", padx=4)
            tk.Button(row, text="📋 " + i18n.t("ui_copy"), font=("Arial", 7),
                      command=lambda e=email: _copy(e),
                      bg="#37474f", fg="white", relief="flat", cursor="hand2"
                      ).pack(side="left", padx=3)
            tk.Button(row, text=i18n.t("bp_open_mail"), font=("Arial", 7, "bold"),
                      command=lambda e=email: _open_mailto(e),
                      bg="#1565c0", fg="white", relief="flat", cursor="hand2",
                      padx=6
                      ).pack(side="left", padx=3)

        ttk.Separator(dlg, orient="horizontal").pack(fill="x", padx=18, pady=10)

        # Subject
        subj_frame = tk.Frame(dlg, bg=t["BG_MAIN"])
        subj_frame.pack(fill="x", padx=18, pady=(0, 6))
        tk.Label(subj_frame, text=i18n.t("bp_subject"), font=("Arial", 8, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MUTED"]).pack(side="left")
        tk.Entry(subj_frame, font=("Arial", 8), bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                 relief="flat", width=55,
                 ).pack(side="left", padx=6, fill="x", expand=True)
        subj_entry = subj_frame.winfo_children()[-1]
        subj_entry.insert(0, SUBJECT)
        subj_entry.configure(state="readonly")
        tk.Button(subj_frame, text=i18n.t("ui_copy"), font=("Arial", 7),
                  command=lambda: _copy(SUBJECT),
                  bg="#37474f", fg="white", relief="flat", cursor="hand2"
                  ).pack(side="left")

        # Body
        tk.Label(dlg, text=i18n.t("bp_body"), font=("Arial", 8, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MUTED"]).pack(padx=18, anchor="w")
        body_frame = tk.Frame(dlg, bg=t["BG_MAIN"])
        body_frame.pack(fill="both", expand=True, padx=18, pady=(4, 0))
        body_text = tk.Text(body_frame, font=("Arial", 8), height=10,
                            bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                            relief="flat", wrap="word", padx=8, pady=6)
        body_text.insert("1.0", BODY)
        body_text.configure(state="disabled")
        body_text.pack(side="left", fill="both", expand=True)
        vsb = ttk.Scrollbar(body_frame, orient="vertical", command=body_text.yview)
        body_text.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")

        # Botones inferiores
        btn_row = tk.Frame(dlg, bg=t["BG_MAIN"])
        btn_row.pack(fill="x", padx=18, pady=12)
        tk.Button(btn_row, text=i18n.t("bp_copy_body"), font=("Arial", 9),
                  command=lambda: _copy(BODY),
                  bg="#37474f", fg="white", relief="flat", cursor="hand2", padx=10, pady=4
                  ).pack(side="left", padx=(0, 8))
        tk.Button(btn_row, text=i18n.t("ui_close"), font=("Arial", 9),
                  command=dlg.destroy,
                  bg=t["BG_CTRL"], fg=t["FG_MUTED"], relief="flat", cursor="hand2", padx=10, pady=4
                  ).pack(side="right")

    def _btn(self, parent, text, cmd, colors: dict) -> tk.Button:
        return tk.Button(parent, text=text, command=cmd, **BTN_COMMON, **colors)

    def _goto_tab(self, index: int) -> None:
        try:
            self.notebook.select(index)
        except Exception:
            pass

    def _build_icon_toolbar(self) -> None:
        """Barra de navegacion con ICONOS PNG a color (Pillow). Reemplaza
        visualmente el menu nativo 'ASCII' (que en Windows no admite color).
        Fallback a emoji si Pillow o los PNG no estan."""
        bar = tk.Frame(self.root, bg="#0b1220")
        try:
            bar.pack(fill="x", side="top", before=self.status_strip)
        except Exception:
            bar.pack(fill="x", side="top")
        icons_dir = Path(__file__).resolve().parent / "assets" / "icons"
        self._toolbar_icons: list = []   # mantener refs para que no se borren
        try:
            from PIL import Image, ImageTk  # type: ignore
        except Exception:
            Image = ImageTk = None  # type: ignore
        items = [
            ("map", "\U0001F5FA️", "Mapa", self._select_map),
            ("discovery", "\U0001F9EA", "Descubrimiento", lambda: self._goto_tab(3)),
            ("analysis", "\U0001F4CA", "Analisis", lambda: self._goto_tab(4)),
            ("outreach", "\U0001F4E7", "Outreach", lambda: self._goto_tab(5)),
            ("ip", "\U0001F50F", "IP / Notario", lambda: self._goto_tab(6)),
            ("help", "❓", "Ayuda", lambda: self._goto_tab(7)),
        ]
        for key, emoji, label, cmd in items:
            photo = None
            if ImageTk is not None:
                p = icons_dir / f"{key}.png"
                if p.exists():
                    try:
                        photo = ImageTk.PhotoImage(Image.open(p))
                        self._toolbar_icons.append(photo)
                    except Exception:
                        photo = None
            common = dict(command=cmd, bg="#111827", fg="#e0f2fe",
                          activebackground="#1f2937", activeforeground="#e0f2fe",
                          relief="flat", bd=0, cursor="hand2", padx=8, pady=3)
            if photo is not None:
                tk.Button(bar, image=photo, text=f"  {label}", compound="left",
                          font=("Segoe UI", 9, "bold"), **common).pack(
                              side="left", padx=2, pady=3)
            else:
                tk.Button(bar, text=f"{emoji}  {label}",
                          font=("Segoe UI Emoji", 9, "bold"), **common).pack(
                              side="left", padx=2, pady=3)

    # ── Info tab ─────────────────────────────────────────────────────────────

    def _build_info_tab(self) -> ttk.Frame:
        t = theme.get()
        frame = ttk.Frame(self.notebook)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        text_widget = tk.Text(
            frame, font=("Consolas", 9),
            bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
            relief="flat", wrap="word", state="normal", padx=15, pady=10)
        text_widget.insert("1.0", i18n.t("help_content"))
        text_widget.configure(state="disabled")
        text_widget.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        vsb = ttk.Scrollbar(frame, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=vsb.set)
        vsb.grid(row=0, column=1, sticky="ns", pady=5)
        frame.columnconfigure(0, weight=1)

        self._info_text_widget = text_widget
        return frame

    # Safety gate

    def _latest_readiness_gate(self) -> dict:
        path = self.project_dir / "results" / "blueprint_score_history.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {
                "status": "AMBER",
                "penalty": None,
                "notes": ["Sin score/readiness_gate consolidado"],
            }

        if isinstance(data, list):
            score = next((item for item in reversed(data) if isinstance(item, dict)), {})
        elif isinstance(data, dict):
            score = data
        else:
            score = {}

        gate = score.get("readiness_gate") if isinstance(score, dict) else None
        if isinstance(gate, dict):
            return gate
        return {
            "status": "AMBER",
            "penalty": score.get("gate_penalty") if isinstance(score, dict) else None,
            "notes": ["Score sin readiness_gate estructurado"],
        }

    def _gate_bloquea_avance(self) -> tuple[bool, str]:
        gate = self._latest_readiness_gate()
        status = str(gate.get("status") or "").upper()
        try:
            penalty = float(gate.get("penalty") or 0)
        except (TypeError, ValueError):
            penalty = 0

        if status == "GREEN" and penalty <= 0:
            return False, ""

        notes = gate.get("notes", [])
        if isinstance(notes, str):
            notes = [notes]
        detalle = "\n".join(f"- {note}" for note in notes if note)
        if not detalle:
            detalle = "- Gate no GREEN"
        return True, f"Gate actual: {status or 'UNKNOWN'}\n{detalle}"

    def _redirigir_a_siguiente_seguro_si_bloqueado(self) -> bool:
        bloqueado, detalle = self._gate_bloquea_avance()
        if not bloqueado:
            return False
        messagebox.showwarning(
            i18n.t("mw_msg_safety_gate"),
            "No se puede avanzar por continuo/1 ciclo mientras falten gates.\n\n"
            f"{detalle}\n\n"
            "Se ejecutara SIGUIENTE SEGURO para cerrar AMBER primero."
        )
        self._siguiente_seguro()
        return True

    # ── Control del proceso ───────────────────────────────────────────────────

    def _iniciar_continuo(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        if self._redirigir_a_siguiente_seguro_si_bloqueado():
            return
        self.runner.start(modo="continuo")
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _iniciar_un_ciclo(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        if self._redirigir_a_siguiente_seguro_si_bloqueado():
            return
        self.runner.start(modo="un_ciclo")
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _siguiente_seguro(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        self.runner.run_next_gate()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _auditoria_green_plus(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        ok = messagebox.askyesno(
            i18n.t("mw_msg_green_audit"),
            "Esto corre una auditoria computacional mas dura sobre los "
            "candidatos aprobados:\n\n"
            "- BLAST corto\n"
            "- IEDB / NetMHCpan\n"
            "- Proteasoma / TAP / MHC-I\n"
            "- Cobertura HLA proxy\n"
            "- Panel cortisol y transcriptomica local\n\n"
            "No ejecuta continuo, Kaggle, bioRxiv, patente ni wet-lab.\n"
            "Puede tardar varios minutos si BLAST/IEDB estan lentos.\n\n"
            "Continuar?"
        )
        if not ok:
            return
        self.runner.run_green_plus_audit()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _analisis_historico(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        self.runner.run_historical_analysis()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _epitope_expander(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        self.runner.run_epitope_expander()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _integrar_score(self):
        """Integra evidencia NetMHCpan + Categorizer + AF3 al score history."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_score_integrator()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _validar_netmhcpan(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_netmhcpan_validator()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _generar_anexo_v28_5_1_A(self):
        """Abre el dialogo dinamico de generacion de documentos."""
        self._dialog_generar_documento()

    def _escanear_generadores(self) -> list[dict]:
        """Escanea tools/_generate_*.py y extrae descripcion del docstring."""
        import re
        tools_dir = self.project_dir / "tools"
        out = []
        if not tools_dir.exists():
            return out
        for f in sorted(tools_dir.glob("_generate_*.py"),
                        key=lambda p: p.stat().st_mtime, reverse=True):
            modulo = f.stem
            # Leer docstring (primera linea descriptiva)
            try:
                texto = f.read_text(encoding="utf-8")
                m = re.search(r'"""(.*?)"""', texto, re.DOTALL)
                primera_linea = modulo
                if m:
                    lineas_doc = [l.strip() for l in m.group(1).strip().split("\n") if l.strip()]
                    if lineas_doc:
                        primera_linea = lineas_doc[0]
                        # Formato tipico: "_generate_xxx.py — Descripcion" -> quedarse con "Descripcion"
                        for sep in (" — ", " - ", " – "):
                            if sep in primera_linea and primera_linea.startswith("_generate"):
                                primera_linea = primera_linea.split(sep, 1)[1].strip()
                                break
                        # Quitar punto final si lo hay
                        primera_linea = primera_linea.rstrip(".")
            except Exception:
                primera_linea = modulo
            # Icono por tipo (anexo / record / brief / etc)
            mlow = modulo.lower()
            if "anexo" in mlow or "_a_" in mlow:
                icono = "📋"
            elif "record" in mlow or "invention" in mlow:
                icono = "📑"
            elif "brief" in mlow or "lawyer" in mlow:
                icono = "📜"
            else:
                icono = "📄"
            out.append({
                "modulo": modulo,
                "icono": icono,
                "descripcion": primera_linea,
                "ruta": f,
                "mtime": f.stat().st_mtime,
            })
        return out

    def _dialog_generar_documento(self):
        """Dialogo dinamico que lista todos los generadores y deja elegir uno."""
        import os
        t = theme.get()
        generadores = self._escanear_generadores()

        dlg = tk.Toplevel(self.root)
        dlg.title(i18n.t("dlg_doc_title"))
        dlg.geometry("680x500")
        dlg.configure(bg=t["BG_MAIN"])
        dlg.grab_set()

        tk.Label(dlg, text=i18n.t("dlg_doc_title"),
                 font=("Arial", 13, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MAIN"]
                 ).pack(pady=(14, 4))
        tk.Label(dlg, text=i18n.t("dlg_doc_intro"),
                 font=("Arial", 9),
                 bg=t["BG_MAIN"], fg=t["FG_MUTED"]
                 ).pack(pady=(0, 8))

        if not generadores:
            tk.Label(dlg, text=i18n.t("dlg_doc_empty"),
                     font=("Arial", 10), bg=t["BG_MAIN"],
                     fg=t["FG_MUTED"]).pack(pady=20)
            tk.Button(dlg, text=i18n.t("dlg_doc_btn_cancel"),
                      command=dlg.destroy,
                      bg=t["BG_CTRL"], fg=t["FG_MUTED"], relief="flat",
                      cursor="hand2", padx=10, pady=4).pack(pady=10)
            return

        # Frame con scroll
        list_frame = tk.Frame(dlg, bg=t["BG_MAIN"])
        list_frame.pack(fill="both", expand=True, padx=18, pady=4)

        canvas = tk.Canvas(list_frame, bg=t["CONSOLE_BG"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=t["CONSOLE_BG"])
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Radio buttons por generador
        seleccion = tk.StringVar(value=generadores[0]["modulo"])
        for g in generadores:
            row = tk.Frame(inner, bg=t["CONSOLE_BG"])
            row.pack(fill="x", padx=8, pady=3, anchor="w")
            from datetime import datetime as _dt
            mtime_str = _dt.fromtimestamp(g["mtime"]).strftime("%Y-%m-%d %H:%M")
            rb = tk.Radiobutton(
                row,
                text=f"{g['icono']}  {g['descripcion']}",
                variable=seleccion, value=g["modulo"],
                font=("Arial", 9, "bold"),
                bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                selectcolor=t["CONSOLE_BG"], activebackground=t["CONSOLE_BG"],
                anchor="w", justify="left", wraplength=600,
            )
            rb.pack(side="left", anchor="w")
            tk.Label(row, text=f"  ({g['modulo']}.py · {mtime_str})",
                     font=("Consolas", 7), bg=t["CONSOLE_BG"], fg="#7a8a9a"
                     ).pack(side="left", padx=8)

        # Botones inferiores
        btn_row = tk.Frame(dlg, bg=t["BG_MAIN"])
        btn_row.pack(fill="x", padx=18, pady=12)

        def _abrir_carpeta():
            ip_dir = self.project_dir / "results" / "ip_protection"
            ip_dir.mkdir(parents=True, exist_ok=True)
            try:
                os.startfile(str(ip_dir))
            except Exception as e:
                messagebox.showerror(i18n.t("ui_error"), f"No se pudo abrir: {e}")

        def _ejecutar():
            mod = seleccion.get()
            if not mod:
                return
            dlg.destroy()
            self.runner.run_documento_generator(mod)
            for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                      self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                      self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                      self.btn_resolve_amber):
                b.config(state="disabled")
            self.btn_stop.config(state="normal")
            self._lbl_hotreload.config(text="")
            self._select_etapa("1", "console")

        tk.Button(btn_row, text=i18n.t("dlg_doc_btn_open"),
                  command=_abrir_carpeta,
                  bg="#37474f", fg="white", relief="flat", cursor="hand2",
                  padx=10, pady=4, font=("Arial", 9)
                  ).pack(side="left", padx=(0, 8))
        tk.Button(btn_row, text=i18n.t("dlg_doc_btn_cancel"),
                  command=dlg.destroy,
                  bg=t["BG_CTRL"], fg=t["FG_MUTED"], relief="flat", cursor="hand2",
                  padx=10, pady=4, font=("Arial", 9)
                  ).pack(side="right", padx=(8, 0))
        tk.Button(btn_row, text=i18n.t("dlg_doc_btn_run"),
                  command=_ejecutar,
                  bg="#1565c0", fg="white", relief="flat", cursor="hand2",
                  padx=14, pady=4, font=("Arial", 9, "bold"),
                  activebackground="#1976d2", activeforeground="white"
                  ).pack(side="right")

    def _validar_prime(self):
        """PRIME 2.1 (Gfeller) — inmunogenicidad neoantigeno-specific."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_prime()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _maestro_dashboard(self):
        """Asistente Maestro: dashboard de estado (no ejecuta nada)."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_asistente_maestro_dashboard()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _maestro_critical(self):
        """Asistente Maestro: ejecuta CRITICAS faltantes."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        ok = messagebox.askyesno(
            i18n.t("mw_msg_master_crit"),
            "Esto ejecutara TODAS las herramientas CRITICAS faltantes "
            "del pipeline en cadena automaticamente.\n\n"
            "El asistente detecta cuales ya estan hechas y solo corre las "
            "que faltan.\n\n"
            "Tiempo: depende de cuantas falten. Puede tardar 30 min - 2 h.\n"
            "Costo: $0.\n\n"
            "Continuar?"
        )
        if not ok:
            return
        self.runner.run_asistente_maestro_critical()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _maestro_pending(self):
        """Asistente Maestro: ejecuta TODAS las pendientes en cadena."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        ok = messagebox.askyesno(
            i18n.t("mw_msg_master_all"),
            "Esto ejecutara TODAS las herramientas pendientes "
            "(FALTANTES + VIEJAS) en cadena automatica.\n\n"
            "Tiempo: 1-3 horas estimadas.\n"
            "Costo: $0.\n\n"
            "Si una herramienta CRITICA falla, el pipeline se detiene.\n"
            "El estado queda guardado y podes retomar despues.\n\n"
            "Continuar?"
        )
        if not ok:
            return
        self.runner.run_asistente_maestro_pending()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _blast_human(self):
        """BLAST contra proteoma humano - filtro de seguridad #1."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        ok = messagebox.askyesno(
            i18n.t("mw_msg_blast"),
            "Esto enviara tus 3 candidatos Tier 1 a NCBI BLAST para verificar "
            "que NO hacen match con OTRA proteina humana (autoinmunidad).\n\n"
            "Tiempo: ~5-15 min por candidato (depende de carga NCBI).\n"
            "Costo: $0.\n\n"
            "Es el filtro de seguridad #1 antes de wet-lab.\n\n"
            "Continuar?"
        )
        if not ok:
            return
        self.runner.run_blast_human()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _iedb_popcov(self):
        """IEDB Population Coverage Tool oficial."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_iedb_popcov()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _seguridad_biologica(self):
        """Asistente VaxiJen + AllerCatPro + ToxinPred + AlphaFold."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_seguridad_biologica()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _iedb_lookup(self):
        """IEDB lookup — busca evidencia experimental existente."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_iedb_lookup()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _asistente_nettcr(self):
        """NetTCR-2.2 — genera CSV + abre servidor web."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_nettcr_assistant()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _asistente_kaggle(self):
        """Asistente que abre carpeta + navegador para subida manual MD a Kaggle."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_asistente_kaggle()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _kaggle_status(self):
        """Consulta estado de runs MD en Kaggle. Si token no permite, abre web."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_kaggle_status()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _validar_neth2pan(self):
        """NetH2pan — predice cross-binding con MHC raton (viabilidad experimento raton)."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_neth2pan()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _md_kaggle_upload(self):
        """Sube los notebooks MD a Kaggle GPU (arranca runs)."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        ok = messagebox.askyesno(
            i18n.t("mw_msg_kaggle_upload"),
            "Esto subira 3 notebooks (uno por candidato Tier 1) a tu cuenta Kaggle\n"
            "como kernels PRIVADOS con GPU T4 habilitada.\n\n"
            "Los runs arrancan automaticamente. Tiempo: ~2-4 h por notebook.\n"
            "Costo: $0 (cuota gratuita 30 h/semana).\n\n"
            "Usa credenciales KAGGLE_USERNAME + KAGGLE_API_TOKEN del .env.\n\n"
            "Continuar?"
        )
        if not ok:
            return
        self.runner.run_md_kaggle_upload()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _md_kaggle_gen(self):
        """Genera notebooks Kaggle GPU para MD 100ns pMHC."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_md_kaggle_gen()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _md_estabilidad_pmhc(self):
        """MD analitica Capa 3 — estabilidad termodinamica pMHC."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_md_estabilidad()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _validar_inmunogenicidad(self):
        """Calis 2013 (local) — score de inmunogenicidad CTL."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_immunogenicity()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _validacion_avanzada_abc(self):
        """Lanza A + B + C: NetMHCstabpan + Processing + Cobertura HLA LATAM."""
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        ok = messagebox.askyesno(
            i18n.t("mw_msg_adv_abc"),
            "Esto correra TRES validaciones in silico adicionales sobre los candidatos "
            "Tier 1 (excluye CYP11B2/CYP11B1/StAR/CYP11A1 wildtype automaticamente):\n\n"
            "  A. NetMHCstabpan — estabilidad pMHC en el tiempo (IEDB API)\n"
            "  B. Processing    — proteasoma + TAP + MHC-I integrados (IEDB API)\n"
            "  C. Cobertura HLA — poblacion Ecuador/LATAM (calculo local)\n\n"
            "Costo: $0. Tiempo: ~2-5 min por candidato (depende del IEDB).\n\n"
            "El output se ve en la Consola y se abre HTML al terminar.\n\n"
            "Continuar?"
        )
        if not ok:
            return
        self.runner.run_extra_validations()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _categorizar(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already")); return
        self.runner.run_categorizer()
        for b in (self.btn_start, self.btn_one, self.btn_next_gate, self.btn_green_plus,
                  self.btn_historico, self.btn_expander, self.btn_mhc, self.btn_cyp11b1,
                  self.btn_steroido, self.btn_netmhcpan, self.btn_categorize,
                  self.btn_resolve_amber):
            b.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _check_steroidogenesis(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        self.runner.run_steroidogenesis_safety()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _check_cyp11b1(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        self.runner.run_cyp11b1_check()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _validar_mhc(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        self.runner.run_mhcflurry_validator()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _resolver_amber(self):
        if self.runner.is_running():
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("dlg_already"))
            return
        ok = messagebox.askyesno(
            i18n.t("mw_msg_resolve_amber"),
            "Esto revalidara SIRGLLFY con BLAST NCBI/EBI y excluira "
            "ALMTPVTTL/CYP11B2 del core final.\n\n"
            "No ejecuta continuo, Kaggle, sintesis ni wet-lab.\n\n"
            "Si BLAST vuelve a timeout, el gate queda AMBER: no enviar como "
            "paquete final, no sintetizar y no usar para patente como claims cerrados.\n\n"
            "Puede tardar varios minutos si BLAST esta lento. Continuar?"
        )
        if not ok:
            return
        self.runner.run_resolve_amber()
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _detener(self):
        if not self.runner.is_running():
            return
        if messagebox.askyesno(i18n.t("dlg_stop"), i18n.t("dlg_stop_q")):
            self.runner.stop()

    def _nuevo_ciclo(self):
        if self.runner.is_running():
            if not messagebox.askyesno(i18n.t("dlg_new_cycle"), i18n.t("dlg_new_q")):
                return
            self.runner.stop()
        if self._redirigir_a_siguiente_seguro_si_bloqueado():
            return
        self.runner.start(modo="un_ciclo", nuevo=True)
        self.btn_start.config(state="disabled")
        self.btn_one.config(state="disabled")
        self.btn_next_gate.config(state="disabled")
        self.btn_green_plus.config(state="disabled")
        self.btn_historico.config(state="disabled")
        self.btn_expander.config(state="disabled")
        self.btn_mhc.config(state="disabled")
        self.btn_cyp11b1.config(state="disabled")
        self.btn_steroido.config(state="disabled")
        self.btn_resolve_amber.config(state="disabled")
        self.btn_stop.config(state="normal")
        self._lbl_hotreload.config(text="")
        self._select_etapa("1", "console")

    def _minimizar_tray(self):
        self.tray.hide_to_tray()

    def _refrescar_dashboard(self):
        """Menu: re-lee blueprint_score_history.json desde disco y actualiza."""
        try:
            if hasattr(self, "dashboard"):
                self.dashboard.actualizar()
            self.notebook.select(0)  # ir al tab Dashboard
        except Exception as e:
            print(f"[Main] Refresh dashboard fallo: {e}")

    def _toggle_theme(self):
        theme.toggle()

    def _toggle_lang(self):
        i18n.toggle()

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _on_status_change(self, status: str):
        color = STATUS_COLORS.get(status, "#888")
        self.root.after(0, lambda: self._actualizar_status_ui(status, color))
        self.tray.actualizar_estado(status)

    def _actualizar_status_ui(self, status: str, color: str):
        self._status_dot.config(fg=color)
        st_key = "st_running" if status in ("corriendo", "running") else "st_stopped"
        self._status_label.config(text=i18n.t(st_key), fg=color)
        if status in ("detenido", "stopped"):
            self.btn_start.config(state="normal")
            self.btn_one.config(state="normal")
            self.btn_next_gate.config(state="normal")
            self.btn_green_plus.config(state="normal")
            self.btn_historico.config(state="normal")
            self.btn_expander.config(state="normal")
            self.btn_mhc.config(state="normal")
            self.btn_cyp11b1.config(state="normal")
            self.btn_steroido.config(state="normal")
            self.btn_netmhcpan.config(state="normal")
            self.btn_categorize.config(state="normal")
            self.btn_resolve_amber.config(state="normal")
            self.btn_stop.config(state="disabled")
            self._lbl_hotreload.config(text=i18n.t("info_hotreload"))
        elif status in ("corriendo", "running"):
            self.btn_start.config(state="disabled")
            self.btn_one.config(state="disabled")
            self.btn_next_gate.config(state="disabled")
            self.btn_green_plus.config(state="disabled")
            self.btn_historico.config(state="disabled")
            self.btn_expander.config(state="disabled")
            self.btn_mhc.config(state="disabled")
            self.btn_cyp11b1.config(state="disabled")
            self.btn_steroido.config(state="disabled")
            self.btn_netmhcpan.config(state="disabled")
            self.btn_categorize.config(state="disabled")
            self.btn_resolve_amber.config(state="disabled")
            self.btn_stop.config(state="normal")
            self._lbl_hotreload.config(text="")

    def _on_close_button(self):
        if self.runner.is_running():
            resp = messagebox.askyesnocancel(i18n.t("dlg_quit"), i18n.t("dlg_quit_msg"))
            if resp is True:
                self.runner.stop()
                self._on_quit()
            elif resp is False:
                self._minimizar_tray()
        else:
            self._on_quit()

    def _on_quit(self):
        self.runner.stop()
        self.tray.destroy()
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass

    # ── Tema / Idioma ─────────────────────────────────────────────────────────

    def _apply_theme(self):
        t = theme.get()
        self.root.configure(bg=t["BG_MAIN"])
        theme.apply_ttk(self._style)

        # Header
        self._header.configure(bg=t["BG_HDR"])
        for w in self._header.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["BG_HDR"])
        self._lbl_subtitle.configure(fg=t["FG_HDR2"])

        tc = t["BTN_TOGGLE"]
        self._btn_theme.configure(**tc)
        self._btn_lang.configure(**tc)
        self._btn_email.configure(
            bg="#1565c0", fg="white",
            activebackground="#1976d2", activeforeground="white"
        )

        # Texto tema toggle
        self._btn_theme.configure(
            text=i18n.t("btn_theme_light") if theme.is_dark() else i18n.t("btn_theme_dark"))

        # Control bar (fila 1: ciclos)
        self._ctrl.configure(bg=t["BG_CTRL"])
        for w in self._ctrl.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["BG_CTRL"], fg=t["FG_MUTED"])

        # (Segunda fila de toolbar eliminada — todo movido al menubar)
        self._status_dot.configure(bg=t["BG_CTRL"])
        self._status_label.configure(bg=t["BG_CTRL"])
        self._lbl_status.configure(bg=t["BG_CTRL"], fg=t["FG_MUTED"])
        self._lbl_mode.configure(bg=t["BG_CTRL"], fg=t["FG_MUTED"])

        self.btn_start.configure(**t["BTN_START"])
        self.btn_one.configure(**t["BTN_ONE"])
        self.btn_next_gate.configure(**t["BTN_NEW"])
        self.btn_green_plus.configure(**t["BTN_NEW"])
        self.btn_historico.configure(**t["BTN_NEW"])
        self.btn_expander.configure(**t["BTN_NEW"])
        self.btn_mhc.configure(**t["BTN_NEW"])
        self.btn_cyp11b1.configure(**t["BTN_NEW"])
        self.btn_steroido.configure(**t["BTN_NEW"])
        self.btn_netmhcpan.configure(**t["BTN_NEW"])
        self.btn_categorize.configure(**t["BTN_NEW"])
        self.btn_resolve_amber.configure(**t["BTN_NEW"])
        self.btn_stop.configure(**t["BTN_STOP"])
        self.btn_new.configure(**t["BTN_NEW"])

        # Status bar
        self._statusbar.configure(bg=t["BG_SB"])
        for w in self._statusbar.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["BG_SB"], fg=t["FG_MUTED"])
            elif isinstance(w, tk.Button):
                w.configure(bg=t["BG_SB"], fg=t["FG_MUTED"])
        self._lbl_hotreload.configure(
            bg=t["BG_SB"],
            fg=t["FG_HDR2"] if theme.is_dark() else "#1565c0")

        # Sub-panels
        if hasattr(self, "dashboard"):
            self.dashboard._apply_theme()
        if hasattr(self, "console"):
            self.console._apply_theme()
        if hasattr(self, "outreach_panel"):
            self.outreach_panel._apply_theme()
        if hasattr(self, "kaggle_panel"):
            self.kaggle_panel._apply_theme()

    def _apply_lang(self):
        self._lbl_subtitle.configure(text=i18n.t("app_subtitle"))
        self._btn_lang.configure(text=i18n.t("btn_lang"))
        try:
            self._lbl_control_center.configure(text=i18n.t("mw_control_center"))
            self._btn_global_map.configure(text=i18n.t("mw_back_map"))
        except Exception:
            pass
        self._btn_theme.configure(
            text=i18n.t("btn_theme_light") if theme.is_dark() else i18n.t("btn_theme_dark"))
        self.btn_start.configure(text=i18n.t("btn_start"))
        self.btn_one.configure(text=i18n.t("btn_one"))
        self.btn_next_gate.configure(text=i18n.t("btn_next_gate"))
        self.btn_green_plus.configure(text=i18n.t("btn_green_plus"))
        self.btn_historico.configure(text=i18n.t("btn_historico"))
        self.btn_expander.configure(text=i18n.t("btn_expander"))
        self.btn_mhc.configure(text=i18n.t("btn_mhc"))
        self.btn_cyp11b1.configure(text=i18n.t("btn_cyp11b1"))
        self.btn_steroido.configure(text=i18n.t("btn_steroido"))
        self.btn_netmhcpan.configure(text=i18n.t("btn_netmhcpan"))
        self.btn_categorize.configure(text=i18n.t("btn_categorize"))
        self.btn_resolve_amber.configure(text=i18n.t("btn_resolve_amber"))
        # Actualizar menubar al cambiar idioma
        self._apply_lang_menubar()
        self.btn_stop.configure(text=i18n.t("btn_stop"))
        self.btn_new.configure(text=i18n.t("btn_new"))
        self._lbl_status.configure(text=i18n.t("lbl_status"))
        self._lbl_mode.configure(text=i18n.t("lbl_mode"))
        self._rb_cont.configure(text=i18n.t("mode_cont"))
        self._rb_one.configure(text=i18n.t("mode_one"))
        tray_txt = i18n.t("sb_tray") if tray_disponible() else i18n.t("sb_min")
        self._btn_tray.configure(text=tray_txt)
        # Hot-reload hint (solo cuando detenido)
        if not self.runner.is_running():
            self._lbl_hotreload.configure(text=i18n.t("info_hotreload"))
        # Tabs top-level. Usar referencias de widget, no indices fijos: parches como
        # Centro de Procesos insertan tabs y no deben desalinear el idioma.
        def _retab(obj, key: str, prefix: str = "") -> None:
            if obj is None:
                return
            try:
                self.notebook.tab(obj, text=prefix + i18n.t(key))
            except Exception:
                pass

        _retab(getattr(self, "discovery_map_panel", None), "tab_discovery_map")
        _retab(getattr(self, "stages_panel", None), "tab_stages")
        _retab(getattr(self, "candidate_factory_panel", None), "tab_candidates")
        _retab(getattr(self, "research_roles_panel", None), "tab_roles")
        _retab(getattr(self, "v30_research_panel", None), "tab_v30")
        for num, wrapper in getattr(self, "_etapa_wrappers", {}).items():
            _retab(wrapper, f"tab_etapa{num}")
        _retab(getattr(self, "process_center_panel", None), "nav_processes", "🧭 ")
        _retab(getattr(self, "_info_frame", None), "tab_help")
        # Barra de estado inferior — etiquetas traducibles
        for key, (lbl, i18n_key) in self._sb_labels.items():
            lbl.configure(text=f"{i18n.t(i18n_key)}: ")
        # Tab Ayuda — actualizar texto completo
        if hasattr(self, "_info_text_widget"):
            self._info_text_widget.configure(state="normal")
            self._info_text_widget.delete("1.0", "end")
            self._info_text_widget.insert("1.0", i18n.t("help_content"))
            self._info_text_widget.configure(state="disabled")
        # Sub-panels (legacy con _apply_lang)
        if hasattr(self, "dashboard"):
            self.dashboard._apply_lang()
        if hasattr(self, "console"):
            self.console._apply_lang()
        if hasattr(self, "outreach_panel"):
            self.outreach_panel._apply_lang()
        # Paneles nuevos (apply_lang sin guion bajo)
        for attr in ("status_strip", "breadcrumb", "stages_panel",
                     "discovery_map_panel", "experts_panel",
                     "risk_panel", "timestamps_panel",
                     "atlas_panel", "candidate_factory_panel",
                     "research_roles_panel", "v30_research_panel",
                     "config_panel", "process_center_panel", "kaggle_panel"):
            obj = getattr(self, attr, None)
            if obj is not None and hasattr(obj, "apply_lang"):
                try:
                    obj.apply_lang()
                except Exception:
                    pass
        # Tabs directas al notebook — re-traducir su texto
        for attr, key in (("candidate_factory_panel", "tab_candidates"),
                          ("research_roles_panel", "tab_roles"),
                          ("v30_research_panel", "tab_v30")):
            obj = getattr(self, attr, None)
            if obj is not None:
                try:
                    self.notebook.tab(obj, text=i18n.t(key))
                except Exception:
                    pass
        # Wrappers de etapa (re-traducen header + info-panel + sub-tab labels)
        for wr in getattr(self, "_etapa_wrappers", {}).values():
            try:
                wr.apply_lang()
            except Exception:
                pass

    # ── Loop de actualización ─────────────────────────────────────────────────

    def _start_refresh_loop(self):
        self._poll_output()
        self._refresh_dashboard()

    def _poll_output(self):
        for line in self.runner.poll_output():
            self.console.agregar_linea(line)
        self.root.after(100, self._poll_output)

    def _refresh_dashboard(self):
        try:
            uptime = self.runner.get_uptime()
            self.dashboard.actualizar(uptime=uptime)

            estado  = self.cfg_mgr.leer_estado_global()
            history = self.cfg_mgr.leer_score_history()
            gasto   = self.cfg_mgr.leer_gasto()

            ciclo = self.cfg_mgr.ultimo_ciclo_completado() or estado.get("ciclo_actual", "—")
            score = history[-1]["score_total"] if history else 0
            cost  = gasto.get("costo_usd", 0)

            # El prefijo (Ciclo/Score/Gasto/Uptime) lo pone la etiqueta i18n
            # (self._sb_labels). El valor lleva SOLO el dato (evita "Cycle: Ciclo: 27").
            self._sb_vars["ciclo"].set(f"{ciclo}")
            self._sb_vars["score"].set(f"{score:.1f}%")
            self._sb_vars["gasto"].set(f"${cost:.3f}")
            self._sb_vars["uptime"].set(f"{uptime}")

            if hasattr(self, "outreach_panel"):
                self.outreach_panel.actualizar()
        except Exception:
            pass
        self.root.after(REFRESH_MS, self._refresh_dashboard)
