"""
run_expanded_expansion.py - Wrapper que ejecuta epitope_expander con
mutaciones cargadas desde inputs_expanded/driver_mutations_expanded_v1.json

NO modifica epitope_expander.py original. Solo PATCHEA la lista en memoria
antes de ejecutar main().

Salida: nuevo JSON timestamped en results/sesiones/ (no sobreescribe nada).

Ejecutable:
    python -m tools.run_expanded_expansion
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT_JSON = ROOT / "inputs_expanded" / "driver_mutations_expanded_v1.json"

# Que mutaciones procesar (status que SI procesamos)
STATUS_OK = {
    "baseline_existing",     # las 6 originales (re-procesar es OK)
    "expansion_new",         # las 11 nuevas en genes existentes
    "expansion_new_gene",    # las 5 de genes nuevos (ATP2B3, CTNNB1)
}
# Excluimos por defecto: unverified, DELETION (requieren revision manual)


def cargar_mutaciones_filtradas() -> list[tuple]:
    """Lee JSON expandido y retorna lista de tuplas compatibles con
    el formato de epitope_expander.DRIVER_MUTATIONS:
        (gen, uniprot, posicion, wt, mut)
    """
    if not INPUT_JSON.exists():
        print(f"[ERROR] No existe: {INPUT_JSON}")
        sys.exit(1)

    data = json.loads(INPUT_JSON.read_text(encoding="utf-8"))
    muts = data.get("driver_mutations", [])

    tuplas = []
    skipped = []
    for m in muts:
        if m["status"] not in STATUS_OK:
            skipped.append((m["gen"], m["mutation"], m["status"]))
            continue
        # Tupla en el formato esperado por epitope_expander
        tuplas.append((
            m["gen"],
            m["uniprot"],
            int(m["position"]),
            m["wt"],
            m["mut"],
        ))

    print(f"[WRAPPER] Mutaciones cargadas del JSON: {len(muts)}")
    print(f"[WRAPPER] Mutaciones a procesar: {len(tuplas)}")
    if skipped:
        print(f"[WRAPPER] Mutaciones excluidas ({len(skipped)}):")
        for g, mut, st in skipped:
            print(f"           - {g}/{mut} ({st})")
    return tuplas


def main():
    print("=" * 64)
    print("CONN-CURE - Epitope Expander con set EXPANDIDO de mutaciones")
    print("=" * 64)
    print(f"[WRAPPER] Input: {INPUT_JSON.relative_to(ROOT)}")
    print()

    mutaciones = cargar_mutaciones_filtradas()
    if not mutaciones:
        print("[ERROR] Lista vacia despues de filtrar. Abortando.")
        sys.exit(1)

    # Patchear DRIVER_MUTATIONS antes de invocar main() del expander.
    # IMPORTANTE: solo en memoria de este proceso. NO modifica el archivo.
    print()
    print("[WRAPPER] Sobrescribiendo DRIVER_MUTATIONS en memoria del expander...")
    print("          (el archivo tools/epitope_expander.py NO se modifica)")
    print()

    from tools import epitope_expander
    epitope_expander.DRIVER_MUTATIONS = mutaciones

    # Distribucion por gen para el log
    from collections import Counter
    distrib = Counter(g for g, *_ in mutaciones)
    print(f"[WRAPPER] Distribucion final por gen:")
    for g, n in sorted(distrib.items()):
        print(f"           {g}: {n} mutaciones")
    print()

    # Llamar main() del expander con la lista patcheada
    print("[WRAPPER] Lanzando epitope_expander.main()...")
    print("-" * 64)
    epitope_expander.main()
    print("-" * 64)
    print()
    print("[WRAPPER] Expansion completada.")
    print()
    print("Siguientes pasos sugeridos (NO automaticos):")
    print("  1. Revisar el nuevo JSON en results/sesiones/")
    print("  2. Ejecutar Asistente Maestro (NetMHCpan + BLAST + ...) sobre")
    print("     el nuevo set de candidatos")
    print("  3. Refrescar el Atlas Molecular en la GUI para ver los")
    print("     nuevos subtipos cubiertos (ATP2B3, CTNNB1)")


if __name__ == "__main__":
    main()
