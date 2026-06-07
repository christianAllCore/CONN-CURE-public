"""fetch_hpa.py — Human Protein Atlas -> import + report (opt-in).

HPA aporta dos cosas que GTEx bulk no:
  - LOCALIZACIÓN SUBCELULAR real (mejora el filtro surfaceome),
  - niveles de PROTEÍNA (IHC) en tejido normal, ya en vocabulario
    Not detected/Low/Medium/High (no hace falta umbral).

Uso:
    python -m branches.theranostics.fetch_hpa             # descarga si falta
    python -m branches.theranostics.fetch_hpa --no-download

Descarga `normal_tissue.tsv.zip` (~30MB) y `subcellular_location.tsv.zip`,
se queda con los genes de la semilla, escribe `examples/real_targets.csv` y
regenera la cartera. Ejecutar el script = consentimiento de red (opt-in).
"""
from __future__ import annotations
import csv
import sys
import zipfile
from pathlib import Path
from typing import Iterable, Optional

from .atlas_importer import ENDPOINTS, fetch, TARGET_COLUMNS, _max_level
from .report import analyze, write_reports

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
DATA = HERE / "data"
SEED_TARGETS = EXAMPLES / "literature_seed_targets.csv"
SEED_LIGANDS = EXAMPLES / "literature_seed_ligands.csv"
REAL_TARGETS = EXAMPLES / "real_targets.csv"
NORMAL_ZIP = DATA / "hpa_normal_tissue.tsv.zip"
SUBLOC_ZIP = DATA / "hpa_subcellular_location.tsv.zip"

LEVEL_MAP = {"not detected": "none", "low": "low", "medium": "medium", "high": "high"}
HPA_TISSUE_MAP = {
    "normal_adrenal_expression": ["adrenal"],
    "heart_expression": ["heart"],
    "kidney_expression": ["kidney"],
    "liver_expression": ["liver"],
    "cns_expression": ["cerebr", "cerebell", "hippocamp", "brain", "caudate"],
}


def _rows_from_zip(zip_path: str | Path) -> Iterable[dict]:
    with zipfile.ZipFile(zip_path) as z:
        name = next((n for n in z.namelist() if n.lower().endswith(".tsv")), z.namelist()[0])
        with z.open(name) as fh:
            text = (line.decode("utf-8", "replace") for line in fh)
            yield from csv.DictReader(text, delimiter="\t")


def parse_hpa_normal(zip_path: str | Path, genes: set[str]) -> dict[str, dict[str, str]]:
    """{GENE: {engine_field: level}} tomando el MAX entre tejidos/cell types."""
    want = {g.upper() for g in genes}
    out: dict[str, dict[str, str]] = {g: {} for g in want}
    for row in _rows_from_zip(zip_path):
        gene = str(row.get("Gene name", "") or "").strip().upper()
        if gene not in want:
            continue
        tissue = str(row.get("Tissue", "") or "").strip().lower()
        lvl = LEVEL_MAP.get(str(row.get("Level", "") or "").strip().lower())
        if not lvl:
            continue
        for field, subs in HPA_TISSUE_MAP.items():
            if any(s in tissue for s in subs):
                cur = out[gene].get(field)
                out[gene][field] = _max_level([cur, lvl]) if cur else lvl
    return out


def parse_hpa_subcellular(zip_path: str | Path, genes: set[str]) -> dict[str, str]:
    """{GENE: 'Main location'} desde subcellular_location.tsv."""
    want = {g.upper() for g in genes}
    out: dict[str, str] = {}
    for row in _rows_from_zip(zip_path):
        gene = str(row.get("Gene name", "") or "").strip().upper()
        if gene not in want:
            continue
        loc = str(row.get("Main location", "") or "").strip()
        if loc:
            out[gene] = loc
    return out


def build_real_targets(seed_csv: str | Path, normal_map: dict, subloc_map: dict,
                       out_csv: str | Path) -> int:
    with Path(seed_csv).open(encoding="utf-8", newline="") as f:
        base = [dict(r) for r in csv.DictReader(f)]
    matched = 0
    for row in base:
        g = str(row.get("gene", "")).strip().upper()
        if g in normal_map and normal_map[g]:
            matched += 1
            for field, lvl in normal_map[g].items():
                row[field] = lvl
        if subloc_map.get(g):
            row["subcellular_location"] = subloc_map[g]
    out = Path(out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for row in base:
            w.writerow({c: row.get(c, "") for c in TARGET_COLUMNS})
    return matched


def seed_genes(path: str | Path = SEED_TARGETS) -> set[str]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        return {str(r.get("gene", "")).strip().upper()
                for r in csv.DictReader(f) if r.get("gene")}


def _download(download: bool) -> bool:
    DATA.mkdir(parents=True, exist_ok=True)
    targets = [(ENDPOINTS["hpa_normal_tissue_bulk"], NORMAL_ZIP),
               (ENDPOINTS["hpa_subcellular_bulk"], SUBLOC_ZIP)]
    for url, dest in targets:
        if dest.exists():
            continue
        if not download:
            print(f"[fetch_hpa] Falta {dest} y --no-download activo.")
            return False
        print(f"[fetch_hpa] Descargando:\n  {url}")
        try:
            fetch(url, dest, enable=True, timeout=180)
        except Exception as exc:
            print(f"[fetch_hpa] No se pudo descargar {url}: {exc}\n"
                  f"  Bajalo manual a {dest}")
            return False
    return True


def main(download: bool = True) -> int:
    print("[fetch_hpa] NOTA: a 2026-06 HPA reorganizó sus descargas masivas y\n"
          "  normal_tissue.tsv.zip / subcellular_location.tsv.zip dan 404, y su\n"
          "  API por gen trae subcelular vacío para varios receptores.\n"
          "  Para subcelular real usá:  python -m branches.theranostics.fetch_uniprot\n"
          "  Para tejido/seguridad real usá:  python -m branches.theranostics.fetch_gtex\n"
          "  Intentando HPA igualmente por si restauran las URLs...")
    if not _download(download):
        print("[fetch_hpa] HPA bulk no disponible. Usá fetch_uniprot + fetch_gtex.")
        return 1
    genes = seed_genes()
    normal = parse_hpa_normal(NORMAL_ZIP, genes)
    subloc = parse_hpa_subcellular(SUBLOC_ZIP, genes)
    n = build_real_targets(SEED_TARGETS, normal, subloc, REAL_TARGETS)
    print(f"[fetch_hpa] HPA aplicado: {n}/{len(genes)} genes con tejido normal; "
          f"{len(subloc)} con localización subcelular.")
    paths = write_reports(analyze(REAL_TARGETS, SEED_LIGANDS))
    print(f"[fetch_hpa] Cartera con datos HPA:\n  {paths['csv']}")
    print("[fetch_hpa] OK. En la GUI: 'Actualizar mapa' (usa real_targets.csv).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(download="--no-download" not in sys.argv))
