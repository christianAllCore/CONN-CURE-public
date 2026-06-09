"""Safe adapters that document existing CONN-CURE entry points.

Phase A adapters do not import or execute heavy modules. They only describe
where the established workflow lives.
"""
from __future__ import annotations


def baseline_commands() -> list[str]:
    """Return documented commands for the existing core workflow."""
    return [
        "cd multiagente_conn",
        "python main.py",
        "python main.py --nuevo",
        "python main.py --agente 1",
    ]


def describe_existing_flow() -> dict[str, object]:
    """Describe the protected baseline flow without executing it."""
    return {
        "core_path": "multiagente_conn",
        "is_opt_in": False,
        "executed_by_research_workflows": False,
        "commands": baseline_commands(),
        "notes": [
            "research_workflows does not replace the core pipeline",
            "Phase A does not run scientific calculations",
            "Phase A does not modify branches or GUI",
        ],
    }
