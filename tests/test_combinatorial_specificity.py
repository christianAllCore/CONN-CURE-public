"""Contratos del proponedor AND-gate: honesto, solo hipótesis, sin lab_ready."""
from branches.combinatorial_specificity import engine


def test_pairs_are_hypotheses_never_lab_ready():
    for p in engine.build_pairs():
        assert p["lab_ready"] is False
        assert p["max_status"] == "hypothesis-needs-coexpression-data"
        assert len(p["pair"]) == 2
        for k in ("rationale", "data_needed", "cheapest_test", "kill_criterion"):
            assert p[k]


def test_summary_serializable_and_capped():
    import json
    s = engine.build_summary()
    json.dumps(s)
    assert len(s["proposed_pairs"]) <= engine.MAX_PAIRS
    # cada par sale del pool de superficie
    pool = set(s["surface_pool"])
    for p in s["proposed_pairs"]:
        assert set(p["pair"]).issubset(pool)


def test_disclaimer_demands_coexpression_proof():
    s = engine.build_summary()
    low = (s["disclaimer"] + " " + s["concept"]).lower()
    assert "co-expres" in low or "co-occurrence" in low or "coexpres" in low or "single-cell" in low or "co-expression" in low
