"""apa_blood_signature_compute_engine.py — COMPUTE-ONLY blood/urine/saliva signature engine.

This is NOT a narrative report generator. Every number here is produced by code:

  build search space -> permute 2/3/4 feature combinations -> train models -> cross-validation
  -> bootstrap stability -> permutation importance -> feature ablation -> leakage detection
  -> confounder flags -> map best signatures to candidate gene/subtype/neoantigens.

It REUSES the honest machinery of `apa_blood_urine_signature_mutation_discovery_pipeline` (feature
generation, safe CV-AUC, leakage detection) and `apa_blood_signature_to_neoantigen_bridge` /
`neoantigen_catalog.engine` (real peptide windows, recurrent drivers, already-in-project peptides).

ABSOLUTE HONESTY RULES (encoded + tested):
  * Without a real FFPE/ddPCR/NGS-labelled cohort there is NO biological result. The bundled cohort is a
    DETERMINISTIC SYNTHETIC SMOKE cohort (random_seed=0); everything it produces is tagged
    inference_source=pipeline_computation_synthetic_smoke, synthetic_smoke=True,
    confidence_tier=SMOKE_ONLY_NOT_BIOLOGICAL_RESULT.
  * A single standard marker alone (ARR, aldosterone, renin, potassium, 18oxoF, 18OHF, cortisol) is
    NEVER a discovery -> it is routed to the rejected set (KNOWN_TRIVIAL_SINGLE) and can never enter the
    leaderboard.
  * Literature-only / heuristic priors (inference_source in {literature_prior_only_rejected,
    heuristic_rule_low_confidence}) can NEVER enter the leaderboard.
  * No exact mutation is asserted without FFPE/ddPCR/sequencing -> the bridge only emits *_like subtypes.
  * No dose, no human use, no therapy, no vector, no cure. predicted != presented; presented != safe.
"""
from __future__ import annotations

import csv
import itertools
import json
import warnings
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from branches.molecular_concept_constructor import apa_blood_urine_signature_mutation_discovery_pipeline as pl
from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as bridge
from branches.molecular_concept_constructor import truth_ladder as tl
from branches.neoantigen_catalog import engine as neo

# sklearn is required for the compute engine. If absent we record it honestly and skip modeling.
try:
    from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
    from sklearn.feature_selection import mutual_info_classif
    from sklearn.inspection import permutation_importance
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
    from sklearn.preprocessing import StandardScaler
    _SKLEARN = True
except Exception:  # pragma: no cover - sklearn is present in this repo
    _SKLEARN = False

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPORTS = ROOT / "research_workflows" / "reports" / "apa_discovery_factory"

RANDOM_SEED = 0
PERM_REPEATS = 8          # permutation-importance shuffles per feature
N_BOOT_PRIMARY = 12       # bootstrap resamples for the primary (logistic) pass
N_BOOT_HEAVY = 8          # bootstrap resamples for the heavy multi-algorithm pass
MI_PER_TARGET = 4         # keep the top-K MI features PER target before permuting (drives diversity)
MULTI_ALGO_TOP = 12       # how many top combos get the full multi-algorithm leaderboard treatment

# inference_source enum (section 8 of the prompt) ---------------------------------------------------
SRC_COMPUTE = "pipeline_computation"
SRC_SMOKE = "pipeline_computation_synthetic_smoke"
SRC_HEURISTIC = "heuristic_rule_low_confidence"
SRC_LITERATURE = "literature_prior_only_rejected"
INFERENCE_SOURCES = {SRC_COMPUTE, SRC_SMOKE, SRC_HEURISTIC, SRC_LITERATURE}
LEADERBOARD_OK_SOURCES = {SRC_COMPUTE, SRC_SMOKE}

SMOKE_TIER = "SMOKE_ONLY_NOT_BIOLOGICAL_RESULT"

GUARD = {"proposes_dose": False, "proposes_human_use": False, "proposes_therapy": False,
         "proposes_vector": False, "declares_cure": False, "asserts_exact_mutation_without_tissue": False,
         "allows_green_status": False, "lab_ready_allowed": False}

# model_score formula (kept in code AND mirrored into the manifest) --------------------------------
SCORE_FORMULA = ("model_score = 0.35*cv_score + 0.25*bootstrap_stability + 0.20*ablation_drop_norm "
                 "+ 0.10*permutation_importance - leakage_penalty(0.15) - synthetic_penalty(0.10) "
                 "- trivial_penalty(0.25)")

TARGETS = ["KCNJ5_like", "CACNA1D_like", "ATP1A1_ATP2B3_ion_pump_like", "CTNNB1_like",
           "APA_unilateral_like", "bilateral_hyperplasia_like", "APCC_micronodular_like"]
PRIMARY_TARGET = "KCNJ5_like"

# subtype -> candidate gene mapping for the bridge (HONEST: *_like only, no exact mutation claim) ---
SUBTYPE_TO_GENE = {
    "KCNJ5_like": "KCNJ5",
    "CACNA1D_like": "CACNA1D",
    "ATP1A1_ATP2B3_ion_pump_like": "ATP1A1",          # ATP2B3 handled as co-candidate below
    "CTNNB1_like": "CTNNB1",
    "APA_unilateral_like": "KCNJ5",                    # most frequent unilateral driver (undetermined)
    "bilateral_hyperplasia_like": "",                  # no single somatic driver expected
    "APCC_micronodular_like": "CACNA1D",               # APCC enriched for CACNA1D (hypothesis)
}
SUBTYPE_CO_GENE = {"ATP1A1_ATP2B3_ion_pump_like": "ATP2B3"}

# trivial single standard markers (rejected when used ALONE) ---------------------------------------
TRIVIAL_MARKER_TOKENS = {
    "ratio_arr": "arr;ratio_arr", "aldosterone": "aldosterone", "renin": "renin",
    "potassium": "potassium", "cortisol": "cortisol", "s18oxocortisol": "18-oxocortisol",
    "s18hydroxycortisol": "18-hydroxycortisol", "ratio_18oxoF_cortisol": "ratio_18oxoF_cortisol;18-oxocortisol",
}


# =================================================================================================
# 1. SEARCH SPACE  (build_blood_signature_search_space)
# =================================================================================================
# Each spec: how the feature is built + its honest metadata. `col` is the column produced in feat_df.
FEATURE_SPECS: list[dict[str, Any]] = [
    # --- aldosterone / renin / potassium axes (single standard markers -> trivial if ALONE) ---
    {"feature_id": "F01", "feature_name": "plasma_aldosterone", "sample_type": "blood",
     "feature_family": "aldosterone_axis", "raw_or_derived": "raw", "formula": "aldosterone",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": True, "notes": "standard marker; trivial alone, allowed inside combos",
     "col": "aldosterone"},
    {"feature_id": "F02", "feature_name": "plasma_renin", "sample_type": "blood",
     "feature_family": "renin_axis", "raw_or_derived": "raw", "formula": "renin",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": True, "notes": "PRA/DRC must not be mixed; trivial alone",
     "col": "renin"},
    {"feature_id": "F03", "feature_name": "aldosterone_renin_ratio", "sample_type": "blood",
     "feature_family": "renin_axis", "raw_or_derived": "derived", "formula": "aldosterone/renin",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": True, "notes": "ARR — classic PA screen; KNOWN_TRIVIAL alone",
     "col": "ratio_arr"},
    {"feature_id": "F04", "feature_name": "serum_potassium", "sample_type": "blood",
     "feature_family": "potassium_axis", "raw_or_derived": "raw", "formula": "potassium",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": True, "notes": "hypokalemia hint; trivial alone", "col": "potassium"},
    # --- hybrid steroids ---
    {"feature_id": "F05", "feature_name": "s18oxocortisol", "sample_type": "blood",
     "feature_family": "hybrid_steroids", "raw_or_derived": "raw", "formula": "18-oxocortisol",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": True, "notes": "18oxoF — KCNJ5 hint; KNOWN_TRIVIAL alone",
     "col": "s18oxocortisol"},
    {"feature_id": "F06", "feature_name": "ratio_18oxoF_cortisol", "sample_type": "blood",
     "feature_family": "hybrid_steroids", "raw_or_derived": "derived", "formula": "18-oxocortisol/cortisol",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": True, "notes": "18oxoF/cortisol — KCNJ5 hint; KNOWN_TRIVIAL alone",
     "col": "ratio_18oxoF_cortisol"},
    {"feature_id": "F07", "feature_name": "hybrid_steroid_index", "sample_type": "blood",
     "feature_family": "hybrid_steroids", "raw_or_derived": "derived",
     "formula": "log1p(18oxoF)+log1p(18OHF)", "requires_real_data": True, "synthetic_available": True,
     "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "composite hybrid-steroid fingerprint (not a single standard marker)",
     "col": "hybrid_steroid_index"},
    {"feature_id": "F08", "feature_name": "s18hydroxycortisol", "sample_type": "blood",
     "feature_family": "hybrid_steroids", "raw_or_derived": "raw", "formula": "18-hydroxycortisol",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": True, "notes": "18OHF; trivial alone", "col": "s18hydroxycortisol"},
    # --- urine steroids ---
    {"feature_id": "F09", "feature_name": "urine_18oxoF_ratio", "sample_type": "urine",
     "feature_family": "urine_steroids", "raw_or_derived": "derived",
     "formula": "urine_18oxocortisol/urine_creatinine", "requires_real_data": True,
     "synthetic_available": True, "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "24h-urine hybrid steroid, creatinine-normalized", "col": "urine_18oxoF_ratio"},
    {"feature_id": "F10", "feature_name": "urine_aldo_THaldo_ratio", "sample_type": "urine",
     "feature_family": "urine_steroids", "raw_or_derived": "derived",
     "formula": "urine_aldosterone/urine_THaldosterone", "requires_real_data": True,
     "synthetic_available": True, "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "urine aldosterone metabolite ratio", "col": "urine_aldo_THaldo_ratio"},
    # --- saliva steroids ---
    {"feature_id": "F11", "feature_name": "saliva_plasma_18oxoF_ratio", "sample_type": "saliva",
     "feature_family": "saliva_steroids", "raw_or_derived": "derived",
     "formula": "saliva_18oxocortisol/plasma_18oxocortisol", "requires_real_data": True,
     "synthetic_available": True, "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "saliva/plasma concordance of hybrid steroid", "col": "saliva_plasma_18oxoF_ratio"},
    # --- dynamic response (challenge deltas, modeled from supervised data only; no protocol/dose) ---
    {"feature_id": "F12", "feature_name": "delta_aldo_posture", "sample_type": "blood",
     "feature_family": "dynamic_response", "raw_or_derived": "derived",
     "formula": "aldo_upright - aldo_recumbent", "requires_real_data": True, "synthetic_available": True,
     "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "posture challenge delta (angiotensin-II responsiveness proxy)", "col": "delta_aldo_posture"},
    {"feature_id": "F13", "feature_name": "delta_aldo_saline_suppression", "sample_type": "blood",
     "feature_family": "dynamic_response", "raw_or_derived": "derived",
     "formula": "aldo_post_saline / aldo_baseline", "requires_real_data": True, "synthetic_available": True,
     "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "saline suppression non-suppressibility", "col": "delta_aldo_saline_suppression"},
    {"feature_id": "F14", "feature_name": "delta_aldo_captopril", "sample_type": "blood",
     "feature_family": "dynamic_response", "raw_or_derived": "derived",
     "formula": "aldo_post_captopril / aldo_baseline", "requires_real_data": True,
     "synthetic_available": True, "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "captopril challenge response", "col": "delta_aldo_captopril"},
    {"feature_id": "F15", "feature_name": "delta_aldo_acth", "sample_type": "blood",
     "feature_family": "dynamic_response", "raw_or_derived": "derived",
     "formula": "aldo_post_ACTH - aldo_baseline", "requires_real_data": True, "synthetic_available": True,
     "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "ACTH/MC2R hyper-response (KCNJ5 hybrid-steroid surge proxy)", "col": "delta_aldo_acth"},
    # --- imaging context ---
    {"feature_id": "F16", "feature_name": "ct_nodule_size", "sample_type": "imaging",
     "feature_family": "imaging_context", "raw_or_derived": "raw", "formula": "ct_nodule_size_mm",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": False, "notes": "adrenal nodule size on CT", "col": "ct_nodule_size"},
    {"feature_id": "F17", "feature_name": "ct_lateralization_index", "sample_type": "imaging",
     "feature_family": "imaging_context", "raw_or_derived": "derived",
     "formula": "|left-right nodularity| (0..1)", "requires_real_data": True, "synthetic_available": True,
     "allowed_in_permutation": True, "known_trivial_if_alone": False,
     "notes": "unilateral vs bilateral imaging proxy", "col": "ct_lateralization_index"},
    # --- medication adjustment ---
    {"feature_id": "F18", "feature_name": "medication_adjusted_steroid_index", "sample_type": "blood",
     "feature_family": "medication_adjustment", "raw_or_derived": "derived",
     "formula": "ratio_18oxoF_cortisol * (1 + 0.25*MRA_flag - 0.1*CCB_flag)",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": True,
     "known_trivial_if_alone": False, "notes": "steroid index adjusted for confounding antihypertensives",
     "col": "medication_adjusted_steroid_index"},
    # --- mutation hint (DIRECT molecular readout: NOT permuted; would leak its own label) ---
    {"feature_id": "F19", "feature_name": "sEV_ddPCR_mutant_fraction", "sample_type": "blood",
     "feature_family": "mutation_hint", "raw_or_derived": "derived",
     "formula": "ddpcr_mutant_droplets/ddpcr_total_droplets", "requires_real_data": True,
     "synthetic_available": True, "allowed_in_permutation": False, "known_trivial_if_alone": False,
     "notes": "direct molecular signal -> used in bridge, excluded from permutation (label leakage)",
     "col": "sev_ddpcr_mutant_fraction"},
    {"feature_id": "F20", "feature_name": "cfDNA_VAF", "sample_type": "blood",
     "feature_family": "mutation_hint", "raw_or_derived": "raw", "formula": "cfdna_vaf",
     "requires_real_data": True, "synthetic_available": True, "allowed_in_permutation": False,
     "known_trivial_if_alone": False,
     "notes": "cell-free DNA variant allele fraction -> bridge only, excluded from permutation (leakage)",
     "col": "cfdna_vaf"},
]

_SEARCH_SPACE_COLUMNS = ["feature_id", "feature_name", "sample_type", "feature_family", "raw_or_derived",
                         "formula", "requires_real_data", "synthetic_available", "allowed_in_permutation",
                         "known_trivial_if_alone", "notes"]


def build_blood_signature_search_space() -> list[dict[str, Any]]:
    """Return the feature search-space rows (the contract columns only)."""
    return [{k: spec[k] for k in _SEARCH_SPACE_COLUMNS} for spec in FEATURE_SPECS]


# =================================================================================================
# 2. SYNTHETIC SMOKE COHORT + FEATURE DERIVATION
# =================================================================================================
def make_blood_cohort(n: int = 150, seed: int = RANDOM_SEED) -> pd.DataFrame:
    """Deterministic SYNTHETIC SMOKE cohort with a latent APA subtype. NOT a biological dataset.

    A latent subtype drives feature distributions with realistic overlap so the modeling machinery has
    real (but synthetic) signal to learn. Everything downstream is tagged synthetic_smoke=True.
    """
    rng = np.random.default_rng(seed)
    probs = np.array([0.22, 0.18, 0.10, 0.08, 0.16, 0.16, 0.10])
    sub = rng.choice(len(TARGETS), size=n, p=probs)
    name = np.array(TARGETS)[sub]

    def s(mapping: dict[str, float], default: float = 0.0) -> np.ndarray:
        return np.array([mapping.get(t, default) for t in name])

    # NOTE: shifts are intentionally MODEST relative to the noise so AUCs land in a realistic 0.7-0.95
    # band (not a fake perfect separation). This is still SYNTHETIC SMOKE, not a biological dataset.
    aldo = rng.normal(27, 7.5, n) + s({"KCNJ5_like": 4, "ATP1A1_ATP2B3_ion_pump_like": 5,
                                       "APA_unilateral_like": 3, "bilateral_hyperplasia_like": -3})
    renin = np.clip(rng.normal(0.55, 0.27, n) + s({"bilateral_hyperplasia_like": 0.45}), 0.05, None)
    potassium = np.clip(rng.normal(3.7, 0.45, n) + s({"ATP1A1_ATP2B3_ion_pump_like": -0.5,
                                                      "KCNJ5_like": -0.15}), 2.2, None)
    cortisol = np.clip(rng.normal(12, 3, n) + s({"CTNNB1_like": 1.8}), 1, None)
    s18oxo = np.clip(rng.normal(1.0, 0.7, n) + s({"KCNJ5_like": 0.9, "APCC_micronodular_like": 0.2}), 0, None)
    s18ohf = np.clip(rng.normal(2.0, 0.9, n) + s({"KCNJ5_like": 0.6}), 0, None)
    saliva_18oxo = np.clip(s18oxo * 0.3 + rng.normal(0, 0.18, n), 0, None)
    urine_18oxo = np.clip(s18oxo * 5.0 + rng.normal(0, 1.6, n), 0, None)
    urine_creat = np.clip(rng.normal(10, 2.5, n), 2, None)
    urine_aldo = np.clip(aldo * 0.8 + rng.normal(0, 4, n), 0, None)
    urine_THaldo = np.clip(aldo * 1.6 + rng.normal(0, 5, n), 1, None)
    ct_size = np.clip(rng.normal(13, 5, n) + s({"CTNNB1_like": 5, "APCC_micronodular_like": -6,
                                                "bilateral_hyperplasia_like": -4}), 1, None)
    lateral = np.clip(s({"APA_unilateral_like": 0.78, "KCNJ5_like": 0.72, "CACNA1D_like": 0.68,
                         "ATP1A1_ATP2B3_ion_pump_like": 0.62, "CTNNB1_like": 0.68,
                         "bilateral_hyperplasia_like": 0.15, "APCC_micronodular_like": 0.25})
                      + rng.normal(0, 0.15, n), 0, 1)
    d_posture = rng.normal(0.0, 0.5, n) + s({"CACNA1D_like": 0.5, "APCC_micronodular_like": 0.35})
    d_saline = np.clip(rng.normal(0.75, 0.14, n) + s({"bilateral_hyperplasia_like": 0.13}), 0.2, 1.5)
    d_captopril = np.clip(rng.normal(0.85, 0.12, n) + s({"bilateral_hyperplasia_like": 0.1}), 0.3, 1.5)
    d_acth = rng.normal(0.5, 0.55, n) + s({"KCNJ5_like": 0.8})
    meds = rng.choice(["none", "ccb_amlodipine", "arb_losartan", "mra_spironolactone"], n,
                      p=[0.4, 0.25, 0.2, 0.15])
    # direct molecular hint: present only in a subset of true drivers (low sensitivity, like reality)
    has_driver = np.isin(name, ["KCNJ5_like", "CACNA1D_like", "ATP1A1_ATP2B3_ion_pump_like", "CTNNB1_like"])
    ddpcr_total = np.full(n, 15000)
    ddpcr_mut = ((has_driver) & (rng.random(n) < 0.4)).astype(int) * rng.integers(3, 40, n)
    cfdna = np.where((has_driver) & (rng.random(n) < 0.3), rng.uniform(0.01, 0.08, n), 0.0)

    return pd.DataFrame({
        "patient_id": [f"S{i:04d}" for i in range(n)], "sample_type": "plasma",
        "subtype_latent": name, "aldosterone": aldo.round(2), "renin": renin.round(3),
        "potassium": potassium.round(2), "sodium": rng.normal(140, 2, n).round(1),
        "cortisol": cortisol.round(2), "s18oxocortisol": s18oxo.round(3),
        "s18hydroxycortisol": s18ohf.round(3), "saliva_18oxocortisol": saliva_18oxo.round(3),
        "urine_18oxocortisol": urine_18oxo.round(3), "urine_creatinine": urine_creat.round(2),
        "urine_aldosterone": urine_aldo.round(2), "urine_THaldosterone": urine_THaldo.round(2),
        "ct_nodule_size": ct_size.round(1), "ct_lateralization_index": lateral.round(3),
        "delta_aldo_posture": d_posture.round(3), "delta_aldo_saline_suppression": d_saline.round(3),
        "delta_aldo_captopril": d_captopril.round(3), "delta_aldo_acth": d_acth.round(3),
        "medication_status": meds, "ddpcr_mutant_droplets": ddpcr_mut, "ddpcr_total_droplets": ddpcr_total,
        "cfdna_vaf": cfdna.round(4), "batch": rng.choice(["b1", "b2"], n),
    })


def derive_blood_features(cohort: pd.DataFrame) -> pd.DataFrame:
    """Add every derived feature column referenced by FEATURE_SPECS. Reuses pl.generate_features for
    the steroid ratios so the same audited code path produces ARR / 18oxoF/cortisol etc."""
    eps = 1e-9
    norm = pl.normalize_units(pl.map_columns(cohort.copy()))
    feat_df, _ = pl.generate_features(norm)  # gives ratio_arr, ratio_18oxoF_cortisol, hybrid_steroid_index...
    df = feat_df
    # urine / saliva / medication-adjusted derived features (not produced by pl). Raw inputs are read
    # from the ORIGINAL cohort (pl.map_columns lower-cases non-standard columns); both share the index.
    c = cohort
    df["urine_18oxoF_ratio"] = (c["urine_18oxocortisol"] / (c["urine_creatinine"].abs() + eps)).to_numpy()
    df["urine_aldo_THaldo_ratio"] = (c["urine_aldosterone"] / (c["urine_THaldosterone"].abs() + eps)).to_numpy()
    df["saliva_plasma_18oxoF_ratio"] = (c["saliva_18oxocortisol"] / (c["s18oxocortisol"].abs() + eps)).to_numpy()
    mra = c["medication_status"].astype(str).str.contains("mra", case=False, na=False).astype(float)
    ccb = c["medication_status"].astype(str).str.contains("ccb", case=False, na=False).astype(float)
    df["medication_adjusted_steroid_index"] = df["ratio_18oxoF_cortisol"].to_numpy() * (
        1 + 0.25 * mra.to_numpy() - 0.1 * ccb.to_numpy())
    df["sev_ddpcr_mutant_fraction"] = (c["ddpcr_mutant_droplets"] / (c["ddpcr_total_droplets"] + eps)).to_numpy()
    df["cfdna_vaf"] = c["cfdna_vaf"].to_numpy()
    df["ct_lateralization_index"] = c["ct_lateralization_index"].to_numpy()
    return df


def build_targets(cohort: pd.DataFrame) -> dict[str, np.ndarray]:
    """One binary label per subtype (deterministic from the latent synthetic subtype)."""
    lat = cohort["subtype_latent"].to_numpy()
    return {t: (lat == t).astype(int) for t in TARGETS}


# =================================================================================================
# 3. PERMUTATION + MODEL EVALUATION
# =================================================================================================
def _permutation_pool() -> list[dict[str, Any]]:
    return [s for s in FEATURE_SPECS if s["allowed_in_permutation"]]


def generate_blood_feature_permutations(feature_cols: list[str], sizes: tuple[int, ...] = (2, 3, 4)
                                        ) -> list[tuple[str, ...]]:
    """Enumerate every feature subset of the requested sizes (real combinatorial permutation)."""
    combos: list[tuple[str, ...]] = []
    for k in sizes:
        if k <= len(feature_cols):
            combos.extend(itertools.combinations(feature_cols, k))
    return combos


def _scale(df: pd.DataFrame, cols: list[str]) -> np.ndarray:
    X = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy()
    return StandardScaler().fit_transform(X)


def _make_model(algorithm: str):
    if algorithm == "logistic_regression_l1":
        return LogisticRegression(penalty="l1", solver="liblinear", C=1.0, max_iter=1000)
    if algorithm == "elastic_net_logistic":
        return LogisticRegression(penalty="elasticnet", solver="saga", l1_ratio=0.5, C=1.0, max_iter=3000)
    if algorithm == "random_forest":
        return RandomForestClassifier(n_estimators=90, random_state=RANDOM_SEED, n_jobs=1)
    if algorithm == "gradient_boosting":
        return GradientBoostingClassifier(random_state=RANDOM_SEED, n_estimators=50, max_depth=2)
    if algorithm == "mutual_information_filter":
        # MI selects features; a small logistic on the MI-ranked block produces the cv_score
        return LogisticRegression(max_iter=1000)
    return None


ALGORITHMS = ["logistic_regression_l1", "elastic_net_logistic", "random_forest",
              "gradient_boosting", "mutual_information_filter"]


def _cv_auc(model, X: np.ndarray, y: np.ndarray) -> tuple[float, float, int]:
    n_splits = pl._cv_splits(y)
    if len(np.unique(y)) < 2 or np.min(np.bincount(y.astype(int))) < 2:
        return (float("nan"), float("nan"), 0)
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_SEED)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            scores = cross_val_score(model, X, y, cv=skf, scoring="roc_auc")
        return (float(np.nanmean(scores)), float(np.nanstd(scores)), n_splits)
    except Exception:
        return (float("nan"), float("nan"), n_splits)


def _bootstrap_stability(model, X: np.ndarray, y: np.ndarray, n_boot: int) -> float:
    """Fraction of bootstrap resamples whose out-of-bag AUC >= 0.6 (real resampling stability)."""
    rng = np.random.default_rng(RANDOM_SEED)
    n = len(y)
    ok = 0
    done = 0
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        oob = np.setdiff1d(np.arange(n), np.unique(idx))
        if len(np.unique(y[idx])) < 2 or len(oob) < 4 or len(np.unique(y[oob])) < 2:
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = model.__class__(**model.get_params())
                m.fit(X[idx], y[idx])
                proba = m.predict_proba(X[oob])[:, 1]
            auc = roc_auc_score(y[oob], proba)
            ok += int(auc >= 0.6)
            done += 1
        except Exception:
            continue
    return round(ok / done, 3) if done else 0.0


def _perm_importance(model, X: np.ndarray, y: np.ndarray) -> tuple[float, int]:
    """Mean permutation importance over features (AUC drop) + number of shuffles executed."""
    if len(np.unique(y)) < 2 or np.min(np.bincount(y.astype(int))) < 2:
        return (0.0, 0)
    try:
        Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=RANDOM_SEED, stratify=y)
        if len(np.unique(ytr)) < 2 or len(np.unique(yte)) < 2:
            return (0.0, 0)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = model.__class__(**model.get_params())
            m.fit(Xtr, ytr)
            r = permutation_importance(m, Xte, yte, scoring="roc_auc", n_repeats=PERM_REPEATS,
                                       random_state=RANDOM_SEED)
        imp = float(np.clip(np.nanmean(r.importances_mean), 0.0, 1.0))
        return (round(imp, 4), PERM_REPEATS * X.shape[1])
    except Exception:
        return (0.0, 0)


def _ablation_drop(model_name: str, df: pd.DataFrame, combo: tuple[str, ...], y: np.ndarray,
                   full_cv: float) -> float:
    """full-combo cv_score minus the BEST cv_score achievable after removing one feature.
    Positive => the multi-feature combination genuinely adds information over its sub-signatures."""
    if len(combo) < 2 or full_cv != full_cv:
        return 0.0
    best_ablated = float("-inf")
    for drop in combo:
        sub = [c for c in combo if c != drop]
        Xs = _scale(df, sub)
        auc, _, _ = _cv_auc(_make_model(model_name), Xs, y)
        if auc == auc:
            best_ablated = max(best_ablated, auc)
    if best_ablated == float("-inf"):
        return 0.0
    return round(full_cv - best_ablated, 4)


def _confounder_flags(df: pd.DataFrame, y: np.ndarray) -> str:
    flags = []
    med = df.get("any_medication_confounder")
    if med is not None and bool(med.any()):
        flags.append("medication_confounder_present")
    if "batch" in df.columns and df["batch"].nunique() > 1:
        flags.append("batch_present")
    if len(np.unique(y)) > 1 and int(np.bincount(y.astype(int)).min()) < 40:
        flags.append("SMALL_N_PER_CLASS")
    return ";".join(flags) if flags else "none"


def _leakage_flag(df: pd.DataFrame, combo: tuple[str, ...], y: np.ndarray) -> str:
    lk = pl.detect_leakage(df, list(combo), pd.Series(y, index=df.index))
    if lk.get("single_feature_perfect") or lk.get("medication_leakage") or lk.get("batch_leakage"):
        return "LEAKAGE_SUSPECT"
    return "clean"


def _evaluate(model_name: str, df: pd.DataFrame, combo: tuple[str, ...], y: np.ndarray,
              n_boot: int) -> dict[str, Any]:
    """Run the full honest metric battery for one (combo, algorithm, target)."""
    cols = list(combo)
    if model_name == "mutual_information_filter":
        # rank features by MI, keep the informative ones, then score a small logistic on that block
        X_raw = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                mi = mutual_info_classif(StandardScaler().fit_transform(X_raw), y,
                                         random_state=RANDOM_SEED)
            keep = [c for c, v in zip(cols, mi) if v > 0] or cols
        except Exception:
            keep = cols
        cols = keep
    X = _scale(df, cols)
    model = _make_model(model_name)
    cv, cv_std, _ = _cv_auc(model, X, y)
    boot = _bootstrap_stability(model, X, y, n_boot) if cv == cv else 0.0
    perm, n_perm_shuffles = _perm_importance(model, X, y) if cv == cv else (0.0, 0)
    ablation = _ablation_drop(model_name if model_name != "mutual_information_filter"
                              else "logistic_regression_l1", df, combo, y, cv)
    leak = _leakage_flag(df, combo, y)
    conf = _confounder_flags(df, y)
    return {"algorithm": model_name, "cv_score": round(cv, 4) if cv == cv else float("nan"),
            "cv_std": round(cv_std, 4) if cv_std == cv_std else float("nan"),
            "bootstrap_stability": boot, "permutation_importance": perm, "ablation_drop": ablation,
            "n_permutations": n_perm_shuffles, "leakage_flag": leak, "confounder_flags": conf}


# =================================================================================================
# 4. NOVELTY / TRIVIALITY HELPERS
# =================================================================================================
def _spec_by_col(col: str) -> dict[str, Any] | None:
    for s in FEATURE_SPECS:
        if s["col"] == col:
            return s
    return None


def _known_overlap(combo: tuple[str, ...]) -> str:
    hits = []
    for c in combo:
        if c in TRIVIAL_MARKER_TOKENS:
            hits.append(TRIVIAL_MARKER_TOKENS[c])
    return ";".join(sorted(set(hits)))


def _novelty(combo: tuple[str, ...]) -> float:
    """Same stricter calibration as the candidate factory: reward the combination, erode it per known
    marker reused. Range [0.25, 0.6]."""
    k = len(combo)
    n_known = sum(1 for c in combo if c in TRIVIAL_MARKER_TOKENS)
    score = 0.18 + 0.13 * k - 0.06 * max(0, n_known - 1)
    return round(max(0.25, min(0.6, score)), 3)


def _sample_types(combo: tuple[str, ...]) -> str:
    types = []
    for c in combo:
        s = _spec_by_col(c)
        if s and s["sample_type"] not in types:
            types.append(s["sample_type"])
    return "+".join(types) if types else "blood"


def _dynamic_condition(combo: tuple[str, ...]) -> str:
    cond = {"delta_aldo_posture": "posture", "delta_aldo_saline_suppression": "saline_suppression",
            "delta_aldo_captopril": "captopril", "delta_aldo_acth": "ACTH_stimulation"}
    present = [cond[c] for c in combo if c in cond]
    return "+".join(present) if present else "baseline"


def _signature_formula(combo: tuple[str, ...]) -> str:
    names = []
    for c in combo:
        s = _spec_by_col(c)
        names.append(s["feature_name"] if s else c)
    return " × ".join(names)


# =================================================================================================
# 5. ORCHESTRATION
# =================================================================================================
NEXT_EXP = ("Fit on a real FFPE/ddPCR-labelled non-invasive cohort with nested CV; confirm the combo "
            "beats single-marker baselines and survives batch/medication adjustment.")


def plan_blood_combos(df: pd.DataFrame, pool_cols: list[str], targets: dict[str, np.ndarray],
                      sizes: tuple[int, ...]) -> tuple[list[tuple[tuple[str, ...], str]], dict[str, list[str]]]:
    """Per-target mutual-information selection, then 2/3/4-feature permutations PER target. Returns the
    (combo, target) plan + the per-target top features. This spreads candidates across the 7 subtypes
    instead of collapsing everything onto the single most separable target."""
    Xpool = _scale(df, pool_cols)
    plan: list[tuple[tuple[str, ...], str]] = []
    per_target_top: dict[str, list[str]] = {}
    seen: set[tuple[tuple[str, ...], str]] = set()
    for t, y in targets.items():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mi = mutual_info_classif(Xpool, y, random_state=RANDOM_SEED)
        ranked = [c for c, _ in sorted(zip(pool_cols, mi), key=lambda z: z[1], reverse=True)]
        top = ranked[:MI_PER_TARGET]
        per_target_top[t] = top
        for combo in generate_blood_feature_permutations(top, sizes=sizes):
            key = (tuple(sorted(combo)), t)
            if key in seen:
                continue
            seen.add(key)
            plan.append((combo, t))
    return plan, per_target_top


def train_blood_signature_models(df: pd.DataFrame, plan: list[tuple[tuple[str, ...], str]],
                                 targets: dict[str, np.ndarray], counters: dict[str, int]
                                 ) -> list[dict[str, Any]]:
    """Primary (logistic L1) pass: full honest metric battery for each (combo, target) in the plan."""
    rows: list[dict[str, Any]] = []
    cid = 0
    for combo, tname in plan:
        y = targets[tname]
        ev = _evaluate("logistic_regression_l1", df, combo, y, N_BOOT_PRIMARY)
        counters["model_evaluations"] += 1
        counters["perm_shuffles"] += ev["n_permutations"]
        cid += 1
        rows.append({
            "candidate_id": f"BSIG-{cid:03d}", "signature_formula": _signature_formula(combo),
            "features_used": ";".join(combo), "sample_type": _sample_types(combo),
            "dynamic_condition": _dynamic_condition(combo), "target": tname,
            "algorithm": ev["algorithm"], "n_input_rows": int(len(df)),
            "n_features_tested": len(combo), "n_permutations": ev["n_permutations"],
            "cv_score": ev["cv_score"], "cv_std": ev["cv_std"],
            "bootstrap_stability": ev["bootstrap_stability"],
            "permutation_importance": ev["permutation_importance"], "ablation_drop": ev["ablation_drop"],
            "leakage_flag": ev["leakage_flag"], "confounder_flags": ev["confounder_flags"],
            "synthetic_smoke": True, "inference_source": SRC_SMOKE, "confidence_tier": SMOKE_TIER,
            "novelty_score": _novelty(combo), "known_fact_overlap": _known_overlap(combo),
            "next_experiment": NEXT_EXP,
            "why_not_trivial": (f"multivariable signature of {len(combo)} features across "
                                f"{len(set(_sample_types(combo).split('+')))} sample/context type(s); "
                                "CV/bootstrap/permutation-importance/ablation all computed — not a single "
                                "standard marker"),
            "_combo": combo,
        })
    return rows


def _trivial_and_prior_rows(df: pd.DataFrame, targets: dict[str, np.ndarray], counters: dict[str, int]
                            ) -> list[dict[str, Any]]:
    """Single standard markers (computed but KNOWN_TRIVIAL) + explicit literature/heuristic priors.
    These demonstrate the rejection rules and can NEVER enter the leaderboard."""
    rows: list[dict[str, Any]] = []
    y = targets[PRIMARY_TARGET]
    cid = 0
    for col in ("ratio_arr", "s18oxocortisol", "ratio_18oxoF_cortisol", "aldosterone", "renin",
                "potassium", "cortisol"):
        if col not in df.columns:
            continue
        X = _scale(df, [col])
        cv, cv_std, _ = _cv_auc(_make_model("logistic_regression_l1"), X, y)
        counters["model_evaluations"] += 1
        cid += 1
        s = _spec_by_col(col)
        rows.append({
            "candidate_id": f"BTRIV-{cid:03d}", "signature_formula": (s["feature_name"] if s else col),
            "features_used": col, "sample_type": (s["sample_type"] if s else "blood"),
            "dynamic_condition": "baseline", "target": PRIMARY_TARGET,
            "algorithm": "logistic_regression_l1", "n_input_rows": int(len(df)),
            "n_features_tested": 1, "n_permutations": 0,
            "cv_score": round(cv, 4) if cv == cv else float("nan"),
            "cv_std": round(cv_std, 4) if cv_std == cv_std else float("nan"),
            "bootstrap_stability": 0.0, "permutation_importance": 0.0, "ablation_drop": 0.0,
            "leakage_flag": "clean", "confounder_flags": _confounder_flags(df, y),
            "synthetic_smoke": True, "inference_source": SRC_SMOKE,
            "confidence_tier": "KNOWN_TRIVIAL_SINGLE", "novelty_score": 0.0,
            "known_fact_overlap": TRIVIAL_MARKER_TOKENS.get(col, col),
            "next_experiment": "n/a — single standard marker is already known; rejected, not a discovery",
            "why_not_trivial": "", "_combo": (col,)})
    # explicit literature-only priors (NEVER computed -> never eligible for leaderboard)
    for name, feats, overlap in [
        ("ARR>30 + suppressed renin (PA screen rule of thumb)", "ratio_arr;renin", "arr;renin"),
        ("18oxoF elevated => KCNJ5 (literature association)", "s18oxocortisol", "18-oxocortisol"),
        ("CT >1cm unilateral nodule => APA (radiology heuristic)", "ct_nodule_size", "ct_nodule_size")]:
        cid += 1
        rows.append({
            "candidate_id": f"BLIT-{cid:03d}", "signature_formula": name, "features_used": feats,
            "sample_type": "literature", "dynamic_condition": "n/a", "target": "literature_only",
            "algorithm": "none", "n_input_rows": 0, "n_features_tested": feats.count(";") + 1,
            "n_permutations": 0, "cv_score": float("nan"), "cv_std": float("nan"),
            "bootstrap_stability": float("nan"), "permutation_importance": float("nan"),
            "ablation_drop": float("nan"), "leakage_flag": "n/a", "confounder_flags": "n/a",
            "synthetic_smoke": False, "inference_source": SRC_LITERATURE,
            "confidence_tier": "LITERATURE_PRIOR", "novelty_score": 0.0, "known_fact_overlap": overlap,
            "next_experiment": "n/a — literature prior, not computed by the pipeline",
            "why_not_trivial": "", "_combo": tuple(feats.split(";"))})
    # one heuristic rule (low confidence, never computed -> never eligible)
    cid += 1
    rows.append({
        "candidate_id": f"BHEUR-{cid:03d}",
        "signature_formula": "hand-tuned weighted steroid score (expert guess, not fit)",
        "features_used": "s18oxocortisol;ratio_arr;potassium", "sample_type": "blood",
        "dynamic_condition": "baseline", "target": "KCNJ5_like", "algorithm": "heuristic",
        "n_input_rows": 0, "n_features_tested": 3, "n_permutations": 0, "cv_score": float("nan"),
        "cv_std": float("nan"), "bootstrap_stability": float("nan"),
        "permutation_importance": float("nan"), "ablation_drop": float("nan"), "leakage_flag": "n/a",
        "confounder_flags": "n/a", "synthetic_smoke": False, "inference_source": SRC_HEURISTIC,
        "confidence_tier": "HEURISTIC_LOW_CONFIDENCE", "novelty_score": 0.0, "known_fact_overlap": "",
        "next_experiment": "n/a — heuristic guess, replace with a fitted model",
        "why_not_trivial": "", "_combo": ("s18oxocortisol", "ratio_arr", "potassium")})
    return rows


def _eligible(row: dict[str, Any]) -> bool:
    """Leaderboard eligibility: computed (pipeline_computation*), not a known-trivial single, and all
    required metrics present & finite."""
    if row["inference_source"] not in LEADERBOARD_OK_SOURCES:
        return False
    if row.get("confidence_tier") == "KNOWN_TRIVIAL_SINGLE" or row["n_features_tested"] < 2:
        return False
    for k in ("n_permutations", "cv_score", "bootstrap_stability", "ablation_drop", "next_experiment",
              "inference_source"):
        v = row.get(k)
        if v is None or v == "":
            return False
        if isinstance(v, float) and v != v:  # NaN
            return False
    return True


def _model_score(cv: float, boot: float, ablation: float, perm: float, leak: str, synthetic: bool,
                 trivial: bool) -> float:
    ablation_norm = float(np.clip((ablation + 0.1) / 0.3, 0.0, 1.0))  # map [-0.1,0.2]->[0,1]
    leak_pen = 0.15 if leak == "LEAKAGE_SUSPECT" else 0.0
    synth_pen = 0.10 if synthetic else 0.0
    triv_pen = 0.25 if trivial else 0.0
    score = (0.35 * cv + 0.25 * boot + 0.20 * ablation_norm + 0.10 * perm) - leak_pen - synth_pen - triv_pen
    return round(float(score), 4)


def score_blood_signature_models(perm_rows: list[dict[str, Any]], df: pd.DataFrame,
                                 targets: dict[str, np.ndarray], counters: dict[str, int]
                                 ) -> list[dict[str, Any]]:
    """Multi-algorithm leaderboard: take the best computed combos, run every available algorithm, keep
    the algorithm that maximizes model_score, then rank."""
    eligible = [r for r in perm_rows if _eligible(r)]
    eligible.sort(key=lambda r: r["cv_score"], reverse=True)
    board: list[dict[str, Any]] = []
    for pos, r in enumerate(eligible):
        combo = r["_combo"]
        y = targets[r["target"]]
        if pos < MULTI_ALGO_TOP:
            best = None
            for algo in ALGORITHMS:
                if algo == "logistic_regression_l1":
                    ev = {"algorithm": algo, "cv_score": r["cv_score"], "cv_std": r["cv_std"],
                          "bootstrap_stability": r["bootstrap_stability"],
                          "permutation_importance": r["permutation_importance"],
                          "ablation_drop": r["ablation_drop"], "leakage_flag": r["leakage_flag"],
                          "n_permutations": r["n_permutations"]}
                else:
                    ev = _evaluate(algo, df, combo, y, N_BOOT_HEAVY)
                    counters["model_evaluations"] += 1
                    counters["perm_shuffles"] += ev.get("n_permutations", 0)
                    counters["algos_used"].add(algo)
                if ev["cv_score"] != ev["cv_score"]:
                    continue
                ms = _model_score(ev["cv_score"], ev["bootstrap_stability"], ev["ablation_drop"],
                                  ev["permutation_importance"], ev["leakage_flag"], True, False)
                if best is None or ms > best[0]:
                    best = (ms, ev)
            counters["algos_used"].add("logistic_regression_l1")
            if best is None:
                continue
            ms, ev = best
        else:
            ev = {"algorithm": r["algorithm"], "cv_score": r["cv_score"], "cv_std": r["cv_std"],
                  "bootstrap_stability": r["bootstrap_stability"],
                  "permutation_importance": r["permutation_importance"],
                  "ablation_drop": r["ablation_drop"], "leakage_flag": r["leakage_flag"],
                  "n_permutations": r["n_permutations"]}
            ms = _model_score(ev["cv_score"], ev["bootstrap_stability"], ev["ablation_drop"],
                              ev["permutation_importance"], ev["leakage_flag"], True, False)
        gene = SUBTYPE_TO_GENE.get(r["target"], "")
        co = SUBTYPE_CO_GENE.get(r["target"])
        gene_disp = (gene + ("/" + co if co else "")) if gene else "undetermined_driver"
        # TRUTH LADDER: this is a synthetic-smoke signature -> LEVEL_0, no real HLA/mutation/peptide
        truth = tl.assess_truth(synthetic_smoke=True, hla_status="MISSING_HLA",
                                mutation_status="SUBTYPE_LIKE_ONLY",
                                sequence_status="SYNTHETIC_SMOKE_SEQUENCE", kind="signature")
        board.append({
            "candidate_id": r["candidate_id"], "signature_formula": r["signature_formula"],
            "features_used": r["features_used"], "target": r["target"], "algorithm": ev["algorithm"],
            "cv_score": ev["cv_score"], "cv_std": ev["cv_std"],
            "bootstrap_stability": ev["bootstrap_stability"],
            "permutation_importance": ev["permutation_importance"], "ablation_drop": ev["ablation_drop"],
            "model_score": ms, "n_permutations": ev.get("n_permutations", r["n_permutations"]),
            "synthetic_smoke": True, "inference_source": SRC_SMOKE,
            "confidence_tier": SMOKE_TIER, "predicted_mutation_or_subtype": r["target"],
            "candidate_gene": gene_disp,
            "neoantigen_priority_group": ("A_driver_with_known_peptides" if gene in ("KCNJ5", "CACNA1D",
                                          "ATP1A1") else "B_driver_needs_window_generation" if gene
                                          else "C_no_single_driver"),
            "next_experiment": r["next_experiment"], **truth, "_combo": combo})
    board.sort(key=lambda r: (-r["model_score"], r["candidate_id"]))
    for i, r in enumerate(board, 1):
        r["rank"] = i
    return board


# =================================================================================================
# 6. BLOOD -> NEOANTIGEN BRIDGE
# =================================================================================================
_SMOKE_SEQ = {
    "KCNJ5": "M" + "ARLPQSTVWYKDEFGHIN" * 12,
    "CACNA1D": "M" + "GLVANDEFIKRSTWYQHP" * 60,
    "ATP1A1": "M" + "RWIGAILCFKDEPQSTVN" * 30,
    "ATP2B3": "M" + "GAILCFKDEPQSTVNRWY" * 30,
    "CTNNB1": "M" + "KDEPQSTVNRWYGAILCF" * 25,
}


def _synth_seq_for(gene: str, mutation: str) -> str:
    import re
    m = re.match(r"^([A-Z])(\d+)([A-Z])$", mutation)
    base = list(_SMOKE_SEQ.get(gene, "M" + "ARNDCEQGHILKMFPSTWYV" * 30))
    if m:
        wt, pos1 = m.group(1), int(m.group(2))
        while len(base) <= pos1:
            base.append("A")
        base[pos1 - 1] = wt
    return "".join(base)


def build_blood_to_neoantigen_bridge(leaderboard: list[dict[str, Any]], top: int = 15
                                     ) -> list[dict[str, Any]]:
    """Connect each top signature -> probable subtype -> candidate gene -> candidate neoantigens (real
    windows from the neoantigen branch, SMOKE sequence when no local FASTA) -> HLA + validations.

    HONEST: *_like subtype only (no exact mutation without FFPE/ddPCR/sequencing); peptide sequences are
    never invented (generated from a sequence and flagged synthetic_smoke when not a real UniProt FASTA)."""
    rows: list[dict[str, Any]] = []
    for r in leaderboard[:top]:
        subtype = r["predicted_mutation_or_subtype"]
        gene = SUBTYPE_TO_GENE.get(subtype, "")
        co = SUBTYPE_CO_GENE.get(subtype)
        genes = [g for g in (gene, co) if g]
        neo_candidates: list[str] = []
        sources: list[str] = []
        any_smoke = False
        if genes:
            for g in genes:
                for mut, kind in neo.RECURRENT_DRIVERS.get(g, [])[:3]:
                    if kind != "missense":
                        continue
                    known = neo.ALREADY_IN_PROJECT.get((g, mut))
                    real = bridge._load_local_sequence(g)
                    if known and not real:
                        neo_candidates.append(f"{g}:{mut}:{known}")
                        sources.append("ALREADY_IN_PROJECT")
                        continue
                    seq = real or _synth_seq_for(g, mut)
                    smoke = real is None
                    any_smoke = any_smoke or smoke
                    pep = bridge.generate_mutation_spanning_peptides(g, mut, protein_sequence=seq)
                    peps = pep.get("peptides", [])
                    if peps:
                        neo_candidates.append(f"{g}:{mut}:{peps[0]['peptide']}")
                        sources.append("UNIPROT_LOCAL" if real else "SYNTHETIC_SMOKE")
                    else:
                        neo_candidates.append(f"{g}:{mut}:NEEDS_SEQUENCE")
                        sources.append("NEEDS_SEQUENCE")
            gene_disp = "/".join(genes)
            mapping = (f"signature -> {subtype} (probabilistic, steroid/dynamic pattern) -> {gene_disp} "
                       "recurrent missense hotspots -> mutation-spanning peptide windows")
            neo_field = ";".join(neo_candidates[:6]) if neo_candidates else "NEEDS_SEQUENCE"
            src_field = ";".join(sorted(set(sources))) if sources else "NEEDS_SEQUENCE"
        else:
            gene_disp = "no_single_somatic_driver"
            mapping = (f"signature -> {subtype}: bilateral/hyperplasia pattern has NO single somatic "
                       "driver expected -> no patient-specific neoantigen; population/germline workup")
            neo_field = ("computational explanation: no recurrent somatic driver -> neoantigen branch "
                         "not applicable; needs FFPE to exclude a focal APCC")
            src_field = "NOT_APPLICABLE"
            any_smoke = False
        # TRUTH LADDER (peptide context): the engine cohort is synthetic -> LEVEL_0 regardless. We still
        # record the honest sequence/mutation provenance per row.
        if not genes:
            mut_status, seq_status = "MISSING_MUTATION_CONFIRMATION", "MISSING_SEQUENCE"
        elif "SYNTHETIC_SMOKE" in src_field:
            mut_status, seq_status = "SUBTYPE_LIKE_ONLY", "SYNTHETIC_SMOKE_SEQUENCE"
        elif "UNIPROT_LOCAL" in src_field or "ALREADY_IN_PROJECT" in src_field:
            mut_status, seq_status = "SUBTYPE_LIKE_ONLY", "REAL_UNIPROT_SEQUENCE"
        else:
            mut_status, seq_status = "SUBTYPE_LIKE_ONLY", "MISSING_SEQUENCE"
        truth = tl.assess_truth(synthetic_smoke=True, hla_status="MISSING_HLA",
                                mutation_status=mut_status, sequence_status=seq_status,
                                netmhcpan_status="NEEDS_NETMHCPAN", mhcflurry_status="NEEDS_MHCFLURRY",
                                blast_status="NEEDS_BLAST", ms_status="NEEDS_MS",
                                tcell_status="NEEDS_TCELL", kind="neoantigen")
        rows.append({
            "candidate_id": r["candidate_id"], "signature_formula": r["signature_formula"],
            "features_used": r["features_used"], "predicted_mutation_or_subtype": subtype,
            "candidate_gene": gene_disp, "neoantigen_candidates": neo_field,
            "neoantigen_source": src_field, "hla_needed": "NEEDS_HLA_TYPING",
            "needs_netmhcpan": "yes", "needs_blast": "yes", "needs_ms": "yes", "needs_tcell": "yes",
            "mutation_mapping_logic": mapping, "inference_source": SRC_SMOKE,
            "synthetic_smoke": bool(any_smoke), "confidence_tier": SMOKE_TIER,
            "next_experiment": ("Confirm subtype on FFPE/ddPCR -> HLA-type the patient -> NetMHCpan/"
                                "MHCflurry on real UniProt windows -> MS-immunopeptidomics -> T-cell assay"),
            "why_this_matters": ("a non-invasive signature that narrows the probable driver focuses which "
                                 "neoantigen panel to even consider, before any invasive tissue step"),
            "do_not_overclaim": ("PROBABLE subtype only — NOT a confirmed mutation; no exact variant "
                                 "without FFPE/ddPCR/sequencing; predicted != presented != safe; no therapy"),
            **truth,
        })
    return rows


# =================================================================================================
# 7. WRITE + MANIFEST
# =================================================================================================
PERM_COLUMNS = ["candidate_id", "signature_formula", "features_used", "sample_type", "dynamic_condition",
                "target", "algorithm", "n_input_rows", "n_features_tested", "n_permutations", "cv_score",
                "cv_std", "bootstrap_stability", "permutation_importance", "ablation_drop", "leakage_flag",
                "confounder_flags", "synthetic_smoke", "inference_source", "confidence_tier",
                "novelty_score", "known_fact_overlap", "next_experiment", "why_not_trivial"]
LEADER_COLUMNS = ["rank", "candidate_id", "signature_formula", "features_used", "target", "algorithm",
                  "cv_score", "cv_std", "bootstrap_stability", "permutation_importance", "ablation_drop",
                  "n_permutations", "model_score", "synthetic_smoke", "inference_source", "confidence_tier",
                  "predicted_mutation_or_subtype", "candidate_gene", "neoantigen_priority_group",
                  "next_experiment"] + tl.TRUTH_COLUMNS
BRIDGE_COLUMNS = ["candidate_id", "signature_formula", "features_used", "predicted_mutation_or_subtype",
                  "candidate_gene", "neoantigen_candidates", "neoantigen_source", "hla_needed",
                  "needs_netmhcpan", "needs_blast", "needs_ms", "needs_tcell", "mutation_mapping_logic",
                  "inference_source", "synthetic_smoke", "confidence_tier", "next_experiment",
                  "why_this_matters", "do_not_overclaim"] + tl.TRUTH_COLUMNS


def _write_csv(path: Path, rows: list[dict[str, Any]], header: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def run_blood_signature_permutation_engine(out_dir: Path | None = None, *, n: int = 150,
                                           sizes: tuple[int, ...] = (2, 3, 4)) -> dict[str, Any]:
    """Public entry point. Runs the whole COMPUTE-ONLY engine and writes the 5 contract files."""
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)

    algorithms_attempted = list(ALGORITHMS)
    if not _SKLEARN:
        manifest = {"generated_at": datetime.now().isoformat(timespec="seconds"),
                    "input_mode": "synthetic_smoke", "synthetic_smoke": True, "random_seed": RANDOM_SEED,
                    "algorithms_attempted": algorithms_attempted, "algorithms_available": [],
                    "algorithms_unavailable": algorithms_attempted,
                    "honesty_warning": "sklearn unavailable -> NO compute performed; nothing written."}
        (out_dir / "blood_signature_compute_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        return manifest

    counters: dict[str, Any] = {"model_evaluations": 0, "perm_shuffles": 0,
                                "algos_used": set()}
    # 1) search space + dataset
    search_space = build_blood_signature_search_space()
    cohort = make_blood_cohort(n=n)
    df = derive_blood_features(cohort)
    targets = build_targets(cohort)
    pool_specs = _permutation_pool()
    pool_cols = [s["col"] for s in pool_specs]

    # 2+3) per-target mutual-information selection -> 2/3/4-feature permutations PER target
    plan, per_target_top = plan_blood_combos(df, pool_cols, targets, sizes)
    combos = sorted({tuple(sorted(c)) for c, _ in plan})

    # 4) primary training pass (+ trivial/literature/heuristic rejection rows)
    perm_rows = train_blood_signature_models(df, plan, targets, counters)
    reject_rows = _trivial_and_prior_rows(df, targets, counters)
    all_perm_rows = perm_rows + reject_rows

    # 5) leaderboard (multi-algorithm) + bridge
    leaderboard = score_blood_signature_models(perm_rows, df, targets, counters)
    bridge_rows = build_blood_to_neoantigen_bridge(leaderboard)

    # 6) write the 5 contract files
    _write_csv(out_dir / "blood_signature_search_space.csv", search_space, _SEARCH_SPACE_COLUMNS)
    _write_csv(out_dir / "blood_signature_permutation_results.csv", all_perm_rows, PERM_COLUMNS)
    _write_csv(out_dir / "blood_signature_model_leaderboard.csv", leaderboard, LEADER_COLUMNS)
    _write_csv(out_dir / "blood_to_neoantigen_signature_bridge.csv", bridge_rows, BRIDGE_COLUMNS)

    n_raw = sum(1 for s in FEATURE_SPECS if s["raw_or_derived"] == "raw")
    n_derived = sum(1 for s in FEATURE_SPECS if s["raw_or_derived"] == "derived")
    algos_used = sorted(counters["algos_used"]) or ["logistic_regression_l1"]
    files_written = ["blood_signature_search_space.csv", "blood_signature_permutation_results.csv",
                     "blood_signature_model_leaderboard.csv", "blood_to_neoantigen_signature_bridge.csv",
                     "blood_signature_compute_manifest.json"]
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "input_mode": "synthetic_smoke",
        "synthetic_smoke": True,
        "random_seed": RANDOM_SEED,
        "n_input_rows": int(len(df)),
        "n_raw_features": n_raw,
        "n_derived_features": n_derived,
        "n_total_features": len(FEATURE_SPECS),
        "n_permutable_features": len(pool_cols),
        "mi_top_features_per_target": per_target_top,
        "n_signature_candidates": len(plan),
        "n_feature_combinations": len(combos),
        "n_permutations": int(counters["perm_shuffles"]),
        "n_models_trained": int(counters["model_evaluations"]),
        "algorithms_attempted": algorithms_attempted,
        "algorithms_available": algos_used,
        "algorithms_unavailable": [a for a in algorithms_attempted if a not in algos_used],
        "score_formula": SCORE_FORMULA,
        "targets": TARGETS,
        "n_leaderboard": len(leaderboard),
        "n_rejected_trivial_or_prior": len(reject_rows),
        "truth_ladder_levels": tl.LEVELS,
        "truth_ladder_leaderboard": tl.count_by_level(leaderboard),
        "truth_ladder_bridge": tl.count_by_level(bridge_rows),
        "truth_ladder_gate": ("synthetic-smoke cohort -> 100% LEVEL_0; nothing reaches LEVEL_3 (needs real "
                              "HLA + FFPE/ddPCR mutation), LEVEL_4 (needs MS) or LEVEL_5 (needs T-cell). "
                              "No candidate may be called strong/validated/ready/lab-ready below LEVEL_3."),
        "top10_candidate_ids": [r["candidate_id"] for r in leaderboard[:10]],
        "top10_signatures": [{"candidate_id": r["candidate_id"], "signature": r["signature_formula"],
                              "target": r["target"], "algorithm": r["algorithm"],
                              "cv_score": r["cv_score"], "bootstrap_stability": r["bootstrap_stability"],
                              "ablation_drop": r["ablation_drop"], "model_score": r["model_score"]}
                             for r in leaderboard[:10]],
        "top10_bridge": [{"candidate_id": b["candidate_id"],
                          "predicted_mutation_or_subtype": b["predicted_mutation_or_subtype"],
                          "candidate_gene": b["candidate_gene"],
                          "neoantigen_candidates": b["neoantigen_candidates"][:80]}
                         for b in bridge_rows[:10]],
        "files_written": files_written,
        "guard": dict(GUARD),
        "tests_run": "python -m pytest -q tests/test_blood_signature_compute_engine.py",
        "honesty_warning": ("COMPUTE-ONLY on a DETERMINISTIC SYNTHETIC SMOKE cohort (random_seed=0): every "
                            "row is inference_source=pipeline_computation_synthetic_smoke / "
                            "confidence_tier=SMOKE_ONLY_NOT_BIOLOGICAL_RESULT. NOT a biological result. "
                            "Single standard markers (ARR/18oxoF/...) and literature/heuristic priors are "
                            "rejected and can never enter the leaderboard. The bridge emits *_like subtypes "
                            "only — no exact mutation without FFPE/ddPCR/sequencing. No dose/human use/"
                            "therapy/vector/cure; predicted != presented != safe."),
    }
    (out_dir / "blood_signature_compute_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    manifest["out_dir"] = str(out_dir)
    return manifest


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="APA blood/urine/saliva COMPUTE-ONLY signature engine")
    ap.add_argument("--out", default=str(REPORTS))
    ap.add_argument("--n", type=int, default=150)
    args = ap.parse_args(argv)
    man = run_blood_signature_permutation_engine(Path(args.out), n=args.n)
    if not man.get("n_leaderboard"):
        print("[blood-engine] sklearn unavailable or no compute performed; see manifest.")
        return 2
    print(f"[blood-engine] features={man['n_total_features']} permutable={man['n_permutable_features']} "
          f"combos={man['n_feature_combinations']} permutations={man['n_permutations']} "
          f"models={man['n_models_trained']}")
    print(f"[blood-engine] leaderboard={man['n_leaderboard']} rejected={man['n_rejected_trivial_or_prior']} "
          f"algos={man['algorithms_available']}")
    for r in man["top10_signatures"][:5]:
        print(f"[blood-engine] {r['candidate_id']} [{r['target']}/{r['algorithm']}] "
              f"cv={r['cv_score']} boot={r['bootstrap_stability']} abl={r['ablation_drop']} "
              f"score={r['model_score']} :: {r['signature']}")
    print(f"[blood-engine] files -> {man['out_dir']}")
    print("[blood-engine] honest: SYNTHETIC SMOKE; no biological result; *_like only; no exact mutation "
          "without FFPE/ddPCR; no dose/human use/therapy/cure.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
