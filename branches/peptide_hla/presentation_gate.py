"""presentation_gate.py — Peptide-HLA: gate de PRESENTACIÓN NATURAL.

Política (cristalizada tras el feedback de Arie Admon, 2026-06-07):
un candidato péptido-HLA NO puede ser GREEN terapéutico sin evidencia DIRECTA
de presentación natural (inmunopeptidómica por espectrometría de masas en tejido
APA / línea con HLA tipado). Los predictores (NetMHCpan, MHCflurry, BLAST,
NetCHOP/TAP, pMHC, AlphaFold) son solo soporte -> AMBER. Similitud self alta,
presentación wild-type probable o riesgo adrenal -> RED.

Cita operativa de Arie: la inmunopeptidómica tumoral es técnicamente posible
(empezar no dirigida; luego MS dirigida para sensibilidad), PERO la mayoría de
péptidos HLA predichos NO se detectan en ensayos reales.

Este módulo es additivo y no toca el pipeline core ni el composite_scorer.
"""
from __future__ import annotations
from typing import Any


class PresentationStatus:
    OBSERVED = "observed_in_apa"           # MS inmunopeptidómica directa -> permite GREEN
    PREDICTED_ONLY = "predicted_only"      # solo predictores -> AMBER
    UNPROVEN = "unproven"                  # sin evidencia -> AMBER
    SELF_OR_WILDTYPE = "self_or_wildtype"  # self/wild-type/adrenal -> RED


# Campos que toda fila/ruta Peptide-HLA debe exponer (PRUEBA 1).
PRESENTATION_FIELDS = (
    "natural_presentation_status",
    "immunopeptidomics_required",
    "targeted_ms_possible",
    "untargeted_ms_first_recommended",
    "hla_typed_apa_required",
    "tissue_feasibility",
    "expert_feedback_arie_registered",
)


def _base_fields() -> dict[str, Any]:
    return {
        "immunopeptidomics_required": True,
        "targeted_ms_possible": True,
        "untargeted_ms_first_recommended": True,
        "hla_typed_apa_required": True,
        "tissue_feasibility": ("requires APA tumor tissue + HLA typing + "
                               "access to high-quality LC-MS (per Arie Admon)"),
        "expert_feedback_arie_registered": True,
        # Limite de DENSIDAD molecular: un complejo pMHC suele estar a ~100-1000
        # copias/celula -> demasiado baja para teranostica de molecula pequena
        # (F-18/Tc-99m/Lu-177). Solo modalidades de ALTA AVIDEZ son viables.
        "target_density_class": "low_density (pMHC ~100-1000 copies/cell)",
        "modality_constraint": ("high_avidity_only: soluble TCR / bispecific / "
                                "CAR-T; NOT small-molecule theranostic"),
    }


def classify_presentation(candidate: dict[str, Any]) -> dict[str, Any]:
    """Clasifica el estado de presentación de un candidato péptido-HLA.

    Flags esperados (todos opcionales, default conservador):
      immunopeptidomics_observed : bool  (MS directa en APA)
      self_similarity_high       : bool
      wildtype_presentation_likely: bool
      adrenal_risk               : bool
    Devuelve dict con status_color (GREEN/AMBER/RED) + natural_presentation_status
    + campos de la política.
    """
    out = _base_fields()
    if (candidate.get("self_similarity_high") or
            candidate.get("wildtype_presentation_likely") or
            candidate.get("adrenal_risk")):
        out["natural_presentation_status"] = PresentationStatus.SELF_OR_WILDTYPE
        out["status_color"] = "RED"
        out["reason"] = "Self/wild-type/adrenal: no avanzar como neoantígeno."
        return out
    if candidate.get("immunopeptidomics_observed"):
        out["natural_presentation_status"] = PresentationStatus.OBSERVED
        out["status_color"] = "GREEN"
        out["reason"] = "Presentación natural observada por MS en APA."
        return out
    # Solo predicción: AMBER (la mayoría de predichos no se detectan -Arie).
    out["natural_presentation_status"] = (
        PresentationStatus.PREDICTED_ONLY if candidate.get("predictor_supported")
        else PresentationStatus.UNPROVEN)
    out["status_color"] = "AMBER"
    out["reason"] = ("Solo predictores (binding/proc/pMHC/AlphaFold); "
                     "presentación natural NO demostrada (requiere MS).")
    return out


def route_presentation_fields() -> dict[str, Any]:
    """Campos de presentación a nivel de RUTA peptide_hla para el Dynamic Map.

    Por defecto: ningún candidato tiene MS directa -> presentación 'unproven',
    la ruta queda en AMBER de presentación (no GREEN terapéutico).
    """
    fields = _base_fields()
    fields["natural_presentation_status"] = PresentationStatus.UNPROVEN
    fields["presentation_color"] = "AMBER"
    return fields
