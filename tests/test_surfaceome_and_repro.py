"""Reproducibilidad + de-risk: manifest honesto, dynamic_status reconciliado,
surfaceome con valores por-dataset, y guards de gasto (cheapest-first, kill criteria).
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.apa_predictive_model import cross_dataset, derisk  # noqa: E402
from branches.surfaceome_candidate_expansion.expand import build_rows as surf_rows  # noqa: E402

SECOND = ROOT / "branches/apa_predictive_model/examples/second_apa_dataset.csv"
THIRD = ROOT / "branches/apa_predictive_model/examples/third_apa_dataset.csv"
HTR4_PLAN = ROOT / "docs/HTR4_CHEAPEST_FIRST_IHC_PLAN.md"
PEP_GUARD = ROOT / "docs/PEPTIDE_HLA_SPEND_GUARD.md"


def _value_rows(path: Path) -> int:
    if not path.exists():
        return 0
    n = 0
    for r in csv.DictReader(path.open(encoding="utf-8", newline="")):
        if (r.get("apa_vs_normal_log2") or "").strip() not in ("", "nan"):
            n += 1
    return n


def test_manifest_cannot_claim_active_dataset_if_csv_empty():
    # Inspecciona el ARCHIVO real, no solo el manifest en memoria.
    man = derisk.build_manifest()
    by_id = {d["dataset_id"]: d for d in man["datasets"]}
    for ds_id, path in (("GSE156931", SECOND), ("GSE60042", THIRD)):
        file_nonempty = _value_rows(path) > 0
        assert by_id[ds_id]["active"] == file_nonempty, (
            f"{ds_id}: manifest active={by_id[ds_id]['active']} pero archivo "
            f"non-empty={file_nonempty}")


def test_dynamic_status_matches_dataset_manifest():
    from branches.apa_predictive_model.report import SUMMARY, build_branch_status
    if not SUMMARY.exists():
        pytest.skip("modelo no corrido (sin summary cache)")
    s = build_branch_status()
    rep = s.get("dataset_replication")
    if rep is None:
        pytest.skip("status sin dataset_replication")
    assert rep["GSE156931"] == bool(cross_dataset.load_second_dataset())
    assert rep["GSE60042"] == bool(cross_dataset.load_third_dataset())
    if rep["GSE156931"] and rep["GSE60042"]:
        assert "missing" not in s["main_blocker"].lower()
        assert "replication active" in s["main_blocker"].lower()


def test_dynamic_status_dataset_text_matches_manifest():
    from branches.apa_predictive_model.report import SUMMARY, build_branch_status
    if not SUMMARY.exists():
        pytest.skip("modelo no corrido (sin summary cache)")
    manifest = derisk.build_manifest()
    status = build_branch_status()
    rep = status["dataset_replication"]
    by_id = {d["dataset_id"]: d for d in manifest["datasets"]}
    assert rep["GSE156931"] == by_id["GSE156931"]["active"]
    assert rep["GSE60042"] == by_id["GSE60042"]["active"]
    assert rep["triple_active"] == manifest["triple_replication_active"]
    if manifest["triple_replication_active"]:
        assert rep["replication_status"] == "triple_active"
        assert rep["missing"] == []
        assert "replication active" in status["main_blocker"].lower()


def test_surfaceome_candidates_have_per_dataset_values():
    res = surf_rows(fetch_hpa=False)
    for r in res["rows"][:20]:
        for k in ("log2fc_GSE156931", "log2fc_GSE60042", "mean_log2fc"):
            assert isinstance(r[k], (int, float))


def test_no_candidate_low_risk_if_surface_unknown():
    for r in derisk.build_rows():
        if r["wasted_money_risk"] == "LOW":
            assert r["surface"] != "unknown", f"{r['candidate']} LOW con superficie unknown"
    for r in surf_rows(fetch_hpa=False)["rows"]:
        if r["wasted_money_risk"] == "LOW":
            assert r["surface_evidence"] != "unknown"


def test_low_waste_risk_requires_no_discordance_no_high_offtarget_and_surface_or_ihc_plan():
    for r in derisk.build_rows():
        if r["wasted_money_risk"] == "LOW":
            assert r["replication"] != "discordant"
            assert r["offtarget_risk"] != "high"
            # superficie confirmada O existe plan IHC para ese candidato
            has_plan = (r["candidate"] == "HTR4" and HTR4_PLAN.exists())
            assert r["surface"] == "confirmed" or r["surface"] == "annotated" and has_plan


def test_htr4_has_ihc_plan_and_stop_go():
    assert HTR4_PLAN.exists()
    txt = HTR4_PLAN.read_text(encoding="utf-8").upper()
    assert "GO" in txt and "STOP" in txt and "IHC" in txt


def test_peptide_hla_blocks_tcell_without_ms():
    assert PEP_GUARD.exists()
    low = PEP_GUARD.read_text(encoding="utf-8").lower()
    assert "ms" in low
    assert ("no gastar" in low or "no " in low)
    assert "elispot" in low or "celulas t" in low or "células t" in low


def test_no_expensive_wetlab_recommendation_without_cheapest_first():
    # el experimento mas barato de cada candidato debe ser barato (IHC/MS/HPA) o
    # un STOP ("ninguno"/"no es"), NUNCA PET/ligando/anticuerpo/ELISpot como 1er paso.
    cheap = ("ihc", "ms", "hpa", "ninguno", "no es", "no gastar")
    for r in derisk.build_rows() + surf_rows(fetch_hpa=False)["rows"]:
        c = r["cheapest_next_experiment"].lower()
        assert any(k in c for k in cheap), f"1er paso no es cheapest-first: {c}"


def test_surfaceome_expensive_lab_blocked_until_ihc():
    for r in surf_rows(fetch_hpa=False)["rows"]:
        assert r["risk_for_cheap_IHC"] == r["wasted_money_risk"]
        assert r["risk_for_expensive_lab"].startswith("HIGH")
        assert "IHC" in r["risk_for_expensive_lab"]
        assert r["lab_ready"] is False
