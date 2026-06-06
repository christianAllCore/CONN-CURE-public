"""Exact, near, overlap, and source-protein matching."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .hla_ligand_normalizer import normalize_gene, normalize_hla, normalize_peptide
from .tissue_mapper import is_adrenal_normal, is_essential_tissue, tissue_group


@dataclass
class Candidate:
    candidate_id: str
    peptide_sequence: str
    hla_allele: str = ""
    source_gene: str = ""
    source_protein: str = ""
    wild_type_peptide: str = ""
    mutation: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AtlasLigand:
    peptide_sequence: str
    dataset_id: str
    tissue_type: str = "UNKNOWN"
    hla_allele: str = ""
    source_gene: str = ""
    source_protein: str = ""
    uniprot_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


def candidate_from_row(row: dict[str, Any]) -> Candidate:
    peptide = normalize_peptide(row.get("peptide_sequence") or row.get("peptide"))
    return Candidate(
        candidate_id=str(row.get("candidate_id") or row.get("id") or peptide),
        peptide_sequence=peptide,
        hla_allele=normalize_hla(row.get("hla_allele") or row.get("hla")),
        source_gene=normalize_gene(row.get("source_gene") or row.get("gene")),
        source_protein=str(row.get("source_protein") or "").strip(),
        wild_type_peptide=normalize_peptide(row.get("wild_type_peptide")),
        mutation=str(row.get("mutation") or row.get("gene_mutation") or ""),
        metadata=dict(row),
    )


def atlas_ligand_from_row(row: dict[str, Any]) -> AtlasLigand:
    return AtlasLigand(
        peptide_sequence=normalize_peptide(row.get("peptide_sequence") or row.get("peptide")),
        dataset_id=str(row.get("dataset_id") or row.get("atlas_id") or ""),
        tissue_type=str(row.get("tissue_type") or row.get("tissue") or "UNKNOWN"),
        hla_allele=normalize_hla(row.get("hla_allele") or row.get("hla")),
        source_gene=normalize_gene(row.get("source_gene") or row.get("gene")),
        source_protein=str(row.get("source_protein") or "").strip(),
        uniprot_id=str(row.get("uniprot_id") or "").strip().upper(),
        metadata=dict(row),
    )


def hamming_distance(a: str, b: str) -> int | None:
    a = normalize_peptide(a)
    b = normalize_peptide(b)
    if len(a) != len(b):
        return None
    return sum(1 for x, y in zip(a, b) if x != y)


def longest_common_substring(a: str, b: str) -> int:
    a = normalize_peptide(a)
    b = normalize_peptide(b)
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    best = 0
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b, start=1):
            val = prev[j - 1] + 1 if ca == cb else 0
            cur.append(val)
            best = max(best, val)
        prev = cur
    return best


def overlap_score(a: str, b: str) -> float:
    a = normalize_peptide(a)
    b = normalize_peptide(b)
    denom = max(1, min(len(a), len(b)))
    return round(longest_common_substring(a, b) / denom, 3)


def anchor_signature(peptide: str) -> str:
    pep = normalize_peptide(peptide)
    if len(pep) < 3:
        return pep
    return f"{pep[1]}-{pep[-1]}"


def match_candidate(candidate: Candidate,
                    atlas: list[AtlasLigand]) -> dict[str, Any]:
    exact: list[AtlasLigand] = []
    near: list[dict[str, Any]] = []
    overlap: list[dict[str, Any]] = []
    source_matches: list[AtlasLigand] = []
    wt_matches: list[AtlasLigand] = []

    for ligand in atlas:
        if candidate.peptide_sequence == ligand.peptide_sequence:
            exact.append(ligand)
        dist = hamming_distance(candidate.peptide_sequence, ligand.peptide_sequence)
        if dist == 1:
            near.append({"dataset_id": ligand.dataset_id, "distance": dist,
                         "tissue_type": ligand.tissue_type})
        oscore = overlap_score(candidate.peptide_sequence, ligand.peptide_sequence)
        if oscore >= 0.7 and candidate.peptide_sequence != ligand.peptide_sequence:
            overlap.append({"dataset_id": ligand.dataset_id, "overlap_score": oscore,
                            "tissue_type": ligand.tissue_type})
        if candidate.source_gene and candidate.source_gene == ligand.source_gene:
            source_matches.append(ligand)
        if candidate.wild_type_peptide and candidate.wild_type_peptide == ligand.peptide_sequence:
            wt_matches.append(ligand)

    same_hla = [
        ligand for ligand in exact
        if candidate.hla_allele and ligand.hla_allele == candidate.hla_allele
    ]
    adrenal_exact = [ligand for ligand in exact if is_adrenal_normal(ligand.tissue_type)]
    essential_exact = [ligand for ligand in exact if is_essential_tissue(ligand.tissue_type)]
    cancer_exact = [
        ligand for ligand in exact
        if tissue_group(ligand.tissue_type) == "TUMOR_REFERENCE"
    ]

    return {
        "candidate_id": candidate.candidate_id,
        "EXACT_MATCH_ANY_ATLAS": bool(exact),
        "EXACT_MATCH_ADRENAL_NORMAL": bool(adrenal_exact),
        "EXACT_MATCH_ESSENTIAL_TISSUE": bool(essential_exact),
        "EXACT_MATCH_CANCER": bool(cancer_exact),
        "EXACT_MATCH_SAME_HLA": bool(same_hla) if exact else "unknown",
        "EXACT_MATCH_SOURCE_DATASET": sorted({lig.dataset_id for lig in exact}),
        "NEAR_MATCH_SCORE": round(min(1.0, len(near) / 3), 3),
        "NEAR_MATCHES": near[:10],
        "OVERLAP_SCORE": max([m["overlap_score"] for m in overlap], default=0.0),
        "OVERLAP_MATCHES": overlap[:10],
        "SOURCE_PROTEIN_MATCH": bool(source_matches),
        "SOURCE_PROTEIN_DATASETS": sorted({lig.dataset_id for lig in source_matches}),
        "WT_PRESENT_IN_NORMAL": any(is_adrenal_normal(lig.tissue_type) for lig in wt_matches),
        "WT_PRESENT_IN_ADRENAL": any(is_adrenal_normal(lig.tissue_type) for lig in wt_matches),
        "WILDTYPE_MATCH_DATASETS": sorted({lig.dataset_id for lig in wt_matches}),
        "HLA_MOTIF_MATCH": any(anchor_signature(candidate.peptide_sequence) ==
                               anchor_signature(lig.peptide_sequence)
                               for lig in atlas),
    }


def match_candidates(candidates: list[Candidate],
                     atlas: list[AtlasLigand]) -> list[dict[str, Any]]:
    return [match_candidate(candidate, atlas) for candidate in candidates]
