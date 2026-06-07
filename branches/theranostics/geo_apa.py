"""geo_apa.py — APA y ADRENAL NORMAL (ZG/ZF) reales desde GEO (GSE64957).

Mejora clave sobre GTEx: usa la zona glomerulosa/fasciculata (ZG/ZF) del MISMO
estudio/plataforma que las APA como comparador de "adrenal normal". Así el lado
de seguridad adrenal deja de depender de GTEx bulk (que diluye señales
zona-específicas y puede dar verdes falsos, p.ej. CACNA1D).

Qué hace (re-ejecutable, con caché en data/):
  1) mapea los genes de la base a sondas de la plataforma (GPL10739),
  2) baja la matriz de GSE64957, clasifica muestras APA vs ZG/ZF,
  3) calcula nivel de expresión en APA y en adrenal normal (percentil),
  4) escribe examples/apa_geo_<GSE>.csv (con logs + fold) y actualiza
     real_targets.csv (apa_expression + normal_adrenal_expression desde GEO),
  5) regenera la cartera.

Uso:
  python -m branches.theranostics.geo_apa
  python -m branches.theranostics.geo_apa --no-download   # usa cache local
  python -m branches.theranostics.geo_apa --gse GSE64957 --gpl GPL10739

Resto del lado seguridad (corazón/riñón/hígado/SNC) sigue de GTEx; subcelular de
UniProt. Ejecutar = consentimiento de red (opt-in). Datos crudos NO se redistribuyen.
"""
from __future__ import annotations
import bisect
import csv
import gzip
import io
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Optional

from .atlas_importer import TARGET_COLUMNS
from .report import analyze, write_reports

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
DATA = HERE / "data"
SEED_TARGETS = EXAMPLES / "literature_seed_targets.csv"
SEED_LIGANDS = EXAMPLES / "literature_seed_ligands.csv"
REAL_TARGETS = EXAMPLES / "real_targets.csv"

DEFAULT_GSE = "GSE64957"
DEFAULT_GPL = "GPL10739"


def _get(url: str, timeout: int = 300):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=timeout)


def base_genes() -> list[str]:
    base = REAL_TARGETS if REAL_TARGETS.exists() else SEED_TARGETS
    with base.open(encoding="utf-8", newline="") as f:
        return [r["gene"].strip().upper() for r in csv.DictReader(f) if r.get("gene")]


def map_platform_probes(gpl: str, genes: set[str], download: bool) -> dict[str, list[str]]:
    """gene -> [probe ids] (une columnas ID y transcript_cluster_id). Cacheado."""
    cache = DATA / f"{gpl}_seed_probes.json"
    if cache.exists():
        data = json.loads(cache.read_text(encoding="utf-8"))
        if genes <= set(data.keys()):
            return {g: data[g] for g in genes}
    if not download:
        raise RuntimeError(f"Falta cache {cache} y --no-download activo.")
    url = (f"https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={gpl}"
           f"&targ=self&form=text&view=full")
    text = io.TextIOWrapper(_get(url), encoding="utf-8", errors="replace")
    header = None; intable = False; ann_i = tc_i = None
    out: dict[str, set] = {g: set() for g in genes}
    for line in text:
        line = line.rstrip("\n")
        if line.startswith("!platform_table_begin"):
            intable = True; continue
        if line.startswith("!platform_table_end"):
            break
        if not intable:
            continue
        cols = line.split("\t")
        if header is None:
            header = cols
            for i, c in enumerate(header):
                if c == "transcript_cluster_id":
                    tc_i = i
                if c == "gene_assignment":
                    ann_i = i
            if ann_i is None:
                break
            continue
        if ann_i >= len(cols):
            continue
        syms = {s.upper() for s in re.findall(r"//\s*([A-Za-z0-9\-]+)\s*//", cols[ann_i])}
        for g in genes & syms:
            out[g].add(cols[0].strip())
            if tc_i is not None and tc_i < len(cols):
                out[g].add(cols[tc_i].strip())
    result = {g: sorted(v) for g, v in out.items()}
    DATA.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(result), encoding="utf-8")
    return result


def load_series_matrix(gse: str, download: bool) -> list[str]:
    cache = DATA / f"{gse}_series_matrix.txt.gz"
    if not cache.exists():
        if not download:
            raise RuntimeError(f"Falta cache {cache} y --no-download activo.")
        stub = gse[:-3] + "nnn"
        url = (f"https://ftp.ncbi.nlm.nih.gov/geo/series/{stub}/{gse}/matrix/"
               f"{gse}_series_matrix.txt.gz")
        DATA.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(_get(url).read())
    return gzip.decompress(cache.read_bytes()).decode("utf-8", "replace").splitlines()


def _level_from_percentile(p: float) -> str:
    return "high" if p >= 0.75 else "medium" if p >= 0.5 else "low" if p >= 0.25 else "none"


def curate(gse: str, gpl: str, download: bool) -> list[dict]:
    genes = set(base_genes())
    probes = map_platform_probes(gpl, genes, download)
    probe2gene = {p: g for g, ps in probes.items() for p in ps}

    raw = load_series_matrix(gse, download)
    subtypes = None; mstart = None
    for idx, l in enumerate(raw):
        if l.startswith("!Sample_characteristics_ch1") and "tissue subtype" in l.lower():
            subtypes = [c.strip().strip('"').split(":", 1)[-1].strip() for c in l.split("\t")[1:]]
        if l.startswith("!series_matrix_table_begin"):
            mstart = idx; break
    apa_idx = [i for i, s in enumerate(subtypes) if "adenoma" in s.lower()]
    zg_idx = [i for i, s in enumerate(subtypes) if "glomerulosa" in s.lower()]
    zf_idx = [i for i, s in enumerate(subtypes) if "fasciculata" in s.lower()]

    def _mean(xs):
        return sum(xs) / len(xs) if xs else None

    gene_vals = {g: {"apa": [], "zg": [], "zf": []} for g in genes}
    all_apa, all_normmax = [], []
    for l in raw[mstart + 2:]:
        if l.startswith("!series_matrix_table_end"):
            break
        parts = l.split("\t")
        pid = parts[0].strip().strip('"')
        try:
            vals = [float(x) for x in parts[1:]]
        except ValueError:
            continue
        av = [vals[i] for i in apa_idx if i < len(vals)]
        zgv = [vals[i] for i in zg_idx if i < len(vals)]
        zfv = [vals[i] for i in zf_idx if i < len(vals)]
        if av:
            all_apa.append(sum(av) / len(av))
        zg_m, zf_m = _mean(zgv), _mean(zfv)
        nmax = max([x for x in (zg_m, zf_m) if x is not None], default=None)
        if nmax is not None:
            all_normmax.append(nmax)
        g = probe2gene.get(pid)
        if g:
            gene_vals[g]["apa"] += av
            gene_vals[g]["zg"] += zgv
            gene_vals[g]["zf"] += zfv
    all_apa.sort(); all_normmax.sort()

    def pct(v, arr):
        return bisect.bisect_left(arr, v) / max(1, len(arr))

    def _window_decision(f):
        if f is None:
            return "DATA_GAP", "sin ZG/ZF medido"
        if f >= 1.0:
            return "STRONG_WINDOW", f"APA >> max(ZG,ZF) (log2 {f:+.2f})"
        if f >= 0.5:
            return "MODERATE_WINDOW", f"contraste moderado (log2 {f:+.2f})"
        if f > 0:
            return "WEAK_WINDOW", f"contraste debil (log2 {f:+.2f}); no PRIMARY"
        return "NO_WINDOW", f"igual/mayor en adrenal normal (log2 {f:+.2f}) -> RED targeting"

    rows = []
    for g in sorted(genes):
        av = gene_vals[g]["apa"]
        if not av:
            rows.append({"gene": g, "apa_expression": "", "normal_adrenal_expression": "",
                         "apa_vs_normal_log2": "", "apa_log2": "", "zg_log2": "",
                         "zf_log2": "", "zgzf_log2": "", "window_decision": "DATA_GAP",
                         "reason": f"{gse}: sin sonda", "notes": f"{gse}: sin sonda"})
            continue
        am = sum(av) / len(av)
        zg_m, zf_m = _mean(gene_vals[g]["zg"]), _mean(gene_vals[g]["zf"])
        nmax = max([x for x in (zg_m, zf_m) if x is not None], default=None)
        apa_lv = _level_from_percentile(pct(am, all_apa))
        norm_lv = _level_from_percentile(pct(nmax, all_normmax)) if nmax is not None else ""
        # Ventana = APA vs max(ZG, ZF): debe superar la zona MAS expresada.
        f_num = (am - nmax) if nmax is not None else None
        fold = f"{f_num:.2f}" if f_num is not None else ""
        decision, reason = _window_decision(f_num)
        note = (f"{gse} APA n={len(apa_idx)} vs ZG n={len(zg_idx)}/ZF n={len(zf_idx)}"
                + (f"; APA-max(ZG,ZF) log2={f_num:+.2f}" if f_num is not None else ""))
        rows.append({"gene": g, "apa_expression": apa_lv,
                     "normal_adrenal_expression": norm_lv,
                     "apa_vs_normal_log2": fold,
                     "apa_log2": f"{am:.2f}",
                     "zg_log2": f"{zg_m:.2f}" if zg_m is not None else "",
                     "zf_log2": f"{zf_m:.2f}" if zf_m is not None else "",
                     "zgzf_log2": f"{nmax:.2f}" if nmax is not None else "",
                     "window_decision": decision, "reason": reason, "notes": note})
    return rows


def write_curated_csv(rows: list[dict], gse: str) -> Path:
    out = EXAMPLES / f"apa_geo_{gse}.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["gene", "apa_expression",
                                          "normal_adrenal_expression",
                                          "apa_vs_normal_log2", "apa_log2",
                                          "zg_log2", "zf_log2", "zgzf_log2",
                                          "window_decision", "reason", "notes"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return out


def update_real_targets(rows: list[dict]) -> int:
    base = REAL_TARGETS if REAL_TARGETS.exists() else SEED_TARGETS
    with base.open(encoding="utf-8", newline="") as f:
        targets = [dict(r) for r in csv.DictReader(f)]
    by_gene = {r["gene"]: r for r in rows}
    updated = 0
    for t in targets:
        g = str(t.get("gene", "")).strip().upper()
        r = by_gene.get(g)
        if r and r.get("apa_expression"):
            t["apa_expression"] = r["apa_expression"]
            if r.get("normal_adrenal_expression"):
                t["normal_adrenal_expression"] = r["normal_adrenal_expression"]
            if r.get("apa_vs_normal_log2"):
                t["apa_vs_normal_log2"] = r["apa_vs_normal_log2"]
            updated += 1
    with REAL_TARGETS.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for t in targets:
            w.writerow({c: t.get(c, "") for c in TARGET_COLUMNS})
    return updated


def main(argv: list[str]) -> int:
    download = "--no-download" not in argv
    gse = DEFAULT_GSE; gpl = DEFAULT_GPL
    if "--gse" in argv:
        gse = argv[argv.index("--gse") + 1]
    if "--gpl" in argv:
        gpl = argv[argv.index("--gpl") + 1]
    print(f"[geo_apa] {gse} / {gpl} (download={download})")
    rows = curate(gse, gpl, download)
    out = write_curated_csv(rows, gse)
    n = update_real_targets(rows)
    print(f"[geo_apa] curado -> {out.name}; {n} blancos actualizados (apa + adrenal normal ZG/ZF).")
    for r in rows:
        print(f"  {r['gene']:9} APA={r['apa_expression'] or '-':6} "
              f"normAdr(ZG/ZF)={r['normal_adrenal_expression'] or '-':6} {r['notes'][:50]}")
    paths = write_reports(analyze(REAL_TARGETS, SEED_LIGANDS))
    print(f"[geo_apa] cartera regenerada:\n  {paths['csv']}")
    print("[geo_apa] OK. En la GUI: 'Actualizar mapa'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
