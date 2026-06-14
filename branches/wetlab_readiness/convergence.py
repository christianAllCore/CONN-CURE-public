"""convergence.py — Candidatos por CONVERGENCIA de evidencia independiente.

Cruza las salidas de los agentes de descubrimiento y puntua cada gen por cuantos
TIPOS de evidencia INDEPENDIENTE lo apoyan. Un candidato apoyado por varias lineas
independientes es MEJOR (menos probable que sea ruido) que uno con una sola — sin
inflar nada: la convergencia de evidencia independiente baja la tasa de falsos.

Tipos de evidencia (independientes entre si):
  1) co_expression  — ligado al eje CYP11B2 (genome-wide r fuerte y/o en el módulo
                      denoised eigengene).
  2) differential   — sube en APA vs adrenal normal (apa_vs_normal_log2 > 0).
  3) safety_screen  — pasa el cribado de seguridad genome-wide (off-target GTEx bajo +
                      superficie accesible UniProt + dirección correcta).
  4) public_evidence— tiene evidencia pública disponible para revisión (GTEx/UniProt).

REGLA DURA: correlación/cribado computacional, NO presentación ni causalidad. NUNCA
lab-ready. Convergencia alta = PRIORIDAD para revisión experta + evidencia externa,
no probabilidad de éxito. Aditivo; no toca multiagente_conn ni el scorer.
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY = REPORTS / "convergence_summary.json"
HTML_OUT = REPORTS / "convergence_report.html"

CX = HERE.parent / "coexpression_hypothesis" / "reports"
GW_SUMMARY = CX / "coexpression_genomewide_summary.json"
GATES_SUMMARY = CX / "genomewide_gates_summary.json"
MODULE_SUMMARY = CX / "coexpression_module_summary.json"
EV_SUMMARY = CX / "genomewide_external_evidence_summary.json"

DISCLAIMER = (
    "Señal in silico. CONVERGENCIA de evidencia INDEPENDIENTE (co-expresión + "
    "diferencial + cribado de seguridad + evidencia pública) sobre los candidatos "
    "genome-wide. Más líneas independientes = candidato más sólido (menos ruido), "
    "NO mayor probabilidad de éxito. CORRELACIÓN/cribado, no presentación. NUNCA "
    "lab-ready: el desbloqueo real sigue siendo evidencia externa (2do dataset → "
    "contraste → IHC → MS)."
)


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def compute() -> dict:
    gw = _load(GW_SUMMARY)
    if not gw.get("candidates"):
        return {"available": False,
                "reason": ("Faltan resultados genome-wide. Corre primero el barrido "
                           "(--fetch-platform --genome-wide) y el cribado/módulo."),
                "candidates": []}
    gates = _load(GATES_SUMMARY)
    module = _load(MODULE_SUMMARY)
    ev = _load(EV_SUMMARY)
    # 5a linea independiente: confirmacion en un 2do dataset APA independiente.
    try:
        from branches.apa_predictive_model.cross_dataset import FLAT, load_second_dataset
        second = load_second_dataset()
    except Exception:
        second, FLAT = {}, 0.15

    gw_by = {str(c.get("gene", "")).upper(): c for c in gw.get("candidates", [])}
    gate_pass = {str(c.get("gene", "")).upper()
                 for c in gates.get("candidates", [])
                 if c.get("gate_verdict") == "PASSES-SCREENING"}
    gate_weak = {str(c.get("gene", "")).upper()
                 for c in gates.get("candidates", [])
                 if c.get("gate_verdict") == "WEAKENED-AT-GATES"}
    module_set = {str(g).upper() for g in module.get("module_genes", [])}
    ev_avail = {str(c.get("gene", "")).upper()
                for c in ev.get("candidates", [])
                if (c.get("axes_available", 0) or 0) >= 1}

    rows = []
    for gene, c in gw_by.items():
        score = c.get("axis_linkage_score", 0) or 0
        diff = c.get("apa_vs_normal_log2", 0) or 0
        lines = []
        # 1) co-expresión (fuerte y/o en módulo)
        if score >= 45 or gene in module_set:
            lines.append("co_expression")
        # 2) diferencial positivo
        if diff > 0:
            lines.append("differential")
        # 3) cribado de seguridad
        if gene in gate_pass:
            lines.append("safety_screen")
        # 4) evidencia pública disponible
        if gene in ev_avail:
            lines.append("public_evidence")
        # 5) confirmado en un 2do dataset independiente (misma dirección, UP en APA)
        d2 = second.get(gene)
        cross_ok = (d2 is not None and abs(d2) >= FLAT and d2 > 0 and diff > 0)
        if cross_ok:
            lines.append("cross_dataset")

        conv = len(lines)
        if conv >= 5:
            tier = "STRONG-CONVERGENCE"
        elif conv >= 3:
            tier = "MODERATE-CONVERGENCE"
        else:
            tier = "WEAK-CONVERGENCE"
        rows.append({
            "gene": gene,
            "convergence_score": conv,
            "convergence_tier": tier,
            "evidence_lines": lines,
            "axis_linkage_score": score,
            "apa_vs_normal_log2": diff,
            "in_module": gene in module_set,
            "safety_screen": ("PASS" if gene in gate_pass else
                              "WEAKENED" if gene in gate_weak else "fail/na"),
            "public_evidence": gene in ev_avail,
            "cross_dataset_confirmed": cross_ok,
            "cross_dataset_log2": d2,
            "lab_ready": False,
            "note": ("Convergencia de evidencia independiente; mayor = más sólido para "
                     "REVISIÓN, NO lab-ready ni presentación demostrada."),
        })
    rows.sort(key=lambda r: (-r["convergence_score"], -(r["axis_linkage_score"] or 0),
                             r["gene"]))
    counts = {
        "generated": len(rows),
        "STRONG-CONVERGENCE": sum(1 for r in rows if r["convergence_tier"] == "STRONG-CONVERGENCE"),
        "MODERATE-CONVERGENCE": sum(1 for r in rows if r["convergence_tier"] == "MODERATE-CONVERGENCE"),
        "WEAK-CONVERGENCE": sum(1 for r in rows if r["convergence_tier"] == "WEAK-CONVERGENCE"),
        "lab_ready": 0,
    }
    return {"available": True, "counts": counts, "candidates": rows}


def write_reports(result: Optional[dict] = None) -> dict:
    result = result or compute()
    REPORTS.mkdir(parents=True, exist_ok=True)
    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": DISCLAIMER,
        "available": result.get("available", False),
        "reason": result.get("reason", ""),
        "counts": result.get("counts", {}),
        "candidates": result.get("candidates", []),
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_OUT.write_text(_html(summary), encoding="utf-8")
    return {"summary": str(SUMMARY), "html": str(HTML_OUT),
            "counts": summary["counts"], "available": summary["available"],
            "reason": summary["reason"]}


def _html(summary: dict) -> str:
    if not summary.get("available"):
        return ("<!doctype html><html><head><meta charset='utf-8'><title>Convergence</title>"
                "</head><body style='font-family:Segoe UI;background:#0b1220;color:#e2e8f0;"
                f"padding:18px'><h2>Convergencia — sin datos</h2><p>{summary.get('reason','')}"
                "</p></body></html>")
    rows = []
    for r in summary["candidates"][:30]:
        col = {"STRONG-CONVERGENCE": "#1e8449", "MODERATE-CONVERGENCE": "#d68910"}.get(
            r["convergence_tier"], "#7f8c8d")
        rows.append(
            "<tr>"
            f"<td>{r['gene']}</td>"
            f"<td style='color:{col};font-weight:bold'>{r['convergence_score']}/5 · {r['convergence_tier']}</td>"
            f"<td>{', '.join(r['evidence_lines'])}</td>"
            f"<td>{r['axis_linkage_score']}</td><td>{r['apa_vs_normal_log2']}</td>"
            f"<td>{r['safety_screen']}</td></tr>")
    c = summary["counts"]
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Convergence candidates</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:12px;text-align:left}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}</style></head><body>"
        "<h2>Candidatos por CONVERGENCIA de evidencia independiente</h2>"
        f"<p class='dis'>{summary.get('disclaimer','')}</p>"
        f"<p><b>STRONG (4/4)={c.get('STRONG-CONVERGENCE',0)}</b> · "
        f"MODERATE (3/4)={c.get('MODERATE-CONVERGENCE',0)} · "
        f"WEAK={c.get('WEAK-CONVERGENCE',0)} · lab-ready=0</p>"
        "<table><tr><th>Gen</th><th>Convergencia</th><th>Líneas de evidencia</th>"
        "<th>Co-expr (eje)</th><th>APA-normal log2</th><th>Cribado seguridad</th></tr>"
        + "".join(rows) + "</table></body></html>")


def main(argv: list[str]) -> int:
    out = write_reports()
    if not out.get("available"):
        print(f"[convergence] no disponible: {out.get('reason')}")
        return 1
    c = out["counts"]
    print(f"[convergence] reportes:\n  {out['summary']}\n  {out['html']}")
    print(f"[convergence] {c['generated']} candidatos: "
          f"STRONG(4/4)={c['STRONG-CONVERGENCE']} MODERATE(3/4)={c['MODERATE-CONVERGENCE']} "
          f"WEAK={c['WEAK-CONVERGENCE']} | lab-ready=0")
    import json as _json
    s = _json.loads(Path(out["summary"]).read_text(encoding="utf-8"))
    top = [r for r in s["candidates"] if r["convergence_tier"] == "STRONG-CONVERGENCE"]
    if top:
        print("[convergence] STRONG (4/4 líneas independientes): "
              + ", ".join(r["gene"] for r in top))
    print("[convergence] Convergencia = más sólido para REVISIÓN, NO lab-ready ni presentación.")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
