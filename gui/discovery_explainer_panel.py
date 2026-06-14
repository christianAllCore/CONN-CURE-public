"""
discovery_explainer_panel.py — Sub-pestana "Cómo funciona" dentro de Etapa 1.

Explica visualmente lo que hace el pipeline multi-agente CONN-CURE:
  - Diagrama ASCII del flujo
  - Lista de las 14 herramientas
  - Que hace cada boton critico (INICIAR CONTINUO, 1 ciclo, Nuevo ciclo, etc.)
  - Por que es innovador
  - Prompt listo para ChatGPT/DALL-E que el usuario puede copiar

Sin dependencias externas, todo es texto + boton de copiar al portapapeles.
"""
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from gui.drawer_notebook import DrawerNotebook

try:
    from PIL import Image, ImageTk  # type: ignore
    _PIL_OK = True
except ImportError:
    _PIL_OK = False

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k):
            return k
    i18n = _Stub()  # type: ignore


# Carpeta donde el usuario puede guardar el PNG/JPG del diagrama
ASSETS_DIR = Path("C:/DATA_LEAD_EC/PA_GUI/assets/diagrams")
DEFAULT_IMAGE_NAMES = [
    "pipeline_diagram.png",
    "pipeline_diagram.jpg",
    "conn_cure_pipeline.png",
    "diagram.png",
]


def _t(key: str, fallback: str = "") -> str:
    try:
        val = i18n.t(key)
    except TypeError:
        val = i18n.t(key, fallback)  # type: ignore[arg-type]
    except Exception:
        return fallback or key
    if val is None or val == "" or val == key:
        return fallback or key
    return val


# ============== TEXTO PRINCIPAL (ES) ==============

PIPELINE_DIAGRAM = """
                ╔══════════════════════════════════════════╗
                ║   INPUT: Mutaciones somáticas APA        ║
                ║   KCNJ5 · CACNA1D · ATP1A1 · ATP2B3      ║
                ║   (22 mutaciones literatura — expansion) ║
                ╚════════════════════╤═════════════════════╝
                                     │
                                     ▼
                ╔══════════════════════════════════════════╗
                ║   PASO 1 — Generación de péptidos        ║
                ║   Sliding window 8/9/10/11-mer           ║
                ║   sobre cada proteína mutada             ║
                ║   → ~660 péptidos candidatos             ║
                ╚════════════════════╤═════════════════════╝
                                     │
                                     ▼
        ╔══════════════════════════════════════════════════════╗
        ║   PASO 2 — Cascada de 14 herramientas (filtros)      ║
        ║                                                       ║
        ║   🧪  Binding (afinidad MHC):                         ║
        ║       • MHCflurry-2.x  ─┐                             ║
        ║       • NetMHCpan-4.1   ─┴→ cross-predictor concordant║
        ║                                                       ║
        ║   🧬  Procesamiento antigénico:                       ║
        ║       • NetCHOP (proteasomal cleavage estimate)       ║
        ║       • TAP transport prediction                      ║
        ║                                                       ║
        ║   🛡  Seguridad biológica:                            ║
        ║       • BLAST-P contra proteoma humano                ║
        ║       • CYP11B1 cross-reactivity check                ║
        ║       • Panel esteroidogénico (CYP11A1, CYP11B2,…)    ║
        ║                                                       ║
        ║   📚  Cross-check evidencia previa:                   ║
        ║       • IEDB ligand database (lookup)                 ║
        ║       • HLA Ligand Atlas                              ║
        ║                                                       ║
        ║   🌐  Cobertura poblacional:                          ║
        ║       • IEDB Population Coverage Tool                 ║
        ║       • HLA frequencies por región (LATAM, EU, …)     ║
        ║                                                       ║
        ║   🏷  Categorización:                                 ║
        ║       • Tier 1 (driver) / Tier 2 (TAA) / Tier 3       ║
        ║       • Subtype-stratified (calcium / potassium / …)  ║
        ║                                                       ║
        ║   🧊  Validación estructural pMHC:                    ║
        ║       • AlphaFold Server (modelo 3D del complejo)     ║
        ║       • Análisis pLDDT + interface coverage           ║
        ╚════════════════════╤═════════════════════════════════╝
                             │
                             ▼
                ╔══════════════════════════════════════════╗
                ║   PASO 3 — Score compuesto                ║
                ║                                            ║
                ║   Director Score (0-100)                  ║
                ║   = HLA binding + Stability + Safety      ║
                ║   + Processing + Population coverage      ║
                ║                                            ║
                ║   Integrated Score (0-100) [hoy: 74.2]    ║
                ║   = Director × ajuste de tendencia        ║
                ╚════════════════════╤═════════════════════╝
                                     │
                                     ▼
                ╔══════════════════════════════════════════╗
                ║   OUTPUT — Cocktail final (subtype-aware)║
                ║                                            ║
                ║   🥇 FLAMAVDNL  CACNA1D-I750M  A*02:01   ║
                ║   🥈 SIETETTIEY KCNJ5-G151E    A*01:01   ║
                ║   🥉 CPEGIILRL  KCNJ5-L168R    B*35:01   ║
                ║   🏅 SIETETTIRY KCNJ5-G151R    A*01:01   ║
                ║                                            ║
                ║   ► Cobertura LATAM estimada: 62%         ║
                ║   ► Hipótesis-generating, NO claim terapéutico ║
                ╚════════════════════════════════════════════╝
"""

BUTTONS_EXPLAINED = [
    ("▶  INICIAR CONTINUO",
     "🟢 Lanza el pipeline en modo continuo. Corre ciclo tras ciclo automáticamente, refinando el ranking. Cada ciclo dura ~10-30 min según APIs disponibles. PERSISTE el estado entre ciclos (acumula hallazgos)."),
    ("▷  1 ciclo + pausa",
     "🟡 Ejecuta UN solo ciclo y se detiene. Útil para ver qué cambia en una iteración sin comprometerte a horas de corrida."),
    ("⏸  SIGUIENTE SEGURO",
     "🟡 Detecta automáticamente si hay un gate AMBER pendiente (warning) y lo resuelve antes de continuar. Es la opción 'inteligente' que no te lanza a ciegas."),
    ("✓  AUDITORÍA GREEN+",
     "🟢 Solo audita el estado actual sin ejecutar pipeline real. $0 de gasto API. Útil para ver cómo va todo sin lanzar nada."),
    ("⏹  DETENER",
     "🟡 Para el modo continuo de forma limpia. El ciclo actual termina antes de parar. No pierdes datos."),
    ("🔄  NUEVO CICLO (desde cero)",
     "🔴 IRREVERSIBLE. Resetea contadores, borra estado del ciclo actual y arranca desde cero. SOLO usar si quieres descartar el progreso acumulado y empezar limpio. NO borra los archivos .json timestampeados — esos siguen ahí para auditoría."),
]

WHY_INNOVATIVE = [
    "Es **multi-agente coordinado**, no un script lineal. Cada herramienta es un agente con su propia especialización y los resultados se cruzan automáticamente.",
    "Es **subtype-stratified** (calcium-channel APA, potassium-channel APA, sodium-pump APA, …) — el síndrome de Conn no es una sola enfermedad sino varios subtipos moleculares; el pipeline lo refleja.",
    "Cruza **2 predictores independientes** (MHCflurry + NetMHCpan) y solo conserva candidatos donde ambos concuerdan — reduce falsos positivos típicos del campo (~50% si usas 1 solo predictor).",
    "Incluye **seguridad off-target adrenal específica** (CYP11B1, panel esteroidogénico). La mayoría de pipelines de inmuno-oncología no lo tienen porque están pensados para otros tumores.",
    "Genera **AlphaFold pMHC modeling automáticamente** para top candidates — la mayoría de equipos lo hacen manualmente o no lo hacen.",
    "Tiene **trazabilidad blockchain incorporada** (OpenTimestamps) — defensa IP desde el primer ciclo, no como añadidura tardía.",
    "Cobertura poblacional **LATAM-aware** — la mayoría de pipelines optimizan para cohortes europeas/asiáticas porque ahí están los datasets HLA. CONN-CURE optimiza explícitamente para frecuencias HLA latinoamericanas.",
]

# ============== TOUR PASO A PASO ==============
# Cada paso define:
#   - title: titulo del paso
#   - y_range: (y_start, y_end) en proporcion 0.0..1.0 del alto de la imagen
#              (donde recortar para esta seccion)
#   - description: explicacion detallada
#   - tech_details: bullets tecnicos
# Las y_range estan ajustadas para el infografico generado por el prompt.
# Si tu imagen tiene proporciones distintas, ajusta estos valores.
TOUR_STEPS = [
    {
        "num": "1",
        "title": "Input Data — Mutaciones somáticas APA",
        "y_range": (0.04, 0.205),
        "description": (
            "El pipeline arranca con las mutaciones somáticas conductoras "
            "(driver mutations) que se han identificado en aldosterone-"
            "producing adenoma (APA) en la literatura científica."
        ),
        "tech_details": [
            "Genes driver: KCNJ5, CACNA1D, ATP1A1, ATP2B3 (y CTNNB1 en algunos subtipos)",
            "22 mutaciones puntuales recopiladas de papers 2014-2024",
            "Cada mutación es un cambio de aminoácido único (ej. CACNA1D-I750M)",
            "Curado manualmente en multiagente_conn/inputs_expanded/",
        ],
    },
    {
        "num": "2",
        "title": "Peptide Generation — Generación de péptidos",
        "y_range": (0.205, 0.395),
        "description": (
            "Para cada mutación, se desliza una ventana de 9 aminoácidos "
            "(la longitud canónica de péptidos MHC clase I) por la proteína "
            "mutada, generando todos los posibles péptidos que CONTIENEN "
            "la mutación. El resultado: ~660 péptidos candidatos crudos."
        ),
        "tech_details": [
            "Sliding window 8/9/10/11-mer (foco principal en 9-mer)",
            "Solo se conservan ventanas que cubren la posición mutada",
            "Cada péptido se anota con su mutación origen y posición",
            "Output: ~660 candidatos antes de filtros",
        ],
    },
    {
        "num": "3",
        "title": "14-Tool Cascade Filter — Cascada de filtros (corazón del pipeline)",
        "y_range": (0.395, 0.677),
        "description": (
            "Cada péptido pasa por 14 herramientas independientes, organizadas "
            "en 6 grupos: binding HLA (predicción de afinidad), procesamiento "
            "antigénico (proteasoma + TAP), seguridad biológica (BLAST contra "
            "proteoma humano + panel adrenal esteroidogénico), evidencia "
            "experimental previa (IEDB, HLA Ligand Atlas), cobertura "
            "poblacional, y validación estructural automática con AlphaFold. "
            "Los números muestran cuántos péptidos sobreviven cada filtro."
        ),
        "tech_details": [
            "🧪 Binding: MHCflurry-2.x + NetMHCpan-4.1 (cross-predictor)",
            "🧬 Procesamiento: NetCHOP (proteasoma) + TAP transport prediction",
            "🛡 Seguridad: BLAST-P + CYP11B1 check + Steroidogenic panel",
            "📚 Evidencia: IEDB ligand database + HLA Ligand Atlas",
            "🌐 Cobertura: IEDB Population Coverage + LATAM HLA frequencies",
            "🏷 Categorización: Tiering (Tier 1 driver / 2 TAA / 3) + Subtype",
            "🧊 Estructural: AlphaFold pMHC modeling automático para top candidates",
        ],
    },
    {
        "num": "4",
        "title": "Composite Score — Puntuación compuesta",
        "y_range": (0.677, 0.815),
        "description": (
            "Los péptidos sobrevivientes se evalúan en 5 dimensiones: "
            "HLA Binding, Stability, Safety, Processing y Population Coverage. "
            "Cada dimensión aporta a un score compuesto 0-100. El score actual "
            "global del proyecto (mostrado siempre en el StatusStrip arriba) "
            "refleja la calidad del último cocktail generado."
        ),
        "tech_details": [
            "5 ejes en radar chart visualizando el perfil del candidato",
            "Director Score (66.2) = filtros base sin ajuste de tendencia",
            "Integrated Score (74.2) = Director × ajuste por confianza",
            "P(éxito wet-lab) ≈ 30.7% = probabilidad estimada de detección MS",
            "Penalty de seguridad: descuenta candidatos con cross-react riesgosa",
        ],
    },
    {
        "num": "5",
        "title": "Final Cocktail — Output priorizado",
        "y_range": (0.815, 0.978),
        "description": (
            "El cocktail final son los 4 péptidos top del último ciclo, "
            "cada uno con su mutación origen y su restricción HLA específica. "
            "La cobertura LATAM ~62% indica el % de la población latinoamericana "
            "que tiene al menos uno de los 4 alelos HLA del cocktail. Es output "
            "hipothesis-generating, NO un claim terapéutico."
        ),
        "tech_details": [
            "🥇 FLAMAVDNL · CACNA1D-I750M · HLA-A*02:01 (lead principal)",
            "🥈 SIETETTIEY · KCNJ5-G151E · HLA-A*01:01",
            "🥉 CPEGIILRL · KCNJ5-L168R · HLA-B*35:01",
            "🏅 SIETETTIRY · KCNJ5-G151R · HLA-A*01:01",
            "Cobertura combinada LATAM ≈ 62% (IEDB Population Coverage Tool)",
            "Output destinado a outreach científico (Purcell, Gomez-Sanchez, etc.)",
        ],
    },
]


PROMPT_FOR_CHATGPT = """\
Create a professional scientific infographic poster for a peptide-HLA \
discovery pipeline called CONN-CURE, targeting aldosterone-producing \
adenoma (APA) research.

LAYOUT: Vertical flow diagram, 5 stages connected by downward arrows. \
Dark navy background (#0e1116), modern minimalist scientific style \
(similar to a Nature/Cell journal figure or a clean SaaS product diagram).

STAGE 1 (top): "Input Data — APA somatic driver mutations"
- Show DNA helix on the left with 4-5 red mutation marker dots
- Labels: KCNJ5, CACNA1D, ATP1A1, ATP2B3 in monospace font
- Caption: "22 mutations from literature"

STAGE 2: "Peptide Generation"
- Show a long ribbon (protein sequence) with a sliding window highlighted
- Output: ~660 candidate peptides as small colored chips falling into a funnel

STAGE 3 (CENTRAL — make it big): "14-Tool Cascade Filter"
- 14 colored boxes arranged as a vertical filter stack OR a 3x5 grid
- Each box has an icon + name:
  • MHCflurry (🧪 teal)
  • NetMHCpan (🧪 teal)
  • NetCHOP processing (🧬 purple)
  • TAP transport (🧬 purple)
  • BLAST-P human proteome (🛡 red)
  • CYP11B1 check (🛡 red)
  • Steroidogenic panel (🛡 red)
  • IEDB ligand database (📚 blue)
  • HLA Ligand Atlas (📚 blue)
  • IEDB Population Coverage (🌐 cyan)
  • LATAM HLA frequencies (🌐 cyan)
  • Categorizer / Tiering (🏷 orange)
  • Subtype stratifier (🏷 orange)
  • AlphaFold pMHC modeling (🧊 white)
- Each box shows "FILTERED: X→Y peptides" with the number shrinking down the cascade

STAGE 4: "Composite Score (0-100)"
- Show a radar/spider chart with 5 axes: HLA Binding, Stability, Safety, \
Processing, Population Coverage
- Big number "74.2 / 100" in green on the right

STAGE 5 (bottom — output): "Final Cocktail"
- 4 capsule pills lined up, each labeled:
  • FLAMAVDNL · CACNA1D-I750M · HLA-A*02:01
  • SIETETTIEY · KCNJ5-G151E · HLA-A*01:01
  • CPEGIILRL  · KCNJ5-L168R · HLA-B*35:01
  • SIETETTIRY · KCNJ5-G151R · HLA-A*01:01
- Below: "LATAM coverage ≈ 62%" with a Latin America map silhouette

OVERALL STYLE:
- Color palette: dark navy bg (#0e1116), teal accent (#16a085), \
orange accent (#d68910), red accent (#c0392b), white text
- Modern sans-serif typography (similar to Inter or Roboto)
- Subtle grid lines, no gradients, flat design
- Title at top: "CONN-CURE — Multi-Agent Peptide-HLA Discovery Pipeline"
- Subtitle: "Hypothesis-generating in silico framework for aldosterone-producing adenoma"
- Footer credit: "Christian Zamora Flores · Ecuador · 2026"

FORMAT: 2:3 portrait aspect ratio (1024x1536 or similar), poster-style, high detail, \
suitable for academic presentation or PDF embedding.
"""


# ============== PANEL ==============
class DiscoveryExplainerPanel(tk.Frame):
    """Sub-pestana 'Cómo funciona' dentro de Etapa 1 Descubrimiento."""

    def __init__(self, parent):
        super().__init__(parent, bg="#1c1f26")
        self._build_ui()

    def _build_ui(self):
        # Submenu apilado/colapsable para evitar otra fila de pestanas.
        self._sub_drawer = DrawerNotebook(
            self,
            title=i18n.t("dx_guide"),
            accent="#38bdf8",
            drawer_width=245,
            level=3,
            start_open=False,
            navigation_visible=False,
        )
        self._sub_drawer.pack(fill="both", expand=True, padx=4, pady=4)
        nb = self._sub_drawer.notebook

        # ── Sub-sección 0: Tour visual paso a paso (con imagen real) ──
        self._tour_frame = tk.Frame(nb, bg="#1c1f26")
        self._sub_drawer.add_tab(
            self._tour_frame, "dx_tab_tour", fallback="🎬  Tour paso a paso")
        self._build_tour_section(self._tour_frame)

        # ── Sub-sección 1: Diagrama de flujo ───────────────────────────
        flow_frame = tk.Frame(nb, bg="#1c1f26")
        self._sub_drawer.add_tab(
            flow_frame, "dx_tab_flow", fallback="🧩  Diagrama de flujo")
        self._build_flow_section(flow_frame)

        # ── Sub-sección 2: ¿Qué hace cada botón? ────────────────────────
        buttons_frame = tk.Frame(nb, bg="#1c1f26")
        self._sub_drawer.add_tab(
            buttons_frame, "dx_tab_buttons", fallback="🎛️  Botones")
        self._build_buttons_section(buttons_frame)

        # ── Sub-sección 3: ¿Por qué es innovador? ───────────────────────
        innov_frame = tk.Frame(nb, bg="#1c1f26")
        self._sub_drawer.add_tab(
            innov_frame, "dx_tab_innov", fallback="🌟  Innovación")
        self._build_innov_section(innov_frame)

        # ── Sub-sección 4: Prompt para imagen ──────────────────────────
        prompt_frame = tk.Frame(nb, bg="#1c1f26")
        self._sub_drawer.add_tab(
            prompt_frame, "dx_tab_prompt", fallback="🎨  Prompt imagen")
        self._build_prompt_section(prompt_frame)

        # ── Sub-sección 5: Diagrama visual (imagen real) ──────────────
        self._visual_frame = tk.Frame(nb, bg="#1c1f26")
        self._sub_drawer.add_tab(
            self._visual_frame, "dx_tab_visual", fallback="🖼️  Diagrama visual")
        self._build_visual_section(self._visual_frame)

    # ---- Secciones ----
    def _build_flow_section(self, parent):
        header = tk.Frame(parent, bg="#1c1f26")
        header.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(header,
                 text=_t("dx_flow_title", "🧩  Diagrama del pipeline CONN-CURE"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        tk.Label(header,
                 text=_t("dx_flow_subtitle",
                         "De mutación somática a cocktail priorizado en 3 pasos"),
                 font=("Segoe UI", 9, "italic"),
                 fg="#95a5a6", bg="#1c1f26").pack(side="left", padx=(12, 0))

        # Diagrama scrollable
        text_frame = tk.Frame(parent, bg="#1c1f26")
        text_frame.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        txt = tk.Text(text_frame, bg="#0e1116", fg="#ecf0f1",
                      font=("Cascadia Mono", 9), wrap="none",
                      insertbackground="#ecf0f1")
        vsb = ttk.Scrollbar(text_frame, orient="vertical", command=txt.yview)
        hsb = ttk.Scrollbar(text_frame, orient="horizontal", command=txt.xview)
        txt.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        txt.insert("1.0", PIPELINE_DIAGRAM)
        txt.configure(state="disabled")
        txt.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)

    def _build_buttons_section(self, parent):
        header = tk.Frame(parent, bg="#1c1f26")
        header.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(header,
                 text=_t("dx_btn_title", "🔘  ¿Qué hace cada botón de ejecución?"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        tk.Label(header,
                 text=_t("dx_btn_subtitle",
                         "Los botones grandes arriba de la GUI, explicados uno por uno"),
                 font=("Segoe UI", 9, "italic"),
                 fg="#95a5a6", bg="#1c1f26").pack(side="left", padx=(12, 0))

        # Lista de botones explicados
        container = tk.Frame(parent, bg="#1c1f26")
        container.pack(fill="both", expand=True, padx=12, pady=(4, 10))

        for btn_name, desc in BUTTONS_EXPLAINED:
            card = tk.Frame(container, bg="#262a32", bd=0,
                            highlightthickness=1,
                            highlightbackground="#34495e")
            card.pack(fill="x", pady=4)
            tk.Label(card, text=btn_name,
                     font=("Segoe UI", 11, "bold"),
                     fg="#85c1e9", bg="#262a32",
                     anchor="w").pack(fill="x", padx=10, pady=(8, 2))
            tk.Label(card, text=desc,
                     font=("Segoe UI", 9),
                     fg="#ecf0f1", bg="#262a32",
                     wraplength=1100, justify="left",
                     anchor="w").pack(fill="x", padx=10, pady=(0, 8))

    def _build_innov_section(self, parent):
        header = tk.Frame(parent, bg="#1c1f26")
        header.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(header,
                 text=_t("dx_innov_title", "🌟  ¿Por qué es esta etapa la innovadora?"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        tk.Label(header,
                 text=_t("dx_innov_subtitle",
                         "Diferencias clave vs pipelines tradicionales del campo"),
                 font=("Segoe UI", 9, "italic"),
                 fg="#95a5a6", bg="#1c1f26").pack(side="left", padx=(12, 0))

        container = tk.Frame(parent, bg="#1c1f26")
        container.pack(fill="both", expand=True, padx=12, pady=(4, 10))

        for idx, item in enumerate(WHY_INNOVATIVE, 1):
            card = tk.Frame(container, bg="#1e3a30", bd=0,
                            highlightthickness=1,
                            highlightbackground="#27ae60")
            card.pack(fill="x", pady=3)
            tk.Label(card, text=f"  {idx}.",
                     font=("Segoe UI", 11, "bold"),
                     fg="#27ae60", bg="#1e3a30").pack(side="left", padx=(8, 2),
                                                       pady=8, anchor="n")
            tk.Label(card, text=item,
                     font=("Segoe UI", 10),
                     fg="#a9dfbf", bg="#1e3a30",
                     wraplength=1100, justify="left",
                     anchor="w").pack(side="left", fill="x", expand=True,
                                       padx=(0, 10), pady=8)

        # Resumen al final
        summary = tk.Label(
            parent,
            text=_t("dx_innov_summary",
                    "En resumen: CONN-CURE no es 'otro predictor MHC'. Es un orquestador "
                    "multi-agente que combina 14 predicciones independientes con seguridad "
                    "off-target adrenal específica + validación estructural automática + "
                    "trazabilidad blockchain — diseñado expresamente para APA."),
            font=("Segoe UI", 10, "italic"),
            fg="#f5b041", bg="#1c1f26",
            wraplength=1200, justify="left",
        )
        summary.pack(fill="x", padx=12, pady=(2, 12))

    def _build_prompt_section(self, parent):
        header = tk.Frame(parent, bg="#1c1f26")
        header.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(header,
                 text=_t("dx_prompt_title",
                         "🎨  Prompt para generar imagen profesional"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        ttk.Button(header,
                   text=_t("dx_prompt_btn_copy", "📋 Copiar al portapapeles"),
                   command=self._copy_prompt).pack(side="right")

        instructions = tk.Label(
            parent,
            text=_t("dx_prompt_instructions",
                    "Pega este prompt en ChatGPT (modo GPT-4 con DALL-E), Midjourney, "
                    "Stable Diffusion o cualquier generador de imágenes profesional. "
                    "Te dará un infográfico tipo poster de Nature/Cell del pipeline CONN-CURE "
                    "que puedes usar en presentaciones, brief para Purcell, o el dossier IP."),
            font=("Segoe UI", 9, "italic"),
            fg="#bdc3c7", bg="#1c1f26",
            wraplength=1200, justify="left",
        )
        instructions.pack(fill="x", padx=12, pady=(4, 6))

        text_frame = tk.Frame(parent, bg="#1c1f26")
        text_frame.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self._prompt_text = tk.Text(
            text_frame, bg="#0e1116", fg="#ecf0f1",
            font=("Segoe UI", 9), wrap="word",
            insertbackground="#ecf0f1",
        )
        vsb = ttk.Scrollbar(text_frame, orient="vertical",
                             command=self._prompt_text.yview)
        self._prompt_text.configure(yscrollcommand=vsb.set)
        self._prompt_text.insert("1.0", PROMPT_FOR_CHATGPT)
        self._prompt_text.configure(state="normal")  # editable por si quieres ajustar
        self._prompt_text.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def _build_tour_section(self, parent):
        """Tour interactivo: muestra la imagen recortada por seccion + texto."""
        # Estado del tour
        self._tour_current = 0
        self._tour_pil_image = None  # PIL Image global
        self._tour_tk_image = None   # PhotoImage actual del crop
        self._tour_zoom = 1.0        # zoom del crop

        # === Header con titulo dinamico + navegacion ===
        header = tk.Frame(parent, bg="#1c1f26")
        header.pack(fill="x", padx=12, pady=(8, 4))

        self._tour_step_lbl = tk.Label(
            header,
            text="",
            font=("Segoe UI", 13, "bold"),
            fg="#16a085", bg="#1c1f26",
        )
        self._tour_step_lbl.pack(side="left")

        nav_frame = tk.Frame(header, bg="#1c1f26")
        nav_frame.pack(side="right")
        self._tour_btn_prev = ttk.Button(
            nav_frame, text=i18n.t("dx_prev"),
            command=lambda: self._tour_goto(self._tour_current - 1))
        self._tour_btn_prev.pack(side="left", padx=2)
        self._tour_btn_next = ttk.Button(
            nav_frame, text=i18n.t("dx_next"),
            command=lambda: self._tour_goto(self._tour_current + 1))
        self._tour_btn_next.pack(side="left", padx=2)

        # === Barra de pasos (5 mini-botones para saltar) ===
        steps_bar = tk.Frame(parent, bg="#0e1116", height=42)
        steps_bar.pack(fill="x", padx=12, pady=(0, 6))
        steps_bar.pack_propagate(False)
        self._tour_step_btns: list[tk.Button] = []
        for i, step in enumerate(TOUR_STEPS):
            btn = tk.Button(
                steps_bar,
                text=f"  {step['num']}  ",
                font=("Segoe UI", 11, "bold"),
                fg="#ecf0f1", bg="#262a32",
                activeforeground="white", activebackground="#16a085",
                bd=0, relief="flat", cursor="hand2", padx=8,
                command=lambda i=i: self._tour_goto(i),
            )
            btn.pack(side="left", padx=4, pady=6)
            self._tour_step_btns.append(btn)
            # label corto al lado
            lbl = tk.Label(
                steps_bar,
                text=step["title"].split(" — ")[0],
                font=("Segoe UI", 9),
                fg="#95a5a6", bg="#0e1116",
            )
            lbl.pack(side="left", padx=(0, 12))

        # === Cuerpo: izquierda imagen, derecha texto ===
        body = tk.Frame(parent, bg="#1c1f26")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # IZQUIERDA: canvas con imagen recortada
        img_col = tk.Frame(body, bg="#0e1116", bd=1, relief="solid",
                            highlightbackground="#34495e",
                            highlightthickness=1)
        img_col.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self._tour_canvas = tk.Canvas(img_col, bg="#0e1116",
                                       highlightthickness=0)
        self._tour_canvas.pack(fill="both", expand=True)
        self._tour_canvas.bind("<Configure>",
                                lambda e: self._tour_render_image())

        # DERECHA: descripción + bullets
        text_col = tk.Frame(body, bg="#1c1f26", width=420)
        text_col.pack(side="right", fill="y", padx=(0, 0))
        text_col.pack_propagate(False)

        self._tour_desc_lbl = tk.Label(
            text_col,
            text="",
            font=("Segoe UI", 10),
            fg="#ecf0f1", bg="#1c1f26",
            wraplength=400, justify="left", anchor="nw",
        )
        self._tour_desc_lbl.pack(fill="x", pady=(0, 10))

        self._tech_lbl = tk.Label(text_col, text=i18n.t("dx_technical"),
                 font=("Segoe UI", 10, "bold"),
                 fg="#85c1e9", bg="#1c1f26", anchor="w")
        self._tech_lbl.pack(fill="x", pady=(4, 4))

        self._tour_details_frame = tk.Frame(text_col, bg="#1c1f26")
        self._tour_details_frame.pack(fill="both", expand=True)

        # Aplicar estado inicial
        self.after(150, self._tour_load_image_and_render)

    def _tour_load_image_and_render(self):
        """Buscar la imagen en ASSETS_DIR y cargarla en self._tour_pil_image."""
        if not _PIL_OK:
            self._tour_draw_placeholder(
                "Pillow (PIL) no instalado.\npip install Pillow"
            )
            return
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        path = None
        for name in DEFAULT_IMAGE_NAMES:
            p = ASSETS_DIR / name
            if p.exists():
                path = p
                break
        if path is None:
            for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
                files = sorted(ASSETS_DIR.glob(ext))
                if files:
                    path = max(files, key=lambda p: p.stat().st_mtime)
                    break
        if path is None:
            self._tour_draw_placeholder(
                "📭  No se encontró ninguna imagen del diagrama.\n\n"
                "Genera la imagen con el prompt de la pestaña '🎨 Prompt para ChatGPT' "
                f"y guárdala en:\n{ASSETS_DIR}\n\n"
                "O ve a la pestaña '🖼️ Diagrama visual' y usa el botón "
                "'📂 Cargar imagen...'"
            )
            return
        try:
            self._tour_pil_image = Image.open(str(path))  # type: ignore
            self._tour_goto(0)
        except Exception as e:
            self._tour_draw_placeholder(f"❌ Error abriendo {path.name}:\n{e}")

    def _tour_goto(self, step_idx: int):
        """Navega al paso step_idx (0..4)."""
        step_idx = max(0, min(len(TOUR_STEPS) - 1, step_idx))
        self._tour_current = step_idx
        step = TOUR_STEPS[step_idx]
        # Actualizar header
        self._tour_step_lbl.configure(
            text=f"Paso {step['num']} — {step['title']}")
        # Actualizar nav buttons
        self._tour_btn_prev.configure(
            state="normal" if step_idx > 0 else "disabled")
        self._tour_btn_next.configure(
            state="normal" if step_idx < len(TOUR_STEPS) - 1 else "disabled")
        # Highlight step button
        for i, btn in enumerate(self._tour_step_btns):
            if i == step_idx:
                btn.configure(bg="#16a085", fg="white")
            else:
                btn.configure(bg="#262a32", fg="#ecf0f1")
        # Descripcion
        self._tour_desc_lbl.configure(text=step["description"])
        # Detalles tecnicos
        for w in self._tour_details_frame.winfo_children():
            w.destroy()
        for detail in step["tech_details"]:
            tk.Label(self._tour_details_frame,
                     text=f"  • {detail}",
                     font=("Segoe UI", 9),
                     fg="#bdc3c7", bg="#1c1f26",
                     wraplength=400, justify="left",
                     anchor="w").pack(fill="x", padx=4, pady=2)
        # Re-render imagen recortada
        self._tour_render_image()

    def _tour_render_image(self):
        """Recorta la imagen segun el y_range del paso actual y la dibuja."""
        if not _PIL_OK or self._tour_pil_image is None:
            return
        self._tour_canvas.delete("all")
        self._tour_canvas.update_idletasks()
        cw = max(200, self._tour_canvas.winfo_width())
        ch = max(200, self._tour_canvas.winfo_height())
        iw, ih = self._tour_pil_image.size  # type: ignore
        y_start_pct, y_end_pct = TOUR_STEPS[self._tour_current]["y_range"]
        y0 = int(ih * y_start_pct)
        y1 = int(ih * y_end_pct)
        # Recortar (left, upper, right, lower)
        try:
            crop = self._tour_pil_image.crop((0, y0, iw, y1))  # type: ignore
        except Exception:
            return
        cw_eff = max(1, cw - 20)
        ch_eff = max(1, ch - 20)
        cw_img, ch_img = crop.size
        scale = min(cw_eff / cw_img, ch_eff / ch_img)
        nw = max(1, int(cw_img * scale))
        nh = max(1, int(ch_img * scale))
        try:
            resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)  # type: ignore
        except AttributeError:
            resized = crop.resize((nw, nh), Image.LANCZOS)  # type: ignore
        self._tour_tk_image = ImageTk.PhotoImage(resized)  # type: ignore
        # Centrar
        x = (cw - nw) // 2
        y = (ch - nh) // 2
        self._tour_canvas.create_image(x, y, anchor="nw",
                                        image=self._tour_tk_image)

    def _tour_draw_placeholder(self, msg: str):
        self._tour_canvas.delete("all")
        self._tour_canvas.update_idletasks()
        cw = max(200, self._tour_canvas.winfo_width())
        ch = max(200, self._tour_canvas.winfo_height())
        self._tour_canvas.create_text(
            cw // 2, ch // 2,
            text=msg, fill="#bdc3c7",
            font=("Segoe UI", 10), justify="center",
            width=max(300, cw - 60))

    def _build_visual_section(self, parent):
        header = tk.Frame(parent, bg="#1c1f26")
        header.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(header,
                 text=_t("dx_visual_title", "🖼️  Diagrama visual del pipeline"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        ttk.Button(header,
                   text=_t("dx_visual_btn_load", "📂 Cargar imagen..."),
                   command=self._load_image_dialog).pack(side="right", padx=(4, 0))
        ttk.Button(header,
                   text=_t("dx_visual_btn_open_ext", "🔍 Ver en grande"),
                   command=self._open_in_viewer).pack(side="right", padx=4)
        ttk.Button(header,
                   text=_t("dx_visual_btn_open_folder", "📁 Abrir carpeta"),
                   command=self._open_assets_folder).pack(side="right", padx=4)
        # Zoom controls
        ttk.Button(header, text="⊕", width=3,
                   command=lambda: self._zoom(1.25)).pack(side="right", padx=2)
        ttk.Button(header, text="⊖", width=3,
                   command=lambda: self._zoom(0.8)).pack(side="right", padx=2)
        self._fit_btn = ttk.Button(header, text=i18n.t("dx_adjust"), width=10,
                   command=self._fit_to_window)
        self._fit_btn.pack(side="right", padx=2)
        # zoom factor (1.0 = ajuste a ventana)
        self._zoom_factor = 1.0

        # Banner de ayuda
        help_frame = tk.Frame(parent, bg="#1c1f26")
        help_frame.pack(fill="x", padx=12, pady=(0, 6))
        self._help_lbl = tk.Label(
            help_frame,
            text=_t(
                "dx_visual_help",
                "Carpeta donde el programa busca el diagrama:  "
                f"{ASSETS_DIR}\n"
                "Nombres detectados automáticamente: pipeline_diagram.png · "
                "conn_cure_pipeline.png · diagram.png"
            ),
            font=("Segoe UI", 9, "italic"),
            fg="#95a5a6", bg="#1c1f26",
            wraplength=1200, justify="left", anchor="w",
        )
        self._help_lbl.pack(fill="x")

        # Canvas para la imagen con scrollbars
        img_container = tk.Frame(parent, bg="#0e1116", bd=1, relief="solid",
                                  highlightbackground="#34495e",
                                  highlightthickness=1)
        img_container.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self._canvas = tk.Canvas(img_container, bg="#0e1116",
                                  highlightthickness=0)
        vsb = ttk.Scrollbar(img_container, orient="vertical",
                             command=self._canvas.yview)
        hsb = ttk.Scrollbar(img_container, orient="horizontal",
                             command=self._canvas.xview)
        self._canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self._canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        img_container.rowconfigure(0, weight=1)
        img_container.columnconfigure(0, weight=1)

        self._current_image_path: Path | None = None
        self._tk_image: tk.PhotoImage | None = None
        self._pil_image = None  # type: ignore

        # Re-escalar al cambiar tamaño
        self._canvas.bind("<Configure>", lambda e: self._rerender_image())

        # Detectar imagen automaticamente al inicio
        self.after(120, self._auto_detect_image)

    def _auto_detect_image(self):
        """Busca un diagrama en ASSETS_DIR y lo carga si existe."""
        if not _PIL_OK:
            self._draw_placeholder(
                _t("dx_visual_no_pil",
                   "Pillow (PIL) no instalado. Para ver imágenes ejecuta:\n"
                   "pip install Pillow")
            )
            return
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        for name in DEFAULT_IMAGE_NAMES:
            p = ASSETS_DIR / name
            if p.exists():
                self._load_image_from_path(p)
                return
        # Tambien buscar cualquier .png/.jpg en la carpeta
        for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
            files = sorted(ASSETS_DIR.glob(ext))
            if files:
                # tomar el más reciente
                latest = max(files, key=lambda p: p.stat().st_mtime)
                self._load_image_from_path(latest)
                return
        # Nada encontrado
        self._draw_placeholder(
            _t("dx_visual_placeholder",
               "📭 No se encontró ningún diagrama todavía.\n\n"
               "👉 Cómo agregarlo:\n"
               "   1. Genera la imagen con ChatGPT/DALL-E o Midjourney\n"
               "      (pestaña anterior: 🎨 Prompt para ChatGPT)\n"
               "   2. Guarda el PNG/JPG en:\n"
               f"      {ASSETS_DIR}\n"
               "   3. O usa el botón '📂 Cargar imagen...' arriba\n\n"
               "   La imagen se mostrará automáticamente la próxima vez "
               "que abras esta pestaña.")
        )

    def _load_image_dialog(self):
        path = filedialog.askopenfilename(
            title=_t("dx_visual_dialog_title", "Selecciona el diagrama del pipeline"),
            initialdir=str(ASSETS_DIR),
            filetypes=[
                ("Imagen", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"),
                ("Todos", "*.*"),
            ],
        )
        if not path:
            return
        # Copiar a ASSETS_DIR con nombre default si está fuera
        src = Path(path)
        if src.parent != ASSETS_DIR:
            dest = ASSETS_DIR / "pipeline_diagram.png"
            try:
                import shutil
                shutil.copy2(src, dest)
                src = dest
                messagebox.showinfo(
                    _t("dx_visual_copied_title", "Copiado"),
                    _t("dx_visual_copied_msg",
                       f"Imagen copiada a:\n{dest}\n\nDe ahora en adelante "
                       "se cargará automáticamente.")
                )
            except Exception as e:
                messagebox.showerror(i18n.t("ui_err_copy"), str(e))
                return
        self._load_image_from_path(src)

    def _load_image_from_path(self, path: Path):
        if not _PIL_OK:
            self._draw_placeholder(
                _t("dx_visual_no_pil",
                   "Pillow (PIL) no instalado. pip install Pillow")
            )
            return
        try:
            self._pil_image = Image.open(str(path))  # type: ignore
            self._current_image_path = path
            self._zoom_factor = 1.0  # reset zoom al cargar
            # Render inmediato + un re-render diferido para cuando el layout
            # haya terminado (winfo_width tarda en estabilizarse).
            self._rerender_image()
            self.after(80, self._rerender_image)
            self.after(300, self._rerender_image)
        except Exception as e:
            self._draw_placeholder(f"❌ Error abriendo {path.name}:\n{e}")

    def _rerender_image(self):
        """Re-escalar la imagen al tamaño del canvas + zoom factor.

        Estrategia:
          - zoom_factor = 1.0 → fit to window (lo más grande posible que entre)
          - zoom_factor > 1.0 → zoom in (puede que necesite scroll)
          - zoom_factor < 1.0 → zoom out
        Sin cap arbitrario: PERMITE upscale (la imagen llena el espacio).
        """
        if not _PIL_OK or self._pil_image is None:
            return
        self._canvas.delete("all")
        # Forzar layout actualizado para tener winfo_width real
        self._canvas.update_idletasks()
        cw = max(200, self._canvas.winfo_width())
        ch = max(200, self._canvas.winfo_height())
        iw, ih = self._pil_image.size  # type: ignore
        # Fit-to-window base scale (sin cap)
        base_scale = min(cw / iw, ch / ih)
        # Aplicar zoom factor del usuario
        scale = base_scale * self._zoom_factor
        nw = max(1, int(iw * scale))
        nh = max(1, int(ih * scale))
        try:
            resized = self._pil_image.resize((nw, nh), Image.Resampling.LANCZOS)  # type: ignore
        except AttributeError:
            resized = self._pil_image.resize((nw, nh), Image.LANCZOS)  # type: ignore
        self._tk_image = ImageTk.PhotoImage(resized)  # type: ignore
        # Scroll region: si la imagen es más grande que el canvas, permitir scroll
        scroll_w = max(nw, cw)
        scroll_h = max(nh, ch)
        self._canvas.configure(scrollregion=(0, 0, scroll_w, scroll_h))
        # Centrar
        x = max(0, (scroll_w - nw) // 2)
        y = max(0, (scroll_h - nh) // 2)
        self._canvas.create_image(x, y, anchor="nw", image=self._tk_image)
        # Etiqueta abajo con nombre del archivo + zoom info
        zoom_pct = int(scale * 100)
        info = (f"📄 {self._current_image_path.name if self._current_image_path else ''}  "
                f"·  {iw}×{ih} px  ·  zoom {zoom_pct}%")
        self._canvas.create_text(
            scroll_w // 2, scroll_h - 10,
            text=info,
            fill="#bdc3c7",
            font=("Segoe UI", 9, "italic"),
        )

    def _zoom(self, factor: float):
        """Aplica zoom multiplicativo."""
        self._zoom_factor = max(0.1, min(8.0, self._zoom_factor * factor))
        self._rerender_image()

    def _fit_to_window(self):
        """Vuelve al ajuste de ventana (zoom_factor = 1.0)."""
        self._zoom_factor = 1.0
        self._rerender_image()

    def _draw_placeholder(self, text: str):
        self._canvas.delete("all")
        cw = max(100, self._canvas.winfo_width())
        ch = max(100, self._canvas.winfo_height())
        self._canvas.create_text(
            cw // 2, ch // 2,
            text=text,
            fill="#bdc3c7",
            font=("Segoe UI", 10),
            justify="center",
            width=max(300, cw - 40),
        )

    def _open_in_viewer(self):
        if self._current_image_path is None or not self._current_image_path.exists():
            messagebox.showinfo(
                _t("dx_visual_no_image_title", "Sin imagen"),
                _t("dx_visual_no_image_msg",
                   "Primero carga una imagen del diagrama.")
            )
            return
        try:
            if sys.platform == "win32":
                os.startfile(str(self._current_image_path))  # type: ignore
            elif sys.platform == "darwin":
                subprocess.run(["open", str(self._current_image_path)])
            else:
                subprocess.run(["xdg-open", str(self._current_image_path)])
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), str(e))

    def _open_assets_folder(self):
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(str(ASSETS_DIR))  # type: ignore
            elif sys.platform == "darwin":
                subprocess.run(["open", str(ASSETS_DIR)])
            else:
                subprocess.run(["xdg-open", str(ASSETS_DIR)])
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), str(e))

    def _copy_prompt(self):
        try:
            content = self._prompt_text.get("1.0", "end").strip()
            self.clipboard_clear()
            self.clipboard_append(content)
            self.update()  # asegurar que quede en clipboard tras cerrar app
            messagebox.showinfo(
                _t("dx_prompt_copied_title", "Copiado"),
                _t("dx_prompt_copied_msg",
                   "Prompt copiado al portapapeles.\n\n"
                   "Pégalo en ChatGPT con DALL-E activado, "
                   "o en Midjourney / Stable Diffusion.")
            )
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), str(e))

    def apply_lang(self):
        for attr, key in (("_tour_btn_prev", "dx_prev"), ("_tour_btn_next", "dx_next"),
                          ("_tech_lbl", "dx_technical"), ("_fit_btn", "dx_adjust")):
            w = getattr(self, attr, None)
            if w is not None:
                try:
                    w.configure(text=i18n.t(key))
                except Exception:
                    pass

    def select_tab(self, label_or_index: int | str) -> None:
        self._sub_drawer.select_tab(label_or_index)
