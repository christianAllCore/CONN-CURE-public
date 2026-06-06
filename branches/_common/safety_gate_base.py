"""Base class para todos los safety gates de CONN-CURE v2.

Cada gate concreto vive en `safety_gates/` y hereda de `SafetyGate`.
Un gate toma un Candidate y devuelve un GateResult con status y razón.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from .candidate_schema import Candidate


class GateStatus:
    """Resultados canónicos."""
    GREEN  = "green"   # puede ir a revisión experta
    AMBER  = "amber"   # requiere revisión o datos faltantes
    RED    = "red"     # NO avanzar (riesgo crítico)
    BLACK  = "black"   # excluir (incompatible con cualquier ruta)
    UNKNOWN = "unknown"

    ALL = (GREEN, AMBER, RED, BLACK, UNKNOWN)

    PRIORITY_ORDER = {BLACK: 0, RED: 1, AMBER: 2, UNKNOWN: 3, GREEN: 4}

    @staticmethod
    def worst_of(statuses: list[str]) -> str:
        """Devuelve el peor status de una lista. Útil para agregar varios gates."""
        if not statuses:
            return GateStatus.UNKNOWN
        return min(statuses, key=lambda s: GateStatus.PRIORITY_ORDER.get(s, 99))


@dataclass
class GateResult:
    """Resultado de aplicar un gate a un candidate."""
    gate_name: str
    status: str               # uno de GateStatus.ALL
    reason: str = ""          # explicación humana
    evidence: list[str] = field(default_factory=list)
    rescue_possible: bool = False
    required_data: list[str] = field(default_factory=list)
    exclusion_reason: Optional[str] = None

    def to_dict(self) -> dict:
        from dataclasses import asdict
        return asdict(self)


class SafetyGate:
    """Base abstracta. Cada gate concreto override evaluate()."""
    name: str = "unnamed_gate"
    description: str = ""

    def evaluate(self, candidate: "Candidate") -> GateResult:
        raise NotImplementedError(
            f"Gate {self.__class__.__name__} debe implementar evaluate()"
        )

    def __call__(self, candidate: "Candidate") -> GateResult:
        return self.evaluate(candidate)


def apply_gates(
    candidate: "Candidate",
    gates: list[SafetyGate],
) -> tuple[str, list[GateResult]]:
    """Aplica una lista de gates a un candidate.

    Devuelve (worst_status, [all_results]).
    El worst_status es el que define si el candidate sigue o no.
    """
    results = [g.evaluate(candidate) for g in gates]
    worst = GateStatus.worst_of([r.status for r in results])
    return worst, results
