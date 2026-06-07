"""
CONN-CURE v29.3 — Functional Risk Gate.

This module adds conservative functional-risk downgrades for targets that
can look attractive computationally but are biologically risky because of
known endocrine signaling roles.

No treatment, dosing, synthesis, experimental protocol, or clinical claim
is generated here.
"""

FUNCTIONAL_RISK_TARGETS = {
    "MC2R": {
        "status": "AMBER_HYPOTHESIS",
        "risk_label": "MC2R_FUNCTIONAL_ENDOCRINE_RISK",
        "reason": (
            "MC2R is the ACTH receptor in adrenal steroidogenic physiology. "
            "Surface accessibility alone is not enough: unresolved agonism/"
            "antagonism/internalization and adrenal-normal signaling risk can "
            "create false GREEN status."
        ),
        "next_evidence": (
            "MC2R/ACTH functional risk review; adrenal normal ZF/ZG context; "
            "ligand agonism/antagonism/neutrality evidence; cortisol/"
            "steroidogenesis pathway risk review; protein-level APA vs normal "
            "adrenal confirmation."
        ),
    }
}


def apply_functional_risk_gate(candidate):
    """
    Downgrade known functional-risk targets conservatively.

    Parameters
    ----------
    candidate:
        candidate_factory.schema.Candidate

    Returns
    -------
    candidate:
        Same object, modified in-place if a functional risk applies.
    """
    gene = str(getattr(candidate, "gene", "") or "").strip().upper()
    rule = FUNCTIONAL_RISK_TARGETS.get(gene)
    if not rule:
        return candidate

    old_status = str(getattr(candidate, "status", "") or "").upper()
    if old_status in {"GREEN_COMPUTATIONAL", "EXPERT_REVIEW_READY"}:
        candidate.status = rule["status"]

    blocker = getattr(candidate, "main_blocker", "") or ""
    add_blocker = f"{rule['risk_label']}: {rule['reason']}"
    if rule["risk_label"] not in blocker:
        candidate.main_blocker = (blocker + "; " if blocker else "") + add_blocker

    next_ev = getattr(candidate, "next_required_evidence", "") or ""
    if "MC2R/ACTH functional risk review" not in next_ev:
        candidate.next_required_evidence = (
            next_ev + "; " if next_ev else ""
        ) + rule["next_evidence"]

    notes = getattr(candidate, "notes", "") or ""
    note_add = "v29.3 functional-risk gate applied: MC2R downgraded unless endocrine signaling risk is resolved."
    if "v29.3 functional-risk gate" not in notes:
        candidate.notes = (notes + " | " if notes else "") + note_add

    return candidate
