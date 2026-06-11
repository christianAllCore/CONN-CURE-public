"""Safety guards for Phase A research workflow outputs."""
from __future__ import annotations

from typing import Any

from .constants import SAFE_STATUSES


def normalize_status(status: str | None) -> str:
    """Return a known safe status or DATA_GAP_BLOCKED."""
    if not status:
        return "DATA_GAP_BLOCKED"
    normalized = str(status).strip().upper().replace("-", "_")
    return normalized if normalized in SAFE_STATUSES else "DATA_GAP_BLOCKED"


def enforce_lab_ready_false(record: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with lab_ready forced to False."""
    out = dict(record)
    out["lab_ready"] = False
    if str(out.get("final_status", "")).upper().replace("-", "_") == "LAB_READY":
        out["final_status"] = "DATA_GAP_BLOCKED"
    return out


def ensure_no_lab_ready(summary: dict[str, Any]) -> dict[str, Any]:
    """Force summary-level lab readiness fields to safe values."""
    out = dict(summary)
    out["lab_ready"] = False
    out["lab_ready_count"] = 0
    return out


def validate_public_safe(record: dict[str, Any]) -> None:
    """Placeholder validation hook for public-safe Phase A records."""
    if not isinstance(record, dict):
        raise TypeError("record must be a dict")
