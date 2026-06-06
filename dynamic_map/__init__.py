"""CONN-CURE v2 — Dynamic Discovery Map backend.

Componentes:
  - status_schema.json:      schema del JSON maestro
  - route_registry.py:       carga conn_cure_route_registry.json
  - status_builder.py:       construye dynamic_status.json a partir de las branches
  - change_tracker.py:       diffea entre dos status (What Changed Since Last Run)
  - route_rebalancer.py:     ajusta prioridades según feedback experto
"""
from .route_registry import load_route_registry, Route
from .status_builder import build_status, write_status_to_disk

__all__ = [
    "load_route_registry", "Route",
    "build_status", "write_status_to_disk",
]
