"""truth_ladder.py — single-source TRUTH LADDER / reliability gate for every computational candidate.

A candidate is only as trustworthy as the weakest evidence behind it. This module assigns an explicit
`truth_level` (LEVEL_0..LEVEL_5) plus the supporting status columns, enforcing the hard rules of
PROMPT_BLOOD_COMPUTE_ONLY.md (ADDENDUM CRÍTICO). It NEVER invents predictor/assay results: missing tools
stay NEEDS_* / NOT_AVAILABLE / NOT_DONE. Nothing is "strong/validated/ready/lab-ready/serious" below
LEVEL_3; no neoantigen is "validated" below LEVEL_4.

The same function is reused by the blood compute engine (leaderboard + bridge) and the candidate factory
(neoantigen table + master ranking) so the ladder is identical everywhere.
"""
from __future__ import annotations

from typing import Any

# ---- ordered levels ------------------------------------------------------------------------------
LEVELS = [
    "LEVEL_0_SYNTHETIC_SMOKE",
    "LEVEL_1_COMPUTED_WITH_ASSUMED_HLA",
    "LEVEL_2_COMPUTED_WITH_REAL_HLA",
    "LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION",
    "LEVEL_4_MS_PRESENTATION_CONFIRMED",
    "LEVEL_5_TCELL_RECOGNITION_CONFIRMED",
]

# ---- allowed enum values (per the ADDENDUM) ------------------------------------------------------
HLA_STATUSES = {"REAL_HLA", "ASSUMED_HLA", "POPULATION_HLA", "MISSING_HLA"}
MUTATION_STATUSES = {"REAL_MUTATION_CONFIRMED", "ASSUMED_MUTATION", "SUBTYPE_LIKE_ONLY",
                     "MISSING_MUTATION_CONFIRMATION"}
SEQUENCE_STATUSES = {"REAL_UNIPROT_SEQUENCE", "PATIENT_DERIVED_SEQUENCE", "SYNTHETIC_SMOKE_SEQUENCE",
                     "MISSING_SEQUENCE"}
PREDICTOR_STATUSES = {"RUN_OK", "NEEDS_NETMHCPAN", "NEEDS_MHCFLURRY", "NEEDS_BLAST", "NOT_AVAILABLE",
                      "FAILED_WITH_ERROR"}
MS_STATUSES = {"MS_CONFIRMED", "NEEDS_MS", "NOT_DONE"}
TCELL_STATUSES = {"TCELL_CONFIRMED", "NEEDS_TCELL", "NOT_DONE"}
RELIABILITY = {"SMOKE_ONLY", "LOW", "MEDIUM", "HIGH_COMPUTATIONAL_ONLY", "EXPERIMENTALLY_SUPPORTED"}
BIO_VALIDATION = {"NOT_VALIDATED", "MUTATION_CONFIRMED_ONLY", "PRESENTATION_CONFIRMED", "T_CELL_CONFIRMED"}

# the 12 columns this module appends to a candidate row
TRUTH_COLUMNS = ["truth_level", "hla_status", "mutation_status", "sequence_status", "netmhcpan_status",
                 "mhcflurry_status", "blast_status", "ms_status", "tcell_status",
                 "computational_reliability", "biological_validation_status", "do_not_overclaim_reason"]

# words that may NEVER describe a candidate below LEVEL_3 (used by tests + callers as a guard)
FORBIDDEN_STRENGTH_WORDS = ("strong candidate", "high confidence", "validated candidate", "lab-ready",
                            "lab_ready", "ready for", "serious candidate", "clinically ready")


def assess_truth(*, synthetic_smoke: bool,
                 hla_status: str = "MISSING_HLA",
                 mutation_status: str = "MISSING_MUTATION_CONFIRMATION",
                 sequence_status: str = "MISSING_SEQUENCE",
                 netmhcpan_status: str = "NEEDS_NETMHCPAN",
                 mhcflurry_status: str = "NEEDS_MHCFLURRY",
                 blast_status: str = "NEEDS_BLAST",
                 ms_status: str = "NEEDS_MS",
                 tcell_status: str = "NEEDS_TCELL",
                 kind: str = "neoantigen") -> dict[str, Any]:
    """Return the 12 truth-ladder columns enforcing rules 1-10 of the ADDENDUM.

    `kind` ('neoantigen' | 'signature' | 'molecule' | 'surface' | 'blood') only tweaks the human-readable
    do_not_overclaim_reason; the level logic is identical and evidence-driven.
    """
    real_hla = hla_status == "REAL_HLA"
    real_mut = mutation_status == "REAL_MUTATION_CONFIRMED"
    ms_ok = ms_status == "MS_CONFIRMED"
    tcell_ok = tcell_status == "TCELL_CONFIRMED"
    smoke_seq = sequence_status == "SYNTHETIC_SMOKE_SEQUENCE"
    predictors_ok = (netmhcpan_status == "RUN_OK" and mhcflurry_status == "RUN_OK"
                     and blast_status == "RUN_OK")

    # ---- truth_level (rules 1-5 + 8) -------------------------------------------------------------
    if synthetic_smoke or smoke_seq:          # rule 1 + rule 8
        level = 0
    else:
        level = 1                              # computed, HLA not real -> ceiling LEVEL_1 (rule 2)
        if real_hla:
            level = 2                          # rule 2 satisfied
            if real_mut:
                level = 3                      # rule 3 satisfied
                if ms_ok:
                    level = 4                  # rule 4 satisfied
                    if tcell_ok:
                        level = 5              # rule 5 satisfied
    truth_level = LEVELS[level]

    # ---- computational_reliability (rule 6) ------------------------------------------------------
    if synthetic_smoke or smoke_seq:
        reliability = "SMOKE_ONLY"
    elif level >= 4:
        reliability = "EXPERIMENTALLY_SUPPORTED"
    elif predictors_ok:                        # rule 6: HIGH only if NetMHCpan + MHCflurry (+BLAST) ran
        reliability = "HIGH_COMPUTATIONAL_ONLY"
    elif netmhcpan_status == "RUN_OK" or mhcflurry_status == "RUN_OK":
        reliability = "MEDIUM"
    else:
        reliability = "LOW"

    # ---- biological_validation_status ------------------------------------------------------------
    if tcell_ok:
        bio = "T_CELL_CONFIRMED"
    elif ms_ok:
        bio = "PRESENTATION_CONFIRMED"
    elif real_mut:
        bio = "MUTATION_CONFIRMED_ONLY"
    else:
        bio = "NOT_VALIDATED"

    # ---- do_not_overclaim_reason (rule 10) -------------------------------------------------------
    reasons: list[str] = []
    if synthetic_smoke or smoke_seq:
        reasons.append("synthetic smoke -> LEVEL_0, proves only that the engine runs, NOT a biological result")
    if not real_hla:
        reasons.append("no real patient HLA -> cannot exceed LEVEL_1")
    if not real_mut:
        reasons.append("mutation is subtype-like/assumed (not FFPE/ddPCR/NGS confirmed) -> cannot exceed LEVEL_2")
    if not ms_ok:
        reasons.append("no MS-immunopeptidomics -> not presentation-validated, cannot exceed LEVEL_3")
    if not tcell_ok:
        reasons.append("no T-cell assay -> cannot exceed LEVEL_4")
    if netmhcpan_status != "RUN_OK" or mhcflurry_status != "RUN_OK":
        reasons.append("binding predictors not run (NEEDS_*) -> reliability not HIGH")
    if blast_status != "RUN_OK":
        reasons.append("BLAST not run -> NEEDS_BLAST, not eligible for top tier")
    reason = "; ".join(reasons) if reasons else ("computational candidate; experimentally unvalidated")

    return {"truth_level": truth_level, "hla_status": hla_status, "mutation_status": mutation_status,
            "sequence_status": sequence_status, "netmhcpan_status": netmhcpan_status,
            "mhcflurry_status": mhcflurry_status, "blast_status": blast_status, "ms_status": ms_status,
            "tcell_status": tcell_status, "computational_reliability": reliability,
            "biological_validation_status": bio, "do_not_overclaim_reason": reason}


def level_index(truth_level: str) -> int:
    """0..5 ordinal for a truth_level string (so callers can compare/cap)."""
    return LEVELS.index(truth_level) if truth_level in LEVELS else -1


def top_tier_eligible(row: dict[str, Any]) -> bool:
    """Rule 7 + the LEVEL_3 floor: a candidate is 'top tier' ONLY at LEVEL_3+ with BLAST actually run."""
    return level_index(row.get("truth_level", "")) >= 3 and row.get("blast_status") == "RUN_OK"


def count_by_level(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Distribution of rows across the six levels (for the manifest + RUN_EVIDENCE gate section)."""
    counts = {lv: 0 for lv in LEVELS}
    for r in rows:
        lv = r.get("truth_level")
        if lv in counts:
            counts[lv] += 1
    return counts
