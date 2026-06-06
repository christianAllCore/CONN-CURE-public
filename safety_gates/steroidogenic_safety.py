"""Gates 5 + 10 — Steroidogenic pathway + endocrine insufficiency.

Cubre:
  - Cualquier interferencia con la pathway esteroidogénica completa
    (CYP11A1, CYP17A1, HSD3B1, CYP21A2, CYP11B1, CYP11B2)
  - Riesgo de insuficiencia endocrina secundaria

STUB en Fase 1.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class SteroidogenicSafetyGate(SafetyGate):
    name = "steroidogenic_safety"
    description = (
        "Risk of disrupting steroidogenic enzyme panel (CYP11A1/CYP17A1/"
        "HSD3B1/CYP21A2/CYP11B1/CYP11B2) and inducing endocrine insufficiency."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        risk = (candidate.steroidogenic_pathway_risk or "unknown").lower()
        mapping = {
            "low": GateStatus.GREEN,
            "medium": GateStatus.AMBER,
            "high": GateStatus.RED,
            "critical": GateStatus.BLACK,
            "unknown": GateStatus.UNKNOWN,
        }
        status = mapping.get(risk, GateStatus.UNKNOWN)
        return GateResult(
            gate_name=self.name,
            status=status,
            reason=f"steroidogenic_pathway_risk='{risk}'",
            required_data=(
                ["Cross-react with full steroidogenic enzyme panel"]
                if status == GateStatus.UNKNOWN else []
            ),
        )
