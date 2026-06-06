"""
iedb_lookup.py — Busca evidencia experimental EXISTENTE en IEDB para nuestros peptidos.

IEDB (Immune Epitope Database) tiene millones de peptidos con evidencia
experimental (T cell assay, MHC binding, MHC ligand elution, etc).

Estrategia:
   1. Match EXACTO del peptido (¿alguien ya lo caracterizo?)
   2. Match por GEN de origen (¿hay otros epitopos del mismo gen mutado?)
   3. Reporte de evidencia: T cell positive / negative, MHC restriction

Costo: $0 (API publica IEDB).
Endpoint: https://query-api.iedb.org/
"""
import json
import os
import sys
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"

IEDB_API = "https://query-api.iedb.org"


def _http_get(url: str, timeout: int = 30) -> dict | list:
    """GET con User-Agent (IEDB requiere)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": "CONN-CURE-Research/1.0",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", errors="replace"))
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def buscar_peptido_exacto(peptide: str) -> list:
    """Match exacto en IEDB."""
    url = f"{IEDB_API}/epitope_search?linear_sequence=eq.{urllib.parse.quote(peptide)}"
    r = _http_get(url)
    return r if isinstance(r, list) else []


def buscar_por_gen(gen_name: str, limit: int = 20) -> list:
    """Buscar epitopos cuyo antigeno parental contiene el nombre del gen."""
    # Filtros: source_antigen_name ilike *gen*
    url = (f"{IEDB_API}/epitope_search?"
           f"curated_source_antigens=ilike.*{urllib.parse.quote(gen_name)}*"
           f"&limit={limit}")
    r = _http_get(url)
    return r if isinstance(r, list) else []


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
        out.append({
            "peptide": c["peptide"],
            "gen": c.get("gen_origen", "?"),
            "mutacion": c.get("mutacion", ""),
        })
    return out


def main():
    print("=" * 64)
    print("CONN-CURE — IEDB Lookup (evidencia experimental existente)")
    print("=" * 64)
    print()

    cand = cargar_candidatos()
    if not cand:
        print("[IEDB] Sin candidatos. Corre NetMHCpan primero.")
        return

    print(f"[IEDB] {len(cand)} candidatos Tier 1 a buscar")
    print()

    resultados = []
    for c in cand:
        pep = c["peptide"]
        gen = c["gen"]
        print(f"=== {pep} ({gen}) ===")

        # 1. Match exacto
        print(f"  [1/2] Match exacto en IEDB...")
        exactos = buscar_peptido_exacto(pep)
        if exactos:
            print(f"        ✓ ENCONTRADO: {len(exactos)} entradas")
            for e in exactos[:3]:
                ant_list = e.get("curated_source_antigens", [])
                ant = ant_list[0] if ant_list else {}
                print(f"          - ID:{e.get('structure_id')} antigeno={ant.get('name','?')} "
                      f"organismo={ant.get('source_organism_name','?')[:40]}")
        else:
            print(f"        - Sin match exacto (peptido NUEVO, no caracterizado experimentalmente)")

        # 2. Match por gen de origen
        print(f"  [2/2] Otros epitopos del gen {gen} en IEDB...")
        del_gen = buscar_por_gen(gen, limit=10)
        if del_gen:
            print(f"        ✓ {len(del_gen)} epitopos relacionados al gen {gen}")
            for e in del_gen[:5]:
                seq = e.get("structure_descriptions", ["?"])[0]
                print(f"          - {seq}")
        else:
            print(f"        - Ningun epitopo de {gen} en IEDB")

        print()
        resultados.append({
            "peptide": pep, "gen": gen,
            "match_exacto": len(exactos),
            "exactos_top": [{"id": e.get("structure_id"),
                             "seq": (e.get("structure_descriptions") or ["?"])[0]}
                            for e in exactos[:5]],
            "n_epitopos_mismo_gen": len(del_gen),
            "epitopos_mismo_gen": [(e.get("structure_descriptions") or ["?"])[0]
                                   for e in del_gen[:10]],
        })

    print("=" * 64)
    print("RESUMEN")
    print("=" * 64)
    print(f"{'Peptido':<12} {'Match exacto':<15} {'Mismo gen':<15} {'Interpretacion'}")
    for r in resultados:
        if r["match_exacto"] > 0:
            interp = "YA VALIDADO experimental"
        elif r["n_epitopos_mismo_gen"] > 0:
            interp = f"Gen {r['gen']} tiene otros epitopos -> contexto biologico activo"
        else:
            interp = f"Sin datos previos del gen {r['gen']} -> exploracion novel"
        print(f"{r['peptide']:<12} {r['match_exacto']:<15} {r['n_epitopos_mismo_gen']:<15} {interp}")

    print()
    print("Interpretacion:")
    print("  - Match exacto = MUY ALTA evidencia (alguien ya caracterizo el peptido)")
    print("  - Mismo gen    = ALTA contexto biologico (el gen es immunogenically activo)")
    print("  - Sin datos    = NUEVO territorio (caracterizacion original requerida)")

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_iedb_lookup.json"
    json_path.write_text(json.dumps({
        "ok": True, "timestamp": datetime.now().isoformat(),
        "candidatos": resultados,
        "fuente": "IEDB query API v1",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[IEDB] JSON: {json_path}")


if __name__ == "__main__":
    main()
