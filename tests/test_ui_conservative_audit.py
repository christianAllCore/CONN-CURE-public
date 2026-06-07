"""Auditoria conservadora UX/cientifica del Mapa / Control Center.

Verifica que la GUI sea honesta: sin lenguaje de cura, sin botones placebo,
rutas no computacionales mostradas como compuertas, y StatusStrip que no implica
exito experimental.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gui.route_guidance import ROUTE_GUIDANCE  # noqa: E402
from gui.discovery_map_panel import ROUTE_EXEC_STEPS, ROUTE_EXEC_ALIASES  # noqa: E402
from gui.conservative_language import (  # noqa: E402
    phase_from_score, sanitize_text, FORBIDDEN,
)


def _tk():
    import tkinter as tk
    try:
        r = tk.Tk()
        r.withdraw()
        return r
    except Exception:
        return None


# --- #3: botones exec_steps siempre apuntan a pasos reales (no placebo) ---
def test_exec_buttons_have_real_steps_or_alias():
    for rid, g in ROUTE_GUIDANCE.items():
        actions = [b.get("action") for b in g.get("botones", [])]
        if "exec_steps" not in actions:
            continue
        assert rid in ROUTE_EXEC_STEPS or rid in ROUTE_EXEC_ALIASES, (
            f"{rid} muestra 'Ejecutar pasos' pero no tiene pasos ni alias")
        if rid in ROUTE_EXEC_ALIASES:
            tgt = ROUTE_EXEC_ALIASES[rid]
            assert ROUTE_EXEC_STEPS.get(tgt), f"alias {rid}->{tgt} sin pasos reales"


# --- #1: nada de lenguaje de cura en la UI visible ---
def test_no_cure_language_in_visible_ui():
    for s in (5, 34, 50, 74, 90, 97.5, 100, None):
        ph = phase_from_score(s)
        assert ph
        m = FORBIDDEN.search(ph)
        assert m is None, f"phase_from_score({s}) trae '{m.group() if m else None}'"
    dirty = ("La cura existe — en proceso de aprobacion; tratamiento validado; "
             "terapia probada; probando en pacientes cerca de la cura")
    clean = sanitize_text(dirty)
    m = FORBIDDEN.search(clean)
    assert m is None, f"sanitize_text dejo '{m.group() if m else None}': {clean}"


# --- #4: rutas no computacionales = compuerta, no 'no iniciada 0.0/100' ---
def test_non_computational_routes_show_gate_not_zero_score():
    root = _tk()
    if root is None:
        pytest.skip("Tk no disponible")
    try:
        from gui.discovery_map_panel import DiscoveryMapPanel
        p = DiscoveryMapPanel(root, allow_focus=False, navigate=lambda *a, **k: None)
        for rid in ("universal_targets", "apa_normal_safety_gate",
                    "experimental_feasibility"):
            route = {"route_id": rid, "status": "not_started",
                     "readiness_score": 0.0, "candidate_counts": {}}
            lbl = p._route_state_label(route)
            assert "compuerta" in lbl.lower(), f"{rid}: '{lbl}'"
            assert "0.0/100" not in lbl and "no iniciada" not in lbl.lower()
    finally:
        root.destroy()


# --- #2: StatusStrip no implica exito experimental ---
def test_status_strip_does_not_imply_experimental_success():
    root = _tk()
    if root is None:
        pytest.skip("Tk no disponible")
    try:
        from gui.status_strip import StatusStrip
        s = StatusStrip(root)
        s.refresh()
        score_txt = s._score_lbl.cget("text")
        phase_txt = s._phase_lbl.cget("text")
        lab_txt = s._labready_lbl.cget("text")
        assert "in silico" in score_txt.lower(), score_txt
        assert FORBIDDEN.search(phase_txt) is None, phase_txt
        assert "seguros: 0" in lab_txt.lower(), lab_txt
        assert "presentables" in lab_txt.lower(), lab_txt
    finally:
        root.destroy()
