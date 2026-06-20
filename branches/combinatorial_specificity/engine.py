"""engine.py — Proponedor de especificidad combinatoria (AND-gate).

Toma el perfil de especificidad por candidato (del motor de selectividad) y, cuando
ningún marcador SOLO es de alta confianza, PROPONE pares (A AND B) como HIPÓTESIS:
la idea es que el doble requisito (la célula expresa A *y* B) reduzca el falso blanco
en tejido normal, como las puertas lógicas de las CAR-T.

Aditivo y honesto: NO prueba que A y B co-ocurran en la MISMA célula (eso requiere
datos de co-expresión / single-cell). NO valida, NO lab-ready. Estado máximo: hipótesis.
"""
from __future__ import annotations
import html
import json
from datetime import datetime
from itertools import combinations
from pathlib import Path

from branches.report_i18n import L
from branches.selectivity_engine.engine import build_rows as selectivity_rows

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "combinatorial_specificity.json"
MAX_PAIRS = 6

DISCLAIMER = dict(
    es=("Señal in silico. PROPONE combinaciones AND como HIPÓTESIS. NO prueba "
        "co-ocurrencia en la misma célula (falta co-expresión/single-cell), NO valida, "
        "NO lab-ready. Estado máximo: hipótesis para revisión por experto."),
    en=("In-silico signal. PROPOSES AND combinations as HYPOTHESES. Does NOT prove "
        "co-occurrence in the same cell (needs co-expression/single-cell), NOT validate, "
        "NOT lab-ready. Maximum status: hypothesis for expert review."))


def _surface_pool() -> list[dict]:
    """Candidatos de superficie cuya especificidad individual NO es alta (necesitan
    ayuda de un segundo marcador)."""
    pool = []
    for r in selectivity_rows():
        if (r["specificity_strategy"] == "separate_surface_marker"
                and r["status"] != "RED"
                and r["specificity_confidence"] != "HIGH"):
            pool.append(r)
    return pool


def _why_pair(a: dict, b: dict) -> str:
    """Razón honesta: qué aporta cada uno (en ejes COMPLEMENTARIOS)."""
    bits_es, bits_en = [], []
    if a["offtarget_breadth"] != "low" or b["offtarget_breadth"] != "low":
        bits_es.append("el doble requisito reduce el fondo en tejido vital")
        bits_en.append("the dual requirement lowers vital-tissue background")
    if "alto" in a["collateral_paralog_risk"].lower() or "high" in b["collateral_paralog_risk"].lower():
        bits_es.append("evita depender de una enzima con paralog vital")
        bits_en.append("avoids relying on an enzyme with a vital paralog")
    bits_es.append("cada marcador solo es de confianza media/baja; juntos podrían acotar la célula APA")
    bits_en.append("each marker alone is medium/low confidence; together they may narrow the APA cell")
    return L("; ".join(bits_es), "; ".join(bits_en))


def build_pairs() -> list[dict]:
    pool = _surface_pool()
    pairs = []
    for a, b in combinations(pool, 2):
        pairs.append({
            "pair": [a["candidate"], b["candidate"]],
            "rationale": _why_pair(a, b),
            "data_needed": L("co-expresión / single-cell que muestre que AMBOS marcadores "
                             "están en la MISMA célula APA (no solo en el mismo tejido)",
                             "co-expression / single-cell showing BOTH markers are on the "
                             "SAME APA cell (not just the same tissue)"),
            "cheapest_test": L("co-tinción de doble marcador (IHC/IF) en APA vs adrenal "
                               "normal: confirmar co-localización antes de cualquier diseño",
                               "dual-marker co-staining (IHC/IF) in APA vs normal adrenal: "
                               "confirm co-localization before any design"),
            "kill_criterion": L("MUERE si los marcadores NO co-localizan en la misma célula, "
                                "o si la combinación también marca tejido vital.",
                                "DIES if the markers do NOT co-localize in the same cell, or "
                                "if the combination also marks vital tissue."),
            "max_status": "hypothesis-needs-coexpression-data",
            "lab_ready": False,
        })
    return pairs[:MAX_PAIRS]


def build_summary() -> dict:
    pairs = build_pairs()
    pool = [r["candidate"] for r in _surface_pool()]
    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "concept": L("AND-gate: requerir 2 marcadores reduce el falso blanco (lógica "
                     "tipo CAR-T). Solo hipótesis hasta probar co-expresión.",
                     "AND-gate: requiring 2 markers lowers off-target (CAR-T-style logic). "
                     "Hypothesis only until co-expression is proven."),
        "surface_pool": pool,
        "proposed_pairs": pairs,
    }


def build_markdown(summary: dict) -> str:
    out = [L("# ESPECIFICIDAD COMBINATORIA (AND-gate)",
             "# COMBINATORIAL SPECIFICITY (AND-gate)"), "",
           f"> {summary['disclaimer']}", "",
           f"{L('Generado', 'Generated')}: {summary['generated']}", "",
           f"**{L('Concepto', 'Concept')}:** {summary['concept']}", "",
           L(f"Pool de marcadores de superficie (confianza individual no-alta): "
             f"{', '.join(summary['surface_pool']) or 'ninguno'}.",
             f"Surface-marker pool (individual confidence not-high): "
             f"{', '.join(summary['surface_pool']) or 'none'}."), ""]
    if not summary["proposed_pairs"]:
        out.append(L("> No hay suficientes marcadores de superficie para proponer pares.",
                     "> Not enough surface markers to propose pairs."))
        return "\n".join(out)
    out.append(L("## Pares AND propuestos (HIPÓTESIS)", "## Proposed AND pairs (HYPOTHESES)"))
    for p in summary["proposed_pairs"]:
        out.append(f"### {' AND '.join(p['pair'])}")
        out.append(f"- **{L('Razón', 'Rationale')}:** {p['rationale']}")
        out.append(f"- **{L('Dato necesario', 'Data needed')}:** {p['data_needed']}")
        out.append(f"- **{L('Test más barato', 'Cheapest test')}:** {p['cheapest_test']}")
        out.append(f"- **{L('Criterio de muerte', 'Kill criterion')}:** {p['kill_criterion']}")
        out.append("")
    return "\n".join(out)


def write_reports() -> dict:
    summary = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "COMBINATORIAL_SPECIFICITY.md").write_text(build_markdown(summary), encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "pairs": len(summary["proposed_pairs"]),
            "pool": summary["surface_pool"]}


def main() -> int:
    out = write_reports()
    print(f"[combinatorial] resumen: {out['summary']}")
    print(f"[combinatorial] pool de superficie: {out['pool']} | pares propuestos: {out['pairs']}")
    print("[combinatorial] HIPOTESIS: requiere co-expresion. lab_ready=False.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
