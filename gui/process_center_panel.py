"""Process Center panel for CONN-CURE.

Single GUI place for executable local processes, organized by scientific flow.
Presentation/orchestration only: it does not change gates, scoring, thresholds,
or lab-ready logic.
"""
from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import ttk, messagebox

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESS_GROUPS = [
    {
        "title": "0. Preparar evidencia local",
        "why": "Actualiza fuentes que alimentan safety, localización y ventana APA vs ZG/ZF.",
        "steps": [
            ("GTEx seguridad tejido sano", "branches.theranostics.fetch_gtex"),
            ("UniProt localización subcelular", "branches.theranostics.fetch_uniprot"),
            ("GSE64957 APA vs ZG/ZF", "branches.theranostics.geo_apa"),
            ("HPA / surfaceome cross-check", "branches.theranostics.fetch_hpa"),
        ],
    },
    {
        "title": "1. Evaluar rutas científicas",
        "why": "Recalcula rutas existentes sin relajar filtros ni promover candidatos.",
        "steps": [
            ("Cartera teranóstica", "branches.theranostics.report"),
            ("Firma inmunopeptidómica APA", "branches.immunopeptidomics_atlas.report"),
        ],
    },
    {
        "title": "2. Fabricar candidatos",
        "why": "Normaliza hipótesis desde seed, teranóstica, GSE64957, HPA, GTEx/UniProt y CSVs externos.",
        "steps": [
            ("Candidate Factory ampliada", "branches.candidate_factory.report"),
        ],
    },
    {
        "title": "3. Actualizar mapa y trazabilidad",
        "why": "Refresca dynamic_status.json y deja la interfaz sincronizada.",
        "steps": [
            ("Actualizar mapa dinámico", "dynamic_map.status_builder"),
        ],
    },
]

REPORTS = [
    ("Candidate Factory HTML", PROJECT_ROOT / "branches" / "candidate_factory" / "reports" / "candidate_factory_report.html"),
    ("Candidate Factory CSV", PROJECT_ROOT / "branches" / "candidate_factory" / "reports" / "candidate_factory_portfolio.csv"),
    ("Theranostic HTML", PROJECT_ROOT / "branches" / "theranostics" / "reports" / "theranostic_report.html"),
    ("Brief no confidencial", PROJECT_ROOT / "docs" / "brief_no_confidencial" / "BRIEF_NO_CONFIDENCIAL_CONSERVADOR.html"),
]


class ProcessCenterPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#07101d")
        self._queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self._running = False
        self._buttons: list[tk.Button] = []
        self._build()
        self.after(120, self._drain_queue)

    def _build(self) -> None:
        header = tk.Frame(self, bg="#0b1628")
        header.pack(fill="x")
        tk.Label(
            header,
            text="🧭 Centro de Procesos CONN-CURE",
            bg="#0b1628",
            fg="#e0f2fe",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w", padx=18, pady=(14, 2))
        tk.Label(
            header,
            text="Orden lógico: preparar datos → evaluar rutas → fabricar candidatos → actualizar mapa → revisar reportes. 0 lab-ready automático.",
            bg="#0b1628",
            fg="#9fb0ca",
            font=("Segoe UI", 10),
        ).pack(anchor="w", padx=18, pady=(0, 12))

        bar = tk.Frame(self, bg="#07101d")
        bar.pack(fill="x", padx=14, pady=10)
        self._btn_all = self._make_button(bar, "▶ Ejecutar flujo seguro completo", self.run_all, "#16a34a")
        self._btn_all.pack(side="left", padx=4)
        self._btn_status = self._make_button(bar, "↻ Solo actualizar mapa", lambda: self.run_modules(["dynamic_map.status_builder"]), "#0284c7")
        self._btn_status.pack(side="left", padx=4)
        self._btn_reports = self._make_button(bar, "📄 Abrir reportes", self._open_reports_menu, "#f59e0b")
        self._btn_reports.pack(side="left", padx=4)
        self._btn_clear = self._make_button(bar, "Limpiar consola", lambda: self._set_console(""), "#475569")
        self._btn_clear.pack(side="left", padx=4)

        body = tk.Frame(self, bg="#07101d")
        body.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        left = tk.Frame(body, bg="#07101d")
        left.pack(side="left", fill="both", expand=False, padx=(0, 10))
        right = tk.Frame(body, bg="#07101d")
        right.pack(side="left", fill="both", expand=True)

        for group in PROCESS_GROUPS:
            self._group_card(left, group)

        tk.Label(right, text="Consola de ejecución", bg="#07101d", fg="#e0f2fe", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.console = tk.Text(right, bg="#020617", fg="#dbeafe", insertbackground="#dbeafe", relief="flat", wrap="word", height=22)
        self.console.pack(fill="both", expand=True, pady=(6, 0))
        self._write("Centro listo. Ejecuta paso por paso o el flujo seguro completo.\n")

    def _make_button(self, parent, text: str, command, color: str) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg="white",
            activebackground=color,
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=5,
            font=("Segoe UI", 9, "bold"),
        )
        self._buttons.append(btn)
        return btn

    def _group_card(self, parent, group: dict[str, Any]) -> None:
        card = tk.Frame(parent, bg="#0f172a", highlightbackground="#1e3a5f", highlightthickness=1)
        card.pack(fill="x", pady=6)
        tk.Label(card, text=group["title"], bg="#0f172a", fg="#7dd3fc", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        tk.Label(card, text=group["why"], bg="#0f172a", fg="#cbd5e1", font=("Segoe UI", 9), wraplength=430, justify="left").pack(anchor="w", padx=12, pady=(0, 8))
        for label, module in group["steps"]:
            row = tk.Frame(card, bg="#0f172a")
            row.pack(fill="x", padx=12, pady=3)
            tk.Label(row, text=label, bg="#0f172a", fg="#e5eefb", font=("Segoe UI", 9), anchor="w", width=34).pack(side="left")
            self._make_button(row, "Ejecutar", lambda m=module: self.run_modules([m]), "#2563eb").pack(side="right")
        tk.Frame(card, height=6, bg="#0f172a").pack()

    def _set_busy(self, busy: bool) -> None:
        self._running = busy
        state = "disabled" if busy else "normal"
        for btn in self._buttons:
            try:
                btn.config(state=state)
            except Exception:
                pass

    def _set_console(self, text: str) -> None:
        self.console.delete("1.0", "end")
        if text:
            self.console.insert("end", text)

    def _write(self, text: str) -> None:
        self.console.insert("end", text)
        self.console.see("end")

    def _drain_queue(self) -> None:
        try:
            while True:
                kind, text = self._queue.get_nowait()
                if kind == "done":
                    self._write(text)
                    self._set_busy(False)
                else:
                    self._write(text)
        except queue.Empty:
            pass
        self.after(120, self._drain_queue)

    def run_all(self) -> None:
        modules = []
        for group in PROCESS_GROUPS:
            modules.extend(module for _label, module in group["steps"])
        self.run_modules(modules)

    def run_modules(self, modules: list[str]) -> None:
        if self._running:
            return
        self._set_busy(True)
        thread = threading.Thread(target=self._worker, args=(modules,), daemon=True)
        thread.start()

    def _worker(self, modules: list[str]) -> None:
        for module in modules:
            self._queue.put(("out", f"\n=== Ejecutando: python -m {module} ===\n"))
            cmd = [sys.executable, "-m", module]
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(PROJECT_ROOT),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                assert proc.stdout is not None
                for line in proc.stdout:
                    self._queue.put(("out", line))
                code = proc.wait()
                self._queue.put(("out", f"[exit code] {code}\n"))
                if code != 0:
                    self._queue.put(("out", "Flujo detenido por error. Revisa la salida anterior.\n"))
                    break
            except Exception as exc:
                self._queue.put(("out", f"ERROR ejecutando {module}: {exc}\n"))
                break
        self._queue.put(("done", "\nProceso finalizado. Ahora revisa mapa, Candidate Factory y Brief visual.\n"))

    def _open_reports_menu(self) -> None:
        existing = [(name, path) for name, path in REPORTS if path.exists()]
        if not existing:
            messagebox.showinfo("Reportes", "Aún no hay reportes generados. Ejecuta el flujo primero.")
            return
        win = tk.Toplevel(self)
        win.title("Reportes CONN-CURE")
        win.geometry("520x260")
        win.configure(bg="#07101d")
        tk.Label(win, text="Reportes disponibles", bg="#07101d", fg="#e0f2fe", font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=12)
        for name, path in existing:
            tk.Button(
                win,
                text=name,
                command=lambda p=path: webbrowser.open(p.resolve().as_uri()),
                bg="#0f172a",
                fg="#dbeafe",
                activebackground="#1e293b",
                activeforeground="#ffffff",
                relief="flat",
                cursor="hand2",
                padx=10,
                pady=7,
                anchor="w",
            ).pack(fill="x", padx=14, pady=4)
