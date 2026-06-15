"""Tests del APA Predictive Model (capa de re-ranking COMPUTACIONAL).

Verifica honestidad (nunca lab-ready), reglas conservadoras y, si los datos
GSE64957 estan presentes, sanidad biologica del modelo (CYP11B2 positivo).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.apa_predictive_model import data_loader  # noqa: E402
from branches.apa_predictive_model.validate import validate_candidates  # noqa: E402
from branches.apa_predictive_model.report import build_branch_status  # noqa: E402

ALLOWED = {"RED", "AMBER-HYPOTHESIS", "GREEN-COMPUTATIONAL", "EXPERT-REVIEW-READY"}
FAKE_MODEL = {"model_available": True, "cv_auc": 0.9,
              "coefficients": {"CYP11B2": 0.9, "MC2R": 0.6, "CACNA1D": -0.5}}


def test_validate_is_never_lab_ready():
    res = validate_candidates(model=FAKE_MODEL)
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["lab_ready"] is False
        assert c["final_status"] in ALLOWED
        assert "lab" not in c["final_status"].lower() or c["final_status"] != "LAB-READY"


def test_green_computational_requires_confirmed_surface():
    # GREEN_COMPUTATIONAL exige superficie CONFIRMADA por HPA (no solo anotada).
    res = validate_candidates(model=FAKE_MODEL)
    for c in res["candidates"]:
        if c["final_status"] == "GREEN-COMPUTATIONAL":
            assert c["surface_evidence"] == "confirmed"
            assert c["whole_body_offtarget_penalty"] == "low"
            assert c["cross_dataset_consistency"] != "discordant"


def test_cross_dataset_axis_present_and_honest():
    # consistencia agregada sobre datasets independientes (2do + 3ro). triple_confirmed
    # = confirmado en todos los disponibles (>=2); discordant si CUALQUIERA opone.
    res = validate_candidates(model=FAKE_MODEL)
    vals = {c["cross_dataset_consistency"] for c in res["candidates"]}
    assert vals <= {"triple_confirmed", "confirmed", "discordant", "weak", "not_available"}
    # honesto: si hay discordancia en algun dataset, no puede figurar como confirmado.
    for c in res["candidates"]:
        if c["cross_dataset_discordant_n"] > 0:
            assert c["cross_dataset_consistency"] == "discordant"


def test_negative_coef_is_demoted_to_red():
    # gen con coeficiente negativo (baja en APA) -> RED
    res = validate_candidates(model={"model_available": True, "coefficients": {"CACNA1D": -0.5}})
    by = {c["gene"]: c for c in res["candidates"]}
    assert by["CACNA1D"]["final_status"] == "RED"


def test_build_branch_status_never_primary():
    s = build_branch_status()
    assert s["candidate_counts"]["primary"] == 0
    assert "lab" not in str(s.get("next_action", "")).lower() or "no" in str(s.get("main_blocker", "")).lower()


def test_dossier_is_non_confidential_and_has_ledger():
    from branches.apa_predictive_model.dossier import build_markdown
    import re
    md = build_markdown(validate_candidates(model=FAKE_MODEL))
    assert "evidence-debt" in md.lower()
    assert "MATAR" in md and "SUBIR" in md          # qué lo mataría / subiría
    assert "lab_ready=False" in md
    forbidden = re.compile(r"\b(cura|vacuna|tratamiento|terapia|validado|validada|probado)\b",
                           re.IGNORECASE)
    assert forbidden.search(md) is None


@pytest.mark.skipif(not data_loader.available(),
                    reason="GSE64957 matrix no presente (datos opcionales)")
def test_model_trains_and_is_biologically_sane():
    from branches.apa_predictive_model.model import train_apa_model
    m = train_apa_model()
    assert m.get("model_available") is True
    if m.get("cv_auc") is not None:
        assert 0.0 <= m["cv_auc"] <= 1.0
    # CYP11B2 (aldosterona sintasa) debe salir UP en APA (coeficiente positivo)
    assert m["coefficients"]["CYP11B2"] > 0
