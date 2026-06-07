from .functional_risk_gate import apply_functional_risk_gate

def falsify(candidates):
    out = []
    for c in candidates:
        c.normalize()
        blockers = [c.main_blocker] if c.main_blocker else []
        status = c.status
        modality = c.modality.lower()
        surface = str(c.surface_status or "").upper()
        risk = str(c.healthy_tissue_risk or "").upper()

        if any(x in status for x in ("LAB_READY", "THERAPEUTIC_READY", "CLINICAL_READY")):
            status = "AMBER_HYPOTHESIS"
            blockers.append("forbidden automatic readiness label removed")
        if risk in {"HIGH", "RED", "BLACK"}:
            status = "RED"
            blockers.append("healthy/off-target risk is high or red")
        if modality in {"surface_target", "theranostic"} and surface == "NO_SURFACE":
            status = "RED"
            blockers.append("external targeting route blocked by no-surface gate")
        if modality == "peptide_hla":
            if status != "RED":
                status = "AMBER_HYPOTHESIS"
            blockers.append("peptide-HLA requires natural presentation evidence before promotion")
        if not c.next_required_evidence:
            c.next_required_evidence = "independent expert review; additional evidence required"

        c.status = status
        c.main_blocker = "; ".join(dict.fromkeys([b for b in blockers if b]))

        # v29.3: target-specific functional endocrine risk downgrades.
        c = apply_functional_risk_gate(c)

        out.append(c.normalize())
    return out
