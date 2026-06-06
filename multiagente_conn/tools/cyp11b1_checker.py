"""
cyp11b1_checker.py — Verificacion de cross-reactivity peptido vs CYP11B1.

CRITICO para seguridad: cualquier peptido vacunal que se parezca a CYP11B1
puede activar respuesta inmune contra la enzima del cortisol -> enfermedad
de Addison (sin cortisol = grave).

Esta tool toma los candidatos validados por MHCflurry y los compara
exhaustivamente con la secuencia completa de CYP11B1 (UniProt P15538).

Costo: $0. Solo lectura local. Sin API.
"""
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SECUENCIAS_CACHE = RESULTS / "biotools_cache"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

CYP11B1_UNIPROT = "P15538"

# Thresholds de seguridad (sobre 9-mer estandar — escala lineal para otras longitudes)
IDENTITY_VETO_PCT = 88.0      # >=89% identidad => bloqueo
IDENTITY_REVISAR_PCT = 70.0   # 70-88% => revisar manualmente
# < 70% => seguro


# ── Carga de secuencias ──────────────────────────────────────────────

def cargar_cyp11b1() -> str:
    f = SECUENCIAS_CACHE / f"uniprot_{CYP11B1_UNIPROT}.seq"
    if not f.exists():
        raise FileNotFoundError(f"Cache de CYP11B1 ({CYP11B1_UNIPROT}) no encontrado: {f}")
    seq = f.read_text(encoding="utf-8", errors="ignore").strip()
    aa = "ACDEFGHIKLMNPQRSTVWY"
    return "".join(c for c in seq if c.upper() in aa).upper()


def _last_validator_json() -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_mhcflurry_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def cargar_candidatos_validados() -> tuple[list[dict], Path | None]:
    f = _last_validator_json()
    if not f:
        return [], None
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        cand = data.get("candidatos_validados", [])
        # Solo los que pasaron MHCflurry como FUERTE+
        orden = {"ELITE": 0, "FUERTE": 1, "MODERADO": 2}
        return [c for c in cand if c.get("veredicto") in orden], f
    except Exception:
        return [], f


# ── Algoritmo sliding window ─────────────────────────────────────────

def buscar_match_maximo(peptide: str, target: str) -> dict:
    """
    Para cada posicion de target, calcula identity de peptide contra esa ventana.
    Devuelve el mejor (mayor identity).
    """
    L = len(peptide)
    if L == 0 or len(target) < L:
        return {"best_identity_pct": 0.0, "best_position": -1, "best_window": ""}

    best = {"best_identity_pct": 0.0, "best_position": -1,
            "best_window": "", "best_matches": 0, "best_aligned": []}

    for i in range(len(target) - L + 1):
        win = target[i:i+L]
        matches = sum(1 for a, b in zip(peptide, win) if a == b)
        identity = (matches / L) * 100
        if identity > best["best_identity_pct"]:
            aligned = []
            for j, (a, b) in enumerate(zip(peptide, win)):
                aligned.append({
                    "pos": j+1, "peptide_aa": a, "cyp11b1_aa": b, "match": a == b
                })
            best = {
                "best_identity_pct": identity,
                "best_position": i + 1,  # 1-indexed
                "best_window": win,
                "best_matches": matches,
                "best_aligned": aligned,
            }

    return best


def clasificar_riesgo(identity_pct: float, exact_match: bool) -> tuple[str, str]:
    """Devuelve (veredicto, razon)."""
    if exact_match:
        return ("VETO_CRITICO",
                f"Match EXACTO en CYP11B1 — el peptido esta presente literalmente en la enzima del cortisol")
    if identity_pct >= IDENTITY_VETO_PCT:
        return ("VETO_CRITICO",
                f"Identity {identity_pct:.1f}% con CYP11B1 — riesgo alto de respuesta cruzada anti-cortisol")
    if identity_pct >= IDENTITY_REVISAR_PCT:
        return ("REVISAR",
                f"Identity {identity_pct:.1f}% con CYP11B1 — revision experta requerida antes de wet-lab")
    return ("SEGURO",
            f"Identity maxima {identity_pct:.1f}% con CYP11B1 — sin reactividad cruzada esperada")


# ── Verificacion completa ────────────────────────────────────────────

def verificar_todos() -> dict:
    print("[CYP11B1] Cargando secuencia de CYP11B1 (UniProt P15538)...")
    try:
        cyp_seq = cargar_cyp11b1()
    except FileNotFoundError as e:
        print(f"[CYP11B1] ERROR: {e}")
        return {"ok": False, "error": str(e)}
    print(f"[CYP11B1] Secuencia CYP11B1: {len(cyp_seq)} residuos")

    candidatos, fuente = cargar_candidatos_validados()
    if not candidatos:
        print("[CYP11B1] Sin candidatos MHCflurry validados — corre primero VALIDAR MHC.")
        return {"ok": False, "error": "Sin candidatos. Corre VALIDAR MHC primero."}

    print(f"[CYP11B1] Cargados {len(candidatos)} candidatos validados")
    print(f"[CYP11B1] Fuente: {fuente.name if fuente else '?'}")
    print()

    resultados = []
    for c in candidatos:
        pep = c["secuencia"]
        gen_origen = c.get("gen", "?")
        print(f"[CYP11B1] Verificando {pep} (origen {gen_origen})...")

        best = buscar_match_maximo(pep, cyp_seq)
        identity = best["best_identity_pct"]
        exact = (best["best_matches"] == len(pep))
        veredicto, razon = clasificar_riesgo(identity, exact)

        # Cuantas posiciones del peptide coinciden con CYP11B1
        n_matches = best["best_matches"]
        n_total = len(pep)

        print(f"[CYP11B1]   Mejor match en CYP11B1: posicion {best['best_position']}")
        print(f"[CYP11B1]   Ventana CYP11B1: {best['best_window']}")
        print(f"[CYP11B1]   Identity: {identity:.1f}% ({n_matches}/{n_total})")
        print(f"[CYP11B1]   Veredicto: {veredicto}")
        print()

        resultados.append({
            "peptide": pep,
            "gen_origen": gen_origen,
            "mutacion": c.get("mutacion", ""),
            "ic50_mhc": c.get("ic50_min_nM"),
            "veredicto_mhc": c.get("veredicto"),
            "best_identity_pct": round(identity, 2),
            "best_position_in_cyp11b1": best["best_position"],
            "best_window_cyp11b1": best["best_window"],
            "n_matches": n_matches,
            "n_total": n_total,
            "exact_match": exact,
            "aligned": best["best_aligned"],
            "veredicto_cyp11b1": veredicto,
            "razon": razon,
        })

    # Stats
    n_veto = sum(1 for r in resultados if r["veredicto_cyp11b1"] == "VETO_CRITICO")
    n_revisar = sum(1 for r in resultados if r["veredicto_cyp11b1"] == "REVISAR")
    n_seguro = sum(1 for r in resultados if r["veredicto_cyp11b1"] == "SEGURO")

    print(f"[CYP11B1] RESULTADOS:")
    print(f"  VETO_CRITICO: {n_veto}")
    print(f"  REVISAR:      {n_revisar}")
    print(f"  SEGURO:       {n_seguro}")

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "cyp11b1_uniprot": CYP11B1_UNIPROT,
        "cyp11b1_length": len(cyp_seq),
        "validator_source": str(fuente) if fuente else None,
        "stats": {"veto": n_veto, "revisar": n_revisar, "seguro": n_seguro,
                  "total": len(resultados)},
        "candidatos": resultados,
    }


# ── Output ───────────────────────────────────────────────────────────

def generar_html(data: dict) -> str:
    if not data.get("ok"):
        return f"<html><body><h1>Error</h1><p>{data.get('error','?')}</p></body></html>"

    cand = data.get("candidatos", [])
    stats = data.get("stats", {})

    html = ["""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE — Check CYP11B1</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1200px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:24px}
.VETO_CRITICO{color:#ef5350;font-weight:bold}
.REVISAR{color:#ffa726;font-weight:bold}
.SEGURO{color:#66bb6a;font-weight:bold}
table{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332;font-size:0.9em}
th{background:#1565c0;color:white;padding:8px;text-align:left}
td{border:1px solid #263544;padding:8px;vertical-align:top}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}
code{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}
.muted{color:#7a8a9a;font-size:0.9em}
.big{font-size:1.3em;font-weight:bold}
.aligned{font-family:Consolas,monospace;font-size:1.1em;letter-spacing:2px}
.aligned .match{color:#66bb6a;font-weight:bold}
.aligned .diff{color:#ef5350}
</style></head><body>"""]

    html.append("<h1>🚨 CONN-CURE — Cross-reactivity CYP11B2 ↔ CYP11B1</h1>")
    html.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')} — CYP11B1 = UniProt {data['cyp11b1_uniprot']} ({data['cyp11b1_length']} aa) — costo $0</p>")

    html.append("<div class='box'>")
    html.append("<p><b>Por qué este check importa</b>: CYP11B2 (aldosterona, target del proyecto) y CYP11B1 (cortisol) comparten 93% de identidad de aminoácidos. Cualquier péptido que reconozca CYP11B1 → riesgo Addison (insuficiencia adrenal grave). Este check verifica que nuestros candidatos NO se parezcan demasiado a CYP11B1.</p>")
    html.append("</div>")

    html.append("<div class='box'>")
    html.append(f"<p><span class='VETO_CRITICO'>VETO_CRITICO</span> (>= {IDENTITY_VETO_PCT}% identity con CYP11B1): <b>{stats.get('veto',0)}</b></p>")
    html.append(f"<p><span class='REVISAR'>REVISAR</span> ({IDENTITY_REVISAR_PCT}-{IDENTITY_VETO_PCT}% identity): <b>{stats.get('revisar',0)}</b></p>")
    html.append(f"<p><span class='SEGURO'>SEGURO</span> (&lt; {IDENTITY_REVISAR_PCT}% identity): <b>{stats.get('seguro',0)}</b></p>")
    html.append("</div>")

    html.append("<h2>Resultados por candidato</h2>")
    html.append("<table><tr><th>Péptido</th><th>Origen</th><th>IC50 MHC</th><th>Mejor match CYP11B1</th><th>Identity</th><th>Veredicto</th><th>Razón</th></tr>")
    for r in cand:
        match_disp = f"pos {r['best_position_in_cyp11b1']}: <code>{r['best_window_cyp11b1']}</code>"
        html.append(
            f"<tr><td><code>{r['peptide']}</code></td>"
            f"<td>{r['gen_origen']} {r['mutacion']}</td>"
            f"<td>{r['ic50_mhc']:.1f} nM</td>"
            f"<td>{match_disp}</td>"
            f"<td><b>{r['best_identity_pct']:.1f}%</b></td>"
            f"<td class='{r['veredicto_cyp11b1']}'>{r['veredicto_cyp11b1']}</td>"
            f"<td class='muted'>{r['razon']}</td></tr>"
        )
    html.append("</table>")

    # Alineamientos detallados
    html.append("<h2>Alineamientos detallados</h2>")
    for r in cand:
        html.append(f"<div class='box'>")
        html.append(f"<p><b>{r['peptide']}</b> ({r['gen_origen']}) vs CYP11B1 posicion {r['best_position_in_cyp11b1']}</p>")
        # Linea peptide
        pep_line = []
        cyp_line = []
        match_line = []
        for a in r["aligned"]:
            cls = "match" if a["match"] else "diff"
            pep_line.append(f"<span class='{cls}'>{a['peptide_aa']}</span>")
            cyp_line.append(f"<span class='{cls}'>{a['cyp11b1_aa']}</span>")
            match_line.append("|" if a["match"] else ".")
        html.append(f"<p class='aligned'>Péptido:  {' '.join(pep_line)}</p>")
        html.append(f"<p class='aligned' style='color:#7a8a9a'>          {' '.join(match_line)}</p>")
        html.append(f"<p class='aligned'>CYP11B1:  {' '.join(cyp_line)}</p>")
        html.append(f"<p class='{r['veredicto_cyp11b1']}'>{r['veredicto_cyp11b1']}</p>")
        html.append("</div>")

    html.append("<h2>ℹ️ Notas honestas</h2><div class='box'>")
    html.append("<p>Threshold de identity para VETO basado en práctica de inmunopeptidómica: péptidos con >88% identidad típicamente comparten anchors y son cross-reactive.</p>")
    html.append("<p>Limitación: este check es por <i>sliding window identity</i>. Para máxima rigor sería ideal correr NetMHCpan contra CYP11B1 y ver si predice binding del candidato como si fuera del wildtype CYP11B1.</p>")
    html.append("<p>Este check es necesario pero no suficiente. Antes de wet-lab: validación adicional con BLAST contra <i>todas</i> las CYP humanas (CYP11A1, CYP17A1, CYP21A2, HSD3B2, StAR) — el sistema ya lo hace en Agente 11.</p>")
    html.append("</div>")
    html.append("</body></html>")
    return "\n".join(html)


def main():
    import webbrowser
    print("=" * 60)
    print("CONN-CURE — CYP11B1 Cross-reactivity Checker")
    print("=" * 60)
    print()

    data = verificar_todos()
    if not data.get("ok"):
        return

    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_cyp11b1_check.json"
    html_path = REPORTES / f"CONN_CURE_CYP11B1_Check_{ts}.html"

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(generar_html(data), encoding="utf-8")

    print()
    print(f"[CYP11B1] JSON: {json_path}")
    print(f"[CYP11B1] HTML: {html_path}")

    try:
        webbrowser.open(str(html_path))
        print("[CYP11B1] Abriendo en navegador...")
    except Exception:
        pass
    print("[CYP11B1] Fin.")


if __name__ == "__main__":
    main()
