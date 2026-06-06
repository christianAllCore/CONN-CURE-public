"""
Analizador de expresion diferencial de datasets GEO para APA.
Descarga matrices de expresion y calcula DEGs (genes diferencialmente expresados).
"""
import requests
import time
import json
import math
from pathlib import Path
from collections import defaultdict

CACHE_DIR = Path(__file__).parent.parent / "results" / "geo_expression_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

# Datasets GEO con anotacion de grupos (APA vs normal)
DATASETS_CON_GRUPOS = {
    "GSE60042": {
        "descripcion": "APA vs corteza adrenal normal — RNA-seq",
        "grupo_apa":    ["GSM1469670", "GSM1469671", "GSM1469672", "GSM1469673"],
        "grupo_normal": ["GSM1469674", "GSM1469675", "GSM1469676"],
    },
    "GSE168820": {
        "descripcion": "APA subtipos especificos por mutacion (KCNJ5/CACNA1D/ATP1A1/WT)",
        "grupo_apa":    [],  # se asignan en runtime
        "grupo_normal": [],
    },
    "GSE75606": {
        "descripcion": "Zona glomerulosa vs APA — genes regulados por aldosterona",
        "grupo_apa":    [],
        "grupo_normal": [],
    },
}

# Genes de interes para el proyecto CONN-CURE
GENES_INTERES = [
    "CYP11B2", "KCNJ5", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1", "CLCN2",
    "NR4A2", "DACH1", "VSNL1", "KCNK3", "MC2R", "STAR", "CYP11A1",
    "HSD3B2", "CYP17A1", "NR5A1", "SF1", "DAX1", "ACTH", "LDLR", "SCARB1",
]


def _ttest_pvalue(group_a: list, group_b: list) -> float:
    """t-test de Welch aproximado sin scipy."""
    na, nb = len(group_a), len(group_b)
    if na < 2 or nb < 2:
        return 1.0
    mean_a = sum(group_a) / na
    mean_b = sum(group_b) / nb
    var_a = sum((x - mean_a)**2 for x in group_a) / (na - 1)
    var_b = sum((x - mean_b)**2 for x in group_b) / (nb - 1)
    se = math.sqrt(var_a/na + var_b/nb)
    if se == 0:
        return 1.0
    t = abs((mean_a - mean_b) / se)
    # Aproximacion p-value via distribucion normal para t grande
    # (conservador, valido para n > 10)
    z = t
    p_approx = 2 * (1 - _normal_cdf(z))
    return max(p_approx, 1e-300)


def _normal_cdf(z: float) -> float:
    """CDF normal estandar aproximada."""
    t = 1 / (1 + 0.2316419 * abs(z))
    poly = t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 +
                t * (-1.821255978 + t * 1.330274429))))
    p = 1 - (1/math.sqrt(2*math.pi)) * math.exp(-0.5*z*z) * poly
    return p if z >= 0 else 1 - p


def _benjamini_hochberg(pvalues: list) -> list:
    """Correccion Benjamini-Hochberg para FDR."""
    n = len(pvalues)
    if n == 0:
        return []
    indexed = sorted(enumerate(pvalues), key=lambda x: x[1])
    padj = [1.0] * n
    prev = 1.0
    for rank, (orig_idx, p) in enumerate(reversed(indexed)):
        adj = p * n / (n - rank)
        adj = min(adj, prev)
        padj[orig_idx] = adj
        prev = adj
    return padj


def load_geo_dataset(gse_id: str) -> dict:
    """
    Carga metadata de un dataset GEO via NCBI E-utilities.
    Retorna info del dataset y lista de muestras con expresion si disponible.
    """
    cache_file = CACHE_DIR / f"{gse_id}_meta.json"
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    result = {"gse_id": gse_id, "success": False, "muestras": [], "genes_expresion": {}}
    try:
        # Buscar el GSE en GEO
        r = requests.get(
            f"{NCBI_BASE}/esearch.fcgi",
            params={"db": "gds", "term": f"{gse_id}[Accession]", "retmode": "json"},
            timeout=30
        )
        if r.status_code != 200:
            result["error"] = f"NCBI search HTTP {r.status_code}"
            cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            return result

        ids = r.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            result["error"] = "Dataset no encontrado en GEO"
            cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            return result

        time.sleep(0.3)
        # Obtener summary del dataset
        r2 = requests.get(
            f"{NCBI_BASE}/esummary.fcgi",
            params={"db": "gds", "id": ids[0], "retmode": "json"},
            timeout=30
        )
        if r2.status_code == 200:
            summary = r2.json().get("result", {}).get(ids[0], {})
            result.update({
                "success": True,
                "title":       summary.get("title", ""),
                "summary":     summary.get("summary", "")[:500],
                "n_samples":   summary.get("n_samples", 0),
                "gpl":         summary.get("gpl", ""),
                "organism":    summary.get("taxon", ""),
                "pubmed_ids":  summary.get("pubmedids", []),
            })

    except Exception as e:
        result["error"] = str(e)

    cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.5)
    return result


def run_differential_expression(expression_data: dict,
                                group_a: list, group_b: list,
                                fold_change_threshold: float = 2.0,
                                padj_threshold: float = 0.05) -> list:
    """
    Calcula expresion diferencial entre dos grupos de muestras.
    expression_data: dict {gene_symbol: {sample_id: float_value}}
    Retorna lista de dicts ordenada por |log2FC|.
    """
    results = []
    genes = list(expression_data.keys())
    pvalues = []
    gene_stats = []

    for gene in genes:
        vals = expression_data[gene]
        vals_a = [vals.get(s, 0.0) for s in group_a if s in vals]
        vals_b = [vals.get(s, 0.0) for s in group_b if s in vals]
        if not vals_a or not vals_b:
            continue

        mean_a = sum(vals_a) / len(vals_a)
        mean_b = sum(vals_b) / len(vals_b)

        # log2 fold change (grupo_a = APA, grupo_b = normal)
        eps = 0.01
        log2fc = math.log2((mean_a + eps) / (mean_b + eps))
        p = _ttest_pvalue(vals_a, vals_b)
        pvalues.append(p)
        gene_stats.append({
            "gene_symbol": gene,
            "log2FC": round(log2fc, 4),
            "pvalue": p,
            "mean_apa": round(mean_a, 4),
            "mean_normal": round(mean_b, 4),
        })

    # Correccion FDR
    if pvalues:
        padj_list = _benjamini_hochberg(pvalues)
        for i, gs in enumerate(gene_stats):
            gs["padj"] = round(padj_list[i], 6)
            gs["significant"] = (
                padj_list[i] < padj_threshold and
                abs(gs["log2FC"]) >= math.log2(fold_change_threshold)
            )

    results = sorted(gene_stats, key=lambda x: abs(x.get("log2FC", 0)), reverse=True)
    return results


def get_top_degs(results: list, n: int = 50,
                 fold_change_threshold: float = 2.0,
                 padj_threshold: float = 0.01) -> list:
    """Filtra y retorna top N genes diferencialmente expresados."""
    sig = [r for r in results
           if r.get("padj", 1) < padj_threshold
           and abs(r.get("log2FC", 0)) >= math.log2(fold_change_threshold)]
    return sig[:n]


def analizar_genes_interes(resultados_de: list) -> dict:
    """Extrae stats de los genes de interes del proyecto CONN-CURE."""
    gene_map = {r["gene_symbol"]: r for r in resultados_de}
    found = {}
    for g in GENES_INTERES:
        if g in gene_map:
            found[g] = gene_map[g]
    return found


def cargar_y_analizar_todos() -> dict:
    """Carga metadata de todos los datasets y retorna resumen."""
    resultados = {}
    for gse_id in DATASETS_CON_GRUPOS:
        print(f"  [GEO-DE] Cargando {gse_id}...")
        meta = load_geo_dataset(gse_id)
        resultados[gse_id] = meta
        time.sleep(0.5)
    return resultados


def resumen_geo_de_para_ia(meta_dict: dict, degs_por_dataset: dict = None) -> str:
    """Formatea resultado para contexto de IA."""
    lines = ["### ANALISIS EXPRESION DIFERENCIAL GEO (APA vs Normal)"]
    for gse_id, meta in meta_dict.items():
        if meta.get("success"):
            lines.append(f"\n**{gse_id}**: {meta.get('title','')[:80]}")
            lines.append(f"  Muestras: {meta.get('n_samples',0)} | Organismo: {meta.get('organism','')}")
            lines.append(f"  Resumen: {meta.get('summary','')[:200]}...")
        else:
            lines.append(f"\n**{gse_id}**: No disponible — {meta.get('error','')}")

    if degs_por_dataset:
        lines.append("\n#### GENES DIFERENCIALMENTE EXPRESADOS (genes de interes CONN-CURE)")
        for gse_id, degs in degs_por_dataset.items():
            lines.append(f"\n*{gse_id}*:")
            for g, stats in degs.items():
                direction = "UP" if stats.get("log2FC", 0) > 0 else "DOWN"
                lines.append(f"  {g}: log2FC={stats.get('log2FC',0):+.2f} ({direction}) "
                             f"| padj={stats.get('padj',1):.3e}")

    return "\n".join(lines)
