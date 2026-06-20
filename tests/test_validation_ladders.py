from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gui.route_guidance import ROUTE_GUIDANCE, get_guidance  # noqa: E402
from gui.validation_ladders import (  # noqa: E402
    STEP_KEYS,
    format_ladder,
    get_ladder,
    known_ladder_routes,
)


def test_every_route_has_stop_go_ladder() -> None:
    assert set(ROUTE_GUIDANCE) <= known_ladder_routes()
    for rid in ROUTE_GUIDANCE:
        ladder = get_ladder(rid, english=False)
        assert ladder["title"]
        assert len(ladder["steps"]) >= 3
        for step in ladder["steps"]:
            assert STEP_KEYS <= set(step), f"{rid} missing ladder fields"
            assert "GO" in step["go"]
            assert "STOP" in step["stop"]


def test_guidance_exposes_ladder_button_in_both_languages() -> None:
    from gui import i18n

    original_english = i18n.is_english()
    try:
        if i18n.is_english():
            i18n.toggle()
        es = get_guidance("peptide_hla")
        actions = [b["action"] for b in es["botones"]]
        assert "open_validation_ladder" in actions
        assert any("escalera" in b["label"].lower() for b in es["botones"])

        i18n.toggle()
        en = get_guidance("peptide_hla")
        labels = [b["label"] for b in en["botones"]]
        assert any("STOP/GO" in label for label in labels)
    finally:
        if i18n.is_english() != original_english:
            i18n.toggle()


def test_ladder_text_is_conservative_and_shareable() -> None:
    forbidden = re.compile(
        r"\b(cure|cura|treatment|tratamiento|validated|validado|proven|probado|"
        r"vaccine|vacuna|terapia|terapeutica|terapeutico|therapeutic concept)\b",
        re.IGNORECASE,
    )
    for rid in ROUTE_GUIDANCE:
        text = format_ladder(rid, english=False) + "\n" + format_ladder(rid, english=True)
        match = forbidden.search(text)
        assert match is None, f"{rid}: forbidden word {match.group()}"


def test_markdown_ladder_doc_exists() -> None:
    doc = ROOT / "docs" / "STOP_GO_VALIDATION_LADDERS.md"
    assert doc.exists()
    text = doc.read_text(encoding="utf-8")
    assert "Peptide-HLA" in text
    assert "Theranostic route" in text
    assert "STOP condition" in text
