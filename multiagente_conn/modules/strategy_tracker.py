"""
strategy_tracker.py — Carrera de estrategias terapéuticas en paralelo.

Tres estrategias corren en paralelo cada ciclo, como corredores en una pista.
La que llega primero al umbral de 85% GANA y avanza automáticamente al laboratorio.
El usuario recibe el resultado — no necesita tomar decisiones técnicas.

ESTRATEGIAS:
  A — KCNJ5-céntrica:   foco en neoantigeno G151R (máxima especificidad tumoral)
  B — CYP11B2-céntrica: foco en sobreexpresión enzimática (mayor cobertura APA)
  C — Dual-target:      combinación KCNJ5 + CYP11B2 + CACNA1D (máxima amplitud)

REGLAS DE CARRERA:
  - Umbral de llegada (GO_LAB): 85% → avanza automáticamente
  - Umbral mínimo (ACTIVA):     50% → sigue corriendo
  - Por debajo de 50%:          DESCARTADA (sale de la carrera)
  - Si ninguna llega a 85%, en el ciclo 50 avanza la que tenga mayor score
  - Empate técnico: gana la de mayor score inmune (más relevante clínicamente)
"""
import json
import datetime
from pathlib import Path

ROOT          = Path(__file__).parent.parent
REGISTRY_FILE = ROOT / "results" / "estrategias_registro.json"
GANADORA_FILE = ROOT / "results" / "estrategia_ganadora.json"
CANDIDATOS_DIR = ROOT / "results" / "candidatos_activos"
CANDIDATOS_DIR.mkdir(parents=True, exist_ok=True)
REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)

UMBRAL_CONSERVAR = 0.50   # score mínimo para mantenerse en carrera
UMBRAL_GO_LAB    = 0.85   # score para cruzar la meta → selección automática
CICLO_LIMITE     = 50     # si ninguna llega a 85%, avanza la mejor en ciclo 50


# ─────────────────────────────────────────────────────────────
#  REGISTRO DE ESTRATEGIAS
# ─────────────────────────────────────────────────────────────

def _cargar_registro() -> list:
    if REGISTRY_FILE.exists():
        try:
            return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _guardar_registro(registro: list):
    REGISTRY_FILE.write_text(
        json.dumps(registro, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def registrar_estrategia(
    ciclo: int,
    nombre: str,
    tipo: str,
    epitopos: list,
    score_docking: float,
    score_inmune: float,
    score_md: float,
    prob_wet_lab: float,
    notas: str = "",
) -> dict:
    """
    Registra o actualiza una estrategia. Conserva siempre la mejor versión.
    Retorna el dict de la estrategia guardada.
    """
    registro = _cargar_registro()
    ts = datetime.datetime.now().isoformat()

    score_compuesto = round((score_docking * 0.35 + score_inmune * 0.45 + score_md * 0.20), 4)

    if score_compuesto >= UMBRAL_GO_LAB:
        estado = "GO_LAB"
    elif score_compuesto >= UMBRAL_CONSERVAR:
        estado = "ACTIVA"
    else:
        estado = "DESCARTADA"

    estrategia = {
        "id":                f"{tipo}_ciclo{ciclo:04d}",
        "nombre":            nombre,
        "tipo":              tipo,
        "ciclo_origen":      ciclo,
        "ciclo_actualizado": ciclo,
        "timestamp":         ts,
        "epitopos_clave":    epitopos[:6],
        "scores": {
            "docking":          round(score_docking, 3),
            "inmune":           round(score_inmune, 3),
            "md_estabilidad":   round(score_md, 3),
            "compuesto":        score_compuesto,
            "prob_wet_lab_pct": round(prob_wet_lab, 1),
        },
        "estado":   estado,
        "notas":    notas,
        "ganadora": False,
    }

    existente = next((e for e in registro if e["tipo"] == tipo), None)
    if existente:
        if score_compuesto >= existente["scores"]["compuesto"]:
            # Preservar campo ganadora si ya fue seleccionada
            fue_ganadora = existente.get("ganadora", False)
            existente.update(estrategia)
            existente["ciclo_actualizado"] = ciclo
            if fue_ganadora:
                existente["ganadora"] = True
        else:
            existente["ciclo_actualizado"] = ciclo
            existente["notas"] += f" | Ciclo {ciclo}: score={score_compuesto:.3f} (no supera anterior)"
    else:
        registro.append(estrategia)

    _guardar_registro(registro)

    archivo = CANDIDATOS_DIR / f"estrategia_{tipo}_mejor.json"
    archivo.write_text(json.dumps(estrategia, ensure_ascii=False, indent=2), encoding="utf-8")

    return estrategia


def obtener_estrategias_activas() -> list:
    """Retorna todas las estrategias que no están descartadas, ordenadas por score."""
    registro = _cargar_registro()
    activas = [e for e in registro if e["estado"] != "DESCARTADA"]
    return sorted(activas, key=lambda x: x["scores"]["compuesto"], reverse=True)


def obtener_ganadora() -> dict:
    """Retorna la estrategia ganadora si existe (marcada como ganadora o la mejor al ciclo límite)."""
    if GANADORA_FILE.exists():
        try:
            return json.loads(GANADORA_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


# ─────────────────────────────────────────────────────────────
#  SELECCIÓN AUTOMÁTICA DE GANADORA
# ─────────────────────────────────────────────────────────────

def _seleccionar_ganadora_automatica(ciclo: int, activas: list) -> dict | None:
    """
    Lógica de carrera:
    1. Si alguna cruza el umbral 85% → gana la de mayor score inmune (desempate clínico)
    2. Si es ciclo >= CICLO_LIMITE y ninguna llegó → gana la mejor disponible
    3. En cualquier otro caso → la carrera sigue
    """
    ganadoras_potenciales = [e for e in activas if e["estado"] == "GO_LAB"]

    if ganadoras_potenciales:
        # Desempate: mayor score inmune (más relevante clínicamente)
        ganadora = max(ganadoras_potenciales, key=lambda x: x["scores"]["inmune"])
        return ganadora

    if ciclo >= CICLO_LIMITE and activas:
        # Ciclo límite: avanza la mejor que haya
        return activas[0]  # ya vienen ordenadas por score compuesto

    return None


def evaluar_carrera(ciclo: int) -> dict:
    """
    Evalúa el estado de la carrera y selecciona ganadora si corresponde.
    Retorna dict con: ganadora (o None), posiciones, mensaje para el email.
    """
    activas = obtener_estrategias_activas()

    # ¿Ya hay ganadora previa?
    ganadora_previa = obtener_ganadora()
    if ganadora_previa:
        return {
            "ganadora":  ganadora_previa,
            "activas":   activas,
            "ya_tenia_ganadora": True,
            "mensaje":   f"✅ Estrategia {ganadora_previa['tipo']} ya seleccionada en ciclo {ganadora_previa.get('ciclo_actualizado', '?')}",
        }

    ganadora = _seleccionar_ganadora_automatica(ciclo, activas)

    if ganadora:
        # Marcar en registro
        registro = _cargar_registro()
        for e in registro:
            if e["tipo"] == ganadora["tipo"]:
                e["ganadora"] = True
                break
        _guardar_registro(registro)

        # Guardar archivo de ganadora
        ganadora["ganadora"] = True
        ganadora["ciclo_seleccion"] = ciclo
        GANADORA_FILE.write_text(
            json.dumps(ganadora, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        razon = "cruzó el umbral del 85%" if ganadora["estado"] == "GO_LAB" else f"mejor disponible en ciclo límite {ciclo}"
        print(f"\n  🏆 [CARRERA] GANADORA AUTOMÁTICA: Estrategia {ganadora['tipo']} — {ganadora['nombre']}")
        print(f"     Score: {ganadora['scores']['compuesto']:.3f} | {razon}")

        return {
            "ganadora":    ganadora,
            "activas":     activas,
            "ya_tenia_ganadora": False,
            "mensaje":     f"🏆 Estrategia {ganadora['tipo']} SELECCIONADA AUTOMÁTICAMENTE ({razon})",
        }

    return {
        "ganadora":  None,
        "activas":   activas,
        "ya_tenia_ganadora": False,
        "mensaje":   f"Carrera en curso — {len(activas)} estrategias activas. Faltan {CICLO_LIMITE - ciclo} ciclos al límite.",
    }


# ─────────────────────────────────────────────────────────────
#  GENERADOR DE VARIANTES POR CICLO
# ─────────────────────────────────────────────────────────────

def generar_variantes_ciclo(
    ciclo: int,
    epitopos_docking: list,
    datos_inmune: dict,
    datos_md: dict,
) -> list:
    """
    Genera las 3 estrategias paralelas del ciclo, las registra y evalúa la carrera.
    Retorna lista de estrategias generadas.
    """
    resultados = []

    kcnj5 = [e for e in epitopos_docking if "KCNJ5"  in e.get("peptido", "") or
             e.get("gen", "").upper() == "KCNJ5"]
    cyp   = [e for e in epitopos_docking if "CYP11B2" in e.get("peptido", "") or
             e.get("gen", "").upper() == "CYP11B2"]
    todos = epitopos_docking

    prob_clinica = datos_inmune.get("prob_respuesta_clinica", 0)
    tm_md        = datos_md.get("tm_celsius", 0) / 100
    rmsd_md      = max(0, 1 - datos_md.get("rmsd_angstrom", 5) / 5)

    def _score_docking(panel):
        if not panel:
            return 0.0
        kds   = [e.get("hla", {}).get("kd_nm", 9999) for e in panel]
        buenos = [k for k in kds if k < 500]
        return min(1.0, len(buenos) / max(len(panel), 1))

    # ── Estrategia A: KCNJ5-céntrica ────────────────────────────────────────
    panel_a = kcnj5 if kcnj5 else todos[:3]
    sd_a = _score_docking(panel_a)
    est_a = registrar_estrategia(
        ciclo=ciclo,
        nombre="Vacuna KCNJ5-G151R Neoantígeno Puro",
        tipo="A",
        epitopos=[e.get("peptido", "") for e in panel_a[:4]],
        score_docking=sd_a,
        score_inmune=prob_clinica * 0.9,
        score_md=max(tm_md, rmsd_md),
        prob_wet_lab=sd_a * prob_clinica * 85,
        notas="Foco en neoantigeno G151R — máxima especificidad tumoral, menor cobertura poblacional",
    )
    resultados.append(est_a)
    print(f"  [A] KCNJ5 -> {est_a['scores']['compuesto']:.3f} | {est_a['estado']}")

    # ── Estrategia B: CYP11B2-céntrica ──────────────────────────────────────
    panel_b = cyp if cyp else todos[1:4]
    sd_b = _score_docking(panel_b)
    est_b = registrar_estrategia(
        ciclo=ciclo,
        nombre="Vacuna CYP11B2 Tumor-Associated Antigen",
        tipo="B",
        epitopos=[e.get("peptido", "") for e in panel_b[:4]],
        score_docking=sd_b,
        score_inmune=prob_clinica,
        score_md=max(tm_md, rmsd_md),
        prob_wet_lab=sd_b * prob_clinica * 85,
        notas="Foco en sobreexpresión CYP11B2 (>90% APAs) — mayor cobertura, menor especificidad",
    )
    resultados.append(est_b)
    print(f"  [B] CYP11B2 -> {est_b['scores']['compuesto']:.3f} | {est_b['estado']}")

    # ── Estrategia C: Dual-target ────────────────────────────────────────────
    panel_c = todos[:6]
    sd_c = _score_docking(panel_c)
    est_c = registrar_estrategia(
        ciclo=ciclo,
        nombre="Vacuna Dual KCNJ5+CYP11B2+CACNA1D Multi-epítopo",
        tipo="C",
        epitopos=[e.get("peptido", "") for e in panel_c[:6]],
        score_docking=sd_c,
        score_inmune=min(1.0, prob_clinica * 1.1),
        score_md=max(tm_md, rmsd_md),
        prob_wet_lab=sd_c * prob_clinica * 85,
        notas="Estrategia combinada — máxima amplitud pero cassette más largo (riesgo producción)",
    )
    resultados.append(est_c)
    print(f"  [C] Dual-target -> {est_c['scores']['compuesto']:.3f} | {est_c['estado']}")

    # ── Evaluar carrera: ¿hay ganadora automática? ───────────────────────────
    evaluar_carrera(ciclo)

    return resultados


# ─────────────────────────────────────────────────────────────
#  RESUMEN PARA EMAIL (VISUALIZACIÓN DE CARRERA)
# ─────────────────────────────────────────────────────────────

def resumen_estrategias_html() -> str:
    """
    Tabla HTML con visualización de carrera. Va en el email entre sección 2 y 3.
    No pide al usuario decidir nada — solo muestra posiciones y ganadora si hay.
    """
    activas = obtener_estrategias_activas()
    if not activas:
        return "<p>Sin estrategias registradas aún.</p>"

    ganadora = obtener_ganadora()

    # Banner de ganadora si ya hay una
    banner_ganadora = ""
    if ganadora:
        banner_ganadora = f"""
<div style="background:#1b5e20;color:white;padding:14px 20px;border-radius:6px;margin-bottom:12px;text-align:center">
  <div style="font-size:20px">🏆 ESTRATEGIA GANADORA — SELECCIONADA AUTOMÁTICAMENTE</div>
  <div style="font-size:15px;margin-top:6px"><b>Estrategia {ganadora['tipo']}: {ganadora['nombre']}</b></div>
  <div style="font-size:13px;margin-top:4px;opacity:0.9">
    Score: {ganadora['scores']['compuesto']:.3f} &nbsp;|&nbsp;
    P(éxito lab): {ganadora['scores']['prob_wet_lab_pct']:.1f}% &nbsp;|&nbsp;
    Seleccionada en ciclo {ganadora.get('ciclo_seleccion', '?')}
  </div>
  <div style="font-size:12px;margin-top:6px;opacity:0.8">
    ✅ Esta es la estrategia que avanza al laboratorio físico.
    No se requiere ninguna acción de tu parte.
  </div>
</div>"""

    # Filas de la carrera (todas las estrategias)
    registro_completo = _cargar_registro()
    todas = sorted(registro_completo, key=lambda x: x["scores"]["compuesto"], reverse=True)

    filas = ""
    for pos, e in enumerate(todas, 1):
        s = e["scores"]
        es_ganadora = e.get("ganadora", False)

        # Posición en la carrera
        if pos == 1:
            pos_icon = "🥇"
        elif pos == 2:
            pos_icon = "🥈"
        else:
            pos_icon = "🥉"

        # Color de fondo
        if es_ganadora:
            bg = "#c8e6c9"
            border = "3px solid #2e7d32"
        elif e["estado"] == "GO_LAB":
            bg = "#dcedc8"
            border = "2px solid #558b2f"
        elif e["estado"] == "ACTIVA":
            bg = "#fff9c4"
            border = "1px solid #f9a825"
        else:
            bg = "#ffcdd2"
            border = "1px solid #e57373"

        # Barra de progreso (meta = 85%)
        pct    = s["compuesto"]
        meta   = UMBRAL_GO_LAB
        llenos = int(pct * 20)
        vacios = 20 - llenos
        meta_pos = int(meta * 20)  # posición de la meta en la barra
        barra  = "█" * llenos + "░" * vacios

        # Badge de estado
        if es_ganadora:
            badge = "🏆 GANADORA"
        elif e["estado"] == "GO_LAB":
            badge = "🟢 META CRUZADA"
        elif e["estado"] == "ACTIVA":
            badge = "🏃 Corriendo"
        else:
            badge = "🔴 Descartada"

        epitopos_str = ", ".join(e.get("epitopos_clave", [])[:3]) or "—"
        ganadora_label = " ★ AVANZA AL LAB" if es_ganadora else ""

        filas += f"""
        <tr style="background:{bg};border:{border}">
          <td style="padding:10px;font-size:16px;text-align:center">{pos_icon}</td>
          <td style="padding:10px;font-weight:bold;font-size:13px">
            [{e['tipo']}] {e['nombre'][:45]}{ganadora_label}
          </td>
          <td style="padding:10px;text-align:center;font-size:13px">{badge}</td>
          <td style="padding:10px;font-family:monospace;font-size:11px">
            [{barra}]<br>
            <span style="font-size:10px;color:#555">
              {pct:.3f} / meta {meta:.2f}
            </span>
          </td>
          <td style="padding:10px;text-align:center;font-size:13px;font-weight:bold">
            {s['prob_wet_lab_pct']:.1f}%
          </td>
          <td style="padding:10px;font-size:11px;color:#555">{epitopos_str}</td>
          <td style="padding:10px;text-align:center;font-size:11px">Ciclo {e['ciclo_actualizado']}</td>
        </tr>"""

    # Mensaje de estado de la carrera
    if ganadora:
        msg_carrera = f"<b>🏁 Carrera terminada.</b> Estrategia {ganadora['tipo']} avanza al laboratorio físico."
    else:
        mejor = activas[0] if activas else {}
        falta = round((UMBRAL_GO_LAB - mejor.get("scores", {}).get("compuesto", 0)) * 100, 1) if mejor else "?"
        msg_carrera = (
            f"<b>🏃 Carrera en curso.</b> Líder: Estrategia {mejor.get('tipo', '?')} con "
            f"{mejor.get('scores', {}).get('compuesto', 0):.3f}. "
            f"Falta {falta}% para cruzar la meta (85%). "
            f"La selección es automática — no necesitas hacer nada."
        )

    return f"""
<div style="background:#e8eaf6;border-left:6px solid #3949ab;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#1a237e;margin-top:0;font-size:16px">
  🧬 CARRERA DE ESTRATEGIAS TERAPÉUTICAS — {len(activas)} en pista
</h2>
<p style="font-size:12px;color:#555;margin-top:0">
  Tres candidatas corren en paralelo. La primera en llegar al 85% avanza automáticamente al laboratorio.
  <b>No necesitas saber de ciencia para entender esto — es literalmente una carrera.</b>
</p>

{banner_ganadora}

<table style="border-collapse:collapse;width:100%;font-size:12px">
<tr style="background:#3949ab;color:white">
  <th style="padding:8px">#</th>
  <th style="padding:8px">Estrategia</th>
  <th style="padding:8px">Estado</th>
  <th style="padding:8px">Progreso → META 85%</th>
  <th style="padding:8px">P(éxito lab)</th>
  <th style="padding:8px">Epítopos clave</th>
  <th style="padding:8px">Último ciclo</th>
</tr>
{filas}
</table>

<p style="margin-top:12px;font-size:12px;color:#333;background:#fffde7;padding:8px;border-radius:4px;border:1px solid #f9a825">
  {msg_carrera}
</p>

<p style="font-size:11px;color:#888;margin-top:6px">
  Meta = 85% de confianza computacional (docking 35% + inmune 45% + estabilidad MD 20%).
  Por debajo de 50% = descartada. Sin acción requerida de tu parte.
</p>
</div>"""


def resumen_estrategias_para_ia() -> str:
    """Texto compacto para el prompt de los agentes."""
    activas = obtener_estrategias_activas()
    ganadora = obtener_ganadora()
    if not activas:
        return "[ESTRATEGIAS] Sin candidatos registrados aún."
    lineas = [f"CARRERA DE ESTRATEGIAS ({len(activas)} activas):"]
    for e in activas:
        s = e["scores"]
        marcador = " ← GANADORA AUTOMÁTICA" if e.get("ganadora") else ""
        lineas.append(
            f"  [{e['tipo']}] {e['nombre'][:50]} | "
            f"Score={s['compuesto']:.3f} | P(lab)={s['prob_wet_lab_pct']:.1f}% | {e['estado']}{marcador}"
        )
    if ganadora:
        lineas.append(f"\nGANADORA AUTO-SELECCIONADA: Estrategia {ganadora['tipo']} → avanza al laboratorio físico")
    return "\n".join(lineas)
