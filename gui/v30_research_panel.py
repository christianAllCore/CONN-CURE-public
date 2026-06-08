from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox
from pathlib import Path

from v30_research.planner import DOC_REPORT, JSON_OUT, RESULTS, run_v30_plan
from v30_research.executors.runner import run_all, run_task
from v30_research.external_brief.generator import generate as generate_external_brief
from v30_research.outreach_package.builder import build_package as build_outreach_package
from v30_research.evidence_ingestion.templates import create_templates as create_v30_2_templates
from v30_research.evidence_ingestion.ingestor import ingest as ingest_v30_2_evidence
from v30_research.evidence_ingestion.candidate_expander import expand as expand_v30_2_candidates
from v30_research.evidence_ingestion.cli import run_all as run_v30_2_all


class V30ResearchPanel(tk.Frame):
    """Panel GUI para CONN-CURE v30 Research Agent Groups."""

    def __init__(self, master):
        super().__init__(master, bg="#f8fafc")
        self._build()

    def _build(self):
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x")
        tk.Label(
            header,
            text="CONN-CURE v30 - Investigacion por grupos de agentes",
            font=("Segoe UI", 14, "bold"),
            bg="#0f172a",
            fg="#ffffff",
        ).pack(side="left", padx=14, pady=10)
        tk.Label(
            self,
            text=("V30 no maquilla 0 candidatos seguros. Convierte los AMBER "
                  "en paquetes de trabajo falsables para revision experta."),
            font=("Segoe UI", 9),
            bg="#f8fafc",
            fg="#334155",
            wraplength=980,
            justify="left",
        ).pack(fill="x", padx=14, pady=(10, 4))
        toolbar = tk.Frame(self, bg="#f8fafc")
        toolbar.pack(fill="x", padx=12, pady=8)
        self._button(toolbar, "Generar plan V30", self._generate, "#2563eb").pack(side="left", padx=4)
        self._button(toolbar, "Ejecutar T06", self._run_t06, "#dc2626").pack(side="left", padx=4)
        self._button(toolbar, "Ejecutar todo v30.1", self._run_all_executors, "#ea580c").pack(side="left", padx=4)
        self._button(toolbar, "Abrir reporte", self._open_report, "#16a34a").pack(side="left", padx=4)
        self._button(toolbar, "Abrir resultados", self._open_results, "#475569").pack(side="left", padx=4)
        self._button(toolbar, "Abrir JSON", self._open_json, "#7c3aed").pack(side="left", padx=4)
        self._button(toolbar, "Brief externo", self._generate_external_brief, "#0891b2").pack(side="left", padx=4)
        self._button(toolbar, "Paquete ZIP", self._build_outreach_package, "#0f766e").pack(side="left", padx=4)
        self._button(toolbar, "V30.2 plantillas", self._create_v30_2_templates, "#1d4ed8").pack(side="left", padx=4)
        self._button(toolbar, "V30.2 evidencia", self._ingest_v30_2_evidence, "#9333ea").pack(side="left", padx=4)
        self._button(toolbar, "V30.2 expansion", self._expand_v30_2_candidates, "#be123c").pack(side="left", padx=4)
        self._button(toolbar, "V30.2 todo", self._run_v30_2_all, "#334155").pack(side="left", padx=4)
        self.text = tk.Text(self, height=28, wrap="word", font=("Consolas", 9),
                            bg="#ffffff", fg="#0f172a", relief="solid", bd=1)
        self.text.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self._write_intro()

    def _button(self, parent, text, command, bg):
        return tk.Button(parent, text=text, command=command, bg=bg, fg="#ffffff",
                         activebackground=bg, activeforeground="#ffffff", relief="flat",
                         padx=10, pady=6, cursor="hand2", font=("Segoe UI", 9, "bold"))

    def _write(self, msg: str):
        self.text.insert("end", msg + "\n")
        self.text.see("end")

    def _clear(self):
        self.text.delete("1.0", "end")

    def _write_intro(self):
        self._clear()
        self._write("CONN-CURE v30 - Research Agent Groups")
        self._write("=" * 72)
        self._write("")
        self._write("Objetivo: abrir una fase nueva de expansion y falsacion por grupos de agentes.")
        self._write("")
        self._write("Regla dura: V30 NO puede declarar LAB_READY ni tratamiento.")
        self._write("")
        self._write("Grupos:")
        self._write("  A: Atlas / Proteoma / Tejido APA")
        self._write("  B: Peptide-HLA / Neoantigenos")
        self._write("  C: Teranostica / Surface Target")
        self._write("  D: Binder sintetico / diseno molecular")
        self._write("  E: Consejo critico / revision experta")
        self._write("")
        self._write("Presiona 'Generar plan V30'.")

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
            self._write("ZIP listo para revision manual, no envio automatico.")
        except Exception as exc:
            messagebox.showerror("V30.1.2 Outreach Package", str(exc))

    def _create_v30_2_templates(self):
        try:
            self._clear()
            self._write("Creando plantillas V30.2 para evidencia real...")
            outputs = create_v30_2_templates()
            self._write("OK - Plantillas creadas. Llena/copialas antes de esperar candidatos nuevos.")
            for k, v in outputs.items():
                self._write(f"{k}: {v}")
        except Exception as exc:
            messagebox.showerror("V30.2 Evidence", str(exc))

    def _ingest_v30_2_evidence(self):
        try:
            self._clear()
            self._write("Ingeriendo evidencia biologica local V30.2...")
            outputs = ingest_v30_2_evidence()
            self._write("OK - Evidencia procesada.")
            for k, v in outputs.items():
                if k != "candidate_updates":
                    self._write(f"{k}: {v}")
        except Exception as exc:
            messagebox.showerror("V30.2 Evidence", str(exc))

    def _expand_v30_2_candidates(self):
        try:
            self._clear()
            self._write("Expandiendo candidatos V30.2 con variantes/HLA reales...")
            outputs = expand_v30_2_candidates()
            self._write("OK - Expansion controlada generada.")
            for k, v in outputs.items():
                self._write(f"{k}: {v}")
        except Exception as exc:
            messagebox.showerror("V30.2 Expansion", str(exc))

    def _run_v30_2_all(self):
        try:
            self._clear()
            self._write("Ejecutando V30.2 completo: plantillas + evidencia + expansion...")
            outputs = run_v30_2_all()
            self._write("OK - V30.2 completo.")
            self._write(str(outputs))
        except Exception as exc:
            messagebox.showerror("V30.2 All", str(exc))

    def _open_path(self, path: Path):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                messagebox.showwarning("V30 Research", f"No existe todavia:\n{path}")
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
