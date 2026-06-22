"""apa_master_mutation_to_peptide_permutator.py — master orchestrator (NOT a new isolated engine).

Closes the APA computational loop by COMPOSING the existing modules:
  blood/urine/saliva signature -> disease-form classification -> mutation probability/detection ->
  HLA -> candidate peptide -> validation gates. It reuses:
  - apa_blood_urine_signature_mutation_discovery_pipeline (features, feature_search, clustering, leakage)
  - apa_blood_signature_to_neoantigen_bridge (mutation tiering, output tiers, peptides, gates)
  - apa_neoantigen_sequence_and_prediction_preparer (sequence/NetMHCpan/BLAST job prep)
  - neoantigen_catalog.engine (recurrent drivers)
and ADDS: disease-form classifier (M1), cohort permutator (M2), dynamic-response permutator (M3),
country-ready resource pathways (M5), recurrence/hyperplasia logic (M6), red team (M7), reports (M8).

HARD RULE: never proposes therapy, vector, dose, vaccine, human administration, or tissue destruction
in humans. Max output: research candidate / preclinical hypothesis / peptide to validate / molecular
signature / NEEDS_(MS|T_CELL|OFF_TARGET). No cure, no treatment, no patient-ready, no safe attack.
Recurrence is NEVER read as "the same adenoma regrew". lab_ready=False, no GREEN.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as br
from branches.molecular_concept_constructor import apa_blood_urine_signature_mutation_discovery_pipeline as pl
from branches.molecular_concept_constructor import apa_neoantigen_sequence_and_prediction_preparer as prep
from branches.neoantigen_catalog import engine as neo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_master_permutator"
EXEC_MD = DOCS / "APA_MASTER_MUTATION_TO_PEPTIDE_EXECUTIVE.md"

GUARD = {"proposes_therapy": False, "proposes_vector": False, "proposes_dose": False,
         "proposes_vaccine": False, "proposes_human_use": False, "proposes_tissue_destruction": False,
         "declares_cure": False, "assumes_same_adenoma_regrew": False, "predicted_equals_presented": False,
         "allows_green_status": False, "lab_ready_allowed": False}

EXTRA_COLUMNS = [
    "aldosterone", "renin", "renin_type", "arr", "potassium", "sodium", "cortisol", "acth",
    "s18oxocortisol", "s18hydroxycortisol", "s18hydroxycorticosterone", "ct_nodule_size", "ct_side",
    "avs_result", "age", "sex", "bmi", "washout_status", "surgery_history", "adrenalectomy_side",
    "years_since_surgery", "biochemical_remission_initial", "recurrence_status",
    "contralateral_adrenal_features", "bilateral_nodularity", "ffpe_mutation_first",
    "new_molecular_signal", "new_molecular_mutation", "baseline", "peak", "delta", "slope", "auc",
    "time_to_peak", "recovery",
]
MASTER_COLUMNS = list(dict.fromkeys(br.INPUT_COLUMNS + EXTRA_COLUMNS))

RECURRENCE_HYPS = {"POSSIBLE_CONTRALATERAL_NEW_APA", "POSSIBLE_BILATERAL_HYPERPLASIA",
                   "POSSIBLE_MICRONODULAR_DISEASE", "POSSIBLE_INCOMPLETE_INITIAL_LATERALIZATION",
                   "POSSIBLE_RECURRENT_MUTATIONAL_DRIVER", "UNKNOWN_RECURRENCE_MECHANISM",
                   "MULTICLONAL_OR_NEW_FOCUS_HYPOTHESIS", "NEEDS_TISSUE_CONFIRMATION"}
MED_CONFOUNDERS = ("spironolactone", "eplerenone", "finerenone", "amiloride")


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


# ----------------------------------------------------------------------- M1 — disease form classifier
def classify_disease_form(row: dict[str, Any]) -> dict[str, Any]:
    flags: list[str] = []
    meds = _clean(row.get("medication_status")).lower()
    confounded = any(d in meds for d in MED_CONFOUNDERS) and not _truthy(row.get("washout_status"))
    if confounded:
        flags.append("CONFOUNDED_BY_MEDICATION")
    bilateral = _truthy(row.get("bilateral_nodularity")) or "bilateral" in _clean(row.get("contralateral_adrenal_features")).lower()
    recurrence = _truthy(row.get("recurrence_status")) and _truthy(row.get("surgery_history"))
    nodule = _num(row.get("ct_nodule_size")) > 0 or bool(_clean(row.get("ct_side")))
    lateralized = _clean(row.get("avs_result")).lower() in ("left", "right", "lateralized")
    high_arr = _num(row.get("arr")) >= 30 or _num(row.get("aldosterone")) >= 150
    has_clinical = any(_clean(row.get(k)) for k in ("aldosterone", "renin", "arr", "potassium", "cortisol"))

    if bilateral:
        form = "LIKELY_BILATERAL_HYPERPLASIA"
    elif recurrence:
        form = "POSSIBLE_RECURRENT_PA"
    elif nodule and (lateralized or high_arr):
        form = "LIKELY_UNILATERAL_APA"
    elif high_arr and not nodule:
        form = "POSSIBLE_MICRONODULAR_APCC_PATTERN"
    elif has_clinical:
        form = "UNKNOWN_FORM"
    else:
        form = "NEEDS_LONGITUDINAL_FOLLOWUP"
    return {"disease_form": form, "flags": flags,
            "note": "CT/AVS localize production, not mutation; steroids suggest subtype, not exact mutation; "
                    "probabilistic unless tissue/molecular evidence", "confounded_by_medication": confounded}


# ----------------------------------------------------------------------- M6 — recurrence / hyperplasia
def classify_recurrence(row: dict[str, Any]) -> dict[str, Any]:
    if not _truthy(row.get("surgery_history")):
        return {"applicable": False, "hypotheses": [], "primary": "NOT_POST_SURGICAL",
                "assumes_same_adenoma_regrew": False, "note": "no prior surgery"}
    hyps: list[str] = []
    if _truthy(row.get("recurrence_status")):
        contra = _clean(row.get("contralateral_adrenal_features")) or _truthy(row.get("new_molecular_signal"))
        if contra:
            hyps.append("POSSIBLE_CONTRALATERAL_NEW_APA")
        if _truthy(row.get("bilateral_nodularity")) or "bilateral" in _clean(row.get("contralateral_adrenal_features")).lower():
            hyps.append("POSSIBLE_BILATERAL_HYPERPLASIA")
        if "micronod" in _clean(row.get("contralateral_adrenal_features")).lower():
            hyps.append("POSSIBLE_MICRONODULAR_DISEASE")
        if _truthy(row.get("biochemical_remission_initial")):
            hyps.append("POSSIBLE_INCOMPLETE_INITIAL_LATERALIZATION")
        first = _clean(row.get("ffpe_mutation_first")).upper()
        new = _clean(row.get("new_molecular_mutation")).upper()
        if first and new:
            hyps.append("MULTICLONAL_OR_NEW_FOCUS_HYPOTHESIS" if first != new else "NEEDS_TISSUE_CONFIRMATION")
        if not hyps:
            hyps.append("UNKNOWN_RECURRENCE_MECHANISM")
    hyps = list(dict.fromkeys(hyps))
    return {"applicable": True, "hypotheses": hyps,
            "primary": hyps[0] if hyps else "BIOCHEMICAL_REMISSION_MONITOR",
            "assumes_same_adenoma_regrew": False,
            "note": "does NOT assume the same adenoma regrew; differentiate new contralateral focus / "
                    "bilateral hyperplasia / micronodular disease / incomplete lateralization / multiclonal. "
                    "Same mutation in a new context -> NEEDS_TISSUE_CONFIRMATION."}


# ----------------------------------------------------------------------- M3 — dynamic response
def dynamic_scores(row: dict[str, Any]) -> dict[str, Any]:
    baseline, peak = _num(row.get("baseline")), _num(row.get("peak"))
    delta = _num(row.get("delta")) or (peak - baseline)
    slope, auc = _num(row.get("slope")), _num(row.get("auc"))
    have = any(_clean(row.get(k)) for k in ("baseline", "peak", "delta", "slope", "auc"))
    score = round(baseline * 0.1 + delta + slope + auc * 0.01, 3) if have else 0.0
    return {"dynamic_mutation_signature_score": score, "dynamic_disease_form_score": round(delta + slope, 3),
            "receptor_axis_signature": "DATA_PRESENT" if have else "NO_DYNAMIC_DATA",
            "exact_mutation_possible": False, "note": "supervised/research-only; never confirms exact mutation"}


# ----------------------------------------------------------------------- M4 — mutation -> peptide (per patient)
def process_patient(row: dict[str, Any]) -> dict[str, Any]:
    form = classify_disease_form(row)
    rec = classify_recurrence(row)
    dyn = dynamic_scores(row)
    bo = br.process_row(row)  # reuse bridge: classification + candidates + gates
    cls = bo["classification"]
    cands = bo["candidates"]
    peptide_status = cands[0]["peptide_source"] if cands else "NO_TARGET"
    has_peptide = any(_clean(c.get("peptide")) for c in cands)
    mt = cls["mutation_tier"]
    analysis_mode = ("MOLECULAR_OR_TISSUE" if mt in (br.T_EXACT_BLOOD, br.T_EXACT_TISSUE)
                     else "PROBABILISTIC_ONLY" if mt == br.T_PROB else "EXPLORATORY_ONLY")
    summary = {
        "patient_id": _clean(row.get("patient_id")), "disease_form": form["disease_form"],
        "recurrence_primary": rec["primary"], "mutation_tier": mt,
        "confidence_tier": cls["confidence_tier"], "hla_status": cls["hla_status"],
        "neoantigen_output_tier": ";".join(cls["neoantigen_output_tiers"]),
        "peptide_status": peptide_status, "has_peptide": has_peptide,
        "binding_status": "NEEDS_NETMHCPAN", "blast_status": "NEEDS_BLAST",
        "presentation_status": cls["presentation_status"], "tcell_status": cls["tcell_status"],
        "analysis_mode": analysis_mode, "next_required_validation": cls["next_required_validation"],
        "disease_form_flags": ";".join(form["flags"]),
        "recurrence_hypotheses": ";".join(rec["hypotheses"]),
        "dynamic_signature_score": dyn["dynamic_mutation_signature_score"],
    }
    return {"summary": summary, "candidates": cands, "gates": bo["gates"], "disease_form": form,
            "recurrence": rec, "dynamic": dyn, "classification": cls}


# ----------------------------------------------------------------------- M2 — cohort permutator
def permute_cohort(rows: list[dict[str, Any]], supervised: bool = False) -> dict[str, Any]:
    df = pd.DataFrame([{k: r.get(k, "") for k in MASTER_COLUMNS} for r in rows])
    norm = pl.normalize_units(pl.map_columns(df))
    feat_df, feats = pl.generate_features(norm)
    has_ffpe = any(_clean(r.get("ffpe_mutation_label")) or _clean(r.get("tissue_gene")) for r in rows)
    n = len(rows)
    if supervised and has_ffpe:
        y = pd.Series([1 if "KCNJ5" in (_clean(r.get("ffpe_mutation_label")) + _clean(r.get("tissue_gene"))).upper()
                       else 0 for r in rows])
        min_class = int(np.bincount(y.to_numpy()).min()) if y.nunique() > 1 else n
        try:
            search = pl.feature_search(feat_df, feats, y, max_combinations=500, max_subset=2)
            mode = "SUPERVISED_WITH_TISSUE_LABELS"
        except Exception:
            search = pl._exploratory_clustering(feat_df, feats)
            mode = "EXPLORATORY_ONLY"
    else:
        search = pl._exploratory_clustering(feat_df, feats)
        mode = "EXPLORATORY_ONLY"
        min_class = n
    return {"mode": mode, "n_samples": n, "min_class_n": min_class, "small_n_warning": min_class < 50,
            "search": search, "leakage": search.get("leakage", {}),
            "top_combinations": search.get("top_feature_sets", []),
            "stability": search.get("stability_selection", []),
            "feature_variance": search.get("descriptive_feature_variance", [])}


# ----------------------------------------------------------------------- M7 — red team
def red_team(rows: list[dict[str, Any]], permutation: dict[str, Any], summaries: list[dict[str, Any]]) -> dict[str, str]:
    lk = permutation.get("leakage", {})
    med = any(classify_disease_form(r)["confounded_by_medication"] for r in rows)
    forms = {s["disease_form"] for s in summaries}
    by_gene: dict[str, int] = {}
    for r in rows:
        g = _clean(r.get("tissue_gene")) or _clean(r.get("predicted_gene"))
        if g:
            by_gene[g] = by_gene.get(g, 0) + 1
    exact = sum(1 for s in summaries if s["mutation_tier"] in (br.T_EXACT_BLOOD, br.T_EXACT_TISSUE))
    has = lambda k: any(_clean(r.get(k)) for r in rows)  # noqa: E731
    return {
        "confuses_medication_with_mutation": "RISK (medication confounder present)" if med else "checked-low",
        "confuses_hyperplasia_with_apa": "handled (LIKELY_BILATERAL_HYPERPLASIA distinct)" if "LIKELY_BILATERAL_HYPERPLASIA" in forms else "n/a",
        "confuses_ct_with_molecular": "guarded — CT never confirms mutation",
        "ffpe_label_leakage": "checked via held-out tissue split" if permutation["mode"].startswith("SUPERVISED") else "n/a (exploratory)",
        "depends_on_single_variable": "RISK" if lk.get("single_feature_perfect") else "multi-feature/clustering",
        "enough_cases_per_mutation": f"by_gene={by_gene}; SMALL_N" if permutation["small_n_warning"] else "acceptable",
        "useful_without_avs_pet": "YES — country-ready levels 1-3 need no AVS/PET",
        "output_probability_or_exact": f"{exact}/{len(summaries)} exact (molecular/tissue); rest probability/exploratory",
        "peptide_predicted_or_presented": "PREDICTED (MS pending) — never claimed presented without MS",
        "hla_present": str(has("hla_a_1")), "netmhcpan_present": "NO -> NEEDS_NETMHCPAN",
        "blast_present": "NO -> NEEDS_BLAST", "ms_present": str(has("presentation_ms_status")),
        "tcell_present": str(has("tcell_assay_status")),
        "autoimmunity_offtarget_risk": "NEEDS off-target BLAST + adrenal-normal analysis before any concept",
        "therapy_insinuated_without_validation": "NO — preclinical research candidate only",
        "small_n_detected": "YES" if permutation["small_n_warning"] else "no",
    }


# ----------------------------------------------------------------------- M5 — country-ready
COUNTRY_LEVELS = [
    {"level": 1, "name": "low_resource", "needs_pet": False, "needs_avs": False,
     "variables": ["aldosterone", "renin", "arr", "potassium", "sodium", "cortisol", "ct_nodule_size"],
     "output": "probability only (PA phenotype/triage)", "exact_mutation": False},
    {"level": 2, "name": "medium_resource", "needs_pet": False, "needs_avs": False,
     "variables": ["s18oxocortisol", "s18hydroxycortisol", "urine_steroidomics", "saliva_steroidomics"],
     "output": "KCNJ5 likelihood / unilateral score (probability)", "exact_mutation": False},
    {"level": 3, "name": "advanced", "needs_pet": False, "needs_avs": False,
     "variables": ["sev_lna_ddpcr_positive", "cfdna_ddpcr_positive", "hla_a_1", "hla_b_1", "hla_c_1"],
     "output": "EXACT_MUTATION_DETECTED_RESEARCH_ONLY if molecular positive", "exact_mutation": "research_only"},
    {"level": 4, "name": "translational", "needs_pet": False, "needs_avs": False,
     "variables": ["ffpe_mutation_label", "cyp11b2_ihc_status", "presentation_ms_status", "tcell_assay_status"],
     "output": "candidate validation (presented / functional experimental)", "exact_mutation": "tissue_confirmed"},
]


def country_ready(out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = ["# Country-ready pathway (no PET / no reliable AVS required for levels 1-3)", "",
          "> Probability is the ceiling without molecular/tissue. No therapy/vector/dose/human use.", ""]
    files = {}
    for lv in COUNTRY_LEVELS:
        md.append(f"## Level {lv['level']} — {lv['name']} (PET={lv['needs_pet']}, AVS={lv['needs_avs']})")
        md.append(f"- variables: {', '.join(lv['variables'])}")
        md.append(f"- output: {lv['output']} · exact_mutation={lv['exact_mutation']}")
        md.append("")
        fname = {1: "minimum_dataset_template.xlsx", 2: "medium_resource_dataset_template.xlsx",
                 3: "advanced_dataset_template.xlsx", 4: "translational_dataset_template.xlsx"}[lv["level"]]
        cols = ["patient_id", "sample_id"] + lv["variables"]
        path = out_dir / fname
        try:
            pd.DataFrame(columns=cols).to_excel(path, index=False)
        except Exception:
            path = out_dir / fname.replace(".xlsx", ".csv")
            pd.DataFrame(columns=cols).to_csv(path, index=False)
        files[f"level{lv['level']}_template"] = str(path)
    pathway = out_dir / "country_ready_pathway.md"
    pathway.write_text("\n".join(md), encoding="utf-8")
    files["pathway"] = str(pathway)
    return files


# ----------------------------------------------------------------------- synthetic cohort
def make_synthetic_cohort() -> list[dict[str, Any]]:
    base = {c: "" for c in MASTER_COLUMNS}
    hla = {"hla_a_1": "A*02:01", "hla_a_2": "A*01:01", "hla_b_1": "B*07:02", "hla_c_1": "C*07:01",
           "hla_typing_status": "typed"}
    return [
        {**base, "patient_id": "A", "aldosterone": "12", "renin": "1.2", "arr": "10", "potassium": "4.2",
         "evidence_source": "clinical_only"},
        {**base, "patient_id": "B", "mutation_prediction_class": "HIGH_PROBABILITY_KCNJ5",
         "predicted_gene": "KCNJ5", "kcnj5_likelihood_score": "0.85", "s18oxocortisol": "3.1",
         "aldosterone": "40", "arr": "60", "evidence_source": "steroid_ML"},
        {**base, **hla, "patient_id": "C", "predicted_gene": "KCNJ5", "predicted_mutation": "G151R",
         "sev_lna_ddpcr_positive": "true", "molecular_signal_result": "positive", "evidence_source": "plasma_sEV"},
        {**base, "patient_id": "D", "tissue_gene": "KCNJ5", "tissue_mutation": "L168R",
         "ffpe_mutation_label": "KCNJ5_L168R", "cyp11b2_ihc_status": "positive", "evidence_source": "FFPE"},
        {**base, "patient_id": "E", "aldosterone": "55", "arr": "70", "bilateral_nodularity": "true",
         "contralateral_adrenal_features": "bilateral_nodules", "evidence_source": "imaging_biochem"},
        {**base, "patient_id": "F", "surgery_history": "true", "adrenalectomy_side": "left",
         "years_since_surgery": "2", "biochemical_remission_initial": "true", "recurrence_status": "true",
         "contralateral_adrenal_features": "right_nodule", "medication_status": "finerenone",
         "aldosterone": "48", "arr": "55", "evidence_source": "post_surgical_recurrence"},
        {**base, **hla, "patient_id": "G", "tissue_gene": "KCNJ5", "tissue_mutation": "L168R",
         "ffpe_mutation_label": "KCNJ5_L168R", "presentation_ms_status": "positive", "evidence_source": "FFPE+MS"},
        {**base, **hla, "patient_id": "H", "tissue_gene": "KCNJ5", "tissue_mutation": "L168R",
         "ffpe_mutation_label": "KCNJ5_L168R", "presentation_ms_status": "positive",
         "tcell_assay_status": "positive", "evidence_source": "FFPE+MS+Tcell"},
    ]


# ----------------------------------------------------------------------- M8 — reports + run
def _csv(path: Path, header: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run(rows: list[dict[str, Any]] | None = None, mode: str = "exploratory") -> dict[str, Any]:
    rows = rows if rows is not None else make_synthetic_cohort()
    patients = [process_patient(r) for r in rows]
    summaries = [p["summary"] for p in patients]
    supervised = mode in ("supervised-with-ffpe", "supervised")
    permutation = permute_cohort(rows, supervised=supervised)
    rt = red_team(rows, permutation, summaries)
    return {"mode": mode, "patients": patients, "summaries": summaries, "permutation": permutation,
            "red_team": rt, "rows": rows}


def write_reports(run_out: dict[str, Any] | None = None, out_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    ro = run_out or run()
    summaries = ro["summaries"]
    all_cands = [c for p in ro["patients"] for c in p["candidates"]]
    all_gates = [g for p in ro["patients"] for g in p["gates"]]

    _csv(out_dir / "master_patient_summary.csv",
         ["patient_id", "disease_form", "recurrence_primary", "mutation_tier", "confidence_tier",
          "hla_status", "neoantigen_output_tier", "peptide_status", "binding_status", "blast_status",
          "presentation_status", "tcell_status", "analysis_mode", "next_required_validation"], summaries)
    _csv(out_dir / "master_mutation_signature_scores.csv",
         ["patient_id", "mutation_tier", "confidence_tier", "dynamic_signature_score"], summaries)
    _csv(out_dir / "master_disease_form_scores.csv",
         ["patient_id", "disease_form", "disease_form_flags", "recurrence_primary", "recurrence_hypotheses"],
         summaries)
    combos = [{"rank": i + 1, "features": "+".join(t.get("features", [])), "cv_auc": t.get("cv_auc")}
              for i, t in enumerate(ro["permutation"]["top_combinations"][:15])]
    _csv(out_dir / "master_top_variable_combinations.csv", ["rank", "features", "cv_auc"], combos)
    _csv(out_dir / "master_dynamic_response_features.csv",
         ["patient_id", "dynamic_signature_score"], summaries)
    _csv(out_dir / "master_neoantigen_candidates.csv",
         ["patient_id", "gene", "mutation", "peptide", "peptide_length", "hla_allele", "binding_status",
          "blast_status", "presentation_status", "tcell_status", "confidence_tier", "peptide_source"], all_cands)
    _csv(out_dir / "master_validation_gates.csv",
         ["patient_id", "gate", "status", "required_next_step", "blocker"], all_gates)
    country = country_ready(out_dir)
    # rename country pathway to the master-prefixed name too
    _md(out_dir / "master_country_ready_pathway.md", Path(country["pathway"]).read_text(encoding="utf-8"))

    rec_lines = ["# Recurrence / hyperplasia report", "",
                 "> Recurrence is NEVER assumed to be the same adenoma regrowing.", ""]
    for p in ro["patients"]:
        rec = p["recurrence"]
        if rec["applicable"]:
            rec_lines.append(f"- **{p['summary']['patient_id']}**: {', '.join(rec['hypotheses']) or 'remission/monitor'} "
                             f"(assumes_same_adenoma_regrew={rec['assumes_same_adenoma_regrew']})")
    rec_lines += ["", "_" + classify_recurrence({"surgery_history": "true", "recurrence_status": "true",
                                                  "contralateral_adrenal_features": "x"})["note"] + "_"]
    _md(out_dir / "master_recurrence_hyperplasia_report.md", "\n".join(rec_lines))
    _md(out_dir / "master_red_team_report.md", "# Red team\n\n" +
        "\n".join(f"- **{k}**: {v}" for k, v in ro["red_team"].items()))

    by_tier: dict[str, list[str]] = {}
    for s in summaries:
        by_tier.setdefault(s["mutation_tier"], []).append(s["patient_id"])
    by_form: dict[str, list[str]] = {}
    for s in summaries:
        by_form.setdefault(s["disease_form"], []).append(s["patient_id"])
    execm = (
        f"# APA master mutation -> peptide permutator — executive\n\n"
        f"> CONN-CURE NO promete una cura. Cierra el ciclo computacional: detectar/inferir mutacion -> "
        f"clasificar forma -> peptido candidato -> priorizar por HLA -> abrir gates de validacion. "
        f"Sin terapia/vector/dosis/vacuna/uso humano/destruccion de tejido. Prediccion != presentacion; "
        f"presentacion != terapia.\n\n"
        f"mode={ro['mode']} · patients={len(summaries)} · permutation_mode={ro['permutation']['mode']} · "
        f"small_n={ro['permutation']['small_n_warning']}\n\n"
        f"- **Forma de enfermedad:** {json.dumps(by_form)}\n"
        f"- **Tier de mutacion:** {json.dumps(by_tier)}\n"
        f"- **Solo probabilidad:** {by_tier.get(br.T_PROB, [])} · **Exacta en sangre (research-only):** "
        f"{by_tier.get(br.T_EXACT_BLOOD, [])} · **Confirmada por tejido:** {by_tier.get(br.T_EXACT_TISSUE, [])}\n"
        f"- **HLA:** depende del paciente (NEEDS_HLA_TYPING si falta) · **Peptidos:** reales solo con FASTA "
        f"(si no, NEEDS_SEQUENCE; salvo peptidos ya conocidos del proyecto) · **Binding:** NEEDS_NETMHCPAN · "
        f"**BLAST:** NEEDS_BLAST · **MS:** PRESENTATION_UNPROVEN sin MS · **T-cell:** T_CELL_UNTESTED sin ensayo.\n\n"
        f"**Que NO se puede concluir:** nada aqui es terapia/cura/listo-para-paciente. La recurrencia NO se "
        f"interpreta como 'el mismo adenoma volvio'. La hiperplasia bilateral NO se trata como APA unico. "
        f"Sin laboratorio el techo es HIPOTESIS; con sangre molecular es RESEARCH-ONLY; con FFPE es "
        f"confirmacion genetica; con MS/T-cell es CANDIDATO EXPERIMENTAL.\n\n"
        f"**Veredicto:** la salida maxima sin laboratorio es hipotesis; ninguna salida equivale a terapia humana.\n")
    _md(out_dir / "APA_MASTER_MUTATION_TO_PEPTIDE_EXECUTIVE.md", execm)
    _md(EXEC_MD, execm)
    return {"reports_dir": str(out_dir), "patients": len(summaries), "by_tier": by_tier, "by_form": by_form,
            "candidates": len(all_cands), **country}


def init_templates(out_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    files = country_ready(out_dir)
    _csv(out_dir / "master_input_template.csv", MASTER_COLUMNS, [])
    files["master_input_template"] = str(out_dir / "master_input_template.csv")
    return files


# ----------------------------------------------------------------------- CLI
def _ingest(path: str) -> list[dict[str, Any]]:
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(p).fillna("").to_dict("records")
    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else [data]
    with p.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="APA master mutation -> peptide permutator")
    ap.add_argument("--init-templates", action="store_true")
    ap.add_argument("--input")
    ap.add_argument("--out", default=str(REPORTS))
    ap.add_argument("--mode", default="exploratory",
                    choices=["exploratory", "supervised-with-ffpe", "country-ready", "recurrence-analysis",
                             "mutation-to-peptide"])
    args = ap.parse_args(argv)
    out_dir = Path(args.out)
    if args.init_templates:
        files = init_templates(out_dir)
        print(f"[master] templates -> {out_dir} ({len(files)} files)")
        return 0
    rows = _ingest(args.input) if args.input else make_synthetic_cohort()
    ro = run(rows, mode=args.mode)
    out = write_reports(ro, out_dir)
    print(f"[master] mode={args.mode} patients={out['patients']} candidates={out['candidates']} "
          f"reports={out['reports_dir']}")
    print(f"[master] by_form={out['by_form']}")
    print(f"[master] by_tier={out['by_tier']} small_n={ro['permutation']['small_n_warning']}")
    print("[master] honest: probability!=exact; recurrence!=same-adenoma; hyperplasia!=single-APA; "
          "predicted!=presented; no therapy/vector/dose/human-use/cure; no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
