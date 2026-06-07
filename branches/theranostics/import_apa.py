"""import_apa.py — carga expresión APA-vs-normal REAL al lado de enriquecimiento.

GTEx/HPA dan tejido NORMAL (lado seguridad). El lado "enriquecido en APA" hoy
viene de literatura. Este módulo cierra ese hueco: tomás un dataset APA-vs-normal
(curado por vos desde GEO/ArrayExpress) en el formato de
`examples/apa_expression_template.csv` y actualiza la columna `apa_expression`
de los blancos. Así el score deja de depender de literatura para el lado APA.

Uso:
  python -m branches.theranostics.import_apa mi_apa.csv
  python -m branches.theranostics.import_apa --geo GSE123456   # baja series matrix (opt-in)

El formato esperado: columnas `gene` y (`apa_expression` nivel) o (`apa_tpm` num).
Construir un dataset APA-vs-normal desde un series_matrix de GEO es específico de
cada estudio (anotación de plataforma + grupos de muestra), así que ese paso es
curación manual; aquí proveemos la descarga y el importador del CSV ya curado.
"""
from __future__ import annotations
import csv
import sys
from pathlib import Path
from typing import Optional

from .atlas_importer import TARGET_COLUMNS, numeric_to_level
from .config import tpm_thresholds
from .report import analyze, write_reports

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
DATA = HERE / "data"
SEED_TARGETS = EXAMPLES / "literature_seed_targets.csv"
SEED_LIGANDS = EXAMPLES / "literature_seed_ligands.csv"
REAL_TARGETS = EXAMPLES / "real_targets.csv"

# Dónde buscar datasets APA-vs-normal (metadata-only; no auto-descarga masiva).
GEO_GUIDANCE = {
    "geo_search": "https://www.ncbi.nlm.nih.gov/gds/?term=aldosterone+producing+adenoma",
    "arrayexpress_search": "https://www.ebi.ac.uk/biostudies/arrayexpress/studies?query=aldosterone-producing+adenoma",
    "note": ("Bajá un estudio APA vs adrenal normal, curá una tabla gene+nivel "
             "(o gene+apa_tpm) con el formato de apa_expression_template.csv, y "
             "pasala a import_apa()."),
}


def load_apa_levels(apa_csv: str | Path) -> dict[str, str]:
    """{GENE: nivel}. Usa apa_expression si está; si no, convierte apa_tpm."""
    thr = tpm_thresholds()
    out: dict[str, str] = {}
    with Path(apa_csv).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            gene = str(row.get("gene", "") or "").strip().upper()
            if not gene:
                continue
            level = str(row.get("apa_expression", "") or "").strip().lower()
            if level in {"none", "low", "medium", "high"}:
                out[gene] = level
            elif str(row.get("apa_tpm", "") or "").strip():
                lvl = numeric_to_level(row["apa_tpm"], thr)
                if lvl != "unknown":
                    out[gene] = lvl
    return out


def import_apa(apa_csv: str | Path,
               base_csv: Optional[str | Path] = None,
               out_csv: str | Path = REAL_TARGETS) -> dict:
    """Actualiza apa_expression sobre la base (real_targets.csv si existe, si no semilla)."""
    base = Path(base_csv) if base_csv else (REAL_TARGETS if REAL_TARGETS.exists() else SEED_TARGETS)
    with base.open(encoding="utf-8", newline="") as f:
        rows = [dict(r) for r in csv.DictReader(f)]
    apa = load_apa_levels(apa_csv)
    updated = 0
    for row in rows:
        g = str(row.get("gene", "")).strip().upper()
        if g in apa:
            row["apa_expression"] = apa[g]
            updated += 1
    out = Path(out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({c: row.get(c, "") for c in TARGET_COLUMNS})
    return {"out_csv": str(out), "base": str(base),
            "genes_in_apa": len(apa), "rows_updated": updated}


def fetch_geo_series_matrix(gse: str, dest: Optional[str | Path] = None,
                            enable: bool = False, timeout: int = 120) -> str:
    """Descarga opt-in del series_matrix de un GSE (patrón estable de GEO FTP).

    Solo descarga el archivo crudo; convertirlo a APA-vs-normal es curación
    específica del estudio (plataforma + grupos de muestra).
    """
    gse = gse.strip().upper()
    stub = gse[:-3] + "nnn" if len(gse) > 3 else gse
    url = (f"https://ftp.ncbi.nlm.nih.gov/geo/series/{stub}/{gse}/matrix/"
           f"{gse}_series_matrix.txt.gz")
    dest = Path(dest) if dest else (DATA / f"{gse}_series_matrix.txt.gz")
    if not enable:
        raise RuntimeError(f"Descarga opt-in. URL: {url}\n"
                           f"Llamá fetch_geo_series_matrix('{gse}', enable=True).")
    import urllib.request
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310
        dest.write_bytes(resp.read())
    return str(dest)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__)
        print("GEO:", GEO_GUIDANCE["geo_search"])
        return 0
    if argv[0] == "--geo" and len(argv) > 1:
        try:
            path = fetch_geo_series_matrix(argv[1], enable=True)
            print(f"[import_apa] series_matrix bajado: {path}\n"
                  "  Curá una tabla gene+nivel (template) y corré import_apa con ella.")
            return 0
        except Exception as exc:
            print(f"[import_apa] {exc}")
            return 1
    apa_csv = argv[0]
    rep = import_apa(apa_csv)
    print(f"[import_apa] {rep['rows_updated']} blancos actualizados desde {apa_csv} "
          f"(base: {Path(rep['base']).name}).")
    paths = write_reports(analyze(REAL_TARGETS, SEED_LIGANDS))
    print(f"[import_apa] Cartera regenerada:\n  {paths['csv']}")
    print("[import_apa] OK. En la GUI: 'Actualizar mapa'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
