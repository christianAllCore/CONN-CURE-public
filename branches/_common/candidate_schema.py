"""Schema general de Candidate para CONN-CURE v2.

Cualquier candidato de cualquier branch debe poder serializarse a esta
estructura común. Cada branch puede agregar metadata específica en
`extras`, pero los campos top-level deben respetarse para que el
Dynamic Discovery Map pueda consolidar todas las ramas.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Optional


class CandidateType:
    """Tipos canónicos de candidato (constantes, no enum para evitar pickle issues)."""
    PEPTIDE_HLA          = "peptide_hla"
    UNIVERSAL_TARGET     = "universal_target"
    IMAGING_TRACER       = "imaging_tracer"
    THERANOSTIC_PAIR     = "theranostic_pair"
    DELIVERY_VEHICLE     = "delivery_vehicle"
    SILENCING_TARGET     = "silencing_target"
    COMPARATOR_DRUG      = "comparator_drug"
    EXCLUDED_CANDIDATE   = "excluded_candidate"

    ALL = (
        PEPTIDE_HLA, UNIVERSAL_TARGET, IMAGING_TRACER, THERANOSTIC_PAIR,
        DELIVERY_VEHICLE, SILENCING_TARGET, COMPARATOR_DRUG, EXCLUDED_CANDIDATE,
    )


class MaturityLevel:
    """Escala de madurez 0-100 mapeada a etiquetas."""
    SPECULATIVE                  = "speculative"               # 0-40
    EXPLORATORY                  = "exploratory"               # 40-60
    PROMISING_INCOMPLETE         = "promising_incomplete"      # 60-75
    STRONG_COMPUTATIONAL         = "strong_computational"      # 75-85
    HIGH_PRIORITY_EXPERT_REVIEW  = "high_priority_expert"      # 85-95
    EXCEPTIONAL_COMPUTATIONAL    = "exceptional_computational" # 95-100

    @staticmethod
    def from_score(score: float) -> str:
        if score >= 95: return MaturityLevel.EXCEPTIONAL_COMPUTATIONAL
        if score >= 85: return MaturityLevel.HIGH_PRIORITY_EXPERT_REVIEW
        if score >= 75: return MaturityLevel.STRONG_COMPUTATIONAL
        if score >= 60: return MaturityLevel.PROMISING_INCOMPLETE
        if score >= 40: return MaturityLevel.EXPLORATORY
        return MaturityLevel.SPECULATIVE


@dataclass
class Candidate:
    """Schema unificado para todo candidato de cualquier branch.

    Campos obligatorios para que el Dynamic Map pueda consolidar:
      - candidate_id
      - candidate_type
      - route
      - safety_status
      - score_total
      - maturity_level
    Los demás son opcionales según la branch.
    """
    # === Identidad ===
    candidate_id: str = ""
    candidate_type: str = ""          # uno de CandidateType.ALL
    route: str = ""                   # route_id (matchea conn_cure_route_registry.json)
    name: str = ""
    target: str = ""

    # === Justificación biológica ===
    biological_rationale: str = ""
    evidence_sources: list[str] = field(default_factory=list)
    apa_relevance: str = ""           # high | medium | low | unknown

    # === Dependencias (críticas para clasificar ruta) ===
    mutation_dependency: str = "unknown"  # required | optional | independent
    hla_dependency: str = "unknown"       # required | optional | independent

    # === Riesgos por sistema biológico ===
    normal_adrenal_risk: str = "unknown"
    cyp11b1_cortisol_risk: str = "unknown"
    cyp11b2_normal_glomerulosa_risk: str = "unknown"
    steroidogenic_pathway_risk: str = "unknown"
    other_tissue_risk: str = "unknown"
    immune_risk: str = "unknown"
    human_proteome_risk: str = "unknown"
    delivery_risk: str = "unknown"

    # === Específicos de Peptide-HLA (None si no aplica) ===
    natural_presentation_status: Optional[str] = None      # unproven | predicted | observed
    single_amino_acid_discriminability: Optional[str] = None  # high | medium | low | exclude

    # === Feasibility experimental ===
    apa_model_feasibility: str = "unknown"  # feasible | difficult | very_difficult | impractical

    # === Status global ===
    safety_status: str = "unknown"          # green | amber | red | black | unknown
    maturity_level: str = ""                # de MaturityLevel

    # === Scoring 0-100 por dimensión (None si no aplica al branch) ===
    score_total: float = 0.0
    score_selectivity: Optional[float] = None
    score_feasibility: Optional[float] = None
    score_safety: Optional[float] = None
    score_accessibility: Optional[float] = None
    score_experimental_readiness: Optional[float] = None
    score_universality: Optional[float] = None
    score_localization_potential: Optional[float] = None
    score_cure_potential: Optional[float] = None

    # === Próximos pasos / blockers ===
    next_validation_step: str = ""
    required_data: list[str] = field(default_factory=list)
    main_blocker: str = ""

    # === Metadata ===
    notes: str = ""
    last_update: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    # === Extras específicos de la branch ===
    extras: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Candidate":
        # Filtrar solo campos conocidos para tolerar versiones distintas del schema
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore
        clean = {k: v for k, v in d.items() if k in known}
        return cls(**clean)
