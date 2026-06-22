"""Candidate factory: generates real candidates, rejects trivial/known, wired to a visible GUI screen."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import gui.i18n as i18n
from gui import interface_reengineering_patch as irp
from branches.molecular_concept_constructor import apa_discovery_candidate_factory as f


# ---- novelty / known-fact filter
def test_htr4_alone_not_novel() -> None:
    tier, score, _ = f.compute_novelty_score("HTR4", "surface", components=1)
    assert tier == "KNOWN_TRIVIAL" and score == 0.0


def test_cyp11b2_alone_not_novel() -> None:
    tier, score, _ = f.compute_novelty_score("CYP11B2", "surface", components=1)
    assert tier == "KNOWN_TRIVIAL"


def test_existing_project_peptide_not_novel() -> None:
    tier, _s, overlap = f.compute_novelty_score("CPEGIILRL", "peptide")
    assert tier == "KNOWN_TRIVIAL" and overlap == "ALREADY_IN_PROJECT"


def test_new_combination_is_novel() -> None:
    tier, score, _ = f.compute_novelty_score("hybrid_steroid_index × potassium × suppressed_renin",
                                             "blood", components=3)
    assert tier in ("NEW_COMBINATION", "NEW_MECHANISTIC_HYPOTHESIS") and score > 0
    assert f._is_novel(tier)


def test_novelty_score_function_exists() -> None:
    assert callable(f.compute_novelty_score)


# ---- branches generate real candidates
def test_blood_branch_generates_combinations_not_only_arr() -> None:
    rows = f.discover_blood_mutation_signatures()
    novel = [r for r in rows if f._is_novel(r["novelty_tier"])]
    assert len(novel) >= 5
    # at least one multi-variable combination
    assert any("×" in r["signature_formula"] for r in novel)


def test_surface_branch_generates_and_not_gates() -> None:
    rows = f.discover_surface_and_gates()
    novel = [r for r in rows if f._is_novel(r["novelty_tier"])]
    assert len(novel) >= 5
    assert any(" AND " in r["logic"] for r in novel)
    assert any("AND NOT" in r["logic"] for r in novel)


def test_molecule_branch_has_smiles_and_no_consumption() -> None:
    rows = f.discover_molecule_candidates()
    assert len(rows) >= 5
    for r in rows:
        assert r["smiles"]
        assert "no dose" in r["do_not_consume_warning"].lower() or "in_silico_only" in r["do_not_consume_warning"].lower()


def test_denovo_molecules_marked_in_silico_only() -> None:
    rows = f.discover_molecule_candidates()
    denovo = [r for r in rows if r["source"] == "de_novo_BRICS"]
    for r in denovo:
        assert r["in_silico_only"] is True and r["novelty_tier"] == "DE_NOVO_GENERATED"


def test_neoantigen_marks_already_in_project() -> None:
    rows = f.discover_neoantigen_candidates()
    assert any(r["already_in_project"] for r in rows)
    assert any((not r["already_in_project"]) for r in rows)  # also novel ones


# ---- ranking + run + files
def test_master_ranking_works() -> None:
    b = f.discover_blood_mutation_signatures()
    s = f.discover_surface_and_gates()
    m = f.discover_molecule_candidates()
    n = f.discover_neoantigen_candidates()
    master = f.rank_discovery_candidates([r for r in b if f._is_novel(r["novelty_tier"])],
                                         [r for r in s if f._is_novel(r["novelty_tier"])],
                                         m, [r for r in n if not r["already_in_project"]])
    assert master and "discovery_priority_score" in master[0]
    scores = [r["discovery_priority_score"] for r in master]
    assert scores == sorted(scores, reverse=True)


def test_run_factory_generates_all_files() -> None:
    man = f.run_factory()
    for name in ("discovery_candidates_master.csv", "novel_blood_signature_candidates.csv",
                 "surface_and_gate_candidates.csv", "molecule_analog_candidates.csv",
                 "neoantigen_candidate_factory.csv", "candidate_validation_experiments.csv",
                 "rejected_known_or_trivial_candidates.csv", "discovery_run_manifest.json"):
        assert (f.REPORTS / name).exists(), f"missing {name}"
    c = man["counts"]
    for branch in ("blood", "surface", "molecule", "neoantigen"):
        assert c[branch] >= 5, f"{branch} only {c[branch]}"
    assert c["rejected_trivial"] >= 1
    assert c["master"] >= 1


def test_rejected_csv_has_trivial_entries() -> None:
    f.run_factory()
    text = (f.REPORTS / "rejected_known_or_trivial_candidates.csv").read_text(encoding="utf-8")
    assert "htr4" in text.lower() or "ALREADY_IN_PROJECT" in text


def test_no_candidates_raises() -> None:
    with pytest.raises(f.NO_DISCOVERY_CANDIDATES_GENERATED):
        f.run_factory(branches=())  # nothing requested -> nothing novel


def test_guard_no_therapy() -> None:
    g = f.GUARD
    assert not any((g["proposes_therapy"], g["proposes_vector"], g["proposes_dose"],
                   g["proposes_human_use"], g["declares_cure"], g["recommends_consumption"]))


# ---- GUI integration
def test_sidebar_has_candidate_factory() -> None:
    keys = [k for k, _l, _h in irp.NAV]
    assert "factory" in keys
    assert "Fábrica de Candidatos" in i18n.ES["nav_factory"]
    assert "Candidate Factory" in i18n.EN["nav_factory"]


def test_factory_panel_has_real_buttons() -> None:
    try:
        import tkinter as tk
        from gui.candidate_factory_discovery_panel import CandidateFactoryDiscoveryPanel
        r = tk.Tk(); r.withdraw()
    except Exception as exc:
        pytest.skip(f"Tk unavailable: {exc}")
    try:
        p = CandidateFactoryDiscoveryPanel(r)
        keys = {getattr(b, "_i18n_key", None) for b in p._buttons}
        for need in ("cdf_btn_full", "cdf_btn_blood", "cdf_btn_surface", "cdf_btn_molecule",
                     "cdf_btn_neo", "cdf_btn_view_novel", "cdf_btn_view_rejected", "cdf_btn_experiments"):
            assert need in keys
    finally:
        r.destroy()


def test_factory_screen_bilingual_help() -> None:
    for k in ("cdf_title", "cdf_disclaimer", "cdf_help_es", "cdf_help_en", "cdf_btn_full"):
        assert i18n.ES.get(k) and i18n.EN.get(k)
    assert i18n.ES["cdf_btn_full"] != i18n.EN["cdf_btn_full"]


def test_no_forbidden_marketing_in_factory_i18n() -> None:
    blob = " ".join(i18n.ES[k] for k in ("cdf_title", "cdf_subtitle", "cdf_disclaimer", "cdf_help_es")).lower()
    blob += " ".join(i18n.EN[k] for k in ("cdf_title", "cdf_subtitle", "cdf_disclaimer", "cdf_help_en")).lower()
    for bad in ("cura lista", "terapia lista", "vector seguro", "human-ready", "ready for patients"):
        assert bad not in blob
