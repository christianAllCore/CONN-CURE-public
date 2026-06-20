"""Aggressive, conservative hypothesis-search planner.

The module is intentionally additive:
- reads local summaries when they exist;
- writes an auditable search backlog;
- never changes core pipeline scoring, thresholds, gates, or lab-ready logic.
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[1]
REPORTS_DIR = HERE / "reports"
SUMMARY_PATH = REPORTS_DIR / "aggressive_hypothesis_search.json"
MARKDOWN_PATH = REPORTS_DIR / "aggressive_hypothesis_search.md"
HTML_PATH = REPORTS_DIR / "aggressive_hypothesis_search.html"


SOURCE_PROBES: list[dict[str, Any]] = [
    {
        "id": "candidate_factory",
        "label": "Candidate Factory",
        "path": PROJECT_ROOT / "branches" / "candidate_factory" / "reports" / "candidate_factory_summary.json",
        "count_path": ("counts", "generated"),
    },
    {
        "id": "coexpression_genomewide",
        "label": "Genome-wide co-expression",
        "path": PROJECT_ROOT / "branches" / "coexpression_hypothesis" / "reports" / "coexpression_genomewide_summary.json",
        "count_path": ("n_candidates",),
    },
    {
        "id": "external_evidence",
        "label": "External evidence triage",
        "path": PROJECT_ROOT / "branches" / "coexpression_hypothesis" / "reports" / "genomewide_external_evidence_summary.json",
        "count_path": ("n_rows",),
    },
    {
        "id": "genomewide_gates",
        "label": "Genome-wide gates",
        "path": PROJECT_ROOT / "branches" / "coexpression_hypothesis" / "reports" / "genomewide_gates_summary.json",
        "count_path": ("n_rows",),
    },
    {
        "id": "falsifier",
        "label": "Adversarial falsifier",
        "path": PROJECT_ROOT / "branches" / "adversarial_falsifier" / "reports" / "falsification_summary.json",
        "count_path": ("counts", "generated"),
    },
    {
        "id": "readiness",
        "label": "Pre-lab triage",
        "path": PROJECT_ROOT / "branches" / "wetlab_readiness" / "reports" / "readiness_summary.json",
        "count_path": ("counts", "generated"),
    },
    {
        "id": "convergence",
        "label": "Evidence convergence",
        "path": PROJECT_ROOT / "branches" / "wetlab_readiness" / "reports" / "convergence_summary.json",
        "count_path": ("counts", "generated"),
    },
    {
        "id": "theranostic",
        "label": "Theranostic portfolio",
        "path": PROJECT_ROOT / "branches" / "theranostics" / "reports" / "theranostic_summary.json",
        "count_path": ("counts", "generated"),
    },
    {
        "id": "apa_model",
        "label": "APA predictive model",
        "path": PROJECT_ROOT / "branches" / "apa_predictive_model" / "reports" / "apa_model_summary.json",
        "count_path": ("n_candidates",),
    },
]


ROUTE_FAMILIES: list[dict[str, Any]] = [
    {
        "id": "pool_expansion",
        "title_es": "Expandir universo de candidatos",
        "title_en": "Expand the candidate universe",
        "aggressive_move_es": "Unificar seed, cartera teranostica, GSE64957, HPA, GTEx/UniProt y CSVs externos.",
        "aggressive_move_en": "Unify seed, theranostic portfolio, GSE64957, HPA, GTEx/UniProt and external CSVs.",
        "commands": [
            "python -m branches.candidate_factory.report",
            "python -m branches.surfaceome_candidate_expansion",
        ],
        "gate_es": "No promover nada sin superficie/proteina, ventana APA vs adrenal normal y revision externa.",
        "gate_en": "Promote nothing without surface/protein evidence, APA vs normal-adrenal window and external review.",
    },
    {
        "id": "genome_wide_axis",
        "title_es": "Barrido genome-wide y eje denoised",
        "title_en": "Genome-wide scan and denoised axis",
        "aggressive_move_es": "Buscar genes fuera de la lista semilla mediante co-expresion y modulo del eje CYP11B2.",
        "aggressive_move_en": "Search outside the seed list with co-expression and the CYP11B2-axis module.",
        "commands": [
            "python -m branches.coexpression_hypothesis --fetch-platform --genome-wide",
            "python -m branches.coexpression_hypothesis --module",
        ],
        "gate_es": "Correlacion no es causalidad ni presentacion; pasar por evidencia externa y gates genome-wide.",
        "gate_en": "Correlation is not causality or presentation; pass through external evidence and genome-wide gates.",
    },
    {
        "id": "external_evidence",
        "title_es": "Triage de evidencia externa",
        "title_en": "External evidence triage",
        "aggressive_move_es": "Forzar cada candidato nuevo a mostrar localizacion, proteina, safety y datos cruzados.",
        "aggressive_move_en": "Force each new candidate to show localization, protein, safety and cross-data support.",
        "commands": [
            "python -m branches.coexpression_hypothesis.external_evidence --online",
            "python -m branches.coexpression_hypothesis.genome_wide_gates --online",
        ],
        "gate_es": "Unknown no equivale a verde; unknown queda como evidencia faltante.",
        "gate_en": "Unknown is not green; unknown remains missing evidence.",
    },
    {
        "id": "modalities",
        "title_es": "Rutas no quirurgicas como hipotesis separadas",
        "title_en": "Non-surgical routes as separate hypotheses",
        "aggressive_move_es": "Separar imagen/localizacion, entrega dirigida y silenciamiento conceptual para no mezclar bloqueadores.",
        "aggressive_move_en": "Separate imaging/localization, directed delivery and conceptual silencing so blockers do not get mixed.",
        "commands": [
            "python -m branches.theranostics.report",
            "python -m branches.theranostics.rescue_matrix",
            "python -m branches.molecular_concept_constructor",
        ],
        "gate_es": "Cada modalidad debe tener su propio STOP/GO; el constructor solo emite arquetipos abstractos y bloquea estructuras/recetas.",
        "gate_en": "Each modality needs its own STOP/GO; the constructor emits only abstract archetypes and blocks structures/recipes.",
    },
    {
        "id": "falsification",
        "title_es": "Refutacion antes de entusiasmo",
        "title_en": "Falsification before enthusiasm",
        "aggressive_move_es": "Atacar los mejores candidatos con pruebas adversariales y criterio de muerte barato.",
        "aggressive_move_en": "Attack the best candidates with adversarial checks and a cheap kill criterion.",
        "commands": [
            "python -m branches.adversarial_falsifier",
            "python -m branches.wetlab_readiness.convergence",
        ],
        "gate_es": "Sobrevivir a refutacion solo prioriza revision; no confirma evidencia biologica.",
        "gate_en": "Surviving falsification only prioritizes review; it does not confirm biological evidence.",
    },
    {
        "id": "review_backlog",
        "title_es": "Backlog de revision experta",
        "title_en": "Expert-review backlog",
        "aggressive_move_es": "Ordenar hipotesis por evidencia faltante minima y pregunta mas barata para falsar primero.",
        "aggressive_move_en": "Rank hypotheses by minimal missing evidence and the cheapest first falsification question.",
        "commands": [
            "python -m branches.wetlab_readiness",
            "python -m branches.wetlab_readiness.shortlist",
        ],
        "gate_es": "El maximo resultado sigue siendo revision experta; no salida automatica a laboratorio.",
        "gate_en": "The maximum result remains expert review; no automatic lab handoff.",
    },
]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _nested(data: dict[str, Any], keys: tuple[str, ...]) -> Any:
    cur: Any = data
    for key in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def _source_snapshot() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for probe in SOURCE_PROBES:
        path = Path(probe["path"])
        data = _read_json(path)
        value = _nested(data, tuple(probe["count_path"])) if data else None
        rows.append({
            "id": probe["id"],
            "label": probe["label"],
            "exists": path.exists(),
            "path": str(path.relative_to(PROJECT_ROOT)),
            "count": value if isinstance(value, (int, float, str)) else None,
            "generated_at": data.get("generated_at", "") if data else "",
        })
    return rows


def build_report() -> dict[str, Any]:
    generated_at = datetime.now().isoformat(timespec="seconds")
    sources = _source_snapshot()
    missing = [row["id"] for row in sources if not row["exists"]]
    return {
        "module": "aggressive_hypothesis_search",
        "generated_at": generated_at,
        "mode": "opt_in_non_surgical_hypothesis_routes",
        "lab_ready_allowed": False,
        "safe_candidate_count": 0,
        "changes_core_pipeline": False,
        "relaxes_gates": False,
        "source_snapshot": sources,
        "missing_sources": missing,
        "route_families": ROUTE_FAMILIES,
        "next_action_es": "Ejecutar las familias faltantes, luego refutar y revisar bloqueadores antes de comunicar.",
        "next_action_en": "Run missing families, then falsify and review blockers before communicating.",
    }


def _markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Aggressive Hypothesis Search",
        "",
        "Opt-in coordinator for broader, non-surgical hypothesis routes.",
        "",
        "- Changes core pipeline: false",
        "- Relaxes gates: false",
        "- Safe candidates / lab-ready: 0",
        "",
        "## Source Snapshot",
        "",
        "| Source | Exists | Count | Generated | Path |",
        "|---|---:|---:|---|---|",
    ]
    for row in report["source_snapshot"]:
        lines.append(
            f"| {row['label']} | {row['exists']} | {row.get('count') or ''} | "
            f"{row.get('generated_at') or ''} | `{row['path']}` |"
        )
    lines.extend(["", "## Route Families", ""])
    for item in report["route_families"]:
        lines.extend([
            f"### {item['title_en']} / {item['title_es']}",
            "",
            f"- Move: {item['aggressive_move_en']}",
            f"- Movimiento: {item['aggressive_move_es']}",
            f"- Gate: {item['gate_en']}",
            f"- Compuerta: {item['gate_es']}",
            "- Commands:",
        ])
        lines.extend(f"  - `{cmd}`" for cmd in item["commands"])
        lines.append("")
    return "\n".join(lines)


def _html(report: dict[str, Any]) -> str:
    src_rows = []
    for row in report["source_snapshot"]:
        src_rows.append(
            "<tr>"
            f"<td>{html.escape(str(row['label']))}</td>"
            f"<td>{'yes' if row['exists'] else 'no'}</td>"
            f"<td>{html.escape(str(row.get('count') or ''))}</td>"
            f"<td>{html.escape(str(row.get('generated_at') or ''))}</td>"
            f"<td><code>{html.escape(str(row['path']))}</code></td>"
            "</tr>"
        )
    cards = []
    for item in report["route_families"]:
        commands = "".join(f"<li><code>{html.escape(cmd)}</code></li>" for cmd in item["commands"])
        cards.append(
            "<section>"
            f"<h2>{html.escape(item['title_en'])}<br><span>{html.escape(item['title_es'])}</span></h2>"
            f"<p><b>Move:</b> {html.escape(item['aggressive_move_en'])}</p>"
            f"<p><b>Movimiento:</b> {html.escape(item['aggressive_move_es'])}</p>"
            f"<p><b>Gate:</b> {html.escape(item['gate_en'])}</p>"
            f"<p><b>Compuerta:</b> {html.escape(item['gate_es'])}</p>"
            f"<ul>{commands}</ul>"
            "</section>"
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Aggressive Hypothesis Search</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:18px}h2 span{color:#93c5fd;font-size:13px}"
        ".note{background:#0f172a;border-left:4px solid #22c55e;padding:10px;margin:12px 0}"
        "table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}"
        "section{border:1px solid #1e3a5f;background:#0b1220;margin:10px 0;padding:12px;border-radius:6px}"
        "code{color:#bae6fd}</style></head><body>"
        "<h1>Aggressive Hypothesis Search</h1>"
        "<div class='note'>Opt-in search coordinator. Core pipeline changes: false. Gate relaxation: false. "
        "Safe candidates / lab-ready: 0.</div>"
        "<h2>Source Snapshot</h2>"
        "<table><tr><th>Source</th><th>Exists</th><th>Count</th><th>Generated</th><th>Path</th></tr>"
        + "".join(src_rows)
        + "</table>"
        + "".join(cards)
        + "</body></html>"
    )


def write_reports() -> dict[str, str]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = build_report()
    SUMMARY_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    MARKDOWN_PATH.write_text(_markdown(report), encoding="utf-8")
    HTML_PATH.write_text(_html(report), encoding="utf-8")
    return {
        "summary": str(SUMMARY_PATH),
        "markdown": str(MARKDOWN_PATH),
        "html": str(HTML_PATH),
    }


def build_branch_status() -> dict[str, Any]:
    data = _read_json(SUMMARY_PATH)
    if not data:
        data = build_report()
    missing = data.get("missing_sources", []) or []
    return {
        "status": "DATA_AVAILABLE",
        "readiness_score": 42.0,
        "candidate_counts": {
            "generated": len(data.get("route_families", []) or []),
            "primary": 0,
            "reserve": len(data.get("route_families", []) or []),
            "documented": len(data.get("source_snapshot", []) or []),
            "excluded": 0,
        },
        "safety": {"green": 0, "amber": len(data.get("route_families", []) or []), "red": 0, "black": 0},
        "main_blocker": "Missing local evidence sources: " + (", ".join(missing) if missing else "none"),
        "next_action": data.get("next_action_en", "Run missing families, then falsify."),
        "last_change": data.get("generated_at", ""),
        "evidence_completeness": 55.0 if not missing else 35.0,
        "validation_requirement": "External evidence and expert review remain required.",
    }
