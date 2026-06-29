"""Candidate factory: generates real candidates, rejects trivial/known, wired to a visible GUI screen."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import csv as _csvmod

import gui.i18n as i18n
from gui import interface_reengineering_patch as irp
from branches.molecular_concept_constructor import apa_discovery_candidate_factory as f
from branches.molecular_concept_constructor import truth_ladder as tl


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


# ---- V2: stricter novelty, dedup, synthetic-smoke penalty, recalibrated ranking
def test_novelty_score_is_stricter() -> None:
    # a 2-marker combination reusing a KNOWN marker is now < 0.5 (v1 gave 0.45+0.12*2 = 0.69)
    tier, score, _ = f.compute_novelty_score("CYP11B2 AND LHCGR", "surface", components=2)
    assert tier == "NEW_COMBINATION" and score < 0.5


def test_dedup_drops_duplicates_and_project_existing() -> None:
    rows = [
        {"candidate_id": "X1", "dedup_key": "peptide:AAA", "novelty_tier": "NEW_CANDIDATE_COMPUTATIONAL"},
        {"candidate_id": "X2", "dedup_key": "peptide:AAA", "novelty_tier": "NEW_CANDIDATE_COMPUTATIONAL"},
        {"candidate_id": "X3", "dedup_key": "peptide:CPEGIILRL", "novelty_tier": "NEW_CANDIDATE_COMPUTATIONAL"},
        {"candidate_id": "X4", "novelty_tier": "NEW_COMBINATION"},  # no key -> always kept
    ]
    uniq, dups = f.dedup_candidates(rows, f._existing_candidate_keys())
    ids_u = {r["candidate_id"] for r in uniq}
    ids_d = {(r["candidate_id"], r.get("_dup_reason")) for r in dups}
    assert {"X1", "X4"} <= ids_u
    assert ("X2", "DUPLICATE_IN_RUN") in ids_d
    assert ("X3", "ALREADY_EXISTS_IN_PROJECT") in ids_d


def test_synthetic_smoke_neoantigens_penalized() -> None:
    rows = f.discover_neoantigen_candidates()
    smoke = [r for r in rows if r.get("synthetic_smoke")]
    assert smoke, "expected synthetic-smoke neoantigens when no real FASTA is present"
    for r in smoke:
        if f._is_novel(r["novelty_tier"]):
            assert r["novelty_score"] <= 0.30  # heavily down-weighted vs the 0.55 base
        assert r["candidate_tier"] == "PREDICTED_ONLY_SYNTHETIC_SEQUENCE"
        assert r["provenance"] == "synthetic_smoke"


def test_rejected_csv_lists_known_targets_and_seeds() -> None:
    f.run_factory()
    text = (f.REPORTS / "rejected_known_or_trivial_candidates.csv").read_text(encoding="utf-8").lower()
    for token in ("htr4", "cyp11b2", "cxcr4", "arr", "seed_drug"):
        assert token in text, f"rejected CSV missing {token}"


def test_master_ranking_recalibrated_and_diverse() -> None:
    man = f.run_factory()
    top = man["top10"]
    assert len({t["branch"] for t in top}) >= 2, "top10 must not be a single-branch monoculture"
    assert all("provenance" in t for t in top)
    assert top[0]["branch"] != "neoantigen"  # synthetic-smoke peptides must not lead the ranking


def test_manifest_has_totals_and_smoke_warning() -> None:
    man = f.run_factory()
    c = man["counts"]
    for k in ("total_generated", "novel_total", "synthetic_smoke", "duplicates"):
        assert k in c
    assert c["total_generated"] >= c["novel_total"]
    assert man["synthetic_smoke_warning"]
    assert "branch_status" in man


def test_no_needs_or_markdown_counted_as_candidate() -> None:
    import csv as _csv
    f.run_factory()
    rows = list(_csv.DictReader((f.REPORTS / "discovery_candidates_master.csv").open(encoding="utf-8")))
    assert rows
    assert all(not r["candidate_id"].startswith("NEEDS_") for r in rows)
    assert all(not r["candidate_id"].lower().endswith(".md") for r in rows)


def test_gui_shows_new_metric_keys() -> None:
    for k in ("cdf_total", "cdf_synthetic_warning", "cdf_next_exp", "cdf_btn_frontier_cycle",
              "cdf_btn_view_frontier", "cdf_btn_frontier_rejected", "cdf_btn_frontier_templates",
              "cdf_btn_frontier_template_manifest", "cdf_btn_frontier_inputs", "cdf_frontier_title",
              "cdf_frontier_empty", "cdf_frontier_dataset_title", "cdf_frontier_missing_inputs",
              "cdf_frontier_dataset_note", "cdf_btn_frontier_real_join",
              "cdf_btn_frontier_real_join_csv", "cdf_frontier_real_title",
              "cdf_frontier_real_status", "cdf_frontier_real_negative_control",
              "cdf_frontier_real_note", "cdf_frontier_real_missing"):
        assert i18n.ES.get(k) and i18n.EN.get(k)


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
                     "cdf_btn_neo", "cdf_btn_view_novel", "cdf_btn_view_rejected", "cdf_btn_experiments",
                     "cdf_btn_frontier_cycle", "cdf_btn_view_frontier", "cdf_btn_frontier_rejected",
                     "cdf_btn_frontier_templates", "cdf_btn_frontier_template_manifest",
                     "cdf_btn_frontier_inputs", "cdf_btn_frontier_real_join",
                     "cdf_btn_frontier_real_join_csv"):
            assert need in keys
    finally:
        r.destroy()


def test_frontier_dataset_status_reads_g_missing_inputs(tmp_path) -> None:
    from gui.candidate_factory_discovery_panel import frontier_dataset_artifact_status

    tdir = tmp_path / "frontier_dataset_templates"
    tdir.mkdir()
    (tdir / "frontier_dataset_template_manifest.json").write_text(
        json.dumps({"template_count": 2, "templates": [{"code": "A"}, {"code": "B"}]}),
        encoding="utf-8",
    )
    rejected = tmp_path / "frontier_rejected_candidates.csv"
    rejected.write_text(
        "candidate_id,campaign,reject_reason\n"
        "R1,G,REAL_INPUT_MISSING\n"
        "R2,G,INVALID_SCHEMA\n"
        "R3,A,REAL_INPUT_MISSING\n",
        encoding="utf-8",
    )

    status = frontier_dataset_artifact_status(tmp_path)
    assert status["template_count"] == 2
    assert status["g_rejected_rows"] == 2
    assert status["missing_real_inputs"] == 1
    assert status["input_dir"].name == "frontier_dataset_inputs"


def test_frontier_real_chembl_join_status_reads_negative_control(tmp_path) -> None:
    from gui.candidate_factory_discovery_panel import frontier_real_chembl_join_status

    real = tmp_path / "real_inputs"
    real.mkdir()
    (real / "frontier_G_cycle17_chembl_selectivity_join.csv").write_text(
        "join_id,f_candidate_id,matched_real_cyp11b2_measurement\n"
        "J1,FRNT-F-MOL-001,False\n",
        encoding="utf-8",
    )
    (real / "frontier_G_cycle17_chembl_selectivity_join.json").write_text(
        json.dumps({
            "status": "DATASET_SUPPORTED",
            "real_universe_counts": {
                "real_cyp11b2_molecules": 1825,
                "real_molecules_with_cyp11b1_counter_target": 1197,
            },
            "join_summary": {
                "f_candidates_probed": 6,
                "f_candidates_matched_to_real_cyp11b2": 0,
                "f_candidates_unmatched_stay_level0": 6,
                "negative_control_result": "0 of 6 matched",
            },
            "top10_real_selective_molecules": [{
                "molecule_chembl_id": "CHEMBL6059664",
                "selectivity_b1_over_b2": 2900000,
                "selectivity_score": 14.462,
                "truth_level": "DATASET_SUPPORTED_REAL_CHEMBL",
            }],
        }),
        encoding="utf-8",
    )

    status = frontier_real_chembl_join_status(tmp_path)
    assert status["dataset_status"] == "DATASET_SUPPORTED"
    assert status["real_cyp11b2_molecules"] == 1825
    assert status["real_counter_target_molecules"] == 1197
    assert status["f_candidates_probed"] == 6
    assert status["f_candidates_matched"] == 0
    assert status["f_candidates_unmatched"] == 6
    assert status["top_real_selective_molecules"][0]["molecule_chembl_id"] == "CHEMBL6059664"


def test_factory_screen_bilingual_help() -> None:
    for k in ("cdf_title", "cdf_disclaimer", "cdf_help_es", "cdf_help_en", "cdf_btn_full"):
        assert i18n.ES.get(k) and i18n.EN.get(k)
    assert i18n.ES["cdf_btn_full"] != i18n.EN["cdf_btn_full"]


def test_no_forbidden_marketing_in_factory_i18n() -> None:
    blob = " ".join(i18n.ES[k] for k in ("cdf_title", "cdf_subtitle", "cdf_disclaimer", "cdf_help_es")).lower()
    blob += " ".join(i18n.EN[k] for k in ("cdf_title", "cdf_subtitle", "cdf_disclaimer", "cdf_help_en")).lower()
    for bad in ("cura lista", "terapia lista", "vector seguro", "human-ready", "ready for patients"):
        assert bad not in blob


# ---- ADDENDUM: truth ladder columns reach the factory tables -------------------------------------
def _read(name):
    with (f.REPORTS / name).open(encoding="utf-8") as fh:
        return list(_csvmod.DictReader(fh))


def test_truth_ladder_in_neoantigen_table() -> None:
    f.run_factory(branches=("neoantigen",))
    rows = _read("neoantigen_candidate_factory.csv")
    assert rows and set(tl.TRUTH_COLUMNS) <= set(rows[0].keys())
    for r in rows:
        assert r["truth_level"] in tl.LEVELS
        # rule 1: synthetic-smoke sequence -> LEVEL_0
        if str(r.get("synthetic_smoke", "")).lower() == "true":
            assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        # rule 2: no real HLA -> never beyond LEVEL_1
        assert tl.level_index(r["truth_level"]) <= 1
        assert r["do_not_overclaim_reason"].strip()


def test_truth_ladder_in_master_table() -> None:
    f.run_factory()
    rows = _read("discovery_candidates_master.csv")
    assert rows and set(tl.TRUTH_COLUMNS) <= set(rows[0].keys())
    for r in rows:
        assert r["truth_level"] in tl.LEVELS
        assert tl.level_index(r["truth_level"]) <= 2  # nothing real-HLA+real-mutation in a synthetic run


def test_no_strength_words_below_level3_in_master() -> None:
    f.run_factory()
    for name in ("discovery_candidates_master.csv", "neoantigen_candidate_factory.csv"):
        for r in _read(name):
            if tl.level_index(r["truth_level"]) < 3:
                blob = " ".join(str(v) for v in r.values()).lower()
                for bad in tl.FORBIDDEN_STRENGTH_WORDS:
                    assert bad not in blob, (name, r.get("candidate_id"), bad)
