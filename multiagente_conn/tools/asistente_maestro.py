"""
asistente_maestro.py — Orquestador inteligente del pipeline CONN-CURE.

QUE HACE:
  1. Lee el historico de validaciones ya corridas (JSONs en results/sesiones/)
  2. Para cada herramienta del pipeline, determina:
        - HECHA  : tiene JSON reciente (< N dias)
        - VIEJA  : tiene JSON pero >N dias (puede correr de nuevo)
        - FALTANTE: nunca se corrio
  3. Da recomendacion especifica para cada herramienta
  4. Modos:
        - report   : solo informa estado (no corre nada)
        - run-all  : corre todas las pendientes en orden de prioridad
        - run-critical : solo las criticas (BLAST, NetMHCpan, NetMHCstabpan, PRIME)
  5. Guarda estado en results/asistente_maestro_state.json
        - permite "continuar donde quedo"
        - tracking de cuando se corrio que herramienta
        - logs de errores
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime, timedelta

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"
STATE_PATH = ROOT / "results" / "asistente_maestro_state.json"

# Tiempo en dias despues del cual una corrida se considera "vieja"
DAYS_FRESH = 30


# Catalogo de herramientas del pipeline
# Cada entry: nombre, modulo, json_pattern, prioridad, costo, tiempo_est, requisitos, descripcion
HERRAMIENTAS = [
    # ─────── FASE 0: BASE (obligatorio antes de cualquier validacion) ───────
    {
        "id": "epitope_expander",
        "nombre": "Epitope Expander",
        "modulo": "tools.epitope_expander",
        "json_pattern": "*_epitope_expander.json",
        "prioridad": "CRITICA",
        "fase": "0_BASE",
        "costo": "$0",
        "tiempo_est": "<1 min",
        "requisitos": [],
        "descripcion": "Genera lista inicial de candidatos peptidicos 8-14 mers a partir de proteinas APA driver",
    },

    # ─────── FASE 1: BINDING & STABILITY ───────
    {
        "id": "mhcflurry",
        "nombre": "MHCflurry-2 (binding MHC-I local)",
        "modulo": "tools.mhcflurry_validator",
        "json_pattern": "*_mhcflurry_validator.json",
        "prioridad": "CRITICA",
        "fase": "1_BINDING",
        "costo": "$0",
        "tiempo_est": "2-3 min",
        "requisitos": ["epitope_expander"],
        "descripcion": "Predice IC50 de binding MHC-I local (baseline)",
    },
    {
        "id": "netmhcpan",
        "nombre": "NetMHCpan 4.1 (IEDB API)",
        "modulo": "tools.netmhcpan_validator",
        "json_pattern": "*_netmhcpan_validator.json",
        "prioridad": "CRITICA",
        "fase": "1_BINDING",
        "costo": "$0",
        "tiempo_est": "5-15 min",
        "requisitos": ["mhcflurry"],
        "descripcion": "Cross-valida binding via NetMHCpan 4.1 (estandar IEDB)",
    },

    # ─────── FASE 2: PROCESAMIENTO + COBERTURA ───────
    {
        "id": "extra_validations",
        "nombre": "Validacion A+B+C (estabilidad + processing + cobertura)",
        "modulo": "tools.extra_validations",
        "json_pattern": "*_extra_validations*.json",
        "prioridad": "CRITICA",
        "fase": "2_INTEGRADO",
        "costo": "$0",
        "tiempo_est": "5 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Pipeline integrado: NetMHCstabpan local + Processing + Cobertura HLA + scoring A+B+C",
    },

    # ─────── FASE 3: CATEGORIZACION ───────
    {
        "id": "categorizer",
        "nombre": "Categorizar Tier 1 (driver) vs Tier 2 (TAA)",
        "modulo": "tools.candidate_categorizer",
        "json_pattern": "*_candidate_categorizer.json",
        "prioridad": "CRITICA",
        "fase": "3_TIER",
        "costo": "$0",
        "tiempo_est": "<1 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Separa candidatos driver (PRIORITARIOS) vs TAA wildtype (riesgo)",
    },

    # ─────── FASE 4: SEGURIDAD CRITICA ───────
    {
        "id": "blast_human",
        "nombre": "BLAST proteoma humano (filtro #1 antes wet-lab)",
        "modulo": "tools.blast_human_proteome",
        "json_pattern": "*_blast_human_proteome.json",
        "prioridad": "CRITICA",
        "fase": "4_SAFETY",
        "costo": "$0",
        "tiempo_est": "15-45 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Filtro #1 de seguridad: ¿peptidos son unicos en proteoma humano?",
    },
    {
        "id": "cyp11b1",
        "nombre": "CYP11B1 cross-reactivity (cortisol)",
        "modulo": "tools.cyp11b1_checker",
        "json_pattern": "*_cyp11b1_check.json",
        "prioridad": "CRITICA",
        "fase": "4_SAFETY",
        "costo": "$0",
        "tiempo_est": "<1 min",
        "requisitos": [],
        "descripcion": "Verifica que candidatos NO atacan CYP11B1 (riesgo Addison)",
    },
    {
        "id": "steroidogenesis",
        "nombre": "Safety Adrenal (cadena esteroidogenesis)",
        "modulo": "tools.steroidogenesis_safety",
        "json_pattern": "*_steroidogenesis_safety.json",
        "prioridad": "ALTA",
        "fase": "4_SAFETY",
        "costo": "$0",
        "tiempo_est": "<1 min",
        "requisitos": [],
        "descripcion": "Verifica no cross-reactividad con cadena completa esteroidogenesis adrenal",
    },

    # ─────── FASE 5: INMUNOGENICIDAD AVANZADA ───────
    {
        "id": "iedb_immunogenicity",
        "nombre": "Calis 2013 (inmunogenicidad CTL generica)",
        "modulo": "tools.iedb_immunogenicity",
        "json_pattern": "*_iedb_immunogenicity.json",
        "prioridad": "ALTA",
        "fase": "5_IMMUNO",
        "costo": "$0",
        "tiempo_est": "1 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Score Calis 2013 implementado localmente (no requiere IEDB API)",
    },
    {
        "id": "prime",
        "nombre": "PRIME 2.1 (neoantigeno-specific) GOLD STANDARD",
        "modulo": "tools.prime_immunogenicity",
        "json_pattern": "*_prime_immunogenicity.json",
        "prioridad": "CRITICA",
        "fase": "5_IMMUNO",
        "costo": "$0",
        "tiempo_est": "1-2 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "PRIME 2.1 (Gfeller Lab) - entrenado con ELISpot reales de pacientes oncologicos",
    },

    # ─────── FASE 6: TCR RECOGNITION ───────
    {
        "id": "nettcr",
        "nombre": "NetTCR-2.2 (reconocimiento TCR)",
        "modulo": "tools.nettcr_wrapper",
        "json_pattern": "*_nettcr_wrapper.json",
        "prioridad": "ALTA",
        "fase": "6_TCR",
        "costo": "$0",
        "tiempo_est": "1 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Predice si TCRs publicos validados reconocen peptidos",
    },

    # ─────── FASE 7: MODELO RATON ───────
    {
        "id": "neth2pan",
        "nombre": "NetH2pan (viabilidad experimento raton)",
        "modulo": "tools.neth2pan_wrapper",
        "json_pattern": "*_neth2pan_wrapper.json",
        "prioridad": "ALTA",
        "fase": "7_MOUSE",
        "costo": "$0",
        "tiempo_est": "1 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Predice cross-binding con MHC raton (cepa C57BL/6 vs BALB/c)",
    },

    # ─────── FASE 8: ESTRUCTURA / MD ───────
    {
        "id": "md_analitica",
        "nombre": "MD estabilidad pMHC (Capa 3 analitica)",
        "modulo": "tools.md_estabilidad_pmhc",
        "json_pattern": "*_md_estabilidad_pmhc.json",
        "prioridad": "MEDIA",
        "fase": "8_STRUCT",
        "costo": "$0",
        "tiempo_est": "1 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Simulacion MD analitica equivalente ~10-50 ns (Tm, RMSD, dG_bind)",
    },

    # ─────── FASE 9: EVIDENCIA EXISTENTE ───────
    {
        "id": "iedb_lookup",
        "nombre": "IEDB lookup (¿ya validado experimentalmente?)",
        "modulo": "tools.iedb_lookup",
        "json_pattern": "*_iedb_lookup.json",
        "prioridad": "ALTA",
        "fase": "9_EVIDENCE",
        "costo": "$0",
        "tiempo_est": "1 min",
        "requisitos": ["netmhcpan"],
        "descripcion": "Busca si peptidos o gen objetivo ya estan caracterizados experimentalmente",
    },
]


def cargar_estado() -> dict:
    """Carga el estado previo del asistente."""
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"runs": [], "ultima_ejecucion": None}


def guardar_estado(state: dict):
    """Guarda estado actualizado."""
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2),
                          encoding="utf-8")


def detectar_estado_herramienta(herr: dict) -> dict:
    """Determina si una herramienta esta HECHA/VIEJA/FALTANTE."""
    if not SESIONES.exists():
        return {"estado": "FALTANTE", "ultimo_json": None, "edad_dias": None}

    files = sorted(SESIONES.glob(herr["json_pattern"]),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return {"estado": "FALTANTE", "ultimo_json": None, "edad_dias": None}

    ultimo = files[0]
    mtime = datetime.fromtimestamp(ultimo.stat().st_mtime)
    edad = (datetime.now() - mtime).days

    if edad <= DAYS_FRESH:
        estado = "HECHA"
    else:
        estado = "VIEJA"

    return {
        "estado": estado,
        "ultimo_json": str(ultimo),
        "fecha_corrida": mtime.isoformat(),
        "edad_dias": edad,
    }


def generar_recomendacion(herr: dict, detec: dict) -> str:
    """Genera recomendacion humana especifica."""
    estado = detec["estado"]
    if estado == "HECHA":
        return (f"✅ Ya se corrio hace {detec['edad_dias']} dias. "
                f"No es necesario re-correr salvo cambio de candidatos.")
    elif estado == "VIEJA":
        return (f"⚠️  Corrida vieja ({detec['edad_dias']} dias). "
                f"Considerar re-correr si hubo cambios.")
    else:
        if herr["prioridad"] == "CRITICA":
            return (f"🔴 OBLIGATORIA. Sin esta validacion el dossier no es defendible "
                    f"al maximo nivel. Tiempo: {herr['tiempo_est']}.")
        elif herr["prioridad"] == "ALTA":
            return (f"🟡 ALTA prioridad. Recomendable correr. "
                    f"Tiempo: {herr['tiempo_est']}.")
        else:
            return (f"🟢 Opcional. Util pero no critica. "
                    f"Tiempo: {herr['tiempo_est']}.")


def imprimir_dashboard():
    """Modo report: muestra el estado actual del pipeline."""
    print("=" * 78)
    print("CONN-CURE — ASISTENTE MAESTRO — Dashboard de estado")
    print("=" * 78)
    print()
    print(f"Fecha de analisis: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"Carpeta sesiones:  {SESIONES}")
    print()

    estados = {"HECHA": 0, "VIEJA": 0, "FALTANTE": 0}
    detalles_por_fase = {}

    for herr in HERRAMIENTAS:
        detec = detectar_estado_herramienta(herr)
        estados[detec["estado"]] += 1
        fase = herr["fase"]
        detalles_por_fase.setdefault(fase, []).append((herr, detec))

    print("RESUMEN:")
    print(f"   ✅ HECHA   : {estados['HECHA']} herramientas con corrida reciente")
    print(f"   ⚠️  VIEJA   : {estados['VIEJA']} herramientas con corrida >30 dias")
    print(f"   🔴 FALTANTE: {estados['FALTANTE']} herramientas NUNCA corridas")
    print()
    print(f"   Total: {len(HERRAMIENTAS)} herramientas en pipeline")
    print()

    # Por fase
    print("=" * 78)
    print("DETALLE POR FASE")
    print("=" * 78)

    for fase in sorted(detalles_por_fase.keys()):
        nombre_fase = fase.split("_", 1)[1] if "_" in fase else fase
        print(f"\n▶ FASE {fase[0]} — {nombre_fase}")
        print("─" * 78)
        for herr, detec in detalles_por_fase[fase]:
            estado = detec["estado"]
            icon = "✅" if estado == "HECHA" else ("⚠️" if estado == "VIEJA" else "🔴")
            print(f"   {icon} [{estado:<8}] {herr['nombre']}")
            if estado != "FALTANTE":
                print(f"             Ultima corrida: {detec['fecha_corrida'][:19]} "
                      f"({detec['edad_dias']}d atras)")
            print(f"             {herr['descripcion']}")
            print(f"             Recomendacion: {generar_recomendacion(herr, detec)}")
            print()

    # Pendientes criticas
    pendientes_criticas = [h for h in HERRAMIENTAS
                           if detectar_estado_herramienta(h)["estado"] == "FALTANTE"
                           and h["prioridad"] == "CRITICA"]
    if pendientes_criticas:
        print("=" * 78)
        print("🔴 CRITICAS PENDIENTES (sin estas el dossier NO es defendible)")
        print("=" * 78)
        for h in pendientes_criticas:
            print(f"   - {h['nombre']}  ({h['tiempo_est']})")
        print()

    # Estado general
    print("=" * 78)
    completitud = 100 * estados["HECHA"] / len(HERRAMIENTAS)
    print(f"COMPLETITUD DEL DOSSIER: {completitud:.0f}% "
          f"({estados['HECHA']}/{len(HERRAMIENTAS)} herramientas activas)")
    print("=" * 78)


def ejecutar_herramienta(herr: dict, state: dict) -> bool:
    """Ejecuta una herramienta como subprocess. Retorna True si ok."""
    print(f"\n▶ Ejecutando: {herr['nombre']}")
    print(f"   Modulo: {herr['modulo']}")
    print(f"   Tiempo estimado: {herr['tiempo_est']}")
    print(f"   Iniciado: {datetime.now().strftime('%H:%M:%S')}")
    print()

    t0 = time.time()
    try:
        result = subprocess.run(
            [sys.executable, "-u", "-m", herr["modulo"]],
            cwd=str(ROOT),
            capture_output=False,  # Mostrar output en vivo
            timeout=3600,  # 1 hora max
        )
        ok = result.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"   ⏱️  TIMEOUT despues de 1 hora")
        ok = False
    except Exception as e:
        print(f"   ❌ ERROR: {e}")
        ok = False

    dur = time.time() - t0
    print()
    print(f"   Resultado: {'✅ OK' if ok else '❌ FALLO'} (duracion: {dur/60:.1f} min)")

    # Registrar en estado
    state["runs"].append({
        "herramienta": herr["id"],
        "timestamp": datetime.now().isoformat(),
        "duracion_seg": int(dur),
        "ok": ok,
    })
    guardar_estado(state)
    return ok


def ejecutar_pipeline(modo: str = "all-pending"):
    """
    Ejecuta el pipeline.
    modo:
       all-pending : todas las pendientes
       critical    : solo CRITICAS pendientes
       all         : todas (incluso las HECHAS, re-correr)
    """
    print("=" * 78)
    print(f"CONN-CURE — ASISTENTE MAESTRO — MODO: {modo}")
    print("=" * 78)
    print()

    state = cargar_estado()
    state["ultima_ejecucion"] = datetime.now().isoformat()

    # Seleccionar herramientas
    seleccionadas = []
    for herr in HERRAMIENTAS:
        detec = detectar_estado_herramienta(herr)
        if modo == "all":
            seleccionadas.append(herr)
        elif modo == "critical":
            if detec["estado"] == "FALTANTE" and herr["prioridad"] == "CRITICA":
                seleccionadas.append(herr)
        elif modo == "all-pending":
            if detec["estado"] in ("FALTANTE", "VIEJA"):
                seleccionadas.append(herr)

    print(f"Herramientas seleccionadas: {len(seleccionadas)}")
    for h in seleccionadas:
        print(f"   - {h['nombre']}  [{h['prioridad']}]")
    print()

    if not seleccionadas:
        print("✅ No hay nada que ejecutar. Pipeline al dia.")
        return

    # Confirmacion implicita (se ejecuta sin preguntar, el asistente es para batch)
    print()
    print("=" * 78)
    print("EJECUCION EN CADENA")
    print("=" * 78)

    exitos = 0
    fallos = 0
    for i, herr in enumerate(seleccionadas, 1):
        print()
        print(f"━" * 78)
        print(f"PASO {i}/{len(seleccionadas)}: {herr['nombre']}")
        print(f"━" * 78)
        ok = ejecutar_herramienta(herr, state)
        if ok:
            exitos += 1
        else:
            fallos += 1
            # Si falla CRITICA, parar
            if herr["prioridad"] == "CRITICA":
                print()
                print(f"⛔ Herramienta CRITICA fallo. Deteniendo pipeline.")
                print(f"   Revisar JSON y volver a ejecutar.")
                break

    print()
    print("=" * 78)
    print("RESUMEN FINAL")
    print("=" * 78)
    print(f"   ✅ Exitos: {exitos}")
    print(f"   ❌ Fallos: {fallos}")
    print(f"   Estado guardado en: {STATE_PATH}")
    print()


def main():
    """Entry point: por defecto modo dashboard."""
    args = sys.argv[1:]
    modo = "dashboard"
    if args:
        if args[0] in ("--run-all", "--all"):
            modo = "all"
        elif args[0] in ("--run-critical", "--critical"):
            modo = "critical"
        elif args[0] in ("--run-pending", "--pending"):
            modo = "all-pending"
        elif args[0] in ("--dashboard", "--report"):
            modo = "dashboard"

    if modo == "dashboard":
        imprimir_dashboard()
        print()
        print("Para EJECUTAR el pipeline:")
        print(f"   python -m tools.asistente_maestro --run-critical  # solo CRITICAS faltantes")
        print(f"   python -m tools.asistente_maestro --run-pending   # todas las pendientes")
        print(f"   python -m tools.asistente_maestro --run-all       # todas (re-correr)")
    else:
        ejecutar_pipeline(modo)


if __name__ == "__main__":
    main()
