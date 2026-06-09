"""model.py — Modelo TRANSPARENTE APA vs adrenal normal (regularizado, LOGO-CV).

Regresion logistica regularizada (L2) sobre los genes-semilla de GSE64957, con
validacion leave-one-patient-out (sin fuga entre zonas del mismo paciente). Es a
proposito un modelo simple y defendible (pocas muestras -> nada de deep learning).
Devuelve la importancia/direccion por gen y metricas CV honestas.
"""
from __future__ import annotations
from typing import Optional

from .data_loader import apa_vs_normal_dataset


def train_apa_model(only_conn: bool = True, C: float = 0.5) -> Optional[dict]:
    ds = apa_vs_normal_dataset(only_conn=only_conn)
    if ds is None:
        return {"model_available": False,
                "reason": "GSE64957 no disponible o sin clases suficientes"}
    try:
        import numpy as np
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import roc_auc_score
        from sklearn.model_selection import LeaveOneGroupOut
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except Exception as exc:  # noqa: BLE001
        return {"model_available": False, "reason": f"sklearn/numpy no disponible: {exc}"}

    X = np.array(ds["X"], dtype=float)
    y = np.array(ds["y"], dtype=int)
    groups = np.array(ds["groups"])
    genes = ds["genes"]

    def _fresh():
        return make_pipeline(
            StandardScaler(),
            LogisticRegression(C=C, penalty="l2", max_iter=2000,
                               class_weight="balanced"))

    # CV leave-one-patient-out (honesto)
    preds = np.zeros(len(y), dtype=float)
    n_groups = len(set(ds["groups"]))
    if n_groups >= 2:
        logo = LeaveOneGroupOut()
        for tr, te in logo.split(X, y, groups):
            if len(set(y[tr])) < 2:
                preds[te] = float(y[tr].mean())
                continue
            pipe = _fresh().fit(X[tr], y[tr])
            preds[te] = pipe.predict_proba(X[te])[:, 1]
        try:
            cv_auc = float(roc_auc_score(y, preds))
        except Exception:  # noqa: BLE001
            cv_auc = None
        cv_acc = float(((preds >= 0.5).astype(int) == y).mean())
    else:
        cv_auc, cv_acc = None, None

    # modelo final (todo el dataset) -> coeficientes (direccion/importancia)
    scaler = StandardScaler().fit(X)
    clf = LogisticRegression(C=C, penalty="l2", max_iter=2000,
                             class_weight="balanced").fit(scaler.transform(X), y)
    coefs = clf.coef_[0]
    importance = {g: float(c) for g, c in zip(genes, coefs)}

    return {
        "model_available": True,
        "dataset": "GSE64957 (APA vs ZG/ZF, Conn's)",
        "n_apa": ds["n_apa"], "n_normal": ds["n_normal"],
        "n_patients": int(n_groups), "n_genes": len(genes),
        "regularization": f"L2 C={C}, class_weight=balanced",
        "cv": "leave-one-patient-out",
        "cv_auc": cv_auc, "cv_accuracy": cv_acc,
        "coefficients": importance,
        "caveats": ("single dataset, microarray, small n; transparent linear model; "
                    "computational re-ranking only, NOT lab validation"),
    }
