"""Candidate Factory panel + Evidence Matrix (APA Predictive Model).

Surfaces the rich APA model candidate table IN THE GUI (no hidden-only files):
the 6 evidence axes, why-status, next-evidence and lab_ready=False per candidate.
Conservative: computational hypotheses for expert review. NEVER lab-ready or safety-established.
The V35 patch may override run_factory/load_report/open_results; this _build keeps
self.status/self.text so those overrides keep working.
"""
import json
import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import gui.i18n as i18n

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "V29_CANDIDATE_FACTORY_REPORT.md"
APA_DIR = ROOT / "branches" / "apa_predictive_model" / "reports"
APA_SUMMARY = APA_DIR / "apa_model_summary.json"
APA_HTML = APA_DIR / "apa_model_report.html"
APA_DOSSIER = APA_DIR / "candidate_dossiers.md"

# (clave en el dict del candidato, encabezado corto, ancho)
MATRIX_COLS = [
    ("gene", "Gen / Target", 90),
    ("apa_specificity", "APA spec.", 80),
    ("normal_adrenal_penalty", "Penal. adrenal", 95),
    ("whole_body_offtarget_penalty", "Off-target", 80),
    ("cross_dataset_consistency", "X-dataset", 95),
    ("surface_evidence", "Superficie", 90),
    ("model_importance", "Import.", 70),
    ("candidate_validation_score", "Score", 55),
    ("final_status", "Estado (computacional)", 165),
    ("lab_ready", "lab_ready", 70),
]

MATRIX_LABELS_EN = {
    "gene": "Gene / Target",
    "apa_specificity": "APA spec.",
    "normal_adrenal_penalty": "Adrenal penalty",
    "whole_body_offtarget_penalty": "Off-target",
    "cross_dataset_consistency": "X-dataset",
    "surface_evidence": "Surface",
    "model_importance": "Import.",
    "candidate_validation_score": "Score",
    "final_status": "Status (computational)",
    "lab_ready": "lab_ready",
}

CF_TEXT = {
    "es": {
        "detail_placeholder": (
            "Selecciona un candidato para ver: por que este estado, por que no es "
            "'primary', y que evidencia falta."
        ),
        "matrix_empty": "Matriz vacia: corre 'Re-ranking APA (modelo)' para generarla.",
        "read_error": "No se pudo leer el reporte APA: {error}",
        "model_unavailable": "modelo no disponible",
        "matrix_loaded": (
            "Matriz cargada: {n} candidatos - {auc} - lab_ready=False - "
            "clic en una fila para el detalle."
        ),
        "why": "POR QUE",
        "why_not_primary": "POR QUE NO ES 'PRIMARY'",
        "missing_evidence": "EVIDENCIA QUE FALTA",
        "training": "Entrenando modelo APA y reordenando candidatos...",
        "model_error": "Error corriendo el modelo APA",
        "report_missing": "Reporte HTML del modelo APA aun no generado.",
        "dossier_missing": "Ficha de candidatos aun no generada.",
        "run_rerank": "Corre 'Re-ranking APA (modelo)'.",
        "help_title": "Ayuda / Help - Candidate Factory + Evidence Matrix",
        "running_factory": "Ejecutando candidate_factory.portfolio_builder...",
        "fallback_report": "Resumen canonico no generado todavia. Ejecuta la cartera.",
    },
    "en": {
        "detail_placeholder": (
            "Select a candidate to see why this status was assigned, why it is not "
            "'primary', and what evidence is still missing."
        ),
        "matrix_empty": "Empty matrix: run 'APA re-ranking (model)' to generate it.",
        "read_error": "Could not read the APA report: {error}",
        "model_unavailable": "model unavailable",
        "matrix_loaded": (
            "Matrix loaded: {n} candidates - {auc} - lab_ready=False - "
            "click a row for details."
        ),
        "why": "WHY",
        "why_not_primary": "WHY IT IS NOT 'PRIMARY'",
        "missing_evidence": "MISSING EVIDENCE",
        "training": "Training APA model and re-ranking candidates...",
        "model_error": "Error running the APA model",
        "report_missing": "APA model HTML report has not been generated yet.",
        "dossier_missing": "Candidate dossier has not been generated yet.",
        "run_rerank": "Run 'APA re-ranking (model)'.",
        "help_title": "Help / Ayuda - Candidate Factory + Evidence Matrix",
        "running_factory": "Running candidate_factory.portfolio_builder...",
        "fallback_report": "Canonical summary has not been generated yet. Run the portfolio.",
    },
}


def _eng() -> bool:
    try:
        return i18n.is_english()
    except Exception:
        return False


def _cf_text(key: str, **kwargs) -> str:
    lang = "en" if _eng() else "es"
    value = CF_TEXT[lang].get(key, key)
    return value.format(**kwargs) if kwargs else value


def _matrix_label(key: str, fallback: str) -> str:
    if _eng():
        return MATRIX_LABELS_EN.get(key, fallback)
    return fallback

HELP_ES = (
    "QUÉ ES esta pantalla:\n"
    "  Cartera de hipótesis COMPUTACIONALES (Candidate Factory) y la Matriz de\n"
    "  Evidencia del modelo predictivo APA (APA vs adrenal normal ZG/ZF, GSE64957,\n"
    "  regresión logística regularizada, validación leave-one-patient-out).\n\n"
    "QUÉ HACE cada botón:\n"
    "  • Ejecutar cartera: corre Candidate Factory (genera hipótesis).\n"
    "  • Re-ranking APA (modelo): entrena el modelo y reordena candidatos.\n"
    "  • Refrescar matriz: recarga la tabla desde el último reporte.\n"
    "  • Abrir reporte / ficha: abre el HTML / la ficha de evidencia por candidato.\n\n"
    "CÓMO LEER la tabla (cada candidato):\n"
    "  APA spec. = cuánto separa APA de adrenal normal (modelo).\n"
    "  Penal. adrenal / Off-target = riesgo en adrenal normal / órganos vitales.\n"
    "  X-dataset = consistencia con un 2º dataset (not_available hasta tener uno).\n"
    "  Superficie = confirmed (HPA) > annotated (anotación) > unknown > no.\n"
    "  Estado: RED / AMBER-HYPOTHESIS / GREEN-COMPUTATIONAL / EXPERT-REVIEW-READY.\n"
    "  Hacé clic en una fila para ver POR QUÉ ese estado y QUÉ EVIDENCIA FALTA.\n\n"
    "LO QUE ESTA PANTALLA *NO* PRUEBA:\n"
    "  No es lab-ready. No establece seguridad ni evidencia biológica.\n"
    "  El máximo estado es EXPERT-REVIEW-READY (hipótesis para revisión experta).\n"
    "  lab_ready = False siempre, hasta que haya evidencia externa real (IHC/MS)."
)

HELP_EN = (
    "WHAT this screen is:\n"
    "  Portfolio of COMPUTATIONAL hypotheses (Candidate Factory) plus the Evidence\n"
    "  Matrix of the APA predictive model (APA vs normal adrenal ZG/ZF, GSE64957,\n"
    "  regularized logistic regression, leave-one-patient-out validation).\n\n"
    "WHAT each button does:\n"
    "  • Run portfolio: runs Candidate Factory (generates hypotheses).\n"
    "  • APA re-ranking (model): trains the model and re-ranks candidates.\n"
    "  • Refresh matrix: reloads the table from the latest report.\n"
    "  • Open report / dossier: opens the HTML / per-candidate evidence sheet.\n\n"
    "HOW to read the table (per candidate):\n"
    "  APA spec. = how well it separates APA from normal adrenal (model).\n"
    "  Adrenal/Off-target penalty = risk in normal adrenal / vital organs.\n"
    "  X-dataset = consistency with a 2nd dataset (not_available until one exists).\n"
    "  Surface = confirmed (HPA) > annotated > unknown > no.\n"
    "  Click a row to see WHY that status and WHAT EVIDENCE IS MISSING.\n\n"
    "WHAT this screen does *NOT* prove:\n"
    "  Not lab-ready. Safety and biological evidence are not established.\n"
    "  Max status is EXPERT-REVIEW-READY (hypotheses for expert review).\n"
    "  lab_ready = False always, until real external evidence exists (IHC/MS)."
)


class CandidateFactoryPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f8fafc")
        self._build()

    def _build(self):
        self._i18n_labels = []   # [(widget, key)]
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x")
        self._title_lbl = tk.Label(header, text=i18n.t("cf_title"),
                 bg="#0f172a", fg="white", font=("Segoe UI", 12, "bold"), pady=8)
        self._title_lbl.pack(side="left", padx=12)
        self._i18n_labels.append((self._title_lbl, "cf_title"))
        self._help_btn = tk.Button(header, text=i18n.t("ui_help_btn"), command=self.show_help,
                  bg="#1e293b", fg="white", relief="flat")
        self._help_btn.pack(side="right", padx=10)
        self._i18n_labels.append((self._help_btn, "ui_help_btn"))

        btns = tk.Frame(self, bg="#e2e8f0")
        btns.pack(fill="x", pady=(0, 6))
        b1 = tk.Button(btns, text=i18n.t("cf_btn_run"), command=self.run_factory,
                  bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"))
        b1.pack(side="left", padx=5, pady=6)
        b2 = tk.Button(btns, text=i18n.t("cf_btn_rerank"), command=self.run_apa_model,
                  bg="#7c3aed", fg="white", font=("Segoe UI", 9, "bold"))
        b2.pack(side="left", padx=5, pady=6)
        b3 = tk.Button(btns, text=i18n.t("cf_btn_refresh"), command=self.load_evidence_matrix,
                  bg="#475569", fg="white")
        b3.pack(side="left", padx=5, pady=6)
        b4 = tk.Button(btns, text=i18n.t("cf_btn_report"), command=self.open_apa_report,
                  bg="#0f766e", fg="white")
        b4.pack(side="left", padx=5, pady=6)
        b5 = tk.Button(btns, text=i18n.t("cf_btn_dossier"), command=self.open_dossier,
                  bg="#0f766e", fg="white")
        b5.pack(side="left", padx=5, pady=6)
        self._i18n_labels += [(b1, "cf_btn_run"), (b2, "cf_btn_rerank"),
                              (b3, "cf_btn_refresh"), (b4, "cf_btn_report"),
                              (b5, "cf_btn_dossier")]

        # Recordatorio conservador SIEMPRE visible
        self._reminder_lbl = tk.Label(self, text=i18n.t("cf_reminder"),
                 bg="#fef9c3", fg="#854d0e", anchor="w", font=("Segoe UI", 9, "bold"))
        self._reminder_lbl.pack(fill="x", padx=10, pady=(0, 4))
        self._i18n_labels.append((self._reminder_lbl, "cf_reminder"))

        self.status = tk.StringVar(value=i18n.t("cf_status_ready"))
        tk.Label(self, textvariable=self.status, bg="#f8fafc", fg="#334155",
                 anchor="w", font=("Segoe UI", 9)).pack(fill="x", padx=10)

        # --- Matriz de Evidencia (tabla) ---
        tree_frame = tk.Frame(self, bg="#f8fafc")
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(2, 4))
        cols = [k for k, _, _ in MATRIX_COLS]
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=12)
        self._configure_matrix_headings()
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        for tag, color in (("RED", "#fecaca"), ("AMBER-HYPOTHESIS", "#fde68a"),
                           ("EXPERT-REVIEW-READY", "#bfdbfe"),
                           ("GREEN-COMPUTATIONAL", "#bbf7d0")):
            self.tree.tag_configure(tag, background=color)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # --- Detalle del candidato seleccionado ---
        self.detail = tk.Text(self, height=6, wrap="word", font=("Segoe UI", 9),
                              bg="#0b1220", fg="#e2e8f0", relief="flat")
        self.detail.pack(fill="x", padx=10, pady=(0, 4))
        self.detail.insert("end", _cf_text("detail_placeholder"))
        self.detail.configure(state="disabled")

        # --- Resumen canónico (texto; usado por el patch V35) ---
        self.text = tk.Text(self, wrap="word", height=8, font=("Consolas", 9))
        self.text.pack(fill="both", expand=False, padx=10, pady=(0, 8))

        self._candidates = []
        self.load_evidence_matrix()
        self.load_report()

    def _configure_matrix_headings(self):
        for key, label, width in MATRIX_COLS:
            self.tree.heading(key, text=_matrix_label(key, label))
            anchor = "w" if key in ("gene", "final_status") else "center"
            self.tree.column(key, width=width, anchor=anchor, stretch=False)

    def _set_detail_placeholder(self):
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", _cf_text("detail_placeholder"))
        self.detail.configure(state="disabled")

    # ---- Matriz de evidencia (APA model) ----
    def load_evidence_matrix(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._candidates = []
        self._configure_matrix_headings()
        if not APA_SUMMARY.exists():
            self.status.set(_cf_text("matrix_empty"))
            return
        try:
            data = json.loads(APA_SUMMARY.read_text(encoding="utf-8"))
        except Exception as exc:
            self.status.set(_cf_text("read_error", error=exc))
            return
        cands = data.get("candidates", []) or []
        self._candidates = cands
        for c in cands:
            values = []
            for key, _, _ in MATRIX_COLS:
                if key == "lab_ready":
                    values.append("False")
                else:
                    values.append(c.get(key, ""))
            self.tree.insert("", "end", values=values,
                             tags=(c.get("final_status", ""),))
        model = data.get("model", {}) or {}
        auc = model.get("cv_auc")
        auc_txt = f"AUC CV {auc:.2f}" if isinstance(auc, (int, float)) else _cf_text("model_unavailable")
        self.status.set(_cf_text("matrix_loaded", n=len(cands), auc=auc_txt))

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        if idx >= len(self._candidates):
            return
        c = self._candidates[idx]
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", f"{c.get('gene','')} — {c.get('final_status','')} "
                           f"(score {c.get('candidate_validation_score','')}/100)\n")
        self.detail.insert("end", f"{_cf_text('why')}: {c.get('why_status','')}\n")
        self.detail.insert("end", f"{_cf_text('why_not_primary')}: {c.get('why_not_primary','')}\n")
        self.detail.insert("end", f"{_cf_text('missing_evidence')}: {c.get('next_evidence_needed','')}\n")
        self.detail.configure(state="disabled")

    def run_apa_model(self):
        self.status.set(_cf_text("training"))
        self.update_idletasks()
        try:
            p = subprocess.run([sys.executable, "-m", "branches.apa_predictive_model"],
                               cwd=str(ROOT), capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            if p.returncode != 0:
                raise RuntimeError(p.stdout + "\n" + p.stderr)
            self.load_evidence_matrix()
        except Exception as exc:
            self.status.set(_cf_text("model_error"))
            messagebox.showerror("APA Predictive Model", str(exc))

    def open_apa_report(self):
        self._open(APA_HTML, _cf_text("report_missing"))

    def open_dossier(self):
        self._open(APA_DOSSIER, _cf_text("dossier_missing"))

    def _open(self, path, missing_msg):
        if not Path(path).exists():
            messagebox.showinfo("CONN-CURE", missing_msg + "\n" + _cf_text("run_rerank"))
            return
        try:
            os.startfile(str(path))
        except Exception:
            import webbrowser
            webbrowser.open(Path(path).as_uri())

    def show_help(self):
        top = tk.Toplevel(self)
        top.title(_cf_text("help_title"))
        top.configure(bg="#0b1220")
        top.geometry("760x580")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                    font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=vsb.set)
        t.insert("end", "═══ ESPAÑOL ═══\n\n" + HELP_ES +
                 "\n\n\n═══ ENGLISH ═══\n\n" + HELP_EN)
        t.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    # ---- métodos base (el patch V35 los puede sobreescribir) ----
    def run_factory(self):
        self.status.set(_cf_text("running_factory"))
        self.update_idletasks()
        try:
            for cmd in ([sys.executable, "-m", "candidate_factory.portfolio_builder"],
                        [sys.executable, "-m", "dynamic_map.status_builder"]):
                p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace")
                if p.returncode != 0:
                    raise RuntimeError(p.stdout + "\n" + p.stderr)
            self.load_report()
            self.load_evidence_matrix()
        except Exception as exc:
            messagebox.showerror("Candidate Factory", str(exc))

    def load_report(self):
        self.text.delete("1.0", "end")
        if REPORT.exists():
            self.text.insert("end", REPORT.read_text(encoding="utf-8", errors="replace"))
        else:
            self.text.insert("end", _cf_text("fallback_report"))

    def open_results(self):
        path = ROOT / "candidate_factory" / "results"
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))
        except Exception:
            messagebox.showinfo(i18n.t("ui_results"), str(path))

    def apply_lang(self):
        for widget, key in getattr(self, "_i18n_labels", []):
            try:
                widget.configure(text=i18n.t(key))
            except Exception:
                pass
        try:
            self.status.set(i18n.t("cf_status_ready"))
        except Exception:
            pass
        try:
            self._configure_matrix_headings()
            self._set_detail_placeholder()
        except Exception:
            pass
        self.load_evidence_matrix()
