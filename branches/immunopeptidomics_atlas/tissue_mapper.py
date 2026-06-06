"""Tissue mapping and risk buckets for atlas-style evidence."""
from __future__ import annotations

from typing import Any

DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS = (
    "DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS"
)

APA_TERMS = {
    "APA",
    "ALDOSTERONE_PRODUCING_ADENOMA",
    "CYP11B2_POSITIVE_APA_TISSUE",
    "CYP11B2_POSITIVE_TISSUE",
}

ADRENAL_NORMAL_TERMS = {
    "ADRENAL_NORMAL",
    "ADRENAL_CORTEX",
    "ADRENAL_GLAND",
    "ZONA_GLOMERULOSA",
}

APCC_TERMS = {"APCC", "ALDOSTERONE_PRODUCING_CELL_CLUSTER"}

ESSENTIAL_TISSUES = {
    "HEART",
    "KIDNEY",
    "BRAIN",
    "LIVER",
    "IMMUNE_CELLS",
    "ENDOCRINE_TISSUE",
    "REPRODUCTIVE_TISSUE",
}

TISSUE_ALIASES = {
    "ADRENAL": "ADRENAL_GLAND",
    "ADRENAL GLAND": "ADRENAL_GLAND",
    "ADRENAL CORTEX": "ADRENAL_CORTEX",
    "NORMAL ADRENAL": "ADRENAL_NORMAL",
    "ZONA GLOMERULOSA": "ZONA_GLOMERULOSA",
    "ZG": "ZONA_GLOMERULOSA",
    "APA": "APA",
    "ALDOSTERONE PRODUCING ADENOMA": "ALDOSTERONE_PRODUCING_ADENOMA",
    "CYP11B2+": "CYP11B2_POSITIVE_TISSUE",
    "CYP11B2 POSITIVE": "CYP11B2_POSITIVE_TISSUE",
    "APCC": "APCC",
    "ALDOSTERONE PRODUCING CELL CLUSTERS": "ALDOSTERONE_PRODUCING_CELL_CLUSTER",
    "KIDNEY": "KIDNEY",
    "HEART": "HEART",
    "BRAIN": "BRAIN",
    "LIVER": "LIVER",
    "PBMC": "IMMUNE_CELLS",
    "IMMUNE": "IMMUNE_CELLS",
}


def normalize_tissue(value: Any) -> str:
    text = str(value or "").strip().upper().replace("-", " ").replace("_", " ")
    text = " ".join(text.split())
    if not text:
        return "UNKNOWN"
    return TISSUE_ALIASES.get(text, text.replace(" ", "_"))


def tissue_group(value: Any) -> str:
    tissue = normalize_tissue(value)
    if tissue in APA_TERMS:
        return "APA_LIKE"
    if tissue in APCC_TERMS:
        return "APCC_LIKE"
    if tissue in ADRENAL_NORMAL_TERMS:
        return "ADRENAL_NORMAL_REFERENCE"
    if tissue in ESSENTIAL_TISSUES:
        return "ESSENTIAL_TISSUE_REFERENCE"
    if "TUMOR" in tissue or "CANCER" in tissue:
        return "TUMOR_REFERENCE"
    return "OTHER_OR_UNKNOWN"


def is_adrenal_normal(value: Any) -> bool:
    return tissue_group(value) == "ADRENAL_NORMAL_REFERENCE"


def is_apa_like(value: Any) -> bool:
    return tissue_group(value) in {"APA_LIKE", "APCC_LIKE"}


def is_essential_tissue(value: Any) -> bool:
    return tissue_group(value) == "ESSENTIAL_TISSUE_REFERENCE"


def tissue_risk_weight(value: Any) -> float:
    group = tissue_group(value)
    if group == "ADRENAL_NORMAL_REFERENCE":
        return 1.0
    if group == "ESSENTIAL_TISSUE_REFERENCE":
        return 0.85
    if group == "OTHER_OR_UNKNOWN":
        return 0.25
    return 0.0


def normalize_tissue_record(row: dict[str, Any]) -> dict[str, Any]:
    tissue = normalize_tissue(row.get("tissue_type") or row.get("tissue"))
    return {**row, "tissue_type": tissue, "tissue_group": tissue_group(tissue)}
