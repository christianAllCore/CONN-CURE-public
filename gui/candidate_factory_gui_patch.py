"""GUI helpers for Candidate Factory v1.

Presentation-only patch. It registers the new route in the Discovery Map UI.
It does not touch scientific gates, theranostic scoring, peptide-HLA scoring,
or lab-ready logic.
"""
from __future__ import annotations

_PATCHED = False


def apply_candidate_factory_gui_patch() -> None:
    global _PATCHED
    if _PATCHED:
        return
    _PATCHED = True

    try:
        import gui.discovery_map_panel as dmp
    except Exception:
        return

    dmp.ROUTE_FLOW_LABELS_ES["candidate_factory"] = ("Fabrica", "candidatos")
    dmp.ROUTE_STAGE["candidate_factory"] = 0
    dmp.ROUTE_MODULE_ACTIONS["candidate_factory"] = ("Abrir cartera factory", "analysis")

    dmp.ROUTE_EXEC_STEPS["candidate_factory"] = [
        {
            "icon": "report",
            "label": "1. Generar Candidate Factory v1 minima",
            "kind": "module",
            "target": "branches.candidate_factory.report",
        },
        {
            "icon": "report",
            "label": "2. Actualizar mapa dinamico",
            "kind": "module",
            "target": "dynamic_map.status_builder",
        },
    ]

    dmp.ROUTE_EXEC_NOTE["candidate_factory"] = (
        "Candidate Factory v1 amplia el universo de hipotesis sin relajar gates. "
        "Esta version minima normaliza una cartera seed, documenta bloqueadores y "
        "mantiene 0 lab-ready automatico. Al terminar, presiona Actualizar mapa y "
        "genera el Brief visual."
    )

    dmp.ROUTE_REPORT_HTML["candidate_factory"] = (
        "branches/candidate_factory/reports/candidate_factory_summary.json"
    )

    dmp.ROUTE_DECISION_TEXT["candidate_factory"] = (
        "Nueva etapa: fabrica hipotesis normalizadas antes de pedir mas ciclos a los mismos agentes."
    )

    dmp.ROUTE_PREREQ_TEXT["candidate_factory"] = (
        "Punto de entrada para ampliar candidatos. No depende de relajar safety ni de declarar cura."
    )
