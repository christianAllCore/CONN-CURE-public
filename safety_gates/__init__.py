"""CONN-CURE v2 — Safety gates.

Los 12 gates obligatorios:

  Gate 1 — Human proteome similarity         (human_proteome_safety)
  Gate 2 — Normal adrenal risk                (adrenal_safety)
  Gate 3 — CYP11B1 / cortisol risk            (cyp11b1_cortisol_safety)
  Gate 4 — CYP11B2 normal zona glomerulosa    (incluido en adrenal_safety)
  Gate 5 — Steroidogenic pathway risk         (steroidogenic_safety)
  Gate 6 — Essential tissue expression        (tissue_expression_safety)
  Gate 7 — Kidney expression                  (incluido en tissue_expression_safety)
  Gate 8 — Heart / ion-channel                (incluido en tissue_expression_safety)
  Gate 9 — Immune / autoimmunity              (immune_safety)
  Gate 10 — Endocrine insufficiency           (incluido en steroidogenic_safety)
  Gate 11 — Delivery feasibility              (delivery_feasibility_safety, futuro)
  Gate 12 — Experimental validation readiness (validated por experimental_feasibility branch)

Gates nuevos por feedback experto (Gomez-Sanchez 2026-06-04):

  - antigen_presentation_safety       (Antigen Availability & Natural Presentation)
  - single_aa_discriminability_safety (Single Amino-Acid Discriminability)
  - apa_tissue_feasibility_safety     (APA Cell Model & Tissue Feasibility)
"""
from branches._common.safety_gate_base import SafetyGate, GateResult, GateStatus, apply_gates

__all__ = ["SafetyGate", "GateResult", "GateStatus", "apply_gates"]
