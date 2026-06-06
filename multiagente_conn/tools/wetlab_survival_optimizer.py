"""
wetlab_survival_optimizer.py - Prioriza un panel robusto contra attrition wet-lab.

Lee el ultimo Pre-Lab Expansion Package y estima, de forma conservadora, la
probabilidad de que cada candidato sobreviva el embudo:
  binding -> estabilidad -> procesamiento/presentacion -> T-cell -> seguridad

No es validacion biologica ni clinica. Sirve para decidir:
  - cuantos candidatos conviene validar
  - cuales gates desbloquean mas probabilidad por menor esfuerzo
  - que leads necesitan rescate antes de laboratorio

Ejecutable:
    python -m tools.wetlab_survival_optimizer --open
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"
STRUCTURE_REPORTS = RESULTS / "structure_reports"

READY_GATE = "READY_PRELAB_NATIVE"
PENDING_GATE = "NEEDS_BLAST_STEROID_ABC"
REVIEW_PREFIX = "REVIEW"
EXCLUDE_PREFIX = "EXCLUDE"


def latest_json(pattern: str, directory: Path = SESIONES) -> tuple[dict | None, Path | None]:
    files = sorted(
        directory.glob(pattern),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not files:
        return None, None
    try:
        return json.loads(files[0].read_text(encoding="utf-8")), files[0]
    except Exception as exc:
        print(f"[SURVIVAL] Error leyendo {files[0].name}: {exc}")
        return None, files[0]


def to_float(value: Any, default: float = 0.0) -> float:
    if value in (None, "", "None"):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(str(value).replace(",", "."))
        except (TypeError, ValueError):
            return default


def unique_rows(data: dict) -> list[dict]:
    sections = [
        "top20_experimental_screening",
        "top50_reserve",
        "top100_computational_archive",
        "review_required",
    ]
    rows: dict[str, dict] = {}
    for section in sections:
        for row in data.get(section) or []:
            pep = str(row.get("peptide") or "").strip().upper()
            if not pep:
                continue
            old = rows.get(pep)
            if not old or to_float(row.get("prelab_score")) > to_float(old.get("prelab_score")):
                row = dict(row)
                row["_source_section"] = section
                rows[pep] = row
    return list(rows.values())


def load_structure_index() -> dict[str, dict]:
    idx: dict[str, dict] = {}
    if not STRUCTURE_REPORTS.exists():
        return idx
    for path in sorted(STRUCTURE_REPORTS.glob("structure_report_*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        pep = ""
        for chain in (data.get("cadenas") or {}).values():
            if chain.get("tipo") == "PEPTIDO":
                pep = str(chain.get("secuencia") or "").strip().upper()
                break
        if not pep:
            # fallback from filename: structure_report_PEPTIDE_timestamp.json
            parts = path.stem.split("_")
            if len(parts) >= 3:
                pep = parts[2].upper()
        if not pep:
            continue
        current = idx.get(pep)
        if current and path.stat().st_mtime <= current["_mtime"]:
            continue
        interface = data.get("interface") or {}
        idx[pep] = {
            "_mtime": path.stat().st_mtime,
            "path": str(path),
            "verdict": data.get("veredicto_estructural"),
            "peptide_plddt": to_float(data.get("pLDDT_peptido")),
            "interface_pct": to_float(interface.get("cobertura_interface_pct")),
            "ok": (
                data.get("veredicto_estructural") == "ENCAJE_BUENO"
                and to_float(data.get("pLDDT_peptido")) >= 80.0
                and to_float(interface.get("cobertura_interface_pct")) >= 80.0
            ),
        }
    return idx


def clamp(x: float, low: float, high: float) -> float:
    return max(low, min(high, x))


def p_binding(row: dict) -> float:
    ic50 = to_float(row.get("ic50_min_nM"), 999999.0)
    hla = str(row.get("best_allele") or "")
    if not hla:
        return 0.10
    if ic50 <= 50:
        return 0.82
    if ic50 <= 150:
        return 0.68
    if ic50 <= 500:
        return 0.45
    if ic50 <= 1000:
        return 0.25
    return 0.10


def p_stability(row: dict) -> float:
    abc = to_float(row.get("abc_score"), 0.0)
    ic50 = to_float(row.get("ic50_min_nM"), 999999.0)
    if abc >= 60:
        return 0.70
    if abc >= 55:
        return 0.58
    if abc > 0:
        return 0.35
    if ic50 <= 50:
        return 0.45
    if ic50 <= 150:
        return 0.32
    return 0.20


def p_processing(row: dict) -> float:
    abc = to_float(row.get("abc_score"), 0.0)
    length = int(to_float(row.get("length"), 0.0))
    gate = str(row.get("safety_gate") or "")
    if abc >= 60:
        base = 0.48
    elif abc >= 55:
        base = 0.38
    elif abc > 0:
        base = 0.22
    elif gate == READY_GATE:
        base = 0.30
    else:
        base = 0.16
    if length in {9, 10}:
        base += 0.05
    elif length in {8, 11}:
        base += 0.02
    return clamp(base, 0.05, 0.60)


def p_structure(row: dict, structure: dict | None) -> float:
    if not structure:
        return 0.55 if row.get("safety_gate") == READY_GATE else 0.35
    if structure.get("ok"):
        plddt = to_float(structure.get("peptide_plddt"))
        interface = to_float(structure.get("interface_pct"))
        return clamp(0.62 + (plddt - 80.0) * 0.006 + (interface - 80.0) * 0.004, 0.55, 0.82)
    return 0.25


def p_immunogenicity(row: dict) -> float:
    comp = to_float(row.get("composite_wetlab"), 0.0)
    gate = str(row.get("safety_gate") or "")
    if comp >= 65:
        return 0.38
    if comp >= 55:
        return 0.30
    if comp >= 45:
        return 0.22
    if gate == READY_GATE:
        return 0.24
    return 0.14


def p_safety(row: dict) -> float:
    gate = str(row.get("safety_gate") or "")
    send = str(row.get("send_to_lab_allowed") or "").upper()
    if gate == READY_GATE and send == "YES":
        return 0.92
    if gate == PENDING_GATE:
        return 0.35
    if gate.startswith(REVIEW_PREFIX):
        return 0.12
    if gate.startswith(EXCLUDE_PREFIX):
        return 0.01
    return 0.20


def calculate_survival(row: dict, structure_idx: dict[str, dict]) -> dict:
    pep = str(row.get("peptide") or "").strip().upper()
    structure = structure_idx.get(pep)
    probs = {
        "binding": p_binding(row),
        "stability": p_stability(row),
        "processing": p_processing(row),
        "structure": p_structure(row, structure),
        "immunogenicity": p_immunogenicity(row),
        "safety": p_safety(row),
    }
    # Penalizacion conservadora para metadata conflict o no-natural.
    row_class = str(row.get("class") or "")
    if row_class != "NATURAL_PRESENTATION_CANDIDATE":
        probs["safety"] *= 0.05
    if str(row.get("metadata_conflict") or "").upper() == "TRUE":
        probs["safety"] *= 0.15

    survival = 1.0
    for p in probs.values():
        survival *= p
    survival_pct = survival * 100.0

    gate = str(row.get("safety_gate") or "")
    if gate == READY_GATE and not structure:
        next_action = "Generar/importar 3D pMHC si falta; luego IEDB coverage oficial y shortlist wet-lab."
    elif gate == READY_GATE:
        next_action = "Candidato listo para shortlist; confirmar cobertura IEDB y discutir con lab."
    elif gate == PENDING_GATE:
        next_action = "Validar pendiente: BLAST humano + panel esteroidogenico + A+B+C."
    elif gate == "REVIEW_METADATA_CONFLICT":
        next_action = "Resolver metadata gen/mutacion antes de cualquier uso."
    elif gate.startswith(REVIEW_PREFIX):
        next_action = "Revision manual; no enviar hasta resolver riesgo."
    else:
        next_action = "No priorizar."

    return {
        "peptide": pep,
        "gene": row.get("gene"),
        "mutation": row.get("mutation"),
        "family": row.get("family"),
        "length": row.get("length"),
        "hla": row.get("best_allele"),
        "ic50_min_nM": row.get("ic50_min_nM"),
        "abc_score": row.get("abc_score"),
        "safety_gate": gate,
        "send_to_lab_allowed": row.get("send_to_lab_allowed"),
        "prelab_score": row.get("prelab_score"),
        "structure_ok": bool(structure and structure.get("ok")),
        "structure_report": structure.get("path") if structure else "",
        "p_binding": round(probs["binding"], 3),
        "p_stability": round(probs["stability"], 3),
        "p_processing": round(probs["processing"], 3),
        "p_structure": round(probs["structure"], 3),
        "p_immunogenicity": round(probs["immunogenicity"], 3),
        "p_safety": round(probs["safety"], 3),
        "survival_prob_pct": round(survival_pct, 3),
        "next_action": next_action,
        "source_section": row.get("_source_section"),
    }


def cumulative_success(rows: list[dict]) -> float:
    miss = 1.0
    for row in rows:
        miss *= (1.0 - to_float(row.get("survival_prob_pct")) / 100.0)
    return (1.0 - miss) * 100.0


def panel_sizes_for_targets(rows: list[dict], targets: list[float]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for target in targets:
        achieved = None
        for n in range(1, len(rows) + 1):
            success = cumulative_success(rows[:n])
            if success >= target:
                achieved = {"n": n, "success_pct": round(success, 2)}
                break
        out[f"target_{int(target)}pct"] = achieved or {
            "n": None,
            "success_pct": round(cumulative_success(rows), 2),
            "note": "No se alcanza con el pool actual; ampliar/validar pendientes.",
        }
    return out


def build_action_queue(rows: list[dict], limit: int = 20) -> list[dict]:
    queue = []
    for row in rows:
        gate = row.get("safety_gate")
        if gate == READY_GATE:
            if not row.get("structure_ok"):
                effort = "MEDIO"
                action = "3D_PMH_CIF_IMPORT_OR_ALPHAFOLD"
            else:
                effort = "BAJO"
                action = "IEDB_COVERAGE_AND_LAB_DISCUSSION"
        elif gate == PENDING_GATE:
            effort = "ALTO"
            action = "RUN_PRELAB_GATE_VALIDATOR"
        elif gate == "REVIEW_METADATA_CONFLICT":
            effort = "BAJO"
            action = "FIX_METADATA_CONFLICT"
        else:
            continue
        queue.append({
            "peptide": row["peptide"],
            "gene": row.get("gene"),
            "mutation": row.get("mutation"),
            "survival_prob_pct": row.get("survival_prob_pct"),
            "gate": gate,
            "action": action,
            "effort": effort,
            "why": row.get("next_action"),
        })
        if len(queue) >= limit:
            break
    return queue


def optimize(max_panel: int) -> dict:
    prelab, source = latest_json("*_prelab_expansion_package.json")
    if not prelab:
        raise RuntimeError("No hay paquete pre-lab. Ejecuta primero prelab_expansion_package.")

    structure_idx = load_structure_index()
    rows = unique_rows(prelab)
    scored = [
        calculate_survival(row, structure_idx)
        for row in rows
        if not str(row.get("safety_gate") or "").startswith(EXCLUDE_PREFIX)
        and str(row.get("class") or "") == "NATURAL_PRESENTATION_CANDIDATE"
    ]
    scored.sort(key=lambda r: (-to_float(r.get("survival_prob_pct")), -to_float(r.get("prelab_score"))))
    selected = scored[:max_panel]
    ready = [r for r in selected if r.get("safety_gate") == READY_GATE]
    pending = [r for r in selected if r.get("safety_gate") == PENDING_GATE]
    review = [r for r in selected if str(r.get("safety_gate") or "").startswith(REVIEW_PREFIX)]

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "source_prelab_package": str(source) if source else None,
        "purpose": "Wet-lab attrition optimizer: decidir panel robusto y proximos gates.",
        "not_medical_or_clinical_validation": True,
        "model_note": (
            "Probabilidades conservadoras heuristicas. Sirven para priorizacion, "
            "no para afirmar eficacia biologica ni clinica."
        ),
        "counts": {
            "input_candidates": len(rows),
            "scored_candidates": len(scored),
            "selected_panel": len(selected),
            "ready_in_selected": len(ready),
            "pending_in_selected": len(pending),
            "review_in_selected": len(review),
            "structure_reports_detected": len(structure_idx),
        },
        "panel_success_estimate_pct": round(cumulative_success(selected), 2),
        "ready_success_estimate_pct": round(cumulative_success(ready), 2),
        "panel_sizes_for_targets": panel_sizes_for_targets(scored, [25, 50, 70]),
        "selected_panel": selected,
        "ready_now": ready,
        "pending_validation": pending,
        "review_only": review,
        "action_queue": build_action_queue(scored, limit=20),
        "critical_gaps": critical_gaps(scored, ready, pending, review),
    }


def critical_gaps(scored: list[dict], ready: list[dict], pending: list[dict], review: list[dict]) -> list[str]:
    gaps = []
    if len(ready) < 10:
        gaps.append(f"Solo {len(ready)} candidatos READY; objetivo pre-lab razonable: 10-20.")
    if pending:
        gaps.append(f"{len(pending)} candidatos del panel seleccionado aun requieren BLAST + adrenal + A+B+C.")
    if any(r.get("safety_gate") == "REVIEW_METADATA_CONFLICT" for r in review):
        gaps.append("Hay conflictos de metadata; no usar esos candidatos hasta corregir gen/mutacion.")
    if not any(r.get("structure_ok") for r in scored[:10]):
        gaps.append("Top 10 sin estructura 3D fuerte detectada; priorizar pMHC para candidatos altos.")
    gaps.append("La inmunopeptidomica natural sigue siendo el cuello de botella biologico principal.")
    return gaps


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def render_table(rows: list[dict], limit: int = 50) -> str:
    esc = html.escape
    if not rows:
        return "<p class='muted'>Sin filas.</p>"
    body = []
    for i, r in enumerate(rows[:limit], 1):
        body.append(
            "<tr>"
            f"<td>{i}</td>"
            f"<td><code>{esc(str(r.get('peptide') or ''))}</code></td>"
            f"<td>{esc(str(r.get('gene') or ''))}</td>"
            f"<td>{esc(str(r.get('mutation') or ''))}</td>"
            f"<td>{esc(str(r.get('hla') or ''))}</td>"
            f"<td>{esc(str(r.get('safety_gate') or ''))}</td>"
            f"<td>{esc(str(r.get('send_to_lab_allowed') or ''))}</td>"
            f"<td>{esc(str(r.get('structure_ok') or ''))}</td>"
            f"<td>{esc(str(r.get('survival_prob_pct') or ''))}%</td>"
            f"<td>{esc(str(r.get('next_action') or ''))}</td>"
            "</tr>"
        )
    return (
        "<table><tr><th>#</th><th>Peptido</th><th>Gen</th><th>Mutacion</th>"
        "<th>HLA</th><th>Gate</th><th>Enviar lab</th><th>3D</th>"
        "<th>P(sobrevive)</th><th>Siguiente accion</th></tr>"
        + "".join(body)
        + "</table>"
    )


def render_html(data: dict) -> str:
    esc = html.escape
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    gaps = "".join(f"<li>{esc(g)}</li>" for g in data["critical_gaps"])
    queue_rows = []
    for i, q in enumerate(data["action_queue"], 1):
        queue_rows.append(
            "<tr>"
            f"<td>{i}</td>"
            f"<td><code>{esc(q['peptide'])}</code></td>"
            f"<td>{esc(str(q.get('gene') or ''))}</td>"
            f"<td>{esc(str(q.get('mutation') or ''))}</td>"
            f"<td>{esc(str(q.get('action') or ''))}</td>"
            f"<td>{esc(str(q.get('effort') or ''))}</td>"
            f"<td>{esc(str(q.get('why') or ''))}</td>"
            "</tr>"
        )
    targets = data["panel_sizes_for_targets"]
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Wet-Lab Survival Optimizer</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#172033;background:#f8fafc}}
h1{{font-size:24px;color:#12245a;margin-bottom:4px}}
h2{{font-size:18px;color:#12245a;margin-top:26px}}
.box{{background:white;border-left:4px solid #1d4ed8;padding:12px 14px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}}
.warn{{border-left-color:#f97316;background:#fff7ed}}
.ok{{border-left-color:#16a34a;background:#f0fdf4}}
.muted{{color:#667085;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:12px;background:white;margin-top:8px}}
th{{background:#1f2a70;color:white;text-align:left;padding:7px}}
td{{border:1px solid #d8dee9;padding:7px;vertical-align:top}}
code{{font-family:Consolas,monospace;background:#eef2ff;padding:2px 4px;border-radius:3px}}
</style></head><body>
<h1>CONN-CURE - Wet-Lab Survival Optimizer</h1>
<p class="muted">Generado: {esc(generated)}. Priorizacion computacional; no es validacion clinica.</p>
<div class="box warn">
<p><b>Nota honesta:</b> este modelo usa probabilidades heuristicas conservadoras.
No predice cura ni eficacia; ayuda a escoger un panel menos fragil.</p>
</div>
<div class="box ok">
<p><b>Panel seleccionado:</b> {data['counts']['selected_panel']} candidatos |
<b>READY:</b> {data['counts']['ready_in_selected']} |
<b>Pendientes:</b> {data['counts']['pending_in_selected']} |
<b>Revision:</b> {data['counts']['review_in_selected']}</p>
<p><b>Probabilidad estimada de >=1 sobreviviente del panel:</b>
{data['panel_success_estimate_pct']}% |
<b>solo READY actual:</b> {data['ready_success_estimate_pct']}%</p>
<p><b>Para 25%:</b> {esc(str(targets['target_25pct']))}<br>
<b>Para 50%:</b> {esc(str(targets['target_50pct']))}<br>
<b>Para 70%:</b> {esc(str(targets['target_70pct']))}</p>
</div>
<h2>Gaps criticos</h2>
<div class="box"><ul>{gaps}</ul></div>
<h2>Cola de accion</h2>
<table><tr><th>#</th><th>Peptido</th><th>Gen</th><th>Mutacion</th><th>Accion</th><th>Esfuerzo</th><th>Por que</th></tr>
{''.join(queue_rows)}</table>
<h2>Panel seleccionado</h2>
{render_table(data['selected_panel'], limit=100)}
<h2>READY ahora</h2>
{render_table(data['ready_now'], limit=50)}
<h2>Pendientes de validacion</h2>
{render_table(data['pending_validation'], limit=100)}
</body></html>"""


def save_outputs(data: dict) -> tuple[Path, Path, Path]:
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_wetlab_survival_optimizer.json"
    html_path = REPORTES / f"CONN_CURE_WetLab_Survival_Optimizer_{ts}.html"
    csv_path = REPORTES / f"CONN_CURE_WetLab_Survival_Panel_{ts}.csv"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(render_html(data), encoding="utf-8")
    write_csv(csv_path, data["selected_panel"])
    return json_path, html_path, csv_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-panel", type=int, default=30)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args(argv)

    print("=" * 72)
    print("CONN-CURE - Wet-Lab Survival Optimizer")
    print("=" * 72)
    data = optimize(max_panel=args.max_panel)
    json_path, html_path, csv_path = save_outputs(data)
    print(f"[SURVIVAL] Panel seleccionado: {data['counts']['selected_panel']}")
    print(f"[SURVIVAL] READY: {data['counts']['ready_in_selected']} | Pendientes: {data['counts']['pending_in_selected']}")
    print(f"[SURVIVAL] P(>=1 sobreviviente panel): {data['panel_success_estimate_pct']}%")
    print(f"[SURVIVAL] P(>=1 sobreviviente READY): {data['ready_success_estimate_pct']}%")
    print(f"[SURVIVAL] JSON: {json_path}")
    print(f"[SURVIVAL] HTML: {html_path}")
    print(f"[SURVIVAL] CSV: {csv_path}")
    print("[SURVIVAL] Proximas acciones:")
    for i, q in enumerate(data["action_queue"][:10], 1):
        print(f"  {i}. {q['peptide']}: {q['action']} ({q['effort']})")
    if args.open:
        try:
            if sys.platform == "win32":
                os.startfile(str(html_path))  # type: ignore[attr-defined]
            else:
                import webbrowser
                webbrowser.open(html_path.resolve().as_uri())
        except Exception as exc:
            print(f"[SURVIVAL] No se pudo abrir HTML: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
