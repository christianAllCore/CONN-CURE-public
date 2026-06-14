# -*- coding: utf-8 -*-
"""V35 — Candidate Factory GUI canonicalization patch.

Makes the GUI display the canonical branches/candidate_factory report first,
while preserving the legacy candidate_factory output for compatibility.

UX/orchestration only. Does not change gates, scoring, LAB_READY or scientific
engines.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from tkinter import messagebox

ROOT = Path(__file__).resolve().parent.parent
CANONICAL_DIR = ROOT / "branches" / "candidate_factory" / "reports"
CANONICAL_SUMMARY = CANONICAL_DIR / "candidate_factory_summary.json"
CANONICAL_CSV = CANONICAL_DIR / "candidate_factory_portfolio.csv"
CANONICAL_HTML = CANONICAL_DIR / "candidate_factory_report.html"
LEGACY_MD = ROOT / "docs" / "V29_CANDIDATE_FACTORY_REPORT.md"
LEGACY_DIR = ROOT / "candidate_factory" / "results"


def _summarize_canonical() -> str:
    if not CANONICAL_SUMMARY.exists():
        return ""
    try:
        data = json.loads(CANONICAL_SUMMARY.read_text(encoding="utf-8"))
    except Exception as exc:
        return f"No se pudo leer {CANONICAL_SUMMARY}: {exc}\n"

    counts = data.get("counts", {}) or {}
    lines = [
        "CONN-CURE — Candidate Factory canonical branch report",
        "=" * 72,
        "Interpretación segura:",
        "  Portafolio computacional de hipótesis para revisión experta.",
        "  No lab-ready automático. No cambia gates, scoring ni lógica científica.",
        "",
        f"Generado: {data.get('generated_at', '')}",
        f"Modo: {data.get('mode', '')}",
        "",
        "Conteos:",
    ]
    for key in ("generated", "documented", "excluded", "reserve", "red", "amber", "green_computational", "expert_review_ready", "lab_ready"):
        if key in counts:
            lines.append(f"  {key}: {counts.get(key)}")
    lines.extend([
        "",
        f"Bloqueador principal: {data.get('main_blocker', '')}",
        f"Siguiente acción: {data.get('next_action', '')}",
        "",
        "Archivos canónicos:",
        f"  summary: {CANONICAL_SUMMARY}",
        f"  csv:     {CANONICAL_CSV}",
        f"  html:    {CANONICAL_HTML}",
        "",
        "Primeras filas:",
    ])

    for row in (data.get("candidate_rows", []) or [])[:80]:
        lines.append(
            f"- {row.get('gene_or_peptide','')} | {row.get('modality','')} | "
            f"{row.get('final_status','')} | blocker={row.get('main_blocker','')}"
        )
    return "\n".join(lines) + "\n"


def apply_v35_candidate_factory_panel_patch() -> None:
    try:
        import gui.candidate_factory_panel as panel_mod
    except Exception:
        return

    cls = getattr(panel_mod, "CandidateFactoryPanel", None)
    if cls is None or getattr(cls, "_v35_canonicalized", False):
        return

    def run_factory(self):
        self.status.set("Ejecutando Candidate Factory canónica + legado v29.3...")
        self.update_idletasks()
        cmds = [
            [sys.executable, "-m", "branches.candidate_factory.report"],
            [sys.executable, "-m", "candidate_factory.portfolio_builder"],
            [sys.executable, "-m", "dynamic_map.status_builder"],
            [sys.executable, "scripts/v29_2_update_dynamic_status_runtime.py"],
        ]
        output = []
        try:
            for cmd in cmds:
                output.append("$ " + " ".join(cmd))
                p = subprocess.run(
                    cmd,
                    cwd=str(ROOT),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if p.stdout:
                    output.append(p.stdout)
                if p.stderr:
                    output.append(p.stderr)
                if p.returncode != 0:
                    output.append(f"[exit code] {p.returncode}")
                    raise RuntimeError("\n".join(output))
            self.text.delete("1.0", "end")
            self.text.insert("end", "\n".join(output))
            self.status.set("Cartera canónica + legado actualizados. Cargando reporte canónico...")
            self.load_report()
        except Exception as exc:
            self.status.set("Error ejecutando Candidate Factory")
            messagebox.showerror("CONN-CURE Candidate Factory", str(exc))

    def load_report(self):
        self.text.delete("1.0", "end")
        canonical = _summarize_canonical()
        if canonical:
            self.text.insert("end", canonical)
            self.status.set(f"Reporte canónico cargado: {CANONICAL_SUMMARY}")
            return
        if LEGACY_MD.exists():
            self.text.insert("end", LEGACY_MD.read_text(encoding="utf-8", errors="replace"))
            self.status.set(f"Reporte legado cargado: {LEGACY_MD}")
            return
        self.text.insert(
            "end",
            "Aún no existe reporte canónico ni legado.\n"
            "Ejecuta la cartera. Se generará branches/candidate_factory/reports/* "
            "y candidate_factory/results/*.\n",
        )
        self.status.set("Reporte no generado todavía.")

    def open_results(self):
        path = CANONICAL_DIR if CANONICAL_DIR.exists() else LEGACY_DIR
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))
        except Exception:
            messagebox.showinfo(i18n.t("ui_results"), str(path))

    cls.run_factory = run_factory
    cls.load_report = load_report
    cls.open_results = open_results
    cls._v35_canonicalized = True
