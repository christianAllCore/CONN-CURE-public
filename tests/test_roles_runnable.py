"""test_roles_runnable.py — Garantiza que TODO proceso del panel Roles es ejecutable
desde la interfaz.

El panel gui/research_roles_panel.py construye un botón por cada step de ROLES y lo
lanza por subprocess. Este test verifica que cada step apunta a un módulo importable
(`-m modulo`) o a un script existente, y que los procesos clave (incluidos los nuevos
de descubrimiento genome-wide) están expuestos. Sin red, sin ejecutar los procesos.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.research_roles.roles import ROLES  # noqa: E402


def _module_or_script(cmd: list[str]) -> tuple[str, bool]:
    if "-m" in cmd:
        mod = cmd[cmd.index("-m") + 1]
        return f"module:{mod}", importlib.util.find_spec(mod) is not None
    script = Path(cmd[-1])
    return f"script:{script.name}", script.exists()


def test_every_role_step_is_runnable():
    """Cada paso del panel mapea a un proceso real (módulo importable o script)."""
    broken = []
    total = 0
    for role in ROLES:
        assert role.get("steps"), f"rol sin pasos: {role['id']}"
        for st in role["steps"]:
            total += 1
            assert st.get("label"), f"paso sin label en {role['id']}"
            assert "network" in st, f"paso sin flag network en {role['id']}: {st['label']}"
            what, ok = _module_or_script(st["cmd"])
            if not ok:
                broken.append(f"{role['id']} :: {st['label']} -> {what}")
    assert not broken, "pasos NO ejecutables desde la interfaz:\n" + "\n".join(broken)
    assert total >= 10


def test_new_discovery_processes_exposed_in_gui():
    """Los procesos nuevos deben ser manejables desde la interfaz (panel Roles)."""
    cmds = " ".join(" ".join(s["cmd"]) for r in ROLES for s in r["steps"])
    for mod in ("branches.coexpression_hypothesis.external_evidence",
                "branches.coexpression_hypothesis.genome_wide_gates",
                "branches.wetlab_readiness.shortlist"):
        assert mod in cmds, f"proceso no expuesto en el panel Roles: {mod}"


def test_panel_imports_roles():
    """El panel de la GUI usa exactamente esta lista de ROLES."""
    from gui.research_roles_panel import ROLES as PANEL_ROLES
    assert PANEL_ROLES is ROLES
