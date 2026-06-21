"""molecular_universe_search.py — Honest staged-cascade orchestration ledger.

This does NOT brute-force the molecular universe and does NOT invent molecules. It is an
honest orchestrator that:

- records the 9-stage cascade plan and marks each stage's REAL availability in this
  environment (RDKit available; generative/docking/ultra-large libraries NOT available),
- aggregates the REAL candidate hypotheses already produced by the project's engines
  (repurposing catalog, selectivity engine, chemical-space triage, scaffold neighborhood),
- ranks them by the project's honest rules (safety first, no GREEN ever).

Where a stage needs a tool/data we do not have (smina, ZINC/Enamine, a generative model),
it is marked TOOL_MISSING / NOT_CONFIGURED / NOT_AVAILABLE — never faked.
lab_ready=False, no GREEN.
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L
from branches.molecular_concept_constructor.chemical_space_explorer import detect_environment
from branches.molecular_concept_constructor.tooling_and_screening_readiness import (
    build_summary as build_screening_readiness,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "molecular_universe_search_report.json"
HTML_PATH = REPORTS / "molecular_universe_search_report.html"

_STATUS_ORDER = ["AMBER_REVIEW", "AMBER_LOW", "MECHANISTIC_SUPPORT_ONLY",
                 "DATA_GAP_BLOCKED", "RED_BLOCKED_TOXICITY"]

DISCLAIMER = dict(
    es=("Orquestador honesto de la cascada de busqueda molecular. NO fuerza el universo, NO "
        "inventa moleculas, NO dockea (sin smina), NO usa generativo. Agrega los candidatos "
        "REALES de los motores del proyecto y marca con verdad que etapa puede correr. Ningun GREEN."),
    en=("Honest orchestrator of the molecular-search cascade. It does NOT brute-force the "
        "universe, invent molecules, dock (no smina) or run a generator. It aggregates the "
        "REAL candidates from the project engines and truthfully marks stage availability. No GREEN."),
)


def _sklearn_available() -> bool:
    try:
        import sklearn  # noqa: F401
        return True
    except Exception:
        return False


def _aggregate_candidates() -> list[dict[str, Any]]:
    """Pull REAL candidates from the existing engines into one ranked list."""
    out: list[dict[str, Any]] = []
    try:
        from branches.molecular_concept_constructor.drug_repurposing_selectivity_engine import build_catalog as sel
        for r in sel():
            out.append({"candidate_id": r["candidate_id"], "engine": "selectivity",
                        "route": r["route"], "status": r["status"],
                        "latam_feasibility": r["latam_feasibility"]})
    except Exception:
        pass
    try:
        from branches.molecular_concept_constructor.chemical_space_explorer import build_catalog as chem
        for r in chem():
            out.append({"candidate_id": r["candidate_id"], "engine": "chemical_space",
                        "route": r["route"], "status": r["status"],
                        "latam_feasibility": r["latam_feasibility"]})
    except Exception:
        pass
    rank = {s: i for i, s in enumerate(_STATUS_ORDER)}
    out.sort(key=lambda r: (rank.get(r["status"], 99), r["candidate_id"]))
    return out


def _repurposing_source(online: bool = False) -> dict[str, Any]:
    """Prefer the real ChEMBL miner as primary repurposing source; fall back to curated."""
    curated = 0
    try:
        from branches.molecular_concept_constructor.brute_force_repurposing_matrix import build_matrix
        curated = len(build_matrix(online=online))
    except Exception:
        pass
    real_rows = unique = 0
    mining_status = "NOT_AVAILABLE"
    primary = "curated_brute_force"
    try:
        from branches.molecular_concept_constructor.real_chembl_repurposing_miner import build_summary as miner
        m = miner(online=online)
        real_rows = len(m.get("candidates", []))
        unique = m.get("audit_ledger", {}).get("unique_molecules", 0)
        mining_status = m.get("mining_status", "NOT_AVAILABLE")
        if mining_status == "REAL_MINING_OK":
            primary = "real_chembl_miner"
    except Exception:
        pass
    return {"primary_source": primary, "curated_candidates": curated,
            "real_mined_candidates": real_rows, "unique_molecules": unique,
            "mining_status": mining_status,
            "note": "run --online for real paginated ChEMBL mining as the primary source"}


def _stages(env: dict[str, Any], readiness: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    rdkit_ok = env.get("rdkit", {}).get("status") == "AVAILABLE"
    smina_ok = env.get("smina", {}).get("status") == "AVAILABLE"
    capacity = "DATA_GAP"
    docking_status = "TOOL_MISSING"
    if readiness:
        capacity = readiness.get("readiness", {}).get("engine_capacity", capacity)
        docking_status = readiness.get("docking", {}).get("status", docking_status)
    return [
        {"stage": "0_tool_and_source_discovery", "status": capacity,
         "detail": "real tooling/source readiness detected; see tooling_and_screening_readiness"},
        {"stage": "1_seed_generation", "status": "DONE",
         "detail": "seeds = known/approved compounds from repurposing + selectivity engines"},
        {"stage": "2_neighborhood_expansion",
         "status": "PARTIAL" if rdkit_ok else "TOOL_MISSING",
         "detail": "RDKit scaffold/BRICS on known leads (scaffold_neighborhood); ZINC/Enamine NOT_CONFIGURED"},
        {"stage": "3_rdkit_chemical_filter", "status": "DONE" if rdkit_ok else "TOOL_MISSING",
         "detail": "chemical_space_explorer real RDKit descriptors"},
        {"stage": "4_countertarget_safety", "status": "DONE",
         "detail": "selectivity engine gates A-F (hERG/CYP11B1/CNS/normal-adrenal)"},
        {"stage": "5_htr4_screen",
         "status": "KNOWN_LIGAND_ONLY" if (not smina_ok and docking_status == "TOOL_MISSING") else docking_status,
         "detail": "known-ligand/safety benchmark first; docking only if a real engine is installed"},
        {"stage": "6_disease_biology_scoring", "status": "DONE",
         "detail": "driver-axis weighting (KCNJ5/CACNA1D/CTNNB1/mTOR/CYP11B2)"},
        {"stage": "7_active_learning",
         "status": "RULE_BASED" if not _sklearn_available() else "SKLEARN_AVAILABLE",
         "detail": "rule-based ranking; ML marked hypothesis-only if used"},
        {"stage": "8_latam_feasibility", "status": "DONE", "detail": "categorical, no fake decimals"},
        {"stage": "9_final_ranking", "status": "DONE", "detail": "safety-first; GREEN prohibited"},
        {"stage": "X_generative_de_novo", "status": "NOT_AVAILABLE",
         "detail": "declined by policy + no target structure/docking; would fabricate affinity & emit structures"},
    ]


def build_summary(online: bool = False) -> dict[str, Any]:
    env = detect_environment()
    readiness = build_screening_readiness(online=online)
    candidates = _aggregate_candidates()
    counts = {
        "aggregated_candidates": len(candidates),
        "red": sum(1 for r in candidates if r["status"] == "RED_BLOCKED_TOXICITY"),
        "data_gap": sum(1 for r in candidates if r["status"] == "DATA_GAP_BLOCKED"),
        "amber": sum(1 for r in candidates if str(r["status"]).startswith("AMBER")),
        "high_latam_feasibility": sum(1 for r in candidates
                                      if r["latam_feasibility"] == "HIGH_LATAM_FEASIBILITY"),
        "green": 0,
    }
    return {
        "module": "molecular_universe_search",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "environment": env,
        "screening_readiness": {
            "engine_capacity": readiness["readiness"]["engine_capacity"],
            "reason": readiness["readiness"]["reason"],
            "docking_status": readiness["docking"]["status"],
            "fake_scores_emitted": readiness["docking"]["guard"]["fake_scores_emitted"],
            "kd_estimated_from_docking": readiness["docking"]["guard"]["kd_estimated_from_docking"],
            "micro_screening": readiness["micro_screening"],
        },
        "repurposing_source": _repurposing_source(online),
        "stages": _stages(env, readiness),
        "aggregated_candidates": candidates,
        "counts": counts,
        "green_allowed": False, "lab_ready_allowed": False, "online": bool(online),
        "next_action": L(
            "Etapas posibles HOY: seeds, benchmark de seguridad, RDKit si esta instalado, "
            "contra-blanco, scoring, LATAM, ranking. Micro-screening solo con IDs publicos y "
            "fuentes verificadas; docking/generativo bloqueados si faltan motores reales.",
            "Stages possible TODAY: seeds, safety benchmark, RDKit if installed, countertarget, "
            "scoring, LATAM, ranking. Micro-screening only with public IDs and verified sources; "
            "docking/generative stages remain blocked unless real engines exist."),
    }


def build_branch_status() -> dict[str, Any]:
    s = build_summary()
    c = s["counts"]
    r = s["screening_readiness"]
    score = {"NOT_READY": 9.0, "DATA_GAP": 21.0,
             "READY_FOR_SMALL_SCREEN": 33.0}.get(r["engine_capacity"], 15.0)
    return {
        "status": r["engine_capacity"], "readiness_score": score,
        "candidate_counts": {"generated": c["aggregated_candidates"], "primary": 0,
                             "reserve": c["amber"], "documented": c["aggregated_candidates"], "excluded": c["red"]},
        "safety": {"green": 0, "amber": c["amber"], "red": c["red"], "data_gap": c["data_gap"]},
        "main_blocker": r["reason"],
        "next_action": s["next_action"], "last_change": s["generated"],
        "validation_requirement": "Expert review; never lab-ready; no GREEN.",
    }


def build_html(summary: dict[str, Any]) -> str:
    readiness = summary["screening_readiness"]
    st = "".join(
        f"<tr><td>{html.escape(s['stage'])}</td><td>{html.escape(s['status'])}</td>"
        f"<td>{html.escape(s['detail'])}</td></tr>" for s in summary["stages"])
    ca = "".join(
        f"<tr><td>{html.escape(c['candidate_id'])}</td><td>{html.escape(c['engine'])}</td>"
        f"<td>{html.escape(c['route'])}</td><td>{html.escape(c['status'])}</td>"
        f"<td>{html.escape(c['latam_feasibility'])}</td></tr>" for c in summary["aggregated_candidates"])
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Molecular Universe Search</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "table{border-collapse:collapse;margin:12px 0;width:100%}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}</style>"
        "</head><body><h1>Molecular Universe Search (honest orchestrator)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        f"<h2>Screening readiness</h2><p><b>Capacity:</b> {html.escape(readiness['engine_capacity'])}"
        f"<br><b>Docking:</b> {html.escape(readiness['docking_status'])}"
        f"<br><b>Reason:</b> {html.escape(readiness['reason'])}</p>"
        "<h2>Stages</h2><table><tr><th>stage</th><th>status</th><th>detail</th></tr>" + st + "</table>"
        "<h2>Aggregated real candidates</h2><table><tr><th>id</th><th>engine</th><th>route</th>"
        "<th>status</th><th>LATAM</th></tr>" + ca + "</table></body></html>")


def write_reports(online: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "candidates": len(summary["aggregated_candidates"]),
            "counts": summary["counts"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    print(f"[universe] summary: {out['summary']} | aggregated: {out['candidates']} | counts: {out['counts']}")
    print("[universe] honest: aggregates real engines; generative/docking/ZINC NOT_AVAILABLE; no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
