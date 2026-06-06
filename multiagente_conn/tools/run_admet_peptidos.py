"""
run_admet_peptidos.py — Ejecuta análisis ADMET sobre los péptidos REALES
                       generados dinámicamente desde UniProt.

USO:
    python tools/run_admet_peptidos.py

Convierte cada péptido (9-mer) a SMILES via RDKit, calcula propiedades ADMET,
y guarda los resultados en results/admet/admet_peptidos_TIMESTAMP.json.

INTEGRADO CON:
  - modules.bioinformatics_tools (genera péptidos reales desde UniProt)
  - tools.admet_calculator (calcula ADMET desde SMILES)

Para que esto suba la dimensión Farmacología del dashboard:
  - Salida en JSON formato esperado por blueprint_scorer
  - Métricas: Lipinski, BBB, hERG risk, druglikeness QED
"""
import sys
import json
import time
from pathlib import Path

PROJ_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJ_ROOT))

from modules.bioinformatics_tools import (
    MUTACIONES_APA, extraer_9mers_neoantigen, extraer_kmers_proteoma,
)
from tools.admet_calculator import calcular_admet


def peptido_a_smiles(peptido: str) -> str:
    """Convierte secuencia de aminoácidos a SMILES via RDKit."""
    from rdkit import Chem
    mol = Chem.MolFromSequence(peptido)
    if mol is None:
        raise ValueError(f"No se pudo convertir '{peptido}' a estructura molecular")
    return Chem.MolToSmiles(mol)


def evaluar_peptido_admet(peptido: str, nombre: str, contexto: dict = None) -> dict:
    """
    Genera SMILES desde péptido, corre ADMET completo, devuelve resultado enriquecido.
    """
    contexto = contexto or {}
    try:
        smiles = peptido_a_smiles(peptido)
    except Exception as e:
        return {
            "nombre":   nombre,
            "peptido":  peptido,
            "error":    f"conversión a SMILES falló: {e}",
            "valido":   False,
        }

    admet = calcular_admet(smiles, nombre=nombre)
    admet["peptido"]  = peptido
    admet["contexto"] = contexto
    return admet


def generar_lista_peptidos_reales() -> list[dict]:
    """
    Genera la lista completa de péptidos REALES a evaluar:
      - 9-mer central de cada neoantígeno (mutación en posición 5)
      - Top 5 péptidos CYP11B2 TAA con anclajes HLA-A*02:01
    """
    peptidos = []

    # Neoantígenos centrales
    for mut_id, info in MUTACIONES_APA.items():
        data = extraer_9mers_neoantigen(
            info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
        )
        if not data.get("verificado"):
            continue
        central = next((p for p in data["mut"] if p["pos_mut_in_pep"] == 5), None)
        if central:
            peptidos.append({
                "peptido":  central["peptido"],
                "nombre":   f"{info['gen']}_{info['aa_wt']}{info['pos']}{info['aa_mut']}_central",
                "contexto": {
                    "gen":           info["gen"],
                    "uniprot":       info["uniprot"],
                    "tipo":          "neoantigeno",
                    "mutacion":      f"{info['aa_wt']}{info['pos']}{info['aa_mut']}",
                    "pos_inicio":    central["pos_start"],
                    "pos_mut_in_pep": central["pos_mut_in_pep"],
                },
            })

    # CYP11B2 TAA — top 5 con anclajes HLA-A*02:01
    cyp_all = extraer_kmers_proteoma("P19099", k=9)
    cyp_a02 = [p for p in cyp_all
               if p["peptido"][1] in "LIVM" and p["peptido"][-1] in "LIV"]
    for i, p in enumerate(cyp_a02[:5]):
        peptidos.append({
            "peptido":  p["peptido"],
            "nombre":   f"CYP11B2_TAA_{i+1:02d}",
            "contexto": {
                "gen":        "CYP11B2",
                "uniprot":    "P19099",
                "tipo":       "TAA",
                "pos_inicio": p["pos_start"],
            },
        })
    return peptidos


def resumen_admet(resultados: list[dict]) -> dict:
    """Calcula resumen agregado para el scorer."""
    validos      = [r for r in resultados if r.get("valido")]
    pasaron_ro5  = [r for r in validos
                    if r.get("lipinski_pass", r.get("lipinski_ok", False))]
    bbb_positivo = [r for r in validos
                    if r.get("bbb_penetration_score", r.get("bbb_score", 0)) > 2]
    qed_promedio = (sum(r.get("qed", 0) for r in validos) / len(validos)) if validos else 0

    return {
        "total":               len(resultados),
        "validos":             len(validos),
        "pasan_lipinski":      len(pasaron_ro5),
        "bbb_positivos":       len(bbb_positivo),
        "qed_promedio":        round(qed_promedio, 3),
        "fraccion_aprobables": round(len(pasaron_ro5) / max(len(validos), 1), 2),
    }


def main():
    print("=" * 70)
    print("ADMET — Análisis sobre péptidos REALES derivados de UniProt")
    print("=" * 70)

    peptidos = generar_lista_peptidos_reales()
    print(f"\nGenerados {len(peptidos)} péptidos reales para evaluar:")
    for p in peptidos:
        print(f"  • {p['peptido']:11s}  ({p['nombre']})")

    print("\nLanzando análisis ADMET (RDKit, ~1-5 seg por péptido)...")
    t0 = time.time()
    resultados = []
    for p in peptidos:
        r = evaluar_peptido_admet(p["peptido"], p["nombre"], p["contexto"])
        resultados.append(r)
        if r.get("valido"):
            qed = r.get("qed", 0)
            ro5 = "OK " if r.get("lipinski_ok") else "FAIL"
            print(f"  [{ro5}] {p['peptido']:11s}  QED={qed:.3f}  "
                  f"MW={r.get('mw',0):.0f}  LogP={r.get('logp',0):+.2f}")
        else:
            print(f"  [ERR] {p['peptido']:11s}  ERROR: {r.get('alertas','?')}")

    elapsed = time.time() - t0
    summary = resumen_admet(resultados)
    print(f"\nCompletado en {elapsed:.1f}s")
    print(f"  Válidos:           {summary['validos']}/{summary['total']}")
    print(f"  Pasan Lipinski:    {summary['pasan_lipinski']}")
    print(f"  QED promedio:      {summary['qed_promedio']}")
    print(f"  Fracción aprobables: {summary['fraccion_aprobables']*100:.0f}%")

    # Guardar
    out_dir = PROJ_ROOT / "results" / "admet"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_file = out_dir / f"admet_peptidos_reales_{ts}.json"
    out_file.write_text(json.dumps({
        "timestamp":  ts,
        "fuente":     "uniprot_dinamico_2026",
        "resumen":    summary,
        "resultados": resultados,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nGuardado: {out_file.name}")
    print(f"          {out_file}")

    # Sugerencia: cómo este dato alimentaría el scorer
    if summary["fraccion_aprobables"] >= 0.6:
        print("\n>> Farmacología debería subir en el próximo recálculo de score "
              "(suficiente fracción aprobable)")
    else:
        print("\n>> Farmacología NO sube — la mayoría de péptidos falla Lipinski. "
              "Esperado para péptidos puros: necesitan formulación LNP para llegar a la diana.")

    return resultados


if __name__ == "__main__":
    main()
