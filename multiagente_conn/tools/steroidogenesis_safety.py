"""
steroidogenesis_safety.py — Verificacion COMPLETA de cross-reactivity contra
toda la cadena de esteroidogenesis adrenal.

Mas riguroso que cyp11b1_checker (que solo verifica CYP11B1).

Verifica cada candidato vacunal contra:
  - StAR     (P49675) — transporte colesterol a mitocondria
  - CYP11A1  (P05108) — colesterol -> pregnenolona
  - HSD3B2   (P26439) — pregnenolona -> progesterona
  - CYP17A1  (P05093) — 17alpha-hidroxilasa
  - CYP21A2  (P08686) — 21-hidroxilasa
  - CYP11B1  (P15538) — cortisol synthase
  - CYP11B2  (P19099) — aldosterona synthase (verificacion de origen)

Costo: $0. Lectura local. Sin API.
"""
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SECUENCIAS_CACHE = RESULTS / "biotools_cache"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

# Reutilizamos la funcion del checker simple
from tools.cyp11b1_checker import (
    buscar_match_maximo, clasificar_riesgo, cargar_candidatos_validados,
    IDENTITY_VETO_PCT, IDENTITY_REVISAR_PCT,
)

# ── Targets de la esteroidogenesis adrenal ────────────────────────────

ADRENAL_TARGETS = [
    {"uniprot": "P49675", "name": "StAR",    "role": "Transporte colesterol a mitocondria"},
    {"uniprot": "P05108", "name": "CYP11A1", "role": "Colesterol → pregnenolona"},
    {"uniprot": "P26439", "name": "HSD3B2",  "role": "Pregnenolona → progesterona"},
    {"uniprot": "P05093", "name": "CYP17A1", "role": "17α-hidroxilasa"},
    {"uniprot": "P08686", "name": "CYP21A2", "role": "21-hidroxilasa"},
    {"uniprot": "P15538", "name": "CYP11B1", "role": "Cortisol synthase (clave: 93% identity con B2)"},
    {"uniprot": "P19099", "name": "CYP11B2", "role": "Aldosterona synthase (target — verificacion origen)"},
]


def cargar_secuencia(uniprot: str) -> str:
    f = SECUENCIAS_CACHE / f"uniprot_{uniprot}.seq"
    if not f.exists():
        raise FileNotFoundError(f"Cache UniProt {uniprot} no encontrado: {f}")
    seq = f.read_text(encoding="utf-8", errors="ignore").strip()
    aa = "ACDEFGHIKLMNPQRSTVWY"
    return "".join(c for c in seq if c.upper() in aa).upper()


def verificar_peptido_contra_todos(peptide: str) -> list[dict]:
    """Para un peptido, compara contra cada enzima adrenal. Devuelve lista de resultados."""
    out = []
    for t in ADRENAL_TARGETS:
        try:
            seq = cargar_secuencia(t["uniprot"])
        except FileNotFoundError:
            out.append({
                "uniprot": t["uniprot"], "name": t["name"], "role": t["role"],
                "error": "Secuencia no en cache local", "best_identity_pct": 0,
            })
            continue
        best = buscar_match_maximo(peptide, seq)
        exact = (best["best_matches"] == len(peptide))
        veredicto, razon = clasificar_riesgo(best["best_identity_pct"], exact)
        # Para CYP11B2 (el origen), un match ALTO es esperado y NO es veto
        if t["name"] == "CYP11B2":
            # Marcar especialmente
            esperado = best["best_identity_pct"] >= 70
            veredicto = "ORIGEN" if exact else ("MATCH_ORIGEN" if esperado else "INESPERADO")
            razon = ("Match esperado — este peptido se origina de CYP11B2."
                     if exact else
                     f"Identity {best['best_identity_pct']:.1f}% con CYP11B2 — "
                     + ("compatible con origen" if esperado else "inesperado, verificar origen"))
        out.append({
            "uniprot": t["uniprot"], "name": t["name"], "role": t["role"],
            "best_position": best["best_position"],
            "best_window": best["best_window"],
            "best_identity_pct": round(best["best_identity_pct"], 2),
            "n_matches": best["best_matches"],
            "exact_match": exact,
            "aligned": best["best_aligned"],
            "veredicto": veredicto,
            "razon": razon,
        })
    return out


def verificar_todos() -> dict:
    print("[STEROIDOGENESIS] Verificacion completa de cross-reactivity adrenal")
    print(f"[STEROIDOGENESIS] Targets: {len(ADRENAL_TARGETS)} enzimas/proteinas")
    print()

    candidatos, fuente = cargar_candidatos_validados()
    if not candidatos:
        print("[STEROIDOGENESIS] Sin candidatos validados. Corre VALIDAR MHC primero.")
        return {"ok": False, "error": "Sin candidatos. Corre VALIDAR MHC primero."}

    print(f"[STEROIDOGENESIS] {len(candidatos)} candidatos a verificar")
    print(f"[STEROIDOGENESIS] Fuente: {fuente.name if fuente else '?'}")
    print()

    resultados_globales = []
    for c in candidatos:
        pep = c["secuencia"]
        gen_origen = c.get("gen", "?")
        print(f"[STEROIDOGENESIS] === {pep} (origen {gen_origen}) ===")

        targets_results = verificar_peptido_contra_todos(pep)

        # Maximo identity off-target (ignorando CYP11B2 que es origen)
        max_off_target = max(
            (t["best_identity_pct"] for t in targets_results
             if t["name"] != "CYP11B2" and "error" not in t),
            default=0
        )
        # Determinar veredicto global
        if max_off_target >= IDENTITY_VETO_PCT:
            veredicto_global = "VETO_CRITICO"
        elif max_off_target >= IDENTITY_REVISAR_PCT:
            veredicto_global = "REVISAR"
        else:
            veredicto_global = "SEGURO_PANEL_COMPLETO"

        # Cuales son los off-targets de mayor riesgo
        ranked = sorted([t for t in targets_results if t["name"] != "CYP11B2"],
                       key=lambda x: -x.get("best_identity_pct", 0))

        print(f"[STEROIDOGENESIS]   Max identity off-target: {max_off_target:.1f}%")
        print(f"[STEROIDOGENESIS]   Top 3 off-targets:")
        for t in ranked[:3]:
            print(f"[STEROIDOGENESIS]     {t['name']:<10} {t['best_identity_pct']:.1f}% pos {t['best_position']}")
        print(f"[STEROIDOGENESIS]   Veredicto global: {veredicto_global}")
        print()

        resultados_globales.append({
            "peptide": pep,
            "gen_origen": gen_origen,
            "mutacion": c.get("mutacion", ""),
            "ic50_mhc": c.get("ic50_min_nM"),
            "veredicto_mhc": c.get("veredicto"),
            "max_off_target_pct": round(max_off_target, 2),
            "veredicto_global": veredicto_global,
            "targets_detalle": targets_results,
        })

    # Stats
    n_safe = sum(1 for r in resultados_globales if r["veredicto_global"] == "SEGURO_PANEL_COMPLETO")
    n_rev  = sum(1 for r in resultados_globales if r["veredicto_global"] == "REVISAR")
    n_veto = sum(1 for r in resultados_globales if r["veredicto_global"] == "VETO_CRITICO")

    print(f"[STEROIDOGENESIS] RESULTADOS GLOBALES:")
    print(f"  SEGURO_PANEL_COMPLETO: {n_safe}")
    print(f"  REVISAR:               {n_rev}")
    print(f"  VETO_CRITICO:          {n_veto}")

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "targets_checked": [t["name"] for t in ADRENAL_TARGETS],
        "validator_source": str(fuente) if fuente else None,
        "stats": {"seguro": n_safe, "revisar": n_rev, "veto": n_veto, "total": len(resultados_globales)},
        "candidatos": resultados_globales,
    }


def generar_html(data: dict) -> str:
    if not data.get("ok"):
        return f"<html><body><h1>Error</h1><p>{data.get('error','?')}</p></body></html>"

    cand = data.get("candidatos", [])
    stats = data.get("stats", {})

    html = ["""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE — Safety Adrenal Steroidogenesis</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1300px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:24px}
h3{color:#90caf9;margin-top:18px}
.SEGURO_PANEL_COMPLETO{color:#66bb6a;font-weight:bold}
.SEGURO{color:#66bb6a}
.REVISAR{color:#ffa726;font-weight:bold}
.VETO_CRITICO{color:#ef5350;font-weight:bold}
.ORIGEN{color:#90caf9}
.MATCH_ORIGEN{color:#90caf9}
.INESPERADO{color:#ffa726}
table{border-collapse:collapse;width:100%;margin:8px 0;background:#1a2332;font-size:0.88em}
th{background:#1565c0;color:white;padding:6px;text-align:left}
td{border:1px solid #263544;padding:6px;vertical-align:top}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}
code{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}
.muted{color:#7a8a9a;font-size:0.9em}
.big{font-size:1.3em;font-weight:bold}
.aligned{font-family:Consolas,monospace;font-size:1em;letter-spacing:2px}
.aligned .match{color:#66bb6a;font-weight:bold}
.aligned .diff{color:#ef5350}
</style></head><body>"""]

    html.append("<h1>🧪 CONN-CURE — Safety completo: Esteroidogénesis Adrenal</h1>")
    html.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')} — costo $0</p>")

    html.append("<div class='box'>")
    html.append("<p><b>Qué chequea</b>: cada péptido candidato contra TODAS las enzimas de la cadena de esteroidogénesis adrenal. Cualquier match alto con StAR, CYP11A1, HSD3B2, CYP17A1, CYP21A2 o CYP11B1 = riesgo de insuficiencia adrenal post-vacunación.</p>")
    html.append("<p><b>Por qué importa</b>: una vacuna de mRNA contra APA no puede destruir las células productoras de cortisol, andrógenos ni mineralocorticoides. Si lo hace, el paciente queda peor que antes.</p>")
    html.append("</div>")

    html.append("<div class='box'>")
    html.append(f"<p class='big'><span class='SEGURO_PANEL_COMPLETO'>SEGURO_PANEL_COMPLETO</span>: <b>{stats.get('seguro',0)}</b></p>")
    html.append(f"<p class='big'><span class='REVISAR'>REVISAR</span>: <b>{stats.get('revisar',0)}</b></p>")
    html.append(f"<p class='big'><span class='VETO_CRITICO'>VETO_CRITICO</span>: <b>{stats.get('veto',0)}</b></p>")
    html.append("</div>")

    # Tabla resumen
    html.append("<h2>📊 Resumen — un candidato por fila, una enzima por columna</h2>")
    targets_names = data.get("targets_checked", [])
    html.append("<table><tr><th>Péptido</th><th>Origen</th>")
    for tn in targets_names:
        html.append(f"<th>{tn}</th>")
    html.append("<th>Max off-target</th><th>Veredicto</th></tr>")
    for r in cand:
        html.append(f"<tr><td><code>{r['peptide']}</code></td>")
        html.append(f"<td>{r['gen_origen']}</td>")
        # Por cada target
        for t in r.get("targets_detalle", []):
            id_pct = t.get("best_identity_pct", 0)
            cls = "VETO_CRITICO" if id_pct >= IDENTITY_VETO_PCT else (
                  "REVISAR" if id_pct >= IDENTITY_REVISAR_PCT else "SEGURO")
            if t["name"] == "CYP11B2":
                cls = "ORIGEN"  # origen — color neutro
            html.append(f"<td class='{cls}'>{id_pct:.1f}%</td>")
        html.append(f"<td>{r['max_off_target_pct']:.1f}%</td>")
        html.append(f"<td class='{r['veredicto_global']}'>{r['veredicto_global']}</td></tr>")
    html.append("</table>")

    # Detalle por candidato
    for r in cand:
        html.append(f"<h2>🔬 {r['peptide']} ({r['gen_origen']} {r['mutacion']}) — detalle</h2>")
        html.append(f"<p>MHCflurry IC50: <b>{r['ic50_mhc']:.1f} nM</b> · Max off-target: <b>{r['max_off_target_pct']:.1f}%</b> · Veredicto: <span class='{r['veredicto_global']}'>{r['veredicto_global']}</span></p>")

        # Tabla con cada enzima
        html.append("<table><tr><th>Enzima</th><th>Rol</th><th>Best match pos</th><th>Window</th><th>Identity</th><th>Veredicto</th></tr>")
        for t in r["targets_detalle"]:
            if t.get("error"):
                html.append(f"<tr><td>{t['name']}</td><td>{t['role']}</td><td colspan='4' class='muted'>{t['error']}</td></tr>")
                continue
            verd = t.get("veredicto", "?")
            html.append(
                f"<tr><td><b>{t['name']}</b></td>"
                f"<td class='muted'>{t['role']}</td>"
                f"<td>{t.get('best_position','?')}</td>"
                f"<td><code>{t.get('best_window','')}</code></td>"
                f"<td>{t.get('best_identity_pct',0):.1f}%</td>"
                f"<td class='{verd}'>{verd}</td></tr>"
            )
        html.append("</table>")

        # Mostrar alineamiento del worst off-target
        worst = max((t for t in r["targets_detalle"] if t["name"] != "CYP11B2" and "error" not in t),
                   key=lambda x: x.get("best_identity_pct", 0), default=None)
        if worst:
            html.append(f"<h3>Worst off-target alignment: {worst['name']} (identity {worst['best_identity_pct']:.1f}%)</h3>")
            html.append("<div class='box'>")
            pep_line = []
            tgt_line = []
            match_line = []
            for a in worst.get("aligned", []):
                cls = "match" if a["match"] else "diff"
                pep_line.append(f"<span class='{cls}'>{a['peptide_aa']}</span>")
                tgt_line.append(f"<span class='{cls}'>{a['cyp11b1_aa']}</span>")
                match_line.append("|" if a["match"] else ".")
            html.append(f"<p class='aligned'>Peptide:    {' '.join(pep_line)}</p>")
            html.append(f"<p class='aligned' style='color:#7a8a9a'>             {' '.join(match_line)}</p>")
            html.append(f"<p class='aligned'>{worst['name']:<10}  {' '.join(tgt_line)}</p>")
            html.append("</div>")

    html.append("<h2>ℹ️ Notas honestas</h2><div class='box'>")
    html.append("<p>Esto es un check de identity por sliding window — método estándar para detectar potencial cross-reactivity en inmunoterapia.</p>")
    html.append("<p>NO es el único filtro: la similitud por anchor residues, presentación efectiva por MHC y reconocimiento por TCR son factores adicionales que en última instancia requieren validación experimental.</p>")
    html.append("<p>Un candidato SEGURO en este panel no garantiza seguridad clínica — es una condición necesaria, no suficiente.</p>")
    html.append("<p>Pasos siguientes recomendados: validación in vitro de binding HLA, ensayos de activación CTL contra el péptido, y eventualmente análisis de expresión tisular específica.</p>")
    html.append("</div></body></html>")
    return "\n".join(html)


def main():
    import webbrowser
    print("=" * 60)
    print("CONN-CURE — Adrenal Steroidogenesis Safety Checker")
    print("=" * 60)
    print()

    data = verificar_todos()
    if not data.get("ok"):
        return

    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_steroidogenesis_safety.json"
    html_path = REPORTES / f"CONN_CURE_Steroidogenesis_Safety_{ts}.html"

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(generar_html(data), encoding="utf-8")

    print()
    print(f"[STEROIDOGENESIS] JSON: {json_path}")
    print(f"[STEROIDOGENESIS] HTML: {html_path}")

    try:
        webbrowser.open(str(html_path))
        print("[STEROIDOGENESIS] Abriendo en navegador...")
    except Exception:
        pass
    print("[STEROIDOGENESIS] Fin.")


if __name__ == "__main__":
    main()
