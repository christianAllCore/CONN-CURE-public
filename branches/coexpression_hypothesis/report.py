"""report.py — Reportes del agente de co-expresión + estado para el mapa.

Salidas (re-ejecutable):
  reports/coexpression_summary.json
  reports/coexpression_hypotheses.csv
  reports/coexpression_report.html
"""
from __future__ import annotations
import csv
import html
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Optional

from .engine import AXIS_GENE, compute
from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY = REPORTS / "coexpression_summary.json"
CSV_OUT = REPORTS / "coexpression_hypotheses.csv"
HTML_OUT = REPORTS / "coexpression_report.html"
GW_SUMMARY = REPORTS / "coexpression_genomewide_summary.json"
GW_CSV = REPORTS / "coexpression_genomewide_hypotheses.csv"
GW_HTML = REPORTS / "coexpression_genomewide_report.html"
MOD_SUMMARY = REPORTS / "coexpression_module_summary.json"
MOD_HTML = REPORTS / "coexpression_module_report.html"

CSV_COLUMNS = [
    "gene", "hypothesis_status", "axis_linkage_score", "axis_correlation",
    "linkage", "apa_vs_normal_log2", "model_coef", "direction_coherent",
    "next_evidence_needed",
]

def _disclaimer() -> str:
    return L(
        ("Señal in silico. Agente de EXPANSIÓN de hipótesis por CO-EXPRESIÓN con el eje "
         f"de enfermedad ({AXIS_GENE}, aldosterona-sintasa) sobre GSE64957 (APA vs "
         "adrenal normal ZG/ZF). Es CORRELACIÓN, no causalidad ni presentación natural. "
         "NO valida para laboratorio; estado máximo EXPERT-REVIEW-READY. No cambia gates "
         "ni asigna lab-ready."),
        ("In-silico signal. Hypothesis EXPANSION agent by CO-EXPRESSION with the disease "
         f"axis ({AXIS_GENE}, aldosterone synthase) over GSE64957 (APA vs normal adrenal "
         "ZG/ZF). It is CORRELATION, not causality nor natural presentation. It does NOT "
         "validate for the lab; maximum status EXPERT-REVIEW-READY. It does not change "
         "gates nor assign lab-ready."))


# Compatibilidad: algunos consumidores leen el disclaimer como atributo de modulo.
DISCLAIMER = _disclaimer()


def _counts(cands: list[dict]) -> dict:
    c = Counter(r["hypothesis_status"] for r in cands)
    return {
        "generated": len(cands),
        "EXPERT-REVIEW-READY": c.get("EXPERT-REVIEW-READY", 0),
        "AMBER-HYPOTHESIS": c.get("AMBER-HYPOTHESIS", 0),
        "WEAK-HYPOTHESIS": c.get("WEAK-HYPOTHESIS", 0),
        "DISCARD-HYPOTHESIS": c.get("DISCARD-HYPOTHESIS", 0),
        "lab_ready": 0,
    }


def write_reports(result: Optional[dict] = None) -> dict:
    result = result or compute()
    REPORTS.mkdir(parents=True, exist_ok=True)
    cands = result.get("candidates", [])
    counts = _counts(cands)
    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": _disclaimer(),
        "available": result.get("available", False),
        "reason": result.get("reason", ""),
        "dataset": result.get("dataset", ""),
        "axis_gene": result.get("axis_gene", AXIS_GENE),
        "n_apa": result.get("n_apa"),
        "n_normal": result.get("n_normal"),
        "n_patients": result.get("n_patients"),
        "counts": counts,
        "external_expansion": result.get("external_expansion", {}),
        "candidates": cands,
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                       encoding="utf-8")
    with CSV_OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in cands:
            w.writerow(r)
    HTML_OUT.write_text(_html(summary, counts, cands), encoding="utf-8")
    return {"summary": str(SUMMARY), "csv": str(CSV_OUT), "html": str(HTML_OUT),
            "counts": counts}


def _color(status: str) -> str:
    return {"DISCARD-HYPOTHESIS": "#c0392b", "WEAK-HYPOTHESIS": "#7f8c8d",
            "AMBER-HYPOTHESIS": "#d68910",
            "EXPERT-REVIEW-READY": "#2471a3"}.get(status, "#555")


def _html(summary: dict, counts: dict, cands: list[dict]) -> str:
    if not summary.get("available"):
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>Co-expression Agent</title></head>"
            "<body style='font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:18px'>"
            f"<h2>{L('Agente de co-expresión — sin datos','Co-expression agent — no data')}</h2>"
            f"<p class='dis' style='color:#facc15'>{html.escape(_disclaimer())}</p>"
            f"<p>{html.escape(summary.get('reason',''))}</p></body></html>")
    rows = []
    for r in cands:
        corr = r["axis_correlation"]
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['gene'])}</td>"
            f"<td style='color:{_color(r['hypothesis_status'])};font-weight:bold'>{r['hypothesis_status']}</td>"
            f"<td>{r['axis_linkage_score']}</td>"
            f"<td>{'' if corr is None else corr}</td>"
            f"<td>{r['linkage']}</td>"
            f"<td>{r['apa_vs_normal_log2']}</td>"
            f"<td>{'' if r['model_coef'] is None else r['model_coef']}</td>"
            "</tr>")
    exp = summary.get("external_expansion", {})
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Co-expression Agent</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:13px;text-align:left}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}"
        ".gap{background:#1f2937;border:1px solid #f59e0b;padding:10px;margin:12px 0;border-radius:6px}</style></head><body>"
        f"<h2>{L('Agente de co-expresión — eje','Co-expression agent — axis')} {html.escape(summary.get('axis_gene',''))}</h2>"
        f"<p class='dis'>{html.escape(_disclaimer())}</p>"
        f"<p>{html.escape(str(summary.get('dataset','')))} · APA={summary.get('n_apa')} "
        f"vs normal={summary.get('n_normal')} · pacientes={summary.get('n_patients')} · "
        f"EXPERT={counts['EXPERT-REVIEW-READY']} AMBER={counts['AMBER-HYPOTHESIS']} "
        f"WEAK={counts['WEAK-HYPOTHESIS']} DISCARD={counts['DISCARD-HYPOTHESIS']} · lab-ready=0</p>"
        "<table><tr><th>Gen</th><th>Hipótesis</th><th>Ligadura (0-100)</th>"
        "<th>r vs eje</th><th>linkage</th><th>APA-normal log2</th><th>coef modelo</th></tr>"
        + "".join(rows) + "</table>"
        "<div class='gap'><b>Expansión pendiente (dato externo):</b> "
        f"{html.escape(str(exp.get('what','')))}<br>"
        f"<i>Bloqueo:</i> {html.escape(str(exp.get('blocker','')))}<br>"
        f"<i>Recurso:</i> {html.escape(str(exp.get('resource','')))}</div>"
        "</body></html>")


def build_branch_status() -> dict:
    """Bloque resumido para dynamic_map/status_builder. LEE el reporte cacheado."""
    if not SUMMARY.exists():
        return {
            "status": "NOT_STARTED",
            "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0, "excluded": 0},
            "readiness_score": 0.0, "best_candidate": None,
            "main_blocker": ("Agente de co-expresión aún no corrido. Ejecuta el paso "
                             "'Expandir hipótesis (co-expresión)'."),
            "next_action": "python -m branches.coexpression_hypothesis",
        }
    try:
        data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"status": "NOT_STARTED", "candidate_counts": {"generated": 0,
                "primary": 0, "reserve": 0, "excluded": 0}, "readiness_score": 0.0,
                "best_candidate": None, "main_blocker": "reporte ilegible",
                "next_action": "re-correr el agente"}
    cands = data.get("candidates", [])
    counts = data.get("counts", {})
    if not data.get("available"):
        return {"status": "DATA_GAP",
                "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0, "excluded": 0},
                "readiness_score": 0.0, "best_candidate": None,
                "main_blocker": data.get("reason", "GSE64957 no disponible"),
                "next_action": "Conseguir GSE64957 + probe-map; re-correr el agente."}
    best = cands[0]["gene"] if cands else None
    reserve = counts.get("EXPERT-REVIEW-READY", 0) + counts.get("AMBER-HYPOTHESIS", 0)
    top_score = cands[0]["axis_linkage_score"] if cands else 0.0
    return {
        "status": "DATA_AVAILABLE",
        "candidate_counts": {"generated": counts.get("generated", 0), "primary": 0,
                             "reserve": reserve, "excluded": counts.get("DISCARD-HYPOTHESIS", 0)},
        "readiness_score": float(top_score),
        "best_candidate": best,
        "main_blocker": (
            "Co-expresión con el eje CYP11B2 = CORRELACIÓN, no presentación ni "
            "causalidad. 0 lab-ready. Expansión genome-wide pendiente (anotación "
            "GPL10739 completa) + IHC + 2do dataset + revisión experta."),
        "next_action": (
            "Usar las hipótesis ligadas al eje para priorizar revisión experta. "
            "NO declarar validado: correlación no es presentación."),
    }


def write_genome_wide_reports(top_n: int | None = None, min_abs_corr: float | None = None,
                              only_new: bool = True, fdr_alpha: float | None = None) -> dict:
    """Barrido genome-wide (opt-in, pesado). Escribe summary/csv/html separados.
    Requiere fetch_platform corrido antes (mapa completo GPL10739).
    Los parametros (top_n del embudo, min_abs_corr, fdr_alpha) son CONFIGURABLES desde
    la GUI (workflow_config.json); si no se pasan, se leen de ahi con defaults seguros.
    top_n por defecto = 120 (embudo AMPLIO): no perder candidatos robustos mas abajo;
    la triple-replicacion + gates filtran despues. Mas hipotesis a revisar, sin inflar."""
    from .genome_wide import compute as gw_compute
    from branches.workflow_config import get as _wf
    if top_n is None:
        top_n = _wf("genome_wide_top_n")
    if min_abs_corr is None:
        min_abs_corr = _wf("genome_wide_min_abs_corr")
    if fdr_alpha is None:
        fdr_alpha = _wf("genome_wide_fdr_alpha")
    result = gw_compute(top_n=top_n, min_abs_corr=min_abs_corr, only_new=only_new,
                        fdr_alpha=fdr_alpha)
    REPORTS.mkdir(parents=True, exist_ok=True)
    cands = result.get("candidates", [])
    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(
            ("Señal in silico. Barrido GENOME-WIDE de co-expresión con el eje CYP11B2 "
             "sobre GSE64957 (todo el transcriptoma, no sólo la semilla). Es "
             "CORRELACIÓN, no presentación. Cada candidato lleva q-valor (FDR "
             "Benjamini-Hochberg): ampliar el abanico SIN ruido escondido. NUNCA lab-ready."),
            ("In-silico signal. GENOME-WIDE co-expression scan with the CYP11B2 axis over "
             "GSE64957 (the whole transcriptome, not just the seed). It is CORRELATION, "
             "not presentation. Each candidate carries a q-value (Benjamini-Hochberg FDR): "
             "widen the funnel WITHOUT hidden noise. NEVER lab-ready.")),
        "available": result.get("available", False),
        "reason": result.get("reason", ""),
        "axis_gene": result.get("axis_gene", AXIS_GENE),
        "dataset": result.get("dataset", ""),
        "n_apa": result.get("n_apa"),
        "n_normal": result.get("n_normal"),
        "n_genes_scanned": result.get("n_genes_scanned"),
        "n_genes_tested": result.get("n_genes_tested"),
        "min_abs_corr": result.get("min_abs_corr"),
        "fdr_alpha": result.get("fdr_alpha"),
        "n_candidates_raw": result.get("n_candidates_raw"),
        "n_fdr_significant": result.get("n_fdr_significant"),
        "only_new_vs_seed": result.get("only_new_vs_seed"),
        "candidates": cands,
    }
    GW_SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                          encoding="utf-8")
    cols = ["gene", "hypothesis_status", "axis_linkage_score", "axis_correlation",
            "p_value", "q_value", "fdr_significant",
            "linkage", "apa_vs_normal_log2", "is_novel_vs_seed"]
    with GW_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in cands:
            w.writerow(r)
    GW_HTML.write_text(_gw_html(summary, cands), encoding="utf-8")
    return {"summary": str(GW_SUMMARY), "csv": str(GW_CSV), "html": str(GW_HTML),
            "n_candidates": len(cands), "available": result.get("available", False),
            "reason": result.get("reason", "")}


def _gw_html(summary: dict, cands: list[dict]) -> str:
    if not summary.get("available"):
        return ("<!doctype html><html><head><meta charset='utf-8'>"
                "<title>Genome-wide Co-expression</title></head>"
                "<body style='font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:18px'>"
                f"<h2>{L('Barrido genome-wide — sin datos','Genome-wide scan — no data')}</h2>"
                f"<p>{html.escape(summary.get('reason',''))}</p></body></html>")
    rows = []
    for r in cands:
        sig = "✓" if r.get("fdr_significant") else "·"
        sig_color = "#1e8449" if r.get("fdr_significant") else "#7f8c8d"
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['gene'])}</td>"
            f"<td style='color:{_color(r['hypothesis_status'])};font-weight:bold'>{r['hypothesis_status']}</td>"
            f"<td>{r['axis_linkage_score']}</td>"
            f"<td>{r['axis_correlation']}</td>"
            f"<td>{r.get('p_value','')}</td>"
            f"<td><b>{r.get('q_value','')}</b></td>"
            f"<td style='color:{sig_color};font-weight:bold'>{sig}</td>"
            f"<td>{r['apa_vs_normal_log2']}</td>"
            "</tr>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Genome-wide Co-expression</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:13px;text-align:left}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}</style></head><body>"
        f"<h2>{L('Barrido GENOME-WIDE de co-expresión — eje','GENOME-WIDE co-expression scan — axis')} {html.escape(summary.get('axis_gene',''))}</h2>"
        f"<p class='dis'>{html.escape(summary.get('disclaimer',''))}</p>"
        f"<p>{html.escape(str(summary.get('dataset','')))} · genes barridos="
        f"{summary.get('n_genes_scanned')} · testeados={summary.get('n_genes_tested')} · "
        f"APA={summary.get('n_apa')} vs normal={summary.get('n_normal')} · "
        f"|r|>={summary.get('min_abs_corr')} · <b>FDR-significativos (q&lt;"
        f"{summary.get('fdr_alpha')})={summary.get('n_fdr_significant')}</b> · "
        f"mostrados={len(cands)} · lab-ready=0</p>"
        "<table><tr><th>Gen (nuevo)</th><th>Hipótesis</th><th>Ligadura (0-100)</th>"
        "<th>r vs eje</th><th>p-valor</th><th>q-valor (FDR)</th><th>sig.</th>"
        "<th>APA-normal log2</th></tr>"
        + "".join(rows) + "</table></body></html>")


def run_default() -> dict:
    return write_reports()


def write_module_reports(module_k: int = 60, min_abs_corr: float = 0.5,
                         fdr_alpha: float = 0.10) -> dict:
    """Eje DENOISED (module eigengene). Escribe summary JSON + HTML.
    Reporta el MÓDULO (eje co-expresado, contexto) y el descubrimiento NO-módulo
    (honesto, con FDR). Requiere fetch_platform corrido antes."""
    from .genome_wide import compute_module
    result = compute_module(top_n=40, module_k=module_k, min_abs_corr=min_abs_corr,
                            fdr_alpha=fdr_alpha)
    REPORTS.mkdir(parents=True, exist_ok=True)
    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(
            ("Señal in silico. EJE DENOISED (module eigengene, estilo WGCNA): el eje de "
             "enfermedad se promedia sobre el módulo co-expresado con CYP11B2 para reducir "
             "ruido de muestra pequeña. El MÓDULO es contexto (sus miembros definen el eje, "
             "no son hallazgos nuevos). Los 'candidates' son genes FUERA del módulo "
             "(descubrimiento honesto con FDR). CORRELACIÓN, no presentación. NUNCA lab-ready."),
            ("In-silico signal. DENOISED AXIS (module eigengene, WGCNA-style): the disease "
             "axis is averaged over the module co-expressed with CYP11B2 to reduce "
             "small-sample noise. The MODULE is context (its members define the axis, they "
             "are not new findings). The 'candidates' are genes OUTSIDE the module (honest "
             "FDR discovery). CORRELATION, not presentation. NEVER lab-ready.")),
        **{k: result.get(k) for k in (
            "available", "reason", "mode", "axis_gene", "module_size", "module_k",
            "module_genes", "module_note", "dataset", "n_apa", "n_normal",
            "n_genes_scanned", "n_genes_tested", "min_abs_corr", "fdr_alpha",
            "n_candidates_raw", "n_fdr_significant", "only_new_vs_seed")},
        "candidates": result.get("candidates", []),
    }
    MOD_SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                           encoding="utf-8")
    MOD_HTML.write_text(_mod_html(summary), encoding="utf-8")
    return {"summary": str(MOD_SUMMARY), "html": str(MOD_HTML),
            "available": result.get("available", False),
            "reason": result.get("reason", ""),
            "module_size": result.get("module_size", 0),
            "n_fdr_significant": result.get("n_fdr_significant", 0)}


def _mod_html(summary: dict) -> str:
    if not summary.get("available"):
        return ("<!doctype html><html><head><meta charset='utf-8'>"
                "<title>Module eigengene</title></head>"
                "<body style='font-family:Segoe UI;background:#0b1220;color:#e2e8f0;padding:18px'>"
                f"<h2>{L('Eje denoised — sin datos','Denoised axis — no data')}</h2>"
                f"<p>{html.escape(summary.get('reason',''))}</p></body></html>")
    mod = ", ".join(summary.get("module_genes", [])[:40])
    crows = []
    for r in summary.get("candidates", [])[:25]:
        crows.append(
            "<tr>"
            f"<td>{html.escape(str(r['gene']))}</td>"
            f"<td>{r['axis_correlation']}</td>"
            f"<td>{r.get('p_value','')}</td><td><b>{r.get('q_value','')}</b></td>"
            f"<td>{'✓' if r.get('fdr_significant') else '·'}</td>"
            f"<td>{r['apa_vs_normal_log2']}</td></tr>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Module eigengene — disease axis (denoised)</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:12px;text-align:left}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}"
        ".mod{background:#0f172a;border:1px solid #1e3a5f;padding:10px;border-radius:6px;margin:10px 0}</style>"
        "</head><body>"
        f"<h2>{L('Eje de enfermedad DENOISED (module eigengene) —','DENOISED disease axis (module eigengene) —')} {html.escape(summary.get('axis_gene',''))}</h2>"
        f"<p class='dis'>{html.escape(summary.get('disclaimer',''))}</p>"
        f"<div class='mod'><b>MÓDULO del eje ({summary.get('module_size')} genes, contexto — "
        "co-expresados con CYP11B2; NO son hallazgos nuevos):</b><br>" + html.escape(mod) + "</div>"
        f"<p>genes fuera del módulo testeados={summary.get('n_genes_tested')} · "
        f"<b>FDR-significativos fuera del módulo (q&lt;{summary.get('fdr_alpha')})="
        f"{summary.get('n_fdr_significant')}</b> (honesto). Si es 0: el límite es el "
        "tamaño muestral (n pequeño), no el método.</p>"
        "<h3>Descubrimiento fuera del módulo (top 25)</h3>"
        "<table><tr><th>Gen</th><th>r vs eje</th><th>p</th><th>q (FDR)</th><th>sig.</th>"
        "<th>APA-normal log2</th></tr>" + "".join(crows) + "</table></body></html>")
