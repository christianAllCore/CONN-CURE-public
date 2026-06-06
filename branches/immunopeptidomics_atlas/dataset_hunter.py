"""APA dataset hunter metadata utilities."""
from __future__ import annotations

from typing import Any

from .atlas_downloader import build_public_source_manifest
from .tissue_mapper import DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS

SEARCH_TERMS = [
    "aldosterone-producing adenoma",
    "APA",
    "primary aldosteronism",
    "adrenal cortex",
    "adrenal gland",
    "APCC",
    "aldosterone-producing cell clusters",
    "CYP11B2 positive",
    "zona glomerulosa",
    "KCNJ5",
    "CACNA1D",
    "ATP1A1",
    "ATP2B3",
    "CTNNB1",
    "adrenal transcriptomics",
    "adrenal proteomics",
    "adrenal immunopeptidomics",
    "HLA ligandome adrenal",
]


def classify_dataset(record: dict[str, Any]) -> str:
    text = " ".join(str(v) for v in record.values()).upper()
    if "IMMUNOPEPTID" in text and ("APA" in text or "ALDOSTERONE" in text):
        return "IMMUNOPEPTIDOMICS_DIRECT"
    if "PROTEOM" in text:
        return "PROTEOMICS_INDIRECT"
    if "TRANSCRIPT" in text or "RNA" in text or "GEO" in text:
        return "TRANSCRIPTOMICS_INDIRECT"
    if "NORMAL" in text and "ADRENAL" in text:
        return "NORMAL_ADRENAL_REFERENCE"
    if "APCC" in text:
        return "APCC_REFERENCE"
    if "APA" in text or "ALDOSTERONE" in text:
        return "APA_REFERENCE"
    return "UNRELATED"


def build_dataset_hunt_plan() -> dict[str, Any]:
    return {
        "mode": "METADATA_PLAN_ONLY",
        "search_terms": SEARCH_TERMS,
        "sources": build_public_source_manifest(),
        "if_no_direct_dataset": (
            "Major data gap: APA-specific HLA immunopeptidomics datasets "
            "not found or not available."
        ),
        "data_gap_code": DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS,
    }
