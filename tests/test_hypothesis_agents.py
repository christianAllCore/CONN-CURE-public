"""Tests de las 3 ramas-agente de hipotesis (co-expresion / adversarial / readiness).

Verifica honestidad CONSERVADORA (nunca lab-ready), contratos de build_branch_status
para el mapa, y registro en el route registry + roles. Si GSE64957 esta presente,
chequea sanidad biologica (CYP11B2 / MC2R co-varian con el eje).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.coexpression_hypothesis.engine import compute as coexpr_compute  # noqa: E402
from branches.coexpression_hypothesis.report import (  # noqa: E402
    build_branch_status as coexpr_status,
    write_reports as coexpr_write,
)
from branches.adversarial_falsifier.falsifier import falsify  # noqa: E402
from branches.adversarial_falsifier.report import (  # noqa: E402
    build_branch_status as adv_status,
    write_reports as adv_write,
)
from branches.wetlab_readiness.readiness import triage  # noqa: E402
from branches.wetlab_readiness.report import (  # noqa: E402
    build_branch_status as rd_status,
    write_reports as rd_write,
)

FAKE_MODEL = {"model_available": True, "cv_auc": 0.9,
              "coefficients": {"CYP11B2": 0.9, "MC2R": 0.6, "CACNA1D": -0.5,
                               "HTR4": 0.5}}

COEXPR_STATES = {"EXPERT-REVIEW-READY", "AMBER-HYPOTHESIS", "WEAK-HYPOTHESIS",
                 "DISCARD-HYPOTHESIS"}
ADV_VERDICTS = {"SURVIVES-SCRUTINY", "WEAKENED", "LIKELY-FALSE"}
RD_VERDICTS = {"NEEDS-EXTERNAL-EVIDENCE", "WEAK-DEFER"}


# --- Agente 1: co-expresion -------------------------------------------------
def test_coexpression_never_lab_ready():
    res = coexpr_compute()
    for c in res.get("candidates", []):
        assert c["lab_ready"] is False
        assert c["hypothesis_status"] in COEXPR_STATES


def test_coexpression_reports_genome_wide_gap():
    res = coexpr_compute()
    exp = res.get("external_expansion", {})
    assert exp.get("status") == "pending"
    assert "GPL10739" in (exp.get("blocker", "") + exp.get("resource", ""))


def test_coexpression_status_contract():
    coexpr_write()
    st = coexpr_status()
    for key in ("status", "candidate_counts", "readiness_score", "main_blocker"):
        assert key in st
    assert "lab" not in st["main_blocker"].lower() or "lab-ready" in st["main_blocker"].lower()


def test_coexpression_biology_if_data_present():
    res = coexpr_compute()
    if not res.get("available"):
        return  # sin datos GSE64957 en este entorno: no es un fallo
    by_gene = {c["gene"]: c for c in res["candidates"]}
    # MC2R (receptor ACTH esteroidogenico) debe co-variar positivamente con el eje.
    if "MC2R" in by_gene and by_gene["MC2R"]["axis_correlation"] is not None:
        assert by_gene["MC2R"]["axis_correlation"] > 0


# --- Agente 2: adversarial --------------------------------------------------
def test_falsifier_never_lab_ready_and_valid_verdicts():
    res = falsify(model=FAKE_MODEL)
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["lab_ready"] is False
        assert c["falsification_verdict"] in ADV_VERDICTS


def test_falsifier_kills_anti_specific_or_offtarget():
    # Un gen con coef negativo (baja en APA) debe ser refutado o debilitado, nunca
    # quedar como SURVIVES limpio.
    res = falsify(model=FAKE_MODEL)
    by_gene = {c["gene"]: c for c in res["candidates"]}
    if "CACNA1D" in by_gene:
        assert by_gene["CACNA1D"]["falsification_verdict"] != "SURVIVES-SCRUTINY"


def test_falsifier_status_contract():
    adv_write(falsify(model=FAKE_MODEL))
    st = adv_status()
    for key in ("status", "candidate_counts", "readiness_score", "main_blocker"):
        assert key in st


# --- Agente 3: readiness ----------------------------------------------------
def test_readiness_never_ready():
    res = triage(falsify(model=FAKE_MODEL))
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["lab_ready"] is False
        assert c["readiness_verdict"] in RD_VERDICTS
        assert c["readiness_verdict"] != "READY"


def test_readiness_defines_question_not_protocol():
    res = triage(falsify(model=FAKE_MODEL))
    for c in res["candidates"]:
        q = c["cheapest_first_question"]
        assert q.strip().endswith("?")  # es una PREGUNTA
        # nada de pasos accionables de laboratorio
        low = q.lower()
        for forbidden in ("dosis", "mg", "protocolo", "sintesis", "síntesis"):
            assert forbidden not in low


def test_readiness_status_contract():
    rd_write(triage(falsify(model=FAKE_MODEL)))
    st = rd_status()
    for key in ("status", "candidate_counts", "readiness_score", "main_blocker"):
        assert key in st


def test_readiness_lead_priority_is_graduated_and_never_ready():
    res = triage(falsify(model=FAKE_MODEL))
    tiers = {"LEAD-FOR-REVIEW", "WATCH", "DEFER"}
    scores = []
    for c in res["candidates"]:
        assert c["lead_priority_tier"] in tiers
        assert c["lead_priority_tier"] != "READY"
        assert 0.0 <= c["lead_priority_score"] <= 100.0
        scores.append(c["lead_priority_score"])
    # debe SEPARAR candidatos (no todos el mismo score) -> ranking util
    assert len(set(scores)) > 1


def test_likely_false_is_demoted_below_survivor_with_same_axis():
    # Un candidato refutado (LIKELY-FALSE) debe pesar menos que uno que sobrevive,
    # a igual evidencia a favor. (separacion defendible, no inflado)
    from branches.wetlab_readiness.readiness import _lead_priority
    surv, _, _ = _lead_priority(60.0, "SURVIVES-SCRUTINY", "annotated", "medium", [])
    killed, _, _ = _lead_priority(60.0, "LIKELY-FALSE", "annotated", "medium", [])
    assert surv > killed


# --- Agente 2: caveat global (no aplana el ranking) -------------------------
def test_single_dataset_is_global_caveat_not_per_candidate_kill():
    # Sin 2do dataset, la fragilidad es un caveat GLOBAL: no debe impedir que
    # exista al menos un superviviente cuando un candidato pasa las pruebas duras.
    res = falsify(model=FAKE_MODEL)
    assert "global_caveats" in res
    # ningun candidato debe estar 'weakened' por single_dataset_fragility
    for c in res["candidates"]:
        assert "single_dataset_fragility" not in c.get("weakened_by", [])


# --- Agente 1: genome-wide (guarded: requiere mapa descargado) --------------
def test_genome_wide_if_platform_map_present():
    from branches.coexpression_hypothesis.genome_wide import available, compute
    if not available():
        return  # mapa GPL10739 completo no descargado en este entorno: no es fallo
    res = compute(top_n=15, min_abs_corr=0.6, only_new=True)
    if not res.get("available"):
        return
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["lab_ready"] is False
        assert c["is_novel_vs_seed"] is True  # candidatos NUEVOS fuera de la semilla


# --- Integracion: registro de rutas + roles ---------------------------------
def test_agents_registered_in_route_registry():
    from dynamic_map.route_registry import load_route_registry
    ids = {r.route_id for r in load_route_registry()}
    for rid in ("coexpression_hypothesis", "adversarial_falsifier", "wetlab_readiness"):
        assert rid in ids


def test_agents_registered_as_roles():
    from branches.research_roles.roles import ROLES
    role_ids = {r["id"] for r in ROLES}
    for rid in ("hypothesis_expander", "adversarial", "wetlab_readiness"):
        assert rid in role_ids
    # cada nuevo rol declara explicitamente que NO prueba (anti-overclaim)
    for r in ROLES:
        if r["id"] in ("hypothesis_expander", "adversarial", "wetlab_readiness"):
            assert r["not_proves"].strip()
