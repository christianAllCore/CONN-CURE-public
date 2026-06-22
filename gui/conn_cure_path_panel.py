"""conn_cure_path_panel.py — VISIBLE 'Ruta CONN-CURE / CONN-CURE Path' screen.

A real GUI panel (left-sidebar entry) that lets a researcher run the whole APA translational path
from buttons — no `python -m` commands. Each node runs a real module in a subprocess (same pattern as
the Process Center), streams output to a console, shows status/NEEDS_* from conn_cure_pipeline_status.json,
has per-step bilingual Help, a Settings-aware export, and a step-by-step Wizard.

Honesty: never shows 'cure', 'therapy ready', 'safe vector', or 'human-ready'. No green = therapy.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import gui.i18n as i18n

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ORCH = "branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator"
PIPELINE = "branches.molecular_concept_constructor.apa_blood_urine_signature_mutation_discovery_pipeline"
MASTER = "branches.molecular_concept_constructor.apa_master_mutation_to_peptide_permutator"
BRIDGE = "branches.molecular_concept_constructor.apa_blood_signature_to_neoantigen_bridge"
PREPARER = "branches.molecular_concept_constructor.apa_neoantigen_sequence_and_prediction_preparer"
STATUS_JSON = PROJECT_ROOT / "research_workflows" / "reports" / "apa_master_permutator" / "conn_cure_pipeline_status.json"
MASTER_EXEC = PROJECT_ROOT / "docs" / "APA_MASTER_MUTATION_TO_PEPTIDE_EXECUTIVE.md"
REPORTS_DIR = PROJECT_ROOT / "research_workflows" / "reports" / "apa_master_permutator"

# Executable flow nodes (bilingual labels + help resolved at render time).
STEP_NODES = [
    {"es": "1. Datos / Cohorte", "en": "1. Data / Cohort", "module": ORCH, "args": ["--init-templates"],
     "help_es": "Crea plantillas de cohorte (niveles 1-4). Sin datos: NEEDS_COHORT. Genera hipotesis, NO terapia.",
     "help_en": "Creates cohort templates (levels 1-4). Without data: NEEDS_COHORT. Generates hypotheses, NOT therapy."},
    {"es": "2. Firma sangre/orina/saliva", "en": "2. Blood/urine/saliva signature", "module": PIPELINE, "args": [],
     "help_es": "Genera features y busca firmas. Sin labels FFPE: EXPLORATORY_ONLY. Esteroides=probabilidad.",
     "help_en": "Generates features and searches signatures. Without FFPE labels: EXPLORATORY_ONLY. Steroids=probability."},
    {"es": "3. Forma de enfermedad", "en": "3. Disease form", "module": MASTER, "args": [],
     "help_es": "Clasifica APA unilateral / hiperplasia bilateral / micronodular / recurrencia / unknown. CT/AVS no confirman mutacion.",
     "help_en": "Classifies unilateral APA / bilateral hyperplasia / micronodular / recurrence / unknown. CT/AVS do not confirm mutation."},
    {"es": "4. Mutacion (prob/exacta)", "en": "4. Mutation (prob/exact)", "module": ORCH, "args": ["--status"],
     "help_es": "Esteroides->probabilidad; sEV/ddPCR->research-only; FFPE->confirmada por tejido. Germline!=somatica.",
     "help_en": "Steroids->probability; sEV/ddPCR->research-only; FFPE->tissue-confirmed. Germline!=somatic."},
    {"es": "5. HLA", "en": "5. HLA", "module": ORCH, "args": ["--status"],
     "help_es": "Sin HLA del paciente: NEEDS_HLA_TYPING. No se inventan alelos.",
     "help_en": "Without patient HLA: NEEDS_HLA_TYPING. No alleles are fabricated."},
    {"es": "6. Secuencias UniProt", "en": "6. UniProt sequences", "module": PREPARER, "args": [],
     "help_es": "Sin FASTA: MISSING_FASTA/NEEDS_SEQUENCE. Coloca los FASTA en sequences/ (ver README).",
     "help_en": "No FASTA: MISSING_FASTA/NEEDS_SEQUENCE. Place FASTA in sequences/ (see README)."},
    {"es": "7. Peptidos / neoantigeno", "en": "7. Peptides / neoantigen", "module": BRIDGE, "args": [],
     "help_es": "Probabilidad->panel genico; exacta->panel personalizado. Predicho != presentado (falta MS).",
     "help_en": "Probability->gene panel; exact->personalized panel. Predicted != presented (needs MS)."},
    {"es": "8. NetMHCpan / MHCflurry", "en": "8. NetMHCpan / MHCflurry", "module": PREPARER, "args": [],
     "help_es": "Binding=NEEDS_NETMHCPAN (nunca inventado). Prepara jobs; corre NetMHCpan externamente.",
     "help_en": "Binding=NEEDS_NETMHCPAN (never fabricated). Prepares jobs; run NetMHCpan externally."},
    {"es": "9. BLAST de seguridad", "en": "9. BLAST safety", "module": PREPARER, "args": [],
     "help_es": "Sin proteoma humano local: NEEDS_HUMAN_PROTEOME_DB. BLAST=NEEDS_BLAST.",
     "help_en": "No local human proteome: NEEDS_HUMAN_PROTEOME_DB. BLAST=NEEDS_BLAST."},
    {"es": "10. Recurrencia / hiperplasia", "en": "10. Recurrence / hyperplasia", "module": MASTER, "args": [],
     "help_es": "NUNCA asume 'el mismo adenoma volvio': contralateral/bilateral/micronodular/lateralizacion/multiclonal.",
     "help_en": "NEVER assumes 'the same adenoma regrew': contralateral/bilateral/micronodular/lateralization/multiclonal."},
    {"es": "11. Gates MS / T-cell / off-target", "en": "11. MS / T-cell / off-target gates", "module": ORCH, "args": ["--status"],
     "help_es": "Sin MS: PRESENTATION_UNPROVEN. Sin T-cell: T_CELL_UNTESTED. Off-target: NEEDS_DATA.",
     "help_en": "No MS: PRESENTATION_UNPROVEN. No T-cell: T_CELL_UNTESTED. Off-target: NEEDS_DATA."},
    {"es": "12. Auditoria + reporte final", "en": "12. Audit + final report", "module": ORCH, "args": ["--audit"],
     "help_es": "Escribe auditoria GUI + status. Abre el reporte ejecutivo con el boton de abajo. Ninguna salida=terapia.",
     "help_en": "Writes GUI audit + status. Open the executive report with the button below. No output=therapy."},
]


def _eng() -> bool:
    try:
        return i18n.is_english()
    except Exception:
        return False


class ConnCurePathPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#07101d")
        self._queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self._running = False
        self._buttons: list[tk.Button] = []
        self._cohort_path: str | None = None
        self._build()
        self.after(150, self._drain_queue)
        try:
            i18n.on_change(self.apply_lang)
        except Exception:
            pass

    # ---- build
    def _build(self) -> None:
        for w in list(self.winfo_children()):
            w.destroy()
        self._buttons = []
        eng = _eng()
        header = tk.Frame(self, bg="#0b1628")
        header.pack(fill="x")
        self._title = tk.Label(header, text=i18n.t("ccp_title"), bg="#0b1628", fg="#e0f2fe",
                               font=("Segoe UI", 17, "bold"))
        self._title.pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(header, text=i18n.t("ccp_subtitle"), bg="#0b1628", fg="#9fb0ca",
                 font=("Segoe UI", 9), wraplength=1000, justify="left").pack(anchor="w", padx=16, pady=(0, 4))
        tk.Label(header, text=i18n.t("ccp_disclaimer"), bg="#0b1628", fg="#fca5a5",
                 font=("Segoe UI", 8, "bold"), wraplength=1000, justify="left").pack(anchor="w", padx=16, pady=(0, 10))

        actions = tk.Frame(self, bg="#07101d")
        actions.pack(fill="x", padx=12, pady=(8, 4))
        self._mk(actions, "ccp_btn_wizard", self.open_wizard, "#7c3aed")
        self._mk(actions, "ccp_btn_init", lambda: self._run(ORCH, ["--init-templates"]), "#0284c7")
        self._mk(actions, "ccp_btn_loadcohort", self.load_cohort, "#0891b2")
        self._mk(actions, "ccp_btn_dryrun", lambda: self._run(ORCH, ["--mode", "full-dry-run"], with_cohort=True), "#16a34a")
        self._mk(actions, "ccp_btn_status", self.refresh_status, "#2563eb")
        self._mk(actions, "ccp_btn_lang", self._toggle_lang, "#475569")
        self._mk(actions, "ccp_btn_help", self.show_help, "#334155")

        actions2 = tk.Frame(self, bg="#07101d")
        actions2.pack(fill="x", padx=12, pady=(0, 6))
        self._mk(actions2, "ccp_btn_open_exec", self.open_executive, "#f59e0b")
        self._mk(actions2, "ccp_btn_open_reports", self.open_reports_folder, "#f59e0b")
        self._mk(actions2, "ccp_btn_export", self.export_summary, "#d97706")
        self._cohort_lbl = tk.Label(actions2, text=self._cohort_text(), bg="#07101d", fg="#cbd5e1",
                                    font=("Segoe UI", 8))
        self._cohort_lbl.pack(side="left", padx=10)

        body = tk.Frame(self, bg="#07101d")
        body.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        left = tk.Frame(body, bg="#0f172a", highlightbackground="#1e3a5f", highlightthickness=1)
        left.pack(side="left", fill="both", expand=False, padx=(0, 8))
        tk.Label(left, text=i18n.t("ccp_section_steps"), bg="#0f172a", fg="#7dd3fc",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=(8, 4))
        for node in STEP_NODES:
            es, en = node["es"], node["en"]
            row = tk.Frame(left, bg="#0f172a")
            row.pack(fill="x", padx=10, pady=2)
            tk.Label(row, text=(en if eng else es), bg="#0f172a", fg="#e5eefb", font=("Segoe UI", 9),
                     anchor="w", width=32).pack(side="left")
            self._mk(row, "ccp_btn_run", lambda n=node: self._run(n["module"], n["args"], with_cohort=True), "#2563eb")
            self._mk(row, "ccp_btn_help_step",
                     lambda n=node: messagebox.showinfo(i18n.t("ccp_title"),
                                                        n["help_en"] if eng else n["help_es"]), "#0e7490")

        right = tk.Frame(body, bg="#07101d")
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text=i18n.t("ccp_status_title"), bg="#07101d", fg="#e0f2fe",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.status_box = tk.Text(right, bg="#020617", fg="#dbeafe", relief="flat", wrap="word", height=9)
        self.status_box.pack(fill="x", pady=(4, 6))
        tk.Label(right, text=i18n.t("ccp_console_title"), bg="#07101d", fg="#e0f2fe",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.console = tk.Text(right, bg="#020617", fg="#dbeafe", relief="flat", wrap="word", height=14)
        self.console.pack(fill="both", expand=True, pady=(4, 0))
        self._render_status()

    def _mk(self, parent, key: str, command, color: str) -> tk.Button:
        btn = tk.Button(parent, text=i18n.t(key), command=command, bg=color, fg="white",
                        activebackground=color, activeforeground="white", relief="flat", cursor="hand2",
                        padx=9, pady=4, font=("Segoe UI", 8, "bold"))
        btn.pack(side="left", padx=3)
        btn._i18n_key = key  # type: ignore[attr-defined]
        self._buttons.append(btn)
        return btn

    def _cohort_text(self) -> str:
        if self._cohort_path:
            return i18n.t("ccp_cohort_loaded").format(name=Path(self._cohort_path).name)
        return i18n.t("ccp_no_cohort")

    # ---- run modules in subprocess (no manual commands for the user)
    def _set_busy(self, busy: bool) -> None:
        self._running = busy
        for b in self._buttons:
            try:
                b.config(state="disabled" if busy else "normal")
            except Exception:
                pass

    def _run(self, module: str, args: list[str], with_cohort: bool = False) -> None:
        if self._running:
            return
        full_args = list(args or [])
        if with_cohort and self._cohort_path and "--input" not in full_args:
            full_args += ["--input", self._cohort_path]
        self._set_busy(True)
        self.console.insert("end", i18n.t("ccp_running").format(m="python -m " + " ".join([module, *full_args])) + "\n")
        self.console.see("end")
        threading.Thread(target=self._worker, args=(module, full_args), daemon=True).start()

    def _worker(self, module: str, args: list[str]) -> None:
        try:
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONPATH"] = str(PROJECT_ROOT)
            env["CONN_CURE_LANG"] = "en" if _eng() else "es"
            kwargs: dict[str, Any] = dict(cwd=str(PROJECT_ROOT), stdout=subprocess.PIPE,
                                          stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                          errors="replace", env=env)
            flag = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if flag:
                kwargs["creationflags"] = flag
            proc = subprocess.Popen([sys.executable, "-u", "-m", module, *args], **kwargs)
            assert proc.stdout is not None
            for line in proc.stdout:
                self._queue.put(("out", line))
            code = proc.wait()
            self._queue.put(("out", f"[exit {code}]\n"))
            self._queue.put(("done", ""))
        except Exception as exc:
            self._queue.put(("out", f"ERROR: {exc}\n"))
            self._queue.put(("done", ""))

    def _drain_queue(self) -> None:
        try:
            while True:
                kind, text = self._queue.get_nowait()
                if kind == "done":
                    self._set_busy(False)
                    self._render_status()
                elif text:
                    self.console.insert("end", text)
                    self.console.see("end")
        except queue.Empty:
            pass
        self.after(150, self._drain_queue)

    # ---- status panel from conn_cure_pipeline_status.json
    def _render_status(self) -> None:
        self.status_box.delete("1.0", "end")
        if not STATUS_JSON.exists():
            self.status_box.insert("end", i18n.t("ccp_status_empty"))
            return
        try:
            st = json.loads(STATUS_JSON.read_text(encoding="utf-8"))
        except Exception:
            self.status_box.insert("end", i18n.t("ccp_status_empty"))
            return
        lines = [
            f"mutation: {st.get('mutation_detection_status')}",
            f"HLA: {st.get('hla_status')}   sequence: {st.get('sequence_status')}   peptide: {st.get('peptide_status')}",
            f"NetMHCpan: {st.get('netmhcpan_status')}   BLAST: {st.get('blast_status')}",
            f"MS: {st.get('ms_status')}   T-cell: {st.get('tcell_status')}",
            "NEEDS: " + ", ".join(st.get("needs", [])),
            (i18n.t("ccp_tier") + " ") + " > ".join(st.get("final_readiness_tier", [])),
        ]
        self.status_box.insert("end", "\n".join(lines))

    def refresh_status(self) -> None:
        self._run(ORCH, ["--status"])

    # ---- actions
    def load_cohort(self) -> None:
        path = filedialog.askopenfilename(
            title=i18n.t("ccp_btn_loadcohort"),
            filetypes=[("CSV/Excel/JSON", "*.csv *.xlsx *.xls *.json"), ("All", "*.*")])
        if path:
            self._cohort_path = path
            self._cohort_lbl.configure(text=self._cohort_text())
            self.console.insert("end", self._cohort_text() + "\n")
            self.console.see("end")

    def open_executive(self) -> None:
        if MASTER_EXEC.exists():
            webbrowser.open(MASTER_EXEC.resolve().as_uri())
        else:
            messagebox.showinfo(i18n.t("ccp_title"), i18n.t("ccp_status_empty"))

    def open_reports_folder(self) -> None:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        webbrowser.open(REPORTS_DIR.resolve().as_uri())

    def export_summary(self) -> None:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        dest = REPORTS_DIR / "collaborator_summary.txt"
        st = {}
        if STATUS_JSON.exists():
            try:
                st = json.loads(STATUS_JSON.read_text(encoding="utf-8"))
            except Exception:
                st = {}
        text = (i18n.t("ccp_export_header") + "\n\n"
                + json.dumps({k: st.get(k) for k in (
                    "mutation_detection_status", "hla_status", "sequence_status", "peptide_status",
                    "netmhcpan_status", "blast_status", "ms_status", "tcell_status", "needs",
                    "final_readiness_tier")}, indent=2, ensure_ascii=False)
                + "\n\n" + i18n.t("ccp_disclaimer"))
        dest.write_text(text, encoding="utf-8")
        self.console.insert("end", f"-> {dest}\n")
        self.console.see("end")
        webbrowser.open(dest.resolve().as_uri())

    def _toggle_lang(self) -> None:
        try:
            i18n.toggle()
        except Exception:
            pass

    def show_help(self) -> None:
        top = tk.Toplevel(self)
        top.title(i18n.t("ccp_title"))
        top.configure(bg="#0b1220")
        top.geometry("640x420")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0", font=("Segoe UI", 10), relief="flat")
        t.insert("end", i18n.t("ccp_help_en") if _eng() else i18n.t("ccp_help_es"))
        t.configure(state="disabled")
        t.pack(fill="both", expand=True, padx=10, pady=10)

    # ---- wizard (step-by-step, no commands)
    def open_wizard(self) -> None:
        win = tk.Toplevel(self)
        win.title(i18n.t("ccp_wizard_title"))
        win.configure(bg="#07101d")
        win.geometry("560x420")
        tk.Label(win, text=i18n.t("ccp_wizard_title"), bg="#07101d", fg="#e0f2fe",
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(12, 6))
        tk.Label(win, text=i18n.t("ccp_wizard_intro"), bg="#07101d", fg="#9fb0ca",
                 font=("Segoe UI", 9), wraplength=520, justify="left").pack(anchor="w", padx=14)

        # language
        lang_row = tk.Frame(win, bg="#07101d")
        lang_row.pack(fill="x", padx=14, pady=(10, 2))
        tk.Label(lang_row, text=i18n.t("ccp_lang_label"), bg="#07101d", fg="#cbd5e1").pack(side="left")
        tk.Button(lang_row, text="ES / EN", command=self._toggle_lang, bg="#475569", fg="white",
                  relief="flat", cursor="hand2").pack(side="left", padx=6)

        # mode
        tk.Label(win, text=i18n.t("ccp_wizard_mode"), bg="#07101d", fg="#cbd5e1").pack(anchor="w", padx=14, pady=(8, 0))
        mode_var = tk.StringVar(value="full-dry-run")
        for m in ("full-dry-run", "exploratory", "country-ready", "supervised-with-ffpe",
                  "mutation-to-peptide", "recurrence-analysis"):
            tk.Radiobutton(win, text=m, variable=mode_var, value=m, bg="#07101d", fg="#dbeafe",
                           selectcolor="#0f172a", activebackground="#07101d",
                           anchor="w").pack(fill="x", padx=24)

        # cohort
        cohort_row = tk.Frame(win, bg="#07101d")
        cohort_row.pack(fill="x", padx=14, pady=(8, 2))
        tk.Button(cohort_row, text=i18n.t("ccp_btn_loadcohort"), command=self.load_cohort, bg="#0891b2",
                  fg="white", relief="flat", cursor="hand2").pack(side="left")
        tk.Label(cohort_row, text=i18n.t("ccp_wizard_synth"), bg="#07101d", fg="#9fb0ca",
                 font=("Segoe UI", 8)).pack(side="left", padx=8)

        def _run_and_close():
            self._run(ORCH, ["--mode", mode_var.get()], with_cohort=True)
            win.destroy()

        btns = tk.Frame(win, bg="#07101d")
        btns.pack(fill="x", padx=14, pady=12)
        tk.Button(btns, text=i18n.t("ccp_btn_dryrun"), command=_run_and_close, bg="#16a34a", fg="white",
                  relief="flat", cursor="hand2", padx=10, pady=5).pack(side="left")
        tk.Button(btns, text=i18n.t("ccp_btn_open_reports"), command=self.open_reports_folder, bg="#f59e0b",
                  fg="white", relief="flat", cursor="hand2", padx=10, pady=5).pack(side="left", padx=6)
        tk.Button(btns, text=i18n.t("ccp_btn_export"), command=self.export_summary, bg="#d97706", fg="white",
                  relief="flat", cursor="hand2", padx=10, pady=5).pack(side="left")

    # ---- language re-render
    def apply_lang(self) -> None:
        try:
            self._build()
        except Exception:
            pass
