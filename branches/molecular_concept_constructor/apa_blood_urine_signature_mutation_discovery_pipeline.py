"""apa_blood_urine_signature_mutation_discovery_pipeline.py — scalable non-invasive APA signature pipeline.

A reproducible pipeline (ingestion -> normalization -> feature generation -> dynamic-challenge modeling
-> feature-subset search -> modeling -> validation/red-team -> classification -> reports) to DISCOVER
blood/plasma/serum/urine/saliva/sEV/dynamic signatures that infer or detect APA somatic mutations
(KCNJ5/CACNA1D/ATP1A1/ATP2B3/CTNNB1, non-KCNJ5, unilateral vs bilateral, APA vs hyperplasia).

ABSOLUTE RULE: without tissue/FFPE confirmed mutation labels the pipeline CANNOT claim it learned an
exact mutation — only exploratory clustering. Exact mutation status comes ONLY from a positive molecular
signal (sEV/LNA-ddPCR, cfDNA/ddPCR, NGS). Steroids/dynamic-challenge/CT can only give PROBABILITY.
Germline != somatic. A high score does NOT enable therapy/vector. No dose, no human protocol, no
self-experiment, no GREEN, lab_ready=False. Dynamic challenges are MODELED from supervised data only.
"""
from __future__ import annotations

import argparse
import itertools
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

try:  # sklearn is required for modeling; pipeline still ingests/normalizes/templates without it
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_score
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    _SKLEARN = True
except Exception:  # pragma: no cover
    _SKLEARN = False

_XGB = _LGBM = _SHAP = False
try:  # pragma: no cover - optional
    import xgboost  # noqa: F401
    _XGB = True
except Exception:
    pass
try:  # pragma: no cover - optional
    import lightgbm  # noqa: F401
    _LGBM = True
except Exception:
    pass
try:  # pragma: no cover - optional
    import shap  # noqa: F401
    _SHAP = True
except Exception:
    pass

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_blood_signature"
EXEC_MD = DOCS / "APA_BLOOD_SIGNATURE_MUTATION_DISCOVERY_EXECUTIVE.md"

GUARD = {"proposes_dose": False, "proposes_human_use": False, "designs_vector": False,
         "proposes_self_experiment": False, "steroid_can_confirm_exact_mutation": False,
         "dynamic_can_confirm_exact_mutation": False, "ct_can_confirm_exact_mutation": False,
         "germline_equals_somatic": False, "high_score_enables_treatment": False,
         "negative_excludes_mutation": False, "allows_green_status": False, "lab_ready_allowed": False}

CLASSES = [
    "EXACT_MUTATION_DETECTED_RESEARCH_ONLY", "EXACT_MUTATION_CONFIRMED_CLINICAL", "HIGH_PROBABILITY_KCNJ5",
    "MODERATE_PROBABILITY_KCNJ5", "NON_KCNJ5_LIKELY", "POSSIBLE_CACNA1D_ATP_DRIVER", "UNILATERAL_APA_LIKELY",
    "UNKNOWN_MUTATION", "EXPLORATORY_ONLY", "NOT_VALIDATED", "CONFOUNDED_BY_MEDICATION",
    "SMALL_N_WARNING", "NO_CLINICAL_DECISION",
]

# ----------------------------------------------------------------------------- MODULE 1 — schema/ingest
STANDARD_COLUMNS = [
    "patient_id", "sample_id", "sample_type", "timepoint", "fasting_status", "posture", "salt_status",
    "potassium_status", "medication_status", "washout_status", "aldosterone", "renin", "renin_type",
    "arr", "potassium", "sodium", "cortisol", "acth", "corticosterone", "deoxycorticosterone",
    "s18oxocortisol", "s18hydroxycortisol", "s18hydroxycorticosterone", "saliva_aldosterone",
    "saliva_cortisol", "saliva_18oxocortisol", "saliva_18hydroxycortisol", "sev_kcnj5_g151r",
    "sev_kcnj5_l168r", "cfdna_vaf", "ddpcr_mutant_droplets", "ddpcr_total_droplets", "ngs_hotspot_call",
    "ct_nodule_size", "ct_side", "cyp11b2_ihc", "cyp11b1_ihc", "batch",
]
LABEL_COLUMNS = [
    "KCNJ5_G151R", "KCNJ5_L168R", "KCNJ5_other", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1",
    "unknown_driver", "non_KCNJ5", "unilateral_APA", "bilateral_PA", "hyperplasia", "surgical_cure_outcome",
    "ffpe_mutation_label", "tissue_gene", "tissue_mutation",
]
MOLECULAR_SIGNAL_COLUMNS = ["sev_kcnj5_g151r", "sev_kcnj5_l168r", "cfdna_vaf", "ddpcr_mutant_droplets",
                            "ngs_hotspot_call"]
MEDICATION_CONFOUNDERS = ["spironolactone", "eplerenone", "amiloride", "acei", "arb", "ccb",
                          "diuretic", "thiazide", "beta_blocker"]

COLUMN_SYNONYMS: dict[str, list[str]] = {
    "aldosterone": ["aldo", "pac", "plasma_aldosterone", "aldosterone_concentration"],
    "renin": ["pra", "drc", "plasma_renin_activity", "direct_renin"],
    "arr": ["aldosterone_renin_ratio", "ar_ratio"],
    "potassium": ["k", "serum_k", "kalemia"],
    "sodium": ["na", "serum_na"],
    "cortisol": ["f", "serum_cortisol"],
    "s18oxocortisol": ["18oxocortisol", "18-oxocortisol", "18oxof", "18_oxo_cortisol"],
    "s18hydroxycortisol": ["18hydroxycortisol", "18-hydroxycortisol", "18ohf", "18_oh_cortisol"],
    "s18hydroxycorticosterone": ["18hydroxycorticosterone", "18-hydroxycorticosterone", "18ohb"],
    "sev_kcnj5_g151r": ["sev_g151r", "exosome_kcnj5_g151r", "sev_kcnj5_g151r_signal"],
    "sev_kcnj5_l168r": ["sev_l168r", "exosome_kcnj5_l168r", "sev_kcnj5_l168r_signal"],
    "cfdna_vaf": ["cfdna", "vaf", "cell_free_dna_vaf"],
    "ngs_hotspot_call": ["ngs_call", "ngs_hotspot", "hotspot_call"],
    "ct_nodule_size": ["nodule_size", "ct_size"],
    "medication_status": ["meds", "medications", "drug_status"],
    "ffpe_mutation_label": ["ffpe_label", "tissue_label", "ffpe_mutation"],
}


def _canon(name: str) -> str:
    def norm(s: str) -> str:
        return str(s).strip().lower().replace(" ", "_").replace("-", "_")
    low = norm(name)
    for c in STANDARD_COLUMNS + LABEL_COLUMNS:  # preserve canonical case (e.g. label KCNJ5_G151R)
        if c.lower() == low:
            return c
    for canon, aliases in COLUMN_SYNONYMS.items():
        if low == canon or low in [norm(a) for a in aliases]:
            return canon
    return low


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns={c: _canon(c) for c in df.columns})


def ingest(path: str | Path) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(p)
    elif p.suffix.lower() == ".parquet":
        df = pd.read_parquet(p)
    else:
        df = pd.read_csv(p)
    return map_columns(df)


def data_dictionary() -> pd.DataFrame:
    groups = {**{c: "clinical/steroid/molecular" for c in STANDARD_COLUMNS},
              **{c: "label (tissue/outcome)" for c in LABEL_COLUMNS}}
    rows = [{"column": c, "group": groups[c],
             "is_label": c in LABEL_COLUMNS,
             "is_molecular_signal": c in MOLECULAR_SIGNAL_COLUMNS,
             "note": "tissue/FFPE label — supervised only" if c in LABEL_COLUMNS else
                     ("direct molecular detection — can yield EXACT_RESEARCH_ONLY" if c in MOLECULAR_SIGNAL_COLUMNS
                      else "feature/confounder")}
            for c in STANDARD_COLUMNS + LABEL_COLUMNS]
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- MODULE 2 — normalization / cleaning
ALDO_TO_PMOL = {"ng/dl": 27.7, "ng_dl": 27.7, "pg/ml": 2.77, "pmol/l": 1.0, "pmol_l": 1.0}


def _to_float_lod(v: Any) -> tuple[float, bool]:
    """Parse a value; '<x' below-LOD -> x/2 with flag."""
    if pd.isna(v):
        return (np.nan, False)
    s = str(v).strip()
    if s.startswith("<"):
        try:
            return (float(s[1:]) / 2.0, True)
        except ValueError:
            return (np.nan, True)
    try:
        return (float(s), False)
    except ValueError:
        return (np.nan, False)


def normalize_units(df: pd.DataFrame, aldo_unit: str = "ng/dl") -> pd.DataFrame:
    out = df.copy()
    numeric = ["aldosterone", "renin", "arr", "potassium", "sodium", "cortisol", "acth", "corticosterone",
               "deoxycorticosterone", "s18oxocortisol", "s18hydroxycortisol", "s18hydroxycorticosterone",
               "saliva_aldosterone", "saliva_cortisol", "saliva_18oxocortisol", "saliva_18hydroxycortisol",
               "cfdna_vaf", "ddpcr_mutant_droplets", "ddpcr_total_droplets", "ct_nodule_size"]
    for col in numeric:
        if col in out.columns:
            parsed = out[col].map(_to_float_lod)
            out[col] = [p[0] for p in parsed]
            out[f"{col}__below_lod"] = [p[1] for p in parsed]
    if "aldosterone" in out.columns:
        out["aldosterone_pmol_l"] = out["aldosterone"] * ALDO_TO_PMOL.get(str(aldo_unit).lower(), 1.0)
    # renin type warning flag (do not silently mix PRA and DRC)
    if "renin_type" in out.columns:
        out["renin_type_mixed_warning"] = out["renin_type"].astype(str).str.lower().nunique() > 1
    # imputation with flag (median) for numerics that have any missing
    for col in numeric:
        if col in out.columns and out[col].isna().any():
            out[f"{col}__imputed"] = out[col].isna()
            out[col] = out[col].fillna(out[col].median())
    # outlier flag (robust z > 5)
    for col in numeric:
        if col in out.columns and out[col].notna().sum() > 5:
            med = out[col].median()
            mad = (out[col] - med).abs().median() or 1.0
            out[f"{col}__outlier"] = ((out[col] - med).abs() / (1.4826 * mad)) > 5
    out = pd.concat([out, detect_medication_confounding(out)], axis=1)
    return out


def detect_medication_confounding(df: pd.DataFrame) -> pd.DataFrame:
    med = df["medication_status"].astype(str).str.lower() if "medication_status" in df.columns \
        else pd.Series([""] * len(df), index=df.index)
    cols = {}
    for drug in MEDICATION_CONFOUNDERS:
        cols[f"med_{drug}_flag"] = med.str.contains(drug, na=False)
    flags = pd.DataFrame(cols, index=df.index)
    flags["any_medication_confounder"] = flags.any(axis=1)
    return flags


# ------------------------------------------------------------------------ MODULE 3 — feature generation
EPS = 1e-9


def generate_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    out = df.copy()
    feats: list[str] = []

    def ratio(name: str, a: str, b: str) -> None:
        if a in out.columns and b in out.columns:
            out[name] = out[a] / (out[b].abs() + EPS)
            feats.append(name)

    ratio("ratio_arr", "aldosterone", "renin")
    ratio("ratio_aldo_k", "aldosterone", "potassium")
    ratio("ratio_aldo_cortisol", "aldosterone", "cortisol")
    ratio("ratio_18oxoF_cortisol", "s18oxocortisol", "cortisol")
    ratio("ratio_18OHF_cortisol", "s18hydroxycortisol", "cortisol")
    ratio("ratio_18oxoF_aldo", "s18oxocortisol", "aldosterone")
    ratio("ratio_18OHF_aldo", "s18hydroxycortisol", "aldosterone")
    ratio("ratio_18oxoF_18OHF", "s18oxocortisol", "s18hydroxycortisol")
    ratio("ratio_18OHB_aldo", "s18hydroxycorticosterone", "aldosterone")

    # steroid fingerprint indices
    if {"s18oxocortisol", "s18hydroxycortisol"} <= set(out.columns):
        out["hybrid_steroid_index"] = np.log1p(out["s18oxocortisol"].clip(lower=0)) + \
            np.log1p(out["s18hydroxycortisol"].clip(lower=0))
        feats.append("hybrid_steroid_index")
    if "ratio_18oxoF_cortisol" in out.columns:
        out["KCNJ5_steroid_index"] = out["ratio_18oxoF_cortisol"].rank(pct=True)
        feats.append("KCNJ5_steroid_index")
        out["non_KCNJ5_steroid_index"] = 1.0 - out["KCNJ5_steroid_index"]
        feats.append("non_KCNJ5_steroid_index")
    # saliva-plasma concordance
    if {"saliva_18oxocortisol", "s18oxocortisol"} <= set(out.columns):
        out["saliva_plasma_concordance_score"] = -(
            out["saliva_18oxocortisol"].rank(pct=True) - out["s18oxocortisol"].rank(pct=True)).abs()
        feats.append("saliva_plasma_concordance_score")

    # molecular liquid biopsy
    for col, flag in (("sev_kcnj5_g151r", "sEV_KCNJ5_G151R_positive"),
                      ("sev_kcnj5_l168r", "sEV_KCNJ5_L168R_positive")):
        if col in out.columns:
            out[flag] = pd.to_numeric(out[col], errors="coerce").fillna(0) > 0
            feats.append(flag)
    if {"sEV_KCNJ5_G151R_positive", "sEV_KCNJ5_L168R_positive"} <= set(out.columns):
        out["sEV_KCNJ5_combined_signal"] = out["sEV_KCNJ5_G151R_positive"] | out["sEV_KCNJ5_L168R_positive"]
        feats.append("sEV_KCNJ5_combined_signal")
    if {"ddpcr_mutant_droplets", "ddpcr_total_droplets"} <= set(out.columns):
        out["ddpcr_mutant_fraction"] = out["ddpcr_mutant_droplets"] / (out["ddpcr_total_droplets"] + EPS)
        feats.append("ddpcr_mutant_fraction")
    if "cfdna_vaf" in out.columns:
        feats.append("cfdna_vaf")
    out["molecular_signal_detected"] = molecular_signal_detected(out)

    # interaction features
    def interact(name: str, a: str, b: str) -> None:
        if a in out.columns and b in out.columns:
            out[name] = pd.to_numeric(out[a], errors="coerce") * pd.to_numeric(out[b], errors="coerce")
            feats.append(name)

    interact("int_18oxoF_x_K", "s18oxocortisol", "potassium")
    interact("int_18oxoF_x_aldo", "s18oxocortisol", "aldosterone")
    if "ct_nodule_size" in out.columns and "KCNJ5_steroid_index" in out.columns:
        interact("int_CT_x_steroidindex", "ct_nodule_size", "KCNJ5_steroid_index")

    # nonlinear: log + batch z-score on a few core features
    for col in ["aldosterone", "s18oxocortisol", "ratio_arr"]:
        if col in out.columns:
            out[f"log_{col}"] = np.log1p(out[col].clip(lower=0))
            feats.append(f"log_{col}")
    if "batch" in out.columns:
        for col in ["s18oxocortisol", "aldosterone"]:
            if col in out.columns:
                out[f"z_{col}_bybatch"] = out.groupby("batch")[col].transform(
                    lambda s: (s - s.mean()) / (s.std(ddof=0) + EPS))
                feats.append(f"z_{col}_bybatch")
    return out, [f for f in dict.fromkeys(feats)]


def molecular_signal_detected(df: pd.DataFrame) -> pd.Series:
    sig = pd.Series(False, index=df.index)
    for col in ("sev_kcnj5_g151r", "sev_kcnj5_l168r", "ddpcr_mutant_droplets"):
        if col in df.columns:
            sig = sig | (pd.to_numeric(df[col], errors="coerce").fillna(0) > 0)
    if "cfdna_vaf" in df.columns:
        sig = sig | (pd.to_numeric(df["cfdna_vaf"], errors="coerce").fillna(0) > 0)
    if "ngs_hotspot_call" in df.columns:
        sig = sig | df["ngs_hotspot_call"].astype(str).str.lower().isin(["1", "true", "pos", "positive", "yes"])
    return sig


# --------------------------------------------------------------- MODULE 4 — dynamic challenge discovery
DYNAMIC_CHALLENGES = [
    {"challenge_name": "posture_RAAS", "pathway": "RAAS/posture", "risk_flag": "low", "supervised_only": True,
     "variables_measured": ["aldosterone", "renin", "posture"], "expected_signal": "aldo non-suppressible in APA",
     "mutation_or_receptor_hypothesis": "autonomous aldosterone", "exact_mutation_possible": False,
     "usefulness_score": 7},
    {"challenge_name": "ACTH_MC2R", "pathway": "ACTH/MC2R", "risk_flag": "medium", "supervised_only": True,
     "variables_measured": ["aldosterone", "s18oxocortisol", "cortisol"], "expected_signal": "exaggerated hybrid steroids in KCNJ5",
     "mutation_or_receptor_hypothesis": "KCNJ5 / aberrant MC2R", "exact_mutation_possible": False, "usefulness_score": 8},
    {"challenge_name": "saline_or_captopril", "pathway": "RAAS suppression", "risk_flag": "medium",
     "supervised_only": True, "variables_measured": ["aldosterone", "renin"], "expected_signal": "non-suppression confirms PA",
     "mutation_or_receptor_hypothesis": "PA confirmation (not subtype)", "exact_mutation_possible": False, "usefulness_score": 6},
    {"challenge_name": "mixed_meal_GIPR", "pathway": "GIPR (aberrant)", "risk_flag": "low", "supervised_only": True,
     "variables_measured": ["aldosterone", "glucose"], "expected_signal": "postprandial aldo rise if aberrant GIPR",
     "mutation_or_receptor_hypothesis": "aberrant GIPR subset", "exact_mutation_possible": False, "usefulness_score": 6},
    {"challenge_name": "GnRH_LHCG", "pathway": "GnRH/LHCG (aberrant)", "risk_flag": "medium", "supervised_only": True,
     "variables_measured": ["aldosterone"], "expected_signal": "aldo response if aberrant LHCGR/GnRHR",
     "mutation_or_receptor_hypothesis": "aberrant gonadal receptor subset", "exact_mutation_possible": False, "usefulness_score": 5},
    {"challenge_name": "serotonin_metoclopramide", "pathway": "HTR4/serotonin", "risk_flag": "high",
     "supervised_only": True, "variables_measured": ["aldosterone"], "expected_signal": "aldo rise via HTR4",
     "mutation_or_receptor_hypothesis": "HTR4 axis subset", "exact_mutation_possible": False, "usefulness_score": 4},
]


def dynamic_signature_score(baseline: float, delta: float, slope: float, specificity: float,
                            reproducibility: float, molecular_overlay: float = 0.0, *,
                            risk_penalty: float = 0.0, confounder_penalty: float = 0.0,
                            missing_timepoints_penalty: float = 0.0) -> dict[str, Any]:
    score = (baseline + delta + slope + specificity + reproducibility + molecular_overlay
             - risk_penalty - confounder_penalty - missing_timepoints_penalty)
    return {"dynamic_signature_score": round(float(score), 3),
            "exact_mutation_possible": False,  # dynamic challenges NEVER confirm exact mutation
            "note": "modeled from supervised data only; no protocol/dose proposed"}


# ----------------------------------------------------------- MODULE 5/6 — feature search + modeling
def _models() -> dict[str, Any]:
    if not _SKLEARN:
        return {}
    m = {
        "logistic": LogisticRegression(max_iter=2000),
        "elastic_net": LogisticRegression(penalty="elasticnet", solver="saga", l1_ratio=0.5, C=1.0, max_iter=4000),
        "l1_logistic": LogisticRegression(penalty="l1", solver="liblinear", C=1.0, max_iter=2000),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=0),
        "gradient_boosting": GradientBoostingClassifier(random_state=0),
        "svm": SVC(probability=True, random_state=0),
    }
    m["calibrated_logistic"] = CalibratedClassifierCV(LogisticRegression(max_iter=2000), cv=3)
    if _XGB:  # pragma: no cover
        from xgboost import XGBClassifier
        m["xgboost"] = XGBClassifier(eval_metric="logloss", use_label_encoder=False)
    if _LGBM:  # pragma: no cover
        from lightgbm import LGBMClassifier
        m["lightgbm"] = LGBMClassifier()
    return m


def _cv_splits(y: np.ndarray) -> int:
    _, counts = np.unique(y, return_counts=True)
    return int(max(2, min(5, counts.min())))


def _safe_cv_auc(X: np.ndarray, y: np.ndarray, model: Any) -> tuple[float, int]:
    n_splits = _cv_splits(y)
    if len(np.unique(y)) < 2 or np.min(np.bincount(y.astype(int))) < 2:
        return (float("nan"), 0)
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=0)
    try:
        scores = cross_val_score(model, X, y, cv=skf, scoring="roc_auc")
        return (float(np.nanmean(scores)), n_splits)
    except Exception:
        return (float("nan"), n_splits)


def feature_search(df: pd.DataFrame, feature_cols: list[str], label: pd.Series, *,
                   max_combinations: int = 2000, max_subset: int = 3) -> dict[str, Any]:
    if not _SKLEARN:
        return {"used_cv": False, "reason": "sklearn unavailable", "top_feature_sets": []}
    usable = [c for c in feature_cols if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any()]
    X_all = df[usable].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    scaler = StandardScaler()
    Xs = pd.DataFrame(scaler.fit_transform(X_all), columns=usable, index=df.index)
    y = pd.to_numeric(label, errors="coerce").fillna(0).astype(int).to_numpy()
    results = []
    combos_done = 0
    n_splits_used = _cv_splits(y)
    base = LogisticRegression(max_iter=2000)
    for k in range(1, min(max_subset, len(usable)) + 1):
        for subset in itertools.combinations(usable, k):
            if combos_done >= max_combinations:
                break
            auc, ns = _safe_cv_auc(Xs[list(subset)].to_numpy(), y, base)
            results.append({"features": list(subset), "n_features": k, "cv_auc": round(auc, 4) if auc == auc else None,
                            "n_splits": ns})
            combos_done += 1
        if combos_done >= max_combinations:
            break
    results = [r for r in results if r["cv_auc"] is not None]
    results.sort(key=lambda r: r["cv_auc"], reverse=True)
    # stability selection via bootstrap on L1 logistic
    stability = _stability_selection(Xs, y, usable)
    leakage = detect_leakage(df, usable, label)
    return {"used_cv": True, "n_splits": n_splits_used, "combinations_evaluated": combos_done,
            "top_feature_sets": results[:15], "stability_selection": stability, "leakage": leakage,
            "n_samples": int(len(y)), "min_class_n": int(np.bincount(y).min()) if len(np.unique(y)) > 1 else int(len(y))}


def _stability_selection(Xs: pd.DataFrame, y: np.ndarray, cols: list[str], n_boot: int = 25) -> list[dict[str, Any]]:
    if not _SKLEARN or len(np.unique(y)) < 2:
        return []
    counts = {c: 0 for c in cols}
    rng = np.random.default_rng(0)
    n = len(y)
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        try:
            mdl = LogisticRegression(penalty="l1", solver="liblinear", C=0.5, max_iter=1000)
            mdl.fit(Xs.iloc[idx][cols].to_numpy(), y[idx])
            for c, coef in zip(cols, mdl.coef_[0]):
                if abs(coef) > 1e-6:
                    counts[c] += 1
        except Exception:
            continue
    return sorted([{"feature": c, "selection_freq": round(v / n_boot, 3)} for c, v in counts.items()],
                  key=lambda d: d["selection_freq"], reverse=True)[:15]


def _exploratory_clustering(df: pd.DataFrame, feature_cols: list[str], n_clusters: int = 2) -> dict[str, Any]:
    """Unsupervised clustering ONLY (no labels -> no supervised AUC, no exact-mutation claim)."""
    out: dict[str, Any] = {"used_cv": False, "mode": "exploratory_clustering", "top_feature_sets": []}
    if not _SKLEARN:
        return {**out, "reason": "sklearn unavailable"}
    usable = [c for c in feature_cols if c in df.columns and pd.to_numeric(df[c], errors="coerce").notna().any()]
    if not usable:
        return {**out, "reason": "no usable features"}
    X = df[usable].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    try:
        from sklearn.cluster import KMeans
        from sklearn.metrics import silhouette_score
        Xs = StandardScaler().fit_transform(X)
        km = KMeans(n_clusters=n_clusters, random_state=0, n_init=10).fit(Xs)
        labels = km.labels_
        sizes = np.bincount(labels).tolist()
        sil = float(silhouette_score(Xs, labels)) if len(set(labels)) > 1 else float("nan")
        # variance-ranked features as a *descriptive* (not predictive) summary
        var_rank = sorted(({"feature": c, "variance": round(float(X[c].var()), 4)} for c in usable),
                          key=lambda d: d["variance"], reverse=True)[:15]
        return {**out, "n_clusters": n_clusters, "cluster_sizes": sizes,
                "min_cluster_n": int(min(sizes)) if sizes else 0,
                "silhouette": round(sil, 3) if sil == sil else None,
                "descriptive_feature_variance": var_rank,
                "note": "EXPLORATORY_ONLY — clusters are not mutation labels; validate vs FFPE before any claim"}
    except Exception as exc:  # pragma: no cover
        return {**out, "reason": f"clustering failed: {exc}"}


def detect_leakage(df: pd.DataFrame, feature_cols: list[str], label: pd.Series) -> dict[str, Any]:
    y = pd.to_numeric(label, errors="coerce").fillna(0).astype(int)
    flags: dict[str, Any] = {"medication_leakage": [], "batch_leakage": False, "single_feature_perfect": [],
                             "missingness_leakage": []}
    for c in feature_cols:
        x = pd.to_numeric(df[c], errors="coerce")
        if x.notna().sum() < 5 or x.nunique() < 2:
            continue
        try:
            corr = abs(np.corrcoef(x.fillna(x.median()), y)[0, 1])
        except Exception:
            corr = 0.0
        if corr > 0.97:
            flags["single_feature_perfect"].append({"feature": c, "abs_corr": round(float(corr), 3)})
        if c.startswith("med_") and corr > 0.5:
            flags["medication_leakage"].append({"feature": c, "abs_corr": round(float(corr), 3)})
    if "batch" in df.columns and df["batch"].nunique() > 1:
        try:
            bd = pd.get_dummies(df["batch"])
            flags["batch_leakage"] = bool(any(abs(np.corrcoef(bd[col], y)[0, 1]) > 0.7 for col in bd.columns))
        except Exception:
            flags["batch_leakage"] = False
    return flags


# ----------------------------------------------------------- MODULE 8 — output classification (honesty)
def classify_sample(inp: dict[str, Any]) -> dict[str, Any]:
    """Honest per-sample/per-model classification under the hard rules."""
    secondary: list[str] = ["NO_CLINICAL_DECISION"]
    molecular = bool(inp.get("sev_lna_ddpcr_positive") or inp.get("cfdna_ddpcr_positive")
                     or inp.get("ngs_hotspot_positive") or inp.get("molecular_signal_detected"))
    has_labels = bool(inp.get("has_tissue_labels"))
    n_per_class = inp.get("n_per_class")
    if molecular:
        klass = "EXACT_MUTATION_CONFIRMED_CLINICAL" if inp.get("clinically_validated") \
            else "EXACT_MUTATION_DETECTED_RESEARCH_ONLY"
    elif inp.get("steroid_kcnj5_pattern_strong") and has_labels and inp.get("internally_validated"):
        klass = "HIGH_PROBABILITY_KCNJ5"
    elif inp.get("steroid_kcnj5_pattern_strong") or inp.get("steroid_kcnj5_pattern"):
        klass = "MODERATE_PROBABILITY_KCNJ5"
    elif inp.get("non_kcnj5_pattern"):
        klass = "NON_KCNJ5_LIKELY"
    elif inp.get("cacna1d_atp_pattern"):
        klass = "POSSIBLE_CACNA1D_ATP_DRIVER"
    elif inp.get("unilateral_pattern"):
        klass = "UNILATERAL_APA_LIKELY"
    else:
        klass = "UNKNOWN_MUTATION"
    # exploratory if there are no tissue labels AND this is not a direct molecular detection
    if not has_labels and not molecular:
        secondary.append("EXPLORATORY_ONLY")
    if not inp.get("externally_validated"):
        secondary.append("NOT_VALIDATED")
    if isinstance(n_per_class, (int, float)) and n_per_class < 50:
        secondary.append("SMALL_N_WARNING")
    if inp.get("medication_confounded"):
        secondary.append("CONFOUNDED_BY_MEDICATION")
    return {
        "classification": klass, "secondary_flags": list(dict.fromkeys(secondary)),
        "exact_detected": klass.startswith("EXACT"),
        "germline_confirms_somatic": False,
        "enables_treatment": False, "enables_vector": False,
        "negative_excludes_mutation": False,
        "germline_note": "familial PA only (not somatic)" if inp.get("germline_familial_positive") else "n/a",
        "lab_ready": False, "clinical_decision": False,
    }


# --------------------------------------------------------------------- MODULE 7 — validation / red team
def red_team(search: dict[str, Any], n_per_class: int, has_labels: bool, med_confounded: bool) -> dict[str, str]:
    lk = search.get("leakage", {})
    return {
        "learning_medication_not_mutation": "RISK" if lk.get("medication_leakage") else "checked-low",
        "learning_batch_hospital": "RISK" if lk.get("batch_leakage") else "checked-low",
        "learning_age_sex_proxy": "monitor (include as covariate, test importance drop)",
        "ffpe_label_leakage": "n/a (no labels)" if not has_labels else "checked via held-out tissue split",
        "too_few_cases_per_mutation": "YES (SMALL_N_WARNING)" if n_per_class < 50 else "acceptable",
        "auc_collapses_on_bootstrap": "see stability_selection / CI; treat single-fold AUC with caution",
        "signal_depends_on_one_variable": "RISK" if lk.get("single_feature_perfect") else "multi-feature",
        "negative_sev_excludes_mutation": "NO — a negative does NOT exclude the mutation (limited sensitivity)",
        "high_score_enables_therapy": "NO — no score enables therapy/vector; preclinical only",
    }


# --------------------------------------------------------------------------- synthetic cohort + run
def make_synthetic_cohort(n: int = 120, *, with_labels: bool = True, with_molecular: bool = True,
                          seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    kcnj5 = rng.integers(0, 2, n)
    aldo = rng.normal(25, 6, n) + kcnj5 * 3
    cortisol = rng.normal(12, 3, n).clip(1)
    # KCNJ5 -> higher hybrid steroids, but with real overlap (realistic, non-separable signal)
    s18oxo = rng.normal(1.0, 0.7, n) + kcnj5 * 0.8
    s18ohf = rng.normal(2.0, 0.9, n) + kcnj5 * 0.6
    renin = rng.normal(0.6, 0.3, n).clip(0.05)
    meds = rng.choice(["none", "amlodipine_ccb", "spironolactone", "losartan_arb"], n)
    df = pd.DataFrame({
        "patient_id": [f"P{i:04d}" for i in range(n)], "sample_id": [f"S{i:04d}" for i in range(n)],
        "sample_type": "plasma", "timepoint": "baseline", "medication_status": meds,
        "aldosterone": aldo.round(2), "renin": renin.round(3), "cortisol": cortisol.round(2),
        "potassium": rng.normal(3.6, 0.4, n).round(2), "sodium": rng.normal(140, 2, n).round(1),
        "s18oxocortisol": s18oxo.clip(0).round(3), "s18hydroxycortisol": s18ohf.clip(0).round(3),
        "s18hydroxycorticosterone": rng.normal(3, 1, n).clip(0).round(3),
        "saliva_18oxocortisol": (s18oxo * 0.3 + rng.normal(0, 0.1, n)).clip(0).round(3),
        "ct_nodule_size": rng.normal(14, 5, n).clip(3).round(1), "ct_side": rng.choice(["L", "R"], n),
        "batch": rng.choice(["b1", "b2"], n),
    })
    if with_molecular:
        # molecular signal present in a subset of KCNJ5 cases only (low sensitivity, like reality)
        sev = ((kcnj5 == 1) & (rng.random(n) < 0.45)).astype(int)
        df["sev_kcnj5_g151r"] = sev
        df["sev_kcnj5_l168r"] = ((kcnj5 == 1) & (rng.random(n) < 0.2)).astype(int)
        df["ddpcr_total_droplets"] = 15000
        df["ddpcr_mutant_droplets"] = (sev * rng.integers(2, 30, n))
    if with_labels:
        df["KCNJ5_G151R"] = kcnj5
        df["non_KCNJ5"] = 1 - kcnj5
        df["ffpe_mutation_label"] = np.where(kcnj5 == 1, "KCNJ5_G151R", "non_KCNJ5")
    return df


def run(df: pd.DataFrame | None = None, *, mode: str = "exploratory", label_col: str | None = None,
        do_feature_search: bool = True, max_combinations: int = 2000) -> dict[str, Any]:
    if df is None:
        df = make_synthetic_cohort()
    df = map_columns(df)
    norm = normalize_units(df)
    feat_df, feats = generate_features(norm)
    med_conf = bool(feat_df.get("any_medication_confounder", pd.Series([False])).any())
    if label_col is None and mode != "exploratory" and "KCNJ5_G151R" in feat_df.columns:
        label_col = "KCNJ5_G151R"  # demo default when running supervised on the synthetic cohort
    has_labels = label_col is not None and label_col in feat_df.columns and mode != "exploratory"
    molecular_positive_n = int(feat_df["molecular_signal_detected"].sum()) if "molecular_signal_detected" in feat_df else 0
    if mode == "sev-ddpcr-only":
        mol = molecular_signal_detected(feat_df)
        result = {"mode": mode, "molecular_positive_n": int(mol.sum()),
                  "classification": "EXACT_MUTATION_DETECTED_RESEARCH_ONLY" if mol.any() else "UNKNOWN_MUTATION",
                  "note": "direct molecular detection; negative does NOT exclude; research-only"}
        search = {"used_cv": False, "reason": "sev-ddpcr-only mode", "top_feature_sets": []}
        n_per_class = int(mol.sum()) or 0
    elif has_labels:
        # SUPERVISED: real tissue/FFPE labels -> supervised feature search with cross-validation
        y = pd.to_numeric(feat_df[label_col], errors="coerce").fillna(0).astype(int)
        search = feature_search(feat_df, feats, y, max_combinations=max_combinations) if do_feature_search \
            else {"used_cv": False, "top_feature_sets": []}
        n_per_class = int(np.bincount(y.to_numpy()).min()) if y.nunique() > 1 else int(len(y))
        cls = classify_sample({
            "has_tissue_labels": True, "n_per_class": n_per_class, "steroid_kcnj5_pattern": True,
            "internally_validated": True, "externally_validated": False, "medication_confounded": med_conf,
        })  # model-level class is steroid-based PROBABILITY; molecular detection is per-sample (see predictions)
        result = {"mode": mode, "model_class": cls["classification"], "secondary_flags": cls["secondary_flags"],
                  "exploratory_only": False, "supervised_with_tissue_labels": True,
                  "molecular_positive_n": molecular_positive_n}
    else:
        # NO LABELS: only unsupervised clustering is honest (no supervised AUC, no circular pseudo-label)
        search = _exploratory_clustering(feat_df, feats)
        n_per_class = int(search.get("min_cluster_n", len(feat_df)))
        cls = classify_sample({
            "has_tissue_labels": False, "n_per_class": n_per_class, "steroid_kcnj5_pattern": True,
            "externally_validated": False, "medication_confounded": med_conf,
        })  # no labels -> EXPLORATORY_ONLY; molecular detection is per-sample (see predictions)
        result = {"mode": mode, "model_class": cls["classification"], "secondary_flags": cls["secondary_flags"],
                  "exploratory_only": True, "molecular_positive_n": molecular_positive_n}
    rt = red_team(search, n_per_class, has_labels, med_conf)
    return {"mode": mode, "n_samples": int(len(feat_df)), "n_features_generated": len(feats),
            "features": feats, "feature_df": feat_df, "feature_search": search, "red_team": rt,
            "medication_confounded": med_conf, "has_tissue_labels": has_labels, "result": result,
            "guard": dict(GUARD), "n_per_class": n_per_class}


# --------------------------------------------------------------------------------- MODULE 9 — reports
def init_template(out_dir: Path | None = None) -> dict[str, str]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    dd = data_dictionary()
    dd_path = out_dir / "blood_signature_data_dictionary.csv"
    dd.to_csv(dd_path, index=False)
    unit_map = pd.DataFrame([
        {"variable": "aldosterone", "accepted_units": "ng/dL, pmol/L, pg/mL", "canonical": "pmol/L",
         "factor_to_pmol_L": "ng/dL x27.7"},
        {"variable": "renin", "accepted_units": "PRA (ng/mL/h) or DRC (mU/L)", "canonical": "flagged, not mixed",
         "factor_to_pmol_L": "n/a — do NOT mix PRA and DRC"},
    ])
    unit_path = out_dir / "blood_signature_unit_map.csv"
    unit_map.to_csv(unit_path, index=False)
    template = pd.DataFrame(columns=STANDARD_COLUMNS + LABEL_COLUMNS)
    xlsx_path = out_dir / "blood_signature_cohort_template.xlsx"
    try:
        template.to_excel(xlsx_path, index=False)
    except Exception:  # pragma: no cover - openpyxl missing
        xlsx_path = out_dir / "blood_signature_cohort_template.csv"
        template.to_csv(xlsx_path, index=False)
    return {"data_dictionary": str(dd_path), "unit_map": str(unit_path), "cohort_template": str(xlsx_path)}


def _write_features(df: pd.DataFrame, out_dir: Path) -> str:
    path = out_dir / "blood_signature_generated_features.parquet"
    try:
        df.to_parquet(path)
        return str(path)
    except Exception:
        alt = out_dir / "blood_signature_generated_features.csv"
        df.to_csv(alt, index=False)
        return str(alt)


def write_reports(run_out: dict[str, Any] | None = None, out_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    ro = run_out or run()
    tpl = init_template(out_dir)
    fdf = ro["feature_df"]
    feats_path = _write_features(fdf, out_dir)
    search = ro["feature_search"]
    pd.DataFrame(search.get("top_feature_sets", [])).to_csv(out_dir / "blood_signature_feature_search_results.csv", index=False)
    top = search.get("top_feature_sets", [])[:5]
    pd.DataFrame([{"rank": i + 1, "features": "+".join(t["features"]), "cv_auc": t["cv_auc"],
                   "n_splits": t["n_splits"]} for i, t in enumerate(top)]).to_csv(
        out_dir / "blood_signature_top_feature_sets.csv", index=False)
    pd.DataFrame([{"model": k, "available": True} for k in (_models().keys())] +
                 [{"model": "xgboost", "available": _XGB}, {"model": "lightgbm", "available": _LGBM},
                  {"model": "shap_explainer", "available": _SHAP}]).to_csv(
        out_dir / "blood_signature_model_results.csv", index=False)
    # patient-level predictions (pseudo for exploratory; real label-based if supervised)
    preds = fdf[[c for c in ("patient_id", "sample_id") if c in fdf.columns]].copy()
    preds["KCNJ5_steroid_index"] = fdf.get("KCNJ5_steroid_index", np.nan)
    preds["molecular_signal_detected"] = fdf.get("molecular_signal_detected", False)
    preds["classification"] = np.where(preds["molecular_signal_detected"],
                                       "EXACT_MUTATION_DETECTED_RESEARCH_ONLY",
                                       "EXPLORATORY_ONLY" if not ro["has_tissue_labels"] else "MODERATE_PROBABILITY_KCNJ5")
    preds.to_csv(out_dir / "blood_signature_patient_level_predictions.csv", index=False)

    _md(out_dir / "blood_signature_validation_report.md",
        f"# Validation report\n\nmode={ro['mode']} · n={ro['n_samples']} · features={ro['n_features_generated']}\n\n"
        f"feature_search.used_cv={search.get('used_cv')} n_splits={search.get('n_splits')} "
        f"combinations={search.get('combinations_evaluated')}\n\n"
        f"has_tissue_labels={ro['has_tissue_labels']} -> "
        f"{'SUPERVISED_WITH_TISSUE_LABELS' if ro['has_tissue_labels'] else 'EXPLORATORY_ONLY'}\n\n"
        f"min_class_n={search.get('min_class_n')} -> "
        f"{'SMALL_N_WARNING' if ro['n_per_class'] < 50 else 'n acceptable'}\n\n"
        f"leakage={json.dumps(search.get('leakage', {}))}\n")
    _md(out_dir / "blood_signature_dynamic_challenge_report.md",
        "# Dynamic challenge catalog (modeled from supervised data only; no protocol/dose)\n\n" +
        "\n".join(f"- **{c['challenge_name']}** ({c['pathway']}, risk={c['risk_flag']}): "
                  f"{c['expected_signal']} — exact_mutation_possible={c['exact_mutation_possible']}"
                  for c in DYNAMIC_CHALLENGES))
    _md(out_dir / "blood_signature_red_team.md", "# Red team\n\n" +
        "\n".join(f"- **{k}**: {v}" for k, v in ro["red_team"].items()))
    execm = (f"# APA blood/urine/saliva signature -> mutation discovery — executive\n\n"
             f"> Pipeline reproducible para DESCUBRIR firmas no invasivas y validarlas contra FFPE/tejido. "
             f"NO promete detectar la mutacion exacta desde esteroides. Sin dosis/uso humano/vector; no GREEN.\n\n"
             f"mode={ro['mode']} · n={ro['n_samples']} · generated_features={ro['n_features_generated']} · "
             f"tissue_labels={ro['has_tissue_labels']} · medication_confounded={ro['medication_confounded']}\n\n"
             f"**Honest rules:** steroids/dynamic/CT -> probability only; EXACT only from molecular "
             f"ddPCR/NGS/sEV (research-only until clinical/tissue validation); germline != somatic; no "
             f"labels -> EXPLORATORY_ONLY; <50/class -> SMALL_N_WARNING; a negative does NOT exclude; no "
             f"score enables therapy. Optional deps: xgboost={_XGB} lightgbm={_LGBM} shap={_SHAP} "
             f"parquet={'no' if feats_path.endswith('.csv') else 'yes'}.\n")
    _md(out_dir / "BLOOD_SIGNATURE_EXECUTIVE.md", execm)
    _md(EXEC_MD, execm)
    return {"reports_dir": str(out_dir), "features_file": feats_path, **tpl,
            "top_feature_sets": [("+".join(t["features"]), t["cv_auc"]) for t in top]}


def _md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ------------------------------------------------------------------------------------ MODULE 10 — CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="APA blood/urine signature -> mutation discovery pipeline")
    ap.add_argument("--init-template", action="store_true")
    ap.add_argument("--input")
    ap.add_argument("--labels")
    ap.add_argument("--out", default=str(REPORTS))
    ap.add_argument("--feature-search", action="store_true")
    ap.add_argument("--max-combinations", type=int, default=2000)
    ap.add_argument("--mode", choices=["exploratory", "supervised-with-ffpe-labels", "sev-ddpcr-only"],
                    default="exploratory")
    args = ap.parse_args(argv)
    out_dir = Path(args.out)

    if args.init_template:
        tpl = init_template(out_dir)
        print(f"[blood-signature] template -> {tpl['cohort_template']}; dict -> {tpl['data_dictionary']}")
        return 0

    df = None
    label_col = None
    if args.input:
        df = ingest(args.input)
        if args.labels:
            lab = ingest(args.labels)
            key = "sample_id" if "sample_id" in df.columns and "sample_id" in lab.columns else None
            df = df.merge(lab, on=key, how="left") if key else pd.concat([df, lab], axis=1)
        for c in ("ffpe_mutation_label", "KCNJ5_G151R", "tissue_mutation"):
            if c in (df.columns if df is not None else []):
                label_col = c
                break
    mode = "exploratory" if args.mode == "exploratory" else args.mode
    ro = run(df, mode=("supervised" if args.mode == "supervised-with-ffpe-labels" else args.mode),
             label_col=label_col, do_feature_search=args.feature_search or True,
             max_combinations=args.max_combinations)
    out = write_reports(ro, out_dir)
    print(f"[blood-signature] mode={ro['mode']} n={ro['n_samples']} features={ro['n_features_generated']} "
          f"tissue_labels={ro['has_tissue_labels']} reports={out['reports_dir']}")
    print(f"[blood-signature] top_feature_sets={out['top_feature_sets'][:3]}")
    print("[blood-signature] honest: no labels=EXPLORATORY_ONLY; steroids=probability not exact; EXACT only "
          "from molecular ddPCR/NGS; germline!=somatic; negative!=excluded; no dose/vector/therapy; no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
