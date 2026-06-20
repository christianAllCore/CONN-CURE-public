"""Contracts for the non-actionable molecular concept constructor."""
from __future__ import annotations

import json

from branches.molecular_concept_constructor import engine


def test_constructor_is_abstract_and_never_lab_ready() -> None:
    summary = engine.build_summary()
    guard = summary["actionability_guard"]
    assert guard["emits_structures"] is False
    assert guard["emits_smiles"] is False
    assert guard["emits_sequences"] is False
    assert guard["emits_synthesis"] is False
    assert guard["emits_dose"] is False
    assert summary["lab_ready_allowed"] is False
    assert summary["safe_candidate_count"] == 0

    for concept in summary["concepts"]:
        assert concept["lab_ready"] is False
        assert concept["constructible_now"] is False
        assert concept["max_status"] == "expert-review-hypothesis"
        for forbidden_key in engine.FORBIDDEN_OUTPUTS:
            assert forbidden_key not in concept
        assert set(engine.FORBIDDEN_OUTPUTS) <= set(concept["blocked_outputs"])


def test_constructor_covers_requested_strategy_classes_safely() -> None:
    summary = engine.build_summary()
    strategies = {row["strategy"] for row in summary["concepts"]}
    assert {"A", "B", "C", "D"} <= strategies

    red = [row for row in summary["concepts"] if row["strategy"] == "A"]
    assert red
    assert red[0]["status"] == "RED_BLOCKED"
    assert "B2-vs-B1" in red[0]["stop_go"]

    top = summary["top_review_concepts"]
    assert len(top) == 3
    assert all(row["status"].startswith("AMBER") for row in top)


def test_constructor_summary_and_status_are_serializable() -> None:
    summary = engine.build_summary()
    json.dumps(summary)
    status = engine.build_branch_status()
    json.dumps(status)
    assert status["candidate_counts"]["primary"] == 0
    assert status["safety"]["green"] == 0
    assert status["safety"]["red"] >= 1


def test_constructor_writes_reports(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(engine, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(engine, "SUMMARY_JSON", tmp_path / "reports" / "molecular_concept_constructor.json")
    monkeypatch.setattr(engine, "HTML_PATH", tmp_path / "reports" / "molecular_concept_constructor.html")
    monkeypatch.setattr(engine, "DOCS", tmp_path / "docs")
    monkeypatch.setattr(engine, "MD_PATH", tmp_path / "docs" / "MOLECULAR_CONCEPT_CONSTRUCTOR.md")
    out = engine.write_reports()
    assert out["concepts"] >= 4
    assert out["top_review"]
    assert (tmp_path / "reports" / "molecular_concept_constructor.json").exists()
    assert (tmp_path / "reports" / "molecular_concept_constructor.html").exists()
    assert (tmp_path / "docs" / "MOLECULAR_CONCEPT_CONSTRUCTOR.md").exists()

