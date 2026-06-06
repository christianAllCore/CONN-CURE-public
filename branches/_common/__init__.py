"""Common types/utilities shared across all CONN-CURE v2 branches."""
from .candidate_schema import Candidate, CandidateType, MaturityLevel
from .safety_gate_base import SafetyGate, GateResult, GateStatus
from .score_dimensions import SCORE_DIMENSIONS

__all__ = [
    "Candidate", "CandidateType", "MaturityLevel",
    "SafetyGate", "GateResult", "GateStatus",
    "SCORE_DIMENSIONS",
]
