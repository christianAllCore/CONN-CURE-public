"""Scoring + clasificación por MODALIDAD para candidatos teranósticos.

Cambio clave (auditoría 2026-06): no hay un único GREEN global. Se separan:
  - safety_color        : off-target/cortisol/vital (seguridad pura)
  - window (contraste)  : APA vs adrenal normal (diferencial, no absoluto)
  - imaging/delivery/silencing/ablation_status : por modalidad
  - theranostic_readiness : madurez real (LOW/MEDIUM/HIGH)
  - ligand_evidence     : clinical_tracer > measured_binding > literatura/scaffold/conceptual

Reglas honestas: delivery NUNCA puede ser GREEN sin evidencia de internalización
(que no tenemos) y sin ligando fuerte; "alto en APA" no basta: hace falta CONTRASTE
vs adrenal normal (diff_window). El composite 0-100 se conserva como señal
secundaria, pero el titular es readiness + estados por modalidad.
"""
from __future__ import annotations
from typing import Any

from .._common.candidate_schema import MaturityLevel
from .._common.safety_gate_base import GateStatus
from .ligand_finder import STRONG_LIGAND_EVIDENCE

COMPOSITE_WEIGHTS = {
    "human_safety": 0.25,
    "selectivity_vs_normal_adrenal": 0.20,
    "localization_potential": 0.20,
    "apa_relevance": 0.10,
    "experimental_feasibility": 0.10,
    "cost_accessibility": 0.10,
    "universality": 0.05,
}
REVERSIBILITY_BY_MODALITY = {
    "imaging": 100, "small_molecule": 70, "peptide": 70,
    "nanobody": 60, "antibody": 45, "silencing": 30, "unknown": 40,
}
_SAFETY_TO_SCORE = {GateStatus.GREEN: 100, GateStatus.AMBER: 60,
                    GateStatus.RED: 20, GateStatus.BLACK: 0, GateStatus.UNKNOWN: 40}
_SAFETY_TO_COLOR = {GateStatus.GREEN: "GREEN", GateStatus.AMBER: "AMBER",
                    GateStatus.RED: "RED", GateStatus.BLACK: "BLACK", GateStatus.UNKNOWN: "GRAY"}
_AFFINITY = {"high": 3, "medium": 2, "low": 1, "unknown": 0, "": 0}
_ACCESS = {"high": 2, "medium": 1, "low": 0, "none": -1, "unknown": 0}
G, A, R, U = GateStatus.GREEN, GateStatus.AMBER, GateStatus.RED, GateStatus.UNKNOWN


def _clamp(v: float) -> float:
    return float(max(0.0, min(100.0, round(v, 1))))


def modality_statuses(target: dict[str, Any], ligand: dict[str, Any] | None,
                      gates: dict[str, str]) -> dict[str, Any]:
    """Estados por modalidad + readiness. NO un solo GREEN global."""
    off = GateStatus.worst_of([gates.get("cyp11b1_cortisol", U),
                               gates.get("vital_off_target", U)])
    window = gates.get("normal_adrenal_window", U)
    surface = bool(target.get("surface_accessible", False))
    lig_class = str(ligand.get("evidence_class", "conceptual")) if ligand else "none"
    strong = lig_class in STRONG_LIGAND_EVIDENCE
    permeable = bool(ligand) and str(ligand.get("modality")) == "small_molecule"
    has_lig = ligand is not None
    fold = target.get("apa_vs_normal_log2")

    # Fondo anatomico ABSOLUTO: aunque el diferencial APA/normal sea positivo, si
    # el blanco esta ALTO en adrenal normal, toda la glandula "se enciende" y no
    # hay contraste para un tumor pequeno (MC2R = receptor ACTH en zona fasciculata).
    # B: usa el fondo PROTEICO in-situ (Dimension 5) si existe; si no, el RNA bulk.
    high_background = int(target.get("normal_adrenal_level_effective",
                                     target.get("normal_adrenal_level", 0))) >= 3

    # A: densidad molecular (radioligando de baja masa necesita alta densidad de
    # copias/celula; pMHC ~100-1000 copias = baja densidad -> sin senal in vivo).
    density = str(target.get("target_density", "") or "").strip().lower()
    low_density = density in {"low", "none"}
    # A: co-blanco de superficie para dirigir el vehiculo (LNP) a un intracelular.
    surface_cotarget = bool(str(target.get("surface_cotarget", "") or "").strip())
    # A: riesgo de ACTIVACION FUNCIONAL — un ligando AGONISTA sobre un receptor de
    # senalizacion (p.ej. MC2R/ACTH-R) estimula la via (cortisol/cAMP) -> NO terapia.
    fc = str(ligand.get("functional_class", "") or "").strip().lower() if ligand else ""
    agonist = fc == "agonist"
    # A: CROSSFIRE fisico — emisores beta de largo rango (Lu-177 ~2 mm, Y-90 ~11 mm)
    # destruyen la corteza adrenal sana (espesor 2-4 mm) por vecindad -> Addison.
    iso = str(ligand.get("radio_label_feasible", "") or "").strip().lower() if ligand else ""
    long_range_beta = iso in {"lu177", "lu-177", "y90", "y-90"}
    short_range_alpha = iso in {"ac225", "ac-225", "at211", "pb212"}

    # --- Imagen: ligando + contraste + bajo fondo + densidad + no-agonista ---
    if off == R or window == R or not has_lig:
        imaging = R
    elif not surface and not permeable:
        imaging = R                      # intracelular sin tracer permeable
    elif low_density:
        imaging = A                      # densidad insuficiente para radioligando
    elif (window == G and off == G and (surface or permeable)
          and not high_background and not agonist):
        imaging = G
    else:
        imaging = A                      # fondo adrenal alto (MC2R) o agonista

    # --- Delivery dirigido: superficie + ligando FUERTE + densidad + internalización
    # + NO agonista (sin evidencia de internalizacion -> nunca GREEN) ---
    if imaging == R or not surface or low_density or agonist:
        delivery = R
    elif not strong:
        delivery = R if window != G else A
    else:
        delivery = A                     # falta evidencia de internalización

    # --- Silenciamiento: intracelular requiere CO-BLANCO de superficie para
    # dirigir el LNP/siRNA; agonista nunca ---
    if off == R or window == R or agonist:
        silencing = R
    elif not surface and not surface_cotarget:
        silencing = R                    # CYP11B2 sin co-blanco de superficie
    else:
        silencing = A

    # --- Ablación/"misil": ventana + seguridad + ligando fuerte + densidad +
    # isotopo de CORTO rango (alfa) para evitar crossfire en organo milimetrico +
    # no-agonista ---
    ablation = A if (window == G and off == G and strong and surface
                     and not low_density and not high_background
                     and not agonist and short_range_alpha) else R

    # --- Readiness global (madurez real) ---
    try:
        f = float(fold) if fold is not None else None
    except (TypeError, ValueError):
        f = None
    if imaging == G and strong and f is not None and f >= 1.0:
        readiness = "HIGH"
    elif imaging == G or (imaging == A and f is not None and f >= 0.5):
        readiness = "MEDIUM"
    else:
        readiness = "LOW"

    apa_lvl = int(target.get("apa_level", 0))
    coverage = "subtype/patient-specific" if apa_lvl <= 1 else "cohort-level"

    use = [m for m, st in (("imaging", imaging), ("targeted_delivery", delivery),
                           ("silencing", silencing)) if st != R] or ["target_only"]
    return {
        "imaging_status": _SAFETY_TO_COLOR[imaging],
        "delivery_status": _SAFETY_TO_COLOR[delivery],
        "silencing_status": _SAFETY_TO_COLOR[silencing],
        "ablation_status": _SAFETY_TO_COLOR[ablation],
        "theranostic_readiness": readiness,
        "coverage": coverage,
        "ligand_evidence": lig_class,
        "safety_color": _SAFETY_TO_COLOR[off],     # off-target puro
        "window_status": _SAFETY_TO_COLOR[window],
        "use_case": "+".join(use),
        "_off": off, "_imaging": imaging,
    }


def score_candidate(target: dict[str, Any], ligand: dict[str, Any] | None,
                    gates: dict[str, str]) -> dict[str, Any]:
    apa = int(target.get("apa_level", 0))
    normal = int(target.get("normal_adrenal_level", 0))
    surface = bool(target.get("surface_accessible", False))
    aff = _AFFINITY.get(str(ligand.get("known_affinity", "")).lower(), 0) if ligand else 0
    acc = _ACCESS.get(str(ligand.get("radio_access", "")).lower(), 0) if ligand else 0

    mod = modality_statuses(target, ligand, gates)
    off = mod["_off"]

    sub = {}
    sub["apa_relevance"] = _clamp(apa / 3 * 100)
    sub["selectivity_vs_normal_adrenal"] = _clamp(max(0, apa - normal) / 3 * 100)
    sub["human_safety"] = float(_SAFETY_TO_SCORE.get(off, 40))
    sub["localization_potential"] = _clamp(
        (40 if surface else 0) + aff * 10 + max(0, acc) * 15)
    sub["cost_accessibility"] = _clamp(
        {2: 100, 1: 60, 0: 30, -1: 10}.get(acc, 10) if ligand else 10)
    sub["universality"] = _clamp(90 if target.get("apa_enriched") else 60)
    sub["experimental_feasibility"] = _clamp(
        (30 if surface else 0) + aff * 12 + max(0, acc) * 12 + (10 if ligand else 0))

    composite = _clamp(sum(sub[k] * w for k, w in COMPOSITE_WEIGHTS.items()))

    out = {
        "THERANOSTIC_FEASIBILITY_SCORE": composite,
        "maturity_level": MaturityLevel.from_score(composite),
        "sub_scores": sub,
    }
    out.update({k: v for k, v in mod.items() if not k.startswith("_")})
    return out
