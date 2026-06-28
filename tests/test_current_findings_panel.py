from __future__ import annotations

import json
from pathlib import Path

import pytest

import gui.i18n as i18n
from gui import interface_reengineering_patch as irp
from gui.current_findings_panel import (
    build_current_findings_snapshot,
    write_current_findings_reports,
)


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _seed_project(tmp_path: Path) -> None:
    reports = tmp_path / "research_workflows" / "reports" / "apa_discovery_factory"
    master = tmp_path / "research_workflows" / "reports" / "apa_master_permutator"
    dynamic = tmp_path / "dynamic_map"

    _write_json(reports / "frontier_discovery_manifest.json", {
        "generated_at": "2026-06-28T03:31:00",
        "cycle": 6,
        "campaign_chosen": "I",
        "campaign_name": "Red-team / falsification",
        "input_mode": "synthetic_smoke",
        "n_candidates_total_all_campaigns": 175,
        "n_rejected_total_all_campaigns": 136,
        "truth_ladder_distribution": {
            "LEVEL_0_SYNTHETIC_SMOKE": 175,
            "LEVEL_1_COMPUTED_WITH_ASSUMED_HLA": 0,
            "LEVEL_2_COMPUTED_WITH_REAL_HLA": 0,
            "LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION": 0,
            "LEVEL_4_MS_PRESENTATION_CONFIRMED": 0,
            "LEVEL_5_TCELL_RECOGNITION_CONFIRMED": 0,
        },
        "top10": [{
            "candidate_id": "FRNT-I-RT-000",
            "description": "red-team falsification package",
            "frontier_score": 0.50,
            "truth_level": "LEVEL_0_SYNTHETIC_SMOKE",
        }],
    })
    _write_json(reports / "blood_signature_compute_manifest.json", {
        "input_mode": "synthetic_smoke",
        "synthetic_smoke": True,
        "truth_ladder_leaderboard": {"LEVEL_0_SYNTHETIC_SMOKE": 77},
        "truth_ladder_bridge": {"LEVEL_0_SYNTHETIC_SMOKE": 15},
        "top10_signatures": [{
            "candidate_id": "BSIG-001",
            "signature": "hybrid_steroid_index x delta_aldo_acth",
            "target": "KCNJ5_like",
            "model_score": 0.61,
        }],
    })
    _write_json(master / "conn_cure_pipeline_status.json", {
        "synthetic_smoke": True,
        "hla_status": "PARTIAL",
        "sequence_status": "MISSING_FASTA",
        "needs": [
            "NEEDS_COHORT",
            "NEEDS_HLA_TYPING",
            "NEEDS_FASTA",
            "NEEDS_NETMHCPAN",
            "NEEDS_BLAST",
            "NEEDS_HUMAN_PROTEOME_DB",
        ],
    })
    _write_json(dynamic / "dynamic_status.json", {
        "last_update": "2026-06-18T20:06:06",
        "overall_readiness_index": 27.8,
        "global_hypothesis_summary": {
            "best_hypothesis": "HTR4",
            "reserve_hypothesis": "MC2R",
            "lab_ready": 0,
            "note": "review only",
        },
        "laboratory_ready_portfolio": {
            "candidate_factory": {"primary": 0},
            "peptide_hla": {"primary": 0},
        },
    })


def test_current_findings_snapshot_keeps_smoke_as_no_biological_finding(tmp_path: Path) -> None:
    _seed_project(tmp_path)
    snap = build_current_findings_snapshot(tmp_path)

    assert snap["verdict"] == "NO_BIOLOGICAL_FINDING_YET"
    assert snap["software_progress"]["frontier_cycle"] == 6
    assert snap["software_progress"]["frontier_campaign"] == "I"
    assert snap["software_progress"]["frontier_total_candidates"] == 175
    assert snap["software_progress"]["dynamic_status_stale"] is True
    assert snap["scientific_status"]["safe_candidates"] == 0
    assert snap["scientific_status"]["lab_ready"] is False
    assert snap["scientific_status"]["blood_signature_reliable"] is False
    assert "campana I" in snap["current_findings"][0]["summary_es"]
    assert "campaign I" in snap["current_findings"][0]["summary_en"]

    ladder = {row["level"]: row["count"] for row in snap["truth_ladder"]}
    assert ladder["Nivel 0"] == 267
    assert ladder["Nivel 1"] == 0
    assert ladder["Nivel 2"] == 0
    assert ladder["Nivel 3"] == 0
    assert ladder["Nivel 4"] == 0


def test_current_findings_blockers_are_visible(tmp_path: Path) -> None:
    _seed_project(tmp_path)
    snap = build_current_findings_snapshot(tmp_path)

    blockers = set(snap["blockers"])
    for blocker in (
        "NEEDS_COHORT",
        "NEEDS_HLA_TYPING",
        "NEEDS_FASTA",
        "NEEDS_BLAST",
        "NEEDS_HUMAN_PROTEOME_DB",
        "FRONTIER_SYNTHETIC_SMOKE",
        "BLOOD_SIGNATURE_SYNTHETIC_SMOKE",
    ):
        assert blocker in blockers


def test_current_findings_reports_are_non_actionable(tmp_path: Path) -> None:
    _seed_project(tmp_path)
    paths = write_current_findings_reports(tmp_path)

    assert paths["json"].exists()
    assert paths["html"].exists()
    blob = (paths["json"].read_text(encoding="utf-8") + "\n" +
            paths["html"].read_text(encoding="utf-8")).lower()
    for forbidden in ("smiles", "dose", "synthesis route", "human-ready", "lab_ready\": true"):
        assert forbidden not in blob
    assert "synthetic" in blob
    assert "no_biological_finding_yet" in blob


def test_findings_sidebar_and_i18n_keys_exist() -> None:
    keys = [k for k, _label, _hint in irp.NAV]
    assert "findings" in keys
    for key in (
        "nav_findings",
        "findings_title",
        "findings_subtitle",
        "findings_disclaimer",
        "findings_btn_refresh",
        "findings_btn_write",
        "findings_btn_json",
        "findings_btn_html",
        "findings_btn_dir",
        "findings_missing_report",
    ):
        assert i18n.ES.get(key)
        assert i18n.EN.get(key)


def test_current_findings_panel_has_buttons_when_tk_available() -> None:
    try:
        import tkinter as tk
        from gui.current_findings_panel import CurrentFindingsPanel

        root = tk.Tk()
        root.withdraw()
    except Exception as exc:
        pytest.skip(f"Tk unavailable: {exc}")

    try:
        panel = CurrentFindingsPanel(root)
        keys = {getattr(button, "_i18n_key", "") for button in panel._buttons}
        assert {
            "findings_btn_refresh",
            "findings_btn_write",
            "findings_btn_json",
            "findings_btn_html",
            "findings_btn_dir",
        } <= keys
    finally:
        root.destroy()
