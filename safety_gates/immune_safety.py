"""Gate 9 — Immune / autoimmunity concern.

STUB en Fase 1.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class ImmuneSafetyGate(SafetyGate):
    name = "immune_safety"
    description = (
        "Autoimmunity risk: self-reactivity, similarity to known autoimmune "
        "epitopes, predicted MHC-II promiscuity, etc."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        risk = (candidate.immune_risk or "unknown").lower()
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
            reason=f"immune_risk='{risk}'",
            required_data=(
                ["Autoimmune epitope DB cross-check", "MHC-II promiscuity"]
                if status == GateStatus.UNKNOWN else []
            ),
        )
