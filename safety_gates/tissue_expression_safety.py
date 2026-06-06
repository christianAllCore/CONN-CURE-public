"""Gates 6 + 7 + 8 — Essential tissue expression risk (riñón, corazón, etc.).

Cubre cross-reactividad con cualquier tejido esencial.

STUB en Fase 1.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class TissueExpressionSafetyGate(SafetyGate):
    name = "tissue_expression_safety"
    description = (
        "Risk of expression in essential tissues (kidney, heart, neurons, "
        "lung, liver, gut) that could lead to off-target toxicity."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        risk = (candidate.other_tissue_risk or "unknown").lower()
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
            reason=f"other_tissue_risk='{risk}'",
            required_data=(
                ["GTEx multi-tissue expression", "Human Protein Atlas multi-tissue"]
                if status == GateStatus.UNKNOWN else []
            ),
        )
