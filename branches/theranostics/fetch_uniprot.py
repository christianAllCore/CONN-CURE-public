"""fetch_uniprot.py — localización subcelular real (UniProt REST) -> surfaceome.

Paso 1 del flujo de datos reales. HPA reorganizó sus descargas masivas (los
.tsv.zip dan 404) y su API de subcelular viene vacía para varios receptores;
UniProt es la fuente autoritativa de localización subcelular y tiene REST
estable sin key. Este módulo consulta UniProt para cada gen de la base, extrae
la localización principal y actualiza `subcellular_location` (mejora el filtro
surfaceome). El lado de tejido/seguridad lo cubre GTEx (fetch_gtex).

Uso:
    python -m branches.theranostics.fetch_uniprot
    python -m branches.theranostics.fetch_uniprot --no-download   # no toca red

Ejecutar = consentimiento de red (opt-in). Base: real_targets.csv si existe
(combina con GTEx), si no la semilla. Regenera la cartera al final.
"""
from __future__ import annotations
import csv
import gzip
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

from .atlas_importer import TARGET_COLUMNS
from .report import analyze, write_reports

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
SEED_TARGETS = EXAMPLES / "literature_seed_targets.csv"
SEED_LIGANDS = EXAMPLES / "literature_seed_ligands.csv"
REAL_TARGETS = EXAMPLES / "real_targets.csv"

UNIPROT_URL = "https://rest.uniprot.org/uniprotkb/search"

# Cache local gen->localizacion: hace los gates online REANUDABLES y rapidos en re-run
# (no re-consulta UniProt por gen ya visto). Regenerable -> gitignored.
_CACHE_FILE = HERE / "data" / "uniprot_subcellular_cache.json"
_cache: Optional[dict] = None


def _load_cache() -> dict:
    global _cache
    if _cache is None:
        try:
            _cache = json.loads(_CACHE_FILE.read_text(encoding="utf-8")) \
                if _CACHE_FILE.exists() else {}
        except Exception:  # noqa: BLE001 - cache corrupto -> vacio
            _cache = {}
    return _cache


def _save_cache() -> None:
    try:
        _CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _CACHE_FILE.write_text(json.dumps(_cache, ensure_ascii=False, indent=0),
                               encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def clean_subcellular(raw: str) -> str:
    """'SUBCELLULAR LOCATION: Cell membrane {ECO...}; ...' -> 'Cell membrane'."""
    s = str(raw or "")
    s = s.replace("SUBCELLULAR LOCATION:", "")
    s = re.sub(r"\{[^}]*\}", "", s)          # quita {ECO:...}
    s = re.sub(r"\[[^\]]*\]:", "", s)        # quita '[Isoform X]:'
    first = re.split(r"[;.]", s)[0].strip()
    return first


def cached_subcellular(gene: str) -> Optional[str]:
    """Localización SOLO desde el cache local (sin red). None si no está cacheada.
    Permite que los gates offline reutilicen dato real ya consultado (reproducible)."""
    return _load_cache().get(str(gene).strip().upper())


def fetch_subcellular(gene: str, timeout: int = 30, use_cache: bool = True) -> str:
    g = str(gene).strip().upper()
    cache = _load_cache()
    if use_cache and g in cache:
        return cache[g]
    q = (f"gene_exact:{g} AND organism_id:9606 AND reviewed:true")
    url = (f"{UNIPROT_URL}?query={urllib.parse.quote(q)}"
           f"&fields=gene_names,cc_subcellular_location&format=tsv&size=1")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=timeout).read()  # red: excepcion NO se cachea
    try:
        raw = gzip.decompress(raw)
    except Exception:
        pass
    text = raw.decode("utf-8", "replace").splitlines()
    loc = ""
    if len(text) >= 2:
        parts = text[1].split("\t")
        loc = clean_subcellular(parts[1]) if len(parts) > 1 else ""
    if use_cache:  # solo se cachea una respuesta exitosa (incl. "" = sin dato real)
        cache[g] = loc
        _save_cache()
    return loc


def import_subcellular(base_csv: str | Path, out_csv: str | Path,
                       locations: dict[str, str]) -> int:
    with Path(base_csv).open(encoding="utf-8", newline="") as f:
        rows = [dict(r) for r in csv.DictReader(f)]
    updated = 0
    for row in rows:
        g = str(row.get("gene", "")).strip().upper()
        loc = locations.get(g)
        if loc:
            row["subcellular_location"] = loc
            updated += 1
    out = Path(out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({c: row.get(c, "") for c in TARGET_COLUMNS})
    return updated


def seed_genes(path: str | Path = SEED_TARGETS) -> list[str]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        return [str(r.get("gene", "")).strip().upper()
                for r in csv.DictReader(f) if r.get("gene")]


def main(download: bool = True) -> int:
    base = REAL_TARGETS if REAL_TARGETS.exists() else SEED_TARGETS
    if not download:
        print("[fetch_uniprot] --no-download: nada que hacer sin red.")
        return 0
    genes = seed_genes(base if base.exists() else SEED_TARGETS)
    locations: dict[str, str] = {}
    for g in genes:
        try:
            loc = fetch_subcellular(g)
            if loc:
                locations[g] = loc
                print(f"  {g:10} -> {loc}")
            else:
                print(f"  {g:10} -> (sin dato)")
        except Exception as exc:
            print(f"  {g:10} -> ERROR {type(exc).__name__}: {exc}")
        time.sleep(0.3)  # cortesía con la API
    n = import_subcellular(base, REAL_TARGETS, locations)
    print(f"[fetch_uniprot] subcelular actualizado en {n} blancos -> {REAL_TARGETS.name}")
    paths = write_reports(analyze(REAL_TARGETS, SEED_LIGANDS))
    print(f"[fetch_uniprot] Cartera regenerada:\n  {paths['csv']}")
    print("[fetch_uniprot] OK. En la GUI: 'Actualizar mapa'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(download="--no-download" not in sys.argv))
