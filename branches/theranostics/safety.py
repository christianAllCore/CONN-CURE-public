"""Safety gates específicos de la rama Teranóstica.

Un blanco teranóstico debe pasar gates MÁS duros que un péptido, porque la
molécula podría unirse físicamente a tejido sano. Todos los chequeos son
in silico sobre la metadata de expresión/localización provista.

Reusa la infraestructura común (`branches/_common/safety_gate_base.py`):
GateStatus (green/amber/red/black) y GateResult.
"""
from __future__ import annotations
from typing import Any

from .._common.safety_gate_base import GateStatus, GateResult
from .config import load_config


def _normal_adrenal_window_gate(t: dict[str, Any], cfg: dict) -> GateResult:
    # Si hay contraste medido APA vs adrenal normal (mismo estudio, p.ej.
    # GSE64957 APA vs ZG/ZF), la VENTANA real es el diferencial, no la
    # ausencia absoluta: un tumor adrenal comparte expresión con cortex normal,
    # y la imagen/teranóstica se basa en contraste (p.ej. CYP11B2 +2.71 log2).
    diff = t.get("apa_vs_normal_log2")
    if diff is not None:
        hi = float(cfg.get("diff_window_high", 1.0))
        red = float(cfg.get("diff_window_red", 0.0))
        if diff >= hi:
            return GateResult("normal_adrenal_window", GateStatus.GREEN,
                              f"Contraste APA>>adrenal normal (log2 {diff:+.2f}): "
                              "ventana diferencial plausible.")
        if diff > red:
            return GateResult("normal_adrenal_window", GateStatus.AMBER,
                              f"Contraste APA vs adrenal normal modesto "
                              f"(log2 {diff:+.2f}): ventana incierta.",
                              rescue_possible=True)
        return GateResult("normal_adrenal_window", GateStatus.RED,
                          f"Sin contraste: igual/mayor en adrenal normal "
                          f"(log2 {diff:+.2f}).",
                          required_data=["Confirmar diferencial APA vs glomerulosa"])

    lvl = int(t.get("normal_adrenal_level", 0))
    known = bool(t.get("normal_adrenal_known", False))
    if lvl >= 3:
        return GateResult("normal_adrenal_window", GateStatus.RED,
                          "Blanco también alto en adrenal normal: sin ventana.",
                          required_data=["APA vs normal adrenal expression"])
    if not known:
        return GateResult("normal_adrenal_window", GateStatus.AMBER,
                          "Expresión en adrenal normal NO verificada (falta HPA/GTEx).",
                          rescue_possible=True,
                          required_data=["Adrenal gland expression (HPA/GTEx)"])
    if lvl == 2:
        if cfg.get("normal_adrenal_medium_is_red"):
            return GateResult("normal_adrenal_window", GateStatus.RED,
                              "Expresión media en adrenal normal (modo estricto).")
        return GateResult("normal_adrenal_window", GateStatus.AMBER,
                          "Expresión media en adrenal normal: ventana incierta.",
                          rescue_possible=True,
                          required_data=["Cuantificación APA/glomerulosa normal"])
    return GateResult("normal_adrenal_window", GateStatus.GREEN,
                      "Baja/ausente en adrenal normal: ventana plausible.")


def _cortisol_cyp11b1_gate(t: dict[str, Any], cfg: dict) -> GateResult:
    if bool(t.get("cyp11b1_related", False)):
        return GateResult("cyp11b1_cortisol", GateStatus.RED,
                          "Relacionado a CYP11B1/cortisol: riesgo endocrino grave.",
                          required_data=["Selectividad CYP11B2 vs CYP11B1"])
    return GateResult("cyp11b1_cortisol", GateStatus.GREEN,
                      "Sin relación CYP11B1/cortisol declarada.")


def _vital_off_target_gate(t: dict[str, Any], cfg: dict) -> GateResult:
    lvl = int(t.get("critical_organ_max", 0))
    known = bool(t.get("critical_organ_known", False))
    if lvl >= 3:
        return GateResult("vital_off_target", GateStatus.RED,
                          "Expresión alta en órgano vital (corazón/riñón/hígado/SNC).",
                          required_data=["Perfil whole-body (GTEx/HPA)"])
    if not known:
        return GateResult("vital_off_target", GateStatus.AMBER,
                          "Perfil whole-body NO verificado (falta GTEx/HPA).",
                          rescue_possible=True,
                          required_data=["Heart/kidney/liver/CNS expression (GTEx)"])
    if lvl == 2:
        if cfg.get("vital_organ_medium_is_red"):
            return GateResult("vital_off_target", GateStatus.RED,
                              "Expresión media en órgano vital (modo estricto).")
        return GateResult("vital_off_target", GateStatus.AMBER,
                          "Expresión media en órgano vital: revisar margen.",
                          rescue_possible=True)
    return GateResult("vital_off_target", GateStatus.GREEN,
                      "Bajo en órganos vitales evaluados.")


def _surface_accessibility_gate(t: dict[str, Any], cfg: dict) -> GateResult:
    if bool(t.get("surface_accessible", False)):
        return GateResult("surface_accessibility", GateStatus.GREEN,
                          "Blanco de superficie/accesible para unión extracelular.")
    return GateResult("surface_accessibility", GateStatus.AMBER,
                      "Intracelular: requiere vehículo de entrega; no apto a "
                      "unión extracelular directa (queda como ruta silencing).",
                      rescue_possible=True,
                      required_data=["Confirmar localización subcelular (UniProt/CSPA)"])


GATES = (
    _normal_adrenal_window_gate,
    _cortisol_cyp11b1_gate,
    _vital_off_target_gate,
    _surface_accessibility_gate,
)


def evaluate_target_safety(t: dict[str, Any]) -> tuple[str, list[GateResult]]:
    """Aplica todos los gates teranósticos. Devuelve (peor_status, resultados)."""
    cfg = load_config()
    results = [gate(t, cfg) for gate in GATES]
    worst = GateStatus.worst_of([r.status for r in results])
    return worst, results
