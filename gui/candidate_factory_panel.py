import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "V29_CANDIDATE_FACTORY_REPORT.md"

class CandidateFactoryPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f8fafc")
        self._build()

    def _build(self):
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x")
        tk.Label(
            header,
            text="CONN-CURE v29.3 — Candidate Factory / Evidence Portfolio",
            bg="#0f172a",
            fg="white",
            font=("Segoe UI", 12, "bold"),
            pady=8,
        ).pack(side="left", padx=12)

        btns = tk.Frame(self, bg="#e2e8f0")
        btns.pack(fill="x", pady=(0, 6))

        tk.Button(btns, text="▶ Ejecutar cartera v29.3", command=self.run_factory,
                  bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=6, pady=6)
        tk.Button(btns, text="↻ Cargar reporte", command=self.load_report,
                  bg="#475569", fg="white").pack(side="left", padx=6, pady=6)
        tk.Button(btns, text="📁 Abrir carpeta resultados", command=self.open_results,
                  bg="#0f766e", fg="white").pack(side="left", padx=6, pady=6)

        self.status = tk.StringVar(value="Listo. GREEN_COMPUTATIONAL no significa lab-ready.")
        tk.Label(self, textvariable=self.status, bg="#f8fafc", fg="#334155",
                 anchor="w", font=("Segoe UI", 9)).pack(fill="x", padx=10)

        self.text = tk.Text(self, wrap="word", height=28, font=("Consolas", 9))
        self.text.pack(fill="both", expand=True, padx=10, pady=8)
        self.load_report()

    def run_factory(self):
        self.status.set("Ejecutando candidate_factory.portfolio_builder...")
        self.update_idletasks()
        try:
            cmds = [
                [sys.executable, "-m", "candidate_factory.portfolio_builder"],
                [sys.executable, "-m", "dynamic_map.status_builder"],
                [sys.executable, "scripts/v29_2_update_dynamic_status_runtime.py"],
            ]
            output = []
            for cmd in cmds:
                p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
                output.append("$ " + " ".join(cmd))
                output.append(p.stdout)
                if p.stderr:
                    output.append(p.stderr)
                if p.returncode != 0:
                    raise RuntimeError("\n".join(output))
            self.text.delete("1.0", "end")
            self.text.insert("end", "\n".join(output))
            self.status.set("Cartera v29.2 generada. Cargando reporte...")
            self.load_report()
        except Exception as e:
            self.status.set("Error ejecutando v29.2")
            messagebox.showerror("CONN-CURE v29.3", str(e))

    def load_report(self):
        self.text.delete("1.0", "end")
        if REPORT.exists():
            self.text.insert("end", REPORT.read_text(encoding="utf-8", errors="replace"))
            self.status.set(f"Reporte cargado: {REPORT}")
        else:
            self.text.insert("end", "Aún no existe docs/V29_CANDIDATE_FACTORY_REPORT.md\nEjecuta la cartera v29.2.")
            self.status.set("Reporte no generado todavía.")

    def open_results(self):
        path = ROOT / "candidate_factory" / "results"
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))
        except Exception:
            messagebox.showinfo("Resultados", str(path))
