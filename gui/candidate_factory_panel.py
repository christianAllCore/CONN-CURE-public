"""Candidate Factory panel + Evidence Matrix (APA Predictive Model).

Surfaces the rich APA model candidate table IN THE GUI (no hidden-only files):
the 6 evidence axes, why-status, next-evidence and lab_ready=False per candidate.
Conservative: computational hypotheses for expert review. NEVER lab-ready/safe/cure.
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
    "  No es lab-ready. No es 'seguro'. No es validación biológica. No es cura.\n"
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
    "  Not lab-ready. Not 'safe'. Not biological validation. Not a cure.\n"
    "  Max status is EXPERT-REVIEW-READY (hypotheses for expert review).\n"
    "  lab_ready = False always, until real external evidence exists (IHC/MS)."
)


class CandidateFactoryPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f8fafc")
        self._build()

    def _build(self):
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x")
        tk.Label(header, text="Candidate Factory + Matriz de Evidencia (APA model)",
                 bg="#0f172a", fg="white", font=("Segoe UI", 12, "bold"),
                 pady=8).pack(side="left", padx=12)
        tk.Button(header, text="❓ Ayuda / Help", command=self.show_help,
                  bg="#1e293b", fg="white", relief="flat").pack(side="right", padx=10)

        btns = tk.Frame(self, bg="#e2e8f0")
        btns.pack(fill="x", pady=(0, 6))
        tk.Button(btns, text="▶ Ejecutar cartera", command=self.run_factory,
                  bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5, pady=6)
        tk.Button(btns, text="🧪 Re-ranking APA (modelo)", command=self.run_apa_model,
                  bg="#7c3aed", fg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5, pady=6)
        tk.Button(btns, text="↻ Refrescar matriz", command=self.load_evidence_matrix,
                  bg="#475569", fg="white").pack(side="left", padx=5, pady=6)
        tk.Button(btns, text="📄 Abrir reporte HTML", command=self.open_apa_report,
                  bg="#0f766e", fg="white").pack(side="left", padx=5, pady=6)
        tk.Button(btns, text="📋 Abrir ficha", command=self.open_dossier,
                  bg="#0f766e", fg="white").pack(side="left", padx=5, pady=6)

        # Recordatorio conservador SIEMPRE visible
        tk.Label(self, text="Hipótesis computacionales para revisión experta · "
                 "lab_ready = False · GREEN-COMPUTATIONAL ≠ lab-ready · no es cura/validación",
                 bg="#fef9c3", fg="#854d0e", anchor="w",
                 font=("Segoe UI", 9, "bold")).pack(fill="x", padx=10, pady=(0, 4))

        self.status = tk.StringVar(value="Listo. Clic en una fila para ver por qué su estado.")
        tk.Label(self, textvariable=self.status, bg="#f8fafc", fg="#334155",
                 anchor="w", font=("Segoe UI", 9)).pack(fill="x", padx=10)

        # --- Matriz de Evidencia (tabla) ---
        tree_frame = tk.Frame(self, bg="#f8fafc")
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(2, 4))
        cols = [k for k, _, _ in MATRIX_COLS]
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=12)
        for key, label, width in MATRIX_COLS:
            self.tree.heading(key, text=label)
            anchor = "w" if key in ("gene", "final_status") else "center"
            self.tree.column(key, width=width, anchor=anchor, stretch=False)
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
        self.detail.insert("end", "Seleccioná un candidato para ver: por qué este "
                           "estado, por qué no es 'primary', y qué evidencia falta.")
        self.detail.configure(state="disabled")

        # --- Resumen canónico (texto; usado por el patch V35) ---
        self.text = tk.Text(self, wrap="word", height=8, font=("Consolas", 9))
        self.text.pack(fill="both", expand=False, padx=10, pady=(0, 8))

        self._candidates = []
        self.load_evidence_matrix()
        self.load_report()

    # ---- Matriz de evidencia (APA model) ----
    def load_evidence_matrix(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._candidates = []
        if not APA_SUMMARY.exists():
            self.status.set("Matriz vacía: corré 'Re-ranking APA (modelo)' para generarla.")
            return
        try:
            data = json.loads(APA_SUMMARY.read_text(encoding="utf-8"))
        except Exception as exc:
            self.status.set(f"No se pudo leer el reporte APA: {exc}")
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
        auc_txt = f"AUC CV {auc:.2f}" if isinstance(auc, (int, float)) else "modelo no disponible"
        self.status.set(f"Matriz cargada: {len(cands)} candidatos · {auc_txt} · "
                        "lab_ready=False · clic en una fila para el detalle.")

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
        self.detail.insert("end", f"POR QUÉ: {c.get('why_status','')}\n")
        self.detail.insert("end", f"POR QUÉ NO ES 'PRIMARY': {c.get('why_not_primary','')}\n")
        self.detail.insert("end", f"EVIDENCIA QUE FALTA: {c.get('next_evidence_needed','')}\n")
        self.detail.configure(state="disabled")

    def run_apa_model(self):
        self.status.set("Entrenando modelo APA y reordenando candidatos...")
        self.update_idletasks()
        try:
            p = subprocess.run([sys.executable, "-m", "branches.apa_predictive_model"],
                               cwd=str(ROOT), capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            if p.returncode != 0:
                raise RuntimeError(p.stdout + "\n" + p.stderr)
            self.load_evidence_matrix()
        except Exception as exc:
            self.status.set("Error corriendo el modelo APA")
            messagebox.showerror("APA Predictive Model", str(exc))

    def open_apa_report(self):
        self._open(APA_HTML, "Reporte HTML del modelo APA aún no generado.")

    def open_dossier(self):
        self._open(APA_DOSSIER, "Ficha de candidatos aún no generada.")

    def _open(self, path, missing_msg):
        if not Path(path).exists():
            messagebox.showinfo("CONN-CURE", missing_msg + "\nCorré 'Re-ranking APA (modelo)'.")
            return
        try:
            os.startfile(str(path))
        except Exception:
            import webbrowser
            webbrowser.open(Path(path).as_uri())

    def show_help(self):
        top = tk.Toplevel(self)
        top.title("Ayuda / Help — Candidate Factory + Evidence Matrix")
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
        self.status.set("Ejecutando candidate_factory.portfolio_builder...")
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
            self.text.insert("end", "Resumen canónico no generado todavía. "
                             "Ejecutá la cartera.")

    def open_results(self):
        path = ROOT / "candidate_factory" / "results"
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))
        except Exception:
            messagebox.showinfo("Resultados", str(path))

    def apply_lang(self):
        # bilingüe vía botón Ayuda; las etiquetas base se mantienen estables.
        self.load_evidence_matrix()
