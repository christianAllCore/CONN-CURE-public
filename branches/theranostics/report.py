"""Orquestación + reportes de la rama Teranóstica.

Flujo: descubrir blanco superficial -> filtrar surfaceome -> buscar ligando
-> safety gates -> score (diagnóstico-primero) -> ranking -> cartera.

Ejecutar:
    python -m branches.theranostics.report

Produce JSON/CSV/HTML en branches/theranostics/reports/ y un
`build_branch_status()` que el Dynamic Map consume para la ruta "theranostics".
"""
from __future__ import annotations
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .target_discovery import load_targets
from .ligand_finder import load_ligands, best_ligand
from .safety import evaluate_target_safety
from .scorer import score_candidate
from .._common.safety_gate_base import GateStatus

HERE = Path(__file__).resolve().parent
EXAMPLES_DIR = HERE / "examples"
REPORTS_DIR = HERE / "reports"
SUMMARY_PATH = REPORTS_DIR / "theranostic_summary.json"

DISCLAIMER = (
    "Computational hypothesis-generating signal only. GREEN = passed current "
    "computational filters; it is NOT laboratory-ready and NOT biologically "
    "validated. No biological presentation/efficacy is claimed; no doses, "
    "synthesis or actionable protocols are produced. Expert review and wet-lab "
    "validation required. Window = differential contrast APA vs normal adrenal "
    "(same-tissue), not absolute absence."
)

CSV_COLUMNS = [
    "candidate_id", "gene", "subcellular_location", "surface_accessible",
    "ligand", "ligand_modality", "ligand_evidence", "apa_vs_normal_log2",
    "theranostic_readiness", "imaging_status", "delivery_status",
    "silencing_status", "ablation_status", "safety_color", "window_status",
    "coverage", "THERANOSTIC_FEASIBILITY_SCORE", "main_blocker",
]


def _fold(r: dict) -> float | None:
    try:
        return float(r.get("apa_vs_normal_log2"))
    except (TypeError, ValueError):
        return None


def _row_blocker(results) -> str:
    """Razón del peor gate no-verde; si todo verde, blocker estándar."""
    worst = GateStatus.worst_of([r.status for r in results])
    if worst == GateStatus.GREEN:
        return "Sin bloqueo critico in silico; requiere validacion en tejido APA."
    for r in results:
        if r.status == worst:
            return r.reason
    return "Bloqueo no especificado."


def analyze(targets_path: str | Path, ligands_path: str | Path) -> dict[str, Any]:
    targets = load_targets(targets_path)
    ligands_by_target = load_ligands(ligands_path)

    rows: list[dict[str, Any]] = []
    for t in targets:
        ligs = ligands_by_target.get(t.get("target_id", ""), [])
        bl = best_ligand(ligs)
        worst, results = evaluate_target_safety(t)
        gates = {r.gate_name: r.status for r in results}
        sc = score_candidate(t, bl, gates)
        row = {
            "candidate_id": t.get("target_id", ""),
            "gene": t.get("gene", ""),
            "protein_name": t.get("protein_name", ""),
            "subcellular_location": t.get("subcellular_location", ""),
            "surface_accessible": bool(t.get("surface_accessible", False)),
            "apa_enriched": bool(t.get("apa_enriched", False)),
            "apa_vs_normal_log2": t.get("apa_vs_normal_log2"),
            "ligand": bl.get("ligand_name", "") if bl else "",
            "ligand_modality": bl.get("modality", "none") if bl else "none",
            "radio_label": bl.get("radio_label_feasible", "none") if bl else "none",
            "THERANOSTIC_FEASIBILITY_SCORE": sc["THERANOSTIC_FEASIBILITY_SCORE"],
            "maturity_level": sc["maturity_level"],
            "main_blocker": _row_blocker(results),
            "gate_results": [r.to_dict() for r in results],
            "sub_scores": sc["sub_scores"],
        }
        for k in ("use_case", "safety_color", "window_status", "imaging_status",
                  "delivery_status", "silencing_status", "ablation_status",
                  "theranostic_readiness", "coverage", "ligand_evidence"):
            row[k] = sc[k]
        rows.append(row)

    rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    rows.sort(key=lambda r: (rank.get(r["theranostic_readiness"], 9),
                             -float(r["THERANOSTIC_FEASIBILITY_SCORE"])))

    # PRIMARY estricto: imagen GREEN + sin off-target RED + ligando FUERTE +
    # CONTRASTE APA vs adrenal normal >= 0.5 log2. "Alto en APA" no basta.
    def _strong(r):
        return r["ligand_evidence"] in {"clinical_tracer", "measured_binding"}
    primary = [r for r in rows
               if r["imaging_status"] == "GREEN" and r["safety_color"] != "RED"
               and _strong(r) and (_fold(r) is not None and _fold(r) >= 0.5)]
    excluded = [r for r in rows
                if r["safety_color"] in {"RED", "BLACK"} or r["imaging_status"] == "RED"]
    reserve = [r for r in rows if r not in primary and r not in excluded]

    # "Que falta" / "Accion" DINAMICO y en ESPANOL segun el estado real de datos.
    has_geo = any(str(r.get("apa_vs_normal_log2") or "").strip() for r in rows)
    best = rows[0]["gene"] if rows else "-"
    if not has_geo:
        gap = ("Faltan datos reales. Corre los pasos (GTEx, UniProt, GSE64957) "
               "con el boton 'Ejecutar pasos' y luego 'Actualizar mapa'.")
        action = "Ejecutar pasos -> Actualizar mapa."
    elif len(primary) == 0:
        gap = (f"Pasos computacionales COMPLETOS (GTEx + UniProt + GSE64957). "
               f"0 candidatos primarios: ningun blanco tiene a la vez ventana "
               f"fuerte (APA vs ZG/ZF >= 0.5 log2), ligando clinico/medido e "
               f"internalizacion verificada. Mejor hipotesis de imagen: {best}. "
               f"Lo que falta ya NO es computacional: es validacion experimental.")
        action = ("Computacional hecho. Siguiente paso = experto/laboratorio "
                  "(LC-MS / internalizacion / tejido APA). Opcional in silico: "
                  "sumar mas datasets con 'import_apa'. Senal in silico, NO validacion.")
    else:
        gap = (f"{len(primary)} candidato(s) primario(s) (mejor: {best}). "
               "Falta confirmacion experimental por experto (no es validacion).")
        action = "Enviar cartera diagnostico-primero a revision experta."

    return {
        "branch": "theranostics",
        "candidate_rows": rows,
        "portfolio": {
            "generated": len(rows),
            "primary": len(primary),
            "reserve": len(reserve),
            "excluded": len(excluded),
            "documented": len(rows),
        },
        "main_data_gap": gap,
        "next_action": action,
        "diagnostic_first": True,
    }


def run_example_analysis() -> dict[str, Any]:
    return analyze(EXAMPLES_DIR / "synthetic_targets.csv",
                   EXAMPLES_DIR / "synthetic_ligands.csv")


def run_literature_seed_analysis() -> dict[str, Any]:
    return analyze(EXAMPLES_DIR / "literature_seed_targets.csv",
                   EXAMPLES_DIR / "literature_seed_ligands.csv")


def run_default_analysis() -> dict[str, Any]:
    """Precedencia: datos GTEx importados (real_targets.csv) > semilla > sintético."""
    seed_l = EXAMPLES_DIR / "literature_seed_ligands.csv"
    real_t = EXAMPLES_DIR / "real_targets.csv"
    seed_t = EXAMPLES_DIR / "literature_seed_targets.csv"
    if real_t.exists() and seed_l.exists():
        return analyze(real_t, seed_l)
    if seed_t.exists() and seed_l.exists():
        return analyze(seed_t, seed_l)
    return run_example_analysis()


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in CSV_COLUMNS})


def _html_report(summary: dict[str, Any]) -> str:
    tr = []
    for row in summary.get("candidate_rows", []):
        tr.append(
            "<tr>"
            f"<td>{row.get('gene','')}</td>"
            f"<td>{row.get('theranostic_readiness','')}</td>"
            f"<td>{row.get('apa_vs_normal_log2','')}</td>"
            f"<td>{row.get('ligand','')} [{row.get('ligand_evidence','')}]</td>"
            f"<td>{row.get('imaging_status','')}</td>"
            f"<td>{row.get('delivery_status','')}</td>"
            f"<td>{row.get('silencing_status','')}</td>"
            f"<td>{row.get('safety_color','')}</td>"
            f"<td>{row.get('coverage','')}</td>"
            f"<td>{row.get('main_blocker','')}</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>APA Theranostic Target Portfolio</title></head>
<body>
<h1>APA Theranostic Target Discovery</h1>
<p><b>{DISCLAIMER}</b></p>
<p>Main data gap: {summary.get('main_data_gap','')}</p>
<table border="1" cellpadding="4" cellspacing="0">
<thead><tr><th>Gene</th><th>Readiness</th><th>APA-vs-normal log2</th><th>Ligand [evidence]</th>
<th>Imaging</th><th>Delivery</th><th>Silencing</th><th>Off-target</th>
<th>Coverage</th><th>Main blocker</th></tr></thead>
<tbody>{''.join(tr)}</tbody>
</table>
</body></html>"""


def write_reports(analysis: dict[str, Any],
                  out_dir: str | Path = REPORTS_DIR) -> dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = {**analysis,
               "generated_at": datetime.now().isoformat(timespec="seconds"),
               "disclaimer": DISCLAIMER}
    json_path = out / "theranostic_summary.json"
    csv_path = out / "theranostic_portfolio.csv"
    html_path = out / "theranostic_report.html"
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                         encoding="utf-8")
    _write_csv(csv_path, analysis.get("candidate_rows", []))
    html_path.write_text(_html_report(summary), encoding="utf-8")
    return {"json": str(json_path), "csv": str(csv_path), "html": str(html_path)}


def build_branch_status(summary_path: str | Path = SUMMARY_PATH) -> dict[str, Any]:
    """Bloque de estado para el Dynamic Map (ruta 'theranostics')."""
    p = Path(summary_path)
    if not p.exists():
        return {
            "status": "NOT_STARTED",
            "readiness_score": 0.0,
            "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0,
                                 "documented": 0, "excluded": 0},
            "safety": {"green": 0, "amber": 0, "red": 0, "black": 0},
            "best_candidate": "",
            "main_blocker": "Theranostic engine ready; run synthetic analysis.",
            "next_action": "python -m branches.theranostics.report",
            "evidence_completeness": 10.0,
            "validation_requirement": "Surface-target expression in APA vs normal adrenal.",
        }
    data = json.loads(p.read_text(encoding="utf-8"))
    rows = data.get("candidate_rows", [])
    port = data.get("portfolio", {})
    safety = {"green": 0, "amber": 0, "red": 0, "black": 0}
    for row in rows:
        color = str(row.get("safety_color", "GRAY")).lower()
        if color in safety:
            safety[color] += 1
    best = max(rows, key=lambda r: float(r.get("THERANOSTIC_FEASIBILITY_SCORE", 0) or 0),
               default={})
    return {
        "status": "DATA_AVAILABLE" if rows else "NOT_STARTED",
        "readiness_score": float(best.get("THERANOSTIC_FEASIBILITY_SCORE", 0) or 0),
        "candidate_counts": {
            "generated": port.get("generated", len(rows)),
            "primary": port.get("primary", 0),
            "reserve": port.get("reserve", 0),
            "documented": port.get("documented", len(rows)),
            "excluded": port.get("excluded", 0),
        },
        "safety": safety,
        "best_candidate": best.get("candidate_id", ""),
        "main_blocker": data.get("main_data_gap", ""),
        "next_action": data.get("next_action", ""),
        "last_change": data.get("generated_at", ""),
        "evidence_completeness": 35.0 if rows else 10.0,
        "validation_requirement": (
            "Surface-target expression in APA vs normal adrenal + ligand "
            "binding require experimental confirmation."
        ),
    }


if __name__ == "__main__":
    import sys
    mode = sys.argv[1] if len(sys.argv) > 1 else "default"
    if mode == "synthetic":
        analysis = run_example_analysis()
    elif mode == "seed":
        analysis = run_literature_seed_analysis()
    else:
        analysis = run_default_analysis()
    paths = write_reports(analysis)
    print(json.dumps(paths, indent=2))
