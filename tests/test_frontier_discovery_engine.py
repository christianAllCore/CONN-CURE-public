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
    """Fail with a small context snippet; pytest diffs on huge blobs are painfully slow."""
    for phrase in phrases:
        pos = blob.find(phrase)
        if pos != -1:
            ctx = blob[max(0, pos - 120):pos + len(phrase) + 120]
            pytest.fail(f"forbidden phrase leaked: {phrase!r}; context={ctx!r}")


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
    assert ns["next_campaign_recommended"] in fde.CAMPAIGN_REGISTRY
    assert ns["next_campaign_recommended"] not in fde.CAMPAIGN_GENERATORS  # a not-yet-implemented one
    assert "implement campaign" in ns["exact_next_step"]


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
    # D is implemented now -> the recommended next campaign is a not-yet-implemented one (E..J)
    assert ns["next_campaign_recommended"] in fde.CAMPAIGN_REGISTRY
    assert ns["next_campaign_recommended"] not in fde.CAMPAIGN_GENERATORS
