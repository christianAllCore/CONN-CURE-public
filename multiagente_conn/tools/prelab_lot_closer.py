"""
prelab_lot_closer.py - Cierra un lote pre-lab ya validado.

Automatiza los pasos repetidos despues de una corrida Pre-Lab Gate:
  1. Regenera el paquete pre-lab incorporando el gate mas reciente.
  2. Recalcula el optimizador de supervivencia wet-lab.
  3. Genera un reporte de decision: falta 3D, seguir validando o congelar shortlist.

No lanza BLAST ni valida nuevos pendientes. Eso queda como paso explicito porque
puede tardar y depende de servicios externos.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"


def latest_file(pattern: str) -> Path | None:
    files = sorted(SESIONES.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def load_json(path: Path | None) -> dict | None:
    if not path:
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def gate_summary() -> dict:
    path = latest_file("*_prelab_gate_validation.json")
    data = load_json(path)
    rows = (data or {}).get("summary", {}).get("rows", [])
    promoted = [r for r in rows if r.get("gate_result") == "PROMOTE_READY_PRELAB_NATIVE"]
    excluded = [r for r in rows if str(r.get("gate_result") or "").startswith("EXCLUDE")]
    review = [
        r for r in rows
        if r.get("gate_result") not in {"PROMOTE_READY_PRELAB_NATIVE"}
        and not str(r.get("gate_result") or "").startswith("EXCLUDE")
    ]
    return {
        "path": str(path) if path else "",
        "rows": rows,
        "promoted": promoted,
        "excluded": excluded,
        "review": review,
    }


def decide_next_action(survival: dict) -> dict:
    ready = survival.get("ready_now") or []
    pending = survival.get("pending_validation") or []
    review = survival.get("review_only") or []
    needs_3d = [
        r for r in ready
        if not r.get("structure_ok")
    ]
    metadata_conflicts = [
        r for r in review
        if r.get("safety_gate") == "REVIEW_METADATA_CONFLICT"
    ]
    if needs_3d:
        return {
            "decision": "FALTA_3D",
            "message": "Cerrar loop estructural pMHC para nuevos READY antes de seguir expandiendo.",
            "peptides": needs_3d,
        }
    if len(ready) < 10 and pending:
        return {
            "decision": "VALIDAR_SIGUIENTE_TOP10",
            "message": "El panel aun tiene menos de 10 READY; validar otra tanda Top 10.",
            "peptides": pending[:10],
        }
    if metadata_conflicts:
        return {
            "decision": "RESOLVER_METADATA",
            "message": "Resolver conflictos de metadata antes de usar esos candidatos.",
            "peptides": metadata_conflicts,
        }
    return {
        "decision": "SHORTLIST_CONSOLIDADA",
        "message": "Shortlist lista para discusion tecnica; no reemplaza validacion experimental.",
        "peptides": ready,
    }


def close_lot(panel_size: int, reserve_size: int, archive_size: int,
              rescue_size: int, include_synthetic: bool, max_panel: int) -> dict:
    from tools.prelab_expansion_package import (
        build_package,
        save_outputs as save_package_outputs,
    )
    from tools.wetlab_survival_optimizer import (
        optimize,
        save_outputs as save_survival_outputs,
    )

    gate = gate_summary()

    print("[CLOSE-LOT] 1/3 Regenerando paquete pre-lab...")
    package = build_package(
        panel_size=panel_size,
        reserve_size=reserve_size,
        archive_size=archive_size,
        rescue_size=rescue_size,
        include_synthetic=include_synthetic,
    )
    package_json, package_html, package_csvs = save_package_outputs(package)
    print(f"[CLOSE-LOT] Paquete: {package_json.name}")

    print("[CLOSE-LOT] 2/3 Optimizando supervivencia wet-lab...")
    survival = optimize(max_panel=max_panel)
    survival_json, survival_html, survival_csv = save_survival_outputs(survival)
    print(f"[CLOSE-LOT] Survival: {survival_json.name}")

    decision = decide_next_action(survival)
    data = {
        "ok": True,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "purpose": "Cierre automatico de lote pre-lab despues de gate validation.",
        "does_not_run_blast": True,
        "gate_summary": gate,
        "package": {
            "json": str(package_json),
            "html": str(package_html),
            "csvs": {k: str(v) for k, v in package_csvs.items()},
            "counts": package.get("counts", {}),
        },
        "survival": {
            "json": str(survival_json),
            "html": str(survival_html),
            "csv": str(survival_csv),
            "counts": survival.get("counts", {}),
            "panel_success_estimate_pct": survival.get("panel_success_estimate_pct"),
            "ready_success_estimate_pct": survival.get("ready_success_estimate_pct"),
            "critical_gaps": survival.get("critical_gaps", []),
        },
        "ready_now": survival.get("ready_now", []),
        "pending_validation": survival.get("pending_validation", []),
        "decision": decision,
    }
    return data


def render_rows(rows: list[dict], limit: int = 30) -> str:
    esc = html.escape
    if not rows:
        return "<p class='muted'>Sin filas.</p>"
    body = []
    for idx, row in enumerate(rows[:limit], 1):
        body.append(
            "<tr>"
            f"<td>{idx}</td>"
            f"<td><code>{esc(str(row.get('peptide') or ''))}</code></td>"
            f"<td>{esc(str(row.get('gene') or ''))}</td>"
            f"<td>{esc(str(row.get('mutation') or ''))}</td>"
            f"<td>{esc(str(row.get('hla') or row.get('reference_allele') or ''))}</td>"
            f"<td>{esc(str(row.get('safety_gate') or row.get('gate_result') or ''))}</td>"
            f"<td>{esc(str(row.get('structure_ok') or ''))}</td>"
            f"<td>{esc(str(row.get('survival_prob_pct') or ''))}</td>"
            "</tr>"
        )
    return (
        "<table><tr><th>#</th><th>Peptido</th><th>Gen</th><th>Mutacion</th>"
        "<th>HLA</th><th>Gate</th><th>3D</th><th>Psurv %</th></tr>"
        + "".join(body)
        + "</table>"
    )


def render_html(data: dict) -> str:
    esc = html.escape
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    survival = data["survival"]
    decision = data["decision"]
    gaps = "".join(f"<li>{esc(str(g))}</li>" for g in survival.get("critical_gaps", []))
    gate = data["gate_summary"]
    promoted = gate.get("promoted", [])
    excluded = gate.get("excluded", [])
    review = gate.get("review", [])
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Cierre de lote pre-lab</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#172033;background:#f8fafc}}
h1{{font-size:24px;color:#12245a;margin-bottom:4px}}
h2{{font-size:18px;color:#12245a;margin-top:24px}}
.box{{background:white;border-left:4px solid #1d4ed8;padding:12px 14px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}}
.ok{{border-left-color:#16a34a;background:#f0fdf4}}
.warn{{border-left-color:#f97316;background:#fff7ed}}
.muted{{color:#667085;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:12px;background:white;margin-top:8px}}
th{{background:#1f2a70;color:white;text-align:left;padding:7px}}
td{{border:1px solid #d8dee9;padding:7px;vertical-align:top}}
code{{font-family:Consolas,monospace;background:#eef2ff;padding:2px 4px;border-radius:3px}}
</style></head><body>
<h1>CONN-CURE - Cierre de lote pre-lab</h1>
<p class="muted">Generado: {esc(generated)}. Priorizacion computacional interna; no es validacion clinica.</p>

<div class="box ok">
<p><b>Decision:</b> {esc(str(decision.get('decision')))}</p>
<p>{esc(str(decision.get('message')))}</p>
</div>

<div class="box">
<p><b>READY seleccionados:</b> {esc(str(survival['counts'].get('ready_in_selected')))} |
<b>Pendientes:</b> {esc(str(survival['counts'].get('pending_in_selected')))} |
<b>Revision:</b> {esc(str(survival['counts'].get('review_in_selected')))}</p>
<p><b>P(>=1 sobreviviente panel):</b> {esc(str(survival.get('panel_success_estimate_pct')))}% |
<b>solo READY:</b> {esc(str(survival.get('ready_success_estimate_pct')))}%</p>
</div>

<h2>Gate usado</h2>
<div class="box">
<p><b>Fuente gate:</b> {esc(str(gate.get('path') or '-'))}</p>
<p><b>Promovidos:</b> {len(promoted)} | <b>Excluidos:</b> {len(excluded)} | <b>Revision:</b> {len(review)}</p>
</div>

<h2>Siguiente accion concreta</h2>
{render_rows(decision.get('peptides') or [], limit=20)}

<h2>READY ahora</h2>
{render_rows(data.get('ready_now') or [], limit=50)}

<h2>Pendientes para siguiente Top 10</h2>
{render_rows(data.get('pending_validation') or [], limit=50)}

<h2>Gaps criticos</h2>
<div class="box warn"><ul>{gaps}</ul></div>

<h2>Archivos generados</h2>
<div class="box">
<p><b>Paquete:</b> {esc(data['package']['html'])}</p>
<p><b>Survival:</b> {esc(data['survival']['html'])}</p>
</div>
</body></html>"""


def save_outputs(data: dict) -> tuple[Path, Path]:
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_prelab_lot_closure.json"
    html_path = REPORTES / f"CONN_CURE_PreLab_Lot_Closure_{ts}.html"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(render_html(data), encoding="utf-8")
    return json_path, html_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel-size", type=int, default=20)
    parser.add_argument("--reserve-size", type=int, default=50)
    parser.add_argument("--archive-size", type=int, default=100)
    parser.add_argument("--rescue-size", type=int, default=20)
    parser.add_argument("--max-panel", type=int, default=30)
    parser.add_argument("--include-synthetic", action="store_true")
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args(argv)

    print("=" * 72)
    print("CONN-CURE - Cierre automatico de lote pre-lab")
    print("=" * 72)
    data = close_lot(
        panel_size=args.panel_size,
        reserve_size=args.reserve_size,
        archive_size=args.archive_size,
        rescue_size=args.rescue_size,
        include_synthetic=args.include_synthetic,
        max_panel=args.max_panel,
    )
    json_path, html_path = save_outputs(data)
    counts = data["survival"]["counts"]
    print(f"[CLOSE-LOT] READY: {counts.get('ready_in_selected')} | Pendientes: {counts.get('pending_in_selected')}")
    print(f"[CLOSE-LOT] P panel: {data['survival'].get('panel_success_estimate_pct')}%")
    print(f"[CLOSE-LOT] Decision: {data['decision'].get('decision')}")
    print(f"[CLOSE-LOT] JSON: {json_path}")
    print(f"[CLOSE-LOT] HTML: {html_path}")
    if args.open:
        try:
            if sys.platform == "win32":
                os.startfile(str(html_path))  # type: ignore[attr-defined]
            else:
                import webbrowser
                webbrowser.open(html_path.resolve().as_uri())
        except Exception as exc:
            print(f"[CLOSE-LOT] No se pudo abrir HTML: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
