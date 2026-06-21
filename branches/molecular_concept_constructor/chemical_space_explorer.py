"""chemical_space_explorer.py — Honest cheminformatics triage (RDKit, no docking).

What this module IS:
  - A real RDKit-powered triage of KNOWN / approved compounds tied to the PA routes
    (16-22). It computes real descriptors (MolWt, TPSA, cLogP, HBD/HBA, rotatable
    bonds, Lipinski, PAINS) and a transparent BBB-risk heuristic, then runs the
    safety gates and assigns a categorical LATAM-feasibility label.

What this module is NOT (and why):
  - It does NOT brute-force ZINC/Enamine "billions" — none are downloaded
    (source_status=NOT_CONFIGURED).
  - It does NOT dock — smina/vina/gnina are not installed (docking_status=TOOL_MISSING).
  - Docking cannot give tissue selectivity anyway: HTR4 is the SAME receptor in
    adrenal and heart, so binding a structure says nothing about where a molecule goes.
  - It does NOT invent New Chemical Entities (that is the most expensive, least
    LATAM-feasible path). It triages KNOWN/approved compounds only.

Honesty boundaries (hardcoded): no GREEN ever; no SMILES/dose/synthesis in OUTPUT
(public approved-drug structures are used only as RDKit INPUT and are never emitted);
no fabricated docking Kd; immunogenicity N/A for small molecules; missing tools are
NOT_INSTALLED, missing sources are NOT_CONFIGURED/DATA_GAP. lab_ready=False always.
"""
from __future__ import annotations

import html
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "chemical_space_explorer.json"
HTML_PATH = REPORTS / "chemical_space_explorer.html"

FORBIDDEN_OUTPUTS = ["SMILES_FOR_SYNTHESIS", "DOSE", "SYNTHESIS_ROUTE",
                     "PAYLOAD_RECIPE", "ADMINISTRATION_PROTOCOL"]

_STATUS_ORDER = ["AMBER_REVIEW", "AMBER_LOW", "MECHANISTIC_SUPPORT_ONLY",
                 "DATA_GAP_BLOCKED", "RED_BLOCKED_TOXICITY"]

GUARD = {
    "emits_smiles": False, "emits_dose": False, "emits_synthesis": False,
    "brute_forces_billions": False, "docks_without_tool": False,
    "invents_new_chemical_entities": False, "allows_green_status": False,
    "predicts_kd_from_docking": False, "lab_ready_allowed": False,
}

DISCLAIMER = dict(
    es=("Triaje quimioinformatico (RDKit) de compuestos CONOCIDOS/aprobados de las rutas. "
        "No dockea (sin smina), no minа billones (sin ZINC/Enamine), no inventa moleculas, "
        "no emite SMILES/dosis. Ningun GREEN. lab_ready=False."),
    en=("Cheminformatics triage (RDKit) of KNOWN/approved compounds for the routes. It does "
        "not dock (no smina), does not brute-force billions (no ZINC/Enamine), invents no "
        "molecules, emits no SMILES/dose. No GREEN. lab_ready=False."),
)

# Public approved-drug structures used ONLY as RDKit input. Never emitted in the report.
# (None = no reliable public structure embedded -> descriptors DATA_GAP, candidate still listed.)
_INPUT_SMILES = {
    "metformin": "CN(C)C(=N)N=C(N)N",
    "cinnarizine": "C(/C=C/c1ccccc1)N1CCN(CC1)C(c1ccccc1)c1ccccc1",
    "niclosamide": "Oc1ccc(Cl)cc1C(=O)Nc1ccc([N+](=O)[O-])cc1Cl",
    "clarithromycin": None,   # large macrolide; structure omitted (DATA_GAP)
    "cisapride": None,        # HTR4 agonist risk-marker; structure omitted
    "prucalopride": None,     # HTR4 agonist risk-marker; structure omitted
}

# Curated KNOWN/approved compounds tied to the routes. base_status before gates.
COMPOUND_LIBRARY: list[dict[str, Any]] = [
    {
        "candidate_id": "cinnarizine_cav13",
        "name": "cinnarizine", "route": "21", "candidate_type": "approved_drug",
        "drug_class_es": "Calcioantagonista (Cav1.3)", "drug_class_en": "Calcium-channel modulator (Cav1.3)",
        "target_logic": {"HTR4": "not_applicable", "disease_axis": ["CACNA1D"], "multi_factor_specificity": True},
        "safety_gates": {"hERG_QT": "AMBER", "CNS_BBB": "AMBER", "GI_HTR4": "PASS",
                         "CYP11B1_cortisol": "PASS", "normal_adrenal": "PASS", "liver": "AMBER", "kidney": "PASS"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY", "base_status": "AMBER_REVIEW",
        "literature_status": "SUPPORTS",
        "blockers": ["CNS penetration (sedation/EPS on chronic use)", "systemic hypotension"],
        "next_evidence_needed": ["clinical aldosterone reduction in CACNA1D subtype"],
    },
    {
        "candidate_id": "clarithromycin_kcnj5",
        "name": "clarithromycin", "route": "20", "candidate_type": "approved_drug",
        "drug_class_es": "Macrolido", "drug_class_en": "Macrolide",
        "target_logic": {"HTR4": "not_applicable", "disease_axis": ["KCNJ5"], "multi_factor_specificity": True},
        "safety_gates": {"hERG_QT": "AMBER", "CNS_BBB": "PASS", "GI_HTR4": "AMBER",
                         "CYP11B1_cortisol": "not_applicable", "normal_adrenal": "PASS", "liver": "AMBER", "kidney": "DATA_GAP"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY", "base_status": "AMBER_REVIEW",
        "literature_status": "SUPPORTS",
        "blockers": ["macrolide QT class signal", "only KCNJ5 subtype (~40%)", "CYP3A4 interactions"],
        "next_evidence_needed": ["mutant-vs-WT KCNJ5 selectivity electrophysiology"],
    },
    {
        "candidate_id": "metformin_mtor",
        "name": "metformin", "route": "19", "candidate_type": "approved_drug",
        "drug_class_es": "Biguanida", "drug_class_en": "Biguanide",
        "target_logic": {"HTR4": "not_applicable", "disease_axis": ["mTOR_AMPK", "CYP11B2"], "multi_factor_specificity": True},
        "safety_gates": {"hERG_QT": "PASS", "CNS_BBB": "PASS", "GI_HTR4": "AMBER",
                         "CYP11B1_cortisol": "DATA_GAP", "normal_adrenal": "DATA_GAP", "liver": "PASS", "kidney": "AMBER"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY", "base_status": "AMBER_REVIEW",
        "literature_status": "INDIRECT",
        "blockers": ["cortisol/CYP11B1 sparing unproven", "no proof of aldosterone reduction"],
        "next_evidence_needed": ["retrospective aldosterone/PRA on metformin", "CYP11B1 sparing data"],
    },
    {
        "candidate_id": "niclosamide_wnt",
        "name": "niclosamide", "route": "22", "candidate_type": "approved_drug",
        "drug_class_es": "Antihelmintico", "drug_class_en": "Antihelminthic",
        "target_logic": {"HTR4": "not_applicable", "disease_axis": ["CTNNB1_WNT"], "multi_factor_specificity": True},
        "safety_gates": {"hERG_QT": "PASS", "CNS_BBB": "PASS", "GI_HTR4": "AMBER",
                         "CYP11B1_cortisol": "DATA_GAP", "normal_adrenal": "DATA_GAP", "liver": "AMBER", "kidney": "DATA_GAP"},
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY", "base_status": "DATA_GAP_BLOCKED",
        "literature_status": "INDIRECT",
        "blockers": ["only CTNNB1 subset", "physiological Wnt in gut", "low oral bioavailability"],
        "next_evidence_needed": ["adrenal-specific Wnt signature"],
    },
    {
        "candidate_id": "prucalopride_htr4_riskmarker",
        "name": "prucalopride", "route": "16", "candidate_type": "known_ligand",
        "drug_class_es": "Agonista HTR4 (marcador de RIESGO, no candidato)",
        "drug_class_en": "HTR4 agonist (RISK marker, not a candidate)",
        "target_logic": {"HTR4": "risk_marker_only", "disease_axis": [], "multi_factor_specificity": False},
        "htr4_only": True,
        "safety_gates": {"hERG_QT": "AMBER", "CNS_BBB": "AMBER", "GI_HTR4": "RED",
                         "CYP11B1_cortisol": "not_applicable", "normal_adrenal": "not_applicable", "liver": "PASS", "kidney": "AMBER"},
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY", "base_status": "AMBER_LOW",
        "literature_status": "INDIRECT",
        "blockers": ["HTR4 shared with heart/CNS/GI", "approved for constipation: massive GI HTR4 effect"],
        "next_evidence_needed": ["only meaningful inside a multi-factor specificity model"],
    },
    {
        "candidate_id": "cisapride_htr4_riskmarker",
        "name": "cisapride", "route": "16", "candidate_type": "known_ligand",
        "drug_class_es": "Agonista HTR4 retirado (marcador de RIESGO cardiaco)",
        "drug_class_en": "Withdrawn HTR4 agonist (cardiac RISK marker)",
        "target_logic": {"HTR4": "risk_marker_only", "disease_axis": [], "multi_factor_specificity": False},
        "htr4_only": True,
        "safety_gates": {"hERG_QT": "RED", "CNS_BBB": "AMBER", "GI_HTR4": "RED",
                         "CYP11B1_cortisol": "not_applicable", "normal_adrenal": "not_applicable", "liver": "PASS", "kidney": "PASS"},
        "latam_feasibility": "NOT_LATAM_FEASIBLE_NOW", "base_status": "AMBER_LOW",
        "literature_status": "SUPPORTS",
        "blockers": ["withdrawn for QT/torsades (hERG)", "shows exactly why HTR4-only is unsafe"],
        "next_evidence_needed": ["none — cataloged as a cautionary risk marker"],
    },
]


def detect_environment() -> dict[str, Any]:
    env: dict[str, Any] = {}
    try:
        import rdkit
        env["rdkit"] = {"status": "AVAILABLE", "version": rdkit.__version__}
    except Exception:
        env["rdkit"] = {"status": "NOT_INSTALLED"}
    for tool in ("smina", "vina", "gnina", "obabel", "diffdock"):
        env[tool] = {"status": "AVAILABLE" if shutil.which(tool) else "NOT_INSTALLED"}
    env["sources"] = {
        "ZINC22": "NOT_CONFIGURED", "Enamine_REAL": "NOT_CONFIGURED",
        "ChEMBL": "ONLINE_OPT_IN", "PubChem": "ONLINE_OPT_IN", "EuropePMC": "ONLINE_OPT_IN",
    }
    return env


def _rdkit_descriptors(smiles: str | None) -> dict[str, Any]:
    if not smiles:
        return {"status": "DATA_GAP_NO_PUBLIC_STRUCTURE"}
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors, Crippen, rdMolDescriptors
        from rdkit.Chem import FilterCatalog
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return {"status": "PARSE_FAILED"}
        mw = round(Descriptors.MolWt(mol), 1)
        tpsa = round(rdMolDescriptors.CalcTPSA(mol), 1)
        clogp = round(Crippen.MolLogP(mol), 2)
        hbd = rdMolDescriptors.CalcNumHBD(mol)
        hba = rdMolDescriptors.CalcNumHBA(mol)
        rot = rdMolDescriptors.CalcNumRotatableBonds(mol)
        lipinski_violations = sum([mw > 500, clogp > 5, hbd > 5, hba > 10])
        params = FilterCatalog.FilterCatalogParams()
        params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.PAINS)
        pains = FilterCatalog.FilterCatalog(params).HasMatch(mol)
        # Transparent BBB-risk heuristic (never claims "zero BBB").
        if tpsa < 70 and mw < 400:
            bbb = "BBB_RISK_AMBER"
        elif tpsa > 90 or mw > 450:
            bbb = "BBB_RISK_LOW"
        else:
            bbb = "BBB_DATA_GAP"
        return {
            "status": "COMPUTED", "mol_weight": mw, "tpsa": tpsa, "clogp": clogp,
            "hbd": hbd, "hba": hba, "rotatable_bonds": rot,
            "lipinski_violations": lipinski_violations, "lipinski_pass": lipinski_violations <= 1,
            "pains_flag": bool(pains), "bbb_risk_heuristic": bbb,
        }
    except Exception as exc:  # pragma: no cover - defensive
        return {"status": "RDKIT_ERROR", "detail": str(exc)[:120]}


def _worst(a: str, b: str) -> str:
    return a if _STATUS_ORDER.index(a) >= _STATUS_ORDER.index(b) else b


def _status_after_gates(item: dict[str, Any]) -> tuple[str, str]:
    s = item["base_status"]
    g = item["safety_gates"]
    axis = item["target_logic"]["disease_axis"]
    why = []
    if item.get("htr4_only"):
        s = _worst(s, "AMBER_LOW"); why.append("HTR4-only: never GREEN, capped at AMBER_LOW")
    if g.get("hERG_QT") == "RED":
        s = _worst(s, "RED_BLOCKED_TOXICITY"); why.append("hERG/QT RED")
    if g.get("CNS_BBB") == "RED":
        s = _worst(s, "RED_BLOCKED_TOXICITY"); why.append("CNS RED")
    if g.get("GI_HTR4") == "RED" and item["candidate_type"] == "approved_drug":
        s = _worst(s, "RED_BLOCKED_TOXICITY"); why.append("GI HTR4 RED")
    if g.get("CYP11B1_cortisol") == "RED" or g.get("normal_adrenal") == "RED":
        s = _worst(s, "RED_BLOCKED_TOXICITY"); why.append("cortisol/normal-adrenal RED")
    elif any(a in {"CYP11B2", "mTOR_AMPK"} for a in axis) and \
            (g.get("CYP11B1_cortisol") == "DATA_GAP" or g.get("normal_adrenal") == "DATA_GAP"):
        s = _worst(s, "DATA_GAP_BLOCKED"); why.append("steroidogenesis + cortisol unresolved -> DATA_GAP")
    return s, ("; ".join(why) or "no GREEN exists in this engine")


def build_catalog(online: bool = False) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in COMPOUND_LIBRARY:
        rdkit_res = _rdkit_descriptors(_INPUT_SMILES.get(item["name"]))
        status, why_not_green = _status_after_gates(item)
        source_compound_id = "curated"
        lit_status = item["literature_status"]
        if online:
            enr = _online_enrich(item["name"])
            source_compound_id = enr.get("pubchem_cid") or source_compound_id
            if enr.get("literature_hits"):
                lit_status = f"{lit_status} ({enr['literature_hits']} hits)"
        rows.append({
            "candidate_id": item["candidate_id"],
            "source": "PubChem" if online and source_compound_id != "curated" else "curated",
            "source_compound_id": source_compound_id,
            "route": item["route"],
            "candidate_type": item["candidate_type"],
            "drug_class": L(item["drug_class_es"], item["drug_class_en"]),
            "target_logic": dict(item["target_logic"]),
            "safety_gates": dict(item["safety_gates"]),
            "computational_evidence": {
                "rdkit_filters": rdkit_res,
                "docking_status": "TOOL_MISSING",      # no smina/vina/gnina installed
                "pharmacophore_status": "NOT_RUN",     # no HTR4 target structure bundled
                "literature_status": lit_status,
            },
            "latam_feasibility": item["latam_feasibility"],
            "immunogenicity": "NOT_APPLICABLE_SMALL_MOLECULE",
            "status": status,
            "why_not_green": why_not_green,
            "blockers": list(item.get("blockers", [])),
            "next_evidence_needed": list(item.get("next_evidence_needed", [])),
            "lab_ready": False, "constructible_now": False,
            "clinical_recommendation": False, "requires_expert_review": True,
            "forbidden_outputs_suppressed": list(FORBIDDEN_OUTPUTS),
        })
    rank = {s: i for i, s in enumerate(_STATUS_ORDER)}
    rows.sort(key=lambda r: (rank.get(r["status"], 99), r["candidate_id"]))
    return rows


def _online_enrich(name: str) -> dict[str, Any]:
    """Opt-in: PubChem CID + Europe PMC hit count. Offline-safe."""
    out: dict[str, Any] = {}
    try:
        import urllib.parse
        import urllib.request
        url = (f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
               f"{urllib.parse.quote(name)}/cids/JSON")
        req = urllib.request.Request(url, headers={"User-Agent": "CONN-CURE/chem (open-science)"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        cids = data.get("IdentifierList", {}).get("CID", [])
        if cids:
            out["pubchem_cid"] = f"PubChem:CID{cids[0]}"
    except Exception:
        pass
    try:
        from branches.literature_evidence import engine as lit
        res = lit.query_gene(f"{name} AND aldosterone", online=True)
        if res.get("total_hits"):
            out["literature_hits"] = res["total_hits"]
    except Exception:
        pass
    return out


def build_summary(online: bool = False) -> dict[str, Any]:
    env = detect_environment()
    catalog = build_catalog(online=online)
    counts = {
        "source_candidates": len(catalog),
        "rdkit_computed": sum(1 for r in catalog
                              if r["computational_evidence"]["rdkit_filters"].get("status") == "COMPUTED"),
        "red": sum(1 for r in catalog if r["status"] == "RED_BLOCKED_TOXICITY"),
        "data_gap": sum(1 for r in catalog if r["status"] == "DATA_GAP_BLOCKED"),
        "amber": sum(1 for r in catalog if str(r["status"]).startswith("AMBER")),
        "high_latam_feasibility": sum(1 for r in catalog if r["latam_feasibility"] == "HIGH_LATAM_FEASIBILITY"),
        "green": 0,
    }
    return {
        "module": "chemical_space_explorer",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD),
        "environment": env,
        "candidates": catalog,
        "counts": counts,
        "online": bool(online),
        "green_allowed": False, "lab_ready_allowed": False,
        "next_action": L(
            "RDKit (instalado) trió compuestos conocidos. Para HTVS real haria falta instalar "
            "smina + descargar tranches ZINC; hoy NO disponible. Foco honesto: reposicionar genericos.",
            "RDKit (installed) triaged known compounds. Real HTVS would need smina + ZINC tranches; "
            "NOT available today. Honest focus: repurpose generics."),
    }


def build_branch_status() -> dict[str, Any]:
    s = build_summary()
    c = s["counts"]
    return {
        "status": "DATA_AVAILABLE", "readiness_score": 20.0,
        "candidate_counts": {"generated": c["source_candidates"], "primary": 0,
                             "reserve": c["amber"], "documented": c["source_candidates"], "excluded": c["red"]},
        "safety": {"green": 0, "amber": c["amber"], "red": c["red"], "data_gap": c["data_gap"]},
        "rdkit_computed": c["rdkit_computed"],
        "main_blocker": "No docking tool / no compound library installed; RDKit triage of known drugs only.",
        "next_action": s["next_action"], "last_change": s["generated"],
        "validation_requirement": "Expert review; never lab-ready; no GREEN.",
    }


def build_html(summary: dict[str, Any]) -> str:
    env = summary["environment"]
    env_rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(json.dumps(v) if isinstance(v, dict) else str(v))}</td></tr>"
        for k, v in env.items())
    sec = []
    for r in summary["candidates"]:
        rd = r["computational_evidence"]["rdkit_filters"]
        rd_txt = (", ".join(f"{k}={v}" for k, v in rd.items()) if isinstance(rd, dict) else str(rd))
        gates = " ".join(f"{k}={v}" for k, v in r["safety_gates"].items())
        blk = "".join(f"<li>{html.escape(b)}</li>" for b in r["blockers"]) or "<li>—</li>"
        sec.append(
            "<section>"
            f"<h2>{html.escape(r['drug_class'])} — {html.escape(r['candidate_id'])}</h2>"
            f"<p><b>Route:</b> {html.escape(r['route'])} · <b>Type:</b> {html.escape(r['candidate_type'])} · "
            f"<b>Status:</b> {html.escape(r['status'])} · <b>LATAM:</b> {html.escape(r['latam_feasibility'])} · "
            f"<b>Source:</b> {html.escape(str(r['source_compound_id']))}</p>"
            f"<p><b>RDKit:</b> {html.escape(rd_txt)}</p>"
            f"<p><b>Safety gates:</b> {html.escape(gates)}</p>"
            f"<p><b>Docking:</b> {html.escape(r['computational_evidence']['docking_status'])} · "
            f"<b>Why not GREEN:</b> {html.escape(r['why_not_green'])}</p>"
            f"<p><b>Blockers:</b></p><ul>{blk}</ul>"
            "</section>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Chemical Space Explorer</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:16px}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "section{border:1px solid #1e3a5f;background:#0b1220;margin:10px 0;padding:12px;border-radius:6px}"
        "table{border-collapse:collapse;margin:12px 0}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}</style>"
        "</head><body><h1>Chemical Space Explorer (RDKit triage, no docking)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        "<h2>Environment</h2><table>" + env_rows + "</table>" + "".join(sec) + "</body></html>")


def build_markdown(summary: dict[str, Any]) -> str:
    out = [L("# EXPLORADOR DE ESPACIO QUIMICO (triaje RDKit)",
             "# CHEMICAL SPACE EXPLORER (RDKit triage)"), "",
           f"> {summary['disclaimer']}", "",
           f"{L('Generado', 'Generated')}: {summary['generated']}", "",
           "| id | route | status | LATAM | RDKit |", "|---|---|---|---|---|"]
    for r in summary["candidates"]:
        rd = r["computational_evidence"]["rdkit_filters"].get("status", "?")
        out.append(f"| {r['candidate_id']} | {r['route']} | {r['status']} | {r['latam_feasibility']} | {rd} |")
    out += ["", summary["next_action"]]
    return "\n".join(out)


def write_reports(online: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    (DOCS / "CHEMICAL_SPACE_EXPLORER.md").write_text(build_markdown(summary), encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "html": str(HTML_PATH),
            "candidates": len(summary["candidates"]), "counts": summary["counts"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    env = detect_environment()
    print(f"[chem-space] summary: {out['summary']}")
    print(f"[chem-space] rdkit={env['rdkit']['status']} smina={env['smina']['status']} | "
          f"candidates: {out['candidates']} | counts: {out['counts']}")
    print("[chem-space] honest: RDKit triage of known drugs; NO docking, NO billions, NO GREEN, lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
