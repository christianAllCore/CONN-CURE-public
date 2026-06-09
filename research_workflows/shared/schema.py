"""Small schema helpers for Phase A research workflow records."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

from .constants import LEDGER_COLUMNS
from .guards import enforce_lab_ready_false, normalize_status, validate_public_safe


@dataclass
class LedgerRecord:
    """Minimal public-safe evidence ledger record."""

    candidate_id: str = ""
    target_gene: str = ""
    route_type: str = "infrastructure"
    source_module: str = "research_workflows.phase_a"
    native_or_variant: str = "not_applicable"
    apa_specificity: str = "not_evaluated"
    normal_adrenal_penalty: str = "not_evaluated"
    whole_body_offtarget_penalty: str = "not_evaluated"
    surface_evidence: str = "not_evaluated"
    hpa_status: str = "not_evaluated"
    gtex_status: str = "not_evaluated"
    cross_dataset_status: str = "not_evaluated"
    mhc_binding_status: str = "not_evaluated"
    processing_status: str = "not_evaluated"
    blast_status: str = "not_evaluated"
    iedb_status: str = "not_evaluated"
    hla_ligand_atlas_status: str = "not_evaluated"
    alphafold_status: str = "not_evaluated"
    presentation_score_50: str = "not_scored"
    immunogenicity_score_50: str = "not_scored"
    composite_wetlab_score: str = "not_scored"
    missing_evidence: str = "real evidence not provided in Phase A"
    evidence_that_would_raise_status: str = "future phase with real evidence"
    evidence_that_would_kill_candidate: str = "external evidence against hypothesis"
    recommended_next_action: str = "continue to Phase B when ready"
    recommended_expert_type: str = "not_applicable"
    confidentiality_level: str = "public_safe"
    final_status: str = "DATA_GAP_BLOCKED"
    lab_ready: bool = False
    web_lab_review_ready: bool = False


def record_to_dict(record: LedgerRecord | dict[str, Any]) -> dict[str, Any]:
    """Normalize a record to the fixed ledger column set."""
    raw = asdict(record) if isinstance(record, LedgerRecord) else dict(record)
    raw["final_status"] = normalize_status(raw.get("final_status"))
    raw = enforce_lab_ready_false(raw)
    raw.setdefault("web_lab_review_ready", False)
    out = {col: raw.get(col, "") for col in LEDGER_COLUMNS}
    validate_public_safe(out)
    return out
