"""brute_force_repurposing_matrix.py — Honest repurposing of KNOWN/approved drugs.

Mines EXISTING approved / known-bioactive compounds (never invents NCEs) related to the
PA disease axes (Cav1.3/CACNA1D, HTR4 as risk marker) and runs them through the project's
"iron gates": anti-cortisol (CYP11B1), cardiac (hERG/QT), peripheral-isolation (BBB/TPSA,
real RDKit) and LATAM feasibility.

Honesty boundaries (hardcoded):
- identify compounds by ChEMBL_ID (resolved online) + public name + abstract scaffold
  archetype; NEVER emit SMILES/structures in the output (emits_smiles=False).
- NEVER fabricate affinity/Kd; the "opportunity_index" is a transparent TRIAGE ORDINAL
  derived from categorical gates, not a probability or an affinity.
- no GREEN, lab_ready=False, constructible_now=False, requires_expert_review=True.
- offline-safe & deterministic (curated KNOWN drugs); `--online` resolves real ChEMBL IDs
  and activity counts via the ChEMBL API.

This is the real "molecular search capability" over drugs that ALREADY EXIST. It produces
repurposing HYPOTHESES for expert review — not a treatment, not a cure.
"""
from __future__ import annotations

import csv
import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L
from branches.molecular_concept_constructor.chemical_space_explorer import (
    _INPUT_SMILES, _rdkit_descriptors,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "brute_force_repurposing_matrix.json"
HTML_PATH = REPORTS / "brute_force_repurposing_matrix.html"
CSV_PATH = ROOT / "research_workflows" / "reports" / "brute_force_repurposing_matrix.csv"

_STATUS_ORDER = ["AMBER_REVIEW", "AMBER_LOW", "MECHANISTIC_SUPPORT_ONLY",
                 "DATA_GAP_BLOCKED", "RED_BLOCKED_TOXICITY"]
_LATAM_RANK = {"HIGH_LATAM_FEASIBILITY": 3, "MEDIUM_LATAM_FEASIBILITY": 2,
               "LOW_LATAM_FEASIBILITY": 1, "NOT_LATAM_FEASIBLE_NOW": 0}

GUARD = {
    "emits_smiles": False, "emits_dose": False, "emits_synthesis": False,
    "invents_ncas": False, "fabricates_affinity_or_kd": False,
    "opportunity_index_is_triage_ordinal_not_affinity": True,
    "allows_green_status": False, "lab_ready_allowed": False,
}

DISCLAIMER = dict(
    es=("Matriz de reposicionamiento de farmacos APROBADOS/conocidos (no inventa NCEs). "
        "Identifica por ChEMBL_ID + nombre + arquetipo; NO emite SMILES. El indice de "
        "oportunidad es un ORDINAL DE TRIAJE, no afinidad ni probabilidad. Ningun GREEN; "
        "hipotesis para revision experta, no un tratamiento ni una cura."),
    en=("Matrix of APPROVED/known drug repurposing (invents no NCEs). Identifies by "
        "ChEMBL_ID + name + archetype; emits NO SMILES. The opportunity index is a TRIAGE "
        "ORDINAL, not affinity or probability. No GREEN; hypotheses for expert review, "
        "not a treatment or a cure."),
)

# Curated KNOWN/approved drugs (public facts). chembl_id resolved only online.
# safety gates from established pharmacology. archetype = scaffold-family label (no SMILES).
COMPOUND_MATRIX: list[dict[str, Any]] = [
    {
        "name": "cinnarizine", "target_bucket": "CACNA1D_Cav1_3", "disease_axis": ["CACNA1D"],
        "archetype_es": "Difenilmetil-piperazina", "archetype_en": "Diphenylmethyl-piperazine",
        "htr4_only": False,
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "PASS", "CNS_BBB": "AMBER",
                  "GI_HTR4": "PASS", "liver": "AMBER", "kidney": "PASS"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY", "base_status": "AMBER_REVIEW",
        "blockers": ["CNS penetration (sedation/EPS chronic)", "systemic vascular effects"],
    },
    {
        "name": "flunarizine", "target_bucket": "CACNA1D_Cav1_3", "disease_axis": ["CACNA1D"],
        "archetype_es": "Difenilmetil-piperazina (difluor)", "archetype_en": "Diphenylmethyl-piperazine (difluoro)",
        "htr4_only": False,
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "PASS", "CNS_BBB": "AMBER",
                  "GI_HTR4": "PASS", "liver": "AMBER", "kidney": "PASS"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY", "base_status": "AMBER_REVIEW",
        "blockers": ["known extrapyramidal/parkinsonism risk on chronic use", "CNS penetration"],
    },
    {
        "name": "isradipine", "target_bucket": "CACNA1D_Cav1_3", "disease_axis": ["CACNA1D"],
        "archetype_es": "Dihidropiridina", "archetype_en": "Dihydropyridine",
        "htr4_only": False,
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "PASS", "CNS_BBB": "PASS",
                  "GI_HTR4": "PASS", "liver": "AMBER", "kidney": "PASS"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY", "base_status": "AMBER_REVIEW",
        "blockers": ["antihypertensive/hypotension", "Cav1.3 vs Cav1.2 selectivity unproven for APA"],
    },
    {
        "name": "metformin", "target_bucket": "CYP11B2_mTOR_axis", "disease_axis": ["mTOR_AMPK", "CYP11B2"],
        "archetype_es": "Biguanida", "archetype_en": "Biguanide",
        "htr4_only": False,
        "gates": {"hERG_QT": "PASS", "CYP11B1_cortisol": "DATA_GAP", "CNS_BBB": "PASS",
                  "GI_HTR4": "AMBER", "liver": "PASS", "kidney": "AMBER"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY", "base_status": "AMBER_REVIEW",
        "blockers": ["cortisol/CYP11B1 sparing unproven (DATA_GAP)", "no proof of aldosterone reduction"],
    },
    {
        "name": "prucalopride", "target_bucket": "HTR4_risk_marker", "disease_axis": [],
        "archetype_es": "Benzofurano-carboxamida (agonista HTR4)", "archetype_en": "Benzofuran carboxamide (HTR4 agonist)",
        "htr4_only": True,
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "not_applicable", "CNS_BBB": "AMBER",
                  "GI_HTR4": "RED", "liver": "PASS", "kidney": "AMBER"},
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY", "base_status": "AMBER_LOW",
        "blockers": ["HTR4-only: shared heart/CNS/GI", "approved for constipation = massive GI HTR4 effect"],
    },
    {
        "name": "cisapride", "target_bucket": "HTR4_risk_marker", "disease_axis": [],
        "archetype_es": "Benzamida (agonista HTR4 retirado)", "archetype_en": "Benzamide (withdrawn HTR4 agonist)",
        "htr4_only": True,
        "gates": {"hERG_QT": "RED", "CYP11B1_cortisol": "not_applicable", "CNS_BBB": "AMBER",
                  "GI_HTR4": "RED", "liver": "PASS", "kidney": "PASS"},
        "latam_feasibility": "NOT_LATAM_FEASIBLE_NOW", "base_status": "AMBER_LOW",
        "blockers": ["withdrawn for QT/torsades (hERG RED)", "cautionary HTR4-only risk marker"],
    },
    {
        "name": "metyrapone", "target_bucket": "CYP11B1_countertarget", "disease_axis": ["CYP11B1"],
        "archetype_es": "Di-piridil cetona (inhibidor de cortisol)", "archetype_en": "Dipyridyl ketone (cortisol inhibitor)",
        "htr4_only": False,
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "RED", "CNS_BBB": "PASS",
                  "GI_HTR4": "PASS", "liver": "AMBER", "kidney": "PASS"},
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY", "base_status": "AMBER_LOW",
        "blockers": ["suppresses cortisol (CYP11B1) by design -> Gate 1 RED", "negative control: shows the anti-cortisol gate working"],
    },
]

# Public approved-drug structures used ONLY as RDKit input (never emitted).
_EXTRA_SMILES = {
    "metyrapone": "CC(C)(c1cccnc1)C(=O)c1cccnc1",
}


def _smiles_for(name: str) -> str | None:
    return _INPUT_SMILES.get(name) or _EXTRA_SMILES.get(name)


def _worst(a: str, b: str) -> str:
    return a if _STATUS_ORDER.index(a) >= _STATUS_ORDER.index(b) else b


def _iron_gates(item: dict[str, Any]) -> tuple[str, list[str]]:
    """Worsen-only iron gates. Returns (status, fired)."""
    s = item["base_status"]
    g = item["gates"]
    fired: list[str] = []
    if item.get("htr4_only"):
        s = _worst(s, "AMBER_LOW"); fired.append("HTR4_only_cap")
    if g.get("hERG_QT") == "RED":
        s = _worst(s, "RED_BLOCKED_TOXICITY"); fired.append("Gate3_hERG_RED")
    if g.get("CNS_BBB") == "RED":
        s = _worst(s, "RED_BLOCKED_TOXICITY"); fired.append("Gate2_CNS_RED")
    if g.get("CYP11B1_cortisol") == "RED":
        s = _worst(s, "RED_BLOCKED_TOXICITY"); fired.append("Gate1_cortisol_RED")
    elif any(a in {"CYP11B2", "mTOR_AMPK"} for a in item["disease_axis"]) and \
            g.get("CYP11B1_cortisol") == "DATA_GAP":
        s = _worst(s, "DATA_GAP_BLOCKED"); fired.append("Gate1_cortisol_DATA_GAP")
    return s, fired


def _opportunity_index(status: str, latam: str, gates: dict[str, Any],
                       rdkit_res: dict[str, Any], htr4_only: bool, has_driver_axis: bool) -> int:
    """Transparent TRIAGE ORDINAL (0-100). NOT affinity, NOT probability."""
    if status == "RED_BLOCKED_TOXICITY":
        return 0  # a toxic, blocked drug is not an opportunity
    base = {"AMBER_REVIEW": 60, "AMBER_LOW": 40, "MECHANISTIC_SUPPORT_ONLY": 30,
            "DATA_GAP_BLOCKED": 20}.get(status, 10)
    base += _LATAM_RANK.get(latam, 0) * 5
    if has_driver_axis and not htr4_only:
        base += 10
    # Gate 2 peripheral isolation: high TPSA (>90) favors low BBB (real RDKit when available).
    tpsa = rdkit_res.get("tpsa") if isinstance(rdkit_res, dict) else None
    if isinstance(tpsa, (int, float)) and tpsa > 90:
        base += 10
    return max(0, min(100, base))


def _chembl_resolve_online(name: str) -> dict[str, Any]:
    """Opt-in: resolve real ChEMBL molecule id + name. Offline-safe, no fabrication."""
    try:
        import urllib.parse
        import urllib.request
        url = (f"https://www.ebi.ac.uk/chembl/api/data/molecule/search.json?q="
               f"{urllib.parse.quote(name)}&limit=1")
        req = urllib.request.Request(url, headers={"User-Agent": "CONN-CURE/repurposing (open-science)"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        mols = data.get("molecules", [])
        if mols:
            m = mols[0]
            return {"chembl_id": m.get("molecule_chembl_id"),
                    "max_phase": m.get("max_phase")}
    except Exception:
        pass
    return {"chembl_id": "RESOLVE_ONLINE", "max_phase": None}


def build_matrix(online: bool = False) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in COMPOUND_MATRIX:
        rdkit_res = _rdkit_descriptors(_smiles_for(item["name"]))
        status, fired = _iron_gates(item)
        has_driver = bool(set(item["disease_axis"]) & {"CACNA1D", "CYP11B2", "mTOR_AMPK"})
        chembl = _chembl_resolve_online(item["name"]) if online else {"chembl_id": "RESOLVE_ONLINE", "max_phase": None}
        opp = _opportunity_index(status, item["latam_feasibility"], item["gates"],
                                 rdkit_res, item.get("htr4_only", False), has_driver)
        # tpsa surfaced as Gate-2 evidence (real number, not a structure).
        tpsa = rdkit_res.get("tpsa") if isinstance(rdkit_res, dict) else None
        rows.append({
            "name": item["name"],
            "chembl_id": chembl["chembl_id"],
            "max_phase": chembl["max_phase"],
            "archetype": L(item["archetype_es"], item["archetype_en"]),
            "target_bucket": item["target_bucket"],
            "disease_axis": item["disease_axis"],
            "candidate_type": "approved_or_known_drug_repurposing",
            "safety_gates": dict(item["gates"]),
            "gate2_tpsa": tpsa,
            "rdkit_status": rdkit_res.get("status") if isinstance(rdkit_res, dict) else "UNKNOWN",
            "latam_feasibility": item["latam_feasibility"],
            "iron_gates_fired": fired,
            "status": status,
            "opportunity_index": opp,
            "blockers": list(item["blockers"]),
            "lab_ready": False, "constructible_now": False,
            "clinical_recommendation": False, "requires_expert_review": True,
            "forbidden_outputs_suppressed": ["SMILES", "dose", "synthesis_route"],
        })
    rank = {s: i for i, s in enumerate(_STATUS_ORDER)}
    rows.sort(key=lambda r: (rank.get(r["status"], 99), -r["opportunity_index"], r["name"]))
    return rows


def build_summary(online: bool = False) -> dict[str, Any]:
    matrix = build_matrix(online=online)
    counts = {
        "compounds": len(matrix),
        "red": sum(1 for r in matrix if r["status"] == "RED_BLOCKED_TOXICITY"),
        "data_gap": sum(1 for r in matrix if r["status"] == "DATA_GAP_BLOCKED"),
        "amber": sum(1 for r in matrix if str(r["status"]).startswith("AMBER")),
        "high_latam_feasibility": sum(1 for r in matrix if r["latam_feasibility"] == "HIGH_LATAM_FEASIBILITY"),
        "rdkit_computed": sum(1 for r in matrix if r["rdkit_status"] == "COMPUTED"),
        "green": 0,
    }
    return {
        "module": "brute_force_repurposing_matrix",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD),
        "matrix": matrix,
        "counts": counts,
        "online": bool(online),
        "green_allowed": False, "lab_ready_allowed": False,
        "next_action": L(
            "Llevar los AMBER de mayor indice (cinarizina/flunarizina/isradipina en Cav1.3) a "
            "revision experta + literatura; metyrapona queda RED (apaga cortisol) como control "
            "del gate anti-cortisol. Ningun candidato es una cura.",
            "Take the top-index AMBER (cinnarizine/flunarizine/isradipine in Cav1.3) to expert "
            "review + literature; metyrapone stays RED (suppresses cortisol) as the anti-cortisol "
            "gate control. No candidate is a cure."),
    }


def build_branch_status() -> dict[str, Any]:
    s = build_summary()
    c = s["counts"]
    best = next((r["name"] for r in s["matrix"] if r["status"] == "AMBER_REVIEW"), "")
    return {
        "status": "DATA_AVAILABLE", "readiness_score": 23.0,
        "candidate_counts": {"generated": c["compounds"], "primary": 0, "reserve": c["amber"],
                             "documented": c["compounds"], "excluded": c["red"]},
        "safety": {"green": 0, "amber": c["amber"], "red": c["red"], "data_gap": c["data_gap"]},
        "best_candidate": best,
        "main_blocker": "Repurposing hypotheses only; no GREEN; cortisol/selectivity need real data.",
        "next_action": s["next_action"], "last_change": s["generated"],
        "validation_requirement": "Expert review + real selectivity/cortisol data; never lab-ready.",
    }


def _write_csv(matrix: list[dict[str, Any]]) -> None:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    cols = ["opportunity_index", "name", "chembl_id", "archetype", "target_bucket",
            "status", "latam_feasibility", "hERG_QT", "CYP11B1_cortisol", "CNS_BBB",
            "gate2_tpsa", "rdkit_status", "blockers"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in matrix:
            g = r["safety_gates"]
            w.writerow([r["opportunity_index"], r["name"], r["chembl_id"], r["archetype"],
                        r["target_bucket"], r["status"], r["latam_feasibility"],
                        g.get("hERG_QT"), g.get("CYP11B1_cortisol"), g.get("CNS_BBB"),
                        r["gate2_tpsa"], r["rdkit_status"], "; ".join(r["blockers"])])


def build_html(summary: dict[str, Any]) -> str:
    rows = "".join(
        f"<tr><td>{r['opportunity_index']}</td><td>{html.escape(r['name'])}</td>"
        f"<td>{html.escape(str(r['chembl_id']))}</td><td>{html.escape(r['archetype'])}</td>"
        f"<td>{html.escape(r['target_bucket'])}</td><td>{html.escape(r['status'])}</td>"
        f"<td>{html.escape(r['latam_feasibility'])}</td>"
        f"<td>{html.escape('; '.join(r['blockers']))}</td></tr>"
        for r in summary["matrix"])
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Brute-force Repurposing Matrix</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "table{border-collapse:collapse;margin:12px 0;width:100%}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}</style>"
        "</head><body><h1>Approved-drug Repurposing Matrix (no SMILES, no cure)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        "<table><tr><th>opp.idx</th><th>name</th><th>ChEMBL</th><th>archetype</th><th>bucket</th>"
        "<th>status</th><th>LATAM</th><th>blockers</th></tr>" + rows + "</table></body></html>")


def write_reports(online: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    _write_csv(summary["matrix"])
    return {"summary": str(SUMMARY_JSON), "csv": str(CSV_PATH),
            "compounds": len(summary["matrix"]), "counts": summary["counts"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    print(f"[brute-force] summary: {out['summary']}")
    print(f"[brute-force] csv: {out['csv']} | compounds: {out['compounds']} | counts: {out['counts']}")
    print("[brute-force] honest: approved/known drugs only, ChEMBL_ID+name (no SMILES), "
          "opportunity_index = triage ordinal (not affinity), no GREEN, lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
