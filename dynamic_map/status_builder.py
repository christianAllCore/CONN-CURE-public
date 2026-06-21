"""Construye dynamic_status.json desde el estado actual de las branches.

Este builder es defensivo: si una rama falla, el mapa sigue renderizando.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from .route_registry import Route, load_route_registry

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
STATUS_PATH = HERE / "dynamic_status.json"
ESTADO_GLOBAL_PATH = PROJECT_ROOT / "multiagente_conn" / "results" / "estado_global.json"


def _read_cycle_from_estado_global() -> int:
    if not ESTADO_GLOBAL_PATH.exists():
        return 0
    try:
        data = json.loads(ESTADO_GLOBAL_PATH.read_text(encoding="utf-8"))
        return int(data.get("ciclo_actual", 0))
    except Exception:
        return 0


def _empty_candidate_counts() -> dict:
    return {"generated": 0, "primary": 0, "reserve": 0, "documented": 0, "excluded": 0}


def _empty_safety_counts() -> dict:
    return {"green": 0, "amber": 0, "red": 0, "black": 0}


def _build_route_block(route: Route) -> dict:
    block = {
        "route_id": route.route_id,
        "route_name": route.route_name,
        "status": route.current_status,
        "maturity_level": route.maturity_level,
        "readiness_score": 0.0,
        "candidate_counts": _empty_candidate_counts(),
        "safety": _empty_safety_counts(),
        "best_candidate": "",
        "main_blocker": "",
        "next_action": "",
        "last_change": "",
        "evidence_completeness": 0.0,
        "validation_requirement": "",
    }

    if route.route_id == "candidate_factory":
        try:
            _augment_candidate_factory(block)
        except Exception:
            pass

    if route.route_id == "peptide_hla":
        try:
            _augment_peptide_hla(block)
        except Exception:
            pass

    if route.route_id == "apa_immunopeptidome_signature":
        try:
            _augment_immunopeptidome_signature(block)
        except Exception:
            pass

    if route.route_id == "theranostics":
        try:
            _augment_theranostics(block)
        except Exception:
            pass

    if route.route_id == "diagnostic_stratification":
        try:
            _augment_diagnostic_stratification(block)
        except Exception:
            pass

    if route.route_id == "neoantigen_catalog":
        try:
            _augment_neoantigen_catalog(block)
        except Exception:
            pass

    if route.route_id == "molecular_concept_constructor":
        try:
            _augment_molecular_concept_constructor(block)
        except Exception:
            pass

    if route.route_id == "drug_repurposing_selectivity":
        try:
            _augment_drug_repurposing_selectivity(block)
        except Exception:
            pass

    if route.route_id == "coexpression_hypothesis":
        try:
            _augment_branch(block, "branches.coexpression_hypothesis.report")
        except Exception:
            pass

    if route.route_id == "adversarial_falsifier":
        try:
            _augment_branch(block, "branches.adversarial_falsifier.report")
        except Exception:
            pass

    if route.route_id == "wetlab_readiness":
        try:
            _augment_branch(block, "branches.wetlab_readiness.report")
        except Exception:
            pass

    return block


def _augment_branch(block: dict, report_module: str) -> None:
    """Hook genérico para las ramas-agente nuevas (co-expresión / adversarial /
    readiness). LEE el reporte cacheado vía build_branch_status (rápido). Si la
    rama no corrió aún o falla, no rompe el mapa."""
    import importlib
    mod = importlib.import_module(report_module)
    block.update(mod.build_branch_status())


def _augment_candidate_factory(block: dict) -> None:
    """Conecta Candidate Factory v1 sin tocar gates/scoring existentes."""
    try:
        from branches.candidate_factory.report import write_reports, build_branch_status
    except Exception:
        return
    try:
        write_reports()
    except Exception:
        pass
    status = build_branch_status()
    block.update(status)
    block["route_name"] = "Candidate Factory v1"
    block["validation_requirement"] = (
        "External evidence and expert review required; LAB-READY is never assigned automatically."
    )
    # Submodulo: capa predictiva APA (re-ranking computacional). Lee cache; no
    # re-entrena en cada refresh. Opt-in y guarded: si falta, no rompe nada.
    try:
        from branches.apa_predictive_model.report import build_branch_status as _apa_model
        block["apa_predictive_model"] = _apa_model()
    except Exception:
        pass


def _augment_peptide_hla(block: dict) -> None:
    # V35.1: portable lookup. Prefer project-local outputs and optional env var.
    candidate_dirs = []
    env_dir = os.environ.get("CONN_CURE_RISK_RESULTS")
    if env_dir:
        candidate_dirs.append(Path(env_dir))
    candidate_dirs.extend([
        PROJECT_ROOT / "candidate_factory" / "input",
        PROJECT_ROOT / "multiagente_conn" / "results" / "risk_calibration",
        PROJECT_ROOT / "branches" / "peptide_hla" / "results",
        Path("C:/DATA_LEAD_EC/IP_REGISTROS") / "_TOOLS" / "risk_calibration" / "results",
    ])
    csvs = []
    for rc_results in candidate_dirs:
        try:
            if rc_results.exists():
                csvs.extend(sorted(rc_results.glob("composite_wetlab_*.csv")))
        except Exception:
            pass
    if not csvs:
        block["status"] = "DATA_GAP"
        block["main_blocker"] = (
            "No composite_wetlab CSV found in project-local paths or CONN_CURE_RISK_RESULTS."
        )
        block["next_action"] = (
            "Generate or copy composite_wetlab_*.csv into candidate_factory/input/ "
            "or set CONN_CURE_RISK_RESULTS."
        )
        block["validation_requirement"] = "APA immunopeptidomics/MS evidence still required"
        block["evidence_completeness"] = 0.0
        return
    latest = max(csvs, key=lambda p: p.stat().st_mtime)
    import csv as csvmod
    with latest.open("r", encoding="utf-8") as handle:
        rows = list(csvmod.DictReader(handle))
    if not rows:
        return
    block["candidate_counts"]["generated"] = len(rows)
    block["candidate_counts"]["documented"] = len(rows)
    # Honesto: 'primary' implica lab-ready -> SIEMPRE 0. Los de feasibility alta
    # son primarios COMPUTACIONALES (siguen bloqueados por inmunopeptidomica MS),
    # se cuentan aparte y se mueven a reserva.
    n_comp_primary = sum(
        1 for row in rows
        if "HIGH" in row.get("feasibility_category", "")
        or "MEDIUM-HIGH" in row.get("feasibility_category", "")
    )
    block["candidate_counts"]["primary"] = 0
    block["candidate_counts"]["primary_computational"] = n_comp_primary
    block["candidate_counts"]["reserve"] = (
        block["candidate_counts"].get("reserve", 0) + n_comp_primary)
    block["status"] = "DATA_AVAILABLE"
    try:
        rows_sorted = sorted(rows, key=lambda row: -float(row.get("composite_wetlab_score", 0)))
        block["best_candidate"] = rows_sorted[0].get("peptide", "")
        block["readiness_score"] = float(rows_sorted[0].get("composite_wetlab_score", 0))
    except Exception:
        pass
    block["last_change"] = datetime.fromtimestamp(latest.stat().st_mtime).isoformat(timespec="seconds")
    block["main_blocker"] = (
        "Presentacion natural del peptido-HLA en tejido APA aun no demostrada. "
        "Requiere inmunopeptidomica por espectrometria de masas."
    )
    block["next_action"] = (
        "Validacion por experto: inmunopeptidomica MS en APA con HLA tipado. "
        "No es paso computacional; requiere laboratorio/colaborador."
    )
    block["validation_requirement"] = "Inmunopeptidomica MS en tejido APA"
    block["evidence_completeness"] = 40.0
    try:
        from branches.peptide_hla.presentation_gate import route_presentation_fields
        block.update(route_presentation_fields())
    except Exception:
        pass

def _augment_immunopeptidome_signature(block: dict) -> None:
    try:
        from branches.immunopeptidomics_atlas.report import (
            build_branch_status,
            run_example_analysis,
            write_reports,
        )
    except Exception:
        return
    try:
        write_reports(run_example_analysis())
    except Exception:
        pass
    block.update(build_branch_status())
    block["route_name"] = "APA Immunopeptidome Signature"
    block["validation_requirement"] = (
        "Natural presentation in APA tissue requires immunopeptidomics evidence"
    )


def _augment_theranostics(block: dict) -> None:
    try:
        from branches.theranostics.report import (
            build_branch_status,
            run_default_analysis,
            write_reports,
        )
    except Exception:
        return
    try:
        write_reports(run_default_analysis())
    except Exception:
        pass
    block.update(build_branch_status())
    block["route_name"] = "Theranostic Route"


def _augment_diagnostic_stratification(block: dict) -> None:
    import json as _json
    from branches.diagnostic_stratification import engine

    try:
        summary = _json.loads(engine.SUMMARY_JSON.read_text(encoding="utf-8"))
    except Exception:
        summary = engine.build_summary()
    subtypes = summary.get("subtypes", []) or []
    n = len(subtypes)
    block.update({
        "status": "DATA_AVAILABLE",
        "readiness_score": 18.0,
        "candidate_counts": {
            "generated": n,
            "primary": 0,
            "reserve": n,
            "documented": n,
            "excluded": 0,
        },
        "safety": {"green": 0, "amber": n, "red": 0, "black": 0},
        "best_candidate": summary.get("key_analyte", "18-oxocortisol"),
        "main_blocker": (
            "Requires a local APA cohort with known genotype and LC-MS/MS steroid panel; "
            "triage only, not a diagnostic replacement."
        ),
        "next_action": (
            "Calibrate the 18-oxocortisol cutoff locally and keep the route at expert review."
        ),
        "last_change": summary.get("generated", ""),
        "evidence_completeness": 30.0,
        "validation_requirement": (
            "Local genotyped APA cohort + LC-MS/MS steroid panel; does not replace AVS/genotyping."
        ),
    })


def _augment_neoantigen_catalog(block: dict) -> None:
    import json as _json
    from branches.neoantigen_catalog import engine

    try:
        summary = _json.loads(engine.SUMMARY_JSON.read_text(encoding="utf-8"))
    except Exception:
        summary = engine.build_summary()
    total = int(summary.get("total_mutations", 0) or 0)
    covered = int(summary.get("covered_in_project", 0) or 0)
    missing = int(summary.get("needs_generation", 0) or 0)
    block.update({
        "status": "DATA_AVAILABLE",
        "readiness_score": 22.0,
        "candidate_counts": {
            "generated": total,
            "primary": 0,
            "reserve": missing,
            "documented": covered,
            "excluded": 0,
        },
        "safety": {"green": 0, "amber": total, "red": 0, "black": 0},
        "best_candidate": "hotspot panel",
        "main_blocker": (
            "HLA binding predictions and natural presentation MS are still missing; "
            "all entries remain AMBER."
        ),
        "next_action": (
            "Fetch real UniProt sequences, generate windows, run HLA prediction, then require MS."
        ),
        "last_change": summary.get("generated", ""),
        "evidence_completeness": 25.0,
        "validation_requirement": "HLA prediction plus APA HLA-ligand MS; no invented sequences.",
    })


def _augment_molecular_concept_constructor(block: dict) -> None:
    from branches.molecular_concept_constructor import engine

    block.update(engine.build_branch_status())


def _augment_drug_repurposing_selectivity(block: dict) -> None:
    from branches.molecular_concept_constructor import molecular_universe_search

    block.update(molecular_universe_search.build_branch_status())
    block["route_name"] = "Repurposing + Selectivity Readiness"
    block["best_candidate"] = "known-compound benchmark"
    block["evidence_completeness"] = 28.0
    block["validation_requirement"] = (
        "Public-ID micro-screen readiness only; no GREEN and no lab-ready output."
    )


def _global_hypothesis_summary() -> dict:
    """Resumen global honesto (mejor hipotesis / reserva / control biologico).

    Reconcilia el 'best_candidate' entre submodulos: prioriza el re-ranking del
    APA Predictive Model (mas riguroso). NUNCA lab-ready.
    """
    out = {
        "best_hypothesis": None, "reserve_hypothesis": None,
        "biological_control": "CYP11B2 (marcador intracelular, no blanco de superficie)",
        "lab_ready": 0,
        "note": ("Hipotesis priorizadas para REVISION EXPERTA, condicionadas a "
                 "evidencia externa (IHC/MS/2do dataset). NUNCA lab-ready."),
    }
    try:
        import json as _json

        from branches.apa_predictive_model.report import SUMMARY
        if SUMMARY.exists():
            data = _json.loads(SUMMARY.read_text(encoding="utf-8"))
            experts = [c for c in data.get("candidates", [])
                       if c.get("final_status") == "EXPERT-REVIEW-READY"]
            if experts:
                out["best_hypothesis"] = experts[0]["gene"]
                if len(experts) > 1:
                    out["reserve_hypothesis"] = experts[1]["gene"]
    except Exception:
        pass
    return out


def build_status() -> dict:
    routes = load_route_registry()
    cycle = _read_cycle_from_estado_global()

    status = {
        "project": "CONN-CURE v2",
        "cycle": cycle,
        "last_update": datetime.now().isoformat(timespec="seconds"),
        "overall_readiness_index": 0.0,
        "best_current_route": "",
        "most_universal_route": "candidate_factory",
        "best_localization_route": "theranostics",
        "most_mature_therapeutic_route": "theranostics",
        "global_hypothesis_summary": _global_hypothesis_summary(),
        "most_critical_blocker": "Candidate Factory v1 already integrates local sources (seed, theranostics, real targets, GSE64957, HPA cross-check); the real blocker is now EXTERNAL evidence (MS-immunopeptidomics, IHC/surface protein, a 2nd independent APA dataset, expert review), not more computation.",
        "next_cycle_objective": "Obtain external evidence (MS / IHC / 2nd APA dataset) and expert review; do not relax safety gates or declare lab-ready automatically.",
        "routes": [_build_route_block(route) for route in routes if route.enabled],
        "laboratory_ready_portfolio": {
            "candidate_factory": _empty_candidate_counts(),
            "peptide_hla": _empty_candidate_counts(),
            "apa_immunopeptidome_signature": _empty_candidate_counts(),
            "universal_targets": _empty_candidate_counts(),
            "imaging_tracers": _empty_candidate_counts(),
            "theranostic_pairs": _empty_candidate_counts(),
            "delivery_vehicles": _empty_candidate_counts(),
            "silencing_targets": _empty_candidate_counts(),
        },
        "changes_since_last_run": {
            "new_candidates": [],
            "promoted": [],
            "demoted": [],
            "excluded": [],
            "score_changes": [],
            "new_blockers": [],
            "resolved_blockers": [],
            "branches_advanced": ["candidate_factory"],
            "branches_stalled": [],
        },
        "expert_feedback_integration": {
            "latest_feedback_summary": (
                "Adrenal biology expert feedback demoted peptide-HLA and promoted "
                "universal targets, localization, theranostics and delivery as safer "
                "hypothesis routes. Candidate Factory v1 implements the first minimal "
                "portfolio expansion layer."
            ),
            "assumptions_weakened": [
                "Predicted peptide-HLA presentation is sufficient",
                "Existing 12-target seed portfolio exhausts candidate space",
            ],
            "gates_added": [
                "no_lab_ready_auto",
                "candidate_factory_normalization",
            ],
            "routes_promoted": ["candidate_factory", "universal_targets", "imaging_tracers", "theranostics", "targeted_delivery"],
            "routes_demoted": ["peptide_hla"],
            "candidate_status_changes": [],
        },
    }

    if status["routes"]:
        priority_w = {"high": 3.0, "medium": 2.0, "low": 1.0}
        total_w = 0.0
        total_score = 0.0
        for route in routes:
            if not route.enabled:
                continue
            block = next((item for item in status["routes"] if item["route_id"] == route.route_id), None)
            if block is None:
                continue
            weight = priority_w.get(route.current_priority, 1.0)
            total_w += weight
            total_score += block.get("readiness_score", 0.0) * weight
        if total_w > 0:
            status["overall_readiness_index"] = round(total_score / total_w, 1)
        sorted_routes = sorted(status["routes"], key=lambda item: -item.get("readiness_score", 0.0))
        if sorted_routes:
            status["best_current_route"] = sorted_routes[0]["route_id"]

    return status


def write_status_to_disk(path: Optional[Path] = None) -> Path:
    p = path or STATUS_PATH
    status = build_status()
    p.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


if __name__ == "__main__":
    import sys
    path = write_status_to_disk()
    sys.stdout.write(f"[OK] dynamic_status escrito en {path}\n")
