"""data_loader.py — Carga GSE64957 por-muestra para el modelo APA vs normal.

Reutiliza el matrix y el probe-map ya descargados por la rama theranostics.
Devuelve genes, muestras (etiqueta APA/ZG/ZF + paciente + enfermedad) y la matriz
muestra x gen (promedio de probes por gen). Excluye Pheochromocytoma para comparar
APA contra zonas adrenales NORMALES de Conn (ZG/ZF).
"""
from __future__ import annotations
import gzip
import json
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
THERA_DATA = HERE.parent / "theranostics" / "data"
MATRIX = THERA_DATA / "GSE64957_series_matrix.txt.gz"
PROBES = THERA_DATA / "GPL10739_seed_probes.json"


def available() -> bool:
    return MATRIX.exists() and PROBES.exists()


def _split_quoted(line: str) -> list[str]:
    parts = line.rstrip("\n").split("\t")[1:]
    return [p.strip().strip('"') for p in parts]


def load_matrix() -> Optional[dict]:
    """Devuelve dict con genes, samples (list de dict), X (list de list, n_samples x n_genes)
    o None si faltan datos. Sin numpy: estructuras puras para portabilidad."""
    if not available():
        return None
    probe_map = json.loads(PROBES.read_text(encoding="utf-8"))
    probe_to_gene: dict[str, str] = {}
    for gene, probes in probe_map.items():
        for p in probes:
            probe_to_gene[str(p)] = gene
    genes = sorted(probe_map.keys())

    titles: list[str] = []
    sources: list[str] = []
    gsms: list[str] = []
    with gzip.open(MATRIX, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("!Sample_title"):
                titles = _split_quoted(line)
            elif line.startswith("!Sample_source_name_ch1"):
                sources = _split_quoted(line)
            elif line.startswith("!Sample_geo_accession"):
                gsms = _split_quoted(line)
            elif line.startswith("!series_matrix_table_begin"):
                break

    # acumular valores de probe por gen y por muestra
    gene_sums: dict[str, list[float]] = {g: [0.0] * len(gsms) for g in genes}
    gene_counts: dict[str, list[int]] = {g: [0] * len(gsms) for g in genes}
    in_table = False
    header_seen = False
    with gzip.open(MATRIX, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("!series_matrix_table_begin"):
                in_table = True
                continue
            if line.startswith("!series_matrix_table_end"):
                break
            if not in_table:
                continue
            cells = line.rstrip("\n").split("\t")
            if not header_seen:
                header_seen = True  # fila ID_REF + GSMs
                continue
            probe = cells[0].strip('"')
            gene = probe_to_gene.get(probe)
            if not gene:
                continue
            for i, raw in enumerate(cells[1:]):
                if i >= len(gsms):
                    break
                raw = raw.strip().strip('"')
                if raw in ("", "NA", "null", "None"):
                    continue
                try:
                    v = float(raw)
                except ValueError:
                    continue
                gene_sums[gene][i] += v
                gene_counts[gene][i] += 1

    samples = []
    for i in range(len(gsms)):
        title = titles[i] if i < len(titles) else ""
        src = sources[i] if i < len(sources) else ""
        label = title.split(" of ")[0].strip().upper() if " of " in title else ""
        patient = title.split(" of ")[-1].strip() if " of " in title else f"S{i}"
        disease = "Conn" if "conn" in src.lower() else ("Pheo" if "pheo" in src.lower() else src)
        samples.append({"gsm": gsms[i], "label": label, "patient": patient,
                        "disease": disease})

    X = []
    for i in range(len(gsms)):
        row = []
        for g in genes:
            c = gene_counts[g][i]
            row.append(gene_sums[g][i] / c if c else float("nan"))
        X.append(row)

    return {"genes": genes, "samples": samples, "X": X}


def apa_vs_normal_dataset(only_conn: bool = True) -> Optional[dict]:
    """Filtra a APA (y=1) vs ZG/ZF normal (y=0). Excluye Pheochromocytoma."""
    data = load_matrix()
    if data is None:
        return None
    genes = data["genes"]
    rows_X, y, groups, kept = [], [], [], []
    for sample, x in zip(data["samples"], data["X"]):
        lab = sample["label"]
        if lab not in ("APA", "ZG", "ZF"):
            continue
        if only_conn and sample["disease"] != "Conn":
            continue
        if any(v != v for v in x):  # NaN en algun gen
            continue
        rows_X.append(x)
        y.append(1 if lab == "APA" else 0)
        groups.append(sample["patient"])
        kept.append(sample)
    if not rows_X or sum(y) == 0 or sum(y) == len(y):
        return None
    return {"genes": genes, "X": rows_X, "y": y, "groups": groups, "samples": kept,
            "n_apa": sum(y), "n_normal": len(y) - sum(y)}
