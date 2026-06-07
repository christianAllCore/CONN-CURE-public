"""fetch_gtex.py — descarga GTEx + import + report en UN comando (opt-in).

Uso:
    python -m branches.theranostics.fetch_gtex            # descarga si falta
    python -m branches.theranostics.fetch_gtex --no-download   # usa archivo local

Qué hace:
  1) baja la matriz de TPM medianos de GTEx v8 (~50MB .gct.gz) a data/,
  2) la parsea quedándose SOLO con los genes de la semilla (archivo chico),
  3) la importa al motor (rellena el lado de seguridad: adrenal/órganos vitales),
  4) regenera la cartera teranóstica con datos reales.

Ejecutar este script ES tu consentimiento explícito para usar la red (la regla
del proyecto deja la descarga opt-in; aquí pasamos enable=True a propósito).
Si ya existe el .gct.gz local, no lo vuelve a bajar. Sin credenciales: GTEx es
público. Tras correrlo, "Actualizar mapa" usa automáticamente real_targets.csv.
"""
from __future__ import annotations
import csv
import gzip
import sys
from pathlib import Path
from typing import Iterable, Optional

from .atlas_importer import ENDPOINTS, fetch, import_targets
from .report import analyze, write_reports

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
DATA = HERE / "data"
SEED_TARGETS = EXAMPLES / "literature_seed_targets.csv"
SEED_LIGANDS = EXAMPLES / "literature_seed_ligands.csv"
REAL_TARGETS = EXAMPLES / "real_targets.csv"
GTEX_GZ = DATA / "gtex_gene_median_tpm.gct.gz"
MATRIX_TSV = DATA / "gtex_matrix_seed.tsv"


def seed_genes(path: str | Path = SEED_TARGETS) -> set[str]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        return {str(r.get("gene", "")).strip().upper()
                for r in csv.DictReader(f) if r.get("gene")}


def parse_gct(lines: Iterable[str],
              genes: Optional[set[str]] = None) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """Parsea un .gct GTEx en streaming.

    Formato GCT: linea 1 '#1.2', linea 2 'nrows<TAB>ncols', linea 3 header
    (Name, Description, <tejidos...>), luego filas. Usa Description (símbolo)
    como gen. Devuelve (tejidos, [(simbolo, [valores...])]) filtrando por `genes`.
    """
    it = iter(lines)
    first = next(it, "")
    if first.startswith("#"):
        next(it, "")            # dims
        header = next(it, "")
    else:
        header = first
    cols = header.rstrip("\n").split("\t")
    tissues = cols[2:]
    want = {g.upper() for g in genes} if genes else None
    rows: list[tuple[str, list[str]]] = []
    for line in it:
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 3:
            continue
        symbol = parts[1].strip().upper()
        if want is not None and symbol not in want:
            continue
        rows.append((symbol, parts[2:]))
    return tissues, rows


def gct_to_matrix(gct_path: str | Path, out_tsv: str | Path,
                  genes: Optional[set[str]] = None) -> tuple[Path, int]:
    p = Path(gct_path)
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", encoding="utf-8", errors="replace") as f:  # type: ignore[call-overload]
        tissues, rows = parse_gct(f, genes)
    out = Path(out_tsv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("Gene\t" + "\t".join(tissues) + "\n")
        for sym, vals in rows:
            f.write(sym + "\t" + "\t".join(vals) + "\n")
    return out, len(rows)


def main(download: bool = True) -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    if download and not GTEX_GZ.exists():
        url = ENDPOINTS["gtex_median_tpm_bulk"]
        print(f"[fetch_gtex] Descargando GTEx v8 (~50MB):\n  {url}")
        try:
            fetch(url, GTEX_GZ, enable=True)
        except Exception as exc:  # red bloqueada / offline
            print(f"[fetch_gtex] No se pudo descargar: {exc}\n"
                  f"  Descargalo manual desde el URL de arriba y guardalo en:\n  {GTEX_GZ}")
            return 1
    if not GTEX_GZ.exists():
        print(f"[fetch_gtex] Falta {GTEX_GZ} (corré sin --no-download o bajalo manual).")
        return 1

    genes = seed_genes()
    _, n = gct_to_matrix(GTEX_GZ, MATRIX_TSV, genes)
    print(f"[fetch_gtex] Matriz GTEx (semilla): {n}/{len(genes)} genes encontrados.")
    if n == 0:
        print("[fetch_gtex] 0 genes; revisá el formato del .gct. Abortando.")
        return 1

    rep = import_targets(SEED_TARGETS, MATRIX_TSV, REAL_TARGETS, gene_col="Gene")
    print(f"[fetch_gtex] Importado -> {rep['out_csv']} "
          f"({rep['genes_matched']}/{rep['genes_total']} con datos GTEx).")
    paths = write_reports(analyze(REAL_TARGETS, SEED_LIGANDS))
    print(f"[fetch_gtex] Cartera con datos reales:\n  {paths['csv']}")
    print("[fetch_gtex] OK. En la GUI: 'Actualizar mapa' (ya usa real_targets.csv).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(download="--no-download" not in sys.argv))
