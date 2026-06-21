"""apa_drug_discovery_pipeline.py — Organ-protection-gated APA drug discovery (honest).

A stricter, structured layer on top of the curated knowledge base in apa_drug_hunter_v2:
- a target map (drivers + obligatory counter-targets) with risk + required_for_clean_success,
- a per-candidate ORGAN-PROTECTION matrix (heart/hERG/QT/Cav1.2, brain/BBB/CNS, kidney/K,
  liver/CYP/DILI, cortisol/CYP11B1, adrenal-selectivity, essential-target),
- CURE_PLAUSIBILITY scoring from explicit subscores minus toxicity/patch/missing-data,
- classification A-F (A_DISEASE_MODIFYING only with adenoma-modification evidence; baxdrostat-
  like = B aldosterone-suppression, NEVER labelled cure),
- honest run_status + scientific_verdict (NO_DISEASE_MODIFYING_CANDIDATE_FOUND when no A),
- a GPU job MANIFEST (prepared, never executed by default),
- error taxonomy + cache reused from apa_drug_hunter_v2 (HTTP error is NEVER "0 results").

Modes: offline (default) | online-gentle --bucket CYP11B2 | report | prepare-gpu-jobs.
No cure claims, no dose, no human-use advice. lab_ready=False. No GREEN.
"""
from __future__ import annotations

import csv
import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L
from branches.molecular_concept_constructor import apa_drug_hunter_v2 as v2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_drug_discovery"
GPU_MANIFEST = REPORTS / "APA_GPU_JOB_MANIFEST.json"
EXEC_MD = DOCS / "APA_DRUG_DISCOVERY_EXECUTIVE_REPORT.md"

# Target map: drivers + obligatory counter-targets. essential = function-critical (high risk).
TARGET_MAP = {
    "CYP11B2": {"gene": "CYP11B2", "role": "aldosterone synthase (disease driver enzyme)",
                "risk_if_hit": "desired", "required_for_clean_success": True, "essential": False},
    "CYP11B1": {"gene": "CYP11B1", "role": "cortisol synthase (counter-target)",
                "risk_if_hit": "cortisol_loss", "required_for_clean_success": True, "essential": True},
    "KCNH2_hERG": {"gene": "KCNH2", "role": "cardiac hERG (counter-target)",
                   "risk_if_hit": "QT/torsades", "required_for_clean_success": True, "essential": True},
    "KCNJ5_GIRK4": {"gene": "KCNJ5", "role": "APA driver channel", "risk_if_hit": "depolarization",
                    "required_for_clean_success": False, "essential": False},
    "CACNA1D": {"gene": "CACNA1D", "role": "Cav1.3 APA driver", "risk_if_hit": "vascular",
                "required_for_clean_success": False, "essential": False},
    "CACNA1C": {"gene": "CACNA1C", "role": "Cav1.2 CARDIAC counter-target", "risk_if_hit": "cardiac",
                "required_for_clean_success": False, "essential": True},
    "CACNA1H": {"gene": "CACNA1H", "role": "Cav3.2 APA driver", "risk_if_hit": "CNS/cardiac",
                "required_for_clean_success": False, "essential": False},
    "ATP1A1": {"gene": "ATP1A1", "role": "Na/K-ATPase (ESSENTIAL)", "risk_if_hit": "essential_pump",
               "required_for_clean_success": False, "essential": True},
    "ATP2B3": {"gene": "ATP2B3", "role": "PMCA3 calcium pump (ESSENTIAL)", "risk_if_hit": "essential_pump",
               "required_for_clean_success": False, "essential": True},
    "CTNNB1": {"gene": "CTNNB1", "role": "Wnt/beta-catenin growth", "risk_if_hit": "systemic_wnt",
               "required_for_clean_success": False, "essential": False},
    "HTR4": {"gene": "HTR4", "role": "serotonergic adrenal signal (shared tissue)",
             "risk_if_hit": "heart/gut/CNS", "required_for_clean_success": False, "essential": False},
    "MTOR_AMPK": {"gene": "MTOR/PRKAA1", "role": "survival/metabolism", "risk_if_hit": "broad",
                  "required_for_clean_success": False, "essential": False},
}
_DRIVERS = {"KCNJ5_GIRK4", "CACNA1D", "CACNA1H", "ATP1A1", "ATP2B3", "CTNNB1"}

GUARD = dict(v2.GUARD)
DISCLAIMER = dict(
    es=("Pipeline de descubrimiento APA con gates de proteccion de organos. Clasifica A-F. "
        "A (disease-modifying) exige evidencia de modificacion del adenoma; baxdrostat-like = B "
        "(supresion de aldosterona), NUNCA cura. No recomienda uso, no da dosis, no infla score. "
        "Agresivo en busqueda, conservador en conclusiones. lab_ready=False; sin GREEN."),
    en=("APA discovery pipeline with organ-protection gates. Classifies A-F. A (disease-modifying) "
        "requires adenoma-modification evidence; baxdrostat-like = B (aldosterone suppression), "
        "NEVER cure. Recommends no use, gives no dose, inflates no score. Aggressive in search, "
        "conservative in conclusions. lab_ready=False; no GREEN."),
)

# Extra mock candidates to exercise organ-protection edge cases (clearly synthetic).
MOCK_CANDIDATES = [
    {"id": "MOCK_atp1a1_essential", "name": "MOCK ATP1A1 ligand", "dev_status": "tool_compound",
     "drug_class": "Na/K-ATPase binder", "buckets": ["ATP1A1"], "is_patch": False,
     "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "NOT_APPLICABLE"}, "cardiac_calcium": "PASS",
     "essential_no_selectivity": True, "evidence": [], "latam": "LOW_LATAM_FEASIBILITY",
     "aldo_supp": False, "dmod": False, "klass_hint": "E"},
    {"id": "MOCK_cacna1d_cav12_liability", "name": "MOCK Cav1.3 binder w/ Cav1.2 liability",
     "dev_status": "tool_compound", "drug_class": "non-selective Ca blocker", "buckets": ["CACNA1D", "CACNA1C"],
     "is_patch": False, "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "NOT_APPLICABLE"},
     "cardiac_calcium": "RED", "essential_no_selectivity": False,
     "evidence": [{"id": "MOCK1", "tag": "DIRECT_ADRENAL"}], "latam": "MEDIUM_LATAM_FEASIBILITY",
     "aldo_supp": True, "dmod": False, "klass_hint": "E"},
    {"id": "MOCK_herg_toxic", "name": "MOCK hERG-toxic compound", "dev_status": "withdrawn",
     "drug_class": "tool", "buckets": ["HTR4"], "is_patch": False,
     "gates": {"hERG_QT": "RED", "CYP11B1_cortisol": "NOT_APPLICABLE"}, "cardiac_calcium": "PASS",
     "essential_no_selectivity": False, "evidence": [{"id": "MOCK2", "tag": "PATCH_ONLY"}],
     "latam": "NOT_LATAM_FEASIBLE_NOW", "aldo_supp": False, "dmod": False, "klass_hint": "E"},
    {"id": "MOCK_no_evidence", "name": "MOCK no-evidence compound", "dev_status": "tool_compound",
     "drug_class": "tool", "buckets": ["CACNA1D"], "is_patch": False,
     "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "NOT_APPLICABLE"}, "cardiac_calcium": "PASS",
     "essential_no_selectivity": False, "evidence": [], "latam": "LOW_LATAM_FEASIBILITY",
     "aldo_supp": False, "dmod": False, "klass_hint": "E"},
]

# Map v2 KB -> stricter classes/flags (honest: nothing has adenoma-modification evidence).
_V2_FLAGS = {
    "baxdrostat": {"klass_hint": "B", "aldo_supp": True, "dmod": False, "buckets": ["CYP11B2"], "cardiac_calcium": "PASS"},
    "lorundrostat": {"klass_hint": "B", "aldo_supp": True, "dmod": False, "buckets": ["CYP11B2"], "cardiac_calcium": "PASS"},
    "osilodrostat": {"klass_hint": "B", "aldo_supp": True, "dmod": False, "buckets": ["CYP11B2", "CYP11B1"], "cardiac_calcium": "PASS"},
    "metyrapone": {"klass_hint": "D", "aldo_supp": False, "dmod": False, "buckets": ["CYP11B1"], "cardiac_calcium": "PASS"},
    "abiraterone": {"klass_hint": "D", "aldo_supp": False, "dmod": False, "buckets": ["CYP11B1"], "cardiac_calcium": "PASS"},
    "macrolide_kcnj5": {"klass_hint": "E", "aldo_supp": False, "dmod": False, "buckets": ["KCNJ5_GIRK4"], "cardiac_calcium": "PASS"},
    "ccb_cav13_cacna1d": {"klass_hint": "E", "aldo_supp": True, "dmod": False, "buckets": ["CACNA1D", "CACNA1C"], "cardiac_calcium": "AMBER"},
    "ttype_ccb_cacna1h": {"klass_hint": "E", "aldo_supp": False, "dmod": False, "buckets": ["CACNA1H"], "cardiac_calcium": "AMBER"},
    "niclosamide_wnt": {"klass_hint": "E", "aldo_supp": False, "dmod": False, "buckets": ["CTNNB1"], "cardiac_calcium": "PASS"},
    "htr4_antagonist": {"klass_hint": "E", "aldo_supp": True, "dmod": False, "buckets": ["HTR4"], "cardiac_calcium": "DATA_GAP"},
    "metformin_mtor": {"klass_hint": "E", "aldo_supp": False, "dmod": False, "buckets": ["MTOR_AMPK"], "cardiac_calcium": "PASS"},
    "spironolactone": {"klass_hint": "C", "aldo_supp": False, "dmod": False, "buckets": [], "cardiac_calcium": "PASS"},
    "eplerenone": {"klass_hint": "C", "aldo_supp": False, "dmod": False, "buckets": [], "cardiac_calcium": "PASS"},
    "amiloride": {"klass_hint": "C", "aldo_supp": False, "dmod": False, "buckets": [], "cardiac_calcium": "PASS"},
}
_PATCH_IDS = {"spironolactone", "eplerenone", "amiloride"}


def _organ_matrix(gates: dict[str, Any], cardiac_calcium: str, essential_no_sel: bool,
                  buckets: list[str]) -> dict[str, str]:
    return {
        "heart_hERG_QT": gates.get("hERG_QT", "DATA_GAP"),
        "cardiac_calcium_Cav1_2": cardiac_calcium,
        "brain_BBB_CNS": gates.get("BBB", "DATA_GAP") if "BBB" in gates else "DATA_GAP",
        "kidney_potassium": gates.get("hyperkalemia", "DATA_GAP"),
        "liver_CYP_DILI": gates.get("hepatotox", "DATA_GAP"),
        "cortisol_CYP11B1": gates.get("CYP11B1_cortisol", "DATA_GAP"),
        "adrenal_selectivity": "PLAUSIBLE" if (set(buckets) & _DRIVERS or "CYP11B2" in buckets) else "DATA_GAP",
        "essential_target": "HIGH_RISK_NO_SELECTIVITY" if essential_no_sel else "OK",
    }


def _classify(c: dict[str, Any]) -> str:
    o = c["organ_matrix"]
    if o["cortisol_CYP11B1"] == "RED" or o["heart_hERG_QT"] == "RED" \
            or o["essential_target"] == "HIGH_RISK_NO_SELECTIVITY":
        return "D_TOXIC_UNSAFE"
    if c["is_patch"]:
        return "C_PATCH_SYMPTOMATIC_ONLY"
    if c["klass_hint"] in ("A", "B") and (o["heart_hERG_QT"] == "DATA_GAP" or o["cortisol_CYP11B1"] == "DATA_GAP"):
        return "F_FAILED_MISSING_SAFETY_GATE"
    if c["dmod"] and c["evidence"]:
        return "A_DISEASE_MODIFYING_PLAUSIBLE"
    if c["klass_hint"] == "B" and c["aldo_supp"]:
        return "B_ALDOSTERONE_SUPPRESSION_STRONG"
    return "E_INTERESTING_INSUFFICIENT_EVIDENCE"


def _cure_plausibility(c: dict[str, Any]) -> dict[str, int]:
    o = c["organ_matrix"]
    sub = {
        "TARGET_ATTACK": 20 if (set(c["buckets"]) & _DRIVERS or "CYP11B2" in c["buckets"]) else 0,
        "APA_SELECTIVITY": 15 if o["adrenal_selectivity"] == "PLAUSIBLE" else 0,
        "ALDOSTERONE_SUPPRESSION": 15 if c["aldo_supp"] else 0,
        "ORGAN_PROTECTION": 0, "WETLAB_FEASIBILITY": 10 if c["evidence"] else 0,
        "CLINICAL_TRANSLATION": 10 if c["dev_status"].startswith(("approved", "investigational")) else 0,
        "LATAM": {"HIGH_LATAM_FEASIBILITY": 10, "MEDIUM_LATAM_FEASIBILITY": 5}.get(c["latam"], 0),
        "CYP11B2_SELECTIVITY": 15 if o["cortisol_CYP11B1"] in ("DESIGNED_SELECTIVE", "NOT_APPLICABLE") else 0,
    }
    prot = 0
    for k in ("heart_hERG_QT", "cardiac_calcium_Cav1_2", "kidney_potassium", "liver_CYP_DILI"):
        v = o[k]
        prot += 5 if v in ("PASS", "OK") else (-10 if v == "RED" else 0)
    sub["ORGAN_PROTECTION"] = prot
    toxicity = sum(10 for k in o if o[k] == "RED")
    patch_pen = 40 if c["is_patch"] else 0
    missing_pen = sum(8 for k in ("heart_hERG_QT", "cortisol_CYP11B1") if o[k] == "DATA_GAP")
    total = sum(sub.values()) - toxicity - patch_pen - missing_pen
    if c["organ_matrix"]["cortisol_CYP11B1"] == "RED" or c["organ_matrix"]["heart_hERG_QT"] == "RED":
        total = 0
    sub["TOXICITY_PENALTY"] = -toxicity
    sub["PATCH_PENALTY"] = -patch_pen
    sub["MISSING_DATA_PENALTY"] = -missing_pen
    sub["CURE_PLAUSIBILITY_SCORE"] = max(0, min(100, total))
    return sub


def build_candidates() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    entries = []
    for kb in v2.KB:
        f = _V2_FLAGS.get(kb["id"])
        if not f:
            continue
        entries.append({
            "id": kb["id"], "name": kb["name"], "dev_status": kb["dev_status"],
            "drug_class": kb["drug_class"], "gates": kb["gates"], "is_patch": kb["id"] in _PATCH_IDS,
            "buckets": f["buckets"], "cardiac_calcium": f["cardiac_calcium"],
            "essential_no_selectivity": False, "klass_hint": f["klass_hint"],
            "aldo_supp": f["aldo_supp"], "dmod": f["dmod"],
            "evidence": [{"source": "curated", "tag": kb["evidence_level"]}], "latam": kb["latam"],
        })
    for m in MOCK_CANDIDATES:
        entries.append({
            "id": m["id"], "name": m["name"], "dev_status": m["dev_status"], "drug_class": m["drug_class"],
            "gates": m["gates"], "is_patch": m["is_patch"], "buckets": m["buckets"],
            "cardiac_calcium": m["cardiac_calcium"], "essential_no_selectivity": m["essential_no_selectivity"],
            "klass_hint": m["klass_hint"], "aldo_supp": m["aldo_supp"], "dmod": m["dmod"],
            "evidence": m["evidence"], "latam": m["latam"],
        })
    for e in entries:
        e["organ_matrix"] = _organ_matrix(e["gates"], e["cardiac_calcium"],
                                          e["essential_no_selectivity"], e["buckets"])
        e["classification"] = _classify(e)
        e["scores"] = _cure_plausibility(e)
        e["cure_plausibility_score"] = e["scores"]["CURE_PLAUSIBILITY_SCORE"]
        e["lab_ready"] = False
        e["clinical_recommendation"] = False
        e["requires_expert_review"] = True
        e.pop("gates", None)
    order = {"A_DISEASE_MODIFYING_PLAUSIBLE": 0, "B_ALDOSTERONE_SUPPRESSION_STRONG": 1,
             "E_INTERESTING_INSUFFICIENT_EVIDENCE": 2, "F_FAILED_MISSING_SAFETY_GATE": 3,
             "C_PATCH_SYMPTOMATIC_ONLY": 4, "D_TOXIC_UNSAFE": 5}
    rows = sorted(entries, key=lambda r: (order.get(r["classification"], 9),
                                          -r["cure_plausibility_score"], r["name"]))
    return rows


def _run_status(targets: dict[str, Any], online: bool) -> dict[str, Any]:
    if not online:
        return {"run_status": "DEGRADED_SAFETY_GATES",
                "reason": "Offline: curated base only; hERG/CYP11B1/CYP11B2 not online-resolved.",
                "criteria": {}}
    resolved = {b for b, v_ in targets.items() if v_.get("state") == "OK"}
    rate_limited = any(v_.get("state") == "RATE_LIMITED" for v_ in targets.values())
    crit = {"KCNH2_hERG": "KCNH2_hERG" in resolved, "CYP11B1": "CYP11B1" in resolved,
            "CYP11B2": "CYP11B2" in resolved,
            "drivers>=2_or_1+CYP11B2": (len(resolved & _DRIVERS) >= 2)
            or (len(resolved & _DRIVERS) >= 1 and "CYP11B2" in resolved)}
    if all(crit.values()):
        return {"run_status": "CLEAN_SUCCESS", "reason": "All critical gates/targets resolved.", "criteria": crit}
    if rate_limited:
        return {"run_status": "DEGRADED_RATE_LIMITED",
                "reason": f"Rate-limited; unresolved: {[k for k, v_ in crit.items() if not v_]}.", "criteria": crit}
    return {"run_status": "DEGRADED_SAFETY_GATES",
            "reason": f"Unresolved critical gates: {[k for k, v_ in crit.items() if not v_]}.", "criteria": crit}


def build_gpu_jobs(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Prepare (never execute) docking/MD jobs for top non-toxic candidates."""
    jobs = []
    for c in candidates:
        if c["classification"] in ("D_TOXIC_UNSAFE", "C_PATCH_SYMPTOMATIC_ONLY"):
            continue
        if "CYP11B2" in c["buckets"]:
            jobs.append({"candidate_id": c["id"], "comparison": "CYP11B2_vs_CYP11B1_docking",
                         "structure_source": "AlphaFold/experimental (external)", "priority": "high",
                         "safety_question": "selectivity over cortisol synthase", "status": "PREPARED_NOT_RUN"})
        if "CACNA1D" in c["buckets"]:
            jobs.append({"candidate_id": c["id"], "comparison": "Cav1.3_vs_Cav1.2_docking",
                         "structure_source": "external", "priority": "medium",
                         "safety_question": "cardiac Cav1.2 liability", "status": "PREPARED_NOT_RUN"})
    return jobs


def build_summary(online: bool = False, only_bucket: str | None = None) -> dict[str, Any]:
    candidates = build_candidates()
    targets = v2.resolve_targets(online=online, only_bucket=only_bucket) if online or only_bucket \
        else {b: {"state": "NOT_QUERIED", "target_chembl_ids": []} for b in v2.TARGET_QUERY_MAP}
    run = _run_status(targets, online)
    by_class: dict[str, int] = {}
    for c in candidates:
        by_class[c["classification"]] = by_class.get(c["classification"], 0) + 1
    a_count = by_class.get("A_DISEASE_MODIFYING_PLAUSIBLE", 0)
    verdict = ("DISEASE_MODIFYING_CANDIDATE_PRESENT" if a_count > 0
               else "NO_DISEASE_MODIFYING_CANDIDATE_FOUND")
    return {
        "module": "apa_drug_discovery_pipeline",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD), "target_map": TARGET_MAP,
        "run_status": run["run_status"], "run_reason": run["reason"],
        "clean_success_criteria": run["criteria"],
        "scientific_verdict": verdict,
        "targets_resolution": targets,
        "candidates": candidates, "counts_by_class": by_class,
        "gpu_jobs_prepared": build_gpu_jobs(candidates),
        "audit_ledger": {
            "candidates": len(candidates),
            "by_class": by_class,
            "targets_resolved": [b for b, v_ in targets.items() if v_.get("state") == "OK"],
            "targets_failed": {b: v_["state"] for b, v_ in targets.items()
                               if v_.get("state") not in ("OK", "OK_CACHED")},
        },
        "online": bool(online), "green_allowed": False, "lab_ready_allowed": False,
        "conclusion": L(
            "Conclusion conservadora: 0 candidatos A (disease-modifying con evidencia de modificar "
            "el adenoma). Los CYP11B2-selectivos (baxdrostat/lorundrostat) son B (supresion de "
            "aldosterona), no cura, y NO accesibles en LATAM. Genericos mecanisticos = E. MRA = parche. "
            "Veredicto: NO hay candidato disease-modifying; primer experimento racional = H295R/HAC15 "
            "con medicion de aldosterona + comparacion CYP11B2/CYP11B1.",
            "Conservative conclusion: 0 class-A candidates (disease-modifying with adenoma-modification "
            "evidence). CYP11B2-selective (baxdrostat/lorundrostat) are B (aldosterone suppression), not "
            "a cure, and NOT LATAM-accessible. Mechanistic generics = E. MRAs = patch. Verdict: NO "
            "disease-modifying candidate; first rational experiment = H295R/HAC15 with aldosterone "
            "readout + CYP11B2/CYP11B1 comparison."),
    }


def _write_csv(candidates: list[dict[str, Any]]) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    cols = ["cure_plausibility_score", "id", "name", "classification", "dev_status",
            "heart_hERG_QT", "cardiac_calcium_Cav1_2", "cortisol_CYP11B1", "essential_target",
            "adrenal_selectivity", "latam"]
    with (REPORTS / "apa_drug_discovery_candidates.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in candidates:
            o = r["organ_matrix"]
            w.writerow([r["cure_plausibility_score"], r["id"], r["name"], r["classification"],
                        r["dev_status"], o["heart_hERG_QT"], o["cardiac_calcium_Cav1_2"],
                        o["cortisol_CYP11B1"], o["essential_target"], o["adrenal_selectivity"], r["latam"]])


def build_executive_md(summary: dict[str, Any]) -> str:
    c = summary["candidates"]
    nonpatch = [r for r in c if r["classification"] in
                ("A_DISEASE_MODIFYING_PLAUSIBLE", "B_ALDOSTERONE_SUPPRESSION_STRONG")]
    toxic = [r for r in c if r["classification"] == "D_TOXIC_UNSAFE"]
    out = [L("# APA DRUG DISCOVERY — reporte ejecutivo", "# APA DRUG DISCOVERY — executive report"), "",
           f"> {summary['disclaimer']}", "",
           f"**run_status:** {summary['run_status']} — {summary['run_reason']}",
           f"**scientific_verdict:** {summary['scientific_verdict']}", "",
           f"**{L('Conclusion', 'Conclusion')}:** {summary['conclusion']}", "",
           f"**counts_by_class:** {json.dumps(summary['counts_by_class'])}", "",
           L("## Top supresores de aldosterona (B) / no-parche",
             "## Top aldosterone suppressors (B) / non-patch"), "",
           "| score | name | class | CYP11B1 | hERG | LATAM |", "|---:|---|---|---|---|---|"]
    for r in nonpatch[:10]:
        o = r["organ_matrix"]
        out.append(f"| {r['cure_plausibility_score']} | {r['name']} | {r['classification']} | "
                   f"{o['cortisol_CYP11B1']} | {o['heart_hERG_QT']} | {r['latam']} |")
    out += ["", L("## Descartados por toxicidad (D)", "## Discarded as toxic (D)"), "",
            ", ".join(r["name"] for r in toxic) or "—",
            "", L("## Primer experimento wet-lab racional", "## First rational wet-lab experiment"), "",
            L("H295R/HAC15: medir aldosterona + CYP11B2 mRNA/proteina, comparar vs CYP11B1/cortisol, "
              "viabilidad; relevancia por mutacion si es posible. SIN dosis humana.",
              "H295R/HAC15: measure aldosterone + CYP11B2 mRNA/protein, compare vs CYP11B1/cortisol, "
              "viability; mutation relevance if possible. NO human dose.")]
    return "\n".join(out)


def build_html(summary: dict[str, Any]) -> str:
    rows = "".join(
        f"<tr><td>{r['cure_plausibility_score']}</td><td>{html.escape(r['name'])}</td>"
        f"<td>{html.escape(r['classification'])}</td>"
        f"<td>{html.escape(r['organ_matrix']['cortisol_CYP11B1'])}</td>"
        f"<td>{html.escape(r['organ_matrix']['heart_hERG_QT'])}</td>"
        f"<td>{html.escape(r['organ_matrix']['cardiac_calcium_Cav1_2'])}</td>"
        f"<td>{html.escape(r['organ_matrix']['essential_target'])}</td>"
        f"<td>{html.escape(r['latam'])}</td></tr>" for r in summary["candidates"])
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>APA Drug Discovery</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "table{border-collapse:collapse;margin:12px 0;width:100%}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}</style>"
        "</head><body><h1>APA Drug Discovery — organ-protection gated (no cure)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        f"<p><b>run_status:</b> {html.escape(summary['run_status'])} | "
        f"<b>verdict:</b> {html.escape(summary['scientific_verdict'])}</p>"
        f"<div class='note'>{html.escape(summary['conclusion'])}</div>"
        "<table><tr><th>score</th><th>name</th><th>class</th><th>CYP11B1</th><th>hERG</th>"
        "<th>Cav1.2</th><th>essential</th><th>LATAM</th></tr>" + rows + "</table></body></html>")


def write_reports(online: bool = False, only_bucket: str | None = None,
                  prepare_gpu: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online, only_bucket=only_bucket)
    REPORTS.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    (REPORTS / "apa_drug_discovery_candidates.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (REPORTS / "apa_drug_discovery_audit_ledger.json").write_text(
        json.dumps(summary["audit_ledger"], indent=2, ensure_ascii=False), encoding="utf-8")
    (REPORTS / "apa_drug_discovery_report.html").write_text(build_html(summary), encoding="utf-8")
    EXEC_MD.write_text(build_executive_md(summary), encoding="utf-8")
    _write_csv(summary["candidates"])
    if prepare_gpu:
        GPU_MANIFEST.write_text(json.dumps(summary["gpu_jobs_prepared"], indent=2), encoding="utf-8")
    return {"reports_dir": str(REPORTS), "run_status": summary["run_status"],
            "scientific_verdict": summary["scientific_verdict"], "counts_by_class": summary["counts_by_class"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    mode = "offline"
    bucket = None
    for a in args:
        if a.startswith("--mode"):
            mode = a.split("=", 1)[1] if "=" in a else (args[args.index(a) + 1] if args.index(a) + 1 < len(args) else "offline")
        if a.startswith("--bucket"):
            bucket = a.split("=", 1)[1] if "=" in a else (args[args.index(a) + 1] if args.index(a) + 1 < len(args) else None)
    online = mode == "online-gentle"
    prepare_gpu = mode == "prepare-gpu-jobs"
    out = write_reports(online=online, only_bucket=bucket if online else None, prepare_gpu=prepare_gpu)
    print(f"[apa-discovery] mode={mode} run_status={out['run_status']} verdict={out['scientific_verdict']}")
    print(f"[apa-discovery] counts_by_class={out['counts_by_class']} reports={out['reports_dir']}")
    print("[apa-discovery] honest: A requires adenoma-modification evidence; baxdrostat=B not cure; "
          "no GREEN; lab_ready=False; GPU jobs prepared not run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
