from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.theranostics.report import (  # noqa: E402
    run_example_analysis,
    write_reports,
    build_branch_status,
)


def _rows_by_id(analysis):
    return {r["candidate_id"]: r for r in analysis["candidate_rows"]}


def test_engine_runs_and_ranks_by_readiness():
    a = run_example_analysis()
    rows = a["candidate_rows"]
    assert len(rows) == 6
    rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    ranks = [rank[r["theranostic_readiness"]] for r in rows]
    assert ranks == sorted(ranks)            # ordenado por madurez real
    assert rows[0]["candidate_id"] == "TGT001"  # blanco limpio con contraste arriba


def test_clean_surface_target_is_imaging_green_and_primary():
    by = _rows_by_id(run_example_analysis())
    t = by["TGT001"]
    assert t["safety_color"] == "GREEN"        # off-target limpio
    assert t["imaging_status"] == "GREEN"       # imagen viable (contraste + superficie)
    assert t["surface_accessible"] is True
    assert t["theranostic_readiness"] == "HIGH"


def test_safety_color_is_offtarget_window_is_separate():
    by = _rows_by_id(run_example_analysis())
    # cortisol/CYP11B1 -> off-target RED
    assert by["TGT005"]["safety_color"] == "RED"
    assert "cortisol" in by["TGT005"]["main_blocker"].lower() or \
        "cyp11b1" in by["TGT005"]["main_blocker"].lower()
    # vital off-target (heart) -> off-target RED
    assert by["TGT004"]["safety_color"] == "RED"
    # SIN ventana (igual/mayor en adrenal normal) ya NO es safety_color sino
    # window_status; imaging cae a RED por falta de contraste.
    assert by["TGT003"]["window_status"] == "RED"
    assert by["TGT003"]["imaging_status"] == "RED"
    assert by["TGT003"]["safety_color"] == "GREEN"   # off-target limpio, pero sin ventana


def test_no_therapeutic_green_without_internalization():
    # Ningun candidato debe tener delivery/ablation en GREEN (falta internalizacion).
    for r in run_example_analysis()["candidate_rows"]:
        assert r["delivery_status"] != "GREEN"
        assert r["ablation_status"] != "GREEN"


def test_intracellular_silencing_needs_surface_cotarget():
    # Un blanco intracelular SIN co-blanco de superficie no puede silenciarse
    # (el vehiculo/LNP no llega selectivamente -> higado). silencing = RED.
    by = _rows_by_id(run_example_analysis())
    t = by["TGT002"]  # intracelular (mitocondrial), sin surface_cotarget
    assert t["surface_accessible"] is False
    assert t["silencing_status"] == "RED"


def test_branch_status_for_map(tmp_path):
    analysis = run_example_analysis()
    paths = write_reports(analysis, out_dir=tmp_path)
    status = build_branch_status(paths["json"])
    assert status["status"] == "DATA_AVAILABLE"
    assert status["candidate_counts"]["generated"] == 6
    assert status["candidate_counts"]["primary"] >= 1
    assert status["readiness_score"] >= 80
    assert status["best_candidate"] == "TGT001"
