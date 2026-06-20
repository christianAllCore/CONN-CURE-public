from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.aggressive_hypothesis_search import planner  # noqa: E402


def test_aggressive_hypothesis_search_is_opt_in_and_conservative() -> None:
    report = planner.build_report()

    assert report["mode"] == "opt_in_non_surgical_hypothesis_routes"
    assert report["lab_ready_allowed"] is False
    assert report["safe_candidate_count"] == 0
    assert report["changes_core_pipeline"] is False
    assert report["relaxes_gates"] is False
    assert len(report["route_families"]) >= 6

    commands = "\n".join(
        cmd for family in report["route_families"] for cmd in family["commands"]
    )
    for expected in (
        "branches.candidate_factory.report",
        "branches.coexpression_hypothesis --fetch-platform --genome-wide",
        "branches.coexpression_hypothesis.external_evidence --online",
        "branches.molecular_concept_constructor",
        "branches.adversarial_falsifier",
        "branches.wetlab_readiness",
    ):
        assert expected in commands

    forbidden = re.compile(
        r"\b(cure|treatment|therapy|therapeutic|vaccine|validated|proven|"
        r"cura|tratamiento|terapia|vacuna|validado|probado)\b",
        re.IGNORECASE,
    )
    blob = json.dumps(report, ensure_ascii=False)
    assert forbidden.search(blob) is None


def test_aggressive_hypothesis_search_writes_auditable_reports() -> None:
    out = planner.write_reports()

    for key in ("summary", "markdown", "html"):
        path = Path(out[key])
        assert path.exists(), path

    summary = json.loads(Path(out["summary"]).read_text(encoding="utf-8"))
    assert summary["lab_ready_allowed"] is False
    assert summary["relaxes_gates"] is False

    md = Path(out["markdown"]).read_text(encoding="utf-8")
    assert "Relaxes gates: false" in md
    assert "Safe candidates / lab-ready: 0" in md
