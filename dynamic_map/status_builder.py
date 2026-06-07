"""Construye `dynamic_status.json` desde el estado actual de las branches.

En Fase 1 las branches son stubs vacíos. status_builder devuelve un
status válido con counts en 0 y status NOT_STARTED — esto permite que
el GUI Discovery Map renderice sin errores desde el día uno.

En fases siguientes (3-6) cada branch implementará un método estándar
para reportar sus candidates, que este builder agregará.
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from .route_registry import load_route_registry, Route

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
STATUS_PATH = HERE / "dynamic_status.json"
ESTADO_GLOBAL_PATH = (PROJECT_ROOT / "multiagente_conn" /
                       "results" / "estado_global.json")


def _read_cycle_from_estado_global() -> int:
    """Lee ciclo_actual del pipeline core (read-only)."""
    if not ESTADO_GLOBAL_PATH.exists():
        return 0
    try:
        d = json.loads(ESTADO_GLOBAL_PATH.read_text(encoding="utf-8"))
        return int(d.get("ciclo_actual", 0))
    except Exception:
        return 0


def _empty_candidate_counts() -> dict:
    return {"generated": 0, "primary": 0, "reserve": 0, "documented": 0, "excluded": 0}


def _empty_safety_counts() -> dict:
    return {"green": 0, "amber": 0, "red": 0, "black": 0}


def _build_route_block(route: Route) -> dict:
    """En Fase 1 todos los counts son 0 y status NOT_STARTED.

    EXCEPCIÓN: peptide_hla — leer del composite_wetlab_*.csv más reciente
    si existe (la rama ya tiene candidatos reales del pipeline existente).
    """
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

    # Bridge especial para peptide_hla — lee del Risk Calibration existente
    if route.route_id == "peptide_hla":
        try:
            _augment_peptide_hla(block)
        except Exception:
            pass  # nunca crashear el builder

    if route.route_id == "apa_immunopeptidome_signature":
        try:
            _augment_immunopeptidome_signature(block)
        except Exception:
            pass  # nunca crashear el builder

    if route.route_id == "theranostics":
        try:
            _augment_theranostics(block)
        except Exception:
            pass  # nunca crashear el builder

    return block


def _augment_peptide_hla(block: dict) -> None:
    """Lee composite_wetlab_*.csv más reciente de IP_REGISTROS/_TOOLS/risk_calibration/."""
    ip_root = Path("C:/DATA_LEAD_EC/IP_REGISTROS")
    rc_results = ip_root / "_TOOLS" / "risk_calibration" / "results"
    if not rc_results.exists():
        return
    csvs = sorted(rc_results.glob("composite_wetlab_*.csv"))
    if not csvs:
        return
    latest = max(csvs, key=lambda p: p.stat().st_mtime)
    import csv as csvmod
    with latest.open("r", encoding="utf-8") as f:
        rows = list(csvmod.DictReader(f))
    if not rows:
        return
    block["candidate_counts"]["generated"] = len(rows)
    block["candidate_counts"]["primary"] = sum(
        1 for r in rows if "MEDIUM-HIGH" in r.get("feasibility_category", "")
        or "HIGH" in r.get("feasibility_category", ""))
    block["status"] = "DATA_AVAILABLE"
    # mejor candidato = primero ordenado por composite
    try:
        rows_sorted = sorted(
            rows, key=lambda r: -float(r.get("composite_wetlab_score", 0)))
        block["best_candidate"] = rows_sorted[0].get("peptide", "")
        block["readiness_score"] = float(
            rows_sorted[0].get("composite_wetlab_score", 0))
    except Exception:
        pass
    block["last_change"] = datetime.fromtimestamp(
        latest.stat().st_mtime).isoformat(timespec="seconds")
    block["main_blocker"] = (
        "Presentacion natural del peptido-HLA en tejido APA AUN no demostrada. "
        "La mayoria de peptidos predichos no se detectan (feedback Arie Admon). "
        "Requiere inmunopeptidomica por espectrometria de masas (MS)."
    )
    block["next_action"] = (
        "Validacion por experto: inmunopeptidomica MS (empezar no dirigida, "
        "luego dirigida) en APA con HLA tipado y buen LC-MS. NO es paso "
        "computacional; requiere laboratorio/colaborador."
    )
    block["validation_requirement"] = (
        "Inmunopeptidomica MS en tejido APA (no hay paso in silico que lo cierre)"
    )
    block["evidence_completeness"] = 40.0
    # Gate de presentacion natural (PRUEBA 1 / feedback Arie): peptide_hla NO es
    # GREEN terapeutico sin MS directa; predictores = AMBER.
    try:
        from branches.peptide_hla.presentation_gate import route_presentation_fields
        block.update(route_presentation_fields())
    except Exception:
        pass


def _augment_immunopeptidome_signature(block: dict) -> None:
    """Lee el resumen local de la rama immunopeptidomics_atlas si existe."""
    try:
        from branches.immunopeptidomics_atlas.report import (
            run_example_analysis, write_reports, build_branch_status,
        )
    except Exception:
        return
    try:
        write_reports(run_example_analysis())  # regenera resumen (textos al dia)
    except Exception:
        pass
    status = build_branch_status()
    block.update(status)
    block["route_name"] = "APA Immunopeptidome Signature"
    block["validation_requirement"] = (
        "Natural presentation in APA tissue requires immunopeptidomics evidence"
    )


def _augment_theranostics(block: dict) -> None:
    """(Re)ejecuta el motor teranostico (offline/sintetico) y refleja su estado.

    Correr el analisis aqui hace que "Actualizar mapa" = ejecutar la rama. Es
    barato (parseo CSV + scoring, sin red). Si falla, cae al ultimo summary.
    """
    try:
        from branches.theranostics.report import (
            run_default_analysis, write_reports, build_branch_status,
        )
    except Exception:
        return
    try:
        write_reports(run_default_analysis())
    except Exception:
        pass  # usar el ultimo summary disponible si el run falla
    status = build_branch_status()
    block.update(status)
    block["route_name"] = "Theranostic Route"


def build_status() -> dict:
    """Construye el dict del dynamic_status.json (no escribe a disco)."""
    routes = load_route_registry()
    cycle = _read_cycle_from_estado_global()

    status = {
        "project": "CONN-CURE v2",
        "cycle": cycle,
        "last_update": datetime.now().isoformat(timespec="seconds"),
        "overall_readiness_index": 0.0,
        "best_current_route": "",
        "most_universal_route": "",
        "best_localization_route": "",
        "most_mature_therapeutic_route": "",
        "most_critical_blocker": "",
        "next_cycle_objective": "",
        "routes": [_build_route_block(r) for r in routes if r.enabled],
        "laboratory_ready_portfolio": {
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
            "branches_advanced": [],
            "branches_stalled": [],
        },
        "expert_feedback_integration": {
            "latest_feedback_summary": (
                "Adrenal biology expert (Gomez-Sanchez 2026-06-04) raised "
                "concern that natural antigen availability, immune recognition, "
                "and single amino-acid discriminability in APA are not "
                "demonstrated; validation would be technically difficult and "
                "expensive."
            ),
            "assumptions_weakened": [
                "APA mutant proteins reach antigen-processing machinery",
                "Single amino-acid mutation is discriminable by T-cells",
            ],
            "gates_added": [
                "antigen_presentation_safety",
                "single_aa_discriminability_safety",
                "apa_tissue_feasibility_safety",
            ],
            "routes_promoted": ["universal_targets", "imaging_tracers",
                                "theranostics", "targeted_delivery"],
            "routes_demoted": ["peptide_hla"],
            "candidate_status_changes": [],
        },
    }

    # Calcular agregados
    if status["routes"]:
        # Sumar readiness ponderado por priority
        priority_w = {"high": 3.0, "medium": 2.0, "low": 1.0}
        total_w = 0.0
        total_score = 0.0
        for r in load_route_registry():
            if not r.enabled:
                continue
            block = next((b for b in status["routes"]
                          if b["route_id"] == r.route_id), None)
            if block is None:
                continue
            w = priority_w.get(r.current_priority, 1.0)
            total_w += w
            total_score += block["readiness_score"] * w
        if total_w > 0:
            status["overall_readiness_index"] = round(total_score / total_w, 1)

        # Mejor ruta = la de mayor readiness_score
        sorted_routes = sorted(
            status["routes"],
            key=lambda b: -b.get("readiness_score", 0)
        )
        if sorted_routes:
            status["best_current_route"] = sorted_routes[0]["route_id"]

    # Defaults narrativos para Fase 1
    status["most_universal_route"] = "universal_targets"
    status["best_localization_route"] = "imaging_tracers"
    status["most_mature_therapeutic_route"] = "peptide_hla"  # única con data real hoy
    status["most_critical_blocker"] = (
        "Universal APA target discovery branch not yet implemented "
        "(only peptide_hla has real data; other 5 branches are stubs)."
    )
    status["next_cycle_objective"] = (
        "FASE 2: implementar pestaña Cure Discovery Map en GUI. "
        "FASE 3: adapter peptide_hla. "
        "FASE 4: collector + scorer básico para universal_targets."
    )

    status["most_critical_blocker"] = (
        "APA-specific HLA immunopeptidomics evidence remains unavailable or "
        "not loaded; atlas-supported signatures are hypothesis-generating."
    )
    status["next_cycle_objective"] = (
        "FASE 3: import public atlas tables and run APA differential "
        "immunopeptidome signature scoring without touching pipeline core."
    )

    return status


def write_status_to_disk(path: Optional[Path] = None) -> Path:
    """Construye el status y lo escribe. Devuelve el path escrito."""
    p = path or STATUS_PATH
    status = build_status()
    p.write_text(
        json.dumps(status, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return p


if __name__ == "__main__":
    import sys
    p = write_status_to_disk()
    sys.stdout.write(f"[OK] dynamic_status escrito en {p}\n")
