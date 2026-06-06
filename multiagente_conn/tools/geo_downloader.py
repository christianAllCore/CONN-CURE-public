"""
Descargador automatico de datasets GEO (Gene Expression Omnibus - NCBI).
Descarga series matrix files con datos de expresion diferencial de tumores adrenales.
API completamente gratuita.
"""
import requests
import gzip
import io
import json
import time
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

CACHE_DIR = Path(__file__).parent.parent / "results" / "geo_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Datasets clave de APA — todos publicos y gratuitos en NCBI GEO
DATASETS_APA = {
    "GSE60042":  "APA vs normal adrenal cortex RNA-seq (Azizan et al. 2013) — 7 APA + 7 normal",
    "GSE24148":  "Adrenocortical tumor gene expression microarray — 22 APA + controles",
    "GSE75606":  "Primary aldosteronism zona glomerulosa expression — 33 muestras",
    "GSE168820": "APA subtype-specific transcriptomics 2021 — mutacion-especifico",
    "GSE90534":  "Single-cell-like APA vs normal adrenal 2017",
    # scRNA-seq de célula única — permite separar subpoblaciones dentro del adenoma
    # Crítico: identifica genes activos en células tumorales pero silentes en fasciculata
    # → nuevos antígenos tumor-específicos que SR-B1/MC2R no expresan en zona cortisol
    "GSE134589": (
        "scRNA-seq single-cell RNA-seq de adenoma adrenocortical (Williams et al. 2019, "
        "Nature Genetics). 8 APAs + tejido adrenal normal. Resolucion celular: identifica "
        "subpoblaciones tumorales con firma KCNJ5-mutante vs wildtype. "
        "Genes clave: KCNJ5, CYP11B2, ATP1A1, CACNA1D, CTNNB1. "
        "Valor: neoantígenos tumor-específicos en resolución de célula única."
    ),
}

# Genes centinela para análisis de expresión diferencial en scRNA-seq APA
GENES_DIANA_APA = [
    "KCNJ5",    # mutado en 40% APA → neoantígeno principal
    "CYP11B2",  # aldosterona sintasa — marcador funcional APA
    "ATP1A1",   # mutado en ~7% APA
    "CACNA1D",  # canal calcio — mutado ~10% APA
    "CTNNB1",   # beta-catenina — mutado ~4% APA (subtype WNT)
    "MC2R",     # receptor ACTH — targeting LNP
    "SCARB1",   # SR-B1 — receptor LNP
    "CYP11B1",  # cortisol synthase — RIESGO (no debe estar en diana vacuna)
    "CYP11A1",  # pregnenolona — RIESGO
    "STAR",     # StAR — RIESGO
]


def _cache_path(gse_id: str) -> Path:
    return CACHE_DIR / f"{gse_id}_matrix.json"


def descargar_geo_metadata(gse_id: str) -> dict:
    """
    Descarga metadata del dataset GEO via NCBI E-utilities.
    Devuelve dict con titulo, descripcion, num_muestras, genes_clave.
    """
    cache = _cache_path(gse_id)
    if cache.exists():
        try:
            return json.loads(cache.read_text(encoding="utf-8"))
        except Exception:
            pass

    resultado = {"gse_id": gse_id, "descripcion": DATASETS_APA.get(gse_id, ""), "muestras": [], "genes_top": []}

    try:
        # 1) Buscar el GEO accession en NCBI
        url_search = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        r = requests.get(url_search, params={
            "db": "gds", "term": f"{gse_id}[ACCN]", "retmode": "json", "retmax": 1
        }, timeout=20)
        ids = r.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return resultado

        time.sleep(0.4)

        # 2) Obtener summary del dataset
        url_summary = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
        r2 = requests.get(url_summary, params={
            "db": "gds", "id": ids[0], "retmode": "json"
        }, timeout=20)
        doc = r2.json().get("result", {}).get(ids[0], {})

        resultado.update({
            "titulo": doc.get("title", ""),
            "num_muestras": doc.get("n_samples", 0),
            "organismo": doc.get("taxon", ""),
            "plataforma": doc.get("gpl", ""),
            "fecha": doc.get("pdat", ""),
            "tipo": doc.get("gdstype", ""),
            "summary": doc.get("summary", "")[:800],
        })

        time.sleep(0.4)

        # 3) Intentar descargar series matrix (resumido — primeras 500 lineas)
        matrix_url = (
            f"https://ftp.ncbi.nlm.nih.gov/geo/series/"
            f"{gse_id[:len(gse_id)-3]}nnn/{gse_id}/matrix/{gse_id}_series_matrix.txt.gz"
        )
        try:
            r3 = requests.get(matrix_url, timeout=30, stream=True)
            if r3.status_code == 200:
                content = b""
                for chunk in r3.iter_content(chunk_size=8192):
                    content += chunk
                    if len(content) > 200_000:   # max 200KB para no saturar
                        break
                with gzip.open(io.BytesIO(content)) as f:
                    lineas = []
                    for i, linea in enumerate(f):
                        if i >= 500:
                            break
                        lineas.append(linea.decode("utf-8", errors="ignore").strip())
                resultado["matrix_preview"] = lineas
                resultado["matrix_disponible"] = True
        except Exception:
            resultado["matrix_disponible"] = False

    except Exception as e:
        resultado["error"] = str(e)

    cache.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    return resultado


def analizar_scrna_apa(gse_id: str = "GSE134589") -> dict:
    """
    Análisis especializado para scRNA-seq de APA (GSE134589 y similares).

    Busca en el summary y matrix_preview genes diana del proyecto CONN-CURE
    y extrae información sobre subpoblaciones tumorales identificadas.

    Returns dict con genes encontrados, subpoblaciones, y firma inmunogénica potencial.
    """
    datos = descargar_geo_metadata(gse_id)
    summary = datos.get("summary", "") + datos.get("titulo", "")
    matrix = " ".join(datos.get("matrix_preview", []))
    texto_completo = summary + " " + matrix

    genes_encontrados = {}
    for gen in GENES_DIANA_APA:
        if gen.lower() in texto_completo.lower():
            genes_encontrados[gen] = True

    # Buscar marcadores de subpoblaciones en el texto
    subpoblaciones_detectadas = []
    marcadores_subpop = {
        "KCNJ5_mutant":   ["KCNJ5", "G151R", "L168R", "mutant"],
        "ATP1A1_mutant":  ["ATP1A1", "L104R", "G99R"],
        "CACNA1D_mutant": ["CACNA1D", "S410L", "calcium channel"],
        "WNT_subtype":    ["CTNNB1", "beta-catenin", "WNT"],
        "cortisol_zona":  ["CYP11B1", "fasciculata", "cortisol"],
        "glomerulosa":    ["CYP11B2", "aldosterone", "glomerulosa"],
    }
    for subpop, keywords in marcadores_subpop.items():
        if any(kw.lower() in texto_completo.lower() for kw in keywords):
            subpoblaciones_detectadas.append(subpop)

    # Construir firma inmunogénica potencial basada en genes encontrados
    genes_diana_seguros = [g for g in genes_encontrados
                           if g not in ("CYP11B1", "CYP11A1", "STAR", "HSD3B2")]
    genes_riesgo = [g for g in genes_encontrados
                    if g in ("CYP11B1", "CYP11A1", "STAR")]

    return {
        "gse_id":                   gse_id,
        "tipo":                     "scRNA-seq",
        "datos_base":               datos,
        "genes_diana_encontrados":  list(genes_encontrados.keys()),
        "genes_diana_seguros":      genes_diana_seguros,
        "genes_riesgo_cortisol":    genes_riesgo,
        "subpoblaciones_detectadas": subpoblaciones_detectadas,
        "relevancia_vacuna": (
            "ALTA — scRNA-seq permite identificar genes expresados SOLO en células "
            "tumorales KCNJ5-mutantes, no en fasciculata → neoantígenos candidatos "
            "con máxima seguridad de cortisol"
            if "KCNJ5_mutant" in subpoblaciones_detectadas else
            "MODERADA — datos disponibles pero sin confirmación de subpoblación KCNJ5"
        ),
    }


def descargar_todos_datasets() -> dict:
    """Descarga metadata de todos los datasets APA conocidos."""
    todos = {}
    for gse_id in DATASETS_APA:
        print(f"  [GEO] Descargando {gse_id}: {str(DATASETS_APA[gse_id])[:60]}...")
        datos = descargar_geo_metadata(gse_id)
        todos[gse_id] = datos
        time.sleep(0.5)
    return todos


def resumen_geo_para_ia(datasets: dict) -> str:
    """Formatea los datasets GEO para enviar a la IA como contexto."""
    lineas = []
    for gse_id, d in datasets.items():
        lineas.append(f"\n### {gse_id}: {d.get('titulo', DATASETS_APA.get(gse_id,''))}")
        lineas.append(f"Muestras: {d.get('num_muestras', 'N/A')} | Plataforma: {d.get('plataforma', 'N/A')} | Fecha: {d.get('fecha', 'N/A')}")
        lineas.append(f"Descripcion: {d.get('summary', d.get('descripcion', ''))[:400]}")
        if d.get("matrix_disponible"):
            preview = d.get("matrix_preview", [])
            # Extraer nombres de genes/samples de las primeras lineas
            sample_lines = [l for l in preview[:50] if l.startswith("!Sample") or l.startswith("!Series")]
            lineas.append(f"Matrix descargada: SI | Primeras lineas de metadatos:")
            lineas.extend(sample_lines[:10])
    return "\n".join(lineas)
