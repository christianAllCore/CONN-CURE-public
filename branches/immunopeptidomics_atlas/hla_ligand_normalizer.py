"""Normalization helpers for HLA ligandome evidence.

The functions intentionally accept plain dictionaries so they can be reused by
CSV parsers, future APIs, and GUI adapters without coupling to one source.
"""
from __future__ import annotations

import re
from typing import Any


GENE_ALIASES = {
    "CACNA1D": "CACNA1D",
    "CAV1.3": "CACNA1D",
    "KCNJ5": "KCNJ5",
    "GIRK4": "KCNJ5",
    "ATP1A1": "ATP1A1",
    "ATP2B3": "ATP2B3",
    "CTNNB1": "CTNNB1",
    "CLCN2": "CLCN2",
    "CACNA1H": "CACNA1H",
    "CYP11B2": "CYP11B2",
    "CYP11B1": "CYP11B1",
}


def normalize_peptide(value: Any) -> str:
    """Return uppercase peptide sequence containing only letters."""
    text = str(value or "").strip().upper()
    return "".join(ch for ch in text if "A" <= ch <= "Z")


def normalize_hla(value: Any) -> str:
    """Normalize HLA-A0201, A*02:01, HLA-A*02:01 -> HLA-A*02:01."""
    text = str(value or "").strip().upper()
    if not text or text in {"NA", "N/A", "UNKNOWN", "UNK"}:
        return ""
    text = text.replace(" ", "").replace("_", "").replace("-", "")
    if text.startswith("HLA"):
        text = text[3:]
    match = re.match(r"^([ABC])\*?(\d{2}):?(\d{2})$", text)
    if match:
        locus, first, second = match.groups()
        return f"HLA-{locus}*{first}:{second}"
    match = re.match(r"^HLA([ABC])\*?(\d{2}):?(\d{2})$", text)
    if match:
        locus, first, second = match.groups()
        return f"HLA-{locus}*{first}:{second}"
    return str(value or "").strip().upper()


def normalize_hla_list(value: Any) -> list[str]:
    raw = str(value or "")
    parts = re.split(r"[;,/|]+", raw)
    return [hla for hla in (normalize_hla(p) for p in parts) if hla]


def normalize_gene(value: Any) -> str:
    text = str(value or "").strip().upper()
    return GENE_ALIASES.get(text, text)


def normalize_uniprot(value: Any) -> str:
    return str(value or "").strip().upper()


def normalize_length_class(peptide: str) -> str:
    n = len(normalize_peptide(peptide))
    if 8 <= n <= 14:
        return "MHC_I_LENGTH"
    if 13 <= n <= 25:
        return "MHC_II_LENGTH"
    return "OUT_OF_SCOPE_LENGTH"


def normalize_candidate_record(row: dict[str, Any]) -> dict[str, Any]:
    peptide = normalize_peptide(row.get("peptide_sequence") or row.get("peptide"))
    return {
        **row,
        "candidate_id": str(row.get("candidate_id") or row.get("id") or peptide),
        "peptide_sequence": peptide,
        "hla_allele": normalize_hla(row.get("hla_allele") or row.get("hla")),
        "source_gene": normalize_gene(row.get("source_gene") or row.get("gene")),
        "wild_type_peptide": normalize_peptide(row.get("wild_type_peptide")),
        "length": len(peptide),
        "length_class": normalize_length_class(peptide),
    }


def normalize_atlas_record(row: dict[str, Any]) -> dict[str, Any]:
    peptide = normalize_peptide(row.get("peptide_sequence") or row.get("peptide"))
    return {
        **row,
        "atlas_id": str(row.get("atlas_id") or row.get("dataset_id") or ""),
        "dataset_id": str(row.get("dataset_id") or row.get("atlas_id") or ""),
        "peptide_sequence": peptide,
        "hla_allele": normalize_hla(row.get("hla_allele") or row.get("hla")),
        "source_gene": normalize_gene(row.get("source_gene") or row.get("gene")),
        "source_protein": str(row.get("source_protein") or "").strip(),
        "uniprot_id": normalize_uniprot(row.get("uniprot_id")),
        "length": len(peptide),
        "length_class": normalize_length_class(peptide),
    }
