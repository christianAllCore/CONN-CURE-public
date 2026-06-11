"""Summary status utilities for Phase A research workflows."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .constants import SUMMARY_PATH
from .guards import ensure_no_lab_ready


def build_summary(profile: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """Build a conservative summary for one profile run."""
    summary = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "phase": "A",
        "profile_id": profile.get("profile_id"),
        "profile_title": profile.get("title"),
        "implemented": bool(profile.get("implemented")),
        "final_status": result.get("final_status", profile.get("default_result_status")),
        "lab_ready": False,
        "lab_ready_count": 0,
        "web_lab_review_ready": bool(result.get("web_lab_review_ready", False)),
        "generated_candidates": int(result.get("generated_candidates", 0)),
        "notes": result.get("notes", []),
        "next_phase": profile.get("next_phase"),
    }
    return ensure_no_lab_ready(summary)


def write_summary(summary: dict[str, Any], path: Path = SUMMARY_PATH) -> Path:
    """Write the current summary JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ensure_no_lab_ready(summary), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_summary(path: Path = SUMMARY_PATH) -> dict[str, Any]:
    """Load summary JSON if present."""
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))
