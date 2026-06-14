"""
experts_panel.py — Pestana "Expertos" del GUI CONN-CURE.

Contiene tres sub-vistas en notebook anidado:

  1. 📋 Feedback Tracker  — registro de expertos contactados, respuestas y acciones
  2. 🧪 Biological Models — matriz de modelos experimentales (APA tissue, HAC15, etc.)
  3. 🗺️ Experimental Roadmap — flujo: computational → presentation → immunogenicity → terapia

Refleja la separacion Presentation / Immunogenicity como rutas distintas.
"""
from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime
from tkinter import filedialog, messagebox

import tkinter as tk
from tkinter import ttk

from gui.drawer_notebook import DrawerNotebook

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k):
            return k
    i18n = _Stub()  # type: ignore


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


IP_REGISTROS = Path("C:/DATA_LEAD_EC/IP_REGISTROS")
TRACKER_DIR = IP_REGISTROS / "04_OUTREACH_CIENTIFICO" / "_TRACKER"
TRACKER_JSON = TRACKER_DIR / "expert_feedback.json"


STATUS_LABELS = {
    "ready_to_send":          ("Listo para enviar",    "#7f8c8d"),  # gris
    "sent_no_response":       ("Enviado, sin respuesta", "#d68910"),  # naranja
    "responded_positive_waiting_2nd": ("Respondio +, esperando 2da", "#16a085"),  # teal
    "responded_referral":     ("Respondio con referral",  "#16a085"),
    "responded_neutral":      ("Respondio neutral",     "#5d6d7e"),
    "responded_negative":     ("Respondio - (descartar)", "#c0392b"),
    "redirected":             ("Redirigio a otro PI",   "#7f8c8d"),
    "follow_up_due":          ("Follow-up pendiente",   "#d68910"),
}


# ============== SUB-VISTA 1: Feedback Tracker ==============
class FeedbackTrackerView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#1c1f26")
        self._build_ui()
        self.after(100, self.refresh)

    def _build_ui(self):
        # Header + botones
        top = tk.Frame(self, bg="#1c1f26")
        top.pack(fill="x", padx=12, pady=(8, 4))
        tk.Label(top, text=_t("expert_tracker_title", "Expert Feedback Tracker"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        tk.Label(top, text=_t("expert_tracker_subtitle",
                              "Registro de expertos contactados, respuestas y acciones."),
                 font=("Segoe UI", 9, "italic"),
                 fg="#95a5a6", bg="#1c1f26").pack(side="left", padx=(12, 0))

        btns = tk.Frame(self, bg="#1c1f26")
        btns.pack(fill="x", padx=12, pady=4)
        ttk.Button(btns, text=_t("tracker_btn_add", "+ Añadir experto"),
                   command=self.add_entry).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text=_t("tracker_btn_edit", "Editar seleccionado"),
                   command=self.edit_entry).pack(side="left", padx=6)
        ttk.Button(btns, text=_t("tracker_btn_refresh", "Refrescar"),
                   command=self.refresh).pack(side="left", padx=6)
        ttk.Button(btns, text=_t("tracker_btn_export", "Exportar CSV"),
                   command=self.export_csv).pack(side="right")

        # Tabla
        tbl_frame = tk.Frame(self, bg="#1c1f26")
        tbl_frame.pack(fill="both", expand=True, padx=12, pady=(4, 8))
        cols = ("id", "name", "affiliation", "area", "contact",
                "response", "status", "priority")
        self.tree = ttk.Treeview(tbl_frame, columns=cols, show="headings", height=12)
        headers = [
            ("id", "ID", 36),
            ("name", "Experto", 150),
            ("affiliation", "Institución", 180),
            ("area", "Área", 220),
            ("contact", "Contacto", 90),
            ("response", "Respuesta", 90),
            ("status", "Estado", 200),
            ("priority", "Prio", 60),
        ]
        for c, lbl, w in headers:
            self.tree.heading(c, text=lbl)
            self.tree.column(c, width=w, anchor="w" if c in ("name", "affiliation", "area", "status") else "center")
        for st_key, (_, color) in STATUS_LABELS.items():
            self.tree.tag_configure(st_key, foreground=color)
        vsb = ttk.Scrollbar(tbl_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.edit_entry())

        # Panel detalle abajo
        detail_frame = tk.LabelFrame(self, text=_t("tracker_detail_title", "Detalle del experto seleccionado"),
                                     bg="#1c1f26", fg="#ecf0f1", font=("Segoe UI", 9, "bold"))
        detail_frame.pack(fill="x", padx=12, pady=(4, 10))
        self.detail_text = tk.Text(detail_frame, bg="#0e1116", fg="#ecf0f1",
                                   font=("Segoe UI", 9), wrap="word", height=6,
                                   state="disabled")
        self.detail_text.pack(fill="both", expand=True, padx=4, pady=4)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _load(self) -> dict:
        if not TRACKER_JSON.exists():
            return {"entries": []}
        try:
            return json.loads(TRACKER_JSON.read_text(encoding="utf-8"))
        except Exception:
            return {"entries": []}

    def _save(self, data: dict):
        TRACKER_JSON.parent.mkdir(parents=True, exist_ok=True)
        TRACKER_JSON.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                                 encoding="utf-8")

    def refresh(self):
        for it in self.tree.get_children():
            self.tree.delete(it)
        data = self._load()
        for e in data.get("entries", []):
            st_key = e.get("status", "ready_to_send")
            status_label, _ = STATUS_LABELS.get(st_key, (st_key, "#7f8c8d"))
            self.tree.insert("", "end", values=(
                e.get("id", "?"),
                e.get("expert_name", ""),
                e.get("affiliation", ""),
                e.get("area", "")[:45],
                e.get("contact_date", "—") or "—",
                e.get("response_date", "—") or "—",
                status_label,
                e.get("priority", "—"),
            ), tags=(st_key,))

    def _on_select(self, _evt=None):
        sel = self.tree.selection()
        if not sel:
            return
        eid = int(self.tree.item(sel[0])["values"][0])
        data = self._load()
        entry = next((e for e in data["entries"] if e.get("id") == eid), None)
        if not entry:
            return
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        txt = (
            f"Experto: {entry.get('expert_name','')}  ({entry.get('affiliation','')})\n"
            f"Área: {entry.get('area','')}\n"
            f"Canal: {entry.get('channel','')}\n"
            f"Contacto: {entry.get('contact_date','—')}   Respuesta: {entry.get('response_date','—')}\n"
            f"Estado: {entry.get('status','')}   Prioridad: {entry.get('priority','—')}\n"
            f"\n--- LO QUE RECOMENDÓ ---\n{entry.get('what_recommended','(pendiente)')}\n"
            f"\n--- ACCIÓN DERIVADA ---\n{entry.get('derived_action','(pendiente)')}\n"
            f"\n--- NOTAS ---\n{entry.get('notes','')}"
        )
        self.detail_text.insert("1.0", txt)
        self.detail_text.configure(state="disabled")

    def add_entry(self):
        self._open_editor(None)

    def edit_entry(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(i18n.t("ui_select"), "Selecciona una fila primero.")
            return
        eid = int(self.tree.item(sel[0])["values"][0])
        self._open_editor(eid)

    def _open_editor(self, eid: int | None):
        data = self._load()
        if eid is None:
            entry = {"id": max([e["id"] for e in data["entries"]] + [0]) + 1,
                     "expert_name": "", "affiliation": "", "area": "",
                     "contact_date": "", "response_date": "", "channel": "email",
                     "what_recommended": "", "derived_action": "",
                     "status": "ready_to_send", "priority": "medium", "notes": ""}
            is_new = True
        else:
            entry = next((e for e in data["entries"] if e["id"] == eid), None)
            if not entry:
                return
            is_new = False

        win = tk.Toplevel(self)
        win.title(f"{'Añadir' if is_new else 'Editar'} experto")
        win.configure(bg="#1c1f26")
        win.geometry("700x520")

        fields = [
            ("expert_name", "Nombre del experto", "entry"),
            ("affiliation", "Institución", "entry"),
            ("area", "Área de expertise", "entry"),
            ("channel", "Canal (email/forum/etc)", "entry"),
            ("contact_date", "Fecha contacto (YYYY-MM-DD)", "entry"),
            ("response_date", "Fecha respuesta (YYYY-MM-DD)", "entry"),
            ("priority", "Prioridad (high/medium/low)", "entry"),
            ("status", "Estado", "combo"),
            ("what_recommended", "Qué recomendó (lo que dijo)", "text"),
            ("derived_action", "Acción derivada (qué hago con eso)", "text"),
            ("notes", "Notas internas", "text"),
        ]

        widgets = {}
        for idx, (key, label, kind) in enumerate(fields):
            tk.Label(win, text=label, bg="#1c1f26", fg="#ecf0f1",
                     font=("Segoe UI", 9)).grid(row=idx, column=0,
                                                 sticky="nw", padx=8, pady=3)
            if kind == "entry":
                w = ttk.Entry(win, width=60)
                w.insert(0, str(entry.get(key, "")))
            elif kind == "combo":
                w = ttk.Combobox(win, values=list(STATUS_LABELS.keys()), width=58)
                w.set(entry.get(key, "ready_to_send"))
            else:
                w = tk.Text(win, height=3, width=60, bg="#0e1116", fg="#ecf0f1",
                            font=("Segoe UI", 9), wrap="word")
                w.insert("1.0", entry.get(key, ""))
            w.grid(row=idx, column=1, sticky="w", padx=8, pady=3)
            widgets[key] = (w, kind)

        def save():
            for key, (w, kind) in widgets.items():
                if kind == "text":
                    entry[key] = w.get("1.0", "end").strip()
                else:
                    entry[key] = w.get().strip()
            if is_new:
                data["entries"].append(entry)
            else:
                for i, e in enumerate(data["entries"]):
                    if e["id"] == eid:
                        data["entries"][i] = entry
                        break
            self._save(data)
            self.refresh()
            win.destroy()

        btnf = tk.Frame(win, bg="#1c1f26")
        btnf.grid(row=len(fields), column=0, columnspan=2, pady=12)
        ttk.Button(btnf, text=i18n.t("ui_save"), command=save).pack(side="left", padx=6)
        ttk.Button(btnf, text=i18n.t("ui_cancel"), command=win.destroy).pack(side="left", padx=6)

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialdir=str(TRACKER_DIR),
            initialfile=f"expert_feedback_{datetime.now():%Y%m%d_%H%M}.csv",
        )
        if not path:
            return
        import csv
        data = self._load()
        cols = ["id", "expert_name", "affiliation", "area", "channel",
                "contact_date", "response_date", "status", "priority",
                "what_recommended", "derived_action", "notes"]
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for e in data["entries"]:
                w.writerow({k: e.get(k, "") for k in cols})
        messagebox.showinfo(i18n.t("ui_exported"), f"CSV guardado en:\n{path}")


# ============== SUB-VISTA 2: Biological Models Matrix ==============
MODELS_DATA = [
    {
        "model": "APA tumor tissue (CYP11B2+)",
        "use_for": "Presentation in real biological context. Highest relevance.",
        "risk": "Difficult to obtain. Requires APA biobank + HLA typing.",
        "cost": "High",
        "validates_route": "A (Presentation)",
        "priority": 1,
    },
    {
        "model": "HAC15 cell line",
        "use_for": "Proof-of-concept; expresses CYP11B2. Faster than tumor.",
        "risk": "May not represent APA driver mutations natively. Need engineered overexpression.",
        "cost": "Medium",
        "validates_route": "A (Presentation)",
        "priority": 2,
    },
    {
        "model": "H295R cell line",
        "use_for": "Adrenocortical reference; broad steroidogenesis.",
        "risk": "Adrenocortical carcinoma context, NOT APA. Useful as reference, not as primary model.",
        "cost": "Medium",
        "validates_route": "A (Presentation)",
        "priority": 3,
    },
    {
        "model": "HLA-engineered K562 / TAP-deficient cells",
        "use_for": "Clean HLA-binding readout. Controls.",
        "risk": "Artificial; no native APA biology.",
        "cost": "Low-Medium",
        "validates_route": "A (Presentation, controlled)",
        "priority": 4,
    },
    {
        "model": "Normal adrenal cortex tissue",
        "use_for": "Off-target/safety negative control. Critical for adrenal pathway safety.",
        "risk": "Limited availability. Important to differentiate APA vs normal.",
        "cost": "Medium",
        "validates_route": "A (Specificity control)",
        "priority": 5,
    },
    {
        "model": "PBMC from APA patients",
        "use_for": "T-cell repertoire / activation assays (Route B).",
        "risk": "Requires patient consent + cell therapy ethics. Complex.",
        "cost": "High",
        "validates_route": "B (Immunogenicity)",
        "priority": 6,
    },
    {
        "model": "TIL (tumor-infiltrating lymphocytes)",
        "use_for": "Antigen-experienced T-cell recognition. Strongest immunogenicity evidence.",
        "risk": "TIL from APA is unusual (low immune infiltrate expected). May not exist.",
        "cost": "Very high",
        "validates_route": "B (Immunogenicity)",
        "priority": 7,
    },
]


class BiologicalModelsView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#1c1f26")
        self._build_ui()

    def _build_ui(self):
        top = tk.Frame(self, bg="#1c1f26")
        top.pack(fill="x", padx=12, pady=(8, 4))
        tk.Label(top, text=_t("models_title", "Biological Models Matrix"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        tk.Label(top, text=_t("models_subtitle",
                              "Modelos experimentales: qué sirven, riesgo, ruta que validan."),
                 font=("Segoe UI", 9, "italic"),
                 fg="#95a5a6", bg="#1c1f26").pack(side="left", padx=(12, 0))

        tbl_frame = tk.Frame(self, bg="#1c1f26")
        tbl_frame.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        cols = ("priority", "model", "use_for", "risk", "cost", "route")
        tree = ttk.Treeview(tbl_frame, columns=cols, show="headings", height=10)
        for c, lbl, w in [
            ("priority", "#", 30),
            ("model", "Modelo", 230),
            ("use_for", "Sirve para", 280),
            ("risk", "Riesgo", 260),
            ("cost", "Costo", 90),
            ("route", "Ruta", 150),
        ]:
            tree.heading(c, text=lbl)
            tree.column(c, width=w, anchor="w" if c in ("model", "use_for", "risk", "route") else "center")
        tree.tag_configure("routeA", foreground="#16a085")
        tree.tag_configure("routeB", foreground="#d68910")
        for m in MODELS_DATA:
            tag = "routeA" if m["validates_route"].startswith("A") else "routeB"
            tree.insert("", "end", values=(
                m["priority"], m["model"], m["use_for"], m["risk"],
                m["cost"], m["validates_route"]), tags=(tag,))
        vsb = ttk.Scrollbar(tbl_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Legenda
        lg = tk.Frame(self, bg="#1c1f26")
        lg.pack(fill="x", padx=12, pady=(0, 10))
        self._route_a_lbl = tk.Label(lg, text=i18n.t("exp_route_a"), fg="#16a085",
                 bg="#1c1f26", font=("Segoe UI", 9, "bold"))
        self._route_a_lbl.pack(side="left", padx=(0, 12))
        self._route_b_lbl = tk.Label(lg, text=i18n.t("exp_route_b"), fg="#d68910",
                 bg="#1c1f26", font=("Segoe UI", 9, "bold"))
        self._route_b_lbl.pack(side="left")


# ============== SUB-VISTA 3: Experimental Roadmap ==============
ROADMAP = """
                    +-------------------------------------+
                    |    COMPUTATIONAL CANDIDATES         |
                    |    (CONN-CURE pipeline)             |
                    |    8 candidates, 4 in cocktail      |
                    +-----------------+-------------------+
                                      |
                                      v
                    +-------------------------------------+
                    |    HLA BINDING / PROCESSING / SAFETY|
                    |    Dim 1: IEDB ligand cross-check   |
                    |    Dim 2: Stability proxy           |
                    +-----------------+-------------------+
                                      |
                                      v
                    +-------------------------------------+
                    |    pMHC STRUCTURAL FEASIBILITY      |
                    |    AlphaFold (DONE: 3 leads, pLDDT>90)
                    +-----------------+-------------------+
                                      |
                                      v
                    +======================================+
                    ||  RUTA A — PRESENTATION             ||
                    ||  Immunopeptidomics on APA/adrenal  ||
                    ||  context (Purcell guidance)        ||
                    ||  Pending: Gomez-Sanchez biology    ||
                    +========+=============================+
                             |
                             | (only if Route A positive)
                             v
                    +======================================+
                    ||  RUTA B — IMMUNOGENICITY           ||
                    ||  PBMC / TIL T-cell screening       ||
                    ||  Dim 3: Calis 2013 (TCR-face)      ||
                    ||  Dim 4: anchor position role        ||
                    +========+=============================+
                             |
                             v
                    +-------------------------------------+
                    |    APA vs NORMAL ADRENAL SPECIFICITY|
                    |    Off-target safety panel          |
                    +-----------------+-------------------+
                                      |
                                      v
                    +-------------------------------------+
                    |    THERAPEUTIC CONCEPT              |
                    |    (only after ALL above validated) |
                    +-------------------------------------+

REGLAS:
- NUNCA hablar de "therapeutic" o "vaccine" antes del paso final.
- Ruta A se valida ANTES que Ruta B (immunopept es mas barata y definitiva).
- Cada flecha hacia abajo = decision con datos reales, NO suposicion.
- Si Ruta A da negativo → reformular hipotesis, no continuar a Ruta B.
"""


class RoadmapView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#1c1f26")
        self._build_ui()

    def _build_ui(self):
        top = tk.Frame(self, bg="#1c1f26")
        top.pack(fill="x", padx=12, pady=(8, 4))
        tk.Label(top, text=_t("roadmap_title", "Experimental Roadmap"),
                 font=("Segoe UI", 12, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        tk.Label(top, text=_t("roadmap_subtitle",
                              "Flujo secuencial: computational → presentation (A) → immunogenicity (B) → therapeutic."),
                 font=("Segoe UI", 9, "italic"),
                 fg="#95a5a6", bg="#1c1f26").pack(side="left", padx=(12, 0))

        text_frame = tk.Frame(self, bg="#1c1f26")
        text_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        txt = tk.Text(text_frame, bg="#0e1116", fg="#ecf0f1",
                      font=("Cascadia Mono", 10), wrap="none")
        vsb = ttk.Scrollbar(text_frame, orient="vertical", command=txt.yview)
        hsb = ttk.Scrollbar(text_frame, orient="horizontal", command=txt.xview)
        txt.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        txt.insert("1.0", ROADMAP)
        txt.configure(state="disabled")
        txt.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)


# ============== Panel principal con sub-notebook ==============
class ExpertsPanel(tk.Frame):
    """Pestana Expertos con 3 sub-vistas."""

    def __init__(self, parent, project_dir: Path | None = None):
        super().__init__(parent, bg="#1c1f26")
        self.project_dir = project_dir
        self._build_ui()

    def _build_ui(self):
        self._sub_drawer = DrawerNotebook(
            self,
            title=i18n.t("exp_header"),
            accent="#d68910",
            drawer_width=255,
            level=3,
            start_open=False,
            navigation_visible=False,
        )
        self._sub_drawer.pack(fill="both", expand=True, padx=4, pady=4)
        sub = self._sub_drawer.notebook

        self.tracker_view = FeedbackTrackerView(sub)
        self._sub_drawer.add_tab(
            self.tracker_view,
            "experts_subtab_tracker",
            fallback="📋  Feedback Tracker",
        )

        self.models_view = BiologicalModelsView(sub)
        self._sub_drawer.add_tab(
            self.models_view,
            "experts_subtab_models",
            fallback="🧪  Biological Models",
        )

        self.roadmap_view = RoadmapView(sub)
        self._sub_drawer.add_tab(
            self.roadmap_view,
            "experts_subtab_roadmap",
            fallback="🗺️  Experimental Roadmap",
        )

    def apply_lang(self):
        for attr, key in (("_route_a_lbl", "exp_route_a"), ("_route_b_lbl", "exp_route_b")):
            lbl = getattr(self, attr, None)
            if lbl is not None:
                try:
                    lbl.configure(text=i18n.t(key))
                except Exception:
                    pass
        self._sub_drawer.refresh_labels()

    def select_tab(self, label_or_index: int | str) -> None:
        self._sub_drawer.select_tab(label_or_index)
