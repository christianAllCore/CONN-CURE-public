from dataclasses import dataclass, asdict

ALLOWED_STATUS = {
    "RED",
    "AMBER_HYPOTHESIS",
    "GREEN_COMPUTATIONAL",
    "EXPERT_REVIEW_READY",
}

FORBIDDEN_AUTOMATIC_STATUS = {
    "LAB_READY",
    "THERAPEUTIC_READY",
    "CLINICAL_READY",
    "THERAPEUTIC_CANDIDATE",
}

CANDIDATE_COLUMNS = [
    "candidate_id", "modality", "gene", "protein_name", "peptide", "mutation",
    "ligand", "source_dataset", "source_branch", "apa_expression",
    "normal_adrenal_expression", "apa_vs_normal_log2", "surface_status",
    "subcellular_location", "healthy_tissue_risk", "ligand_status",
    "evidence_level", "main_blocker", "next_required_evidence", "status",
    "score", "notes",
]

@dataclass
class Candidate:
    candidate_id: str
    modality: str
    gene: str = ""
    protein_name: str = ""
    peptide: str = ""
    mutation: str = ""
    ligand: str = ""
    source_dataset: str = ""
    source_branch: str = ""
    apa_expression: str = ""
    normal_adrenal_expression: str = ""
    apa_vs_normal_log2: str = ""
    surface_status: str = ""
    subcellular_location: str = ""
    healthy_tissue_risk: str = ""
    ligand_status: str = ""
    evidence_level: str = "computational_only"
    main_blocker: str = ""
    next_required_evidence: str = ""
    status: str = "AMBER_HYPOTHESIS"
    score: str = ""
    notes: str = ""

    def normalize(self):
        status = str(self.status or "AMBER_HYPOTHESIS").strip().upper()
        if status in FORBIDDEN_AUTOMATIC_STATUS:
            status = "AMBER_HYPOTHESIS"
            self.main_blocker = ((self.main_blocker + " | ") if self.main_blocker else "") + "Automatic lab/therapeutic/clinical readiness labels are forbidden."
        if status not in ALLOWED_STATUS:
            status = "AMBER_HYPOTHESIS"
        self.status = status
        return self

    def to_row(self):
        self.normalize()
        d = asdict(self)
        return {c: d.get(c, "") for c in CANDIDATE_COLUMNS}
