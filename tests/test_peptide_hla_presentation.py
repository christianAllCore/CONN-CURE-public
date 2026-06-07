from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.peptide_hla.presentation_gate import (  # noqa: E402
    classify_presentation, route_presentation_fields, PresentationStatus,
)


def test_predictor_only_is_amber():
    r = classify_presentation({"predictor_supported": True})
    assert r["status_color"] == "AMBER"
    assert r["natural_presentation_status"] == PresentationStatus.PREDICTED_ONLY
    assert r["immunopeptidomics_required"] is True


def test_no_evidence_is_amber_unproven():
    r = classify_presentation({})
    assert r["status_color"] == "AMBER"
    assert r["natural_presentation_status"] == PresentationStatus.UNPROVEN


def test_observed_ms_allows_green():
    r = classify_presentation({"immunopeptidomics_observed": True})
    assert r["status_color"] == "GREEN"
    assert r["natural_presentation_status"] == PresentationStatus.OBSERVED


def test_self_wildtype_adrenal_is_red():
    for flag in ("self_similarity_high", "wildtype_presentation_likely", "adrenal_risk"):
        r = classify_presentation({flag: True})
        assert r["status_color"] == "RED"
        assert r["natural_presentation_status"] == PresentationStatus.SELF_OR_WILDTYPE


def test_route_fields_register_arie_and_unproven():
    f = route_presentation_fields()
    assert f["natural_presentation_status"] == PresentationStatus.UNPROVEN
    assert f["expert_feedback_arie_registered"] is True
    assert f["untargeted_ms_first_recommended"] is True
