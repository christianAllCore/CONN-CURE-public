"""Real-data-constrained candidate generation helpers.

This module only creates computational windows from supplied synthetic or
project-owned sequence contexts. It does not provide experimental instructions.
"""
from __future__ import annotations

from typing import Any

from .hla_ligand_normalizer import normalize_peptide


DEFAULT_DRIVER_GENES = {
    "CACNA1D",
    "KCNJ5",
    "ATP1A1",
    "ATP2B3",
    "CTNNB1",
    "CLCN2",
    "CACNA1H",
}


def generate_windows(sequence_context: str,
                     mutation_index: int,
                     lengths: tuple[int, ...] = (8, 9, 10, 11)) -> list[dict[str, Any]]:
    seq = normalize_peptide(sequence_context)
    rows = []
    for length in lengths:
        for start in range(max(0, mutation_index - length + 1),
                           min(mutation_index + 1, len(seq) - length + 1)):
            peptide = seq[start:start + length]
            if len(peptide) == length:
                rows.append({
                    "peptide_sequence": peptide,
                    "length": length,
                    "mutation_index": mutation_index,
                    "window_start": start,
                    "candidate_origin": "real_data_constrained_window",
                    "requires_atlas_filtering": True,
                })
    return rows


def label_candidate_family(row: dict[str, Any]) -> str:
    gene = str(row.get("source_gene") or row.get("gene") or "").upper()
    if gene == "CYP11B1":
        return "EXCLUDE_CYP11B1"
    if gene == "CYP11B2":
        return "HIGH_CAUTION_CYP11B2_ADRENAL_NORMAL_CONTEXT_REQUIRED"
    if gene in DEFAULT_DRIVER_GENES:
        return "APA_DRIVER_CONTEXT"
    return "OTHER_SOURCE_CONTEXT"
