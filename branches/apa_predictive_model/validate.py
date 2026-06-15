"""validate.py — Reordena candidatos con el modelo APA + señales de seguridad.

Produce, por candidato, los 6 ejes (APA specificity, normal-adrenal penalty,
whole-body off-target penalty, cross-dataset consistency, model importance,
candidate validation score) + estado final y la SIGUIENTE evidencia requerida.

REGLA DURA: NO valida para laboratorio. El estado maximo es GREEN_COMPUTATIONAL /
EXPERT_REVIEW_READY. Nunca asigna lab-ready. No cambia los gates cientificos
existentes; es una capa de RE-RANKING computacional.
"""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Optional

from .cross_dataset import load_independent_datasets, replication_count
from .model import train_apa_model

HERE = Path(__file__).resolve().parent
THERA_EX = HERE.parent / "theranostics" / "examples"
REAL_TARGETS = THERA_EX / "real_targets.csv"
HPA_CROSS = THERA_EX / "hpa_crosscheck.csv"

LEVEL = {"high": 3, "medium": 2, "low": 1, "none": 0, "": 0, "unknown": 0}
INTRACELLULAR = ("mitochond", "nucle", "endoplasmic", "golgi", "cytosol",
                 "cytoplasm", "ribosom", "vesicl")


def _lvl(word: str) -> int:
    return LEVEL.get(str(word or "").strip().lower(), 0)


def _load_hpa() -> dict[str, str]:
    out: dict[str, str] = {}
    if HPA_CROSS.exists():
        for r in csv.DictReader(HPA_CROSS.open(encoding="utf-8", newline="")):
            out[str(r.get("gene", "")).strip().upper()] = (
                r.get("hpa_plasma_membrane") or "unknown").strip().lower()
    return out


def _surface_evidence(subcellular: str, hpa_pm: str) -> str:
    """confirmed (HPA plasma membrane) | annotated (anotacion del target, sin HPA) |
    no (intracelular / HPA no) | unknown. 'annotated' NO es confirmacion de HPA."""
    sub = str(subcellular or "").lower()
    if hpa_pm == "yes":
        return "confirmed"                       # HPA confirma membrana plasmatica
    if hpa_pm == "no" or any(k in sub for k in INTRACELLULAR):
        return "no"
    if "plasma membrane" in sub or "cell membrane" in sub:
        return "annotated"                       # anotacion del target; HPA no caracteriza
    return "unknown"


def _band(value: float, hi: float, mid: float) -> str:
    if value >= hi:
        return "high"
    if value >= mid:
        return "medium"
    return "low"


def validate_candidates(targets_csv: Optional[str] = None,
                        model: Optional[dict] = None) -> dict:
    model = model or train_apa_model() or {"model_available": False}
    coefs = model.get("coefficients", {}) if model.get("model_available") else {}
    hpa = _load_hpa()
    datasets = load_independent_datasets()  # 2do (GSE156931) + 3ro (GSE60042)
    path = Path(targets_csv) if targets_csv else REAL_TARGETS
    targets = list(csv.DictReader(path.open(encoding="utf-8", newline="")))

    rows = []
    for t in targets:
        gene = str(t.get("gene", "")).strip().upper()
        coef = coefs.get(gene)
        try:
            fold = float(t.get("apa_vs_normal_log2") or "nan")
        except ValueError:
            fold = float("nan")

        # 1) APA specificity (modelo si hay; si no, diferencial como proxy)
        if coef is not None:
            if coef <= -0.15:
                apa_spec = "negative"
            else:
                apa_spec = _band(coef, 0.40, 0.15)
            spec_src = "model_coef"
        else:
            f = 0.0 if fold != fold else fold
            apa_spec = "negative" if f <= -0.15 else _band(f, 1.0, 0.5)
            spec_src = "differential_proxy"

        # 2) normal-adrenal penalty / 3) whole-body off-target / 5) model importance
        na_pen = {3: "high", 2: "medium"}.get(_lvl(t.get("normal_adrenal_expression")), "low")
        offt = max(_lvl(t.get("heart_expression")), _lvl(t.get("kidney_expression")),
                   _lvl(t.get("liver_expression")), _lvl(t.get("cns_expression")))
        offt_pen = {3: "high", 2: "medium"}.get(offt, "low")
        importance = "n/a" if coef is None else _band(abs(coef), 0.40, 0.15)
        # 4) consistencia cross-dataset (ahora TRIPLE: 2do + 3ro independientes).
        #    consistency = veredicto agregado; discordante si CUALQUIER dataset opone.
        primary_dir = coef if coef is not None else (None if fold != fold else fold)
        rep = replication_count(gene, primary_dir, datasets)
        if rep["discordant"] > 0:
            consistency = "discordant"
        elif rep["triple"]:
            consistency = "triple_confirmed"
        elif rep["confirmed"] > 0:
            consistency = "confirmed"
        elif rep["available"] > 0:
            consistency = "weak"
        else:
            consistency = "not_available"
        surface = _surface_evidence(t.get("subcellular_location", ""), hpa.get(gene, "unknown"))

        # 6) candidate validation score (0-100, COMPUTACIONAL)
        pts = {"high": 40, "medium": 25, "low": 10, "negative": 0}[apa_spec]
        pts -= {"high": 22, "medium": 10, "low": 0}[na_pen]
        pts -= {"high": 25, "medium": 12, "low": 0}[offt_pen]
        pts += {"confirmed": 15, "annotated": 12, "unknown": 5, "no": 0}[surface]
        pts += {"high": 10, "medium": 5, "low": 0, "n/a": 0}[importance]
        pts += {"triple_confirmed": 10, "confirmed": 6, "discordant": -10,
                "weak": 0, "not_available": 0}[consistency]
        score = max(0, min(100, pts))

        # estado final (NUNCA lab-ready; tope GREEN_COMPUTATIONAL).
        # GREEN exige superficie CONFIRMADA por HPA (no solo anotacion) y sin
        # discordancia. EXPERT-REVIEW-READY (condicionado) admite superficie
        # ANOTADA pero deja la confirmacion como evidencia faltante.
        if apa_spec == "negative" or offt_pen == "high":
            status = "RED"
        elif (score >= 60 and surface == "confirmed" and offt_pen == "low"
              and na_pen != "high" and consistency != "discordant"):
            status = "GREEN-COMPUTATIONAL"
        elif (score >= 40 and apa_spec in ("high", "medium")
              and surface in ("confirmed", "annotated") and consistency != "discordant"):
            status = "EXPERT-REVIEW-READY"
        else:
            status = "AMBER-HYPOTHESIS"

        # siguiente evidencia
        need = []
        if surface == "annotated":
            need.append("confirmar superficie por IHC/HPA (anotada, NO confirmada)")
        elif surface != "confirmed":
            need.append("IHC/proteina de superficie")
        if na_pen == "high":
            need.append("contraste real vs adrenal normal (PET/IHC)")
        if consistency in ("not_available", "weak"):
            need.append("más datasets APA independientes (consistencia)")
        elif consistency == "discordant":
            need.append("resolver DISCORDANCIA entre datasets independientes")
        need.append("revision experta")
        next_evidence = "; ".join(need)

        # Por que este estado (legible, para mostrar en la interfaz)
        if status == "RED":
            if apa_spec == "negative":
                why = "RED: coeficiente NEGATIVO (baja en APA vs adrenal normal; no especifico)."
            elif offt_pen == "high":
                why = "RED: off-target ALTO en tejido critico (corazon/CNS/rinon/higado)."
            else:
                why = "RED: score bajo por penalizaciones combinadas."
        elif status == "GREEN-COMPUTATIONAL":
            why = ("GREEN_COMPUTATIONAL: superficie CONFIRMADA (HPA) + off-target bajo + "
                   "sin discordancia. Solo computacional, NO lab-ready.")
        elif status == "EXPERT-REVIEW-READY":
            why = (f"EXPERT_REVIEW_READY (condicionado): especificidad {apa_spec}, "
                   f"superficie {surface}. Hipotesis para experto, NO validada.")
        else:
            why = "AMBER_HYPOTHESIS: senal mixta / evidencia incompleta; vigilar."
        why_not_primary = ("No hay 'primary'/lab-ready por diseno: requiere evidencia "
                           "EXTERNA (IHC / MS / 2do dataset) + revision experta.")

        rows.append({
            "gene": gene,
            "apa_specificity": apa_spec,
            "model_coef": None if coef is None else round(coef, 3),
            "spec_source": spec_src,
            "why_status": why,
            "why_not_primary": why_not_primary,
            "normal_adrenal_penalty": na_pen,
            "whole_body_offtarget_penalty": offt_pen,
            "cross_dataset_consistency": consistency,
            "cross_dataset_confirmed_n": rep["confirmed"],
            "cross_dataset_discordant_n": rep["discordant"],
            "cross_dataset_available_n": rep["available"],
            "cross_dataset_triple": rep["triple"],
            "model_importance": importance,
            "surface_evidence": surface,
            "candidate_validation_score": score,
            "final_status": status,
            "lab_ready": False,
            "next_evidence_needed": next_evidence,
        })

    rows.sort(key=lambda r: (-r["candidate_validation_score"], r["gene"]))
    return {"model": {k: model.get(k) for k in (
        "model_available", "dataset", "n_apa", "n_normal", "n_patients",
        "cv", "cv_auc", "cv_accuracy", "regularization", "caveats")},
        "candidates": rows}
