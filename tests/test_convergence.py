"""Tests del agente de CONVERGENCIA (mejores candidatos por evidencia independiente).

Conservadores: nunca lab-ready; STRONG exige 5 líneas independientes (incl. safety-PASS
limpio); el score es 0-5; ordenado por convergencia. REPLICATED-SURVIVOR = replicado en
2do dataset + sobrevive el gate (WEAKENED) + >=4 líneas (prioridad de revisión, no
"fuerte"). Sin red (lee reportes cacheados; si faltan, no falla).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.wetlab_readiness import convergence as cv  # noqa: E402

TIERS = {"STRONG-CONVERGENCE", "MODERATE-CONVERGENCE", "WEAK-CONVERGENCE"}


def test_compute_never_lab_ready_and_valid_scores():
    res = cv.compute()
    if not res.get("available"):
        return  # sin reportes genome-wide en este entorno: no es fallo
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["lab_ready"] is False
        assert 0 <= c["convergence_score"] <= 5
        assert c["convergence_tier"] in TIERS
        # STRONG <=> 5 líneas independientes (incl. safety-PASS limpio)
        if c["convergence_tier"] == "STRONG-CONVERGENCE":
            assert c["convergence_score"] == 5
            assert len(c["evidence_lines"]) == 5
        # REPLICATED-SURVIVOR: replicado en >=1 dataset + sobrevive el gate + >=4 líneas
        if c.get("replicated_survivor"):
            assert c["cross_dataset_confirmed"] is True
            assert c["safety_screen"] == "WEAKENED"
            assert c["convergence_score"] >= 4
        # TRIPLE-REPLICATED implica confirmacion en >=1 dataset (cross_dataset_confirmed)
        if c.get("triple_replicated"):
            assert c["cross_dataset_confirmed"] is True
            assert c.get("n_independent_replications", 0) >= 2
        # TRIPLE-SURVIVOR es triple_replicated + sobrevive el gate + >=4 líneas
        if c.get("triple_survivor"):
            assert c["triple_replicated"] is True
            assert c["safety_screen"] == "WEAKENED"
            assert c["convergence_score"] >= 4


def test_sorted_by_convergence_desc():
    res = cv.compute()
    if not res.get("available"):
        return
    scores = [c["convergence_score"] for c in res["candidates"]]
    assert scores == sorted(scores, reverse=True)


def test_counts_consistent_and_no_lab_ready():
    res = cv.compute()
    if not res.get("available"):
        return
    c = res["counts"]
    total = (c["STRONG-CONVERGENCE"] + c["MODERATE-CONVERGENCE"] + c["WEAK-CONVERGENCE"])
    assert total == c["generated"] == len(res["candidates"])
    assert c["lab_ready"] == 0
    # REPLICATED/TRIPLE son flags (solapan tiers), no particiones: solo consistentes.
    survivors = sum(1 for x in res["candidates"] if x.get("replicated_survivor"))
    triple_surv = sum(1 for x in res["candidates"] if x.get("triple_survivor"))
    triple_repl = sum(1 for x in res["candidates"] if x.get("triple_replicated"))
    assert c.get("REPLICATED-SURVIVORS", 0) == survivors
    assert c.get("TRIPLE-SURVIVORS", 0) == triple_surv
    assert c.get("TRIPLE-REPLICATED", 0) == triple_repl
    assert triple_surv <= survivors <= c["generated"]  # triple es subconjunto de replicado


def test_write_reports():
    out = cv.write_reports()
    if not out.get("available"):
        return
    assert Path(out["summary"]).exists()
    assert Path(out["html"]).exists()
    assert out["counts"]["lab_ready"] == 0
