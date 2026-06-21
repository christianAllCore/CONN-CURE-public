"""Contracts for apa_double_key_latam_engine (honest phased translational strategy)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import apa_double_key_latam_engine as e


def test_no_cure_no_green_no_human_use() -> None:
    s = e.build_summary()
    assert s["green_allowed"] is False
    assert s["lab_ready_allowed"] is False
    assert e.GUARD["declares_cure"] is False
    assert e.GUARD["proposes_dose"] is False
    assert e.GUARD["proposes_human_use"] is False
    # verdict is conservative: never claims a candidate IS a cure / IS validated
    vblob = json.dumps(s["verdict"]).lower()
    assert "is a cure" not in vblob and "validated cure" not in vblob


def test_peptide_binding_never_fabricated() -> None:
    for p in e.build_peptide_panel():
        assert p["binding_score"] == "NEEDS_NETMHCPAN"
        assert "NEEDS" in p["status"] or "COMPUTATIONAL_ONLY" in p["status"]


def test_cheapest_route_needs_no_pet_avs_or_fresh_tissue() -> None:
    routes = e.build_routes()
    cheapest = routes[0]
    assert cheapest["route_id"] == "R1_population_neoantigen_insilico"
    assert cheapest["pet_avs_dep"] == "none"
    assert cheapest["tissue_dep"] == "none"
    assert cheapest["latam"] == "LATAM_FEASIBLE_PILOT"


def test_panel_does_not_replace_immunopeptidomics() -> None:
    v = e.build_verdict()
    assert v["4_panel_replaces_immunopeptidomics"].startswith("NO")
    assert "immunopeptidomics" in v["5_cheapest_publishable_route"].lower() or \
           "neoantigen" in v["5_cheapest_publishable_route"].lower()


def test_toxic_routes_marked_not_feasible() -> None:
    routes = {r["route_id"]: r for r in e.build_routes()}
    assert "NOT_LATAM_FEASIBLE_NOW" in routes["R5_mutant_functional_dependency"]["labels"]
    assert "HIGH_OFF_TARGET_RISK" in routes["R5_mutant_functional_dependency"]["labels"]


def test_onepager_is_collaboration_not_therapy() -> None:
    one = e.build_onepager()
    assert "NOT a therapy" in one
    assert "No patient use is proposed" in one
    assert "MS-immunopeptidomics" in one
    # 'cure' only appears as the project name or in a negation ('will NOT ... claim a cure')
    assert "is a cure" not in one.lower()


def test_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(e, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(e, "ONEPAGER_MD", tmp_path / "docs" / "APA_DOUBLE_KEY_LATAM_ONEPAGER.md")
    out = e.write_reports()
    assert (tmp_path / "reports" / "apa_double_key_routes.csv").exists()
    assert (tmp_path / "docs" / "APA_DOUBLE_KEY_LATAM_ONEPAGER.md").exists()
    assert out["routes"] == 5
