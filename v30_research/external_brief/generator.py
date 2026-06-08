from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PACKET_JSON = PROJECT_ROOT / "v30_research" / "results" / "t06_expert_review_packet.json"
PACKET_CSV = PROJECT_ROOT / "v30_research" / "results" / "t06_expert_review_packet.csv"
DOCS = PROJECT_ROOT / "docs"
OUT = PROJECT_ROOT / "v30_research" / "results"

DISCLAIMER = (
    "This is a non-confidential computational research brief. It does not claim "
    "clinical readiness, lab readiness, therapeutic efficacy, safety, or biological "
    "validation. It is a request for expert falsification and guidance."
)

# Deliberately do not lead with MC2R even if it has high score.
# MC2R is kept as a high-risk control / diagnostic-only question because of ACTH receptor biology.
DEFAULT_TOP_PRIORITY = [
    "PHLA-CACNA1D-0001",
    "PHLA-CACNA1D-0002",
    "PHLA-ATP1A1-0003",
    "SURF-HTR4",
    "THER-LIT011",
]

RISK_CONTROL = ["SURF-MC2R", "THER-LIT003"]


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def short(value: Any, n: int = 240) -> str:
    s = str(value or "").replace("\n", " ").replace("|", "/").strip()
    return s if len(s) <= n else s[: n - 3] + "..."


def ensure() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)


def load_packet_rows() -> List[Dict[str, Any]]:
    if PACKET_JSON.exists():
        payload = json.loads(PACKET_JSON.read_text(encoding="utf-8"))
        rows = payload.get("rows", [])
        if isinstance(rows, list):
            return rows
    if PACKET_CSV.exists():
        with PACKET_CSV.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    return []


def by_id(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {str(r.get("candidate_id", "")).strip(): r for r in rows}


def select_rows(rows: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    idx = by_id(rows)
    priority = [idx[cid] for cid in DEFAULT_TOP_PRIORITY if cid in idx]
    if len(priority) < 5:
        # Fill with non-MC2R AMBER rows, keeping MC2R out of the leading set.
        existing = {str(r.get("candidate_id", "")) for r in priority}
        for r in rows:
            cid = str(r.get("candidate_id", ""))
            gene = str(r.get("gene", "")).upper()
            if cid in existing or gene == "MC2R":
                continue
            priority.append(r)
            existing.add(cid)
            if len(priority) >= 5:
                break
    controls = [idx[cid] for cid in RISK_CONTROL if cid in idx]
    return {"priority": priority[:5], "risk_controls": controls}


def _candidate_summary(row: Dict[str, Any]) -> str:
    return (
        f"**{row.get('candidate_id','')} / {row.get('gene','')} / {row.get('modality','')}** "
        f"(score {row.get('score','')}): {short(row.get('expert_question',''), 220)}"
    )


def build_brief_en(rows: List[Dict[str, Any]]) -> str:
    sel = select_rows(rows)
    priority = sel["priority"]
    controls = sel["risk_controls"]

    lines = [
        "# CONN-CURE v30.1.1 - Non-confidential Expert Brief",
        "",
        f"Generated: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "## One-paragraph summary",
        "",
        "CONN-CURE is a local in-silico, hypothesis-generating workflow focused on primary aldosteronism / aldosterone-producing adenoma (APA). The current v29.3/v30.1 outputs did not identify any lab-ready or clinically ready candidate. Instead, they produced an AMBER portfolio requiring expert falsification. This brief asks whether a small set of computational hypotheses has enough biological plausibility to justify targeted external review or minimal experimental validation.",
        "",
        "## What I am asking from an expert",
        "",
        "I am not asking anyone to validate a treatment. I am asking for a conservative expert opinion on whether these hypotheses should be killed, kept as AMBER, or prioritized for a minimal evidence check.",
        "",
        "## Priority review questions",
        "",
    ]
    for i, r in enumerate(priority, start=1):
        lines.extend([
            f"### {i}. {r.get('candidate_id','')} - {r.get('gene','')} ({r.get('modality','')})",
            "",
            f"- **Hypothesis:** {short(r.get('hypothesis',''), 260)}",
            f"- **Main blocker:** {short(r.get('main_blocker',''), 320)}",
            f"- **Minimum evidence required:** {short(r.get('minimum_evidence_required',''), 320)}",
            f"- **Success criterion:** {short(r.get('success_criteria',''), 320)}",
            f"- **Discard criterion:** {short(r.get('discard_criteria',''), 320)}",
            f"- **Question:** {short(r.get('expert_question',''), 320)}",
            "",
        ])

    lines.extend([
        "## High-risk control case: MC2R",
        "",
        "MC2R-ranked items scored highly computationally, but they remain high-risk AMBER items because MC2R is the ACTH receptor in adrenal steroidogenic physiology. I would not present MC2R as a therapeutic lead. It is included only as a control case for diagnostic/stratification feasibility and endocrine-risk review.",
        "",
    ])
    for r in controls:
        lines.append(f"- {_candidate_summary(r)}")
    if not controls:
        lines.append("- No MC2R control rows found in packet.")

    lines.extend([
        "",
        "## Explicit boundaries",
        "",
        "- No clinical recommendation.",
        "- No claim of safety or efficacy.",
        "- No request for human use, synthesis, or self-experimentation.",
        "- No confidential sequence/IP details included.",
        "- Desired output: expert critique, demotion, or minimal evidence requirements.",
        "",
        "## Minimal useful expert answer",
        "",
        "A useful answer could be as short as: keep / discard / needs tissue evidence / needs immunopeptidomics / biologically implausible / wrong target modality.",
        "",
    ])
    return "\n".join(lines)


def build_brief_es(rows: List[Dict[str, Any]]) -> str:
    sel = select_rows(rows)
    priority = sel["priority"]
    controls = sel["risk_controls"]

    lines = [
        "# CONN-CURE v30.1.1 - Brief no confidencial para revisión experta",
        "",
        f"Generado: {now()}",
        "",
        f"> {DISCLAIMER}",
        "",
        "## Resumen en un párrafo",
        "",
        "CONN-CURE es un flujo local in silico, generador de hipótesis, enfocado en hiperaldosteronismo primario / adenoma productor de aldosterona (APA). Los resultados v29.3/v30.1 no identificaron ningún candidato listo para laboratorio ni listo para clínica. En su lugar, produjeron una cartera AMBER que requiere falsación experta. Este brief pregunta si un conjunto pequeño de hipótesis computacionales tiene plausibilidad biológica suficiente para justificar revisión externa o validación mínima.",
        "",
        "## Qué se solicita al experto",
        "",
        "No se solicita validar un tratamiento. Se solicita una opinión experta conservadora para decidir si estas hipótesis deben descartarse, mantenerse como AMBER o priorizarse para una verificación mínima de evidencia.",
        "",
        "## Preguntas prioritarias",
        "",
    ]
    for i, r in enumerate(priority, start=1):
        lines.extend([
            f"### {i}. {r.get('candidate_id','')} - {r.get('gene','')} ({r.get('modality','')})",
            "",
            f"- **Hipótesis:** {short(r.get('hypothesis',''), 260)}",
            f"- **Bloqueador principal:** {short(r.get('main_blocker',''), 320)}",
            f"- **Evidencia mínima requerida:** {short(r.get('minimum_evidence_required',''), 320)}",
            f"- **Criterio de éxito:** {short(r.get('success_criteria',''), 320)}",
            f"- **Criterio de descarte:** {short(r.get('discard_criteria',''), 320)}",
            f"- **Pregunta:** {short(r.get('expert_question',''), 320)}",
            "",
        ])

    lines.extend([
        "## Caso control de alto riesgo: MC2R",
        "",
        "Los ítems relacionados con MC2R tienen puntaje computacional alto, pero siguen siendo AMBER de alto riesgo porque MC2R es el receptor de ACTH en fisiología esteroidogénica suprarrenal. No se debe presentar MC2R como líder terapéutico. Se incluye solo como caso control para factibilidad diagnóstica/estratificación y revisión de riesgo endocrino.",
        "",
    ])
    for r in controls:
        lines.append(f"- {_candidate_summary(r)}")
    if not controls:
        lines.append("- No se encontraron filas MC2R en el paquete.")

    lines.extend([
        "",
        "## Límites explícitos",
        "",
        "- No es recomendación clínica.",
        "- No afirma seguridad ni eficacia.",
        "- No solicita uso humano, síntesis ni autoexperimentación.",
        "- No incluye detalles confidenciales de secuencias/IP.",
        "- Resultado deseado: crítica experta, descarte o requisitos mínimos de evidencia.",
        "",
    ])
    return "\n".join(lines)


def build_email_en(rows: List[Dict[str, Any]]) -> str:
    sel = select_rows(rows)
    priority = sel["priority"]
    bullets = "\n".join([f"- {r.get('candidate_id','')} / {r.get('gene','')} / {r.get('modality','')}: {short(r.get('expert_question',''), 180)}" for r in priority])
    return f"""Subject: Non-confidential request for expert critique - APA / Conn computational hypotheses

Dear Professor/Doctor,

My name is Christian Zamora Flores. I am an independent computational researcher from Ecuador, and I am working on a conservative in-silico hypothesis-generation project related to primary aldosteronism / aldosterone-producing adenoma (APA).

The current CONN-CURE v30.1 output did not produce a lab-ready or clinically ready candidate. Instead, it produced an AMBER portfolio requiring expert falsification. I would be grateful for a brief expert opinion on whether the following hypotheses should be discarded, kept as AMBER, or prioritized for minimal evidence review:

{bullets}

I am not asking for clinical validation, treatment advice, synthesis, or human use. The goal is only to identify what evidence would kill or strengthen these computational hypotheses, especially tissue/protein evidence, APA-vs-normal adrenal specificity, and peptide-HLA natural presentation feasibility.

I can share a short non-confidential technical brief if you are open to reviewing it.

Kind regards,
Christian Zamora Flores
Ecuador
"""


def build_email_es(rows: List[Dict[str, Any]]) -> str:
    sel = select_rows(rows)
    priority = sel["priority"]
    bullets = "\n".join([f"- {r.get('candidate_id','')} / {r.get('gene','')} / {r.get('modality','')}: {short(r.get('expert_question',''), 180)}" for r in priority])
    return f"""Asunto: Solicitud no confidencial de crítica experta - hipótesis APA / Conn

Estimado/a Profesor/a o Doctor/a:

Mi nombre es Christian Zamora Flores. Soy investigador computacional independiente de Ecuador y estoy trabajando en un proyecto conservador de generación de hipótesis in silico relacionado con hiperaldosteronismo primario / adenoma productor de aldosterona (APA).

El resultado actual de CONN-CURE v30.1 no produjo un candidato listo para laboratorio ni listo para clínica. En su lugar, produjo una cartera AMBER que requiere falsación experta. Agradecería una opinión breve sobre si las siguientes hipótesis deberían descartarse, mantenerse como AMBER o priorizarse para una revisión mínima de evidencia:

{bullets}

No estoy solicitando validación clínica, consejo terapéutico, síntesis ni uso humano. El objetivo es identificar qué evidencia mataría o fortalecería estas hipótesis computacionales, especialmente evidencia tisular/proteica, especificidad APA vs suprarrenal normal y factibilidad de presentación natural peptide-HLA.

Puedo compartir un brief técnico corto no confidencial si usted está abierto/a a revisarlo.

Saludos cordiales,
Christian Zamora Flores
Ecuador
"""


def build_csv(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    sel = select_rows(rows)
    out = []
    for category, selected in sel.items():
        for r in selected:
            out.append({
                "category": category,
                "candidate_id": r.get("candidate_id", ""),
                "gene": r.get("gene", ""),
                "modality": r.get("modality", ""),
                "score": r.get("score", ""),
                "main_blocker": r.get("main_blocker", ""),
                "minimum_evidence_required": r.get("minimum_evidence_required", ""),
                "expert_question": r.get("expert_question", ""),
            })
    return out


def write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    fields = ["category", "candidate_id", "gene", "modality", "score", "main_blocker", "minimum_evidence_required", "expert_question"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def generate() -> Dict[str, str]:
    ensure()
    rows = load_packet_rows()
    if not rows:
        raise RuntimeError("No V30.1 expert packet rows found. Run: python -m v30_research.executors_cli --task T06")

    brief_en = DOCS / "V30_1_1_NON_CONFIDENTIAL_EXPERT_BRIEF_EN.md"
    brief_es = DOCS / "V30_1_1_NON_CONFIDENTIAL_EXPERT_BRIEF_ES.md"
    email_en = DOCS / "V30_1_1_EMAIL_TEMPLATE_EN.md"
    email_es = DOCS / "V30_1_1_EMAIL_TEMPLATE_ES.md"
    csv_path = OUT / "v30_1_1_external_brief_selection.csv"
    json_path = OUT / "v30_1_1_external_brief_selection.json"

    selected = select_rows(rows)
    brief_en.write_text(build_brief_en(rows), encoding="utf-8")
    brief_es.write_text(build_brief_es(rows), encoding="utf-8")
    email_en.write_text(build_email_en(rows), encoding="utf-8")
    email_es.write_text(build_email_es(rows), encoding="utf-8")
    csv_rows = build_csv(rows)
    write_csv(csv_path, csv_rows)
    json_path.write_text(json.dumps({"generated_at": now(), "selected": selected}, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "brief_en": str(brief_en.relative_to(PROJECT_ROOT)),
        "brief_es": str(brief_es.relative_to(PROJECT_ROOT)),
        "email_en": str(email_en.relative_to(PROJECT_ROOT)),
        "email_es": str(email_es.relative_to(PROJECT_ROOT)),
        "csv": str(csv_path.relative_to(PROJECT_ROOT)),
        "json": str(json_path.relative_to(PROJECT_ROOT)),
    }


def main() -> int:
    outputs = generate()
    print(json.dumps(outputs, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
