"""
latam_coverage_optimizer.py - Prioriza candidatos para cerrar la brecha
oficial de cobertura HLA South America/LATAM.

Lee resultados locales ya existentes (MHCflurry + A+B+C) y produce un
reporte con peptidos que cubren alelos ausentes del cocktail actual.

No llama APIs ni modelos pagos. No valida seguridad: solo propone candidatos
para la siguiente ronda de NetMHCpan/BLAST/A+B+C/3D.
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

# Mismo panel usado por epitope_expander/mhcflurry_validator.
HLA_FREQ_LATAM = {
    "HLA-A*02:01": 0.18,
    "HLA-A*24:02": 0.20,
    "HLA-A*01:01": 0.08,
    "HLA-A*03:01": 0.06,
    "HLA-A*68:01": 0.12,
    "HLA-B*07:02": 0.04,
    "HLA-B*35:01": 0.15,
}

# Resultado oficial pegado por el usuario desde IEDB web tool el 2026-06-02.
# El JSON automatico queda vacio porque IEDB bloqueo la API publica.
DEFAULT_OFFICIAL_SOUTH_AMERICA_PCT = 32.93

EXCLUDED_IMMUNOLOGY_GENES = {"CYP11B2", "CYP11B1", "STAR", "CYP11A1"}
BINDER_CLASSES = {"STRONG", "WEAK"}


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
        print(f"[LATAM] Error leyendo {files[0].name}: {exc}")
        return None, files[0]


def load_expander_candidates(limit: int) -> tuple[list[dict], Path | None]:
    data, path = latest_json("*_epitope_expander.json")
    if not data:
        return [], path
    candidates = []
    for cand in data.get("candidatos_rankeados", []):
        gene = (cand.get("gen") or "").upper()
        pep = cand.get("secuencia") or ""
        if cand.get("audit_status") != "NOVEDOSO":
            continue
        if gene in EXCLUDED_IMMUNOLOGY_GENES:
            continue
        if not (8 <= len(pep) <= 11):
            continue
        candidates.append(cand)
        if len(candidates) >= limit:
            break
    return candidates, path


def hardy_weinberg_coverage(alleles: set[str]) -> float:
    """Cobertura aproximada local: 1 - producto((1 - freq)^2)."""
    miss_prob = 1.0
    for allele in alleles:
        freq = HLA_FREQ_LATAM.get(allele, 0.0)
        miss_prob *= (1.0 - freq) ** 2
    return round((1.0 - miss_prob) * 100.0, 1)


def load_current_cocktail() -> dict:
    data, path = latest_json("*_extra_validations_CORREGIDA.json")
    if not data:
        data, path = latest_json("*_extra_validations*.json")
    cocktail = (data or {}).get("cobertura_cocktail") or {}
    current_alleles = set(cocktail.get("alelos_union") or [])
    current_peptides = {
        item.get("peptide")
        for item in cocktail.get("aporte_por_peptido", [])
        if item.get("peptide")
    }
    if not current_alleles:
        for item in (data or {}).get("candidatos", []):
            allele = item.get("allele_referencia")
            peptide = item.get("peptide")
            if allele:
                current_alleles.add(allele)
            if peptide:
                current_peptides.add(peptide)
    return {
        "source": str(path) if path else None,
        "source_name": path.name if path else "-",
        "local_pct": cocktail.get("cobertura_pct"),
        "veredicto": cocktail.get("veredicto"),
        "current_alleles": current_alleles,
        "current_peptides": current_peptides,
    }


def load_official_south_america_pct() -> tuple[float, str]:
    """Usa resultado IEDB si existe; si no, el valor manual pegado en consola."""
    data, path = latest_json("*_iedb_population_coverage.json")
    by_pop = (data or {}).get("cobertura_cocktail_por_poblacion") or {}
    south = by_pop.get("South America") or by_pop.get("SouthAmerica")
    if isinstance(south, dict) and south.get("coverage_pct") is not None:
        return float(south["coverage_pct"]), path.name if path else "IEDB JSON"
    env_val = os.environ.get("CONN_CURE_IEDB_SA_COVERAGE")
    if env_val:
        try:
            return float(env_val), "CONN_CURE_IEDB_SA_COVERAGE"
        except ValueError:
            pass
    return DEFAULT_OFFICIAL_SOUTH_AMERICA_PCT, "IEDB web manual 2026-06-02"


def build_safety_indexes() -> dict:
    blast, _ = latest_json("*_blast_human_proteome.json")
    steroid, _ = latest_json("*_steroidogenesis_safety.json")
    categorizer, _ = latest_json("*_candidate_categorizer.json")

    idx = {}
    for row in (blast or {}).get("candidatos", []):
        pep = row.get("peptide")
        if pep:
            idx.setdefault(pep, {})["blast"] = row.get("veredicto_seguridad")
    for row in (steroid or {}).get("candidatos", []):
        pep = row.get("peptide")
        if pep:
            idx.setdefault(pep, {})["steroid"] = row.get("veredicto_global")
    for row in (categorizer or {}).get("candidatos", []):
        pep = row.get("peptide")
        if pep:
            idx.setdefault(pep, {})["tier"] = row.get("tier")
            idx.setdefault(pep, {})["category"] = row.get("categoria")
            idx.setdefault(pep, {})["risk"] = row.get("riesgo_autoinmunidad")
    return idx


def classify_next_step(candidate: dict, safety: dict) -> str:
    blast = safety.get("blast")
    steroid = safety.get("steroid")
    if steroid == "VETO_CRITICO":
        return "EXCLUIR"
    if blast in {"RIESGO_ALTO_AUTOINMUNIDAD", "VETO_ALTO_RIESGO_GENERAL"}:
        return "REVISAR_SEGURIDAD"
    if not blast:
        return "VALIDAR_BLAST_ABC"
    return "VALIDAR_3D_SI_CONFIRMA"


def score_candidate(candidate: dict, missing_alleles: list[str],
                    current_alleles: set[str]) -> dict | None:
    pep = candidate.get("secuencia")
    gene = (candidate.get("gen") or "").upper()
    if not pep or pep in EXCLUDED_IMMUNOLOGY_GENES:
        return None
    if gene in EXCLUDED_IMMUNOLOGY_GENES:
        return None

    preds = candidate.get("predicciones_completas") or {}
    missing_hits = []
    all_hits = []
    for allele, pred in preds.items():
        klass = pred.get("binding_class")
        if klass not in BINDER_CLASSES:
            continue
        hit = {
            "allele": allele,
            "ic50_nM": pred.get("ic50_nM"),
            "binding_class": klass,
            "freq_latam": HLA_FREQ_LATAM.get(allele, 0.0),
        }
        all_hits.append(hit)
        if allele in missing_alleles:
            missing_hits.append(hit)

    if not missing_hits:
        return None

    new_alleles = current_alleles | {h["allele"] for h in all_hits}
    before = hardy_weinberg_coverage(current_alleles)
    after = hardy_weinberg_coverage(new_alleles)

    score = 0.0
    for hit in missing_hits:
        freq_bonus = hit["freq_latam"] * 100.0
        class_bonus = 55.0 if hit["binding_class"] == "STRONG" else 25.0
        ic50 = hit.get("ic50_nM") or 500.0
        affinity_bonus = max(0.0, 500.0 - float(ic50)) / 500.0 * 20.0
        score += freq_bonus + class_bonus + affinity_bonus

    if gene in {"CACNA1D", "KCNJ5", "ATP1A1", "ATP2B3", "CTNNB1", "CLCN2"}:
        score += 12.0

    return {
        "peptide": pep,
        "gene": gene,
        "mutation": candidate.get("mutacion"),
        "veredicto_mhcflurry": candidate.get("veredicto"),
        "ic50_min_nM": candidate.get("ic50_min_nM"),
        "missing_hits": missing_hits,
        "all_binder_alleles": sorted({h["allele"] for h in all_hits}),
        "local_coverage_before_pct": before,
        "local_coverage_after_pct": after,
        "local_delta_pct": round(after - before, 1),
        "latam_optimizer_score": round(score, 2),
        "source_expander_score": candidate.get("expander_score"),
    }


def deep_scan_missing_alleles(missing_alleles: list[str], limit: int) -> tuple[list[dict], Path | None]:
    """Corre MHCflurry local sobre candidatos del expander para alelos faltantes."""
    if not missing_alleles:
        return [], None
    candidates, source = load_expander_candidates(limit)
    if not candidates:
        return [], source

    try:
        from tools.mhcflurry_validator import consolidar_resultados, predecir_mhcflurry
    except Exception as exc:
        print(f"[LATAM] No se pudo importar MHCflurry validator: {exc}")
        return [], source

    peptides = sorted({c["secuencia"] for c in candidates})
    print(
        f"[LATAM] Barrido profundo local: {len(peptides)} peptidos x "
        f"{len(missing_alleles)} alelos faltantes"
    )
    predictions = predecir_mhcflurry(peptides, missing_alleles)
    if not predictions:
        return [], source
    consolidated = consolidar_resultados(candidates, predictions)
    return consolidated, source


def optimize(deep_scan_limit: int = 500) -> dict:
    mhc, mhc_path = latest_json("*_mhcflurry_validator.json")
    if not mhc:
        raise RuntimeError("No hay *_mhcflurry_validator.json. Ejecuta MHCflurry primero.")

    current = load_current_cocktail()
    official_sa, official_source = load_official_south_america_pct()
    current_alleles = set(current["current_alleles"])
    missing = [
        allele for allele, _freq in sorted(
            HLA_FREQ_LATAM.items(),
            key=lambda item: item[1],
            reverse=True,
        )
        if allele not in current_alleles
    ]

    safety_idx = build_safety_indexes()
    proposals = []
    deep_scan_used = False
    deep_scan_source = None
    for cand in mhc.get("candidatos_validados", []):
        if cand.get("secuencia") in current["current_peptides"]:
            continue
        scored = score_candidate(cand, missing, current_alleles)
        if not scored:
            continue
        safety = safety_idx.get(scored["peptide"], {})
        scored["safety_context"] = safety
        scored["next_step"] = classify_next_step(scored, safety)
        scored["source_stage"] = "mhcflurry_top_validated"
        proposals.append(scored)

    if not proposals and missing and deep_scan_limit > 0:
        print("[LATAM] Top MHCflurry no cubre alelos faltantes; ampliando busqueda local.")
        deep_scan_used = True
        deep_candidates, deep_source = deep_scan_missing_alleles(missing, deep_scan_limit)
        deep_scan_source = str(deep_source) if deep_source else None
        seen = set(current["current_peptides"])
        for cand in deep_candidates:
            if cand.get("secuencia") in seen:
                continue
            scored = score_candidate(cand, missing, current_alleles)
            if not scored:
                continue
            seen.add(scored["peptide"])
            safety = safety_idx.get(scored["peptide"], {})
            scored["safety_context"] = safety
            scored["next_step"] = classify_next_step(scored, safety)
            scored["source_stage"] = "expander_deep_mhcflurry"
            proposals.append(scored)

    proposals.sort(key=lambda c: (
        c["next_step"] == "EXCLUIR",
        -c["latam_optimizer_score"],
        -c["local_delta_pct"],
        c["ic50_min_nM"] if c["ic50_min_nM"] is not None else 99999,
    ))

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "source_mhcflurry": str(mhc_path) if mhc_path else None,
        "source_cocktail": current["source"],
        "official_south_america_pct": official_sa,
        "official_south_america_source": official_source,
        "local_cocktail_pct": current["local_pct"],
        "local_cocktail_verdict": current["veredicto"],
        "current_alleles": sorted(current_alleles),
        "missing_alleles_by_frequency": missing,
        "target_gap": "South America official <60%; add binders for missing LATAM alleles before updating dossier claims.",
        "deep_scan_used": deep_scan_used,
        "deep_scan_limit": deep_scan_limit,
        "deep_scan_source": deep_scan_source,
        "proposals": proposals,
        "recommended_top": proposals[:10],
    }


def render_html(result: dict) -> str:
    esc = html.escape
    rows = []
    for i, c in enumerate(result["proposals"][:30], 1):
        hits = "<br>".join(
            f"{esc(h['allele'])}: {esc(str(h.get('ic50_nM')))} nM "
            f"({esc(h['binding_class'])})"
            for h in c["missing_hits"]
        )
        safety = c.get("safety_context") or {}
        safety_text = "<br>".join(
            f"{esc(k)}: {esc(str(v))}" for k, v in safety.items() if v
        ) or "PENDIENTE"
        rows.append(
            "<tr>"
            f"<td>{i}</td>"
            f"<td><code>{esc(c['peptide'])}</code></td>"
            f"<td>{esc(str(c.get('gene') or '-'))}</td>"
            f"<td>{esc(str(c.get('mutation') or '-'))}</td>"
            f"<td>{hits}</td>"
            f"<td>{esc(str(c.get('ic50_min_nM') or '-'))}</td>"
            f"<td>{esc(str(c['local_delta_pct']))} pp</td>"
            f"<td>{esc(str(c['latam_optimizer_score']))}</td>"
            f"<td>{safety_text}</td>"
            f"<td><b>{esc(c['next_step'])}</b><br><span class='muted'>{esc(c.get('source_stage', '-'))}</span></td>"
            "</tr>"
        )

    missing = ", ".join(result["missing_alleles_by_frequency"]) or "-"
    current = ", ".join(result["current_alleles"]) or "-"
    if not rows:
        table_body = (
            "<tr><td colspan='10'>No hay candidatos en el top MHCflurry actual "
            "que cubran alelos faltantes. Ejecutar nueva expansion focalizada "
            "en HLA-A*24:02/HLA-A*68:01.</td></tr>"
        )
    else:
        table_body = "".join(rows)

    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Optimizador Cobertura LATAM</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#172033;background:#f8fafc}}
h1{{font-size:24px;margin-bottom:4px;color:#12245a}}
h2{{font-size:18px;margin-top:24px;color:#12245a}}
.muted{{color:#5f6b7a;font-size:13px}}
.box{{background:white;border-left:4px solid #1d4ed8;padding:12px 14px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}}
.warn{{border-left-color:#f97316;background:#fff7ed}}
table{{border-collapse:collapse;width:100%;font-size:12px;background:white}}
th{{background:#1f2a70;color:white;text-align:left;padding:7px}}
td{{border:1px solid #d8dee9;padding:7px;vertical-align:top}}
code{{font-family:Consolas,monospace;background:#eef2ff;padding:2px 4px;border-radius:3px}}
</style></head><body>
<h1>CONN-CURE - Optimizador de cobertura LATAM</h1>
<p class="muted">Generado: {esc(generated)}. Analisis computacional interno; no es validacion clinica.</p>

<div class="box warn">
<p><b>Hallazgo clave:</b> la cobertura oficial IEDB South America disponible es
<b>{esc(str(result['official_south_america_pct']))}%</b>
({esc(result['official_south_america_source'])}).</p>
<p>El calculo local previo del cocktail fue {esc(str(result.get('local_cocktail_pct')))}%.
Por tanto, el dossier debe tratar la cobertura LATAM como brecha abierta hasta
confirmar nuevos alelos en IEDB.</p>
</div>

<div class="box">
<p><b>Alelos actuales del cocktail:</b> {esc(current)}</p>
<p><b>Alelos faltantes priorizados:</b> {esc(missing)}</p>
<p><b>Accion recomendada:</b> validar primero los candidatos con
VALIDAR_BLAST_ABC. Solo despues actualizar cocktail, patente o dossier.</p>
</div>

<h2>Candidatos propuestos para subir cobertura</h2>
<table>
<tr><th>#</th><th>Peptido</th><th>Gen</th><th>Mutacion</th><th>Hits en alelos faltantes</th><th>IC50 min</th><th>Delta local</th><th>Score</th><th>Seguridad conocida</th><th>Siguiente paso</th></tr>
{table_body}
</table>

<h2>Lectura ejecutiva</h2>
<div class="box">
<p>FLAMAVDNL sigue siendo el lead estructural mas limpio. Este reporte no lo reemplaza:
busca companeros de cocktail para que South America no quede en 32.93%.</p>
<p>Los candidatos nuevos no deben entrar al dossier principal como promesa; entran como
anexo de trabajo hasta pasar BLAST humano, panel esteroidogenico, A+B+C y 3D.</p>
</div>
</body></html>"""


def save_outputs(result: dict) -> tuple[Path, Path]:
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_latam_coverage_optimizer.json"
    html_path = REPORTES / f"CONN_CURE_LATAM_Coverage_Optimizer_{ts}.html"
    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    html_path.write_text(render_html(result), encoding="utf-8")
    return json_path, html_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--open", action="store_true", help="Abrir HTML al terminar")
    parser.add_argument(
        "--deep-scan-limit",
        type=int,
        default=500,
        help="Candidatos del expander a revisar con MHCflurry local si el top validado no cubre alelos faltantes",
    )
    args = parser.parse_args(argv)

    print("=" * 72)
    print("CONN-CURE - Optimizador cobertura LATAM")
    print("=" * 72)
    result = optimize(deep_scan_limit=args.deep_scan_limit)
    json_path, html_path = save_outputs(result)
    print(f"[LATAM] Oficial South America: {result['official_south_america_pct']}%")
    print(f"[LATAM] Alelos actuales: {', '.join(result['current_alleles']) or '-'}")
    print(
        f"[LATAM] Alelos faltantes: "
        f"{', '.join(result['missing_alleles_by_frequency']) or '-'}"
    )
    print(f"[LATAM] Propuestas generadas: {len(result['proposals'])}")
    for i, cand in enumerate(result["recommended_top"][:5], 1):
        hit_str = ", ".join(h["allele"] for h in cand["missing_hits"])
        print(
            f"  {i}. {cand['peptide']} ({cand['gene']} {cand.get('mutation')}) "
            f"-> {hit_str} | {cand['next_step']}"
        )
    print(f"[LATAM] JSON: {json_path}")
    print(f"[LATAM] HTML: {html_path}")

    if args.open:
        try:
            if sys.platform == "win32":
                os.startfile(str(html_path))  # type: ignore[attr-defined]
            else:
                import webbrowser
                webbrowser.open(html_path.resolve().as_uri())
        except Exception as exc:
            print(f"[LATAM] No se pudo abrir HTML automaticamente: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
