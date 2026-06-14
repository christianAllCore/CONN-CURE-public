"""Tests del triage de DISPONIBILIDAD de evidencia externa (genome-wide).

Conservadores: solo verifican etiquetas de disponibilidad (metadato), que nunca se
marque lab-ready y que no haya interpretacion biologica. Offline-only (no red).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.coexpression_hypothesis import external_evidence as ee  # noqa: E402

LABELS = {"HAS-PARTIAL-EXTERNAL-EVIDENCE", "NEEDS-EXTERNAL-EVIDENCE",
          "DEFER-MISSING-EVIDENCE"}


def test_reviewable_lexical_heuristic():
    assert ee._is_reviewable("ATP2B3") is True
    assert ee._is_reviewable("SLC24A3") is True
    assert ee._is_reviewable("C8ORF84") is False   # alias ORF sin resolver
    assert ee._is_reviewable("LOC123456") is False
    assert ee._is_reviewable("") is False


def test_triage_offline_labels_and_never_lab_ready():
    res = ee.triage(online=False)
    if not res.get("available"):
        return  # sin reporte genome-wide en este entorno: no es fallo
    assert res["candidates"]
    for c in res["candidates"]:
        assert c["evidence_label"] in LABELS
        assert c["lab_ready"] is False
        # offline: localizacion no se interpreta -> desconocido
        assert c["protein_localization_annotation"] == "unknown_offline"
        assert c["normal_tissue_expression_evidence"] in ("available", "missing")


def test_triage_counts_consistent():
    res = ee.triage(online=False)
    if not res.get("available"):
        return
    c = res["counts"]
    total = (c["HAS-PARTIAL-EXTERNAL-EVIDENCE"] + c["NEEDS-EXTERNAL-EVIDENCE"]
             + c["DEFER-MISSING-EVIDENCE"])
    assert total == c["generated"] == len(res["candidates"])
    assert c["lab_ready"] == 0


def test_has_partial_requires_an_available_axis():
    res = ee.triage(online=False)
    if not res.get("available"):
        return
    for c in res["candidates"]:
        if c["evidence_label"] == "HAS-PARTIAL-EXTERNAL-EVIDENCE":
            assert c["axes_available"] >= 1
        if c["evidence_label"] == "DEFER-MISSING-EVIDENCE":
            assert c["axes_available"] == 0
            assert c["reviewable_by_expert"] is False


def test_write_reports_offline():
    out = ee.write_reports(online=False)
    if not out.get("available"):
        return
    assert Path(out["summary"]).exists()
    assert Path(out["csv"]).exists()
    assert out["counts"]["lab_ready"] == 0
