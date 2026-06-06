"""Gate 1 — Human proteome similarity.

Evalúa el riesgo de que el candidato muestre similitud con el proteoma
humano normal (off-target autoinmunidad / reacción cruzada).

STUB en Fase 1: devuelve UNKNOWN. La lógica real se cablea con
BLAST-P en Fase 7.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class HumanProteomeSafetyGate(SafetyGate):
    name = "human_proteome_safety"
    description = (
        "Detect off-target similarity to normal human proteome (BLAST-P "
        "against UniProt human). Red if hits in essential tissues; amber "
        "if ambiguous; green if clear."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        # En Fase 1 leemos solamente el campo declarado por la branch
        risk = (candidate.human_proteome_risk or "unknown").lower()
        mapping = {
            "low":  GateStatus.GREEN,
            "medium": GateStatus.AMBER,
            "high": GateStatus.RED,
            "critical": GateStatus.BLACK,
            "unknown": GateStatus.UNKNOWN,
        }
        status = mapping.get(risk, GateStatus.UNKNOWN)
        return GateResult(
            gate_name=self.name,
            status=status,
            reason=f"human_proteome_risk declared as '{risk}'",
            required_data=["BLAST-P against UniProt human"] if status == GateStatus.UNKNOWN else [],
        )
