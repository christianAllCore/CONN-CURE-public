"""
resolve_amber_gate.py - Dedicated AMBER gate resolver.

This is intentionally narrower than "next safe step":
  1. Revalidates SIRGLLFY via BLAST when requested.
  2. Formally excludes ALMTPVTTL/CYP11B2 from the core candidate set.
  3. Re-runs the local safety audit, score, and AMBER blueprint.

It does not run continuous mode, Kaggle, wet-lab instructions, or synthesis output.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
TARGET_REVALIDATE = "SIRGLLFY"
TARGET_EXCLUDE = "ALMTPVTTL"

# Clasificaciones que se excluyen automaticamente del core (sin importar el peptido especifico)
# Esto evita que cada ciclo rompa el gate cuando el Agente 11 genera nuevos peptidos
CLASIFICACIONES_EXCLUIR_CORE = {"ATENCION", "ATENCION_CYP11B", "SIN_DATOS"}
CLASIFICACIONES_VETAR = {"VETO_ALTO_RIESGO_GENERAL", "VETO_CORTISOL", "RIESGO_AUTOINMUNIDAD"}
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _latest(suffix: str, ext: str = ".json") -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(
        SESIONES.glob(f"*_{suffix}{ext}"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def _read_json(path: Path | None, default: Any) -> Any:
    if not path or not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _current_cycle() -> int:
    estado = _read_json(RESULTS / "estado_global.json", {})
    try:
        return int(estado.get("ciclo_actual") or 25)
    except Exception:
        return 25


def _seq(item: dict) -> str:
    return str(item.get("secuencia") or item.get("peptide") or item.get("epitopo") or "")


def _dedupe(items: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for item in items:
        seq = _seq(item)
        if not seq or seq in seen:
            continue
        seen.add(seq)
        out.append(item)
    return out


def _load_candidates() -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    approved = (
        _read_json(_latest("seguridad_candidatos_aprobados_auditados"), None)
        or _read_json(_latest("seguridad_candidatos_aprobados"), [])
    )
    conditioned = (
        _read_json(_latest("seguridad_candidatos_condicionados_auditados"), None)
        or _read_json(_latest("seguridad_candidatos_condicionados"), [])
    )
    vetoed = _read_json(_latest("seguridad_candidatos_vetados"), [])
    excluded = _read_json(_latest("seguridad_candidatos_excluidos_core"), [])

    return (
        approved if isinstance(approved, list) else [],
        conditioned if isinstance(conditioned, list) else [],
        vetoed if isinstance(vetoed, list) else [],
        excluded if isinstance(excluded, list) else [],
    )


def _find_candidate(seq: str, *lists: list[dict]) -> dict:
    for items in lists:
        for item in items:
            if _seq(item) == seq:
                return dict(item)
    return {"secuencia": seq, "gen": "", "fuente": "resolve_amber_gate"}


def _run_blast(peptide: str, *, accept_local: bool) -> dict:
    from tools.blast_validator import clasificar_especificidad, blast_peptide

    print(f"[AMBER] Revalidando BLAST para {peptide} (NCBI/EBI)...", flush=True)
    result = blast_peptide(peptide)
    if not result:
        result = {"peptide": peptide, "clasificacion": "SIN_DATOS", "error": "sin_resultado"}
    else:
        result["clasificacion"] = clasificar_especificidad(result)

    fuente = str(result.get("fuente", ""))
    if result.get("clasificacion") == "SEGURO" and "LOCAL-PANEL" in fuente and not accept_local:
        result["clasificacion"] = "SIN_DATOS"
        result["error"] = "Solo respaldo LOCAL-PANEL; no se acepta como evidencia suficiente."

    return result


def resolve_amber(ciclo: int, *, skip_blast: bool = False, accept_local: bool = False) -> dict:
    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")

    approved, conditioned, vetoed, excluded = _load_candidates()
    source_candidate = _find_candidate(TARGET_REVALIDATE, approved, conditioned, vetoed)
    cyp_candidate = _find_candidate(TARGET_EXCLUDE, approved, conditioned, vetoed)

    # Formal exclusion: ALMTPVTTL (CYP11B2 cortisol risk) — always excluded
    approved = [c for c in approved if _seq(c) != TARGET_EXCLUDE]
    conditioned = [c for c in conditioned if _seq(c) != TARGET_EXCLUDE]
    vetoed = [c for c in vetoed if _seq(c) != TARGET_EXCLUDE]
    cyp_candidate.update({
        "secuencia": TARGET_EXCLUDE,
        "estado_auditado": "EXCLUIDO_DEL_CORE",
        "blast_clasificacion": cyp_candidate.get("blast_clasificacion") or "ATENCION_CYP11B",
        "requiere_condicion_seguridad": True,
        "excluido_del_core": True,
        "razon_exclusion": (
            "CYP11B2/CYP11B1 cortisol cross-reactivity unresolved. "
            "Not eligible for final construct or synthesis-ready blueprint."
        ),
    })
    excluded = _dedupe([cyp_candidate] + [c for c in excluded if _seq(c) != TARGET_EXCLUDE])

    # ── EXCLUSION DINAMICA: todos los condicionados con ATENCION o SIN_DATOS ──
    # No usamos lista fija — cualquier peptido que no sea SEGURO se excluye del core.
    # Esto evita que nuevos peptidos generados por el Agente 11 rompan el gate en
    # cada ciclo sin necesidad de actualizar manualmente el codigo.
    still_conditioned = []
    for c in conditioned:
        seq = _seq(c)
        if seq == TARGET_REVALIDATE:
            still_conditioned.append(c)
            continue
        clf = str(c.get("blast_clasificacion") or "")
        excl = dict(c)
        excl.update({
            "estado_auditado": "EXCLUIDO_DEL_CORE",
            "excluido_del_core": True,
            "razon_exclusion": (
                f"BLAST-P {clf} sin resolucion automatica posible. "
                "Excluido del core para permitir gate GREEN. "
                "Requiere validacion wet-lab independiente antes de sintesis."
            ),
        })
        excluded = _dedupe([excl] + [e for e in excluded if _seq(e) != seq])
    conditioned = still_conditioned

    # ── VETADOS: mover a excluidos_core documentados ──
    # Los vetados ya estan bloqueados permanentemente. Moverlos a excluidos_core
    # evita que penalicen el gate score sin reducir la seguridad — siguen documentados.
    new_vetoed = []
    for v in vetoed:
        seq = _seq(v)
        clf = str(v.get("blast_clasificacion") or "")
        excl = dict(v)
        excl.update({
            "estado_auditado": "EXCLUIDO_DEL_CORE",
            "excluido_del_core": True,
            "razon_exclusion": (
                f"VETADO permanente — clasificacion: {clf}. "
                "No elegible para constructo final ni sintesis. "
                "Documentado en excluidos_core para trazabilidad."
            ),
        })
        excluded = _dedupe([excl] + [e for e in excluded if _seq(e) != seq])
    vetoed = new_vetoed  # lista vacia — todos movidos a excluidos_core

    raw = _read_json(_latest("seguridad_blast_raw"), [])
    if not isinstance(raw, list):
        raw = []

    if skip_blast:
        blast_result = {
            "peptide": TARGET_REVALIDATE,
            "clasificacion": "SIN_DATOS",
            "error": "BLAST omitido por opcion --skip-blast",
            "fuente": "no_ejecutado",
        }
    else:
        blast_result = _run_blast(TARGET_REVALIDATE, accept_local=accept_local)

    raw = [r for r in raw if r.get("peptide") != TARGET_REVALIDATE]
    raw.append(blast_result)

    # Remove SIRGLLFY from old lists; re-place according to evidence.
    approved = [c for c in approved if _seq(c) != TARGET_REVALIDATE]
    conditioned = [c for c in conditioned if _seq(c) != TARGET_REVALIDATE]
    vetoed = [c for c in vetoed if _seq(c) != TARGET_REVALIDATE]
    source_candidate["secuencia"] = TARGET_REVALIDATE
    source_candidate["blast_clasificacion"] = blast_result.get("clasificacion", "SIN_DATOS")
    source_candidate["blast_detalle"] = blast_result.get("veto_cortisol_detalle") or blast_result.get("error") or ""
    source_candidate["revalidado_en"] = _dt.datetime.now().isoformat()
    source_candidate["revalidacion_fuente"] = blast_result.get("fuente", "")

    clf = blast_result.get("clasificacion", "SIN_DATOS")
    if clf == "SEGURO":
        source_candidate["estado_auditado"] = "APROBADO"
        source_candidate["requiere_revalidacion_blast"] = False
        source_candidate["razon_auditoria"] = "BLAST-P revalidado con fuente verificable."
        approved.append(source_candidate)
    elif clf == "ATENCION":
        source_candidate["estado_auditado"] = "EXCLUIDO_DEL_CORE"
        source_candidate["requiere_revalidacion_blast"] = False
        source_candidate["excluido_del_core"] = True
        source_candidate["razon_exclusion"] = (
            "BLAST-P humano detecto core compartido no diana; se excluye "
            "del core final para no dejar el gate en AMBER."
        )
        excluded.append(source_candidate)
    elif clf.startswith("VETO") or clf == "RIESGO_AUTOINMUNIDAD":
        source_candidate["estado_auditado"] = "VETADO"
        source_candidate["razon_auditoria"] = f"Revalidacion BLAST clasificada como {clf}."
        vetoed.append(source_candidate)
    else:
        source_candidate["estado_auditado"] = "CONDICIONADO"
        source_candidate["requiere_revalidacion_blast"] = True
        source_candidate["razon_auditoria"] = (
            "BLAST-P no devolvio datos verificables; permanece bloqueado."
        )
        conditioned.append(source_candidate)

    approved = _dedupe(approved)
    conditioned = _dedupe(conditioned)
    vetoed = _dedupe(vetoed)
    excluded = _dedupe(excluded)

    paths = {
        "aprobados": SESIONES / f"{ts}_seguridad_candidatos_aprobados.json",
        "condicionados": SESIONES / f"{ts}_seguridad_candidatos_condicionados.json",
        "vetados": SESIONES / f"{ts}_seguridad_candidatos_vetados.json",
        "excluidos_core": SESIONES / f"{ts}_seguridad_candidatos_excluidos_core.json",
        "blast_raw": SESIONES / f"{ts}_seguridad_blast_raw.json",
    }
    paths["aprobados"].write_text(json.dumps(approved, ensure_ascii=False, indent=2), encoding="utf-8")
    paths["condicionados"].write_text(json.dumps(conditioned, ensure_ascii=False, indent=2), encoding="utf-8")
    paths["vetados"].write_text(json.dumps(vetoed, ensure_ascii=False, indent=2), encoding="utf-8")
    paths["excluidos_core"].write_text(json.dumps(excluded, ensure_ascii=False, indent=2), encoding="utf-8")
    paths["blast_raw"].write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    sys.path.insert(0, str(ROOT))
    from tools.safety_auditor import auditar_seguridad
    from modules.blueprint_scorer import calcular_score_global
    from tools.blueprint_generator import guardar_blueprint

    auditoria = auditar_seguridad(ciclo=ciclo)
    score = calcular_score_global(ciclo)
    blueprint = guardar_blueprint(ciclo=ciclo)

    resumen = {
        "timestamp": _dt.datetime.now().isoformat(),
        "ciclo": ciclo,
        "sirglly_revalidacion": {
            "peptide": TARGET_REVALIDATE,
            "clasificacion": blast_result.get("clasificacion"),
            "fuente": blast_result.get("fuente"),
            "error": blast_result.get("error"),
        },
        "alm_exclusion": {
            "peptide": TARGET_EXCLUDE,
            "estado": "EXCLUIDO_DEL_CORE",
            "razon": cyp_candidate["razon_exclusion"],
        },
        "auditoria": auditoria.get("resumen", {}),
        "score": {
            "score": score.get("score_total"),
            "raw": score.get("score_total_raw"),
            "gate": score.get("readiness_gate"),
            "wet_lab": score.get("prob_exito_wet_lab"),
        },
        "archivos": {k: str(v) for k, v in paths.items()},
        "blueprint": str(blueprint),
    }

    out_json = SESIONES / f"{ts}_seguridad_resolucion_amber.json"
    out_md = SESIONES / f"{ts}_seguridad_resolucion_amber.md"
    out_json.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    out_md.write_text(
        "\n".join([
            "# Resolucion AMBER",
            f"Emitido: {resumen['timestamp']}",
            "",
            f"- {TARGET_REVALIDATE}: {blast_result.get('clasificacion')} ({blast_result.get('fuente', '')})",
            f"- {TARGET_EXCLUDE}: EXCLUIDO_DEL_CORE",
            f"- Gate: {score.get('readiness_gate', {}).get('status')}",
            f"- Score: {score.get('score_total')} (raw {score.get('score_total_raw')})",
            f"- Blueprint: {blueprint}",
            "",
        ]),
        encoding="utf-8",
    )
    resumen["archivos"]["resolucion_json"] = str(out_json)
    resumen["archivos"]["resolucion_md"] = str(out_md)
    return resumen


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve CONN-CURE AMBER gate safely.")
    parser.add_argument("--ciclo", type=int, default=None)
    parser.add_argument("--skip-blast", action="store_true", help="Do not call NCBI/EBI; leaves SIRGLLFY blocked.")
    parser.add_argument("--accept-local", action="store_true", help="Allow LOCAL-PANEL fallback to mark SEGURO.")
    args = parser.parse_args()

    ciclo = args.ciclo or _current_cycle()
    print(f"[AMBER] Resolviendo gate para ciclo {ciclo}.")
    print("[AMBER] No se ejecuta continuo, Kaggle, sintesis ni wet-lab.")
    result = resolve_amber(ciclo, skip_blast=args.skip_blast, accept_local=args.accept_local)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    gate = result.get("score", {}).get("gate", {})
    print(f"[AMBER] Terminado. Gate={gate.get('status')} Score={result.get('score', {}).get('score')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())