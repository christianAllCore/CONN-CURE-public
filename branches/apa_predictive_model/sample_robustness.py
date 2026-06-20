"""sample_robustness.py — Robustez POR-MUESTRA (no solo media log2FC).

Un candidato no debe ser LOW risk si su señal la mueve UN outlier, una sonda
debil, o no es consistente entre pacientes. Se calcula desde el matrix POR-MUESTRA
de GSE64957 (el unico con datos por-muestra; los datasets 2/3 son log2FC agregado).

Por gen:
  - apa_median vs normal_median
  - fraction_apa_above_normal_median
  - lopo_direction_stability (leave-one-patient-out: ¿se mantiene la direccion?)
  - outlier_sensitivity (¿quitar la muestra APA mas extrema invierte la direccion?)
  - probe_count (sondas mapeadas a ese gen en GPL10739)
  - sample_consistency_score (0-1)
NO es validacion de laboratorio. Es control de falsos positivos computacionales.
"""
from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path

from . import data_loader

PROBES = data_loader.THERA_DATA / "GPL10739_seed_probes.json"


def _probe_counts() -> dict[str, int]:
    if not PROBES.exists():
        return {}
    pm = json.loads(PROBES.read_text(encoding="utf-8"))
    return {g.upper(): len(v) for g, v in pm.items()}


@lru_cache(maxsize=1)
def compute_robustness() -> dict:
    ds = data_loader.apa_vs_normal_dataset()
    if ds is None:
        return {}
    try:
        import numpy as np
    except Exception:  # noqa: BLE001
        return {}
    X = np.array(ds["X"], dtype=float)
    y = np.array(ds["y"], dtype=int)
    groups = np.array(ds["groups"])
    genes = ds["genes"]
    probes = _probe_counts()
    out: dict[str, dict] = {}
    for j, g in enumerate(genes):
        a = X[y == 1][:, j]
        n = X[y == 0][:, j]
        if len(a) == 0 or len(n) == 0:
            continue
        amed, nmed = float(np.median(a)), float(np.median(n))
        direction = 1 if amed > nmed else (-1 if amed < nmed else 0)
        frac_above = float(np.mean(a > nmed))
        # leave-one-patient-out direction stability
        stable = total = 0
        for pid in set(ds["groups"]):
            mask = groups != pid
            a2 = X[(y == 1) & mask][:, j]
            n2 = X[(y == 0) & mask][:, j]
            if len(a2) == 0 or len(n2) == 0:
                continue
            d2 = 1 if np.median(a2) > np.median(n2) else -1
            total += 1
            stable += int(d2 == direction)
        lopo = stable / total if total else 0.0
        # sensibilidad a outlier: quitar la muestra APA mas extrema en la direccion
        if len(a) > 2:
            idx = int(np.argmax(a)) if direction >= 0 else int(np.argmin(a))
            a_no = np.delete(a, idx)
            d_no = 1 if np.median(a_no) > nmed else (-1 if np.median(a_no) < nmed else 0)
            outlier_flip = d_no != direction
        else:
            outlier_flip = True
        score = round(frac_above * 0.5 + lopo * 0.5, 3)
        out[g] = {
            "apa_median": round(amed, 3),
            "normal_median": round(nmed, 3),
            "fraction_apa_above_normal_median": round(frac_above, 3),
            "lopo_direction_stability": round(lopo, 3),
            "outlier_sensitivity": "high" if outlier_flip else "low",
            "probe_count": probes.get(g.upper(), 0),
            "probe_mapping_confidence": ("high" if probes.get(g.upper(), 0) >= 3
                                         else ("medium" if probes.get(g.upper(), 0) >= 1
                                               else "low")),
            "sample_consistency_score": score,
        }
    return out


def is_robust(gene: str) -> bool:
    """True si NO es falso positivo por outlier/probe/inconsistencia (GSE64957)."""
    r = compute_robustness().get(gene.upper())
    if not r:
        return False  # sin datos por-muestra -> no se puede afirmar robustez
    return (r["sample_consistency_score"] >= 0.6
            and r["outlier_sensitivity"] == "low"
            and r["probe_mapping_confidence"] != "low")
