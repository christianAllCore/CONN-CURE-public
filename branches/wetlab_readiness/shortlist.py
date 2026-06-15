"""shortlist.py — Lista corta UNIFICADA de hipótesis priorizadas (dos niveles).

Integra (read-only) lo que produjeron los agentes para dar UNA sola lista corta
defendible para revisión experta. Es honesta sobre la asimetría de evidencia:

  Tier A — De-riesgadas (semilla): pasaron el filtro COMPLETO (co-expresión +
           falsificador adversarial + readiness). Tienen lead_priority + veredicto
           de refutación + pregunta más barata primero.
  Tier B — Descubrimiento (genome-wide): son CORRELACIÓN con el eje + evidencia
           pública DISPONIBLE, pero AÚN NO pasaron los gates de seguridad
           (no tienen datos de superficie/off-target todavía).

REGLA DURA: hypothesis-generating in silico. NUNCA lab-ready. Sin secuencias, sin
IC50, sin dosis, sin protocolos. Aditivo; no toca multiagente_conn ni el scorer.
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY = REPORTS / "unified_shortlist_summary.json"
PROJECT_ROOT = HERE.parent.parent
MD_OUT = PROJECT_ROOT / "docs" / "UNIFIED_SHORTLIST_NOT_LAB_READY.md"


def _disclaimer() -> str:
    return L(
        ("Documento COMPUTACIONAL, hypothesis-generating, NO clínico, NO validado, para "
         "revisión experta solamente. Sin secuencias, IC50, dosis ni protocolos. Ninguna "
         "hipótesis es lab-ready (por diseño). El estado máximo es revisión por experto."),
        ("COMPUTATIONAL document, hypothesis-generating, NOT clinical, NOT validated, for "
         "expert review only. No sequences, IC50, doses or protocols. No hypothesis is "
         "lab-ready (by design). The maximum status is expert review."))


# Compatibilidad: algunos consumidores leen el disclaimer como atributo de modulo.
DISCLAIMER = _disclaimer()


def _tier_a() -> dict:
    """Hipótesis de-riesgadas (semilla): readiness con lead_priority + refutación."""
    try:
        from .readiness import triage
        res = triage()
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "reason": f"readiness no disponible: {exc}",
                "candidates": [], "global_caveats": []}
    if not res.get("available"):
        return {"available": False, "reason": res.get("reason", ""),
                "candidates": [], "global_caveats": res.get("global_caveats", [])}
    rows = []
    for c in res.get("candidates", []):
        rows.append({
            "gene": c.get("gene"),
            "lead_priority_tier": c.get("lead_priority_tier"),
            "lead_priority_score": c.get("lead_priority_score"),
            "axis_linkage_score": c.get("axis_linkage_score"),
            "refutation_verdict": c.get("incoming_verdict"),
            "readiness_verdict": c.get("readiness_verdict"),
            "cheapest_first_question": c.get("cheapest_first_question"),
            "suggested_reviewer": c.get("suggested_reviewer"),
            "lab_ready": False,
        })
    return {"available": True, "candidates": rows,
            "global_caveats": res.get("global_caveats", [])}


def _load_json(path: Path) -> Optional[dict]:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    return None


def _tier_b() -> dict:
    """Hipótesis de descubrimiento genome-wide: co-expresión + evidencia disponible.
    Correlación, AÚN sin pasar gates de seguridad."""
    try:
        from branches.coexpression_hypothesis.report import GW_SUMMARY
        from branches.coexpression_hypothesis.external_evidence import EV_SUMMARY
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "reason": f"módulos genome-wide ausentes: {exc}",
                "candidates": []}
    gw = _load_json(GW_SUMMARY)
    if not gw or not gw.get("candidates"):
        return {"available": False,
                "reason": ("Sin barrido genome-wide. Corre primero "
                           "`python -m branches.coexpression_hypothesis "
                           "--fetch-platform --genome-wide`."),
                "candidates": []}
    ev = _load_json(EV_SUMMARY) or {}
    ev_by_gene = {str(c.get("gene", "")).upper(): c for c in ev.get("candidates", [])}
    # Replicacion en datasets independientes (2do GSE156931, 3ro GSE60042): sube los
    # confirmados en varios estudios, baja los discordantes. Robustez, NO lab-ready.
    try:
        from branches.apa_predictive_model.cross_dataset import (
            load_independent_datasets, replication_count)
        datasets = load_independent_datasets()
    except Exception:  # noqa: BLE001
        datasets, replication_count = [], None
    rows = []
    for c in gw.get("candidates", []):
        g = str(c.get("gene", "")).upper()
        e = ev_by_gene.get(g, {})
        rep = (replication_count(g, c.get("apa_vs_normal_log2"), datasets)
               if (datasets and replication_count) else {})
        rows.append({
            "gene": c.get("gene"),
            "axis_linkage_score": c.get("axis_linkage_score"),
            "linkage": c.get("linkage"),
            "apa_vs_normal_log2": c.get("apa_vs_normal_log2"),
            "hypothesis_status": c.get("hypothesis_status"),
            "evidence_label": e.get("evidence_label", "not_triaged"),
            "axes_available": e.get("axes_available", 0),
            "independent_replications": rep.get("confirmed", 0),
            "datasets_available": rep.get("available", 0),
            "discordant_datasets": rep.get("discordant", 0),
            "triple_replicated": bool(rep.get("triple")),
            "is_novel_vs_seed": c.get("is_novel_vs_seed", True),
            "stage": "discovery_correlation_not_through_safety_gates",
            "lab_ready": False,
        })
    # Orden: triple-replicados primero, luego # confirmaciones, menos discordancias,
    # y finalmente fuerza de co-expresion con el eje.
    rows.sort(key=lambda r: (
        not r.get("triple_replicated"),
        -(r.get("independent_replications") or 0),
        (r.get("discordant_datasets") or 0),
        -(r.get("axis_linkage_score") or 0.0),
        str(r.get("gene")),
    ))
    return {"available": True, "candidates": rows,
            "n_scanned": gw.get("n_genes_scanned"), "dataset": gw.get("dataset"),
            "n_independent_datasets": len(datasets)}


def build_shortlist() -> dict:
    a = _tier_a()
    b = _tier_b()
    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": _disclaimer(),
        "tier_a_de_risked_seed": a,
        "tier_b_discovery_genomewide": b,
        "global_caveats": a.get("global_caveats", []),
        "lab_ready_total": 0,
    }


def _md_table_a(rows: list[dict]) -> str:
    head = (L("| Gen | Prioridad | Lead score | Co-expr (eje) | Refutación | "
              "Pregunta más barata primero | Revisor |",
              "| Gene | Priority | Lead score | Co-expr (axis) | Refutation | "
              "Cheapest first question | Reviewer |") + "\n"
            "|---|---|---|---|---|---|---|\n")
    body = "".join(
        f"| {r['gene']} | {r['lead_priority_tier']} | {r['lead_priority_score']} | "
        f"{r['axis_linkage_score']} | {r['refutation_verdict']} | "
        f"{r['cheapest_first_question']} | {r['suggested_reviewer']} |\n"
        for r in rows)
    return head + body


def _rep_label(r: dict) -> str:
    """Etiqueta honesta de replicación cross-dataset para la tabla."""
    n = r.get("independent_replications", 0)
    avail = r.get("datasets_available", 0)
    disc = r.get("discordant_datasets", 0)
    if r.get("triple_replicated"):
        return f"TRIPLE ({n}/{avail})"
    if disc:
        return L(f"discordante ({n} ok / {disc} disc.)", f"discordant ({n} ok / {disc} disc.)")
    if n:
        return L(f"{n}/{avail} confirmado", f"{n}/{avail} confirmed")
    return L("no replicado / NA", "not replicated / NA")


def _md_table_b(rows: list[dict]) -> str:
    head = (L("| Gen | Co-expr (eje) | Replicación indep. | APA vs normal (log2) | "
              "Estado hipótesis | Evidencia pública |",
              "| Gene | Co-expr (axis) | Indep. replication | APA vs normal (log2) | "
              "Hypothesis status | Public evidence |") + "\n"
            "|---|---|---|---|---|---|\n")
    body = "".join(
        f"| {r['gene']} | {r['axis_linkage_score']} | {_rep_label(r)} | "
        f"{r['apa_vs_normal_log2']} | {r['hypothesis_status']} | {r['evidence_label']} |\n"
        for r in rows)
    return head + body


def render_markdown(data: Optional[dict] = None, top_b: int = 15) -> str:
    data = data or build_shortlist()
    a = data["tier_a_de_risked_seed"]
    b = data["tier_b_discovery_genomewide"]
    parts = [
        L("# LISTA CORTA UNIFICADA — hipótesis priorizadas (NO lab-ready)",
          "# UNIFIED SHORTLIST — prioritized hypotheses (NOT lab-ready)"),
        "",
        f"> {data.get('disclaimer', _disclaimer())}",
        L(f"> Generado {data['generated']}.", f"> Generated {data['generated']}."),
        "",
        L("## Tier A — Hipótesis de-riesgadas (semilla)",
          "## Tier A — De-risked hypotheses (seed)"),
        "",
        L("Pasaron el filtro COMPLETO: co-expresión con el eje CYP11B2 + intento de "
          "refutación adversarial + triage de evidencia faltante. `lead_priority` = "
          "prioridad para REVISIÓN experta (evidencia a favor × supervivencia a la "
          "refutación), **NO** probabilidad de éxito ni lab-readiness.",
          "They passed the FULL filter: co-expression with the CYP11B2 axis + adversarial "
          "refutation attempt + missing-evidence triage. `lead_priority` = priority for "
          "expert REVIEW (supporting evidence × survival of refutation), **NOT** a chance "
          "of success or lab-readiness."),
        "",
    ]
    if a.get("available") and a.get("candidates"):
        parts.append(_md_table_a(a["candidates"]))
    else:
        parts.append(L(f"_No disponible: {a.get('reason', 'sin datos')}._\n",
                       f"_Not available: {a.get('reason', 'no data')}._\n"))
    parts += [
        "",
        L("## Tier B — Hipótesis de descubrimiento genome-wide",
          "## Tier B — Genome-wide discovery hypotheses"),
        "",
        L("**Caveat fuerte:** son **CORRELACIÓN** con el eje de aldosterona-sintasa "
          "(CYP11B2) + evidencia pública DISPONIBLE para revisión. **AÚN NO pasan los "
          "gates de seguridad** (no hay datos de superficie / off-target para estos "
          "genes todavía). NO son presentación demostrada, NO son candidatos "
          "de-riesgados. Son nuevas hipótesis fuera de los 12 genes-semilla.",
          "**Strong caveat:** they are **CORRELATION** with the aldosterone-synthase axis "
          "(CYP11B2) + public evidence AVAILABLE for review. **They do NOT yet pass the "
          "safety gates** (no surface / off-target data for these genes yet). They are NOT "
          "demonstrated presentation, NOT de-risked candidates. They are new hypotheses "
          "outside the 12 seed genes."),
        "",
        L("La columna **Replicación indep.** indica en cuántos datasets APA "
          "independientes (2º GSE156931 Illumina, 3º GSE60042 Agilent) se confirma la "
          "misma dirección. `TRIPLE` = confirmado en ambos + la señal primaria; "
          "`discordante` = al menos un dataset va en dirección opuesta (señal frágil). "
          "Es ROBUSTEZ computacional contra el ruido, no presentación ni lab-ready.",
          "The **Indep. replication** column shows in how many independent APA datasets "
          "(2nd GSE156931 Illumina, 3rd GSE60042 Agilent) the same direction is confirmed. "
          "`TRIPLE` = confirmed in both + the primary signal; `discordant` = at least one "
          "dataset goes the opposite way (fragile signal). It is computational ROBUSTNESS "
          "against noise, not presentation nor lab-ready."),
        "",
    ]
    if b.get("available") and b.get("candidates"):
        rows = b["candidates"][:top_b]
        parts.append(L(f"_Top {len(rows)} de {len(b['candidates'])} "
                       f"(barrido de {b.get('n_scanned','?')} genes)._\n",
                       f"_Top {len(rows)} of {len(b['candidates'])} "
                       f"(scan of {b.get('n_scanned','?')} genes)._\n"))
        parts.append(_md_table_b(rows))
    else:
        parts.append(L(f"_No disponible: {b.get('reason', 'sin datos')}._\n",
                       f"_Not available: {b.get('reason', 'no data')}._\n"))
    caveats = data.get("global_caveats", [])
    if caveats:
        parts += ["", L("## Caveat GLOBAL (afecta a todos por igual)",
                        "## GLOBAL caveat (affects all equally)"), "",
                  L("Estas limitaciones son del **dataset entero**, no de un candidato "
                    "concreto; no cambian el ranking relativo, pero sí el techo de "
                    "confianza:",
                    "These limitations are of the **whole dataset**, not of a specific "
                    "candidate; they do not change the relative ranking, but they do cap "
                    "the confidence ceiling:"), ""]
        parts += [f"- {c}" for c in caveats]
    parts += [
        "",
        L("## Qué NO prueba esta lista", "## What this list does NOT prove"),
        "",
        L("- NO prueba presentación natural (eso requiere MS-inmunopeptidómica).",
          "- It does NOT prove natural presentation (that requires MS-immunopeptidomics)."),
        L("- NO prueba que el blanco esté en la superficie (requiere IHC).",
          "- It does NOT prove the target is on the surface (requires IHC)."),
        L("- La replicación cross-dataset (columna `Replicación indep.`) muestra que la "
          "DIRECCIÓN se repite en estudios independientes — eso es robustez, pero NO "
          "prueba presentación, superficie ni causalidad.",
          "- Cross-dataset replication (the `Indep. replication` column) shows the "
          "DIRECTION repeats across independent studies — that is robustness, but does NOT "
          "prove presentation, surface nor causality."),
        L("- NO hay ningún candidato lab-ready. La vía a más confianza es **evidencia "
          "externa** (replicación → superficie IHC → MS-inmunopeptidómica), "
          "no una bandera de software.",
          "- There is NO lab-ready candidate. The path to more confidence is **external "
          "evidence** (replication → surface IHC → MS-immunopeptidomics), "
          "not a software flag."),
        "",
    ]
    return "\n".join(parts)


def write_reports(data: Optional[dict] = None) -> dict:
    data = data or build_shortlist()
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    MD_OUT.write_text(render_markdown(data), encoding="utf-8")
    a = data["tier_a_de_risked_seed"]
    b = data["tier_b_discovery_genomewide"]
    return {
        "summary": str(SUMMARY), "markdown": str(MD_OUT),
        "tier_a_count": len(a.get("candidates", [])),
        "tier_b_count": len(b.get("candidates", [])),
        "lab_ready_total": 0,
    }


def main(argv: list[str]) -> int:
    out = write_reports()
    print("[shortlist] lista corta unificada escrita:")
    print(f"  {out['summary']}")
    print(f"  {out['markdown']}")
    print(f"[shortlist] Tier A (de-riesgadas, semilla)={out['tier_a_count']} · "
          f"Tier B (descubrimiento genome-wide)={out['tier_b_count']} · "
          f"lab-ready={out['lab_ready_total']}")
    print("[shortlist] Hypothesis-generating in silico. NO valida, NO lab-ready.")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
