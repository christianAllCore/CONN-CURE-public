"""Descubrimiento de blanco superficial + filtro surfaceome.

Carga una tabla de blancos candidatos (CSV local/sintético) y deriva:
  - si el blanco es de superficie / accesible (surfaceome),
  - si está enriquecido en APA frente a adrenal normal.

NO descarga datos ni afirma biología real: opera sobre columnas provistas
(de HPA/GTEx/UniProt cuando el usuario importe datos reales).
"""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Any

LEVELS = {"none": 0, "low": 1, "medium": 2, "high": 3, "": 0, "unknown": 0}

SURFACE_LOCATIONS = {
    "plasma membrane", "cell membrane", "cell surface", "membrane",
    "extracellular", "secreted", "cell membrane;single-pass",
}

# Membranas/compartimentos INTRACELULARES: aunque contengan "membrane",
# NO son accesibles desde fuera de la célula (un ligando extracelular no llega).
INTRACELLULAR_LOCATIONS = {
    "mitochond", "endoplasmic", "reticulum", "golgi", "nucle", "lysosom",
    "endosom", "peroxisom", "vacuol", "cytoplasm", "cytosol", "ribosom",
}


def _lvl(value: str) -> int:
    return LEVELS.get(str(value or "").strip().lower(), 0)


def _known(value: str) -> bool:
    """True solo si el nivel está declarado explícitamente (none/low/medium/high).

    Vacío o 'unknown' => NO conocido => los gates de seguridad lo tratan como
    AMBER (falta verificar), nunca como verde.
    """
    return str(value or "").strip().lower() in {"none", "low", "medium", "high"}


def is_surface_accessible(subcellular_location: str) -> bool:
    loc = str(subcellular_location or "").strip().lower()
    if not loc:
        return False
    # Una membrana intracelular (mito/ER/golgi/etc.) NO es accesible aunque
    # diga "membrane": un ligando extracelular no puede unirse ahí.
    if any(key in loc for key in INTRACELLULAR_LOCATIONS):
        return False
    return any(key in loc for key in SURFACE_LOCATIONS)


def load_targets(path: str | Path) -> list[dict[str, Any]]:
    """Lee el CSV de blancos y devuelve filas normalizadas con flags derivados."""
    rows: list[dict[str, Any]] = []
    p = Path(path)
    with p.open("r", encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            row = {k: (v or "").strip() for k, v in raw.items()}
            organ_fields = ("heart_expression", "kidney_expression",
                            "liver_expression", "cns_expression")
            row["surface_accessible"] = is_surface_accessible(
                row.get("subcellular_location", ""))
            apa = _lvl(row.get("apa_expression"))
            normal = _lvl(row.get("normal_adrenal_expression"))
            row["normal_adrenal_known"] = _known(row.get("normal_adrenal_expression"))
            row["critical_organ_known"] = all(_known(row.get(c)) for c in organ_fields)
            # Enriquecido = alto en APA y bajo en adrenal normal CONOCIDO
            row["apa_enriched"] = (apa >= 3 and normal <= 1
                                   and row["normal_adrenal_known"])
            row["apa_level"] = apa
            row["normal_adrenal_level"] = normal
            row["critical_organ_max"] = max(_lvl(row.get(c)) for c in organ_fields)
            row["cyp11b1_related"] = str(
                row.get("cyp11b1_related", "")).strip().lower() in {"yes", "true", "1"}
            dv = str(row.get("apa_vs_normal_log2", "") or "").strip()
            try:
                row["apa_vs_normal_log2"] = float(dv) if dv and dv.lower() != "unknown" else None
            except ValueError:
                row["apa_vs_normal_log2"] = None
            # A: validador de modalidad
            row["surface_cotarget"] = str(row.get("surface_cotarget", "") or "").strip()
            row["target_density"] = str(row.get("target_density", "") or "").strip().lower()
            # B: Dimension 5 (proteina in-situ). Si hay glomerulosa_protein, se usa
            # como fondo adrenal REAL (proteina), corrigiendo la dilucion del RNA bulk.
            row["in_situ_available"] = str(
                row.get("in_situ_available", "") or "").strip().lower() in {"yes", "true", "1"}
            row["glomerulosa_protein"] = str(row.get("glomerulosa_protein", "") or "").strip().lower()
            cf = str(row.get("cyp11b2_pos_fraction", "") or "").strip()
            try:
                row["cyp11b2_pos_fraction"] = float(cf) if cf else None
            except ValueError:
                row["cyp11b2_pos_fraction"] = None
            # Fondo adrenal efectivo: proteina in-situ (glomerulosa) > RNA bulk.
            if row["in_situ_available"] and _known(row["glomerulosa_protein"]):
                row["normal_adrenal_level_effective"] = _lvl(row["glomerulosa_protein"])
                row["normal_adrenal_source"] = "in_situ_protein"
            else:
                row["normal_adrenal_level_effective"] = row["normal_adrenal_level"]
                row["normal_adrenal_source"] = "bulk_rna" if row["normal_adrenal_known"] else "unknown"
            rows.append(row)
    return rows
