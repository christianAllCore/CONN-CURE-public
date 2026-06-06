"""
latam_top_validator.py - Valida el Top N del optimizador LATAM.

Ejecuta un expediente separado para candidatos propuestos como companeros de
cobertura:
  1. BLAST humano EBI (opcional, gratis, lento)
  2. Seguridad adrenal contra cadena de esteroidogenesis
  3. A+B+C computacional usando las mismas funciones de extra_validations

No modifica el cocktail principal ni el dossier; escribe anexos timestamped.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys
import time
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
        print(f"[LATAM-VALID] Error leyendo {files[0].name}: {exc}")
        return None, files[0]


def pick_reference_hit(candidate: dict) -> dict:
    hits = candidate.get("missing_hits") or []
    if not hits:
        return {"allele": "HLA-A*02:01", "ic50_nM": candidate.get("ic50_min_nM")}
    return sorted(
        hits,
        key=lambda h: (
            0 if h.get("binding_class") == "STRONG" else 1,
            float(h.get("ic50_nM") or 99999),
        ),
    )[0]


def load_top_candidates(top_n: int) -> tuple[list[dict], Path | None]:
    data, path = latest_json("*_latam_coverage_optimizer.json")
    if not data:
        return [], path
    out = []
    for c in data.get("recommended_top") or data.get("proposals", []):
        if c.get("next_step") == "EXCLUIR":
            continue
        ref = pick_reference_hit(c)
        out.append({
            "peptide": c.get("peptide"),
            "gene": c.get("gene"),
            "mutation": c.get("mutation"),
            "reference_allele": ref.get("allele"),
            "reference_ic50_nM": ref.get("ic50_nM"),
            "missing_hits": c.get("missing_hits") or [],
            "all_binder_alleles": c.get("all_binder_alleles") or [ref.get("allele")],
            "optimizer_score": c.get("latam_optimizer_score"),
            "optimizer_rank_delta_pct": c.get("local_delta_pct"),
        })
        if len(out) >= top_n:
            break
    return out, path


def run_blast(peptide: str, gene: str, timeout_polls: int) -> dict:
    from tools.blast_human_proteome import (
        ebi_result_json,
        ebi_status,
        ebi_submit,
        evaluar_seguridad,
        parse_hits_json,
    )

    print(f"[LATAM-VALID][BLAST] {peptide} ({gene})")
    jobid, err = ebi_submit(peptide)
    if not jobid:
        return {"peptide": peptide, "gen": gene, "error": str(err)}
    print(f"[LATAM-VALID][BLAST]   jobid={jobid}")

    status = "RUNNING"
    for i in range(timeout_polls):
        time.sleep(10 if i > 0 else 3)
        status = ebi_status(jobid)
        print(f"[LATAM-VALID][BLAST]   poll {i+1}/{timeout_polls}: {status}")
        if status == "FINISHED":
            break
        if status in {"FAILURE", "ERROR", "NOT_FOUND"}:
            break
    if status != "FINISHED":
        return {"peptide": peptide, "gen": gene, "jobid_ebi": jobid,
                "error": f"status_final={status}"}

    data = ebi_result_json(jobid)
    if not data:
        return {"peptide": peptide, "gen": gene, "jobid_ebi": jobid,
                "error": "json_download_fail"}
    hits = parse_hits_json(data, peptide, gene)
    safety = evaluar_seguridad(hits, peptide)
    return {"peptide": peptide, "gen": gene, "jobid_ebi": jobid, **safety}


def run_steroidogenesis(peptide: str, gene: str, mutation: str) -> dict:
    from tools.steroidogenesis_safety import verificar_peptido_contra_todos

    targets = verificar_peptido_contra_todos(peptide)
    max_off_target = max(
        (
            t.get("best_identity_pct", 0)
            for t in targets
            if t.get("name") != "CYP11B2" and "error" not in t
        ),
        default=0,
    )
    if max_off_target >= 88.0:
        verdict = "VETO_CRITICO"
    elif max_off_target >= 70.0:
        verdict = "REVISAR"
    else:
        verdict = "SEGURO_PANEL_COMPLETO"
    return {
        "peptide": peptide,
        "gen_origen": gene,
        "mutacion": mutation,
        "max_off_target_pct": round(max_off_target, 2),
        "veredicto_global": verdict,
        "targets_detalle": targets,
    }


def run_abc(candidate: dict) -> dict:
    from tools.extra_validations import (
        _calcular_score_abc,
        calcular_cobertura_hla,
        calcular_estabilidad,
        calcular_processing,
        estimar_thalf_desde_ic50,
    )

    peptide = candidate["peptide"]
    allele = candidate["reference_allele"]
    ic50 = candidate.get("reference_ic50_nM")

    print(f"[LATAM-VALID][ABC] {peptide} | {allele}")
    stab = calcular_estabilidad(peptide, allele)
    estim_a = None
    if stab.get("unavailable") or "error" in stab:
        estim_a = estimar_thalf_desde_ic50(ic50) if ic50 else None

    proc = calcular_processing(peptide, allele)
    binders = [
        a for a in candidate.get("all_binder_alleles", [])
        if a
    ] or [allele]
    cov = calcular_cobertura_hla(binders)

    row = {
        "peptide": peptide,
        "gen": candidate.get("gene"),
        "allele_referencia": allele,
        "ic50_best_nM": ic50,
        "A_estabilidad": stab,
        "A_estimacion_ic50": estim_a,
        "B_processing": proc,
        "C_cobertura_hla": cov,
    }
    row["score_abc"] = _calcular_score_abc(row)
    return row


def validate(top_n: int, skip_blast: bool, blast_polls: int) -> dict:
    candidates, source = load_top_candidates(top_n)
    if not candidates:
        raise RuntimeError("No hay reporte LATAM. Ejecuta primero Optimizar LATAM.")

    print(f"[LATAM-VALID] Fuente: {source.name if source else '-'}")
    print(f"[LATAM-VALID] Candidatos Top {len(candidates)}")
    print(f"[LATAM-VALID] BLAST: {'omitido' if skip_blast else 'activado'}")

    blast_results = []
    steroid_results = []
    abc_results = []

    for idx, cand in enumerate(candidates, 1):
        peptide = cand["peptide"]
        gene = cand.get("gene") or "?"
        mutation = cand.get("mutation") or ""
        print("=" * 72)
        print(f"[LATAM-VALID] [{idx}/{len(candidates)}] {peptide} ({gene} {mutation})")

        if skip_blast:
            blast_results.append({
                "peptide": peptide,
                "gen": gene,
                "skipped": True,
                "veredicto_seguridad": "PENDIENTE_BLAST",
            })
        else:
            blast_results.append(run_blast(peptide, gene, blast_polls))

        steroid_results.append(run_steroidogenesis(peptide, gene, mutation))
        abc_results.append(run_abc(cand))

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "source_latam_optimizer": str(source) if source else None,
        "top_n": len(candidates),
        "blast_skipped": skip_blast,
        "candidates": candidates,
        "blast_human": blast_results,
        "steroidogenesis": steroid_results,
        "abc": abc_results,
        "summary": summarize(blast_results, steroid_results, abc_results),
        "es_anexo": True,
        "no_modifica_score_principal": True,
    }


def summarize(blast_results: list[dict], steroid_results: list[dict],
              abc_results: list[dict]) -> dict:
    by_peptide = {}
    for row in blast_results:
        by_peptide.setdefault(row["peptide"], {})["blast"] = row
    for row in steroid_results:
        by_peptide.setdefault(row["peptide"], {})["steroid"] = row
    for row in abc_results:
        by_peptide.setdefault(row["peptide"], {})["abc"] = row

    rows = []
    for peptide, blocks in by_peptide.items():
        blast = blocks.get("blast", {})
        steroid = blocks.get("steroid", {})
        abc = blocks.get("abc", {})
        blast_ok = blast.get("veredicto_seguridad") in {"OPTIMO", "BAJO_RIESGO"}
        steroid_ok = steroid.get("veredicto_global") == "SEGURO_PANEL_COMPLETO"
        abc_score = (abc.get("score_abc") or {}).get("score_total_ABC", 0)
        abc_ok = abc_score >= 55
        if blast.get("skipped"):
            overall = "PENDIENTE_BLAST"
        elif blast_ok and steroid_ok and abc_ok:
            overall = "CANDIDATO_LATAM_PROMETEDOR"
        elif steroid.get("veredicto_global") == "VETO_CRITICO":
            overall = "VETO_SEGURIDAD_ADRENAL"
        elif blast.get("veredicto_seguridad") == "RIESGO_ALTO_AUTOINMUNIDAD":
            overall = "VETO_BLAST_HUMANO"
        else:
            overall = "REVISAR"
        rows.append({
            "peptide": peptide,
            "blast": blast.get("veredicto_seguridad") or blast.get("error"),
            "steroidogenesis": steroid.get("veredicto_global"),
            "abc_score": abc_score,
            "abc_verdict": (abc.get("score_abc") or {}).get("veredicto"),
            "overall": overall,
        })
    return {"rows": rows}


def render_html(data: dict) -> str:
    esc = html.escape
    rows = []
    for s in data["summary"]["rows"]:
        rows.append(
            "<tr>"
            f"<td><code>{esc(s['peptide'])}</code></td>"
            f"<td>{esc(str(s.get('blast') or '-'))}</td>"
            f"<td>{esc(str(s.get('steroidogenesis') or '-'))}</td>"
            f"<td>{esc(str(s.get('abc_score') or '-'))}</td>"
            f"<td>{esc(str(s.get('abc_verdict') or '-'))}</td>"
            f"<td><b>{esc(str(s.get('overall') or '-'))}</b></td>"
            "</tr>"
        )
    details = []
    for c in data["candidates"]:
        hits = ", ".join(
            f"{h.get('allele')} {h.get('ic50_nM')} nM {h.get('binding_class')}"
            for h in c.get("missing_hits", [])
        )
        details.append(
            "<tr>"
            f"<td><code>{esc(c['peptide'])}</code></td>"
            f"<td>{esc(str(c.get('gene') or '-'))}</td>"
            f"<td>{esc(str(c.get('mutation') or '-'))}</td>"
            f"<td>{esc(str(c.get('reference_allele') or '-'))}</td>"
            f"<td>{esc(hits)}</td>"
            f"</tr>"
        )

    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Validacion LATAM Top</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#172033;background:#f8fafc}}
h1{{font-size:24px;color:#12245a}}
h2{{font-size:18px;color:#12245a;margin-top:24px}}
.box{{background:white;border-left:4px solid #1d4ed8;padding:12px 14px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}}
.muted{{color:#667085;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:12px;background:white}}
th{{background:#1f2a70;color:white;text-align:left;padding:7px}}
td{{border:1px solid #d8dee9;padding:7px;vertical-align:top}}
code{{font-family:Consolas,monospace;background:#eef2ff;padding:2px 4px;border-radius:3px}}
</style></head><body>
<h1>CONN-CURE - Validacion LATAM Top {esc(str(data['top_n']))}</h1>
<p class="muted">Generado: {esc(generated)}. Anexo computacional; no modifica dossier principal.</p>
<div class="box">
<p><b>Uso correcto:</b> si un candidato sale prometedor, aun debe pasar revision manual,
IEDB Population Coverage oficial y validacion 3D antes de entrar como companero del lead FLAMAVDNL.</p>
</div>
<h2>Resumen</h2>
<table>
<tr><th>Peptido</th><th>BLAST humano</th><th>Seguridad adrenal</th><th>A+B+C</th><th>Veredicto A+B+C</th><th>Decision</th></tr>
{''.join(rows)}
</table>
<h2>Candidatos evaluados</h2>
<table>
<tr><th>Peptido</th><th>Gen</th><th>Mutacion</th><th>Alelo referencia</th><th>Hits LATAM</th></tr>
{''.join(details)}
</table>
</body></html>"""


def save_outputs(data: dict) -> tuple[Path, Path]:
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_latam_top_validation.json"
    html_path = REPORTES / f"CONN_CURE_LATAM_Top_Validation_{ts}.html"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(render_html(data), encoding="utf-8")
    return json_path, html_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--skip-blast", action="store_true")
    parser.add_argument("--blast-polls", type=int, default=36)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args(argv)

    print("=" * 72)
    print("CONN-CURE - Validacion LATAM Top")
    print("=" * 72)
    data = validate(args.top, args.skip_blast, args.blast_polls)
    json_path, html_path = save_outputs(data)
    print(f"[LATAM-VALID] JSON: {json_path}")
    print(f"[LATAM-VALID] HTML: {html_path}")
    print("[LATAM-VALID] Resumen:")
    for row in data["summary"]["rows"]:
        print(
            f"  {row['peptide']}: BLAST={row['blast']} | "
            f"Adrenal={row['steroidogenesis']} | "
            f"ABC={row['abc_score']} | {row['overall']}"
        )
    if args.open:
        try:
            if sys.platform == "win32":
                os.startfile(str(html_path))  # type: ignore[attr-defined]
            else:
                import webbrowser
                webbrowser.open(html_path.resolve().as_uri())
        except Exception as exc:
            print(f"[LATAM-VALID] No se pudo abrir HTML: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
