"""
surfaceome_expansion.py — Expansión computacional de blancos candidatos.

Objetivo:
    Salir de los 12 genes semilla y priorizar un universo más amplio de blancos
    potenciales: GPCRs, transportadores, receptores internalizantes, surfaceome y
    co-blancos para delivery/silencing.

Uso:
    python -m branches.theranostics.surfaceome_expansion

Salidas:
    branches/theranostics/reports/surfaceome_expansion_priorities.csv
    docs/SURFACEOME_EXPANSION_PLAN.md

No usa red por defecto. No afirma candidatos. Solo prioriza qué buscar/falsar.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = Path(__file__).resolve().parent / "reports"
CSV_PATH = REPORT_DIR / "surfaceome_expansion_priorities.csv"
DOC_PATH = ROOT / "docs" / "SURFACEOME_EXPANSION_PLAN.md"


@dataclass(frozen=True)
class ExpansionCandidate:
    gene: str
    category: str
    rationale: str
    desired_profile: str
    major_risk: str
    required_filters: str
    priority: str


def seed_expansion_candidates() -> list[ExpansionCandidate]:
    """
    Lista inicial conservadora de CATEGORÍAS/GENES para búsqueda, no leads.
    Se incluyen genes/categorías como hipótesis a falsar, no como candidatos seguros.
    """
    return [
        ExpansionCandidate(
            gene="GPCR_ADRENAL_PANEL",
            category="category_panel",
            rationale="Los GPCRs pueden tener ligandos y trazadores; algunos subtipos APA pueden expresar receptores aberrantes.",
            desired_profile="alto en APA/subtipo, bajo en ZG/ZF y órganos críticos, ligando antagonista/neutro",
            major_risk="agonismo funcional, esteroidogénesis, expresión en adrenal normal",
            required_filters="functional_class != agonist; normal_adrenal low; protein/IHC; second dataset",
            priority="P0",
        ),
        ExpansionCandidate(
            gene="SLC_TRANSPORTER_PANEL",
            category="category_panel",
            rationale="Transportadores pueden permitir entrada selectiva o imaging; buscar SLCs enriquecidos en APA.",
            desired_profile="surface/plasma membrane, APA alto, ZG/ZF bajo, órgano crítico bajo",
            major_risk="expresión en riñón/hígado/intestino; baja especificidad",
            required_filters="GTEx vital low; HPA/UniProt surface; APA-vs-ZGZF log2FC >= 1.0",
            priority="P0",
        ),
        ExpansionCandidate(
            gene="INTERNALIZING_RECEPTOR_PANEL",
            category="category_panel",
            rationale="Delivery/silencing requiere internalización, no solo superficie.",
            desired_profile="receptor surface + internalization evidence + ligand neutral/antagonist",
            major_risk="sin internalización no hay delivery; off-target sistémico",
            required_filters="internalization evidence; ligand measured_binding/clinical_tracer; no agonist",
            priority="P0",
        ),
        ExpansionCandidate(
            gene="CYP11B2_POSITIVE_COTARGET_PANEL",
            category="AND_logic_panel",
            rationale="CYP11B2 es firma funcional pero no puerta de entrada; buscar co-blanco de superficie de células CYP11B2+.",
            desired_profile="surface marker alto en CYP11B2+ APA y bajo en ZG/ZF",
            major_risk="si el co-blanco no existe, silenciamiento selectivo no es viable",
            required_filters="Dimensión 5: cyp11b2_pos_fraction + surface protein + normal background",
            priority="P0",
        ),
        ExpansionCandidate(
            gene="MC2R",
            category="known_seed_to_falsify",
            rationale="Hipótesis diagnóstica AMBER; debe ser atacada con segundo dataset e IHC.",
            desired_profile="APA protein high, ZG/ZF low, ligand antagonist/neutral",
            major_risk="ACTH-R con fondo adrenal alto y agonismo",
            required_filters="no agonist; background absolute not high; protein/IHC; second dataset",
            priority="P1",
        ),
        ExpansionCandidate(
            gene="GIPR",
            category="subtype_specific",
            rationale="Receptor aberrante en subgrupos; no universal.",
            desired_profile="subtipo APA con proteína alta y ligando no agonista",
            major_risk="agonismo y baja cobertura de cohorte",
            required_filters="subtype stratification; functional_class not agonist; protein validation",
            priority="P2",
        ),
        ExpansionCandidate(
            gene="HTR4",
            category="subtype_specific",
            rationale="Ruta serotonérgica posible en subtipos; explorar solo con estratificación.",
            desired_profile="subtipo APA alto, bajo normal adrenal, ligando antagonista/neutro",
            major_risk="expresión fuera de adrenal y ligandos funcionales",
            required_filters="GTEx/HPA; subtype; ligand functional neutrality",
            priority="P2",
        ),
        ExpansionCandidate(
            gene="LHCGR",
            category="subtype_specific",
            rationale="Posible receptor aberrante hormonal; no universal.",
            desired_profile="subtipo alto y bajo órganos críticos con ligando seguro",
            major_risk="agonismo hormonal y expresión gonadal",
            required_filters="functional_class not agonist; organ safety; subtype evidence",
            priority="P2",
        ),
        ExpansionCandidate(
            gene="CXCR4",
            category="diagnostic_comparator",
            rationale="Comparador por ligando clínico; no lead terapéutico por background.",
            desired_profile="solo benchmark diagnóstico si contraste tumor/fondo es medible",
            major_risk="adrenal normal y expresión inmune/hematopoyética",
            required_filters="contrast real; no therapeutic claim",
            priority="P3",
        ),
    ]


def priority_score(row: ExpansionCandidate) -> int:
    """Score de trabajo, no score científico."""
    category_bonus = {
        "category_panel": 100,
        "AND_logic_panel": 95,
        "known_seed_to_falsify": 80,
        "subtype_specific": 60,
        "diagnostic_comparator": 40,
    }.get(row.category, 20)
    priority_bonus = {"P0": 30, "P1": 20, "P2": 10, "P3": 0}.get(row.priority, 0)
    return category_bonus + priority_bonus


def write_csv(rows: Iterable[ExpansionCandidate]) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    rows = sorted(rows, key=priority_score, reverse=True)

    fieldnames = list(asdict(rows[0]).keys()) + ["work_priority_score"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            d = asdict(r)
            d["work_priority_score"] = priority_score(r)
            writer.writerow(d)


def write_markdown(rows: Iterable[ExpansionCandidate]) -> None:
    ROOT.joinpath("docs").mkdir(exist_ok=True)
    rows = sorted(rows, key=priority_score, reverse=True)

    lines = [
        "# Plan de expansión surfaceome / GPCR / transportadores — CONN-CURE",
        "",
        "> Este documento no declara leads. Define dónde buscar y cómo intentar destruir cada hipótesis.",
        "",
        "## Por qué hace falta",
        "",
        "Los 12 genes semilla fueron útiles para falsación inicial, pero el candidato seguro puede estar fuera de esa lista.",
        "La expansión debe priorizar categorías que tengan posibilidad real de imagen, delivery o co-blanco para silenciamiento.",
        "",
        "## Reglas duras",
        "",
        "- No hay PRIMARY sin ventana APA vs ZG/ZF.",
        "- No hay delivery GREEN sin internalización.",
        "- No hay silencing de CYP11B2 sin co-blanco de superficie.",
        "- No hay terapia con ligando agonista.",
        "- No hay ablación con crossfire peligroso.",
        "- mRNA no basta: Dimensión 5 debe validar proteína/in situ.",
        "",
        "## Prioridades",
        "",
        "| Gen/panel | Categoría | Racional | Perfil deseado | Riesgo principal | Filtros requeridos | Prioridad |",
        "|---|---|---|---|---|---|---|",
    ]

    for r in rows:
        lines.append(
            "| {gene} | {cat} | {rat} | {prof} | {risk} | {filters} | {prio} |".format(
                gene=r.gene,
                cat=r.category,
                rat=r.rationale.replace("|", "/"),
                prof=r.desired_profile.replace("|", "/"),
                risk=r.major_risk.replace("|", "/"),
                filters=r.required_filters.replace("|", "/"),
                prio=r.priority,
            )
        )

    lines.extend([
        "",
        "## Siguiente paso computacional",
        "",
        "1. Buscar dataset APA/ZG/ZF adicional.",
        "2. Extraer genes de superficie/GPCR/SLC/internalizing receptors.",
        "3. Cruzar contra GTEx/HPA/UniProt.",
        "4. Aplicar gates actuales.",
        "5. Enviar solo sobrevivientes AMBER a Dimensión 5.",
        "",
    ])

    DOC_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    rows = seed_expansion_candidates()
    write_csv(rows)
    write_markdown(rows)
    print(f"[OK] CSV: {CSV_PATH}")
    print(f"[OK] MD:  {DOC_PATH}")
    print("[OK] Expansión generada como plan de falsación, no como leads.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
