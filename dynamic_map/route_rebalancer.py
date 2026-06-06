"""Rebalancea prioridades de rutas según feedback experto.

Mantiene una "historia de promociones/degradaciones" para que
el Discovery Map muestre por qué subió o bajó cada ruta.

NO modifica `conn_cure_route_registry.json` desde código —
solo sugiere cambios. La modificación del registry es manual.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class RebalanceEvent:
    """Una promoción/demotion explicada."""
    timestamp: str = field(
        default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    route_id: str = ""
    direction: str = ""           # "promote" | "demote"
    old_priority: str = ""
    new_priority: str = ""
    reason: str = ""
    triggered_by: str = ""        # "expert_feedback" | "score_change" | "manual"
    source_evidence: str = ""

    def to_dict(self) -> dict:
        from dataclasses import asdict
        return asdict(self)


# Historial de rebalanceos del proyecto. Append-only.
REBALANCE_HISTORY: list[RebalanceEvent] = [
    RebalanceEvent(
        timestamp="2026-06-04T13:57:00",
        route_id="peptide_hla",
        direction="demote",
        old_priority="high",
        new_priority="low",
        reason=("Adrenal expert (Gomez-Sanchez) raised that natural antigen "
                "availability and immune recognition of single-aa mutations "
                "in APA are not demonstrated."),
        triggered_by="expert_feedback",
        source_evidence="IP_REGISTROS/04_OUTREACH_CIENTIFICO/GOMEZ_SANCHEZ/04_respuesta_a_gomez_sanchez_2026-06-04.md",
    ),
    RebalanceEvent(
        timestamp="2026-06-04T13:57:01",
        route_id="universal_targets",
        direction="promote",
        old_priority="not_started",
        new_priority="high",
        reason=("Universal APA targets bypass the assumption questioned by "
                "expert (mutation-specific antigen presentation)."),
        triggered_by="expert_feedback",
        source_evidence="Same as above.",
    ),
    RebalanceEvent(
        timestamp="2026-06-04T13:57:02",
        route_id="imaging_tracers",
        direction="promote",
        old_priority="not_started",
        new_priority="high",
        reason=("Low-cost imaging is HLA-independent and mutation-"
                "independent — addresses scalability concerns."),
        triggered_by="expert_feedback",
        source_evidence="Same as above.",
    ),
    RebalanceEvent(
        timestamp="2026-06-04T13:57:03",
        route_id="theranostics",
        direction="promote",
        old_priority="not_started",
        new_priority="high",
        reason="Companion-diagnostic strategy bypasses single-mutation discriminability concern.",
        triggered_by="expert_feedback",
        source_evidence="Same as above.",
    ),
    RebalanceEvent(
        timestamp="2026-06-04T13:57:04",
        route_id="targeted_delivery",
        direction="promote",
        old_priority="not_started",
        new_priority="high",
        reason="Delivery vehicles can target APA-specific markers regardless of mutation.",
        triggered_by="expert_feedback",
        source_evidence="Same as above.",
    ),
]


def get_rebalance_history(route_id: Optional[str] = None) -> list[RebalanceEvent]:
    """Devuelve la historia, opcionalmente filtrada por route_id."""
    if route_id is None:
        return list(REBALANCE_HISTORY)
    return [e for e in REBALANCE_HISTORY if e.route_id == route_id]


def explain_route_priority(route_id: str) -> str:
    """Devuelve un string humano que explica por qué la ruta tiene su
    prioridad actual basándose en la historia de rebalances."""
    events = get_rebalance_history(route_id)
    if not events:
        return f"No rebalance events recorded for {route_id}."
    last = events[-1]
    return (f"Last rebalance for {route_id}: {last.direction.upper()} "
            f"({last.old_priority} → {last.new_priority}) on {last.timestamp[:10]}. "
            f"Reason: {last.reason}")
