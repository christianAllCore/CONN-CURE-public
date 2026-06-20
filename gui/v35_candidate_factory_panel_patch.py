# -*- coding: utf-8 -*-
"""V35 - Candidate Factory GUI canonicalization patch.

Shows the canonical branches/candidate_factory report first while preserving
the legacy candidate_factory output for compatibility.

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

import gui.i18n as i18n

ROOT = Path(__file__).resolve().parent.parent
CANONICAL_DIR = ROOT / "branches" / "candidate_factory" / "reports"
CANONICAL_SUMMARY = CANONICAL_DIR / "candidate_factory_summary.json"
CANONICAL_CSV = CANONICAL_DIR / "candidate_factory_portfolio.csv"
CANONICAL_HTML = CANONICAL_DIR / "candidate_factory_report.html"
AGGRESSIVE_HTML = ROOT / "branches" / "aggressive_hypothesis_search" / "reports" / "aggressive_hypothesis_search.html"
CONSTRUCTOR_HTML = ROOT / "branches" / "molecular_concept_constructor" / "reports" / "molecular_concept_constructor.html"
LEGACY_MD = ROOT / "docs" / "V29_CANDIDATE_FACTORY_REPORT.md"
LEGACY_DIR = ROOT / "candidate_factory" / "results"

V35_TEXT = {
    "es": {
        "read_error": "No se pudo leer {path}: {error}\n",
        "title": "CONN-CURE - Candidate Factory canonical branch report",
        "safe": "Interpretacion segura:",
        "safe_1": "  Portafolio computacional de hipotesis para revision experta.",
        "safe_2": "  No lab-ready automatico. No cambia gates, scoring ni logica cientifica.",
        "generated": "Generado",
        "mode": "Modo",
        "counts": "Conteos:",
        "blocker": "Bloqueador principal",
        "next_action": "Siguiente accion",
        "files": "Archivos canonicos:",
        "aggressive": "Plan agresivo opt-in",
        "constructor": "Constructor conceptual molecular",
        "first_rows": "Primeras filas:",
        "running": "Ejecutando Candidate Factory canonica + busqueda agresiva + constructor conceptual + legado v29.3...",
        "updated": "Cartera canonica + plan agresivo + constructor conceptual actualizados. Cargando reporte canonico...",
        "run_error": "Error ejecutando Candidate Factory",
        "canonical_loaded": "Reporte canonico cargado: {path}",
        "legacy_loaded": "Reporte legado cargado: {path}",
        "missing_report": (
            "Aun no existe reporte canonico ni legado.\n"
            "Ejecuta la cartera. Se generara branches/candidate_factory/reports/*, "
            "branches/aggressive_hypothesis_search/reports/*, "
            "branches/molecular_concept_constructor/reports/* y candidate_factory/results/*.\n"
        ),
        "missing_status": "Reporte no generado todavia.",
    },
    "en": {
        "read_error": "Could not read {path}: {error}\n",
        "title": "CONN-CURE - Candidate Factory canonical branch report",
        "safe": "Safe interpretation:",
        "safe_1": "  Computational hypothesis portfolio for expert review.",
        "safe_2": "  No automatic lab-ready status. Gates, scoring and scientific logic are unchanged.",
        "generated": "Generated",
        "mode": "Mode",
        "counts": "Counts:",
        "blocker": "Main blocker",
        "next_action": "Next action",
        "files": "Canonical files:",
        "aggressive": "Opt-in aggressive plan",
        "constructor": "Molecular concept constructor",
        "first_rows": "First rows:",
        "running": "Running canonical Candidate Factory + aggressive search + concept constructor + legacy v29.3...",
        "updated": "Canonical portfolio + aggressive plan + concept constructor updated. Loading canonical report...",
        "run_error": "Error running Candidate Factory",
        "canonical_loaded": "Canonical report loaded: {path}",
        "legacy_loaded": "Legacy report loaded: {path}",
        "missing_report": (
            "No canonical or legacy report exists yet.\n"
            "Run the portfolio. It will generate branches/candidate_factory/reports/*, "
            "branches/aggressive_hypothesis_search/reports/*, "
            "branches/molecular_concept_constructor/reports/* and candidate_factory/results/*.\n"
        ),
        "missing_status": "Report has not been generated yet.",
    },
}


def _eng() -> bool:
    try:
        return i18n.is_english()
    except Exception:
        return False


def _txt(key: str, **kwargs) -> str:
    value = V35_TEXT["en" if _eng() else "es"].get(key, key)
    return value.format(**kwargs) if kwargs else value


def _summarize_canonical() -> str:
    if not CANONICAL_SUMMARY.exists():
        return ""
    try:
        data = json.loads(CANONICAL_SUMMARY.read_text(encoding="utf-8"))
    except Exception as exc:
        return _txt("read_error", path=CANONICAL_SUMMARY, error=exc)

    counts = data.get("counts", {}) or {}
    lines = [
        _txt("title"),
        "=" * 72,
        _txt("safe"),
        _txt("safe_1"),
        _txt("safe_2"),
        "",
        f"{_txt('generated')}: {data.get('generated_at', '')}",
        f"{_txt('mode')}: {data.get('mode', '')}",
        "",
        _txt("counts"),
    ]
    for key in (
        "generated", "documented", "excluded", "reserve", "red", "amber",
        "green_computational", "expert_review_ready", "lab_ready",
    ):
        if key in counts:
            lines.append(f"  {key}: {counts.get(key)}")
    lines.extend([
        "",
        f"{_txt('blocker')}: {data.get('main_blocker', '')}",
        f"{_txt('next_action')}: {data.get('next_action', '')}",
        "",
        _txt("files"),
        f"  summary: {CANONICAL_SUMMARY}",
        f"  csv:     {CANONICAL_CSV}",
        f"  html:    {CANONICAL_HTML}",
        f"  {_txt('aggressive')}: {AGGRESSIVE_HTML}",
        f"  {_txt('constructor')}: {CONSTRUCTOR_HTML}",
        "",
        _txt("first_rows"),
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
        self.status.set(_txt("running"))
        self.update_idletasks()
        cmds = [
            [sys.executable, "-m", "branches.candidate_factory.report"],
            [sys.executable, "-m", "branches.aggressive_hypothesis_search"],
            [sys.executable, "-m", "branches.molecular_concept_constructor"],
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
            self.status.set(_txt("updated"))
            self.load_report()
        except Exception as exc:
            self.status.set(_txt("run_error"))
            messagebox.showerror("CONN-CURE Candidate Factory", str(exc))

    def load_report(self):
        self.text.delete("1.0", "end")
        canonical = _summarize_canonical()
        if canonical:
            self.text.insert("end", canonical)
            self.status.set(_txt("canonical_loaded", path=CANONICAL_SUMMARY))
            return
        if LEGACY_MD.exists():
            self.text.insert("end", LEGACY_MD.read_text(encoding="utf-8", errors="replace"))
            self.status.set(_txt("legacy_loaded", path=LEGACY_MD))
            return
        self.text.insert("end", _txt("missing_report"))
        self.status.set(_txt("missing_status"))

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
