"""fetch_hpa.py — Human Protein Atlas -> cross-check/import + report (opt-in).

Uso principal actual:
    python -m branches.theranostics.fetch_hpa

A 2026-06, el flujo por defecto usa la API por gen de HPA como cross-check
conservador:
  - LOCALIZACIÓN SUBCELULAR (scml/scl; inmunofluorescencia/subcellular),
  - RNA adrenal (rnatsm).

IMPORTANTE:
  - La API activa NO es IHC completa de abundancia proteica en tejido normal.
  - IHC / proteína in situ siguen siendo evidencia faltante o revisión manual.
  - "unknown" en HPA NO implica "no superficie"; solo "no caracterizado".

Modo legacy:
    python -m branches.theranostics.fetch_hpa --bulk

El modo --bulk intenta descargas masivas históricas (`normal_tissue.tsv.zip`
y `subcellular_location.tsv.zip`) para integrar a `examples/real_targets.csv`
si HPA restaura esas URLs. Ejecutar el script = consentimiento de red (opt-in).
"""
from __future__ import annotations
import csv
import json
import sys
import time
import zipfile
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import quote
from urllib.request import Request, urlopen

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


# --- HPA per-gene API (el bulk da 404; la API por gen SI responde a 2026-06) ---
# OJO: las columnas piden LOCALIZACION SUBCELULAR (scml/scl, por inmunofluorescencia)
# + RNA tissue nTPM (rnatsm). NO es IHC de abundancia proteica en tejido normal.
HPA_API = ("https://www.proteinatlas.org/api/search_download.php?"
           "search={gene}&format=json&columns=g,scml,scl,rnatsm&compress=no")
HPA_API_DISCLAIMER = ("HPA API cross-check: subcellular localization + adrenal RNA; "
                      "not full IHC protein evidence.")
CROSS_OUT = EXAMPLES / "hpa_crosscheck.csv"
CROSS_COLUMNS = ["gene", "hpa_subcellular_main", "hpa_plasma_membrane",
                 "hpa_adrenal_rna", "hpa_note"]


def plasma_membrane_flag(locations) -> str:
    """Clasifica la anotacion de membrana plasmatica de HPA de forma honesta.

      yes     -> HPA anota explicitamente 'Plasma membrane'
      no      -> HPA anota OTRA localizacion (nuclear, mitocondria, vesiculas...)
      unknown -> HPA no caracteriza / no concluyente (NO implica 'no superficie')
    """
    locs = [str(s).lower() for s in (locations or []) if str(s).strip()]
    if any("plasma membrane" in s for s in locs):
        return "yes"
    if locs:
        return "no"
    return "unknown"


def _fetch_gene_api(gene: str, timeout: int = 25) -> Optional[dict]:
    url = HPA_API.format(gene=quote(gene))
    req = Request(url, headers={"User-Agent": "conn-cure-hpa/1.0"})
    with urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    for row in data:                       # match EXACTO de gen
        if str(row.get("Gene", "")).upper() == gene.upper():
            return row
    return None


def api_crosscheck(genes: Iterable[str]) -> list[dict]:
    """Cross-check proteico (subcelular + adrenal RNA) por la API de HPA.

    NO toca real_targets ni el scoring: produce evidencia para Dimension 5.
    """
    rows: list[dict] = []
    for g in genes:
        g = g.strip().upper()
        if not g:
            continue
        try:
            rec = _fetch_gene_api(g)
        except Exception as exc:           # noqa: BLE001 - red puede fallar
            rows.append({"gene": g, "hpa_subcellular_main": "",
                         "hpa_plasma_membrane": "unknown", "hpa_adrenal_rna": "",
                         "hpa_note": f"error: {exc}"})
            continue
        if not rec:
            rows.append({"gene": g, "hpa_subcellular_main": "",
                         "hpa_plasma_membrane": "unknown", "hpa_adrenal_rna": "",
                         "hpa_note": "sin registro HPA"})
            continue
        scl = rec.get("Subcellular main location") or rec.get("Subcellular location") or []
        if isinstance(scl, str):
            scl = [scl]
        scl = scl or []
        pm = plasma_membrane_flag(scl)
        rna = rec.get("RNA tissue specific nTPM") or {}
        adrenal = ""
        if isinstance(rna, dict):
            for k, v in rna.items():
                if "adrenal" in str(k).lower():
                    adrenal = str(v)
        rows.append({
            "gene": g,
            "hpa_subcellular_main": "; ".join(map(str, scl)),
            "hpa_plasma_membrane": pm,
            "hpa_adrenal_rna": adrenal,
            "hpa_note": "OK" if scl else "subcelular no caracterizado en HPA",
        })
        time.sleep(0.3)
    return rows


def write_crosscheck(rows: list[dict], out: Path = CROSS_OUT) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CROSS_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return out


def main_api(argv: list[str]) -> int:
    if argv and not argv[0].startswith("-"):
        genes = [a.upper() for a in argv]
    else:
        src = REAL_TARGETS if REAL_TARGETS.exists() else SEED_TARGETS
        genes = sorted(seed_genes(src))
    print(f"[hpa] cross-check proteico (API por gen) de {len(genes)} genes...")
    rows = api_crosscheck(genes)
    p = write_crosscheck(rows)
    yes = sum(1 for r in rows if r["hpa_plasma_membrane"] == "yes")
    unk = sum(1 for r in rows if r["hpa_plasma_membrane"] == "unknown")
    print(f"[hpa] escrito: {p}")
    print(f"[hpa] plasma-membrane EXPLICITA: {yes}/{len(rows)}  "
          f"(unknown/no caracterizado: {unk} -> NO implica 'no superficie')")
    for r in rows:
        print(f"  {r['gene']:8} membrana={r['hpa_plasma_membrane']:7} "
              f"{r['hpa_subcellular_main'][:46]}")
    print(f"[hpa] {HPA_API_DISCLAIMER}")
    print("[hpa] Para subcelular adicional: fetch_uniprot. NO cambia el scoring.")
    return 0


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
    # Default: cross-check proteico por API (el bulk de HPA da 404 a 2026-06).
    # `--bulk` intenta la descarga masiva legacy (integra a real_targets).
    if "--bulk" in sys.argv:
        raise SystemExit(main(download="--no-download" not in sys.argv))
    raise SystemExit(main_api([a for a in sys.argv[1:] if a != "--api"]))
