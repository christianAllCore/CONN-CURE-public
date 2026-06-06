"""Carga el route registry desde JSON.

El registry define las rutas de descubrimiento (peptide_hla, universal_targets, ...)
con su goal, inputs, outputs, scoring dimensions, safety gates, prioridad,
visualización, dependencies, etc.

NO modificar el JSON desde código en runtime — es config del proyecto.
Modificarlo manualmente cuando se quiera promover/demotar rutas.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
REGISTRY_PATH = HERE / "conn_cure_route_registry.json"


@dataclass
class Route:
    route_id: str
    route_name: str
    route_goal: str
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    scoring_dimensions: list[str] = field(default_factory=list)
    safety_gates: list[str] = field(default_factory=list)
    maturity_level: str = "not_started"
    dependencies: list[str] = field(default_factory=list)
    visualization_color: str = "#7f8c8d"
    visualization_color_label: str = "gray"
    icon: str = "•"
    current_status: str = "NOT_STARTED"
    current_priority: str = "medium"   # low | medium | high
    badges: list[str] = field(default_factory=list)
    enabled: bool = True
    notes: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "Route":
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore
        clean = {k: v for k, v in d.items() if k in known}
        return cls(**clean)

    def to_dict(self) -> dict:
        from dataclasses import asdict
        return asdict(self)


def load_route_registry(path: Optional[Path] = None) -> list[Route]:
    """Carga el registry desde JSON. Si el archivo no existe → lista vacía."""
    p = path or REGISTRY_PATH
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return []
    return [Route.from_dict(r) for r in data.get("routes", [])]


def get_route_by_id(route_id: str,
                    registry: Optional[list[Route]] = None) -> Optional[Route]:
    routes = registry or load_route_registry()
    for r in routes:
        if r.route_id == route_id:
            return r
    return None


def get_routes_by_priority(priority: str,
                           registry: Optional[list[Route]] = None) -> list[Route]:
    routes = registry or load_route_registry()
    return [r for r in routes if r.current_priority == priority and r.enabled]


def get_enabled_routes(registry: Optional[list[Route]] = None) -> list[Route]:
    routes = registry or load_route_registry()
    return [r for r in routes if r.enabled]
