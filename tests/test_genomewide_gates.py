"""Tests del cribado de seguridad genome-wide (off-target GTEx + superficie).

Conservadores: nunca lab-ready, veredictos válidos, y el clasificador de superficie
y nivel TPM se comportan como se espera. Offline-only (no red).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.coexpression_hypothesis import genome_wide_gates as gg  # noqa: E402

VERDICTS = {"PASSES-SCREENING", "WEAKENED-AT-GATES", "FAILS-GATES"}


def test_surface_classifier():
    assert gg._surface_status("Cell membrane") == "yes"
    assert gg._surface_status("Secreted") == "yes"
    assert gg._surface_status("Mitochondrion inner membrane") == "no"
    assert gg._surface_status("Nucleus") == "no"
    assert gg._surface_status("Cytoplasm") == "no"
    assert gg._surface_status("") == "unknown"
    assert gg._surface_status("Membrane") == "unknown"


def test_level_bands():
    # thresholds por defecto (1, 10, 50)
    assert gg._level(100.0) == "high"
    assert gg._level(20.0) == "medium"
    assert gg._level(5.0) == "low"
    assert gg._level(0.2) == "none"


def test_run_offline_verdicts_and_never_lab_ready():
    res = gg.run(online=False)
    if not res.get("available"):
        return  # sin barrido genome-wide en este entorno: no es fallo
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["gate_verdict"] in VERDICTS
        assert c["lab_ready"] is False
        # Offline reutiliza el cache de UniProt (dato real, sin red): puede haber PASSES
        # si la superficie esta cacheada. INVARIANTE DURO: PASSES exige superficie
        # accesible (yes), nunca con superficie 'no'/'unknown' -> sin falsos PASSES.
        if c["gate_verdict"] == "PASSES-SCREENING":
            assert c["surface_accessible"] == "yes"
            assert "not_surface_accessible" not in c["killed_by"]


def test_counts_consistent():
    res = gg.run(online=False)
    if not res.get("available"):
        return
    c = res["counts"]
    total = (c["PASSES-SCREENING"] + c["WEAKENED-AT-GATES"] + c["FAILS-GATES"])
    assert total == c["generated"] == len(res["candidates"])
    assert c["lab_ready"] == 0


def test_write_reports_offline():
    out = gg.write_reports(online=False)
    if not out.get("available"):
        return
    assert Path(out["summary"]).exists()
    assert Path(out["csv"]).exists()
    assert out["counts"]["lab_ready"] == 0
