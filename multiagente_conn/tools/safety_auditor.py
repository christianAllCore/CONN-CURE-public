"""
safety_auditor.py - Auditoria local de los artefactos del Agente 11.

No ejecuta BLAST ni toca red. Lee los JSON/MD persistidos y detecta
inconsistencias como candidatos en "aprobados" con clasificacion SIN_DATOS.
"""
import datetime
import json
from pathlib import Path
from typing import Any
import argparse

ROOT = Path(__file__).parent.parent
RESULTS_DIR = ROOT / "results"
SESIONES = RESULTS_DIR / "sesiones"


def _latest(suffix: str, ext: str = ".json") -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(
        SESIONES.glob(f"*_{suffix}{ext}"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def _read_json(path: Path | None, default: Any):
    if not path or not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _dedupe(candidatos: list[dict]) -> list[dict]:
    vistos = set()
    out = []
    for c in candidatos:
        pep = c.get("secuencia") or c.get("peptide") or c.get("epitopo")
        if not pep or pep in vistos:
            continue
        vistos.add(pep)
        out.append(c)
    return out


def _ultimo_ciclo_completado() -> int:
    ciclos = []
    if SESIONES.exists():
        for p in SESIONES.glob("estado_ciclo_*.json"):
            try:
                ciclos.append(int(p.stem.rsplit("_", 1)[1]))
            except Exception:
                pass
    if ciclos:
        return max(ciclos)
    estado_global = _read_json(RESULTS_DIR / "estado_global.json", {})
    return int(estado_global.get("ciclo_actual", 0) or 0)


def _clasificar(c: dict) -> tuple[str, str]:
    clf = str(c.get("blast_clasificacion") or c.get("clasificacion") or "SIN_DATOS")
    if clf == "SEGURO":
        return "APROBADO", "BLAST-P verificable sin veto registrado."
    if clf == "SIN_DATOS":
        return "CONDICIONADO", (
            "BLAST-P no devolvio datos verificables; no debe contarse como seguro "
            "hasta repetir NCBI/EBI o validacion local suficiente."
        )
    if clf in {"ATENCION", "ATENCION_CYP11B"}:
        return "CONDICIONADO", "Requiere condicion explicita antes de sintesis o blueprint final."
    if clf.startswith("VETO") or clf == "RIESGO_AUTOINMUNIDAD":
        return "VETADO", f"Clasificacion de riesgo: {clf}."
    return "CONDICIONADO", f"Clasificacion no reconocida: {clf}."


def auditar_seguridad(ciclo: int | None = None) -> dict:
    aprobados_path = _latest("seguridad_candidatos_aprobados")
    condicionados_path = _latest("seguridad_candidatos_condicionados")
    vetados_path = _latest("seguridad_candidatos_vetados")
    excluidos_path = _latest("seguridad_candidatos_excluidos_core")
    raw_path = _latest("seguridad_blast_raw")

    aprobados_in = _read_json(aprobados_path, [])
    condicionados_in = _read_json(condicionados_path, [])
    vetados_in = _read_json(vetados_path, [])
    excluidos_in = _read_json(excluidos_path, [])
    raw = _read_json(raw_path, [])
    if not isinstance(excluidos_in, list):
        excluidos_in = []

    auditados = []
    inconsistencias = []
    for origen, lista in (
        ("aprobados_original", aprobados_in if isinstance(aprobados_in, list) else []),
        ("condicionados_original", condicionados_in if isinstance(condicionados_in, list) else []),
        ("vetados_original", vetados_in if isinstance(vetados_in, list) else []),
    ):
        for item in lista:
            c = dict(item)
            c["origen_auditoria"] = origen
            estado, razon = _clasificar(c)
            c["estado_auditado"] = estado
            c["razon_auditoria"] = razon
            auditados.append(c)
            if origen == "aprobados_original" and estado != "APROBADO":
                inconsistencias.append({
                    "secuencia": c.get("secuencia", ""),
                    "blast_clasificacion": c.get("blast_clasificacion", "SIN_DATOS"),
                    "problema": "Estaba en aprobados, pero la auditoria no lo considera APROBADO.",
                    "accion": razon,
                })

    auditados = _dedupe(auditados)
    aprobados = [c for c in auditados if c["estado_auditado"] == "APROBADO"]
    condicionados = [c for c in auditados if c["estado_auditado"] == "CONDICIONADO"]
    vetados = [c for c in auditados if c["estado_auditado"] == "VETADO"]

    if ciclo is None:
        ciclo = _ultimo_ciclo_completado()

    resultado = {
        "timestamp": datetime.datetime.now().isoformat(),
        "ciclo": ciclo,
        "fuentes": {
            "aprobados": str(aprobados_path) if aprobados_path else None,
            "condicionados": str(condicionados_path) if condicionados_path else None,
            "vetados": str(vetados_path) if vetados_path else None,
            "excluidos_core": str(excluidos_path) if excluidos_path else None,
            "blast_raw": str(raw_path) if raw_path else None,
        },
        "resumen": {
            "evaluados": len(auditados),
            "aprobados": len(aprobados),
            "condicionados": len(condicionados),
            "vetados": len(vetados),
            "excluidos_core": len(excluidos_in),
            "blast_raw_items": len(raw) if isinstance(raw, list) else 0,
            "inconsistencias": len(inconsistencias),
        },
        "inconsistencias": inconsistencias,
        "aprobados": aprobados,
        "condicionados": condicionados,
        "vetados": vetados,
        "excluidos_core": excluidos_in,
    }

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_seguridad_auditoria.json"
    md_path = SESIONES / f"{ts}_seguridad_auditoria.md"
    aprobados_path = SESIONES / f"{ts}_seguridad_candidatos_aprobados_auditados.json"
    condicionados_path = SESIONES / f"{ts}_seguridad_candidatos_condicionados_auditados.json"
    excluidos_auditados_path = SESIONES / f"{ts}_seguridad_candidatos_excluidos_core_auditados.json"
    resultado["archivos_generados"] = {
        "json": str(json_path),
        "md": str(md_path),
        "aprobados_auditados": str(aprobados_path),
        "condicionados_auditados": str(condicionados_path),
        "excluidos_core_auditados": str(excluidos_auditados_path),
    }
    json_path.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    aprobados_path.write_text(json.dumps(aprobados, ensure_ascii=False, indent=2), encoding="utf-8")
    condicionados_path.write_text(json.dumps(condicionados, ensure_ascii=False, indent=2), encoding="utf-8")
    excluidos_auditados_path.write_text(json.dumps(excluidos_in, ensure_ascii=False, indent=2), encoding="utf-8")

    lineas = [
        "# Auditoria de seguridad - Agente 11",
        f"Emitido: {resultado['timestamp']}",
        "",
        "## Resumen",
        f"- Evaluados: {len(auditados)}",
        f"- Aprobados estrictos: {len(aprobados)}",
        f"- Condicionados: {len(condicionados)}",
        f"- Vetados: {len(vetados)}",
        f"- Excluidos del core: {len(excluidos_in)}",
        f"- Inconsistencias: {len(inconsistencias)}",
        "",
        "## Inconsistencias",
    ]
    if inconsistencias:
        for inc in inconsistencias:
            lineas.append(
                f"- {inc['secuencia']}: {inc['blast_clasificacion']} - {inc['accion']}"
            )
    else:
        lineas.append("- Ninguna.")
    md_path.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return resultado


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audita artefactos de seguridad del Agente 11.")
    parser.add_argument("--ciclo", type=int, default=None, help="Ciclo a registrar en la auditoria.")
    args = parser.parse_args()
    print(json.dumps(auditar_seguridad(ciclo=args.ciclo), ensure_ascii=False, indent=2))
