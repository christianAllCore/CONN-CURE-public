"""import_third_dataset.py — Consigue y procesa un 3er dataset APA independiente.

Descarga (opt-in) y procesa GSE60042 (7 APA vs 7 adrenal adyacente AAG, diseno
PAREADO, plataforma Agilent GPL14550) a log2FC(APA - adyacente) por gen, y escribe
examples/third_apa_dataset.csv para ACTIVAR la TRIPLE-replicacion (consistencia en 3
datasets independientes: GSE64957 primario + GSE156931 2do + GSE60042 3ro).

Cohorte y plataforma DISTINTAS a los otros dos (Agilent vs Illumina vs el primario):
es replicacion independiente real, no la misma medicion repetida.

SANITY CHECK obligatorio: CYP11B2 (aldosterona-sintasa, marcador definitorio de APA)
DEBE salir positivo (UP en APA). Si no, el procesamiento esta mal y NO se escribe.

Anotacion: GPL14550 NO tiene .annot.gz; se extrae la tabla del platform por STREAMING
del SOFT family (solo la parte del platform, va al inicio) y se cachea a
data/GPL14550_probe2gene.tsv para que las re-corridas sean offline.

Los valores Agilent de esta serie ya estan en log2 (rango ~2..19, sin negativos),
asi que log2FC = mean(APA) - mean(AAG) es directo.

NO valida laboratorio: la triple-consistencia es ROBUSTEZ COMPUTACIONAL. NUNCA lab-ready.

Uso:  python -m branches.apa_predictive_model.import_third_dataset
      python -m branches.apa_predictive_model.import_third_dataset --no-download
"""
from __future__ import annotations
import csv
import gzip
import io
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EXAMPLES = HERE / "examples"
THIRD = EXAMPLES / "third_apa_dataset.csv"

GSE = "GSE60042"
MATRIX = DATA / f"{GSE}_series_matrix.txt.gz"
PROBE2GENE_CACHE = DATA / "GPL14550_probe2gene.tsv"
MATRIX_URL = (f"https://ftp.ncbi.nlm.nih.gov/geo/series/{GSE[:-3]}nnn/{GSE}/matrix/"
              f"{GSE}_series_matrix.txt.gz")
SOFT_URL = ("https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPL14nnn/GPL14550/soft/"
            "GPL14550_family.soft.gz")


def _download(url: str, dest: Path, timeout: int = 180) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "conn-cure/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            dest.write_bytes(r.read())
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[3rd-dataset] descarga fallo {url}: {exc}")
        return False


def _build_probe2gene(download: bool) -> dict[str, str]:
    """ID(probe Agilent) -> GENE_SYMBOL, cacheado en TSV para re-uso offline."""
    if PROBE2GENE_CACHE.exists():
        out: dict[str, str] = {}
        with PROBE2GENE_CACHE.open("r", encoding="utf-8") as f:
            for line in f:
                p, _, g = line.rstrip("\n").partition("\t")
                if p and g:
                    out[p] = g
        if out:
            return out
    if not download:
        return {}
    # Stream del SOFT family: la tabla del platform va al inicio -> cortamos temprano.
    out = {}
    try:
        req = urllib.request.Request(SOFT_URL, headers={"User-Agent": "conn-cure/1.0"})
        resp = urllib.request.urlopen(req, timeout=180)
        gz = gzip.GzipFile(fileobj=resp)
        txt = io.TextIOWrapper(gz, encoding="utf-8", errors="replace")
        hdr = None
        gene_col = None
        intab = False
        for line in txt:
            if line.startswith("!platform_table_begin"):
                intab = True
                continue
            if line.startswith("!platform_table_end"):
                break
            if not intab:
                continue
            cols = line.rstrip("\n").split("\t")
            if hdr is None:
                hdr = cols
                up = [c.upper() for c in cols]
                for cand in ("GENE_SYMBOL", "GENE SYMBOL", "SYMBOL", "GENE"):
                    if cand in up:
                        gene_col = up.index(cand)
                        break
                continue
            if gene_col is None or len(cols) <= gene_col:
                continue
            pid = cols[0].strip()
            gene = cols[gene_col].strip()
            if pid.startswith("A_") and gene:
                out[pid] = gene
    except Exception as exc:  # noqa: BLE001
        print(f"[3rd-dataset] no se pudo leer anotacion GPL14550: {exc}")
        return {}
    if out:
        DATA.mkdir(parents=True, exist_ok=True)
        with PROBE2GENE_CACHE.open("w", encoding="utf-8") as f:
            for p, g in sorted(out.items()):
                f.write(f"{p}\t{g}\n")
    return out


def _classify(source: str) -> str:
    """APA vs NORMAL. OJO: 'adjacent to APA' contiene 'APA' -> chequear 'adjacent' 1ro."""
    s = source.lower()
    if "adjacent" in s:
        return "NORMAL"
    if "adenoma" in s or "apa" in s:
        return "APA"
    return "?"


def process(probe2gene: dict[str, str]) -> dict[str, float]:
    """Devuelve {GENE: log2FC(APA - AAG)} desde GSE60042 (valores ya en log2)."""
    header = None
    in_tab = False
    src: list[str] = []
    apa_idx: list[int] = []
    nrm_idx: list[int] = []
    gene_fc: dict[str, list[float]] = defaultdict(list)
    with gzip.open(MATRIX, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("!Sample_source_name"):
                src = [p.strip().strip('"') for p in line.rstrip().split("\t")[1:]]
            elif line.startswith("!series_matrix_table_begin"):
                in_tab = True
                continue
            elif line.startswith("!series_matrix_table_end"):
                break
            elif in_tab:
                if header is None:
                    header = line.rstrip().split("\t")
                    cls = [_classify(s) for s in src]
                    apa_idx = [i for i, c in enumerate(cls) if c == "APA"]
                    nrm_idx = [i for i, c in enumerate(cls) if c == "NORMAL"]
                    continue
                c = line.rstrip("\n").split("\t")
                gene = probe2gene.get(c[0].strip('"'))
                if not gene:
                    continue
                try:
                    va = [float(c[1 + i]) for i in apa_idx]
                    vn = [float(c[1 + i]) for i in nrm_idx]
                except (ValueError, IndexError):
                    continue
                gene_fc[gene].append(sum(va) / len(va) - sum(vn) / len(vn))
    return {g: round(sum(v) / len(v), 4) for g, v in gene_fc.items()}


def run(download: bool = True) -> dict:
    DATA.mkdir(parents=True, exist_ok=True)
    if download and not MATRIX.exists():
        print(f"[3rd-dataset] descargando {GSE} ...")
        _download(MATRIX_URL, MATRIX)
    if not MATRIX.exists():
        return {"ok": False, "reason": "Falta la matriz (corre sin --no-download)."}
    probe2gene = _build_probe2gene(download)
    if not probe2gene:
        return {"ok": False, "reason": ("Sin anotacion GPL14550 (corre sin --no-download "
                                        "para construir el cache probe->gen).")}
    fc = process(probe2gene)
    cyp = fc.get("CYP11B2")
    if cyp is None or cyp <= 0:
        return {"ok": False, "reason": (f"SANITY CHECK FALLO: CYP11B2 log2FC={cyp} (deberia "
                                        "ser >0, UP en APA). NO se escribe el dataset.")}
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    with THIRD.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gene", "apa_vs_normal_log2", "source"])
        for g, v in sorted(fc.items()):
            w.writerow([g, v, f"{GSE} (APA vs AAG pareado, GPL14550 Agilent)"])
    return {"ok": True, "genes": len(fc), "cyp11b2": cyp, "path": str(THIRD)}


def main(argv: list[str]) -> int:
    out = run(download="--no-download" not in argv)
    if not out.get("ok"):
        print(f"[3rd-dataset] {out.get('reason')}")
        return 1
    print(f"[3rd-dataset] OK -> {out['path']} ({out['genes']} genes)")
    print(f"[3rd-dataset] SANITY CYP11B2 log2FC = +{out['cyp11b2']} (UP en APA, correcto)")
    print("[3rd-dataset] TRIPLE-replicacion lista. Re-corre la convergencia. Es ROBUSTEZ "
          "computacional (3 estudios independientes), NO lab-ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
