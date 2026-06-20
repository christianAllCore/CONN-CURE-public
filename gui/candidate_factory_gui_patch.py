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
    dmp.ROUTE_FLOW_LABELS_EN["candidate_factory"] = ("Candidate Factory", "portfolio")
    dmp.ROUTE_STAGE["candidate_factory"] = 0
    dmp.ROUTE_MODULE_ACTIONS["candidate_factory"] = ("Abrir cartera factory", "analysis")
    dmp.ROUTE_MODULE_ACTIONS_EN["Abrir cartera factory"] = "Open Candidate Factory portfolio"

    dmp.ROUTE_EXEC_STEPS["candidate_factory"] = [
        {
            "icon": "download",
            "label": "1. GTEx seguridad tejido sano",
            "kind": "module",
            "target": "branches.theranostics.fetch_gtex",
        },
        {
            "icon": "download",
            "label": "2. UniProt localizacion subcelular",
            "kind": "module",
            "target": "branches.theranostics.fetch_uniprot",
        },
        {
            "icon": "download",
            "label": "3. GSE64957 APA vs ZG/ZF",
            "kind": "module",
            "target": "branches.theranostics.geo_apa",
        },
        {
            "icon": "download",
            "label": "4. HPA / surfaceome cross-check",
            "kind": "module",
            "target": "branches.theranostics.fetch_hpa",
        },
        {
            "icon": "report",
            "label": "5. Regenerar cartera teranostica base",
            "kind": "module",
            "target": "branches.theranostics.report",
        },
        {
            "icon": "report",
            "label": "6. Generar Candidate Factory ampliada",
            "kind": "module",
            "target": "branches.candidate_factory.report",
        },
        {
            "icon": "analysis",
            "label": "7. Busqueda agresiva de hipotesis (opt-in)",
            "kind": "module",
            "target": "branches.aggressive_hypothesis_search",
        },
        {
            "icon": "analysis",
            "label": "8. Constructor conceptual molecular (sin SMILES/sintesis)",
            "kind": "module",
            "target": "branches.molecular_concept_constructor",
        },
        {
            "icon": "report",
            "label": "9. Actualizar mapa dinamico",
            "kind": "module",
            "target": "dynamic_map.status_builder",
        },
    ]

    dmp.ROUTE_EXEC_NOTE["candidate_factory"] = (
        "Candidate Factory v1 ahora lee fuentes locales ya generadas: seed, cartera "
        "teranostica, real_targets, GSE64957, HPA cross-check y CSVs adicionales en "
        "branches/candidate_factory/data/. Ejecuta los pasos en orden para ampliar "
        "hipotesis sin relajar gates. El paso 7 genera un plan agresivo opt-in "
        "para explorar mas rutas y falsarlas; el paso 8 construye arquetipos "
        "abstractos sin salidas accionables. Mantiene 0 lab-ready automatico."
    )
    dmp.ROUTE_EXEC_NOTE_EN["candidate_factory"] = (
        "Candidate Factory v1 reads already-generated local sources: seed, "
        "theranostic portfolio, real_targets, GSE64957, HPA cross-check and "
        "additional CSVs in branches/candidate_factory/data/. Run the steps in "
        "order to broaden hypotheses without relaxing gates. Step 7 generates an "
        "opt-in aggressive plan to explore more routes and falsify them; step 8 "
        "builds abstract archetypes without actionable outputs. It keeps 0 "
        "automatic lab-ready candidates."
    )

    dmp.ROUTE_REPORT_HTML["candidate_factory"] = (
        "branches/candidate_factory/reports/candidate_factory_report.html"
    )

    dmp.ROUTE_DECISION_TEXT["candidate_factory"] = (
        "Fabrica hipotesis desde multiples fuentes locales y coordina busqueda agresiva opt-in antes de pedir mas ciclos a los mismos agentes."
    )

    dmp.ROUTE_PREREQ_TEXT["candidate_factory"] = (
        "Usa GTEx, UniProt, GSE64957, HPA y CSVs externos si existen localmente. No relaja safety ni sobre-afirma."
    )
    dmp._STEP_LABEL_EN.update({
        "1. GTEx seguridad tejido sano": "1. GTEx healthy-tissue safety",
        "2. UniProt localizacion subcelular": "2. UniProt subcellular localization",
        "3. GSE64957 APA vs ZG/ZF": "3. GSE64957 APA vs ZG/ZF",
        "4. HPA / surfaceome cross-check": "4. HPA / surfaceome cross-check",
        "5. Regenerar cartera teranostica base": "5. Regenerate base theranostic portfolio",
        "6. Generar Candidate Factory ampliada": "6. Generate extended Candidate Factory",
        "7. Busqueda agresiva de hipotesis (opt-in)": "7. Aggressive hypothesis search (opt-in)",
        "8. Constructor conceptual molecular (sin SMILES/sintesis)": "8. Molecular concept constructor (no SMILES/synthesis)",
        "9. Actualizar mapa dinamico": "9. Update dynamic map",
        "8. Actualizar mapa dinamico": "8. Update dynamic map",
        "7. Actualizar mapa dinamico": "7. Update dynamic map",
    })
