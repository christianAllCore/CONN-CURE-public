"""
outreach_panel.py — Panel de Outreach: envío de emails con el blueprint CONN-CURE.

Lógica de activación:
  - Score < 30%  → Botón deshabilitado (insuficiente evidencia)
  - Score 30-49% → Habilitado con aviso naranja (hipótesis inicial)
  - Score >= 50% → Habilitado, indicador verde (evidencia sólida)
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import webbrowser, urllib.parse, re, json, shutil, threading, smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from email.mime.base      import MIMEBase
from email                import encoders
from pathlib import Path

import gui.theme as theme
import gui.i18n  as i18n


def _latest_file(folder: Path, pattern: str) -> Path | None:
    if not folder.exists():
        return None
    files = sorted(
        folder.glob(pattern),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def _ultimo_ciclo_completado(project_dir: Path) -> int:
    sesiones = project_dir / "results" / "sesiones"
    ciclos = []
    if sesiones.exists():
        for p in sesiones.glob("estado_ciclo_*.json"):
            m = re.search(r"estado_ciclo_(\d+)\.json$", p.name)
            if m:
                ciclos.append(int(m.group(1)))
    if ciclos:
        return max(ciclos)

    estado = project_dir / "results" / "estado_global.json"
    if estado.exists():
        try:
            data = json.loads(estado.read_text(encoding="utf-8"))
            ciclo = int(data.get("ciclo_actual") or data.get("total_ciclos_completados") or 0)
            if ciclo > 0:
                return ciclo
        except Exception:
            pass
    return 1


def _regenerar_blueprint_local(project_dir: Path) -> Path:
    import sys
    if str(project_dir) not in sys.path:
        sys.path.insert(0, str(project_dir))
    ciclo = _ultimo_ciclo_completado(project_dir)
    try:
        from tools.safety_auditor import auditar_seguridad
        auditar_seguridad(ciclo)
    except Exception as e:
        print(f"[Outreach] Auditoria seguridad fallo: {e}")
    try:
        from modules.blueprint_scorer import calcular_score_global
        calcular_score_global(ciclo)
    except Exception as e:
        print(f"[Outreach] Recalculo score fallo: {e}")
    from tools.blueprint_generator import guardar_blueprint
    return guardar_blueprint(ciclo=ciclo)

SCORE_UMBRAL = 30.0   # mínimo para habilitar envío

# ── Cuerpo de email por defecto (inglés) ─────────────────────────────────────
# Variables dinámicas disponibles:
#   {name}       — nombre del destinatario
#   {cycles}     — ciclos completados (de INVESTIGACION_MEMORIA.md)
#   {findings}   — hallazgos acumulados (de INVESTIGACION_MEMORIA.md)
#   {email_from} — email del remitente (de .env EMAIL_REMITENTE)
_BODY_DEFAULT_EN = """\
Dear {name},

My name is Christian Alejandro Zamora Flores, M.Sc. I am a Conn's Syndrome \
patient from Ecuador, a member of the Hyperaldosteronism & Conn's Disease \
community (hyperaldosteronism.groups.io, led by Dr. Clarence Grim), and a \
software and AI developer. I write to you with scientific hope — as a patient \
who has invested over a year of intensive work in this project.

I was diagnosed with Conn's Syndrome. Like many patients outside major medical \
centres, adrenal vein sampling (AVS) — the gold standard for lateralisation — \
is not reliably accessible where I live, and surgical cure cannot be guaranteed \
even when AVS is available, given its known margin of error. This reality, shared \
by many patients globally, led me to ask: is a non-surgical treatment \
scientifically feasible?

To answer that, I built a 15-agent AI research system and completed {cycles} full \
research cycles, accumulating {findings} documented findings. I am not a biologist \
— but the results I believe deserve expert review:

  • AMBER epitope dossier: two strict computational candidates; one candidate remains SIN_DATOS pending BLAST
  • CYP11B2 is treated as a conditioned biology/pharmacology target, not a locked vaccine antigen
  • Baxdrostat is included only as an active comparator / bridge context
  • Pembrolizumab is included only as an immuno-oncology analogy, not as a treatment recommendation
  • The immediate need is independent safety review, HLA binding validation, and CYP11B1/cortisol cross-reactivity review{md_bullet_en}

I share this with the hope that a non-surgical path would reach the millions of \
patients for whom AVS is inaccessible or inconclusive, and for whom surgery \
remains uncertain.

The computational dossier remains AMBER and is not a synthesis-ready package, \
clinical protocol, or treatment recommendation. I would be genuinely grateful for \
expert feedback on plausibility, missing safety risks, and what validation would \
be required before any public disclosure or IP decision.

Respectfully,
{signature_en}
"""

_BODY_DEFAULT_ES = """\
Estimado/a {name},

Mi nombre es Christian Alejandro Zamora Flores, Mgs. Soy paciente con Síndrome \
de Conn, resido en Ecuador, soy miembro de la comunidad Hyperaldosteronism & \
Conn's Disease (hyperaldosteronism.groups.io, liderada por el Dr. Clarence Grim), \
y trabajo como desarrollador de software e inteligencia artificial. Le escribo \
con esperanza científica — como paciente que ha invertido más de un año de trabajo \
intensivo en este proyecto.

Me diagnosticaron Síndrome de Conn. Como muchos pacientes fuera de grandes centros \
médicos, el muestreo de vena adrenal (AVS) — el estándar de oro para la \
lateralización — no es accesible de forma confiable donde vivo, y la cura \
quirúrgica no puede garantizarse incluso cuando el AVS está disponible, dado su \
margen de error conocido. Esta realidad, compartida por millones de pacientes en \
el mundo, me llevó a formularme una pregunta: ¿es científicamente factible un \
tratamiento no quirúrgico?

Para responderla, construí un sistema de investigación con IA de 15 agentes \
especializados y completé {cycles} ciclos completos de investigación, acumulando \
{findings} hallazgos documentados. No soy biólogo — pero los resultados creo que \
merecen revisión experta:

  • Dossier AMBER de epitopos: dos candidatos computacionales estrictos; un candidato sigue SIN_DATOS pendiente de BLAST
  • CYP11B2 se trata como diana biologica/farmacologica condicionada, no como antigeno vacunal cerrado
  • Baxdrostat aparece solo como comparador activo / contexto puente
  • Pembrolizumab aparece solo como analogia de inmuno-oncologia, no como recomendacion terapeutica
  • La necesidad inmediata es revision experta de seguridad, validacion de union HLA y riesgo CYP11B1/cortisol{md_bullet_es}

Comparto esto con la esperanza de que un camino no quirúrgico alcanzaría a los \
millones de pacientes para quienes el AVS es inaccesible o inconcluyente, y para \
quienes la cirugía sigue siendo incierta.

El dossier computacional sigue en estado AMBER y no es un paquete listo para \
sintesis, protocolo clinico ni recomendacion terapeutica. Agradeceria enormemente \
comentarios expertos sobre plausibilidad, riesgos de seguridad faltantes y que \
validacion haria falta antes de cualquier divulgacion publica o decision de IP.

El dossier incluye:
  - estado del gate AMBER y candidatos bloqueados
  - justificacion biologica y literatura de soporte
  - panorama de ensayos clinicos como contexto competitivo
  - plan de validacion preclinica independiente

Atentamente,
{signature_es}

P.D. ClinicalTrials.gov no muestra ensayos activos con vacunas ARNm para APA — \
campo completamente abierto.
"""

# ── Destinatarios predeterminados (todos los generados por el sistema) ────────
_DEFAULTS = [
    {
        "priority": 1,
        "name":        "Dr. Celso E. Gomez-Sanchez, MD",
        "institution": "University of Mississippi Medical Center — Endocrinology",
        "email":       "cgomez@umc.edu",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 2,
        "name":        "Dr. Kazutaka Nanba, MD, PhD",
        "institution": "University of Michigan — Metabolism, Endocrinology & Diabetes",
        "email":       "knanba@med.umich.edu",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 3,
        "name":        "Dr. Michael Stowasser, MBBS, PhD",
        "institution": "University of Queensland — Endocrine Hypertension Research Centre",
        "email":       "m.stowasser@uq.edu.au",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 4,
        "name":        "Dr. William F. Young Jr., MD, MSc",
        "institution": "Mayo Clinic — Endocrinology, Diabetes, Metabolism & Nutrition",
        "email":       "young.william@mayo.edu",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 5,
        "name":        "Prof. Morris Brown, MD, FMedSci",
        "institution": "Queen Mary University of London — William Harvey Research Institute",
        "email":       "m.j.brown@qmul.ac.uk",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 6,
        "name":        "Prof. Tracy Ann Williams, PhD",
        "institution": "Ludwig Maximilian University Munich — Medizinische Klinik IV",
        "email":       "tracy.williams@med.uni-muenchen.de",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 7,
        "name":        "Dr. Catherine J. Wu, MD",
        "institution": "Dana-Farber Cancer Institute / Harvard Medical School",
        "email":       "catherine_wu@dfci.harvard.edu",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 8,
        "name":        "Dr. Patrick A. Ott, MD, PhD",
        "institution": "Dana-Farber Cancer Institute — Melanoma Disease Center",
        "email":       "patrick_ott@dfci.harvard.edu",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 9,
        "name":        "Prof. Ugur Sahin, MD",
        "institution": "BioNTech / Johannes Gutenberg University Mainz",
        "email":       "u.sahin@biontech.de",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 10,
        "name":        "Dr. Annet Kirabo, DVM, MSc, PhD",
        "institution": "Vanderbilt University Medical Center — Clinical Pharmacology",
        "email":       "annet.kirabo@vumc.org",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 11,
        "name":        "Prof. David R. Liu, PhD",
        "institution": "Broad Institute / Harvard University — Howard Hughes Medical Institute",
        "email":       "drliu@broadinstitute.org",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 12,
        "name":        "Dr. Paolo Mulatero",
        "institution": "Università di Torino — Ipertensione Arteriosa",
        "email":       "paolo.mulatero@unito.it",
        "lang":        "EN",
        "sent":        False,
    },
    {
        "priority": 13,
        "name":        "Hyperaldosteronism Research Group (Dr. Grim et al.)",
        "institution": "groups.io — Lista de investigadores",
        "email":       "main@hyperaldosteronism.groups.io",
        "lang":        "EN",
        "sent":        False,
    },
]


class OutreachPanel(ttk.Frame):

    def __init__(self, parent, cfg_mgr, project_dir: Path):
        super().__init__(parent)
        self.cfg_mgr     = cfg_mgr
        self.project_dir = project_dir
        self._score         = 0.0
        self._recipients    = []   # lista de dicts (copia editable)
        self._checks        = {}   # iid → tk.BooleanVar
        self._outreach_data = {}   # email → {subject, body} del archivo md
        self._state_file = project_dir / "results" / "outreach_state.json"

        self._build_ui()
        self.actualizar()
        theme.on_change(self._apply_theme)
        i18n.on_change(self._apply_lang)

    # ── Construcción UI ───────────────────────────────────────────────────────

    def _build_ui(self):
        t = theme.get()
        self.configure(style="TFrame")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # ── Fila 0: banner de estado ─────────────────────────────────────────
        self._banner = tk.Frame(self, bg="#1b5e20", height=40)
        self._banner.grid(row=0, column=0, sticky="ew", padx=6, pady=(6, 0))
        self._banner.pack_propagate(False)
        self._lbl_banner = tk.Label(
            self._banner, text="",
            font=("Arial", 10, "bold"), bg="#1b5e20", fg="white")
        self._lbl_banner.pack(expand=True)

        # ── Fila 1: adjuntos ─────────────────────────────────────────────────
        self._adj_frame_lf = tk.LabelFrame(self, text=i18n.t("out_attachments"),
                                  font=("Arial", 9, "bold"),
                                  bg=t["BG_MAIN"], fg=t["FG_MAIN"],
                                  relief="flat", bd=1)
        self._adj_frame_lf.grid(row=1, column=0, sticky="ew", padx=6, pady=4)

        self._lbl_blueprint = tk.Label(
            self._adj_frame_lf, text=i18n.t("or_blueprint_dash"),
            font=("Consolas", 8), bg=t["BG_MAIN"], fg=t["FG_MUTED"],
            anchor="w", cursor="hand2")
        self._lbl_blueprint.pack(fill="x", padx=8, pady=2)
        self._lbl_blueprint.bind("<Button-1>", self._open_blueprint)

        bp_btn_row = tk.Frame(self._adj_frame_lf, bg=t["BG_MAIN"])
        bp_btn_row.pack(fill="x", padx=8, pady=(0, 3))
        self._btn_regen_blueprint = tk.Button(
            bp_btn_row,
            text=i18n.t("out_regen_blueprint"),
            font=("Arial", 8),
            bg="#1565c0", fg="white",
            activebackground="#1976d2", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=3,
            command=self._regenerar_blueprint)
        self._btn_regen_blueprint.pack(side="left")
        self._lbl_blueprint_status = tk.Label(
            bp_btn_row, text="", font=("Arial", 8),
            bg=t["BG_MAIN"], fg=t["FG_MUTED"], anchor="w")
        self._lbl_blueprint_status.pack(side="left", padx=8)

        self._lbl_ndas = tk.Label(
            self._adj_frame_lf, text=i18n.t("or_ndas_dash"),
            font=("Consolas", 8), bg=t["BG_MAIN"], fg=t["FG_MUTED"], anchor="w")
        self._lbl_ndas.pack(fill="x", padx=8, pady=(0, 4))

        self._lbl_attach_note = tk.Label(self._adj_frame_lf,
                 text=i18n.t("out_attach_auto"),
                 font=("Arial", 7), bg=t["BG_MAIN"], fg="#388e3c",
                 anchor="w")
        self._lbl_attach_note.pack(fill="x", padx=8, pady=(0, 4))

        # ── Fila 2: lista de destinatarios ───────────────────────────────────
        self._list_frame_lf = tk.LabelFrame(self, text=i18n.t("out_recipients_lbl"),
                                   font=("Arial", 9, "bold"),
                                   bg=t["BG_MAIN"], fg=t["FG_MAIN"],
                                   relief="flat", bd=1)
        self._list_frame_lf.grid(row=2, column=0, sticky="nsew", padx=6, pady=2)
        self._list_frame_lf.columnconfigure(0, weight=1)
        self._list_frame_lf.rowconfigure(0, weight=1)

        cols = ("sel", "prio", "nombre", "email", "lang", "estado")
        self._tree = ttk.Treeview(
            self._list_frame_lf, columns=cols, show="headings",
            selectmode="browse", height=8)

        self._tree.heading("sel",    text="✓")
        self._tree.heading("prio",   text="#")
        self._tree.heading("nombre", text=i18n.t("out_col_name"))
        self._tree.heading("email",  text=i18n.t("or_col_email"))
        self._tree.heading("lang",   text=i18n.t("out_col_lang"))
        self._tree.heading("estado", text=i18n.t("out_col_status"))

        self._tree.column("sel",    width=30,  minwidth=30,  stretch=False)
        self._tree.column("prio",   width=30,  minwidth=30,  stretch=False)
        self._tree.column("nombre", width=280, minwidth=180)
        self._tree.column("email",  width=220, minwidth=150)
        self._tree.column("lang",   width=60,  minwidth=50,  stretch=False)
        self._tree.column("estado", width=90,  minwidth=80,  stretch=False)

        vsb = ttk.Scrollbar(self._list_frame_lf, orient="vertical",
                            command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        self._tree.bind("<Double-1>", self._on_double_click)
        self._tree.bind("<space>",    self._toggle_sel)

        # Botones de gestión de lista
        btn_row = tk.Frame(self._list_frame_lf, bg=t["BG_MAIN"])
        btn_row.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)

        _btn = lambda parent, text, cmd, bg="#37474f": tk.Button(
            parent, text=text, command=cmd,
            font=("Arial", 8), bg=bg, fg="white",
            relief="flat", cursor="hand2", padx=8, pady=3)

        self._btn_add    = _btn(btn_row, i18n.t("out_add"),      self._agregar)
        self._btn_edit   = _btn(btn_row, i18n.t("out_edit"),     self._editar)
        self._btn_del    = _btn(btn_row, i18n.t("out_delete"),   self._eliminar, "#b71c1c")
        self._btn_selall = _btn(btn_row, i18n.t("out_sel_all"),  self._sel_todos)
        self._btn_desel  = _btn(btn_row, i18n.t("out_desel_all"),self._desel_todos)
        self._btn_add.pack(side="left", padx=4)
        self._btn_edit.pack(side="left", padx=4)
        self._btn_del.pack(side="left", padx=4)
        self._btn_selall.pack(side="left", padx=4)
        self._btn_desel.pack(side="left", padx=4)

        # ── Fila 3: área de preview del email ────────────────────────────────
        self._prev_frame_lf = tk.LabelFrame(self, text=i18n.t("out_preview_lbl"),
                                   font=("Arial", 9, "bold"),
                                   bg=t["BG_MAIN"], fg=t["FG_MAIN"],
                                   relief="flat", bd=1)
        self._prev_frame_lf.grid(row=3, column=0, sticky="ew", padx=6, pady=2)
        self._prev_frame_lf.columnconfigure(0, weight=1)

        # Fila de controles del preview
        prev_ctrl = tk.Frame(self._prev_frame_lf, bg=t["BG_MAIN"])
        prev_ctrl.pack(fill="x", padx=4, pady=(4, 0))
        self._lbl_prev_hint = tk.Label(prev_ctrl, text=i18n.t("out_preview_hint"),
                 font=("Arial", 8), bg=t["BG_MAIN"], fg=t["FG_MUTED"])
        self._lbl_prev_hint.pack(side="left", padx=4)
        self._btn_es_preview = tk.Button(
            prev_ctrl, text=i18n.t("out_view_es"),
            font=("Arial", 8), relief="flat", padx=6, pady=2, cursor="hand2",
            bg=t["BG_CTRL"], fg=t["FG_MAIN"],
            command=self._toggle_preview_lang)
        self._btn_es_preview.pack(side="right", padx=4)
        self._preview_lang = "EN"   # estado: EN o ES

        self._preview_text = tk.Text(
            self._prev_frame_lf, font=("Consolas", 8), height=8,
            bg="#1e2a1e", fg="#c8e6c9",   # fondo oscuro verde — visible en ambos temas
            relief="flat", wrap="word", padx=8, pady=6, state="disabled")
        self._preview_text.pack(fill="both", expand=True, padx=4, pady=(2, 4))

        self._tree.bind("<<TreeviewSelect>>", self._on_select)

        # ── Fila 4: botones de envío ─────────────────────────────────────────
        send_frame = tk.Frame(self, bg=t["BG_MAIN"])
        send_frame.grid(row=4, column=0, sticky="ew", padx=6, pady=8)

        self._lbl_send_hint = tk.Label(
            send_frame, text="",
            font=("Arial", 8), bg=t["BG_MAIN"], fg="#f57f17")
        self._lbl_send_hint.pack(side="left", padx=8)

        self._btn_send = tk.Button(
            send_frame,
            text=i18n.t("out_send_btn"),
            font=("Arial", 10, "bold"),
            bg="#1b5e20", fg="white",
            activebackground="#2e7d32", activeforeground="white",
            relief="flat", cursor="hand2", padx=16, pady=6,
            command=self._enviar_seleccionados,
            state="disabled")
        self._btn_send.pack(side="right", padx=8)

        self._btn_test = tk.Button(
            send_frame,
            text=i18n.t("out_test_btn"),
            font=("Arial", 9),
            bg="#1565c0", fg="white",
            activebackground="#1976d2", activeforeground="white",
            relief="flat", cursor="hand2", padx=12, pady=6,
            command=self._enviar_prueba)
        self._btn_test.pack(side="right", padx=4)

    # ── Datos ─────────────────────────────────────────────────────────────────

    def actualizar(self):
        history = self.cfg_mgr.leer_score_history()
        self._score = history[-1]["score_total"] if history else 0.0
        self._outreach_data = self._parsear_outreach_md()
        self._cargar_destinatarios()
        self._actualizar_adjuntos()
        self._actualizar_banner()
        self._poblar_tree()
        # Auto-seleccionar primer destinatario para que el preview no quede negro
        hijos = self._tree.get_children()
        if hijos:
            self._tree.selection_set(hijos[0])
            self._tree.focus(hijos[0])
            self._on_select()

    def _parsear_outreach_md(self) -> dict:
        """Lee emails_outreach.md y devuelve {email: {subject, body}} con los textos reales."""
        resultado = {}
        ruta = self.project_dir / "results" / "reportes" / "emails_outreach.md"
        if not ruta.exists():
            return resultado
        try:
            texto = ruta.read_text(encoding="utf-8")
        except Exception:
            return resultado

        # Dividir por secciones "## "
        secciones = re.split(r"\n## ", texto)
        for sec in secciones[1:]:
            lines = sec.strip().splitlines()
            # Email
            email_match = re.search(r"\*\*Para:\*\*\s*(\S+)", sec)
            if not email_match:
                continue
            email = email_match.group(1).strip()
            # Asunto
            asunto_match = re.search(r"\*\*Asunto:\*\*\s*(.+)", sec)
            asunto = asunto_match.group(1).strip() if asunto_match else ""
            # Cuerpo (entre ``` bloques)
            cuerpo_match = re.search(r"```\n(.*?)```", sec, re.DOTALL)
            cuerpo = cuerpo_match.group(1).strip() if cuerpo_match else ""
            if email:
                resultado[email] = {"subject": asunto, "body": cuerpo}
        return resultado

    def _cargar_destinatarios(self):
        saved = {}
        if self._state_file.exists():
            try:
                saved = json.loads(self._state_file.read_text(encoding="utf-8"))
            except Exception:
                pass

        base = list(_DEFAULTS)
        # Agregar extras guardados por el usuario
        extras = saved.get("extras", [])
        for e in extras:
            if not any(r["email"] == e["email"] for r in base):
                base.append(e)

        # Aplicar estados guardados (enviado, idioma, etc.)
        estados = saved.get("estados", {})
        for r in base:
            if r["email"] in estados:
                r.update(estados[r["email"]])

        self._recipients = base

    def _guardar_estado(self):
        emails_default = {r["email"] for r in _DEFAULTS}
        extras  = [r for r in self._recipients if r["email"] not in emails_default]
        estados = {r["email"]: {"sent": r.get("sent", False),
                                "lang": r.get("lang", "EN")}
                   for r in self._recipients}
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        self._state_file.write_text(
            json.dumps({"extras": extras, "estados": estados},
                       indent=2, ensure_ascii=False),
            encoding="utf-8")

    def _actualizar_adjuntos(self):
        # Blueprint HTML más reciente
        reportes = self.project_dir / "results" / "reportes"
        archivo = _latest_file(reportes, "CONN_CURE_Blueprint_*.html")
        if archivo:
            archivos = [archivo]
            self._blueprint_path = archivo
            self._lbl_blueprint.configure(
                text=f"📄 Blueprint: {archivos[0].name}  (doble clic para abrir)")
        else:
            self._blueprint_path = None
            self._lbl_blueprint.configure(text=i18n.t("or_blueprint_missing"))

        # NDAs
        ndas_dir = self.project_dir / "results" / "ip_protection" / "NDAs"
        n_ndas = len(list(ndas_dir.glob("*.txt"))) if ndas_dir.exists() else 0
        self._lbl_ndas.configure(
            text=f"📁 NDAs: {n_ndas} archivos en {ndas_dir}")

    def _actualizar_banner(self):
        s = self._score
        if i18n.is_english():
            if s < SCORE_UMBRAL:
                bg, txt = "#b71c1c", f"🔴  Score {s:.1f}% — Need ≥{SCORE_UMBRAL:.0f}% to send. Keep researching."
                self._btn_send.configure(state="disabled")
            elif s < 50:
                bg, txt = "#e65100", f"🟠  Score {s:.1f}% — Sendable as initial hypothesis. Recommended: include limitations."
                self._btn_send.configure(state="normal")
                self._lbl_send_hint.configure(text="Indicate this is preliminary computational evidence")
            else:
                bg, txt = "#1b5e20", f"🟢  Score {s:.1f}% — Solid evidence. Ready for formal outreach."
                self._btn_send.configure(state="normal")
                self._lbl_send_hint.configure(text="")
        else:
            if s < SCORE_UMBRAL:
                bg, txt = "#b71c1c", f"🔴  Score {s:.1f}% — Necesitas ≥{SCORE_UMBRAL:.0f}% para enviar. Continúa investigando."
                self._btn_send.configure(state="disabled")
            elif s < 50:
                bg, txt = "#e65100", f"🟠  Score {s:.1f}% — Puedes enviar como hipótesis inicial. Recomendado: incluir limitaciones."
                self._btn_send.configure(state="normal")
                self._lbl_send_hint.configure(text="Indica que es evidencia computacional preliminar")
            else:
                bg, txt = "#1b5e20", f"🟢  Score {s:.1f}% — Evidencia sólida. Listo para outreach formal."
                self._btn_send.configure(state="normal")
                self._lbl_send_hint.configure(text="")

        self._banner.configure(bg=bg)
        self._lbl_banner.configure(bg=bg, text=txt)

    def _poblar_tree(self):
        self._tree.delete(*self._tree.get_children())
        self._checks.clear()
        for r in self._recipients:
            estado = i18n.t("out_sent") if r.get("sent") else i18n.t("out_pending")
            iid = self._tree.insert("", "end", values=(
                "☑" if not r.get("sent") else "✓",
                r.get("priority", "—"),
                f"{r['name']}  ({r['institution']})",
                r["email"],
                r.get("lang", "EN"),
                estado,
            ))
            var = tk.BooleanVar(value=not r.get("sent", False))
            self._checks[iid] = var

    # ── Acciones de lista ─────────────────────────────────────────────────────

    def _toggle_sel(self, event=None):
        sel = self._tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid in self._checks:
            v = self._checks[iid]
            v.set(not v.get())
            tick = "☑" if v.get() else "☐"
            vals = list(self._tree.item(iid, "values"))
            vals[0] = tick
            self._tree.item(iid, values=vals)

    def _sel_todos(self):
        for iid, var in self._checks.items():
            var.set(True)
            vals = list(self._tree.item(iid, "values"))
            vals[0] = "☑"
            self._tree.item(iid, values=vals)

    def _desel_todos(self):
        for iid, var in self._checks.items():
            var.set(False)
            vals = list(self._tree.item(iid, "values"))
            vals[0] = "☐"
            self._tree.item(iid, values=vals)

    def _on_double_click(self, event):
        region = self._tree.identify("region", event.x, event.y)
        if region == "cell":
            col = self._tree.identify_column(event.x)
            if col == "#1":   # columna ✓
                self._toggle_sel()
            else:
                self._editar()

    def _on_select(self, event=None):
        sel = self._tree.selection()
        if not sel:
            return
        idx = self._tree.index(sel[0])
        if idx >= len(self._recipients):
            return
        self._preview_idx = idx
        self._refrescar_preview()

    def _refrescar_preview(self):
        if not hasattr(self, "_preview_idx"):
            return
        idx = self._preview_idx
        if idx >= len(self._recipients):
            return
        r = self._recipients[idx]

        # Cuerpo en idioma principal (EN por defecto)
        r_en = dict(r, lang="EN")
        r_es = dict(r, lang="ES")
        asunto_en = self._componer_asunto(r_en)
        cuerpo_en = self._componer_cuerpo(r_en)
        asunto_es = self._componer_asunto(r_es)
        cuerpo_es = self._componer_cuerpo(r_es)

        if self._preview_lang == "ES":
            contenido = (
                f"Para:   {r['email']}\n"
                f"Asunto: {asunto_es}\n"
                f"{'═'*55}\n"
                f"{cuerpo_es}\n\n"
                f"{'─'*55}\n"
                f"[ Versión EN inglés ]\n"
                f"Subject: {asunto_en}\n"
                f"{'─'*55}\n"
                f"{cuerpo_en}"
            )
        else:
            contenido = (
                f"Para:    {r['email']}\n"
                f"Subject: {asunto_en}\n"
                f"{'═'*55}\n"
                f"{cuerpo_en}\n\n"
                f"{'─'*55}\n"
                f"[ Traducción al ESPAÑOL ]\n"
                f"Asunto: {asunto_es}\n"
                f"{'─'*55}\n"
                f"{cuerpo_es}"
            )

        self._preview_text.configure(state="normal")
        self._preview_text.delete("1.0", "end")
        self._preview_text.insert("1.0", contenido)
        self._preview_text.configure(state="disabled")

    def _toggle_preview_lang(self):
        if self._preview_lang == "EN":
            self._preview_lang = "ES"
            self._btn_es_preview.configure(text=i18n.t("out_view_en"))
        else:
            self._preview_lang = "EN"
            self._btn_es_preview.configure(text=i18n.t("out_view_es"))
        self._refrescar_preview()

    def _agregar(self):
        dlg = _EditDialog(self, title=i18n.t("or_add_recipient"))
        self.wait_window(dlg)
        if dlg.result:
            dlg.result["priority"] = len(self._recipients) + 1
            dlg.result["sent"] = False
            self._recipients.append(dlg.result)
            self._guardar_estado()
            self._poblar_tree()

    def _editar(self):
        sel = self._tree.selection()
        if not sel:
            return
        idx = self._tree.index(sel[0])
        if idx >= len(self._recipients):
            return
        dlg = _EditDialog(self, title=i18n.t("or_edit_recipient"),
                          data=self._recipients[idx])
        self.wait_window(dlg)
        if dlg.result:
            self._recipients[idx].update(dlg.result)
            self._guardar_estado()
            self._poblar_tree()

    def _eliminar(self):
        sel = self._tree.selection()
        if not sel:
            return
        idx = self._tree.index(sel[0])
        nombre = self._recipients[idx]["name"]
        if messagebox.askyesno(i18n.t("out_del_confirm"), i18n.t("out_del_q").format(name=nombre)):
            self._recipients.pop(idx)
            self._guardar_estado()
            self._poblar_tree()

    # ── Envío ─────────────────────────────────────────────────────────────────

    def _leer_stats_sistema(self) -> dict:
        """Lee variables dinámicas desde INVESTIGACION_MEMORIA.md, .env y resultados Kaggle."""
        stats = {
            "cycles":     "22",
            "findings":   "618",
            "email_from": "ale.zam.flo@gmail.com",
            "phone":      "",
            "whatsapp":   "",
            "md_real":    False,
            "signature_en": "",
            "signature_es": "",
            "md_bullet_en": "",
            "md_bullet_es": "",
        }
        # Leer ciclos y hallazgos desde MEMORIA.md
        memoria = self.project_dir / "INVESTIGACION_MEMORIA.md"
        if not memoria.exists():
            memoria = self.project_dir / "multiagente_conn" / "INVESTIGACION_MEMORIA.md"
        if memoria.exists():
            texto = memoria.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"Ciclos completados[^:]*:\s*(\d+)", texto)
            if m: stats["cycles"] = m.group(1)
            m = re.search(r"Hallazgos acumulados[^:]*:\s*(\d+)", texto)
            if m: stats["findings"] = m.group(1)

        # MD real disponible? (resultados Kaggle)
        md_dir = self.project_dir / "results" / "md_real"
        if not md_dir.exists():
            md_dir = self.project_dir / "multiagente_conn" / "results" / "md_real"
        if md_dir.exists() and list(md_dir.glob("md_kaggle_*.json")):
            stats["md_real"] = True
            stats["md_bullet_en"] = (
                "\n  • Molecular dynamics validation: 100ns OpenMM (Kaggle GPU T4) "
                "confirmed binding stability for top candidates")
            stats["md_bullet_es"] = (
                "\n  • Validación por dinámica molecular: 100ns OpenMM (Kaggle GPU T4) "
                "confirmó estabilidad de unión de los mejores candidatos")

        # Email, teléfono, WhatsApp, ID SENESCYT desde .env y config.py
        env_data = {}
        try:
            env_data = self.cfg_mgr.leer_env()
            e = env_data.get("EMAIL_REMITENTE", "").strip()
            if e: stats["email_from"] = e
            stats["phone"]    = env_data.get("INVENTOR_TELEFONO", "").strip()
            stats["whatsapp"] = env_data.get("INVENTOR_WHATSAPP", "").strip()
        except Exception:
            pass

        # Intentar leer datos de identidad desde config.py
        senescyt = ""
        try:
            import sys
            sys.path.insert(0, str(self.project_dir / "multiagente_conn"))
            import config as _proj_cfg
            senescyt = getattr(_proj_cfg, "INVENTOR_ID", "") or ""
        except Exception:
            pass

        # Construir firmas dinámicas
        linkedin = "https://www.linkedin.com/in/christian-alejandro-zamora-flores-aaa95b94/"
        nombre   = "Christian Alejandro Zamora Flores"

        def _firma(idioma: str) -> str:
            if idioma == "ES":
                lineas = [
                    f"{nombre}, Mgs.",
                    f"Paciente con Síndrome de Conn | Desarrollador IA y software | Ecuador",
                    f"Email: {stats['email_from']}",
                ]
                if stats["phone"]:    lineas.append(f"Teléfono: {stats['phone']}")
                if stats["whatsapp"]: lineas.append(f"WhatsApp: {stats['whatsapp']}")
                lineas.append(f"LinkedIn: {linkedin}")
                if senescyt and "TRÁMITE" not in senescyt and "PENDIENTE" not in senescyt:
                    lineas.append(f"Reg. SENESCYT: {senescyt}")
            else:
                lineas = [
                    f"{nombre}, M.Sc.",
                    f"Conn's Syndrome patient | AI & software developer | Ecuador",
                    f"Email: {stats['email_from']}",
                ]
                if stats["phone"]:    lineas.append(f"Phone: {stats['phone']}")
                if stats["whatsapp"]: lineas.append(f"WhatsApp: {stats['whatsapp']}")
                lineas.append(f"LinkedIn: {linkedin}")
                if senescyt and "TRÁMITE" not in senescyt and "PENDIENTE" not in senescyt:
                    lineas.append(f"SENESCYT Reg.: {senescyt}")
            return "\n".join(lineas)

        stats["signature_en"] = _firma("EN")
        stats["signature_es"] = _firma("ES")
        return stats

    def _componer_asunto(self, r: dict) -> str:
        # Usa el asunto del archivo generado si existe
        datos = getattr(self, "_outreach_data", {}).get(r["email"], {})
        asunto = datos.get("subject") or r.get("subject") or ""
        if self._es_outreach_legacy(asunto):
            asunto = ""
        return asunto or "AMBER computational dossier for Conn's Syndrome research hypothesis"

    def _componer_cuerpo(self, r: dict) -> str:
        """Devuelve el cuerpo en el idioma del destinatario (EN por defecto)."""
        datos = getattr(self, "_outreach_data", {}).get(r["email"], {})
        if datos.get("body") and r.get("lang") != "ES" and not self._es_outreach_legacy(datos["body"]):
            return datos["body"]
        tpl = _BODY_DEFAULT_ES if r.get("lang") == "ES" else _BODY_DEFAULT_EN
        first_name = r["name"].split()[1] if r["name"].count(" ") >= 1 else r["name"]
        stats = self._leer_stats_sistema()
        return tpl.format(name=first_name, **stats)

    @staticmethod
    def _es_outreach_legacy(texto: str) -> bool:
        """Detecta textos viejos que hacen claims cerrados mientras el dossier esta AMBER."""
        t = (texto or "").lower()
        marcadores = (
            "phase i",
            "fase i",
            "pre-ind",
            "computational blueprint:",
            "blueprint computacional:",
            "triple regimen",
            "regimen triple",
            "régimen triple",
            "mRNA vaccine + baxdrostat".lower(),
            "vacuna arnm + baxdrostat",
            "first-mover",
            "perfecting the cure",
            "perfeccionamiento de la cura",
            "attached computational blueprint",
            "blueprint computacional (archivo html adjunto)",
            "nda",
        )
        return any(m in t for m in marcadores)

    def _componer_cuerpo_es(self, r: dict) -> str:
        """Siempre devuelve la versión EN ESPAÑOL completa (para el toggle de idioma)."""
        first_name = r["name"].split()[1] if r["name"].count(" ") >= 1 else r["name"]
        stats = self._leer_stats_sistema()
        return _BODY_DEFAULT_ES.format(name=first_name, **stats)

    def _open_blueprint(self, event=None):
        if self._blueprint_path and self._blueprint_path.exists():
            import os
            os.startfile(str(self._blueprint_path))

    def _regenerar_blueprint(self):
        try:
            self._btn_regen_blueprint.configure(state="disabled", text=i18n.t("out_regen_working"))
            self._lbl_blueprint_status.configure(text=i18n.t("out_regen_working"))
        except Exception:
            pass

        def _worker():
            ruta = None
            error = None
            try:
                ruta = _regenerar_blueprint_local(self.project_dir)
            except Exception as e:
                error = f"{type(e).__name__}: {e}"

            def _done():
                try:
                    self._btn_regen_blueprint.configure(
                        state="normal", text=i18n.t("out_regen_blueprint"))
                except Exception:
                    pass
                if error:
                    self._lbl_blueprint_status.configure(text=f"Error: {error[:90]}", fg="#b71c1c")
                    messagebox.showerror("Blueprint", error, parent=self)
                    return
                self._blueprint_path = ruta
                self._actualizar_adjuntos()
                self._lbl_blueprint_status.configure(
                    text=i18n.t("out_regen_done").format(name=ruta.name), fg="#2e7d32")

            self.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def _enviar_seleccionados(self):
        # Siempre recargar datos del MD (por si el sistema actualizó el archivo)
        self._outreach_data = self._parsear_outreach_md()
        seleccionados = []
        for iid, var in self._checks.items():
            if var.get():
                idx = self._tree.index(iid)
                if idx < len(self._recipients):
                    seleccionados.append((iid, idx, self._recipients[idx]))

        if not seleccionados:
            messagebox.showwarning(i18n.t("out_no_sel"), i18n.t("out_no_sel_msg"))
            return

        # Envío SMTP directo — siempre usa el diálogo (igual que "Prueba a MI correo")
        if len(seleccionados) == 1:
            iid, idx, r = seleccionados[0]
            asunto    = self._componer_asunto(r)
            cuerpo_en = self._componer_cuerpo(dict(r, lang="EN"))
            cuerpo_es = self._componer_cuerpo_es(r)
            _EnviarDialog(self, asunto, cuerpo_en, r["email"],
                          self.cfg_mgr, self.project_dir,
                          is_test=False, cuerpo_alt=cuerpo_es,
                          on_sent=lambda iid=iid, r=r: self._marcar_enviado(iid, r))
        else:
            _BatchEnviarDialog(self, seleccionados, self.cfg_mgr,
                               self.project_dir,
                               on_sent=self._marcar_enviado,
                               componer_asunto=self._componer_asunto,
                               componer_cuerpo=self._componer_cuerpo)

    def _marcar_enviado(self, iid, r):
        r["sent"] = True
        try:
            vals = list(self._tree.item(iid, "values"))
            vals[0] = "✓"
            vals[5] = "✅ Enviado"
            self._tree.item(iid, values=vals)
            self._checks[iid].set(False)
        except Exception:
            pass
        self._guardar_estado()

    def _enviar_prueba(self):
        """Muestra diálogo con el email de prueba listo para copiar/pegar."""
        # Siempre recargar datos del MD (por si el sistema actualizó el archivo)
        self._outreach_data = self._parsear_outreach_md()
        # ── Destinatario seleccionado ─────────────────────────────────────────
        idx = getattr(self, "_preview_idx", 0)
        if idx >= len(self._recipients):
            idx = 0
        r = self._recipients[idx] if self._recipients else {
            "name": "Researcher", "email": "—", "lang": "EN"}

        r_en = dict(r, lang="EN")
        asunto_en  = self._componer_asunto(r_en)
        cuerpo_en  = self._componer_cuerpo(r_en)

        nota = (
            "════════════════════════════════════════════════════\n"
            "⚠  PRUEBA — NO ENVIAR A INVESTIGADORES  ⚠\n"
            f"Plantilla: {r['name']}\n"
            f"Destino real sería: {r['email']}\n"
            "════════════════════════════════════════════════════\n\n"
        )
        asunto_prueba = f"[PRUEBA] {asunto_en}"

        # ── Determinar email de prueba ────────────────────────────────────────
        try:
            env = self.cfg_mgr.leer_env()
            mi_email = env.get("EMAIL_REMITENTE", "").strip()
        except Exception:
            mi_email = ""
        if not mi_email:
            mi_email = "ale.zam.flo@gmail.com"

        # ── Versión española garantizada (no la del MD que está en EN) ────────
        cuerpo_es = self._componer_cuerpo_es(r)

        # ── Diálogo con envío SMTP ────────────────────────────────────────────
        _EnviarDialog(self, asunto_prueba, nota + cuerpo_en, mi_email,
                      self.cfg_mgr, self.project_dir, is_test=True,
                      cuerpo_alt=nota + cuerpo_es)

    # ── Tema / Idioma ─────────────────────────────────────────────────────────

    def _apply_theme(self):
        t = theme.get()
        self.configure(style="TFrame")

        def repaint(widget):
            if widget is self._banner or widget is self._lbl_banner:
                return
            try:
                if isinstance(widget, tk.LabelFrame):
                    widget.configure(bg=t["BG_MAIN"], fg=t["FG_MAIN"])
                elif isinstance(widget, tk.Frame):
                    widget.configure(bg=t["BG_MAIN"])
                elif isinstance(widget, tk.Label):
                    widget.configure(bg=t["BG_MAIN"], fg=t["FG_MUTED"])
                elif isinstance(widget, tk.Text):
                    widget.configure(
                        bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                        insertbackground=t["CONSOLE_FG"])
            except tk.TclError:
                pass
            for child in widget.winfo_children():
                repaint(child)

        for child in self.winfo_children():
            repaint(child)

        for lf in (self._adj_frame_lf, self._list_frame_lf, self._prev_frame_lf):
            lf.configure(bg=t["BG_MAIN"], fg=t["FG_MAIN"])
        self._lbl_blueprint.configure(bg=t["BG_MAIN"], fg=t["FG_MUTED"])
        self._lbl_blueprint_status.configure(bg=t["BG_MAIN"], fg=t["FG_MUTED"])
        self._lbl_ndas.configure(bg=t["BG_MAIN"], fg=t["FG_MUTED"])
        self._lbl_attach_note.configure(
            bg=t["BG_MAIN"], fg="#66bb6a" if theme.is_dark() else "#388e3c")
        self._lbl_prev_hint.configure(bg=t["BG_MAIN"], fg=t["FG_MUTED"])
        self._lbl_send_hint.configure(
            bg=t["BG_MAIN"], fg="#ffca28" if theme.is_dark() else "#f57f17")
        self._btn_es_preview.configure(
            bg=t["BG_CTRL"], fg=t["FG_MAIN"],
            activebackground=t["BG_CTRL2"], activeforeground=t["FG_MAIN"])
        self._preview_text.configure(bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"])
        self._actualizar_banner()

    def _apply_lang(self):
        self._adj_frame_lf.configure(text=i18n.t("out_attachments"))
        self._lbl_attach_note.configure(text=i18n.t("out_attach_auto"))
        self._list_frame_lf.configure(text=i18n.t("out_recipients_lbl"))
        self._prev_frame_lf.configure(text=i18n.t("out_preview_lbl"))
        self._lbl_prev_hint.configure(text=i18n.t("out_preview_hint"))
        self._btn_es_preview.configure(
            text=i18n.t("out_view_en") if self._preview_lang == "ES" else i18n.t("out_view_es"))
        self._tree.heading("nombre", text=i18n.t("out_col_name"))
        self._tree.heading("lang",   text=i18n.t("out_col_lang"))
        self._tree.heading("estado", text=i18n.t("out_col_status"))
        self._btn_add.configure(text=i18n.t("out_add"))
        self._btn_edit.configure(text=i18n.t("out_edit"))
        self._btn_del.configure(text=i18n.t("out_delete"))
        self._btn_selall.configure(text=i18n.t("out_sel_all"))
        self._btn_desel.configure(text=i18n.t("out_desel_all"))
        self._btn_regen_blueprint.configure(text=i18n.t("out_regen_blueprint"))
        self._btn_send.configure(text=i18n.t("out_send_btn"))
        self._btn_test.configure(text=i18n.t("out_test_btn"))
        self._actualizar_banner()
        self._poblar_tree()


# ── Diálogo de envío SMTP ─────────────────────────────────────────────────────

class _EnviarDialog(tk.Toplevel):
    """Componer y enviar un email por SMTP con adjuntos opcionales."""

    def __init__(self, parent, asunto: str, cuerpo: str, destino: str,
                 cfg_mgr, project_dir: Path, is_test=False, on_sent=None,
                 cuerpo_alt: str = ""):
        super().__init__(parent)
        self.title(i18n.t("out_dlg_test") if is_test else i18n.t("out_dlg_send"))
        self.resizable(True, True)
        self.grab_set()
        self.geometry("760x680")
        self._cfg        = cfg_mgr
        self._projdir    = project_dir
        self._on_sent    = on_sent
        self._adjuntos : list[Path] = []
        self._cuerpo_en  = cuerpo       # versión EN (principal)
        self._cuerpo_es  = cuerpo_alt   # versión ES (alternativa)
        self._lang_actual = "EN"

        t = theme.get()
        self.configure(bg=t["BG_MAIN"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)   # cuerpo se expande

        # ── Cabecera: Para / Asunto ───────────────────────────────────────────
        hdr = tk.Frame(self, bg=t["BG_MAIN"])
        hdr.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 2))
        hdr.columnconfigure(1, weight=1)

        _para_lbl = "To:" if i18n.is_english() else "Para:"
        _asunto_lbl = "Subject:" if i18n.is_english() else "Asunto:"
        for r, (lbl, val) in enumerate([(_para_lbl, destino), (_asunto_lbl, asunto)]):
            tk.Label(hdr, text=lbl, font=("Arial", 9, "bold"),
                     bg=t["BG_MAIN"], fg=t["FG_MAIN"], width=7, anchor="e"
                     ).grid(row=r, column=0, padx=(0, 4), pady=2, sticky="e")
            var = tk.StringVar(value=val)
            if r == 0:
                self._para_var   = var
            else:
                self._asunto_var = var
            tk.Entry(hdr, textvariable=var, font=("Consolas", 9),
                     bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                     relief="flat", insertbackground=t["FG_TEXT"]
                     ).grid(row=r, column=1, sticky="ew", ipady=3, pady=2)

        # ── Cuerpo con toggle de idioma ───────────────────────────────────────
        cuerpo_hdr = tk.Frame(self, bg=t["BG_MAIN"])
        cuerpo_hdr.grid(row=1, column=0, sticky="ew", padx=8, pady=(6, 0))
        tk.Label(cuerpo_hdr, text=i18n.t("out_body_lbl"), font=("Arial", 9, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MAIN"]).pack(side="left", padx=4)
        if cuerpo_alt:
            self._btn_lang_toggle = tk.Button(
                cuerpo_hdr, text=i18n.t("out_toggle_es"),
                font=("Arial", 8), bg="#1565c0", fg="white",
                relief="flat", cursor="hand2", padx=8, pady=2,
                command=self._toggle_lang)
            self._btn_lang_toggle.pack(side="left", padx=6)
            tk.Label(cuerpo_hdr,
                     text=i18n.t("out_lang_note"),
                     font=("Arial", 7), bg=t["BG_MAIN"], fg=t["FG_MUTED"]
                     ).pack(side="left")

        body_f = tk.Frame(self, bg=t["BG_MAIN"])
        body_f.grid(row=5, column=0, sticky="nsew", padx=8, pady=(2, 4))
        body_f.columnconfigure(0, weight=1)
        body_f.rowconfigure(0, weight=1)

        self._txt = tk.Text(body_f, font=("Consolas", 8), wrap="word",
                            bg="#1e2a1e", fg="#c8e6c9", relief="flat",
                            padx=8, pady=6, insertbackground="#c8e6c9")
        self._txt.grid(row=0, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(body_f, orient="vertical", command=self._txt.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self._txt.configure(yscrollcommand=vsb.set)
        self._txt.insert("1.0", cuerpo)

        # ── Adjuntos ──────────────────────────────────────────────────────────
        adj_lbl_f = tk.Frame(self, bg=t["BG_MAIN"])
        adj_lbl_f.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 0))
        tk.Label(adj_lbl_f, text=i18n.t("out_attach_lbl"), font=("Arial", 9, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MAIN"]).pack(side="left")
        tk.Button(adj_lbl_f, text=i18n.t("out_add_file"),
                  font=("Arial", 8), bg="#37474f", fg="white",
                  relief="flat", cursor="hand2", padx=6, pady=2,
                  command=self._agregar_adj).pack(side="left", padx=8)
        self._btn_regen_blueprint = tk.Button(
            adj_lbl_f, text=i18n.t("out_regen_blueprint"),
            font=("Arial", 8), bg="#1565c0", fg="white",
            relief="flat", cursor="hand2", padx=6, pady=2,
            command=self._regenerar_blueprint)
        self._btn_regen_blueprint.pack(side="left", padx=4)

        self._adj_frame = tk.Frame(self, bg=t["BG_MAIN"])
        self._adj_frame.grid(row=3, column=0, sticky="ew", padx=12, pady=2)
        self._adj_checks: dict[Path, tk.BooleanVar] = {}
        self._poblar_adjuntos()

        # ── Selector "Desde:" ─────────────────────────────────────────────────
        cuentas = self._get_cuentas_disponibles()
        desde_f = tk.Frame(self, bg=t["BG_MAIN"],
                           highlightthickness=1,
                           highlightbackground=t["FG_BORDER"])
        desde_f.grid(row=4, column=0, sticky="ew", padx=8, pady=(4, 2))

        tk.Label(desde_f, text=i18n.t("out_from"), font=("Arial", 9, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MAIN"], padx=8
                 ).pack(side="left")

        self._cuenta_var = tk.StringVar()
        first_ok = None
        for clave, info in cuentas.items():
            ok_c = bool(info["password"])
            if ok_c and first_ok is None:
                first_ok = clave
            icono  = "✅" if ok_c else "❌"
            label  = f"{icono} {info['label']}  ({info['user'] or i18n.t('out_no_email')})"
            rb = tk.Radiobutton(
                desde_f, text=label, variable=self._cuenta_var, value=clave,
                font=("Arial", 9),
                bg=t["BG_MAIN"], fg="#2e7d32" if ok_c else "#b71c1c",
                selectcolor=t["BG_CARD"], activebackground=t["BG_MAIN"],
                state="normal" if ok_c else "disabled",
                command=self._on_cuenta_change)
            rb.pack(side="left", padx=8, pady=4)

        if first_ok:
            self._cuenta_var.set(first_ok)
        self._smtp_status = tk.Label(desde_f, text="", font=("Arial", 7),
                                      bg=t["BG_MAIN"], fg=t["FG_MUTED"])
        self._smtp_status.pack(side="right", padx=8)
        self._on_cuenta_change()

        # ── Botones + estado ──────────────────────────────────────────────────
        btn_f = tk.Frame(self, bg=t["BG_MAIN"])
        btn_f.grid(row=6, column=0, sticky="ew", padx=8, pady=6)

        self._lbl_estado = tk.Label(btn_f, text="",
                                    font=("Arial", 9, "bold"),
                                    bg=t["BG_MAIN"], fg="#2e7d32")
        self._lbl_estado.pack(side="left", padx=8)

        tk.Button(btn_f, text=i18n.t("out_close"),
                  font=("Arial", 9), bg="#37474f", fg="white",
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self.destroy).pack(side="right", padx=4)

        tk.Button(btn_f, text=i18n.t("out_copy"),
                  font=("Arial", 9), bg="#455a64", fg="white",
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self._copiar).pack(side="right", padx=4)

        hay_cuenta = bool(first_ok)
        self._btn_send = tk.Button(
            btn_f,
            text=i18n.t("out_send_now"),
            font=("Arial", 10, "bold"),
            bg="#1b5e20" if hay_cuenta else "#757575",
            fg="white",
            relief="flat", cursor="hand2" if hay_cuenta else "arrow",
            padx=16, pady=5,
            state="normal" if hay_cuenta else "disabled",
            command=self._enviar)
        self._btn_send.pack(side="right", padx=6)

    # ── Toggle de idioma ──────────────────────────────────────────────────────

    def _regenerar_blueprint(self):
        try:
            self._btn_regen_blueprint.configure(state="disabled", text=i18n.t("out_regen_working"))
        except Exception:
            pass

        def _worker():
            error = None
            try:
                _regenerar_blueprint_local(self._projdir)
            except Exception as e:
                error = f"{type(e).__name__}: {e}"

            def _done():
                try:
                    self._btn_regen_blueprint.configure(
                        state="normal", text=i18n.t("out_regen_blueprint"))
                except Exception:
                    pass
                if error:
                    messagebox.showerror("Blueprint", error, parent=self)
                    return
                self._poblar_adjuntos()

            self.after(0, _done)

        threading.Thread(target=_worker, daemon=True).start()

    def _toggle_lang(self):
        if self._lang_actual == "EN":
            self._lang_actual = "ES"
            nuevo = self._cuerpo_es
            self._btn_lang_toggle.configure(text=i18n.t("out_toggle_en"))
        else:
            self._lang_actual = "EN"
            nuevo = self._cuerpo_en
            self._btn_lang_toggle.configure(text=i18n.t("out_toggle_es"))
        self._txt.delete("1.0", "end")
        self._txt.insert("1.0", nuevo)

    # ── Adjuntos ──────────────────────────────────────────────────────────────

    def _poblar_adjuntos(self):
        for w in self._adj_frame.winfo_children():
            w.destroy()
        self._adj_checks.clear()
        t = theme.get()

        # Auto-detectar blueprint y NDAs
        auto = []
        rep = self._projdir / "results" / "reportes"
        if rep.exists():
            latest = _latest_file(rep, "CONN_CURE_Blueprint_*.html")
            if latest:
                auto.append(latest)
        ndas = self._projdir / "results" / "ip_protection" / "NDAs"
        if ndas.exists():
            auto += list(ndas.glob("*.txt"))[:3]
        auto += [p for p in self._adjuntos if p not in auto]

        if not auto:
            tk.Label(self._adj_frame, text=i18n.t("out_none_attach"),
                     font=("Arial", 8), bg=t["BG_MAIN"],
                     fg=t["FG_MUTED"]).pack(side="left")
            return

        # Etiquetas descriptivas por tipo de archivo
        _desc = {
            ".html": i18n.t("out_attach_desc_html"),
            ".pdf":  i18n.t("out_attach_desc_pdf"),
            ".txt":  i18n.t("out_attach_desc_txt"),
        }

        for ruta in auto:
            var  = tk.BooleanVar(value=True)
            self._adj_checks[ruta] = var

            row_f = tk.Frame(self._adj_frame, bg=t["BG_MAIN"])
            row_f.pack(fill="x", pady=1)

            chk = tk.Checkbutton(row_f, variable=var,
                                 bg=t["BG_MAIN"], selectcolor=t["BG_CARD"],
                                 activebackground=t["BG_MAIN"])
            chk.pack(side="left")

            desc = _desc.get(ruta.suffix.lower(), "Archivo adjunto")
            size_kb = ruta.stat().st_size // 1024 if ruta.exists() else 0
            tk.Label(row_f,
                     text=f"{desc}:  {ruta.name}  ({size_kb} KB)",
                     font=("Consolas", 8), bg=t["BG_MAIN"],
                     fg=t["FG_TEXT"]).pack(side="left", padx=4)

            tk.Button(row_f, text=i18n.t("out_view_file"),
                      font=("Arial", 7), bg="#1565c0", fg="white",
                      relief="flat", cursor="hand2", padx=5, pady=1,
                      command=lambda p=ruta: self._ver_adjunto(p)
                      ).pack(side="left", padx=2)

    def _ver_adjunto(self, ruta: Path):
        """Abre el archivo con la aplicación predeterminada del sistema."""
        import os
        try:
            os.startfile(str(ruta))
        except Exception as e:
            messagebox.showerror(i18n.t("or_err_open"), str(e), parent=self)

    def _agregar_adj(self):
        rutas = filedialog.askopenfilenames(
            parent=self, title=i18n.t("out_select_file"))
        for r in rutas:
            p = Path(r)
            if p not in self._adjuntos:
                self._adjuntos.append(p)
        self._poblar_adjuntos()

    # ── SMTP ─────────────────────────────────────────────────────────────────

    def _get_cuentas_disponibles(self) -> dict:
        """Devuelve dict de cuentas configuradas en .env."""
        try:
            env = self._cfg.leer_env()   # ConfigManager usa leer_env(), no get()
        except Exception:
            env = {}
        cuentas = {}
        # Cuenta personal
        cuentas["personal"] = {
            "label":    "📧 Personal",
            "user":     env.get("EMAIL_REMITENTE", "").strip(),
            "password": env.get("EMAIL_PASSWORD",  "").strip(),
            "host":    (env.get("EMAIL_SMTP_HOST", "") or "smtp.gmail.com").strip(),
            "port": int(env.get("EMAIL_SMTP_PORT", "587") or 587),
        }
        # Cuenta formal/UOC
        cuentas["uoc"] = {
            "label":    "🎓 Formal / UOC",
            "user":     env.get("GMAIL_REMITENTE_UOC", "").strip(),
            "password": env.get("GMAIL_PASSWORD_UOC",  "").strip(),
            "host":     "smtp.gmail.com",
            "port":     587,
        }
        return cuentas

    def _on_cuenta_change(self):
        """Actualiza la etiqueta de estado al cambiar la cuenta seleccionada."""
        cuentas = self._get_cuentas_disponibles()
        clave   = self._cuenta_var.get()
        info    = cuentas.get(clave, {})
        if info.get("password"):
            self._smtp_status.configure(
                text=f"smtp.gmail.com:587 · {info['user']}",
                fg="#888888")
        else:
            self._smtp_status.configure(text=i18n.t("out_no_pass"), fg="#b71c1c")

    def _get_smtp_cfg(self) -> dict:
        """Devuelve la configuración SMTP de la cuenta actualmente seleccionada."""
        cuentas = self._get_cuentas_disponibles()
        clave   = getattr(self, "_cuenta_var", None)
        key     = clave.get() if clave else "personal"
        return cuentas.get(key, cuentas.get("personal", {}))

    def _enviar(self):
        self._btn_send.configure(state="disabled", text=i18n.t("out_sending"))
        self._lbl_estado.configure(text=i18n.t("out_sending"), fg="#1565c0")
        self.update_idletasks()

        para    = self._para_var.get().strip()
        asunto  = self._asunto_var.get().strip()
        cuerpo  = self._txt.get("1.0", "end").strip()
        adj_sel = [p for p, v in self._adj_checks.items() if v.get()]
        cfg     = self._get_smtp_cfg()

        def _worker():
            err = None
            try:
                msg = MIMEMultipart()
                msg["From"]    = cfg["user"]
                msg["To"]      = para
                msg["Subject"] = asunto
                msg.attach(MIMEText(cuerpo, "plain", "utf-8"))

                for ruta in adj_sel:
                    try:
                        data = ruta.read_bytes()
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(data)
                        encoders.encode_base64(part)
                        part.add_header("Content-Disposition",
                                        f'attachment; filename="{ruta.name}"')
                        msg.attach(part)
                    except Exception as ae:
                        pass   # adjunto fallido → continuar

                with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as srv:
                    srv.ehlo()
                    srv.starttls()
                    srv.login(cfg["user"], cfg["password"])
                    srv.sendmail(cfg["user"], [para], msg.as_string())
            except Exception as e:
                err = str(e)

            # Actualizar UI en hilo principal
            self.after(0, lambda: self._post_envio(err, para))

        threading.Thread(target=_worker, daemon=True).start()

    def _post_envio(self, err, para):
        if err:
            self._lbl_estado.configure(
                text=f"❌ Error: {err[:80]}", fg="#b71c1c")
            self._btn_send.configure(state="normal", text=i18n.t("out_send_now"))
            messagebox.showerror("Error de envío" if not i18n.is_english() else "Send error",
                                 err, parent=self)
        else:
            self._lbl_estado.configure(
                text=i18n.t("out_sent_ok").format(dest=para), fg="#2e7d32")
            self._btn_send.configure(state="disabled",
                                     text=i18n.t("out_sent"), bg="#2e7d32")
            if self._on_sent:
                self._on_sent()

    def _copiar(self):
        txt = self._txt.get("1.0", "end")
        self.clipboard_clear()
        self.clipboard_append(txt)
        self.update()


# ── Diálogo de envío masivo (múltiples destinatarios) ────────────────────────

class _BatchEnviarDialog(tk.Toplevel):
    """Envía SMTP a múltiples destinatarios mostrando progreso."""

    def __init__(self, parent, seleccionados, cfg_mgr, project_dir,
                 on_sent, componer_asunto, componer_cuerpo):
        super().__init__(parent)
        self.title(i18n.t("out_batch_title"))
        self.resizable(False, False)
        self.grab_set()
        self.geometry("520x420")

        self._sel    = seleccionados   # list of (iid, idx, r)
        self._cfg    = cfg_mgr
        self._projdir = project_dir
        self._on_sent = on_sent
        self._componer_asunto = componer_asunto
        self._componer_cuerpo = componer_cuerpo

        t = theme.get()
        self.configure(bg=t["BG_MAIN"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        tk.Label(self,
                 text=i18n.t("out_batch_sending").format(n=len(seleccionados)),
                 font=("Arial", 10, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MAIN"]
                 ).grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")

        # Adjuntos
        adj_f = tk.Frame(self, bg=t["BG_MAIN"])
        adj_f.grid(row=1, column=0, sticky="ew", padx=12, pady=4)
        self._adj_checks: dict[Path, tk.BooleanVar] = {}
        rep = project_dir / "results" / "reportes"
        ndas = project_dir / "results" / "ip_protection" / "NDAs"
        auto = []
        if rep.exists():
            latest = _latest_file(rep, "CONN_CURE_Blueprint_*.html")
            if latest:
                auto.append(latest)
        if ndas.exists():
            auto += list(ndas.glob("*.txt"))[:3]
        tk.Label(adj_f, text=i18n.t("out_attach_all"),
                 font=("Arial", 8, "bold"),
                 bg=t["BG_MAIN"], fg=t["FG_MAIN"]).pack(anchor="w")
        for ruta in auto:
            var = tk.BooleanVar(value=True)
            self._adj_checks[ruta] = var
            tk.Checkbutton(adj_f, text=ruta.name, variable=var,
                           font=("Arial", 8),
                           bg=t["BG_MAIN"], fg=t["FG_TEXT"],
                           selectcolor=t["BG_CARD"],
                           activebackground=t["BG_MAIN"]).pack(anchor="w", padx=8)

        # Log de progreso
        log_f = tk.Frame(self, bg=t["BG_MAIN"])
        log_f.grid(row=2, column=0, sticky="nsew", padx=12, pady=4)
        log_f.columnconfigure(0, weight=1)
        log_f.rowconfigure(0, weight=1)
        self._log = tk.Text(log_f, font=("Consolas", 8), height=10,
                            bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                            state="disabled", relief="flat")
        self._log.grid(row=0, column=0, sticky="nsew")
        ttk.Scrollbar(log_f, orient="vertical",
                      command=self._log.yview).grid(row=0, column=1, sticky="ns")

        btn_f = tk.Frame(self, bg=t["BG_MAIN"])
        btn_f.grid(row=3, column=0, sticky="ew", padx=12, pady=8)
        tk.Button(btn_f, text=i18n.t("out_close"),
                  font=("Arial", 9), bg="#37474f", fg="white",
                  relief="flat", cursor="hand2", padx=12, pady=5,
                  command=self.destroy).pack(side="right")
        self._btn = tk.Button(btn_f, text=i18n.t("out_start_send"),
                              font=("Arial", 10, "bold"),
                              bg="#1b5e20", fg="white",
                              relief="flat", cursor="hand2", padx=14, pady=5,
                              command=self._iniciar)
        self._btn.pack(side="right", padx=6)

    def _log_append(self, txt):
        self._log.configure(state="normal")
        self._log.insert("end", txt + "\n")
        self._log.see("end")
        self._log.configure(state="disabled")

    def _iniciar(self):
        self._btn.configure(state="disabled", text=i18n.t("or_sending"))
        adj_sel = [p for p, v in self._adj_checks.items() if v.get()]
        sel = list(self._sel)

        try:
            env = self._cfg.leer_env()
            cfg = {
                "user":     env.get("EMAIL_REMITENTE", "").strip(),
                "password": env.get("EMAIL_PASSWORD",  "").strip(),
                "host":    (env.get("EMAIL_SMTP_HOST", "") or "smtp.gmail.com").strip(),
                "port": int(env.get("EMAIL_SMTP_PORT", "587") or 587),
            }
        except Exception as e:
            self._log_append(f"❌ Config error: {e}")
            return
        if not cfg["password"]:
            self._log_append(i18n.t("out_no_smtp_pass"))
            return

        def _worker():
            ok = 0
            for iid, idx, r in sel:
                asunto = self._componer_asunto(r)
                cuerpo = self._componer_cuerpo(r)
                try:
                    msg = MIMEMultipart()
                    msg["From"]    = cfg["user"]
                    msg["To"]      = r["email"]
                    msg["Subject"] = asunto
                    msg.attach(MIMEText(cuerpo, "plain", "utf-8"))
                    for ruta in adj_sel:
                        try:
                            part = MIMEBase("application", "octet-stream")
                            part.set_payload(ruta.read_bytes())
                            encoders.encode_base64(part)
                            part.add_header("Content-Disposition",
                                            f'attachment; filename="{ruta.name}"')
                            msg.attach(part)
                        except Exception:
                            pass
                    with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as srv:
                        srv.ehlo(); srv.starttls()
                        srv.login(cfg["user"], cfg["password"])
                        srv.sendmail(cfg["user"], [r["email"]], msg.as_string())
                    self.after(0, lambda iid=iid, r=r:
                               (self._on_sent(iid, r),
                                self._log_append(f"✅ {r['name'][:40]} → {r['email']}")))
                    ok += 1
                except Exception as e:
                    self.after(0, lambda n=r["name"], err=str(e):
                               self._log_append(f"❌ {n[:30]}: {err[:60]}"))
            _cnt = i18n.t("out_sent_count").format(ok=ok, total=len(sel))
            self.after(0, lambda c=_cnt:
                       (self._log_append(f"\n{c}"),
                        self._btn.configure(text=i18n.t("out_completed"), bg="#2e7d32")))

        threading.Thread(target=_worker, daemon=True).start()


# ── Diálogo de edición de destinatario ───────────────────────────────────────

class _EditDialog(tk.Toplevel):

    def __init__(self, parent, title="Destinatario", data=None):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.grab_set()
        self.result = None

        t = theme.get()
        self.configure(bg=t["BG_MAIN"])

        fields = [
            (i18n.t("out_edit_name"),    "name",        data.get("name", "")        if data else ""),
            (i18n.t("out_edit_inst"),    "institution", data.get("institution", "") if data else ""),
            (i18n.t("out_edit_email"),   "email",       data.get("email", "")       if data else ""),
            (i18n.t("out_edit_lang"),    "lang",        data.get("lang", "EN")      if data else "EN"),
            (i18n.t("out_edit_subject"), "subject",     data.get("subject", "")     if data else ""),
        ]
        self._vars = {}
        for i, (label, key, val) in enumerate(fields):
            tk.Label(self, text=label, font=("Arial", 9),
                     bg=t["BG_MAIN"], fg=t["FG_MAIN"]
                     ).grid(row=i, column=0, padx=12, pady=4, sticky="w")
            var = tk.StringVar(value=val)
            entry = tk.Entry(self, textvariable=var, font=("Arial", 9),
                             bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                             relief="flat", width=38)
            entry.grid(row=i, column=1, padx=12, pady=4)
            self._vars[key] = var

        btn_f = tk.Frame(self, bg=t["BG_MAIN"])
        btn_f.grid(row=len(fields), column=0, columnspan=2, pady=10)
        tk.Button(btn_f, text=i18n.t("out_save"), font=("Arial", 9, "bold"),
                  bg="#1b5e20", fg="white", relief="flat", cursor="hand2",
                  padx=10, pady=4, command=self._guardar
                  ).pack(side="left", padx=8)
        tk.Button(btn_f, text=i18n.t("out_cancel"), font=("Arial", 9),
                  bg="#37474f", fg="white", relief="flat", cursor="hand2",
                  padx=10, pady=4, command=self.destroy
                  ).pack(side="left")

    def _guardar(self):
        email = self._vars["email"].get().strip()
        name  = self._vars["name"].get().strip()
        if not email or "@" not in email:
            messagebox.showerror(i18n.t("out_err"), i18n.t("out_err_email"), parent=self)
            return
        if not name:
            messagebox.showerror(i18n.t("out_err"), i18n.t("out_err_name"), parent=self)
            return
        self.result = {k: v.get().strip() for k, v in self._vars.items()}
        self.destroy()
