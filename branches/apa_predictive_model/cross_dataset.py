"""cross_dataset.py — Eje de CONSISTENCIA entre datasets independientes.

Un candidato es mas creible si su direccion APA-vs-normal se REPITE en un 2do
dataset independiente. Aqui:
  - se carga un 2do dataset (CSV gene, apa_vs_normal_log2, source) si existe,
  - se compara la direccion (signo) con la senal primaria (GSE64957 / modelo),
  - se devuelve: confirmed | discordant | weak | not_available.

NO es validacion de laboratorio. Es robustez COMPUTACIONAL: detecta candidatos
que solo aparecen en un dataset (riesgo de sesgo/sonda defectuosa).
"""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
SECOND = EXAMPLES / "second_apa_dataset.csv"
COLUMNS = ["gene", "apa_vs_normal_log2", "source"]

# Umbral: por debajo de esto la senal se considera "plana" (no concluyente).
FLAT = 0.15


def template_path() -> Path:
    return SECOND


def write_template(path: Optional[Path] = None) -> Path:
    p = Path(path) if path else SECOND
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerow(["CYP11B2", "", "EJEMPLO: log2FC APA vs adrenal normal de OTRO estudio"])
        w.writerow(["MC2R", "", "reemplazar con datos reales de un 2do dataset independiente"])
        w.writerow(["HTR4", "", "(GEO/microarray/RNA-seq distinto a GSE64957)"])
    return p


def load_second_dataset(path: Optional[Path] = None) -> dict[str, float]:
    """{GENE: log2FC} desde el 2do dataset, si existe y tiene valores."""
    p = Path(path) if path else SECOND
    out: dict[str, float] = {}
    if not p.exists():
        return out
    for row in csv.DictReader(p.open(encoding="utf-8", newline="")):
        gene = str(row.get("gene", "")).strip().upper()
        raw = str(row.get("apa_vs_normal_log2", "")).strip()
        if not gene or raw == "":
            continue
        try:
            out[gene] = float(raw)
        except ValueError:
            continue
    return out


def available() -> bool:
    return bool(load_second_dataset())


def gene_consistency(gene: str, primary_direction: Optional[float],
                     second: Optional[dict[str, float]] = None) -> str:
    """confirmed | discordant | weak | not_available para un gen."""
    second = second if second is not None else load_second_dataset()
    if gene.upper() not in second or primary_direction is None:
        return "not_available"
    d2 = second[gene.upper()]
    p = primary_direction
    if abs(p) < FLAT or abs(d2) < FLAT:
        return "weak"
    return "confirmed" if (p > 0) == (d2 > 0) else "discordant"
