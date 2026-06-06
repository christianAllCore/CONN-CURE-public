"""Gates 2 + 4 — Adrenal (normal cortex + normal zona glomerulosa).

Cubre:
  - Normal adrenal risk (Gate 2)
  - CYP11B2 expression in normal zona glomerulosa (Gate 4)

STUB en Fase 1. Lógica real en Fase 7 cruzando con GTEx + Human Protein Atlas.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class AdrenalSafetyGate(SafetyGate):
    name = "adrenal_safety"
    description = (
        "Risk to normal adrenal cortex/medulla, including CYP11B2-positive "
        "zona glomerulosa physiological tissue."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        risks = [
            candidate.normal_adrenal_risk,
            candidate.cyp11b2_normal_glomerulosa_risk,
        ]
        risks = [(r or "unknown").lower() for r in risks]

        mapping = {
            "low": GateStatus.GREEN,
            "medium": GateStatus.AMBER,
            "high": GateStatus.RED,
            "critical": GateStatus.BLACK,
            "unknown": GateStatus.UNKNOWN,
        }
        statuses = [mapping.get(r, GateStatus.UNKNOWN) for r in risks]
        worst = GateStatus.worst_of(statuses)

        return GateResult(
            gate_name=self.name,
            status=worst,
            reason=(f"normal_adrenal_risk={risks[0]}, "
                    f"cyp11b2_normal_glomerulosa_risk={risks[1]}"),
            required_data=(
                ["GTEx adrenal expression", "Human Protein Atlas adrenal"]
                if worst == GateStatus.UNKNOWN else []
            ),
        )
