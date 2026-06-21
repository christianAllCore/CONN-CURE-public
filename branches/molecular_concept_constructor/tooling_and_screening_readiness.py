"""Tooling and screening readiness for the molecular-search branch.

This module answers one narrow question: can the local environment prepare a
real, auditable small screening pass today?

It does not design new structures, it does not dock when engines are missing,
and it does not emit actionable public chemistry. It only detects tools,
declares blockers, builds a minimal safety benchmark, and writes HTML/JSON
reports for the GUI.
"""
from __future__ import annotations

import html
import json
import os
import shutil
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "tooling_and_screening_readiness.json"
HTML_PATH = REPORTS / "tooling_and_screening_readiness.html"

READINESS_VALUES = {"READY_FOR_SMALL_SCREEN", "NOT_READY", "DATA_GAP"}
DOCKING_ENGINES = ("smina", "vina", "gnina")

INSTALL_INSTRUCTIONS = {
    "smina": [
        "Install a trusted smina binary for Windows or use conda/mamba from a vetted channel.",
        "Add the executable directory to PATH and verify with: smina --help",
        "Record binary version, source URL, checksum, and license before enabling docking.",
    ],
    "vina": [
        "Install AutoDock Vina from a trusted release or conda/mamba package.",
        "Add vina to PATH and verify with: vina --help",
        "Record binary version, source URL, checksum, and license before enabling docking.",
    ],
    "gnina": [
        "Install gnina only from the official release channel suitable for the local GPU/CPU.",
        "Add gnina to PATH and verify with: gnina --help",
        "Record model version, binary source, checksum, and license before enabling docking.",
    ],
}

ONLINE_ENDPOINTS = {
    "ChEMBL": "https://www.ebi.ac.uk/chembl/api/data/status.json",
    "PubChem": "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/aspirin/cids/JSON",
    "Europe_PMC": "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=HTR4&pageSize=1&format=json",
}

# Public benchmark seeds. Exact CIDs/ChEMBL IDs are resolved only in opt-in online
# mode; the offline report keeps stable public query identifiers and names only.
BENCHMARK_SEEDS: list[dict[str, Any]] = [
    {
        "seed_id": "htr4_risk_cisapride",
        "public_id": "PubChemName:cisapride",
        "target_bucket": "HTR4_known_ligand_risk",
        "purpose": "positive/risk benchmark for HTR4 binding behavior",
        "safety_gates": {
            "hERG_KCNH2": "RED",
            "CNS_BBB": "AMBER",
            "HTR4_shared_tissue": "RED",
            "CYP11B1_cortisol": "NOT_APPLICABLE",
        },
        "latam_feasibility": "NOT_LATAM_FEASIBLE_NOW",
        "decision": "BLOCK",
        "status": "RED_BLOCKED_TOXICITY",
        "blockers": ["hERG/KCNH2 RED blocks any progression", "HTR4-only signal is not tissue selective"],
    },
    {
        "seed_id": "htr4_risk_prucalopride",
        "public_id": "PubChemName:prucalopride",
        "target_bucket": "HTR4_known_ligand_risk",
        "purpose": "positive/risk benchmark for HTR4 shared-tissue effects",
        "safety_gates": {
            "hERG_KCNH2": "AMBER",
            "CNS_BBB": "AMBER",
            "HTR4_shared_tissue": "RED",
            "CYP11B1_cortisol": "NOT_APPLICABLE",
        },
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY",
        "decision": "HOLD_FOR_COUNTERTARGET_REVIEW",
        "status": "AMBER_LOW",
        "blockers": ["HTR4-only signal remains shared with heart/CNS/GI tissue"],
    },
    {
        "seed_id": "cav13_cinnarizine",
        "public_id": "PubChemName:cinnarizine",
        "target_bucket": "CACNA1D_Cav1_3_known_ligand_signal",
        "purpose": "Cav1.3/CACNA1D disease-axis comparator",
        "safety_gates": {
            "hERG_KCNH2": "AMBER",
            "CNS_BBB": "AMBER",
            "HTR4_shared_tissue": "NOT_APPLICABLE",
            "CYP11B1_cortisol": "PASS",
        },
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY",
        "decision": "REVIEW_ONLY",
        "status": "AMBER_REVIEW",
        "blockers": ["CNS penetration risk", "systemic calcium-channel effects"],
    },
    {
        "seed_id": "steroidogenesis_gap_metformin",
        "public_id": "PubChemName:metformin",
        "target_bucket": "CYP11B2_mTOR_axis_gap_control",
        "purpose": "steroidogenesis/cortisol safety gap control",
        "safety_gates": {
            "hERG_KCNH2": "PASS",
            "CNS_BBB": "PASS",
            "HTR4_shared_tissue": "AMBER",
            "CYP11B1_cortisol": "DATA_GAP",
        },
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY",
        "decision": "BLOCK",
        "status": "DATA_GAP_BLOCKED",
        "blockers": ["CYP11B1/cortisol sparing is unresolved and blocks progression"],
    },
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _which_any(names: tuple[str, ...] | list[str]) -> str | None:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def _command_status(name: str, aliases: tuple[str, ...] | None = None) -> dict[str, Any]:
    names = aliases or (name,)
    path = _which_any(names)
    if path:
        return {"status": "AVAILABLE", "command": Path(path).name}
    return {"status": "TOOL_MISSING", "commands_checked": list(names)}


def _rdkit_status() -> dict[str, Any]:
    try:
        import rdkit  # type: ignore
        return {"status": "AVAILABLE", "version": getattr(rdkit, "__version__", "unknown")}
    except Exception as exc:
        return {"status": "TOOL_MISSING", "detail": type(exc).__name__}


def _openbabel_status() -> dict[str, Any]:
    cmd = _command_status("obabel", ("obabel", "babel"))
    if cmd["status"] == "AVAILABLE":
        return cmd
    try:
        import openbabel  # type: ignore  # noqa: F401
        return {"status": "AVAILABLE", "command": "python-openbabel"}
    except Exception:
        return cmd


def _probe_url(url: str, timeout: int = 6) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "CONN-CURE-readiness/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"status": "ONLINE", "http_status": getattr(resp, "status", 200)}
    except Exception as exc:
        return {"status": "OFFLINE_OR_BLOCKED", "detail": type(exc).__name__}


def _online_sources(online: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, url in ONLINE_ENDPOINTS.items():
        if not online:
            out[name] = {"status": "ONLINE_NOT_CHECKED", "mode": "opt_in"}
        else:
            out[name] = _probe_url(url)
    return out


def _local_library_status(name: str, env_vars: tuple[str, ...],
                          default_rel_paths: tuple[str, ...]) -> dict[str, Any]:
    checked: list[str] = []
    for env_name in env_vars:
        value = os.getenv(env_name)
        if not value:
            continue
        p = Path(value).expanduser()
        checked.append(env_name)
        if p.exists():
            return {"status": "CONFIGURED_LOCAL", "source": env_name, "path_name": p.name}
        return {"status": "CONFIGURED_PATH_MISSING", "source": env_name, "path_name": p.name}
    for rel in default_rel_paths:
        p = (ROOT / rel).resolve()
        checked.append(rel)
        if p.exists():
            return {"status": "CONFIGURED_LOCAL", "source": rel, "path_name": p.name}
    return {"status": "NOT_CONFIGURED", "checked": checked or list(env_vars)}


def detect_tooling(online: bool = False) -> dict[str, Any]:
    """Detect real local tools and optional online sources."""
    tools: dict[str, Any] = {
        "rdkit": _rdkit_status(),
        "smina": _command_status("smina"),
        "vina": _command_status("vina"),
        "gnina": _command_status("gnina"),
        "obabel_openbabel": _openbabel_status(),
        "fpocket": _command_status("fpocket"),
    }
    sources = {
        "online": _online_sources(online=online),
        "local_libraries": {
            "ZINC": _local_library_status(
                "ZINC",
                ("CONN_CURE_ZINC_DIR", "ZINC_DIR", "ZINC22_DIR"),
                ("data/zinc", "branches/molecular_concept_constructor/data/zinc"),
            ),
            "Enamine": _local_library_status(
                "Enamine",
                ("CONN_CURE_ENAMINE_DIR", "ENAMINE_DIR", "ENAMINE_REAL_DIR"),
                ("data/enamine", "branches/molecular_concept_constructor/data/enamine"),
            ),
        },
    }
    return {
        "generated": _now(),
        "online": bool(online),
        "tools": tools,
        "sources": sources,
    }


def _docking_status(tools: dict[str, Any]) -> dict[str, Any]:
    available = [name for name in DOCKING_ENGINES
                 if tools.get(name, {}).get("status") == "AVAILABLE"]
    missing = [name for name in DOCKING_ENGINES if name not in available]
    status = "AVAILABLE" if available else "TOOL_MISSING"
    return {
        "status": status,
        "available_engines": available,
        "missing_engines": missing,
        "instructions": {name: INSTALL_INSTRUCTIONS[name] for name in missing},
        "guard": {
            "fake_scores_emitted": False,
            "score_fields": [],
            "kd_estimated_from_docking": False,
            "runs_docking_when_missing": False,
        },
    }


def _compound_source_ready(sources: dict[str, Any]) -> bool:
    online = sources.get("online", {})
    local = sources.get("local_libraries", {})
    return (
        any(v.get("status") == "ONLINE" for v in online.values())
        or any(v.get("status") == "CONFIGURED_LOCAL" for v in local.values())
    )


def _minimal_benchmark(docking: dict[str, Any]) -> dict[str, Any]:
    targets = [
        {
            "target": "HTR4",
            "role": "positive/risk ligand benchmark",
            "status": "KNOWN_LIGAND_ONLY",
            "block_if_red": False,
        },
        {
            "target": "KCNH2/hERG",
            "role": "countertarget safety block",
            "status": "REQUIRED",
            "block_if_red": True,
        },
        {
            "target": "CACNA1D/Cav1.3",
            "role": "disease-axis comparator",
            "status": "DATA_GAP" if docking["status"] == "TOOL_MISSING" else "STRUCTURE_REVIEW_REQUIRED",
            "block_if_red": False,
        },
        {
            "target": "CYP11B1/cortisol",
            "role": "steroidogenesis safety block",
            "status": "DATA_GAP_REQUIRED",
            "block_if_red": True,
        },
    ]
    return {
        "targets": targets,
        "seeds": [dict(seed) for seed in BENCHMARK_SEEDS],
        "rules": {
            "never_estimate_real_kd_from_docking": True,
            "hERG_red_blocks": True,
            "CYP11B1_cortisol_data_gap_blocks": True,
            "green_status_allowed": False,
            "lab_ready_allowed": False,
        },
    }


def _classify_capacity(tooling: dict[str, Any], docking: dict[str, Any]) -> str:
    tools = tooling["tools"]
    sources = tooling["sources"]
    if tools.get("rdkit", {}).get("status") != "AVAILABLE":
        return "NOT_READY"
    if not _compound_source_ready(sources):
        return "DATA_GAP"
    # Docking is useful but not mandatory for a first known-compound safety screen.
    # If present, it remains categorical and cannot produce real Kd claims.
    return "READY_FOR_SMALL_SCREEN"


def _micro_screening_plan(capacity: str) -> dict[str, Any]:
    return {
        "scope": "known_compound_micro_screen",
        "capacity": capacity,
        "compound_limit": {"minimum": 100, "maximum": 1000},
        "sources": ["ChEMBL", "PubChem", "optional local ZINC/Enamine subset"],
        "public_report_fields": [
            "public_id",
            "source",
            "target_bucket",
            "safety_gates",
            "latam_feasibility",
            "blockers",
            "decision",
        ],
        "public_output_guard": {
            "structure_strings_emitted": False,
            "administration_amounts_emitted": False,
            "prep_routes_emitted": False,
            "active_lab_protocols_emitted": False,
        },
        "first_pass_filters": [
            "hERG/KCNH2 RED => BLOCK",
            "CNS/BBB RED => BLOCK",
            "CYP11B1/cortisol DATA_GAP on steroidogenesis axis => BLOCK",
            "HTR4-only signal => never promoted; requires extra specificity gate",
            "LATAM feasibility categorical only",
        ],
        "seed_output_preview": [
            {
                "public_id": seed["public_id"],
                "target_bucket": seed["target_bucket"],
                "safety_gates": seed["safety_gates"],
                "latam_feasibility": seed["latam_feasibility"],
                "blockers": seed["blockers"],
                "decision": seed["decision"],
                "status": seed["status"],
            }
            for seed in BENCHMARK_SEEDS
        ],
    }


def build_summary(online: bool = False) -> dict[str, Any]:
    tooling = detect_tooling(online=online)
    docking = _docking_status(tooling["tools"])
    benchmark = _minimal_benchmark(docking)
    capacity = _classify_capacity(tooling, docking)
    red = sum(1 for seed in benchmark["seeds"] if seed["status"] == "RED_BLOCKED_TOXICITY")
    data_gap = sum(1 for seed in benchmark["seeds"] if seed["status"] == "DATA_GAP_BLOCKED")
    amber = sum(1 for seed in benchmark["seeds"] if str(seed["status"]).startswith("AMBER"))
    return {
        "module": "tooling_and_screening_readiness",
        "generated": _now(),
        "disclaimer": L(
            "Preparacion honesta para busqueda molecular real: detecta herramientas, "
            "fuentes y bloqueos. No disena estructuras, no dockea sin motor y no "
            "emite salidas accionables.",
            "Honest preparation for real molecular search: detects tools, sources "
            "and blockers. It designs no structures, runs no docking without an "
            "engine and emits no actionable outputs.",
        ),
        "tooling": tooling,
        "docking": docking,
        "benchmark": benchmark,
        "micro_screening": _micro_screening_plan(capacity),
        "readiness": {
            "engine_capacity": capacity,
            "allowed_values": sorted(READINESS_VALUES),
            "reason": _capacity_reason(capacity, tooling, docking),
        },
        "counts": {"benchmark_seeds": len(benchmark["seeds"]), "red": red,
                   "data_gap": data_gap, "amber": amber, "green": 0},
        "green_allowed": False,
        "lab_ready": False,
        "lab_ready_allowed": False,
        "online": bool(online),
        "next_action": L(
            "Instalar/verificar motores reales y resolver fuentes online/locales antes de HTVS; "
            "mientras tanto correr solo benchmark y micro-screening de IDs publicos.",
            "Install/verify real engines and resolve online/local sources before HTVS; "
            "until then run only benchmark and public-ID micro-screen preparation.",
        ),
    }


def _capacity_reason(capacity: str, tooling: dict[str, Any], docking: dict[str, Any]) -> str:
    if capacity == "NOT_READY":
        return "RDKit missing; descriptors and known-compound triage cannot run."
    if capacity == "DATA_GAP":
        return ("RDKit/tool inventory exists, but no online source was checked and no "
                "local ZINC/Enamine subset is configured. Docking status: "
                f"{docking['status']}.")
    return ("Known-compound micro-screen can start with public IDs and safety gates; "
            f"docking status remains {docking['status']} and cannot emit real Kd.")


def build_branch_status() -> dict[str, Any]:
    s = build_summary()
    capacity = s["readiness"]["engine_capacity"]
    score = {"NOT_READY": 8.0, "DATA_GAP": 19.0,
             "READY_FOR_SMALL_SCREEN": 31.0}.get(capacity, 12.0)
    return {
        "status": capacity,
        "readiness_score": score,
        "candidate_counts": {"generated": s["counts"]["benchmark_seeds"], "primary": 0,
                             "reserve": s["counts"]["amber"], "documented": s["counts"]["benchmark_seeds"],
                             "excluded": s["counts"]["red"]},
        "safety": {"green": 0, "amber": s["counts"]["amber"], "red": s["counts"]["red"],
                   "data_gap": s["counts"]["data_gap"]},
        "main_blocker": s["readiness"]["reason"],
        "next_action": s["next_action"],
        "last_change": s["generated"],
        "validation_requirement": "Public-ID screening readiness only; no lab-ready output.",
    }


def build_html(summary: dict[str, Any]) -> str:
    tool_rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(data.get('status', '?'))}</td>"
        f"<td>{html.escape(json.dumps(data, ensure_ascii=False))}</td></tr>"
        for name, data in summary["tooling"]["tools"].items()
    )
    source_rows = []
    for group, srcs in summary["tooling"]["sources"].items():
        for name, data in srcs.items():
            source_rows.append(
                f"<tr><td>{html.escape(group)}</td><td>{html.escape(name)}</td>"
                f"<td>{html.escape(data.get('status', '?'))}</td></tr>"
            )
    seed_rows = "".join(
        f"<tr><td>{html.escape(seed['public_id'])}</td>"
        f"<td>{html.escape(seed['target_bucket'])}</td>"
        f"<td>{html.escape(seed['status'])}</td>"
        f"<td>{html.escape(seed['decision'])}</td>"
        f"<td>{html.escape('; '.join(seed['blockers']))}</td></tr>"
        for seed in summary["benchmark"]["seeds"]
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Tooling and Screening Readiness</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:16px}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "table{border-collapse:collapse;margin:12px 0;width:100%}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px;vertical-align:top}</style>"
        "</head><body><h1>Tooling and Screening Readiness</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        f"<p><b>Capacity:</b> {html.escape(summary['readiness']['engine_capacity'])} "
        f"<br><b>Reason:</b> {html.escape(summary['readiness']['reason'])}</p>"
        "<h2>Tools</h2><table><tr><th>tool</th><th>status</th><th>detail</th></tr>"
        + tool_rows + "</table>"
        "<h2>Sources</h2><table><tr><th>group</th><th>source</th><th>status</th></tr>"
        + "".join(source_rows) + "</table>"
        "<h2>Benchmark seeds</h2><table><tr><th>public id</th><th>bucket</th><th>status</th><th>decision</th><th>blockers</th></tr>"
        + seed_rows + "</table>"
        "<h2>Docking guard</h2><pre>"
        + html.escape(json.dumps(summary["docking"]["guard"], indent=2, ensure_ascii=False))
        + "</pre></body></html>"
    )


def write_reports(online: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    return {
        "summary": str(SUMMARY_JSON),
        "html": str(HTML_PATH),
        "capacity": summary["readiness"]["engine_capacity"],
        "docking": summary["docking"]["status"],
        "counts": summary["counts"],
    }


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    print(f"[tooling-readiness] summary: {out['summary']}")
    print(f"[tooling-readiness] capacity={out['capacity']} docking={out['docking']} counts={out['counts']}")
    print("[tooling-readiness] honest: no fake docking, no real Kd from docking, no GREEN, lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
