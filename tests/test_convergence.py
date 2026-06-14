"""Tests del agente de CONVERGENCIA (mejores candidatos por evidencia independiente).

Conservadores: nunca lab-ready; STRONG exige 4 líneas independientes; el score es
0-4; ordenado por convergencia. Sin red (lee reportes cacheados; si faltan, no falla).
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
        assert 0 <= c["convergence_score"] <= 4
        assert c["convergence_tier"] in TIERS
        # STRONG <=> 4 líneas independientes
        if c["convergence_tier"] == "STRONG-CONVERGENCE":
            assert c["convergence_score"] == 4
            assert len(c["evidence_lines"]) == 4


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


def test_write_reports():
    out = cv.write_reports()
    if not out.get("available"):
        return
    assert Path(out["summary"]).exists()
    assert Path(out["html"]).exists()
    assert out["counts"]["lab_ready"] == 0
