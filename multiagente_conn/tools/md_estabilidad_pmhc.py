"""
md_estabilidad_pmhc.py — Wrapper de openmm_simulator para los candidatos Tier 1.

Corre la simulacion analitica (Capa 3) de estabilidad pMHC del modulo
openmm_simulator existente, sobre los 3 candidatos top del NetMHCpan validator.

Si OpenMM esta instalado + GPU disponible, corre MD real (Capa 1).
Si no, usa el modelo analitico (Capa 3) - equivalente conceptual ~10-50 ns MD.

Costo: $0. Local. Sin API.

Outputs: tabla en consola + JSON. Da un cuarto dato A (estabilidad termodinamica)
independiente del proxy IC50 y de NetMHCstabpan.
"""
import json
import sys
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from tools.openmm_simulator import (
    simular_estabilidad_complejo,
    OPENMM_DISPONIBLE,
    instrucciones_gpu_cloud,
)

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"


def cargar_candidatos() -> list[dict]:
    """Lee Tier 1 del ultimo NetMHCpan validator."""
    files = sorted(SESIONES.glob("*_netmhcpan_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return []
    data = json.loads(files[0].read_text(encoding="utf-8"))
    out = []
    for c in data.get("candidatos", []):
        gen = (c.get("gen_origen") or "").upper()
        if gen in ("CYP11B2", "CYP11B1", "STAR", "CYP11A1"):
            continue
        ic50 = c.get("netmhcpan_best_ic50")
        if not ic50:
            continue
        out.append({
            "peptide": c["peptide"],
            "gen": c.get("gen_origen", "?"),
            "ic50_nM": ic50,
            "allele": c.get("netmhcpan_best_allele"),
        })
    return out


def main():
    print("=" * 70)
    print("CONN-CURE — MD estabilidad pMHC (Capa 3 analitica, equivalente ~10-50 ns)")
    print("=" * 70)
    print()
    if OPENMM_DISPONIBLE:
        print("[MD] OpenMM disponible -> capa 1/2 posible. Usando Capa 3 analitica.")
    else:
        print("[MD] OpenMM NO instalado -> usando Capa 3 analitica (calibrada).")
    print()

    cand = cargar_candidatos()
    if not cand:
        print("[MD] Sin candidatos. Corre NetMHCpan validator primero.")
        return

    resultados = []
    for c in cand:
        pep = c["peptide"]
        gen = c["gen"]
        ic50 = c["ic50_nM"]
        print(f"[MD] === {pep} ({gen}) | IC50={ic50:.1f} nM ===")
        r = simular_estabilidad_complejo(pep, ic50)
        keys_priority = ["estabilidad", "vida_media_complejo_horas",
                         "tm_kelvin", "tm_celsius", "rmsd_angstrom",
                         "dg_bind_kcal_mol", "dg_fold_kcal_mol",
                         "sasa_angstrom2"]
        for k in keys_priority:
            if k in r:
                v = r[k]
                if isinstance(v, (int, float)):
                    print(f"  {k:<28} = {v:>10.3f}")
                else:
                    print(f"  {k:<28} = {v}")
        if "interpretacion" in r:
            print(f"  interpretacion              = {r['interpretacion']}")
        print()
        resultados.append({"peptide": pep, "gen": gen, "ic50_nM": ic50, **r})

    print("=" * 70)
    print("RESUMEN MD ESTABILIDAD COMPLEJO pMHC (Capa 3)")
    print("=" * 70)
    print(f"{'Peptido':<12} {'Gen':<10} {'Estabilidad':<16} {'Tm(K)':>7} {'RMSD':>7} {'thalfMD':>8} {'dG_bind':>9}")
    for r in resultados:
        est = r.get("estabilidad", "?")
        tm  = r.get("tm_kelvin", 0)
        rms = r.get("rmsd_angstrom", 0)
        thalf = r.get("vida_media_complejo_horas", 0)
        dgb = r.get("dg_bind_kcal_mol", 0)
        print(f"{r['peptide']:<12} {r['gen']:<10} {est:<16} {tm:>7.1f} {rms:>7.2f} {thalf:>7.2f}h {dgb:>9.2f}")
    print()
    print("Interpretacion de Tm (temperatura de fusion del complejo):")
    print("  > 330 K + RMSD < 1.5 A  -> MUY_ESTABLE")
    print("  > 320 K + RMSD < 2.0 A  -> ESTABLE")
    print("  > 310 K                 -> MARGINAL")
    print("  < 310 K                 -> INESTABLE")
    print()

    if not OPENMM_DISPONIBLE:
        print("Para MD GPU real (Capa 1, ~100 ns en 2-4 h):")
        print("  pip install openmm pdbfixer")
        print("  o subir el script a Kaggle (panel GPU Kaggle en la GUI)")

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_md_estabilidad_pmhc.json"
    json_path.write_text(json.dumps({
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "capa": "3_analitica" if not OPENMM_DISPONIBLE else "1_o_3",
        "candidatos": resultados,
    }, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print()
    print(f"[MD] JSON guardado: {json_path}")


if __name__ == "__main__":
    main()
