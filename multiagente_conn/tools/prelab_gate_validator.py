"""
prelab_gate_validator.py - Valida candidatos pendientes del paquete pre-lab.

Lee el ultimo *_prelab_expansion_package.json y toma candidatos con:
  - send_to_lab_allowed = NO
  - safety_gate = NEEDS_BLAST_STEROID_ABC / READY_SAFETY_NEEDS_ABC

Para cada candidato corre:
  1. BLAST humano EBI (opcionalmente omitible)
  2. Panel esteroidogenico
  3. A+B+C si hay HLA/IC50 de referencia

No modifica el dossier ni el paquete anterior; genera un anexo. Al volver a
generar el Pre-Lab Expansion Package, este anexo se incorpora al scoring.
"""
from __future__ import annotations

import argparse
import html
import json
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

PENDING_GATES = {"NEEDS_BLAST_STEROID_ABC", "READY_SAFETY_NEEDS_ABC"}
SAFE_BLAST = {"OPTIMO", "BAJO_RIESGO"}
BAD_BLAST = {"RIESGO_ALTO_AUTOINMUNIDAD", "VETO_ALTO_RIESGO_GENERAL", "VETO_BLAST_HUMANO"}
SAFE_STEROID = {"SEGURO_PANEL_COMPLETO", "SEGURO"}
RETRY_GATE_RESULTS = {"STILL_PENDING_BLAST", "RETRY_BLAST_NETWORK"}
TERMINAL_GATE_RESULTS = {
    "PROMOTE_READY_PRELAB_NATIVE",
    "REVIEW_ABC_OR_PROCESSING",
    "REVIEW_BLAST",
    "NEEDS_MHC_REFERENCE",
    "EXCLUDE_ADRENAL_SAFETY",
    "EXCLUDE_BLAST_OFFTARGET",
}


def latest_json(pattern: str) -> tuple[dict | None, Path | None]:
    files = sorted(
        SESIONES.glob(pattern),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not files:
        return None, None
    try:
        return json.loads(files[0].read_text(encoding="utf-8")), files[0]
    except Exception as exc:
        print(f"[PRELAB-GATE] Error leyendo {files[0].name}: {exc}")
        return None, files[0]


def to_float(value: Any, default: float | None = None) -> float | None:
    if value in (None, "", "None"):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(str(value).replace(",", "."))
        except (TypeError, ValueError):
            return default


def previous_gate_results() -> dict[str, str]:
    """Ultimo resultado gate por peptido, acumulando todos los anexos previos."""
    out: dict[str, str] = {}
    files = sorted(
        SESIONES.glob("*_prelab_gate_validation.json"),
        key=lambda p: p.stat().st_mtime,
    ) if SESIONES.exists() else []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for item in data.get("results", []):
            cand = item.get("candidate") or {}
            pep = str(cand.get("peptide") or "").strip().upper()
            gate = str(item.get("gate_result") or "").strip().upper()
            if pep and gate:
                out[pep] = gate
    return out


def is_terminal_gate(gate: str) -> bool:
    gate = str(gate or "").upper()
    return gate in TERMINAL_GATE_RESULTS or gate.startswith("EXCLUDE")


def load_pending_candidates(top: int, source_section: str,
                            include_rechecks: bool = False) -> tuple[list[dict], Path | None]:
    data, path = latest_json("*_prelab_expansion_package.json")
    if not data:
        return [], path
    rows = data.get(source_section) or []
    out = []
    seen = set()
    previous = previous_gate_results()
    for row in rows:
        peptide = str(row.get("peptide") or "").strip().upper()
        if not peptide or peptide in seen:
            continue
        prev_gate = previous.get(peptide, "")
        if prev_gate and not include_rechecks and is_terminal_gate(prev_gate):
            print(f"[PRELAB-GATE] Saltando {peptide}: ya tiene gate previo {prev_gate}")
            continue
        if str(row.get("send_to_lab_allowed") or "").upper() == "YES":
            continue
        gate = str(row.get("safety_gate") or "").upper()
        if gate not in PENDING_GATES:
            continue
        seen.add(peptide)
        binders = [
            x.strip()
            for x in str(row.get("binder_alleles") or "").split(";")
            if x.strip()
        ]
        ref_allele = str(row.get("best_allele") or "").strip()
        if ref_allele and ref_allele not in binders:
            binders.insert(0, ref_allele)
        out.append({
            "peptide": peptide,
            "gene": row.get("gene") or row.get("gen") or "?",
            "mutation": row.get("mutation") or "",
            "reference_allele": ref_allele,
            "reference_ic50_nM": to_float(row.get("ic50_min_nM")),
            "all_binder_alleles": binders or ([ref_allele] if ref_allele else []),
            "source_gate": gate,
            "previous_gate_result": prev_gate,
            "source_prelab_score": to_float(row.get("prelab_score"), 0.0),
        })
        if len(out) >= top:
            break
    return out, path


def run_blast_if_needed(candidate: dict, skip_blast: bool, blast_polls: int) -> dict:
    if skip_blast:
        return {
            "peptide": candidate["peptide"],
            "gen": candidate["gene"],
            "skipped": True,
            "veredicto_seguridad": "PENDIENTE_BLAST",
        }
    from tools.latam_top_validator import run_blast
    return run_blast(candidate["peptide"], candidate["gene"], blast_polls)


def run_steroid(candidate: dict) -> dict:
    from tools.latam_top_validator import run_steroidogenesis
    return run_steroidogenesis(
        candidate["peptide"],
        candidate.get("gene") or "?",
        candidate.get("mutation") or "",
    )


def run_abc_if_possible(candidate: dict) -> dict:
    if not candidate.get("reference_allele") or candidate.get("reference_ic50_nM") is None:
        return {
            "peptide": candidate["peptide"],
            "gen": candidate.get("gene"),
            "skipped": True,
            "error": "NO_REFERENCE_HLA_OR_IC50",
            "score_abc": {
                "score_total_ABC": None,
                "veredicto": "PENDIENTE_MHC_REFERENCIA",
            },
        }
    from tools.latam_top_validator import run_abc
    return run_abc(candidate)


def classify_gate(blast: dict, steroid: dict, abc: dict) -> str:
    blast_v = str(blast.get("veredicto_seguridad") or blast.get("error") or "").upper()
    steroid_v = str(steroid.get("veredicto_global") or "").upper()
    score = ((abc.get("score_abc") or {}).get("score_total_ABC"))
    try:
        abc_score = float(score) if score is not None else None
    except (TypeError, ValueError):
        abc_score = None

    if steroid_v and steroid_v not in SAFE_STEROID:
        return "EXCLUDE_ADRENAL_SAFETY"
    if any(token in blast_v for token in ("GETADDRINFO", "URLOPEN", "SUBMIT ERROR", "TIMEOUT", "CONNECTION")):
        return "RETRY_BLAST_NETWORK"
    if blast_v in BAD_BLAST:
        return "EXCLUDE_BLAST_OFFTARGET"
    if blast.get("skipped"):
        return "STILL_PENDING_BLAST"
    if blast_v not in SAFE_BLAST:
        return "REVIEW_BLAST"
    if abc.get("skipped"):
        return "NEEDS_MHC_REFERENCE"
    if abc_score is not None and abc_score >= 55:
        return "PROMOTE_READY_PRELAB_NATIVE"
    return "REVIEW_ABC_OR_PROCESSING"


def validate(top: int, skip_blast: bool, blast_polls: int, source_section: str,
             include_rechecks: bool = False) -> dict:
    candidates, source = load_pending_candidates(top, source_section, include_rechecks)
    if not candidates:
        raise RuntimeError("No hay candidatos pendientes en el ultimo paquete pre-lab.")

    print(f"[PRELAB-GATE] Fuente: {source.name if source else '-'}")
    print(f"[PRELAB-GATE] Candidatos: {len(candidates)}")
    print(f"[PRELAB-GATE] BLAST: {'omitido' if skip_blast else 'activado'}")

    results = []
    for idx, cand in enumerate(candidates, 1):
        print("=" * 72)
        print(
            f"[PRELAB-GATE] [{idx}/{len(candidates)}] "
            f"{cand['peptide']} ({cand.get('gene')} {cand.get('mutation')})"
        )
        blast = run_blast_if_needed(cand, skip_blast, blast_polls)
        steroid = run_steroid(cand)
        abc = run_abc_if_possible(cand)
        gate_result = classify_gate(blast, steroid, abc)
        results.append({
            "candidate": cand,
            "blast": blast,
            "steroidogenesis": steroid,
            "abc": abc,
            "gate_result": gate_result,
        })

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "source_prelab_package": str(source) if source else None,
        "source_section": source_section,
        "top": len(candidates),
        "include_rechecks": include_rechecks,
        "blast_skipped": skip_blast,
        "results": results,
        "summary": summarize(results),
        "es_anexo": True,
        "no_modifica_dossier": True,
    }


def summarize(results: list[dict]) -> dict:
    rows = []
    for item in results:
        cand = item["candidate"]
        blast = item["blast"]
        steroid = item["steroidogenesis"]
        abc = item["abc"]
        score = ((abc.get("score_abc") or {}).get("score_total_ABC"))
        rows.append({
            "peptide": cand["peptide"],
            "gene": cand.get("gene"),
            "mutation": cand.get("mutation"),
            "reference_allele": cand.get("reference_allele"),
            "blast": blast.get("veredicto_seguridad") or blast.get("error"),
            "steroidogenesis": steroid.get("veredicto_global"),
            "abc_score": score,
            "abc_verdict": (abc.get("score_abc") or {}).get("veredicto"),
            "gate_result": item["gate_result"],
        })
    return {"rows": rows}


def render_html(data: dict) -> str:
    esc = html.escape
    rows = []
    for i, row in enumerate(data["summary"]["rows"], 1):
        rows.append(
            "<tr>"
            f"<td>{i}</td>"
            f"<td><code>{esc(str(row['peptide']))}</code></td>"
            f"<td>{esc(str(row.get('gene') or '-'))}</td>"
            f"<td>{esc(str(row.get('mutation') or '-'))}</td>"
            f"<td>{esc(str(row.get('reference_allele') or '-'))}</td>"
            f"<td>{esc(str(row.get('blast') or '-'))}</td>"
            f"<td>{esc(str(row.get('steroidogenesis') or '-'))}</td>"
            f"<td>{esc(str(row.get('abc_score') or '-'))}</td>"
            f"<td>{esc(str(row.get('abc_verdict') or '-'))}</td>"
            f"<td><b>{esc(str(row.get('gate_result') or '-'))}</b></td>"
            "</tr>"
        )
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Pre-Lab Gate Validation</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#172033;background:#f8fafc}}
h1{{font-size:24px;color:#12245a}}
.box{{background:white;border-left:4px solid #1d4ed8;padding:12px 14px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}}
.warn{{border-left-color:#f97316;background:#fff7ed}}
.muted{{color:#667085;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:12px;background:white}}
th{{background:#1f2a70;color:white;text-align:left;padding:7px}}
td{{border:1px solid #d8dee9;padding:7px;vertical-align:top}}
code{{font-family:Consolas,monospace;background:#eef2ff;padding:2px 4px;border-radius:3px}}
</style></head><body>
<h1>CONN-CURE - Pre-Lab Gate Validation</h1>
<p class="muted">Generado: {esc(generated)}. Anexo computacional; no modifica dossier.</p>
<div class="box warn">
<p><b>Lectura:</b> solo PROMOTE_READY_PRELAB_NATIVE puede convertirse en nuevo YES al regenerar el paquete pre-lab.
STILL_PENDING_BLAST significa que se corrio en modo rapido y aun falta BLAST humano.</p>
</div>
<table>
<tr><th>#</th><th>Peptido</th><th>Gen</th><th>Mutacion</th><th>HLA</th><th>BLAST</th><th>Adrenal</th><th>A+B+C</th><th>Veredicto ABC</th><th>Resultado gate</th></tr>
{''.join(rows)}
</table>
</body></html>"""


def save_outputs(data: dict) -> tuple[Path, Path]:
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_prelab_gate_validation.json"
    html_path = REPORTES / f"CONN_CURE_PreLab_Gate_Validation_{ts}.html"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(render_html(data), encoding="utf-8")
    return json_path, html_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--source-section", default="top20_experimental_screening")
    parser.add_argument("--skip-blast", action="store_true")
    parser.add_argument("--blast-polls", type=int, default=36)
    parser.add_argument(
        "--include-rechecks",
        action="store_true",
        help="Permite revalidar candidatos que ya tienen gate terminal previo.",
    )
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args(argv)

    print("=" * 72)
    print("CONN-CURE - Pre-Lab Gate Validation")
    print("=" * 72)
    data = validate(
        top=args.top,
        skip_blast=args.skip_blast,
        blast_polls=args.blast_polls,
        source_section=args.source_section,
        include_rechecks=args.include_rechecks,
    )
    json_path, html_path = save_outputs(data)
    print(f"[PRELAB-GATE] JSON: {json_path}")
    print(f"[PRELAB-GATE] HTML: {html_path}")
    for row in data["summary"]["rows"]:
        print(
            f"  {row['peptide']}: BLAST={row['blast']} | "
            f"Adrenal={row['steroidogenesis']} | ABC={row['abc_score']} | "
            f"{row['gate_result']}"
        )
    if args.open:
        try:
            if sys.platform == "win32":
                os.startfile(str(html_path))  # type: ignore[attr-defined]
            else:
                import webbrowser
                webbrowser.open(html_path.resolve().as_uri())
        except Exception as exc:
            print(f"[PRELAB-GATE] No se pudo abrir HTML: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
