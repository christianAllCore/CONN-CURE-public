from .common import PROJECT_ROOT, read_json, safe_float
from .schema import Candidate

SUMMARY_PATH = PROJECT_ROOT / "branches" / "theranostics" / "reports" / "theranostic_summary.json"

def build_theranostic_candidates():
    data = read_json(SUMMARY_PATH, default={})
    rows = data.get("candidate_rows", []) if isinstance(data, dict) else []
    out = []
    for i, row in enumerate(rows, start=1):
        gene = str(row.get("gene", "") or "").strip().upper()
        cid = str(row.get("candidate_id", "") or f"THER-{gene or i}").strip()
        imaging = str(row.get("imaging_status", "") or "").upper()
        delivery = str(row.get("delivery_status", "") or "").upper()
        safety_color = str(row.get("safety_color", "") or "").upper()
        readiness = str(row.get("theranostic_readiness", "") or "").upper()
        blocker = str(row.get("main_blocker", "") or "")

        if imaging == "RED" or safety_color in {"RED", "BLACK"}:
            status = "RED"
        elif readiness == "HIGH" and safety_color not in {"RED", "BLACK"}:
            status = "GREEN_COMPUTATIONAL"
        else:
            status = "AMBER_HYPOTHESIS"

        ligand = str(row.get("ligand", "") or "")
        ligand_evidence = str(row.get("ligand_evidence", "") or "")
        ligand_status = "available" if ligand else "missing"
        if ligand_evidence:
            ligand_status += f":{ligand_evidence}"

        next_evidence = "expert review; protein/surface confirmation; independent off-target review"
        if status == "RED":
            next_evidence = "do not promote; address blocker only if new evidence changes gate"
        elif "internal" in blocker.lower() or "surface" in blocker.lower():
            next_evidence = "surface/accessibility evidence required"

        out.append(Candidate(
            candidate_id=f"THER-{cid}",
            modality="theranostic",
            gene=gene,
            protein_name=row.get("protein_name", ""),
            ligand=ligand,
            source_dataset="theranostic_summary.json",
            source_branch="branches/theranostics",
            apa_vs_normal_log2=str(row.get("apa_vs_normal_log2", "") or ""),
            surface_status=str(row.get("surface_accessible", "")),
            subcellular_location=row.get("subcellular_location", ""),
            healthy_tissue_risk=safety_color,
            ligand_status=ligand_status,
            evidence_level="computed_from_theranostic_branch",
            main_blocker=blocker,
            next_required_evidence=next_evidence,
            status=status,
            score=f"{safe_float(row.get('THERANOSTIC_FEASIBILITY_SCORE', 0)):.1f}",
            notes=f"imaging={imaging}; delivery={delivery}; readiness={readiness}",
        ))
    return out
