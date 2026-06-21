"""Contracts for scaffold_neighborhood (A+D) and molecular_universe_search (B)."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import scaffold_neighborhood as sn
from branches.molecular_concept_constructor import molecular_universe_search as mu
from branches.molecular_concept_constructor import chemical_space_explorer as cse


def test_scaffold_emits_no_structures_and_never_green() -> None:
    summary = sn.build_summary()
    blob = json.dumps(summary)
    assert summary["green_allowed"] is False and summary["counts"]["green"] == 0
    # No input SMILES (approved-drug structures) leak into output.
    for smi in cse._INPUT_SMILES.values():
        if smi:
            assert smi not in blob
    for r in summary["leads"]:
        assert r["lab_ready"] is False
        assert "GREEN" not in str(r["status"]).upper()
        # Neighbors are KNOWN compounds (have a name), never invented.
        for n in r["known_neighbors"]:
            assert n["name"]


def test_scaffold_rdkit_actually_computes() -> None:
    rows = {r["lead"]: r for r in sn.build_catalog()}
    d = rows["cinnarizine"]["scaffold_descriptors"]
    assert d["status"] == "COMPUTED"
    assert d["scaffold_rings"] >= 1
    assert "scaffold_hash" in d and isinstance(d["scaffold_hash"], str)
    # The hash is an identifier, not a structure: short hex, no SMILES chars.
    assert all(c in "0123456789abcdef" for c in d["scaffold_hash"])


def test_universe_is_honest_orchestrator() -> None:
    s = mu.build_summary()
    assert s["green_allowed"] is False and s["counts"]["green"] == 0
    stages = {st["stage"]: st for st in s["stages"]}
    assert s["screening_readiness"]["engine_capacity"] in {
        "READY_FOR_SMALL_SCREEN", "DATA_GAP", "NOT_READY",
    }
    assert s["screening_readiness"]["fake_scores_emitted"] is False
    assert s["screening_readiness"]["kd_estimated_from_docking"] is False
    assert s["screening_readiness"]["micro_screening"]["compound_limit"]["maximum"] == 1000
    # Generative de-novo is explicitly NOT_AVAILABLE (declined + no tools).
    assert stages["X_generative_de_novo"]["status"] == "NOT_AVAILABLE"
    # Docking stage must reflect missing smina.
    assert "TOOL_MISSING" in stages["5_htr4_screen"]["status"] or \
           "KNOWN_LIGAND" in stages["5_htr4_screen"]["status"]
    # It aggregates real candidates from the engines.
    assert s["counts"]["aggregated_candidates"] >= 5
    for c in s["aggregated_candidates"]:
        assert "GREEN" not in str(c["status"]).upper()
    json.dumps(s)
    st = mu.build_branch_status()
    assert st["safety"]["green"] == 0


def test_universe_reports_generate(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(mu, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(mu, "SUMMARY_JSON", tmp_path / "reports" / "molecular_universe_search_report.json")
    monkeypatch.setattr(mu, "HTML_PATH", tmp_path / "reports" / "molecular_universe_search_report.html")
    out = mu.write_reports()
    assert (tmp_path / "reports" / "molecular_universe_search_report.json").exists()
    assert (tmp_path / "reports" / "molecular_universe_search_report.html").exists()
    assert out["candidates"] >= 5


def test_dynamic_status_builder_includes_repurposing_readiness() -> None:
    from dynamic_map import status_builder

    s = status_builder.build_status()
    routes = {r["route_id"]: r for r in s["routes"]}
    assert "drug_repurposing_selectivity" in routes
    route = routes["drug_repurposing_selectivity"]
    assert route["status"] in {"READY_FOR_SMALL_SCREEN", "DATA_GAP", "NOT_READY"}
    assert route["candidate_counts"]["generated"] >= 5
    assert route["safety"]["green"] == 0
