"""import_second_dataset.py — Consigue y procesa un 2do dataset APA independiente.

Descarga (opt-in) y procesa GSE156931 (APA vs AAG = adrenal adyacente, plataforma
GPL6883 Illumina HT-12) a log2FC(APA - adyacente) por gen, y escribe
examples/second_apa_dataset.csv para ACTIVAR la consistencia cross-dataset (axis de
robustez del modelo / convergencia). Reproducible: si los archivos ya estan en data/,
no re-descarga.

SANITY CHECK obligatorio: CYP11B2 (aldosterona-sintasa, marcador definitorio de APA)
DEBE salir positivo (UP en APA). Si no, el procesamiento esta mal y NO se escribe.

NO valida laboratorio: la consistencia cross-dataset es ROBUSTEZ COMPUTACIONAL
(la direccion APA-vs-normal se repite en un estudio independiente). NUNCA lab-ready.

Uso:  python -m branches.apa_predictive_model.import_second_dataset
      python -m branches.apa_predictive_model.import_second_dataset --no-download
"""
from __future__ import annotations
import csv
import gzip
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EXAMPLES = HERE / "examples"
SECOND = EXAMPLES / "second_apa_dataset.csv"

GSE = "GSE156931"
MATRIX = DATA / f"{GSE}_series_matrix.txt.gz"
ANNOT = DATA / "GPL6883.annot.gz"
MATRIX_URL = (f"https://ftp.ncbi.nlm.nih.gov/geo/series/{GSE[:-3]}nnn/{GSE}/matrix/"
              f"{GSE}_series_matrix.txt.gz")
ANNOT_URL = "https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPL6nnn/GPL6883/annot/GPL6883.annot.gz"

# Clases del dataset: APA (adenoma) vs AAG (adrenal adyacente = referencia normal).
APA_CLASS = "APA"
NORMAL_CLASS = "AAG"


def _download(url: str, dest: Path, timeout: int = 120) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "conn-cure/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            dest.write_bytes(r.read())
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[2nd-dataset] descarga fallo {url}: {exc}")
        return False


def _probe_to_gene() -> dict[str, str]:
    out: dict[str, str] = {}
    with gzip.open(ANNOT, "rt", encoding="utf-8", errors="replace") as f:
        header_seen = False
        for line in f:
            if line.startswith(("#", "!", "^")):
                continue
            c = line.rstrip("\n").split("\t")
            if not header_seen:
                header_seen = True
                continue
            if len(c) >= 3 and c[0].startswith("ILMN") and c[2].strip():
                out[c[0]] = c[2].strip()
    return out


def process() -> dict[str, float]:
    """Devuelve {GENE: log2FC(APA - AAG)} desde GSE156931."""
    probe2gene = _probe_to_gene()
    src = None
    header = None
    in_tab = False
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
                    apa_idx = [i for i, s in enumerate(src) if s == APA_CLASS]
                    nrm_idx = [i for i, s in enumerate(src) if s == NORMAL_CLASS]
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
    if download:
        if not MATRIX.exists():
            print(f"[2nd-dataset] descargando {GSE} ...")
            _download(MATRIX_URL, MATRIX)
        if not ANNOT.exists():
            print("[2nd-dataset] descargando anotacion GPL6883 ...")
            _download(ANNOT_URL, ANNOT)
    if not (MATRIX.exists() and ANNOT.exists()):
        return {"ok": False, "reason": "Faltan archivos (corre sin --no-download para bajarlos)."}
    fc = process()
    cyp = fc.get("CYP11B2")
    if cyp is None or cyp <= 0:
        return {"ok": False, "reason": (f"SANITY CHECK FALLO: CYP11B2 log2FC={cyp} (deberia "
                                        "ser >0, UP en APA). NO se escribe el dataset.")}
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    with SECOND.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gene", "apa_vs_normal_log2", "source"])
        for g, v in sorted(fc.items()):
            w.writerow([g, v, f"{GSE} (APA vs AAG, GPL6883)"])
    return {"ok": True, "genes": len(fc), "cyp11b2": cyp, "path": str(SECOND)}


def main(argv: list[str]) -> int:
    out = run(download="--no-download" not in argv)
    if not out.get("ok"):
        print(f"[2nd-dataset] {out.get('reason')}")
        return 1
    print(f"[2nd-dataset] OK -> {out['path']} ({out['genes']} genes)")
    print(f"[2nd-dataset] SANITY CYP11B2 log2FC = +{out['cyp11b2']} (UP en APA, correcto)")
    print("[2nd-dataset] Consistencia cross-dataset ACTIVADA. Re-corre el modelo / "
          "convergencia. Es ROBUSTEZ computacional, NO lab-ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
