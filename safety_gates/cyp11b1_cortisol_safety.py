"""Gate 3 — CYP11B1 / cortisol pathway risk.

Crítico para CONN-CURE porque las mutaciones APA frecuentemente
afectan la biosíntesis de mineralocorticoides; un candidato que
cross-reaccione con CYP11B1 podría afectar cortisol → insuficiencia
suprarrenal.

STUB en Fase 1.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class CYP11B1CortisolSafetyGate(SafetyGate):
    name = "cyp11b1_cortisol_safety"
    description = (
        "Risk of cross-reactivity with CYP11B1 / cortisol biosynthesis "
        "pathway (would induce adrenal insufficiency)."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        risk = (candidate.cyp11b1_cortisol_risk or "unknown").lower()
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
            reason=f"cyp11b1_cortisol_risk='{risk}'",
            required_data=["CYP11B1 cross-react check"] if status == GateStatus.UNKNOWN else [],
        )
