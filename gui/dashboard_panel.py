"""
dashboard_panel.py — Panel principal de seguimiento.

Secciones:
  1. Score global con barra de progreso grande
  2. Desglose por dimensión (barras mini)
  3. Carrera de estrategias A/B/C (barras de carrera)
  4. Últimos hallazgos del ciclo
  5. Métricas: ciclo, gasto, uptime
"""
import tkinter as tk
from tkinter import ttk
import json
from pathlib import Path
from datetime import datetime

import gui.theme as theme
import gui.i18n  as i18n


# ── Tooltip helper ────────────────────────────────────────────────────────────

class Tooltip:
    """Muestra un globo de ayuda al hacer hover sobre un widget."""

    _BG  = "#fffde7"
    _FG  = "#333333"
    _FONT = ("Arial", 8)
    _DELAY_MS = 500

    def __init__(self, widget: tk.Widget, text: str):
        self._widget = widget
        self._text   = text
        self._tip    = None
        self._job    = None
        widget.bind("<Enter>",    self._on_enter, add="+")
        widget.bind("<Leave>",    self._on_leave, add="+")
        widget.bind("<ButtonPress>", self._on_leave, add="+")

    def _on_enter(self, _event=None):
        self._job = self._widget.after(self._DELAY_MS, self._show)

    def _on_leave(self, _event=None):
        if self._job:
            self._widget.after_cancel(self._job)
            self._job = None
        self._hide()

    def _show(self):
        if self._tip:
            return
        x = self._widget.winfo_rootx() + 10
        y = self._widget.winfo_rooty() + self._widget.winfo_height() + 4
        self._tip = tw = tk.Toplevel(self._widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.attributes("-topmost", True)
        t = theme.get()
        lbl = tk.Label(
            tw, text=self._text, justify="left",
            bg=t["TOOLTIP_BG"], fg=t["TOOLTIP_FG"], font=self._FONT,
            relief="solid", borderwidth=1,
            wraplength=320, padx=6, pady=4,
        )
        lbl.pack()

    def _hide(self):
        if self._tip:
            self._tip.destroy()
            self._tip = None


def _tip(widget: tk.Widget, text: str) -> Tooltip:
    """Atajo para añadir un tooltip a cualquier widget."""
    return Tooltip(widget, text)


# Colores fijos (independientes del tema — científicos)
COLOR_A   = "#42a5f5"
COLOR_B   = "#66bb6a"
COLOR_C   = "#ffa726"
COLOR_WIN = "#2e7d32"


class DashboardPanel(tk.Frame):
    def __init__(self, parent, cfg_manager):
        t = theme.get()
        super().__init__(parent, bg=t["BG_MAIN"])
        self.cfg = cfg_manager
        self._all_theme_widgets: list = []   # (widget, attr, key)
        self._recomputing_score = False
        self._build_ui()
        self.actualizar()
        # NOTA: auto-recompute al arrancar DESACTIVADO porque sobreescribia
        # entradas manual_integration_concordance del Score Integrator.
        # Para recalcular, el usuario corre un ciclo. Para solo refrescar
        # visual, hay boton 🔄 + menu Ver -> Refrescar dashboard.
        theme.on_change(self._apply_theme)
        i18n.on_change(self._apply_lang)

    # ── Recompute manual del score ────────────────────────────────────────────

    def _on_refrescar_score(self):
        """Refresca el dashboard re-leyendo blueprint_score_history.json desde disco.

        IMPORTANTE: ya NO recalcula score (eso sobreescribia entradas
        manual_integration_concordance del Score Integrator). Solo re-lee.
        Para recalcular el Director, hay que correr un ciclo.
        """
        try:
            self._score_refresh_btn.configure(text="⏳", state="disabled")
        except Exception:
            pass
        # Re-leer JSON y actualizar UI inmediatamente
        try:
            self.actualizar()
        except Exception as e:
            print(f"[Dashboard] Refrescar fallo: {e}")
        # Restaurar boton
        try:
            self._score_refresh_btn.configure(text="🔄", state="normal")
        except Exception:
            pass

    def _fin_refrescar_score(self, error: str | None):
        self._recomputing_score = False
        try:
            self._score_refresh_btn.configure(text="🔄", state="normal")
        except Exception:
            pass
        if error:
            try:
                self._score_info.configure(text=f"Error recalculando: {error}")
            except Exception:
                pass
            return
        try:
            self.actualizar()
        except Exception:
            pass

    # ── Construcción UI ──────────────────────────────────────────────────────

    def _rebuild(self):
        """Destruye y reconstruye toda la UI (usado en cambio de tema/idioma)."""
        # Liberar binding global de mousewheel antes de destruir el canvas
        try:
            self._scroll_canvas.unbind_all("<MouseWheel>")
        except Exception:
            pass
        for w in self.winfo_children():
            w.destroy()
        t = theme.get()
        self.configure(bg=t["BG_MAIN"])
        self._build_ui()
        self._ultimo_score = getattr(self, "_ultimo_score", 0.0)
        try:
            self.actualizar()
        except Exception:
            pass

    def _apply_theme(self):
        self._rebuild()

    def _apply_lang(self):
        self._rebuild()

    def _build_ui(self):
        t = theme.get()

        # ── Contenedor scrollable ────────────────────────────────────────────
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self._scroll_canvas = tk.Canvas(self, bg=t["BG_MAIN"],
                                        highlightthickness=0)
        _vsb = ttk.Scrollbar(self, orient="vertical",
                              command=self._scroll_canvas.yview)
        self._scroll_canvas.configure(yscrollcommand=_vsb.set)
        _vsb.grid(row=0, column=1, sticky="ns")
        self._scroll_canvas.grid(row=0, column=0, sticky="nsew")

        p = tk.Frame(self._scroll_canvas, bg=t["BG_MAIN"])
        p.columnconfigure(0, weight=1)
        p.columnconfigure(1, weight=1)
        self._inner_frame = p
        self._cwin = self._scroll_canvas.create_window(
            (0, 0), window=p, anchor="nw")

        def _on_inner_resize(e):
            self._scroll_canvas.configure(
                scrollregion=self._scroll_canvas.bbox("all"))
        def _on_canvas_resize(e):
            self._scroll_canvas.itemconfig(self._cwin, width=e.width)
        p.bind("<Configure>", _on_inner_resize)
        self._scroll_canvas.bind("<Configure>", _on_canvas_resize)

        # Scroll con rueda del ratón / trackpad
        def _wheel(e):
            self._scroll_canvas.yview_scroll(
                int(-1 * (e.delta / 120)), "units")
        self._scroll_canvas.bind_all("<MouseWheel>", _wheel)

        # ── Fila 0 izq: Score global ─────────────────────────────────────────
        card_score = self._card(p, i18n.t("sec_score"), 0, 0, columnspan=1,
            header_tooltip=(
                "IN-SILICO MATURITY SCORE — Puntuación global 0–100\n\n"
                "Mide el avance computacional hacia una hipótesis revisable de Síndrome de Conn.\n"
                "Se calcula ponderando 8 dimensiones de la investigación.\n\n"
                "  < 40   Evidencia insuficiente\n"
                " 40–60   Prometedor, faltan validaciones\n"
                " 60–85   Sólido, optimizar y completar\n"
                " ≥ 85    META: preparar revisión experta conservadora\n\n"
                "El dashboard se actualiza automáticamente cada 2 segundos."))
        card_score.columnconfigure(0, weight=1)

        # Header con el score grande + botón pequeño de refresh
        score_header = tk.Frame(card_score, bg=t["BG_CARD"])
        score_header.grid(row=0, column=0, pady=(8, 2), sticky="ew")
        score_header.columnconfigure(0, weight=1)

        self._score_label = tk.Label(score_header, text="0 / 100",
            font=("Arial", 36, "bold"), fg=t["SCORE_FG"], bg=t["BG_CARD"])
        self._score_label.grid(row=0, column=0)

        self._score_refresh_btn = tk.Button(
            score_header, text="🔄",
            font=("Arial", 11), bg=t["BG_CARD"], fg=t["FG_MUTED"],
            activebackground=t["BG_CTRL"], activeforeground=t["FG_TEXT"],
            relief="flat", bd=0, cursor="hand2", padx=6, pady=2,
            command=self._on_refrescar_score,
        )
        self._score_refresh_btn.grid(row=0, column=1, sticky="ne", padx=(4, 8))
        _tip(self._score_refresh_btn,
             "Recalcular el score global ahora mismo.\n\n"
             "Lee el estado actual de todos los agentes (sin llamar a APIs)\n"
             "y reconstruye el In-silico Maturity Score desde los JSONs locales.\n"
             "Útil cuando el proceso no está corriendo y querés ver el valor real.")
        _tip(self._score_label,
             "IN-SILICO MATURITY SCORE (0–100)\n\n"
             "Puntuación global que pondera todas las dimensiones de la investigación.\n\n"
             "  0–40  → Evidencia insuficiente. Continuar investigando.\n"
             " 40–60  → Prometedor. Faltan validaciones clave.\n"
             " 60–85  → Sólido. Optimizar y completar.\n"
             " 85–100 → META ALCANZADA. Recomendado el paso a laboratorio físico.\n\n"
             "La línea roja vertical en la barra indica la meta del 85%.")

        self._score_bar_canvas = tk.Canvas(card_score, height=28, bg=t["BG_CARD"],
                                           highlightthickness=0)
        self._score_bar_canvas.grid(row=1, column=0, padx=15, sticky="ew", pady=(0, 4))
        self._score_bar_canvas.bind("<Configure>",
            lambda e: self._dibujar_barra_score(self._ultimo_score))
        _tip(self._score_bar_canvas,
             "Barra de progreso del score global.\n"
             "Azul < 60% | Naranja 60–85% | Verde ≥ 85% (meta).\n"
             "La línea roja vertical marca el umbral de 85%.")

        self._score_info = tk.Label(card_score, text=i18n.t("dash_starting"),
            font=("Arial", 9), fg=t["FG_MUTED"], bg=t["BG_CARD"])
        self._score_info.grid(row=2, column=0, pady=(0, 8))
        _tip(self._score_info,
             "P(éxito wet-lab): Probabilidad estimada de que el diseño supere las pruebas\n"
             "  en laboratorio físico, basada en el score actual y la literatura.\n\n"
             "Ciclo: Número de iteración completada (cada ciclo ejecuta todos los agentes).\n"
             "Timestamp: Fecha y hora del último cálculo del score.")

        # ── Fila 1: Métricas rápidas ─────────────────────────────────────────
        card_metrics = self._card(p, i18n.t("sec_cycle"), 1, 0, columnspan=2,
            header_tooltip=(
                "ESTADO DEL CICLO — Métricas de ejecución en tiempo real\n\n"
                "Ciclo: iteraciones completadas | Gasto: coste API acumulado\n"
                "Probabilidad: score como % | Hallazgos: evidencias encontradas\n"
                "Uptime: tiempo de la sesión actual\n\n"
                "Pasa el cursor sobre cada métrica para más detalle."))
        card_metrics.columnconfigure((0, 1, 2, 3, 4), weight=1)

        self._metric_vars = {}
        metricas = [
            ("ciclo",     i18n.t("m_ciclo"),     "—",
             "Número de ciclos de investigación completados.\n"
             "Cada ciclo ejecuta todos los agentes IA en secuencia:\n"
             "Literatura → Genómica → ARNm → Inmunología → Bioinformática\n"
             "→ Clínica → Farmacología → Director → Seguridad → Evolución → PBPK → QM/MM → TCR"),
            ("gasto",     i18n.t("m_gasto"),     "$0.00",
             "Coste acumulado en llamadas a APIs de IA (Claude, GPT, Gemini).\n"
             "Se persiste entre sesiones: refleja el gasto total del proyecto.\n"
             "El presupuesto máximo se configura en la pestaña Configuración."),
            ("prob",      i18n.t("m_prob"),      "0%",
             "Score global expresado como porcentaje de avance.\n"
             "Equivale al In-silico Maturity Score / 100.\n"
             "Meta: 85% para recomendar el paso a laboratorio físico."),
            ("hallazgos", i18n.t("m_hallazgos"), "0",
             "Número total de hallazgos científicos relevantes acumulados.\n"
             "Cada agente extrae hallazgos concretos de sus análisis:\n"
             "epítopos identificados, dianas validadas, resultados de docking, etc."),
            ("uptime",    i18n.t("m_uptime"),    "—",
             "Tiempo transcurrido desde que se inició el proceso actual (HH:MM:SS).\n"
             "Se reinicia cada vez que se pulsa INICIAR o UN CICLO.\n"
             "No refleja el tiempo total acumulado del proyecto."),
        ]
        for col, (key, label, default, tooltip) in enumerate(metricas):
            frame = tk.Frame(card_metrics, bg=t["BG_CARD"])
            frame.grid(row=0, column=col, padx=8, pady=8, sticky="ew")
            lbl_title = tk.Label(frame, text=label, font=("Arial", 8),
                                 fg=t["FG_MUTED"], bg=t["BG_CARD"])
            lbl_title.pack()
            _tip(lbl_title, tooltip)
            var = tk.StringVar(value=default)
            self._metric_vars[key] = var
            lbl_val = tk.Label(frame, textvariable=var, font=("Arial", 14, "bold"),
                               fg=t["FG_TEXT"], bg=t["BG_CARD"])
            lbl_val.pack()
            _tip(lbl_val, tooltip)

        # ── Fila 1.5: Semáforo de ciclos ─────────────────────────────────────
        # Muestra la productividad de los últimos N ciclos como bolitas coloreadas.
        # Verde: >=5 hallazgos | Amarillo: 1-4 | Rojo: 0 (o error)
        card_semaforo = self._card(p, i18n.t("sec_ciclos_salud"), 4, 0, columnspan=2,
            header_tooltip=(
                "SALUD DE LOS CICLOS — Productividad histórica\n\n"
                "Cada bolita representa un ciclo, ordenado del más antiguo (izq) al más reciente (der).\n\n"
                "🟢 Verde   ≥ 5 hallazgos en el ciclo, sin errores  → ciclo productivo\n"
                "🟡 Amarillo  1-4 hallazgos, sin errores fatales     → plateau / aceptable\n"
                "🔴 Rojo     0 hallazgos o agente con error fatal   → revisar\n\n"
                "Si los últimos 3 ciclos son 🟡 o 🔴, aparece un aviso de plateau:\n"
                "los gaps son arquitectónicos, no de iteración — atacar dimensiones bajas\n"
                "(Inmunología, Seguridad, Farmacología) con trabajo técnico, no más ciclos."))
        card_semaforo.columnconfigure(0, weight=1)

        # Banner de plateau (oculto por defecto)
        # Colores adaptativos: ambar suave en light, ambar más saturado en dark
        banner_bg = "#fff3e0" if t.get("name") == "light" else "#3e2723"
        banner_fg = "#bf360c" if t.get("name") == "light" else "#ffab91"
        self._plateau_banner = tk.Label(
            card_semaforo, text="", font=("Arial", 9, "bold"),
            bg=banner_bg, fg=banner_fg, wraplength=900, justify="center",
            relief="flat", bd=0, padx=8, pady=6,
        )
        # No se hace pack hasta que detectemos plateau

        # Canvas para las bolitas
        self._semaforo_canvas = tk.Canvas(
            card_semaforo, height=42, bg=t["BG_CARD"], highlightthickness=0,
        )
        self._semaforo_canvas.pack(fill="x", padx=12, pady=(8, 4))
        self._semaforo_canvas.bind("<Configure>",
            lambda e: self._dibujar_semaforo_ciclos())

        # Resumen textual
        self._semaforo_resumen = tk.Label(
            card_semaforo, text=i18n.t("dash_loading_cycles"), font=("Arial", 9),
            bg=t["BG_CARD"], fg=t["FG_MUTED"], anchor="w",
        )
        self._semaforo_resumen.pack(fill="x", padx=12, pady=(0, 8))

        # Estado interno para tooltip por bolita
        self._semaforo_ciclos_data = []   # lista de (ciclo_num, hallazgos, color)
        self._semaforo_canvas.bind("<Motion>", self._semaforo_hover)
        self._semaforo_canvas.bind("<Leave>", lambda e: self._semaforo_tooltip_hide())
        self._semaforo_tooltip = None

        # ── Fila 2 izq: Desglose por dimensión ───────────────────────────────
        card_dims = self._card(p, i18n.t("sec_dims"), 2, 0,
            header_tooltip=(
                "DESGLOSE POR DIMENSIÓN — Contribución de cada área al score total\n\n"
                "Cada barra muestra los puntos obtenidos / máximo posible.\n"
                "La suma de todos los máximos = 100 puntos.\n\n"
                "  Inmunología    25 pts — epítopos, HLA binding, CD8+/CD4+\n"
                "  Diseño ARNm    20 pts — constructo, LNP, estabilidad\n"
                "  Genómica       15 pts — mutaciones KCNJ5/CYP11B2/CACNA1D\n"
                "  Bioinformática 15 pts — docking, AlphaFold, dinámica molecular\n"
                "  Seguridad      10 pts — off-targets, toxicidad, PBPK ratio\n"
                "  Farmacología   10 pts — ADMET, PBPK, interacciones\n"
                "  Literatura     10 pts — PubMed, bioRxiv, síntesis IA\n"
                "  Clínica         5 pts — ensayos clínicos, IND, comparadores\n\n"
                "Pasa el cursor sobre cada dimensión para ver su descripción detallada."))
        card_dims.columnconfigure(0, weight=1)
        self._dim_frame = card_dims

        dims = [
            ("inmunologia",    "Inmunología",    25, COLOR_C,
             "INMUNOLOGÍA (peso: 25/100)\n\n"
             "Evalúa la calidad de epítopos como hipótesis peptide-HLA.\n"
             "Incluye: predicción de unión HLA-I/II, activación CD8+/CD4+,\n"
             "score de inmunogenicidad, diversidad de cobertura HLA,\n"
             "y ausencia de secuencias autoinmunes (tolerancia)."),
            ("mrna_design",    "Diseño ARNm",    20, COLOR_A,
             "DISEÑO ARNm (peso: 20/100)\n\n"
             "Evalúa un constructo ARNm multi-epítopo como comparación in silico.\n"
             "Incluye: optimización de codones, estructura secundaria del ARN,\n"
             "eficiencia de traducción, estabilidad del ARNm,\n"
             "encapsulación en LNP (nanopartículas lípidas) y targeting adrenal."),
            ("genomica",       "Genómica",       15, "#ab47bc",
             "GENÓMICA (peso: 15/100)\n\n"
             "Análisis de variantes somáticas del adenoma productor de aldosterona.\n"
             "Genes clave: KCNJ5 (mutación G151R), CYP11B2, CACNA1D, ATP1A1.\n"
             "Incluye: frecuencia de mutación, expresión diferencial,\n"
             "análisis de datasets GEO/single-cell RNA-seq."),
            ("bioinformatica", "Bioinformática", 15, "#26c6da",
             "BIOINFORMÁTICA (peso: 15/100)\n\n"
             "Herramientas computacionales de soporte estructural y molecular.\n"
             "Incluye: docking molecular (Vina/AutoDock), predicción 3D (AlphaFold),\n"
             "dinámica molecular (OpenMM), predicción proteasoma/TAP,\n"
             "y análisis de redes de interacción proteína-proteína."),
            ("seguridad_mecanica","Seguridad",   10, "#ef5350",
             "SEGURIDAD (peso: 10/100)\n\n"
             "Análisis de riesgos de la hipótesis propuesta.\n"
             "Incluye: off-targets (similitud con proteínas humanas normales),\n"
             "toxicidad predictiva (ADMET), riesgo de reactividad cruzada,\n"
             "ratio APA/fasciculata en modelo PBPK (riesgo cortisol),\n"
             "y análisis de seguridad inmunológica."),
            ("farmacologia",   "Farmacología",   10, "#66bb6a",
             "FARMACOLOGÍA (peso: 10/100)\n\n"
             "Propiedades farmacocinéticas y farmacodinámicas.\n"
             "Incluye: modelo PBPK 6-compartimentos (distribución LNP-ARNm),\n"
             "propiedades ADMET (absorción, distribución, metabolismo, excreción),\n"
             "Baxdrostat como comparador/puente y Pembrolizumab como analogia,\n"
             "y simulación de la barrera adrenal."),
            ("literatura",     "Literatura",     10, "#8d6e63",
             "LITERATURA (peso: 10/100)\n\n"
             "Evidencia científica publicada de soporte.\n"
             "Incluye: búsqueda en PubMed (artículos revisados por pares),\n"
             "preprints recientes en bioRxiv y medRxiv,\n"
             "cache de 269+ papers relevantes ya analizados,\n"
             "y síntesis IA de los hallazgos más relevantes."),
            ("clinica",        "Clínica",         5, "#78909c",
             "CLÍNICA (peso: 5/100)\n\n"
             "Contexto clínico y límites de interpretación.\n"
             "Incluye: revisión de ensayos clínicos relacionados (ClinicalTrials.gov),\n"
             "comparadores activos y analogias clinicas, sin sobre-afirmacion cerrada,\n"
             "criterios de selección de pacientes con Síndrome de Conn,\n"
             "y requerimientos regulatorios para un IND (Investigational New Drug)."),
        ]
        self._dim_bars = {}
        for i, (key, nombre, maximo, color, tooltip) in enumerate(dims):
            lbl_dim = tk.Label(card_dims, text=nombre, font=("Arial", 8),
                               fg=t["FG_TEXT"], bg=t["BG_CARD"], anchor="w", width=14)
            lbl_dim.grid(row=i, column=0, padx=(8, 4), pady=1, sticky="w")
            _tip(lbl_dim, tooltip)
            canvas = tk.Canvas(card_dims, height=14, bg=t["DIM_BG"],
                               highlightthickness=0)
            canvas.grid(row=i, column=1, padx=(0, 4), pady=1, sticky="ew")
            _tip(canvas, tooltip)
            card_dims.columnconfigure(1, weight=1)
            lbl_val = tk.Label(card_dims, text="0/%d" % maximo,
                               font=("Arial", 7), fg=t["FG_MUTED"],
                               bg=t["BG_CARD"], width=6)
            lbl_val.grid(row=i, column=2, padx=(0, 8), pady=1)
            _tip(lbl_val, f"{nombre}: {maximo} puntos máximos.\nActual / Máximo posible.")
            self._dim_bars[key] = (canvas, lbl_val, maximo, color)

        # ── Fila 2 der: Carrera de estrategias ───────────────────────────────
        card_race = self._card(p, i18n.t("sec_race"), 2, 1,
            header_tooltip=(
                "CARRERA DE ESTRATEGIAS — Comparación entre 3 hipótesis computacionales\n\n"
                "Las tres estrategias compiten para ser la primera en alcanzar\n"
                "un score compuesto de 0.85 (85%), umbral para recomendar wet-lab.\n\n"
                "  [A] KCNJ5-G151R Neoantígeno  — Neoantígeno específico de mutación\n"
                "  [B] CYP11B2 Tumor-Associated  — Antígeno asociado a tumor\n"
                "  [C] Dual KCNJ5+CYP11B2+CACNA1D — Triple diana combinada\n\n"
                "El Agente Director (Agente 8) elige la estrategia ganadora y puede\n"
                "descartar estrategias con score demasiado bajo.\n\n"
                "Pasa el cursor sobre cada estrategia para ver su descripción completa."))
        card_race.columnconfigure(0, weight=1)
        self._race_frame = card_race

        estrategias = [
            ("A", "KCNJ5-G151R Neoantígeno",  COLOR_A,
             "ESTRATEGIA A — KCNJ5-G151R Neoantígeno\n\n"
             "Diana: La mutación puntual G151R del gen KCNJ5 (canal de potasio Kir3.4).\n"
             "Presente en ~40% de los adenomas productores de aldosterona (APA).\n\n"
             "Mecanismo: El péptido mutante G151R es un neoepítopo exclusivo del tumor;\n"
             "no existe en células normales → alta especificidad, mínima autoinmunidad.\n\n"
             "Ventaja: Alta especificidad tumoral (neoantígeno real, no TAA).\n"
             "Limitación: Solo cubre el ~40% de pacientes KCNJ5-mutantes.\n\n"
             "Score: Combinación ponderada de inmunogenicidad + seguridad + viabilidad.\n"
             "Meta: 0.85 (85%) para preparar revisión externa conservadora."),
            ("B", "CYP11B2 Tumor-Associated",  COLOR_B,
             "ESTRATEGIA B — CYP11B2 Tumor-Associated Antigen\n\n"
             "Diana: CYP11B2 (aldosteron sintasa), enzima sobreexpresada en el APA.\n"
             "No es una mutación — es un antígeno asociado a tumor (TAA).\n\n"
             "Mecanismo: CYP11B2 se expresa muy poco en tejido normal fuera de la\n"
             "zona glomerulosa; el APA lo sobreexpresa masivamente → ventana diferencial.\n\n"
             "Ventaja: Cubre todos los subtipos de APA (no depende de mutación KCNJ5).\n"
             "Limitación: Riesgo de off-target en zona glomerulosa normal; menor\n"
             "especificidad que un neoantígeno real.\n\n"
             "Score compuesto 0–1 | Meta: 0.85 para revisión externa."),
            ("C", "Dual KCNJ5+CYP11B2+CACNA1D", COLOR_C,
             "ESTRATEGIA C — Triple diana combinada\n\n"
             "Diana: Combinación de KCNJ5-G151R + CYP11B2 + CACNA1D (canal de calcio).\n"
             "CACNA1D: mutado en ~10% de APA, activador del canal L-type → hipersecreción.\n\n"
             "Mecanismo: hipótesis multi-epítopo comparando tres dianas simultáneamente.\n"
             "Mayor cobertura de pacientes y menor escape tumoral.\n\n"
             "Ventaja: Cobertura máxima (~85–90% de APA por al menos una diana).\n"
             "           Dificulta el escape tumoral por presión multi-diana.\n"
             "Limitación: Mayor complejidad de fabricación y formulación ARNm.\n"
             "             Potencial mayor carga inmunogénica → más efectos adversos.\n\n"
             "Score compuesto 0–1 | Meta: 0.85 para pasar a wet-lab."),
        ]
        self._race_bars = {}
        card_race.columnconfigure(0, weight=1)
        for i, (tipo, nombre, color, tooltip) in enumerate(estrategias):
            # Fila única: encabezado + barra + score todo compacto
            header = tk.Frame(card_race, bg=t["BG_CARD"])
            header.grid(row=i*3, column=0, padx=8, pady=(5, 0), sticky="ew")
            header.columnconfigure(0, weight=1)
            lbl_est = tk.Label(header, text=f"[{tipo}] {nombre}",
                               font=("Arial", 8, "bold"), fg=t["FG_TEXT"],
                               bg=t["BG_CARD"], anchor="w")
            lbl_est.pack(side="left")
            _tip(lbl_est, tooltip)
            estado_lbl = tk.Label(header, text="—", font=("Arial", 8),
                                  fg=t["FG_MUTED"], bg=t["BG_CARD"])
            estado_lbl.pack(side="right")
            _tip(estado_lbl,
                 "Estado de la estrategia:\n"
                 "  🏃 Corriendo   → En evaluación activa este ciclo\n"
                 "  🟢 META CRUZADA → Score ≥ 0.85: lista para wet-lab\n"
                 "  🏆 GANADORA    → Primera en cruzar la meta\n"
                 "  🔴 Descartada  → Score muy bajo, el Director la descartó")

            # Barra de carrera (más compacta)
            canvas = tk.Canvas(card_race, height=18, bg=t["RACE_BG"],
                               highlightthickness=1,
                               highlightbackground=t["RACE_BORDER"])
            canvas.grid(row=i*3+1, column=0, padx=8, pady=1, sticky="ew")
            _tip(canvas,
                 f"Barra de progreso — Estrategia {tipo}.\n"
                 "La barra avanza de 0 a 1.0 (0% a 100%).\n"
                 "La línea roja vertical marca la meta del 85% (0.85).\n"
                 "Verde oscuro = ganadora | Color propio = activa.")

            # Score label (una línea, fuente pequeña)
            score_lbl = tk.Label(card_race, text=i18n.t("dash_score_placeholder"),
                                 font=("Arial", 7), fg=t["FG_MUTED"], bg=t["BG_CARD"])
            score_lbl.grid(row=i*3+2, column=0, padx=8, pady=(0, 2), sticky="w")
            _tip(score_lbl,
                 "Score compuesto: Combinación ponderada de todas las dimensiones (0.000–1.000).\n"
                 "P(lab): Probabilidad estimada de éxito en laboratorio físico (%).\n"
                 "Ciclo: Último ciclo en que se actualizó el score de esta estrategia.")

            self._race_bars[tipo] = (canvas, estado_lbl, score_lbl, color)

        # ── Fila 3: Últimos hallazgos ─────────────────────────────────────────
        card_hall = self._card(p, i18n.t("sec_findings"), 3, 0, columnspan=2,
            header_tooltip=(
                "ÚLTIMOS HALLAZGOS — Evidencias científicas del ciclo reciente\n\n"
                "Lista extraída automáticamente de los análisis de cada agente.\n"
                "Se muestran los 8 hallazgos más recientes del último ciclo.\n\n"
                "Los hallazgos alimentan el score global y guían los próximos ciclos.\n"
                "Pasa el cursor sobre el texto para ver descripción detallada de los tipos."))
        card_hall.columnconfigure(0, weight=1)
        card_hall.rowconfigure(0, weight=1)

        hall_wrap = tk.Frame(card_hall, bg=t["FINDINGS_BG"])
        hall_wrap.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        hall_wrap.columnconfigure(0, weight=1)
        hall_wrap.rowconfigure(0, weight=1)

        self._hallazgos_text = tk.Text(
            hall_wrap, height=7, font=("Consolas", 8),
            bg=t["FINDINGS_BG"], fg=t["FG_TEXT"], relief="flat",
            state="disabled", wrap="word", yscrollcommand=lambda *a: _vsb_hall.set(*a)
        )
        self._hallazgos_text.grid(row=0, column=0, sticky="nsew")
        _vsb_hall = ttk.Scrollbar(hall_wrap, orient="vertical",
                                   command=self._hallazgos_text.yview)
        _vsb_hall.grid(row=0, column=1, sticky="ns")
        _tip(self._hallazgos_text,
             "ÚLTIMOS HALLAZGOS DEL CICLO\n\n"
             "Lista de los hallazgos científicos más relevantes encontrados en el último ciclo.\n"
             "Formato: [Agente] Tipo: Descripción\n\n"
             "Tipos de hallazgo:\n"
             "  EPÍTOPO        → Péptido-HLA candidato identificado\n"
             "  DIANA          → Gen/proteína priorizado como hipótesis revisable\n"
             "  DOCKING        → Resultado de simulación de unión molecular\n"
             "  BIBLIOGRAFÍA   → Paper relevante encontrado y analizado\n"
             "  SEGURIDAD      → Análisis de riesgo / off-target completado\n"
             "  FARMACOCINÉTICA → Resultado del modelo PBPK de distribución\n\n"
             "Los hallazgos se acumulan ciclo a ciclo y alimentan el score global.")
        # ── Fila 0 der: Semáforos de APIs (al lado del score) ───────────────
        sem_outer = tk.Frame(p, bg=t["BG_CARD"], relief="flat",
                             highlightthickness=1, highlightbackground=t["FG_BORDER"])
        sem_outer.grid(row=0, column=1, padx=(0, 5), pady=5, sticky="nsew")
        hdr_sem = tk.Label(sem_outer, text=i18n.t("dash_apis"),
                           font=("Arial", 9, "bold"),
                           bg=t["BG_HDR"], fg=t["FG_HDR"], anchor="w", padx=8, pady=3)
        hdr_sem.pack(fill="x")

        # Grid para los 5 providers (4 IA + Kaggle GPU)
        self._sem_frame = tk.Frame(sem_outer, bg=t["BG_CARD"])
        self._sem_frame.pack(fill="both", expand=True, padx=8, pady=4)
        self._sem_frame.columnconfigure((0, 1, 2), weight=1)

        self._sem_labels = {}
        providers = [
            ("claude",   "Claude"),
            ("gemini",   "Gemini"),
            ("deepseek", "DeepSeek"),
            ("openai",   "OpenAI"),
            ("kaggle",   "Kaggle GPU"),
        ]
        for i, (provider, nombre) in enumerate(providers):
            row_g, col_g = divmod(i, 3)
            cell = tk.Frame(self._sem_frame, bg=t["BG_CARD"],
                            relief="flat", highlightthickness=1,
                            highlightbackground=t["FG_BORDER"])
            cell.grid(row=row_g, column=col_g, padx=3, pady=3, sticky="nsew")
            self._sem_frame.rowconfigure(row_g, weight=1)

            luz = tk.Label(cell, text="⬤", font=("Arial", 18),
                           fg="#bdbdbd", bg=t["BG_CARD"])
            luz.pack(pady=(6, 0))
            tk.Label(cell, text=nombre, font=("Arial", 8, "bold"),
                     fg=t["FG_MUTED"], bg=t["BG_CARD"]).pack()
            estado = tk.Label(cell, text="—", font=("Arial", 7),
                              fg=t["FG_MUTED"], bg=t["BG_CARD"])
            estado.pack(pady=(0, 6))
            self._sem_labels[provider] = (luz, None, estado)

        # Timestamp de última verificación
        self._sem_ts = tk.Label(sem_outer, text=i18n.t("dash_unverified"),
                                font=("Arial", 6), fg=t["FG_MUTED"],
                                bg=t["BG_CARD"], anchor="e", padx=6)
        self._sem_ts.pack(fill="x", side="bottom", pady=(0, 3))

        # Internos
        self._ultimo_score = 0.0

    def _card(self, parent, titulo, row, col, columnspan=1, padx=5, pady=5,
              header_tooltip: str = ""):
        """Crea un 'card' con título y retorna el frame interior."""
        t = theme.get()
        outer = tk.Frame(parent, bg=t["BG_CARD"], relief="flat",
                         highlightthickness=1, highlightbackground=t["FG_BORDER"])
        outer.grid(row=row, column=col, columnspan=columnspan,
                   padx=padx, pady=pady, sticky="nsew")
        hdr = tk.Label(outer, text=titulo, font=("Arial", 9, "bold"),
                       bg=t["BG_HDR"], fg=t["FG_HDR"], anchor="w",
                       padx=8, pady=4)
        hdr.pack(fill="x")
        if header_tooltip:
            _tip(hdr, header_tooltip)
        inner = tk.Frame(outer, bg=t["BG_CARD"])
        inner.pack(fill="both", expand=True)
        return inner

    # ── Actualización de datos ────────────────────────────────────────────────

    def actualizar(self, uptime: str = "—"):
        """Lee los JSONs del proyecto y actualiza todos los widgets."""
        try:
            self._actualizar_score()
            self._actualizar_estrategias()
            self._actualizar_gasto()
            self._actualizar_semaforos()
            self._metric_vars["uptime"].set(uptime)
        except Exception:
            pass
        try:
            self._dibujar_semaforo_ciclos()
        except Exception:
            pass

    def _estado_kaggle_semaforo(self) -> tuple[str, str]:
        """Consulta el estado del job Kaggle (cached por archivo, no llama API).
        Returns: (color_semaforo, texto_estado)
          verde    → resultados disponibles localmente
          amarillo → job activo (corriendo)
          rojo     → error
          gris     → no configurado o sin job
        """
        try:
            import sys
            from pathlib import Path as _P
            proj = self.cfg._project_dir / "multiagente_conn"
            sys.path.insert(0, str(proj))
            from tools.kaggle_gpu_runner import (
                _leer_estado_job, verificar_kaggle_disponible,
            )
            md_dir = proj / "results" / "md_real"
            resultados = list(md_dir.glob("md_kaggle_*.json")) if md_dir.exists() else []
            job = _leer_estado_job()
            if resultados:
                return ("verde", "MD listo")
            if job.get("kernel_slug"):
                return ("amarillo", "Corriendo")
            check = verificar_kaggle_disponible()
            if check.get("disponible"):
                return ("gris", "Sin job")
            return ("rojo", "Sin config")
        except Exception:
            return ("gris", "—")

    def _actualizar_semaforos(self):
        """Lee api_status.json y actualiza los focos de color en el dashboard."""
        api_file = self.cfg._project_dir / "results" / "api_status.json"
        _COLORES = {"verde": "#43a047", "amarillo": "#fb8c00",
                    "rojo": "#e53935",  "gris": "#bdbdbd"}
        _ESTADOS = {
            "verde":    "OK",
            "amarillo": "Límite",
            "rojo":     "Sin saldo",
            "gris":     "N/A",
        }

        if not api_file.exists():
            return
        try:
            import json
            data = json.loads(api_file.read_text(encoding="utf-8"))
        except Exception:
            return

        ts_raw = ""
        for provider, (luz, _txt, estado_lbl) in self._sem_labels.items():
            # Kaggle no está en api_status.json — consulta dedicada
            if provider == "kaggle":
                sem, label_estado = self._estado_kaggle_semaforo()
            else:
                info = data.get(provider, {})
                sem  = info.get("semaforo", "gris")
                label_estado = _ESTADOS.get(sem, "—")
                if not ts_raw:
                    ts_raw = info.get("chequeado_en", "")
            color = _COLORES.get(sem, "#bdbdbd")
            try:
                luz.configure(fg=color)
                estado_lbl.configure(
                    text=label_estado,
                    fg=color if sem != "gris" else "#999999"
                )
            except Exception:
                pass
        # Timestamp
        try:
            ts_txt = ""
            if ts_raw:
                from datetime import datetime
                ts_txt = datetime.fromisoformat(ts_raw).strftime("%H:%M")
            self._sem_ts.configure(
                text=f"Verificado: {ts_txt}" if ts_txt else "Sin verificar")
        except Exception:
            pass

    def _actualizar_score(self):
        historial = self.cfg.leer_score_history()
        estado    = self.cfg.leer_estado_global()

        if historial:
            # Preferir la ultima entrada de integracion manual (Score Integrator)
            # sobre la ultima del Director. Asi el dashboard muestra el score
            # integrado con evidencia NetMHCpan + AlphaFold cuando esta disponible.
            entry_integrado = None
            entry_director = None
            for h in reversed(historial):
                if entry_integrado is None and h.get("source") == "manual_integration_concordance":
                    entry_integrado = h
                if entry_director is None and h.get("source", "(director)") != "manual_integration_concordance":
                    entry_director = h
                if entry_integrado and entry_director:
                    break

            # El score a mostrar: integrado si existe, sino Director
            ultimo = entry_integrado if entry_integrado else (entry_director or historial[-1])
            score  = ultimo.get("score_total", 0)
            prob   = ultimo.get("prob_exito_wet_lab", 0)
            dims   = ultimo.get("dimensiones", {})

            self._ultimo_score = score
            self._score_label.config(text=f"{score:.1f} / 100")

            # Subtitle: si hay integracion, mostrar ambos numeros + fuente del bonus
            if entry_integrado and entry_director:
                score_dir = entry_integrado.get("score_total_director_only",
                                                entry_director.get("score_total", 0))
                ts_int = (entry_integrado.get("integration_timestamp") or "")[:16]
                subtitle = (
                    f"Director: {score_dir:.1f}  |  Integrado: {score:.1f}  |  "
                    f"P(éxito wet-lab): {prob:.1f}%  |  Ciclo: {ultimo.get('ciclo', '?')}  |  "
                    f"Penalty seguridad: mantenido  |  Fuente: NetMHCpan + AlphaFold  |  {ts_int}"
                )
            else:
                subtitle = (
                    f"P(éxito wet-lab): {prob:.1f}%   |   "
                    f"Ciclo: {ultimo.get('ciclo', '?')}   |   "
                    f"{(ultimo.get('timestamp') or '')[:16]}"
                )
            self._score_info.config(text=subtitle)
            self._dibujar_barra_score(score)

            # Dimensiones
            for key, (canvas, lbl, maximo, color) in self._dim_bars.items():
                val = dims.get(key, {}).get("score", 0)
                lbl.config(text=f"{val:.0f}/{maximo}")
                self._dibujar_barra_dim(canvas, val, maximo, color)

            # Métricas
            self._metric_vars["prob"].set(f"{score:.0f}%")

        ciclo = self.cfg.ultimo_ciclo_completado() or estado.get("ciclo_actual", "—")
        hall  = estado.get("hallazgos_acumulados_total", 0)
        self._metric_vars["ciclo"].set(str(ciclo))
        self._metric_vars["hallazgos"].set(str(hall))

        # Hallazgos del último estado de ciclo
        self._actualizar_hallazgos(estado)

    def _actualizar_estrategias(self):
        estrategias = self.cfg.leer_estrategias()
        for e in estrategias:
            tipo = e.get("tipo", "")
            if tipo not in self._race_bars:
                continue
            canvas, estado_lbl, score_lbl, color = self._race_bars[tipo]
            score  = e.get("scores", {}).get("compuesto", 0)
            estado = e.get("estado", "—")
            ganadora = e.get("ganadora", False)

            # Color de estado
            if ganadora:
                est_text  = i18n.t("dash_badge_winner")
                est_color = COLOR_WIN
                bar_color = COLOR_WIN
            elif estado == "GO_LAB":
                est_text  = i18n.t("dash_badge_meta")
                est_color = "#2e7d32"
                bar_color = "#66bb6a"
            elif estado == "ACTIVA":
                est_text  = i18n.t("dash_badge_running")
                est_color = "#1565c0"
                bar_color = color
            else:
                est_text  = i18n.t("dash_badge_discarded")
                est_color = "#c62828"
                bar_color = "#ef9a9a"

            estado_lbl.config(text=est_text, fg=est_color)
            prob_lab = e.get("scores", {}).get("prob_wet_lab_pct", 0)
            score_lbl.config(
                text=f"Score: {score:.3f}  |  P(lab): {prob_lab:.1f}%  |  "
                     f"Ciclo: {e.get('ciclo_actualizado', '?')}"
            )
            self._dibujar_barra_carrera(canvas, score, bar_color, ganadora)

    def _actualizar_gasto(self):
        gasto = self.cfg.leer_gasto()
        total = gasto.get("costo_usd", 0)
        self._metric_vars["gasto"].set(f"${total:.3f}")

    def _actualizar_hallazgos(self, estado: dict):
        hallazgos = estado.get("hallazgos_ultimo_ciclo", [])
        if not hallazgos:
            return
        self._hallazgos_text.configure(state="normal")
        self._hallazgos_text.delete("1.0", "end")
        for h in hallazgos[:8]:
            tipo = h.get("tipo", "")
            desc = h.get("descripcion", "")
            agente = h.get("agente", "")
            self._hallazgos_text.insert(
                "end", f"[{agente[:20]}] {tipo}: {desc[:120]}\n"
            )
        self._hallazgos_text.configure(state="disabled")

    # ── Dibujado de barras ────────────────────────────────────────────────────

    def _dibujar_barra_score(self, score: float):
        c = self._score_bar_canvas
        c.delete("all")
        w = c.winfo_width()
        if w < 10:
            return
        h = 28
        # Fondo
        c.create_rectangle(0, 0, w, h, fill="#e8f5e9", outline="")
        # Relleno
        pct  = min(score / 100, 1.0)
        fill = "#43a047" if score >= 85 else "#fb8c00" if score >= 60 else "#1976d2"
        c.create_rectangle(0, 0, int(w * pct), h, fill=fill, outline="")
        # Línea de meta
        meta_x = int(w * 0.85)
        c.create_line(meta_x, 0, meta_x, h, fill="#c62828", width=2, dash=(4, 2))
        c.create_text(meta_x + 3, 4, text="85%", fill="#c62828",
                      font=("Arial", 7), anchor="nw")
        # Texto
        c.create_text(w // 2, h // 2, text=f"{score:.1f}%",
                      fill="white", font=("Arial", 10, "bold"))

    def _dibujar_barra_dim(self, canvas: tk.Canvas, val, maximo, color):
        canvas.delete("all")
        w = canvas.winfo_width()
        if w < 5:
            canvas.after(100, lambda: self._dibujar_barra_dim(canvas, val, maximo, color))
            return
        h = 14
        pct = min(val / maximo, 1.0) if maximo > 0 else 0
        canvas.create_rectangle(0, 0, w, h, fill="#e0e0e0", outline="")
        canvas.create_rectangle(0, 0, int(w * pct), h, fill=color, outline="")

    # ── Semáforo de ciclos ────────────────────────────────────────────────────

    _SEM_COLOR_VERDE    = "#43a047"
    _SEM_COLOR_AMARILLO = "#f9a825"
    _SEM_COLOR_ROJO     = "#e53935"
    _SEM_COLOR_VACIO    = "#bdbdbd"
    _SEM_THRESH_VERDE = 5    # >= 5 hallazgos → verde
    _SEM_MAX_CICLOS   = 15   # mostrar últimos N ciclos
    _SEM_RADIO        = 13   # radio de cada bolita
    _SEM_GAP          = 8    # espacio entre bolitas

    def _parsear_historial_ciclos(self) -> list[dict]:
        """
        Extrae el historial de ciclos desde estado_global.json + sesiones/.
        Retorna lista ordenada [{ciclo, hallazgos, fase, errores}, ...].
        """
        import re
        estado = self.cfg.leer_estado_global()
        resumen = estado.get("resumen_ciclos_anteriores", "") or ""
        ciclos = []
        # Patrón flexible: "Ciclo #N: X hallazgos | ..."
        for m in re.finditer(r"Ciclo\s*#(\d+)\s*[:.]?\s*(?:\$[\d.]+\s*USD\s*[:.]?\s*)?(\d+)\s*hallazgos", resumen):
            ciclo_num = int(m.group(1))
            hallazgos = int(m.group(2))
            ciclos.append({
                "ciclo":     ciclo_num,
                "hallazgos": hallazgos,
                "fase":      "",
                "errores":   0,
            })

        # Si no parseamos del resumen, intentar leer archivos por ciclo
        if not ciclos:
            try:
                import json as _json
                sesiones = self.cfg.project_dir / "results" / "sesiones"
                if sesiones.exists():
                    for cf in sorted(sesiones.glob("estado_ciclo_*.json")):
                        try:
                            d = _json.loads(cf.read_text(encoding="utf-8"))
                            ciclo_num = int(d.get("ciclo", 0))
                            hallazgos_n = len(d.get("hallazgos", []) or [])
                            ciclos.append({
                                "ciclo":     ciclo_num,
                                "hallazgos": hallazgos_n,
                                "fase":      d.get("fase", ""),
                                "errores":   len(d.get("errores", []) or []),
                            })
                        except Exception:
                            continue
            except Exception:
                pass

        ciclos.sort(key=lambda c: c["ciclo"])
        return ciclos

    def _color_ciclo(self, ciclo: dict) -> str:
        """Aplica los criterios de semáforo a un ciclo."""
        if ciclo.get("errores", 0) > 0:
            return self._SEM_COLOR_ROJO
        h = ciclo.get("hallazgos", 0)
        if h == 0:
            return self._SEM_COLOR_ROJO
        if h < self._SEM_THRESH_VERDE:
            return self._SEM_COLOR_AMARILLO
        return self._SEM_COLOR_VERDE

    def _dibujar_semaforo_ciclos(self):
        """Re-dibuja las bolitas del semáforo en el canvas."""
        c = self._semaforo_canvas
        c.delete("all")
        w = c.winfo_width()
        if w < 10:
            return

        ciclos = self._parsear_historial_ciclos()
        ciclos_visibles = ciclos[-self._SEM_MAX_CICLOS:] if ciclos else []
        self._semaforo_ciclos_data = []

        if not ciclos_visibles:
            c.create_text(w // 2, 21, text=i18n.t("dash_no_cycles"),
                          fill="#9e9e9e", font=("Arial", 9, "italic"))
            self._semaforo_resumen.configure(text="—")
            self._actualizar_banner_plateau([])
            return

        # Dibujar bolitas centradas
        d = self._SEM_RADIO * 2
        ancho_total = len(ciclos_visibles) * d + (len(ciclos_visibles) - 1) * self._SEM_GAP
        x0 = max((w - ancho_total) // 2, 8)
        y_centro = 21

        for i, ciclo in enumerate(ciclos_visibles):
            color = self._color_ciclo(ciclo)
            cx = x0 + i * (d + self._SEM_GAP) + self._SEM_RADIO
            c.create_oval(cx - self._SEM_RADIO, y_centro - self._SEM_RADIO,
                          cx + self._SEM_RADIO, y_centro + self._SEM_RADIO,
                          fill=color, outline="#37474f", width=1)
            # Número de ciclo pequeño debajo
            c.create_text(cx, y_centro,
                          text=str(ciclo["ciclo"]),
                          fill="white", font=("Arial", 8, "bold"))
            self._semaforo_ciclos_data.append({
                "ciclo":   ciclo,
                "color":   color,
                "x":       cx,
                "y":       y_centro,
                "radio":   self._SEM_RADIO,
            })

        # Resumen agregado
        verdes    = sum(1 for x in self._semaforo_ciclos_data if x["color"] == self._SEM_COLOR_VERDE)
        amarillos = sum(1 for x in self._semaforo_ciclos_data if x["color"] == self._SEM_COLOR_AMARILLO)
        rojos     = sum(1 for x in self._semaforo_ciclos_data if x["color"] == self._SEM_COLOR_ROJO)
        total     = len(self._semaforo_ciclos_data)
        ultimo    = ciclos_visibles[-1]
        self._semaforo_resumen.configure(
            text=f"Últimos {total} ciclos:  🟢 {verdes}  🟡 {amarillos}  🔴 {rojos}     "
                 f"(último: ciclo #{ultimo['ciclo']}, {ultimo['hallazgos']} hallazgos)"
        )

        self._actualizar_banner_plateau(ciclos_visibles)

    def _actualizar_banner_plateau(self, ciclos_visibles: list):
        """Si los últimos 3 ciclos NO son verdes → mostrar banner de advertencia."""
        if not ciclos_visibles or len(ciclos_visibles) < 3:
            self._plateau_banner.pack_forget()
            return
        ultimos_3 = ciclos_visibles[-3:]
        verdes_ult_3 = sum(1 for c in ultimos_3
                           if self._color_ciclo(c) == self._SEM_COLOR_VERDE)
        if verdes_ult_3 == 0:
            self._plateau_banner.configure(text=i18n.t("ciclos_plateau"))
            self._plateau_banner.pack(fill="x", padx=12, pady=(8, 0), before=self._semaforo_canvas)
        else:
            self._plateau_banner.pack_forget()

    def _semaforo_hover(self, event):
        """Muestra tooltip al pasar el mouse sobre una bolita."""
        for item in self._semaforo_ciclos_data:
            dx = event.x - item["x"]
            dy = event.y - item["y"]
            if (dx * dx + dy * dy) <= item["radio"] * item["radio"]:
                ciclo = item["ciclo"]
                txt = (f"Ciclo #{ciclo['ciclo']}\n"
                       f"Hallazgos: {ciclo['hallazgos']}\n"
                       f"Errores: {ciclo.get('errores', 0)}\n"
                       f"Estado: {'🟢 PRODUCTIVO' if item['color']==self._SEM_COLOR_VERDE else '🟡 PLATEAU' if item['color']==self._SEM_COLOR_AMARILLO else '🔴 FALLA'}")
                self._semaforo_tooltip_show(event, txt)
                return
        self._semaforo_tooltip_hide()

    def _semaforo_tooltip_show(self, event, texto):
        if self._semaforo_tooltip:
            self._semaforo_tooltip.destroy()
        x = self._semaforo_canvas.winfo_rootx() + event.x + 14
        y = self._semaforo_canvas.winfo_rooty() + event.y + 14
        tw = tk.Toplevel(self._semaforo_canvas)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.attributes("-topmost", True)
        lbl = tk.Label(tw, text=texto, justify="left",
                       bg="#fffde7", fg="#333333",
                       font=("Arial", 8), relief="solid", borderwidth=1,
                       padx=6, pady=4)
        lbl.pack()
        self._semaforo_tooltip = tw

    def _semaforo_tooltip_hide(self):
        if self._semaforo_tooltip:
            self._semaforo_tooltip.destroy()
            self._semaforo_tooltip = None

    def _dibujar_barra_carrera(self, canvas: tk.Canvas, score: float,
                                color: str, ganadora: bool):
        canvas.delete("all")
        w = canvas.winfo_width()
        if w < 5:
            canvas.after(100, lambda: self._dibujar_barra_carrera(
                canvas, score, color, ganadora))
            return
        h = 22
        meta = 0.85  # umbral de llegada
        canvas.create_rectangle(0, 0, w, h, fill="#e8eaf6", outline="")
        pct = min(score, 1.0)
        fill = COLOR_WIN if ganadora else color
        canvas.create_rectangle(0, 0, int(w * pct), h, fill=fill, outline="")
        # Línea de meta
        meta_x = int(w * meta)
        canvas.create_line(meta_x, 0, meta_x, h, fill="#c62828", width=2, dash=(3, 2))
        # Texto score
        canvas.create_text(int(w * pct / 2) if pct > 0.1 else 30, h // 2,
                           text=f"{score:.3f}",
                           fill="white", font=("Arial", 8, "bold"))
        if ganadora:
            canvas.create_text(w - 5, h // 2, text="🏆",
                               font=("Arial", 10), anchor="e")
