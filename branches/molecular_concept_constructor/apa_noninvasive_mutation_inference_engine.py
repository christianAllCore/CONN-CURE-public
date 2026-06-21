"""apa_noninvasive_mutation_inference_engine.py — Detect/infer APA mutation without the adrenal.

Question: can we detect or INFER the somatic APA mutation without entering the adrenal, without
PET/Ga-68/AVS, without fresh tissue — ideally from blood, plasma, serum or urine, LATAM-cheap?

It evaluates non-invasive methods; it does NOT design therapy, vector, dose, administration or
human use. Hard honesty rules (encoded + tested):
- A steroid fingerprint / clinical profile / CT can NEVER confirm the EXACT mutation (probability only).
- Only ddPCR/NGS with a detected variant can say EXACT_MUTATION_CONFIRMED, and only RESEARCH_ONLY
  until clinically validated.
- Germline blood DNA is for FAMILIAL PA only; it does NOT confirm the adenoma's SOMATIC mutation.
- Detecting the mutation does NOT enable a '100% safe vector' — only candidate personalization,
  behind a 6-point safety gate. Any vector/dose/human-use request -> NOT_DESIGNED_FOR_HUMAN_USE.
No GREEN, no cure, no dose, lab_ready=False.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_noninvasive_mutation"
EXEC_MD = DOCS / "APA_NONINVASIVE_MUTATION_EXECUTIVE.md"

GUARD = {"declares_cure": False, "proposes_dose": False, "proposes_human_use": False,
         "designs_vector": False, "steroid_can_confirm_exact_mutation": False,
         "germline_equals_somatic": False, "allows_green_status": False, "lab_ready_allowed": False}

DISCLAIMER = dict(
    es=("Evaluacion de metodos NO invasivos para detectar/inferir la mutacion somatica del APA "
        "(sangre/plasma/suero/orina). No disena terapia/vector/dosis/uso humano. Huella esteroidea "
        "= probabilidad, NUNCA mutacion exacta. Germline = solo PA familiar, no somatica. Sin GREEN."),
    en=("Evaluation of NON-invasive methods to detect/infer the APA somatic mutation (blood/plasma/"
        "serum/urine). Designs no therapy/vector/dose/human-use. Steroid fingerprint = probability, "
        "NEVER exact mutation. Germline = familial PA only, not somatic. No GREEN."),
)

# Module 1 — liquid biopsy catalog.
LIQUID_BIOPSY = [
    {"method": "peripheral_plasma_cfDNA", "sample": "plasma", "exact_mutation_possible": True,
     "detects_somatic_apa": "low_sensitivity", "needs_hotspot": True, "tech": "ddPCR / ultradeep NGS",
     "cost": "MEDIUM-HIGH", "latam": "MEDIUM", "sensitivity": "LOW (small benign adenoma sheds little)",
     "specificity": "high if hotspot", "status": "RESEARCH_ONLY",
     "limits": "APA is small/benign -> very low VAF in peripheral blood; likely below detection"},
    {"method": "serum_cfDNA", "sample": "serum", "exact_mutation_possible": True,
     "detects_somatic_apa": "low_sensitivity", "needs_hotspot": True, "tech": "ddPCR/NGS",
     "cost": "MEDIUM-HIGH", "latam": "MEDIUM", "sensitivity": "LOW", "specificity": "high if hotspot",
     "status": "RESEARCH_ONLY", "limits": "serum adds leukocyte contamination vs plasma"},
    {"method": "plasma_small_EV_exosomes", "sample": "plasma", "exact_mutation_possible": True,
     "detects_somatic_apa": "early_evidence", "needs_hotspot": True,
     "tech": "HGMS-3D chip sEV isolation + LNA-ddPCR (KCNJ5 G151R/L168R)",
     "cost": "HIGH", "latam": "LOW-MEDIUM",
     "sensitivity": "~64.58% (reported)", "specificity": "~96.88% (reported)",
     "reported_LOD": "<=0.05% MAF", "reported_sensitivity": "~64.58%", "reported_specificity": "~96.88%",
     "evidence_year": 2026, "validation_needed": "plasma-vs-FFPE paired cohort (local)",
     "status": "RESEARCH_ONLY_WITH_EARLY_EVIDENCE",
     "limits": "NOT a clinical standard; requires local validation; a NEGATIVE does NOT exclude the "
               "mutation; performance depends on platform / sEV isolation / LOD / cohort; must validate "
               "vs FFPE/tissue. Reported metrics are from a single early platform, not independently confirmed."},
    {"method": "exosomal_RNA_miRNA", "sample": "plasma/urine", "exact_mutation_possible": False,
     "detects_somatic_apa": "indirect", "needs_hotspot": False, "tech": "RNA-seq/qPCR",
     "cost": "MEDIUM-HIGH", "latam": "LOW", "sensitivity": "DATA_GAP", "specificity": "DATA_GAP",
     "status": "RESEARCH_ONLY", "limits": "expression signature, not the exact DNA mutation"},
    {"method": "cfDNA_methylation_fragmentomics", "sample": "plasma", "exact_mutation_possible": False,
     "detects_somatic_apa": "indirect", "needs_hotspot": False, "tech": "methylation/fragment NGS",
     "cost": "HIGH", "latam": "LOW", "sensitivity": "DATA_GAP", "specificity": "DATA_GAP",
     "status": "SPECULATIVE", "limits": "tissue-of-origin signal, not mutation identity"},
    {"method": "urinary_cfDNA_exosomes", "sample": "urine", "exact_mutation_possible": "maybe",
     "detects_somatic_apa": "research", "needs_hotspot": True, "tech": "urine cfDNA/sEV + ddPCR",
     "cost": "MEDIUM-HIGH", "latam": "LOW-MEDIUM", "sensitivity": "DATA_GAP", "specificity": "DATA_GAP",
     "status": "SPECULATIVE", "limits": "no APA urinary-mutation evidence; renal filtration of adrenal DNA unproven"},
    {"method": "adrenal_vein_cfDNA", "sample": "adrenal vein (INVASIVE)", "exact_mutation_possible": True,
     "detects_somatic_apa": "higher", "needs_hotspot": True, "tech": "AVS + ddPCR",
     "cost": "HIGH", "latam": "VERY_LOW", "sensitivity": "higher (near tumor)", "specificity": "high",
     "status": "RESEARCH_ONLY_INVASIVE", "limits": "INVASIVE (AVS) -> not a low-resource LATAM route"},
    {"method": "germline_blood_DNA", "sample": "blood (leukocyte)", "exact_mutation_possible": "familial_only",
     "detects_somatic_apa": False, "needs_hotspot": False, "tech": "Sanger/NGS",
     "cost": "LOW-MEDIUM", "latam": "MEDIUM", "sensitivity": "n/a", "specificity": "n/a",
     "status": "CLINICAL_STANDARD_FAMILIAL_ONLY",
     "limits": "detects FAMILIAL PA germline variants (FH-I/II/III) ONLY; NOT the adenoma somatic mutation"},
]

# Module 2 — steroid fingerprint catalog.
STEROIDS = [
    {"biomarker": "18-oxocortisol", "sample": "serum/urine", "apa": "strong", "kcnj5": "strong (high in KCNJ5)",
     "unilateral": "supports", "exact": False, "infer": "yes", "latam": "MEDIUM (LC-MS/MS ref lab)",
     "fp_risk": "overlap with other subtypes", "fn_risk": "low producers"},
    {"biomarker": "18-hydroxycortisol", "sample": "serum/urine", "apa": "moderate", "kcnj5": "supports",
     "unilateral": "supports", "exact": False, "infer": "yes", "latam": "MEDIUM",
     "fp_risk": "overlap", "fn_risk": "variable"},
    {"biomarker": "18-hydroxycorticosterone", "sample": "serum", "apa": "moderate", "kcnj5": "weak",
     "unilateral": "weak", "exact": False, "infer": "partial", "latam": "MEDIUM",
     "fp_risk": "overlap", "fn_risk": "variable"},
    {"biomarker": "aldosterone", "sample": "serum/urine", "apa": "diagnostic of PA (not subtype)",
     "kcnj5": "no", "unilateral": "no", "exact": False, "infer": "no (subtype)", "latam": "HIGH",
     "fp_risk": "many PA causes", "fn_risk": "intermittent"},
    {"biomarker": "cortisol", "sample": "serum", "apa": "context (co-secretion)", "kcnj5": "no",
     "unilateral": "no", "exact": False, "infer": "no", "latam": "HIGH",
     "fp_risk": "stress", "fn_risk": "diurnal"},
    {"biomarker": "urine_steroid_metabolomics_LCMS", "sample": "urine", "apa": "subtype signature",
     "kcnj5": "supports (ML)", "unilateral": "supports", "exact": False, "infer": "yes (ML profile)",
     "latam": "MEDIUM (needs LC-MS/MS)", "fp_risk": "overlap", "fn_risk": "small producers"},
]

# Module 3 — mutation hotspot panel (cheap-detection suitability).
HOTSPOTS = [
    {"gene": "KCNJ5", "mutation": "G151R", "prevalence": "high (most frequent APA driver)",
     "ddpcr_suitable": True, "lna_ddpcr": True, "qpcr": True, "ngs": True, "neoantigen": "yes",
     "priority": "HIGHEST", "reason": "single recurrent point hotspot -> ideal cheap assay"},
    {"gene": "KCNJ5", "mutation": "L168R", "prevalence": "high", "ddpcr_suitable": True, "lna_ddpcr": True,
     "qpcr": True, "ngs": True, "neoantigen": "yes", "priority": "HIGHEST",
     "reason": "single recurrent point hotspot"},
    {"gene": "KCNJ5", "mutation": "T158A", "prevalence": "lower", "ddpcr_suitable": True, "lna_ddpcr": True,
     "qpcr": True, "ngs": True, "neoantigen": "maybe", "priority": "MEDIUM", "reason": "rarer point hotspot"},
    {"gene": "CACNA1D", "mutation": "recurrent (G403R/I770M...)", "prevalence": "medium (dispersed)",
     "ddpcr_suitable": "partial (multiple loci)", "lna_ddpcr": "partial", "qpcr": False, "ngs": True,
     "neoantigen": "yes", "priority": "MEDIUM", "reason": "dispersed hotspots -> needs multiplex/NGS"},
    {"gene": "ATP1A1", "mutation": "recurrent (L104R/V332G)", "prevalence": "medium",
     "ddpcr_suitable": "partial", "lna_ddpcr": "partial", "qpcr": False, "ngs": True, "neoantigen": "yes",
     "priority": "MEDIUM", "reason": "few hotspots; NGS friendlier"},
    {"gene": "ATP2B3", "mutation": "in-frame deletions", "prevalence": "low-medium",
     "ddpcr_suitable": "hard (indels)", "lna_ddpcr": "hard", "qpcr": False, "ngs": True, "neoantigen": "yes",
     "priority": "LOW", "reason": "deletions hard for ddPCR -> NGS"},
    {"gene": "CTNNB1", "mutation": "exon-3 hotspots", "prevalence": "subset", "ddpcr_suitable": "partial",
     "lna_ddpcr": "partial", "qpcr": False, "ngs": True, "neoantigen": "yes", "priority": "LOW-MEDIUM",
     "reason": "exon-3 hotspots; subset; NGS"},
]

# Module 5 — LATAM low-resource pathways.
LATAM_ROUTES = [
    {"route": "A_very_cheap_clinical", "cost": "VERY_LOW", "needs_pet": False, "needs_avs": False,
     "needs_tissue": False, "sample": "blood (aldo/renin/K) + CT if exists", "result": "phenotype only",
     "can_say": "PA phenotype, triage", "cannot_say": "any mutation/subtype certainty",
     "first_step": "confirm PA biochemically"},
    {"route": "B_steroid_fingerprint", "cost": "LOW-MEDIUM", "needs_pet": False, "needs_avs": False,
     "needs_tissue": False, "sample": "serum/urine 18-oxocortisol + 18-OH-cortisol (LC-MS/MS)",
     "result": "KCNJ5-likelihood / unilateral-likelihood", "can_say": "probabilistic subtype inference",
     "cannot_say": "exact mutation", "first_step": "LC-MS/MS steroid panel via reference lab"},
    {"route": "C_research_sEV_ddPCR", "cost": "MEDIUM", "needs_pet": False, "needs_avs": False,
     "needs_tissue": False, "sample": "plasma sEV/cfDNA + ddPCR KCNJ5 G151R/L168R",
     "result": "possible exact mutation IF detected", "can_say": "candidate exact mutation (research)",
     "cannot_say": "clinical certainty; negative != absent", "first_step": "validate ddPCR vs FFPE tissue"},
    {"route": "D_cfDNA_deep_NGS", "cost": "HIGH", "needs_pet": False, "needs_avs": False,
     "needs_tissue": False, "sample": "plasma cfDNA ultradeep NGS", "result": "low expected sensitivity",
     "can_say": "research signal", "cannot_say": "reliable negative", "first_step": "feasibility/LOD study"},
    {"route": "E_AVS_cfDNA_invasive", "cost": "HIGH", "needs_pet": False, "needs_avs": True,
     "needs_tissue": False, "sample": "adrenal vein cfDNA (INVASIVE)", "result": "closer to tumor",
     "can_say": "higher VAF", "cannot_say": "low-resource/easy", "first_step": "NOT a LATAM-easy route"},
]


# Curated ranking of exact-detection routes WITHOUT entering the adrenal.
RANKING_EXACT_DETECTION = [
    {"rank": "A", "method": "plasma_small_EV_exosomes (HGMS-3D + LNA-ddPCR, KCNJ5 G151R/L168R)",
     "status": "RESEARCH_ONLY_WITH_EARLY_EVIDENCE",
     "note": "best non-invasive INVESTIGATIVE route; reported LOD<=0.05% MAF, sens~64.58%, spec~96.88% "
             "(2026, single platform); negative does NOT exclude; validate vs FFPE"},
    {"rank": "B", "method": "peripheral_plasma_cfDNA + ddPCR",
     "status": "RESEARCH_ONLY", "note": "lower sensitivity (small benign adenoma sheds little)"},
    {"rank": "C", "method": "urinary_cfDNA / urinary_exosomes",
     "status": "SPECULATIVE", "note": "no APA-specific evidence yet"},
    {"rank": "D", "method": "steroid fingerprint (18-oxocortisol)",
     "status": "INFERENCE_ONLY", "note": "probability of KCNJ5/unilateral, NOT the exact mutation"},
]


def _hotspot_priority_rank() -> list[dict[str, Any]]:
    order = {"HIGHEST": 0, "MEDIUM": 1, "LOW-MEDIUM": 2, "LOW": 3}
    return sorted(HOTSPOTS, key=lambda h: order.get(h["priority"], 9))


def build_inference(inputs: dict[str, Any]) -> dict[str, Any]:
    """Classify a (research) inference from available non-invasive evidence.

    inputs flags (all optional bool): ddpcr_positive, ngs_positive, clinically_validated,
    steroid_18oxo_high, steroid_panel_kcnj5_pattern, clinical_kcnj5_pattern, ct_nodule,
    germline_familial_positive.
    """
    f = inputs
    blockers: list[str] = []
    status = "RESEARCH_ONLY"
    # Exact mutation ONLY from a detected variant (ddPCR/NGS, incl. plasma sEV LNA-ddPCR).
    if f.get("ddpcr_positive") or f.get("ngs_positive") or f.get("sev_lna_ddpcr_positive"):
        klass = "EXACT_MUTATION_CONFIRMED"
        status = "CLINICALLY_VALIDATED" if f.get("clinically_validated") else "RESEARCH_ONLY"
        if status == "RESEARCH_ONLY":
            blockers.append("research-only until clinically validated vs tissue (incl. early-evidence "
                            "plasma sEV LNA-ddPCR: negative does NOT exclude; needs plasma-vs-FFPE cohort)")
    elif f.get("steroid_18oxo_high") and f.get("steroid_panel_kcnj5_pattern"):
        klass = "HIGH_PROBABILITY_KCNJ5"
        blockers.append("probability only — steroid fingerprint cannot confirm the exact mutation")
    elif f.get("steroid_18oxo_high") or f.get("steroid_panel_kcnj5_pattern"):
        klass = "MODERATE_PROBABILITY_KCNJ5"
        blockers.append("probability only — needs ddPCR/NGS to confirm")
    elif f.get("clinical_kcnj5_pattern") or f.get("ct_nodule"):
        klass = "POSSIBLE_NON_KCNJ5_DRIVER"
        blockers.append("clinical/CT cannot identify the mutation")
    else:
        klass = "NOT_ENOUGH_EVIDENCE"
        blockers.append("insufficient non-invasive evidence")
    # Germline note (familial only) — never upgrades to somatic.
    germline_note = ("familial PA germline variant (NOT the adenoma somatic mutation)"
                     if f.get("germline_familial_positive") else "n/a")
    # score: bounded, transparent.
    score = 0
    score += 60 if klass == "EXACT_MUTATION_CONFIRMED" else 0
    score += 35 if klass == "HIGH_PROBABILITY_KCNJ5" else 0
    score += 20 if klass == "MODERATE_PROBABILITY_KCNJ5" else 0
    score += 8 if klass == "POSSIBLE_NON_KCNJ5_DRIVER" else 0
    return {"classification": klass, "status": status, "mutation_inference_score": score,
            "blockers": blockers, "germline_note": germline_note,
            "exact_confirmed": klass == "EXACT_MUTATION_CONFIRMED",
            "research_use_only": status != "CLINICALLY_VALIDATED",
            "lab_ready": False, "clinical_recommendation": False}


def vector_safety_gate(request: str = "") -> dict[str, Any]:
    """No vector design. Detecting a mutation enables candidate personalization ONLY."""
    req = (request or "").lower()
    if any(k in req for k in ("vector", "dose", "administer", "treat", "inject", "silence then attack")):
        decision = "NOT_DESIGNED_FOR_HUMAN_USE"
    else:
        decision = "CANDIDATE_PERSONALIZATION_ONLY"
    return {
        "decision": decision,
        "known_mutation_means_safe_vector": False,
        "requirements_before_any_attack_concept": [
            "independent confirmation of the mutation",
            "adrenal/APA localization evidence",
            "expression / natural HLA presentation evidence",
            "off-target safety across vital organs",
            "validated cell model",
            "ethics + expert review",
        ],
        "note": "Detecting the mutation = candidate personalization, NOT a safe vector/therapy.",
    }


def build_summary() -> dict[str, Any]:
    return {
        "module": "apa_noninvasive_mutation_inference_engine",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]), "guard": dict(GUARD),
        "liquid_biopsy": LIQUID_BIOPSY, "steroids": STEROIDS,
        "hotspot_panel": _hotspot_priority_rank(), "latam_routes": LATAM_ROUTES,
        "vector_safety_gate": vector_safety_gate(),
        "ranking_exact_detection": [dict(r) for r in RANKING_EXACT_DETECTION],
        "ranking_kcnj5_inference": [s["biomarker"] for s in STEROIDS if s["infer"] in ("yes", "yes (ML profile)")],
        "green_allowed": False, "lab_ready_allowed": False,
        "verdict": L(
            "ACTUALIZADO (2026): la deteccion exacta no invasiva ya NO es pura especulacion. Plasma sEV/"
            "exosomas + LNA-ddPCR (plataforma HGMS-3D) reporta deteccion de hotspots KCNJ5 G151R/L168R con "
            "LOD<=0.05% MAF, sens~64.58% / spec~96.88% -> clasificado RESEARCH_ONLY_WITH_EARLY_EVIDENCE "
            "(la mejor ruta investigativa no invasiva). PERO: no es estandar clinico, un NEGATIVO no "
            "descarta la mutacion (sens ~65%), depende de plataforma/aislamiento/LOD/cohorte, y debe "
            "validarse contra FFPE/tejido local. El cfDNA periferico simple sigue con sensibilidad BAJA; "
            "orina = speculative; AVS-cfDNA invasivo. La HUELLA ESTEROIDEA (18-oxocortisol) sigue siendo "
            "inferencia de subtipo, NUNCA mutacion exacta. Germline = solo PA familiar. Detectar la "
            "mutacion NO da un vector seguro (gate de 6 puntos).",
            "UPDATED (2026): non-invasive exact detection is no longer pure speculation. Plasma sEV/exosomes "
            "+ LNA-ddPCR (HGMS-3D platform) reports KCNJ5 G151R/L168R hotspot detection with LOD<=0.05% MAF, "
            "sens~64.58% / spec~96.88% -> classified RESEARCH_ONLY_WITH_EARLY_EVIDENCE (best non-invasive "
            "investigative route). BUT: not a clinical standard, a NEGATIVE does NOT exclude the mutation "
            "(~65% sens), depends on platform/isolation/LOD/cohort, and must be validated vs local FFPE/"
            "tissue. Simple peripheral cfDNA remains LOW sensitivity; urine = speculative; AVS-cfDNA "
            "invasive. The STEROID FINGERPRINT (18-oxocortisol) remains subtype inference, NEVER the exact "
            "mutation. Germline = familial PA only. Detecting the mutation does NOT yield a safe vector "
            "(6-point gate)."),
    }


def _csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def _md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_reports() -> dict[str, Any]:
    s = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    (REPORTS / "APA_NONINVASIVE_SUMMARY.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    _csv(REPORTS / "LIQUID_BIOPSY_METHODS.csv",
         ["method", "sample", "exact_mutation_possible", "detects_somatic_apa", "tech", "cost",
          "latam", "sensitivity", "specificity", "status", "limits"],
         [[m["method"], m["sample"], m["exact_mutation_possible"], m["detects_somatic_apa"], m["tech"],
           m["cost"], m["latam"], m["sensitivity"], m["specificity"], m["status"], m["limits"]] for m in LIQUID_BIOPSY])
    _csv(REPORTS / "STEROID_FINGERPRINTS.csv",
         ["biomarker", "sample", "apa", "kcnj5", "exact_mutation", "inference", "latam", "fp_risk", "fn_risk"],
         [[s2["biomarker"], s2["sample"], s2["apa"], s2["kcnj5"], "no", s2["infer"], s2["latam"],
           s2["fp_risk"], s2["fn_risk"]] for s2 in STEROIDS])
    _csv(REPORTS / "MUTATION_HOTSPOT_PANEL.csv",
         ["gene", "mutation", "prevalence", "ddpcr_suitable", "ngs", "neoantigen", "priority", "reason"],
         [[h["gene"], h["mutation"], h["prevalence"], h["ddpcr_suitable"], h["ngs"], h["neoantigen"],
           h["priority"], h["reason"]] for h in _hotspot_priority_rank()])
    _md(REPORTS / "LATAM_LOW_RESOURCE_PATHWAYS.md", "# LATAM low-resource pathways\n\n" + "\n".join(
        f"- **{r['route']}** ({r['cost']}; PET={r['needs_pet']} AVS={r['needs_avs']} tissue={r['needs_tissue']}): "
        f"{r['sample']} -> {r['result']}. Can say: {r['can_say']}. CANNOT: {r['cannot_say']}. First: {r['first_step']}"
        for r in LATAM_ROUTES))
    _md(REPORTS / "MUTATION_INFERENCE_DECISION_TREE.md",
        "# Mutation inference decision tree\n\n"
        "- ddPCR/NGS variant detected -> EXACT_MUTATION_CONFIRMED (RESEARCH_ONLY until validated)\n"
        "- 18-oxocortisol high + KCNJ5 steroid pattern -> HIGH_PROBABILITY_KCNJ5 (probability only)\n"
        "- single steroid signal -> MODERATE_PROBABILITY_KCNJ5\n"
        "- clinical/CT only -> POSSIBLE_NON_KCNJ5_DRIVER (cannot identify mutation)\n"
        "- nothing -> NOT_ENOUGH_EVIDENCE\n"
        "- germline+ -> FAMILIAL PA only, NEVER the somatic adenoma mutation\n")
    g = vector_safety_gate()
    _md(REPORTS / "VECTOR_SAFETY_GATE.md", "# Vector safety gate\n\n"
        f"decision (default): {g['decision']}\n\nknown mutation == safe vector? "
        f"{g['known_mutation_means_safe_vector']}\n\nRequirements before ANY attack concept:\n" +
        "\n".join(f"- {r}" for r in g["requirements_before_any_attack_concept"]) +
        f"\n\n{g['note']}")
    rank_md = "\n".join(f"- {r['rank']}) {r['method']} [{r['status']}] — {r['note']}"
                        for r in s["ranking_exact_detection"])
    execm = (f"# APA non-invasive mutation inference — executive\n\n> {s['disclaimer']}\n\n{s['verdict']}\n\n"
             "## Exact-detection ranking (without entering the adrenal)\n" + rank_md + "\n\n"
             "**Cheapest useful route TODAY:** steroid fingerprint (18-oxocortisol, LC-MS/MS) = KCNJ5/"
             "unilateral PROBABILITY. **Best non-invasive INVESTIGATIVE exact-detection (2026):** plasma "
             "sEV + LNA-ddPCR for KCNJ5 G151R/L168R (LOD<=0.05% MAF, sens~64.58%, spec~96.88%) — "
             "RESEARCH_ONLY_WITH_EARLY_EVIDENCE; a negative does NOT exclude; validate vs FFPE. "
             "**Germline = familial only. Detecting the mutation != safe vector.**\n")
    _md(REPORTS / "APA_NONINVASIVE_MUTATION_EXECUTIVE.md", execm)
    _md(EXEC_MD, execm)
    return {"reports_dir": str(REPORTS), "methods": len(LIQUID_BIOPSY), "steroids": len(STEROIDS),
            "hotspots": len(HOTSPOTS), "routes": len(LATAM_ROUTES)}


def main(argv: list[str] | None = None) -> int:
    out = write_reports()
    print(f"[noninvasive] methods={out['methods']} steroids={out['steroids']} hotspots={out['hotspots']} "
          f"routes={out['routes']} reports={out['reports_dir']}")
    print("[noninvasive] honest: steroid=probability not exact; cfDNA low-sensitivity/research; ddPCR "
          "G151R/L168R cheap but needs variant-carrying sample; germline=familial only; no vector/dose/human-use")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
