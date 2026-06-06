"""⭐ NUEVO GATE — APA Cell Model & Tissue Feasibility Gate.

Agregado por feedback experto (Gomez-Sanchez 2026-06-04):
"el aislamiento de células específicas que albergan una mutación es un
proyecto extremadamente difícil que requerirá mucho esfuerzo y financiación".

Evalúa si existe un modelo biológico realista (tejido APA, células
HAC15/H295R, sistema HLA-engineered, etc.) para validar el candidato.

STUB en Fase 1.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class APATissueFeasibilitySafetyGate(SafetyGate):
    name = "apa_tissue_feasibility_safety"
    description = (
        "Evaluates feasibility of validating the candidate in a relevant "
        "APA tissue or cell model (HLA-typed tissue, HAC15/H295R, "
        "engineered HLA-expressing system)."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        feasibility = (candidate.apa_model_feasibility or "unknown").lower()
        mapping = {
            "feasible":         GateStatus.GREEN,
            "difficult":        GateStatus.AMBER,
            "very_difficult":   GateStatus.RED,
            "impractical":      GateStatus.BLACK,
            "unknown":          GateStatus.UNKNOWN,
        }
        status = mapping.get(feasibility, GateStatus.UNKNOWN)
        reason = (
            f"apa_model_feasibility='{feasibility}'. "
            "Per expert feedback (Gomez-Sanchez 2026-06-04), APA "
            "heterogeneity makes isolation of mutation-harboring cells "
            "challenging without significant resources."
        )
        required = []
        if status in (GateStatus.UNKNOWN, GateStatus.AMBER):
            required = [
                "HLA-typed APA tissue availability",
                "CYP11B2-positive tissue availability",
                "Cell model (HAC15/H295R or engineered)",
                "Comparison with normal adrenal cortex",
            ]
        return GateResult(
            gate_name=self.name,
            status=status,
            reason=reason,
            required_data=required,
            rescue_possible=(status in (GateStatus.AMBER, GateStatus.UNKNOWN)),
        )
