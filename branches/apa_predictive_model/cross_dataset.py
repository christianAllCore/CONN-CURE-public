"""cross_dataset.py — Eje de CONSISTENCIA entre datasets independientes.

Un candidato es mas creible si su direccion APA-vs-normal se REPITE en datasets
independientes. Aqui:
  - se cargan datasets adicionales (CSV gene, apa_vs_normal_log2, source) si existen:
      2do = GSE156931 (Illumina), 3ro = GSE60042 (Agilent),
  - se compara la direccion (signo) con la senal primaria (GSE64957 / modelo),
  - se devuelve por dataset: confirmed | discordant | weak | not_available,
  - y el conteo de replicaciones independientes (triple-replicacion).

NO es validacion de laboratorio. Es robustez COMPUTACIONAL: detecta candidatos
que solo aparecen en un dataset (riesgo de sesgo/sonda defectuosa). Mas datasets
independientes confirmando = menos probable que sea ruido, NO mas probable exito.
"""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
SECOND = EXAMPLES / "second_apa_dataset.csv"
THIRD = EXAMPLES / "third_apa_dataset.csv"
COLUMNS = ["gene", "apa_vs_normal_log2", "source"]

# Umbral: por debajo de esto la senal se considera "plana" (no concluyente).
# Configurable desde la GUI (workflow_config.json); fallback seguro a 0.15.
try:
    from branches.workflow_config import get as _wf
    FLAT = float(_wf("cross_dataset_flat"))
except Exception:  # noqa: BLE001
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


def load_dataset(path: Path) -> dict[str, float]:
    """{GENE: log2FC} desde un CSV (gene, apa_vs_normal_log2, source), si existe."""
    out: dict[str, float] = {}
    if not path.exists():
        return out
    for row in csv.DictReader(path.open(encoding="utf-8", newline="")):
        gene = str(row.get("gene", "")).strip().upper()
        raw = str(row.get("apa_vs_normal_log2", "")).strip()
        if not gene or raw == "":
            continue
        try:
            out[gene] = float(raw)
        except ValueError:
            continue
    return out


def load_second_dataset(path: Optional[Path] = None) -> dict[str, float]:
    """{GENE: log2FC} desde el 2do dataset (GSE156931), si existe y tiene valores."""
    return load_dataset(Path(path) if path else SECOND)


def load_third_dataset(path: Optional[Path] = None) -> dict[str, float]:
    """{GENE: log2FC} desde el 3er dataset (GSE60042), si existe y tiene valores."""
    return load_dataset(Path(path) if path else THIRD)


def load_independent_datasets() -> list[dict[str, float]]:
    """Lista de datasets independientes disponibles (2do, 3ro, ...). Solo los no vacios."""
    return [d for d in (load_second_dataset(), load_third_dataset()) if d]


def available() -> bool:
    return bool(load_second_dataset()) or bool(load_third_dataset())


def gene_consistency(gene: str, primary_direction: Optional[float],
                     second: Optional[dict[str, float]] = None) -> str:
    """confirmed | discordant | weak | not_available para un gen (vs 2do dataset)."""
    second = second if second is not None else load_second_dataset()
    if gene.upper() not in second or primary_direction is None:
        return "not_available"
    d2 = second[gene.upper()]
    p = primary_direction
    if abs(p) < FLAT or abs(d2) < FLAT:
        return "weak"
    return "confirmed" if (p > 0) == (d2 > 0) else "discordant"


def replication_count(gene: str, primary_direction: Optional[float],
                      datasets: Optional[list[dict[str, float]]] = None) -> dict:
    """Cuantos datasets INDEPENDIENTES confirman la direccion del gen.

    Devuelve {confirmed, discordant, available, total, triple} donde:
      - confirmed  = # datasets con misma direccion (no plana),
      - discordant = # datasets con direccion opuesta (no plana),
      - available  = # datasets con dato no plano para el gen,
      - total      = # datasets cargados,
      - triple     = True si confirmado en TODOS los independientes disponibles (>=2)
                     y la senal primaria no es plana (triple-replicacion).
    NO es lab-ready: replicacion = robustez, no exito.
    """
    datasets = datasets if datasets is not None else load_independent_datasets()
    g = gene.upper()
    confirmed = discordant = available_n = 0
    if primary_direction is None or abs(primary_direction) < FLAT:
        return {"confirmed": 0, "discordant": 0, "available": 0,
                "total": len(datasets), "triple": False}
    for d in datasets:
        v = d.get(g)
        if v is None or abs(v) < FLAT:
            continue
        available_n += 1
        if (primary_direction > 0) == (v > 0):
            confirmed += 1
        else:
            discordant += 1
    triple = (len(datasets) >= 2 and confirmed == len(datasets) and discordant == 0)
    return {"confirmed": confirmed, "discordant": discordant,
            "available": available_n, "total": len(datasets), "triple": triple}
