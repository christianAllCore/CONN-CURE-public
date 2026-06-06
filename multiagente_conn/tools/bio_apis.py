"""
APIs biológicas gratuitas: UniProt, OpenTargets, ChEMBL, gnomAD, AlphaFold,
ClinicalTrials.gov, COSMIC (public), STRING, KEGG.
"""
import requests
import json
import time
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config

HEADERS = {"User-Agent": "ConnCureBot/1.0"}

# ─────────────────────────────────────────────────────────────
#  UniProt
# ─────────────────────────────────────────────────────────────
def uniprot_buscar(gen: str, organismo: str = "Homo sapiens") -> dict:
    url = f"{config.UNIPROT_BASE}/uniprotkb/search"
    params = {"query": f"gene:{gen} AND organism_name:{organismo}", "format": "json", "size": 5}
    r = requests.get(url, params=params, timeout=30, headers=HEADERS)
    r.raise_for_status()
    resultados = r.json().get("results", [])
    if not resultados:
        return {}
    prot = resultados[0]
    return {
        "accession": prot.get("primaryAccession"),
        "nombre": prot.get("proteinDescription", {}).get("recommendedName", {}).get("fullName", {}).get("value", ""),
        "funcion": prot.get("comments", [{}])[0].get("texts", [{}])[0].get("value", "") if prot.get("comments") else "",
        "secuencia": prot.get("sequence", {}).get("value", ""),
        "longitud": prot.get("sequence", {}).get("length", 0),
        "url": f"https://www.uniprot.org/uniprot/{prot.get('primaryAccession')}",
    }


def uniprot_variantes(accession: str) -> list[dict]:
    url = f"{config.UNIPROT_BASE}/uniprotkb/{accession}/variation"
    r = requests.get(url, timeout=30, headers=HEADERS)
    if r.status_code != 200:
        return []
    features = r.json().get("features", [])
    variantes = []
    for f in features:
        if f.get("type") == "Natural variant":
            variantes.append({
                "posicion": f.get("location", {}).get("start", {}).get("value"),
                "original": f.get("alternativeSequence", {}).get("originalSequence", ""),
                "variante": ", ".join(f.get("alternativeSequence", {}).get("alternativeSequences", [])),
                "descripcion": f.get("description", ""),
            })
    return variantes


# ─────────────────────────────────────────────────────────────
#  OpenTargets Platform
# ─────────────────────────────────────────────────────────────
OT_QUERY_DIANA = """
query dianaEnfermedad($ensemblId: String!, $efoId: String!) {
  target(ensemblId: $ensemblId) {
    id
    approvedSymbol
    approvedName
    associatedDiseases(Bs: [{id: $efoId}]) {
      rows {
        disease { id name }
        score
        datatypeScores { id score }
      }
    }
  }
}
"""

OT_QUERY_MOLECULAS = """
query moleculasDiana($ensemblId: String!) {
  target(ensemblId: $ensemblId) {
    knownDrugs {
      rows {
        drug { id name maximumClinicalTrialPhase }
        mechanismOfAction
        disease { id name }
        phase
        status
      }
    }
  }
}
"""

def opentargets_query(query: str, variables: dict) -> dict:
    r = requests.post(
        config.OPENTARGETS_URL,
        json={"query": query, "variables": variables},
        headers=HEADERS,
        timeout=60,
    )
    if r.status_code != 200:
        return {}
    return r.json().get("data", {})


def opentargets_drogas_diana(ensembl_id: str) -> list[dict]:
    data = opentargets_query(OT_QUERY_MOLECULAS, {"ensemblId": ensembl_id})
    filas = data.get("target", {}).get("knownDrugs", {}).get("rows", [])
    return [
        {
            "droga": f.get("drug", {}).get("name"),
            "mecanismo": f.get("mechanismOfAction"),
            "fase_clinica": f.get("drug", {}).get("maximumClinicalTrialPhase"),
            "enfermedad": f.get("disease", {}).get("name"),
            "estado": f.get("status"),
        }
        for f in filas
    ]


# Genes clave con sus IDs Ensembl
GENES_DIANA = {
    "KCNJ5":   "ENSG00000120457",
    "CYP11B2": "ENSG00000179142",
    "CACNA1D": "ENSG00000157553",
    "ATP1A1":  "ENSG00000163399",
    "ATP2B3":  "ENSG00000070961",
    "CTNNB1":  "ENSG00000168036",
    "CLCN2":   "ENSG00000114manifold",
    "DYRK1B":  "ENSG00000105204",
}


# ─────────────────────────────────────────────────────────────
#  ChEMBL
# ─────────────────────────────────────────────────────────────
def chembl_buscar_moleculas(gen: str, max_resultados: int = 20) -> list[dict]:
    url = f"{config.CHEMBL_BASE}/activity.json"
    params = {"target_chembl_id__contains": gen, "limit": max_resultados}
    try:
        r = requests.get(url, params=params, timeout=30, headers=HEADERS)
        actividades = r.json().get("activities", [])
        return [
            {
                "molecula": a.get("molecule_chembl_id"),
                "tipo_actividad": a.get("standard_type"),
                "valor": a.get("standard_value"),
                "unidades": a.get("standard_units"),
                "diana": a.get("target_pref_name"),
            }
            for a in actividades
        ]
    except Exception:
        return []


def chembl_buscar_por_nombre(nombre: str) -> dict:
    url = f"{config.CHEMBL_BASE}/molecule.json"
    params = {"pref_name__iexact": nombre}
    try:
        r = requests.get(url, params=params, timeout=30, headers=HEADERS)
        mols = r.json().get("molecules", [])
        if not mols:
            return {}
        m = mols[0]
        return {
            "chembl_id": m.get("molecule_chembl_id"),
            "nombre": m.get("pref_name"),
            "smiles": m.get("molecule_structures", {}).get("canonical_smiles", ""),
            "peso_mol": m.get("molecule_properties", {}).get("full_mwt"),
            "fase_clinica": m.get("max_phase"),
        }
    except Exception:
        return {}


# ─────────────────────────────────────────────────────────────
#  ClinicalTrials.gov
# ─────────────────────────────────────────────────────────────
def clinicaltrials_buscar(condicion: str, intervencion: str = "", max_resultados: int = 30) -> list[dict]:
    url = f"{config.CLINTRIALS_BASE}/studies"
    params = {"query.cond": condicion, "pageSize": max_resultados, "format": "json"}
    if intervencion:
        params["query.intr"] = intervencion
    try:
        r = requests.get(url, params=params, timeout=30, headers=HEADERS)
        estudios = r.json().get("studies", [])
        resultados = []
        for e in estudios:
            proto = e.get("protocolSection", {})
            ident = proto.get("identificationModule", {})
            status= proto.get("statusModule", {})
            design= proto.get("designModule", {})
            desc  = proto.get("descriptionModule", {})
            spons = proto.get("sponsorCollaboratorsModule", {})
            arms  = proto.get("armsInterventionsModule", {})
            nct_id = ident.get("nctId", "")
            intervenciones = [iv.get("interventionName","") for iv in arms.get("interventions", [])]
            resultados.append({
                "nct_id":       nct_id,
                "titulo":       ident.get("briefTitle", ""),
                "fase":         design.get("phases", []),
                "estado":       status.get("overallStatus", ""),
                "sponsor":      spons.get("leadSponsor", {}).get("name", ""),
                "tipo_estudio": design.get("studyType", ""),
                "intervenciones": intervenciones,
                "resumen":      (desc.get("briefSummary", "") or "")[:400],
                "url":          f"https://clinicaltrials.gov/study/{nct_id}",
            })
        return resultados
    except Exception:
        return []


def clinicaltrials_buscar_por_nct(nct_ids: list) -> list[dict]:
    """Consulta NCTs específicos por ID — para vigilancia de ensayos críticos conocidos."""
    resultados = []
    for nct_id in nct_ids:
        try:
            r = requests.get(
                f"{config.CLINTRIALS_BASE}/studies/{nct_id}",
                params={"format": "json"}, timeout=20, headers=HEADERS
            )
            if r.status_code != 200:
                continue
            e    = r.json()
            proto = e.get("protocolSection", {})
            ident = proto.get("identificationModule", {})
            status= proto.get("statusModule", {})
            design= proto.get("designModule", {})
            desc  = proto.get("descriptionModule", {})
            spons = proto.get("sponsorCollaboratorsModule", {})
            arms  = proto.get("armsInterventionsModule", {})
            outcomes = proto.get("outcomesModule", {})
            resultados.append({
                "nct_id":           ident.get("nctId", nct_id),
                "titulo":           ident.get("briefTitle", ""),
                "titulo_oficial":   ident.get("officialTitle", ""),
                "fase":             design.get("phases", []),
                "estado":           status.get("overallStatus", ""),
                "sponsor":          spons.get("leadSponsor", {}).get("name", ""),
                "tipo_estudio":     design.get("studyType", ""),
                "intervenciones":   [iv.get("interventionName","") for iv in arms.get("interventions", [])],
                "n_pacientes":      design.get("enrollmentInfo", {}).get("count", "N/A"),
                "resumen":          (desc.get("briefSummary", "") or "")[:600],
                "endpoint_primario": [o.get("measure","") for o in outcomes.get("primaryOutcomes", [])[:3]],
                "url":              f"https://clinicaltrials.gov/study/{nct_id}",
            })
            time.sleep(0.4)
        except Exception:
            continue
    return resultados


# ─────────────────────────────────────────────────────────────
#  gnomAD  (frecuencias poblacionales de variantes)
# ─────────────────────────────────────────────────────────────
GNOMAD_QUERY = """
query variantes($gen: String!) {
  gene(gene_symbol: $gen, reference_genome: GRCh38) {
    variants(dataset: gnomad_r4) {
      variant_id
      consequence
      hgvsc
      hgvsp
      exome { ac af an }
    }
  }
}
"""

def gnomad_variantes_gen(gen: str) -> list[dict]:
    try:
        r = requests.post(
            config.GNOMAD_URL,
            json={"query": GNOMAD_QUERY, "variables": {"gen": gen}},
            headers=HEADERS,
            timeout=60,
        )
        variantes = r.json().get("data", {}).get("gene", {}).get("variants", [])
        return [
            {
                "variant_id": v.get("variant_id"),
                "consecuencia": v.get("consequence"),
                "hgvsc": v.get("hgvsc"),
                "hgvsp": v.get("hgvsp"),
                "af_poblacional": v.get("exome", {}).get("af") if v.get("exome") else None,
            }
            for v in variantes[:100]
        ]
    except Exception:
        return []


# ─────────────────────────────────────────────────────────────
#  AlphaFold (estructura proteica)
# ─────────────────────────────────────────────────────────────
def alphafold_obtener_estructura(accession_uniprot: str) -> dict:
    url = f"{config.ALPHAFOLD_BASE}/prediction/{accession_uniprot}"
    try:
        r = requests.get(url, timeout=30, headers=HEADERS)
        if r.status_code == 200:
            datos = r.json()
            if datos:
                d = datos[0]
                return {
                    "entry_id": d.get("entryId"),
                    "uniprot_acc": d.get("uniprotAccession"),
                    "pdb_url": d.get("pdbUrl"),
                    "cif_url": d.get("cifUrl"),
                    "confianza_media": d.get("confidenceAvgLocalScore"),
                }
    except Exception:
        pass
    return {}


# ─────────────────────────────────────────────────────────────
#  STRING (interacciones proteína-proteína)
# ─────────────────────────────────────────────────────────────
def string_interacciones(genes: list[str], score_min: int = 700) -> list[dict]:
    identifiers = "%0d".join(genes)
    url = "https://string-db.org/api/json/network"
    params = {
        "identifiers": identifiers,
        "species": 9606,
        "caller_identity": "ConnCureBot",
        "required_score": score_min,
    }
    try:
        r = requests.post(url, data=params, timeout=60)
        interacciones = r.json()
        return [
            {
                "proteina_a": i.get("preferredName_A"),
                "proteina_b": i.get("preferredName_B"),
                "score": i.get("score"),
                "metodos": i.get("nscore"),
            }
            for i in interacciones
        ]
    except Exception:
        return []
