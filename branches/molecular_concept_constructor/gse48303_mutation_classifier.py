"""Real-biology proof-of-concept (PHASE 2): mutation/subtype classifier on REAL GEO data.

First model in the project trained on REAL biology: it parses the GSE48303 series matrix (real APA
microarray expression, 13 tumours labelled by driver mutation KCNJ5 / CACNA1D / ATP1A1) and asks an
honest question: does tumour expression separate the driver mutations better than chance?

Because n=13 is tiny, the method is deliberately conservative and leakage-free:
  - Leave-One-Out cross-validation (13 folds).
  - Top-K high-variance gene selection computed INSIDE each training fold only (no test leakage).
  - NearestCentroid classifier (no tunable hyper-parameters to overfit).
  - A label-shuffled PERMUTATION TEST: is the LOO accuracy above the null of randomly permuted labels?

HONESTY (hard rules): real data + real model, but n=13 -> PROOF OF CONCEPT, NOT a validated classifier
and NOT a diagnostic. A LOO accuracy that does not beat the permutation null is reported as NO real
signal. Even a positive result needs a much larger, independent cohort (this is exactly where a real
patient cohort / collaborator is required). No clinical, diagnostic, treatment or cure claim.

Input: research_workflows/reports/apa_discovery_factory/real_inputs/GSE48303_series_matrix.txt.gz
(real GEO download). Source: NCBI GEO GSE48303.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path
from typing import Any

import numpy as np

DRIVER_GENES = ("KCNJ5", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1")
TRUTH = "MODEL_REAL_EXTERNAL_PROOF_OF_CONCEPT_TINY_N"
DEFAULT_MATRIX = Path("research_workflows/reports/apa_discovery_factory/real_inputs/GSE48303_series_matrix.txt.gz")


# --------------------------------------------------------------------------------------
# Parsing (real GEO series matrix)
# --------------------------------------------------------------------------------------
def normalize_label(text: str) -> str:
    t = (text or "").upper()
    for g in DRIVER_GENES:
        if g in t:
            return g
    if "WILD" in t or "WT" in t:
        return "WILD_TYPE"
    return "OTHER"


def parse_series_matrix(path: str | Path) -> dict[str, Any]:
    """Parse a GEO series_matrix.txt.gz -> labels + expression matrix (samples x genes)."""
    path = Path(path)
    gsm: list[str] = []
    characteristics: list[str] = []
    titles: list[str] = []
    header: list[str] = []
    probe_ids: list[str] = []
    rows: list[list[float]] = []
    in_matrix = False
    with gzip.open(path, "rt", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if line.startswith("!Sample_geo_accession"):
                gsm = [c.strip().strip('"') for c in line.rstrip("\n").split("\t")[1:]]
            elif line.startswith("!Sample_title"):
                titles = [c.strip().strip('"') for c in line.rstrip("\n").split("\t")[1:]]
            elif line.startswith("!Sample_characteristics_ch1") and ("genotype" in line.lower() or
                                                                      any(g.lower() in line.lower() for g in DRIVER_GENES)):
                characteristics = [c.strip().strip('"') for c in line.rstrip("\n").split("\t")[1:]]
            elif line.startswith("!series_matrix_table_begin"):
                in_matrix = True
            elif line.startswith("!series_matrix_table_end"):
                break
            elif in_matrix:
                parts = line.rstrip("\n").split("\t")
                if not header:
                    header = [p.strip().strip('"') for p in parts]
                    continue
                probe_ids.append(parts[0].strip().strip('"'))
                vals = []
                for v in parts[1:]:
                    try:
                        vals.append(float(v))
                    except ValueError:
                        vals.append(np.nan)
                rows.append(vals)

    label_src = characteristics if characteristics else titles
    labels = [normalize_label(x) for x in label_src]
    X = np.array(rows, dtype=float).T  # samples x probes
    # drop probes with any NaN to keep it simple/honest
    keep = ~np.isnan(X).any(axis=0)
    X = X[:, keep]
    probe_ids = [p for p, k in zip(probe_ids, keep) if k]
    return {"sample_ids": gsm, "labels": labels, "X": X, "probe_ids": probe_ids}


# --------------------------------------------------------------------------------------
# Honest, leakage-free evaluation (pure-ish; sklearn used for the classifier)
# --------------------------------------------------------------------------------------
def loo_predictions(X: np.ndarray, y: np.ndarray, k_features: int = 50) -> np.ndarray:
    """Leave-One-Out predictions with top-variance feature selection inside each TRAIN fold."""
    from sklearn.neighbors import NearestCentroid
    n = len(y)
    preds = np.empty(n, dtype=object)
    for i in range(n):
        train = np.ones(n, dtype=bool)
        train[i] = False
        Xtr, ytr = X[train], y[train]
        var = Xtr.var(axis=0)
        k = min(k_features, Xtr.shape[1])
        sel = np.argsort(var)[::-1][:k]
        clf = NearestCentroid()
        clf.fit(Xtr[:, sel], ytr)
        preds[i] = clf.predict(X[i:i + 1, sel])[0]
    return preds


def accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(y_true == y_pred))


def permutation_test(X: np.ndarray, y: np.ndarray, k_features: int, n_perm: int = 200,
                     seed: int = 0) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    observed = accuracy(y, loo_predictions(X, y, k_features))
    null = np.empty(n_perm)
    for p in range(n_perm):
        yp = rng.permutation(y)
        null[p] = accuracy(yp, loo_predictions(X, yp, k_features))
    # +1 smoothing empirical p-value
    p_value = float((np.sum(null >= observed) + 1) / (n_perm + 1))
    return {"observed_loo_accuracy": round(observed, 4),
            "null_mean": round(float(null.mean()), 4),
            "null_p95": round(float(np.quantile(null, 0.95)), 4),
            "p_value": round(p_value, 4), "n_perm": n_perm}


def majority_baseline(y: np.ndarray) -> float:
    _, counts = np.unique(y, return_counts=True)
    return float(counts.max() / counts.sum())


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------
def run(matrix_path: str | Path = DEFAULT_MATRIX, out_dir: str | Path | None = None,
        k_features: int = 50, n_perm: int = 200) -> dict[str, Any]:
    parsed = parse_series_matrix(matrix_path)
    y = np.array(parsed["labels"])
    X = parsed["X"]
    out = Path(out_dir) if out_dir else Path(matrix_path).parent
    out.mkdir(parents=True, exist_ok=True)

    classes, counts = np.unique(y, return_counts=True)
    keep_classes = classes[counts >= 2]               # need >=2 per class for LOO to be meaningful
    mask = np.isin(y, keep_classes)
    Xc, yc = X[mask], y[mask]

    result: dict[str, Any] = {
        "source": "NCBI GEO GSE48303 (real APA microarray, driver-mutation labelled)",
        "truth_level": TRUTH,
        "n_samples_total": int(len(y)),
        "class_distribution": {str(c): int(n) for c, n in zip(classes, counts)},
        "classes_used": [str(c) for c in keep_classes],
        "n_samples_used": int(len(yc)),
        "n_genes": int(X.shape[1]),
        "k_features": k_features,
        "majority_baseline_accuracy": round(majority_baseline(yc), 4) if len(yc) else None,
    }
    if len(keep_classes) >= 2 and len(yc) >= 4:
        perm = permutation_test(Xc, yc, k_features, n_perm=n_perm)
        result.update(perm)
        beats = perm["observed_loo_accuracy"] > result["majority_baseline_accuracy"] and perm["p_value"] <= 0.05
        result["verdict"] = ("REAL_SEPARABLE_SIGNAL_PROOF_OF_CONCEPT" if beats
                             else "NO_SIGNAL_ABOVE_CHANCE_AT_THIS_N")
    else:
        result["verdict"] = "INSUFFICIENT_DATA_FOR_HONEST_CV"

    result["honesty"] = ("Real expression + real driver-mutation labels, but n is tiny -> proof of "
                         "concept of the REAL pipeline, NOT a validated classifier and NOT a diagnostic. "
                         "A positive permutation result still needs a large independent cohort.")
    result["blockers"] = "tiny n; single cohort/platform; needs independent validation cohort (collaborator/dbGaP/EGA)"
    (out / "gse48303_mutation_classifier_result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description="Real GEO GSE48303 driver-mutation classifier (proof of concept).")
    ap.add_argument("--matrix", default=str(DEFAULT_MATRIX))
    ap.add_argument("--k-features", type=int, default=50)
    ap.add_argument("--n-perm", type=int, default=200)
    args = ap.parse_args()
    print(json.dumps(run(args.matrix, k_features=args.k_features, n_perm=args.n_perm), indent=2))


if __name__ == "__main__":
    main()
