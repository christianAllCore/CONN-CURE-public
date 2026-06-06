"""
run_mut_vs_wt_kaggle.py — Lanza Kaggle MD comparando neoantígenos MUTANTES vs
                          sus equivalentes WILD-TYPE.

USO:
    python tools/run_mut_vs_wt_kaggle.py [--mutaciones KCNJ5_G151R,CACNA1D_S410L]
                                          [--ns 25] [--dry-run]

POR QUÉ ES IMPORTANTE:
  Para que un neoantígeno sea un buen blanco vacunal, su comportamiento físico
  (estabilidad, conformación) DEBE diferir del WT. Si MUT y WT se comportan
  idénticos en MD, el sistema inmune probablemente no los distingue → no es
  buen neoantígeno. Es el CONTROL CIENTÍFICO que faltaba.

QUÉ HACE:
  Para cada mutación seleccionada (default: las 4 de MUTACIONES_APA),
  envía 2 péptidos a Kaggle:
    - El 9-mer mutante central (mutación en posición 5)
    - El 9-mer WT correspondiente (mismo offset, sin la mutación)

  Compara métricas físicas: RMSD, energía, fluctuación.
  Métrica final: |ΔRMSD| y |ΔE_pot| entre MUT y WT.

  Si |ΔRMSD| > 0.1 nm → comportamiento divergente → buen candidato a neoantígeno.
  Si |ΔRMSD| < 0.05 nm → MUT se comporta como WT → mal neoantígeno.

INTEGRACIÓN:
  - Usa el mismo pipeline kaggle_gpu_runner que el resto del proyecto
  - Genera output JSON estructurado con la comparación
  - Validador automático de péptidos reales antes de gastar GPU
"""
import argparse
import sys
from pathlib import Path

PROJ_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJ_ROOT))

from modules.bioinformatics_tools import (
    MUTACIONES_APA, extraer_9mers_neoantigen,
)


def generar_pares_mut_vs_wt(mutaciones_filtro: list = None) -> list[dict]:
    """
    Para cada mutación, genera el par (peptido_mut, peptido_wt) con el 9-mer
    central (mutación en posición 5).

    Retorna lista de dicts listos para enviar a Kaggle.
    """
    pares = []
    mutaciones_a_procesar = MUTACIONES_APA.items()
    if mutaciones_filtro:
        mutaciones_a_procesar = [(k, v) for k, v in MUTACIONES_APA.items()
                                  if k in mutaciones_filtro]

    for mut_id, info in mutaciones_a_procesar:
        data = extraer_9mers_neoantigen(
            info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
        )
        if not data.get("verificado"):
            print(f"  [{mut_id}] SALTADO — no verificado: {data.get('error','?')}")
            continue

        # 9-mer central (mutación en posición 5 del péptido)
        mut_central = next((p for p in data["mut"] if p["pos_mut_in_pep"] == 5), None)
        wt_central  = next((p for p in data["wt"]  if p["pos_mut_in_pep"] == 5), None)
        if not (mut_central and wt_central):
            print(f"  [{mut_id}] SALTADO — no se encontró 9-mer central")
            continue

        pares.append({
            "nombre":   f"{mut_id}_MUT_{mut_central['peptido']}",
            "secuencia": mut_central["peptido"],
            "meta": {
                "comparacion": mut_id,
                "tipo":        "mutante",
                "gen":         info["gen"],
                "uniprot":     info["uniprot"],
                "mutacion":    f"{info['aa_wt']}{info['pos']}{info['aa_mut']}",
                "wt_equiv":    wt_central["peptido"],
                "pos_inicio":  mut_central["pos_start"],
            },
        })
        pares.append({
            "nombre":   f"{mut_id}_WT_{wt_central['peptido']}",
            "secuencia": wt_central["peptido"],
            "meta": {
                "comparacion": mut_id,
                "tipo":        "wildtype",
                "gen":         info["gen"],
                "uniprot":     info["uniprot"],
                "mutacion":    "ninguna",
                "mut_equiv":   mut_central["peptido"],
                "pos_inicio":  wt_central["pos_start"],
            },
        })
    return pares


def imprimir_resumen_pares(pares: list[dict]) -> None:
    print()
    print("=" * 70)
    print(f"COMPARACION MUT vs WT — {len(pares)} peptidos a simular en Kaggle")
    print("=" * 70)
    actual_comp = None
    for p in pares:
        comp = p["meta"]["comparacion"]
        if comp != actual_comp:
            print(f"\n{comp}:")
            actual_comp = comp
        tipo = p["meta"]["tipo"].upper()
        print(f"  [{tipo:8s}] {p['secuencia']}  ({p['nombre']})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mutaciones", default="",
                        help="Coma-separadas (ej: KCNJ5_G151R,CACNA1D_S410L). Vacío = todas.")
    parser.add_argument("--ns", type=int, default=25,
                        help="ns por péptido (default 25).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Solo mostrar qué se enviaría, sin lanzar Kaggle.")
    args = parser.parse_args()

    filtro = [m.strip() for m in args.mutaciones.split(",") if m.strip()]
    pares  = generar_pares_mut_vs_wt(filtro or None)

    if not pares:
        print("ERROR: no se generaron pares MUT vs WT. Verificá MUTACIONES_APA.")
        sys.exit(1)

    imprimir_resumen_pares(pares)

    if args.dry_run:
        print("\n(--dry-run) — no se lanza Kaggle. Quitá la opción para subir el kernel.")
        return

    # Tiempo estimado
    n = len(pares)
    minutos = (args.ns / 25) * 70 * n   # ~70 min por péptido a 25ns en OpenCL
    horas   = minutos / 60
    print(f"\nTiempo estimado en Kaggle: ~{horas:.1f}h ({n} péptidos x {args.ns}ns)")
    print(f"Costo: $0 (GPU gratis 30h/semana en Kaggle)")
    print()
    resp = input("¿Continuar y lanzar a Kaggle? [y/N]: ").strip().lower()
    if resp != "y":
        print("Cancelado.")
        return

    # Lanzar
    from tools.kaggle_gpu_runner import ejecutar_md_en_kaggle
    resultado = ejecutar_md_en_kaggle(pares, esperar=False, ns_override=args.ns)
    print()
    print("=" * 70)
    if resultado and resultado.get("estado") == "enviado":
        print(f"[OK] Kernel enviado: {resultado.get('url','?')}")
        print(f"     Esperá ~{horas:.1f}h y usá 'Recuperar último' en la GUI.")
    else:
        print(f"[ERROR] No se pudo enviar: {resultado}")


if __name__ == "__main__":
    main()
