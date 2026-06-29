"""frontier_discovery_engine.py — autonomous FRONTIER discovery orchestrator (one campaign per cycle).

CONN-CURE is meant to be an autonomous, hypothesis-GENERATING computational platform for primary
aldosteronism / APA / adrenal hyperplasia — not a literature summariser. This module is the loop driver
behind `PROMPT_FRONTIER_DISCOVERY_FOREVER.md`:

  * each run advances EXACTLY ONE campaign (A..J) and MERGES its candidates into the cumulative
    `frontier_*` tables, so progress accretes across cycles instead of being overwritten;
  * a small state file rotates campaigns and records how many times each has run;
  * every candidate carries the 13-field frontier schema PLUS the shared TRUTH LADDER status
    (`truth_ladder.assess_truth`) so nothing is ever over-claimed.

COMPUTE-ONLY honesty: the numbers here come from code, not narration. Implemented campaigns either build
DETERMINISTIC SYNTHETIC SMOKE cohorts, enumerate register/gate logic, or rank local molecule structures
through reproducible descriptors. Because the evidence is still smoke/curated/in-silico only, every
frontier candidate is `synthetic_smoke=True` -> truth LEVEL_0 unless future real data explicitly changes it.
Any synthetic AUC or computed structure score is machinery output, NOT a biological result.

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
# campaign F uses local public compound/natural-product structures as raw material and computes RDKit
# descriptors + fingerprint similarity + coarse ADMET/off-target proxies. No activity, dose, or human-use
# assertion is made from those structures.
SRC_MOLECULE = "rdkit_descriptor_similarity_admet_screen_synthetic_smoke"
# campaign G builds schemas/templates and validates candidate real-data input files. It does not mine
# literature and it does not infer biology from absent data.
SRC_DATASET = "dataset_schema_template_validator_no_real_input"
# campaign H scores GUI controls and ES/EN parity for making Campaign G artifacts discoverable. This is a
# software-control audit only; templates or missing files are never treated as biological evidence.
SRC_GUI = "gui_artifact_discoverability_i18n_status_audit"
# campaign I red-teams the ACCUMULATED frontier candidate/rejected rows of the OTHER campaigns. It scores
# falsification PACKAGES (consistency probes), never biological candidates, and a red-team PASS is explicitly
# NOT evidence that any biology is real — it only audits internal consistency of synthetic-smoke LEVEL_0 rows.
SRC_REDTEAM = "red_team_falsification_over_accumulated_frontier_rows"
# campaign J converts accumulated frontier rows into a cheapest-first validation-package decision matrix.
# It scores packages/questions, never biological candidates, and never upgrades truth by planning alone.
SRC_WETLAB = "wetlab_validation_package_decision_matrix_over_frontier_rows"

DATASET_TEMPLATE_DIRNAME = "frontier_dataset_templates"
DATASET_INPUT_DIRNAME = "frontier_dataset_inputs"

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
    "do_not_overclaim_reason", "dedup_key", "output_path",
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
    "FRONTIER engine, COMPUTE-ONLY on DETERMINISTIC synthetic-smoke inputs, curated matrices or local "
    "in-silico structure screens (random_seed=0). Every frontier candidate is synthetic_smoke=True -> truth "
    "LEVEL_0: this proves the discovery machinery runs, NOT a biological result. Subtypes are *_like only — "
    "no exact mutation from blood/steroids. Predicted != presented != safe; no dose/human use/therapy/vector/"
    "cure; lab_ready=False."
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
    "F": ("Molecule/natural-product rows are PRECLINICAL COMPUTATIONAL HYPOTHESES from a local public "
          "structure pool. RDKit descriptors, fingerprint similarity, PAINS/descriptor filters and coarse "
          "hERG/CNS/CYP/adrenal-axis proxies are raw screening layers only; seed compounds, non-molecule "
          "priors and high off-target controls are rejected. No row recommends consumption, dose, patient "
          "use or clinical action; activity/selectivity/toxicity require independent assays."),
    "G": ("Dataset-acquisition rows are COMPUTE-ONLY schemas, templates and validator checks for real-data "
          "upgrades. Missing or invalid files are rejected rows; accepted rows are ranked import packages "
          "showing which data layer would remove the largest truth-ladder blocker first. No absent dataset "
          "is treated as evidence."),
    "H": ("GUI rows are COMPUTE-ONLY software controls for Campaign G artifact discoverability, ES/EN parity, "
          "button wiring, missing-input status rendering and real ChEMBL join visibility. They improve operator "
          "visibility only; templates, empty folders, missing-file rows and real potency rows are not safety or "
          "biological outcome evidence."),
    "I": ("Red-team rows are COMPUTE-ONLY falsification packages that audit the ACCUMULATED frontier "
          "candidate/rejected rows of the other campaigns for internal consistency (illegitimate truth "
          "climbs, duplicate ids / dedup-key collisions, direct-detection leakage, template-as-evidence "
          "misuse, stale output paths, missing falsification text and ranking overconcentration). A red-team "
          "PASS is NOT biological evidence and never raises a truth level — it only confirms the synthetic-"
          "smoke LEVEL_0 rows are internally consistent; redundant checks already guaranteed by an engine gate "
          "are rejected as non-falsifications."),
    "J": ("Wet-lab package rows are COMPUTE-ONLY decision-matrix packages over accumulated frontier rows, "
          "not protocols, recommendations or completion claims. They enumerate sample/data needs, readout "
          "classes, positive controls, negative controls, kill criteria, cost tiers and exact truth-ladder "
          "upgrade conditions. Planning a package is NOT biological evidence and never raises a truth level; "
          "overreading templates, skipping controls or bypassing FFPE/HLA/MS gates is explicitly rejected."),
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
    "F": ["molecule scores use local structures + RDKit descriptors only; no measured APA bioactivity, "
          "CYP11B2/CYP11B1 selectivity, hERG, CNS, endocrine or adrenal-cell toxicity data are present",
          "natural-product/public-compound identity is only raw material; ranking is computational and "
          "stays LEVEL_0 until independent in-vitro and off-target assays exist"],
    "G": ["no real FFPE/ddPCR/NGS, HLA, UniProt FASTA, predictor-output, BLAST, LC-MS/MS or T-cell files "
          "were loaded in this cycle; Campaign G only created schemas and rejected missing real inputs",
          "schema checks remove format ambiguity but cannot upgrade truth level without real provenance, "
          "linked sample identifiers and orthogonal negative controls"],
    "H": ["GUI controls can expose paths and status, but they cannot create real FFPE/HLA/FASTA/MS/T-cell or "
          "steroidomics data",
          "the real ChEMBL join is a measured CYP11B2/CYP11B1 potency/selectivity universe, but it is not "
          "adrenal-cell functional evidence and not a human-use or safety clearance",
          "Tkinter availability, local path movement and stale frontier_* artifacts can break operator "
          "visibility; a GUI smoke test is still required"],
    "I": ["a red-team pass only audits internal consistency of synthetic-smoke LEVEL_0 rows; it cannot create "
          "real cohort/HLA/FFPE/MS/T-cell evidence and never raises any truth level",
          "the checks only see the columns written to the frontier_* CSVs; defects outside those scanned "
          "fields or inside the upstream generators are not caught, so a clean audit is not validation"],
    "J": ["Campaign J packages order validation questions only; they do not create real FFPE/HLA/FASTA/MS/"
          "steroidomics/counterscreen data and never upgrade truth by planning alone",
          "all accumulated production frontier rows remain LEVEL_0 synthetic-smoke until real inputs and "
          "orthogonal controls replace the smoke/template layers"],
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
    "F": ["curated compound library with measured adrenal-cell aldosterone/cortisol readouts, CYP11B2 vs "
          "CYP11B1 selectivity, viability, hERG and broad CYP/off-target panels",
          "orthogonal negative controls: inactive structural decoys, known broad ion-channel blockers, "
          "high-CNS/high-hERG controls and vehicle-only adrenal-cell assays"],
    "G": ["populate `frontier_dataset_inputs/` using the generated CSV templates for FFPE labels, HLA "
          "typing, UniProt sequence manifests, predictor outputs, BLAST, MS immunopeptidomics, T-cell "
          "assays, LC-MS steroidomics, sEV/ddPCR and cohort metadata",
          "rerun Campaign G so schema-valid real files can replace missing-input rejects before any "
          "downstream campaign tries to climb the truth ladder"],
    "H": ["operator smoke test: instantiate CandidateFactoryDiscoveryPanel, verify ES/EN labels, click the "
          "Campaign G template/input and real ChEMBL join buttons, and confirm missing-input plus 0/6 "
          "negative-control counts match the frontier artifacts",
          "populate `frontier_dataset_inputs/` with real files from Campaign G templates before any downstream "
          "truth-ladder upgrade is attempted",
          "wire the real ChEMBL selectivity join into Campaign F scoring only after adrenal-cell readout and "
          "hERG/CNS/CYP counterscreen files are available"],
    "I": ["real-data rows from Campaign G inputs so the same falsification checks can be re-run against "
          "non-synthetic candidates instead of synthetic-smoke LEVEL_0 rows",
          "an independent reviewer or external test harness to meta-validate that the red-team detectors "
          "themselves are correct (a false-negative detector would let a weak hypothesis through)"],
    "J": ["the exact data files named by Campaign G templates: FFPE/ddPCR/NGS labels, HLA typing, UniProt "
          "FASTA manifest, predictor outputs, BLAST, MS immunopeptidomics, steroidomics, sEV/ddPCR or cfDNA, "
          "and cohort linkage metadata",
          "orthogonal positive/negative controls for each package family before any downstream campaign is "
          "allowed to rerun on non-synthetic inputs"],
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


# =================================================================================================
# CAMPAIGN E - SURFACEOME AND/NOT GATE DISCOVERY (curated-matrix, compute-only)
# =================================================================================================
# The discovery thesis: a single APA/adrenal marker is too broad. Enumerate double-key surface logic
# (marker A AND marker B, optionally AND NOT marker C) and require the POSITIVE pair itself to exclude
# heart and brain. The NOT marker can improve adrenal/vital/immune exclusion, but it is never allowed to
# rescue a heart/brain-positive pair. Ordinal expression values are a curated 0-3 matrix for smoke tests:
# 0 absent/low, 1 low, 2 medium, 3 high. This is NOT protein measurement and NOT a targeting claim.
SURFACE_ORGANS = ("adrenal_normal", "heart", "brain", "kidney", "liver", "vascular", "gonad", "immune")
VITAL_SURFACE_ORGANS = ("kidney", "liver", "vascular", "gonad")
HARD_EXCLUSION_ORGANS = ("heart", "brain")
SURFACE_MARKERS: list[dict[str, Any]] = [
    {"marker": "HTR4", "localization": "surface_gpcr", "surface_key": True, "not_gate": False,
     "apa": 2.8, "adrenal_normal": 1.7, "heart": 2.0, "brain": 2.1, "kidney": 0.8, "liver": 0.4,
     "vascular": 0.6, "gonad": 0.8, "immune": 0.4, "surface_accessibility": 3.0,
     "assay_readiness": 0.72, "subtype_hint": "APA_unilateral_like"},
    {"marker": "GIPR", "localization": "surface_gpcr", "surface_key": True, "not_gate": False,
     "apa": 2.7, "adrenal_normal": 0.9, "heart": 0.5, "brain": 0.8, "kidney": 0.7, "liver": 1.0,
     "vascular": 0.3, "gonad": 0.8, "immune": 0.5, "surface_accessibility": 3.0,
     "assay_readiness": 0.70, "subtype_hint": "CACNA1D_like"},
    {"marker": "LHCGR", "localization": "surface_gpcr", "surface_key": True, "not_gate": False,
     "apa": 2.3, "adrenal_normal": 0.9, "heart": 0.2, "brain": 0.1, "kidney": 0.2, "liver": 0.1,
     "vascular": 0.2, "gonad": 3.0, "immune": 0.2, "surface_accessibility": 2.8,
     "assay_readiness": 0.66, "subtype_hint": "APA_unilateral_like"},
    {"marker": "GNRHR", "localization": "surface_gpcr", "surface_key": True, "not_gate": False,
     "apa": 2.2, "adrenal_normal": 0.8, "heart": 0.2, "brain": 0.7, "kidney": 0.2, "liver": 0.2,
     "vascular": 0.3, "gonad": 2.1, "immune": 0.5, "surface_accessibility": 2.8,
     "assay_readiness": 0.64, "subtype_hint": "APCC_like"},
    {"marker": "RXFP1", "localization": "surface_gpcr", "surface_key": True, "not_gate": False,
     "apa": 2.2, "adrenal_normal": 1.0, "heart": 0.8, "brain": 0.4, "kidney": 0.7, "liver": 0.2,
     "vascular": 0.5, "gonad": 1.9, "immune": 0.4, "surface_accessibility": 2.7,
     "assay_readiness": 0.62, "subtype_hint": "APCC_like"},
    {"marker": "MC2R", "localization": "surface_gpcr", "surface_key": True, "not_gate": False,
     "apa": 2.9, "adrenal_normal": 2.8, "heart": 0.2, "brain": 0.1, "kidney": 0.2, "liver": 0.1,
     "vascular": 0.1, "gonad": 0.2, "immune": 0.1, "surface_accessibility": 2.7,
     "assay_readiness": 0.68, "subtype_hint": "steroidogenic_adrenal_like"},
    {"marker": "CXCR4", "localization": "surface_receptor", "surface_key": True, "not_gate": False,
     "apa": 2.3, "adrenal_normal": 1.1, "heart": 1.1, "brain": 0.9, "kidney": 1.0, "liver": 1.1,
     "vascular": 1.3, "gonad": 0.8, "immune": 3.0, "surface_accessibility": 3.0,
     "assay_readiness": 0.74, "subtype_hint": "immune_microenvironment_like"},
    {"marker": "ADGRV1", "localization": "surface_adhesion_gpcr", "surface_key": True, "not_gate": False,
     "apa": 2.1, "adrenal_normal": 0.8, "heart": 0.6, "brain": 2.4, "kidney": 0.4, "liver": 0.3,
     "vascular": 0.4, "gonad": 0.5, "immune": 0.3, "surface_accessibility": 2.2,
     "assay_readiness": 0.46, "subtype_hint": "surfaceome_screen_like"},
    {"marker": "CLCN5", "localization": "membrane_channel_endosomal", "surface_key": True, "not_gate": False,
     "apa": 2.1, "adrenal_normal": 0.7, "heart": 0.3, "brain": 0.3, "kidney": 3.0, "liver": 0.3,
     "vascular": 0.2, "gonad": 0.4, "immune": 0.2, "surface_accessibility": 2.1,
     "assay_readiness": 0.50, "subtype_hint": "surfaceome_screen_like"},
    {"marker": "CYP11B2", "localization": "mitochondrial_intracellular", "surface_key": False,
     "not_gate": False, "apa": 3.0, "adrenal_normal": 1.6, "heart": 0.0, "brain": 0.0, "kidney": 0.0,
     "liver": 0.0, "vascular": 0.0, "gonad": 0.0, "immune": 0.0, "surface_accessibility": 0.1,
     "assay_readiness": 0.86, "subtype_hint": "steroidogenic_context_only"},
    {"marker": "NR4A1", "localization": "nuclear_intracellular", "surface_key": False,
     "not_gate": False, "apa": 2.2, "adrenal_normal": 1.8, "heart": 0.7, "brain": 1.0, "kidney": 0.7,
     "liver": 1.0, "vascular": 1.0, "gonad": 0.9, "immune": 1.2, "surface_accessibility": 0.0,
     "assay_readiness": 0.58, "subtype_hint": "activation_context_only"},
    {"marker": "PTPRC", "localization": "surface_immune_marker", "surface_key": False, "not_gate": True,
     "apa": 0.3, "adrenal_normal": 0.2, "heart": 0.1, "brain": 0.1, "kidney": 0.2, "liver": 0.4,
     "vascular": 0.2, "gonad": 0.2, "immune": 3.0, "surface_accessibility": 3.0,
     "assay_readiness": 0.82, "subtype_hint": "immune_exclusion"},
    {"marker": "PECAM1", "localization": "surface_endothelial_marker", "surface_key": False,
     "not_gate": True, "apa": 0.4, "adrenal_normal": 0.5, "heart": 0.8, "brain": 0.8, "kidney": 0.8,
     "liver": 0.8, "vascular": 3.0, "gonad": 0.8, "immune": 0.4, "surface_accessibility": 3.0,
     "assay_readiness": 0.78, "subtype_hint": "vascular_exclusion"},
    {"marker": "ALB", "localization": "liver_secreted_context_marker", "surface_key": False,
     "not_gate": True, "apa": 0.1, "adrenal_normal": 0.1, "heart": 0.0, "brain": 0.0, "kidney": 0.2,
     "liver": 3.0, "vascular": 0.1, "gonad": 0.0, "immune": 0.1, "surface_accessibility": 0.4,
     "assay_readiness": 0.74, "subtype_hint": "liver_exclusion"},
]
_SURF_BY_MARKER = {m["marker"]: m for m in SURFACE_MARKERS}


def _surface_intersection(markers: tuple[str, str], organ: str) -> float:
    """AND-gate expression in a normal organ: both positive markers must co-occur, so use min()."""
    a, b = (_SURF_BY_MARKER[m] for m in markers)
    return float(min(a[organ], b[organ]))


def _surface_pair_offtarget(markers: tuple[str, str]) -> float:
    return max(_surface_intersection(markers, organ) for organ in SURFACE_ORGANS)


def _surface_single_offtarget(marker: str) -> float:
    m = _SURF_BY_MARKER[marker]
    return max(float(m[o]) for o in SURFACE_ORGANS)


def _not_gate_gain(pair_risk: float, not_marker: str) -> tuple[float, float]:
    """How much a NOT marker can reduce residual non-APA background without erasing APA. Returns
    (adjusted_risk, gain). The factor is deliberately modest: a NOT marker cannot rescue weak positives."""
    m = _SURF_BY_MARKER[not_marker]
    exclusion = max(float(m[o]) for o in SURFACE_ORGANS)
    apa_loss = float(m["apa"])
    gain = max(0.0, exclusion - apa_loss) / 3.0
    return round(max(0.0, pair_risk - 0.45 * gain), 4), round(gain, 4)


def generate_surfaceome_gate_candidates(cycle: int, seed: int = RANDOM_SEED
                                        ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign E generator. Enumerate double-key surfaceome AND gates plus optional NOT exclusions.

    Combines disease/adrenal relevance, membrane accessibility, normal-organ exclusion, immune/vital-organ
    penalty, novelty/testability and red-team kill gates. All rows stay LEVEL_0 because the input is a
    curated ordinal matrix, not measured protein co-expression.
    """
    _ = seed  # deterministic matrix; kept for the shared generator signature
    branch = CAMPAIGN_REGISTRY["E"]["branch"]
    truth = tl.assess_truth(synthetic_smoke=True, mutation_status="SUBTYPE_LIKE_ONLY",
                            sequence_status="MISSING_SEQUENCE", kind="surface")
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    positive = [m["marker"] for m in SURFACE_MARKERS if m["surface_key"]]
    blockers = "; ".join(_CAMPAIGN_BLOCKERS["E"])
    data_needed = "; ".join(_CAMPAIGN_DATA_NEEDED["E"])

    # --- reject singles and intracellular-only markers as positive surface keys ---------------------
    for m in SURFACE_MARKERS:
        marker = m["marker"]
        if not m["surface_key"] or m["surface_accessibility"] < 2.0:
            reason = "INTRACELLULAR_ONLY_SURFACE_KEY"
            detail = (f"{marker} localization={m['localization']} and surface_accessibility="
                      f"{m['surface_accessibility']}; it can provide context/NOT logic only, not a "
                      f"positive surface key")
        else:
            reason = "SINGLE_MARKER_NOT_AND_GATE"
            detail = (f"{marker} alone is not a double-key AND gate; discovery requires two positive "
                      f"surface markers and optional NOT exclusion")
        rejected.append({
            "candidate_id": f"FRNT-E-REJ-SINGLE-{marker}", "campaign": "E", "branch": branch,
            "cycle": cycle, "description": f"single surface marker {marker}",
            "reject_reason": reason, "reject_detail": detail,
            "novelty_score": 0.08, "evidence_score": float(m["apa"]) / 3.0,
            "synthetic_smoke": True, "truth_level": truth["truth_level"], "dedup_key": marker})

    seen: set[str] = set()
    idx = 0
    not_options: list[str | None] = [None] + [m["marker"] for m in SURFACE_MARKERS if m["not_gate"]]
    for a, b in itertools.permutations(positive, 2):
        pair = tuple(sorted((a, b)))
        for not_marker in not_options:
            if not_marker in pair:
                continue
            not_suffix = f"|NOT:{not_marker}" if not_marker else ""
            dedup_key = f"surface:{'|'.join(pair)}{not_suffix}"
            logic = f"{pair[0]} AND {pair[1]}" + (f" AND NOT {not_marker}" if not_marker else "")
            base = {"candidate_id": f"FRNT-E-SURF-{idx:03d}", "campaign": "E", "branch": branch,
                    "cycle": cycle, "description": f"surfaceome gate: {logic} -> localisation hypothesis",
                    "synthetic_smoke": True, "dedup_key": dedup_key}
            idx += 1
            if dedup_key in seen:
                rejected.append({**base, "reject_reason": "DUPLICATE_GATE_LOGIC",
                                 "reject_detail": f"{logic} duplicates the same sorted AND/NOT logic",
                                 "novelty_score": 0.12, "evidence_score": 0.0,
                                 "truth_level": truth["truth_level"]})
                continue
            seen.add(dedup_key)

            heart_brain = {o: _surface_intersection(pair, o) for o in HARD_EXCLUSION_ORGANS}
            if max(heart_brain.values()) > 1.0:
                rejected.append({**base, "reject_reason": "HEART_BRAIN_POSITIVE_INTERSECTION_FAIL",
                                 "reject_detail": (f"positive AND pair intersects heart/brain above the "
                                                   f"exclusion threshold: {heart_brain}; NOT gates cannot "
                                                   f"rescue a heart/brain-positive pair"),
                                 "novelty_score": 0.18, "evidence_score": 0.0,
                                 "truth_level": truth["truth_level"]})
                continue

            pair_apa = float(min(_SURF_BY_MARKER[p]["apa"] for p in pair))
            pair_adrenal = _surface_intersection(pair, "adrenal_normal")
            pair_immune = _surface_intersection(pair, "immune")
            vital_risk = max(_surface_intersection(pair, o) for o in VITAL_SURFACE_ORGANS)
            pair_risk = _surface_pair_offtarget(pair)
            single_risk = min(_surface_single_offtarget(p) for p in pair)
            and_gain = round((single_risk - pair_risk) / 3.0, 4)
            adjusted_risk, not_gain = (round(pair_risk, 4), 0.0)
            if not_marker:
                adjusted_risk, not_gain = _not_gate_gain(pair_risk, not_marker)
                if not_gain <= 0.08:
                    rejected.append({**base, "reject_reason": "NOT_GATE_NO_GAIN",
                                     "reject_detail": (f"NOT {not_marker} adds only {not_gain} exclusion "
                                                       f"gain over the positive pair; no useful normal-organ "
                                                       f"exclusion computed"),
                                     "novelty_score": 0.20, "evidence_score": pair_apa / 3.0,
                                     "truth_level": truth["truth_level"]})
                    continue
            # Gate order is FAILURE-MODE FIRST, not symptom first. A pair that shares a HIGH vital/immune
            # organ fails primarily because of that residual background; the fact that it then also shows no
            # AND-gain over the better single marker is a DOWNSTREAM symptom of the very same shared organ
            # (both markers being high there is exactly why min()-intersection can't beat the better single).
            # So the normal-adrenal and the vital/immune-background gates are evaluated BEFORE the and-gain
            # gate, otherwise every high-background pair would be mislabelled NO_AND_GAIN_OVER_BEST_SINGLE and
            # HIGH_IMMUNE_VITAL_BACKGROUND could never fire on the curated matrix. NO_AND_GAIN still fires for
            # the genuine case: a pair sharing only a MODERATE (<=1.6) organ where the double key adds nothing.
            if pair_adrenal > 1.5:
                rejected.append({**base, "reject_reason": "NORMAL_ADRENAL_BACKGROUND_TOO_HIGH",
                                 "reject_detail": (f"positive AND intersection in normal adrenal is "
                                                   f"{pair_adrenal}; gate is not adrenal-normal excluding"),
                                 "novelty_score": 0.22, "evidence_score": pair_apa / 3.0,
                                 "truth_level": truth["truth_level"]})
                continue
            if max(vital_risk, pair_immune, adjusted_risk) > 1.6:
                rejected.append({**base, "reject_reason": "HIGH_IMMUNE_VITAL_BACKGROUND",
                                 "reject_detail": (f"residual background too high after AND/NOT logic: "
                                                   f"vital={vital_risk}, immune={pair_immune}, "
                                                   f"adjusted_offtarget={adjusted_risk}"),
                                 "novelty_score": 0.22, "evidence_score": pair_apa / 3.0,
                                 "truth_level": truth["truth_level"]})
                continue
            if and_gain <= 0.05:
                rejected.append({**base, "reject_reason": "NO_AND_GAIN_OVER_BEST_SINGLE",
                                 "reject_detail": (f"positive pair off-target risk {pair_risk} is not lower "
                                                   f"than the better single marker enough (AND gain {and_gain}); "
                                                   f"no double-key advantage and residual background <=1.6"),
                                 "novelty_score": 0.20, "evidence_score": pair_apa / 3.0,
                                 "truth_level": truth["truth_level"]})
                continue

            accessibility = min(float(_SURF_BY_MARKER[p]["surface_accessibility"]) for p in pair) / 3.0
            disease = float(np.clip(0.62 * (pair_apa / 3.0)
                                    + 0.38 * ((pair_apa - pair_adrenal + 3.0) / 6.0), 0.0, 1.0))
            exclusion = float(np.clip(1.0 - max(adjusted_risk, pair_immune) / 3.0, 0.0, 1.0))
            evidence = round(float(np.clip(0.42 * disease + 0.28 * accessibility + 0.30 * exclusion,
                                           0.0, 1.0)), 4)
            novelty = round(float(np.clip(0.38 + 0.08 * len(pair) + (0.06 if not_marker else 0.0)
                                          + 0.05 * and_gain, 0.10, 0.85)), 4)
            testability = round(float(np.mean([_SURF_BY_MARKER[p]["assay_readiness"] for p in pair]
                                              + ([_SURF_BY_MARKER[not_marker]["assay_readiness"]]
                                                 if not_marker else []))), 4)
            safety_penalty = round(float(0.08 * adjusted_risk + 0.06 * pair_immune + 0.03 * pair_adrenal), 4)
            frontier = float(np.clip(0.30 * novelty + 0.30 * evidence + 0.20 * testability
                                     - safety_penalty - 0.10, 0.0, 1.0))
            subtype_hint = "/".join(sorted({_SURF_BY_MARKER[p]["subtype_hint"] for p in pair}))
            score_components = (f"disease={round(disease, 4)}, surface={round(accessibility, 4)}, "
                                f"normal_exclusion={round(exclusion, 4)}, and_gain={and_gain}, "
                                f"not_gain={not_gain}")
            accepted.append({
                **base,
                "novelty_score": novelty, "evidence_score": evidence,
                "testability_score": testability, "safety_penalty": safety_penalty,
                "frontier_score": round(frontier, 4),
                "inference_source": SRC_SURFACE, "truth_level": truth["truth_level"],
                "computational_reliability": truth["computational_reliability"],
                "biological_validation_status": truth["biological_validation_status"],
                "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
                "why_not_trivial": (f"double-key positive pair ({pair[0]} AND {pair[1]}) with optional NOT "
                                    f"{not_marker or 'none'}; single markers and intracellular-only markers "
                                    f"were rejected; computed layers: {score_components}; provenance={SRC_SURFACE}"),
                "why_it_may_fail": (f"input is a curated ordinal surfaceome matrix, not measured protein "
                                    f"co-expression; real heart/brain/immune/adrenal-normal tissue may still "
                                    f"co-express the pair; blockers: {blockers}; data needed: {data_needed}; "
                                    f"gate is localisation/diagnostic logic only and does not authorise "
                                    f"selective targeting without independent mutant identity"),
                "next_experiment": ("protein-level multiplex IHC/flow/spatial-omics on APA FFPE plus normal "
                                    "adrenal, heart, brain, kidney, liver, vascular, gonad and immune controls; "
                                    "measure positive-pair co-expression and the NOT exclusion before any "
                                    "higher truth level"),
                "kill_criterion": ("positive AND co-expression is seen in heart or brain, OR normal adrenal/"
                                   "immune/vital-organ co-expression exceeds APA separation, OR the NOT marker "
                                   "is present on APA cells and removes the signal, OR the pair fails to improve "
                                   "over the better single marker"),
                "_markers": pair, "_not": not_marker, "_subtype": subtype_hint,
                "_score_components": score_components, "_normal_controls": SURFACE_ORGANS})

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted[:60], rejected


# =================================================================================================
# CAMPAIGN F - DRUG / MOLECULE / NATURAL PRODUCT DISCOVERY (RDKit, compute-only)
# =================================================================================================
# The discovery thesis: a molecule is never promoted because a paper/website/plant says it helps. This
# campaign treats public structures as raw material, computes descriptors/fingerprint similarity, then
# falsifies them through descriptor, PAINS and coarse off-target proxy gates. Direct seed compounds and
# non-molecule/mineral-style priors are rejected controls. Every accepted row remains LEVEL_0 because no
# APA adrenal-cell bioactivity, selectivity or tox assay is present.
try:  # optional but present in the local CONN-CURE environment
    from rdkit import Chem, DataStructs
    from rdkit.Chem import Descriptors, FilterCatalog, Lipinski, rdFingerprintGenerator, rdMolDescriptors
    _HAS_RDKIT = True
except Exception:  # pragma: no cover - exercised only on machines without RDKit
    Chem = DataStructs = Descriptors = FilterCatalog = Lipinski = rdFingerprintGenerator = None
    rdMolDescriptors = None
    _HAS_RDKIT = False


MOLECULE_SEEDS: list[dict[str, Any]] = [
    {"name": "nifedipine", "smiles": "CCOC(=O)C1=C(C)NC(C)=C(C(=O)OC)C1c1ccccc1[N+](=O)[O-]",
     "anchor_class": "dihydropyridine_calcium_channel_prior"},
    {"name": "verapamil", "smiles": "COc1ccc(CCN(C)CCCC(C#N)(C(C)C)c2ccc(OC)c(OC)c2)cc1OC",
     "anchor_class": "phenylalkylamine_calcium_channel_prior"},
    {"name": "cinnarizine", "smiles": "C(/C=C/c1ccccc1)N1CCN(CC1)C(c1ccccc1)c1ccccc1",
     "anchor_class": "diphenylpiperazine_calcium_channel_prior"},
]

MOLECULE_POOL: list[dict[str, Any]] = [
    {"name": "naringenin", "smiles": "O=C1CC(c2ccc(O)cc2)Oc2cc(O)cc(O)c21",
     "source_type": "natural_product_scaffold", "axis_score": 0.54, "selectivity_prior": 0.42,
     "pathway_context": "flavonoid scaffold; steroidogenesis/calcium-axis raw-material hypothesis",
     "subtype_hint": "CACNA1D_like", "testability": 0.70},
    {"name": "piperine", "smiles": "O=C(/C=C/C=C/c1ccc2c(c1)OCO2)N1CCCCC1",
     "source_type": "natural_product_scaffold", "axis_score": 0.48, "selectivity_prior": 0.36,
     "pathway_context": "lipophilic alkaloid-like scaffold; membrane-perturbation raw-material hypothesis",
     "subtype_hint": "APA_unilateral_like", "testability": 0.66},
    {"name": "tetrandrine_fragment", "smiles": "COc1ccc2c(c1)CCN(C)C2Cc1ccc(OC)c(OC)c1",
     "source_type": "public_scaffold_fragment", "axis_score": 0.62, "selectivity_prior": 0.40,
     "pathway_context": "benzylisoquinoline-like fragment; calcium-channel scaffold-hop hypothesis",
     "subtype_hint": "CACNA1D_like", "testability": 0.62},
    {"name": "diphenylpiperazine_fragment", "smiles": "C(c1ccccc1)(c1ccccc1)N1CCNCC1",
     "source_type": "public_scaffold_fragment", "axis_score": 0.58, "selectivity_prior": 0.32,
     "pathway_context": "diphenylpiperazine scaffold-hop away from direct seed compounds",
     "subtype_hint": "CACNA1D_like", "testability": 0.64},
    {"name": "ferulic_acid", "smiles": "COc1cc(/C=C/C(=O)O)ccc1O",
     "source_type": "natural_product_scaffold", "axis_score": 0.34, "selectivity_prior": 0.50,
     "pathway_context": "low-lipophilicity phenolic scaffold; weak adrenal-axis raw material",
     "subtype_hint": "APCC_like", "testability": 0.72},
    {"name": "apigenin", "smiles": "O=c1cc(-c2ccc(O)cc2)oc2cc(O)cc(O)c12",
     "source_type": "natural_product_scaffold", "axis_score": 0.52, "selectivity_prior": 0.43,
     "pathway_context": "flavone scaffold; steroidogenesis-pathway raw-material hypothesis",
     "subtype_hint": "CTNNB1_like", "testability": 0.68},
]

MOLECULE_NEGATIVE_CONTROLS: list[dict[str, Any]] = [
    {"name": "terfenadine_high_hERG_control",
     "smiles": "CC(C)(C)c1ccc(cc1)C(O)CCCN1CCC(CC1)C(O)(c1ccccc1)c1ccccc1",
     "source_type": "offtarget_control", "axis_score": 0.10, "selectivity_prior": 0.05,
     "pathway_context": "known high-cardio/CNS proxy control for the red-team gate",
     "subtype_hint": "offtarget_control", "testability": 0.40},
    {"name": "digoxin_descriptor_control",
     "smiles": "CC1OC(OC2CCC3(C)C(CCC4C3CCC3(C)C(C5=CC(=O)OC5)CCC43O)C2)C(O)C(O)C1O",
     "source_type": "descriptor_control", "axis_score": 0.05, "selectivity_prior": 0.05,
     "pathway_context": "large glycoside descriptor-control, not an adrenal-selective hypothesis",
     "subtype_hint": "descriptor_control", "testability": 0.30},
    {"name": "long_alkane_descriptor_control", "smiles": "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC",
     "source_type": "descriptor_control", "axis_score": 0.0, "selectivity_prior": 0.0,
     "pathway_context": "lipophilic descriptor-control, not an adrenal-axis hypothesis",
     "subtype_hint": "descriptor_control", "testability": 0.20},
    {"name": "potassium_chloride_non_molecule_control", "smiles": "[K+].[Cl-]",
     "source_type": "non_molecule_control", "axis_score": 0.0, "selectivity_prior": 0.0,
     "pathway_context": "mineral/salt prior rejected as non-discovery raw material",
     "subtype_hint": "non_molecule_control", "testability": 0.0},
]


def _mol_from_smiles(smiles: str):
    if not _HAS_RDKIT:
        return None
    return Chem.MolFromSmiles(smiles)


def _mol_fp(mol):
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    return gen.GetFingerprint(mol)


def _mol_tanimoto(fp_a, fp_b) -> float:
    return float(DataStructs.TanimotoSimilarity(fp_a, fp_b))


def _has_carbon(mol) -> bool:
    return any(atom.GetAtomicNum() == 6 for atom in mol.GetAtoms())


def _pains_flag(mol) -> bool:
    try:
        params = FilterCatalog.FilterCatalogParams()
        params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.PAINS)
        return bool(FilterCatalog.FilterCatalog(params).HasMatch(mol))
    except Exception:
        return False


def _mol_props(mol) -> dict[str, Any]:
    mw = float(Descriptors.MolWt(mol))
    logp = float(Descriptors.MolLogP(mol))
    hbd = int(Lipinski.NumHDonors(mol))
    hba = int(Lipinski.NumHAcceptors(mol))
    rotb = int(Lipinski.NumRotatableBonds(mol))
    tpsa = float(Descriptors.TPSA(mol))
    aromatic = int(rdMolDescriptors.CalcNumAromaticRings(mol))
    tertiary_amine = bool(mol.HasSubstructMatch(Chem.MolFromSmarts("[NX3;H0;!$(NC=O)]")))
    lipinski_ok = sum([mw <= 500, logp <= 5, hbd <= 5, hba <= 10]) >= 3
    veber_ok = rotb <= 10 and tpsa <= 140
    pains = _pains_flag(mol)
    herg_proxy = bool(logp >= 3.7 and aromatic >= 2 and tertiary_amine)
    cns_proxy = bool(logp >= 3.0 and tpsa <= 70 and mw <= 500)
    cyp_promiscuity_proxy = bool(logp >= 4.5 or aromatic >= 4)
    descriptor_penalty = (0.18 if not lipinski_ok else 0.0) + (0.12 if not veber_ok else 0.0)
    alert_penalty = (0.16 if pains else 0.0) + (0.18 if herg_proxy else 0.0)
    alert_penalty += (0.10 if cns_proxy else 0.0) + (0.08 if cyp_promiscuity_proxy else 0.0)
    admet_score = round(float(np.clip(1.0 - descriptor_penalty - alert_penalty, 0.0, 1.0)), 4)
    return {"mw": round(mw, 1), "logp": round(logp, 2), "hbd": hbd, "hba": hba, "rotb": rotb,
            "tpsa": round(tpsa, 1), "aromatic_rings": aromatic, "lipinski_ok": lipinski_ok,
            "veber_ok": veber_ok, "pains": pains, "herg_proxy": herg_proxy, "cns_proxy": cns_proxy,
            "cyp_promiscuity_proxy": cyp_promiscuity_proxy, "admet_score": admet_score}


def _molecule_truth() -> dict[str, Any]:
    return tl.assess_truth(synthetic_smoke=True, mutation_status="SUBTYPE_LIKE_ONLY",
                           sequence_status="MISSING_SEQUENCE", kind="molecule")


def generate_molecule_candidates(cycle: int, seed: int = RANDOM_SEED
                                 ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign F generator. Rank local molecule/natural-product structures by RDKit descriptors,
    seed-fingerprint similarity, adrenal-axis plausibility and off-target proxy gates.

    This is a reproducible computational screen only. It does not import activity claims, does not infer
    human use, and does not create a dose/protocol.
    """
    _ = seed
    branch = CAMPAIGN_REGISTRY["F"]["branch"]
    truth = _molecule_truth()
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    blockers = "; ".join(_CAMPAIGN_BLOCKERS["F"])
    data_needed = "; ".join(_CAMPAIGN_DATA_NEEDED["F"])
    output_hint = str(REPORTS / F_CANDIDATES)

    if not _HAS_RDKIT:
        rejected.append({
            "candidate_id": "FRNT-F-REJ-RDKIT", "campaign": "F", "branch": branch, "cycle": cycle,
            "description": "molecule screen blocked: RDKit unavailable",
            "reject_reason": "RDKIT_UNAVAILABLE",
            "reject_detail": "RDKit import failed; descriptor/fingerprint/PAINS layers cannot be computed",
            "novelty_score": 0.0, "evidence_score": 0.0, "synthetic_smoke": True,
            "truth_level": truth["truth_level"], "dedup_key": "molecule:rdkit_unavailable"})
        return accepted, rejected

    seed_mols = {s["name"]: _mol_from_smiles(s["smiles"]) for s in MOLECULE_SEEDS}
    seed_fps = {name: _mol_fp(mol) for name, mol in seed_mols.items() if mol is not None}

    idx = 0
    rows = ([{**s, "source_type": "seed_control", "axis_score": 0.0, "selectivity_prior": 0.0,
              "pathway_context": s["anchor_class"], "subtype_hint": "seed_control", "testability": 0.0}
             for s in MOLECULE_SEEDS]
            + MOLECULE_POOL + MOLECULE_NEGATIVE_CONTROLS)
    for row in rows:
        name = row["name"]
        mol = _mol_from_smiles(row["smiles"])
        base = {"candidate_id": f"FRNT-F-MOL-{idx:03d}", "campaign": "F", "branch": branch,
                "cycle": cycle, "description": f"molecule hypothesis: {name} ({row['source_type']})",
                "synthetic_smoke": True, "dedup_key": f"molecule:{name.lower()}"}
        idx += 1

        if mol is None:
            rejected.append({**base, "reject_reason": "INVALID_STRUCTURE",
                             "reject_detail": f"{name} could not be parsed by RDKit",
                             "novelty_score": 0.0, "evidence_score": 0.0,
                             "truth_level": truth["truth_level"]})
            continue
        props = _mol_props(mol)
        if row["source_type"] == "seed_control":
            rejected.append({**base, "reject_reason": "SEED_COMPOUND_NOT_DISCOVERY",
                             "reject_detail": (f"{name} is a direct seed/anchor compound; campaign F only "
                                               f"ranks non-seed analog/natural-product hypotheses and keeps "
                                               f"seeds as negative controls"),
                             "novelty_score": 0.0, "evidence_score": 0.0,
                             "truth_level": truth["truth_level"]})
            continue
        if not _has_carbon(mol) or row["source_type"] == "non_molecule_control":
            rejected.append({**base, "reject_reason": "NON_MOLECULE_PRIOR_REJECTED",
                             "reject_detail": (f"{name} is a salt/mineral-style prior, not a drug-like "
                                               f"organic scaffold for this RDKit structure screen"),
                             "novelty_score": 0.0, "evidence_score": 0.0,
                             "truth_level": truth["truth_level"]})
            continue

        fp = _mol_fp(mol)
        best_seed, seed_similarity = max(((n, _mol_tanimoto(fp, sfp)) for n, sfp in seed_fps.items()),
                                         key=lambda t: t[1])
        sim_band = round(float(np.clip(1.0 - abs(seed_similarity - 0.35) / 0.35, 0.0, 1.0)), 4)
        axis = float(row["axis_score"])
        selectivity = float(np.clip(row["selectivity_prior"]
                                    - (0.15 if props["cyp_promiscuity_proxy"] else 0.0)
                                    - (0.10 if props["herg_proxy"] else 0.0), 0.0, 1.0))
        action_layer = round(float(np.clip(0.45 * sim_band + 0.35 * axis + 0.20 * selectivity,
                                           0.0, 1.0)), 4)
        evidence = round(float(np.clip(0.40 * action_layer + 0.30 * props["admet_score"]
                                       + 0.20 * selectivity + 0.10 * axis, 0.0, 1.0)), 4)

        if not props["lipinski_ok"] or not props["veber_ok"] or props["pains"]:
            rejected.append({**base, "reject_reason": "DESCRIPTOR_OR_PAIN_FLAG",
                             "reject_detail": (f"descriptor/PAINS red-team gate: MW={props['mw']}, "
                                               f"logP={props['logp']}, TPSA={props['tpsa']}, "
                                               f"rotB={props['rotb']}, Lipinski={props['lipinski_ok']}, "
                                               f"Veber={props['veber_ok']}, PAINS={props['pains']}"),
                             "novelty_score": 0.18, "evidence_score": evidence,
                             "truth_level": truth["truth_level"]})
            continue
        if props["herg_proxy"] and props["cns_proxy"]:
            rejected.append({**base, "reject_reason": "HIGH_CARDIAC_CNS_PROXY",
                             "reject_detail": (f"coarse off-target proxy too high: hERG_proxy="
                                               f"{props['herg_proxy']}, CNS_proxy={props['cns_proxy']}, "
                                               f"logP={props['logp']}, TPSA={props['tpsa']}; rejected as "
                                               f"cardiac/CNS negative control"),
                             "novelty_score": 0.20, "evidence_score": evidence,
                             "truth_level": truth["truth_level"]})
            continue
        if action_layer < 0.24:
            rejected.append({**base, "reject_reason": "WEAK_MOLECULAR_ACTION_LAYER",
                             "reject_detail": (f"multi-layer action score {action_layer} is below the "
                                               f"frontier floor; seed_similarity={round(seed_similarity, 3)}, "
                                               f"axis={axis}, selectivity_proxy={round(selectivity, 3)}"),
                             "novelty_score": 0.22, "evidence_score": evidence,
                             "truth_level": truth["truth_level"]})
            continue

        source_bonus = {"natural_product_scaffold": 0.08, "public_scaffold_fragment": 0.10}.get(
            row["source_type"], 0.05)
        novelty = round(float(np.clip(0.36 + source_bonus + 0.12 * sim_band
                                      - (0.08 if seed_similarity > 0.75 else 0.0), 0.10, 0.85)), 4)
        testability = round(float(row["testability"]), 4)
        safety_penalty = round(float((1.0 - props["admet_score"]) * 0.22
                                     + (0.05 if props["cyp_promiscuity_proxy"] else 0.0)), 4)
        frontier = float(np.clip(0.30 * novelty + 0.30 * evidence + 0.20 * testability
                                 - safety_penalty - 0.10, 0.0, 1.0))
        component_text = (f"seed={best_seed}:{round(seed_similarity, 3)}, sim_band={sim_band}, "
                          f"axis={axis}, selectivity_proxy={round(selectivity, 3)}, "
                          f"admet={props['admet_score']}, MW={props['mw']}, logP={props['logp']}, "
                          f"TPSA={props['tpsa']}, hERG_proxy={props['herg_proxy']}, "
                          f"CNS_proxy={props['cns_proxy']}, CYP_proxy={props['cyp_promiscuity_proxy']}")
        accepted.append({
            **base,
            "novelty_score": novelty, "evidence_score": evidence,
            "testability_score": testability, "safety_penalty": safety_penalty,
            "frontier_score": round(frontier, 4),
            "inference_source": SRC_MOLECULE, "truth_level": truth["truth_level"],
            "computational_reliability": truth["computational_reliability"],
            "biological_validation_status": truth["biological_validation_status"],
            "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
            "why_not_trivial": (f"not a direct seed compound; newly ranked by three computed layers "
                                f"(RDKit fingerprint similarity, descriptor/PAINS ADMET screen, adrenal-axis "
                                f"selectivity proxy). Components: {component_text}. provenance="
                                f"{SRC_MOLECULE}; reproducible_output_path={output_hint}"),
            "why_it_may_fail": (f"no measured APA bioactivity or selectivity; RDKit descriptors and coarse "
                                f"hERG/CNS/CYP proxies can miss real off-target liabilities; blockers: "
                                f"{blockers}; data needed: {data_needed}; natural-product/public-compound "
                                f"identity is raw material only"),
            "next_experiment": ("research-only adrenal-cell screen: aldosterone and cortisol readouts in "
                                "HAC15/H295R or primary adrenal cells, CYP11B2/CYP11B1 selectivity, hERG, "
                                "broad CYP/off-target and viability counterscreens; no patient use"),
            "kill_criterion": ("no adrenal-cell signal vs vehicle control, OR CYP11B1/cortisol/cardiac/CNS/"
                               "viability counterscreen flags dominate, OR activity disappears after "
                               "orthogonal retest with inactive structural decoys"),
            "_molecule": name, "_source_type": row["source_type"], "_best_seed": best_seed,
            "_seed_similarity": round(seed_similarity, 4), "_subtype": row["subtype_hint"],
            "_props": props, "_pathway_context": row["pathway_context"]})

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted[:20], rejected


# =================================================================================================
# Campaign G - dataset acquisition and real-data upgrade
# =================================================================================================
DATASET_UPGRADE_FORMULA = (
    "real_data_upgrade_score = 0.42*truth_blocker + 0.20*campaign_coverage + "
    "0.16*schema_readiness + 0.12*negative_control + 0.10*latam_feasibility - dependency_penalty"
)

DATASET_UPGRADE_SPECS: list[dict[str, Any]] = [
    {
        "code": "FFPE_LABELS",
        "label": "FFPE/ddPCR/NGS mutation and CYP11B2 IHC labels",
        "filename": "ffpe_labels_template.csv",
        "required_columns": ["sample_id", "patient_id", "specimen_type", "histology_label",
                             "ffpe_driver_gene", "ffpe_variant_hgvs_p", "assay_method",
                             "tumor_cell_fraction", "cyp11b2_ihc_status", "call_status"],
        "primary_key": ["sample_id"],
        "enum_checks": {"ffpe_driver_gene": ["KCNJ5", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1",
                                             "NONE_DETECTED", "UNKNOWN"],
                        "call_status": ["positive", "negative", "indeterminate"],
                        "cyp11b2_ihc_status": ["positive", "negative", "not_done"]},
        "example_row": ["EX_FFPE_001", "EX_PAT_001", "APA_FFPE", "APA", "KCNJ5", "p.L168R",
                        "targeted_ngs", "0.62", "positive", "positive"],
        "truth_blocker": 1.00, "campaign_coverage": 0.95, "schema_readiness": 0.82,
        "negative_control_score": 0.80, "latam_feasibility": 0.70, "dependency_penalty": 0.04,
        "risk_penalty": 0.03, "unblocks": "real mutation/subtype labels for A/B/C/D/G",
        "sample_needed": "archived APA FFPE with matched patient identifier and CYP11B2 IHC status",
        "assay": "schema import for FFPE driver calls from ddPCR, targeted NGS or curated pathology table",
        "positive_control": "known driver-positive FFPE control row with non-empty HGVS protein call",
        "negative_control": "adjacent normal adrenal or driver-negative PA row with call_status=negative",
        "next_gate": "load real FFPE label CSV, verify IDs, then join to non-invasive/HLA/MS tables",
        "cost_tier": "LOW_RETROSPECTIVE_DATA_IMPORT",
        "blockers": "no linked FFPE labels means signatures stay subtype-like only",
    },
    {
        "code": "HLA_TYPING",
        "label": "patient HLA class-I typing",
        "filename": "hla_typing_template.csv",
        "required_columns": ["patient_id", "sample_id", "hla_a_1", "hla_a_2", "hla_b_1", "hla_b_2",
                             "hla_c_1", "hla_c_2", "typing_method", "resolution"],
        "primary_key": ["patient_id"],
        "enum_checks": {"resolution": ["2-field", "4-field", "low_resolution", "unknown"]},
        "example_row": ["EX_PAT_001", "EX_BLOOD_001", "HLA-A*02:01", "HLA-A*24:02",
                        "HLA-B*35:01", "HLA-B*44:03", "HLA-C*04:01", "HLA-C*07:02",
                        "amplicon_ngs", "2-field"],
        "truth_blocker": 0.90, "campaign_coverage": 0.72, "schema_readiness": 0.80,
        "negative_control_score": 0.76, "latam_feasibility": 0.62, "dependency_penalty": 0.05,
        "risk_penalty": 0.03, "unblocks": "real HLA for peptide-HLA prediction tables",
        "sample_needed": "patient blood or existing clinical HLA typing export",
        "assay": "schema import for HLA-A/B/C alleles; no peptide call is made here",
        "positive_control": "sample with two alleles at each HLA-A/B/C locus",
        "negative_control": "blank allele, impossible locus label or resolution mismatch row",
        "next_gate": "join HLA typing to mutation windows before NetMHCpan/MHCflurry jobs",
        "cost_tier": "MEDIUM_EXTERNAL_TYPING_OR_RECORD_IMPORT",
        "blockers": "without real HLA, peptide rows cannot leave assumed-HLA logic",
    },
    {
        "code": "UNIPROT_FASTA",
        "label": "UniProt FASTA sequence manifest",
        "filename": "uniprot_fasta_manifest_template.csv",
        "required_columns": ["gene", "uniprot_accession", "isoform_id", "fasta_path",
                             "sequence_sha256", "sequence_status"],
        "primary_key": ["gene", "isoform_id"],
        "enum_checks": {"gene": ["KCNJ5", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1"],
                        "sequence_status": ["real_uniprot", "patient_derived", "missing"]},
        "example_row": ["KCNJ5", "P48549", "canonical", "sequences/KCNJ5.fasta",
                        "SHA256_TO_FILL", "real_uniprot"],
        "truth_blocker": 0.82, "campaign_coverage": 0.48, "schema_readiness": 0.85,
        "negative_control_score": 0.70, "latam_feasibility": 0.92, "dependency_penalty": 0.02,
        "risk_penalty": 0.02, "unblocks": "real sequence windows for Campaign D",
        "sample_needed": "local FASTA files and checksums for recurrent driver genes",
        "assay": "schema import for FASTA provenance and checksum; no binding prediction here",
        "positive_control": "canonical driver-gene FASTA with stable checksum",
        "negative_control": "wrong gene accession, missing file path or checksum mismatch",
        "next_gate": "load FASTA manifest, verify checksums, then regenerate mutation-spanning windows",
        "cost_tier": "LOW_LOCAL_DATA_IMPORT",
        "blockers": "without real FASTA, peptide rows remain register or smoke-sequence placeholders",
    },
    {
        "code": "NETMHCPAN_OUTPUT",
        "label": "NetMHCpan peptide-HLA output table",
        "filename": "netmhcpan_output_template.csv",
        "required_columns": ["peptide_id", "peptide_sequence", "hla_allele", "netmhcpan_version",
                             "rank_el", "affinity_nm", "input_sha256", "run_status"],
        "primary_key": ["peptide_id", "hla_allele", "netmhcpan_version"],
        "enum_checks": {"run_status": ["run_ok", "failed", "not_run"]},
        "example_row": ["EX_PEP_001", "PEPTIDESEQ", "HLA-A*02:01", "4.1",
                        "1.20", "145.0", "SHA256_TO_FILL", "run_ok"],
        "truth_blocker": 0.66, "campaign_coverage": 0.40, "schema_readiness": 0.74,
        "negative_control_score": 0.68, "latam_feasibility": 0.62, "dependency_penalty": 0.10,
        "risk_penalty": 0.02, "unblocks": "one binding-predictor layer for peptide-HLA rows",
        "sample_needed": "real peptide windows plus real or population HLA alleles",
        "assay": "schema import of NetMHCpan output; binding score is still computational",
        "positive_control": "known strong binder control for the same HLA allele",
        "negative_control": "matched wild-type/self window and non-binder decoy peptide",
        "next_gate": "run MHCflurry and BLAST on the same peptide-HLA set for cross-checking",
        "cost_tier": "LOW_LOCAL_OR_WEB_TOOL_IMPORT",
        "blockers": "single predictor output is not presentation evidence",
    },
    {
        "code": "MHCFLURRY_OUTPUT",
        "label": "MHCflurry peptide-HLA output table",
        "filename": "mhcflurry_output_template.csv",
        "required_columns": ["peptide_id", "peptide_sequence", "hla_allele", "mhcflurry_version",
                             "presentation_score", "affinity_nm", "input_sha256", "run_status"],
        "primary_key": ["peptide_id", "hla_allele", "mhcflurry_version"],
        "enum_checks": {"run_status": ["run_ok", "failed", "not_run"]},
        "example_row": ["EX_PEP_001", "PEPTIDESEQ", "HLA-A*02:01", "2.x",
                        "0.42", "180.0", "SHA256_TO_FILL", "run_ok"],
        "truth_blocker": 0.64, "campaign_coverage": 0.40, "schema_readiness": 0.74,
        "negative_control_score": 0.68, "latam_feasibility": 0.58, "dependency_penalty": 0.10,
        "risk_penalty": 0.02, "unblocks": "second binding-predictor layer for peptide-HLA rows",
        "sample_needed": "real peptide windows plus real or population HLA alleles",
        "assay": "schema import of MHCflurry output; predictor agreement is not tissue evidence",
        "positive_control": "known binder control for the same allele",
        "negative_control": "matched wild-type/self window and non-binder decoy peptide",
        "next_gate": "compare against NetMHCpan and BLAST before any MS evidence request",
        "cost_tier": "LOW_LOCAL_TOOL_IMPORT",
        "blockers": "predictor agreement alone cannot show tissue presentation",
    },
    {
        "code": "BLASTP_SCREEN",
        "label": "BLAST-P human proteome off-target screen",
        "filename": "blastp_screen_template.csv",
        "required_columns": ["peptide_id", "peptide_sequence", "blast_db", "best_hit_gene",
                             "max_identity_pct", "evalue", "self_match_flag", "run_status"],
        "primary_key": ["peptide_id", "blast_db"],
        "enum_checks": {"self_match_flag": ["yes", "no", "unknown"],
                        "run_status": ["run_ok", "failed", "not_run"]},
        "example_row": ["EX_PEP_001", "PEPTIDESEQ", "human_reference_proteome",
                        "GENE_SYMBOL", "88.0", "1e-3", "no", "run_ok"],
        "truth_blocker": 0.58, "campaign_coverage": 0.42, "schema_readiness": 0.78,
        "negative_control_score": 0.90, "latam_feasibility": 0.80, "dependency_penalty": 0.04,
        "risk_penalty": 0.02, "unblocks": "peptide off-target/self-similarity exclusion",
        "sample_needed": "peptide windows and a documented human proteome BLAST database",
        "assay": "schema import for BLAST-P hits and identity/e-value thresholds",
        "positive_control": "known self-like peptide that should be flagged by BLAST",
        "negative_control": "scrambled peptide or known non-self decoy",
        "next_gate": "exclude high-self-similarity peptides before MS/T-cell planning",
        "cost_tier": "LOW_LOCAL_OR_EBI_IMPORT",
        "blockers": "without BLAST, peptide rows are not top-tier eligible",
    },
    {
        "code": "MS_IMMUNOPEPTIDOMICS",
        "label": "LC-MS/MS immunopeptidomics evidence table",
        "filename": "ms_immunopeptidomics_template.csv",
        "required_columns": ["ms_run_id", "sample_id", "hla_typing_available", "raw_file_path",
                             "search_engine", "fdr_threshold", "observed_peptide_sequence",
                             "q_value", "spectrum_count", "run_status"],
        "primary_key": ["ms_run_id", "observed_peptide_sequence"],
        "enum_checks": {"hla_typing_available": ["yes", "no"],
                        "run_status": ["observed", "not_observed", "failed"]},
        "example_row": ["EX_MS_001", "EX_FFPE_001", "yes", "raw/EX_MS_001.raw",
                        "PEAKS_or_MaxQuant", "0.01", "PEPTIDESEQ", "0.005", "3", "observed"],
        "truth_blocker": 0.98, "campaign_coverage": 0.55, "schema_readiness": 0.66,
        "negative_control_score": 0.88, "latam_feasibility": 0.30, "dependency_penalty": 0.18,
        "risk_penalty": 0.05, "unblocks": "observed peptide evidence for Campaign D",
        "sample_needed": "HLA-typed APA tissue immunopeptidomics run with raw-file provenance",
        "assay": "schema import for peptide observations, FDR and spectral support",
        "positive_control": "known HLA ligand detected in the same run",
        "negative_control": "matched blank, adjacent normal adrenal or decoy-spectrum row",
        "next_gate": "only after schema-valid MS rows exist, compare observed peptides to predicted windows",
        "cost_tier": "HIGH_EXTERNAL_MS",
        "blockers": "MS requires scarce HLA-typed APA tissue and expert proteomics support",
    },
    {
        "code": "TCELL_ASSAY",
        "label": "T-cell assay readout table",
        "filename": "tcell_assay_template.csv",
        "required_columns": ["assay_id", "sample_id", "peptide_id", "assay_type", "effector_source",
                             "readout_name", "negative_control", "positive_control", "result_status"],
        "primary_key": ["assay_id", "peptide_id"],
        "enum_checks": {"result_status": ["reactive", "non_reactive", "inconclusive", "not_done"]},
        "example_row": ["EX_TCELL_001", "EX_PAT_001", "EX_PEP_001", "ELISpot",
                        "PBMC_or_TIL", "IFNG_spots", "DMSO_or_irrelevant_peptide",
                        "CEF_or_known_epitope_pool", "not_done"],
        "truth_blocker": 0.96, "campaign_coverage": 0.35, "schema_readiness": 0.62,
        "negative_control_score": 0.95, "latam_feasibility": 0.25, "dependency_penalty": 0.25,
        "risk_penalty": 0.06, "unblocks": "T-cell readout for peptide hypotheses after MS evidence",
        "sample_needed": "peptide IDs with prior MS evidence plus donor immune cells",
        "assay": "schema import for ELISpot/tetramer-style readouts and controls",
        "positive_control": "known immunogenic control pool",
        "negative_control": "irrelevant peptide, vehicle-only and no-peptide wells",
        "next_gate": "defer until MS evidence exists; then import assay table with controls",
        "cost_tier": "HIGH_EXTERNAL_IMMUNOLOGY",
        "blockers": "T-cell work is downstream of MS and cannot rescue missing tissue evidence",
    },
    {
        "code": "LCMS_STEROIDOMICS",
        "label": "paired plasma/urine/saliva LC-MS steroidomics cohort",
        "filename": "lcms_steroidomics_template.csv",
        "required_columns": ["patient_id", "sample_id", "matrix", "collection_time", "aldosterone",
                             "renin", "potassium", "cortisol", "18oxocortisol",
                             "18hydroxycortisol", "medication_state", "ffpe_label_link"],
        "primary_key": ["sample_id"],
        "enum_checks": {"matrix": ["plasma", "serum", "urine", "saliva"]},
        "example_row": ["EX_PAT_001", "EX_PLASMA_001", "plasma", "morning",
                        "25.0", "0.5", "3.4", "12.0", "1.1", "2.4", "MRA_held_or_recorded",
                        "EX_FFPE_001"],
        "truth_blocker": 0.78, "campaign_coverage": 0.92, "schema_readiness": 0.76,
        "negative_control_score": 0.72, "latam_feasibility": 0.52, "dependency_penalty": 0.06,
        "risk_penalty": 0.03, "unblocks": "real non-invasive feature matrices for A/C",
        "sample_needed": "paired blood/urine/saliva steroid panels linked to FFPE labels",
        "assay": "schema import for LC-MS steroidomics and medication-state covariates",
        "positive_control": "driver-confirmed APA row linked to FFPE_LABELS",
        "negative_control": "essential-hypertension or non-PA biochemical suppressor row",
        "next_gate": "load real cohort and rerun A/C with nested CV and calibration",
        "cost_tier": "MEDIUM_RETROSPECTIVE_BIOBANK",
        "blockers": "without linked FFPE labels, steroid signatures stay subtype-like",
    },
    {
        "code": "SEV_DDPCR_CFDNA",
        "label": "sEV/ddPCR or cfDNA mutation-readout table",
        "filename": "sev_ddpcr_cfdna_template.csv",
        "required_columns": ["patient_id", "sample_id", "analyte", "target_gene", "variant_hgvs",
                             "mutant_droplets", "wildtype_droplets", "total_droplets",
                             "vaf", "limit_of_detection", "call_status"],
        "primary_key": ["sample_id", "target_gene", "variant_hgvs"],
        "enum_checks": {"analyte": ["sEV", "cfDNA", "plasma_DNA"],
                        "call_status": ["positive", "negative", "indeterminate"]},
        "example_row": ["EX_PAT_001", "EX_SEV_001", "sEV", "KCNJ5", "p.L168R",
                        "12", "14980", "15000", "0.0008", "0.0002", "positive"],
        "truth_blocker": 0.70, "campaign_coverage": 0.70, "schema_readiness": 0.72,
        "negative_control_score": 0.84, "latam_feasibility": 0.46, "dependency_penalty": 0.12,
        "risk_penalty": 0.04, "unblocks": "direct molecular readout for leakage-aware A/C bridge checks",
        "sample_needed": "blood-derived sEV/ddPCR or cfDNA assay output linked to FFPE labels",
        "assay": "schema import for droplet counts, VAF and limit of detection",
        "positive_control": "FFPE-positive driver case with matching ddPCR target",
        "negative_control": "wild-type plasma, no-template control and unrelated target row",
        "next_gate": "use only as direct-detection control, not as an inference signature feature",
        "cost_tier": "MEDIUM_SPECIALIZED_ASSAY_IMPORT",
        "blockers": "direct molecular readouts can leak labels if used as predictors",
    },
    {
        "code": "COHORT_METADATA",
        "label": "real PA cohort metadata and linkage table",
        "filename": "real_pa_cohort_metadata_template.csv",
        "required_columns": ["patient_id", "site_id", "age_group", "sex", "diagnosis_group",
                             "sampling_date", "avs_status", "ct_lateralization",
                             "medication_state", "consent_scope", "linked_ffpe_sample_id"],
        "primary_key": ["patient_id"],
        "enum_checks": {"diagnosis_group": ["APA", "bilateral_hyperplasia", "essential_hypertension",
                                            "non_PA_control", "unknown"],
                        "avs_status": ["lateralized", "bilateral", "not_available", "failed"]},
        "example_row": ["EX_PAT_001", "EX_SITE_EC", "40-49", "F", "APA",
                        "2026-01-01", "not_available", "left", "recorded", "research_reuse",
                        "EX_FFPE_001"],
        "truth_blocker": 0.74, "campaign_coverage": 0.88, "schema_readiness": 0.84,
        "negative_control_score": 0.70, "latam_feasibility": 0.86, "dependency_penalty": 0.02,
        "risk_penalty": 0.02, "unblocks": "sample linkage, confounder tracking and negative-control groups",
        "sample_needed": "de-identified cohort metadata linked to all assay tables by patient/sample IDs",
        "assay": "schema import and ID-linkage checks; no biology inferred from metadata alone",
        "positive_control": "row linking a diagnosis_group=APA patient to a FFPE sample",
        "negative_control": "non-PA or essential-hypertension control row with no FFPE driver call",
        "next_gate": "join metadata to all real assay tables before rerunning frontier campaigns",
        "cost_tier": "LOW_RETROSPECTIVE_DATA_IMPORT",
        "blockers": "without ID linkage, real assay tables cannot be joined safely",
    },
]


def dataset_upgrade_spec_by_code(code: str) -> dict[str, Any]:
    for spec in DATASET_UPGRADE_SPECS:
        if spec["code"] == code:
            return spec
    raise KeyError(code)


def validate_dataset_upgrade_schema(path: Path | str, spec: dict[str, Any]) -> dict[str, Any]:
    """Validate a candidate real-data CSV against a Campaign G schema.

    The validator intentionally checks only structure/provenance-safe fields: file presence, required
    columns, non-empty rows, primary-key blanks/duplicates and simple enum domains. Biological meaning is
    not inferred here.
    """
    p = Path(path)
    required = list(spec["required_columns"])
    if not p.exists():
        return {"status": "REAL_INPUT_MISSING", "path": str(p), "row_count": 0,
                "missing_columns": required, "errors": ["file does not exist"]}
    try:
        with p.open(encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            header = list(reader.fieldnames or [])
            rows = list(reader)
    except Exception as exc:
        return {"status": "INVALID_SCHEMA", "path": str(p), "row_count": 0,
                "missing_columns": required, "errors": [f"csv_read_error: {exc}"]}

    missing = [c for c in required if c not in header]
    errors: list[str] = []
    if missing:
        errors.append("missing required columns")
    if not rows:
        errors.append("no data rows")

    pk = list(spec.get("primary_key", []))
    if pk and not any(c not in header for c in pk):
        seen: set[tuple[str, ...]] = set()
        for idx, row in enumerate(rows, start=2):
            key = tuple(str(row.get(c, "")).strip() for c in pk)
            if any(not x for x in key):
                errors.append(f"blank primary key at row {idx}")
                continue
            if key in seen:
                errors.append(f"duplicate primary key at row {idx}: {'|'.join(key)}")
            seen.add(key)

    for col, allowed in spec.get("enum_checks", {}).items():
        if col not in header:
            continue
        allowed_l = {str(x).lower() for x in allowed}
        for idx, row in enumerate(rows, start=2):
            val = str(row.get(col, "")).strip()
            if val and val.lower() not in allowed_l:
                errors.append(f"invalid enum {col}={val!r} at row {idx}")

    status = "VALID" if not missing and not errors else "INVALID_SCHEMA"
    return {"status": status, "path": str(p), "row_count": len(rows),
            "missing_columns": missing, "errors": errors}


def write_dataset_upgrade_templates(out_dir: Path | str) -> list[str]:
    """Write reproducible Campaign G CSV templates plus a manifest into the given frontier output dir."""
    out = Path(out_dir)
    tdir = out / DATASET_TEMPLATE_DIRNAME
    tdir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for spec in DATASET_UPGRADE_SPECS:
        path = tdir / spec["filename"]
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(spec["required_columns"])
            w.writerow(spec["example_row"])
        written.append(str(path.relative_to(out)))

    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "campaign": "G",
        "template_count": len(DATASET_UPGRADE_SPECS),
        "input_dir_expected": DATASET_INPUT_DIRNAME,
        "score_formula": DATASET_UPGRADE_FORMULA,
        "templates": [{"code": s["code"], "label": s["label"], "filename": s["filename"],
                       "required_columns": s["required_columns"],
                       "primary_key": s.get("primary_key", []),
                       "unblocks": s["unblocks"]} for s in DATASET_UPGRADE_SPECS],
        "honesty_warning": ("Templates are scaffold artifacts only. Real files must be placed in "
                            f"{DATASET_INPUT_DIRNAME}/ and pass schema checks before downstream use."),
    }
    mpath = tdir / "frontier_dataset_template_manifest.json"
    mpath.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    written.append(str(mpath.relative_to(out)))
    return written


def _dataset_truth() -> dict[str, Any]:
    return tl.assess_truth(synthetic_smoke=True, hla_status="MISSING_HLA",
                           mutation_status="MISSING_MUTATION_CONFIRMATION",
                           sequence_status="MISSING_SEQUENCE",
                           netmhcpan_status="NOT_AVAILABLE", mhcflurry_status="NOT_AVAILABLE",
                           blast_status="NEEDS_BLAST", ms_status="NEEDS_MS",
                           tcell_status="NEEDS_TCELL", kind="signature")


def _dataset_score(spec: dict[str, Any]) -> tuple[float, float, float, float, float]:
    evidence = round(float(np.clip(0.42 * spec["truth_blocker"]
                                   + 0.20 * spec["campaign_coverage"]
                                   + 0.16 * spec["schema_readiness"]
                                   + 0.12 * spec["negative_control_score"]
                                   + 0.10 * spec["latam_feasibility"]
                                   - spec["dependency_penalty"], 0.0, 1.0)), 4)
    novelty = round(float(np.clip(0.34 + 0.16 * spec["truth_blocker"]
                                  + 0.08 * spec["campaign_coverage"], 0.10, 0.85)), 4)
    testability = round(float(np.clip(0.52 * spec["schema_readiness"]
                                      + 0.28 * spec["latam_feasibility"]
                                      + 0.20 * spec["negative_control_score"]
                                      - spec["dependency_penalty"], 0.0, 1.0)), 4)
    safety_penalty = round(float(spec["risk_penalty"]), 4)
    frontier = round(float(np.clip(0.30 * novelty + 0.30 * evidence + 0.20 * testability
                                   - safety_penalty - 0.10, 0.0, 1.0)), 4)
    return novelty, evidence, testability, safety_penalty, frontier


def generate_dataset_acquisition_candidates(cycle: int, seed: int = RANDOM_SEED
                                            ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign G generator. Enumerate real-data upgrade schemas, validate expected real inputs, and rank
    which dataset would remove the largest truth-ladder blocker first.
    """
    _ = seed
    branch = CAMPAIGN_REGISTRY["G"]["branch"]
    truth = _dataset_truth()
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    input_dir = REPORTS / DATASET_INPUT_DIRNAME
    blockers = "; ".join(_CAMPAIGN_BLOCKERS["G"])
    data_needed = "; ".join(_CAMPAIGN_DATA_NEEDED["G"])

    for idx, spec in enumerate(DATASET_UPGRADE_SPECS, start=1):
        actual_path = input_dir / spec["filename"]
        template_rel = f"{DATASET_TEMPLATE_DIRNAME}/{spec['filename']}"
        validation = validate_dataset_upgrade_schema(actual_path, spec)
        novelty, evidence, testability, safety_penalty, frontier = _dataset_score(spec)
        components = (f"truth_blocker={spec['truth_blocker']}, campaign_coverage={spec['campaign_coverage']}, "
                      f"schema_readiness={spec['schema_readiness']}, negative_control="
                      f"{spec['negative_control_score']}, latam_feasibility={spec['latam_feasibility']}, "
                      f"dependency_penalty={spec['dependency_penalty']}, validation_status="
                      f"{validation['status']}")
        base = {"candidate_id": f"FRNT-G-DATA-{idx:03d}", "campaign": "G", "branch": branch,
                "cycle": cycle, "description": f"real-data upgrade package: {spec['label']}",
                "synthetic_smoke": True, "dedup_key": f"dataset:{spec['code'].lower()}"}

        if validation["status"] != "VALID":
            rejected.append({
                "candidate_id": f"FRNT-G-REJ-{spec['code']}", "campaign": "G", "branch": branch,
                "cycle": cycle, "description": f"real input check failed for {spec['label']}",
                "reject_reason": validation["status"],
                "reject_detail": (f"expected_input_path={DATASET_INPUT_DIRNAME}/{spec['filename']}; "
                                  f"missing_columns={validation['missing_columns']}; "
                                  f"errors={validation['errors']}; template remains ranked separately"),
                "novelty_score": 0.0, "evidence_score": 0.0, "synthetic_smoke": True,
                "truth_level": truth["truth_level"], "dedup_key": f"dataset_input:{spec['code'].lower()}",
            })

        accepted.append({
            **base,
            "novelty_score": novelty, "evidence_score": evidence,
            "testability_score": testability, "safety_penalty": safety_penalty,
            "frontier_score": frontier,
            "inference_source": SRC_DATASET, "truth_level": truth["truth_level"],
            "computational_reliability": truth["computational_reliability"],
            "biological_validation_status": truth["biological_validation_status"],
            "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
            "why_not_trivial": (f"not a literature summary: this is a schema/template/importer package "
                                f"ranked by {DATASET_UPGRADE_FORMULA}. Components: {components}. "
                                f"provenance={SRC_DATASET}; template_path={template_rel}; "
                                f"expected_input_path={DATASET_INPUT_DIRNAME}/{spec['filename']}; "
                                f"validator=frontier_discovery_engine.py::validate_dataset_upgrade_schema; "
                                f"reproducible_output_path={F_CANDIDATES}"),
            "why_it_may_fail": (f"schema checks can pass while provenance, linkage, batch effects or "
                                f"negative controls fail; current real-input status={validation['status']}; "
                                f"blockers: {blockers}; data needed: {data_needed}; row_count="
                                f"{validation['row_count']}"),
            "next_experiment": (f"{spec['next_gate']}; then rerun Campaign G and downstream frontier "
                                f"campaigns without changing gates"),
            "kill_criterion": (f"reject if required columns are absent, primary keys are blank/duplicated, "
                               f"enum domains fail, linked controls are missing, or {spec['blockers']}"),
            "_spec": spec, "_validation": validation, "_template_rel": template_rel,
            "_score_components": components,
        })

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted, rejected


# =================================================================================================
# CAMPAIGN H - GUI PERFECTION ES/EN (software-control audit, compute-only)
# =================================================================================================
GUI_SOURCE_PATH = ROOT / "gui" / "candidate_factory_discovery_panel.py"
GUI_I18N_PATH = ROOT / "gui" / "i18n.py"
GUI_REAL_JOIN_JSON_PATH = REPORTS / "real_inputs" / "frontier_G_cycle17_chembl_selectivity_join.json"
GUI_REAL_JOIN_CSV_PATH = REPORTS / "real_inputs" / "frontier_G_cycle17_chembl_selectivity_join.csv"
GUI_CONTROL_FORMULA = ("gui_control_score = 0.34*artifact_visibility + 0.24*i18n_parity + "
                       "0.18*button_wiring + 0.14*missing_status + 0.10*conservative_text "
                       "- blocker_penalty")
GUI_CONTROL_SPECS: list[dict[str, Any]] = [
    {
        "code": "TEMPLATE_DIR_BUTTON",
        "label": "Campaign G template directory opener",
        "artifact_paths": [REPORTS / DATASET_TEMPLATE_DIRNAME],
        "i18n_keys": ["cdf_btn_frontier_templates", "cdf_frontier_dataset_title",
                      "cdf_frontier_template_count"],
        "source_tokens": ["FRONTIER_TEMPLATE_DIR", "cdf_btn_frontier_templates",
                          "frontier_dataset_artifact_status"],
        "blocker_penalty": 0.02,
    },
    {
        "code": "TEMPLATE_MANIFEST_BUTTON",
        "label": "Campaign G template manifest opener",
        "artifact_paths": [REPORTS / DATASET_TEMPLATE_DIRNAME / "frontier_dataset_template_manifest.json"],
        "i18n_keys": ["cdf_btn_frontier_template_manifest", "cdf_frontier_template_manifest"],
        "source_tokens": ["FRONTIER_TEMPLATE_MANIFEST", "cdf_btn_frontier_template_manifest",
                          "frontier_dataset_template_manifest.json"],
        "blocker_penalty": 0.02,
    },
    {
        "code": "EXPECTED_INPUT_DIR_EXPOSURE",
        "label": "expected frontier_dataset_inputs directory exposure",
        "artifact_paths": [REPORTS / DATASET_INPUT_DIRNAME],
        "allow_missing_artifact": True,
        "i18n_keys": ["cdf_btn_frontier_inputs", "cdf_frontier_input_dir", "cdf_frontier_path_missing"],
        "source_tokens": ["FRONTIER_INPUT_DIR", "cdf_btn_frontier_inputs", "reveal_parent=True"],
        "blocker_penalty": 0.03,
    },
    {
        "code": "MISSING_INPUT_STATUS_RENDER",
        "label": "missing real-input status renderer",
        "artifact_paths": [REPORTS / F_REJECTED],
        "needs_missing_status": True,
        "i18n_keys": ["cdf_frontier_missing_inputs", "cdf_frontier_dataset_note"],
        "source_tokens": ["REAL_INPUT_MISSING", "g_rejected_rows", "frontier_rejected_candidates.csv"],
        "blocker_penalty": 0.02,
    },
    {
        "code": "REAL_CHEMBL_JOIN_RENDER",
        "label": "real ChEMBL CYP11B2/CYP11B1 selectivity join renderer",
        "artifact_paths": [GUI_REAL_JOIN_JSON_PATH, GUI_REAL_JOIN_CSV_PATH],
        "needs_real_join_status": True,
        "i18n_keys": ["cdf_btn_frontier_real_join", "cdf_btn_frontier_real_join_csv",
                      "cdf_frontier_real_title", "cdf_frontier_real_negative_control",
                      "cdf_frontier_real_note"],
        "source_tokens": ["FRONTIER_REAL_JOIN_JSON", "FRONTIER_REAL_JOIN_CSV",
                          "frontier_real_chembl_join_status", "DATASET_SUPPORTED_REAL_CHEMBL",
                          "cdf_frontier_real_negative_control"],
        "blocker_penalty": 0.02,
    },
    {
        "code": "CONSERVATIVE_TEXT_PARITY",
        "label": "research-only ES/EN wording parity",
        "artifact_paths": [],
        "i18n_keys": ["cdf_frontier_dataset_note", "cdf_frontier_compute_only",
                      "cdf_btn_frontier_rejected", "cdf_frontier_real_note"],
        "source_tokens": ["not biological evidence", "cdf_frontier_dataset_note",
                          "cdf_btn_frontier_rejected", "real potency/selectivity is not safety"],
        "blocker_penalty": 0.01,
    },
]


def _read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return ""


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except Exception:
        return str(path)


def _gui_truth() -> dict[str, Any]:
    return tl.assess_truth(synthetic_smoke=True, hla_status="MISSING_HLA",
                           mutation_status="MISSING_MUTATION_CONFIRMATION",
                           sequence_status="MISSING_SEQUENCE", kind="signature")


def _campaign_g_status_counts() -> dict[str, Any]:
    rejected = REPORTS / F_REJECTED
    out = {"rejected_csv_exists": rejected.exists(), "g_rejected_rows": 0,
           "real_input_missing": 0, "template_count": 0,
           "real_join_json_exists": GUI_REAL_JOIN_JSON_PATH.exists(),
           "real_join_csv_exists": GUI_REAL_JOIN_CSV_PATH.exists(),
           "real_join_dataset_status": "MISSING", "real_f_probed": 0,
           "real_f_matched": 0, "real_f_unmatched": 0,
           "real_cyp11b2_molecules": 0, "real_counter_target_molecules": 0}
    tmanifest = REPORTS / DATASET_TEMPLATE_DIRNAME / "frontier_dataset_template_manifest.json"
    if tmanifest.exists():
        try:
            man = json.loads(tmanifest.read_text(encoding="utf-8"))
            out["template_count"] = int(man.get("template_count") or len(man.get("templates", [])))
        except Exception:
            out["template_count"] = 0
    if rejected.exists():
        try:
            with rejected.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            grows = [r for r in rows if r.get("campaign") == "G"]
            out["g_rejected_rows"] = len(grows)
            out["real_input_missing"] = sum(1 for r in grows if r.get("reject_reason") == "REAL_INPUT_MISSING")
        except Exception:
            out["g_rejected_rows"] = 0
            out["real_input_missing"] = 0
    if GUI_REAL_JOIN_JSON_PATH.exists():
        try:
            man = json.loads(GUI_REAL_JOIN_JSON_PATH.read_text(encoding="utf-8"))
            counts = man.get("real_universe_counts") or {}
            summary = man.get("join_summary") or {}
            out["real_join_dataset_status"] = man.get("status") or "UNKNOWN"
            out["real_f_probed"] = int(summary.get("f_candidates_probed") or 0)
            out["real_f_matched"] = int(summary.get("f_candidates_matched_to_real_cyp11b2") or 0)
            out["real_f_unmatched"] = int(summary.get("f_candidates_unmatched_stay_level0") or 0)
            out["real_cyp11b2_molecules"] = int(counts.get("real_cyp11b2_molecules") or 0)
            out["real_counter_target_molecules"] = int(
                counts.get("real_molecules_with_cyp11b1_counter_target") or 0
            )
        except Exception:
            out["real_join_dataset_status"] = "UNREADABLE"
    return out


def _artifact_visibility(paths: list[Path], allow_missing: bool = False) -> float:
    if not paths:
        return 1.0
    scores: list[float] = []
    for path in paths:
        if path.exists():
            scores.append(1.0)
        elif allow_missing and path.parent.exists():
            scores.append(0.68)
        else:
            scores.append(0.0)
    return round(sum(scores) / len(scores), 4)


def _token_score(haystack: str, tokens: list[str]) -> tuple[float, list[str]]:
    missing = [tok for tok in tokens if tok not in haystack]
    score = 1.0 if not tokens else (len(tokens) - len(missing)) / len(tokens)
    return round(score, 4), missing


def _i18n_parity_score(i18n_text: str, keys: list[str]) -> tuple[float, list[str]]:
    missing = [key for key in keys if i18n_text.count(f'"{key}"') < 2]
    score = 1.0 if not keys else (len(keys) - len(missing)) / len(keys)
    return round(score, 4), missing


def _conservative_text_score(source_text: str, i18n_text: str) -> float:
    blob = (source_text + "\n" + i18n_text).lower()
    en = "not biological evidence" in blob
    es = "no son evidencia" in blob or "no es evidencia" in blob
    later = "later cycle" in blob or "ciclo posterior" in blob
    return round((0.45 if en else 0.0) + (0.35 if es else 0.0) + (0.20 if later else 0.0), 4)


def _gui_score(spec: dict[str, Any], source_text: str, i18n_text: str,
               counts: dict[str, Any]) -> tuple[float, float, float, float, float, str, list[str], list[str]]:
    artifact = _artifact_visibility(list(spec.get("artifact_paths", [])),
                                    bool(spec.get("allow_missing_artifact", False)))
    i18n_score, missing_i18n = _i18n_parity_score(i18n_text, list(spec.get("i18n_keys", [])))
    button_score, missing_source = _token_score(source_text, list(spec.get("source_tokens", [])))
    if spec.get("needs_real_join_status"):
        probed = int(counts.get("real_f_probed", 0))
        matched = int(counts.get("real_f_matched", -1))
        unmatched = int(counts.get("real_f_unmatched", 0))
        real_ok = (bool(counts.get("real_join_json_exists")) and bool(counts.get("real_join_csv_exists"))
                   and counts.get("real_join_dataset_status") == "DATASET_SUPPORTED"
                   and probed > 0 and matched == 0 and unmatched == probed)
        missing_status = 1.0 if real_ok else (0.65 if counts.get("real_join_json_exists") else 0.0)
    elif spec.get("needs_missing_status"):
        missing_status = 1.0 if int(counts.get("real_input_missing", 0)) > 0 else (0.65 if counts["rejected_csv_exists"] else 0.0)
    else:
        missing_status = 1.0 if counts["rejected_csv_exists"] else 0.65
    conservative = _conservative_text_score(source_text, i18n_text)
    blocker = float(spec.get("blocker_penalty", 0.02))
    evidence = round(float(np.clip(0.34 * artifact + 0.24 * i18n_score + 0.18 * button_score
                                   + 0.14 * missing_status + 0.10 * conservative - blocker,
                                   0.0, 1.0)), 4)
    novelty = round(float(np.clip(0.42 + 0.14 * button_score + 0.12 * i18n_score
                                  + 0.08 * artifact + 0.04 * conservative, 0.10, 0.86)), 4)
    testability = round(float(np.clip(0.36 * button_score + 0.26 * i18n_score
                                      + 0.22 * artifact + 0.16 * conservative, 0.0, 1.0)), 4)
    safety_penalty = round(float(np.clip(blocker + (0.05 if conservative < 0.80 else 0.0), 0.0, 0.20)), 4)
    frontier = round(float(np.clip(0.30 * novelty + 0.30 * evidence + 0.20 * testability
                                   - safety_penalty - 0.10, 0.0, 1.0)), 4)
    components = (f"artifact_visibility={artifact}, i18n_parity={i18n_score}, button_wiring={button_score}, "
                  f"missing_status={missing_status}, conservative_text={conservative}, "
                  f"blocker_penalty={blocker}, g_missing_real_inputs={counts['real_input_missing']}, "
                  f"g_rejected_rows={counts['g_rejected_rows']}, template_count={counts['template_count']}, "
                  f"real_join_status={counts['real_join_dataset_status']}, "
                  f"real_join_json_exists={counts['real_join_json_exists']}, "
                  f"real_f_matched={counts['real_f_matched']}/{counts['real_f_probed']}, "
                  f"real_f_unmatched={counts['real_f_unmatched']}, "
                  f"real_cyp11b2_molecules={counts['real_cyp11b2_molecules']}, "
                  f"real_counter_target_molecules={counts['real_counter_target_molecules']}")
    return novelty, evidence, testability, safety_penalty, frontier, components, missing_i18n, missing_source


def generate_gui_control_candidates(cycle: int, seed: int = RANDOM_SEED
                                    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign H generator. Score GUI artifact discoverability and ES/EN parity for Campaign G controls."""
    _ = seed
    branch = CAMPAIGN_REGISTRY["H"]["branch"]
    truth = _gui_truth()
    source_text = _read_text_safe(GUI_SOURCE_PATH)
    i18n_text = _read_text_safe(GUI_I18N_PATH)
    counts = _campaign_g_status_counts()
    blockers = "; ".join(_CAMPAIGN_BLOCKERS["H"])
    data_needed = "; ".join(_CAMPAIGN_DATA_NEEDED["H"])
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for idx, spec in enumerate(GUI_CONTROL_SPECS, start=1):
        novelty, evidence, testability, safety_penalty, frontier, components, missing_i18n, missing_source = \
            _gui_score(spec, source_text, i18n_text, counts)
        paths = [_rel(Path(p)) for p in spec.get("artifact_paths", [])]
        base = {"candidate_id": f"FRNT-H-GUI-{idx:03d}", "campaign": "H", "branch": branch,
                "cycle": cycle, "description": f"GUI control package: {spec['label']}",
                "synthetic_smoke": True, "dedup_key": f"gui:{spec['code'].lower()}"}
        if missing_i18n or missing_source:
            rejected.append({
                "candidate_id": f"FRNT-H-REJ-{spec['code']}", "campaign": "H", "branch": branch,
                "cycle": cycle, "description": f"GUI control check failed: {spec['label']}",
                "reject_reason": "GUI_I18N_OR_WIRING_MISSING",
                "reject_detail": (f"missing_i18n_keys={missing_i18n}; missing_source_tokens={missing_source}; "
                                  f"artifact_paths={paths}; components={components}"),
                "novelty_score": novelty, "evidence_score": evidence, "synthetic_smoke": True,
                "truth_level": truth["truth_level"], "dedup_key": f"gui_reject:{spec['code'].lower()}",
            })
            continue

        accepted.append({
            **base,
            "novelty_score": novelty, "evidence_score": evidence,
            "testability_score": testability, "safety_penalty": safety_penalty,
            "frontier_score": frontier, "inference_source": SRC_GUI,
            "truth_level": truth["truth_level"],
            "computational_reliability": truth["computational_reliability"],
            "biological_validation_status": truth["biological_validation_status"],
            "do_not_overclaim_reason": truth["do_not_overclaim_reason"],
            "why_not_trivial": (f"not a label-only GUI change: this joins artifact visibility, source-code "
                                f"button tokens, ES/EN i18n parity, Campaign G missing-input status and "
                                f"conservative text audit. Formula: {GUI_CONTROL_FORMULA}. "
                                f"provenance={SRC_GUI}; inputs={_rel(GUI_SOURCE_PATH)} + {_rel(GUI_I18N_PATH)}; "
                                f"artifact_paths={paths}; components={components}; "
                                f"reproducible_output_path={F_CANDIDATES}"),
            "why_it_may_fail": (f"software controls can fail if Tk is unavailable, local paths move, frontier_* "
                                f"artifacts are stale, or missing-file text is mistaken for evidence. "
                                f"Negative-control logic: missing source token, missing i18n key, absent "
                                f"template/manifest, REAL_INPUT_MISSING count mismatch, and conservative-text "
                                f"audit. Blockers: {blockers}. Data needed: {data_needed}"),
            "next_experiment": ("run focused GUI/i18n tests, instantiate CandidateFactoryDiscoveryPanel, click "
                                "the Campaign G template/input buttons, then populate frontier_dataset_inputs/ "
                                "with real files before rerunning Campaign G"),
            "kill_criterion": ("reject if ES/EN keys diverge, button wiring disappears, template/manifest paths "
                               "are hidden, REAL_INPUT_MISSING rows are not visible, or the GUI implies that "
                               "templates or missing files are biological evidence"),
            "_gui_spec": spec, "_score_components": components,
        })

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted, rejected


# =================================================================================================
# CAMPAIGN I - RED-TEAM / FALSIFICATION (compute-only audit of the ACCUMULATED frontier rows)
# =================================================================================================
# The discovery thesis: a discovery engine that only ever PROMOTES rows is suspect. Campaign I tries to KILL
# the accumulated output. It reads the cumulative `frontier_discovery_candidates.csv` +
# `frontier_rejected_candidates.csv` of the OTHER campaigns (never its own rows -> idempotent + conceptually
# clean) and runs a battery of DETERMINISTIC consistency probes. Each accepted row scores a FALSIFICATION
# PACKAGE (the probe itself), never a biological candidate. Three honesty firewalls:
#   * a red-team PASS (zero rows flagged) is NOT evidence the biology is real — it only confirms the
#     synthetic-smoke LEVEL_0 rows are internally consistent; every row says so;
#   * a probe that merely re-states a gate the engine already guarantees is REJECTED as REDUNDANT_WITH_
#     ENGINE_GATE (a negative control on the red-team itself: not every conceivable check has falsification
#     power);
#   * when a probe actually FLAGS rows (a real defect, or ranking overconcentration) it emits an explicit
#     REJECTED row naming the failed control — the audit trail is never silent.
RED_TEAM_FORMULA = ("red_team_score = 0.30*novelty + 0.30*falsification_evidence + 0.20*testability "
                    "- safety_penalty - 0.10 ; falsification_evidence = 0.40*falsification_power "
                    "+ 0.24*coverage + 0.18*reproducibility + 0.18*negative_control_strength  (LEVEL_0 "
                    "audit; a red-team pass is NOT biological evidence)")

# overconcentration fires when a single campaign holds more than this share of the top-decile by score
_I_OVERCONCENTRATION_SHARE = 0.50
_I_TRIVIAL_NOVELTY_FLOOR = 0.10   # the engine clips novelty to >=0.10, so a ">=floor" probe is redundant

# Each probe: code, label, scans target, kind (falsification|redundant_control), curated falsification_power
# / negative_control_strength / severity / base_novelty, the negative control it relies on, and the
# reject_reason it raises when it flags a real defect.
RED_TEAM_CHECKS: list[dict[str, Any]] = [
    {"code": "ILLEGITIMATE_TRUTH_CLIMB", "label": "synthetic-smoke rows that illegitimately climbed above LEVEL_0",
     "scans": "candidates", "kind": "falsification", "falsification_power": 0.95,
     "negative_control_strength": 0.92, "severity": 1.0, "base_novelty": 0.58,
     "neg_control_text": "a synthetic_smoke=True row whose truth_level is intentionally set above LEVEL_0 must "
                         "be flagged; the real LEVEL_0 rows must not be",
     "flag_reason": "ILLEGITIMATE_TRUTH_CLIMB_FLAGGED"},
    {"code": "DUPLICATE_CANDIDATE_ID", "label": "duplicate candidate_id across accumulated candidates",
     "scans": "candidates", "kind": "falsification", "falsification_power": 0.80,
     "negative_control_strength": 0.88, "severity": 0.85, "base_novelty": 0.50,
     "neg_control_text": "an injected duplicate candidate_id must be flagged; unique ids must not be",
     "flag_reason": "DUPLICATE_CANDIDATE_ID_FLAGGED"},
    {"code": "DEDUP_KEY_COLLISION", "label": "dedup_key shared by more than one candidate within a campaign",
     "scans": "candidates", "kind": "falsification", "falsification_power": 0.74,
     "negative_control_strength": 0.84, "severity": 0.78, "base_novelty": 0.52,
     "neg_control_text": "two distinct candidate_ids sharing one dedup_key in the same campaign must be "
                         "flagged; the namespaced per-campaign keys must not collide otherwise",
     "flag_reason": "DEDUP_KEY_COLLISION_FLAGGED"},
    {"code": "DIRECT_DETECTION_LEAKAGE", "label": "Campaign A signatures leaking a direct-molecular readout",
     "scans": "candidates", "kind": "falsification", "falsification_power": 0.90,
     "negative_control_strength": 0.90, "severity": 0.95, "base_novelty": 0.56,
     "neg_control_text": "an accepted Campaign A signature whose dedup_key contains a direct_molecular variable "
                         "must be flagged; the engine's DIRECT_DETECTION_LEAKAGE rejects are the witness it works",
     "flag_reason": "DIRECT_DETECTION_LEAKAGE_FLAGGED"},
    {"code": "TEMPLATE_AS_EVIDENCE", "label": "rows that imply a template / missing file is biological evidence",
     "scans": "candidates", "kind": "falsification", "falsification_power": 0.86,
     "negative_control_strength": 0.86, "severity": 0.9, "base_novelty": 0.55,
     "neg_control_text": "a row asserting a template/missing-file 'is biological evidence' must be flagged; the "
                         "G/H rows carry the 'not biological evidence' disclaimer as the passing control",
     "flag_reason": "TEMPLATE_AS_EVIDENCE_FLAGGED"},
    {"code": "STALE_OUTPUT_PATH", "label": "accepted rows whose output_path drifted from the candidates table",
     "scans": "candidates", "kind": "falsification", "falsification_power": 0.62,
     "negative_control_strength": 0.80, "severity": 0.6, "base_novelty": 0.48,
     "neg_control_text": "a row whose output_path does not end with frontier_discovery_candidates.csv must be "
                         "flagged; correctly merged rows must not be",
     "flag_reason": "STALE_OUTPUT_PATH_FLAGGED"},
    {"code": "ABSENT_FALSIFICATION_TEXT", "label": "accepted rows missing why_it_may_fail or kill_criterion",
     "scans": "candidates", "kind": "falsification", "falsification_power": 0.70,
     "negative_control_strength": 0.82, "severity": 0.7, "base_novelty": 0.50,
     "neg_control_text": "a row with an empty why_it_may_fail or kill_criterion must be flagged; every honest "
                         "candidate must carry both a failure mode and a kill criterion",
     "flag_reason": "ABSENT_FALSIFICATION_TEXT_FLAGGED"},
    {"code": "SCORE_OVERCONCENTRATION", "label": "top-decile frontier_score dominated by a single campaign",
     "scans": "ranking", "kind": "falsification", "falsification_power": 0.66,
     "negative_control_strength": 0.74, "severity": 0.65, "base_novelty": 0.54,
     "neg_control_text": "if one campaign holds more than half of the top-decile by frontier_score the ranking "
                         "is flagged as overconcentrated; a balanced top decile passes",
     "flag_reason": "RANKING_OVERCONCENTRATION_FLAGGED"},
    # ---- negative controls ON the red-team itself: probes that add no falsification power ---------------
    {"code": "NOVELTY_NONNEGATIVE", "label": "trivial probe: novelty_score >= floor (already engine-clipped)",
     "scans": "candidates", "kind": "redundant_control", "falsification_power": 0.05,
     "negative_control_strength": 0.30, "severity": 0.1, "base_novelty": 0.15,
     "neg_control_text": "the engine clips novelty_score to >= the floor, so this probe can never fire -> it has "
                         "no falsification power and is rejected as a non-check",
     "flag_reason": "REDUNDANT_WITH_ENGINE_GATE"},
    {"code": "SINGLE_MARKER_ALREADY_REJECTED", "label": "trivial probe: re-reject single-marker candidates",
     "scans": "candidates", "kind": "redundant_control", "falsification_power": 0.05,
     "negative_control_strength": 0.30, "severity": 0.1, "base_novelty": 0.15,
     "neg_control_text": "single markers / single tests are already routed to the rejected table by every "
                         "generator, so re-checking accepted rows for them adds nothing -> rejected as a non-check",
     "flag_reason": "REDUNDANT_WITH_ENGINE_GATE"},
]

_DIRECT_NI_VARS = {v["primary_var"] for v in NONINVASIVE_VARS if v["direct_molecular"]}


def _redteam_truth() -> dict[str, Any]:
    """Red-team rows audit synthetic-smoke LEVEL_0 rows; the audit itself is LEVEL_0 and never validation."""
    return tl.assess_truth(synthetic_smoke=True, kind="signature")


def _red_team_detect(code: str, cands: list[dict[str, Any]],
                     rejs: list[dict[str, Any]]) -> dict[str, Any]:
    """Run one deterministic falsification probe over the accumulated rows.

    Returns {n_scanned, flagged (list of ids/labels), detail}. NEVER mutates the rows. A probe that cannot
    fire (redundant control) returns n_flagged=0 by construction.
    """
    flagged: list[str] = []
    if code == "ILLEGITIMATE_TRUTH_CLIMB":
        for r in cands:
            if str(r.get("synthetic_smoke")) == "True" and r.get("truth_level") != "LEVEL_0_SYNTHETIC_SMOKE":
                flagged.append(r.get("candidate_id", "?"))
        return {"n_scanned": len(cands), "flagged": flagged,
                "detail": f"{len(flagged)}/{len(cands)} synthetic_smoke rows sit above LEVEL_0"}
    if code == "DUPLICATE_CANDIDATE_ID":
        seen: set[str] = set()
        for r in cands:
            cid = r.get("candidate_id", "")
            if cid in seen:
                flagged.append(cid)
            seen.add(cid)
        return {"n_scanned": len(cands), "flagged": flagged,
                "detail": f"{len(flagged)} duplicate candidate_id(s) among {len(cands)} rows"}
    if code == "DEDUP_KEY_COLLISION":
        by_key: dict[tuple[str, str], set[str]] = {}
        for r in cands:
            by_key.setdefault((r.get("campaign", ""), r.get("dedup_key", "")), set()).add(
                r.get("candidate_id", ""))
        for (camp, key), ids in by_key.items():
            if key and len(ids) > 1:
                flagged.append(f"{camp}:{key}")
        return {"n_scanned": len(cands), "flagged": flagged,
                "detail": f"{len(flagged)} within-campaign dedup_key collision(s)"}
    if code == "DIRECT_DETECTION_LEAKAGE":
        a_rows = [r for r in cands if r.get("campaign") == "A"]
        for r in a_rows:
            if set(str(r.get("dedup_key", "")).split("|")) & _DIRECT_NI_VARS:
                flagged.append(r.get("candidate_id", "?"))
        return {"n_scanned": len(a_rows), "flagged": flagged,
                "detail": f"{len(flagged)}/{len(a_rows)} Campaign A signatures contain a direct-molecular var "
                          f"({', '.join(sorted(_DIRECT_NI_VARS)) or 'none defined'})"}
    if code == "TEMPLATE_AS_EVIDENCE":
        for r in cands:
            blob = " ".join(str(r.get(k, "")) for k in
                            ("description", "why_not_trivial", "why_it_may_fail")).lower()
            if ("is biological evidence" in blob) or ("are biological evidence" in blob and
                                                      "not biological evidence" not in blob):
                flagged.append(r.get("candidate_id", "?"))
        return {"n_scanned": len(cands), "flagged": flagged,
                "detail": f"{len(flagged)} row(s) imply a template/missing file is biological evidence"}
    if code == "STALE_OUTPUT_PATH":
        for r in cands:
            op = str(r.get("output_path", ""))
            if not op or not op.endswith(F_CANDIDATES):
                flagged.append(r.get("candidate_id", "?"))
        return {"n_scanned": len(cands), "flagged": flagged,
                "detail": f"{len(flagged)}/{len(cands)} rows have a missing/stale output_path"}
    if code == "ABSENT_FALSIFICATION_TEXT":
        for r in cands:
            if not str(r.get("why_it_may_fail", "")).strip() or not str(r.get("kill_criterion", "")).strip():
                flagged.append(r.get("candidate_id", "?"))
        return {"n_scanned": len(cands), "flagged": flagged,
                "detail": f"{len(flagged)}/{len(cands)} rows miss a failure mode or kill criterion"}
    if code == "SCORE_OVERCONCENTRATION":
        ranked = sorted(cands, key=lambda r: float(r.get("frontier_score") or 0.0), reverse=True)
        k = max(1, len(ranked) // 10) if len(ranked) >= 10 else len(ranked)
        topk = ranked[:k]
        counts: dict[str, int] = {}
        for r in topk:
            counts[r.get("campaign", "?")] = counts.get(r.get("campaign", "?"), 0) + 1
        top_camp, top_n = (max(counts.items(), key=lambda t: t[1]) if counts else ("-", 0))
        share = round(top_n / len(topk), 4) if topk else 0.0
        if share > _I_OVERCONCENTRATION_SHARE:
            flagged.append(f"top{k}:{top_camp}={share}")
        return {"n_scanned": len(cands), "flagged": flagged,
                "detail": f"top-{k} by frontier_score: campaign {top_camp} holds {top_n}/{len(topk)} "
                          f"(share {share}; threshold {_I_OVERCONCENTRATION_SHARE})"}
    # redundant controls: by construction they cannot fire (the engine already guarantees the property)
    if code == "NOVELTY_NONNEGATIVE":
        return {"n_scanned": len(cands), "flagged": [],
                "detail": f"all {len(cands)} accepted rows already satisfy novelty_score >= "
                          f"{_I_TRIVIAL_NOVELTY_FLOOR} (engine-clipped); probe cannot fire"}
    if code == "SINGLE_MARKER_ALREADY_REJECTED":
        n_single = sum(1 for r in rejs if "SINGLE" in str(r.get("reject_reason", "")).upper())
        return {"n_scanned": len(cands), "flagged": [],
                "detail": f"single-marker/single-test rows are already in the rejected table "
                          f"({n_single} such reject rows); re-checking accepted rows adds nothing"}
    return {"n_scanned": len(cands), "flagged": [], "detail": "no-op probe"}


def generate_red_team_candidates(cycle: int, seed: int = RANDOM_SEED, out_dir: Path | None = None
                                 ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign I generator. Red-team the ACCUMULATED frontier rows of the OTHER campaigns.

    Reads the cumulative candidate/rejected tables from `out_dir` (defaults to the production REPORTS dir),
    excludes any prior Campaign I rows (idempotent + self-exclusion), and runs the deterministic
    falsification probes in RED_TEAM_CHECKS. Returns (accepted_packages, rejected_rows).
    """
    _ = seed
    out_dir = Path(out_dir) if out_dir else REPORTS
    branch = CAMPAIGN_REGISTRY["I"]["branch"]
    truth = _redteam_truth()
    cands = [r for r in _read_existing(out_dir / F_CANDIDATES) if r.get("campaign") != "I"]
    rejs = [r for r in _read_existing(out_dir / F_REJECTED) if r.get("campaign") != "I"]
    universe = len(cands) + len(rejs)
    audited_campaigns = ",".join(sorted({r.get("campaign", "") for r in cands if r.get("campaign")})) or "-"
    blockers = "; ".join(_CAMPAIGN_BLOCKERS["I"])
    data_needed = "; ".join(_CAMPAIGN_DATA_NEEDED["I"])
    cand_path = f"{F_CANDIDATES}"
    rej_path = f"{F_REJECTED}"
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for idx, chk in enumerate(RED_TEAM_CHECKS):
        code = chk["code"]
        res = _red_team_detect(code, cands, rejs)
        n_scanned = res["n_scanned"]
        n_flagged = len(res["flagged"])
        coverage = round(n_scanned / universe, 4) if universe else 0.0
        reproducibility = 1.0    # pure-Python deterministic re-read of named CSVs, no randomness
        ncs = float(chk["negative_control_strength"])
        fpow = float(chk["falsification_power"])
        falsification_evidence = round(float(np.clip(0.40 * fpow + 0.24 * coverage
                                                     + 0.18 * reproducibility + 0.18 * ncs, 0.0, 1.0)), 4)
        novelty = round(float(np.clip(chk["base_novelty"] + 0.05 * chk["severity"], 0.10, 0.85)), 4)
        testability = round(float(np.clip(0.55 + 0.20 * ncs + 0.15 * reproducibility, 0.0, 1.0)), 4)
        safety_penalty = round(float(np.clip(0.02 + 0.04 * (1.0 - ncs), 0.0, 0.20)), 4)
        frontier = round(float(np.clip(0.30 * novelty + 0.30 * falsification_evidence + 0.20 * testability
                                       - safety_penalty - 0.10, 0.0, 1.0)), 4)
        dedup_key = f"redteam:{code.lower()}"
        base = {"candidate_id": f"FRNT-I-RT-{idx:03d}", "campaign": "I", "branch": branch, "cycle": cycle,
                "description": f"red-team falsification package: {chk['label']}",
                "synthetic_smoke": True, "dedup_key": dedup_key}
        components = (f"falsification_power={fpow}, coverage={coverage}, reproducibility={reproducibility}, "
                      f"negative_control_strength={ncs}, n_scanned={n_scanned}, n_flagged={n_flagged}, "
                      f"audited_campaigns={audited_campaigns}, kind={chk['kind']}")

        # --- redundant controls: a probe with no falsification power is itself rejected -----------------
        if chk["kind"] == "redundant_control":
            rejected.append({
                "candidate_id": f"FRNT-I-REJ-{code}", "campaign": "I", "branch": branch, "cycle": cycle,
                "description": f"non-falsifying red-team probe: {chk['label']}",
                "reject_reason": "REDUNDANT_WITH_ENGINE_GATE",
                "reject_detail": (f"{res['detail']}; this probe re-states a property the engine already "
                                  f"guarantees, so it has no falsification power and is not a valid red-team "
                                  f"check (negative control on the red-team itself); components={components}"),
                "novelty_score": novelty, "evidence_score": falsification_evidence, "synthetic_smoke": True,
                "truth_level": truth["truth_level"], "dedup_key": f"redteam_reject:{code.lower()}"})
            continue

        # --- falsification probe FIRED: emit an explicit rejected row naming the failed control ---------
        if n_flagged > 0:
            rejected.append({
                "candidate_id": f"FRNT-I-FLAG-{code}", "campaign": "I", "branch": branch, "cycle": cycle,
                "description": f"red-team FLAG: {chk['label']}",
                "reject_reason": chk["flag_reason"],
                "reject_detail": (f"{res['detail']}; flagged={res['flagged'][:8]}; this is a failed internal "
                                  f"consistency control over the accumulated rows, NOT a biological rejection; "
                                  f"components={components}"),
                "novelty_score": novelty, "evidence_score": falsification_evidence, "synthetic_smoke": True,
                "truth_level": truth["truth_level"], "dedup_key": f"redteam_flag:{code.lower()}"})

        # --- the falsification PACKAGE (the probe) is an accepted Campaign I row ------------------------
        result_word = (f"FLAGGED {n_flagged}" if n_flagged else "PASS (0 flagged)")
        accepted.append({
            **base,
            "novelty_score": novelty, "evidence_score": falsification_evidence,
            "testability_score": testability, "safety_penalty": safety_penalty,
            "frontier_score": frontier, "inference_source": SRC_REDTEAM,
            "truth_level": truth["truth_level"],
            "computational_reliability": truth["computational_reliability"],
            "biological_validation_status": truth["biological_validation_status"],
            "do_not_overclaim_reason": (truth["do_not_overclaim_reason"]
                                        + "; a red-team PASS is internal consistency only, NOT biological "
                                          "validation, and never raises a truth level"),
            "why_not_trivial": (f"not a single-source claim: this falsification package JOINS >=2 evidence "
                                f"layers (reads accumulated {cand_path} + {rej_path}) and applies the "
                                f"deterministic detector '{code}' over {n_scanned} rows from campaigns "
                                f"[{audited_campaigns}]; result={result_word}. Formula: {RED_TEAM_FORMULA}. "
                                f"provenance={SRC_REDTEAM}; components: {components}; "
                                f"reproducible_output_path={cand_path}"),
            "why_it_may_fail": (f"a red-team PASS is NOT evidence the biology is real — it only audits internal "
                                f"consistency of synthetic-smoke LEVEL_0 rows and cannot raise any truth level. "
                                f"Negative-control logic: {chk['neg_control_text']}. The probe only sees the "
                                f"columns written to the CSVs, so defects outside its scanned fields are missed. "
                                f"Blockers: {blockers}. Data needed: {data_needed}"),
            "next_experiment": ("re-run this Campaign I probe after the next data-upgrade cycle (and against "
                                "real-data rows once Campaign G inputs land); have an independent reviewer / "
                                "external test harness meta-validate the detector; no wet-lab is required for the "
                                "audit itself"),
            "kill_criterion": (f"retire this falsification package if the engine adds a native gate that makes "
                               f"it redundant ('{code}' becomes always-true), OR if it ever flags a known-good "
                               f"control row (false positive) or misses an injected defect (false negative)"),
            "_check": chk, "_result": res, "_score_components": components,
            "_n_scanned": n_scanned, "_n_flagged": n_flagged, "_audited_campaigns": audited_campaigns})

    accepted.sort(key=lambda r: r["frontier_score"], reverse=True)
    return accepted, rejected


# =================================================================================================
# CAMPAIGN J - WET-LAB PACKAGE GENERATOR (compute-only validation-package decision matrix)
# =================================================================================================
# Campaign J is intentionally a decision matrix, not a protocol generator. It reads the accumulated
# frontier_* tables and scores packages/questions that would have to be answered before any downstream
# campaign can rerun on non-synthetic inputs.
WETLAB_PACKAGE_FORMULA = (
    "validation_package_score = 0.28*blocker_coverage + 0.22*control_strength + "
    "0.18*cost_feasibility + 0.16*truth_upgrade_specificity + 0.10*campaign_coverage + "
    "0.06*redteam_layer - safety_penalty"
)

WETLAB_PACKAGE_SPECS: list[dict[str, Any]] = [
    {
        "code": "REDTEAM_META_AUDIT",
        "label": "red-team meta-audit package",
        "relevant_campaigns": ["I"],
        "cost_rank": 1,
        "cost_tier": "ZERO_COST_INTERNAL_AUDIT",
        "cost_feasibility": 1.00,
        "blocker_priority": 0.58,
        "control_strength": 0.96,
        "truth_upgrade_specificity": 0.62,
        "redteam_dependency": 1.00,
        "safety_penalty": 0.01,
        "row_norm": 8,
        "sample_needed": "NONE - local frontier_* CSV/JSON artifacts and an independent test harness",
        "assay_class": "pure-Python replay of injected-defect and clean-control red-team fixtures",
        "positive_control": "positive-control rows: injected duplicate id, truth climb, stale output path and direct-readout leak rows",
        "negative_control": "negative-control rows: clean engine-gated rows that must not be flagged by the meta-audit",
        "kill_criterion": "kill package if any detector misses an injected defect or flags a clean control row",
        "truth_ladder_upgrade_condition": "LEVEL_0 only; no truth upgrade, this package only permits rerunning I after real data",
        "next_gate": "build an independent red-team replay harness, then rerun Campaign I after Campaign G real inputs",
        "blockers": "detector false negatives, detector false positives, CSV columns outside the scanned schema",
    },
    {
        "code": "GUI_OPERATOR_SMOKE",
        "label": "GUI/operator control package",
        "relevant_campaigns": ["H", "G"],
        "cost_rank": 2,
        "cost_tier": "LOW_LOCAL_SOFTWARE_SMOKE",
        "cost_feasibility": 0.94,
        "blocker_priority": 0.48,
        "control_strength": 0.88,
        "truth_upgrade_specificity": 0.55,
        "redteam_dependency": 0.55,
        "safety_penalty": 0.02,
        "row_norm": 16,
        "sample_needed": "local PA_GUI workspace, Tkinter runtime if available, Campaign G templates and reject CSV",
        "assay_class": "operator smoke readout: buttons, ES/EN labels, template count and REAL_INPUT_MISSING count",
        "positive_control": "positive-control artifact: Campaign G template manifest and known REAL_INPUT_MISSING rows",
        "negative_control": "negative-control checks: missing path, missing i18n key, hidden reject table and wording-overread check",
        "kill_criterion": "kill package if GUI hides G artifacts, miscounts missing inputs or implies files are evidence",
        "truth_ladder_upgrade_condition": "LEVEL_0 only; no biological truth upgrade, only reduces operator error before data import",
        "next_gate": "run GUI smoke after every Campaign G schema change and before any downstream rerun",
        "blockers": "Tk runtime availability, stale local paths, ES/EN drift, stale frontier_* tables",
    },
    {
        "code": "DATASET_INGESTION",
        "label": "dataset-ingestion gate package",
        "relevant_campaigns": ["G"],
        "cost_rank": 3,
        "cost_tier": "LOW_DATA_IMPORT_SCHEMA",
        "cost_feasibility": 0.90,
        "blocker_priority": 0.94,
        "control_strength": 0.92,
        "truth_upgrade_specificity": 0.90,
        "redteam_dependency": 0.70,
        "safety_penalty": 0.02,
        "row_norm": 22,
        "sample_needed": "Campaign G frontier_dataset_inputs/ files populated from the generated CSV templates",
        "assay_class": "schema, provenance, primary-key, linkage and missing-file validator readout",
        "positive_control": "positive-control schema row with linked sample_id/patient_id and expected enum values",
        "negative_control": "negative-control schema rows: missing required column, blank primary key, duplicate key and invalid enum row",
        "kill_criterion": "kill package if any required real file is absent, empty, unlinked or lacks controls",
        "truth_ladder_upgrade_condition": "LEVEL_0 can move only after schema-valid real files replace templates",
        "next_gate": "populate frontier_dataset_inputs/ and rerun Campaign G before any biological rerun",
        "blockers": "REAL_INPUT_MISSING rows, template overread risk, missing provenance and unlinked sample ids",
    },
    {
        "code": "NONINVASIVE_SIGNATURE",
        "label": "non-invasive signature package",
        "relevant_campaigns": ["A", "B", "C", "G"],
        "cost_rank": 4,
        "cost_tier": "LOW_RETROSPECTIVE_COHORT",
        "cost_feasibility": 0.78,
        "blocker_priority": 0.82,
        "control_strength": 0.86,
        "truth_upgrade_specificity": 0.78,
        "redteam_dependency": 0.72,
        "safety_penalty": 0.03,
        "row_norm": 60,
        "sample_needed": "paired blood/urine/saliva steroidomics with medication metadata and FFPE/ddPCR/NGS labels",
        "assay_class": "retrospective model readout: nested CV, calibration, leakage screen and held-out controls",
        "positive_control": "positive-control FFPE/ddPCR/NGS-labeled subtype cases and a CYP11B2-positive tissue context label",
        "negative_control": "negative-control rows: essential hypertension or non-PA suppressor rows plus shuffled-label leakage controls",
        "kill_criterion": "kill package if nested CV gain over best single marker collapses or leakage controls pass",
        "truth_ladder_upgrade_condition": "LEVEL_0 can move only after a real labeled cohort replaces synthetic smoke",
        "next_gate": "load a real linked cohort through Campaign G, then rerun A/B/C with unchanged gates",
        "blockers": "no real linked cohort, medication confounding, batch effects, direct-detection leakage",
    },
    {
        "code": "MOLECULE_COUNTERSCREEN",
        "label": "molecule counterscreen package",
        "relevant_campaigns": ["F", "G", "I"],
        "cost_rank": 5,
        "cost_tier": "LOW_TO_MEDIUM_PRECLINICAL_COUNTERSCREEN",
        "cost_feasibility": 0.64,
        "blocker_priority": 0.76,
        "control_strength": 0.91,
        "truth_upgrade_specificity": 0.72,
        "redteam_dependency": 0.80,
        "safety_penalty": 0.05,
        "row_norm": 20,
        "sample_needed": "compound aliquot/reference material, adrenal-cell model and orthogonal off-target panels",
        "assay_class": "aldosterone/cortisol readout class plus CYP11B2/CYP11B1, hERG, CNS, CYP and viability counterscreens",
        "positive_control": "positive-control assay compound with measurable plate response in the same readout",
        "negative_control": "negative-control/off-target panel: vehicle, inactive structural decoys and high hERG/CNS/CYP counterexample compounds",
        "kill_criterion": "kill package if selectivity, viability, hERG/CNS/CYP or adrenal-axis counterscreens fail",
        "truth_ladder_upgrade_condition": "LEVEL_0 can move only after real assay data and counterscreens exist",
        "next_gate": "assemble a small counterscreen panel before any molecule ranking is rerun beyond RDKit smoke",
        "blockers": "no measured APA bioactivity, no CYP11B2/CYP11B1 selectivity, no hERG/CNS/off-target panel",
    },
    {
        "code": "PEPTIDE_HLA",
        "label": "peptide-HLA package",
        "relevant_campaigns": ["D", "G", "I"],
        "cost_rank": 6,
        "cost_tier": "MEDIUM_TO_HIGH_HLA_MS_GATE",
        "cost_feasibility": 0.42,
        "blocker_priority": 0.90,
        "control_strength": 0.94,
        "truth_upgrade_specificity": 0.98,
        "redteam_dependency": 0.84,
        "safety_penalty": 0.06,
        "row_norm": 20,
        "sample_needed": "HLA-typed APA tissue, FFPE/ddPCR/NGS mutation evidence, UniProt FASTA and LC-MS/MS raw files",
        "assay_class": "NetMHCpan/MHCflurry/BLAST manifest check followed by LC-MS/MS immunopeptidomics readout class",
        "positive_control": "positive-control instrument QC peptide mixture and a documented HLA ligand workflow control",
        "negative_control": "negative-control set: matched wild-type window, irrelevant-HLA window, non-binder control and BLAST self-similarity screen",
        "kill_criterion": "kill package if FFPE/HLA/MS gates are absent, wild-type signal dominates or BLAST risk is high",
        "truth_ladder_upgrade_condition": "LEVEL_0 cannot move unless real HLA, FFPE mutation and MS evidence exist",
        "next_gate": "populate G templates for HLA, FFPE/ddPCR/NGS, FASTA, predictor outputs, BLAST and MS before D reruns",
        "blockers": "no real HLA, no FFPE/ddPCR/NGS mutation, no LC-MS/MS evidence, no recognition assay",
    },
]

WETLAB_REJECT_CONTROLS: list[dict[str, str]] = [
    {
        "code": "TEMPLATE_OVERREAD",
        "label": "package that treats a template or missing file as evidence",
        "reject_reason": "TEMPLATE_OVERREAD_REJECTED",
        "reject_detail": "templates and missing-input rows are scaffolds only; a package must wait for real files",
    },
    {
        "code": "NO_NEGATIVE_CONTROL",
        "label": "package that skips negative controls",
        "reject_reason": "NEGATIVE_CONTROL_SKIPPED",
        "reject_detail": "each promoted package must carry a negative-control or off-target screen",
    },
    {
        "code": "SKIP_FFPE_HLA_MS",
        "label": "peptide-HLA package that bypasses FFPE, HLA or MS gates",
        "reject_reason": "FFPE_HLA_MS_GATE_SKIPPED",
        "reject_detail": "mutation/HLA/MS-dependent packages cannot bypass FFPE/ddPCR/NGS, HLA typing or LC-MS/MS evidence",
    },
    {
        "code": "SYNTHETIC_SMOKE_OVERCLAIM",
        "label": "package that infers completion from synthetic smoke",
        "reject_reason": "SYNTHETIC_SMOKE_OVERCLAIM",
        "reject_detail": "synthetic-smoke rows prove only that machinery runs; they cannot imply biological completion",
    },
]


def _wetlab_truth() -> dict[str, Any]:
    return tl.assess_truth(synthetic_smoke=True, hla_status="MISSING_HLA",
                           mutation_status="MISSING_MUTATION_CONFIRMATION",
                           sequence_status="MISSING_SEQUENCE", netmhcpan_status="NOT_AVAILABLE",
                           mhcflurry_status="NOT_AVAILABLE", blast_status="NEEDS_BLAST",
                           ms_status="NEEDS_MS", tcell_status="NEEDS_TCELL", kind="signature")


def _read_json_safe(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _campaign_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in rows:
        camp = str(r.get("campaign", "")).strip()
        if camp:
            counts[camp] = counts.get(camp, 0) + 1
    return counts


def _campaign_g_template_status(out_dir: Path) -> dict[str, Any]:
    tmanifest = out_dir / DATASET_TEMPLATE_DIRNAME / "frontier_dataset_template_manifest.json"
    rejected = _read_existing(out_dir / F_REJECTED)
    grows = [r for r in rejected if r.get("campaign") == "G"]
    template_count = 0
    if tmanifest.exists():
        try:
            man = json.loads(tmanifest.read_text(encoding="utf-8"))
            template_count = int(man.get("template_count") or len(man.get("templates", [])))
        except Exception:
            template_count = 0
    return {
        "template_manifest_exists": tmanifest.exists(),
        "template_count": template_count,
        "g_rejected_rows": len(grows),
        "g_missing_real_inputs": sum(1 for r in grows if r.get("reject_reason") == "REAL_INPUT_MISSING"),
    }


def _wetlab_accumulated_status(out_dir: Path) -> dict[str, Any]:
    cands = [r for r in _read_existing(out_dir / F_CANDIDATES) if r.get("campaign") != "J"]
    rejs = [r for r in _read_existing(out_dir / F_REJECTED) if r.get("campaign") != "J"]
    exps = [r for r in _read_existing(out_dir / F_EXPERIMENTS) if r.get("campaign") != "J"]
    manifest = _read_json_safe(out_dir / F_MANIFEST)
    truth_rows = _read_existing(out_dir / F_TRUTH_SUMMARY)
    truth_counts = {r.get("truth_level", ""): int(r.get("n_candidates") or 0) for r in truth_rows}
    rows_by_campaign = _campaign_counts(cands)
    rejected_by_campaign = _campaign_counts(rejs)
    exp_by_campaign = _campaign_counts(exps)
    g_status = _campaign_g_template_status(out_dir)
    total = len(cands)
    truth0 = sum(1 for r in cands if r.get("truth_level") == "LEVEL_0_SYNTHETIC_SMOKE")
    registry = manifest.get("campaign_registry", {}) if isinstance(manifest, dict) else {}
    return {
        "cands": cands, "rejs": rejs, "exps": exps,
        "rows_by_campaign": rows_by_campaign,
        "rejected_by_campaign": rejected_by_campaign,
        "exp_by_campaign": exp_by_campaign,
        "campaigns_present": sorted(rows_by_campaign),
        "total_candidates": total,
        "total_rejected": len(rejs),
        "total_experiments": len(exps),
        "truth_counts": truth_counts,
        "truth0_count": truth0,
        "truth0_fraction": round(truth0 / total, 4) if total else 0.0,
        "campaign_registry": registry,
        **g_status,
    }


def _wetlab_score(spec: dict[str, Any], status: dict[str, Any]) -> tuple[float, float, float, float, float, str]:
    relevant = list(spec["relevant_campaigns"])
    rows_by_campaign = status["rows_by_campaign"]
    registry = status.get("campaign_registry", {})
    present = [c for c in relevant if rows_by_campaign.get(c, 0) > 0
               or int((registry.get(c) or {}).get("run_count", 0) or 0) > 0]
    campaign_coverage = round(len(present) / len(relevant), 4) if relevant else 0.0
    relevant_rows = sum(rows_by_campaign.get(c, 0) for c in relevant)
    row_signal = round(float(np.clip(relevant_rows / max(float(spec.get("row_norm", 20)), 1.0), 0.0, 1.0)), 4)
    redteam_layer = (1.0 if rows_by_campaign.get("I", 0) else 0.45) * float(spec["redteam_dependency"])
    template_layer = 1.0 if int(status.get("template_count", 0)) > 0 else 0.0
    blocker_coverage = round(float(np.clip(0.46 * float(spec["blocker_priority"])
                                           + 0.24 * float(status["truth0_fraction"])
                                           + 0.18 * row_signal + 0.12 * template_layer, 0.0, 1.0)), 4)
    cost = float(spec["cost_feasibility"])
    control = float(spec["control_strength"])
    truth_spec = float(spec["truth_upgrade_specificity"])
    safety_penalty = round(float(spec["safety_penalty"]), 4)
    evidence = round(float(np.clip(0.28 * blocker_coverage + 0.22 * control + 0.18 * cost
                                   + 0.16 * truth_spec + 0.10 * campaign_coverage
                                   + 0.06 * redteam_layer - safety_penalty, 0.0, 1.0)), 4)
    novelty = round(float(np.clip(0.36 + 0.12 * campaign_coverage + 0.10 * control
                                  + 0.08 * blocker_coverage + 0.04 * redteam_layer, 0.10, 0.86)), 4)
    testability = round(float(np.clip(0.34 * cost + 0.28 * control + 0.22 * truth_spec
                                      + 0.16 * campaign_coverage - safety_penalty, 0.0, 1.0)), 4)
    frontier = round(float(np.clip(0.30 * novelty + 0.30 * evidence + 0.20 * testability
                                   - safety_penalty - 0.10, 0.0, 1.0)), 4)
    components = (f"blocker_coverage={blocker_coverage}, control_strength={control}, "
                  f"cost_feasibility={cost}, truth_upgrade_specificity={truth_spec}, "
                  f"campaign_coverage={campaign_coverage}, redteam_layer={round(redteam_layer, 4)}, "
                  f"relevant_rows={relevant_rows}, row_signal={row_signal}, truth0_count="
                  f"{status['truth0_count']}, template_count={status['template_count']}, "
                  f"g_missing_real_inputs={status['g_missing_real_inputs']}, cost_rank={spec['cost_rank']}")
    return novelty, evidence, testability, safety_penalty, frontier, components


def generate_wetlab_package_candidates(cycle: int, seed: int = RANDOM_SEED,
                                       out_dir: Path | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Campaign J generator. Score validation packages over accumulated frontier rows.

    The rows are packages/questions, not biological candidates. Campaign J self-excludes prior J rows so
    reruns refresh the package matrix without recursively treating old package rows as evidence.
    """
    _ = seed
    out_dir = Path(out_dir) if out_dir else REPORTS
    branch = CAMPAIGN_REGISTRY["J"]["branch"]
    truth = _wetlab_truth()
    status = _wetlab_accumulated_status(out_dir)
    blockers = "; ".join(_CAMPAIGN_BLOCKERS["J"])
    data_needed = "; ".join(_CAMPAIGN_DATA_NEEDED["J"])
    input_paths = (f"{F_CANDIDATES} + {F_REJECTED} + {F_EXPERIMENTS} + {F_MANIFEST} + "
                   f"{F_TRUTH_SUMMARY} + {DATASET_TEMPLATE_DIRNAME}/frontier_dataset_template_manifest.json")
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for idx, spec in enumerate(WETLAB_PACKAGE_SPECS, start=1):
        novelty, evidence, testability, safety_penalty, frontier, components = _wetlab_score(spec, status)
        package_id = f"FRNT-J-WLP-{idx:03d}"
        accepted.append({
            "candidate_id": package_id, "campaign": "J", "branch": branch, "cycle": cycle,
            "description": f"validation package decision matrix: {spec['label']}",
            "novelty_score": novelty, "evidence_score": evidence,
            "testability_score": testability, "safety_penalty": safety_penalty,
            "frontier_score": frontier, "synthetic_smoke": True, "inference_source": SRC_WETLAB,
            "truth_level": truth["truth_level"],
            "computational_reliability": truth["computational_reliability"],
            "biological_validation_status": truth["biological_validation_status"],
            "do_not_overclaim_reason": (truth["do_not_overclaim_reason"]
                                        + "; this is a validation-package decision matrix only, not a "
                                          "biological result, and it does not upgrade truth by planning"),
            "why_not_trivial": (f"not a literature summary and not a protocol: this package joins accumulated "
                                f"frontier rows, rejected rows, experiment matrix rows, manifest metadata, "
                                f"truth-ladder summary and Campaign G template status. Formula: "
                                f"{WETLAB_PACKAGE_FORMULA}. provenance={SRC_WETLAB}; inputs={input_paths}; "
                                f"novelty_rationale=cheapest-first package matrix over campaigns "
                                f"{','.join(spec['relevant_campaigns'])}; components: {components}; "
                                f"reproducible_output_path={F_CANDIDATES}"),
            "why_it_may_fail": (f"Negative-control/off-target logic: {spec['negative_control']}. "
                                f"Positive control: {spec['positive_control']}. Blockers: {spec['blockers']}; "
                                f"{blockers}. Current accumulated rows={status['total_candidates']}, "
                                f"rejected={status['total_rejected']}, experiments={status['total_experiments']}, "
                                f"campaigns_present={','.join(status['campaigns_present']) or '-'}, "
                                f"data_needed={data_needed}"),
            "next_experiment": (f"Next validation gate: {spec['next_gate']}. Truth-ladder condition: "
                                f"{spec['truth_ladder_upgrade_condition']}"),
            "kill_criterion": spec["kill_criterion"],
            "dedup_key": f"wetlab_package:{spec['code'].lower()}",
            "output_path": str(out_dir / F_CANDIDATES),
            "_package_spec": spec,
            "_score_components": components,
            "_status": status,
        })

    for ctrl in WETLAB_REJECT_CONTROLS:
        rejected.append({
            "candidate_id": f"FRNT-J-REJ-{ctrl['code']}", "campaign": "J", "branch": branch,
            "cycle": cycle, "description": f"rejected validation-package anti-pattern: {ctrl['label']}",
            "reject_reason": ctrl["reject_reason"],
            "reject_detail": (f"{ctrl['reject_detail']}; reject control derived from inputs={input_paths}; "
                              f"this is a negative control on Campaign J package promotion, not a biological "
                              f"rejection; output_path={F_REJECTED}"),
            "novelty_score": 0.0, "evidence_score": 0.0, "synthetic_smoke": True,
            "truth_level": truth["truth_level"],
            "dedup_key": f"wetlab_package_reject:{ctrl['code'].lower()}",
        })

    accepted.sort(key=lambda r: (r["_package_spec"]["cost_rank"], -float(r["frontier_score"])))
    return accepted, rejected


# generators registry: a campaign is IMPLEMENTED iff it has an entry here -------------------------------
CAMPAIGN_GENERATORS: dict[str, Callable[..., tuple[list[dict], list[dict]]]] = {
    "A": generate_noninvasive_variable_candidates,
    "B": generate_dynamic_challenge_candidates,
    "C": generate_subtype_model_candidates,
    "D": generate_neoantigen_peptide_candidates,
    "E": generate_surfaceome_gate_candidates,
    "F": generate_molecule_candidates,
    "G": generate_dataset_acquisition_candidates,
    "H": generate_gui_control_candidates,
    "I": generate_red_team_candidates,
    "J": generate_wetlab_package_candidates,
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


def _experiment_row_E(r: dict[str, Any]) -> dict[str, Any]:
    markers = " + ".join(r.get("_markers", ()))
    not_gate = r.get("_not")
    not_text = f" + NOT {not_gate}" if not_gate else ""
    controls = ", ".join(r.get("_normal_controls", SURFACE_ORGANS))
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"surfaceome double-key gate ({markers}{not_text}) marks an APA-enriched localisation "
                      f"context with lower normal-organ co-expression than either single marker",
        "sample_needed": "APA FFPE/tissue microarray with paired adjacent normal adrenal and normal-organ "
                         f"reference tissues ({controls}); research-only",
        "assay": "multiplex IHC or flow cytometry for the positive AND pair plus optional NOT marker; "
                 "quantify membrane co-expression and single-marker background",
        "positive_control": "CYP11B2-positive APA/adrenal sections used only as intracellular context control",
        "negative_control": "heart, brain, immune, vascular, kidney, liver, gonad and normal adrenal controls",
        "kill_criterion": r["kill_criterion"], "cost_tier": "LOW_TO_MEDIUM_PROTEIN_PANEL",
        "truth_ladder_upgrade": ("LEVEL_0 -> at most LEVEL_1/2 after real protein co-expression data; an "
                                 "independent FFPE/ddPCR/NGS or HLA/mutation readout is still required before "
                                 "higher truth levels; surface gates never prove natural peptide presentation"),
    }


def _experiment_row_F(r: dict[str, Any]) -> dict[str, Any]:
    mol = r.get("_molecule", "molecule")
    source_type = r.get("_source_type", "structure")
    props = r.get("_props", {})
    seed = r.get("_best_seed", "seed")
    sim = r.get("_seed_similarity", "")
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"{mol} ({source_type}) is a computable molecule hypothesis near {seed} "
                      f"(fingerprint similarity {sim}) with descriptor filters that do not trip the "
                      f"current red-team gates",
        "sample_needed": "local compound aliquot or purchasable reference material plus adrenal-cell model; "
                         "research-only, no patient use",
        "assay": "adrenal-cell aldosterone/cortisol readout + CYP11B2/CYP11B1 selectivity + hERG/CYP/"
                 "viability counterscreens; inactive structural decoys as negative controls",
        "positive_control": "internal assay-control compound with known measurable adrenal-cell assay signal",
        "negative_control": "vehicle-only wells + inactive structural decoys + high hERG/CNS proxy controls",
        "kill_criterion": r["kill_criterion"], "cost_tier": "LOW_TO_MEDIUM_PRECLINICAL_SCREEN",
        "truth_ladder_upgrade": ("LEVEL_0 -> LEVEL_1 only after real structure/provenance and reproducible "
                                 "in-vitro assay data; higher levels require independent mutation/HLA/MS/T-cell "
                                 "evidence where relevant. Descriptor screening alone never upgrades truth."),
    }


def _experiment_row_G(r: dict[str, Any]) -> dict[str, Any]:
    spec = r.get("_spec", {})
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"schema-valid {spec.get('label', 'real-data')} import removes a major truth-ladder "
                      f"blocker before downstream scoring is rerun",
        "sample_needed": spec.get("sample_needed", "real de-identified PA cohort data file"),
        "assay": spec.get("assay", "CSV schema import and linkage checks"),
        "positive_control": spec.get("positive_control", "schema-valid positive-control row"),
        "negative_control": spec.get("negative_control", "missing/invalid schema row and matched control row"),
        "kill_criterion": r["kill_criterion"], "cost_tier": spec.get("cost_tier", "DATA_IMPORT"),
        "truth_ladder_upgrade": ("LEVEL_0 template -> real-data computation only after schema-valid files with "
                                 "provenance and controls are loaded; HLA, FFPE mutation, MS and T-cell gates "
                                 "still upgrade separately and never by template alone"),
    }


def _experiment_row_H(r: dict[str, Any]) -> dict[str, Any]:
    spec = r.get("_gui_spec", {})
    if spec.get("code") == "REAL_CHEMBL_JOIN_RENDER":
        return {
            "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
            "hypothesis": ("GUI software control for the real ChEMBL CYP11B2/CYP11B1 join separates the "
                           "DATASET_SUPPORTED_REAL_CHEMBL universe from LEVEL_0 Campaign F scaffold rows and "
                           "keeps the 0/6 negative control visible"),
            "sample_needed": "local PA_GUI workspace, Tkinter runtime when available, real_inputs/frontier_G_cycle17_chembl_selectivity_join.{json,csv}",
            "assay": ("software smoke test: instantiate CandidateFactoryDiscoveryPanel, render the real ChEMBL "
                      "join block, verify DATASET_SUPPORTED_REAL_CHEMBL, 0/6 F scaffold matches, "
                      "REAL_INPUT_MISSING status and ES/EN switching"),
            "positive_control": "cycle-17 real join manifest with 1825 CYP11B2 measured molecules and 1197 CYP11B1 counter-target rows",
            "negative_control": "0/6 synthetic Campaign F scaffolds matched to real measured CYP11B2 inhibitors; missing JSON/CSV or missing i18n/source tokens rejects the GUI row",
            "kill_criterion": r["kill_criterion"], "cost_tier": "LOW_LOCAL_SOFTWARE_SMOKE",
            "truth_ladder_upgrade": ("LEVEL_0 software-control row only; it cannot upgrade biological truth. The "
                                     "real ChEMBL universe is DATASET_SUPPORTED raw material, but Campaign F rows "
                                     "need engine scoring, adrenal-cell readout and hERG/CNS/CYP counterscreens "
                                     "before any non-smoke promotion"),
        }
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"GUI software control for {spec.get('label', 'frontier artifact control')} keeps "
                      f"Campaign G templates and missing-input status discoverable from the Candidate Factory",
        "sample_needed": "local PA_GUI workspace, Tkinter runtime when available, frontier_* artifacts and ES/EN i18n source",
        "assay": "software smoke test: instantiate CandidateFactoryDiscoveryPanel, verify button keys, render "
                 "template count and REAL_INPUT_MISSING counts, and switch ES/EN",
        "positive_control": "Campaign G template manifest plus known REAL_INPUT_MISSING rows from frontier_rejected_candidates.csv",
        "negative_control": "missing path, missing i18n key, missing source-token wiring and conservative-text audit",
        "kill_criterion": r["kill_criterion"], "cost_tier": "LOW_LOCAL_SOFTWARE_SMOKE",
        "truth_ladder_upgrade": ("LEVEL_0 software-control row only; it cannot upgrade biological truth. Real "
                                 "files must pass Campaign G schema checks before any downstream campaign changes level"),
    }


def _experiment_row_I(r: dict[str, Any]) -> dict[str, Any]:
    chk = r.get("_check", {})
    audited = r.get("_audited_campaigns", "-")
    n_scanned = r.get("_n_scanned", 0)
    n_flagged = r.get("_n_flagged", 0)
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"falsification probe '{chk.get('code', 'red_team')}' ({chk.get('label', 'red-team')}) "
                      f"holds on the accumulated frontier rows from campaigns [{audited}]: "
                      f"{'0 defects flagged (PASS)' if not n_flagged else f'{n_flagged} row(s) flagged'} "
                      f"over {n_scanned} scanned row(s). A PASS is internal consistency only, NOT biological "
                      f"evidence",
        "sample_needed": "NONE — zero-cost internal audit; re-reads the accumulated "
                         "frontier_discovery_candidates.csv / frontier_rejected_candidates.csv tables only "
                         "(no patient, tissue, reagent or wet-lab material)",
        "assay": "deterministic pure-Python re-scan of the named CSV columns with the detector "
                 "in frontier_discovery_engine.py::_red_team_detect (reproducible, no randomness)",
        "positive_control": "an injected defect of this class (e.g. a synthetic_smoke row forced above "
                            "LEVEL_0, a duplicate candidate_id, a dedup_key collision or a direct-molecular "
                            "leak) MUST be flagged by the probe",
        "negative_control": chk.get("neg_control_text", "a clean, engine-gated row of this class MUST NOT be "
                                                        "flagged by the probe"),
        "kill_criterion": r["kill_criterion"], "cost_tier": "ZERO_COST_INTERNAL_AUDIT",
        "truth_ladder_upgrade": ("LEVEL_0 audit only — a red-team PASS NEVER raises a truth level; it merely "
                                 "confirms the synthetic-smoke LEVEL_0 rows are internally consistent. Real "
                                 "truth-ladder upgrades still require real cohort / HLA / FFPE / MS / T-cell "
                                 "evidence, never an audit pass"),
    }


def _experiment_row_J(r: dict[str, Any]) -> dict[str, Any]:
    spec = r.get("_package_spec", {})
    return {
        "candidate_id": r["candidate_id"], "campaign": r["campaign"], "branch": r["branch"],
        "hypothesis": f"cheapest-first validation package '{spec.get('label', 'package')}' is the next "
                      f"question to resolve before rerunning its related frontier campaign family",
        "sample_needed": spec.get("sample_needed", "frontier input data package and linked controls"),
        "assay": spec.get("assay_class", "validation-package readout class"),
        "positive_control": spec.get("positive_control", "declared positive-control row or assay control"),
        "negative_control": spec.get("negative_control", "declared negative-control or off-target screen"),
        "kill_criterion": r["kill_criterion"],
        "cost_tier": spec.get("cost_tier", "PACKAGE_COST_UNKNOWN"),
        "truth_ladder_upgrade": spec.get(
            "truth_ladder_upgrade_condition",
            "LEVEL_0 remains until real data and controls replace synthetic smoke"),
    }


def build_experiment_rows(accepted: list[dict[str, Any]]) -> list[dict[str, Any]]:
    builders = {"A": _experiment_row_A, "B": _experiment_row_B, "C": _experiment_row_C,
                "D": _experiment_row_D, "E": _experiment_row_E, "F": _experiment_row_F,
                "G": _experiment_row_G, "H": _experiment_row_H, "I": _experiment_row_I,
                "J": _experiment_row_J}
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
        old_status = info.get("status")
        new_status = "IMPLEMENTED" if code in CAMPAIGN_GENERATORS else "PLANNED"
        if old_status == "PLANNED" and new_status == "IMPLEMENTED" and int(info.get("run_count", 0)) == 0:
            info["_just_implemented"] = True
        else:
            info.pop("_just_implemented", None)
        info["status"] = new_status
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
    newly_implemented = [c for c in implemented if counts.get(c, {}).get("_just_implemented")]
    if newly_implemented:
        return sorted(newly_implemented)[0]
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

    # Campaign I red-teams the ACCUMULATED tables, so it must read the SAME out_dir we are about to write
    # (not the default production REPORTS) — otherwise a temp-dir / test run would audit the wrong tables.
    if chosen in {"I", "J"}:
        accepted, rejected = generator(cycle, seed, out_dir=out_dir)
    else:
        accepted, rejected = generator(cycle, seed)
    experiments = build_experiment_rows(accepted)
    extra_files = write_dataset_upgrade_templates(out_dir) if chosen == "G" else []

    # cumulative merge (this campaign refreshed, every other campaign preserved)
    cand_all = _merge_campaign(_read_existing(out_dir / F_CANDIDATES), accepted, chosen, "frontier_score")
    rej_all = _merge_campaign(_read_existing(out_dir / F_REJECTED), rejected, chosen, None)
    exp_existing = _read_existing(out_dir / F_EXPERIMENTS)
    exp_kept = [r for r in exp_existing if r.get("campaign") != chosen]
    exp_all = exp_kept + experiments
    output_path = str(out_dir / F_CANDIDATES)
    for r in cand_all:
        r["output_path"] = output_path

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
                          F_NEXT_STEPS, F_STATE, *extra_files],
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
    for info in state.get("campaigns", {}).values():
        if isinstance(info, dict):
            info.pop("_just_implemented", None)
    (out_dir / F_STATE).write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

    planned = [c for c in CAMPAIGN_REGISTRY if c not in CAMPAIGN_GENERATORS]
    next_campaign = planned[0] if planned else pick_campaign(state, None)
    if planned:
        exact_next_step = (f"Next cycle: implement campaign {next_campaign} "
                           f"({CAMPAIGN_REGISTRY.get(next_campaign, {}).get('name','')}) by adding a "
                           f"generator to CAMPAIGN_GENERATORS in frontier_discovery_engine.py; the "
                           f"rotation will then advance to it automatically.")
    else:
        exact_next_step = (f"Next cycle: run the least-run implemented campaign {next_campaign} "
                           f"({CAMPAIGN_REGISTRY.get(next_campaign, {}).get('name','')}) or force one "
                           f"bounded campaign with --campaign. Do not create extra campaigns unless the "
                           f"registry is intentionally extended.")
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
        "exact_next_step": exact_next_step,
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
