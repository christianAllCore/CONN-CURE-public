"""
recalcular_veredictos.py — Aplica los criterios actualizados de estabilidad
                           a JSON existentes de Kaggle MD, SIN re-correr GPU.

CONTEXTO:
  Los kernels de Kaggle se ejecutan con la versión del threshold que tenía
  el código al momento de subir. Si después corregís el threshold (ej: 0.45 → 0.80),
  los JSON viejos siguen con el veredicto del threshold antiguo aunque las MÉTRICAS
  físicas (RMSD, fluctuación, energía) son correctas.

  Este script recalcula los flags `estable` y `apto_vacuna` localmente sobre las
  métricas ya guardadas, usando el threshold ACTUAL del kaggle_gpu_runner.

  No re-corre física. Solo aplica matemáticas a datos ya capturados.

USO:
    python tools/recalcular_veredictos.py
    python tools/recalcular_veredictos.py --archivo results/md_real/md_kaggle_X.json
"""
import argparse
import json
import sys
import time
from pathlib import Path

PROJ_ROOT = Path(__file__).parent.parent

# Threshold actualizado (Knapp 2011 — peptidos libres en TIP3P)
RMSD_THRESHOLD       = 0.80   # nm
FLUCT_THRESHOLD      = 0.12   # nm
ENERGIA_THRESHOLD    = -1500  # kcal/mol


def aplicar_criterios(peptido_data: dict) -> dict:
    """
    Toma un dict de resultado de péptido (con rmsd_final_nm, fluctuacion_rmsd_nm,
    energia_total_kcal) y retorna copia con flags `estable` y `apto_vacuna`
    recalculados según el threshold actual.
    """
    out = dict(peptido_data)
    rmsd  = out.get("rmsd_final_nm")
    fluct = out.get("fluctuacion_rmsd_nm")
    eng   = out.get("energia_total_kcal")

    if rmsd is None or fluct is None or eng is None:
        out["estable"] = False
        out["apto_vacuna"] = False
        out["veredicto_recalculado"] = "DATOS_INCOMPLETOS"
        return out

    is_stable = (rmsd < RMSD_THRESHOLD) and (fluct < FLUCT_THRESHOLD)
    is_apto   = bool(is_stable and eng < ENERGIA_THRESHOLD)
    veredicto = "APTO" if is_apto else ("ESTABLE_NO_APTO" if is_stable else "NO_ESTABLE")

    out["estable"]                = bool(is_stable)
    out["apto_vacuna"]            = is_apto
    out["veredicto_recalculado"]  = veredicto
    out["criterios_aplicados"]    = {
        "rmsd_threshold_nm":   RMSD_THRESHOLD,
        "fluct_threshold_nm":  FLUCT_THRESHOLD,
        "energia_threshold":   ENERGIA_THRESHOLD,
        "fuente":              "Knapp 2011 + Ruppert 2010 — peptidos libres TIP3P",
    }
    return out


def recalcular_archivo(path: Path) -> dict:
    """Lee un JSON, recalcula veredictos, guarda al lado con sufijo _recalc."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if "resultados" not in data:
        return {"ok": False, "razon": "JSON sin 'resultados'"}

    cambios = []
    for r in data["resultados"]:
        if "rmsd_final_nm" not in r:
            continue
        veredicto_viejo = r.get("apto_vacuna", False)
        r_nuevo = aplicar_criterios(r)
        veredicto_nuevo = r_nuevo["apto_vacuna"]
        if veredicto_viejo != veredicto_nuevo:
            cambios.append({
                "peptido":      r.get("secuencia", r.get("nombre", "?")),
                "rmsd":         r.get("rmsd_final_nm"),
                "fluct":        r.get("fluctuacion_rmsd_nm"),
                "veredicto_viejo": veredicto_viejo,
                "veredicto_nuevo": veredicto_nuevo,
            })
        r.update(r_nuevo)

    # Recalcular agregado
    data["aptos_vacuna"]           = sum(1 for r in data["resultados"]
                                          if r.get("apto_vacuna"))
    data["veredictos_recalculados"] = True
    data["recalculado_en"]          = time.strftime("%Y-%m-%d %H:%M:%S")
    data["criterios_recalculo"]     = {
        "rmsd_threshold_nm":   RMSD_THRESHOLD,
        "fluct_threshold_nm":  FLUCT_THRESHOLD,
        "energia_threshold":   ENERGIA_THRESHOLD,
    }

    # Guardar copia
    out_path = path.with_name(path.stem + "_recalc" + path.suffix)
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                         encoding="utf-8")
    return {
        "ok":           True,
        "origen":       path.name,
        "destino":      out_path.name,
        "cambios":      cambios,
        "aptos_nuevos": data["aptos_vacuna"],
        "total":        len(data["resultados"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archivo", help="Path a JSON específico. Vacío = todos.")
    args = parser.parse_args()

    md_dir = PROJ_ROOT / "results" / "md_real"
    if args.archivo:
        archivos = [Path(args.archivo)]
    else:
        archivos = sorted(md_dir.glob("md_*.json"))
        # Excluir los ya recalculados para no recursar
        archivos = [a for a in archivos if "_recalc" not in a.stem
                                          and "_kaggle_job_state" not in a.stem]

    if not archivos:
        print("ERROR: no se encontraron archivos para recalcular en", md_dir)
        sys.exit(1)

    print(f"Recalculando {len(archivos)} archivos con threshold actual:")
    print(f"  RMSD < {RMSD_THRESHOLD} nm  AND  Fluct < {FLUCT_THRESHOLD} nm")
    print(f"  AND  E_pot < {ENERGIA_THRESHOLD} kcal/mol")
    print()

    total_cambios = 0
    for p in archivos:
        r = recalcular_archivo(p)
        if not r.get("ok"):
            print(f"  [SKIP] {p.name}: {r.get('razon')}")
            continue
        n_cambios = len(r["cambios"])
        total_cambios += n_cambios
        print(f"  [OK] {p.name} -> {r['destino']}")
        print(f"        Aptos: {r['aptos_nuevos']}/{r['total']}  | Cambios: {n_cambios}")
        for c in r["cambios"]:
            arrow = "PASA" if c["veredicto_nuevo"] else "FALLA"
            print(f"          {c['peptido']:12s}  RMSD={c['rmsd']:.4f}  "
                  f"Fluct={c['fluct']:.4f}  ahora {arrow}")
        print()

    print(f"Total de cambios en veredicto: {total_cambios}")
    print(f"Archivos _recalc.json guardados en {md_dir}")


if __name__ == "__main__":
    main()
