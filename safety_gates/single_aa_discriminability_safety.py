"""⭐ NUEVO GATE — Single Amino-Acid Discriminability Gate.

Agregado por feedback experto (Gomez-Sanchez 2026-06-04):
"la probabilidad de que una sola mutación de aminoácido pueda ser
reconocida diferencialmente es muy baja".

Evalúa si la mutación crea una diferencia inmunológicamente visible
respecto al wild-type, considerando:
  - posición (anchor vs TCR-facing)
  - diferencia de binding mutant vs wild-type
  - similitud al proteoma humano (tolerance risk)

STUB en Fase 1.
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class SingleAADiscriminabilitySafetyGate(SafetyGate):
    name = "single_aa_discriminability_safety"
    description = (
        "Evaluates whether the single-amino-acid mutation creates an "
        "immunologically distinguishable feature vs wild-type."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        if candidate.candidate_type != "peptide_hla":
            return GateResult(
                gate_name=self.name,
                status=GateStatus.GREEN,
                reason="Not applicable to non peptide-HLA candidates.",
            )

        level = (candidate.single_amino_acid_discriminability or "").lower()
        mapping = {
            "high":   GateStatus.GREEN,
            "medium": GateStatus.AMBER,
            "low":    GateStatus.RED,
            "exclude": GateStatus.BLACK,
        }
        if level in mapping:
            return GateResult(
                gate_name=self.name,
                status=mapping[level],
                reason=f"discriminability classified as '{level}'",
            )

        # Default: AMBER (faltan datos para clasificar)
        return GateResult(
            gate_name=self.name,
            status=GateStatus.AMBER,
            reason=(
                "Discriminability not classified. Requires anchor-position "
                "analysis, mutant-vs-WT binding delta, and proteome "
                "similarity check."
            ),
            required_data=[
                "Anchor vs TCR-facing position analysis",
                "Mutant vs WT HLA binding delta",
                "Human proteome similarity (BLAST-P)",
            ],
            rescue_possible=True,
        )
