"""engine.py — Motor de selectividad / especificidad (B2-vs-B1).

Idea central (lo que el usuario intuyó): la forma más certera de atacar el adenoma
NO es pelear la similitud de la enzima (CYP11B2 ~93% idéntica al VITAL CYP11B1), sino
elegir QUÉ blanco marca solo a las células enfermas. Este módulo clasifica cada
candidato por su ESTRATEGIA de especificidad y dice cuál es el test más barato que la
confirmaría.

Aditivo: lee `validate_candidates()` del modelo APA; NO cambia gates, scores, parsers
ni lab_ready. Estado máximo: revisión por experto.
"""
from __future__ import annotations
import html
import json
from datetime import datetime
from pathlib import Path

from branches.report_i18n import L
from branches.apa_predictive_model.validate import validate_candidates
from branches.apa_predictive_model.derisk import PEPTIDE_DRIVER_GENES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "selectivity_engine.json"

# --- Las 4 estrategias de especificidad (de menor a mayor independencia del blanco) ---
SPECIFICITY_STRATEGIES = {
    "separate_surface_marker": dict(
        es="Marcador de superficie separado: atacar otra proteína de la superficie de "
           "la célula APA (no la enzima). Si está en APA y no en tejido vital, la "
           "similitud B1/B2 deja de importar.",
        en="Separate surface marker: target a different cell-surface protein on the APA "
           "cell (not the enzyme). If present in APA and absent from vital tissue, the "
           "B1/B2 similarity stops mattering."),
    "mutation_neoantigen": dict(
        es="Neoantígeno de mutación: el péptido mutante (KCNJ5/CACNA1D/ATP1A1...) solo "
           "existe en las células del tumor. Máxima especificidad posible, pero "
           "BLOQUEADO hasta probar presentación natural por MS.",
        en="Mutation neoantigen: the mutant peptide (KCNJ5/CACNA1D/ATP1A1...) exists "
           "only in tumor cells. Highest possible specificity, but BLOCKED until natural "
           "presentation is proven by MS."),
    "enzyme_paralog_risk": dict(
        es="Enzima con paralog VITAL: si el blanco es/parece una enzima con un paralog "
           "esencial muy parecido (CYP11B2 vs CYP11B1), la especificidad debe venir de "
           "selectividad molecular (alcanzable: baxdrostat/lorundrostat en ensayos) o "
           "conviene cambiar a un marcador separado.",
        en="Enzyme with VITAL paralog: if the target is/looks like an enzyme with a very "
           "similar essential paralog (CYP11B2 vs CYP11B1), specificity must come from "
           "molecular selectivity (achievable: baxdrostat/lorundrostat in trials) or you "
           "should switch to a separate marker."),
    "intracellular_or_combination": dict(
        es="Intracelular / requiere combinación: sin un único marcador de superficie "
           "limpio; la especificidad puede necesitar una COMBINACIÓN de marcadores "
           "(lógica AND, tipo CAR-T). Ver rama de especificidad combinatoria.",
        en="Intracellular / needs combination: no single clean surface marker; "
           "specificity may need a COMBINATION of markers (AND-gate logic, CAR-T style). "
           "See combinatorial-specificity branch."),
}

# Paralogs VITALES cercanos (riesgo de colateral si se ataca la enzima en sí).
# Curado y conservador: el caso canónico es la pareja aldosterona/cortisol.
VITAL_PARALOGS = {
    "CYP11B2": {"paralog": "CYP11B1", "identity": "~93%",
                "vital_role_es": "síntesis de cortisol (riesgo de Addison si se golpea)",
                "vital_role_en": "cortisol synthesis (Addison risk if hit)"},
    "CYP11B1": {"paralog": "CYP11B2", "identity": "~93%",
                "vital_role_es": "síntesis de aldosterona",
                "vital_role_en": "aldosterone synthesis"},
}

DISCLAIMER = dict(
    es=("Señal in silico. NO diseña fármacos, NO garantiza selectividad, NO valida, NO "
        "lab-ready. Prioriza hipótesis por ESTRATEGIA de especificidad + evidencia "
        "computacional. Estado máximo: revisión por experto."),
    en=("In-silico signal. Does NOT design drugs, NOT guarantee selectivity, NOT "
        "validate, NOT lab-ready. Prioritizes hypotheses by specificity STRATEGY + "
        "computational evidence. Maximum status: expert review."))


def _strategy(c: dict) -> str:
    if c["gene"] in PEPTIDE_DRIVER_GENES:
        return "mutation_neoantigen"
    if c["gene"] in VITAL_PARALOGS:
        return "enzyme_paralog_risk"
    if c["surface_evidence"] in ("confirmed", "annotated"):
        return "separate_surface_marker"
    return "intracellular_or_combination"


def _separation(c: dict) -> str:
    """Separación APA-vs-normal disponible (solo señales computacionales).
    apa_specificity usa el vocabulario real del modelo: high/medium/low/negative."""
    spec = c["apa_specificity"]
    if spec == "negative":
        return "none"  # no separa: muere como blanco específico
    if (spec == "high" and c["normal_adrenal_penalty"] != "high"
            and c["cross_dataset_consistency"] == "triple_confirmed"):
        return "strong"
    if spec in ("high", "medium") and c["normal_adrenal_penalty"] != "high":
        return "good"
    return "partial"


def _specificity_confidence(c: dict, strategy: str, sep: str) -> str:
    """Confianza COMPUTACIONAL de que el candidato puede ser específico. Honesto:
    es prioridad pre-experimental, no certeza."""
    if c["final_status"] == "RED" or sep == "none":
        return "LOW"
    if strategy == "mutation_neoantigen":
        return "CONDITIONAL"  # potencialmente la más alta, pero bloqueada hasta MS
    if strategy == "enzyme_paralog_risk":
        return "LOW-MED (depende de selectividad molecular vs paralog vital)"
    if strategy == "separate_surface_marker":
        if sep == "strong" and c["whole_body_offtarget_penalty"] == "low":
            return "HIGH"
        if sep in ("strong", "good") and c["whole_body_offtarget_penalty"] != "high":
            return "MEDIUM"
        return "LOW"
    # intracelular / combinación
    return "MEDIUM" if sep in ("strong", "good") else "LOW"


def _collateral(c: dict) -> str:
    p = VITAL_PARALOGS.get(c["gene"])
    if p:
        return L(f"ALTO — paralog vital {p['paralog']} ({p['identity']} idéntico): "
                 f"{p['vital_role_es']}.",
                 f"HIGH — vital paralog {p['paralog']} ({p['identity']} identical): "
                 f"{p['vital_role_en']}.")
    return L("sin paralog vital cercano conocido (revisar)",
             "no known close vital paralog (review)")


def _cheapest_specificity_test(c: dict, strategy: str) -> str:
    if c["final_status"] == "RED":
        return L("NINGUNO — descartado por criterio de muerte.",
                 "NONE — discarded by kill criterion.")
    if strategy == "mutation_neoantigen":
        return L("MS de inmunopeptidómica: probar que el péptido mutante se PRESENTA en "
                 "HLA de APA (antes de cualquier ensayo de células T).",
                 "Immunopeptidomics MS: prove the mutant peptide is PRESENTED on APA HLA "
                 "(before any T-cell assay).")
    if strategy == "enzyme_paralog_risk":
        return L("IHC/co-tinción APA vs adrenal normal comparando el blanco con su "
                 "paralog vital (ventana de selectividad antes de gastar en ligando).",
                 "IHC/co-stain APA vs normal adrenal comparing the target with its vital "
                 "paralog (selectivity window before spending on a ligand).")
    return L("IHC de superficie en APA vs adrenal normal + panel de tejido vital "
             "(confirmar que marca solo a la célula enferma).",
             "Surface IHC in APA vs normal adrenal + vital-tissue panel (confirm it "
             "marks only the diseased cell).")


def build_rows() -> list[dict]:
    res = validate_candidates()
    out = []
    for c in res["candidates"]:
        strategy = _strategy(c)
        sep = _separation(c)
        row = {
            "candidate": c["gene"],
            "status": c["final_status"],
            "specificity_strategy": strategy,
            "apa_vs_normal_separation": sep,
            "offtarget_breadth": c["whole_body_offtarget_penalty"],
            "collateral_paralog_risk": _collateral(c),
            "specificity_confidence": _specificity_confidence(c, strategy, sep),
            "cheapest_specificity_test": _cheapest_specificity_test(c, strategy),
            "surface_evidence": c["surface_evidence"],
            "replication": c["cross_dataset_consistency"],
            "max_status": "expert-review",
            "lab_ready": False,
        }
        out.append(row)
    rank = {"HIGH": 0, "MEDIUM": 1, "CONDITIONAL": 2}
    out.sort(key=lambda r: (rank.get(r["specificity_confidence"], 3), r["candidate"]))
    return out


def build_summary() -> dict:
    rows = build_rows()
    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "strategies": {k: L(v["es"], v["en"]) for k, v in SPECIFICITY_STRATEGIES.items()},
        "candidates": rows,
        "best_specificity_bets": [r["candidate"] for r in rows
                                  if r["specificity_confidence"] == "HIGH"],
        "top_realistic_bets": [
            r["candidate"] for r in rows
            if r["specificity_strategy"] == "separate_surface_marker"
            and r["specificity_confidence"] in ("HIGH", "MEDIUM")
            and r["apa_vs_normal_separation"] in ("strong", "good")],
    }


def build_markdown(summary: dict) -> str:
    out = [L("# MOTOR DE SELECTIVIDAD (B2 vs B1)", "# SELECTIVITY ENGINE (B2 vs B1)"), "",
           f"> {summary['disclaimer']}", "",
           f"{L('Generado', 'Generated')}: {summary['generated']}", "",
           L("## El problema y la salida",
             "## The problem and the way out"),
           L("CYP11B2 (aldosterona) es ~93% idéntica al VITAL CYP11B1 (cortisol): atacar "
             "la enzima arriesga insuficiencia adrenal (Addison). La especificidad NO "
             "viene del *vehículo* (radioligando/edición génica) sino de QUÉ blanco se "
             "elige. Hay selectividad molecular real (baxdrostat/lorundrostat en "
             "ensayos), pero la jugada más fuerte es atacar un blanco que marque SOLO a "
             "la célula enferma.",
             "CYP11B2 (aldosterone) is ~93% identical to the VITAL CYP11B1 (cortisol): "
             "hitting the enzyme risks adrenal insufficiency (Addison). Specificity does "
             "NOT come from the *vehicle* (radioligand/gene editing) but from WHICH "
             "target you pick. Real molecular selectivity exists (baxdrostat/lorundrostat "
             "in trials), but the strongest play is to target something that marks ONLY "
             "the diseased cell."), ""]
    out.append(L("## Estrategias de especificidad", "## Specificity strategies"))
    for k, txt in summary["strategies"].items():
        out.append(f"- **{k}** — {txt}")
    out.append("")
    out.append(L("## Candidatos por estrategia y confianza de especificidad",
                 "## Candidates by strategy and specificity confidence"))
    out.append("| " + " | ".join([
        L("Candidato", "Candidate"), L("Estado", "Status"),
        L("Estrategia", "Strategy"), L("Separación APA-normal", "APA-normal separation"),
        L("Off-target", "Off-target"), L("Riesgo paralog vital", "Vital-paralog risk"),
        L("Confianza", "Confidence"), L("Test más barato de especificidad",
                                        "Cheapest specificity test")]) + " |")
    out.append("|" + "---|" * 8)
    for r in summary["candidates"]:
        out.append("| " + " | ".join([
            r["candidate"], r["status"], r["specificity_strategy"],
            r["apa_vs_normal_separation"], r["offtarget_breadth"],
            r["collateral_paralog_risk"], r["specificity_confidence"],
            r["cheapest_specificity_test"]]) + " |")
    out.append("")
    bets_txt = ", ".join(summary["best_specificity_bets"])
    realistic_txt = ", ".join(summary["top_realistic_bets"])
    none_high = L("ninguna con confianza HIGH (ningún candidato tiene especificidad APA "
                  "ALTA + todo limpio)",
                  "none at HIGH confidence (no candidate has HIGH APA-specificity + "
                  "everything clean)")
    out.append(L("## Veredicto (honesto)", "## Verdict (honest)"))
    out.append(L("- **Mejores apuestas de especificidad (confianza HIGH):** "
                 + (bets_txt or none_high) + ".",
                 "- **Best specificity bets (HIGH confidence):** "
                 + (bets_txt or none_high) + "."))
    out.append(L("- **Mejor apuesta realista (marcador de superficie, confianza MEDIA):** "
                 + (realistic_txt or L("ninguna", "none"))
                 + L(" — empezar por el test más barato de especificidad antes de gastar.",
                     " — start with the cheapest specificity test before any spend."),
                 "- **Best realistic bet (surface marker, MEDIUM confidence):** "
                 + (realistic_txt or "none")
                 + " — start with the cheapest specificity test before any spend."))
    out.append(L("- Neoantígenos: máxima especificidad teórica, pero BLOQUEADOS hasta MS "
                 "de presentación. Enzimas con paralog vital: solo si hay ventana de "
                 "selectividad. lab_ready=False en todos.",
                 "- Neoantigens: highest theoretical specificity, but BLOCKED until "
                 "presentation MS. Enzymes with a vital paralog: only if a selectivity "
                 "window exists. lab_ready=False for all."))
    return "\n".join(out)


def write_reports() -> dict:
    summary = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                            encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    md = build_markdown(summary)
    (DOCS / "SELECTIVITY_ENGINE.md").write_text(md, encoding="utf-8")
    cols = list(summary["candidates"][0].keys()) if summary["candidates"] else []
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(r[c]))}</td>" for c in cols) + "</tr>"
        for r in summary["candidates"])
    (REPORTS / "selectivity_engine.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Selectivity engine</title>"
        "<style>body{font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:16px}"
        "table{border-collapse:collapse}td,th{border:1px solid #1e3a5f;padding:5px;font-size:12px}"
        ".d{color:#facc15}</style>"
        f"<h2>Selectivity Engine (B2 vs B1)</h2><p class=d>{html.escape(summary['disclaimer'])}</p>"
        f"<table><tr>{''.join('<th>'+c+'</th>' for c in cols)}</tr>{body}</table>",
        encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "rows": len(summary["candidates"]),
            "md": str(DOCS / "SELECTIVITY_ENGINE.md"),
            "best_bets": summary["best_specificity_bets"]}


def main() -> int:
    out = write_reports()
    print(f"[selectivity] resumen: {out['summary']}")
    print(f"[selectivity] candidatos: {out['rows']} | mejores apuestas: {out['best_bets']}")
    print("[selectivity] NO disena farmacos. Prioriza por estrategia de especificidad. lab_ready=False.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
