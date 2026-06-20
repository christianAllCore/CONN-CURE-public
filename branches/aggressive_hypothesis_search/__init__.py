"""Opt-in aggressive hypothesis search coordinator.

This branch is orchestration/reporting only. It reads local report artifacts,
lists next modules to run, and keeps every route behind existing gates.
"""
from .planner import build_report, write_reports

__all__ = ["build_report", "write_reports"]
