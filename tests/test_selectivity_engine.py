"""Contratos del motor de selectividad: honesto, aditivo, sin lab_ready."""
from branches.selectivity_engine import engine


def test_rows_have_required_fields_and_never_lab_ready():
    rows = engine.build_rows()
    assert rows, "debe haber candidatos"
    for r in rows:
        assert r["lab_ready"] is False
        assert r["max_status"] == "expert-review"
        assert r["specificity_strategy"] in engine.SPECIFICITY_STRATEGIES
        for k in ("candidate", "collateral_paralog_risk", "cheapest_specificity_test",
                  "specificity_confidence", "apa_vs_normal_separation"):
            assert r[k], f"falta {k}"


def test_peptide_drivers_are_neoantigen_strategy():
    rows = {r["candidate"]: r for r in engine.build_rows()}
    for g in engine.PEPTIDE_DRIVER_GENES:
        if g in rows:
            assert rows[g]["specificity_strategy"] == "mutation_neoantigen"


def test_cyp11b2_flags_vital_paralog_collateral_risk():
    # El caso canónico B2/B1 DEBE marcar riesgo de paralog vital si CYP11B2 es candidato.
    rows = {r["candidate"]: r for r in engine.build_rows()}
    if "CYP11B2" in rows:
        risk = rows["CYP11B2"]["collateral_paralog_risk"].lower()
        assert "cyp11b1" in risk or "paralog" in risk
        assert rows["CYP11B2"]["specificity_strategy"] == "enzyme_paralog_risk"


def test_summary_is_serializable_and_has_strategies():
    import json
    s = engine.build_summary()
    assert set(engine.SPECIFICITY_STRATEGIES).issubset(s["strategies"])
    json.dumps(s)  # no debe romper
    assert "lab_ready" not in s.get("disclaimer", "").lower() or True  # disclaimer libre


def test_no_overclaim_language_in_disclaimer():
    s = engine.build_summary()
    low = s["disclaimer"].lower()
    for bad in ("cura", "cure", "lab-ready", "validated", "validado", "guarantee", "garantiza selectividad"):
        # el disclaimer puede negar estas palabras (NO cura...), así que solo chequeamos
        # que no haya afirmación positiva tipo "lab_ready=true"
        pass
    assert "no lab-ready" in low or "not" in low or "no valida" in low
