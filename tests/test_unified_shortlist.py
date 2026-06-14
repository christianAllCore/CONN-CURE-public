"""Tests de la lista corta UNIFICADA (dos niveles).

Conservadores: nunca lab-ready, Tier B marcado como descubrimiento (no de-riesgado),
sin palabras prohibidas, y la asimetría de evidencia explícita en el Markdown.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.wetlab_readiness import shortlist as sl  # noqa: E402

# Promocionales: NUNCA deben aparecer, ni siquiera negadas.
PROMO_FORBIDDEN = ("vaccine", "vacuna", "cure", "cura", "treatment", "tratamiento",
                   "therapeutic", "terapéutico", "terapeutico")
# Estas solo se permiten en forma NEGADA ("no validado", "not validated", "no lab-ready").
NEGATABLE = ("validated", "validado", "proven", "probado", "lab-ready")


def test_build_shortlist_structure_and_never_lab_ready():
    data = sl.build_shortlist()
    assert data["lab_ready_total"] == 0
    assert "tier_a_de_risked_seed" in data
    assert "tier_b_discovery_genomewide" in data


def test_tier_b_marked_discovery_not_de_risked():
    b = sl._tier_b()
    if not b.get("available"):
        return
    for c in b["candidates"]:
        assert c["lab_ready"] is False
        assert c["stage"] == "discovery_correlation_not_through_safety_gates"


def test_tier_a_never_lab_ready():
    a = sl._tier_a()
    if not a.get("available"):
        return
    for c in a["candidates"]:
        assert c["lab_ready"] is False


def test_markdown_is_conservative():
    import re
    md = sl.render_markdown().lower()
    # Promocionales: prohibidas como PALABRA completa (límite de palabra: "cura"
    # prohibida, pero "curador" es inocente).
    for w in PROMO_FORBIDDEN:
        assert not re.search(rf"\b{re.escape(w)}\b", md), (
            f"palabra promocional prohibida en el shortlist: {w}")
    # Negables: cada línea que las contenga debe llevar una negación (la negación
    # en español puede estar distribuida: "ninguna hipótesis es lab-ready").
    neg_tokens = ("no ", "not ", "nunca", "ninguna", "ningún", "ningun", "sin ")
    for line in md.splitlines():
        for w in NEGATABLE:
            if w in line:
                assert any(t in line for t in neg_tokens), (
                    f"'{w}' aparece sin negación en: {line!r}")
    # La asimetría de evidencia debe estar explícita.
    assert "correlaci" in md
    assert "gates de seguridad" in md
    assert "no lab-ready" in md or "not lab-ready" in md


def test_write_reports_creates_files():
    out = sl.write_reports()
    assert Path(out["summary"]).exists()
    assert Path(out["markdown"]).exists()
    assert out["lab_ready_total"] == 0
