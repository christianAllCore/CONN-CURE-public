"""Common candidate schema for Candidate Factory v1.

This module is intentionally lightweight and presentation-safe. It does not
change scientific gates, theranostic scoring, peptide-HLA scoring, or any
existing safety threshold. It only normalizes hypothesis rows so that new
candidate sources can be reviewed in one portfolio.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

ALLOWED_FINAL_STATUS = {
    "RED",
    "AMBER-HYPOTHESIS",
    "GREEN-COMPUTATIONAL",
    "EXPERT-REVIEW-READY",
}

LAB_READY_FORBIDDEN = "LAB-READY"


@dataclass
class CandidateRecord:
    candidate_id: str
    modality: str
    gene_or_peptide: str
    source_dataset: str
    evidence_level: str = "predicted_or_literature"
    surface_status: str = "unknown"
    apa_vs_zgzf: str = "unknown"
    healthy_tissue_risk: str = "unknown"
    ligand_status: str = "unknown"
    main_blocker: str = "Requires independent evidence review."
    next_evidence_needed: str = "Expert review and external evidence."
    final_status: str = "AMBER-HYPOTHESIS"
    notes: str = ""

    def normalized_status(self) -> str:
        status = str(self.final_status or "AMBER-HYPOTHESIS").upper()
        # Cualquier estado tipo LAB-* (LAB-READY, LAB-TEST-...) suena a wet-lab
        # listo: se DEMOTA a revision experta. NUNCA hay un estado lab-ready final.
        if status == LAB_READY_FORBIDDEN or status.startswith("LAB-"):
            return "EXPERT-REVIEW-READY"
        if status not in ALLOWED_FINAL_STATUS:
            return "AMBER-HYPOTHESIS"
        return status

    def to_dict(self) -> dict[str, Any]:
        row = asdict(self)
        row["final_status"] = self.normalized_status()
        row["lab_ready"] = False
        return row


def record_from_row(row: dict[str, Any]) -> CandidateRecord:
    return CandidateRecord(
        candidate_id=str(row.get("candidate_id") or row.get("id") or "").strip(),
        modality=str(row.get("modality") or "unknown").strip(),
        gene_or_peptide=str(row.get("gene_or_peptide") or row.get("gene") or row.get("peptide") or "").strip(),
        source_dataset=str(row.get("source_dataset") or row.get("dataset") or "manual_seed").strip(),
        evidence_level=str(row.get("evidence_level") or "predicted_or_literature").strip(),
        surface_status=str(row.get("surface_status") or "unknown").strip(),
        apa_vs_zgzf=str(row.get("apa_vs_zgzf") or "unknown").strip(),
        healthy_tissue_risk=str(row.get("healthy_tissue_risk") or "unknown").strip(),
        ligand_status=str(row.get("ligand_status") or "unknown").strip(),
        main_blocker=str(row.get("main_blocker") or "Requires independent evidence review.").strip(),
        next_evidence_needed=str(row.get("next_evidence_needed") or "Expert review and external evidence.").strip(),
        final_status=str(row.get("final_status") or "AMBER-HYPOTHESIS").strip(),
        notes=str(row.get("notes") or "").strip(),
    )
