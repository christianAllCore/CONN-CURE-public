"""apa_blood_signature_to_neoantigen_bridge.py — bridge blood/urine/saliva signatures -> neoantigens.

Takes non-invasive / semi-invasive APA mutation results (from
apa_blood_urine_signature_mutation_discovery_pipeline / apa_noninvasive_mutation_inference_engine) and
maps them — with HONEST confidence tiering — onto what the neoantigen branch (branches.neoantigen_catalog)
can do. It reuses that branch's REAL machinery (mutant_windows from UniProt, RECURRENT_DRIVERS,
ALREADY_IN_PROJECT known peptides); it does NOT invent sequences or binding.

Confidence ladder (Levels 0-5): no mutation -> probable (steroids/ML) -> exact-in-blood (sEV/ddPCR,
research-only) -> exact-by-tissue (FFPE) -> MS-presented -> T-cell recognized. Hard rules (encoded +
tested): probabilistic != confirmed; blood molecular -> EXACT_MUTATION_DETECTED_RESEARCH_ONLY; tissue ->
EXACT_MUTATION_CONFIRMED_BY_TISSUE; no MS -> PRESENTATION_UNPROVEN; no T-cell -> T_CELL_UNTESTED; no HLA
-> NEEDS_HLA_TYPING; no NetMHCpan -> NEEDS_NETMHCPAN (never fabricated); no sequence -> NEEDS_SEQUENCE;
indel -> INDEL_SUPPORT_LIMITED. No therapy/vector/dose/human-use/cure. Detecting a mutation does NOT
enable attack; predicted != presented; presented != therapeutic safety. lab_ready=False, no GREEN.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.neoantigen_catalog import engine as neo
from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_blood_to_neoantigen"
EXEC_MD = DOCS / "APA_BLOOD_TO_NEOANTIGEN_BRIDGE_EXECUTIVE.md"
SEQ_DIR = ROOT / "branches" / "neoantigen_catalog" / "sequences"  # optional local UniProt FASTAs

GUARD = {"proposes_therapy": False, "proposes_vector": False, "proposes_dose": False,
         "proposes_human_use": False, "declares_cure": False, "detection_enables_attack": False,
         "predicted_equals_presented": False, "presented_equals_therapeutic_safety": False,
         "fabricates_binding": False, "invents_sequence": False, "allows_green_status": False,
         "lab_ready_allowed": False}

INPUT_COLUMNS = [
    "patient_id", "mutation_prediction_class", "mutation_confidence_score", "predicted_gene",
    "predicted_mutation", "molecular_signal_type", "molecular_signal_result", "sev_lna_ddpcr_positive",
    "cfdna_ddpcr_positive", "ngs_hotspot_positive", "ffpe_mutation_label", "tissue_gene",
    "tissue_mutation", "hla_a_1", "hla_a_2", "hla_b_1", "hla_b_2", "hla_c_1", "hla_c_2",
    "hla_typing_status", "steroid_signature_score", "kcnj5_likelihood_score", "non_kcnj5_likelihood_score",
    "unilateral_apa_score", "cyp11b2_ihc_status", "presentation_ms_status", "tcell_assay_status",
    "evidence_source", "notes",
]

# tiers
T_NO = "NO_MUTATION_EVIDENCE"
T_PROB = "PROBABILISTIC_MUTATION_ONLY"
T_EXACT_BLOOD = "EXACT_MUTATION_DETECTED_RESEARCH_ONLY"
T_EXACT_TISSUE = "EXACT_MUTATION_CONFIRMED_BY_TISSUE"
T_PRESENTED = "PRESENTED_NEOANTIGEN_VALIDATED"
T_TCELL = "T_CELL_RECOGNIZED"
T_INSUFF_HLA = "INSUFFICIENT_HLA_DATA"
T_PRES_UNPROVEN = "PRESENTATION_UNPROVEN"
T_REJECTED = "REJECTED_UNSUPPORTED"

PROB_CLASSES = {"HIGH_PROBABILITY_KCNJ5", "MODERATE_PROBABILITY_KCNJ5", "NON_KCNJ5_LIKELY"}
_MISSENSE = re.compile(r"^([A-Z])(\d+)([A-Z])$")
_HLA_RE = re.compile(r"^[ABC]\*\d{2}:\d{2}$")

DISCLAIMER = dict(
    es=("Puente firma sangre/orina/saliva -> neoantigenos con tiering HONESTO. Probabilidad != mutacion "
        "confirmada; molecular en sangre = research-only; tejido = confirmado a nivel genetico; predicho "
        "!= presentado; presentado != seguridad terapeutica. Sin terapia/vector/dosis/uso humano/cura."),
    en=("Bridge blood/urine/saliva signature -> neoantigens with HONEST tiering. Probability != confirmed "
        "mutation; blood-molecular = research-only; tissue = gene-level confirmed; predicted != presented; "
        "presented != therapeutic safety. No therapy/vector/dose/human-use/cure."),
)

VALIDATION_GATES = ["mutation_evidence", "hla_typing", "peptide_generation", "hla_binding_prediction",
                    "antigen_processing", "stability", "proteome_safety", "natural_presentation_ms",
                    "tcell_recognition", "off_target_safety", "ethics_expert_review"]


# --------------------------------------------------------------------------------- helpers
def _clean(v: Any) -> str:
    if v is None:
        return ""
    s = str(v).strip()
    return "" if s.lower() in ("", "nan", "none", "na", "null") else s


def _truthy(v: Any) -> bool:
    return _clean(v).lower() in ("1", "true", "yes", "pos", "positive", "y", "t")


def _num(v: Any) -> float:
    try:
        return float(_clean(v))
    except ValueError:
        return 0.0


def _mutation_kind(mutation: str) -> str:
    return "missense" if _MISSENSE.match(_clean(mutation)) else "indel_or_other"


# --------------------------------------------------------------------------------- peptide module
def _load_local_sequence(gene: str) -> str | None:
    """Use a REAL local UniProt FASTA if present; never invent a sequence."""
    if not SEQ_DIR.exists():
        return None
    uid = neo.UNIPROT.get(gene, "")
    for cand in (SEQ_DIR / f"{uid}.fasta", SEQ_DIR / f"{gene}.fasta"):
        if cand.exists():
            lines = cand.read_text(encoding="utf-8").splitlines()
            return "".join(ln.strip() for ln in lines if ln and not ln.startswith(">"))
    return None


def generate_mutation_spanning_peptides(gene: str, mutation: str, protein_sequence: str | None = None,
                                        lengths: tuple[int, ...] = (8, 9, 10, 11)) -> dict[str, Any]:
    """Generate windows that CONTAIN the mutated residue, from a REAL sequence. No fabrication."""
    mut = _clean(mutation)
    m = _MISSENSE.match(mut)
    if not m:
        return {"status": "INDEL_SUPPORT_LIMITED", "peptides": [],
                "reason": "non-missense/indel not implemented (point substitutions only)"}
    seq = protein_sequence or _load_local_sequence(gene)
    if not seq:
        known = neo.ALREADY_IN_PROJECT.get((gene, mut))
        if known:
            return {"status": "FROM_PROJECT_KNOWN_PEPTIDE",
                    "peptides": [{"peptide": known, "length": len(known), "mutation_position_in_peptide": "documented"}],
                    "provenance": "neoantigen_catalog.ALREADY_IN_PROJECT", "count": 1,
                    "reason": "no local UniProt sequence; reused known project peptide"}
        return {"status": "NEEDS_SEQUENCE", "peptides": [],
                "reason": f"no local UniProt sequence for {gene} ({neo.UNIPROT.get(gene, '?')}); fetch first"}
    wt, pos1, alt = m.group(1), int(m.group(2)), m.group(3)
    i = pos1 - 1
    if i < 0 or i >= len(seq):
        return {"status": "SEQUENCE_MISMATCH", "peptides": [], "reason": "position_out_of_range"}
    if seq[i] != wt:
        return {"status": "SEQUENCE_MISMATCH", "peptides": [],
                "reason": f"wt_mismatch (expected {wt}, found {seq[i]}; wrong isoform?)"}
    mutated = seq[:i] + alt + seq[i + 1:]
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for ln in lengths:
        for start in range(max(0, i - ln + 1), min(len(mutated) - ln, i) + 1):
            w = mutated[start:start + ln]
            if len(w) == ln and w not in seen:
                seen.add(w)
                out.append({"peptide": w, "length": ln, "mutation_position_in_peptide": i - start + 1})
    return {"status": "GENERATED_FROM_REAL_SEQUENCE", "peptides": out, "count": len(out),
            "reason": "generated from real UniProt sequence"}


# --------------------------------------------------------------------------------- HLA module
def validate_hla(row: dict[str, Any]) -> dict[str, Any]:
    alleles = []
    for k in ("hla_a_1", "hla_a_2", "hla_b_1", "hla_b_2", "hla_c_1", "hla_c_2"):
        v = _clean(row.get(k)).replace("HLA-", "")
        if v:
            alleles.append(v)
    valid = [a for a in alleles if _HLA_RE.match(a)]
    if not alleles:
        return {"hla_status": "NEEDS_HLA_TYPING", "alleles": [], "valid": []}
    if not valid:
        return {"hla_status": "INVALID_FORMAT", "alleles": alleles, "valid": []}
    return {"hla_status": "OK", "alleles": alleles, "valid": valid}


def binding_for(peptide: str, allele: str) -> dict[str, Any]:
    """No fabrication: NetMHCpan/MHCflurry are not run here -> NEEDS_NETMHCPAN with provenance hook."""
    return {"binding_status": "NEEDS_NETMHCPAN", "binding_score": "NA",
            "provenance": "no local NetMHCpan/MHCflurry run; do not fabricate affinity"}


# --------------------------------------------------------------------------------- classification
def _has_tissue(row: dict[str, Any]) -> bool:
    return bool(_clean(row.get("ffpe_mutation_label")) or _clean(row.get("tissue_mutation")))


def _has_molecular(row: dict[str, Any]) -> bool:
    return (_truthy(row.get("sev_lna_ddpcr_positive")) or _truthy(row.get("cfdna_ddpcr_positive"))
            or _truthy(row.get("ngs_hotspot_positive")))


def _is_probabilistic(row: dict[str, Any]) -> bool:
    if _clean(row.get("mutation_prediction_class")).upper() in PROB_CLASSES:
        return True
    return max(_num(row.get("kcnj5_likelihood_score")), _num(row.get("non_kcnj5_likelihood_score")),
               _num(row.get("steroid_signature_score"))) >= 0.5


def _contradiction(row: dict[str, Any]) -> bool:
    # flagged molecular positive but the molecular result text says negative
    return _has_molecular(row) and _clean(row.get("molecular_signal_result")).lower() in ("negative", "neg", "0")


def mutation_tier(row: dict[str, Any]) -> str:
    if _contradiction(row):
        return T_REJECTED
    if _has_tissue(row):
        return T_EXACT_TISSUE
    if _has_molecular(row):
        return T_EXACT_BLOOD
    if _is_probabilistic(row):
        return T_PROB
    return T_NO


def _resolve_gene_mut(row: dict[str, Any]) -> tuple[str, str]:
    if _clean(row.get("tissue_gene")) and _clean(row.get("tissue_mutation")):
        return _clean(row["tissue_gene"]), _clean(row["tissue_mutation"])
    return _clean(row.get("predicted_gene")), _clean(row.get("predicted_mutation"))


def classify(row: dict[str, Any]) -> dict[str, Any]:
    mt = mutation_tier(row)
    hla = validate_hla(row)
    hla_ok = hla["hla_status"] == "OK"
    exact = mt in (T_EXACT_BLOOD, T_EXACT_TISSUE)
    ms_pos = _clean(row.get("presentation_ms_status")).lower() == "positive"
    tcell_pos = _clean(row.get("tcell_assay_status")).lower() == "positive"

    if mt == T_REJECTED:
        conf = T_REJECTED
    elif not exact:
        conf = T_PROB if mt == T_PROB else T_NO
    elif not hla_ok:
        conf = T_INSUFF_HLA
    elif not ms_pos:
        conf = T_PRES_UNPROVEN
    elif not tcell_pos:
        conf = T_PRESENTED
    else:
        conf = T_TCELL

    presentation_status = ("T_CELL_RECOGNIZED" if (exact and hla_ok and ms_pos and tcell_pos)
                           else "MS_PRESENTED" if (exact and hla_ok and ms_pos)
                           else "PRESENTATION_UNPROVEN" if exact
                           else "PREDICTED_ONLY")
    tcell_status = "T_CELL_RECOGNIZED" if tcell_pos else "T_CELL_UNTESTED"

    # output tiers
    tiers: list[str] = []
    if mt == T_NO:
        tiers.append("POPULATION_PANEL_ONLY")
    elif mt == T_PROB:
        tiers.append("PROBABILISTIC_GENE_PANEL")
    elif mt == T_EXACT_BLOOD:
        tiers.append("PATIENT_SPECIFIC_PREDICTED_PANEL")
    elif mt == T_EXACT_TISSUE:
        tiers.append("TISSUE_CONFIRMED_PREDICTED_PANEL")
    else:
        tiers.append("NO_ACTION")
    if exact and hla_ok and ms_pos:
        tiers.append("PRESENTED_CANDIDATE")
    if exact and hla_ok and ms_pos and tcell_pos:
        tiers.append("FUNCTIONAL_T_CELL_CANDIDATE")
    if exact and not hla_ok:
        tiers.append("NEEDS_HLA_TYPING")
    if mt == T_EXACT_BLOOD:
        tiers.append("NEEDS_TISSUE_CONFIRMATION")
    if exact and not ms_pos:
        tiers.append("NEEDS_IMMUNOPEPTIDOMICS")
    if exact and hla_ok and ms_pos and not tcell_pos:
        tiers.append("NEEDS_T_CELL_ASSAY")

    # next required validation (first blocker up the ladder)
    if mt == T_NO:
        nxt = "obtain steroidomics / sEV-ddPCR / FFPE"
    elif mt == T_PROB:
        nxt = "molecular sEV/LNA-ddPCR (KCNJ5 G151R/L168R) or FFPE"
    elif mt == T_EXACT_BLOOD:
        nxt = "FFPE/tissue confirmation + MS-immunopeptidomics"
    elif mt == T_EXACT_TISSUE and not hla_ok:
        nxt = "HLA typing"
    elif exact and hla_ok and not ms_pos:
        nxt = "MS-immunopeptidomics (natural presentation)"
    elif exact and hla_ok and ms_pos and not tcell_pos:
        nxt = "T-cell recognition assay"
    elif tcell_pos:
        nxt = "off-target safety + ethics/expert review (still NOT therapy)"
    else:
        nxt = "expert review"

    return {"mutation_tier": mt, "confidence_tier": conf, "hla_status": hla["hla_status"],
            "hla_alleles": hla["valid"], "presentation_status": presentation_status,
            "tcell_status": tcell_status, "neoantigen_output_tiers": list(dict.fromkeys(tiers)),
            "next_required_validation": nxt, "low_confidence": mt == T_NO,
            "exact_mutation": exact, "enables_therapy": False, "enables_attack": False,
            "lab_ready": False}


# --------------------------------------------------------------------------------- per-row processing
def process_row(row: dict[str, Any]) -> dict[str, Any]:
    cls = classify(row)
    gene, mut = _resolve_gene_mut(row)
    candidates: list[dict[str, Any]] = []

    # which mutations to expand into peptides
    if cls["mutation_tier"] == T_PROB and gene:
        targets = [(gene, m) for m, _k in neo.RECURRENT_DRIVERS.get(gene, [])][:3] or ([(gene, mut)] if mut else [])
        panel_kind = "probabilistic_gene_panel"
    elif cls["exact_mutation"] and gene and mut:
        targets = [(gene, mut)]
        panel_kind = "patient_specific" if cls["mutation_tier"] == T_EXACT_BLOOD else "tissue_confirmed"
    elif cls["mutation_tier"] == T_NO:
        targets = []  # population panel handled separately
        panel_kind = "population_only"
    else:
        targets = []
        panel_kind = "none"

    for g, m in targets:
        pep = generate_mutation_spanning_peptides(g, m)
        if pep["peptides"]:
            for p in pep["peptides"][:12]:
                alleles = cls["hla_alleles"] or ["NEEDS_HLA_TYPING"]
                for allele in alleles:
                    b = binding_for(p["peptide"], allele) if allele != "NEEDS_HLA_TYPING" else \
                        {"binding_status": "NEEDS_HLA_TYPING", "binding_score": "NA"}
                    candidates.append({
                        "patient_id": _clean(row.get("patient_id")), "gene": g, "mutation": m,
                        "peptide": p["peptide"], "peptide_length": p["length"],
                        "mutation_position_in_peptide": p["mutation_position_in_peptide"],
                        "hla_allele": allele, "binding_status": b["binding_status"],
                        "binding_score": b["binding_score"], "processing_status": "NEEDS_NETMHCPAN",
                        "stability_status": "NEEDS_PREDICTION", "blast_status": "NEEDS_BLAST",
                        "presentation_status": cls["presentation_status"], "tcell_status": cls["tcell_status"],
                        "confidence_tier": cls["confidence_tier"], "panel_kind": panel_kind,
                        "safety_flags": "NEEDS_BLAST;adrenal_risk=DATA_GAP;no_therapy_readiness",
                        "peptide_source": pep["status"]})
        else:
            candidates.append({
                "patient_id": _clean(row.get("patient_id")), "gene": g, "mutation": m, "peptide": "",
                "peptide_length": "", "mutation_position_in_peptide": "", "hla_allele": "",
                "binding_status": "NEEDS_NETMHCPAN", "binding_score": "NA", "processing_status": "NEEDS_NETMHCPAN",
                "stability_status": "NEEDS_PREDICTION", "blast_status": "NEEDS_BLAST",
                "presentation_status": cls["presentation_status"], "tcell_status": cls["tcell_status"],
                "confidence_tier": cls["confidence_tier"], "panel_kind": panel_kind,
                "safety_flags": pep["status"], "peptide_source": pep["status"]})

    summary = {"patient_id": _clean(row.get("patient_id")), "mutation_tier": cls["mutation_tier"],
               "predicted_gene": gene, "predicted_mutation": mut,
               "mutation_confidence_score": _clean(row.get("mutation_confidence_score")) or "NA",
               "hla_status": cls["hla_status"], "neoantigen_output_tier": ";".join(cls["neoantigen_output_tiers"]),
               "presentation_status": cls["presentation_status"],
               "next_required_validation": cls["next_required_validation"]}
    gates = _gates(row, cls, gene, mut)
    return {"summary": summary, "candidates": candidates, "gates": gates, "classification": cls}


def _gates(row: dict[str, Any], cls: dict[str, Any], gene: str, mut: str) -> list[dict[str, Any]]:
    pid = _clean(row.get("patient_id"))
    exact = cls["exact_mutation"]
    ms_pos = cls["presentation_status"] in ("MS_PRESENTED", "T_CELL_RECOGNIZED")
    tcell_pos = cls["tcell_status"] == "T_CELL_RECOGNIZED"
    pep = generate_mutation_spanning_peptides(gene, mut) if (gene and mut) else {"status": "NO_TARGET"}
    rows = [
        ("mutation_evidence", cls["mutation_tier"],
         cls["next_required_validation"], "" if exact or cls["mutation_tier"] == T_PROB else "no evidence"),
        ("hla_typing", cls["hla_status"], "HLA typing" if cls["hla_status"] != "OK" else "done",
         "missing HLA" if cls["hla_status"] != "OK" else ""),
        ("peptide_generation", pep["status"], "fetch UniProt sequence" if pep["status"] == "NEEDS_SEQUENCE"
         else "n/a", pep.get("reason", "")),
        ("hla_binding_prediction", "NEEDS_NETMHCPAN", "run NetMHCpan/MHCflurry", "not run locally"),
        ("antigen_processing", "NEEDS_PREDICTION", "run processing predictor", ""),
        ("stability", "NEEDS_PREDICTION", "run stability predictor", ""),
        ("proteome_safety", "NEEDS_BLAST", "run BLAST-P vs human proteome", ""),
        ("natural_presentation_ms", "MS_PRESENTED" if ms_pos else "PRESENTATION_UNPROVEN",
         "MS-immunopeptidomics" if not ms_pos else "done", "" if ms_pos else "no MS evidence"),
        ("tcell_recognition", "T_CELL_RECOGNIZED" if tcell_pos else "T_CELL_UNTESTED",
         "T-cell assay" if not tcell_pos else "done", "" if tcell_pos else "untested"),
        ("off_target_safety", "NEEDS_DATA", "vital-organ off-target analysis", ""),
        ("ethics_expert_review", "REQUIRED", "ethics + expert review", "mandatory before any concept"),
    ]
    return [{"patient_id": pid, "gate": g, "status": s, "required_next_step": n, "blocker": b}
            for g, s, n, b in rows]


# --------------------------------------------------------------------------------- cohort + reports
def make_synthetic_cohort() -> list[dict[str, Any]]:
    base = {c: "" for c in INPUT_COLUMNS}
    hla = {"hla_a_1": "A*02:01", "hla_a_2": "A*01:01", "hla_b_1": "B*07:02", "hla_b_2": "B*08:01",
           "hla_c_1": "C*07:01", "hla_c_2": "C*07:02", "hla_typing_status": "typed"}
    rows = [
        {**base, "patient_id": "A", "evidence_source": "clinical_only", "notes": "no mutation evidence"},
        {**base, "patient_id": "B", "mutation_prediction_class": "HIGH_PROBABILITY_KCNJ5",
         "mutation_confidence_score": "0.72", "predicted_gene": "KCNJ5", "kcnj5_likelihood_score": "0.8",
         "steroid_signature_score": "0.7", "evidence_source": "steroid_ML"},
        {**base, **hla, "patient_id": "C", "predicted_gene": "KCNJ5", "predicted_mutation": "G151R",
         "molecular_signal_type": "sEV_LNA_ddPCR", "molecular_signal_result": "positive",
         "sev_lna_ddpcr_positive": "true", "evidence_source": "plasma_sEV"},
        {**base, "patient_id": "D", "predicted_gene": "KCNJ5", "predicted_mutation": "L168R",
         "ffpe_mutation_label": "KCNJ5_L168R", "tissue_gene": "KCNJ5", "tissue_mutation": "L168R",
         "cyp11b2_ihc_status": "positive", "evidence_source": "FFPE"},  # HLA missing
        {**base, **hla, "patient_id": "E", "tissue_gene": "CACNA1D", "tissue_mutation": "G403R",
         "ffpe_mutation_label": "CACNA1D_G403R", "presentation_ms_status": "negative", "evidence_source": "FFPE"},
        {**base, **hla, "patient_id": "F", "tissue_gene": "KCNJ5", "tissue_mutation": "L168R",
         "ffpe_mutation_label": "KCNJ5_L168R", "presentation_ms_status": "positive", "evidence_source": "FFPE+MS"},
        {**base, **hla, "patient_id": "G", "tissue_gene": "KCNJ5", "tissue_mutation": "L168R",
         "ffpe_mutation_label": "KCNJ5_L168R", "presentation_ms_status": "positive",
         "tcell_assay_status": "positive", "evidence_source": "FFPE+MS+Tcell"},
    ]
    return rows


def data_dictionary() -> list[dict[str, str]]:
    notes = {"sev_lna_ddpcr_positive": "blood molecular -> EXACT_RESEARCH_ONLY", "ffpe_mutation_label":
             "tissue -> EXACT_CONFIRMED_BY_TISSUE", "presentation_ms_status": "positive -> PRESENTED",
             "tcell_assay_status": "positive -> T_CELL_RECOGNIZED",
             "mutation_prediction_class": "HIGH/MODERATE_PROBABILITY_KCNJ5 etc. -> probabilistic only"}
    return [{"column": c, "note": notes.get(c, "input field")} for c in INPUT_COLUMNS]


def _write_csv(path: Path, header: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def process_cohort(rows: list[dict[str, Any]]) -> dict[str, Any]:
    summaries, candidates, gates = [], [], []
    for r in rows:
        out = process_row(r)
        summaries.append(out["summary"])
        candidates.extend(out["candidates"])
        gates.extend(out["gates"])
    return {"summaries": summaries, "candidates": candidates, "gates": gates}


def init_template(out_dir: Path | None = None) -> dict[str, str]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "blood_to_neoantigen_input_template.csv"
    _write_csv(csv_path, INPUT_COLUMNS, [])
    dd_path = out_dir / "blood_to_neoantigen_data_dictionary.csv"
    _write_csv(dd_path, ["column", "note"], data_dictionary())
    xlsx_path = out_dir / "blood_to_neoantigen_input_template.xlsx"
    try:
        import pandas as pd
        pd.DataFrame(columns=INPUT_COLUMNS).to_excel(xlsx_path, index=False)
    except Exception:
        xlsx_path = csv_path
    return {"csv": str(csv_path), "xlsx": str(xlsx_path), "data_dictionary": str(dd_path)}


def write_reports(rows: list[dict[str, Any]] | None = None, out_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    rows = rows if rows is not None else make_synthetic_cohort()
    proc = process_cohort(rows)
    tpl = init_template(out_dir)
    _write_csv(out_dir / "blood_to_neoantigen_patient_summary.csv",
               ["patient_id", "mutation_tier", "predicted_gene", "predicted_mutation",
                "mutation_confidence_score", "hla_status", "neoantigen_output_tier", "presentation_status",
                "next_required_validation"], proc["summaries"])
    _write_csv(out_dir / "blood_to_neoantigen_candidates.csv",
               ["patient_id", "gene", "mutation", "peptide", "peptide_length", "mutation_position_in_peptide",
                "hla_allele", "binding_status", "binding_score", "processing_status", "stability_status",
                "blast_status", "presentation_status", "tcell_status", "confidence_tier", "safety_flags"],
               proc["candidates"])
    _write_csv(out_dir / "blood_to_neoantigen_validation_gates.csv",
               ["patient_id", "gate", "status", "required_next_step", "blocker"], proc["gates"])

    by_tier: dict[str, list[str]] = {}
    for s in proc["summaries"]:
        by_tier.setdefault(s["mutation_tier"], []).append(s["patient_id"])
    needs = {"NEEDS_HLA_TYPING": [], "NEEDS_IMMUNOPEPTIDOMICS": [], "NEEDS_T_CELL_ASSAY": []}
    for s in proc["summaries"]:
        for k in needs:
            if k in s["neoantigen_output_tier"]:
                needs[k].append(s["patient_id"])
    execm = (
        f"# APA blood/urine/saliva signature -> neoantigen bridge — executive\n\n> {L(DISCLAIMER['es'], DISCLAIMER['en'])}\n\n"
        f"**Patients by mutation tier:** {json.dumps(by_tier)}\n\n"
        f"- Population-panel only (no mutation): {by_tier.get(T_NO, [])}\n"
        f"- Probable mutation (gene panel only): {by_tier.get(T_PROB, [])}\n"
        f"- Exact in blood (research-only, patient-specific): {by_tier.get(T_EXACT_BLOOD, [])}\n"
        f"- Tissue-confirmed (gene-level personalized): {by_tier.get(T_EXACT_TISSUE, [])}\n"
        f"- Need HLA typing: {needs['NEEDS_HLA_TYPING']}\n"
        f"- Need MS-immunopeptidomics: {needs['NEEDS_IMMUNOPEPTIDOMICS']}\n"
        f"- Need T-cell assay: {needs['NEEDS_T_CELL_ASSAY']}\n\n"
        f"**What CANNOT be concluded:** none of these is therapy, a cure, a safe vector, or human-ready. "
        f"Detecting a mutation does NOT enable attack; a predicted peptide is NOT a presented peptide "
        f"(needs MS); a presented peptide is NOT therapeutic safety (needs T-cell + off-target + ethics). "
        f"Binding is NEEDS_NETMHCPAN (never fabricated); sequences NEEDS_SEQUENCE when absent.\n\n"
        f"**Verdict:** probability -> probabilistic gene panel; blood-exact -> research-only patient panel; "
        f"tissue-exact -> gene-level personalized panel; +MS -> presented candidate; +T-cell -> functional "
        f"experimental candidate. Nothing beyond a research candidate.\n")
    _md(out_dir / "BLOOD_TO_NEOANTIGEN_EXECUTIVE.md", execm)
    _md(EXEC_MD, execm)
    return {"reports_dir": str(out_dir), "patients": len(proc["summaries"]),
            "candidates": len(proc["candidates"]), "by_tier": by_tier, **tpl}


# --------------------------------------------------------------------------------- CLI
def _ingest(path: str) -> list[dict[str, Any]]:
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        import pandas as pd
        return pd.read_excel(p).fillna("").to_dict("records")
    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else [data]
    with p.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="APA blood-signature -> neoantigen bridge")
    ap.add_argument("--init-template", action="store_true")
    ap.add_argument("--input")
    ap.add_argument("--out", default=str(REPORTS))
    ap.add_argument("--mode", choices=["all", "probabilistic-panel", "exact-detected", "ffpe-confirmed"],
                    default="all")
    args = ap.parse_args(argv)
    out_dir = Path(args.out)

    if args.init_template:
        tpl = init_template(out_dir)
        print(f"[bridge] template -> {tpl['xlsx']} ; dict -> {tpl['data_dictionary']}")
        return 0

    rows = _ingest(args.input) if args.input else make_synthetic_cohort()
    if not args.input and args.mode != "all":
        keep = {"probabilistic-panel": {"B"}, "exact-detected": {"C"}, "ffpe-confirmed": {"D", "E", "F", "G"}}
        rows = [r for r in rows if _clean(r.get("patient_id")) in keep[args.mode]]
    out = write_reports(rows, out_dir)
    print(f"[bridge] mode={args.mode} patients={out['patients']} candidates={out['candidates']} "
          f"reports={out['reports_dir']}")
    print(f"[bridge] by_tier={out['by_tier']}")
    print("[bridge] honest: probability!=confirmed; blood-molecular=research-only; predicted!=presented; "
          "presented!=safe; binding=NEEDS_NETMHCPAN; no therapy/vector/dose/human-use/cure; no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
