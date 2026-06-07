"""Differential signature analysis across predicted candidates and atlas data."""
from __future__ import annotations

from collections import Counter
from typing import Any

from .peptide_matcher import AtlasLigand, Candidate, match_candidates
from .score_engine import score_candidate
from .source_protein_mapper import source_protein_support
from .tissue_mapper import (
    DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS,
    is_adrenal_normal,
    is_apa_like,
    is_essential_tissue,
)


def _risk_from_matches(candidate: Candidate,
                       atlas: list[AtlasLigand],
                       match: dict[str, Any]) -> dict[str, float]:
    adrenal = 0.0
    essential = 0.0
    apa_support = 0.0
    for ligand in atlas:
        same_source = candidate.source_gene and candidate.source_gene == ligand.source_gene
        exact = candidate.peptide_sequence == ligand.peptide_sequence
        if exact or same_source:
            if is_adrenal_normal(ligand.tissue_type):
                adrenal = max(adrenal, 1.0 if exact else 0.45)
            if is_essential_tissue(ligand.tissue_type):
                essential = max(essential, 0.85 if exact else 0.35)
            if is_apa_like(ligand.tissue_type):
                apa_support = max(apa_support, 1.0 if exact else 0.55)
    if match.get("WT_PRESENT_IN_NORMAL"):
        adrenal = max(adrenal, 0.7)
    return {
        "ADRENAL_NORMAL_RISK": round(adrenal, 3),
        "ESSENTIAL_TISSUE_RISK": round(essential, 3),
        "NORMAL_TISSUE_RISK": round(max(adrenal, essential), 3),
        "APA_CONTEXT_SUPPORT": round(apa_support, 3),
    }


def analyze_signature(candidates: list[Candidate],
                      atlas: list[AtlasLigand]) -> dict[str, Any]:
    matches = match_candidates(candidates, atlas)
    support = source_protein_support(atlas)
    atlas_has_apa = any(is_apa_like(ligand.tissue_type) for ligand in atlas)
    atlas_has_adrenal_normal = any(is_adrenal_normal(ligand.tissue_type) for ligand in atlas)

    candidate_rows: list[dict[str, Any]] = []
    for candidate, match in zip(candidates, matches):
        features = {
            **match,
            **_risk_from_matches(candidate, atlas, match),
            "PREDICTION_SUPPORT": float(candidate.metadata.get("prediction_support", 0.45) or 0.45),
            "POPULATION_COVERAGE_SUPPORT": float(candidate.metadata.get("population_coverage_support", 0.25) or 0.25),
            "EXPERIMENTAL_TESTABILITY": float(candidate.metadata.get("experimental_testability", 0.45) or 0.45),
        }
        score = score_candidate(features)
        candidate_rows.append({
            "candidate_id": candidate.candidate_id,
            "peptide_sequence": candidate.peptide_sequence,
            "hla_allele": candidate.hla_allele,
            "source_gene": candidate.source_gene,
            **features,
            **score,
            "ATLAS_SUPPORTED": bool(features.get("EXACT_MATCH_ANY_ATLAS") or
                                    features.get("NEAR_MATCH_SCORE", 0) > 0),
            "APA_PATTERN_SUPPORTED": features.get("APA_CONTEXT_SUPPORT", 0) > 0,
            "REQUIRES_APA_IMMUNOPEPTIDOMICS": True,
            "PREDICTED_ONLY": not bool(features.get("EXACT_MATCH_ANY_ATLAS")),
        })

    families = _pattern_families(candidate_rows)
    data_gaps = []
    if not atlas_has_apa:
        data_gaps.append(DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS)
    if not atlas_has_adrenal_normal:
        data_gaps.append("DATA_GAP_ADRENAL_NORMAL_REFERENCE")

    return {
        "module": "APA Differential Immunopeptidome Signature Discovery",
        "mode": "PUBLIC_ATLAS_OR_SYNTHETIC_ONLY",
        "atlas_imported": bool(atlas),
        "adrenal_normal_reference_found": atlas_has_adrenal_normal,
        "apa_direct_immunopeptidomics_found": atlas_has_apa,
        "candidate_count": len(candidates),
        "atlas_ligand_count": len(atlas),
        "candidate_rows": candidate_rows,
        "top_pattern_families": families,
        "source_protein_support": support,
        "data_gaps": data_gaps,
        "main_data_gap": (
            "Falta evidencia de inmunopeptidomica especifica de APA "
            "(presentacion natural). Es un hueco de datos, no un resultado."
        ) if data_gaps else "",
        "data_gap_code": data_gaps[0] if data_gaps else "",
        "next_action": (
            "Importar referencias publicas de atlas y, si hay, evidencia "
            "anonimizada APA/CYP11B2+; mantener todo como hipotesis."
        ),
    }


def _pattern_families(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_gene = Counter(row.get("source_gene", "") for row in rows if row.get("source_gene"))
    by_hla = Counter(row.get("hla_allele", "") for row in rows if row.get("hla_allele"))
    by_class = Counter(row.get("classification", "") for row in rows if row.get("classification"))
    return [
        {"family": "source_gene", "top": by_gene.most_common(5)},
        {"family": "hla_allele", "top": by_hla.most_common(5)},
        {"family": "classification", "top": by_class.most_common(5)},
    ]
