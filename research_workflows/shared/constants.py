"""Constants for the safe research_workflows Phase A scaffold."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_ROOT = ROOT / "research_workflows"
PROFILE_DIR = WORKFLOW_ROOT / "profiles"
REPORT_DIR = WORKFLOW_ROOT / "reports"
LEDGER_PATH = REPORT_DIR / "evidence_ledger.csv"
SUMMARY_PATH = REPORT_DIR / "summary.json"

PROFILE_IDS = (
    "BASELINE_SAFE",
    "DATASET_HUNTER",
    "HYPOTHESIS_EXPANSION_COUNCIL",
    "IMMUNOPEPTIDOMICS_MS_COUNCIL",
    "PET_MOLECULAR_IMAGING_COUNCIL",
    "THERANOSTIC_FEASIBILITY_COUNCIL",
    "ABLATION_FEASIBILITY_COUNCIL",
    "WEBLAB_REDTEAM",
)

SAFE_STATUSES = (
    "BASELINE_SAFE",
    "NOT_IMPLEMENTED",
    "DATA_GAP_BLOCKED",
    "AMBER_HYPOTHESIS",
    "EXPERT_REVIEW_READY",
    "GREEN_COMPUTATIONAL",
    "WEB_LAB_REVIEW_READY",
)

LEDGER_COLUMNS = (
    "candidate_id",
    "target_gene",
    "route_type",
    "source_module",
    "native_or_variant",
    "apa_specificity",
    "normal_adrenal_penalty",
    "whole_body_offtarget_penalty",
    "surface_evidence",
    "hpa_status",
    "gtex_status",
    "cross_dataset_status",
    "mhc_binding_status",
    "processing_status",
    "blast_status",
    "iedb_status",
    "hla_ligand_atlas_status",
    "alphafold_status",
    "presentation_score_50",
    "immunogenicity_score_50",
    "composite_wetlab_score",
    "missing_evidence",
    "evidence_that_would_raise_status",
    "evidence_that_would_kill_candidate",
    "recommended_next_action",
    "recommended_expert_type",
    "confidentiality_level",
    "final_status",
    "lab_ready",
    "web_lab_review_ready",
)
