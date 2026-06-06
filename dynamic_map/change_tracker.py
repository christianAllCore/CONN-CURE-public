"""Compara dos snapshots de dynamic_status y produce un diff.

Útil para el panel "What Changed Since Last Run".
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Optional


def _safe_load(path: Path) -> Optional[dict]:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def diff_statuses(prev: dict, curr: dict) -> dict:
    """Diff entre 2 status dicts. Devuelve un dict con cambios estructurados."""
    out = {
        "branches_advanced": [],
        "branches_stalled": [],
        "score_changes": [],
        "new_candidates": [],
        "promoted": [],
        "demoted": [],
        "excluded": [],
        "new_blockers": [],
        "resolved_blockers": [],
    }

    prev_routes = {r["route_id"]: r for r in prev.get("routes", [])}
    curr_routes = {r["route_id"]: r for r in curr.get("routes", [])}

    for rid, curr_r in curr_routes.items():
        prev_r = prev_routes.get(rid)
        if prev_r is None:
            # ruta nueva
            out["branches_advanced"].append(rid)
            continue
        # cambio de readiness
        old_score = float(prev_r.get("readiness_score", 0))
        new_score = float(curr_r.get("readiness_score", 0))
        if abs(new_score - old_score) > 0.01:
            out["score_changes"].append({
                "route_id": rid,
                "old_score": old_score,
                "new_score": new_score,
            })
            if new_score > old_score + 5:
                out["branches_advanced"].append(rid)
            elif new_score < old_score - 5:
                out["branches_stalled"].append(rid)
        # cambios de blocker
        old_blocker = prev_r.get("main_blocker", "")
        new_blocker = curr_r.get("main_blocker", "")
        if new_blocker and old_blocker != new_blocker:
            if not old_blocker:
                out["new_blockers"].append({"route_id": rid,
                                             "blocker": new_blocker})
            elif not new_blocker:
                out["resolved_blockers"].append({"route_id": rid,
                                                  "was": old_blocker})

    return out


def diff_status_files(prev_path: Path, curr_path: Path) -> dict:
    prev = _safe_load(prev_path) or {}
    curr = _safe_load(curr_path) or {}
    return diff_statuses(prev, curr)
