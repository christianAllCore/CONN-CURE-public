"""
Interfaz con NCBI/PubMed, bioRxiv, Europe PMC.
API completamente gratuita — no requiere clave (aunque se puede usar para mayor rate).
"""
import requests
import xml.etree.ElementTree as ET
import time
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config

HEADERS = {"User-Agent": f"ConnCureBot/1.0 ({config.NCBI_EMAIL})"}


def buscar_pubmed(query: str, max_resultados: int = 50) -> list[dict]:
    """Busca artículos en PubMed. Devuelve lista de dicts con title, abstract, pmid, doi."""
    # 1) eSearch
    params_search = {
        "db": "pubmed",
        "term": query,
        "retmax": max_resultados,
        "retmode": "json",
        "sort": "relevance",
    }
    if config.NCBI_API_KEY:
        params_search["api_key"] = config.NCBI_API_KEY

    r = requests.get(f"{config.ENTREZ_BASE}/esearch.fcgi", params=params_search, headers=HEADERS, timeout=30)
    r.raise_for_status()
    ids = r.json().get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []

    time.sleep(0.35)

    # 2) eFetch
    params_fetch = {
        "db": "pubmed",
        "id": ",".join(ids),
        "rettype": "abstract",
        "retmode": "xml",
    }
    if config.NCBI_API_KEY:
        params_fetch["api_key"] = config.NCBI_API_KEY

    r2 = requests.get(f"{config.ENTREZ_BASE}/efetch.fcgi", params=params_fetch, headers=HEADERS, timeout=60)
    r2.raise_for_status()

    articulos = []
    root = ET.fromstring(r2.text)
    for art in root.findall(".//PubmedArticle"):
        pmid_el = art.find(".//PMID")
        title_el = art.find(".//ArticleTitle")
        abs_texts = art.findall(".//AbstractText")
        abstract = " ".join(t.text or "" for t in abs_texts if t.text)
        year_el = art.find(".//PubDate/Year")
        doi_el = art.find(".//ELocationID[@EIdType='doi']")
        journal_el = art.find(".//Journal/Title")
        articulos.append({
            "pmid": pmid_el.text if pmid_el is not None else "",
            "title": title_el.text if title_el is not None else "",
            "abstract": abstract,
            "year": year_el.text if year_el is not None else "",
            "doi": doi_el.text if doi_el is not None else "",
            "journal": journal_el.text if journal_el is not None else "",
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid_el.text}/" if pmid_el is not None else "",
        })
    return articulos


def buscar_biorxiv(query: str, max_resultados: int = 30, servidor: str = "biorxiv") -> list[dict]:
    """Busca preprints en bioRxiv/medRxiv via API oficial."""
    url = f"https://api.biorxiv.org/details/{servidor}/2020-01-01/2030-01-01/0/json"
    try:
        r = requests.get(url, timeout=30, headers=HEADERS)
        data = r.json().get("collection", [])
        query_lower = query.lower()
        filtrados = [
            a for a in data
            if query_lower in (a.get("title", "") + a.get("abstract", "")).lower()
        ][:max_resultados]
        return [
            {
                "pmid": a.get("doi", ""),
                "title": a.get("title", ""),
                "abstract": a.get("abstract", ""),
                "year": a.get("date", "")[:4],
                "doi": a.get("doi", ""),
                "journal": servidor,
                "url": f"https://doi.org/{a.get('doi','')}",
            }
            for a in filtrados
        ]
    except Exception:
        return []


def buscar_europe_pmc(query: str, max_resultados: int = 50) -> list[dict]:
    """Europe PMC — cubre PubMed + preprints + patentes."""
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    params = {
        "query": query,
        "format": "json",
        "pageSize": max_resultados,
        "sort": "RELEVANCE",
        "resultType": "core",
    }
    try:
        r = requests.get(url, params=params, timeout=30, headers=HEADERS)
        resultados = r.json().get("resultList", {}).get("result", [])
        return [
            {
                "pmid": a.get("pmid", a.get("id", "")),
                "title": a.get("title", ""),
                "abstract": a.get("abstractText", ""),
                "year": str(a.get("pubYear", "")),
                "doi": a.get("doi", ""),
                "journal": a.get("journalTitle", ""),
                "url": a.get("fullTextUrlList", {}).get("fullTextUrl", [{}])[0].get("url", ""),
            }
            for a in resultados
        ]
    except Exception:
        return []


QUERIES_CONN = [
    # ── CORE: todo sobre hiperaldosteronismo primario ──────────────────────────
    '"primary aldosteronism"[tiab] OR "primary hyperaldosteronism"[tiab] OR "Conn syndrome"[tiab] OR "aldosterone producing adenoma"[tiab] OR "aldosteronoma"[tiab]',
    '"hyperaldosteronism, primary"[MeSH]',
    '"adrenocortical adenoma"[MeSH] OR "adrenal adenoma"[tiab] OR "aldosterone-secreting adenoma"[tiab]',

    # ── GENES DRIVER ──────────────────────────────────────────────────────────
    'KCNJ5[tiab] AND (adrenal[tiab] OR aldosterone[tiab] OR mutation[tiab] OR Kir3.4[tiab])',
    'CYP11B2[tiab] AND (adrenal[tiab] OR aldosterone[tiab] OR inhibitor[tiab] OR expression[tiab])',
    'CACNA1D[tiab] AND (adrenal[tiab] OR aldosterone[tiab] OR mutation[tiab] OR calcium[tiab])',
    '(ATP1A1[tiab] OR ATP2B3[tiab] OR CLCN2[tiab]) AND (adrenal[tiab] OR aldosterone[tiab])',
    '(CTNNB1[tiab] OR "beta-catenin"[tiab] OR "WNT signaling"[tiab]) AND (adrenal[tiab] OR aldosterone[tiab])',

    # ── FARMACOS E INHIBIDORES ─────────────────────────────────────────────────
    'baxdrostat[tiab] OR lorundrostat[tiab] OR osilodrostat[tiab] OR vicadrostat[tiab] OR "LCI699"[tiab]',
    '"aldosterone synthase inhibitor"[tiab] OR "CYP11B2 inhibitor"[tiab] OR "mineralocorticoid antagonist"[tiab]',
    'finerenone[tiab] OR eplerenone[tiab] OR spironolactone[tiab] AND "primary aldosteronism"[tiab]',

    # ── INMUNOTERAPIA Y VACUNAS PARA TUMORES ──────────────────────────────────
    '("mRNA vaccine"[tiab] OR "mRNA therapy"[tiab] OR "therapeutic mRNA"[tiab]) AND (tumor[tiab] OR cancer[tiab] OR "endocrine"[tiab])',
    '("CAR-T"[tiab] OR "chimeric antigen receptor"[tiab] OR "CAR-NK"[tiab]) AND (adrenal[tiab] OR endocrine[tiab] OR tumor[tiab])',
    '("neoantigen"[tiab] OR "neoepitope"[tiab] OR "tumor-specific antigen"[tiab]) AND (vaccine[tiab] OR immunotherapy[tiab])',
    '("checkpoint inhibitor"[tiab] OR "anti-PD1"[tiab] OR "PD-L1"[tiab] OR pembrolizumab[tiab]) AND (adrenal[tiab] OR "adrenocortical"[tiab])',

    # ── ENTREGA MOLECULAR (LNP, nanopartículas, AAV) ──────────────────────────
    '("lipid nanoparticle"[tiab] OR "LNP"[tiab] OR "mRNA delivery"[tiab] OR "nanoparticle delivery"[tiab]) AND (adrenal[tiab] OR endocrine[tiab])',
    '("adrenal targeting"[tiab] OR "adrenal tropism"[tiab] OR "adrenocortical delivery"[tiab] OR "SR-BI"[tiab] OR "LDL receptor"[tiab] AND adrenal[tiab])',

    # ── DRUG REPURPOSING ──────────────────────────────────────────────────────
    '(metformin[tiab] OR atorvastatin[tiab] OR simvastatin[tiab]) AND (adrenal[tiab] OR aldosterone[tiab] OR CYP11B2[tiab])',
    '(rapamycin[tiab] OR everolimus[tiab] OR vorinostat[tiab] OR "JQ1"[tiab]) AND (adrenal[tiab] OR aldosterone[tiab])',
    '(mifepristone[tiab] OR abiraterone[tiab] OR metyrapone[tiab]) AND (adrenal[tiab] OR "adrenocortical"[tiab])',
    'DYRK1B[tiab] OR (harmine[tiab] AND adrenal[tiab]) OR "BET bromodomain"[tiab] AND adrenal[tiab]',

    # ── EDICION GENOMICA Y TERAPIA GÉNICA ────────────────────────────────────
    '(CRISPR[tiab] OR "base editing"[tiab] OR "prime editing"[tiab] OR "gene editing"[tiab]) AND (adrenal[tiab] OR endocrine[tiab])',
    '("antisense oligonucleotide"[tiab] OR "siRNA"[tiab] OR "shRNA"[tiab] OR "RNA interference"[tiab]) AND (adrenal[tiab] OR aldosterone[tiab] OR CYP11B2[tiab])',
    '("adenine base editor"[tiab] OR "ABE8e"[tiab] OR "base editor"[tiab] OR "allele-specific"[tiab]) AND (KCNJ5[tiab] OR adrenal[tiab] OR endocrine[tiab])',
    '("gene therapy"[tiab] OR "AAV"[tiab] OR "adeno-associated virus"[tiab]) AND (adrenal[tiab] OR "primary aldosteronism"[tiab] OR KCNJ5[tiab])',
    '("siRNA"[tiab] OR "small interfering RNA"[tiab]) AND (KCNJ5[tiab] OR CYP11B2[tiab] OR "aldosterone synthase"[tiab])',
    '"allele-specific" AND ("KCNJ5"[tiab] OR "G151R"[tiab] OR "primary aldosteronism"[tiab]) AND (silencing[tiab] OR knockdown[tiab] OR inhibition[tiab])',

    # ── BIOLOGÍA DEL TUMOR / MECANISMOS ──────────────────────────────────────
    '"adrenocortical"[tiab] AND ("tumor microenvironment"[tiab] OR "immune infiltration"[tiab] OR "immunosuppression"[tiab])',
    '"zona glomerulosa"[tiab] AND (aldosterone[tiab] OR CYP11B2[tiab] OR KCNJ5[tiab])',
    '"adrenocortical carcinoma"[tiab] AND (immunotherapy[tiab] OR "mTOR"[tiab] OR "mitotane"[tiab])',
    '"single cell"[tiab] AND (adrenal[tiab] OR "adrenocortical"[tiab] OR aldosterone[tiab])',
    '"somatic mutation"[tiab] AND (adrenal[tiab] OR "primary aldosteronism"[tiab] OR KCNJ5[tiab])',

    # ── DIAGNÓSTICO Y BIOMARCADORES ───────────────────────────────────────────
    '"primary aldosteronism"[tiab] AND (biomarker[tiab] OR "subtype"[tiab] OR "molecular subtype"[tiab] OR "liquid biopsy"[tiab])',
    '"adrenal vein sampling"[tiab] OR "aldosterone-to-renin ratio"[tiab] OR "ARR"[tiab] AND "primary aldosteronism"[tiab]',

    # ── ENSAYOS CLÍNICOS ──────────────────────────────────────────────────────
    '"primary aldosteronism"[tiab] AND ("clinical trial"[pt] OR "randomized controlled trial"[pt] OR "phase II"[tiab] OR "phase III"[tiab])',
    'aldosterone[tiab] AND ("clinical trial"[pt] OR randomized[tiab]) AND (inhibitor[tiab] OR treatment[tiab])',

    # ── EPITOPOS Y VACUNAS CANCER ENDOCRINO (contexto amplio) ─────────────────
    '("HLA"[tiab] OR "MHC class I"[tiab] OR "epitope prediction"[tiab]) AND (adrenal[tiab] OR endocrine[tiab] OR tumor[tiab])',
    '("tumor vaccine"[tiab] OR "cancer vaccine"[tiab] OR "personalized vaccine"[tiab]) AND ("endocrine"[tiab] OR "adrenal"[tiab] OR "hormone"[tiab])',

    # ── ALDOSTERONA Y CARDIOVASCULAR (contexto clínico) ───────────────────────
    '"mineralocorticoid receptor"[tiab] AND (antagonist[tiab] OR inhibitor[tiab]) AND ("heart failure"[tiab] OR hypertension[tiab])',
    'aldosterone[tiab] AND ("cardiovascular"[tiab] OR "renal"[tiab] OR "fibrosis"[tiab]) AND (inhibitor[tiab] OR treatment[tiab])',

    # ── BIOINFORMATICA Y ESTRUCTURAL ──────────────────────────────────────────
    '("AlphaFold"[tiab] OR "protein structure"[tiab] OR "molecular docking"[tiab]) AND (KCNJ5[tiab] OR CYP11B2[tiab] OR CACNA1D[tiab] OR adrenal[tiab])',
    '("machine learning"[tiab] OR "deep learning"[tiab] OR "artificial intelligence"[tiab]) AND (adrenal[tiab] OR aldosterone[tiab] OR "primary aldosteronism"[tiab])',
]
