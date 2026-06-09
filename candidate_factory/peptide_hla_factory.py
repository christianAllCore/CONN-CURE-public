from pathlib import Path
import os
import glob
from .common import read_csv
from .schema import Candidate

ENV_RISK_RESULTS = os.environ.get("CONN_CURE_RISK_RESULTS", "")

DEFAULT_PATTERNS = [
    str(Path(ENV_RISK_RESULTS) / "composite_wetlab_*.csv") if ENV_RISK_RESULTS else "",
    "C:/DATA_LEAD_EC/IP_REGISTROS/_TOOLS/risk_calibration/results/composite_wetlab_*.csv",
    "candidate_factory/input/composite_wetlab_*.csv",
    "multiagente_conn/results/risk_calibration/composite_wetlab_*.csv",
]

def _find_latest_csv():
    files = []
    for pat in DEFAULT_PATTERNS:
        if pat:
            files.extend(glob.glob(pat))
    if not files:
        return None
    return Path(max(files, key=lambda p: Path(p).stat().st_mtime))

def build_peptide_hla_candidates():
    path = _find_latest_csv()
    if path is None:
        return []
    rows = read_csv(path)
    out = []
    for i, row in enumerate(rows, start=1):
        peptide = str(row.get("peptide") or row.get("mutant_peptide") or row.get("sequence") or "").strip()
        gene = str(row.get("gene") or row.get("source_gene") or "").strip().upper()
        if not peptide and not gene:
            continue
        score = row.get("composite_wetlab_score") or row.get("score") or row.get("rank_score") or ""
        out.append(Candidate(
            candidate_id=f"PHLA-{gene or 'UNK'}-{i:04d}",
            modality="peptide_hla",
            gene=gene,
            peptide=peptide,
            mutation=str(row.get("mutation") or row.get("variant") or ""),
            source_dataset=path.name,
            source_branch="risk_calibration_existing_outputs",
            evidence_level="computational_prediction_only",
            main_blocker="Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.",
            next_required_evidence="APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility.",
            status="AMBER_HYPOTHESIS",
            score=str(score),
            notes="Consolidated from existing risk-calibration CSV; not a lab-ready claim.",
        ))
    return out
