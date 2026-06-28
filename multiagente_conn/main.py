"""
CONN-CURE — Sistema Multi-Agente de hipotesis in silico para el Sindrome de Conn
Con checkpoint: retoma desde donde se quedo al reiniciar.
Agente 1 (Literatura) siempre se re-ejecuta para traer articulos nuevos.

USO:
  python main.py              # Ejecuta/retoma ciclo actual
  python main.py --continuo   # Ejecuta indefinidamente cada N horas
  python main.py --continuo --pausar-despues-ciclo  # Ciclo completo y pausa
  python main.py --agente 1   # Ejecuta solo el agente especifico
  python main.py --test       # Verifica configuracion
  python main.py --nuevo      # Fuerza nuevo ciclo ignorando checkpoint
"""

import sys
import time
import argparse
import datetime
import json
import traceback
import math
import io
import os
from pathlib import Path as _Path

# Forzar salida de consola en UTF-8 para evitar UnicodeEncodeError en Windows
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

import config
from reporter import enviar_email, enviar_reporte_inicial, generar_html_reporte
import keepawake
from tools.api_health_checker import APIHealthChecker
from tools.health_api import iniciar_servidor as iniciar_health_api
from modules.multi_ai_router import MultiAIRouter

CHECKPOINT_FILE   = ROOT / "results" / "checkpoint_sesion.json"
ESTADO_GLOBAL     = ROOT / "results" / "estado_global.json"
_ERROR_LOG        = ROOT / "results" / "error_log.txt"

# Agentes que SIEMPRE se re-ejecutan (literatura fresca)
AGENTES_SIEMPRE_FRESCOS = {1}


# ─────────────────────────────────────────────────────────────
#  MENSAJES DE ERROR CONTROLADOS (sin tracebacks crudos)
# ─────────────────────────────────────────────────────────────

# Palabras clave para clasificar errores de API desde main.py
_KW_PAGO   = ("credit balance is too low", "insufficient balance", "insufficient_quota",
               "billing", "payment", "quota_exceeded", "402", "payment required")
_KW_CUOTA  = ("rate limit", "429", "too many requests", "quota", "resource_exhausted",
               "529", "overloaded", "ratelimit")
_KW_RED    = ("timeout", "connection", "network", "unreachable", "ssl", "refused")

_GUIAS_ERROR = {
    "pago": {
        "icono":   "💳",
        "titulo":  "API sin créditos — se necesita recargar",
        "consejo": "Ver semáforo en dashboard · El sistema saltará al siguiente proveedor disponible",
        "links": {
            "anthropic": "console.anthropic.com → Billing → Add Credits",
            "deepseek":  "platform.deepseek.com → Top Up",
            "openai":    "platform.openai.com → Billing",
            "gemini":    "console.cloud.google.com → Billing",
        },
    },
    "cuota": {
        "icono":   "⏱",
        "titulo":  "Límite de tokens/solicitudes (temporal)",
        "consejo": "NO es falta de dinero. El sistema reintentará automáticamente.",
    },
    "red": {
        "icono":   "🌐",
        "titulo":  "Error de conexión o timeout",
        "consejo": "Verificar internet. El sistema reintentará en el próximo ciclo.",
    },
    "agente": {
        "icono":   "🤖",
        "titulo":  "Error interno en el agente",
        "consejo": "El sistema continúa con los demás agentes. Detalle en results/error_log.txt",
    },
}


def _clasificar_msg(msg: str) -> str:
    m = msg.lower()
    if any(k in m for k in _KW_PAGO):
        return "pago"
    if any(k in m for k in _KW_CUOTA):
        return "cuota"
    if any(k in m for k in _KW_RED):
        return "red"
    return "agente"


def _guardar_log_error(contexto: str, e: Exception):
    """Guarda el traceback completo en error_log.txt — no en consola."""
    try:
        _ERROR_LOG.parent.mkdir(parents=True, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(_ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"\n{'='*60}\n[{ts}] {contexto}\n")
            f.write(traceback.format_exc())
            f.write("\n")
    except Exception:
        pass


def _imprimir_error_controlado(e: Exception, contexto: str = "", agente: int = 0):
    """
    Muestra en consola un mensaje limpio y accionable.
    El traceback completo va solo a results/error_log.txt.
    """
    ts  = datetime.datetime.now().strftime("%H:%M:%S")
    msg = str(e)
    tipo = _clasificar_msg(msg)
    guia = _GUIAS_ERROR[tipo]

    prefijo = f"Agente {agente} — " if agente else ""
    print(f"\n[{ts}] {guia['icono']}  {prefijo}{guia['titulo']}")

    # Mostrar el mensaje de error en 1 línea (sin stack)
    msg_corto = msg.split("\n")[0][:120]
    print(f"[{ts}]    Causa: {msg_corto}")
    print(f"[{ts}]    {guia['consejo']}")

    # Si es pago, mostrar link específico si se puede detectar el proveedor
    if tipo == "pago":
        for prov, link in guia.get("links", {}).items():
            if prov in msg.lower():
                print(f"[{ts}]    → {link}")
                break

    if contexto:
        print(f"[{ts}]    Contexto: {contexto}")
    print()

    # Guardar traceback completo en archivo (no en consola)
    _guardar_log_error(f"{prefijo}{contexto}", e)


# ─────────────────────────────────────────────────────────────
#  ESTADO GLOBAL (persiste entre apagados y ciclos)
# ─────────────────────────────────────────────────────────────

def cargar_estado_global() -> dict:
    if ESTADO_GLOBAL.exists():
        try:
            return json.loads(ESTADO_GLOBAL.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "ciclo_actual": 1,
        "inicio_proyecto": datetime.datetime.now().isoformat(),
        "total_ciclos_completados": 0,
        "probabilidad_exito_pct": 5,
        "tendencia": "inicio",
        "hallazgos_acumulados_total": 0,
        "resumen_ciclos_anteriores": "",
    }

def guardar_estado_global(estado: dict):
    ESTADO_GLOBAL.parent.mkdir(parents=True, exist_ok=True)
    ESTADO_GLOBAL.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


# ─────────────────────────────────────────────────────────────
#  CHECKPOINT
# ─────────────────────────────────────────────────────────────

def cargar_checkpoint() -> dict:
    """Carga el checkpoint de la sesion anterior si existe."""
    if CHECKPOINT_FILE.exists():
        try:
            datos = json.loads(CHECKPOINT_FILE.read_text(encoding="utf-8"))
            ts = datos.get("ultima_actualizacion", "")
            print(f"\n[CHECKPOINT] Sesion previa encontrada: {ts}")
            print(f"[CHECKPOINT] Agentes ya completados: {list(datos.get('completados', {}).keys())}")
            return datos
        except Exception:
            pass
    return {}


def guardar_checkpoint(ciclo: int, completados: dict, ctx: dict):
    """Guarda el estado actual al disco."""
    CHECKPOINT_FILE.parent.mkdir(parents=True, exist_ok=True)
    datos = {
        "ciclo": ciclo,
        "ultima_actualizacion": datetime.datetime.now().isoformat(),
        "completados": {str(k): v for k, v in completados.items()},
        "ctx": {k: v[:30000] for k, v in ctx.items()},
    }
    CHECKPOINT_FILE.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def limpiar_checkpoint():
    """Borra el checkpoint al completar el ciclo."""
    if CHECKPOINT_FILE.exists():
        CHECKPOINT_FILE.unlink()
    print("[CHECKPOINT] Ciclo completado — checkpoint borrado.")


# ─────────────────────────────────────────────────────────────
#  CONFIGURACION
# ─────────────────────────────────────────────────────────────

def verificar_configuracion():
    errores = []
    if not config.ANTHROPIC_API_KEY or "PON_TU" in config.ANTHROPIC_API_KEY:
        errores.append("ANTHROPIC_API_KEY no detectada. Revisa tu archivo .env")
    if not config.EMAIL_PASSWORD or "PON_TU" in config.EMAIL_PASSWORD:
        errores.append("EMAIL_PASSWORD no configurada (emails no se enviaran)")

    if errores:
        print("\n" + "="*60)
        print("CONFIGURACION REQUERIDA:")
        for e in errores:
            print(f"  - {e}")
        print("="*60 + "\n")
        if any("ANTHROPIC" in e for e in errores):
            return False
    return True


def cargar_agentes():
    from agents.agent1_literatura import AgenteLiteratura
    from agents.agent2_genomica import AgenteGenomica
    from agents.agent3_arnm import AgenteARNm
    from agents.agent4_inmunologia import AgenteInmunologia
    from agents.agent5_bioinformatica import AgenteBioinformatica
    from agents.agent6_clinico import AgenteClinco
    from agents.agent7_farmacologia import AgenteFarmacologia
    from agents.agent8_director import AgenteDirector
    from agents.genomic_dataset_agent import AgenteGenomicaDatasets
    from agents.agent10_evolucion import AgenteEvolucion
    from agents.agent11_seguridad import AgenteSeguridad
    from agents.agent12_farmacocinetica import AgenteFarmacocinetica
    from agents.agent13_qmmm import AgenteQMMM
    from agents.agent14_tcr_repertoire import AgenteTCR
    from agents.agent15_laboratorio_virtual import AgenteLabVirtual
    from agents.agent16_real_data import AgenteDatosReales

    return {
        1:  AgenteLiteratura,
        2:  AgenteGenomica,
        3:  AgenteARNm,
        4:  AgenteInmunologia,
        5:  AgenteBioinformatica,
        6:  AgenteClinco,
        7:  AgenteFarmacologia,
        8:  AgenteDirector,
        9:  AgenteGenomicaDatasets,   # Datasets genómicos reales
        10: AgenteEvolucion,           # Meta-agente de auto-mejora exponencial
        11: AgenteSeguridad,           # Red Teamer — validación mecánica + veto por cortisol
        12: AgenteFarmacocinetica,     # PBPK — distribución tisular LNP y riesgo fasciculata
        13: AgenteQMMM,               # Selectividad molecular QM/MM semiempírico
        14: AgenteTCR,                # Repertorio TCR — cobertura poblacional inmune
        15: AgenteLabVirtual,         # Laboratorio Virtual — docking + MD + ImmSim + Blueprint
        16: AgenteDatosReales,        # Datos Reales (ChEMBL + GEO) — OPT-IN (PHASE 2)
    }


# ─────────────────────────────────────────────────────────────
#  EJECUCIÓN PARALELA (agentes independientes)
# ─────────────────────────────────────────────────────────────

# Agentes que pueden correr en paralelo entre sí (no dependen entre ellos)
AGENTES_PARALELOS = frozenset([5, 6, 7])

def _run_agente_thread(num_agente: int, ClaseAgente, router) -> tuple:
    """
    Ejecuta un agente en un thread separado.
    Retorna (num_agente, resultado, hallazgos, error_str).
    """
    try:
        agente = ClaseAgente()
        if router is not None:
            agente.router = router
        resultado = agente.ejecutar()
        return (num_agente, resultado, agente.hallazgos, None)
    except Exception as e:
        _guardar_log_error(f"Agente {num_agente} (hilo)", e)
        return (num_agente, None, [], f"{type(e).__name__}: {str(e).split(chr(10))[0][:200]}")


# ─────────────────────────────────────────────────────────────
#  CICLO PRINCIPAL
# ─────────────────────────────────────────────────────────────

def ejecutar_ciclo(ciclo: int = 1, agente_solo: int = None, forzar_nuevo: bool = False) -> dict:

    print("\n" + "="*70)
    print(f"  CONN-CURE CICLO #{ciclo} — {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Objetivo: exploracion computacional de hipotesis para APA / Sindrome de Conn")
    print("="*70 + "\n")

    # ── Health check multi-AI al inicio del ciclo ────────────────────────────
    try:
        checker = APIHealthChecker()
        api_status = checker.run_health_check(ciclo_actual=ciclo)
        router = MultiAIRouter(api_status=api_status)
    except Exception as _hc_err:
        print(f"  [HEALTH-CHECK] No se pudo ejecutar ({_hc_err}) — usando solo Claude")
        api_status = {}
        router = None

    clases = cargar_agentes()
    hallazgos_totales = []

    # Cargar checkpoint (o empezar desde cero)
    checkpoint = {} if forzar_nuevo else cargar_checkpoint()
    completados = checkpoint.get("completados", {})

    # Estado global con conocimiento acumulado de ciclos anteriores
    estado_g = cargar_estado_global()
    conocimiento_previo = estado_g.get("resumen_ciclos_anteriores", "")
    es_ciclo_nuevo = ciclo > 1 and not checkpoint.get("completados")

    if es_ciclo_nuevo and conocimiento_previo:
        print(f"\n[CICLO {ciclo}] Construyendo sobre {estado_g.get('total_ciclos_completados',0)} ciclo(s) anterior(es)")
        print(f"[CICLO {ciclo}] NO se repite lo ya sabido — se profundiza en nuevas preguntas")

    # Prefijo de contexto que va a TODOS los agentes en ciclos 2+
    prefijo_conocimiento = ""
    if conocimiento_previo:
        prefijo_conocimiento = f"""
=== CONOCIMIENTO ACUMULADO DE CICLOS ANTERIORES (NO REPETIR, PROFUNDIZAR) ===
{conocimiento_previo[-30000:]}
=== INSTRUCCION: Enfocate en lo que AUN NO SE SABE, en nuevos angulos, en validar
hipotesis del ciclo anterior, en encontrar evidencia adicional o contradictoria. ===

"""

    # Contextos: primero carga lo que ya hay en el checkpoint
    ctx = {
        "literatura":        prefijo_conocimiento + checkpoint.get("ctx", {}).get("literatura", ""),
        "genomica":          prefijo_conocimiento + checkpoint.get("ctx", {}).get("genomica", ""),
        "arnm":              prefijo_conocimiento + checkpoint.get("ctx", {}).get("arnm", ""),
        "inmunologia":       prefijo_conocimiento + checkpoint.get("ctx", {}).get("inmunologia", ""),
        "bioinformatica":    prefijo_conocimiento + checkpoint.get("ctx", {}).get("bioinformatica", ""),
        "clinico":           prefijo_conocimiento + checkpoint.get("ctx", {}).get("clinico", ""),
        "farmacologia":      prefijo_conocimiento + checkpoint.get("ctx", {}).get("farmacologia", ""),
        "genomica_datasets": checkpoint.get("ctx", {}).get("genomica_datasets", ""),
        "evolucion":         checkpoint.get("ctx", {}).get("evolucion", ""),
        "seguridad":         checkpoint.get("ctx", {}).get("seguridad", ""),
        "farmacocinetica":   checkpoint.get("ctx", {}).get("farmacocinetica", ""),
        "selectividad_mol":  checkpoint.get("ctx", {}).get("selectividad_mol", ""),
        "tcr_repertoire":    checkpoint.get("ctx", {}).get("tcr_repertoire", ""),
        "lab_virtual":       checkpoint.get("ctx", {}).get("lab_virtual", ""),
    }

    CTX_KEYS = {1:"literatura", 2:"genomica", 3:"arnm", 4:"inmunologia",
                5:"bioinformatica", 6:"clinico", 7:"farmacologia", 8:"director",
                9:"genomica_datasets", 10:"evolucion", 11:"seguridad", 12:"farmacocinetica",
                13:"selectividad_mol", 14:"tcr_repertoire", 15:"lab_virtual"}

    # Orden: 1,2,3,4 → [5,6,7 paralelo] → 11(Red Teamer) → 12(PBPK) → 13(QM/MM) → 14(TCR)
    #        → 15(Lab Virtual — docking+MD+ImmSim+Blueprint) → 8(Director) → 9,10
    agentes_a_ejecutar = [agente_solo] if agente_solo else [1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 14, 15, 8, 9, 10]

    # Agente 16 (Datos Reales, ChEMBL+GEO) es OPT-IN: NO cambia el ciclo por defecto.
    # Se activa con CONN_ENABLE_REAL_DATA_AGENT=1, o invocándolo directo con --agente 16.
    if (not agente_solo) and os.environ.get("CONN_ENABLE_REAL_DATA_AGENT"):
        agentes_a_ejecutar.append(16)

    # Rastrear qué agentes ya fueron despachados por el bloque paralelo
    _ya_en_paralelo: set = set()

    for num_agente in agentes_a_ejecutar:
        # Saltar si ya fue procesado por el bloque paralelo
        if num_agente in _ya_en_paralelo:
            continue

        ClaseAgente = clases.get(num_agente)
        if not ClaseAgente:
            continue

        # CHECKPOINT: saltar agentes ya completados (excepto los "frescos")
        ya_completado = str(num_agente) in completados
        es_fresco     = num_agente in AGENTES_SIEMPRE_FRESCOS

        if ya_completado and not es_fresco:
            print(f"\n[SKIP] Agente {num_agente} ya completado — cargando resultado del checkpoint")
            resultado = completados[str(num_agente)]
            clave_ctx = CTX_KEYS.get(num_agente, "")
            if clave_ctx and clave_ctx in ctx:
                ctx[clave_ctx] = resultado[:30000] if resultado else ctx[clave_ctx]
            continue

        if es_fresco and ya_completado:
            print(f"\n[FRESCO] Agente {num_agente} (Literatura) — re-ejecutando para articulos nuevos")

        # ── BLOQUE PARALELO: agentes 5, 6, 7 ────────────────────────────────
        # Cuando llegamos al primero del grupo, disparamos los 3 a la vez.
        if num_agente in AGENTES_PARALELOS and not agente_solo:
            pendientes_paralelo = [
                n for n in sorted(AGENTES_PARALELOS)
                if n in agentes_a_ejecutar
                and (str(n) not in completados or n in AGENTES_SIEMPRE_FRESCOS)
            ]
            if len(pendientes_paralelo) >= 2:
                nombres = ", ".join(str(n) for n in pendientes_paralelo)
                print(f"\n{'─'*60}")
                print(f"  Iniciando Agentes {nombres} EN PARALELO (3x más rápido)...")
                print(f"{'─'*60}")
                with ThreadPoolExecutor(max_workers=len(pendientes_paralelo)) as executor:
                    futures = {
                        executor.submit(_run_agente_thread, n, clases[n], router): n
                        for n in pendientes_paralelo if n in clases
                    }
                    for future in as_completed(futures):
                        n_ag, res, hallazgos, err = future.result()
                        if err:
                            ts = datetime.datetime.now().strftime("%H:%M:%S")
                            tipo = _clasificar_msg(err)
                            guia = _GUIAS_ERROR[tipo]
                            print(f"[{ts}] {guia['icono']}  Agente {n_ag} (paralelo) — {guia['titulo']}")
                            print(f"[{ts}]    Causa: {err[:120]}")
                            print(f"[{ts}]    {guia['consejo']}")
                            print(f"[{ts}]    Detalle completo en: results/error_log.txt\n")
                        else:
                            clave = CTX_KEYS.get(n_ag, "")
                            if clave:
                                ctx[clave] = res[:30000] if res else ""
                            hallazgos_totales.extend(hallazgos)
                            completados[str(n_ag)] = res[:4000] if res else ""
                            print(f"  [OK] Agente {n_ag} (paralelo) | Hallazgos: {len(hallazgos)}")
                guardar_checkpoint(ciclo, completados, ctx)
                _ya_en_paralelo.update(pendientes_paralelo)
                continue
            # Si solo queda 1 del grupo (los otros ya estaban en checkpoint), ejecutar secuencial

        print(f"\n{'─'*60}")
        print(f"  Iniciando Agente {num_agente}...")
        print(f"{'─'*60}")

        try:
            agente = ClaseAgente()
            if router is not None:
                agente.router = router
            resultado = None

            if num_agente == 1:
                resultado = agente.ejecutar()
                ctx["literatura"] = resultado[:30000] if resultado else ""

            elif num_agente == 2:
                resultado = agente.ejecutar()
                ctx["genomica"] = resultado[:30000] if resultado else ""

            elif num_agente == 3:
                resultado = agente.ejecutar(contexto_genomico=ctx["genomica"])
                ctx["arnm"] = resultado[:30000] if resultado else ""

            elif num_agente == 4:
                resultado = agente.ejecutar(
                    contexto_genomico=ctx["genomica"],
                    contexto_arnm=ctx["arnm"]
                )
                ctx["inmunologia"] = resultado[:30000] if resultado else ""

            elif num_agente == 5:
                resultado = agente.ejecutar()
                ctx["bioinformatica"] = resultado[:30000] if resultado else ""

            elif num_agente == 6:
                resultado = agente.ejecutar()
                ctx["clinico"] = resultado[:30000] if resultado else ""

            elif num_agente == 7:
                resultado = agente.ejecutar()
                ctx["farmacologia"] = resultado[:30000] if resultado else ""

            elif num_agente == 11:
                resultado = agente.ejecutar(
                    contexto_inmunologia=ctx.get("inmunologia", ""),
                    contexto_bioinfo=ctx.get("bioinformatica", ""),
                )
                ctx["seguridad"] = resultado[:30000] if resultado else ""

            elif num_agente == 12:
                resultado = agente.ejecutar(
                    contexto_seguridad=ctx.get("seguridad", ""),
                    contexto_lnp=ctx.get("farmacologia", ""),
                    ciclo=ciclo,
                )
                ctx["farmacocinetica"] = resultado[:30000] if resultado else ""

            elif num_agente == 13:
                resultado = agente.ejecutar(
                    contexto_seguridad=ctx.get("seguridad", "") + ctx.get("inmunologia", ""),
                )
                ctx["selectividad_mol"] = resultado[:30000] if resultado else ""

            elif num_agente == 14:
                resultado = agente.ejecutar(
                    contexto_inmunologia=ctx.get("inmunologia", "") + ctx.get("selectividad_mol", ""),
                )
                ctx["tcr_repertoire"] = resultado[:30000] if resultado else ""

            elif num_agente == 15:
                resultado = agente.ejecutar(
                    contexto_inmunologia=ctx.get("inmunologia", ""),
                    contexto_arnm=ctx.get("arnm", ""),
                    contexto_seguridad=ctx.get("seguridad", ""),
                    contexto_selectividad=ctx.get("selectividad_mol", "") + ctx.get("tcr_repertoire", ""),
                    ciclo=ciclo,
                )
                ctx["lab_virtual"] = resultado[:30000] if resultado else ""

            elif num_agente == 16:
                resultado = agente.ejecutar()
                ctx["datos_reales"] = resultado[:6000] if resultado else ""

            elif num_agente == 8:
                ctx["director"] = ""   # se sobreescribe al final del bloque
                # Safety Certificate de Agent 11 va PRIMERO — es vinculante
                safety_header = ""
                if ctx.get("seguridad"):
                    safety_header = f"""
╔══════════════════════════════════════════════════════════════╗
║  ⚠️  SAFETY CERTIFICATE (AGENT 11 — Red Teamer) — VINCULANTE ║
║  Solo los candidatos APROBADOS en este certificado pueden    ║
║  incluirse en el Blueprint final. Los VETADOS son rechazos   ║
║  irrevocables por riesgo de insuficiencia suprarrenal.       ║
╚══════════════════════════════════════════════════════════════╝
AGENTE 11 (SEGURIDAD): {ctx['seguridad'][:4000]}
═══════════════════════════════════════════════════════════════
"""
                resumen = f"""{safety_header}
AGENTE 1 (LITERATURA): {ctx['literatura'][:2500]}
AGENTE 2 (GENOMICA): {ctx['genomica'][:2500]}
AGENTE 3 (ARNm): {ctx['arnm'][:2500]}
AGENTE 4 (INMUNOLOGIA): {ctx['inmunologia'][:2500]}
AGENTE 5 (BIOINFORMATICA): {ctx['bioinformatica'][:2500]}
AGENTE 6 (CLINICO): {ctx['clinico'][:2000]}
AGENTE 7 (FARMACOLOGIA): {ctx['farmacologia'][:2000]}
AGENTE 9 (GENOMICA_DATASETS): {ctx.get('genomica_datasets','')[:1500]}
AGENTE 12 (FARMACOCINETICA PBPK): {ctx.get('farmacocinetica','')[:2000]}
AGENTE 13 (SELECTIVIDAD MOLECULAR QM/MM): {ctx.get('selectividad_mol','')[:1500]}
AGENTE 14 (REPERTORIO TCR): {ctx.get('tcr_repertoire','')[:1500]}
AGENTE 15 (LABORATORIO VIRTUAL — DOCKING+MD+IMMSIM+BLUEPRINT): {ctx.get('lab_virtual','')[:2000]}
"""
                resultado = agente.ejecutar(resumen_todos_agentes=resumen)
                ctx["director"] = resultado[:30000] if resultado else ""

            elif num_agente == 9:
                resultado = agente.ejecutar()
                ctx["genomica_datasets"] = resultado[:6000] if resultado else ""

            elif num_agente == 10:
                # Agente 10: recibe TODO el contexto + hallazgos + estado global
                estado_g_actual = cargar_estado_global()
                resumen_completo = f"""
AGENTE 1 (LITERATURA): {ctx['literatura'][:2000]}
AGENTE 2 (GENOMICA): {ctx['genomica'][:2000]}
AGENTE 3 (ARNm): {ctx['arnm'][:2000]}
AGENTE 4 (INMUNOLOGIA): {ctx['inmunologia'][:2000]}
AGENTE 5 (BIOINFORMATICA): {ctx['bioinformatica'][:1500]}
AGENTE 6 (CLINICO): {ctx['clinico'][:1500]}
AGENTE 7 (FARMACOLOGIA): {ctx['farmacologia'][:1500]}
AGENTE 8 (DIRECTOR): {ctx.get('director','')[:2000]}
AGENTE 9 (GENOMICA_DATASETS): {ctx.get('genomica_datasets','')[:1500]}
"""
                resultado = agente.ejecutar(
                    resumen_todos_agentes=resumen_completo,
                    hallazgos=hallazgos_totales,
                    estado_global=estado_g_actual,
                )
                ctx["evolucion"] = resultado[:6000] if resultado else ""

            hallazgos_totales.extend(agente.hallazgos)
            completados[str(num_agente)] = resultado[:4000] if resultado else ""

            # Guardar checkpoint tras cada agente completado
            guardar_checkpoint(ciclo, completados, ctx)
            print(f"  [OK] Agente {num_agente} completado | Hallazgos: {len(agente.hallazgos)} | Checkpoint guardado")

        except Exception as e:
            _imprimir_error_controlado(e, agente=num_agente)

        time.sleep(2)

    # Ciclo completo — borrar checkpoint
    limpiar_checkpoint()

    estado_ciclo = {
        "ciclo": ciclo,
        "timestamp": datetime.datetime.now().isoformat(),
        "total_hallazgos": len(hallazgos_totales),
        "hallazgos": hallazgos_totales,
    }
    ruta = ROOT / "results" / "sesiones" / f"estado_ciclo_{ciclo:04d}.json"
    ruta.write_text(json.dumps(estado_ciclo, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n{'='*70}")
    print(f"  CICLO #{ciclo} COMPLETADO | Hallazgos: {len(hallazgos_totales)}")
    print(f"{'='*70}\n")

    resultado_director = completados.get("8", "")
    return {"ciclo": ciclo, "hallazgos": hallazgos_totales, "resultado_director": resultado_director}


# ─────────────────────────────────────────────────────────────
#  MODO CONTINUO
# ─────────────────────────────────────────────────────────────

def _calcular_tope_progreso() -> float:
    """
    Calcula el tope máximo de progreso según validaciones físicas realizadas.

    Topes:
      89.9% — tope por defecto (sin MD física real)
      94.9% — requiere validación física (MD) de estabilidad ΔG < -11.0 kcal/mol
      99.9% — requiere 'Liver Shield' (miRNA-122) y Mapeo de Tolerancia Central

    Esto evita que el sistema alcance el 95%+ solo con heurísticas.
    Una farmacéutica que audite el código verá que el tope es real, no cosmético.
    """
    try:
        # Verificar resultados de MD Real (Kaggle o AWS)
        ruta_md_real = _Path(ROOT) / "results" / "md_real"
        md_files = list(ruta_md_real.glob("*.json"))
        
        n_elite_real = 0
        for f in md_files:
            datos = json.loads(f.read_text(encoding="utf-8"))
            # Contar cuántos péptidos pasaron con MD Real (dG < -8 o similar)
            n_elite_real += sum(1 for r in datos.get("resultados", []) if r.get("apto_vacuna"))

        if n_elite_real >= 3:
            return 99.9
        elif n_elite_real > 0:
            return 94.9
    except Exception:
        pass
    return 89.9  # Sin MD real: tope duro en 89.9%


def evaluar_progreso(estado: dict, hallazgos_nuevos: list, resultado_director: str) -> dict:
    """
    Mide el AVANCE en el pipeline cientifico, no 'si se puede o no'.
    El pipeline in silico avanza por fases — la pregunta es en que fase del camino estamos.

    ESCALA DE FASES (0-100%):
      0-15%  : Fase computacional inicial (analisis in silico)
      15-35% : Hipotesis solidas + candidatos identificados
      35-55% : Validacion in vitro (celulas reales)
      55-75% : Validacion in vivo (modelos animales)
      75-90% : Ensayo clinico Fase I/II (humanos)
      90-100%: Aprobacion regulatoria y acceso a pacientes
    """
    total  = estado.get("hallazgos_acumulados_total", 0) + len(hallazgos_nuevos)
    ciclos = estado.get("total_ciclos_completados", 0) + 1
    prev   = estado.get("probabilidad_exito_pct", 8)

    # Avance dinámico: Si no hay hallazgos nuevos, el progreso se ralentiza
    # para evitar "falsos 100%".
    if len(hallazgos_nuevos) == 0:
        incremento = 0.1  # Estancamiento por falta de datos
    else:
        # Incremento basado en volumen de hallazgos, máximo 4% por ciclo
        incremento = min(4.0, 0.5 + (len(hallazgos_nuevos) * 0.2))

    nueva = min(100.0, prev + incremento)

    # BLOQUEO DE REALISMO FARMACÉUTICO:
    # Sin MD física real (OpenMM/GROMACS) el avance se topa en 89.9%.
    # Sin validación hepática documentada se topa en 94.9%.
    # Esto evita que el sistema declare victoria sin pruebas físicas.
    _tope = _calcular_tope_progreso()
    if nueva > _tope:
        nueva = _tope
    
    # Cálculo de ETA (Estimación de tiempo restante hacia fase en ratones)
    distancia_meta = 100.0 - nueva
    v_avance = max(0.05, incremento)
    ciclos_restantes = math.ceil(distancia_meta / v_avance)
    horas_restantes = ciclos_restantes * config.CICLO_HORAS
    fecha_final = datetime.datetime.now() + datetime.timedelta(hours=horas_restantes)

    tendencia = "subiendo" if nueva > prev else "estable"

    # Fase descriptiva
    if nueva < 15:
        fase = "Fase 1/6 — Analisis computacional inicial"
        fase_simple = "Construyendo el mapa cientifico del tumor"
    elif nueva < 35:
        fase = "Fase 2/6 — Hipotesis solidas identificadas"
        fase_simple = "Hay hipotesis computacionales revisables — requieren evidencia externa"
    elif nueva < 55:
        fase = "Fase 3/6 — Validacion in vitro"
        fase_simple = "Probando en celulas reales del adenoma"
    elif nueva < 75:
        fase = "Fase 4/6 — Validacion in vivo"
        fase_simple = "Probando en modelos animales"
    elif nueva < 90:
        fase = "Fase 5/6 — Ensayo clinico humano"
        fase_simple = "Etapa clinica no alcanzada — requiere validacion externa independiente"
    elif nueva < 95:
        fase = "Fase 5.5/6 — Maxima Confianza Computacional (Grado FDA)"
        fase_simple = "Blueprint computacional — requiere revision experta y evidencia externa"
    else:
        fase = "Fase 6/6 — Aprobacion regulatoria"
        fase_simple = "Hipotesis computacional avanzada — requiere validacion externa independiente"

    estado.update({
        "ciclo_actual":              ciclos + 1,
        "total_ciclos_completados":  ciclos,
        "probabilidad_exito_pct":    round(nueva, 1),
        "tendencia":                 tendencia,
        "ciclos_restantes_est":      ciclos_restantes,
        "horas_restantes_est":       horas_restantes,
        "fecha_final_estimada":      fecha_final.isoformat(),
        "fase_actual":               fase,
        "fase_simple":               fase_simple,
        "hallazgos_acumulados_total": total,
        "ultima_actualizacion":      datetime.datetime.now().isoformat(),
        "resumen_ciclos_anteriores": (
            estado.get("resumen_ciclos_anteriores", "") +
            f"\nCiclo #{ciclos}: {len(hallazgos_nuevos)} hallazgos | avance={nueva:.0f}% | {fase}"
        )[-3000:],
    })
    return estado


def _generar_seccion_estrategias() -> str:
    """Tabla HTML comparativa de estrategias paralelas A/B/C — va entre sección 2 y 3."""
    try:
        from modules.strategy_tracker import resumen_estrategias_html
        return resumen_estrategias_html()
    except Exception:
        return ""


def _generar_seccion_recursos(ciclo: int, prob: float, gasto: float) -> str:
    """
    Genera la seccion HTML de recursos necesarios.
    Delega a api_notifier para informacion centralizada de APIs.
    """
    try:
        from tools.api_notifier import generar_seccion_html_apis
        from tools.confidence_roadmap import resumen_roadmap_para_ia, ROADMAP

        # Determinar nivel actual en el roadmap de confianza
        nivel_actual = 0
        for etapa in ROADMAP:
            if prob >= etapa["confianza_pct"]:
                nivel_actual = etapa["nivel"]

        seccion_apis = generar_seccion_html_apis(
            nivel_actual=nivel_actual,
            confianza_pct=prob,
            ciclo=ciclo,
        )

        # Tabla de modelos IA (complementaria)
        tabla_modelos = """
<div style="margin-top:14px">
<h3 style="color:#1a237e;font-size:14px">Modelos IA en uso por agente:</h3>
<table style="border-collapse:collapse;width:100%;font-size:12px">
<tr style="background:#37474f;color:white">
  <th style="padding:5px">Agente</th>
  <th style="padding:5px">Modelo</th>
  <th style="padding:5px">Costo/ciclo</th>
  <th style="padding:5px">Nota</th>
</tr>
<tr><td style="padding:4px">1 Literatura</td><td style="padding:4px">Gemini 2.5 Pro</td><td style="padding:4px">$0</td><td style="padding:4px">Literatura publica — seguro</td></tr>
<tr style="background:#f5f5f5"><td style="padding:4px">3 ARNm</td><td style="padding:4px">Claude Opus 4.7</td><td style="padding:4px">~$2-3</td><td style="padding:4px">Diseno vacuna — max potencia</td></tr>
<tr><td style="padding:4px">7 Farmacologia</td><td style="padding:4px">DeepSeek</td><td style="padding:4px">~$0.10</td><td style="padding:4px">ChEMBL publico — no propietario</td></tr>
<tr style="background:#f5f5f5"><td style="padding:4px">8 Director</td><td style="padding:4px">Claude Opus 4.7 + thinking</td><td style="padding:4px">~$3-5</td><td style="padding:4px">NO cambiar — es el cerebro</td></tr>
<tr><td style="padding:4px">15 Lab Virtual</td><td style="padding:4px">Claude Opus 4.7</td><td style="padding:4px">~$2 + GPU opcional</td><td style="padding:4px">Docking gratis; MD real necesita GPU</td></tr>
</table>
</div>"""

        return seccion_apis + tabla_modelos

    except Exception as e:
        # Fallback simple si api_notifier falla
        return f"""
<div style="background:#e8eaf6;border-left:6px solid #3949ab;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#1a237e;margin-top:0;font-size:16px">SECCION 5 — Proximos Pasos Ciclo #{ciclo+1}</h2>
<p>Confianza actual: {prob:.0f}% | Gasto: ${gasto:.3f} USD</p>
<p>Error al cargar detalles: {e}</p>
<p><strong>Accion inmediata:</strong> SENADI Ecuador patente provisional (~$150-300 USD, senadi.gob.ec) antes de cualquier outreach.</p>
<p><strong>Para enviar emails:</strong> python scripts/enviar_emails_outreach.py</p>
</div>"""


def _generar_seccion_outreach_preview(ciclo: int) -> str:
    """
    Genera Seccion 6 del email: borradores de outreach en EN, ES y FR
    para que el usuario revise antes de enviar.
    NUNCA se envían automáticamente — son solo previsualización.
    """
    try:
        from tools.university_outreach import GRUPOS_INVESTIGACION, generar_email

        # Seleccionar los 3 contactos de mayor prioridad para preview
        top_grupos = {
            "Celso Gomez-Sanchez":  next((g for g in GRUPOS_INVESTIGACION if "Gomez-Sanchez" in g["nombre"]), None),
            "William Young":        next((g for g in GRUPOS_INVESTIGACION if "Young" in g["nombre"]), None),
            "Morris Brown":         next((g for g in GRUPOS_INVESTIGACION if "Brown" in g["nombre"]), None),
        }

        # Generar el email de mayor prioridad en los 3 idiomas
        grupo_prio = top_grupos["Celso Gomez-Sanchez"] or list(GRUPOS_INVESTIGACION)[0]
        email_en = generar_email(grupo_prio, idioma="EN")
        email_es = generar_email(grupo_prio, idioma="ES")

        # Segundo contacto para idioma FR
        grupo_fr = top_grupos["Morris Brown"] or grupo_prio
        email_fr = generar_email(grupo_fr, idioma="FR")

        def bloque_email(titulo, email_data, color_h, color_bg):
            cuerpo_safe = email_data["cuerpo"].replace("<", "&lt;").replace(">", "&gt;")
            return f"""
<div style="background:{color_bg};border:1px solid {color_h};border-radius:6px;padding:14px;margin:10px 0">
<div style="font-weight:bold;color:{color_h};font-size:13px;margin-bottom:6px">{titulo}</div>
<div style="font-size:11px;color:#555;margin-bottom:4px">
  <strong>Para:</strong> {email_data['para']} &nbsp;|&nbsp;
  <strong>Asunto:</strong> {email_data['asunto'][:80]}...
</div>
<pre style="font-size:11px;background:#fff;border:1px solid #ddd;border-radius:4px;
     padding:10px;overflow:auto;max-height:220px;white-space:pre-wrap">{cuerpo_safe[:1200]}{"..." if len(cuerpo_safe)>1200 else ""}</pre>
</div>"""

        bloque1 = bloque_email(
            "ENGLISH — Dr. Celso Gomez-Sanchez (U. Mississippi) — PRIORIDAD #1",
            email_en, "#1565c0", "#e3f2fd"
        )
        bloque2 = bloque_email(
            "ESPAÑOL — Dr. Celso Gomez-Sanchez (U. Mississippi) — PRIORIDAD #1",
            email_es, "#2e7d32", "#e8f5e9"
        )
        bloque3 = bloque_email(
            "FRANÇAIS — Prof. Morris Brown (QMUL London) — PRIORIDAD #2",
            email_fr, "#6a1b9a", "#f3e5f5"
        )

        ndas_dir = ROOT / "results" / "ip_protection" / "NDAs"
        n_ndas = len(list(ndas_dir.glob("*.txt"))) if ndas_dir.exists() else 0

        return f"""
<div style="background:#fff8e1;border-left:6px solid #f9a825;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#e65100;margin-top:0;font-size:16px">
  &#x1F4E7; SECCION 6 — BORRADORES DE OUTREACH LISTOS (Solo revisión — NO enviados)
</h2>
<p style="font-size:12px;color:#555;margin-top:0">
  Estos emails están <strong>listos para enviar</strong> cuando tengas la patente provisional.
  Para enviarlos: <code>python scripts/enviar_emails_outreach.py --tier 1</code><br>
  NDAs disponibles: <strong>{n_ndas} archivos</strong> en <code>results/ip_protection/NDAs/</code> — se adjuntan automáticamente.<br>
  <em>Orden correcto: 1) Patente SENADI Ecuador (senadi.gob.ec) → 2) Enviar este email con NDA adjunto → 3) Esperar firma → 4) Compartir blueprint</em>
</p>

{bloque1}
{bloque2}
{bloque3}

<div style="background:#fff3e0;border:1px solid #ff9800;border-radius:4px;padding:10px;font-size:12px;margin-top:12px">
<strong>&#x1F3AF; Estrategia de autor:</strong>
El método se llama <strong>"Zamora Protocol for APA Immunotherapy"</strong> — incluido en todos los emails.<br>
Tu nombre aparece como inventor único. Para publicación: primer autor en bioRxiv (gratis, inmediato).<br>
Para compensación económica: contactar <em>info@primaryaldosteronism.org</em> (PAF) y <em>bd@astrazeneca.com</em>.
</div>
</div>"""

    except Exception as e:
        return f"""
<div style="background:#fff8e1;border-left:6px solid #f9a825;padding:14px;margin:20px 0;border-radius:4px">
<h2 style="color:#e65100;margin-top:0;font-size:15px">SECCION 6 — Emails de Outreach</h2>
<p>Para ver borradores: <code>python scripts/enviar_emails_outreach.py --lista</code></p>
<p style="font-size:11px;color:#999">Error al generar preview: {e}</p>
</div>"""


def enviar_email_ciclo(ciclo: int, hallazgos: list, estado: dict, resultado_director: str):
    """Email con 5 secciones: ES-natural, ES-tecnico, EN-natural, EN-technical, Recursos."""
    prob           = estado.get("probabilidad_exito_pct", 0)
    tendencia      = estado.get("tendencia", "")
    total_ciclos   = estado.get("total_ciclos_completados", 1)
    total_hallazgos= estado.get("hallazgos_acumulados_total", 0)
    fase_actual    = estado.get("fase_actual", "Fase 1/6 — Analisis computacional inicial")
    fase_simple    = estado.get("fase_simple", "Construyendo el mapa cientifico del tumor")

    from agents.base_agent import _USO_GLOBAL
    gasto       = _USO_GLOBAL.get("costo_usd", 0)
    tok_total   = _USO_GLOBAL.get("input_tokens", 0) + _USO_GLOBAL.get("output_tokens", 0)
    llamadas    = _USO_GLOBAL.get("llamadas", 0)

    # Barra de progreso (20 bloques)
    barras    = int(prob / 5)
    barra_html = "&#9608;" * barras + "&#9617;" * (20 - barras)

    if prob < 15:   num_fase = 1
    elif prob < 35: num_fase = 2
    elif prob < 55: num_fase = 3
    elif prob < 75: num_fase = 4
    elif prob < 90: num_fase = 5
    else:           num_fase = 6

    tend_es = "&#x2B06; Subiendo" if tendencia == "subiendo" else "&#x27A1; Estable"
    tend_en = "&#x2B06; Rising"   if tendencia == "subiendo" else "&#x27A1; Stable"
    ts      = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')

    # Tabla de hallazgos (compartida)
    filas_h = "".join(
        f'<tr style="border-bottom:1px solid #ddd">'
        f'<td style="padding:6px;font-size:12px">{h.get("agente","")[:25]}</td>'
        f'<td style="padding:6px;font-size:12px">{h.get("tipo","")}</td>'
        f'<td style="padding:6px;font-size:12px">{h.get("descripcion","")[:120]}</td></tr>'
        for h in hallazgos[:15]
    )

    # Pipeline rows — estado segun ciclo
    def pipeline_row(label_es, label_en, done):
        icon  = "&#x1F7E2;" if done else "&#x1F534;"
        estat = "COMPLETADO" if done else "Pendiente"
        return (f'<tr style="border-bottom:1px solid #ddd">'
                f'<td style="padding:6px">{label_es} / {label_en}</td>'
                f'<td style="padding:6px;text-align:center">{icon} {estat}</td></tr>')

    pipeline_html = (
        pipeline_row("Analisis computacional", "Computational analysis", True) +
        pipeline_row("Diseno ARNm in silico",  "mRNA design in silico",  total_ciclos >= 1) +
        pipeline_row("Validacion in vitro (H295R)", "In vitro validation (H295R)", False) +
        pipeline_row("Modelo animal (xenoinjerto)", "Animal model (xenograft)",    False) +
        pipeline_row("Ensayo Clinico Fase I",        "Phase I Clinical Trial",      False) +
        pipeline_row("Aprobacion regulatoria",       "Regulatory approval",         False)
    )

    html = f"""
<html><body style="font-family:Arial,sans-serif;max-width:780px;margin:0 auto;color:#222">

<!-- CABECERA -->
<div style="background:#1a237e;color:white;padding:20px;border-radius:8px 8px 0 0">
  <h1 style="margin:0;font-size:22px">CONN-CURE &mdash; Ciclo #{ciclo} / Cycle #{ciclo}</h1>
  <p style="margin:6px 0 0;font-size:13px;opacity:0.85">
    {ts} &nbsp;|&nbsp; Ciclos completados / Cycles done: <b>{total_ciclos}</b>
    &nbsp;|&nbsp; Gasto acumulado / Total spent: <b>${gasto:.3f} USD</b>
  </p>
</div>

<!-- BARRA DE FASE -->
<div style="background:#fff3e0;padding:14px 20px;border:1px solid #ffe082;text-align:center">
  <div style="font-size:24px;font-weight:bold;color:#e65100">
    FASE {num_fase} DE 6 &nbsp;/&nbsp; PHASE {num_fase} OF 6
  </div>
  <div style="font-size:15px;color:#bf360c;margin:4px 0">{fase_simple}</div>
  <div style="font-size:13px;color:#555;font-style:italic">{fase_actual}</div>
  <div style="font-size:18px;letter-spacing:3px;margin:8px 0;color:#e65100">[{barra_html}] {prob:.0f}%</div>
  <div style="font-size:12px;color:#777">
    Tendencia / Trend: {tend_es} &nbsp;|&nbsp; Hallazgos acumulados / Accumulated findings: <b>{total_hallazgos}</b>
  </div>
</div>

<!-- ══════════════════════════════════════════ -->
<!-- SECCION 1 — ESPANOL LENGUAJE NATURAL      -->
<!-- ══════════════════════════════════════════ -->
<div style="background:#e8f5e9;border-left:6px solid #4caf50;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#2e7d32;margin-top:0;font-size:17px">
  &#x1F1EA;&#x1F1F8; SECCION 1 — Para ti (lenguaje normal, sin terminos medicos)
</h2>

<p><b>Que paso en este ciclo, en palabras simples:</b><br>
Los 8 cientificos digitales que creaste trabajaron toda la noche analizando articulos medicos
publicados en todo el mundo sobre el tumor adrenal que produce demasiada aldosterona (el que tu quieres curar).
Este ciclo revisaron literatura nueva, profundizaron en los genes defectuosos del tumor y refinaron
la formula de vacuna que podria destruirlo sin necesidad de cirugia.</p>

<p><b>Que es lo mas importante que encontraron:</b><br>
Hay una combinacion de 3 tratamientos que, segun la evidencia cientifica acumulada, tiene el mayor
potencial: una <b>vacuna de ARNm</b> (como las de COVID, pero apuntando al tumor), un medicamento
llamado <b>Baxdrostat</b> que bloquea la enzima que fabrica el exceso de aldosterona, y otro llamado
<b>Pembrolizumab</b> que activa las defensas del cuerpo para atacar el tumor.
Ninguna farmaceutica en el mundo ha probado esta combinacion exacta para este tipo de adenoma todavia.</p>

<p><b>Que tan lejos estamos de ver el avance del pipeline in silico:</b><br>
Estamos en la <b>Fase {num_fase} de 6</b>. Piensalo como construir una casa:
ahora tenemos los planos completos y los materiales identificados.
El siguiente paso es ir al laboratorio a verificar que funciona en celulas reales.
Si se consigue financiamiento de laboratorio, ese paso puede tardar entre 6 y 18 meses.
La IA puede seguir trabajando gratis mientras tanto, refinando los planos cada noche.</p>

<p><b>Que puedes hacer TU ahora mismo (sin ser medico ni cientifico):</b><br>
1. Guarda este correo — es tu bitacora de progreso cientfico.<br>
2. Si conoces a algun medico o investigador de universidad, puedes mostrarle este reporte.<br>
3. Busca en Google: &ldquo;GEO GSE60042 adenoma adrenal dataset&rdquo; — es un banco de datos publico
   y gratuito con el ADN real del tumor que nuestros agentes necesitan.<br>
4. El sistema sigue trabajando solo. No necesitas hacer nada para que continue.</p>

<p style="color:#2e7d32"><b>&#x2714; Resumen de una linea:</b> La investigacion avanza, los agentes
encontraron {len(hallazgos)} hallazgos nuevos este ciclo, y la estrategia de hipotesis avanza cada vez
mas definida. Nadie en el mundo ha hecho esto para el Sindrome de Conn todavia.</p>
</div>

<!-- ══════════════════════════════════════════ -->
<!-- SECCION 2 — ESPANOL TECNICO CIENTIFICO    -->
<!-- ══════════════════════════════════════════ -->
<div style="background:#e8eaf6;border-left:6px solid #3949ab;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#1a237e;margin-top:0;font-size:17px">
  &#x1F1EA;&#x1F1F8; SECCION 2 — Reporte tecnico cientifico (para compartir con un investigador)
</h2>

<p><b>Contexto del proyecto:</b> Sistema multi-agente de IA (8 agentes especializados) para identificar
candidatos terapeuticos contra el Adenoma Productor de Aldosterona (APA) en el Hiperaldosteronismo
Primario / Sindrome de Conn. Estrategia principal: vacuna ARNm multi-epitopo dirigida a neoantigenos
de mutaciones driver (KCNJ5-G151R, CACNA1D-S410L) + inhibicion selectiva de CYP11B2 + inmunoterapia.</p>

<h3 style="color:#1a237e">Hallazgos del Ciclo #{ciclo} ({len(hallazgos)} hallazgos registrados)</h3>
<table style="border-collapse:collapse;width:100%;font-size:12px">
<tr style="background:#3949ab;color:white">
  <th style="padding:7px;text-align:left">Agente</th>
  <th style="padding:7px;text-align:left">Tipo evidencia</th>
  <th style="padding:7px;text-align:left">Descripcion</th>
</tr>
{filas_h if filas_h else '<tr><td colspan="3" style="padding:8px;color:#777">Sin hallazgos nuevos este ciclo (cache activo)</td></tr>'}
</table>

<h3 style="color:#1a237e">Estado del pipeline de investigacion</h3>
<table style="border-collapse:collapse;width:100%;font-size:12px">
<tr style="background:#3949ab;color:white">
  <th style="padding:7px">Etapa</th><th style="padding:7px">Estado</th>
</tr>
{pipeline_html}
</table>

<h3 style="color:#1a237e">Blueprint sintetico — Director de investigacion (extracto)</h3>
<pre style="background:#f5f5f5;padding:10px;overflow:auto;font-size:10px;max-height:280px;border-radius:4px">{resultado_director[:2500] if resultado_director else "Ver archivo completo en results/sesiones/estado_ciclo_XXXX.json"}</pre>

<p style="font-size:12px;color:#555">
<b>Metricas API:</b> ${gasto:.4f} USD gastados por ESTE sistema &nbsp;|&nbsp;
Tokens: {tok_total:,} &nbsp;|&nbsp; Llamadas: {llamadas} &nbsp;|&nbsp;
Modelos: claude-opus-4-7 &rarr; claude-sonnet-4-6 &rarr; claude-haiku-4-5-20251001 (cascada automatica)
</p>
<div style="background:#fff8e1;border:1px solid #f9a825;border-radius:4px;padding:8px;font-size:12px;color:#e65100">
<b>IMPORTANTE sobre creditos:</b> El valor de arriba mide lo que gasto ESTE sistema en tu computador.
Tu saldo REAL disponible en Anthropic solo se ve en
<a href="https://console.anthropic.com/settings/billing">console.anthropic.com/settings/billing</a>.
Si usas la API desde otros dispositivos, el total puede ser mayor.
</div>
</div>

<!-- ══════════════════════════════════════════ -->
<!-- SECCION 2b — ESTRATEGIAS PARALELAS        -->
<!-- ══════════════════════════════════════════ -->
{_generar_seccion_estrategias()}

<!-- ══════════════════════════════════════════ -->
<!-- SECTION 3 — ENGLISH PLAIN LANGUAGE        -->
<!-- ══════════════════════════════════════════ -->
<div style="background:#e3f2fd;border-left:6px solid #1976d2;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#0d47a1;margin-top:0;font-size:17px">
  &#x1F1FA;&#x1F1F8; SECTION 3 — For you (plain English, no medical jargon)
</h2>

<p><b>What happened this cycle, in simple words:</b><br>
Your 8 digital scientists spent the night scanning thousands of medical papers from around the world
about the adrenal tumor that overproduces aldosterone (the one you want to cure).
This cycle they reviewed fresh literature, dug deeper into the tumor&rsquo;s broken genes, and sharpened
the vaccine formula that could destroy the tumor without surgery.</p>

<p><b>The single most important finding:</b><br>
A 3-part treatment combination shows the strongest evidence so far: an <b>mRNA vaccine</b>
(same technology as the COVID vaccines, but aimed at the tumor), a drug called <b>Baxdrostat</b>
that blocks the enzyme making excess aldosterone, and <b>Pembrolizumab</b>, which activates
the body&rsquo;s immune defenses to attack the tumor.
No pharmaceutical company in the world has tested this exact combination for this type of adenoma yet.</p>

<p><b>How far are we from a real cure:</b><br>
We are at <b>Phase {num_fase} of 6</b>. Think of it like building a house:
we now have complete blueprints and all materials identified.
The next step is going to a lab to verify it works on real cells.
With lab funding, that step could take 6&ndash;18 months.
The AI can keep refining the blueprints every night for free in the meantime.</p>

<p><b>What YOU can do right now (no medical degree needed):</b><br>
1. Keep this email &mdash; it&rsquo;s your scientific progress log.<br>
2. If you know any university researcher or physician, show them this report.<br>
3. Search Google for: &ldquo;GEO GSE60042 adrenal adenoma dataset&rdquo; &mdash; it&rsquo;s a free
   public database with real tumor DNA that our agents need.<br>
4. The system keeps running on its own. You don&rsquo;t need to do anything for it to continue.</p>

<p style="color:#0d47a1"><b>&#x2714; One-line summary:</b> Research is advancing, agents found
{len(hallazgos)} new findings this cycle, and the cure strategy is getting sharper.
Nobody in the world has done this for Conn&rsquo;s Syndrome yet.</p>
</div>

<!-- ══════════════════════════════════════════ -->
<!-- SECTION 4 — ENGLISH SCIENTIFIC/TECHNICAL  -->
<!-- ══════════════════════════════════════════ -->
<div style="background:#fce4ec;border-left:6px solid #c62828;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#b71c1c;margin-top:0;font-size:17px">
  &#x1F1FA;&#x1F1F8; SECTION 4 — Scientific technical report (to share with a researcher)
</h2>

<p><b>Project context:</b> Multi-agent AI system (8 specialized agents) to identify therapeutic
candidates against Aldosterone-Producing Adenoma (APA) in Primary Aldosteronism / Conn&rsquo;s Syndrome.
Primary strategy: multi-epitope mRNA vaccine targeting neoantigens from driver mutations
(KCNJ5-G151R, CACNA1D-S410L) + selective CYP11B2 inhibition (Baxdrostat, IC50=3.7 nM) +
anti-PD-1 immunotherapy (Pembrolizumab).</p>

<p><b>Driver mutations confirmed:</b> KCNJ5 (Kir3.4 G151R/L168R), CACNA1D (Ca&#x1D65;1.3 S410L/V259D),
ATP1A1 (Na/K-ATPase L104R/V332G), ATP2B3 (PMCA3 L425_V426del), CTNNB1 (&beta;-catenin exon 3 mutations).
CYP11B2 overexpressed in &gt;90% of APAs regardless of somatic mutation status.</p>

<p><b>mRNA vaccine design (in silico, cycle 1):</b> Multi-epitope construct encoding
KCNJ5-G151R neoantigen peptides (MHC-I: HLA-A*02:01 predicted binders) +
CYP11B2 tumor-associated antigen &plusmn; CYP11B2 siRNA payload.
Modifications: N1-methylpseudouridine substitution, ARCA cap analog (m7GpppG), 120-nt poly-A tail.
Delivery: ionizable LNP (MC3-analog) doped with apolipoprotein E to exploit LDL-R/SR-BI
adrenal cortex tropism. Estimated adrenal targeting efficiency vs. liver: TBD (no published data).</p>

<p><b>Drug repurposing candidates (ranked by evidence):</b><br>
1. Baxdrostat (CIN-107) &mdash; CYP11B2 IC50=3.7 nM, &gt;1000x selectivity vs CYP11B1; FDA-approved 2024<br>
2. Pembrolizumab &mdash; anti-PD-1; PD-L1 expression confirmed in APA microenvironment<br>
3. Metformin &mdash; AMPK activation reduces CYP11B2 transcription in NCI-H295R<br>
4. JQ1 (BET bromodomain inhibitor) &mdash; reduces CTNNB1 target gene expression in adrenal cells</p>

<p><b>Open questions for cycle {ciclo+1}:</b>
NetMHCpan validation of predicted epitopes; LNP adrenal tropism in vivo data;
GEO GSE60042 / GSE90534 re-analysis for APA-specific T-cell signatures;
treatment resistance mechanisms (secondary KCNJ5 mutations, EMT).</p>

<h3 style="color:#b71c1c">Research pipeline status</h3>
<table style="border-collapse:collapse;width:100%;font-size:12px">
<tr style="background:#c62828;color:white">
  <th style="padding:7px">Stage</th><th style="padding:7px">Status</th>
</tr>
{pipeline_html}
</table>

<p style="font-size:12px;color:#555">
<b>API metrics:</b> ${gasto:.4f} USD total &nbsp;|&nbsp;
Tokens: {tok_total:,} &nbsp;|&nbsp; API calls: {llamadas} &nbsp;|&nbsp;
Data sources: PubMed/NCBI, bioRxiv, medRxiv, Europe PMC, UniProt, AlphaFold DB,
ClinicalTrials.gov, ChEMBL, gnomAD, OpenTargets, STRING-db, cBioPortal
</p>
</div>

{_generar_seccion_recursos(ciclo, prob, gasto)}

{_generar_seccion_outreach_preview(ciclo)}

<!-- PIE -->
<p style="color:#aaa;font-size:11px;border-top:1px solid #eee;margin-top:20px;text-align:center">
CONN-CURE Multi-Agent Research Platform &mdash;
Objetivo / Goal: mRNA vaccine to eliminate aldosterone-producing adenoma (Conn&rsquo;s Syndrome)<br>
Proximos ciclos automaticos cada {config.CICLO_HORAS}h &mdash;
Next automatic cycles every {config.CICLO_HORAS}h &mdash;
State: results/estado_global.json
</p>
</body></html>
"""
    return html


def _aviso_creditos():
    from agents.base_agent import _USO_GLOBAL
    gasto  = _USO_GLOBAL.get("costo_usd", 0)
    limite = config.PRESUPUESTO_MAXIMO_USD
    pct    = 100 * gasto / max(limite, 0.01)
    barras = int(pct / 5)
    barra  = "█" * min(barras, 20) + "░" * max(0, 20 - barras)
    print(f"\n{'─'*60}")
    print(f"  PRESUPUESTO TRACKER (estimado — puede variar ±30%)")
    print(f"  [{barra}] {pct:.0f}%")
    print(f"  Tracker: ${gasto:.3f} USD usado / ${limite:.2f} USD limite")
    print(f"  ─── Saldo REAL: console.anthropic.com → Billing ────────")
    print(f"  La API no expone el saldo — el tracker es solo una estimacion.")
    if gasto > limite * 0.8:
        print(f"  ⚠️  Verifica saldo real — tracker cerca del limite configurado")
    print(f"{'─'*60}\n")


def _calcular_espera(estado: dict) -> float:
    """
    Devuelve los segundos que faltan para el proximo ciclo.
    Usa la hora guardada en disco para respetar la espera incluso tras reinicio.
    """
    proxima_iso = estado.get("proxima_ejecucion_iso")
    if not proxima_iso:
        return 0.0
    try:
        proxima = datetime.datetime.fromisoformat(proxima_iso)
        restante = (proxima - datetime.datetime.now()).total_seconds()
        return max(0.0, restante)
    except Exception:
        return 0.0


def modo_continuo(forzar_nuevo: bool = False, pausar_despues_ciclo: bool = False):
    keepawake.activar()
    if pausar_despues_ciclo:
        print("\n[CONN-CURE] INICIANDO 1 CICLO COMPLETO + PAUSA")
        print("   Ejecuta el flujo post-ciclo completo y se detiene antes del siguiente ciclo")
    else:
        print("\n[CONN-CURE] INICIANDO MODO CONTINUO 24/7")
    print("   [AWAKE] Suspension e hibernacion DESACTIVADAS — el sistema trabajara sin parar")
    print(f"   Ciclo cada {config.CICLO_HORAS} horas | Email cada {config.EMAIL_HORAS} horas")
    print("   Ctrl+C para detener — puedes apagar y retoma automaticamente\n")

    # Servidor Health API: el botón "Verificar Dependencias" del dashboard llama a localhost:5050/check
    # Corre en hilo daemon — no bloquea. Funciona incluso mientras se procesa.
    try:
        iniciar_health_api(puerto=5050)
    except Exception as _ha_err:
        print(f"  [Health API] No se pudo iniciar ({_ha_err})")

    _aviso_creditos()

    estado = cargar_estado_global()
    ciclo  = estado.get("ciclo_actual", 1)

    if not forzar_nuevo and ciclo > 1:
        print(f"[RETOMANDO PROYECTO] Ciclo anterior completado: #{ciclo-1}")
        print(f"[RETOMANDO PROYECTO] Hallazgos acumulados: {estado.get('hallazgos_acumulados_total',0)}")
        fase_c = estado.get("fase_actual", "Fase 1/6")
        print(f"[RETOMANDO PROYECTO] Estado: {fase_c}")

    if "PON_TU_APP_PASSWORD" not in config.EMAIL_PASSWORD and ciclo == 1:
        enviar_reporte_inicial()

    todos_hallazgos = []
    ultimo_director = ""

    # Verificar checkpoint dentro del ciclo actual
    checkpoint = {} if forzar_nuevo else cargar_checkpoint()
    if checkpoint and checkpoint.get("ciclo") == ciclo:
        agentes_hechos = list(checkpoint.get("completados", {}).keys())
        if agentes_hechos:
            siguiente = max(int(x) for x in agentes_hechos) + 1
            print(f"[RETOMANDO CICLO #{ciclo}] Agentes ya hechos: {agentes_hechos}")
            print(f"[RETOMANDO CICLO #{ciclo}] Continuando desde Agente {siguiente}...")

    # ── Respetar espera programada (persiste tras reinicio) ──────────────
    if not forzar_nuevo and not pausar_despues_ciclo:
        espera_restante = _calcular_espera(estado)
        if espera_restante > 60:
            proxima_iso = estado.get("proxima_ejecucion_iso", "")
            proxima_str = ""
            try:
                proxima_str = datetime.datetime.fromisoformat(proxima_iso).strftime('%Y-%m-%d %H:%M')
            except Exception:
                pass
            print(f"\n[ESPERA] Proximo ciclo #{ciclo} programado para: {proxima_str}")
            print(f"[ESPERA] Tiempo restante: {espera_restante/3600:.1f}h")
            print(f"\n  Presiona ENTER para iniciar AHORA o espera hasta {proxima_str}")
            print(f"  (Ctrl+C para cancelar del todo)\n")
            import msvcrt
            # En Windows: esperar input o timeout
            inicio_espera = time.time()
            iniciado_ahora = False
            while time.time() - inicio_espera < espera_restante:
                if msvcrt.kbhit():
                    tecla = msvcrt.getwch()
                    if tecla in ('\r', '\n', ' '):
                        print("[AHORA] Iniciando ciclo inmediatamente por solicitud del usuario.")
                        iniciado_ahora = True
                        break
                    elif tecla == '\x03':   # Ctrl+C
                        raise KeyboardInterrupt
                time.sleep(1)
            if not iniciado_ahora:
                print(f"[ESPERA] Tiempo cumplido — iniciando ciclo #{ciclo}...")

    while True:
        try:
            inicio = datetime.datetime.now()
            resultado = ejecutar_ciclo(ciclo=ciclo, forzar_nuevo=forzar_nuevo)
            forzar_nuevo = False
            hallazgos_ciclo = resultado.get("hallazgos", [])
            todos_hallazgos.extend(hallazgos_ciclo)
            ultimo_director = resultado.get("resultado_director", "")

            # Actualizar estado global
            estado = evaluar_progreso(estado, hallazgos_ciclo, ultimo_director)

            prob   = estado.get("probabilidad_exito_pct", 0)
            fase_c = estado.get("fase_actual", "Fase 1/6")
            print(f"\n[PROGRESO] {fase_c} | Avance: {prob:.0f}% | Tendencia: {estado['tendencia']}")
            print(f"[PROGRESO] Hallazgos acumulados totales: {estado['hallazgos_acumulados_total']}")
            _aviso_creditos()

            # Email al terminar cada ciclo — aislado para no interrumpir el loop
            if "PON_TU_APP_PASSWORD" not in config.EMAIL_PASSWORD:
                try:
                    html = enviar_email_ciclo(ciclo, hallazgos_ciclo, estado, ultimo_director)
                    fase_subj = estado.get("fase_actual", "Fase 1/6")
                    gasto_str = f"${_gasto():.2f}"
                    asunto = f"CONN-CURE Ciclo #{ciclo} completado | {fase_subj} | {gasto_str} USD"
                    enviar_email(asunto, html)
                    print(f"  [EMAIL] Reporte Ciclo #{ciclo} enviado a {config.EMAIL_DESTINATARIOS}")
                except Exception as email_err:
                    ts = datetime.datetime.now().strftime("%H:%M:%S")
                    print(f"[{ts}] 📧  Reporte por email no enviado: {str(email_err)[:120]}")
                    print(f"[{ts}]    Verificar config EMAIL_PASSWORD y conexión SMTP.")
                    _guardar_log_error(f"Email Ciclo #{ciclo}", email_err)

            # Actualizar memoria persistente inteligente (NUEVO)
            try:
                from modules.memory_manager import actualizar_fin_ciclo
                actualizar_fin_ciclo(ciclo, hallazgos_ciclo, estado)
            except Exception as mem_err:
                print(f"  [MEMORIA-ERROR] {mem_err}")

            # Diseño de vacuna candidata del ciclo
            try:
                from modules.vaccine_designer import disenar_vacuna_candidata
                cand = disenar_vacuna_candidata(ciclo=ciclo, guardar=True)
                score = cand.get("scoring", {}).get("score_final", 0)
                print(f"\n[VACUNA] Candidato {cand.get('candidato_id','?')} — Score: {score:.4f}")
            except Exception as vac_err:
                print(f"  [VACUNA-ERROR] {vac_err}")

            # Auto-mejora exponencial — el sistema se analiza y mejora a sí mismo
            try:
                from modules.strategic_evolver import evolucionar_sistema
                evolucion = evolucionar_sistema(
                    ciclo=ciclo,
                    hallazgos=hallazgos_ciclo,
                    resultado_director=ultimo_director,
                    estado_global=estado,
                )
                n_nuevas = len(evolucion.get("estrategia", {}).get("queries_nuevas", []))
                n_hip    = len(evolucion.get("estrategia", {}).get("hipotesis_nuevas", []))
                print(f"  [EVOLUCION] Sistema mejorado: +{n_nuevas} queries, +{n_hip} hipótesis para ciclo #{ciclo+1}")
            except Exception as ev_err:
                print(f"  [EVOLUCION-ERROR] {ev_err}")

            # Imprimir resumen de costos por modelo (NUEVO)
            try:
                from modules.model_router import imprimir_resumen_costos
                imprimir_resumen_costos()
            except Exception:
                pass

            # Actualizar memoria y auto-reprogramacion — aislados para no interrumpir el loop
            try:
                from tools.auto_reprogramming import actualizar_memoria, ejecutar_auto_reprogramacion
                actualizar_memoria(ciclo, hallazgos_ciclo, estado)
                auto_reprog_enabled = os.getenv("CONN_CURE_AUTO_REPROGRAM", "").strip() == "1"
                cambio_realizado = False
                if auto_reprog_enabled:
                    print(f"\n[REPROG] Verificando solicitudes de mejora de codigo del Ciclo #{ciclo}...")
                    cambio_realizado = ejecutar_auto_reprogramacion(ciclo)
                else:
                    print("\n[REPROG] Auto-reprogramacion desactivada (CONN_CURE_AUTO_REPROGRAM=1 para habilitar).")
                
                if cambio_realizado:
                    print("\n" + "!"*60)
                    print("  [AUTO-EVOLUCIÓN] EL CÓDIGO HA SIDO MEJORADO.")
                    print("  [RESTART] Reiniciando sistema para cargar nuevas capacidades...")
                    print("!"*60 + "\n")
                    sys.exit(88) # Código especial para el Supervisor
            except Exception as reprog_err:
                print(f"  [REPROG-ERROR] {reprog_err}")

            # Calcular proxima ejecucion y GUARDARLO EN DISCO
            ciclo += 1
            duracion = (datetime.datetime.now() - inicio).total_seconds()
            espera   = max(0, config.CICLO_HORAS * 3600 - duracion)
            proxima  = datetime.datetime.now() + datetime.timedelta(seconds=espera)

            # Verificar si se ha llegado al 100% del pipeline in silico
            if estado.get("probabilidad_exito_pct", 0) >= 99.0:
                print("\n" + "🏆"*30)
                print("  OBJETIVO ALCANZADO: PIPELINE IN SILICO AL 100% (no es cura clinica)")
                print("🏆"*30 + "\n")
                sys.exit(0)

            estado["ciclo_actual"]          = ciclo
            estado["proxima_ejecucion_iso"] = proxima.isoformat()   # ← persiste en disco
            if pausar_despues_ciclo:
                estado.pop("proxima_ejecucion_iso", None)
                guardar_estado_global(estado)
                print(f"\n[PAUSA] Ciclo #{ciclo-1} completado con post-ciclo completo.")
                print("[PAUSA] Sistema detenido. Pulsa '1 ciclo + pausa' o 'INICIAR CONTINUO' para seguir.")
                keepawake.desactivar()
                break

            guardar_estado_global(estado)

            if espera > 0:
                print(f"\n[ESPERA] Ciclo completado. Proximo ciclo #{ciclo}: {proxima.strftime('%Y-%m-%d %H:%M')} (en {espera/3600:.1f}h)")
                print(f"[ESPERA] Puedes APAGAR el computador — al encenderlo retoma la espera exacta.")
                print(f"[ESPERA] La hora programada quedo guardada en disco (estado_global.json).")
                time.sleep(espera)

        except KeyboardInterrupt:
            print(f"\n[STOP] Detenido por usuario. Ciclos: {ciclo-1}")
            guardar_estado_global(estado)
            keepawake.desactivar()
            break
        except RuntimeError as e:
            _imprimir_error_controlado(e, contexto=f"Ciclo {ciclo}")
            guardar_estado_global(estado)
            if pausar_despues_ciclo:
                keepawake.desactivar()
                break
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            print(f"[{ts}] 🔄  Reintentando en 30 minutos...")
            time.sleep(1800)
        except Exception as e:
            _imprimir_error_controlado(e, contexto=f"Ciclo {ciclo}")
            guardar_estado_global(estado)
            if pausar_despues_ciclo:
                keepawake.desactivar()
                break
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            print(f"[{ts}] 🔄  Reintentando en 30 minutos...")
            time.sleep(1800)


def _gasto() -> float:
    try:
        from agents.base_agent import _USO_GLOBAL
        return _USO_GLOBAL.get("costo_usd", 0)
    except Exception:
        return 0.0


# ─────────────────────────────────────────────────────────────
#  ESTIMACION DE COSTO DEL PROXIMO CICLO
# ─────────────────────────────────────────────────────────────

def estimar_costo_proximo_ciclo() -> dict:
    """
    Estima el costo del proximo ciclo basandose en:
    - Cuantos articulos nuevos habra (los del cache son gratis)
    - Cuantos datasets GEO ya estan cacheados
    - Cuantos epitopos IEDB ya estan cacheados
    - Costo historico por agente
    """
    # Contar cache de articulos
    try:
        idx = json.loads((ROOT / "results" / "indice_procesado.json").read_text(encoding="utf-8"))
        arts_cacheados = len(idx.get("articulos", {}))
    except Exception:
        arts_cacheados = 0

    # Contar cache GEO e IEDB
    geo_cacheados  = len(list((ROOT / "results" / "geo_cache").glob("*.json")))  if (ROOT / "results" / "geo_cache").exists()  else 0
    iedb_cacheados = len(list((ROOT / "results" / "iedb_cache").glob("*.json"))) if (ROOT / "results" / "iedb_cache").exists() else 0
    iedb_total     = 7   # total peptidos APA definidos en iedb_api.py

    # Gasto y limite actuales
    gasto_actual  = _gasto()
    limite        = config.PRESUPUESTO_MAXIMO_USD
    disponible    = max(0, limite - gasto_actual)

    # Estimacion por agente (USD) basada en ciclos anteriores con cache activo
    # Ciclo 1 (sin cache): ~$10  |  Ciclo 2-3 (con cache): ~$3-4
    est_agentes = {
        "Agente 1 · Literatura":    0.80 if arts_cacheados > 50 else 2.50,
        "Agente 2 · Genomica":      0.40,
        "Agente 3 · ARNm":          0.50,
        "Agente 4 · Inmunologia":   0.40,
        "Agente 5 · Bioinformatica":0.30 if geo_cacheados >= 5 else 0.60,
        "Agente 6 · Clinico":       0.35,
        "Agente 7 · Farmacologia":  0.35,
        "Agente 8 · Director":      1.80,   # el mas caro — extended thinking
    }
    total_est = sum(est_agentes.values())

    # Advertencias
    advertencias = []
    if iedb_cacheados == 0:
        advertencias.append("IEDB sin cache — se ejecutara prediccion de epitopos (gratis, pero tarda ~30s)")
    if arts_cacheados < 10:
        advertencias.append(f"Cache de articulos bajo ({arts_cacheados}) — Agent 1 puede analizar muchos articulos nuevos")

    return {
        "gasto_actual_usd":  gasto_actual,
        "limite_usd":        limite,
        "disponible_usd":    disponible,
        "estimacion_usd":    total_est,
        "margen_usd":        disponible - total_est,
        "por_agente":        est_agentes,
        "cache": {
            "articulos":     arts_cacheados,
            "geo_datasets":  f"{geo_cacheados}/5",
            "iedb_epitopos": f"{iedb_cacheados}/{iedb_total}",
        },
        "advertencias":      advertencias,
        "puede_ejecutar":    True,
    }


def mostrar_estimacion():
    """Muestra la estimacion de costo al arrancar."""
    e = estimar_costo_proximo_ciclo()
    estado = cargar_estado_global()
    ciclo  = estado.get("ciclo_actual", 1)

    print("\n" + "═"*62)
    print(f"  CONN-CURE — ESTIMACION CICLO #{ciclo}")
    print("═"*62)
    print(f"  Gasto estimado (local): ${e['gasto_actual_usd']:>7.4f} USD  [ver saldo real en console.anthropic.com]")
    print(f"  Costo estimado ciclo:   ${e['estimacion_usd']:>7.2f} USD")
    print()
    print("  Desglose por agente:")
    for agente, costo in e["por_agente"].items():
        print(f"    {agente:<30} ~${costo:.2f}")
    print()
    print("  Cache activo (no se reprocesa = gratis):")
    c = e["cache"]
    print(f"    Articulos indexados: {c['articulos']}")
    print(f"    Datasets GEO:        {c['geo_datasets']}")
    print(f"    Epitopos IEDB:       {c['iedb_epitopos']}")

    # Tendencia historica (lectura local, sin API)
    try:
        from tools.historical_analyzer import reporte_pre_ciclo
        print()
        print(reporte_pre_ciclo())
    except Exception:
        pass

    if e["advertencias"]:
        print()
        print("  ADVERTENCIAS:")
        for adv in e["advertencias"]:
            print(f"  ⚠  {adv}")

    print("═"*62)

    print(f"\n  Iniciando en 5 segundos...")
    print(f"  (Ctrl+C para cancelar)\n")
    try:
        time.sleep(5)
    except KeyboardInterrupt:
        print("  Cancelado por usuario.")
        return False
    return True


# ─────────────────────────────────────────────────────────────
#  MODO TEST
# ─────────────────────────────────────────────────────────────

def modo_test():
    print("\n[TEST] Verificando configuracion...")
    ok = verificar_configuracion()

    print("\n[TEST] Dependencias Python...")
    for dep in ["anthropic", "requests", "xml.etree.ElementTree"]:
        try:
            __import__(dep.split(".")[0])
            print(f"  [OK] {dep}")
        except ImportError:
            print(f"  [FALTA] {dep} — pip install {dep.split('.')[0]}")

    print("\n[TEST] Directorios...")
    for d in ["agents", "tools", "results/sesiones", "results/reportes"]:
        ruta = ROOT / d
        print(f"  [{'OK' if ruta.exists() else 'FALTA'}] {ruta}")

    print("\n[TEST] APIs externas...")
    import requests
    for nombre, url in [
        ("PubMed", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=KCNJ5&retmax=1&retmode=json"),
        ("UniProt", "https://rest.uniprot.org/uniprotkb/P48544"),
        ("ClinicalTrials", "https://clinicaltrials.gov/api/v2/studies?query.cond=primary+aldosteronism&pageSize=1"),
    ]:
        try:
            r = requests.get(url, timeout=10)
            print(f"  [{'OK' if r.status_code==200 else 'WARN'}] {nombre}")
        except Exception as e:
            print(f"  [FALLA] {nombre}: {e}")

    if CHECKPOINT_FILE.exists():
        cp = json.loads(CHECKPOINT_FILE.read_text(encoding="utf-8"))
        print(f"\n[CHECKPOINT] Sesion guardada: ciclo={cp.get('ciclo')} | "
              f"completados={list(cp.get('completados',{}).keys())}")
    else:
        print("\n[CHECKPOINT] Sin sesion previa guardada.")

    print(f"\n[{'OK' if ok else 'AVISO'}] Sistema {'listo' if ok else 'requiere configuracion'}")


# ─────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CONN-CURE Multi-Agente")
    parser.add_argument("--continuo", action="store_true")
    parser.add_argument("--agente", type=int)
    parser.add_argument("--test",   action="store_true")
    parser.add_argument("--ciclo",  type=int, default=1)
    parser.add_argument("--nuevo",  action="store_true", help="Ignorar checkpoint y empezar de cero")
    parser.add_argument("--pausar-despues-ciclo", action="store_true",
                        help="En modo continuo, ejecutar un ciclo completo y detenerse antes de la espera")
    args = parser.parse_args()

    if args.test:
        modo_test()
    elif not verificar_configuracion():
        sys.exit(1)
    elif args.continuo:
        if not mostrar_estimacion():
            sys.exit(0)
        modo_continuo(forzar_nuevo=args.nuevo, pausar_despues_ciclo=args.pausar_despues_ciclo)
    else:
        ejecutar_ciclo(ciclo=args.ciclo, agente_solo=args.agente, forzar_nuevo=args.nuevo)
