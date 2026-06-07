"""Tests para DISCOVERY_EXPANSION_ONLY.

La expansion debe ampliar hipotesis a falsar, sin tocar scoring ni fabricar
salidas finales.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.theranostics import discovery_expansion as de  # noqa: E402


def test_discovery_expansion_builds_conservative_text():
    t = de.build_text()
    assert "DISCOVERY_EXPANSION_ONLY" in t
    assert "Candidatos seguros / lab-ready: 0" in t
    assert "NO cambia el scoring" in t
    assert "NO convierte AMBER/RED en GREEN" in t
    assert "NO toca `multiagente_conn/`" in t
    assert "hipotesis a falsar" in t.lower()


def test_discovery_expansion_has_required_buckets():
    t = de.build_text()
    for bucket in de.BUCKETS:
        assert bucket in t
    assert "MS-testable peptide-HLA hypotheses" in t
    assert "Diagnostic / localization hypotheses" in t
    assert "Surfaceome / protein-in-situ hypotheses pending evidence" in t
    assert "Second-dataset APA replication hypotheses" in t
    assert "Manual unknown-resolution hypotheses" in t


def test_discovery_expansion_unknown_is_not_promoted():
    t = de.build_text().lower()
    assert "unknown no aprueba ni descarta" in t
    assert "no tratar hpa unknown como superficie confirmada" in t


def test_discovery_expansion_write_report(tmp_path):
    out = tmp_path / "DISCOVERY_EXPANSION_CANDIDATES_TO_FALSIFY.md"
    p = de.write_report(out)
    assert p.exists()
    text = p.read_text(encoding="utf-8")
    assert "No hay candidatos lab-ready" in text
    assert "No suavizar el filtro final" in text


def test_discovery_expansion_does_not_use_final_claims():
    t = de.build_text().lower()
    forbidden = [
        "lab-ready: si",
        "lab-ready: sí",
        "candidato seguro confirmado",
        "green final",
        "final confirmado",
    ]
    for phrase in forbidden:
        assert phrase not in t
