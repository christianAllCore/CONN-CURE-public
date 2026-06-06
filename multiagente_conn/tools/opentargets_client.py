"""
Cliente GraphQL para Open Targets Platform — gratuito, sin clave.
Integra genetica, farmacologia y expresion para dianas terapeuticas del APA.
"""
import requests
import time
import json
from pathlib import Path

CACHE_DIR = Path(__file__).parent.parent / "results" / "opentargets_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

OT_GRAPHQL_URL = "https://api.platform.opentargets.org/api/v4/graphql"

# Dianas del APA con Ensembl IDs
DIANAS_APA = {
    "KCNJ5":   "ENSG00000100434",
    "CYP11B2": "ENSG00000179142",
    "CACNA1D": "ENSG00000157303",
    "ATP1A1":  "ENSG00000163399",
    "ATP2B3":  "ENSG00000067842",
    "CTNNB1":  "ENSG00000168036",
    "CLCN2":   "ENSG00000114859",
    "MC2R":    "ENSG00000185231",
    "NR4A2":   "ENSG00000153234",
    "DYRK1B":  "ENSG00000105204",
}

QUERY_TARGET_INFO = """
query TargetInfo($ensemblId: String!) {
  target(ensemblId: $ensemblId) {
    id
    approvedSymbol
    approvedName
    biotype
    functionDescriptions
    tractability {
      label
      modality
      value
    }
    knownDrugs {
      count
      rows {
        drug {
          id
          name
          maximumClinicalTrialPhase
          drugType
        }
        mechanismOfAction
        disease {
          name
        }
      }
    }
    associatedDiseases {
      count
      rows {
        disease {
          id
          name
        }
        score
        datatypeScores {
          componentId
          score
        }
      }
    }
    expressions {
      tissue {
        label
      }
      rnaValue
      zscore
    }
  }
}
"""

QUERY_DRUGS_FOR_TARGET = """
query DrugsForTarget($ensemblId: String!) {
  target(ensemblId: $ensemblId) {
    approvedSymbol
    knownDrugs {
      count
      rows {
        drug {
          id
          name
          maximumClinicalTrialPhase
          drugType
          mechanismsOfAction {
            rows {
              actionType
              targetName
            }
          }
        }
        mechanismOfAction
        disease {
          name
        }
        phase
        status
      }
    }
  }
}
"""


def _query_ot(query: str, variables: dict) -> dict:
    """Ejecuta query GraphQL contra Open Targets."""
    try:
        r = requests.post(
            OT_GRAPHQL_URL,
            json={"query": query, "variables": variables},
            timeout=30,
            headers={"Content-Type": "application/json"}
        )
        if r.status_code == 200:
            return r.json().get("data", {})
        return {"error": f"HTTP {r.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def get_target_info(gene_symbol: str = None, ensembl_id: str = None) -> dict:
    """Obtiene informacion completa de una diana en Open Targets."""
    if ensembl_id is None and gene_symbol:
        ensembl_id = DIANAS_APA.get(gene_symbol, "")
    if not ensembl_id:
        return {"error": f"No hay Ensembl ID para {gene_symbol}"}

    cache_file = CACHE_DIR / f"target_{ensembl_id}.json"
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached.get("target"):
                return cached
        except Exception:
            pass

    data = _query_ot(QUERY_TARGET_INFO, {"ensemblId": ensembl_id})
    cache_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.5)
    return data


def find_drugs_for_target(gene_symbol: str = None, ensembl_id: str = None,
                           max_results: int = 20) -> list:
    """
    Busca farmacos conocidos para una diana.
    Retorna lista de dicts: [drug_name, max_phase, mechanism, indication]
    """
    if ensembl_id is None and gene_symbol:
        ensembl_id = DIANAS_APA.get(gene_symbol, "")
    if not ensembl_id:
        return []

    cache_file = CACHE_DIR / f"drugs_{ensembl_id}.json"
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    data = _query_ot(QUERY_DRUGS_FOR_TARGET, {"ensemblId": ensembl_id})
    target = data.get("target", {})
    drugs_raw = target.get("knownDrugs", {}).get("rows", [])

    drugs = []
    for row in drugs_raw[:max_results]:
        drug = row.get("drug", {})
        drugs.append({
            "drug_name":   drug.get("name", ""),
            "chembl_id":   drug.get("id", ""),
            "max_phase":   drug.get("maximumClinicalTrialPhase", 0),
            "drug_type":   drug.get("drugType", ""),
            "mechanism":   row.get("mechanismOfAction", ""),
            "indication":  row.get("disease", {}).get("name", "") if row.get("disease") else "",
            "phase":       row.get("phase", 0),
            "status":      row.get("status", ""),
        })

    drugs.sort(key=lambda x: x.get("max_phase", 0), reverse=True)
    cache_file.write_text(json.dumps(drugs, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.5)
    return drugs


def get_disease_associations(gene_symbol: str, top_n: int = 10) -> list:
    """Obtiene enfermedades asociadas a una diana con scores de evidencia."""
    data = get_target_info(gene_symbol=gene_symbol)
    target = data.get("target", {})
    assoc = target.get("associatedDiseases", {}).get("rows", [])
    result = []
    for a in assoc[:top_n]:
        disease = a.get("disease", {})
        result.append({
            "disease_name": disease.get("name", ""),
            "disease_id":   disease.get("id", ""),
            "score":        round(a.get("score", 0), 4),
        })
    return sorted(result, key=lambda x: x["score"], reverse=True)


def get_tractability(gene_symbol: str) -> dict:
    """Obtiene scores de tractabilidad (druggability) de una diana."""
    data = get_target_info(gene_symbol=gene_symbol)
    target = data.get("target", {})
    tract = target.get("tractability", [])
    return {
        item.get("label", ""): {
            "modality": item.get("modality", ""),
            "value":    item.get("value", False),
        }
        for item in tract
        if item.get("value")
    }


def analizar_todas_dianas() -> dict:
    """Analiza todas las dianas del APA en Open Targets."""
    resultados = {}
    for gene, eid in DIANAS_APA.items():
        print(f"  [OpenTargets] Analizando {gene} ({eid})...")
        data = get_target_info(gene_symbol=gene, ensembl_id=eid)
        target = data.get("target", {})
        if target:
            resultados[gene] = {
                "nombre": target.get("approvedName", ""),
                "tipo": target.get("biotype", ""),
                "n_farmacos": target.get("knownDrugs", {}).get("count", 0),
                "n_enfermedades": target.get("associatedDiseases", {}).get("count", 0),
                "tractabilidad": get_tractability(gene),
                "top_farmacos": find_drugs_for_target(gene_symbol=gene, max_results=5),
            }
        else:
            resultados[gene] = {"error": "Sin datos"}
        time.sleep(0.5)
    return resultados


def resumen_opentargets_para_ia(resultados: dict) -> str:
    """Formatea resultados Open Targets para contexto de IA."""
    lines = ["### OPEN TARGETS — Druggability y Farmacos por Diana APA"]
    for gene, data in resultados.items():
        if data.get("error"):
            lines.append(f"**{gene}**: {data['error']}")
            continue
        tract_labels = list(data.get("tractabilidad", {}).keys())
        lines.append(f"\n**{gene}** — {data.get('nombre','')[:60]}")
        lines.append(f"  Farmacos conocidos: {data.get('n_farmacos',0)} | "
                    f"Enfermedades: {data.get('n_enfermedades',0)}")
        if tract_labels:
            lines.append(f"  Tractabilidad: {', '.join(tract_labels[:4])}")
        for drug in data.get("top_farmacos", [])[:3]:
            lines.append(f"  → {drug['drug_name']} (Fase {drug['max_phase']}) — {drug['mechanism'][:60]}")
    return "\n".join(lines)
