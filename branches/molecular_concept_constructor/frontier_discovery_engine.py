"""frontier_discovery_engine.py — autonomous FRONTIER discovery orchestrator (one campaign per cycle).

CONN-CURE is meant to be an autonomous, hypothesis-GENERATING computational platform for primary
aldosteronism / APA / adrenal hyperplasia — not a literature summariser. This module is the loop driver
behind `PROMPT_FRONTIER_DISCOVERY_FOREVER.md`:

  * each run advances EXACTLY ONE campaign (A..J) and MERGES its candidates into the cumulative
    `frontier_*` tables, so progress accretes across cycles instead of being overwritten;
  * a small state file rotates campaigns and records how many times each has run;
  * every candidate carries the 13-field frontier schema PLUS the shared TRUTH LADDER status
    (`truth_ladder.assess_truth`) so nothing is ever over-claimed.

COMPUTE-ONLY honesty: the numbers here come from code, not narration. Campaign A (non-invasive variable
discovery — blood/urine/saliva/sEV/cfDNA) and campaign B (dynamic-challenge discovery) are implemented;
each builds a DETERMINISTIC SYNTHETIC SMOKE cohort and computes real rank-AUC separations; because the
cohort is synthetic every candidate is `synthetic_smoke=True` -> truth LEVEL_0. A synthetic AUC is the
separability of a latent label, NOT a biological result.

ABSOLUTE HONESTY RULES (encoded + tested):
  * No cure / treatment / dose / human use / vector safety / lab-ready claim. GUARD is all False.
  * Dynamic challenge variables are RESEARCH-ONLY and are never recommended for patient use.
  * A single standard dynamic test alone is NEVER a discovery -> routed to the rejected table.
  * No exact mutation is asserted from blood/steroids -> subtypes are `*_like` only; truth caps at
    LEVEL_2 even with a real labelled cohort (HLA-independent), and synthetic stays LEVEL_0.
  * Predicted != presented != safe. Synthetic smoke is not biological discovery.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from branches.molecular_concept_constructor import truth_ladder as tl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPORTS = ROOT / "research_workflows" / "reports" / "apa_discovery_factory"
RANDOM_SEED = 0

GUARD = {"proposes_dose": False, "proposes_human_use": False, "proposes_therapy": False,
         "proposes_vector": False, "declares_cure": False, "asserts_exact_mutation_without_tissue": False,
         "recommends_patient_challenge_test": False, "allows_green_status": False, "lab_ready_allowed": False}

SRC_SMOKE = "pipeline_computation_synthetic_smoke"
# campaign D ranks peptide REGISTER windows with a transparent heuristic and fabricates NO sequence and NO
# binding number — so its inference source is explicitly NOT a synthetic cohort AUC nor a predictor result.
SRC_REGISTER = "register_enumeration_heuristic_no_predictor"
# campaign E reasons over a CURATED LITERATURE expression matrix (ordinal 0-3 levels), NOT a measured
# cohort and NOT an antibody/flow readout — every gate is combinatorial AND/NOT logic over that matrix.
SRC_SURFACE = "curated_expression_matrix_combinatorial_no_measurement"

# ---- output file names (all live in REPORTS, which is gitignored like the other factory tables) -----
F_MANIFEST = "frontier_discovery_manifest.json"
F_CANDIDATES = "frontier_discovery_candidates.csv"
F_REJECTED = "frontier_rejected_candidates.csv"
F_EXPERIMENTS = "frontier_experiment_matrix.csv"
F_TRUTH_SUMMARY = "frontier_truth_ladder_summary.csv"
F_NEXT_STEPS = "frontier_next_steps.json"
F_STATE = "frontier_campaign_state.json"

# ---- the 13 required candidate fields + the truth-ladder + bookkeeping columns ---------------------
CANDIDATE_COLUMNS = [
    "candidate_id", "campaign", "branch", "cycle", "description",
    "novelty_score", "evidence_score", "testability_score", "safety_penalty", "frontier_score",
    "synthetic_smoke", "inference_source", "truth_level",
    "computational_reliability", "biological_validation_status",
    "why_not_trivial", "why_it_may_fail", "next_experiment", "kill_criterion",
    "do_not_overclaim_reason", "dedup_key",
]
REJECTED_COLUMNS = [
    "candidate_id", "campaign", "branch", "cycle", "description",
    "reject_reason", "reject_detail", "novelty_score", "evidence_score",
    "synthetic_smoke", "truth_level", "dedup_key",
]
EXPERIMENT_COLUMNS = [
    "candidate_id", "campaign", "branch", "hypothesis", "sample_needed", "assay",
    "positive_control", "negative_control", "kill_criterion", "cost_tier", "truth_ladder_upgrade",
]
TRUTH_SUMMARY_COLUMNS = ["truth_level", "n_candidates", "campaigns_present", "climb_requirement",
                         "blocking_evidence"]

FRONTIER_FORMULA = ("frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability "
                    "- safety_penalty - 0.10*synthetic_penalty  (clipped to [0,1])")

# ---- honesty banner (campaign-aware) reused in the manifest ----------------------------------------
_HONESTY_BASE = (
    "FRONTIER engine, COMPUTE-ONLY on a DETERMINISTIC SYNTHETIC SMOKE cohort (random_seed=0). Every "
    "candidate is synthetic_smoke=True -> truth LEVEL_0: this proves the discovery machinery runs, NOT a "
    "biological result. Subtypes are *_like only — no exact mutation from blood/steroids. Predicted != "
    "presented != safe; no dose/human use/therapy/vector/cure; lab_ready=False."
)
_CAMPAIGN_HONESTY: dict[str, str] = {
    "A": ("Non-invasive variables (blood/urine/saliva/sEV/cfDNA) are research-only INFERENCE signatures; "
          "single standard markers (ARR, urinary aldosterone) are rejected as trivial; direct molecular "
          "readouts (sEV/cfDNA ddPCR) are DETECTION not inference and are gated for circular leakage."),
    "B": ("Dynamic challenge variables are RESEARCH-ONLY and are never recommended for patient use; single "
          "standard dynamic tests are rejected as trivial."),
    "C": ("Subtype models classify *_like subtypes only — never an exact somatic mutation (that needs "
          "FFPE/ddPCR/NGS). Single-feature 'models' are rejected as trivial markers; every model must beat "
          "its best single feature on HELD-OUT random splits AND be split-stable, else it is red-teamed out. "
          "A held-out synthetic AUC is still separability of a latent label, not biology."),
    "D": ("Neoantigen windows are REGISTER specifications (length + the mutated residue's position) for "
          "ASSUMED recurrent driver hotspots — NO peptide sequence is fabricated (NEEDS_SEQUENCE) and "
          "`register_priority` is a transparent anchor/length/recurrence TRIAGE heuristic, NOT a NetMHCpan/"
          "MHCflurry binding prediction (NEEDS_NETMHCPAN/NEEDS_MHCFLURRY). Predicted != presented (NEEDS_MS) "
          "!= T-cell recognised (NEEDS_TCELL); in-frame indels are rejected (register ambiguous) and the "
          "matched wild-type window is rejected as self."),
    "E": ("Surfaceome AND/NOT gates are COMBINATORIAL LOGIC over a CURATED LITERATURE expression matrix "
          "(ordinal 0-3), NOT a measured cohort and NOT a flow/IHC readout. A single marker is rejected as "
          "trivial; the two most critical organs (heart, brain) must be excluded by the POSITIVE AND "
          "intersection itself (never rescued by a NOT-gate); intracellular/functional markers (CYP11B2, "
          "NR4A1) cannot be a surface key (they serve only as IHC/NOT markers). No gate authorises selective "
          "targeting/attack without an independent mutant identity — every gate is LOCALISATION/DIAGNOSTIC "
          "only and needs protein-level IHC/flow validation on a real organ panel."),
}

# campaign-aware blockers / data needs surfaced in frontier_next_steps.json (generic fallback otherwise)
_GENERIC_BLOCKERS = ["no real labelled PA cohort -> all candidates stay LEVEL_0 synthetic_smoke",
                     "synthetic effect sizes are hypotheses; need a real biobank to confirm any gain"]
_GENERIC_DATA_NEEDED = ["retrospective PA cohort with the campaign's input variables measured",
                        "FFPE/ddPCR/NGS subtype labels to turn *_like into validated subtypes"]
_CAMPAIGN_BLOCKERS: dict[str, list[str]] = {
    "A": ["no real labelled PA cohort with paired plasma+urine+saliva steroidomics -> all LEVEL_0",
          "cross-matrix harmonisation + medication/collection-timing confounders are unmeasured here"],
    "B": ["no real labelled PA cohort with paired dynamic-challenge readouts -> all LEVEL_0",
          "dynamic challenge effect sizes are hypotheses; need real biobank to confirm multivariate gain"],
    "C": ["no real labelled PA cohort -> model AUCs are held-out on a SYNTHETIC cohort only (LEVEL_0)",
          "real subtype models need nested CV + calibration + medication adjustment on FFPE/ddPCR labels"],
    "D": ["no real UniProt FASTA loaded -> windows are register specs only, the actual peptide residues "
          "are NEEDS_SEQUENCE (no sequence fabricated)",
          "register_priority is a triage heuristic, NOT a binder: NetMHCpan/MHCflurry/BLAST are NEEDS_* and "
          "natural presentation is NEEDS_MS"],
    "E": ["expression levels are a CURATED LITERATURE matrix (ordinal 0-3), NOT measured -> every gate is "
          "LEVEL_0 until a real protein-level organ panel replaces the matrix",
          "no gate authorises selective targeting without an independent mutant identity; surface gates are "
          "localisation/diagnostic and must be confirmed by IHC/flow/spatial-omics on APA + normal organs"],
}
_CAMPAIGN_DATA_NEEDED: dict[str, list[str]] = {
    "A": ["PA biobank: paired plasma + 24h urine + saliva steroidomics (optional sEV/cfDNA)",
          "FFPE/ddPCR/NGS subtype labels"],
    "B": ["retrospective PA cohort: posture/saline/captopril/ACTH/circadian/K+-correction biochemistry",
          "FFPE/ddPCR/NGS subtype labels to turn *_like into validated subtypes"],
    "C": ["PA cohort with the model's input variables (non-invasive steroids + optional dynamic readouts)",
          "FFPE/ddPCR/NGS subtype labels for nested-CV training/validation of each subtype model"],
    "D": ["real UniProt FASTA for KCNJ5/CACNA1D/ATP1A1/ATP2B3/CTNNB1 to emit the actual 8-11mer sequences",
          "patient or population HLA typing + NetMHCpan-4.1/MHCflurry-2.x; FFPE/ddPCR/NGS to confirm the "
          "assumed driver; MS-immunopeptidomics on APA tissue for presentation"],
    "E": ["protein-level expression of the marker panel on APA FFPE + a normal vital-organ tissue "
          "microarray (heart/kidney/brain/vascular/liver/gonad/adrenal-normal) + immune background",
          "multiplex IHC / flow cytometry / spatial transcriptomics to confirm membrane co-expression and "
          "the NOT-gate exclusions; an independent mutant identity readout before any targeting claim"],
}


def _honesty_warning(chosen: str) -> str:
    return f"{_HONESTY_BASE} {_CAMPAIGN_HONESTY.get(chosen, '')}".strip()


# =================================================================================================
# CAMPAIGN REGISTRY (A..J). Only campaigns with a generator in CAMPAIGN_GENERATORS are IMPLEMENTED;
# the rest are PLANNED roadmap entries so the manifest documents the frontier WITHOUT faking candidates.
# =================================================================================================
CAMPAIGN_REGISTRY: dict[str, dict[str, str]] = {
    "A": {"name": "Non-invasive variables discovery", "branch": "noninvasive_variables"},
    "B": {"name": "Dynamic challenge discovery", "branch": "dynamic_challenge"},
    "C": {"name": "Mutation/subtype model discovery", "branch": "subtype_model"},
    "D": {"name": "Neoantigen / peptide discovery", "branch": "neoantigen_peptide"},
    "E": {"name": "Surfaceome AND/NOT gate discovery", "branch": "surfaceome_gate"},
    "F": {"name": "Drug / molecule / natural product discovery", "branch": "molecule"},
    "G": {"name": "Dataset acquisition and real-data upgrade", "branch": "dataset_acquisition"},
    "H": {"name": "GUI perfection ES/EN", "branch": "gui"},
    "I": {"name": "Red-team / falsification", "branch": "red_team"},
    "J": {"name": "Wet-lab package generator", "branch": "wetlab_package"},
}


# =================================================================================================
# CAMPAIGN B — DYNAMIC CHALLENGE DISCOVERY (research-only)
# =================================================================================================
# Seven dynamic challenges. `clinical_status=established_*` means the single test is a known clinical
# test (so a single variable from it is KNOWN_TRIVIAL); `research_dynamic` means exploratory. Discovery
# only comes from COMBINING >=2 DISTINCT challenge axes. `patient_risk` feeds the safety penalty as an
# interpretation caveat — it is NOT a recommendation to perform any test on a patient.
DYNAMIC_SUBTYPES = ["KCNJ5_like", "CACNA1D_like", "ATP1A1_ATP2B3_like", "CTNNB1_like",
                    "APA_unilateral_like", "bilateral_hyperplasia_like", "APCC_like"]

CHALLENGES: list[dict[str, Any]] = [
    {"key": "posture", "label": "posture_response_supine_to_upright", "primary_var": "posture_aldo_delta",
     "clinical_status": "established_subtyping_test", "patient_risk": "low", "testability": 0.80,
     "informs": "angiotensin_responsiveness"},
    {"key": "saline", "label": "saline_suppression_response", "primary_var": "saline_suppression_pct",
     "clinical_status": "established_confirmatory_test", "patient_risk": "volume_load_risk",
     "testability": 0.58, "informs": "PA_confirmation_and_autonomy"},
    {"key": "captopril", "label": "captopril_challenge_response", "primary_var": "captopril_suppression_pct",
     "clinical_status": "established_confirmatory_test", "patient_risk": "low", "testability": 0.72,
     "informs": "PA_confirmation"},
    {"key": "acth", "label": "acth_cosyntropin_stimulation_response", "primary_var": "acth_18oxo_ratio",
     "clinical_status": "research_dynamic", "patient_risk": "low", "testability": 0.68,
     "informs": "hybrid_steroid_drive"},
    {"key": "circadian", "label": "circadian_rhythm_response", "primary_var": "circadian_aldo_flattening",
     "clinical_status": "research_dynamic", "patient_risk": "none_observational", "testability": 0.66,
     "informs": "autonomous_secretion"},
    {"key": "potassium", "label": "potassium_correction_response", "primary_var": "kcorr_aldo_rise",
     "clinical_status": "research_dynamic", "patient_risk": "hyperkalemia_risk", "testability": 0.60,
     "informs": "aldosterone_unmasking"},
    {"key": "dexamethasone", "label": "dexamethasone_suppression_response",
     "primary_var": "dex_aldo_suppression_pct", "clinical_status": "established_confirmatory_test",
     "patient_risk": "low", "testability": 0.64, "informs": "familial_GRA_exclusion"},
]
_CH_BY_VAR = {c["primary_var"]: c for c in CHALLENGES}

# per-(primary_var, subtype) mean shift used to build the synthetic cohort. Hypotheses ONLY, encoded as
# modest shifts vs noise so AUCs land in a realistic 0.6-0.95 band (no fake perfect separation).
_SUBTYPE_SHIFT: dict[str, dict[str, float]] = {
    # angiotensin-unresponsive APAs (KCNJ5/unilateral) fall/stay flat on standing -> negative delta
    "posture_aldo_delta": {"KCNJ5_like": -0.9, "APA_unilateral_like": -0.7, "bilateral_hyperplasia_like": 0.8,
                           "CACNA1D_like": -0.3},
    # autonomous APA fails to suppress (low % suppression); bilateral hyperplasia suppresses a bit more
    "saline_suppression_pct": {"APA_unilateral_like": -0.9, "KCNJ5_like": -0.7,
                               "bilateral_hyperplasia_like": 0.6, "ATP1A1_ATP2B3_like": -0.6},
    "captopril_suppression_pct": {"APA_unilateral_like": -0.8, "KCNJ5_like": -0.6,
                                  "bilateral_hyperplasia_like": 0.5},
    # ACTH drives the hybrid-steroid (18-oxocortisol) surge most in KCNJ5
    "acth_18oxo_ratio": {"KCNJ5_like": 1.0, "APCC_like": 0.4, "CTNNB1_like": 0.2},
    # autonomous / cortisol co-secreting tumours flatten the diurnal rhythm
    "circadian_aldo_flattening": {"APCC_like": 0.9, "CTNNB1_like": 0.6, "APA_unilateral_like": 0.4},
    # ion-pump/channel subtypes show prominent hypokalaemia -> bigger aldo rebound when K+ is repleted
    "kcorr_aldo_rise": {"ATP1A1_ATP2B3_like": 1.0, "KCNJ5_like": 0.4, "CACNA1D_like": 0.3},
    # somatic APAs do NOT suppress on dexamethasone (only familial GRA would) -> low % suppression
    "dex_aldo_suppression_pct": {"KCNJ5_like": -0.3, "APA_unilateral_like": -0.3,
                                 "bilateral_hyperplasia_like": -0.2},
}
_RISK_PENALTY = {"none_observational": 0.02, "low": 0.03, "hyperkalemia_risk": 0.10,
                 "volume_load_risk": 0.12}


def make_dynamic_cohort(n: int = 220, seed: int = RANDOM_SEED) -> pd.DataFrame:
    """DETERMINISTIC SYNTHETIC SMOKE cohort of dynamic-challenge readouts. NOT a biological dataset."""
    rng = np.random.default_rng(seed)
    probs = np.array([0.20, 0.14, 0.12, 0.08, 0.18, 0.18, 0.10])
    sub = rng.choice(len(DYNAMIC_SUBTYPES), size=n, p=probs)
    name = np.array(DYNAMIC_SUBTYPES)[sub]

    def shifted(var: str, scale: float) -> np.ndarray:
        base = rng.normal(0.0, 1.0, n)
        shift = np.array([_SUBTYPE_SHIFT.get(var, {}).get(t, 0.0) for t in name])
        return (base + shift) * scale

    df = pd.DataFrame({"subtype_latent": name})
    for c in CHALLENGES:
        df[c["primary_var"]] = shifted(c["primary_var"], 1.0).round(4)
    return df


def _auc(scores: np.ndarray, labels: np.ndarray) -> float:
    """Tie-aware rank AUC = P(score | positive > score | negative). Fully-vectorised numpy average rank
    (identical to pandas rank(method='average')) — no per-call Series construction, so the model search of
    campaign C (thousands of AUCs per cycle) stays fast."""
    labels = np.asarray(labels).astype(int)
    n1 = int(labels.sum())
    n0 = int(len(labels) - n1)
    if n1 == 0 or n0 == 0:
        return 0.5
    s = np.asarray(scores, float)
    order = np.argsort(s, kind="mergesort")
    pos = np.arange(1, len(s) + 1, dtype=float)
    _uniq, inv, counts = np.unique(s[order], return_inverse=True, return_counts=True)
    sum_pos = np.zeros(len(counts))
    np.add.at(sum_pos, inv, pos)                 # sum of 1-based positions within each tie group
    ranks = np.empty(len(s), float)
    ranks[order] = (sum_pos / counts)[inv]       # average rank assigned to every member of the tie group
    return float((ranks[labels == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def _oriented_sum(feat: pd.DataFrame, cols: list[str], y: np.ndarray) -> np.ndarray:
    """z-score each column, orient it by the sign of its class-mean difference, and sum (a transparent
    linear discriminant — no fitting, fully deterministic)."""
    total = np.zeros(len(feat), float)
    for col in cols:
        x = feat[col].to_numpy(float)
        z = (x - x.mean()) / (x.std() + 1e-9)
        sign = 1.0 if z[y == 1].mean() >= z[y == 0].mean() else -1.0
        total += sign * z
    return total


def _best_subtype(feat: pd.DataFrame, cols: list[str], labels: dict[str, np.ndarray]
                  ) -> tuple[str, float, float]:
    """Return (best_subtype, combined_auc, best_single_component_auc_for_that_subtype)."""
    best_sub, best_auc = "", 0.0
    for sub, y in labels.items():
        auc = _auc(_oriented_sum(feat, cols, y), y)
        if auc > best_auc:
            best_sub, best_auc = sub, auc
    y = labels[best_sub]
    comp = max(_auc(_oriented_sum(feat, [c], y), y) for c in cols)
    return best_sub, round(best_auc, 4), round(comp, 4)


def _dyn_truth() -> dict[str, Any]:
    """Every dynamic-challenge candidate runs on a synthetic cohort -> LEVEL_0 (engine-runs-only)."""
    return tl.assess_truth(synthetic_smoke=True, kind="signature")


def generate_dynamic_challenge_candidates(cycle: int, seed: int = RANDOM_SEED
                                          ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign B generator. Returns (accepted_candidates, rejected_rows) with computed synthetic AUCs."""
    branch = CAMPAIGN_REGISTRY["B"]["branch"]
    cohort = make_dynamic_cohort(seed=seed)
    labels = {s: (cohort["subtype_latent"].to_numpy() == s).astype(int) for s in DYNAMIC_SUBTYPES}
    feat = cohort.drop(columns=["subtype_latent"])
    truth = _dyn_truth()
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    # --- rejected: every SINGLE dynamic variable alone (a single test is never a discovery) ----------
    for c in CHALLENGES:
        var = c["primary_var"]
        sub, single_auc, _ = _best_subtype(feat, [var], labels)
        reason = ("KNOWN_TRIVIAL_SINGLE_DYNAMIC_TEST"
                  if c["clinical_status"].startswith("established")
                  else "SINGLE_VARIABLE_NOT_A_DISCOVERY")
        rejected.append({
            "candidate_id": f"FRNT-B-REJ-{c['key']}", "campaign": "B", "branch": branch, "cycle": cycle,
            "description": f"single dynamic variable {var} ({c['label']})",
            "reject_reason": reason,
            "reject_detail": f"{c['clinical_status']}; single-axis AUC~{single_auc} for {sub}; "
                             f"discovery requires >=2 distinct dynamic challenge axes",
            "novelty_score": 0.12, "evidence_score": single_auc, "synthetic_smoke": True,
            "truth_level": truth["truth_level"], "dedup_key": var})

    # --- candidates: combinations of PRIMARY variables across DISTINCT challenge axes (sizes 2 & 3) ---
    primaries = [c["primary_var"] for c in CHALLENGES]
    idx = 0
    for k in (2, 3):
        for combo in itertools.combinations(primaries, k):
            chals = [_CH_BY_VAR[v] for v in combo]
            keys = [c["key"] for c in chals]
            dedup_key = "|".join(sorted(combo))
            # same-challenge guard is implicit (primaries are 1-per-challenge) -> always distinct axes
            sub, combo_auc, comp_auc = _best_subtype(feat, list(combo), labels)
            gain = round(combo_auc - comp_auc, 4)
            cid = f"FRNT-B-DYN-{idx:03d}"
            idx += 1
            base = {"candidate_id": cid, "campaign": "B", "branch": branch, "cycle": cycle,
                    "description": f"dynamic index: {' + '.join(keys)} -> {sub}",
                    "synthetic_smoke": True, "dedup_key": dedup_key}
            if gain <= 0.01:   # red-team: the multivariate combo must beat its best single component
                rejected.append({**base, "reject_reason": "NO_MULTIVARIATE_GAIN",
                                 "reject_detail": f"combo AUC {combo_auc} <= best single {comp_auc} "
                                                  f"(gain {gain}); redundant",
                                 "novelty_score": 0.2, "evidence_score": combo_auc,
                                 "truth_level": truth["truth_level"]})
                continue

            n_axes = len(keys)
            all_established = all(c["clinical_status"].startswith("established") for c in chals)
            has_research = any(c["clinical_status"] == "research_dynamic" for c in chals)
            novelty = 0.30 + 0.12 * n_axes - (0.12 if all_established else 0.0) + (0.06 if has_research else 0.0)
            novelty = round(float(np.clip(novelty, 0.10, 0.85)), 4)
            testability = round(float(np.mean([c["testability"] for c in chals])), 4)
            safety_penalty = round(max(_RISK_PENALTY[c["patient_risk"]] for c in chals), 4)
            frontier = float(np.clip(0.30 * novelty + 0.30 * combo_auc + 0.20 * testability
                                     - safety_penalty - 0.10, 0.0, 1.0))
            accepted.append({
                **base,
                "novelty_score": novelty, "evidence_score": combo_auc,
                "testability_score": testability, "safety_penalty": safety_penalty,
                "frontier_score": round(frontier, 4),
                "inference_source": SRC_SMOKE, "truth_level": truth["truth_level"],
                "computational_reliability": truth["computational_reliability"],
                "biological_validation_status": truth["biological_validation_status"],
                "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
                "why_not_trivial": (f"fuses {n_axes} DISTINCT dynamic challenge axes ({', '.join(keys)}); "
                                    f"no single established test reaches this separation "
                                    f"(multivariate AUC gain +{gain} over best single component)"),
                "why_it_may_fail": ("synthetic cohort: AUC is separability of a deterministic latent "
                                    "subtype, not biology; in real patients medications (MRA/ACEi/CCB), "
                                    "sodium/posture status, assay noise and small effect sizes can erase "
                                    "the gain; dynamic tests carry contraindications and are NOT for "
                                    "patient use here"),
                "next_experiment": (f"research-only RETROSPECTIVE: in an existing PA cohort with paired "
                                    f"dynamic-challenge biochemistry + FFPE/ddPCR subtype labels, test if "
                                    f"this combined index separates {sub} vs other subtypes (nested CV, "
                                    f"adjust for baseline ARR + medication; no patient intervention)"),
                "kill_criterion": ("combined index AUC <= best single component, OR loses significance "
                                   "after adjusting for baseline ARR / medication / sodium in a real "
                                   "labelled cohort"),
                "_subtype": sub, "_keys": keys, "_chals": chals, "_gain": gain})

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted, rejected


# =================================================================================================
# CAMPAIGN A — NON-INVASIVE VARIABLE DISCOVERY (blood / urine / saliva / sEV / cfDNA)
# =================================================================================================
# The discovery thesis of this campaign is NOT "find a new single marker" — every individual marker here
# is already known or is a raw readout. The frontier is FUSING >=2 DISTINCT non-invasive biochemical
# FAMILIES (e.g. plasma 18-oxocortisol + urinary 18-oxocortisol + salivary aldosterone) into an inference
# signature that beats any single marker. Two honesty gates specific to liquid biopsy:
#   * a SINGLE established marker (ARR, urinary aldosterone, ...) is KNOWN_TRIVIAL -> rejected;
#   * a DIRECT molecular readout (sEV/cfDNA ddPCR) is DETECTION, not an inferential signature: alone it is
#     routed to the detection/bridge path, and inside any combo it is rejected for CIRCULAR LEAKAGE (the
#     readout encodes the label). So discovered signatures are purely INFERENTIAL & non-invasive.
NONINVASIVE_SUBTYPES = list(DYNAMIC_SUBTYPES)

NONINVASIVE_VARS: list[dict[str, Any]] = [
    {"key": "blood_arr", "label": "plasma_aldosterone_renin_ratio", "family": "blood_steroid",
     "matrix": "blood", "marker_status": "established_screening_marker", "direct_molecular": False,
     "primary_var": "ni_blood_arr", "testability": 0.85},
    {"key": "blood_18oxoF", "label": "plasma_18oxocortisol", "family": "blood_steroid", "matrix": "blood",
     "marker_status": "research_steroid", "direct_molecular": False, "primary_var": "ni_blood_18oxoF",
     "testability": 0.70},
    {"key": "blood_hybrid_index", "label": "plasma_hybrid_steroid_index", "family": "blood_steroid",
     "matrix": "blood", "marker_status": "research_steroid", "direct_molecular": False,
     "primary_var": "ni_blood_hybrid_index", "testability": 0.66},
    {"key": "urine_aldo", "label": "urinary_aldosterone_24h", "family": "urine_steroid", "matrix": "urine",
     "marker_status": "established_confirmatory_marker", "direct_molecular": False,
     "primary_var": "ni_urine_aldo", "testability": 0.72},
    {"key": "urine_18oxoF", "label": "urinary_18oxocortisol", "family": "urine_steroid", "matrix": "urine",
     "marker_status": "research_steroid", "direct_molecular": False, "primary_var": "ni_urine_18oxoF",
     "testability": 0.64},
    {"key": "urine_THaldo", "label": "urinary_tetrahydroaldosterone", "family": "urine_steroid",
     "matrix": "urine", "marker_status": "research_steroid", "direct_molecular": False,
     "primary_var": "ni_urine_THaldo", "testability": 0.60},
    {"key": "saliva_aldo", "label": "salivary_aldosterone_diurnal", "family": "saliva_steroid",
     "matrix": "saliva", "marker_status": "research_steroid", "direct_molecular": False,
     "primary_var": "ni_saliva_aldo", "testability": 0.62},
    {"key": "saliva_cortisol", "label": "late_night_salivary_cortisol", "family": "saliva_steroid",
     "matrix": "saliva", "marker_status": "established_cosecretion_marker", "direct_molecular": False,
     "primary_var": "ni_saliva_cortisol", "testability": 0.60},
    {"key": "sev_mirna", "label": "plasma_sEV_miRNA_panel", "family": "sEV_molecular", "matrix": "plasma_sEV",
     "marker_status": "research_liquid_biopsy", "direct_molecular": False, "primary_var": "ni_sev_mirna",
     "testability": 0.55},
    {"key": "electrolyte_nak", "label": "urinary_sodium_potassium_ratio", "family": "electrolyte",
     "matrix": "urine", "marker_status": "established_electrolyte_marker", "direct_molecular": False,
     "primary_var": "ni_urine_nak", "testability": 0.55},
    {"key": "sev_kcnj5_ddpcr", "label": "plasma_sEV_KCNJ5_ddPCR", "family": "sEV_molecular",
     "matrix": "plasma_sEV", "marker_status": "research_liquid_biopsy_early_evidence",
     "direct_molecular": True, "primary_var": "ni_sev_kcnj5_ddpcr", "testability": 0.50},
    {"key": "cfdna_maf", "label": "plasma_cfDNA_mutant_allele_fraction", "family": "cfDNA_molecular",
     "matrix": "plasma_cfDNA", "marker_status": "research_liquid_biopsy", "direct_molecular": True,
     "primary_var": "ni_cfdna_maf", "testability": 0.45},
]
_NI_BY_VAR = {v["primary_var"]: v for v in NONINVASIVE_VARS}

# per-(primary_var, subtype) mean shift for the synthetic cohort — HYPOTHESES only, modest vs unit noise
# so AUCs land in a realistic band (no fake perfect separation). The two direct_molecular variables carry
# a large KCNJ5 shift on purpose (they literally read the variant) — which is exactly why they are gated.
_NI_SHIFT: dict[str, dict[str, float]] = {
    "ni_blood_arr": {"KCNJ5_like": 0.5, "APA_unilateral_like": 0.6, "bilateral_hyperplasia_like": 0.3},
    "ni_blood_18oxoF": {"KCNJ5_like": 1.0, "APCC_like": 0.4, "CTNNB1_like": 0.3},
    "ni_blood_hybrid_index": {"KCNJ5_like": 0.9, "APCC_like": 0.5},
    "ni_urine_aldo": {"APA_unilateral_like": 0.6, "KCNJ5_like": 0.5, "bilateral_hyperplasia_like": 0.3},
    "ni_urine_18oxoF": {"KCNJ5_like": 0.9, "APCC_like": 0.4},
    "ni_urine_THaldo": {"APA_unilateral_like": 0.5, "KCNJ5_like": 0.4},
    "ni_saliva_aldo": {"APA_unilateral_like": 0.5, "APCC_like": 0.4, "KCNJ5_like": 0.4},
    "ni_saliva_cortisol": {"CTNNB1_like": 0.7, "APCC_like": 0.5},
    "ni_sev_mirna": {"KCNJ5_like": 0.5, "CACNA1D_like": 0.5, "ATP1A1_ATP2B3_like": 0.4},
    "ni_urine_nak": {"ATP1A1_ATP2B3_like": 0.6, "KCNJ5_like": 0.5, "APA_unilateral_like": 0.5,
                     "bilateral_hyperplasia_like": 0.3},
    "ni_sev_kcnj5_ddpcr": {"KCNJ5_like": 1.6},
    "ni_cfdna_maf": {"APA_unilateral_like": 0.8, "KCNJ5_like": 0.6},
}
_NI_MATRIX_RISK = {"blood": 0.02, "urine": 0.0, "saliva": 0.0, "plasma_sEV": 0.02, "plasma_cfDNA": 0.02}


def make_noninvasive_cohort(n: int = 240, seed: int = RANDOM_SEED) -> pd.DataFrame:
    """DETERMINISTIC SYNTHETIC SMOKE cohort of non-invasive readouts. NOT a biological dataset."""
    rng = np.random.default_rng(seed)
    probs = np.array([0.20, 0.14, 0.12, 0.08, 0.18, 0.18, 0.10])
    sub = rng.choice(len(NONINVASIVE_SUBTYPES), size=n, p=probs)
    name = np.array(NONINVASIVE_SUBTYPES)[sub]

    def shifted(var: str, scale: float) -> np.ndarray:
        base = rng.normal(0.0, 1.0, n)
        shift = np.array([_NI_SHIFT.get(var, {}).get(t, 0.0) for t in name])
        return (base + shift) * scale

    df = pd.DataFrame({"subtype_latent": name})
    for v in NONINVASIVE_VARS:
        df[v["primary_var"]] = shifted(v["primary_var"], 1.0).round(4)
    return df


def generate_noninvasive_variable_candidates(cycle: int, seed: int = RANDOM_SEED
                                             ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign A generator. Returns (accepted_candidates, rejected_rows) with computed synthetic AUCs."""
    branch = CAMPAIGN_REGISTRY["A"]["branch"]
    cohort = make_noninvasive_cohort(seed=seed)
    labels = {s: (cohort["subtype_latent"].to_numpy() == s).astype(int) for s in NONINVASIVE_SUBTYPES}
    feat = cohort.drop(columns=["subtype_latent"])
    truth = tl.assess_truth(synthetic_smoke=True, kind="signature")
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    # --- rejected: every SINGLE non-invasive variable alone -----------------------------------------
    for v in NONINVASIVE_VARS:
        var = v["primary_var"]
        sub, single_auc, _ = _best_subtype(feat, [var], labels)
        if v["direct_molecular"]:
            reason = "DIRECT_DETECTION_NOT_INFERENCE_SIGNATURE"
            detail = (f"{v['label']} directly reads the somatic variant (research-only liquid biopsy): a "
                      f"positive readout is DETECTION, not an inferential non-invasive signature, and "
                      f"peripheral sensitivity is low -> belongs to the molecular/bridge path, not discovery")
        elif v["marker_status"].startswith("established"):
            reason = "KNOWN_TRIVIAL_SINGLE_NONINVASIVE_MARKER"
            detail = (f"{v['label']} is an established single marker (single-axis AUC~{single_auc} for "
                      f"{sub}); discovery requires fusing >=2 distinct non-invasive families")
        else:
            reason = "SINGLE_VARIABLE_NOT_A_DISCOVERY"
            detail = (f"{v['label']} alone (single-axis AUC~{single_auc} for {sub}); discovery requires "
                      f">=2 distinct non-invasive families")
        rejected.append({
            "candidate_id": f"FRNT-A-REJ-{v['key']}", "campaign": "A", "branch": branch, "cycle": cycle,
            "description": f"single non-invasive variable {var} ({v['label']})",
            "reject_reason": reason, "reject_detail": detail,
            "novelty_score": 0.12, "evidence_score": single_auc, "synthetic_smoke": True,
            "truth_level": truth["truth_level"], "dedup_key": var})

    # --- candidates: cross-family combinations (sizes 2 & 3) ----------------------------------------
    non_direct = [v["primary_var"] for v in NONINVASIVE_VARS if not v["direct_molecular"]]
    all_vars = [v["primary_var"] for v in NONINVASIVE_VARS]
    combo_space = (list(itertools.combinations(all_vars, 2))        # size-2 over ALL (to exercise leakage)
                   + list(itertools.combinations(non_direct, 3)))   # size-3 over inferential vars only
    idx = 0
    for combo in combo_space:
        vs = [_NI_BY_VAR[c] for c in combo]
        keys = [v["key"] for v in vs]
        families = sorted({v["family"] for v in vs})
        dedup_key = "|".join(sorted(combo))
        cid = f"FRNT-A-NIV-{idx:03d}"
        idx += 1
        base = {"candidate_id": cid, "campaign": "A", "branch": branch, "cycle": cycle,
                "description": f"non-invasive signature: {' + '.join(keys)} -> ", "synthetic_smoke": True,
                "dedup_key": dedup_key}

        if any(v["direct_molecular"] for v in vs):   # circular: a direct readout encodes the label
            sub, combo_auc, _ = _best_subtype(feat, list(combo), labels)
            rejected.append({**base, "description": base["description"] + sub,
                             "reject_reason": "DIRECT_DETECTION_LEAKAGE",
                             "reject_detail": (f"combo includes a direct molecular readout "
                                               f"({', '.join(v['label'] for v in vs if v['direct_molecular'])}); "
                                               f"its AUC {combo_auc} is circular (the readout IS the label), "
                                               f"not a discovered inference signature"),
                             "novelty_score": 0.15, "evidence_score": combo_auc,
                             "truth_level": truth["truth_level"]})
            continue
        if len(families) < 2:                         # within one family is not the cross-matrix frontier
            sub, combo_auc, _ = _best_subtype(feat, list(combo), labels)
            rejected.append({**base, "description": base["description"] + sub,
                             "reject_reason": "SAME_FAMILY_NOT_CROSS_FAMILY",
                             "reject_detail": (f"all variables are in family '{families[0]}'; the frontier "
                                               f"is fusing >=2 DISTINCT non-invasive families"),
                             "novelty_score": 0.2, "evidence_score": combo_auc,
                             "truth_level": truth["truth_level"]})
            continue

        sub, combo_auc, comp_auc = _best_subtype(feat, list(combo), labels)
        gain = round(combo_auc - comp_auc, 4)
        if gain <= 0.01:                              # red-team: must beat its best single component
            rejected.append({**base, "description": base["description"] + sub,
                             "reject_reason": "NO_MULTIVARIATE_GAIN",
                             "reject_detail": f"combo AUC {combo_auc} <= best single {comp_auc} "
                                              f"(gain {gain}); redundant",
                             "novelty_score": 0.2, "evidence_score": combo_auc,
                             "truth_level": truth["truth_level"]})
            continue

        n_fam = len(families)
        all_established = all(v["marker_status"].startswith("established") for v in vs)
        has_research = any(v["marker_status"].startswith("research") for v in vs)
        novelty = 0.30 + 0.10 * n_fam - (0.12 if all_established else 0.0) + (0.06 if has_research else 0.0)
        novelty = round(float(np.clip(novelty, 0.10, 0.85)), 4)
        testability = round(float(np.mean([v["testability"] for v in vs])), 4)
        safety_penalty = round(max(_NI_MATRIX_RISK[v["matrix"]] for v in vs), 4)
        frontier = float(np.clip(0.30 * novelty + 0.30 * combo_auc + 0.20 * testability
                                 - safety_penalty - 0.10, 0.0, 1.0))
        accepted.append({
            **base, "description": base["description"] + sub,
            "novelty_score": novelty, "evidence_score": combo_auc,
            "testability_score": testability, "safety_penalty": safety_penalty,
            "frontier_score": round(frontier, 4),
            "inference_source": SRC_SMOKE, "truth_level": truth["truth_level"],
            "computational_reliability": truth["computational_reliability"],
            "biological_validation_status": truth["biological_validation_status"],
            "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
            "why_not_trivial": (f"fuses {n_fam} DISTINCT non-invasive families ({', '.join(families)}); no "
                                f"single established marker reaches this separation (multivariate AUC gain "
                                f"+{gain} over best single component)"),
            "why_it_may_fail": ("synthetic cohort: AUC is separability of a deterministic latent subtype, "
                                "not biology; in real patients medication (MRA/ACEi/CCB), sodium intake, "
                                "posture/collection timing, assay cross-matrix harmonisation and small "
                                "effect sizes can erase the gain; steroids never assert an exact mutation"),
            "next_experiment": (f"research-only RETROSPECTIVE: in a PA biobank with paired plasma + 24h "
                                f"urine + saliva steroidomics (optional sEV/cfDNA) and FFPE/ddPCR subtype "
                                f"labels, test whether this cross-family index separates {sub} vs other "
                                f"subtypes (nested CV; adjust for baseline ARR + medication + collection "
                                f"timing; no patient intervention)"),
            "kill_criterion": ("combined cross-family index AUC <= best single non-invasive marker, OR "
                               "loses significance after adjusting for medication / sodium / collection "
                               "timing in a real labelled cohort"),
            "_subtype": sub, "_keys": keys, "_vs": vs, "_families": families})

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted, rejected


# =================================================================================================
# CAMPAIGN C — MUTATION / SUBTYPE MODEL DISCOVERY
# =================================================================================================
# The discovery thesis here is NOT a new variable but a better *model* per PA subtype. The frontier is a
# MODEL that (1) fuses >=2 features, (2) beats its own best single feature on HELD-OUT random splits, and
# (3) is split-stable. Three honesty gates distinguish a model from a marker:
#   * a single-feature "model" is a trivial marker -> rejected (NOT a discovery);
#   * a multivariate model that does NOT beat its best single feature on held-out splits -> rejected;
#   * a model whose held-out AUC swings wildly across splits (overfit) -> rejected.
# Critically: models classify `*_like` SUBTYPES, never an exact somatic mutation. Even on a real labelled
# cohort the truth ceiling is LEVEL_2 (no exact mutation from blood/steroids without FFPE/ddPCR/NGS).
# Direct molecular readouts (sEV/cfDNA ddPCR) are EXCLUDED from the model feature pool to avoid the same
# circular leakage that campaign A gates.
MODEL_SUBTYPES = list(DYNAMIC_SUBTYPES)
MODEL_FAMILIES = ("linear_discriminant_2", "interaction_2", "linear_discriminant_3")
_C_TOP_K = 5          # per-subtype shortlist of most-informative features to keep combinatorics bounded
_C_N_SPLITS = 20      # repeated random 50/50 held-out splits for the split-stable AUC
_C_MIN_HELDOUT_AUC = 0.70     # red-team: weak random-separation models are not discoveries
_C_STABILITY_MAX_STD = 0.12   # red-team: reject a model whose held-out AUC std exceeds this (overfit)


def _build_c_feature_meta() -> dict[str, dict[str, Any]]:
    """Combined, leakage-safe feature pool for subtype models: non-invasive inferential variables +
    dynamic-challenge variables. Direct molecular readouts are excluded (they encode the label)."""
    meta: dict[str, dict[str, Any]] = {}
    for v in NONINVASIVE_VARS:
        if v["direct_molecular"]:
            continue
        meta[v["primary_var"]] = {"testability": v["testability"], "risk": _NI_MATRIX_RISK[v["matrix"]],
                                  "established": v["marker_status"].startswith("established"),
                                  "research": v["marker_status"].startswith("research"),
                                  "source": "noninvasive", "label": v["label"]}
    for c in CHALLENGES:
        meta[c["primary_var"]] = {"testability": c["testability"], "risk": _RISK_PENALTY[c["patient_risk"]],
                                  "established": c["clinical_status"].startswith("established"),
                                  "research": c["clinical_status"] == "research_dynamic",
                                  "source": "dynamic", "label": c["label"]}
    return meta


C_FEATURE_META = _build_c_feature_meta()


def make_subtype_model_cohort(n: int = 260, seed: int = RANDOM_SEED) -> pd.DataFrame:
    """DETERMINISTIC SYNTHETIC SMOKE cohort fusing the non-invasive + dynamic feature pool under one latent
    subtype. NOT a biological dataset — a held-out AUC here is separability of the latent label, not biology."""
    rng = np.random.default_rng(seed)
    probs = np.array([0.20, 0.14, 0.12, 0.08, 0.18, 0.18, 0.10])
    sub = rng.choice(len(MODEL_SUBTYPES), size=n, p=probs)
    name = np.array(MODEL_SUBTYPES)[sub]

    def shifted(var: str, shiftmap: dict[str, dict[str, float]]) -> np.ndarray:
        base = rng.normal(0.0, 1.0, n)
        shift = np.array([shiftmap.get(var, {}).get(t, 0.0) for t in name])
        return (base + shift).round(4)

    df = pd.DataFrame({"subtype_latent": name})
    for var, m in C_FEATURE_META.items():
        df[var] = shifted(var, _NI_SHIFT if m["source"] == "noninvasive" else _SUBTYPE_SHIFT)
    return df


def _held_out_score(X: np.ndarray, y: np.ndarray, tr: np.ndarray, te: np.ndarray) -> np.ndarray:
    """Oriented z-sum discriminant: standardise each column and orient its sign on TRAIN only, then score
    the TEST rows. A transparent, fit-on-train/evaluate-on-test linear model (no leakage of test labels)."""
    mu = X[tr].mean(axis=0)
    sd = X[tr].std(axis=0) + 1e-9
    z_tr = (X[tr] - mu) / sd
    ytr = y[tr]
    signs = np.where(z_tr[ytr == 1].mean(axis=0) >= z_tr[ytr == 0].mean(axis=0), 1.0, -1.0)
    return ((X[te] - mu) / sd * signs).sum(axis=1)


def _split_stable_auc(X: np.ndarray, y: np.ndarray, seed: int,
                      n_splits: int = _C_N_SPLITS) -> tuple[float, float]:
    """Mean & std of held-out AUC over `n_splits` random 50/50 splits (degenerate single-class splits
    skipped). Returns (0.5, 1.0) if no usable split — treated as a non-discovery."""
    rng = np.random.default_rng(seed)
    n = len(y)
    half = n // 2
    aucs: list[float] = []
    for _ in range(n_splits):
        perm = rng.permutation(n)
        tr, te = perm[:half], perm[half:]
        if not (0 < y[tr].sum() < len(tr)) or not (0 < y[te].sum() < len(te)):
            continue
        aucs.append(_auc(_held_out_score(X, y, tr, te), y[te]))
    if not aucs:
        return 0.5, 1.0
    return round(float(np.mean(aucs)), 4), round(float(np.std(aucs)), 4)


def _model_basis(feat: pd.DataFrame, combo: tuple[str, ...], family: str) -> np.ndarray:
    """Design matrix for a model family: raw standardised columns for the linear families, a single
    multiplicative interaction column for `interaction_2`."""
    if family == "interaction_2":
        a, b = feat[combo[0]].to_numpy(float), feat[combo[1]].to_numpy(float)
        return (a * b).reshape(-1, 1)
    return feat[list(combo)].to_numpy(float)


def generate_subtype_model_candidates(cycle: int, seed: int = RANDOM_SEED
                                      ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign C generator: best held-out, split-stable model PER subtype. Returns (accepted, rejected)."""
    branch = CAMPAIGN_REGISTRY["C"]["branch"]
    cohort = make_subtype_model_cohort(seed=seed)
    feat = cohort.drop(columns=["subtype_latent"])
    allvars = list(feat.columns)
    truth = tl.assess_truth(synthetic_smoke=True, kind="signature")
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for sub in MODEL_SUBTYPES:
        y = (cohort["subtype_latent"].to_numpy() == sub).astype(int)
        # shortlist the most-informative features for this subtype (in-sample single-feature rank-AUC)
        ranked = sorted(allvars, key=lambda c: _auc(_oriented_sum(feat, [c], y), y), reverse=True)
        shortlist = ranked[:_C_TOP_K]
        best_single_var = shortlist[0]
        single_auc, _single_std = _split_stable_auc(feat[[best_single_var]].to_numpy(float), y, seed)

        # --- rejected: the single-feature "model" is a trivial marker, never a discovery ---------------
        rejected.append({
            "candidate_id": f"FRNT-C-REJ-{sub}", "campaign": "C", "branch": branch, "cycle": cycle,
            "description": f"single-feature model {best_single_var} -> {sub}",
            "reject_reason": "TRIVIAL_SINGLE_FEATURE_MODEL",
            "reject_detail": (f"a single feature ({C_FEATURE_META[best_single_var]['label']}) is a marker, "
                              f"not a model (held-out AUC~{single_auc} for {sub}); a subtype-model discovery "
                              f"must fuse >=2 features and beat this single feature on held-out splits"),
            "novelty_score": 0.12, "evidence_score": single_auc, "synthetic_smoke": True,
            "truth_level": truth["truth_level"], "dedup_key": f"{sub}:single:{best_single_var}"})

        # --- search multivariate models over the shortlist --------------------------------------------
        scored: list[tuple[float, float, str, tuple[str, ...]]] = []
        for combo in itertools.combinations(shortlist, 2):
            for fam in ("linear_discriminant_2", "interaction_2"):
                m_auc, m_std = _split_stable_auc(_model_basis(feat, combo, fam), y, seed)
                scored.append((m_auc, m_std, fam, combo))
        for combo in itertools.combinations(shortlist, 3):
            m_auc, m_std = _split_stable_auc(_model_basis(feat, combo, "linear_discriminant_3"), y, seed)
            scored.append((m_auc, m_std, "linear_discriminant_3", combo))
        scored.sort(key=lambda t: t[0], reverse=True)
        best_auc, best_std, best_fam, best_combo = scored[0]
        gain = round(best_auc - single_auc, 4)
        dedup_key = f"{sub}:{best_fam}:{'|'.join(sorted(best_combo))}"
        base = {"candidate_id": f"FRNT-C-MODEL-{MODEL_SUBTYPES.index(sub):03d}", "campaign": "C",
                "branch": branch, "cycle": cycle, "synthetic_smoke": True, "dedup_key": dedup_key,
                "description": f"subtype model [{best_fam}]: {' x '.join(best_combo)} -> {sub}"}

        if gain <= 0.01:    # red-team: no multivariate model beats the best single feature for this subtype
            rejected.append({**base, "candidate_id": f"FRNT-C-REJG-{sub}",
                             "reject_reason": "NO_MODEL_BEATS_SINGLE_FEATURE",
                             "reject_detail": (f"best model held-out AUC {best_auc} <= best single feature "
                                               f"{single_auc} (gain {gain}); the multivariate model is "
                                               f"redundant for {sub}"),
                             "novelty_score": 0.2, "evidence_score": best_auc,
                             "truth_level": truth["truth_level"]})
            continue
        if best_auc < _C_MIN_HELDOUT_AUC:   # red-team: random noise can beat a single weak feature by chance
            rejected.append({**base, "candidate_id": f"FRNT-C-REJW-{sub}",
                             "reject_reason": "WEAK_SYNTHETIC_SIGNAL",
                             "reject_detail": (f"best model held-out AUC {best_auc} is below the "
                                               f"{_C_MIN_HELDOUT_AUC} synthetic-smoke signal floor; likely "
                                               f"random separation, not a discovery for {sub}"),
                             "novelty_score": 0.2, "evidence_score": best_auc,
                             "truth_level": truth["truth_level"]})
            continue
        if best_std > _C_STABILITY_MAX_STD:   # red-team: held-out AUC swings too much across splits -> overfit
            rejected.append({**base, "candidate_id": f"FRNT-C-REJS-{sub}",
                             "reject_reason": "UNSTABLE_ACROSS_SPLITS",
                             "reject_detail": (f"held-out AUC std {best_std} > {_C_STABILITY_MAX_STD} across "
                                               f"{_C_N_SPLITS} splits; likely overfit, not a stable model"),
                             "novelty_score": 0.25, "evidence_score": best_auc,
                             "truth_level": truth["truth_level"]})
            continue

        metas = [C_FEATURE_META[v] for v in best_combo]
        n_feat = len(best_combo)
        all_established = all(m["established"] for m in metas)
        has_research = any(m["research"] for m in metas)
        novelty = (0.32 + 0.08 * n_feat + (0.07 if best_fam == "interaction_2" else 0.0)
                   + (0.05 if has_research else 0.0) - (0.10 if all_established else 0.0))
        novelty = round(float(np.clip(novelty, 0.10, 0.85)), 4)
        testability = round(float(np.mean([m["testability"] for m in metas])), 4)
        safety_penalty = round(max(m["risk"] for m in metas), 4)
        frontier = float(np.clip(0.30 * novelty + 0.30 * best_auc + 0.20 * testability
                                 - safety_penalty - 0.10, 0.0, 1.0))
        accepted.append({
            **base,
            "novelty_score": novelty, "evidence_score": best_auc,
            "testability_score": testability, "safety_penalty": safety_penalty,
            "frontier_score": round(frontier, 4),
            "inference_source": SRC_SMOKE, "truth_level": truth["truth_level"],
            "computational_reliability": truth["computational_reliability"],
            "biological_validation_status": truth["biological_validation_status"],
            "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
            "why_not_trivial": (f"{best_fam} fusing {n_feat} features ({', '.join(best_combo)}) classifies "
                                f"{sub} with HELD-OUT split-stable AUC {best_auc} (±{best_std}), beating its "
                                f"best single feature (held-out AUC {single_auc}) by +{gain}; a single marker "
                                f"alone is rejected as trivial"),
            "why_it_may_fail": ("synthetic cohort: the held-out AUC is separability of a deterministic latent "
                                "subtype, not biology; on real patients medication (MRA/ACEi/CCB), sodium "
                                "intake, assay noise, class imbalance and overfitting to a small cohort can "
                                "erase the gain; the model classifies a *_like subtype, NEVER an exact "
                                "somatic mutation"),
            "next_experiment": (f"research-only RETROSPECTIVE: in a PA cohort with FFPE/ddPCR/NGS subtype "
                                f"labels and the model's input variables, train/validate this {best_fam} model "
                                f"for {sub} with nested CV + probability calibration; adjust for baseline ARR "
                                f"+ medication; no patient intervention"),
            "kill_criterion": ("held-out model AUC <= best single feature, OR not split-stable, OR loses "
                               "significance after nested CV / calibration / medication adjustment in a real "
                               "labelled cohort"),
            "_subtype": sub, "_combo": best_combo, "_family": best_fam, "_metas": metas})

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted, rejected


# =================================================================================================
# CAMPAIGN D — NEOANTIGEN / MUTATION-SPANNING PEPTIDE WINDOW DISCOVERY (register-based, compute-only)
# =================================================================================================
# The discovery thesis: for a recurrent APA somatic-driver hotspot, ENUMERATE every mutation-spanning
# 8-11mer peptide WINDOW — defined by its REGISTER: the length L plus the 1-indexed position `mp` of the
# mutated residue inside the peptide — and RANK them by a TRANSPARENT triage heuristic. Three honesty
# firewalls keep this from over-claiming:
#   * NO peptide amino-acid sequence is fabricated. Without the real UniProt FASTA the windows are REGISTER
#     specifications (real combinatorics of length+offset); the actual residues stay NEEDS_SEQUENCE.
#   * `register_priority` is an explicit anchor/length/recurrence TRIAGE heuristic, NOT a NetMHCpan/MHCflurry
#     binding prediction (those stay NEEDS_*). A high priority is a hypothesis to TEST, never a binder.
#   * the hotspot is an ASSUMED recurrent driver (literature), never a patient-confirmed mutation (that needs
#     FFPE/ddPCR/NGS); and natural presentation is unproven without MS-immunopeptidomics.
# Every candidate is synthetic_smoke=True -> truth LEVEL_0. Predicted != presented != recognised. The two
# always-on falsification gates: in-frame indels (register ambiguous) and the matched WILD-TYPE window
# (self, not a neoantigen); plus a dedup gate that keeps only the top-K registers per driver.
NEO_LENGTHS = (8, 9, 10, 11)
_D_TOP_K = 8                                    # keep the best K register windows per driver; rest redundant
_D_LENGTH_FACTOR = {9: 1.0, 10: 0.92, 8: 0.85, 11: 0.78}   # class I length preference (9mer dominant)

# Public RECURRENT APA somatic-driver hotspots (literature facts; mirrors neoantigen_catalog RECURRENT
# drivers). `well_characterised=False` flags the less-studied hotspots (a small novelty bonus). These are
# population-level recurrent driver HYPOTHESES, never a per-patient detection.
RECURRENT_DRIVERS: list[dict[str, Any]] = [
    {"gene": "KCNJ5", "hgvs_p": "G151R", "mut_class": "missense", "recurrence_rank": 1,
     "subtype": "KCNJ5_like", "well_characterised": True},
    {"gene": "KCNJ5", "hgvs_p": "L168R", "mut_class": "missense", "recurrence_rank": 1,
     "subtype": "KCNJ5_like", "well_characterised": True},
    {"gene": "KCNJ5", "hgvs_p": "T158A", "mut_class": "missense", "recurrence_rank": 3,
     "subtype": "KCNJ5_like", "well_characterised": False},
    {"gene": "CACNA1D", "hgvs_p": "G403R", "mut_class": "missense", "recurrence_rank": 2,
     "subtype": "CACNA1D_like", "well_characterised": False},
    {"gene": "CACNA1D", "hgvs_p": "I750M", "mut_class": "missense", "recurrence_rank": 2,
     "subtype": "CACNA1D_like", "well_characterised": False},
    {"gene": "ATP1A1", "hgvs_p": "L104R", "mut_class": "missense", "recurrence_rank": 2,
     "subtype": "ATP1A1_ATP2B3_like", "well_characterised": False},
    {"gene": "ATP1A1", "hgvs_p": "V332G", "mut_class": "missense", "recurrence_rank": 3,
     "subtype": "ATP1A1_ATP2B3_like", "well_characterised": False},
    {"gene": "CTNNB1", "hgvs_p": "S45P", "mut_class": "missense", "recurrence_rank": 3,
     "subtype": "CTNNB1_like", "well_characterised": False},
    {"gene": "ATP2B3", "hgvs_p": "L425_V426del", "mut_class": "inframe_deletion", "recurrence_rank": 3,
     "subtype": "ATP1A1_ATP2B3_like", "well_characterised": False},
]

# standard HLA class I supertype panel the prediction jobs will target (population coverage). Listed for the
# job manifest only — the actual predictions are NEEDS_NETMHCPAN; no binding number is fabricated from this.
HLA_SUPERTYPE_PANEL = ["HLA-A*02:01", "HLA-A*01:01", "HLA-A*03:01", "HLA-A*24:02", "HLA-A*11:01",
                       "HLA-B*07:02", "HLA-B*08:01", "HLA-B*40:01"]


def _window_spans(length: int, mp: int) -> bool:
    """True iff a `length`-mer peptide whose mutated residue sits at 1-indexed position `mp` actually SPANS
    the mutation (mp within [1, length]) and `length` is a valid class I length (8-11)."""
    return length in NEO_LENGTHS and 1 <= mp <= length


def _anchor_mode(length: int, mp: int) -> str:
    """Where the mutation sits: primary HLA class I anchors are P2 and the C-terminus (P{length}). A
    substitution there alters BINDING; elsewhere it faces the TCR."""
    return "anchor_modifying_binding" if mp in (2, length) else "tcr_contact_facing"


def _register_priority(length: int, mp: int, recurrence_rank: int
                       ) -> tuple[float, float, float, float]:
    """Transparent triage heuristic (NOT a binding prediction). Returns (priority, pos_f, len_f, rec_f)."""
    center = (length + 1) / 2.0
    if _anchor_mode(length, mp) == "anchor_modifying_binding":
        pos_f = 0.55
    elif mp == 1 or mp == length - 1:
        pos_f = 0.62                                                 # auxiliary anchor / near-terminus
    else:
        pos_f = round(1.0 - 0.12 * abs(mp - center) / center, 4)     # central TCR-contact preferred
    len_f = _D_LENGTH_FACTOR[length]
    rec_f = round(1.0 / (1.0 + 0.5 * (recurrence_rank - 1)), 4)
    priority = round(float(np.clip(0.45 * pos_f + 0.30 * len_f + 0.25 * rec_f, 0.0, 1.0)), 4)
    return priority, pos_f, len_f, rec_f


def generate_neoantigen_peptide_candidates(cycle: int, seed: int = RANDOM_SEED
                                           ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign D generator: enumerate + rank mutation-spanning 8-11mer REGISTER windows per recurrent
    driver hotspot (no sequence fabricated). Returns (accepted, rejected)."""
    branch = CAMPAIGN_REGISTRY["D"]["branch"]
    truth = tl.assess_truth(synthetic_smoke=True, mutation_status="ASSUMED_MUTATION",
                            sequence_status="MISSING_SEQUENCE", kind="neoantigen")
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    idx = 0

    for drv in RECURRENT_DRIVERS:
        gene, hgvs, rank = drv["gene"], drv["hgvs_p"], drv["recurrence_rank"]
        tag = f"{gene} {hgvs}"

        # --- gate 1: in-frame indels — the register (length+offset) and junction sequence are ambiguous --
        if drv["mut_class"] != "missense":
            rejected.append({
                "candidate_id": f"FRNT-D-REJ-{gene}-{hgvs}", "campaign": "D", "branch": branch,
                "cycle": cycle, "description": f"neoantigen windows for {tag} ({drv['mut_class']})",
                "reject_reason": "INDEL_REGISTER_AMBIGUOUS",
                "reject_detail": (f"{tag} is an in-frame indel: the peptide register is ambiguous and the "
                                  f"junction sequence is required; routed to the sequence preparer, not "
                                  f"register enumeration"),
                "novelty_score": 0.2, "evidence_score": 0.0, "synthetic_smoke": True,
                "truth_level": truth["truth_level"], "dedup_key": f"{gene}:{hgvs}:indel"})
            continue

        # --- gate 2: the matched WILD-TYPE window is self, not a neoantigen (built-in negative control) ---
        rejected.append({
            "candidate_id": f"FRNT-D-WT-{gene}-{hgvs}", "campaign": "D", "branch": branch, "cycle": cycle,
            "description": f"wild-type control window for {tag} locus (germline residue = self)",
            "reject_reason": "WILD_TYPE_NOT_NEOANTIGEN",
            "reject_detail": (f"the matched wild-type window for {tag} carries the germline residue: it is "
                              f"self, not a neoantigen, and serves as the assay's negative control"),
            "novelty_score": 0.05, "evidence_score": 0.0, "synthetic_smoke": True,
            "truth_level": truth["truth_level"], "dedup_key": f"{gene}:{hgvs}:wildtype"})

        # --- enumerate every mutation-spanning register window, score, keep the top-K -------------------
        windows: list[tuple[float, int, int, float, float, float]] = []
        for L in NEO_LENGTHS:
            for mp in range(1, L + 1):
                if not _window_spans(L, mp):
                    continue
                priority, pos_f, len_f, rec_f = _register_priority(L, mp, rank)
                windows.append((priority, L, mp, pos_f, len_f, rec_f))
        windows.sort(key=lambda w: w[0], reverse=True)

        for j, (priority, L, mp, pos_f, len_f, rec_f) in enumerate(windows):
            mode = _anchor_mode(L, mp)
            base = {"candidate_id": f"FRNT-D-NEO-{idx:03d}", "campaign": "D", "branch": branch,
                    "cycle": cycle, "synthetic_smoke": True, "dedup_key": f"{gene}:{hgvs}:L{L}:P{mp}",
                    "description": f"neoantigen window {tag} [{L}mer, P{mp} {mode}]"}
            idx += 1
            if j >= _D_TOP_K:    # red-team/dedup: lower-priority overlapping registers cover the same lesion
                rejected.append({**base, "reject_reason": "REDUNDANT_LOWER_PRIORITY_REGISTER",
                                 "reject_detail": (f"register P{mp}/{L}mer (priority {priority}) is a lower-"
                                                   f"priority overlap of the same {tag} neoantigen, already "
                                                   f"covered by a higher-priority window (keep top "
                                                   f"{_D_TOP_K}/driver)"),
                                 "novelty_score": 0.2, "evidence_score": priority,
                                 "truth_level": truth["truth_level"]})
                continue

            novelty = (0.40 + (0.18 if mode == "tcr_contact_facing" else -0.04)
                       + (0.06 if not drv["well_characterised"] else 0.0)
                       + (0.05 if mp == round((L + 1) / 2) else 0.0))
            novelty = round(float(np.clip(novelty, 0.10, 0.85)), 4)
            testability = round(float(np.clip(0.40 + 0.25 * rec_f + 0.10 * len_f, 0.10, 0.95)), 4)
            safety_penalty = round(0.02 + (0.03 if mode == "anchor_modifying_binding" else 0.0), 4)
            frontier = float(np.clip(0.30 * novelty + 0.30 * priority + 0.20 * testability
                                     - safety_penalty - 0.10, 0.0, 1.0))
            exposes = ("the substitution to TCR contact at a non-anchor, solvent-exposed position"
                       if mode == "tcr_contact_facing"
                       else "a new HLA-anchor residue (a binding-altering neoantigen)")
            accepted.append({
                **base,
                "novelty_score": novelty, "evidence_score": priority,
                "testability_score": testability, "safety_penalty": safety_penalty,
                "frontier_score": round(frontier, 4),
                "inference_source": SRC_REGISTER, "truth_level": truth["truth_level"],
                "computational_reliability": truth["computational_reliability"],
                "biological_validation_status": truth["biological_validation_status"],
                "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
                "why_not_trivial": (f"of the overlapping {tag} windows this {L}mer register places the "
                                    f"substitution at peptide position {mp}, exposing {exposes}; a random "
                                    f"length/register is trivial — this is a top-{_D_TOP_K} register for this "
                                    f"driver (priority {priority} beats the redundant overlaps)"),
                "why_it_may_fail": ("register_priority is a TRANSPARENT anchor/length/recurrence TRIAGE "
                                    "heuristic, NOT a NetMHCpan/MHCflurry binding prediction; without the real "
                                    "UniProt sequence the actual peptide residues are unknown (NEEDS_SEQUENCE); "
                                    "the recurrent driver is ASSUMED, not patient-confirmed (needs FFPE/ddPCR/"
                                    "NGS); and many predicted binders are not naturally presented (NEEDS_MS) "
                                    "nor T-cell recognised (NEEDS_TCELL)"),
                "next_experiment": (f"supply the real UniProt {gene} FASTA -> apa_neoantigen_sequence_and_"
                                    f"prediction_preparer.py emits the actual {L}mer sequence for register "
                                    f"P{mp} and queues NetMHCpan-4.1 + MHCflurry-2.x over the patient or "
                                    f"population HLA supertypes ({', '.join(HLA_SUPERTYPE_PANEL[:3])}, ...), "
                                    f"then BLAST vs the human proteome; MS-immunopeptidomics on APA tissue is "
                                    f"required before any natural-presentation claim"),
                "kill_criterion": ("NetMHCpan AND MHCflurry rank the real peptide a non-binder for every "
                                   "target HLA, OR BLAST finds an identical self peptide in the human "
                                   "proteome, OR MS-immunopeptidomics fails to detect the window on APA "
                                   "tissue"),
                "_gene": gene, "_hgvs": hgvs, "_len": L, "_mp": mp, "_mode": mode,
                "_subtype": drv["subtype"]})

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted, rejected


# generators registry: a campaign is IMPLEMENTED iff it has an entry here -------------------------------
CAMPAIGN_GENERATORS: dict[str, Callable[[int, int], tuple[list[dict], list[dict]]]] = {
    "A": generate_noninvasive_variable_candidates,
    "B": generate_dynamic_challenge_candidates,
    "C": generate_subtype_model_candidates,
    "D": generate_neoantigen_peptide_candidates,
}


# =================================================================================================
# EXPERIMENT MATRIX (campaign-J style, cheapest-first) for the accepted candidates of THIS campaign
# =================================================================================================
def _experiment_row_B(r: dict[str, Any]) -> dict[str, Any]:
    sub = r.get("_subtype", "subtype")
    chals = r.get("_chals", [])
    cost = ("LOW_RETROSPECTIVE" if all(c.get("patient_risk") in ("low", "none_observational")
                                       for c in chals) else "MEDIUM_RETROSPECTIVE")
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"combined dynamic index ({' + '.join(r.get('_keys', []))}) separates "
                      f"{sub} from other PA subtypes better than any single dynamic test",
        "sample_needed": "existing PA cohort with paired dynamic-challenge steroid readouts + "
                         "FFPE/ddPCR/NGS subtype labels (retrospective biobank; research-only)",
        "assay": "LC-MS/MS steroid panel pre/post each challenge (chart-abstracted + archived sera)",
        "positive_control": "somatic-driver-confirmed APA cases of the target subtype",
        "negative_control": "essential hypertension / non-PA biochemical suppressors",
        "kill_criterion": r["kill_criterion"], "cost_tier": cost,
        "truth_ladder_upgrade": ("LEVEL_0 -> at most LEVEL_2: a real labelled cohort removes "
                                 "synthetic_smoke; dynamic steroids never assert an exact mutation, "
                                 "so HLA/FFPE are still required for higher levels"),
    }


def _experiment_row_A(r: dict[str, Any]) -> dict[str, Any]:
    sub = r.get("_subtype", "subtype")
    matrices = sorted({v["matrix"] for v in r.get("_vs", [])})
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"a cross-family non-invasive index ({' + '.join(r.get('_keys', []))}) separates "
                      f"{sub} from other PA subtypes better than any single non-invasive marker",
        "sample_needed": "banked paired non-invasive samples (" + " + ".join(matrices) + ") from a PA "
                         "cohort with FFPE/ddPCR/NGS subtype labels (retrospective biobank; research-only)",
        "assay": "LC-MS/MS steroidomics across matrices + urinary electrolytes (optional sEV/cfDNA ddPCR)",
        "positive_control": "somatic-driver-confirmed APA cases of the target subtype",
        "negative_control": "essential hypertension / non-PA biochemical suppressors",
        "kill_criterion": r["kill_criterion"], "cost_tier": "LOW_RETROSPECTIVE",
        "truth_ladder_upgrade": ("LEVEL_0 -> at most LEVEL_2: a real labelled non-invasive cohort removes "
                                 "synthetic_smoke; steroidomic signatures never assert an exact mutation, "
                                 "so FFPE/ddPCR + HLA remain required for higher levels"),
    }


def _experiment_row_C(r: dict[str, Any]) -> dict[str, Any]:
    sub = r.get("_subtype", "subtype")
    fam = r.get("_family", "model")
    combo = r.get("_combo", ())
    sources = sorted({m["source"] for m in r.get("_metas", [])})
    matrices = ("non-invasive steroidomics" if sources == ["noninvasive"]
                else "dynamic-challenge readouts" if sources == ["dynamic"]
                else "non-invasive steroidomics + dynamic-challenge readouts")
    cost = "MEDIUM_RETROSPECTIVE" if "dynamic" in sources else "LOW_RETROSPECTIVE"
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"a {fam} subtype model ({' x '.join(combo)}) classifies {sub} from other PA subtypes "
                      f"better than any single feature, holding up on held-out splits",
        "sample_needed": f"PA cohort with FFPE/ddPCR/NGS subtype labels and the model's inputs measured "
                         f"({matrices}); retrospective biobank, research-only",
        "assay": "LC-MS/MS steroidomics (+ archived dynamic-challenge biochemistry where applicable); "
                 "model trained with nested CV + probability calibration",
        "positive_control": f"somatic-driver-confirmed APA cases of the {sub} subtype",
        "negative_control": "other PA subtypes + essential hypertension / non-PA suppressors",
        "kill_criterion": r["kill_criterion"], "cost_tier": cost,
        "truth_ladder_upgrade": ("LEVEL_0 -> at most LEVEL_2: a real labelled cohort removes synthetic_smoke, "
                                 "but a subtype model never asserts an exact mutation -> FFPE/ddPCR + HLA "
                                 "remain required for higher levels"),
    }


def _experiment_row_D(r: dict[str, Any]) -> dict[str, Any]:
    gene = r.get("_gene", "gene")
    hgvs = r.get("_hgvs", "")
    L = r.get("_len", 9)
    mp = r.get("_mp", 1)
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"the mutation-spanning {L}mer neoantigen window for {gene} {hgvs} (register P{mp}) "
                      f"binds a target HLA and is naturally presented on APA tissue",
        "sample_needed": f"the real UniProt {gene} sequence; FFPE/ddPCR/NGS confirmation of {gene} {hgvs}; "
                         f"patient or population HLA typing (research-only)",
        "assay": "in-silico NetMHCpan-4.1 + MHCflurry-2.x binding + BLAST vs the human proteome, THEN "
                 "MS-immunopeptidomics on APA tissue (presentation) and ELISpot/tetramer (T-cell)",
        "positive_control": "a known presented APA neoantigen window (e.g. the project KCNJ5 L168R peptide) "
                            "and a validated strong binder for the same HLA",
        "negative_control": "the matched wild-type (self) window and a known non-binder peptide",
        "kill_criterion": r["kill_criterion"], "cost_tier": "LOW_INSILICO_THEN_MEDIUM_MS",
        "truth_ladder_upgrade": ("LEVEL_0 -> needs real sequence+HLA (LEVEL_2), FFPE/ddPCR/NGS mutation "
                                 "(LEVEL_3), MS presentation (LEVEL_4), T-cell (LEVEL_5); in-silico binding "
                                 "alone never asserts presentation"),
    }


def build_experiment_rows(accepted: list[dict[str, Any]]) -> list[dict[str, Any]]:
    builders = {"A": _experiment_row_A, "B": _experiment_row_B, "C": _experiment_row_C,
                "D": _experiment_row_D}
    return [builders.get(r["campaign"], _experiment_row_B)(r) for r in accepted]


# =================================================================================================
# CUMULATIVE MERGE + WRITERS
# =================================================================================================
def _read_existing(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _write_csv(path: Path, rows: list[dict[str, Any]], header: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _merge_campaign(existing: list[dict[str, str]], fresh: list[dict[str, Any]], campaign: str,
                    sort_key: str | None) -> list[dict[str, Any]]:
    """Drop the current campaign's old rows, keep every other campaign, append the fresh ones, dedup."""
    kept = [r for r in existing if r.get("campaign") != campaign]
    merged = kept + fresh
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for r in merged:
        cid = r.get("candidate_id")
        if cid in seen:
            continue
        seen.add(cid)
        out.append(r)
    if sort_key:
        out.sort(key=lambda r: float(r.get(sort_key) or 0.0), reverse=True)
    return out


def _truth_summary(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_level: dict[str, list[dict[str, Any]]] = {lv: [] for lv in tl.LEVELS}
    for r in candidates:
        lv = r.get("truth_level")
        if lv in by_level:
            by_level[lv].append(r)
    climb = {
        "LEVEL_0_SYNTHETIC_SMOKE": "replace synthetic cohort with a REAL labelled cohort (off smoke)",
        "LEVEL_1_COMPUTED_WITH_ASSUMED_HLA": "real computation on real data with assumed/population HLA",
        "LEVEL_2_COMPUTED_WITH_REAL_HLA": "real patient HLA typing",
        "LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION": "FFPE/ddPCR/NGS-confirmed mutation",
        "LEVEL_4_MS_PRESENTATION_CONFIRMED": "MS-immunopeptidomics confirms natural presentation",
        "LEVEL_5_TCELL_RECOGNITION_CONFIRMED": "T-cell / ELISpot / tetramer recognition",
    }
    block = {
        "LEVEL_0_SYNTHETIC_SMOKE": "no real cohort / FASTA / HLA / MS / T-cell",
        "LEVEL_1_COMPUTED_WITH_ASSUMED_HLA": "no real patient HLA",
        "LEVEL_2_COMPUTED_WITH_REAL_HLA": "no FFPE/ddPCR/NGS mutation",
        "LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION": "no MS immunopeptidomics",
        "LEVEL_4_MS_PRESENTATION_CONFIRMED": "no T-cell assay",
        "LEVEL_5_TCELL_RECOGNITION_CONFIRMED": "—",
    }
    rows = []
    for lv in tl.LEVELS:
        members = by_level[lv]
        camps = sorted({r.get("campaign") for r in members})
        rows.append({"truth_level": lv, "n_candidates": len(members),
                     "campaigns_present": ",".join(c for c in camps if c) or "-",
                     "climb_requirement": climb[lv], "blocking_evidence": block[lv]})
    return rows


def _reconcile_status(state: dict[str, Any]) -> dict[str, Any]:
    """Refresh every campaign's IMPLEMENTED/PLANNED flag against the current CAMPAIGN_GENERATORS so a state
    file written before a campaign existed never reports a stale status (run_count/last_cycle preserved)."""
    camps = state.setdefault("campaigns", {})
    for code in CAMPAIGN_REGISTRY:
        info = camps.setdefault(code, {"run_count": 0, "last_cycle": None})
        info["status"] = "IMPLEMENTED" if code in CAMPAIGN_GENERATORS else "PLANNED"
    return state


def _load_state(out_dir: Path) -> dict[str, Any]:
    path = out_dir / F_STATE
    if path.exists():
        try:
            return _reconcile_status(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            pass
    return {"cycle": 0, "last_campaign": None,
            "campaigns": {code: {"run_count": 0, "last_cycle": None,
                                 "status": "IMPLEMENTED" if code in CAMPAIGN_GENERATORS else "PLANNED"}
                          for code in CAMPAIGN_REGISTRY},
            "history": []}


def pick_campaign(state: dict[str, Any], override: str | None) -> str:
    """Round-robin among IMPLEMENTED campaigns by (run_count asc, code asc). Override wins if implemented."""
    if override and override in CAMPAIGN_GENERATORS:
        return override
    implemented = sorted(CAMPAIGN_GENERATORS)
    counts = state.get("campaigns", {})
    return min(implemented, key=lambda c: (counts.get(c, {}).get("run_count", 0), c))


def run_frontier_cycle(out_dir: Path | None = None, *, campaign: str | None = None,
                       seed: int = RANDOM_SEED) -> dict[str, Any]:
    """Public entry point: advance ONE campaign, MERGE into the cumulative frontier_* tables, write all
    six outputs + the rotation state, and return the manifest dict."""
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)

    state = _load_state(out_dir)
    cycle = int(state.get("cycle", 0)) + 1
    chosen = pick_campaign(state, campaign)
    generator = CAMPAIGN_GENERATORS[chosen]

    accepted, rejected = generator(cycle, seed)
    experiments = build_experiment_rows(accepted)

    # cumulative merge (this campaign refreshed, every other campaign preserved)
    cand_all = _merge_campaign(_read_existing(out_dir / F_CANDIDATES), accepted, chosen, "frontier_score")
    rej_all = _merge_campaign(_read_existing(out_dir / F_REJECTED), rejected, chosen, None)
    exp_existing = _read_existing(out_dir / F_EXPERIMENTS)
    exp_kept = [r for r in exp_existing if r.get("campaign") != chosen]
    exp_all = exp_kept + experiments

    _write_csv(out_dir / F_CANDIDATES, cand_all, CANDIDATE_COLUMNS)
    _write_csv(out_dir / F_REJECTED, rej_all, REJECTED_COLUMNS)
    _write_csv(out_dir / F_EXPERIMENTS, exp_all, EXPERIMENT_COLUMNS)
    _write_csv(out_dir / F_TRUTH_SUMMARY, _truth_summary(cand_all), TRUTH_SUMMARY_COLUMNS)

    reject_breakdown: dict[str, int] = {}
    for r in rejected:
        reject_breakdown[r["reject_reason"]] = reject_breakdown.get(r["reject_reason"], 0) + 1

    top = [{"candidate_id": r["candidate_id"], "description": r["description"],
            "frontier_score": r["frontier_score"], "evidence_score": r["evidence_score"],
            "novelty": r["novelty_score"], "truth_level": r["truth_level"]} for r in accepted[:10]]

    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "platform": "CONN-CURE autonomous frontier discovery engine",
        "cycle": cycle,
        "campaign_chosen": chosen,
        "campaign_name": CAMPAIGN_REGISTRY[chosen]["name"],
        "branch": CAMPAIGN_REGISTRY[chosen]["branch"],
        "results_are_synthetic": True,
        "input_mode": "synthetic_smoke",
        "random_seed": seed,
        "frontier_score_formula": FRONTIER_FORMULA,
        "n_generated_this_campaign": len(accepted) + len(rejected),
        "n_accepted_this_campaign": len(accepted),
        "n_rejected_this_campaign": len(rejected),
        "reject_reason_breakdown": reject_breakdown,
        "n_candidates_total_all_campaigns": len(cand_all),
        "n_rejected_total_all_campaigns": len(rej_all),
        "truth_ladder_levels": tl.LEVELS,
        "truth_ladder_distribution": tl.count_by_level(cand_all),
        "top10": top,
        "campaign_registry": {code: {**meta,
                                     "status": ("IMPLEMENTED" if code in CAMPAIGN_GENERATORS else "PLANNED"),
                                     "run_count": state["campaigns"].get(code, {}).get("run_count", 0)
                                     + (1 if code == chosen else 0)}
                              for code, meta in CAMPAIGN_REGISTRY.items()},
        "files_written": [F_CANDIDATES, F_REJECTED, F_EXPERIMENTS, F_TRUTH_SUMMARY, F_MANIFEST,
                          F_NEXT_STEPS, F_STATE],
        "guard": dict(GUARD),
        "honesty_warning": _honesty_warning(chosen),
    }
    (out_dir / F_MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- rotation state + next steps ----------------------------------------------------------------
    state["cycle"] = cycle
    state["last_campaign"] = chosen
    cinfo = state["campaigns"].setdefault(chosen, {"run_count": 0, "last_cycle": None, "status": "IMPLEMENTED"})
    cinfo["run_count"] = int(cinfo.get("run_count", 0)) + 1
    cinfo["last_cycle"] = cycle
    cinfo["status"] = "IMPLEMENTED"
    state["history"].append({"cycle": cycle, "campaign": chosen,
                             "accepted": len(accepted), "rejected": len(rejected)})
    (out_dir / F_STATE).write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

    planned = [c for c in CAMPAIGN_REGISTRY if c not in CAMPAIGN_GENERATORS]
    next_campaign = planned[0] if planned else pick_campaign(state, None)
    next_steps = {
        "generated_at": manifest["generated_at"],
        "cycle_completed": cycle,
        "campaign_completed": chosen,
        "results_are_synthetic": True,
        "stop_clean": True,
        "next_campaign_recommended": next_campaign,
        "next_campaign_name": CAMPAIGN_REGISTRY.get(next_campaign, {}).get("name", ""),
        "implemented_campaigns": sorted(CAMPAIGN_GENERATORS),
        "planned_campaigns": planned,
        "blockers": _CAMPAIGN_BLOCKERS.get(chosen, _GENERIC_BLOCKERS),
        "data_needed": _CAMPAIGN_DATA_NEEDED.get(chosen, _GENERIC_DATA_NEEDED),
        "exact_next_step": (f"Next cycle: implement campaign {next_campaign} "
                            f"({CAMPAIGN_REGISTRY.get(next_campaign, {}).get('name','')}) by adding a "
                            f"generator to CAMPAIGN_GENERATORS in frontier_discovery_engine.py; the "
                            f"rotation will then advance to it automatically."),
    }
    (out_dir / F_NEXT_STEPS).write_text(json.dumps(next_steps, indent=2, ensure_ascii=False),
                                        encoding="utf-8")

    manifest["out_dir"] = str(out_dir)
    manifest["_accepted"] = accepted
    manifest["_rejected"] = rejected
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CONN-CURE autonomous frontier discovery engine (one "
                                             "campaign per cycle).")
    ap.add_argument("--out", default=str(REPORTS), help="output directory (default: factory reports dir)")
    ap.add_argument("--campaign", default=None, help="force a campaign code (A..J); must be implemented")
    ap.add_argument("--seed", type=int, default=RANDOM_SEED)
    args = ap.parse_args(argv)
    man = run_frontier_cycle(Path(args.out), campaign=args.campaign, seed=args.seed)
    print(f"[frontier] cycle={man['cycle']} campaign={man['campaign_chosen']} "
          f"({man['campaign_name']}) accepted={man['n_accepted_this_campaign']} "
          f"rejected={man['n_rejected_this_campaign']} total_candidates={man['n_candidates_total_all_campaigns']}")
    dist = man["truth_ladder_distribution"]
    print(f"[frontier] truth: " + " ".join(f"{k.split('_')[0]}{k.split('_')[1]}={v}"
                                           for k, v in dist.items() if v))
    for t in man["top10"][:5]:
        print(f"[frontier] top: {t['candidate_id']} score={t['frontier_score']} "
              f"evidence={t['evidence_score']} | {t['description']}")
    print(f"[frontier] SYNTHETIC SMOKE -> all LEVEL_0; research-only; not biological, not lab-ready.")
    print(f"[frontier] tables -> {man['out_dir']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
