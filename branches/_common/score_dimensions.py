"""Las 17 dimensiones de scoring generales de CONN-CURE v2.

Cada branch puede usar un subset de éstas. El composite score por branch
es 0-100. NO se promedian scores entre branches con propósitos
distintos — cada branch tiene su semántica.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ScoreDimension:
    """Una dimensión de scoring."""
    key: str                    # identificador estable
    label_es: str               # etiqueta human-readable ES
    label_en: str               # etiqueta human-readable EN
    description: str            # qué mide
    applies_to_branches: tuple[str, ...]  # branches donde tiene sentido
    weight_default: float = 1.0           # peso default en el composite

    def __str__(self) -> str:
        return f"{self.key}({self.label_en})"


# Las 17 dimensiones canónicas
SCORE_DIMENSIONS: tuple[ScoreDimension, ...] = (
    ScoreDimension(
        key="apa_relevance",
        label_es="Relevancia APA",
        label_en="APA Relevance",
        description="Qué tan directamente el candidato apunta a tejido APA.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="selectivity_vs_normal_adrenal",
        label_es="Selectividad vs adrenal normal",
        label_en="Selectivity vs normal adrenal",
        description="Discriminación APA vs corteza/médula adrenal sana.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="human_safety",
        label_es="Seguridad humana",
        label_en="Human safety",
        description="Riesgo en órganos esenciales y proteoma humano.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="biological_plausibility",
        label_es="Plausibilidad biológica",
        label_en="Biological plausibility",
        description="Consistencia con biología APA conocida.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="experimental_feasibility",
        label_es="Factibilidad experimental",
        label_en="Experimental feasibility",
        description="Cuán difícil sería validarlo en lab.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="cost_accessibility",
        label_es="Costo / accesibilidad",
        label_en="Cost / accessibility",
        description="Costo estimado de validación y disponibilidad de recursos.",
        applies_to_branches=("imaging_tracers", "theranostics", "targeted_delivery"),
    ),
    ScoreDimension(
        key="translational_potential",
        label_es="Potencial translacional",
        label_en="Translational potential",
        description="Probabilidad de llegar a uso clínico (no claim).",
        applies_to_branches=("universal_targets", "imaging_tracers", "theranostics",
                             "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="evidence_quality",
        label_es="Calidad de evidencia",
        label_en="Evidence quality",
        description="Solidez de las fuentes que justifican el candidato.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="novelty",
        label_es="Novedad",
        label_en="Novelty",
        description="Diferenciación frente al estado del arte.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "functional_silencing"),
    ),
    ScoreDimension(
        key="reversibility_controllability",
        label_es="Reversibilidad / controlabilidad",
        label_en="Reversibility / controllability",
        description="Si la intervención puede frenarse o revertirse.",
        applies_to_branches=("theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="universality",
        label_es="Universalidad",
        label_en="Universality",
        description="Independencia de mutación o HLA específicos.",
        applies_to_branches=("universal_targets", "imaging_tracers", "theranostics",
                             "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="localization_potential",
        label_es="Potencial de localización",
        label_en="Localization potential",
        description="Capacidad de marcar tejido APA in vivo.",
        applies_to_branches=("imaging_tracers", "theranostics"),
    ),
    ScoreDimension(
        key="cure_potential",
        label_es="Potencial terapéutico",
        label_en="Cure potential",
        description=("Potencial de neutralizar/eliminar tejido APA. "
                     "Independiente de claim clínico."),
        applies_to_branches=("theranostics", "targeted_delivery", "functional_silencing",
                             "peptide_hla"),
    ),
    ScoreDimension(
        key="mutation_independence",
        label_es="Independencia de mutación",
        label_en="Mutation independence",
        description="Funciona sin conocer la mutación exacta.",
        applies_to_branches=("universal_targets", "imaging_tracers", "theranostics",
                             "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="hla_independence",
        label_es="Independencia de HLA",
        label_en="HLA independence",
        description="Funciona sin restricción HLA del paciente.",
        applies_to_branches=("universal_targets", "imaging_tracers", "theranostics",
                             "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="safety_gate_clarity",
        label_es="Claridad de safety gates",
        label_en="Safety gate clarity",
        description="Qué tan resueltos están los gates de seguridad.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
    ScoreDimension(
        key="expert_feedback_alignment",
        label_es="Alineación con feedback experto",
        label_en="Expert feedback alignment",
        description="Consistencia con observaciones de PIs consultados.",
        applies_to_branches=("peptide_hla", "universal_targets", "imaging_tracers",
                             "theranostics", "targeted_delivery", "functional_silencing"),
    ),
)


def get_dimensions_for_branch(branch_id: str) -> list[ScoreDimension]:
    """Devuelve las dimensiones aplicables a una branch específica."""
    return [d for d in SCORE_DIMENSIONS if branch_id in d.applies_to_branches]
