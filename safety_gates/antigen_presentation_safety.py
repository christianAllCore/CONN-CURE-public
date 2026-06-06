"""⭐ NUEVO GATE — Antigen Availability & Natural Presentation Gate.

Agregado por feedback experto (Gomez-Sanchez 2026-06-04).

Aplica solo a la branch peptide_hla. Evalúa si hay evidencia
biológica de que la proteína mutante de APA se procesa proteasomalmente
y sus péptidos se presentan naturalmente en HLA clase I.

DEFAULT: AMBER cuando no hay evidencia experimental directa.
Esto refleja la posición correcta tras feedback: "asumir presentación
sin datos = sobreafirmación".

STUB en Fase 1 (lógica completa requiere immunopeptidomics data).
"""
from __future__ import annotations
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus
from branches._common.candidate_schema import Candidate


class AntigenPresentationSafetyGate(SafetyGate):
    name = "antigen_presentation_safety"
    description = (
        "Evidence that the source protein is expressed in APA tissue, "
        "undergoes proteasomal processing, and is naturally presented "
        "by HLA class I. Default AMBER if no immunopeptidomics evidence."
    )

    def evaluate(self, candidate: Candidate) -> GateResult:
        if candidate.candidate_type != "peptide_hla":
            return GateResult(
                gate_name=self.name,
                status=GateStatus.GREEN,
                reason="Not applicable to non peptide-HLA candidates.",
            )

        status_field = (candidate.natural_presentation_status or "").lower()
        if status_field == "observed":
            return GateResult(
                gate_name=self.name,
                status=GateStatus.GREEN,
                reason="Direct immunopeptidomics evidence reported.",
            )
        if status_field == "predicted":
            return GateResult(
                gate_name=self.name,
                status=GateStatus.AMBER,
                reason="Predicted but not observed; requires immunopeptidomics.",
                required_data=[
                    "LC-MS/MS immunopeptidomics on APA tissue or HLA-matched model",
                    "HLA typing of validation sample",
                ],
                rescue_possible=True,
            )
        if status_field == "unproven" or not status_field:
            return GateResult(
                gate_name=self.name,
                status=GateStatus.AMBER,
                reason=(
                    "Natural HLA presentation in APA not yet demonstrated. "
                    "Per expert feedback (Gomez-Sanchez 2026-06-04), assuming "
                    "presentation without data is over-claim."
                ),
                required_data=[
                    "Proteasomal processing prediction (NetCHOP)",
                    "TAP transport prediction",
                    "Immunopeptidomics on APA tissue",
                ],
                rescue_possible=True,
            )

        return GateResult(
            gate_name=self.name,
            status=GateStatus.UNKNOWN,
            reason=f"natural_presentation_status='{status_field}' (unknown)",
        )
