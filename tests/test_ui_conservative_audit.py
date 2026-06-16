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
from branches.theranostics.fetch_hpa import (  # noqa: E402
    plasma_membrane_flag, HPA_API, HPA_API_DISCLAIMER,
)
from branches.theranostics.packages import build_text  # noqa: E402
import empaquetar  # noqa: E402


PRIORITIZED_DOC = ROOT / "docs" / "PRIORITIZED_HYPOTHESES_NOT_LAB_READY.md"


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


# --- #6 (GPT): honestidad fina de HPA y paquetes ---
def test_hpa_unknown_is_not_no():
    assert plasma_membrane_flag([]) == "unknown"
    assert plasma_membrane_flag(None) == "unknown"
    assert plasma_membrane_flag(["Nuclear membrane"]) == "no"
    assert plasma_membrane_flag(["Mitochondria"]) == "no"
    assert plasma_membrane_flag(["Plasma membrane"]) == "yes"
    assert plasma_membrane_flag(["Vesicles", "Plasma membrane"]) == "yes"


def test_hpa_crosscheck_does_not_claim_ihc_unless_columns_exist():
    # La API pide subcelular (scml/scl) + RNA (rnatsm), NO una columna de IHC.
    assert "scml" in HPA_API and "scl" in HPA_API and "rnatsm" in HPA_API
    assert "not full ihc" in HPA_API_DISCLAIMER.lower()
    # No debe afirmar IHC de proteina sin una columna real de protein expression.
    for ihc_col in ("ab_", "prognostic", "t_RNA", "protein_array"):
        assert ihc_col not in HPA_API


def test_presentable_packages_mentions_confidential_annex_for_ms():
    t = build_text()
    assert "NDA" in t
    assert "colabora" in t.lower() or "collaboration" in t.lower()


def test_presentable_packages_no_therapeutic_claims():
    t = build_text()
    m = FORBIDDEN.search(t)
    assert m is None, f"PRESENTABLE_PACKAGES trae '{m.group() if m else None}'"


def test_research_roles_are_explicit_and_conservative():
    # 5 roles, cada uno declara que HACE y que NO prueba; ninguno afirma lab-ready.
    import re
    from branches.research_roles.roles import ROLES
    ids = {r["id"] for r in ROLES}
    assert {"scout", "gatekeeper", "reviewer", "reporter", "qa"} <= ids
    affirmative = re.compile(r"(es la cura|lab[-_ ]?ready\s*[:=]\s*true|safe for lab|"
                             r"sin riesgo|cura encontrada)", re.IGNORECASE)
    for role in ROLES:
        assert role.get("does") and role.get("not_proves") and role.get("steps")
        blob = role["does"] + " " + role["not_proves"]
        assert affirmative.search(blob) is None
    # gatekeeper (el que asigna estado) debe declarar que NUNCA es lab-ready
    gk = next(r for r in ROLES if r["id"] == "gatekeeper")
    assert "lab-ready" in gk["not_proves"].lower()


def test_evidence_matrix_panel_is_conservative():
    # La pantalla de Evidence Matrix debe declarar lab_ready y NO afirmar nada inseguro.
    import re
    from gui import candidate_factory_panel as cfp
    cols = [k for k, _, _ in cfp.MATRIX_COLS]
    assert "lab_ready" in cols and "final_status" in cols
    # frases AFIRMATIVAS inseguras (la mera mención negada esta permitida)
    affirmative = re.compile(
        r"(es la cura|cura encontrada|lab[-_ ]?ready\s*[:=]\s*true|safe for lab|"
        r"validated therapy|no risk\b|listo para laboratorio|is the cure)",
        re.IGNORECASE)
    for blob in (cfp.HELP_ES, cfp.HELP_EN):
        m = affirmative.search(blob)
        assert m is None, f"afirmacion insegura en ayuda: {m.group() if m else None}"
        # debe aclarar explicitamente que NO es lab-ready/cura/validacion
        assert "lab_ready = false" in blob.lower() or "lab-ready" in blob.lower()


# --- #7 (GPT): cierre auditable HPA/packager/titulos/rutas externas ---
def test_fetch_hpa_docstring_does_not_claim_active_api_is_full_ihc():
    from branches.theranostics import fetch_hpa
    doc = (fetch_hpa.__doc__ or "").lower()
    assert "api activa no es ihc completa" in doc
    assert "evidencia faltante" in doc
    assert "unknown" in doc and "no implica" in doc


def test_packager_excludes_audit_artifacts_and_detects_sensitive_names():
    assert "dist" in empaquetar.EXCLUDE_DIR_NAMES
    assert ".zip" in empaquetar.EXCLUDE_SUFFIXES
    assert ".sha256" in empaquetar.EXCLUDE_SUFFIXES
    assert ".pdf" in empaquetar.EXCLUDE_SUFFIXES
    assert ".cif" in empaquetar.EXCLUDE_SUFFIXES
    assert empaquetar.looks_sensitive_name(Path(".env"))
    assert empaquetar.looks_sensitive_name(Path("x/API_KEY.txt"))
    assert empaquetar.looks_sensitive_name(Path("secret.pem"))


def test_visible_public_title_uses_molecular_not_theranostic():
    from gui import discovery_map_panel as dmp
    assert dmp.COPY["es"]["subtitle"] == "APA MOLECULAR DISCOVERY MAP"
    assert dmp.COPY["en"]["subtitle"] == "APA MOLECULAR DISCOVERY MAP"


def test_external_script_missing_message_is_safe_text():
    src = (ROOT / "gui" / "discovery_map_panel.py").read_text(encoding="utf-8")
    # Guard bilingue: el boton externo no crashea, muestra mensaje claro ES + EN.
    assert "no está incluida en el paquete auditable" in src      # ES
    assert "not included in the auditable package" in src          # EN
    assert "[error] no existe el script" not in src


# --- #8: hipotesis priorizadas NO se confunden con lab-ready ---
def test_prioritized_hypotheses_doc_exists_and_keeps_lab_ready_zero():
    assert PRIORITIZED_DOC.exists()
    t = PRIORITIZED_DOC.read_text(encoding="utf-8")
    assert "Candidatos seguros / lab-ready: 0" in t
    assert "Hipótesis priorizadas: sí" in t
    assert "NO cambia el scoring" in t
    assert "NO convierte AMBER/RED en GREEN" in t


def test_prioritized_hypotheses_doc_is_not_final_candidate_list():
    t = PRIORITIZED_DOC.read_text(encoding="utf-8")
    assert "no conclusión" in t.lower()
    assert "Qué la tumbaría" in t
    assert "Qué la rescataría" in t
    assert "No relajar filtros para fabricar GREEN" in t
    forbidden_claims = [
        "candidato seguro confirmado",
        "lab-ready: sí",
        "uso clínico",
        "validación biológica confirmada",
    ]
    low = t.lower()
    for claim in forbidden_claims:
        assert claim not in low


def test_prioritized_hypotheses_doc_has_three_safe_buckets():
    t = PRIORITIZED_DOC.read_text(encoding="utf-8")
    assert "MS-testable peptide-HLA hypotheses" in t
    assert "Diagnostic / localization hypotheses" in t
    assert "Surfaceome / protein-in-situ hypotheses pending evidence" in t
    assert "No enviar secuencias" in t
