"""
Cliente ChEMBL para drug repurposing — gratuito, sin clave.
Busca farmacos, obtiene propiedades fisicoquimicas y prepara ligandos para docking.
"""
import requests
import time
import json
from pathlib import Path

CACHE_DIR = Path(__file__).parent.parent / "results" / "chembl_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

CHEMBL_BASE = "https://www.ebi.ac.uk/chembl/api/data"

# Candidatos de drug repurposing ya identificados por el sistema
CANDIDATOS_CONOCIDOS = {
    "baxdrostat":     "CHEMBL4523582",
    "lorundrostat":   "CHEMBL4297760",
    "vicadrostat":    "CHEMBL4297763",
    "osilodrostat":   "CHEMBL4297762",
    "metformin":      "CHEMBL1431",
    "atorvastatin":   "CHEMBL1425",
    "mifepristone":   "CHEMBL1442",
    "pembrolizumab":  "CHEMBL3707333",
    "nivolumab":      "CHEMBL3707339",
    "harmine":        "CHEMBL15770",
    "mibefradil":     "CHEMBL288441",
}

# UniProt IDs de dianas para buscar farmacos
DIANAS_UNIPROT = {
    "CYP11B2": "P19099",
    "KCNJ5":   "P48544",   # corregido 2026-05-19 (P48549 era KCNJ3)
    "CACNA1D": "Q01668",
    "ATP1A1":  "P05023",
}


def _get(url: str, params: dict = None) -> dict:
    try:
        r = requests.get(url, params=params, timeout=30,
                        headers={"Accept": "application/json"})
        if r.status_code == 200:
            return r.json()
        return {"error": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def get_compound_info(chembl_id: str) -> dict:
    """Obtiene informacion completa de un compuesto: estructura, propiedades, actividades."""
    cache_file = CACHE_DIR / f"compound_{chembl_id}.json"
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    data = _get(f"{CHEMBL_BASE}/molecule/{chembl_id}.json")
    if data.get("error"):
        return data

    mol_props = data.get("molecule_properties", {}) or {}
    mol_struct = data.get("molecule_structures", {}) or {}

    def _f(val, default=0.0):
        try:
            return float(val) if val is not None else default
        except (ValueError, TypeError):
            return default

    def _i(val, default=0):
        try:
            return int(val) if val is not None else default
        except (ValueError, TypeError):
            return default

    result = {
        "chembl_id":   chembl_id,
        "name":        data.get("pref_name", "") or "",
        "smiles":      mol_struct.get("canonical_smiles", "") or "",
        "inchi_key":   mol_struct.get("standard_inchi_key", "") or "",
        "mw":          _f(mol_props.get("mw_freebase")),
        "logp":        _f(mol_props.get("alogp")),
        "hba":         _i(mol_props.get("hba")),
        "hbd":         _i(mol_props.get("hbd")),
        "tpsa":        _f(mol_props.get("psa")),
        "ro5":         _i(mol_props.get("ro5_violations")),
        "max_phase":   _i(data.get("max_phase")),
        "drug_type":   data.get("molecule_type", "") or "",
        "oral":        bool(data.get("oral", False)),
        "indication":  data.get("indication_class", "") or "",
    }
    cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.3)
    return result


def search_drugs_by_target(uniprot_id: str, min_phase: int = 0, max_results: int = 20) -> list:
    """
    Busca farmacos conocidos para un target via UniProt ID.
    Retorna lista con actividades y propiedades fisicoquimicas.
    """
    cache_file = CACHE_DIR / f"target_drugs_{uniprot_id}_phase{min_phase}.json"
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached:
                return cached
        except Exception:
            pass

    # Primero buscar el ChEMBL target ID via UniProt
    target_data = _get(f"{CHEMBL_BASE}/target.json",
                       params={"target_components__accession": uniprot_id,
                               "target_type": "SINGLE PROTEIN",
                               "format": "json"})
    targets = target_data.get("targets", [])
    if not targets:
        return []

    target_chembl_id = targets[0].get("target_chembl_id", "")
    if not target_chembl_id:
        return []

    time.sleep(0.3)

    # Buscar actividades para este target
    act_data = _get(f"{CHEMBL_BASE}/activity.json",
                    params={"target_chembl_id": target_chembl_id,
                            "standard_type__in": "IC50,Ki,Kd,EC50",
                            "pchembl_value__isnull": False,
                            "limit": max_results * 3,
                            "format": "json"})
    activities = act_data.get("activities", [])

    seen = {}
    for act in activities:
        mol_id = act.get("molecule_chembl_id", "")
        if not mol_id or mol_id in seen:
            continue
        pchembl_raw = act.get("pchembl_value")
        try:
            pchembl = float(pchembl_raw) if pchembl_raw is not None else None
        except (ValueError, TypeError):
            pchembl = None
        ic50_nm = round(10 ** (9 - pchembl), 2) if pchembl is not None else None
        seen[mol_id] = {
            "chembl_id":     mol_id,
            "standard_type": act.get("standard_type", ""),
            "IC50_nM":       ic50_nm,
            "pchembl":       pchembl,
            "mol_name":      act.get("molecule_pref_name", "") or mol_id,
        }

    results = sorted(seen.values(), key=lambda x: float(x.get("pchembl") or 0), reverse=True)[:max_results]

    # Enriquecer con propiedades moleculares
    for item in results[:10]:
        mol_info = get_compound_info(item["chembl_id"])
        if not mol_info.get("error"):
            item.update({
                "smiles":    mol_info.get("smiles", ""),
                "mw":        mol_info.get("mw", 0),
                "logp":      mol_info.get("logp", 0),
                "max_phase": mol_info.get("max_phase", 0),
                "oral":      mol_info.get("oral", False),
            })
        time.sleep(0.3)

    if min_phase > 0:
        results = [r for r in results if int(r.get("max_phase") or 0) >= min_phase]

    cache_file.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


def compare_selectivity(chembl_id: str, target_uniprot_list: list) -> dict:
    """
    Evalua selectividad de un compuesto entre multiples dianas.
    Util para evaluar CYP11B2 vs CYP11B1 selectividad.
    """
    resultados = {}
    for uniprot_id in target_uniprot_list:
        target_data = _get(f"{CHEMBL_BASE}/target.json",
                          params={"target_components__accession": uniprot_id,
                                  "target_type": "SINGLE PROTEIN"})
        targets = target_data.get("targets", [])
        if not targets:
            continue
        target_id = targets[0].get("target_chembl_id", "")
        if not target_id:
            continue
        time.sleep(0.3)
        act_data = _get(f"{CHEMBL_BASE}/activity.json",
                       params={"molecule_chembl_id": chembl_id,
                               "target_chembl_id": target_id,
                               "standard_type__in": "IC50,Ki",
                               "format": "json"})
        acts = act_data.get("activities", [])
        if acts:
            pchembl_vals = [float(a["pchembl_value"]) for a in acts if a.get("pchembl_value") is not None and str(a.get("pchembl_value","")).replace(".","").isdigit()]
            avg_ic50 = round(10 ** (9 - sum(pchembl_vals)/len(pchembl_vals)), 2) if pchembl_vals else None
            resultados[uniprot_id] = {
                "target": targets[0].get("pref_name", uniprot_id),
                "n_measurements": len(acts),
                "avg_IC50_nM": avg_ic50,
            }
        time.sleep(0.3)
    return resultados


def export_for_docking(chembl_ids: list) -> str:
    """Exporta SMILES de compuestos para AutoDock Vina (formato tabla)."""
    lines = ["chembl_id\tname\tSMILES\tMW\tlogP"]
    for cid in chembl_ids:
        info = get_compound_info(cid)
        if not info.get("error") and info.get("smiles"):
            lines.append(f"{cid}\t{info['name']}\t{info['smiles']}\t{info['mw']}\t{info['logp']}")
        time.sleep(0.2)
    return "\n".join(lines)


def analizar_candidatos_repurposing() -> dict:
    """Analiza los candidatos de drug repurposing conocidos del proyecto."""
    resultados = {}
    for nombre, cid in CANDIDATOS_CONOCIDOS.items():
        print(f"  [ChEMBL] Analizando {nombre} ({cid})...")
        info = get_compound_info(cid)
        resultados[nombre] = info
        time.sleep(0.3)
    return resultados


def resumen_chembl_para_ia(candidatos: dict) -> str:
    """Formatea resultados ChEMBL para contexto de IA."""
    lines = ["### ANALISIS CHEMBL — Candidatos Drug Repurposing APA"]
    lines.append("MW<500, logP<5, HBA≤10, HBD≤5 = cumple regla Lipinski (biodisponibilidad oral)\n")
    for nombre, data in candidatos.items():
        if data.get("error"):
            lines.append(f"**{nombre}**: Error — {data['error']}")
            continue
        try:
            lipinski = "OK" if (float(data.get("mw") or 999) < 500 and
                               abs(float(data.get("logp") or 99)) < 5 and
                               int(data.get("hba") or 99) <= 10 and
                               int(data.get("hbd") or 99) <= 5) else "FALLA"
        except (ValueError, TypeError):
            lipinski = "N/A"
        lines.append(f"**{nombre}** ({data.get('chembl_id','')}): "
                    f"Fase {data.get('max_phase',0)} | "
                    f"MW={data.get('mw',0):.0f} | logP={data.get('logp',0):.1f} | "
                    f"Lipinski: {lipinski} | Oral: {'Si' if data.get('oral') else 'No'}")
    return "\n".join(lines)
