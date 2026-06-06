"""
historical_analyzer.py — Analisis historico de los ciclos de CONN-CURE.

Lectura LOCAL de JSONs ya generados. Sin API. Costo $0.

Funciones publicas:
  - analizar_tendencia_score(n)         : ultimos N ciclos + deteccion de patron
  - ranking_peptidos_persistentes()     : cuales aprueban en cuantos ciclos
  - ranking_peptidos_vetados()          : vetos consistentes
  - explicar_delta_score(ciclo)         : por que cambio vs anterior
  - reporte_pre_ciclo()                 : 2-3 lineas para banner pre-ciclo
  - reporte_post_ciclo(ciclo)           : explicacion al cerrar ciclo
  - generar_reporte_html()              : reporte HTML completo

Ejecutable standalone (para boton GUI):
  python -m tools.historical_analyzer
"""
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESSIONS = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"
SCORE_HISTORY = RESULTS / "blueprint_score_history.json"


# ── Helpers ──────────────────────────────────────────────────────────

def _load_score_history() -> list[dict]:
    if not SCORE_HISTORY.exists():
        return []
    try:
        data = json.loads(SCORE_HISTORY.read_text(encoding="utf-8"))
    except Exception:
        return []
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return [d for d in data if isinstance(d, dict)]
    return []


def _safe(d: dict, key: str, default=None):
    v = d.get(key, default) if isinstance(d, dict) else default
    return v if v is not None else default


# ── Tendencia de score ──────────────────────────────────────────────

def analizar_tendencia_score(ultimos_n: int = 5) -> dict:
    """
    Devuelve la tendencia de los ultimos N ciclos.
    Patrones detectados:
      - DROP    : caida > 10 puntos entre ultimos dos ciclos
      - SURGE   : subida > 10 puntos (sospechoso de bug de medicion)
      - PLATEAU : ultimos 3 ciclos identicos
      - STABLE  : sin cambio relevante
      - INSUFICIENTE : menos de 2 ciclos
    """
    history = _load_score_history()
    history.sort(key=lambda x: _safe(x, "ciclo", 0))

    if len(history) < 2:
        return {
            "ciclos": [h.get("ciclo") for h in history],
            "scores": [h.get("score_total", 0) for h in history],
            "patron": "INSUFICIENTE",
            "alerta": "Menos de 2 ciclos registrados — sin tendencia",
        }

    ultimos = history[-ultimos_n:]
    scores = [_safe(h, "score_total", 0) for h in ultimos]
    ciclos = [_safe(h, "ciclo", 0) for h in ultimos]

    last = scores[-1]
    prev = scores[-2]
    delta = last - prev

    patron = "STABLE"
    alerta = ""

    if delta <= -10:
        patron = "DROP"
        alerta = f"CAIDA DE {abs(delta):.1f}pts entre ciclo {ciclos[-2]} y ciclo {ciclos[-1]}"
    elif delta >= 10:
        patron = "SURGE"
        alerta = f"SUBIDA DE {delta:.1f}pts — verificar si es real o cambio de algoritmo"
    elif len(scores) >= 3 and len(set(round(s, 1) for s in scores[-3:])) == 1:
        patron = "PLATEAU"
        alerta = f"PLATEAU: ultimos 3 ciclos identicos ({scores[-1]:.1f}) — el sistema no esta aprendiendo"

    return {
        "ciclos": ciclos,
        "scores": scores,
        "ultimo_ciclo": ciclos[-1] if ciclos else None,
        "ultimo_score": last,
        "delta": round(delta, 1),
        "patron": patron,
        "alerta": alerta,
    }


# ── Rankings de peptidos ─────────────────────────────────────────────

def ranking_peptidos_persistentes() -> list[dict]:
    """Ranking de aprobados auditados a lo largo de todos los ciclos."""
    files = sorted(SESSIONS.glob("*seguridad_candidatos_aprobados_auditados.json"))
    counters: dict[str, dict] = {}
    total = 0
    for f in files:
        total += 1
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data = [data]
            for item in data:
                if not isinstance(item, dict):
                    continue
                seq = item.get("secuencia") or item.get("peptide") or item.get("peptido")
                if not seq:
                    continue
                if seq not in counters:
                    counters[seq] = {
                        "secuencia": seq,
                        "apariciones": 0,
                        "primera": f.name[:8],
                        "ultima": f.name[:8],
                        "gen": item.get("gen") or item.get("gene") or "?",
                    }
                counters[seq]["apariciones"] += 1
                counters[seq]["ultima"] = f.name[:8]
        except Exception:
            continue

    out = []
    for seq, info in counters.items():
        info["pct"] = round((info["apariciones"] / total) * 100, 1) if total else 0
        out.append(info)
    out.sort(key=lambda x: -x["apariciones"])
    return out


def ranking_peptidos_vetados() -> list[dict]:
    """Ranking de vetados consistentes (VETO_CORTISOL u otros)."""
    files = sorted(SESSIONS.glob("*seguridad_candidatos_vetados*.json"))
    counters: dict[str, dict] = {}
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data = [data]
            for item in data:
                if not isinstance(item, dict):
                    continue
                seq = item.get("secuencia") or item.get("peptide")
                if not seq:
                    continue
                if seq not in counters:
                    counters[seq] = {
                        "secuencia": seq,
                        "apariciones": 0,
                        "razon": item.get("razon_auditoria")
                                 or item.get("blast_clasificacion") or "",
                    }
                counters[seq]["apariciones"] += 1
        except Exception:
            continue
    out = list(counters.values())
    out.sort(key=lambda x: -x["apariciones"])
    return out


# ── Explicacion de delta entre ciclos ────────────────────────────────

def explicar_delta_score(ciclo_actual: int) -> dict:
    """Compara el ciclo dado con el anterior registrado y explica."""
    history = _load_score_history()
    history.sort(key=lambda x: _safe(x, "ciclo", 0))

    actual = None
    anterior = None
    for h in history:
        c = _safe(h, "ciclo", 0)
        if c == ciclo_actual:
            actual = h
        elif c < ciclo_actual and (anterior is None or c > _safe(anterior, "ciclo", 0)):
            anterior = h

    if not actual or not anterior:
        return {"disponible": False, "msg": "No hay ciclos suficientes para comparar"}

    s_act = _safe(actual, "score_total", 0)
    s_ant = _safe(anterior, "score_total", 0)
    delta = s_act - s_ant

    pen_act = _safe(actual, "gate_penalty", 0) or 0
    pen_ant = _safe(anterior, "gate_penalty", 0) or 0
    delta_pen = pen_act - pen_ant

    g_act = (actual.get("readiness_gate") or {}).get("status", "?")
    g_ant = (anterior.get("readiness_gate") or {}).get("status", "?")

    # Deltas por dimension
    dims_delta = []
    dims_act = actual.get("dimensiones", {}) or {}
    dims_ant = anterior.get("dimensiones", {}) or {}
    for d_name, d_act in dims_act.items():
        if not isinstance(d_act, dict):
            continue
        d_ant = dims_ant.get(d_name, {}) or {}
        s_d_act = d_act.get("score", 0)
        s_d_ant = d_ant.get("score", 0)
        d_delta = round(s_d_act - s_d_ant, 1)
        if abs(d_delta) > 0.05:
            dims_delta.append({"dim": d_name, "antes": s_d_ant,
                               "ahora": s_d_act, "delta": d_delta})
    dims_delta.sort(key=lambda x: x["delta"])

    # Razon principal: penalty manda si pesa mas que la suma de dimensiones
    suma_dims = sum(d["delta"] for d in dims_delta)
    if abs(delta_pen) > abs(suma_dims):
        if delta_pen > 0:
            razon = (f"El penalty del gate subio {delta_pen:+.0f}pts "
                     f"(de {pen_ant:.0f} a {pen_act:.0f}). "
                     f"El proyecto NO empeoro — el sistema cuenta mas estrictamente "
                     f"los candidatos condicionados/vetados ahora.")
        else:
            razon = (f"El penalty del gate bajo {delta_pen:+.0f}pts "
                     f"(de {pen_ant:.0f} a {pen_act:.0f}). "
                     f"Menos candidatos condicionados/vetados, o el algoritmo aflojo criterios.")
    elif dims_delta:
        d0 = dims_delta[0] if abs(dims_delta[0]["delta"]) >= abs(dims_delta[-1]["delta"]) else dims_delta[-1]
        razon = (f"La dimension '{d0['dim']}' cambio {d0['delta']:+.1f}pts "
                 f"(de {d0['antes']} a {d0['ahora']}).")
    else:
        razon = "Sin cambios significativos en dimensiones ni penalty — delta marginal."

    return {
        "disponible": True,
        "ciclo_actual": ciclo_actual,
        "ciclo_anterior": _safe(anterior, "ciclo", 0),
        "score_actual": s_act,
        "score_anterior": s_ant,
        "delta_score": round(delta, 1),
        "gate_actual": g_act,
        "gate_anterior": g_ant,
        "penalty_actual": pen_act,
        "penalty_anterior": pen_ant,
        "delta_penalty": round(delta_pen, 1),
        "dimensiones_cambios": dims_delta,
        "razon_principal": razon,
    }


# ── Reportes para consumo (texto plano) ──────────────────────────────

def reporte_pre_ciclo() -> str:
    """2-3 lineas para insertar en el banner pre-ciclo."""
    tend = analizar_tendencia_score()
    if tend["patron"] == "INSUFICIENTE":
        return "  Score trend: (sin datos suficientes — primer ciclo)"

    scores_str = " -> ".join(f"{s:.1f}" for s in tend["scores"])
    lines = [f"  Score trend (ultimos {len(tend['scores'])}): {scores_str}"]

    if tend["patron"] == "DROP":
        lines.append(f"  WARN  {tend['alerta']}")
        lines.append("        Revisa con boton 'Analisis Historico' antes de gastar otro ciclo.")
    elif tend["patron"] == "PLATEAU":
        lines.append(f"  WARN  {tend['alerta']}")
        lines.append("        Cambiar enfoque, no repetir ciclos.")
    elif tend["patron"] == "SURGE":
        lines.append(f"  INFO  {tend['alerta']}")
    return "\n".join(lines)


def reporte_post_ciclo(ciclo: int) -> str:
    """Reporte para mostrar al cerrar el ciclo, explicando el delta."""
    expl = explicar_delta_score(ciclo)
    if not expl["disponible"]:
        return ""

    lines = []
    lines.append("")
    lines.append("-" * 62)
    lines.append(f"  ANALISIS DE CAMBIO — Ciclo {expl['ciclo_actual']} vs Ciclo {expl['ciclo_anterior']}")
    lines.append("-" * 62)
    lines.append(f"  Score:    {expl['score_anterior']:.1f} -> {expl['score_actual']:.1f}  ({expl['delta_score']:+.1f}pts)")
    lines.append(f"  Gate:     {expl['gate_anterior']} -> {expl['gate_actual']}")
    lines.append(f"  Penalty:  {expl['penalty_anterior']:.0f} -> {expl['penalty_actual']:.0f}  ({expl['delta_penalty']:+.0f})")
    lines.append("")
    lines.append(f"  Razon principal: {expl['razon_principal']}")

    if expl["dimensiones_cambios"]:
        lines.append("")
        lines.append("  Dimensiones que cambiaron:")
        for d in expl["dimensiones_cambios"][:5]:
            lines.append(f"    {d['dim']:<22} {d['antes']:>5.1f} -> {d['ahora']:>5.1f}  ({d['delta']:+.1f})")
    lines.append("-" * 62)
    return "\n".join(lines)


# ── Reporte HTML completo ────────────────────────────────────────────

def generar_reporte_html() -> Path:
    """Genera HTML standalone con todo el analisis. Devuelve la ruta."""
    tend = analizar_tendencia_score()
    aprobados = ranking_peptidos_persistentes()
    vetados = ranking_peptidos_vetados()
    history = _load_score_history()
    history.sort(key=lambda x: _safe(x, "ciclo", 0))

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    REPORTES.mkdir(parents=True, exist_ok=True)
    out = REPORTES / f"CONN_CURE_Historico_{timestamp}.html"

    html_parts = []
    html_parts.append("""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE — Analisis Historico</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1100px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:32px}
table{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332}
th{background:#1565c0;color:white;padding:8px;text-align:left}
td{border:1px solid #263544;padding:8px}
.warn{color:#ffa726;font-weight:bold}
.green{color:#66bb6a}
.red{color:#ef5350}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:12px 16px;margin:12px 0}
.muted{color:#7a8a9a;font-size:0.9em}
.big{font-size:1.4em;font-weight:bold}
</style></head><body>""")

    html_parts.append(f"<h1>CONN-CURE — Analisis Historico</h1>")
    html_parts.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')} — solo lectura local, costo $0</p>")

    # Tendencia
    html_parts.append("<h2>Tendencia de Score</h2><div class='box'>")
    if tend["patron"] == "DROP":
        html_parts.append(f"<p class='warn big'>⚠ {tend['alerta']}</p>")
    elif tend["patron"] == "PLATEAU":
        html_parts.append(f"<p class='warn big'>⚠ {tend['alerta']}</p>")
    elif tend["patron"] == "SURGE":
        html_parts.append(f"<p class='warn big'>⚠ {tend['alerta']}</p>")
    elif tend["patron"] == "STABLE":
        html_parts.append("<p class='green big'>✓ Tendencia estable</p>")
    else:
        html_parts.append("<p class='muted big'>Sin datos suficientes</p>")
    if tend["patron"] != "INSUFICIENTE":
        scores_html = " → ".join(f"<b>{s:.1f}</b>" for s in tend["scores"])
        html_parts.append(f"<p>Ultimos scores: {scores_html}</p>")
    html_parts.append("</div>")

    # Tabla evolucion
    html_parts.append("<h2>Evolucion por Ciclo</h2>")
    html_parts.append("<table><tr><th>Ciclo</th><th>Score</th><th>Gate</th><th>Penalty</th><th>Prob. wet-lab</th></tr>")
    for h in history:
        gate = (h.get("readiness_gate") or {}).get("status", "?")
        cls = "green" if gate == "GREEN" else ("warn" if gate == "AMBER" else "red" if gate == "RED" else "muted")
        html_parts.append(
            f"<tr><td>{_safe(h,'ciclo','?')}</td>"
            f"<td>{_safe(h,'score_total',0):.1f}</td>"
            f"<td class='{cls}'>{gate}</td>"
            f"<td>{_safe(h,'gate_penalty',0):.0f}</td>"
            f"<td>{_safe(h,'prob_exito_wet_lab','?')}%</td></tr>"
        )
    html_parts.append("</table>")

    # Aprobados
    html_parts.append("<h2>Peptidos consistentemente aprobados</h2>")
    if aprobados:
        html_parts.append("<table><tr><th>Peptido</th><th>Gen</th><th>Apariciones</th><th>% del total</th><th>Veredicto</th></tr>")
        for p in aprobados:
            pct = p["pct"]
            veredicto = "DIAMANTE" if pct >= 90 else ("SOLIDO" if pct >= 60 else ("FRONTERA" if pct >= 20 else "RARO"))
            cls = "green" if pct >= 60 else "warn"
            html_parts.append(
                f"<tr><td><b>{p['secuencia']}</b></td>"
                f"<td>{p.get('gen','?')}</td>"
                f"<td>{p['apariciones']}</td>"
                f"<td class='{cls}'>{pct}%</td>"
                f"<td>{veredicto}</td></tr>"
            )
        html_parts.append("</table>")
    else:
        html_parts.append("<p class='muted'>Sin aprobados registrados aun.</p>")

    # Vetados
    if vetados:
        html_parts.append("<h2>Peptidos vetados recurrentes</h2>")
        html_parts.append("<table><tr><th>Peptido</th><th>Veces vetado</th><th>Razon</th></tr>")
        for p in vetados:
            r = (p.get("razon") or "")[:140]
            html_parts.append(
                f"<tr><td><b>{p['secuencia']}</b></td>"
                f"<td>{p['apariciones']}</td>"
                f"<td class='red'>{r}</td></tr>"
            )
        html_parts.append("</table>")

    # Delta ultimo ciclo
    if history:
        last_c = _safe(history[-1], "ciclo", 0)
        expl = explicar_delta_score(last_c)
        if expl["disponible"]:
            html_parts.append(f"<h2>Cambio en Ciclo {expl['ciclo_actual']} vs Ciclo {expl['ciclo_anterior']}</h2>")
            html_parts.append("<div class='box'>")
            cls = "red" if expl["delta_score"] < -10 else ("green" if expl["delta_score"] > 10 else "muted")
            html_parts.append(f"<p><b>Δ Score:</b> <span class='{cls} big'>{expl['delta_score']:+.1f}pts</span></p>")
            html_parts.append(f"<p><b>Δ Penalty:</b> {expl['delta_penalty']:+.0f}</p>")
            html_parts.append(f"<p><b>Razon principal:</b> {expl['razon_principal']}</p>")
            if expl["dimensiones_cambios"]:
                html_parts.append("<p><b>Dimensiones afectadas:</b></p><ul>")
                for d in expl["dimensiones_cambios"][:8]:
                    html_parts.append(f"<li>{d['dim']}: {d['antes']:.1f} → {d['ahora']:.1f} ({d['delta']:+.1f})</li>")
                html_parts.append("</ul>")
            html_parts.append("</div>")

    html_parts.append("<p class='muted'>CONN-CURE Historical Analyzer v1.0 — sin API, sin costo, solo lectura de JSONs locales.</p>")
    html_parts.append("</body></html>")

    out.write_text("\n".join(html_parts), encoding="utf-8")
    return out


# ── Ejecutable standalone ────────────────────────────────────────────

def main():
    import webbrowser
    print("[HISTORICO] Analizando ciclos...")

    tend = analizar_tendencia_score()
    print(f"[HISTORICO] Patron detectado: {tend.get('patron')}")
    if tend.get("alerta"):
        print(f"[HISTORICO] {tend['alerta']}")

    aprobados = ranking_peptidos_persistentes()
    print(f"[HISTORICO] Peptidos aprobados registrados: {len(aprobados)}")
    for p in aprobados[:5]:
        print(f"   {p['secuencia']:<15} {p['apariciones']:>3}x ({p['pct']}%)")

    out = generar_reporte_html()
    print(f"[HISTORICO] Reporte HTML generado: {out}")

    try:
        webbrowser.open(str(out))
        print("[HISTORICO] Abriendo en navegador...")
    except Exception as e:
        print(f"[HISTORICO] No se pudo abrir navegador: {e}")
    print("[HISTORICO] Fin.")


if __name__ == "__main__":
    main()
