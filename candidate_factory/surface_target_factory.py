from .common import PROJECT_ROOT, read_csv, surface_status, healthy_risk, window_status
from .schema import Candidate

REAL_TARGETS = PROJECT_ROOT / "branches" / "theranostics" / "examples" / "real_targets.csv"
SEED_TARGETS = PROJECT_ROOT / "branches" / "theranostics" / "examples" / "literature_seed_targets.csv"

def _target_source_path():
    return REAL_TARGETS if REAL_TARGETS.exists() else SEED_TARGETS

def build_surface_candidates():
    path = _target_source_path()
    rows = read_csv(path)
    out = []
    for i, row in enumerate(rows, start=1):
        gene = str(row.get("gene", "") or "").strip().upper()
        if not gene:
            continue
        surf = surface_status(row.get("subcellular_location", ""))
        risk = healthy_risk(row)
        win = window_status(row.get("apa_vs_normal_log2", ""))

        blockers = []
        next_evidence = []
        if surf in {"NO_SURFACE", "DATA_GAP", "UNKNOWN"}:
            blockers.append(f"surface gate={surf}")
            next_evidence.append("confirm protein localization / surface accessibility")
        if win in {"NO_WINDOW", "WEAK_WINDOW", "DATA_GAP"}:
            blockers.append(f"APA-vs-ZG/ZF window={win}")
            next_evidence.append("replicate APA vs ZG/ZF dataset or add protein evidence")
        if risk == "HIGH":
            blockers.append("critical healthy tissue expression HIGH")
            next_evidence.append("off-target review in healthy tissue atlas")
        elif risk == "UNKNOWN":
            blockers.append("healthy tissue risk UNKNOWN")
            next_evidence.append("complete healthy tissue expression coverage")

        if surf == "NO_SURFACE" or win == "NO_WINDOW" or risk == "HIGH":
            status = "RED"
        elif surf == "SURFACE" and win in {"STRONG_WINDOW", "MODERATE_WINDOW"} and risk in {"LOW", "MEDIUM"}:
            status = "GREEN_COMPUTATIONAL"
            next_evidence.append("independent expert review; protein-level APA confirmation")
        else:
            status = "AMBER_HYPOTHESIS"

        score = 0.0
        if surf == "SURFACE":
            score += 35
        if win == "STRONG_WINDOW":
            score += 35
        elif win == "MODERATE_WINDOW":
            score += 25
        elif win == "WEAK_WINDOW":
            score += 10
        if risk == "LOW":
            score += 20
        elif risk == "MEDIUM":
            score += 10

        out.append(Candidate(
            candidate_id=f"SURF-{gene or i}",
            modality="surface_target",
            gene=gene,
            protein_name=row.get("protein_name", ""),
            source_dataset=path.name,
            source_branch="surface_target_factory",
            apa_expression=row.get("apa_expression", ""),
            normal_adrenal_expression=row.get("normal_adrenal_expression", ""),
            apa_vs_normal_log2=str(row.get("apa_vs_normal_log2", "") or ""),
            surface_status=surf,
            subcellular_location=row.get("subcellular_location", ""),
            healthy_tissue_risk=risk,
            ligand_status="not_evaluated_here",
            evidence_level="computational_expression_localization",
            main_blocker="; ".join(blockers) if blockers else "No critical computational blocker in this factory.",
            next_required_evidence="; ".join(dict.fromkeys(next_evidence)) if next_evidence else "independent expert review",
            status=status,
            score=f"{score:.1f}",
            notes=row.get("notes", ""),
        ))
    return out
