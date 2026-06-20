"""V34 contextual help for CONN-CURE Control Center.
Presentation-only: no scientific gates, scoring or engines are changed.
"""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from typing import Any, Callable

try:
    from gui import i18n  # type: ignore
except Exception:
    class _I18N:
        def is_english(self) -> bool: return False
    i18n = _I18N()  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
STATUS = ROOT / "dynamic_map" / "dynamic_status.json"
_PATCHED = False

SCREENS = {
    "route_main": ("Ruta principal", "Main route", "resume el estado global y la siguiente acción segura", "summarizes global status and the next safe action"),
    "big_data": ("Big Data", "Big Data", "ordena Data Lake, Feature Store, labels, fallback y predicciones", "organizes Data Lake, Feature Store, labels, fallback and predictions"),
    "cure_path": ("Cure Path", "Cure Path", "prioriza rutas PET/MS/IHC/safety para revisión", "ranks PET/MS/IHC/safety routes for review"),
    "evidence_v33": ("Evidencia V33", "Evidence V33", "convierte brechas en preguntas experto, gap matrix y plantillas", "turns gaps into expert questions, gap matrix and templates"),
    "results": ("Resultados", "Results", "abre reportes HTML/MD/CSV y paquete experto", "opens HTML/MD/CSV reports and expert package"),
    "candidates": ("Candidatos", "Candidates", "muestra cartera computacional y bloqueadores", "shows computational portfolio and blockers"),
    "safety": ("Seguridad / gates", "Safety / gates", "mantiene filtros contra falsos positivos y off-target", "keeps false-positive and off-target filters active"),
    "experts": ("Expertos / outreach", "Experts / outreach", "prepara revisión externa conservadora", "prepares conservative external review"),
    "ip": ("IP / trazabilidad", "IP / traceability", "registra fechas, archivos y trazabilidad", "records dates, files and traceability"),
    "process_center": ("Procesos guiados", "Guided processes", "ejecuta pasos en orden sin relajar gates", "runs steps in order without relaxing gates"),
    "help": ("Centro de ayuda", "Help Center", "explica ventanas, botones, estados y brechas", "explains screens, buttons, states and gaps"),
}

TIPS = {
    "flujo completo seguro": ("Ejecuta el flujo conservador sin declarar LAB_READY.", "Runs the conservative workflow without declaring LAB_READY."),
    "flujo seguro": ("Actualiza artefactos sin relajar gates.", "Updates artifacts without relaxing gates."),
    "ejecutar big data": ("Actualiza predicciones computacionales; no es evidencia experimental.", "Updates computational predictions; not experimental evidence."),
    "ejecutar review path": ("Ordena rutas PET/MS/IHC/safety para revisión.", "Ranks PET/MS/IHC/safety routes for review."),
    "candidate factory": ("Normaliza hipótesis; no promueve a LAB_READY.", "Normalizes hypotheses; does not promote to LAB_READY."),
    "abrir resultados": ("Abre reportes para revisión experta.", "Opens reports for expert review."),
    "ejecutar v33": ("Convierte brechas en preguntas y plantillas.", "Converts gaps into questions and templates."),
    "paquete experto": ("Paquete para revisión externa conservadora.", "Package for conservative external review."),
    "siguiente recomendado": ("Muestra la próxima acción segura.", "Shows the next safe action."),
    "data lake": ("Inventario de evidencia usada por el sistema.", "Evidence inventory used by the system."),
    "feature store": ("Variables usadas por el modelo.", "Variables used by the model."),
    "labels": ("Etiquetas disponibles; faltan controles limita ML.", "Available labels; missing controls limit ML."),
    "train/fallback": ("Entrena si hay datos; si no, fallback conservador.", "Trains if data exists; otherwise conservative fallback."),
    "predict": ("Genera predicciones computacionales.", "Generates computational predictions."),
    "benchmark": ("Revisa métricas mínimas y controles.", "Checks minimum metrics and controls."),
    "export cpf": ("Exporta datos al Cure Path Finder.", "Exports data to Cure Path Finder."),
    "dynamic map": ("Actualiza mapa, bloqueos y evidencia faltante.", "Updates map, blockers and missing evidence."),
    "readiness": ("Resume preparación; LAB_READY=0 si falta evidencia.", "Summarizes readiness; LAB_READY=0 if evidence is missing."),
    "gap": ("Matriz de brechas MS/IHC/dataset/Dim 5.", "Gap matrix MS/IHC/dataset/Dim 5."),
    "preguntas experto": ("Preguntas concretas para revisión externa.", "Concrete questions for external review."),
    "plantillas": ("Plantillas conservadoras de contacto.", "Conservative contact templates."),
    "reporte": ("Reporte revisable, no conclusión biológica.", "Reviewable report, not a biological conclusion."),
    "refrescar": ("Relee archivos locales; no cambia motores.", "Reloads local files; does not change engines."),
    "brief visual": ("Resumen visual no confidencial.", "Non-confidential visual brief."),
    "blueprint": ("Blueprint de revisión; revisar antes de compartir.", "Review blueprint; check before sharing."),
}

DIAGRAMS = {
    "es": [
        ("Mapa de ruta", "Datos → Candidatos → Big Data → Cure Path → V33 → Paquete experto → Revisión externa"),
        ("Embudo", "computacionales → RED/AMBER → 0 LAB_READY → hipótesis revisables"),
        ("Brechas", "Falta MS / IHC / segundo dataset / Dim 5 → no avance automático"),
        ("PET/localización", "CYP11B2/CYP11B1 → especificidad → trazador/PET → revisión nuclear/endocrino"),
        ("MS/Peptide-HLA", "Predicción HLA → inmunopeptidómica natural → targeted MS → revisión T-cell"),
        ("Safety", "Off-target → tejido sano → adrenal normal → CYP11B1 → gates activos"),
    ],
    "en": [
        ("Route map", "Data → Candidates → Big Data → Cure Path → V33 → Expert package → External review"),
        ("Funnel", "computational → RED/AMBER → 0 LAB_READY → reviewable hypotheses"),
        ("Gaps", "Missing MS / IHC / second dataset / Dim 5 → no automatic advancement"),
        ("PET/localization", "CYP11B2/CYP11B1 → specificity → tracer/PET → nuclear/endocrine review"),
        ("MS/Peptide-HLA", "HLA prediction → natural immunopeptidomics → targeted MS → T-cell review"),
        ("Safety", "Off-target → healthy tissue → normal adrenal → CYP11B1 → active gates"),
    ],
}


def _en() -> bool:
    try: return bool(i18n.is_english())
    except Exception: return False


def _txt(es: str, en: str) -> str:
    return en if _en() else es


def _note() -> str:
    try:
        raw = json.dumps(json.loads(STATUS.read_text(encoding="utf-8")), ensure_ascii=False).lower()
    except Exception:
        raw = ""
    fallback = "fallback_rule_based" in raw or "insufficient_data" in raw
    gap = any(x in raw for x in ("data_gap", "ihc", "dim 5", "lab_ready", "insufficient"))
    if _en():
        items = ["Automatic LAB_READY must remain 0 while evidence is missing."]
        if gap: items.append("Missing evidence: MS / IHC / second dataset / Dim 5 or equivalent expert review.")
        if fallback: items.append("FALLBACK_RULE_BASED / INSUFFICIENT_DATA: conservative rules because data or controls are insufficient.")
        items.append("Safe action: prepare the expert package; do not run engines in a loop.")
    else:
        items = ["Automatic LAB_READY debe mantenerse en 0 mientras falte evidencia."]
        if gap: items.append("Evidencia faltante: MS / IHC / segundo dataset / Dim 5 o revisión experta equivalente.")
        if fallback: items.append("FALLBACK_RULE_BASED / INSUFFICIENT_DATA: reglas conservadoras por datos o controles insuficientes.")
        items.append("Acción segura: preparar el paquete experto; no ejecutar motores en bucle.")
    return "\n".join("• " + x for x in items)


def _norm(s: str) -> str:
    return " ".join(str(s or "").lower().replace("\n", " ").split())


def _tip(text: str) -> str:
    c = _norm(text)
    for k, pair in TIPS.items():
        if k in c:
            return pair[1] if _en() else pair[0]
    aliases = {"open results": "abrir resultados", "expert package": "paquete experto", "templates": "plantillas", "readiness": "readiness"}
    for a, k in aliases.items():
        if a in c and k in TIPS:
            pair = TIPS[k]
            return pair[1] if _en() else pair[0]
    return ""


class Tooltip:
    def __init__(self, widget: tk.Widget, get_text: Callable[[], str]):
        self.widget = widget; self.get_text = get_text; self.tip = None; self.after_id = None
        widget.bind("<Enter>", self._schedule, add="+"); widget.bind("<Leave>", self._hide, add="+"); widget.bind("<ButtonPress>", self._hide, add="+")
    def _schedule(self, _e=None):
        try: self.after_id = self.widget.after(450, self._show)
        except Exception: self.after_id = None
    def _show(self):
        self._hide(); text = self.get_text().strip()
        if not text: return
        try:
            self.tip = tk.Toplevel(self.widget); self.tip.wm_overrideredirect(True)
            self.tip.wm_geometry(f"+{self.widget.winfo_rootx()+12}+{self.widget.winfo_rooty()+self.widget.winfo_height()+8}")
            tk.Label(self.tip, text=text, bg="#0f172a", fg="#e0f2fe", wraplength=420, justify="left", padx=10, pady=7, font=("Segoe UI", 9)).pack()
        except Exception: self.tip = None
    def _hide(self, _e=None):
        if self.after_id:
            try: self.widget.after_cancel(self.after_id)
            except Exception: pass
            self.after_id = None
        if self.tip:
            try: self.tip.destroy()
            except Exception: pass
            self.tip = None


def _attach_tip(w: tk.Widget, fn: Callable[[], str]) -> None:
    if getattr(w, "_v34_tip", False): return
    try: Tooltip(w, fn); setattr(w, "_v34_tip", True)
    except Exception: pass


def _crawl(w: tk.Widget) -> None:
    try: children = w.winfo_children()
    except Exception: return
    for ch in children:
        try:
            if isinstance(ch, tk.Button): _attach_tip(ch, lambda b=ch: _tip(str(b.cget("text"))))
        except Exception: pass
        _crawl(ch)


def _help_text(key: str) -> str:
    es_title, en_title, es_purpose, en_purpose = SCREENS.get(key, SCREENS["help"])
    labels = [
        ("Qué hace", "What it does"), ("Cuándo usar", "When to use"), ("Entradas", "Inputs"), ("Salidas", "Outputs"),
        ("Estados", "States"), ("Primer botón", "First button"), ("Límite", "Limit"), ("Siguiente acción", "Next action"),
    ]
    generic_es = [es_purpose, "Úsala cuando necesites decidir el siguiente paso seguro.", "Lee reportes, estado dinámico y archivos locales.", "Genera o abre artefactos revisables.", "LISTO/READY = disponible; LAB_READY=0 = no avanzar automáticamente.", "Abrir siguiente recomendado, paquete experto o matriz de brechas.", "No equivale a validación biológica, recomendación externa ni uso directo.", "Revisar evidencia faltante y preparar revisión externa."]
    generic_en = [en_purpose, "Use it when you need to decide the next safe step.", "Reads reports, dynamic status and local files.", "Generates or opens reviewable artifacts.", "LISTO/READY = available; LAB_READY=0 = do not advance automatically.", "Open next recommended, expert package or gap matrix.", "Does not equal biological validation, external recommendation or direct use.", "Review missing evidence and prepare external review."]
    body = generic_en if _en() else generic_es
    title = en_title if _en() else es_title
    out = [title, "=" * len(title), ""]
    for i, text in enumerate(body):
        lab = labels[i][1 if _en() else 0]
        out += [lab, "-" * len(lab), text, ""]
    out += [_note(), "", _txt("Vocabulario seguro: hipótesis computacional, paquete para revisión experta, pendiente de evidencia experimental, no uso directo.", "Safe vocabulary: computational hypothesis, expert-review package, pending experimental evidence, no direct use.")]
    return "\n".join(out)


def _open_context(owner: tk.Widget, key: str) -> None:
    title = SCREENS.get(key, SCREENS["help"])[1 if _en() else 0]
    win = tk.Toplevel(owner); win.title("❔ " + title); win.geometry("760x620"); win.minsize(620, 460)
    try: win.transient(owner.winfo_toplevel())
    except Exception: pass
    head = tk.Frame(win, bg="#0b1628"); head.pack(fill="x")
    tk.Label(head, text="❔ " + title, bg="#0b1628", fg="#e0f2fe", font=("Segoe UI", 15, "bold")).pack(side="left", padx=14, pady=10)
    tk.Button(head, text=_txt("Help Center visual", "Visual Help Center"), command=lambda: _open_help_center(owner), bg="#2563eb", fg="white", relief="flat", cursor="hand2", padx=10, pady=5).pack(side="right", padx=12, pady=8)
    frame = tk.Frame(win); frame.pack(fill="both", expand=True)
    text = tk.Text(frame, wrap="word", font=("Segoe UI", 10), padx=12, pady=10); text.pack(side="left", fill="both", expand=True)
    sb = tk.Scrollbar(frame, command=text.yview); sb.pack(side="right", fill="y"); text.configure(yscrollcommand=sb.set)
    text.insert("1.0", _help_text(key)); text.configure(state="disabled")


def _draw(canvas: tk.Canvas) -> None:
    canvas.delete("all"); width = max(760, canvas.winfo_width() or 760); y = 20; lang = "en" if _en() else "es"
    canvas.create_text(24, y, anchor="nw", text=_txt("Centro de ayuda visual CONN-CURE V34", "CONN-CURE V34 Visual Help Center"), fill="#0f172a", font=("Segoe UI", 18, "bold")); y += 42
    canvas.create_rectangle(20, y, width - 30, y + 92, fill="#fff7ed", outline="#f59e0b"); canvas.create_text(34, y + 14, anchor="nw", text=_note(), fill="#7c2d12", font=("Segoe UI", 9), width=width - 80); y += 112
    for i, (name, flow) in enumerate(DIAGRAMS[lang], 1):
        canvas.create_rectangle(20, y, width - 30, y + 84, fill="#eff6ff" if i % 2 else "#f0fdf4", outline="#60a5fa")
        canvas.create_text(38, y + 12, anchor="nw", text=f"{i}. {name}", fill="#0f172a", font=("Segoe UI", 12, "bold"))
        canvas.create_text(38, y + 42, anchor="nw", text=flow, fill="#1e293b", font=("Segoe UI", 10), width=width - 90); y += 98
    canvas.configure(scrollregion=(0, 0, width, y + 40))


def _open_help_center(owner: tk.Widget) -> None:
    win = tk.Toplevel(owner); win.title(_txt("❔ Centro de ayuda visual V34", "❔ V34 Visual Help Center")); win.geometry("900x700")
    frame = tk.Frame(win); frame.pack(fill="both", expand=True); canvas = tk.Canvas(frame, bg="#f8fafc", highlightthickness=0); canvas.pack(side="left", fill="both", expand=True)
    sb = tk.Scrollbar(frame, orient="vertical", command=canvas.yview); sb.pack(side="right", fill="y"); canvas.configure(yscrollcommand=sb.set)
    canvas.bind("<Configure>", lambda _e: _draw(canvas)); _draw(canvas)


def _add_help_button(widget: tk.Widget, key: str) -> None:
    if widget is None or getattr(widget, "_v34_help_button", False): return
    try:
        setattr(widget, "_v34_help_button", True)
        btn = tk.Button(widget, text=_txt("❔ Ayuda", "❔ Help"), command=lambda: _open_context(widget, key), bg="#f59e0b", fg="#111827", relief="flat", cursor="hand2", font=("Segoe UI", 8, "bold"), padx=8, pady=3, bd=0)
        btn.place(relx=1.0, x=-8, y=8, anchor="ne")
        _attach_tip(btn, lambda: _txt("Ayuda contextual de esta ventana.", "Contextual help for this screen."))
    except Exception: pass


def _selected_key(self: Any) -> str:
    try: selected = str(self.notebook.select())
    except Exception: return "help"
    for attr, key in [("discovery_map_panel","route_main"),("stages_panel","route_main"),("process_center_panel","process_center"),("candidate_factory_panel","candidates"),("v30_research_panel","cure_path"),("atlas_panel","big_data"),("v3d_panel","safety"),("risk_panel","safety"),("experts_panel","experts"),("outreach_panel","experts"),("timestamps_panel","ip")]:
        try:
            if str(getattr(self, attr, "")) == selected: return key
        except Exception: pass
    return "help"


def _install_buttons(self: Any) -> None:
    for attr, key in [("discovery_map_panel","route_main"),("stages_panel","route_main"),("process_center_panel","process_center"),("candidate_factory_panel","candidates"),("v30_research_panel","cure_path"),("atlas_panel","big_data"),("v3d_panel","safety"),("risk_panel","safety"),("experts_panel","experts"),("outreach_panel","experts"),("timestamps_panel","ip")]:
        try:
            panel = getattr(self, attr, None)
            if panel is not None: _add_help_button(panel, key)
        except Exception: pass


def _install_header(self: Any) -> None:
    if getattr(self, "_v34_header_help", False) or not hasattr(self, "_header"): return
    try:
        self._v34_header_help = True
        btn = tk.Button(self._header, text=_txt("❔ Ayuda", "❔ Help"), command=lambda: _open_context(self.root, _selected_key(self)), font=("Segoe UI", 8, "bold"), relief="flat", padx=8, pady=3, cursor="hand2", borderwidth=0, bg="#f59e0b", fg="#111827")
        btn.pack(side="right", padx=3, pady=10); self._v34_header_help_button = btn
    except Exception: pass


def _install_help_tab(self: Any) -> None:
    if getattr(self, "_v34_help_tab", False) or not hasattr(self, "notebook"): return
    try:
        self._v34_help_tab = True; frame = tk.Frame(self.notebook, bg="#f8fafc"); canvas = tk.Canvas(frame, bg="#f8fafc", highlightthickness=0); canvas.pack(side="left", fill="both", expand=True)
        sb = tk.Scrollbar(frame, orient="vertical", command=canvas.yview); sb.pack(side="right", fill="y"); canvas.configure(yscrollcommand=sb.set); canvas.bind("<Configure>", lambda _e: _draw(canvas))
        self.notebook.add(frame, text=_txt("❔ Ayuda V34", "❔ V34 Help")); _draw(canvas)
    except Exception: pass


def _patch_menu(self: Any) -> None:
    try:
        menu = getattr(self, "_menu_help", None)
        if menu is not None and not getattr(self, "_v34_menu", False):
            self._v34_menu = True; menu.add_separator()
            menu.add_command(label=_txt("❔ Ayuda de esta pantalla", "❔ Help for this screen"), command=lambda: _open_context(self.root, _selected_key(self)))
            menu.add_command(label=_txt("🧭 Centro de ayuda visual V34", "🧭 V34 Visual Help Center"), command=lambda: _open_help_center(self.root))
    except Exception: pass


def apply_v34_contextual_help_patch(MainWindow: Any) -> None:
    global _PATCHED
    if _PATCHED or getattr(MainWindow, "_v34_contextual_help_patch", False): return
    _PATCHED = True; original_build_ui = MainWindow._build_ui; original_apply_lang = getattr(MainWindow, "_apply_lang", None)
    def build_ui_v34(self):
        original_build_ui(self)
        try: self.root.minsize(960, 640); self.notebook.pack_configure(padx=3, pady=3)
        except Exception: pass
        _install_header(self); _install_buttons(self); _install_help_tab(self); _patch_menu(self); _crawl(self.root)
        try: self.root.after(700, lambda: (_install_buttons(self), _crawl(self.root)))
        except Exception: pass
    def apply_lang_v34(self):
        if callable(original_apply_lang): original_apply_lang(self)
        try:
            if hasattr(self, "_v34_header_help_button"): self._v34_header_help_button.configure(text=_txt("❔ Ayuda", "❔ Help"))
        except Exception: pass
    MainWindow._build_ui = build_ui_v34
    if callable(original_apply_lang): MainWindow._apply_lang = apply_lang_v34
    MainWindow._v34_contextual_help_patch = True
