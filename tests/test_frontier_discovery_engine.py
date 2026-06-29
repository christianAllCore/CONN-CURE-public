"""Tests for the autonomous FRONTIER discovery engine (frontier_discovery_engine.py).

Fast & sklearn-free: campaign B runs on a synthetic cohort with a pure-numpy rank-AUC, so the whole
suite is a couple of engine runs into tmp dirs. Verifies the loop contract of
PROMPT_FRONTIER_DISCOVERY_FOREVER.md: the six frontier_* outputs, the 13-field candidate schema, the
TRUTH LADDER status on every candidate, rejection of trivial single dynamic tests, the multivariate-gain
red-team gate, no exact-mutation overclaim, the cumulative/idempotent merge, and the campaign rotation.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pytest

from branches.molecular_concept_constructor import frontier_discovery_engine as fde
from branches.molecular_concept_constructor import truth_ladder as tl

# the 13 fields PROMPT_FRONTIER_DISCOVERY_FOREVER.md requires on EVERY candidate
REQUIRED_13 = ["candidate_id", "branch", "novelty_score", "evidence_score", "testability_score",
               "safety_penalty", "synthetic_smoke", "inference_source", "truth_level",
               "why_not_trivial", "why_it_may_fail", "next_experiment", "kill_criterion"]
FORBIDDEN_STRENGTH_PHRASES = ("lab-ready", "lab_ready", "validated candidate", "cure", "treatment",
                              "vaccine", "proven", "safe and effective")
EXACT_MUTATION_OVERCLAIMS = ("exact mutation confirmed", "exact mutation detected",
                             "exact mutation inferred", "asserts exact mutation",
                             "claims exact mutation")


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _assert_absent(blob: str, phrases: tuple[str, ...]) -> None:
    """Fail with a small context snippet; pytest diffs on huge blobs are painfully slow.

    Whole-word match only: a forbidden word must not be flagged when it is merely a substring of a
    legitimate, required word. The prompt *requires* "provenance" on every promoted finding, so the
    forbidden word "proven" must not trip on "provenance"; likewise "cure" must not trip on "secure".
    """
    for phrase in phrases:
        m = re.search(rf"\b{re.escape(phrase)}\b", blob)
        if m:
            pos = m.start()
            ctx = blob[max(0, pos - 120):pos + len(phrase) + 120]
            pytest.fail(f"forbidden phrase leaked: {phrase!r}; context={ctx!r}")


def _first_planned_campaign() -> str | None:
    return next((c for c in fde.CAMPAIGN_REGISTRY if c not in fde.CAMPAIGN_GENERATORS), None)


def _assert_next_step_consistent(ns: dict[str, object]) -> None:
    planned = [c for c in fde.CAMPAIGN_REGISTRY if c not in fde.CAMPAIGN_GENERATORS]
    assert ns["next_campaign_recommended"] in fde.CAMPAIGN_REGISTRY
    if planned:
        assert ns["next_campaign_recommended"] == planned[0]
        assert ns["next_campaign_recommended"] not in fde.CAMPAIGN_GENERATORS
        assert "implement campaign" in str(ns["exact_next_step"])
    else:
        assert ns["next_campaign_recommended"] in fde.CAMPAIGN_GENERATORS
        assert ns["planned_campaigns"] == []
        assert "run the least-run implemented campaign" in str(ns["exact_next_step"])


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    out = tmp_path_factory.mktemp("frontier")
    man = fde.run_frontier_cycle(out, campaign="B")
    return {
        "out": out, "man": man,
        "cand": _read(out / fde.F_CANDIDATES),
        "rej": _read(out / fde.F_REJECTED),
        "exp": _read(out / fde.F_EXPERIMENTS),
        "truth": _read(out / fde.F_TRUTH_SUMMARY),
        "next": json.loads((out / fde.F_NEXT_STEPS).read_text(encoding="utf-8")),
        "state": json.loads((out / fde.F_STATE).read_text(encoding="utf-8")),
    }


def test_all_six_outputs_written(run):
    out = run["out"]
    for name in (fde.F_CANDIDATES, fde.F_REJECTED, fde.F_EXPERIMENTS, fde.F_TRUTH_SUMMARY,
                 fde.F_MANIFEST, fde.F_NEXT_STEPS):
        assert (out / name).exists(), f"missing {name}"
    assert len(run["cand"]) >= 5


def test_candidate_schema_has_13_required_fields(run):
    hdr = run["cand"][0].keys()
    assert all(c in hdr for c in REQUIRED_13), [c for c in REQUIRED_13 if c not in hdr]
    for r in run["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"


def test_every_candidate_is_synthetic_smoke_level0(run):
    for r in run["cand"]:
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_SMOKE
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0


def test_single_dynamic_test_is_rejected_as_trivial(run):
    reasons = {r["reject_reason"] for r in run["rej"]}
    assert "KNOWN_TRIVIAL_SINGLE_DYNAMIC_TEST" in reasons
    # a single-variable row must never appear among accepted candidates
    single_ids = {r["candidate_id"] for r in run["rej"] if "single dynamic variable" in r["description"]}
    accepted_ids = {r["candidate_id"] for r in run["cand"]}
    assert single_ids and not (single_ids & accepted_ids)


def test_multivariate_gain_gate(run):
    # red-team gate fires: some combos are rejected for NO_MULTIVARIATE_GAIN
    assert any(r["reject_reason"] == "NO_MULTIVARIATE_GAIN" for r in run["rej"])
    # accepted ones advertise a positive gain over their best single component
    assert all("multivariate AUC gain +" in r["why_not_trivial"] for r in run["cand"])


def test_no_exact_mutation_overclaim(run):
    blob = json.dumps(run["cand"]).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    # subtypes referenced are *_like only
    for r in run["cand"]:
        assert "_like" in r["description"]


def test_no_forbidden_strength_words(run):
    # scan the candidate-facing discovery tables (candidates / rejected / experiments). The manifest's
    # `honesty_warning` and `guard` deliberately NAME these words to DISCLAIM them (e.g. "lab_ready=False",
    # ".../vector/cure"), so a naive substring scan of the manifest would be wrong — that disclaimer text is
    # asserted separately by test_manifest_guard_and_synthetic.
    blob = " ".join(json.dumps(x) for x in (run["cand"], run["rej"], run["exp"])).lower()
    _assert_absent(blob, FORBIDDEN_STRENGTH_PHRASES)


def test_manifest_guard_and_synthetic(run):
    man = run["man"]
    assert man["results_are_synthetic"] is True
    assert man["campaign_chosen"] == "B"
    assert "frontier_score_formula" in man and "honesty_warning" in man
    assert all(v is False for v in man["guard"].values())
    assert man["truth_ladder_distribution"]["LEVEL_0_SYNTHETIC_SMOKE"] == len(run["cand"])


def test_experiment_matrix_is_cheapest_first_package(run):
    assert len(run["exp"]) == len(run["cand"])
    for r in run["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "LEVEL_0" in r["truth_ladder_upgrade"]


def test_truth_summary_counts_match(run):
    rows = {r["truth_level"]: int(r["n_candidates"]) for r in run["truth"]}
    assert rows["LEVEL_0_SYNTHETIC_SMOKE"] == len(run["cand"])
    assert sum(rows.values()) == len(run["cand"])  # nothing leaks above LEVEL_0


def test_frontier_scores_sorted_descending(run):
    scores = [float(r["frontier_score"]) for r in run["cand"]]
    assert scores == sorted(scores, reverse=True)


def test_next_steps_names_a_next_campaign(run):
    ns = run["next"]
    assert ns["stop_clean"] is True
    assert ns["campaign_completed"] == "B"
    _assert_next_step_consistent(ns)


def test_state_rotation_increments(run):
    st = run["state"]
    assert st["cycle"] == 1
    assert st["last_campaign"] == "B"
    assert st["campaigns"]["B"]["run_count"] == 1
    assert st["campaigns"]["B"]["status"] == "IMPLEMENTED"


def test_merge_is_cumulative_and_idempotent(tmp_path):
    # running the same campaign twice must NOT duplicate ids nor grow the candidate set
    fde.run_frontier_cycle(tmp_path, campaign="B")
    first = _read(tmp_path / fde.F_CANDIDATES)
    fde.run_frontier_cycle(tmp_path, campaign="B")
    second = _read(tmp_path / fde.F_CANDIDATES)
    ids = [r["candidate_id"] for r in second]
    assert len(ids) == len(set(ids)), "duplicate candidate ids after re-run"
    assert len(second) == len(first), "campaign B rows were not refreshed in place"
    # state advanced to cycle 2 even though campaign B re-ran
    st = json.loads((tmp_path / fde.F_STATE).read_text(encoding="utf-8"))
    assert st["cycle"] == 2 and st["campaigns"]["B"]["run_count"] == 2


def test_pick_campaign_prefers_least_run_implemented():
    # round-robin picks the least-run IMPLEMENTED campaign, ties broken by code order. Written to be robust
    # as new campaigns are implemented: fill every implemented campaign and single out the expected pick.
    impl = sorted(fde.CAMPAIGN_GENERATORS)
    assert len(impl) >= 2
    eq = {"campaigns": {c: {"run_count": 0} for c in impl}}
    assert fde.pick_campaign(eq, None) == impl[0]            # all tied -> first by code order
    assert fde.pick_campaign(eq, impl[1]) == impl[1]         # valid override honoured
    assert fde.pick_campaign(eq, "Z") == impl[0]             # bogus override ignored -> least-run
    # everyone busy except a single least-run campaign -> that one is chosen
    target = impl[1]
    busy = {"campaigns": {c: {"run_count": 9} for c in impl}}
    busy["campaigns"][target] = {"run_count": 1}
    assert fde.pick_campaign(busy, None) == target


# =================================================================================================
# Campaign A — non-invasive variable discovery
# =================================================================================================
@pytest.fixture(scope="module")
def runA(tmp_path_factory):
    out = tmp_path_factory.mktemp("frontierA")
    man = fde.run_frontier_cycle(out, campaign="A")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "A"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "A"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "A"],
    }


def test_A_generates_cross_family_level0_candidates(runA):
    assert runA["man"]["campaign_chosen"] == "A"
    assert len(runA["cand"]) >= 5, "campaign A produced too few candidates"
    fam_of = {v["primary_var"]: v["family"] for v in fde.NONINVASIVE_VARS}
    for r in runA["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_SMOKE
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert "_like" in r["description"]
        # every accepted candidate genuinely spans >=2 distinct non-invasive families
        fams = {fam_of[v] for v in r["dedup_key"].split("|")}
        assert len(fams) >= 2, f"{r['candidate_id']} is not cross-family: {fams}"


def test_A_single_marker_and_direct_readout_rejected(runA):
    reasons = {r["reject_reason"] for r in runA["rej"]}
    assert "KNOWN_TRIVIAL_SINGLE_NONINVASIVE_MARKER" in reasons       # ARR / urinary aldosterone alone
    assert "DIRECT_DETECTION_NOT_INFERENCE_SIGNATURE" in reasons      # sEV/cfDNA ddPCR alone = detection
    assert "SAME_FAMILY_NOT_CROSS_FAMILY" in reasons                  # within-family combo rejected
    assert "NO_MULTIVARIATE_GAIN" in reasons                          # red-team gain gate fires


def test_A_no_direct_molecular_leakage_in_accepted(runA):
    # the two direct-molecular readouts must never appear inside an accepted inference signature
    direct = {v["primary_var"] for v in fde.NONINVASIVE_VARS if v["direct_molecular"]}
    assert direct, "expected at least one direct_molecular variable"
    assert any(r["reject_reason"] == "DIRECT_DETECTION_LEAKAGE" for r in runA["rej"])
    for r in runA["cand"]:
        assert not (set(r["dedup_key"].split("|")) & direct), f"leakage var in {r['candidate_id']}"


def test_A_experiment_rows_are_noninvasive_packages(runA):
    assert len(runA["exp"]) == len(runA["cand"])
    for r in runA["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "non-invasive" in r["hypothesis"]
        assert "LEVEL_0" in r["truth_ladder_upgrade"]


def test_A_frontier_scores_sorted_and_no_overclaim(runA):
    scores = [float(r["frontier_score"]) for r in runA["cand"]]
    assert scores == sorted(scores, reverse=True)
    blob = " ".join(json.dumps(x) for x in (runA["cand"], runA["rej"], runA["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, FORBIDDEN_STRENGTH_PHRASES[:5])


# =================================================================================================
# Campaign C — mutation / subtype model discovery
# =================================================================================================
@pytest.fixture(scope="module")
def runC(tmp_path_factory):
    out = tmp_path_factory.mktemp("frontierC")
    man = fde.run_frontier_cycle(out, campaign="C")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "C"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "C"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "C"],
    }


def test_C_generates_multivariate_level0_models(runC):
    assert runC["man"]["campaign_chosen"] == "C"
    assert len(runC["cand"]) >= 5, "campaign C produced too few subtype models"
    for r in runC["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_SMOKE
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert "_like" in r["description"]                      # subtype-like only, never exact mutation
        # every accepted model genuinely fuses >=2 features
        assert len(r["dedup_key"].split(":")[-1].split("|")) >= 2, f"{r['candidate_id']} not multivariate"
        # model family is one of the declared families
        assert any(fam in r["description"] for fam in fde.MODEL_FAMILIES)


def test_C_single_feature_rejected_and_gates_declared(runC):
    reasons = {r["reject_reason"] for r in runC["rej"]}
    assert "TRIVIAL_SINGLE_FEATURE_MODEL" in reasons          # a single feature is a marker, not a model
    # every subtype contributes exactly one always-on single-feature falsification
    n_trivial = sum(1 for r in runC["rej"] if r["reject_reason"] == "TRIVIAL_SINGLE_FEATURE_MODEL")
    assert n_trivial == len(fde.MODEL_SUBTYPES)
    # any rejection must be one of the declared gate reasons (no rogue reasons)
    assert reasons <= {"TRIVIAL_SINGLE_FEATURE_MODEL", "NO_MODEL_BEATS_SINGLE_FEATURE",
                       "WEAK_SYNTHETIC_SIGNAL", "UNSTABLE_ACROSS_SPLITS"}
    # accepted models advertise a positive held-out gain over their best single feature
    assert all("beating its best single feature" in r["why_not_trivial"] for r in runC["cand"])


def test_C_redteam_gate_kills_signalless_models(monkeypatch):
    # on a SIGNAL-LESS (pure-noise) cohort no multivariate model can beat its best single feature -> the
    # red-team NO_MODEL_BEATS_SINGLE_FEATURE gate fires and nothing weak is promoted as a discovery.
    import numpy as np
    import pandas as pd

    def noise_cohort(n: int = 260, seed: int = 0):
        rng = np.random.default_rng(seed)
        df = pd.DataFrame({"subtype_latent": rng.choice(fde.MODEL_SUBTYPES, size=n)})
        for var in fde.C_FEATURE_META:
            df[var] = rng.normal(0.0, 1.0, n).round(4)
        return df

    monkeypatch.setattr(fde, "make_subtype_model_cohort", noise_cohort)
    accepted, rejected = fde.generate_subtype_model_candidates(cycle=1)
    reasons = {r["reject_reason"] for r in rejected}
    assert {"NO_MODEL_BEATS_SINGLE_FEATURE", "WEAK_SYNTHETIC_SIGNAL"} & reasons, reasons
    assert not accepted, "pure-noise cohort should not promote subtype models"


def test_C_no_direct_molecular_leakage_in_feature_pool(runC):
    # the direct molecular readouts (sEV/cfDNA ddPCR) are excluded from the subtype-model feature pool
    direct = {v["primary_var"] for v in fde.NONINVASIVE_VARS if v["direct_molecular"]}
    assert direct
    assert not (set(fde.C_FEATURE_META) & direct), "direct molecular readout leaked into model feature pool"


def test_C_experiment_rows_and_no_overclaim(runC):
    assert len(runC["exp"]) == len(runC["cand"])
    for r in runC["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "subtype model" in r["hypothesis"]
        assert "LEVEL_0" in r["truth_ladder_upgrade"]
    scores = [float(r["frontier_score"]) for r in runC["cand"]]
    assert scores == sorted(scores, reverse=True)
    blob = " ".join(json.dumps(x) for x in (runC["cand"], runC["rej"], runC["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, ("lab-ready", "lab_ready", "validated candidate", "cure", "treatment", "proven"))


# =================================================================================================
# Campaign D — neoantigen / mutation-spanning peptide window discovery (register-based, compute-only)
# =================================================================================================
@pytest.fixture(scope="module")
def runD(tmp_path_factory):
    out = tmp_path_factory.mktemp("frontierD")
    man = fde.run_frontier_cycle(out, campaign="D")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "D"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "D"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "D"],
    }


def test_D_generates_ranked_register_windows(runD):
    assert runD["man"]["campaign_chosen"] == "D"
    assert len(runD["cand"]) >= 5, "campaign D produced too few register windows"
    for r in runD["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_REGISTER          # NOT a synthetic-cohort AUC source
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0
        # dedup_key encodes the register: gene:hgvs:L<len>:P<pos>
        assert r["dedup_key"].count(":") == 3 and ":L" in r["dedup_key"] and ":P" in r["dedup_key"]
    scores = [float(r["frontier_score"]) for r in runD["cand"]]
    assert scores == sorted(scores, reverse=True)


def test_D_windows_are_mutation_spanning_8_11mer(runD):
    for r in runD["cand"]:
        _gene, _hgvs, lpart, ppart = r["dedup_key"].split(":")
        L = int(lpart[1:])
        mp = int(ppart[1:])
        assert L in fde.NEO_LENGTHS, f"{r['candidate_id']} bad length {L}"
        assert fde._window_spans(L, mp), f"{r['candidate_id']} window does not span the mutation"


def test_D_spanning_predicate_unit():
    # the mutated residue must sit inside the peptide and the length must be a class I length
    assert fde._window_spans(9, 5) and fde._window_spans(8, 1) and fde._window_spans(11, 11)
    assert not fde._window_spans(9, 0)      # position 0 is N-terminal flank, not spanning
    assert not fde._window_spans(9, 10)     # past the C-terminus
    assert not fde._window_spans(7, 4)      # 7mer is not a valid class I length
    assert not fde._window_spans(12, 6)     # 12mer is not enumerated here


def test_D_indel_wildtype_and_redundant_rejected(runD):
    reasons = {r["reject_reason"] for r in runD["rej"]}
    assert "INDEL_REGISTER_AMBIGUOUS" in reasons          # in-frame indel hotspots -> register ambiguous
    assert "WILD_TYPE_NOT_NEOANTIGEN" in reasons          # matched WT window is self, not a neoantigen
    assert "REDUNDANT_LOWER_PRIORITY_REGISTER" in reasons  # dedup of overlapping registers per driver
    assert reasons <= {"INDEL_REGISTER_AMBIGUOUS", "WILD_TYPE_NOT_NEOANTIGEN",
                       "REDUNDANT_LOWER_PRIORITY_REGISTER"}
    # no accepted candidate is an in-frame indel driver (register ambiguous)
    indel = {f"{d['gene']} {d['hgvs_p']}" for d in fde.RECURRENT_DRIVERS if d["mut_class"] != "missense"}
    assert indel
    for r in runD["cand"]:
        assert not any(tag in r["description"] for tag in indel), f"indel leaked into {r['candidate_id']}"


def test_D_no_overclaim_assumed_mutation_and_heuristic_not_binder(runD):
    blob = " ".join(json.dumps(x) for x in (runD["cand"], runD["rej"], runD["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, (*FORBIDDEN_STRENGTH_PHRASES, "presented neoantigen"))
    for r in runD["cand"]:
        # the score is explicitly a triage heuristic, NOT a binding prediction
        assert "not a netmhcpan" in r["why_it_may_fail"].lower()
        assert "needs_sequence" in r["why_it_may_fail"].lower()
        # predictors stay NEEDS_* in the next experiment, never invented
        assert "netmhcpan" in r["next_experiment"].lower() and "mhcflurry" in r["next_experiment"].lower()


def test_D_no_peptide_sequence_fabricated(runD):
    # without a real FASTA, NO amino-acid sequence is emitted. Scan only register-bearing fields, because
    # explanatory fields legitimately contain uppercase words such as TRANSPARENT/NEEDS_SEQUENCE.
    import re
    pep = re.compile(r"[ACDEFGHIKLMNPQRSTVWY]{8,}")
    for r in runD["cand"]:
        blob = " ".join(str(r[k]) for k in ("description", "dedup_key"))
        assert not pep.search(blob), f"looks like a fabricated peptide in {r['candidate_id']}: {blob}"


def test_D_experiment_rows_prepare_predictor_jobs(runD):
    assert len(runD["exp"]) == len(runD["cand"])
    for r in runD["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "neoantigen window" in r["hypothesis"]
        assert "netmhcpan" in r["assay"].lower() and "mhcflurry" in r["assay"].lower()
        assert "ms-immunopeptidomics" in r["assay"].lower()      # presentation step is required
        assert "LEVEL_0" in r["truth_ladder_upgrade"]


def test_D_manifest_and_next_steps(runD):
    man = runD["man"]
    assert man["results_are_synthetic"] is True
    assert all(v is False for v in man["guard"].values())
    assert man["truth_ladder_distribution"]["LEVEL_0_SYNTHETIC_SMOKE"] == \
        len([r for r in _read(runD["out"] / fde.F_CANDIDATES)])   # everything stays LEVEL_0
    ns = json.loads((runD["out"] / fde.F_NEXT_STEPS).read_text(encoding="utf-8"))
    assert ns["campaign_completed"] == "D"
    assert ns["stop_clean"] is True
    _assert_next_step_consistent(ns)


# =================================================================================================
# Campaign E - surfaceome AND/NOT gate discovery
# =================================================================================================
@pytest.fixture(scope="module")
def runE(tmp_path_factory):
    out = tmp_path_factory.mktemp("frontierE")
    man = fde.run_frontier_cycle(out, campaign="E")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "E"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "E"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "E"],
        "next": json.loads((out / fde.F_NEXT_STEPS).read_text(encoding="utf-8")),
    }


def test_E_generates_surfaceome_and_not_gate_level0_candidates(runE):
    assert runE["man"]["campaign_chosen"] == "E"
    assert len(runE["cand"]) >= 5, "campaign E produced too few surfaceome gates"
    assert any("|NOT:" in r["dedup_key"] for r in runE["cand"]), "expected optional NOT-gate candidates"
    for r in runE["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_SURFACE
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0
        assert r["dedup_key"].startswith("surface:")
        assert " AND " in r["description"]
        assert "double-key" in r["why_not_trivial"]
        assert "curated_expression_matrix" in r["why_not_trivial"]


def test_E_rejection_reasons_cover_surfaceome_redteam_gates(runE):
    reasons = {r["reject_reason"] for r in runE["rej"]}
    assert "SINGLE_MARKER_NOT_AND_GATE" in reasons
    assert "INTRACELLULAR_ONLY_SURFACE_KEY" in reasons
    assert "HEART_BRAIN_POSITIVE_INTERSECTION_FAIL" in reasons
    assert "HIGH_IMMUNE_VITAL_BACKGROUND" in reasons
    assert "DUPLICATE_GATE_LOGIC" in reasons
    assert "NO_AND_GAIN_OVER_BEST_SINGLE" in reasons
    assert "NORMAL_ADRENAL_BACKGROUND_TOO_HIGH" in reasons


def test_E_accepted_gates_exclude_heart_brain_and_intracellular_keys(runE):
    intracellular = {m["marker"] for m in fde.SURFACE_MARKERS if not m["surface_key"]}
    for r in runE["cand"]:
        parts = r["dedup_key"].removeprefix("surface:").split("|")
        positives = [p for p in parts if not p.startswith("NOT:")]
        assert len(positives) == 2
        assert not (set(positives) & intracellular)
        assert fde._surface_intersection(tuple(sorted(positives)), "heart") <= 1.0
        assert fde._surface_intersection(tuple(sorted(positives)), "brain") <= 1.0


def test_E_experiment_rows_are_surfaceome_protein_panels(runE):
    assert len(runE["exp"]) == len(runE["cand"])
    for r in runE["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "surfaceome double-key gate" in r["hypothesis"]
        assert "multiplex IHC" in r["assay"]
        assert "heart" in r["negative_control"] and "brain" in r["negative_control"]
        assert "LEVEL_0" in r["truth_ladder_upgrade"]


def test_E_no_overclaim_text_and_manifest_uses_campaign_metadata(runE):
    blob = " ".join(json.dumps(x) for x in (runE["cand"], runE["rej"], runE["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, (*FORBIDDEN_STRENGTH_PHRASES, "natural presentation", "t-cell activity"))
    man = runE["man"]
    assert "CURATED LITERATURE expression matrix" in man["honesty_warning"]
    assert man["campaign_registry"]["E"]["status"] == "IMPLEMENTED"
    assert runE["next"]["campaign_completed"] == "E"
    _assert_next_step_consistent(runE["next"])
    assert any("protein-level expression" in x for x in runE["next"]["data_needed"])


def test_E_cumulative_merge_preserves_other_campaigns_and_refreshes_E(tmp_path):
    fde.run_frontier_cycle(tmp_path, campaign="B")
    b_first = [r["candidate_id"] for r in _read(tmp_path / fde.F_CANDIDATES) if r["campaign"] == "B"]
    fde.run_frontier_cycle(tmp_path, campaign="E")
    merged = _read(tmp_path / fde.F_CANDIDATES)
    assert {"B", "E"} <= {r["campaign"] for r in merged}
    assert b_first == [r["candidate_id"] for r in merged if r["campaign"] == "B"]
    e_first = [r["candidate_id"] for r in merged if r["campaign"] == "E"]
    fde.run_frontier_cycle(tmp_path, campaign="E")
    refreshed = _read(tmp_path / fde.F_CANDIDATES)
    e_second = [r["candidate_id"] for r in refreshed if r["campaign"] == "E"]
    assert len(e_second) == len(set(e_second))
    assert len(e_second) == len(e_first)


def test_E_newly_implemented_planned_campaign_is_selected_unforced(tmp_path):
    prior_state = {
        "cycle": 2,
        "last_campaign": "A",
        "campaigns": {
            "A": {"run_count": 1, "last_cycle": 2, "status": "IMPLEMENTED"},
            "B": {"run_count": 1, "last_cycle": 1, "status": "IMPLEMENTED"},
            "C": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "D": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "E": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "F": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "G": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "H": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "I": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "J": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
        },
        "history": [{"cycle": 1, "campaign": "B", "accepted": 28, "rejected": 35},
                    {"cycle": 2, "campaign": "A", "accepted": 117, "rejected": 81}],
    }
    (tmp_path / fde.F_STATE).write_text(json.dumps(prior_state), encoding="utf-8")
    man = fde.run_frontier_cycle(tmp_path)
    assert man["campaign_chosen"] == "E"
    st = json.loads((tmp_path / fde.F_STATE).read_text(encoding="utf-8"))
    assert st["cycle"] == 3
    assert st["campaigns"]["E"]["run_count"] == 1
    assert "_just_implemented" not in st["campaigns"]["E"]


# =================================================================================================
# Campaign F - molecule / natural product RDKit screen
# =================================================================================================
@pytest.fixture(scope="module")
def runF(tmp_path_factory):
    if not fde._HAS_RDKIT:
        pytest.skip("RDKit unavailable: campaign F records RDKIT_UNAVAILABLE instead of ranking molecules")
    out = tmp_path_factory.mktemp("frontierF")
    man = fde.run_frontier_cycle(out, campaign="F")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "F"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "F"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "F"],
        "next": json.loads((out / fde.F_NEXT_STEPS).read_text(encoding="utf-8")),
    }


def test_F_generates_rdkit_admet_level0_molecule_candidates(runF):
    assert runF["man"]["campaign_chosen"] == "F"
    assert len(runF["cand"]) >= 4, "campaign F produced too few molecule hypotheses"
    for r in runF["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_MOLECULE
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0
        assert r["output_path"].endswith(fde.F_CANDIDATES)
        assert "RDKit fingerprint similarity" in r["why_not_trivial"]
        assert "descriptor/PAINS ADMET screen" in r["why_not_trivial"]
        assert "reproducible_output_path=" in r["why_not_trivial"]


def test_F_rejection_reasons_cover_molecule_redteam_gates(runF):
    reasons = {r["reject_reason"] for r in runF["rej"]}
    assert "SEED_COMPOUND_NOT_DISCOVERY" in reasons
    assert "HIGH_CARDIAC_CNS_PROXY" in reasons
    assert "DESCRIPTOR_OR_PAIN_FLAG" in reasons
    assert "NON_MOLECULE_PRIOR_REJECTED" in reasons
    assert "WEAK_MOLECULAR_ACTION_LAYER" in reasons
    seed_rejects = [r for r in runF["rej"] if r["reject_reason"] == "SEED_COMPOUND_NOT_DISCOVERY"]
    assert len(seed_rejects) == len(fde.MOLECULE_SEEDS)


def test_F_experiment_rows_are_preclinical_counterscreen_packages(runF):
    assert len(runF["exp"]) == len(runF["cand"])
    for r in runF["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "hERG" in r["assay"]
        assert "viability" in r["assay"]
        assert "negative controls" in r["assay"]
        assert "LEVEL_0" in r["truth_ladder_upgrade"]


def test_F_no_overclaim_text_and_manifest_uses_campaign_metadata(runF):
    blob = " ".join(json.dumps(x) for x in (runF["cand"], runF["rej"], runF["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, (*FORBIDDEN_STRENGTH_PHRASES, "natural presentation", "t-cell activity"))
    man = runF["man"]
    assert "Molecule/natural-product rows" in man["honesty_warning"]
    assert man["campaign_registry"]["F"]["status"] == "IMPLEMENTED"
    assert runF["next"]["campaign_completed"] == "F"
    _assert_next_step_consistent(runF["next"])
    assert any("CYP11B2 vs CYP11B1" in x for x in runF["next"]["data_needed"])


def test_F_newly_implemented_planned_campaign_is_selected_unforced(tmp_path):
    prior_state = {
        "cycle": 3,
        "last_campaign": "E",
        "campaigns": {
            "A": {"run_count": 1, "last_cycle": 2, "status": "IMPLEMENTED"},
            "B": {"run_count": 1, "last_cycle": 1, "status": "IMPLEMENTED"},
            "C": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "D": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "E": {"run_count": 1, "last_cycle": 3, "status": "IMPLEMENTED"},
            "F": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "G": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "H": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "I": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "J": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
        },
        "history": [{"cycle": 1, "campaign": "B", "accepted": 28, "rejected": 35},
                    {"cycle": 2, "campaign": "A", "accepted": 117, "rejected": 81},
                    {"cycle": 3, "campaign": "E", "accepted": 60, "rejected": 85}],
    }
    (tmp_path / fde.F_STATE).write_text(json.dumps(prior_state), encoding="utf-8")
    man = fde.run_frontier_cycle(tmp_path)
    assert man["campaign_chosen"] == "F"
    st = json.loads((tmp_path / fde.F_STATE).read_text(encoding="utf-8"))
    assert st["cycle"] == 4
    assert st["campaigns"]["F"]["run_count"] == 1
    assert "_just_implemented" not in st["campaigns"]["F"]


# =================================================================================================
# Campaign G - dataset acquisition and real-data upgrade
# =================================================================================================
@pytest.fixture(scope="module")
def runG(tmp_path_factory):
    out = tmp_path_factory.mktemp("frontierG")
    man = fde.run_frontier_cycle(out, campaign="G")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "G"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "G"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "G"],
        "next": json.loads((out / fde.F_NEXT_STEPS).read_text(encoding="utf-8")),
    }


def test_G_generates_dataset_upgrade_level0_candidates(runG):
    assert runG["man"]["campaign_chosen"] == "G"
    assert len(runG["cand"]) == len(fde.DATASET_UPGRADE_SPECS)
    for r in runG["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_DATASET
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0
        assert r["output_path"].endswith(fde.F_CANDIDATES)
        assert "schema/template/importer package" in r["why_not_trivial"]
        assert fde.DATASET_UPGRADE_FORMULA in r["why_not_trivial"]
        assert "validator=frontier_discovery_engine.py::validate_dataset_upgrade_schema" in r["why_not_trivial"]
        assert "reproducible_output_path=" in r["why_not_trivial"]


def test_G_writes_reproducible_templates_and_manifest(runG):
    tdir = runG["out"] / fde.DATASET_TEMPLATE_DIRNAME
    assert tdir.exists()
    manifest_path = tdir / "frontier_dataset_template_manifest.json"
    assert manifest_path.exists()
    tm = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert tm["campaign"] == "G"
    assert tm["template_count"] == len(fde.DATASET_UPGRADE_SPECS)
    assert tm["score_formula"] == fde.DATASET_UPGRADE_FORMULA
    for spec in fde.DATASET_UPGRADE_SPECS:
        path = tdir / spec["filename"]
        assert path.exists(), f"missing template {spec['filename']}"
        header = path.read_text(encoding="utf-8").splitlines()[0].split(",")
        assert header == spec["required_columns"]


def test_G_rejects_missing_real_inputs_and_invalid_schema(tmp_path, runG):
    reasons = {r["reject_reason"] for r in runG["rej"]}
    assert "REAL_INPUT_MISSING" in reasons
    assert len([r for r in runG["rej"] if r["reject_reason"] == "REAL_INPUT_MISSING"]) == \
        len(fde.DATASET_UPGRADE_SPECS)

    spec = fde.dataset_upgrade_spec_by_code("FFPE_LABELS")
    bad = tmp_path / "bad_ffpe.csv"
    bad.write_text("sample_id,patient_id\nS1,P1\n", encoding="utf-8")
    v_bad = fde.validate_dataset_upgrade_schema(bad, spec)
    assert v_bad["status"] == "INVALID_SCHEMA"
    assert "ffpe_driver_gene" in v_bad["missing_columns"]

    good = tmp_path / "good_ffpe.csv"
    good.write_text(",".join(spec["required_columns"]) + "\n" + ",".join(spec["example_row"]) + "\n",
                    encoding="utf-8")
    v_good = fde.validate_dataset_upgrade_schema(good, spec)
    assert v_good["status"] == "VALID"
    assert v_good["row_count"] == 1


def test_G_ranks_largest_truth_ladder_blocker_first(runG):
    scores = [float(r["frontier_score"]) for r in runG["cand"]]
    assert scores == sorted(scores, reverse=True)
    assert runG["cand"][0]["dedup_key"] == "dataset:ffpe_labels"
    assert "truth_blocker=1.0" in runG["cand"][0]["why_not_trivial"]


def test_G_experiment_rows_are_dataset_ingestion_packages(runG):
    assert len(runG["exp"]) == len(runG["cand"])
    for r in runG["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "schema" in r["hypothesis"].lower() or "schema" in r["assay"].lower()
        assert "LEVEL_0" in r["truth_ladder_upgrade"]


def test_G_no_overclaim_text_and_manifest_uses_campaign_metadata(runG):
    blob = " ".join(json.dumps(x) for x in (runG["cand"], runG["rej"], runG["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, (*FORBIDDEN_STRENGTH_PHRASES, "natural presentation", "t-cell activity"))
    man = runG["man"]
    assert "Dataset-acquisition rows" in man["honesty_warning"]
    assert man["campaign_registry"]["G"]["status"] == "IMPLEMENTED"
    assert runG["next"]["campaign_completed"] == "G"
    _assert_next_step_consistent(runG["next"])
    assert any("frontier_dataset_inputs" in x for x in runG["next"]["data_needed"])


def test_G_newly_implemented_planned_campaign_is_selected_unforced(tmp_path):
    prior_state = {
        "cycle": 4,
        "last_campaign": "F",
        "campaigns": {
            "A": {"run_count": 1, "last_cycle": 2, "status": "IMPLEMENTED"},
            "B": {"run_count": 1, "last_cycle": 1, "status": "IMPLEMENTED"},
            "C": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "D": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "E": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "F": {"run_count": 1, "last_cycle": 4, "status": "IMPLEMENTED"},
            "G": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "H": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "I": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "J": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
        },
        "history": [{"cycle": 1, "campaign": "B", "accepted": 28, "rejected": 35},
                    {"cycle": 2, "campaign": "A", "accepted": 117, "rejected": 81},
                    {"cycle": 3, "campaign": "E", "accepted": 60, "rejected": 85},
                    {"cycle": 4, "campaign": "F", "accepted": 6, "rejected": 7}],
    }
    (tmp_path / fde.F_STATE).write_text(json.dumps(prior_state), encoding="utf-8")
    man = fde.run_frontier_cycle(tmp_path)
    assert man["campaign_chosen"] == "G"
    st = json.loads((tmp_path / fde.F_STATE).read_text(encoding="utf-8"))
    assert st["cycle"] == 5
    assert st["campaigns"]["G"]["run_count"] == 1
    assert "_just_implemented" not in st["campaigns"]["G"]


# =================================================================================================
# Campaign H - GUI perfection ES/EN
# =================================================================================================
@pytest.fixture(scope="module")
def runH(tmp_path_factory):
    out = tmp_path_factory.mktemp("frontierH")
    man = fde.run_frontier_cycle(out, campaign="H")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "H"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "H"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "H"],
        "next": json.loads((out / fde.F_NEXT_STEPS).read_text(encoding="utf-8")),
    }


def test_H_generates_gui_control_level0_candidates(runH):
    assert runH["man"]["campaign_chosen"] == "H"
    assert len(runH["cand"]) == len(fde.GUI_CONTROL_SPECS)
    assert not runH["rej"]
    labels = " ".join(r["description"] for r in runH["cand"])
    assert "template directory" in labels
    assert "template manifest" in labels
    assert "frontier_dataset_inputs" in labels
    assert "missing real-input status" in labels
    assert "real ChEMBL CYP11B2/CYP11B1 selectivity join" in labels
    for r in runH["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_GUI
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0
        assert r["output_path"].endswith(fde.F_CANDIDATES)
        assert fde.GUI_CONTROL_FORMULA in r["why_not_trivial"]
        assert "reproducible_output_path=" in r["why_not_trivial"]
        assert "Negative-control logic" in r["why_it_may_fail"]


def test_H_score_components_include_i18n_buttons_and_missing_input_status(runH):
    rows = {r["dedup_key"]: r for r in runH["cand"]}
    assert "gui:template_dir_button" in rows
    assert "gui:template_manifest_button" in rows
    assert "gui:expected_input_dir_exposure" in rows
    assert "gui:missing_input_status_render" in rows
    assert "gui:real_chembl_join_render" in rows
    assert "gui:conservative_text_parity" in rows
    for r in rows.values():
        assert "i18n_parity=1.0" in r["why_not_trivial"]
        assert "button_wiring=1.0" in r["why_not_trivial"]
    assert "g_missing_real_inputs=" in rows["gui:missing_input_status_render"]["why_not_trivial"]
    real = rows["gui:real_chembl_join_render"]["why_not_trivial"]
    assert "real_join_status=DATASET_SUPPORTED" in real
    assert "real_f_matched=0/6" in real
    assert "real_cyp11b2_molecules=1825" in real


def test_H_experiment_rows_are_gui_smoke_controls(runH):
    assert len(runH["exp"]) == len(runH["cand"])
    for r in runH["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert "CandidateFactoryDiscoveryPanel" in r["assay"]
        assert "REAL_INPUT_MISSING" in r["assay"]
        assert "LEVEL_0" in r["truth_ladder_upgrade"]
    real_exp = [r for r in runH["exp"] if "ChEMBL CYP11B2/CYP11B1" in r["hypothesis"]]
    assert real_exp
    assert "DATASET_SUPPORTED_REAL_CHEMBL" in real_exp[0]["hypothesis"]
    assert "0/6" in real_exp[0]["negative_control"]


def test_H_no_overclaim_text_and_manifest_uses_campaign_metadata(runH):
    blob = " ".join(json.dumps(x) for x in (runH["cand"], runH["rej"], runH["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, (*FORBIDDEN_STRENGTH_PHRASES, "natural presentation", "t-cell activity"))
    man = runH["man"]
    assert "GUI rows are COMPUTE-ONLY software controls" in man["honesty_warning"]
    assert man["campaign_registry"]["H"]["status"] == "IMPLEMENTED"
    assert runH["next"]["campaign_completed"] == "H"
    # I is implemented now, so the first NOT-yet-implemented campaign recommended after H is the next planned
    _assert_next_step_consistent(runH["next"])
    assert any("CandidateFactoryDiscoveryPanel" in x for x in runH["next"]["data_needed"])


def test_H_newly_implemented_planned_campaign_is_selected_unforced(tmp_path):
    prior_state = {
        "cycle": 5,
        "last_campaign": "G",
        "campaigns": {
            "A": {"run_count": 1, "last_cycle": 2, "status": "IMPLEMENTED"},
            "B": {"run_count": 1, "last_cycle": 1, "status": "IMPLEMENTED"},
            "C": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "D": {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"},
            "E": {"run_count": 1, "last_cycle": 3, "status": "IMPLEMENTED"},
            "F": {"run_count": 1, "last_cycle": 4, "status": "IMPLEMENTED"},
            "G": {"run_count": 1, "last_cycle": 5, "status": "IMPLEMENTED"},
            "H": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "I": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "J": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
        },
        "history": [{"cycle": 1, "campaign": "B", "accepted": 28, "rejected": 35},
                    {"cycle": 2, "campaign": "A", "accepted": 117, "rejected": 81},
                    {"cycle": 3, "campaign": "E", "accepted": 60, "rejected": 85},
                    {"cycle": 4, "campaign": "F", "accepted": 6, "rejected": 7},
                    {"cycle": 5, "campaign": "G", "accepted": 11, "rejected": 11}],
    }
    (tmp_path / fde.F_STATE).write_text(json.dumps(prior_state), encoding="utf-8")
    man = fde.run_frontier_cycle(tmp_path)
    assert man["campaign_chosen"] == "H"
    st = json.loads((tmp_path / fde.F_STATE).read_text(encoding="utf-8"))
    assert st["cycle"] == 6
    assert st["campaigns"]["H"]["run_count"] == 1
    assert "_just_implemented" not in st["campaigns"]["H"]


# =================================================================================================
# Campaign I - red-team / falsification (compute-only audit of the ACCUMULATED frontier rows)
# =================================================================================================
_I_N_FALSIFICATION = sum(1 for c in fde.RED_TEAM_CHECKS if c["kind"] == "falsification")
_I_N_REDUNDANT = sum(1 for c in fde.RED_TEAM_CHECKS if c["kind"] == "redundant_control")


@pytest.fixture(scope="module")
def runI(tmp_path_factory):
    """Populate the cumulative tables with two REAL campaigns (A + B), then red-team them with I, so the
    audit runs over genuine accumulated rows from more than one campaign (production-like)."""
    out = tmp_path_factory.mktemp("frontierI")
    fde.run_frontier_cycle(out, campaign="A")
    fde.run_frontier_cycle(out, campaign="B")
    man = fde.run_frontier_cycle(out, campaign="I")
    return {
        "out": out, "man": man,
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "I"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "I"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "I"],
        "next": json.loads((out / fde.F_NEXT_STEPS).read_text(encoding="utf-8")),
    }


def test_I_generates_red_team_falsification_level0_packages(runI):
    assert runI["man"]["campaign_chosen"] == "I"
    # every falsification probe yields exactly one accepted PACKAGE row (redundant controls do not)
    assert len(runI["cand"]) == _I_N_FALSIFICATION
    for r in runI["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_REDTEAM
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0
        assert r["output_path"].endswith(fde.F_CANDIDATES)
        # a package is a falsification PACKAGE, never a biological candidate
        assert "red-team falsification package" in r["description"]
        assert fde.RED_TEAM_FORMULA in r["why_not_trivial"]
        assert "reproducible_output_path=" in r["why_not_trivial"]
        # multi-layer: it JOINS the candidates + rejected tables of the audited campaigns
        assert "campaigns [A,B]" in r["why_not_trivial"]
        assert fde.F_CANDIDATES in r["why_not_trivial"] and fde.F_REJECTED in r["why_not_trivial"]
        # negative-control logic is carried on every package
        assert "Negative-control logic" in r["why_it_may_fail"]


def test_I_redundant_controls_are_rejected_as_non_falsifications(runI):
    reasons = [r["reject_reason"] for r in runI["rej"]]
    # every redundant_control probe is itself rejected (a negative control ON the red-team)
    assert reasons.count("REDUNDANT_WITH_ENGINE_GATE") == _I_N_REDUNDANT
    redundant = [r for r in runI["rej"] if r["reject_reason"] == "REDUNDANT_WITH_ENGINE_GATE"]
    for r in redundant:
        assert "no falsification power" in r["reject_detail"]
        assert r["synthetic_smoke"] == "True"
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"


def test_I_detectors_flag_injected_defects_and_pass_clean_controls():
    """Unit test of every falsification probe: a deliberately injected defect MUST be flagged and a clean
    engine-gated control MUST NOT be — the positive/negative controls on the detectors themselves."""
    direct_var = sorted(fde._DIRECT_NI_VARS)[0]
    clean = {
        "candidate_id": "FRNT-A-NIV-001", "campaign": "A",
        "dedup_key": "ni_blood_arr|ni_urine_aldo", "synthetic_smoke": "True",
        "truth_level": "LEVEL_0_SYNTHETIC_SMOKE", "frontier_score": "0.40",
        "output_path": "x/" + fde.F_CANDIDATES, "why_it_may_fail": "synthetic cohort",
        "kill_criterion": "AUC <= best single component",
        "description": "non-invasive signature", "why_not_trivial": "fuses distinct families",
    }

    # ILLEGITIMATE_TRUTH_CLIMB
    climb = {**clean, "candidate_id": "FRNT-A-NIV-BAD", "truth_level": "LEVEL_2_COMPUTED_WITH_REAL_HLA"}
    res = fde._red_team_detect("ILLEGITIMATE_TRUTH_CLIMB", [clean, climb], [])
    assert res["flagged"] == ["FRNT-A-NIV-BAD"]

    # DUPLICATE_CANDIDATE_ID
    res = fde._red_team_detect("DUPLICATE_CANDIDATE_ID", [clean, dict(clean)], [])
    assert clean["candidate_id"] in res["flagged"]
    res = fde._red_team_detect("DUPLICATE_CANDIDATE_ID",
                               [clean, {**clean, "candidate_id": "FRNT-A-NIV-002"}], [])
    assert res["flagged"] == []

    # DEDUP_KEY_COLLISION (same campaign + same dedup_key, distinct ids)
    coll = {**clean, "candidate_id": "FRNT-A-NIV-002"}
    res = fde._red_team_detect("DEDUP_KEY_COLLISION", [clean, coll], [])
    assert "A:ni_blood_arr|ni_urine_aldo" in res["flagged"]

    # DIRECT_DETECTION_LEAKAGE (accepted Campaign A row carrying a direct-molecular var)
    leak = {**clean, "candidate_id": "FRNT-A-NIV-LEAK", "dedup_key": f"ni_blood_arr|{direct_var}"}
    res = fde._red_team_detect("DIRECT_DETECTION_LEAKAGE", [clean, leak], [])
    assert leak["candidate_id"] in res["flagged"] and clean["candidate_id"] not in res["flagged"]

    # TEMPLATE_AS_EVIDENCE (a row asserting a template IS biological evidence) vs the disclaimer control
    tmpl = {**clean, "candidate_id": "FRNT-G-DATA-X",
            "why_not_trivial": "this template is biological evidence"}
    ok = {**clean, "candidate_id": "FRNT-H-GUI-X",
          "why_it_may_fail": "templates and empty folders are not biological evidence"}
    res = fde._red_team_detect("TEMPLATE_AS_EVIDENCE", [ok, tmpl], [])
    assert tmpl["candidate_id"] in res["flagged"] and ok["candidate_id"] not in res["flagged"]

    # STALE_OUTPUT_PATH
    stale = {**clean, "candidate_id": "FRNT-A-NIV-STALE", "output_path": "old/path.csv"}
    res = fde._red_team_detect("STALE_OUTPUT_PATH", [clean, stale], [])
    assert stale["candidate_id"] in res["flagged"] and clean["candidate_id"] not in res["flagged"]

    # ABSENT_FALSIFICATION_TEXT
    absent = {**clean, "candidate_id": "FRNT-A-NIV-ABSENT", "kill_criterion": ""}
    res = fde._red_team_detect("ABSENT_FALSIFICATION_TEXT", [clean, absent], [])
    assert absent["candidate_id"] in res["flagged"] and clean["candidate_id"] not in res["flagged"]


def test_I_score_overconcentration_flags_dominated_top_decile_only():
    dominated = ([{"candidate_id": f"B{i}", "campaign": "B", "frontier_score": str(0.10 + 0.01 * i)}
                  for i in range(18)]
                 + [{"candidate_id": "TOP1", "campaign": "A", "frontier_score": "0.99"},
                    {"candidate_id": "TOP2", "campaign": "A", "frontier_score": "0.98"}])
    assert fde._red_team_detect("SCORE_OVERCONCENTRATION", dominated, [])["flagged"]

    balanced = ([{"candidate_id": f"B{i}", "campaign": "B", "frontier_score": str(0.10 + 0.01 * i)}
                 for i in range(18)]
                + [{"candidate_id": "T1", "campaign": "A", "frontier_score": "0.99"},
                   {"candidate_id": "T2", "campaign": "B", "frontier_score": "0.98"}])
    assert fde._red_team_detect("SCORE_OVERCONCENTRATION", balanced, [])["flagged"] == []


def test_I_flag_path_emits_explicit_rejected_rows(tmp_path):
    """Pre-seed the cumulative candidates table with injected defects, then run Campaign I end-to-end and
    confirm each failed control produces an explicit FRNT-I-FLAG-* rejected row (the audit is never silent)."""
    direct_var = sorted(fde._DIRECT_NI_VARS)[0]

    def row(**kw):
        base = {c: "" for c in fde.CANDIDATE_COLUMNS}
        base.update(synthetic_smoke="True", truth_level="LEVEL_0_SYNTHETIC_SMOKE",
                    novelty_score="0.30", evidence_score="0.60", frontier_score="0.30",
                    why_it_may_fail="synthetic cohort", kill_criterion="AUC <= best single",
                    output_path="x/" + fde.F_CANDIDATES)
        base.update(kw)
        return base

    seeded = [
        row(candidate_id="FRNT-A-NIV-001", campaign="A", dedup_key="k1"),
        row(candidate_id="FRNT-A-NIV-001", campaign="A", dedup_key="k2"),            # DUPLICATE id
        row(candidate_id="FRNT-A-NIV-BAD", campaign="A", dedup_key="k3",
            truth_level="LEVEL_2_COMPUTED_WITH_REAL_HLA"),                            # ILLEGITIMATE climb
        row(candidate_id="FRNT-A-NIV-LEAK", campaign="A",
            dedup_key=f"ni_blood_arr|{direct_var}"),                                  # DIRECT leakage
    ]
    fde._write_csv(tmp_path / fde.F_CANDIDATES, seeded, fde.CANDIDATE_COLUMNS)
    fde._write_csv(tmp_path / fde.F_REJECTED, [], fde.REJECTED_COLUMNS)

    fde.run_frontier_cycle(tmp_path, campaign="I")
    rej = [r for r in _read(tmp_path / fde.F_REJECTED) if r["campaign"] == "I"]
    reasons = {r["reject_reason"] for r in rej}
    assert "DUPLICATE_CANDIDATE_ID_FLAGGED" in reasons
    assert "ILLEGITIMATE_TRUTH_CLIMB_FLAGGED" in reasons
    assert "DIRECT_DETECTION_LEAKAGE_FLAGGED" in reasons
    assert "REDUNDANT_WITH_ENGINE_GATE" in reasons          # redundant controls still rejected
    for r in rej:
        if r["reject_reason"].endswith("_FLAGGED"):
            assert "NOT a biological rejection" in r["reject_detail"]
    # the matching accepted PACKAGE still exists and reports the flag count
    cand = [r for r in _read(tmp_path / fde.F_CANDIDATES) if r["campaign"] == "I"]
    climb_pkg = next(r for r in cand if r["dedup_key"] == "redteam:illegitimate_truth_climb")
    assert "FLAGGED" in climb_pkg["why_not_trivial"]


def test_I_experiment_rows_are_zero_cost_internal_audits(runI):
    assert len(runI["exp"]) == len(runI["cand"])
    for r in runI["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["cost_tier"] == "ZERO_COST_INTERNAL_AUDIT"
        assert "NONE" in r["sample_needed"]
        assert "_red_team_detect" in r["assay"]
        assert "LEVEL_0" in r["truth_ladder_upgrade"]
        assert "NEVER raises a truth level" in r["truth_ladder_upgrade"]


def test_I_pass_is_not_evidence_no_overclaim_and_rotation_to_J(runI):
    blob = " ".join(json.dumps(x) for x in (runI["cand"], runI["rej"], runI["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, (*FORBIDDEN_STRENGTH_PHRASES, "natural presentation", "t-cell activity"))
    # the central honesty firewall: a red-team PASS is NOT biological validation and never raises a level
    for r in runI["cand"]:
        assert "NOT biological validation" in r["do_not_overclaim_reason"]
        assert "never raises a truth level" in r["do_not_overclaim_reason"]
        assert "is NOT evidence the biology is real" in r["why_it_may_fail"]
    man = runI["man"]
    assert "Red-team rows are COMPUTE-ONLY falsification packages" in man["honesty_warning"]
    assert man["campaign_registry"]["I"]["status"] == "IMPLEMENTED"
    assert runI["next"]["campaign_completed"] == "I"
    # I is implemented now, so the rotation advances to the next PLANNED campaign: J
    _assert_next_step_consistent(runI["next"])


def test_I_self_excludes_own_rows_and_is_idempotent(tmp_path):
    fde.run_frontier_cycle(tmp_path, campaign="A")
    fde.run_frontier_cycle(tmp_path, campaign="I")
    first = [r for r in _read(tmp_path / fde.F_CANDIDATES) if r["campaign"] == "I"]
    # re-running I must audit only the OTHER campaigns (never its own rows) and not grow the I set
    fde.run_frontier_cycle(tmp_path, campaign="I")
    second = [r for r in _read(tmp_path / fde.F_CANDIDATES) if r["campaign"] == "I"]
    assert len(second) == len(first) == _I_N_FALSIFICATION
    ids = [r["candidate_id"] for r in second]
    assert len(ids) == len(set(ids))
    for r in second:
        # the audited universe is campaign A only -> I never red-teams itself
        assert "campaigns [A]" in r["why_not_trivial"]


def test_I_newly_implemented_planned_campaign_is_selected_unforced(tmp_path):
    prior_state = {
        "cycle": 7,
        "last_campaign": "H",
        "campaigns": {
            "A": {"run_count": 1, "last_cycle": 2, "status": "IMPLEMENTED"},
            "B": {"run_count": 1, "last_cycle": 1, "status": "IMPLEMENTED"},
            "C": {"run_count": 1, "last_cycle": 3, "status": "IMPLEMENTED"},
            "D": {"run_count": 1, "last_cycle": 4, "status": "IMPLEMENTED"},
            "E": {"run_count": 1, "last_cycle": 5, "status": "IMPLEMENTED"},
            "F": {"run_count": 1, "last_cycle": 6, "status": "IMPLEMENTED"},
            "G": {"run_count": 1, "last_cycle": 6, "status": "IMPLEMENTED"},
            "H": {"run_count": 1, "last_cycle": 7, "status": "IMPLEMENTED"},
            "I": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
            "J": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
        },
        "history": [{"cycle": 7, "campaign": "H", "accepted": 5, "rejected": 0}],
    }
    (tmp_path / fde.F_STATE).write_text(json.dumps(prior_state), encoding="utf-8")
    man = fde.run_frontier_cycle(tmp_path)
    assert man["campaign_chosen"] == "I"
    st = json.loads((tmp_path / fde.F_STATE).read_text(encoding="utf-8"))
    assert st["cycle"] == 8
    assert st["campaigns"]["I"]["run_count"] == 1
    assert "_just_implemented" not in st["campaigns"]["I"]


# =================================================================================================
# Campaign J - wet-lab package generator (compute-only decision matrix)
# =================================================================================================
@pytest.fixture(scope="module")
def runJ(tmp_path_factory):
    """Build a production-like accumulated frontier in a temp dir, then run J exactly once."""
    out = tmp_path_factory.mktemp("frontierJ")
    for camp in ("A", "B", "F", "G", "H", "I"):
        fde.run_frontier_cycle(out, campaign=camp)
    man = fde.run_frontier_cycle(out, campaign="J")
    return {
        "out": out, "man": man, "accepted": man["_accepted"],
        "cand": [r for r in _read(out / fde.F_CANDIDATES) if r["campaign"] == "J"],
        "rej": [r for r in _read(out / fde.F_REJECTED) if r["campaign"] == "J"],
        "exp": [r for r in _read(out / fde.F_EXPERIMENTS) if r["campaign"] == "J"],
        "next": json.loads((out / fde.F_NEXT_STEPS).read_text(encoding="utf-8")),
        "state": json.loads((out / fde.F_STATE).read_text(encoding="utf-8")),
    }


def test_J_generates_validation_package_decision_matrix_level0(runJ):
    assert runJ["man"]["campaign_chosen"] == "J"
    assert len(runJ["cand"]) == len(fde.WETLAB_PACKAGE_SPECS)
    labels = " ".join(r["description"] for r in runJ["cand"])
    for token in ("non-invasive", "peptide-HLA", "molecule", "dataset-ingestion",
                  "GUI/operator", "red-team"):
        assert token in labels
    for r in runJ["cand"]:
        for c in REQUIRED_13:
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["synthetic_smoke"] == "True"
        assert r["inference_source"] == fde.SRC_WETLAB
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert tl.level_index(r["truth_level"]) == 0
        assert "validation package decision matrix" in r["description"]
        assert fde.WETLAB_PACKAGE_FORMULA in r["why_not_trivial"]
        assert fde.F_CANDIDATES in r["why_not_trivial"] and fde.F_REJECTED in r["why_not_trivial"]
        assert "provenance=" in r["why_not_trivial"]
        assert "reproducible_output_path=" in r["why_not_trivial"]
        assert "Negative-control/off-target logic" in r["why_it_may_fail"]
        assert "Blockers:" in r["why_it_may_fail"]


def test_J_rejects_package_antipattern_controls(runJ):
    reasons = {r["reject_reason"] for r in runJ["rej"]}
    assert {
        "TEMPLATE_OVERREAD_REJECTED",
        "NEGATIVE_CONTROL_SKIPPED",
        "FFPE_HLA_MS_GATE_SKIPPED",
        "SYNTHETIC_SMOKE_OVERCLAIM",
    } <= reasons
    for r in runJ["rej"]:
        assert r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE"
        assert "negative control on Campaign J" in r["reject_detail"]
        assert "not a biological rejection" in r["reject_detail"]


def test_J_experiment_rows_have_controls_cost_and_upgrade_conditions(runJ):
    assert len(runJ["exp"]) == len(runJ["cand"])
    cost_tiers = {spec["cost_tier"] for spec in fde.WETLAB_PACKAGE_SPECS}
    for r in runJ["exp"]:
        for c in ("hypothesis", "sample_needed", "assay", "positive_control", "negative_control",
                  "kill_criterion", "cost_tier", "truth_ladder_upgrade"):
            assert str(r[c]).strip() != "", f"{r['candidate_id']} empty {c}"
        assert r["cost_tier"] in cost_tiers
        assert "LEVEL_0" in r["truth_ladder_upgrade"]
        assert "control" in r["positive_control"].lower() or "case" in r["positive_control"].lower()
        assert "control" in r["negative_control"].lower() or "off-target" in r["negative_control"].lower()


def test_J_no_overread_no_overclaim_and_cheapest_first_order(runJ):
    blob = " ".join(json.dumps(x) for x in (runJ["cand"], runJ["rej"], runJ["exp"])).lower()
    _assert_absent(blob, EXACT_MUTATION_OVERCLAIMS)
    _assert_absent(blob, (*FORBIDDEN_STRENGTH_PHRASES, "natural presentation", "t-cell activity"))
    for r in runJ["cand"]:
        assert "not a protocol" in r["why_not_trivial"]
        assert "not a biological result" in r["do_not_overclaim_reason"]
        assert "does not upgrade truth by planning" in r["do_not_overclaim_reason"]
    ranks = [r["_package_spec"]["cost_rank"] for r in runJ["accepted"]]
    assert ranks == sorted(ranks)


def test_J_stop_rotation_after_registry_complete(runJ):
    man = runJ["man"]
    assert man["campaign_registry"]["J"]["status"] == "IMPLEMENTED"
    assert runJ["state"]["campaigns"]["J"]["run_count"] == 1
    assert runJ["next"]["campaign_completed"] == "J"
    assert runJ["next"]["planned_campaigns"] == []
    assert runJ["next"]["next_campaign_recommended"] in fde.CAMPAIGN_GENERATORS
    assert "run the least-run implemented campaign" in runJ["next"]["exact_next_step"]


def test_J_newly_implemented_planned_campaign_is_selected_unforced(tmp_path):
    prior_state = {
        "cycle": 8,
        "last_campaign": "I",
        "campaigns": {
            "A": {"run_count": 1, "last_cycle": 2, "status": "IMPLEMENTED"},
            "B": {"run_count": 1, "last_cycle": 1, "status": "IMPLEMENTED"},
            "C": {"run_count": 1, "last_cycle": 3, "status": "IMPLEMENTED"},
            "D": {"run_count": 1, "last_cycle": 4, "status": "IMPLEMENTED"},
            "E": {"run_count": 1, "last_cycle": 5, "status": "IMPLEMENTED"},
            "F": {"run_count": 1, "last_cycle": 6, "status": "IMPLEMENTED"},
            "G": {"run_count": 1, "last_cycle": 6, "status": "IMPLEMENTED"},
            "H": {"run_count": 1, "last_cycle": 7, "status": "IMPLEMENTED"},
            "I": {"run_count": 1, "last_cycle": 8, "status": "IMPLEMENTED"},
            "J": {"run_count": 0, "last_cycle": None, "status": "PLANNED"},
        },
        "history": [{"cycle": 8, "campaign": "I", "accepted": 8, "rejected": 2}],
    }
    (tmp_path / fde.F_STATE).write_text(json.dumps(prior_state), encoding="utf-8")
    man = fde.run_frontier_cycle(tmp_path)
    assert man["campaign_chosen"] == "J"
    st = json.loads((tmp_path / fde.F_STATE).read_text(encoding="utf-8"))
    assert st["cycle"] == 9
    assert st["campaigns"]["J"]["run_count"] == 1
    assert "_just_implemented" not in st["campaigns"]["J"]
