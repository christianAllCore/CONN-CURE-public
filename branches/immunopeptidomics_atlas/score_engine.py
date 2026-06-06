"""APA Differential Ligandome Signature Score.

The score is a computational prioritization signal. It is not evidence of
natural presentation in APA tissue.
"""
from __future__ import annotations

from typing import Any


LANGUAGE_DISCLAIMER = (
    "These results represent computational prioritization and atlas-supported "
    "hypothesis generation. Natural presentation in APA tissue requires "
    "experimental immunopeptidomics validation."
)


WEIGHTS = {
    "safety": 0.25,
    "presentation_plausibility": 0.20,
    "apa_differential_evidence": 0.20,
    "hla_binding_processing": 0.15,
    "population_coverage": 0.05,
    "experimental_feasibility": 0.10,
    "novelty": 0.05,
}


def status_from_score(score: float) -> str:
    if score < 40:
        return "speculative"
    if score < 60:
        return "exploratory"
    if score < 75:
        return "plausible_but_incomplete"
    if score < 85:
        return "strong_computational_candidate"
    if score < 95:
        return "high_priority_for_expert_review"
    return "exceptional_computational_signal_not_biological_validation"


def safety_color(score: float, normal_risk: float) -> str:
    if normal_risk >= 0.85:
        return "BLACK"
    if normal_risk >= 0.55:
        return "RED"
    if score >= 75:
        return "GREEN"
    if score >= 50:
        return "AMBER"
    return "GRAY"


def score_candidate(features: dict[str, Any]) -> dict[str, Any]:
    normal_risk = float(features.get("NORMAL_TISSUE_RISK", 0.0))
    adrenal_risk = float(features.get("ADRENAL_NORMAL_RISK", 0.0))
    exact = 1.0 if features.get("EXACT_MATCH_ANY_ATLAS") else 0.0
    near = float(features.get("NEAR_MATCH_SCORE", 0.0))
    overlap = float(features.get("OVERLAP_SCORE", 0.0))
    source = 1.0 if features.get("SOURCE_PROTEIN_MATCH") else 0.0
    hla_motif = 1.0 if features.get("HLA_MOTIF_MATCH") else 0.0
    apa_context = float(features.get("APA_CONTEXT_SUPPORT", 0.0))
    wt_penalty = 0.35 if features.get("WT_PRESENT_IN_NORMAL") else 0.0

    components = {
        "safety": max(0.0, 1.0 - max(normal_risk, adrenal_risk, wt_penalty)),
        "presentation_plausibility": min(1.0, 0.45 * exact + 0.35 * near + 0.20 * hla_motif),
        "apa_differential_evidence": min(1.0, 0.55 * apa_context + 0.25 * source + 0.20 * overlap),
        "hla_binding_processing": float(features.get("PREDICTION_SUPPORT", 0.45)),
        "population_coverage": float(features.get("POPULATION_COVERAGE_SUPPORT", 0.25)),
        "experimental_feasibility": float(features.get("EXPERIMENTAL_TESTABILITY", 0.45)),
        "novelty": max(0.0, 1.0 - exact),
    }
    total = sum(components[key] * WEIGHTS[key] for key in WEIGHTS)
    score = round(total * 100, 1)
    color = safety_color(score, max(normal_risk, adrenal_risk))
    return {
        "APA_DIFFERENTIAL_LIGANDOME_SIGNATURE_SCORE": score,
        "APA_SIGNATURE_SCORE": round(components["apa_differential_evidence"] * 100, 1),
        "NORMAL_ADRENAL_SIMILARITY_SCORE": round(adrenal_risk * 100, 1),
        "APA_ENRICHMENT_SCORE": round(apa_context * 100, 1),
        "SOURCE_PROTEIN_ENRICHMENT_SCORE": round(source * 100, 1),
        "HLA_PRESENTATION_PATTERN_SCORE": round(components["presentation_plausibility"] * 100, 1),
        "MUTANT_SPECIFICITY_SCORE": round(max(0.0, 1.0 - wt_penalty) * 100, 1),
        "ADRENAL_EXCLUSION_SCORE": round(max(0.0, 1.0 - adrenal_risk) * 100, 1),
        "REAL_DATA_SUPPORT_SCORE": round(max(exact, near, overlap, source) * 100, 1),
        "classification": status_from_score(score),
        "safety_color": color,
        "components": {k: round(v * 100, 1) for k, v in components.items()},
        "disclaimer": LANGUAGE_DISCLAIMER,
    }
