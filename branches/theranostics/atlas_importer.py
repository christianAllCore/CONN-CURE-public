"""Importador: export real de HPA/GTEx -> columnas que entiende el motor.

Une dos cosas:
  - una tabla BASE de blancos (identidad + lado APA + localización), p.ej. la
    semilla de literatura `examples/literature_seed_targets.csv`;
  - una MATRIZ de expresión por tejido (descarga real de HPA/GTEx), de donde se
    rellena el lado de SEGURIDAD (adrenal normal + corazón/riñón/hígado/SNC).

Genera un CSV listo para `target_discovery.load_targets`. Los genes sin dato en
la matriz quedan en "unknown" => los safety gates los marcan AMBER (no verde).

Sobre "¿hay API para descargar?": SÍ (ver ENDPOINTS). Por defecto este módulo
NO toca la red (regla del proyecto: offline/opt-in). `fetch()` solo descarga si
pasás enable=True explícitamente. Las API keys SIEMPRE en .env, nunca aquí.
"""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Any, Optional

# --- Endpoints/APIs reales (documentación; no se llaman por defecto) ---
ENDPOINTS = {
    "hpa_normal_tissue_bulk": "https://www.proteinatlas.org/download/normal_tissue.tsv.zip",
    "hpa_subcellular_bulk": "https://www.proteinatlas.org/download/subcellular_location.tsv.zip",
    "hpa_rna_consensus_bulk": "https://www.proteinatlas.org/download/rna_tissue_consensus.tsv.zip",
    "geo_series_search": "https://www.ncbi.nlm.nih.gov/gds/?term=aldosterone+producing+adenoma+expression",
    "hpa_per_gene_json": "https://www.proteinatlas.org/{ensembl}.json",
    "gtex_api_v2": "https://gtexportal.org/api/v2/",
    "gtex_median_tpm_bulk": ("https://storage.googleapis.com/adult-gtex/bulk-gex/"
                             "v8/rna-seq/GTEx_Analysis_2017-06-05_v8_RNASeQCv1.1.9_"
                             "gene_median_tpm.gct.gz"),
    "uniprot_rest": ("https://rest.uniprot.org/uniprotkb/search"
                     "?fields=gene_names,cc_subcellular_location&format=tsv&query="),
    "chembl_rest": "https://www.ebi.ac.uk/chembl/api/data/",
    "bindingdb_download": "https://www.bindingdb.org/rwd/bind/chemsearch/marvin/SDFdownload.jsp",
}

# Umbrales TPM/nTPM -> nivel (configurables). <1 none, <10 low, <50 medium, >=50 high.
DEFAULT_THRESHOLDS = (1.0, 10.0, 50.0)

# engine_field -> substrings candidatos en los headers de la matriz (HPA/GTEx)
# Nota: "cortex" se omite a proposito en cns para no colisionar con
# "Kidney - Cortex"; GTEx nombra las regiones cerebrales como "Brain - ...".
DEFAULT_TISSUE_MAP = {
    "normal_adrenal_expression": ["adrenal"],
    "heart_expression": ["heart"],
    "kidney_expression": ["kidney"],
    "liver_expression": ["liver"],
    "cns_expression": ["brain", "cerebell"],
}

_LEVEL_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3}

TARGET_COLUMNS = [
    "target_id", "gene", "protein_name", "subcellular_location",
    "apa_expression", "normal_adrenal_expression", "heart_expression",
    "kidney_expression", "liver_expression", "cns_expression",
    "cyp11b1_related", "apa_vs_normal_log2",
    # A — validador de modalidad
    "surface_cotarget",      # ancla de superficie para dirigir delivery a un blanco intracelular
    "target_density",        # none/low/medium/high copias-por-celula (radioligando necesita alta)
    # B — Dimension 5 (Gomez-Sanchez, proteina in-situ; rompe dilucion bulk)
    "glomerulosa_protein",   # nivel proteico in-situ en zona glomerulosa (none/low/medium/high)
    "cyp11b2_pos_fraction",  # fraccion de celulas CYP11B2+ (0-1)
    "in_situ_available",     # "yes" si hay dato proteico in-situ que corrige el RNA bulk
    "notes",
]


def numeric_to_level(value: Any, thresholds: tuple[float, float, float] = DEFAULT_THRESHOLDS) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "unknown"
    lo, mid, hi = thresholds
    if v < lo:
        return "none"
    if v < mid:
        return "low"
    if v < hi:
        return "medium"
    return "high"


def _detect_column(headers: list[str], substrings: list[str]) -> Optional[str]:
    low = {h.lower(): h for h in headers}
    for sub in substrings:
        for hl, original in low.items():
            if sub.lower() in hl:
                return original
    return None


def _detect_columns(headers: list[str], substrings: list[str]) -> list[str]:
    """Todas las columnas que matchean (p.ej. varias 'Heart - ...' / 'Brain - ...')."""
    subs = [s.lower() for s in substrings]
    return [h for h in headers if any(s in h.lower() for s in subs)]


def _max_level(levels: list[str]) -> str:
    """Peor (mayor) nivel entre varias subregiones; 'unknown' si ninguno válido."""
    valid = [lv for lv in levels if lv in _LEVEL_RANK]
    if not valid:
        return "unknown"
    return max(valid, key=lambda lv: _LEVEL_RANK[lv])


def load_value_matrix(path: str | Path, gene_col: str = "Gene") -> dict[str, dict[str, Any]]:
    """Lee una matriz gen x tejido (HPA/GTEx). Devuelve {GEN_UPPER: {col: val}}."""
    matrix: dict[str, dict[str, Any]] = {}
    p = Path(path)
    with p.open("r", encoding="utf-8", newline="") as f:
        # Auto-detecta separador (GTEx .gct suele ser tab; HPA tsv = tab)
        sample = f.read(4096)
        f.seek(0)
        delim = "\t" if sample.count("\t") >= sample.count(",") else ","
        reader = csv.DictReader(f, delimiter=delim)
        headers = reader.fieldnames or []
        gcol = gene_col if gene_col in headers else _detect_column(headers, ["gene", "description", "name"])
        for raw in reader:
            gene = str(raw.get(gcol, "") or "").strip().upper()
            if not gene:
                continue
            matrix[gene] = {k: v for k, v in raw.items()}
    return matrix


def import_targets(
    base_csv: str | Path,
    expression_csv: str | Path,
    out_csv: str | Path,
    gene_col: str = "Gene",
    tissue_map: Optional[dict[str, list[str]]] = None,
    thresholds: Optional[tuple[float, float, float]] = None,
) -> dict[str, Any]:
    """Combina base (identidad+APA) + matriz (safety) -> CSV listo para el motor."""
    tissue_map = tissue_map or DEFAULT_TISSUE_MAP
    if thresholds is None:
        try:
            from .config import tpm_thresholds
            thresholds = tpm_thresholds()
        except Exception:
            thresholds = DEFAULT_THRESHOLDS
    matrix = load_value_matrix(expression_csv, gene_col=gene_col)
    sample_headers = list(next(iter(matrix.values())).keys()) if matrix else []
    cols_for_field = {
        field: _detect_columns(sample_headers, subs)
        for field, subs in tissue_map.items()
    }

    base_rows: list[dict[str, str]] = []
    with Path(base_csv).open("r", encoding="utf-8", newline="") as f:
        base_rows = [dict(r) for r in csv.DictReader(f)]

    matched = 0
    out_rows: list[dict[str, str]] = []
    for row in base_rows:
        gene = str(row.get("gene", "")).strip().upper()
        gene_data = matrix.get(gene)
        if gene_data:
            matched += 1
            for field, src_cols in cols_for_field.items():
                levels = [numeric_to_level(gene_data[c], thresholds)
                          for c in src_cols if c in gene_data]
                lvl = _max_level(levels)  # peor subregion = mas honesto p/ safety
                if lvl != "unknown":
                    row[field] = lvl
        out_rows.append(row)

    out = Path(out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for row in out_rows:
            w.writerow({c: row.get(c, "") for c in TARGET_COLUMNS})

    return {
        "out_csv": str(out),
        "genes_total": len(base_rows),
        "genes_matched": matched,
        "fields_mapped": {k: v for k, v in cols_for_field.items() if v},
    }


def fetch(url: str, dest: str | Path, enable: bool = False, timeout: int = 60) -> str:
    """Descarga opt-in (offline por defecto). Pasá enable=True para usar la red.

    Mantiene la regla del proyecto: sin red por defecto, sin credenciales en código.
    """
    if not enable:
        raise RuntimeError(
            "Descarga deshabilitada por defecto. Llamá fetch(..., enable=True) "
            "para habilitarla explícitamente. Endpoints en ENDPOINTS."
        )
    import urllib.request
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310
        dest.write_bytes(resp.read())
    return str(dest)
