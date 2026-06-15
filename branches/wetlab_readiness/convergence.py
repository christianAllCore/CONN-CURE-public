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
  5) cross_dataset  — confirmado en >=1 dataset APA independiente (2do GSE156931 Illumina,
                      3ro GSE60042 Agilent; misma dirección, UP en APA). La replicación es
                      la evidencia mas fuerte vs ruido.

TIER honesto: STRONG = 5/5 (incluye safety-PASS limpio). Con el techo de datos actual
(ningun candidato pasa el gate limpio) STRONG suele ser 0 y se mantiene asi A PROPOSITO
(no se infla). Para no perder los mejores candidatos cuando STRONG esta vacio se marca:
  - REPLICATED-SURVIVOR = replicado en >=1 dataset + sobrevive el gate (WEAKENED =
    debilitador blando, NO riesgo duro FAILS) + >=4 lineas.
  - TRIPLE-SURVIVOR (la cima) = confirmado en LOS 3 datasets independientes (primario +
    2do + 3ro) + sobrevive el gate + >=4 lineas. Es el shortlist mas afilado y honesto.
Se ordenan por magnitud. Es PRIORIDAD DE REVISIÓN, no "fuerte" ni lab-ready.

REGLA DURA: correlación/cribado computacional, NO presentación ni causalidad. NUNCA
lab-ready. Convergencia alta = PRIORIDAD para revisión experta + evidencia externa,
no probabilidad de éxito. Aditivo; no toca multiagente_conn ni el scorer.
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY = REPORTS / "convergence_summary.json"
HTML_OUT = REPORTS / "convergence_report.html"

CX = HERE.parent / "coexpression_hypothesis" / "reports"
GW_SUMMARY = CX / "coexpression_genomewide_summary.json"
GATES_SUMMARY = CX / "genomewide_gates_summary.json"
MODULE_SUMMARY = CX / "coexpression_module_summary.json"
EV_SUMMARY = CX / "genomewide_external_evidence_summary.json"


def _disclaimer() -> str:
    return L(
        ("Señal in silico. CONVERGENCIA de evidencia INDEPENDIENTE (co-expresión + "
         "diferencial + cribado de seguridad + evidencia pública + replicación cross-"
         "dataset) sobre los candidatos genome-wide. Más líneas independientes = "
         "candidato más sólido (menos ruido), NO mayor probabilidad de éxito. "
         "CORRELACIÓN/cribado, no presentación. NUNCA lab-ready: el desbloqueo real "
         "sigue siendo evidencia externa (replicación → IHC → MS)."),
        ("In-silico signal. CONVERGENCE of INDEPENDENT evidence (co-expression + "
         "differential + safety screen + public evidence + cross-dataset replication) "
         "over the genome-wide candidates. More independent lines = a more solid "
         "candidate (less noise), NOT a higher chance of success. CORRELATION/screen, "
         "not presentation. NEVER lab-ready: the real unlock is still external evidence "
         "(replication → IHC → MS)."))


# Compatibilidad: algunos consumidores leen el disclaimer como atributo de modulo.
DISCLAIMER = _disclaimer()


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
    # 5a linea independiente: confirmacion en datasets APA independientes (2do GSE156931
    # Illumina, 3ro GSE60042 Agilent). Triple-replicacion = confirmado en AMBOS.
    try:
        from branches.apa_predictive_model.cross_dataset import (
            FLAT, load_second_dataset, load_third_dataset)
        second = load_second_dataset()
        third = load_third_dataset()
    except Exception:
        second, third, FLAT = {}, {}, 0.15

    try:
        from branches.workflow_config import get as _wf
        coexpr_thr = _wf("convergence_coexpr_threshold")
    except Exception:  # noqa: BLE001
        coexpr_thr = 45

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
        if score >= coexpr_thr or gene in module_set:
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
        # 5) confirmado en >=1 dataset independiente (misma dirección, UP en APA).
        d2 = second.get(gene)
        d3 = third.get(gene)
        c2 = (d2 is not None and abs(d2) >= FLAT and d2 > 0 and diff > 0)
        c3 = (d3 is not None and abs(d3) >= FLAT and d3 > 0 and diff > 0)
        n_repl = int(c2) + int(c3)
        cross_ok = n_repl >= 1
        if cross_ok:
            lines.append("cross_dataset")
        # Triple-replicacion: confirmado en AMBOS datasets independientes (2do Y 3ro),
        # ademas de la senal primaria. Es la evidencia anti-ruido mas fuerte disponible.
        triple_replicated = bool(c2 and c3)

        conv = len(lines)
        if conv >= 5:
            tier = "STRONG-CONVERGENCE"
        elif conv >= 3:
            tier = "MODERATE-CONVERGENCE"
        else:
            tier = "WEAK-CONVERGENCE"
        safety_label = ("PASS" if gene in gate_pass else
                        "WEAKENED" if gene in gate_weak else "fail/na")
        # Prioridad honesta cuando STRONG (5/5 con safety-PASS limpio) esta vacio por el
        # techo de datos: replicado + sobrevive el gate (WEAKENED = debilitador blando,
        # NO riesgo duro FAILS) + >=4 lineas. NO es "fuerte" ni lab-ready: es el
        # subconjunto mas revisable. TRIPLE-SURVIVOR (replicado en 2do Y 3ro) es la cima.
        replicated_survivor = bool(cross_ok and safety_label == "WEAKENED" and conv >= 4)
        triple_survivor = bool(triple_replicated and safety_label == "WEAKENED" and conv >= 4)
        rows.append({
            "gene": gene,
            "convergence_score": conv,
            "convergence_tier": tier,
            "replicated_survivor": replicated_survivor,
            "triple_replicated": triple_replicated,
            "triple_survivor": triple_survivor,
            "n_independent_replications": n_repl,
            "evidence_lines": lines,
            "axis_linkage_score": score,
            "apa_vs_normal_log2": diff,
            "in_module": gene in module_set,
            "safety_screen": safety_label,
            "public_evidence": gene in ev_avail,
            "cross_dataset_confirmed": cross_ok,
            "cross_dataset_log2": d2,
            "cross_dataset_log2_3": d3,
            "lab_ready": False,
            "note": ("Convergencia de evidencia independiente; mayor = más sólido para "
                     "REVISIÓN, NO lab-ready ni presentación demostrada."),
        })

    def _gate_rank(r: dict) -> int:
        return {"PASS": 0, "WEAKENED": 1, "fail/na": 2}.get(r["safety_screen"], 3)

    # Orden: 1ro por score (no-creciente); dentro del mismo score, TRIPLE-supervivientes
    # primero, luego replicados-supervivientes, mejor gate y magnitud (eje + replicacion).
    rows.sort(key=lambda r: (
        -r["convergence_score"],
        not r["triple_survivor"],
        not r["replicated_survivor"],
        _gate_rank(r),
        -(r["axis_linkage_score"] or 0),
        -(abs(r["cross_dataset_log2"] or 0) + abs(r.get("cross_dataset_log2_3") or 0)),
        r["gene"],
    ))
    counts = {
        "generated": len(rows),
        "STRONG-CONVERGENCE": sum(1 for r in rows if r["convergence_tier"] == "STRONG-CONVERGENCE"),
        "TRIPLE-REPLICATED": sum(1 for r in rows if r["triple_replicated"]),
        "TRIPLE-SURVIVORS": sum(1 for r in rows if r["triple_survivor"]),
        "REPLICATED-SURVIVORS": sum(1 for r in rows if r["replicated_survivor"]),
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
        "disclaimer": _disclaimer(),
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
                f"padding:18px'><h2>{L('Convergencia — sin datos','Convergence — no data')}</h2>"
                f"<p>{summary.get('reason','')}</p></body></html>")
    rows = []
    for r in summary["candidates"][:30]:
        col = {"STRONG-CONVERGENCE": "#1e8449", "MODERATE-CONVERGENCE": "#d68910"}.get(
            r["convergence_tier"], "#7f8c8d")
        if r.get("triple_survivor"):
            prio = "<span style='color:#34d399;font-weight:bold'>TRIPLE-SURVIVOR</span>"
        elif r.get("triple_replicated"):
            prio = "<span style='color:#34d399'>triple-replicated</span>"
        elif r.get("replicated_survivor"):
            prio = "<span style='color:#38bdf8'>replicated-survivor</span>"
        else:
            prio = "·"
        rows.append(
            "<tr>"
            f"<td>{r['gene']}</td>"
            f"<td style='color:{col};font-weight:bold'>{r['convergence_score']}/5 · {r['convergence_tier']}</td>"
            f"<td>{prio}</td>"
            f"<td>{', '.join(r['evidence_lines'])}</td>"
            f"<td>{r['axis_linkage_score']}</td><td>{r['apa_vs_normal_log2']}</td>"
            f"<td>{r['safety_screen']}</td></tr>")
    c = summary["counts"]
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Convergence candidates</title>"
        "<style>body{font-family:Segoe UI,Arial;background:#0b1220;color:#e2e8f0;padding:18px}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #1e3a5f;padding:6px;font-size:12px;text-align:left}"
        "th{background:#111827;color:#93c5fd}.dis{color:#facc15;font-size:12px}"
        ".leg{color:#94a3b8;font-size:11px}</style></head><body>"
        f"<h2>{L('Candidatos por CONVERGENCIA de evidencia independiente','Candidates by CONVERGENCE of independent evidence')}</h2>"
        f"<p class='dis'>{summary.get('disclaimer','')}</p>"
        f"<p><b>STRONG (5/5)={c.get('STRONG-CONVERGENCE',0)}</b> · "
        f"<b style='color:#34d399'>TRIPLE-SURVIVORS={c.get('TRIPLE-SURVIVORS',0)}</b> "
        f"(triple-replicated={c.get('TRIPLE-REPLICATED',0)}) · "
        f"<span style='color:#38bdf8'>replicated-survivors={c.get('REPLICATED-SURVIVORS',0)}</span> · "
        f"MODERATE (3-4/5)={c.get('MODERATE-CONVERGENCE',0)} · "
        f"WEAK={c.get('WEAK-CONVERGENCE',0)} · lab-ready=0</p>"
        f"<p class='leg'>{L('STRONG exige las 5 líneas incl. safety-PASS limpio (hoy suele ser 0 = techo honesto de los datos). TRIPLE-SURVIVOR = confirmado en LOS 3 datasets independientes (primario + GSE156931 + GSE60042) + sobrevive el gate (WEAKENED) + ≥4 líneas; es la prioridad de REVISIÓN más alta, NO lab-ready ni presentación.', 'STRONG requires all 5 lines incl. a clean safety-PASS (today usually 0 = honest data ceiling). TRIPLE-SURVIVOR = confirmed in ALL 3 independent datasets (primary + GSE156931 + GSE60042) + survives the gate (WEAKENED) + ≥4 lines; it is the highest REVIEW priority, NOT lab-ready nor presentation.')}</p>"
        f"<table><tr><th>{L('Gen','Gene')}</th><th>{L('Convergencia','Convergence')}</th>"
        f"<th>{L('Prioridad','Priority')}</th><th>{L('Líneas de evidencia','Evidence lines')}</th>"
        f"<th>{L('Co-expr (eje)','Co-expr (axis)')}</th><th>{L('APA-normal log2','APA-normal log2')}</th>"
        f"<th>{L('Cribado seguridad','Safety screen')}</th></tr>"
        + "".join(rows) + "</table></body></html>")


def main(argv: list[str]) -> int:
    out = write_reports()
    if not out.get("available"):
        print(f"[convergence] no disponible: {out.get('reason')}")
        return 1
    c = out["counts"]
    print(f"[convergence] reportes:\n  {out['summary']}\n  {out['html']}")
    print(f"[convergence] {c['generated']} candidatos: "
          f"STRONG(5/5)={c['STRONG-CONVERGENCE']} "
          f"TRIPLE-SURVIVORS={c.get('TRIPLE-SURVIVORS',0)} "
          f"(triple-replicated={c.get('TRIPLE-REPLICATED',0)}) "
          f"replicated-survivors={c.get('REPLICATED-SURVIVORS',0)} "
          f"MODERATE(3-4/5)={c['MODERATE-CONVERGENCE']} "
          f"WEAK={c['WEAK-CONVERGENCE']} | lab-ready=0")
    import json as _json
    s = _json.loads(Path(out["summary"]).read_text(encoding="utf-8"))
    triple = [r for r in s["candidates"] if r.get("triple_survivor")]
    if triple:
        print("[convergence] *** TRIPLE-SURVIVORS (confirmados en LOS 3 datasets "
              "independientes + sobreviven el gate): " + ", ".join(r["gene"] for r in triple))
    surv = [r for r in s["candidates"] if r.get("replicated_survivor")]
    if surv:
        print("[convergence] replicated-survivors (>=1 replicacion + gate WEAKENED, "
              "ordenados por magnitud): " + ", ".join(r["gene"] for r in surv[:12]))
    print(f"[convergence] STRONG (5/5) exige ademas safety-PASS limpio; hoy = "
          f"{c['STRONG-CONVERGENCE']} (techo honesto de los datos, NO lab-ready).")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
