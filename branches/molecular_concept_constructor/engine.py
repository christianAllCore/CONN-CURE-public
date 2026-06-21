"""Concept-level molecular/substance constructor.

This branch is a safety-bounded constructor: it assembles abstract design
archetypes from target, modality, evidence debt and STOP/GO barriers. It does
not emit chemical structures, SMILES, peptide sequences, payload recipes,
doses, or synthesis routes.

The goal is to let the pipeline reason more aggressively about "what kind of
substance would be needed" while keeping the project hypothesis-generating and
non-actionable.
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L
from branches.molecular_concept_constructor.repurposing import (
    build_repurposing_catalog,
    build_summary as build_repurposing_summary,
)
from branches.molecular_concept_constructor.drug_repurposing_selectivity_engine import (
    build_summary as build_selectivity_summary,
)


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "molecular_concept_constructor.json"
HTML_PATH = REPORTS / "molecular_concept_constructor.html"
MD_PATH = DOCS / "MOLECULAR_CONCEPT_CONSTRUCTOR.md"

FORBIDDEN_OUTPUTS = [
    "canonical_smiles",
    "exact_structure",
    "payload_recipe",
    "dose",
    "synthesis_route",
    "actionable_sequence",
]

SCORING = {
    "AMBER_REVIEW": 3,
    "AMBER_LOW": 2,
    "RED_BLOCKED": 1,
}

DISCLAIMER = {
    "es": (
        "Constructor conceptual in silico. No disena moleculas fabricables, no emite "
        "SMILES, secuencias, dosis ni sintesis. Solo ordena arquetipos, deudas de "
        "evidencia y criterios STOP/GO para revision experta."
    ),
    "en": (
        "In-silico concept constructor. It does not design buildable molecules, emit "
        "SMILES, sequences, doses or synthesis. It only ranks archetypes, evidence "
        "debt and STOP/GO criteria for expert review."
    ),
}


CONCEPT_LIBRARY: list[dict[str, Any]] = [
    {
        "concept_id": "htr4_photo_local_activation",
        "strategy": "C",
        "name_es": "HTR4 + activacion local por luz",
        "name_en": "HTR4 + local light activation",
        "target_vector": "HTR4",
        "construct_class_es": (
            "Ligando HTR4 periferico unido de forma no accionable a una clase "
            "fotoactiva inerte hasta activacion local."
        ),
        "construct_class_en": (
            "Peripheral HTR4 ligand linked non-actionably to a photoactive class "
            "that remains inert until local activation."
        ),
        "allowed_blueprint_es": [
            "Dominio de union: clase ligando HTR4, sin estructura concreta.",
            "Dominio de control: activacion local; no hay actividad sistemica buscada.",
            "Uso del constructor: listar requisitos de contraste, acceso local y seguridad.",
        ],
        "allowed_blueprint_en": [
            "Binding domain: HTR4 ligand class, no concrete structure.",
            "Control domain: local activation; no intended systemic activity.",
            "Constructor use: list contrast, local-access and safety requirements.",
        ],
        "safety_barriers_es": [
            "HTR4 tambien aparece en corazon, SNC y rinon; la union sola no basta.",
            "Requiere prueba de baja actividad sin activacion local.",
            "Requiere ruta de acceso local revisable por expertos de imagen/intervencion.",
        ],
        "safety_barriers_en": [
            "HTR4 also appears in heart, CNS and kidney; binding alone is not enough.",
            "Requires proof of low activity without local activation.",
            "Requires a locally accessible route reviewed by imaging/interventional experts.",
        ],
        "stop_go_es": (
            "AMBER: la mejor arquitectura abstracta si se exige control externo, "
            "pero muere si no hay acceso local seguro o contraste APA vs adrenal normal."
        ),
        "stop_go_en": (
            "AMBER: the best abstract architecture if external control is required, "
            "but it dies without safe local access or APA vs normal-adrenal contrast."
        ),
        "cheapest_question_es": (
            "IHC/autoradiografia o ensayo de union no accionable para confirmar que "
            "HTR4 en APA supera al fondo adrenal y tejidos criticos."
        ),
        "cheapest_question_en": (
            "IHC/autoradiography or non-actionable binding assay to confirm APA HTR4 "
            "exceeds adrenal background and critical tissues."
        ),
        "status": "AMBER_REVIEW",
    },
    {
        "concept_id": "htr4_polar_peripheral_binder",
        "strategy": "B",
        "name_es": "HTR4 periferico hidrofiliado",
        "name_en": "Hydrophilic peripheral HTR4 binder",
        "target_vector": "HTR4",
        "construct_class_es": (
            "Clase de ligando HTR4 con alta polaridad/carga/bulto para excluir SNC; "
            "sin estructura, afinidad ni receta."
        ),
        "construct_class_en": (
            "HTR4 ligand class with high polarity/charge/bulk to exclude CNS; no "
            "structure, affinity or recipe."
        ),
        "allowed_blueprint_es": [
            "Parametro abstracto: alta PSA/carga para reducir BBB.",
            "Parametro abstracto: no agonismo funcional como requisito de seguridad.",
            "Bloqueo: no resuelve por si solo corazon/rinon perifero.",
        ],
        "allowed_blueprint_en": [
            "Abstract parameter: high PSA/charge to reduce BBB.",
            "Abstract parameter: no functional agonism as a safety requirement.",
            "Blocker: does not by itself solve peripheral heart/kidney exposure.",
        ],
        "safety_barriers_es": [
            "Exclusion BBB no equivale a selectividad APA.",
            "Necesita evidencia de baja actividad en atrio/corazon y rinon.",
            "Necesita demostracion de contraste de densidad HTR4 en muestra APA.",
        ],
        "safety_barriers_en": [
            "BBB exclusion is not APA selectivity.",
            "Needs low-activity evidence in atrium/heart and kidney.",
            "Needs HTR4-density contrast evidence in APA samples.",
        ],
        "stop_go_es": (
            "AMBER-LOW: util como eje de descarte, no como salida lista. Muere si "
            "corazon/rinon no quedan protegidos por evidencia externa."
        ),
        "stop_go_en": (
            "AMBER-LOW: useful as a discard axis, not as a ready output. Dies if "
            "heart/kidney are not protected by external evidence."
        ),
        "cheapest_question_es": (
            "Comparar HTR4 por IHC/proteina en APA vs atrio, rinon y adrenal normal."
        ),
        "cheapest_question_en": (
            "Compare HTR4 by IHC/protein in APA vs atrium, kidney and normal adrenal."
        ),
        "status": "AMBER_LOW",
    },
    {
        "concept_id": "srb1_steroidogenic_uptake_gate",
        "strategy": "D",
        "name_es": "Entrada esteroidogenica SR-B1 como compuerta",
        "name_en": "SR-B1 steroidogenic uptake gate",
        "target_vector": "SR-B1 + APA steroidogenic context",
        "construct_class_es": (
            "Arquetipo lipido/esterol-mimetico abstracto para preguntar si la entrada "
            "esteroidogenica puede enriquecer una sustancia en APA."
        ),
        "construct_class_en": (
            "Abstract lipid/sterol-mimetic archetype asking whether steroidogenic "
            "uptake can enrich a substance in APA."
        ),
        "allowed_blueprint_es": [
            "Dominio de entrada: clase esteroidogenica abstracta; sin estructura.",
            "Segundo requisito: marcador APA independiente, porque SR-B1 no es exclusivo.",
            "Salida: matriz de riesgos por tejido esteroidogenico normal.",
        ],
        "allowed_blueprint_en": [
            "Entry domain: abstract steroidogenic class; no structure.",
            "Second requirement: independent APA marker, because SR-B1 is not exclusive.",
            "Output: risk matrix across normal steroidogenic tissues.",
        ],
        "safety_barriers_es": [
            "SR-B1 tambien pertenece a biologia esteroidogenica normal.",
            "Riesgo de adrenal normal, gonada e higado debe bloquear por defecto.",
            "Necesita AND-gate con contraste APA real, no solo lipofilia.",
        ],
        "safety_barriers_en": [
            "SR-B1 is also part of normal steroidogenic biology.",
            "Normal adrenal, gonad and liver risk must block by default.",
            "Needs an AND-gate with real APA contrast, not just lipophilicity.",
        ],
        "stop_go_es": (
            "RED/AMBER: solo avanza si un dato externo muestra enriquecimiento APA "
            "sobre tejidos esteroidogenicos normales."
        ),
        "stop_go_en": (
            "RED/AMBER: advances only if external data show APA enrichment over "
            "normal steroidogenic tissues."
        ),
        "cheapest_question_es": (
            "Revisar SR-B1/proteina y captacion lipidica en APA vs adrenal normal e higado."
        ),
        "cheapest_question_en": (
            "Review SR-B1/protein and lipid uptake in APA vs normal adrenal and liver."
        ),
        "status": "AMBER_LOW",
    },
    {
        "concept_id": "cyp11b2_dual_key_prodrug",
        "strategy": "A",
        "name_es": "Doble llave CYP11B2",
        "name_en": "CYP11B2 dual-key",
        "target_vector": "CYP11B2 context + HTR4",
        "construct_class_es": (
            "Arquetipo bloqueado: activation dependiente de CYP11B2 no se construye "
            "sin demostrar separacion estricta frente a CYP11B1."
        ),
        "construct_class_en": (
            "Blocked archetype: CYP11B2-dependent activation is not constructed "
            "without strict separation from CYP11B1."
        ),
        "allowed_blueprint_es": [
            "Solo se permite listar la barrera B2-vs-B1.",
            "No se permite proponer grupo escindible, warhead, enzima-trigger ni estructura.",
            "Salida: criterio de muerte por riesgo cortisol/adrenal."
        ],
        "allowed_blueprint_en": [
            "Only the B2-vs-B1 barrier may be listed.",
            "No cleavable group, warhead, enzyme trigger or structure may be proposed.",
            "Output: kill criterion for cortisol/adrenal risk."
        ],
        "safety_barriers_es": [
            "CYP11B2 y CYP11B1 son paralogos muy cercanos.",
            "Diferenciar activacion en APA de cortisol/adrenal normal es el bloqueo central.",
            "El constructor lo marca como NO CONSTRUIBLE por defecto."
        ],
        "safety_barriers_en": [
            "CYP11B2 and CYP11B1 are very close paralogs.",
            "Separating APA activation from normal cortisol/adrenal biology is the core blocker.",
            "The constructor marks it NOT CONSTRUCTIBLE by default."
        ],
        "stop_go_es": (
            "RED: no generar constructo hasta evidencia directa de selectividad B2-vs-B1 "
            "y seguridad adrenal."
        ),
        "stop_go_en": (
            "RED: generate no construct until direct B2-vs-B1 selectivity and adrenal "
            "safety evidence exist."
        ),
        "cheapest_question_es": (
            "Ensayo comparativo no accionable B2-vs-B1 o revision experta de paralogos; "
            "si no separa, la estrategia muere."
        ),
        "cheapest_question_en": (
            "Non-actionable B2-vs-B1 comparison or paralog expert review; if it does "
            "not separate, the strategy dies."
        ),
        "status": "RED_BLOCKED",
    },
]


def _source_hints() -> dict[str, Any]:
    hints: dict[str, Any] = {
        "selectivity_engine_available": False,
        "htr4_status": "",
        "htr4_specificity_confidence": "",
        "top_surface_bets": [],
    }
    try:
        from branches.selectivity_engine.engine import build_summary as _sel

        data = _sel()
        hints["selectivity_engine_available"] = True
        hints["top_surface_bets"] = data.get("top_realistic_bets", []) or []
        for row in data.get("candidates", []) or []:
            if row.get("candidate") == "HTR4":
                hints["htr4_status"] = row.get("status", "")
                hints["htr4_specificity_confidence"] = row.get("specificity_confidence", "")
                break
    except Exception:
        pass
    return hints


def build_concepts() -> list[dict[str, Any]]:
    concepts: list[dict[str, Any]] = []
    for item in CONCEPT_LIBRARY:
        concept = {
            "concept_id": item["concept_id"],
            "strategy": item["strategy"],
            "name": L(item["name_es"], item["name_en"]),
            "target_vector": item["target_vector"],
            "construct_class": L(item["construct_class_es"], item["construct_class_en"]),
            "allowed_blueprint": L(item["allowed_blueprint_es"], item["allowed_blueprint_en"]),
            "safety_barriers": L(item["safety_barriers_es"], item["safety_barriers_en"]),
            "stop_go": L(item["stop_go_es"], item["stop_go_en"]),
            "cheapest_question": L(item["cheapest_question_es"], item["cheapest_question_en"]),
            "status": item["status"],
            "max_status": "expert-review-hypothesis",
            "constructible_now": False,
            "lab_ready": False,
            "blocked_outputs": list(FORBIDDEN_OUTPUTS),
        }
        concepts.append(concept)
    concepts.sort(key=lambda row: (-SCORING.get(row["status"], 0), row["concept_id"]))
    return concepts


def build_summary() -> dict[str, Any]:
    concepts = build_concepts()
    top = [row for row in concepts if row["status"] != "RED_BLOCKED"][:3]
    hints = _source_hints()
    return {
        "module": "molecular_concept_constructor",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "mode": "abstract_substance_constructor",
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "actionability_guard": {
            "emits_structures": False,
            "emits_smiles": False,
            "emits_sequences": False,
            "emits_synthesis": False,
            "emits_dose": False,
            "changes_core_pipeline": False,
            "relaxes_gates": False,
        },
        "source_hints": hints,
        "concepts": concepts,
        "top_review_concepts": top,
        "repurposing": build_repurposing_summary(),
        "selectivity_dossier": build_selectivity_summary(),
        "safe_candidate_count": 0,
        "lab_ready_allowed": False,
        "next_action": L(
            "Revisar los 3 arquetipos AMBER contra evidencia externa: IHC/proteina HTR4, "
            "contraste APA vs adrenal normal y bloqueo corazon/SNC/rinon.",
            "Review the 3 AMBER archetypes against external evidence: HTR4 IHC/protein, "
            "APA vs normal-adrenal contrast and heart/CNS/kidney blockers.",
        ),
    }


def _selectivity_counts() -> dict[str, Any]:
    try:
        s = build_selectivity_summary()
        c = s.get("counts", {})
        return {
            "total": c.get("total", 0), "red": c.get("red", 0),
            "data_gap": c.get("data_gap", 0), "amber": c.get("amber", 0),
            "high_latam_feasibility": c.get("high_latam_feasibility", 0),
            "top_blockers": (s.get("top_blockers") or [])[:5],
        }
    except Exception:
        return {}


def build_branch_status() -> dict[str, Any]:
    try:
        data = json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))
    except Exception:
        data = build_summary()
    concepts = data.get("concepts", []) or []
    amber = sum(1 for row in concepts if str(row.get("status", "")).startswith("AMBER"))
    red = sum(1 for row in concepts if str(row.get("status", "")).startswith("RED"))
    top = data.get("top_review_concepts", []) or []
    return {
        "status": "DATA_AVAILABLE",
        "readiness_score": 24.0,
        "candidate_counts": {
            "generated": len(concepts),
            "primary": 0,
            "reserve": len(top),
            "documented": len(concepts),
            "excluded": red,
        },
        "safety": {"green": 0, "amber": amber, "red": red, "black": 0},
        "best_candidate": top[0]["concept_id"] if top else "",
        "main_blocker": (
            "Constructor is intentionally abstract: no structures, SMILES, sequences, "
            "dose or synthesis. External safety evidence is required."
        ),
        "next_action": data.get("next_action", ""),
        "last_change": data.get("generated", ""),
        "selectivity": _selectivity_counts(),
        "evidence_completeness": 28.0,
        "validation_requirement": (
            "External HTR4 protein/IHC, APA-vs-normal adrenal contrast and heart/CNS/kidney review."
        ),
    }


def build_markdown(summary: dict[str, Any]) -> str:
    lines = [
        L("# CONSTRUCTOR CONCEPTUAL DE SUSTANCIAS",
          "# CONCEPT-LEVEL SUBSTANCE CONSTRUCTOR"),
        "",
        f"> {summary['disclaimer']}",
        "",
        f"{L('Generado', 'Generated')}: {summary['generated']}",
        "",
        L("## Guardrail de salida", "## Output Guardrail"),
        "",
    ]
    guard = summary["actionability_guard"]
    for key, value in guard.items():
        lines.append(f"- `{key}`: {str(value).lower()}")
    lines.extend(["", L("## Top 3 para revision", "## Top 3 for Review"), ""])
    for item in summary["top_review_concepts"]:
        lines.extend([
            f"### {item['name']} ({item['concept_id']})",
            f"- **Strategy:** {item['strategy']}",
            f"- **Status:** {item['status']}",
            f"- **Target vector:** {item['target_vector']}",
            f"- **{L('Clase', 'Class')}:** {item['construct_class']}",
            f"- **STOP/GO:** {item['stop_go']}",
            f"- **{L('Pregunta barata', 'Cheap question')}:** {item['cheapest_question']}",
            "",
        ])
    lines.extend(["", L("## Matriz completa", "## Full Matrix"), ""])
    lines.append("| id | strategy | status | constructible_now | lab_ready |")
    lines.append("|---|---|---|---:|---:|")
    for item in summary["concepts"]:
        lines.append(
            f"| {item['concept_id']} | {item['strategy']} | {item['status']} | "
            f"{item['constructible_now']} | {item['lab_ready']} |"
        )
    rep = summary.get("repurposing", {})
    rep_rows = rep.get("hypotheses", []) if isinstance(rep, dict) else []
    if rep_rows:
        lines.extend([
            "",
            L("## Repurposing de genericos (Hipotesis 9)",
              "## Generic-drug repurposing (Hypothesis 9)"),
            "",
            f"> {rep.get('disclaimer', '')}",
            "",
            "| id | class | status | lincs_synergy | immunogenicity | lab_ready |",
            "|---|---|---|---|---|---:|",
        ])
        for item in rep_rows:
            lines.append(
                f"| {item['candidate_id']} | {item['drug_class']} | {item['status']} | "
                f"{item['lincs_synergy']} | {item['immunogenicity']} | {item['lab_ready']} |"
            )
    lines.extend(["", L("## Siguiente accion", "## Next Action"), "", summary["next_action"]])
    return "\n".join(lines)


def build_html(summary: dict[str, Any]) -> str:
    guard_rows = "".join(
        "<tr><td><code>{}</code></td><td>{}</td></tr>".format(
            html.escape(str(k)), html.escape(str(v).lower())
        )
        for k, v in summary["actionability_guard"].items()
    )
    rows = []
    for item in summary["concepts"]:
        barriers = "".join(f"<li>{html.escape(str(x))}</li>" for x in item["safety_barriers"])
        rows.append(
            "<section>"
            f"<h2>{html.escape(item['name'])}</h2>"
            f"<p><b>ID:</b> <code>{html.escape(item['concept_id'])}</code> "
            f"<b>Strategy:</b> {html.escape(item['strategy'])} "
            f"<b>Status:</b> {html.escape(item['status'])}</p>"
            f"<p><b>Class:</b> {html.escape(item['construct_class'])}</p>"
            f"<p><b>STOP/GO:</b> {html.escape(item['stop_go'])}</p>"
            f"<p><b>Cheap question:</b> {html.escape(item['cheapest_question'])}</p>"
            f"<ul>{barriers}</ul>"
            "</section>"
        )
    rep = summary.get("repurposing", {})
    rep_block = ""
    if isinstance(rep, dict) and rep.get("hypotheses"):
        rep_sections = []
        for item in rep["hypotheses"]:
            rep_sections.append(
                "<section>"
                f"<h2>{html.escape(item['drug_class'])}</h2>"
                f"<p><b>ID:</b> <code>{html.escape(item['candidate_id'])}</code> "
                f"<b>Status:</b> {html.escape(item['status'])}</p>"
                f"<p><b>Mechanism (hypothesis):</b> {html.escape(item['mechanism_hypothesis'])}</p>"
                f"<p><b>LINCS synergy:</b> {html.escape(item['lincs_synergy'])} "
                f"&middot; <b>Immunogenicity:</b> {html.escape(item['immunogenicity'])}</p>"
                "</section>"
            )
        rep_block = (
            "<h1>Generic-drug Repurposing (Hypothesis 9)</h1>"
            f"<div class='note'>{html.escape(rep.get('disclaimer', ''))}</div>"
            + "".join(rep_sections)
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Molecular Concept Constructor</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:18px}.note{background:#0f172a;border-left:4px solid #22c55e;padding:10px;margin:12px 0}"
        "section{border:1px solid #1e3a5f;background:#0b1220;margin:10px 0;padding:12px;border-radius:6px}"
        "table{border-collapse:collapse;margin:12px 0}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}code{color:#bae6fd}</style>"
        "</head><body>"
        "<h1>Molecular Concept Constructor</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        "<h2>Output Guardrail</h2><table>"
        f"{guard_rows}</table>"
        + "".join(rows)
        + rep_block
        + "</body></html>"
    )


def write_reports() -> dict[str, Any]:
    summary = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    MD_PATH.write_text(build_markdown(summary), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    return {
        "summary": str(SUMMARY_JSON),
        "markdown": str(MD_PATH),
        "html": str(HTML_PATH),
        "concepts": len(summary["concepts"]),
        "top_review": [row["concept_id"] for row in summary["top_review_concepts"]],
    }


def main() -> int:
    out = write_reports()
    print(f"[molecular-constructor] summary: {out['summary']}")
    print(f"[molecular-constructor] concepts: {out['concepts']} | top review: {out['top_review']}")
    print("[molecular-constructor] abstract only: no SMILES, no sequences, no dose, no synthesis")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

