from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

import gui.i18n as i18n

from v30_research.planner import DOC_REPORT, JSON_OUT, RESULTS, run_v30_plan
from v30_research.executors.runner import run_all, run_task
from v30_research.external_brief.generator import generate as generate_external_brief
from v30_research.outreach_package.builder import build_package as build_outreach_package
from v30_research.evidence_ingestion.templates import DATA_DIR, create_templates as create_v30_2_templates
from v30_research.evidence_ingestion.ingestor import ingest as ingest_v30_2_evidence
from v30_research.evidence_ingestion.candidate_expander import expand as expand_v30_2_candidates
from v30_research.evidence_ingestion.cli import run_all as run_v30_2_all


class V30ResearchPanel(tk.Frame):
    """Panel GUI para CONN-CURE v30 Research Agent Groups.

    Local/offline. No llama APIs externas. No declara candidatos lab-ready.
    """

    def __init__(self, master):
        super().__init__(master, bg="#f8fafc")
        self._build()

    def _build(self):
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x")

        self._title_lbl = tk.Label(
            header,
            text=i18n.t("v30_title"),
            font=("Segoe UI", 14, "bold"),
            bg="#0f172a",
            fg="#ffffff",
        )
        self._title_lbl.pack(side="left", padx=14, pady=10)
        self._help_btn = tk.Button(
            header, text=i18n.t("v30_help_btn"), command=self.show_help,
            bg="#1e293b", fg="#ffffff", relief="flat", cursor="hand2")
        self._help_btn.pack(side="right", padx=10)

        self._intro_lbl = tk.Label(
            self,
            text=i18n.t("v30_intro"),
            font=("Segoe UI", 9),
            bg="#f8fafc",
            fg="#334155",
            wraplength=1120,
            justify="left",
        )
        self._intro_lbl.pack(fill="x", padx=14, pady=(8, 4))

        # Secciones definidas como datos (clave i18n) -> re-render en apply_lang.
        self._sections_spec = [
            ("v30_sec_base", [
                ("v30_btn_genplan", self._generate, "#2563eb"),
                ("v30_btn_openreport", self._open_report, "#16a34a"),
                ("v30_btn_openresults", self._open_results, "#475569"),
                ("v30_btn_openjson", self._open_json, "#7c3aed"),
            ]),
            ("v30_sec_exec", [
                ("v30_btn_t06", self._run_t06, "#dc2626"),
                ("v30_btn_runall", self._run_all_executors, "#ea580c"),
                ("v30_btn_extbrief", self._generate_external_brief, "#0891b2"),
                ("v30_btn_zip", self._build_outreach_package, "#0f766e"),
            ]),
            ("v30_sec_evidence", [
                ("v30_btn_templates", self._create_v30_2_templates, "#1d4ed8"),
                ("v30_btn_openevidence", self._open_v30_2_evidence_folder, "#0369a1"),
                ("v30_btn_ingest", self._ingest_v30_2_evidence, "#9333ea"),
                ("v30_btn_expand", self._expand_v30_2_candidates, "#be123c"),
                ("v30_btn_runall2", self._run_v30_2_all, "#334155"),
            ]),
        ]
        self._toolbar = tk.Frame(self, bg="#f8fafc")
        self._toolbar.pack(fill="x", padx=10, pady=(4, 6))
        self._render_toolbar()

        self.text = tk.Text(
            self,
            height=25,
            wrap="word",
            font=("Consolas", 9),
            bg="#ffffff",
            fg="#0f172a",
            relief="solid",
            bd=1,
        )
        self.text.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self._write_intro()

    def _render_toolbar(self):
        """(Re)dibuja las secciones/botones en el idioma actual."""
        for w in self._toolbar.winfo_children():
            w.destroy()
        for title_key, buttons in self._sections_spec:
            row = tk.Frame(self._toolbar, bg="#f8fafc")
            row.pack(fill="x", pady=2)
            self._section(row, title_key, buttons).pack(side="left", padx=4)

    def _section(self, parent, title_key, buttons):
        box = tk.LabelFrame(
            parent,
            text=i18n.t(title_key),
            bg="#f8fafc",
            fg="#0f172a",
            font=("Segoe UI", 8, "bold"),
            padx=5,
            pady=4,
        )
        for label_key, command, color in buttons:
            self._button(box, i18n.t(label_key), command, color).pack(
                side="left", padx=3, pady=2)
        return box

    def show_help(self):
        top = tk.Toplevel(self)
        top.title(i18n.t("v30_help_title"))
        top.configure(bg="#0b1220")
        top.geometry("720x520")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                    font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=vsb.set)
        t.insert("end", i18n.t("v30_help_en") if i18n.is_english() else i18n.t("v30_help_es"))
        t.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    def apply_lang(self):
        self._title_lbl.configure(text=i18n.t("v30_title"))
        self._intro_lbl.configure(text=i18n.t("v30_intro"))
        self._help_btn.configure(text=i18n.t("v30_help_btn"))
        self._render_toolbar()
        self._write_intro()

    def _button(self, parent, text, command, bg):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg="#ffffff",
            activebackground=bg,
            activeforeground="#ffffff",
            relief="flat",
            padx=9,
            pady=5,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
        )

    def _write(self, msg: str):
        self.text.insert("end", msg + "\n")
        self.text.see("end")

    def _clear(self):
        self.text.delete("1.0", "end")

    def _write_intro(self):
        self._clear()
        self._write(i18n.t("v30_intro_text"))

    def _generate(self):
        try:
            self._clear()
            self._write("Generando plan V30...")
            plan = run_v30_plan()
            self._write("")
            self._write("OK - Plan generado.")
            self._write(f"Total candidatos fuente: {plan['source']['total_candidates']}")
            self._write(f"Counts: {plan['source']['counts']}")
            self._write(f"Tareas V30: {len(plan['tasks'])}")
            self._write("")
            self._write("Outputs:")
            for k, v in plan["outputs"].items():
                self._write(f"  {k}: {v}")
        except Exception as exc:
            messagebox.showerror("V30 Research", str(exc))

    def _run_t06(self):
        try:
            self._clear()
            self._write("Ejecutando V30-T06 Expert Review Packet...")
            result = run_task("T06")
            self._write("OK - T06 generado.")
            for k, v in result.items():
                self._write(f"{k}: {v}")
        except Exception as exc:
            messagebox.showerror("V30.1 Executors", str(exc))

    def _run_all_executors(self):
        try:
            self._clear()
            self._write("Ejecutando todos los paquetes V30.1...")
            summary = run_all()
            self._write("OK - Ejecutores completados.")
            for item in summary.get("executed", []):
                self._write(f"{item.get('task_id')} -> filas={item.get('rows')} md={item.get('markdown')}")
        except Exception as exc:
            messagebox.showerror("V30.1 Executors", str(exc))

    def _generate_external_brief(self):
        try:
            self._clear()
            self._write("Generando brief externo no confidencial...")
            outputs = generate_external_brief()
            self._write("OK - Brief externo generado.")
            for k, v in outputs.items():
                self._write(f"{k}: {v}")
        except Exception as exc:
            messagebox.showerror("V30.1.1 External Brief", str(exc))

    def _build_outreach_package(self):
        try:
            self._clear()
            self._write("Construyendo paquete ZIP no confidencial...")
            summary = build_outreach_package()
            self._write("OK - Paquete creado.")
            for k, v in summary.items():
                if isinstance(v, (str, int, bool)):
                    self._write(f"{k}: {v}")
            self._write("")
            self._write("ZIP listo para revisión manual, no envío automático.")
        except Exception as exc:
            messagebox.showerror("V30.1.2 Outreach Package", str(exc))

    def _create_v30_2_templates(self):
        try:
            self._clear()
            self._write("Creando plantillas V30.2 para evidencia real...")
            outputs = create_v30_2_templates()
            self._write("OK - Plantillas creadas.")
            self._write("")
            for k, v in outputs.items():
                self._write(f"{k}: {v}")
            self._write("")
            self._write("Ahora pulsa 'Abrir carpeta evidencia'.")
            self._write("Copia los *_template.csv a archivos sin _template y reemplaza ADD_REAL_... con evidencia real.")
        except Exception as exc:
            messagebox.showerror("V30.2 Evidence", str(exc))

    def _ingest_v30_2_evidence(self):
        try:
            self._clear()
            self._write("Ingeriendo evidencia biológica local V30.2...")
            outputs = ingest_v30_2_evidence()
            self._write("OK - Evidencia procesada.")
            for k, v in outputs.items():
                if k != "candidate_updates":
                    self._write(f"{k}: {v}")
            self._write("")
            self._write("Revisa docs/V30_2_EVIDENCE_INGESTION_REPORT.md")
        except Exception as exc:
            messagebox.showerror("V30.2 Evidence", str(exc))

    def _expand_v30_2_candidates(self):
        try:
            self._clear()
            self._write("Expandiendo candidatos V30.2 con variantes/HLA reales...")
            outputs = expand_v30_2_candidates()
            self._write("OK - Expansión controlada generada.")
            for k, v in outputs.items():
                self._write(f"{k}: {v}")
            self._write("")
            self._write("Revisa docs/V30_2_CANDIDATE_EXPANSION_REPORT.md")
        except Exception as exc:
            messagebox.showerror("V30.2 Expansion", str(exc))

    def _run_v30_2_all(self):
        try:
            self._clear()
            self._write("Ejecutando V30.2 completo: plantillas + evidencia + expansión...")
            outputs = run_v30_2_all()
            self._write("OK - V30.2 completo.")
            self._write("")
            self._write("Templates:")
            for k, v in outputs.get("templates", {}).items():
                self._write(f"  {k}: {v}")
            self._write("")
            self._write("Evidence:")
            for k, v in outputs.get("evidence", {}).items():
                self._write(f"  {k}: {v}")
            self._write("")
            self._write("Expansion:")
            for k, v in outputs.get("expansion", {}).items():
                self._write(f"  {k}: {v}")
        except Exception as exc:
            messagebox.showerror("V30.2 All", str(exc))

    def _open_path(self, path: Path):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                messagebox.showwarning("V30 Research", f"No existe todavía:\n{path}")
                return
            os.startfile(str(path))
        except Exception as exc:
            messagebox.showerror("V30 Research", str(exc))

    def _open_report(self):
        self._open_path(DOC_REPORT)

    def _open_json(self):
        self._open_path(JSON_OUT)

    def _open_results(self):
        try:
            RESULTS.mkdir(parents=True, exist_ok=True)
            os.startfile(str(RESULTS))
        except Exception as exc:
            messagebox.showerror("V30 Research", str(exc))

    def _open_v30_2_evidence_folder(self):
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            os.startfile(str(DATA_DIR))
        except Exception as exc:
            messagebox.showerror("V30.2 Evidence", str(exc))
