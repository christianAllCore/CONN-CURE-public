"""Contratos de la rama diagnostica: honesta, accesible, sin lab_ready."""
from branches.diagnostic_stratification import engine


def test_rows_never_lab_ready_and_expert_review():
    rows = engine.build_rows()
    assert rows
    for r in rows:
        assert r["lab_ready"] is False
        assert r["max_status"] == "expert-review"
        assert r["validation_needed"]


def test_kcnj5_high_hybrid_steroids():
    rows = {r["subtype"]: r for r in engine.build_rows()}
    assert rows["KCNJ5"]["hybrid_steroids"] == "high"
    assert rows["CACNA1D_ATP1A1_ATP2B3"]["hybrid_steroids"] == "low"


def test_summary_key_analyte_and_accessibility():
    s = engine.build_summary()
    import json
    json.dumps(s)
    assert "18-oxocortisol" in s["key_analyte"]
    methods = " ".join(a["method"] for a in s["accessibility"]).lower()
    assert "lc-ms" in methods and ("avs" in methods or "metomidate" in methods or "metomidato" in methods)


def test_disclaimer_not_diagnostic():
    s = engine.build_summary()
    low = s["disclaimer"].lower()
    assert "no" in low and ("diagnostic" in low or "diagnostico" in low)
