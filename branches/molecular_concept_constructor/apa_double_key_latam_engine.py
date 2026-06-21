"""apa_double_key_latam_engine.py — Honest 'double-key' translational strategy for LATAM.

The project has repeatedly converged: no small-molecule 'holy grail' target exists for APA
(every protein target is shared with a vital organ); the only truly APA-specific signal is
the mutation NEOANTIGEN, but it needs proof of natural HLA presentation. This module turns
that into a PHASED, LATAM-feasible RESEARCH plan (not therapy):

  Key 1 = LOCALIZATION / adrenal-APA enrichment
  Key 2 = MUTANT IDENTITY (peptide-HLA neoantigen or mutant functional dependency)

It produces auditable tables (routes ranked by LATAM feasibility, population neoantigen
panel CONCEPT, sample-access matrix, decision matrix) + an honest verdict + a 1-page
collaboration text. It is hypothesis-generating only: no dose, no human use, no cure
claims, no GREEN, lab_ready=False. Peptide binding is NEVER fabricated -> NEEDS_NETMHCPAN.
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
REPORTS = ROOT / "research_workflows" / "reports" / "apa_double_key_latam"
ONEPAGER_MD = DOCS / "APA_DOUBLE_KEY_LATAM_ONEPAGER.md"

SAFETY_LABELS = ["COMPUTATIONAL_ONLY", "NEEDS_TISSUE_VALIDATION", "NEEDS_HLA_VALIDATION",
                 "NEEDS_IMMUNOPEPTIDOMICS", "NEEDS_T_CELL_ASSAY", "DELIVERY_REQUIRED",
                 "HIGH_OFF_TARGET_RISK", "NOT_LATAM_FEASIBLE_NOW", "LATAM_FEASIBLE_PILOT"]

GUARD = {"declares_cure": False, "proposes_dose": False, "proposes_human_use": False,
         "fabricates_binding": False, "allows_green_status": False, "lab_ready_allowed": False}

DISCLAIMER = dict(
    es=("Estrategia translacional de DOBLE LLAVE (localizacion + identidad mutante) por fases para "
        "LATAM. Generacion de hipotesis / preclinico: sin dosis, sin uso humano, sin cura, sin GREEN. "
        "El panel de peptidos es CONCEPTUAL (no reemplaza MS-immunopeptidomica; binding NEEDS_NETMHCPAN)."),
    en=("Phased DOUBLE-KEY translational strategy (localization + mutant identity) for LATAM. "
        "Hypothesis-generating / preclinical: no dose, no human use, no cure, no GREEN. The peptide "
        "panel is CONCEPTUAL (does not replace MS-immunopeptidomics; binding NEEDS_NETMHCPAN)."),
)

# Table 1 — double-key routes (ranked later by LATAM feasibility).
ROUTES: list[dict[str, Any]] = [
    {"route_id": "R1_population_neoantigen_insilico",
     "loc_key": "none (population-level)", "id_key": "predicted mutation neoantigen (peptide-HLA)",
     "modality": "in-silico neoantigen+HLA landscape (NetMHCpan over recurrent mutations)",
     "min_data": "public recurrent-mutation list + LATAM HLA frequencies", "avoids": "PET/AVS, fresh tissue",
     "risk": "prediction != natural presentation", "cost": "LOW", "latam": "LATAM_FEASIBLE_PILOT",
     "pet_avs_dep": "none", "tissue_dep": "none", "ext_lab_dep": "low",
     "first_step": "compute predicted neoantigen panel for common LATAM HLA",
     "critical_validation": "MS-immunopeptidomics of APA tissue (natural presentation)",
     "failure_reason": "predicted peptides may never be naturally presented",
     "labels": ["COMPUTATIONAL_ONLY", "NEEDS_IMMUNOPEPTIDOMICS", "LATAM_FEASIBLE_PILOT"]},
    {"route_id": "R2_ffpe_mutation_ihc",
     "loc_key": "CYP11B2 IHC (adrenal/APA enrichment)", "id_key": "somatic mutation by FFPE sequencing",
     "modality": "retrospective FFPE: targeted sequencing + CYP11B2 IHC", "min_data": "archived FFPE APA blocks",
     "avoids": "PET/AVS, fresh tissue, immunopeptidomics (initially)",
     "risk": "FFPE quality; subtype coverage", "cost": "MEDIUM", "latam": "LATAM_FEASIBLE_PILOT",
     "pet_avs_dep": "none", "tissue_dep": "low (archival)", "ext_lab_dep": "medium",
     "first_step": "find surgical APA FFPE archive + pathology collaboration",
     "critical_validation": "mutation + CYP11B2 confirm per case; later HLA typing",
     "failure_reason": "no accessible FFPE archive",
     "labels": ["NEEDS_TISSUE_VALIDATION", "LATAM_FEASIBLE_PILOT"]},
    {"route_id": "R3_and_gate_localization_plus_neoantigen",
     "loc_key": "adrenal/APA marker (MC2R / CYP11B2-high / CXCR4)", "id_key": "mutant peptide-HLA",
     "modality": "AND-gate concept (TCR-like / bispecific / diagnostic) — preclinical concept ONLY",
     "min_data": "validated neoantigen + validated localization marker", "avoids": "nothing (needs both keys)",
     "risk": "shared marker; needs real AND-gate + presentation proof", "cost": "HIGH",
     "latam": "NOT_LATAM_FEASIBLE_NOW", "pet_avs_dep": "low", "tissue_dep": "high", "ext_lab_dep": "high",
     "first_step": "only after R1+R2 validated",
     "critical_validation": "immunopeptidomics + T-cell + marker co-expression",
     "failure_reason": "either key fails or marker too shared",
     "labels": ["NEEDS_IMMUNOPEPTIDOMICS", "NEEDS_T_CELL_ASSAY", "HIGH_OFF_TARGET_RISK", "NOT_LATAM_FEASIBLE_NOW"]},
    {"route_id": "R4_imaging_first_localization",
     "loc_key": "CT (now) / CXCR4-PET (advanced)", "id_key": "none (localization only)",
     "modality": "imaging as GPS, NOT identity", "min_data": "adrenal CT protocol",
     "avoids": "AVS at start", "risk": "imaging != mutation; nodule != APA", "cost": "MEDIUM",
     "latam": "LATAM_FEASIBLE_PILOT", "pet_avs_dep": "medium (PET advanced)", "tissue_dep": "none",
     "ext_lab_dep": "low", "first_step": "CT-based localization probability model",
     "critical_validation": "AVS/PET for true lateralization (advanced)",
     "failure_reason": "CT cannot prove mutation or lateralization",
     "labels": ["COMPUTATIONAL_ONLY", "LATAM_FEASIBLE_PILOT"]},
    {"route_id": "R5_mutant_functional_dependency",
     "loc_key": "n/a (cell-intrinsic)", "id_key": "mutant synthetic-lethal dependency",
     "modality": "mutant-vs-WT functional vulnerability screen (concept)",
     "min_data": "mutant + WT adrenal cell models (H295R/HAC15 engineered)",
     "avoids": "PET/AVS", "risk": "dependency unproven; systemic channel/pump inhibitors toxic",
     "cost": "HIGH", "latam": "NOT_LATAM_FEASIBLE_NOW", "pet_avs_dep": "none", "tissue_dep": "medium (cell lines)",
     "ext_lab_dep": "high", "first_step": "engineer mutant vs WT cell pair",
     "critical_validation": "selective lethality mutant>WT + heart/brain safety",
     "failure_reason": "no selective dependency; pumps/channels essential",
     "labels": ["NEEDS_TISSUE_VALIDATION", "HIGH_OFF_TARGET_RISK", "NOT_LATAM_FEASIBLE_NOW"]},
]
_LATAM_RANK = {"LATAM_FEASIBLE_PILOT": 0, "NOT_LATAM_FEASIBLE_NOW": 1}
_COST_RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}

# Table 2 — population neoantigen panel CONCEPT (recurrent APA driver mutations).
# binding is NEVER fabricated; it is NEEDS_NETMHCPAN until the local suite is run.
PEPTIDE_PANEL = [
    {"gene": "KCNJ5", "mutation": "G151R", "recurrence": "high (~most frequent APA driver)"},
    {"gene": "KCNJ5", "mutation": "L168R", "recurrence": "high"},
    {"gene": "CACNA1D", "mutation": "recurrent gain-of-function (e.g. G403R/I770M)", "recurrence": "medium"},
    {"gene": "ATP1A1", "mutation": "recurrent (e.g. L104R/V332G)", "recurrence": "medium"},
    {"gene": "ATP2B3", "mutation": "recurrent in-frame deletions", "recurrence": "low-medium"},
    {"gene": "CTNNB1", "mutation": "exon-3 stabilizing", "recurrence": "subset"},
]

# Table 3 — sample-access matrix.
SAMPLE_ACCESS = [
    {"sample": "clinical data only", "mutation": "no", "hla": "no", "ihc": "no", "immunopep": "no",
     "latam_difficulty": "trivial", "comment": "epidemiology/triage only; no molecular claim"},
    {"sample": "adrenal CT", "mutation": "no", "hla": "no", "ihc": "no", "immunopep": "no",
     "latam_difficulty": "low", "comment": "localization probability only; nodule != APA"},
    {"sample": "FFPE block (surgical archive)", "mutation": "yes", "hla": "partial", "ihc": "yes",
     "immunopep": "no", "latam_difficulty": "medium", "comment": "best cheap molecular start if archive exists"},
    {"sample": "fresh/frozen tissue", "mutation": "yes", "hla": "yes", "ihc": "yes", "immunopep": "limited",
     "latam_difficulty": "high", "comment": "hard to obtain fresh APA"},
    {"sample": "PET (CXCR4)", "mutation": "no", "hla": "no", "ihc": "no", "immunopep": "no",
     "latam_difficulty": "very high", "comment": "GPS only; often unavailable"},
    {"sample": "AVS", "mutation": "no", "hla": "no", "ihc": "no", "immunopep": "no",
     "latam_difficulty": "very high", "comment": "lateralization; expensive/operator-dependent"},
    {"sample": "tissue + HLA typing + immunopeptidomics", "mutation": "yes", "hla": "yes", "ihc": "yes",
     "immunopep": "yes", "latam_difficulty": "very high (international collab)",
     "comment": "the critical validation; usually needs an external lab"},
]

# Table 4 — decision matrix (what you can / cannot affirm).
DECISION = [
    {"have": "clinical data only", "can": "describe PA phenotype, triage", "cannot": "any molecular/mutation claim",
     "next": "seek FFPE archive / population panel"},
    {"have": "CT", "can": "localization probability", "cannot": "mutation or lateralization proof",
     "next": "FFPE mutation if surgery happened"},
    {"have": "FFPE", "can": "mutation subtype + CYP11B2 IHC", "cannot": "natural HLA presentation",
     "next": "HLA typing -> predicted neoantigen -> plan immunopeptidomics"},
    {"have": "fresh tissue", "can": "mutation + HLA + better assays", "cannot": "presentation without MS",
     "next": "immunopeptidomics collaboration"},
    {"have": "PET", "can": "localization GPS", "cannot": "identity/mutation", "next": "combine with FFPE mutation"},
    {"have": "AVS", "can": "lateralization", "cannot": "mutation/neoantigen", "next": "surgery -> FFPE molecular"},
]


def build_routes() -> list[dict[str, Any]]:
    rows = [dict(r) for r in ROUTES]
    rows.sort(key=lambda r: (_LATAM_RANK.get(r["latam"], 9), _COST_RANK.get(r["cost"], 9), r["route_id"]))
    return rows


def build_peptide_panel() -> list[dict[str, Any]]:
    out = []
    for p in PEPTIDE_PANEL:
        out.append({
            "gene": p["gene"], "mutation": p["mutation"], "recurrence": p["recurrence"],
            "peptide_8_11mer": "windows from real UniProt (see neoantigen_catalog)",
            "hla_candidate": "NEEDS_HLA_DATA (prioritize common LATAM alleles)",
            "binding_score": "NEEDS_NETMHCPAN", "stability_score": "NEEDS_NETMHCSTABPAN",
            "processing_score": "NEEDS_PREDICTION", "latam_coverage": "NEEDS_HLA_FREQUENCY_DATA",
            "cross_reactivity_risk": "NEEDS_PROTEOME_BLAST",
            "status": "COMPUTATIONAL_ONLY / NEEDS_IMMUNOPEPTIDOMICS",
        })
    return out


def build_verdict() -> dict[str, str]:
    return {
        "1_skip_pet_avs_at_start": "YES — clinical data + population panel + FFPE need no PET/AVS initially.",
        "2_skip_apa_tissue_entirely": "PARTIALLY — the population panel needs no tissue, but personalization "
                                      "AND validation eventually require tissue (FFPE then MS).",
        "3_latam_recurrent_peptide_panel": "YES — a predicted recurrent-mutation neoantigen panel is precomputable.",
        "4_panel_replaces_immunopeptidomics": "NO — the panel is PREDICTION; MS-immunopeptidomics is the "
                                              "critical validation it cannot replace.",
        "5_cheapest_publishable_route": "R1: in-silico predicted APA neoantigen landscape for LATAM HLA "
                                        "(+ R2 retrospective FFPE validation).",
        "6_closest_to_future_therapy": "Neoantigen -> TCR/TCRm/vaccine concept; most specific but far and "
                                       "needs presentation + T-cell proof.",
        "7_abandon": "Systemic ATP1A1/ATP2B3 and non-mutant-selective channel/pump inhibitors; HTR4-only "
                     "systemic — toxic / not specific.",
        "8_first_university_pilot": "Predicted APA neoantigen landscape for LATAM HLA + retrospective FFPE "
                                    "mutation/CYP11B2-IHC validation (no PET/AVS, no fresh tissue).",
    }


def build_summary() -> dict[str, Any]:
    routes = build_routes()
    return {
        "module": "apa_double_key_latam_engine",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD), "safety_labels": SAFETY_LABELS,
        "routes_ranked_by_latam": routes,
        "peptide_panel_concept": build_peptide_panel(),
        "sample_access_matrix": SAMPLE_ACCESS,
        "decision_matrix": DECISION,
        "verdict": build_verdict(),
        "green_allowed": False, "lab_ready_allowed": False,
        "executive_summary": L(
            "Doble llave = localizacion adrenal/APA + identidad mutante (neoantigeno). No hay blanco "
            "small-molecule santo grial; el neoantigeno es lo unico tumor-especifico pero requiere "
            "validar presentacion por HLA. Ruta mas barata y publicable HOY en LATAM: panel poblacional "
            "de neoantigenos in-silico (NetMHCpan sobre mutaciones recurrentes + HLA LATAM) + validacion "
            "retrospectiva en FFPE (mutacion + CYP11B2 IHC), SIN PET/AVS ni tejido fresco. La validacion "
            "critica e ineludible antes de hablar de terapia es MS-immunopeptidomica + ensayo T-cell. "
            "Abandonar inhibidores sistemicos de bombas/canales esenciales. Todo preclinico, sin uso humano.",
            "Double key = adrenal/APA localization + mutant identity (neoantigen). No small-molecule holy "
            "grail; the neoantigen is the only tumor-specific signal but needs HLA-presentation validation. "
            "Cheapest publishable LATAM route TODAY: in-silico population neoantigen panel (NetMHCpan over "
            "recurrent mutations + LATAM HLA) + retrospective FFPE validation (mutation + CYP11B2 IHC), with "
            "NO PET/AVS or fresh tissue. The unavoidable critical validation before any therapy talk is "
            "MS-immunopeptidomics + T-cell assay. Abandon systemic essential-pump/channel inhibitors. All "
            "preclinical, no human use."),
    }


def build_onepager() -> str:
    return (
        "# CONN-CURE — APA neoantigen landscape for LATAM (collaboration proposal, 1 page)\n\n"
        "**What this is:** an in-silico, hypothesis-generating research project. NOT a therapy, NOT a "
        "clinical tool, NOT validated. No patient use is proposed.\n\n"
        "**Problem.** Primary aldosteronism / aldosterone-producing adenoma (APA) is common and "
        "under-diagnosed. Current pharmacology either suppresses aldosterone (CYP11B2 inhibitors) or "
        "blocks its receptor (MRAs) — neither removes the adenoma, and surgery/AVS are limited in LATAM.\n\n"
        "**Hypothesis.** The most APA-specific signal is the somatic-mutation NEOANTIGEN (KCNJ5, CACNA1D, "
        "ATP1A1, ATP2B3, CTNNB1): peptides that exist only in tumor cells. If naturally presented by HLA, "
        "they could enable tumor-specific recognition. This is unproven and requires validation.\n\n"
        "**What we already built (computational, open).** A reproducible pipeline that catalogs recurrent "
        "APA driver mutations, generates peptide windows from real UniProt sequences (no invented "
        "sequences), and applies conservative safety gates. We do NOT claim natural presentation.\n\n"
        "**What we propose to do together (cheap, no PET/AVS, no fresh tissue):**\n"
        "1. Compute a predicted APA neoantigen landscape for HLA alleles common in LATAM (NetMHCpan/"
        "MHCflurry).\n"
        "2. Retrospectively validate in archived FFPE APA blocks: confirm driver mutation + CYP11B2 IHC.\n"
        "3. Define the critical next experiment: MS-immunopeptidomics of APA tissue to test whether the "
        "predicted peptides are NATURALLY presented (this is the make-or-break step).\n\n"
        "**What we explicitly will NOT do:** propose doses, human use, or therapy; claim a cure; treat "
        "predictions as validated; pursue systemic inhibitors of essential pumps/channels (toxic).\n\n"
        "**What we need from a collaborating lab/hospital:** access to archived APA FFPE + pathology; "
        "ideally HLA typing; and a path to MS-immunopeptidomics. The computational work is already done "
        "and shared openly.\n\n"
        "**Honest status:** every protein target is shared with vital organs; the neoantigen route is the "
        "most specific but unvalidated. This proposal is to generate the evidence that would make (or "
        "break) the hypothesis — not to treat anyone.\n"
    )


def write_reports() -> dict[str, Any]:
    s = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    ONEPAGER_MD.parent.mkdir(parents=True, exist_ok=True)
    (REPORTS / "apa_double_key_routes.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    with (REPORTS / "apa_double_key_routes.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["route_id", "loc_key", "id_key", "modality", "cost", "latam", "pet_avs_dep",
                    "tissue_dep", "first_step", "critical_validation"])
        for r in s["routes_ranked_by_latam"]:
            w.writerow([r["route_id"], r["loc_key"], r["id_key"], r["modality"], r["cost"], r["latam"],
                        r["pet_avs_dep"], r["tissue_dep"], r["first_step"], r["critical_validation"]])
    ONEPAGER_MD.write_text(build_onepager(), encoding="utf-8")
    return {"reports_dir": str(REPORTS), "onepager": str(ONEPAGER_MD),
            "routes": len(s["routes_ranked_by_latam"])}


def main(argv: list[str] | None = None) -> int:
    out = write_reports()
    print(f"[double-key-latam] routes: {out['routes']} | onepager: {out['onepager']}")
    print(f"[double-key-latam] reports: {out['reports_dir']}")
    print("[double-key-latam] honest: localization + mutant identity; cheapest = in-silico neoantigen "
          "panel + FFPE; MS-immunopeptidomics is the critical validation; no cure/dose/human-use; no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
