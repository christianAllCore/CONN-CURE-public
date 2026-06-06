"""
Descargador de estructuras AlphaFold DB — gratuito, sin clave.
Descarga PDB y analiza bolsillos de union cerca de mutaciones driver del APA.
"""
import requests
import time
import json
from pathlib import Path

CACHE_DIR = Path(__file__).parent.parent / "results" / "alphafold_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

ALPHAFOLD_API = "https://alphafold.ebi.ac.uk/api/prediction"

# UniProt IDs de proteinas driver del APA
PROTEINAS_APA = {
    "KCNJ5":   "P48544",   # Kir3.4 — canal K+ mutado en ~40% APAs (corregido 2026-05-19: era P48549=KCNJ3)
    "CYP11B2": "P19099",   # Aldosterona sintasa — diana terapeutica principal
    "CACNA1D": "Q01668",   # Canal Ca2+ L-type — mutado en ~10% APAs
    "ATP1A1":  "P05023",   # Na+/K+-ATPase — mutado en APAs agresivos
    "ATP2B3":  "Q16720",   # Ca2+-ATPase plasmatica
    "CTNNB1":  "P35222",   # Beta-catenina — WNT pathway APA agresivo
    "CLCN2":   "P51788",   # Canal Cl- — mutado en hiperaldosteronismo familiar
    "CACNA1H": "O95180",   # Canal Ca2+ T-type — en APA sin mutacion KCNJ5
    "MC2R":    "Q01718",   # Receptor ACTH — para targeting LNP adrenal
    "NR4A2":   "P43354",   # Factor transcripcion — sobreexpresado en APA
}

# Mutaciones conocidas del APA con posicion y aminoacido mutante
MUTACIONES_DRIVER = {
    "KCNJ5_G151R": ("KCNJ5", 151, "R"),
    "KCNJ5_L168R": ("KCNJ5", 168, "R"),
    "CACNA1D_S410L": ("CACNA1D", 410, "L"),
    "CACNA1D_G403R": ("CACNA1D", 403, "R"),
    "ATP1A1_L104R": ("ATP1A1", 104, "R"),
    "CTNNB1_S45F":  ("CTNNB1", 45, "F"),
}


def fetch_structure(uniprot_id: str, output_dir: Path = None) -> dict:
    """
    Descarga informacion de estructura desde AlphaFold DB.
    Retorna dict con metadata y pdb_path (si descargado).
    """
    if output_dir is None:
        output_dir = CACHE_DIR
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    cache_meta = output_dir / f"{uniprot_id}_meta.json"
    pdb_file = output_dir / f"{uniprot_id}.pdb"

    if cache_meta.exists() and pdb_file.exists():
        try:
            return json.loads(cache_meta.read_text(encoding="utf-8"))
        except Exception:
            pass

    result = {"uniprot_id": uniprot_id, "success": False}
    try:
        r = requests.get(f"{ALPHAFOLD_API}/{uniprot_id}", timeout=30)
        if r.status_code == 200:
            entries = r.json()
            if entries:
                entry = entries[0]
                result.update({
                    "success": True,
                    "entry_id": entry.get("entryId", ""),
                    "gene": entry.get("gene", ""),
                    "organism": entry.get("organism", ""),
                    "sequence_length": entry.get("sequenceLength", 0),
                    "pdb_url": entry.get("pdbUrl", ""),
                    "confidence_avg": entry.get("confidenceAvgLocalScore", 0),
                    "model_created": entry.get("modelCreatedDate", ""),
                    "pdb_path": str(pdb_file),
                })

                # Descargar PDB si hay URL
                pdb_url = entry.get("pdbUrl", "")
                if pdb_url and not pdb_file.exists():
                    r2 = requests.get(pdb_url, timeout=60)
                    if r2.status_code == 200:
                        pdb_file.write_bytes(r2.content)
                        print(f"  [AlphaFold] {uniprot_id}: PDB descargado ({len(r2.content)//1024} KB)")
                    else:
                        result["pdb_downloaded"] = False
        else:
            result["error"] = f"HTTP {r.status_code}"
    except Exception as e:
        result["error"] = str(e)

    cache_meta.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.5)
    return result


def batch_fetch(uniprot_list: list = None) -> dict:
    """Descarga estructuras para lista de UniProt IDs (o todas las proteinas APA)."""
    if uniprot_list is None:
        uniprot_list = list(PROTEINAS_APA.values())
        nombres = {v: k for k, v in PROTEINAS_APA.items()}
    else:
        nombres = {uid: uid for uid in uniprot_list}

    resultados = {}
    for uid in uniprot_list:
        nombre = nombres.get(uid, uid)
        print(f"  [AlphaFold] Descargando {nombre} ({uid})...")
        res = fetch_structure(uid)
        resultados[nombre] = res

    return resultados


def analyze_pocket(uniprot_id: str, residue_position: int, radius_angstrom: float = 8.0) -> dict:
    """
    Analiza residuos dentro de N Angstroms de una posicion mutada usando coordenadas PDB.
    Requiere que el PDB este descargado. Implementacion basica sin BioPython.
    """
    pdb_file = CACHE_DIR / f"{uniprot_id}.pdb"
    if not pdb_file.exists():
        fetch_structure(uniprot_id)

    if not pdb_file.exists():
        return {"error": "PDB no disponible", "uniprot_id": uniprot_id}

    try:
        lines = pdb_file.read_text(encoding="utf-8", errors="ignore").split("\n")
        atom_lines = [l for l in lines if l.startswith("ATOM")]

        # Encontrar coordenadas del residuo de referencia (CA)
        ref_coords = None
        ref_resname = ""
        for l in atom_lines:
            try:
                res_seq = int(l[22:26].strip())
                atom_name = l[12:16].strip()
                if res_seq == residue_position and atom_name == "CA":
                    x = float(l[30:38].strip())
                    y = float(l[38:46].strip())
                    z = float(l[46:54].strip())
                    ref_coords = (x, y, z)
                    ref_resname = l[17:20].strip()
                    break
            except (ValueError, IndexError):
                continue

        if ref_coords is None:
            return {"error": f"Residuo {residue_position} no encontrado", "uniprot_id": uniprot_id}

        # Encontrar todos los residuos dentro del radio
        neighbors = {}
        for l in atom_lines:
            try:
                atom_name = l[12:16].strip()
                if atom_name != "CA":
                    continue
                res_seq = int(l[22:26].strip())
                resname = l[17:20].strip()
                x = float(l[30:38].strip())
                y = float(l[38:46].strip())
                z = float(l[46:54].strip())
                dist = ((x-ref_coords[0])**2 + (y-ref_coords[1])**2 + (z-ref_coords[2])**2)**0.5
                if dist <= radius_angstrom and res_seq != residue_position:
                    neighbors[res_seq] = {"resname": resname, "distance_A": round(dist, 2)}
            except (ValueError, IndexError):
                continue

        return {
            "uniprot_id": uniprot_id,
            "mutated_residue": residue_position,
            "ref_resname": ref_resname,
            "radius_A": radius_angstrom,
            "neighbors_count": len(neighbors),
            "neighbors": dict(sorted(neighbors.items(), key=lambda x: x[1]["distance_A"])[:20]),
        }
    except Exception as e:
        return {"error": str(e), "uniprot_id": uniprot_id}


def resumen_alphafold_para_ia(resultados: dict) -> str:
    """Formatea resultados AlphaFold para contexto de IA."""
    lines = ["### ESTRUCTURAS ALPHAFOLD (proteinas driver APA)"]
    ok = sum(1 for v in resultados.values() if v.get("success"))
    lines.append(f"Descargadas exitosamente: {ok}/{len(resultados)}\n")
    for nombre, res in resultados.items():
        if res.get("success"):
            conf = res.get("confidence_avg", 0)
            conf_label = "ALTA" if conf > 70 else "MEDIA" if conf > 50 else "BAJA"
            uid = res.get('uniprot_id', '')
            pdb_ok = (CACHE_DIR / f"{uid}.pdb").exists()
            lines.append(f"**{nombre}** ({uid}): "
                        f"{res.get('sequence_length',0)} aa | "
                        f"Confianza pLDDT: {conf:.1f} ({conf_label}) | "
                        f"PDB: {'OK' if pdb_ok else 'no descargado'}")
        else:
            lines.append(f"**{nombre}**: ERROR — {res.get('error', 'desconocido')}")
    return "\n".join(lines)
