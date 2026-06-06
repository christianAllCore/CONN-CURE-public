"""
CONN-CURE — API Health Checker
Verifica disponibilidad real de cada proveedor usando endpoints /models (0 tokens, 0 costo).
Actualiza results/api_status.json para el dashboard de semáforos.

Uso programático:
    from tools.api_health_checker import APIHealthChecker
    checker = APIHealthChecker()
    estado = checker.run_health_check(ciclo_actual=1)   # al inicio de cada ciclo
    checker.iniciar_monitor(intervalo_seg=120)           # hilo background continuo

Uso directo (diagnóstico):
    python tools/api_health_checker.py
"""
import json
import time
import datetime
import threading
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import config

API_STATUS_FILE = ROOT / "results" / "api_status.json"

# ── Asignación óptima de proveedor por agente (espejo de multi_ai_router.py) ─
AGENT_OPTIMAL_PROVIDER = {
    1:  "gemini",   2:  "claude",  3:  "claude",  4:  "claude",
    5:  "claude",   6:  "claude",  7:  "deepseek", 8:  "claude",
    9:  "claude",   10: "claude",  11: "claude",   12: "claude",
    13: "claude",   14: "claude",  15: "claude",
}

# ── Endpoints /models — 0 tokens, sirven para validar key + créditos ─────────
#
# Por qué /models y no el base_url:
#   - GET base_url  → HTTP 200 aunque el servicio esté caído (CDN, página web)
#   - GET /models   → requiere autenticación real → 200 = key válida + créditos
#                     401 = key inválida, 402 = sin saldo, 429 = rate limit
#
_ENDPOINTS = {
    "claude": {
        "url":    "https://api.anthropic.com/v1/models",
        "headers": lambda key: {
            "x-api-key":         key,
            "anthropic-version": "2023-06-01",
        },
    },
    "gemini": {
        # Gemini usa query param, no Authorization header
        "url":    "https://generativelanguage.googleapis.com/v1beta/models",
        "params": lambda key: {"key": key},
    },
    "deepseek": {
        "url":    "https://api.deepseek.com/v1/models",
        "headers": lambda key: {"Authorization": f"Bearer {key}"},
    },
    "openai": {
        "url":    "https://api.openai.com/v1/models",
        "headers": lambda key: {"Authorization": f"Bearer {key}"},
    },
}

# ── Palabras clave que indican falta de saldo en el cuerpo de la respuesta ───
_KEYWORDS_PAGO = (
    "insufficient", "credit balance", "billing", "payment",
    "quota_exceeded", "resource_exhausted", "balance", "no funds",
    "exceeded your", "upgrade your plan",
)

# ── Mensajes para api_status.json (mismo formato que multi_ai_router.py) ─────
_NOMBRES_DISPLAY = {
    "claude":   "Claude",
    "gemini":   "Gemini",
    "deepseek": "DeepSeek",
    "openai":   "OpenAI",
}
_ACCIONES_PAGO = {
    "claude":   "Recargar en console.anthropic.com → Billing → Add Credits",
    "deepseek": "Recargar en platform.deepseek.com → Top Up (mínimo $2 USD)",
    "gemini":   "Activar facturación en console.cloud.google.com o esperar reinicio diario",
    "openai":   "Recargar en platform.openai.com → Billing",
}


def _get_api_key(provider: str) -> Optional[str]:
    """Lee la API key del proveedor desde config.py."""
    if provider == "claude":
        key = getattr(config, "ANTHROPIC_API_KEY", "").strip()
        if not key:
            # También buscar en MULTI_AI_CONFIG si existe
            key = (getattr(config, "MULTI_AI_CONFIG", {})
                   .get("providers", {}).get("claude", {}).get("api_key", "").strip())
        return key or None

    key = (getattr(config, "MULTI_AI_CONFIG", {})
           .get("providers", {}).get(provider, {}).get("api_key", "").strip())
    return key or None


def _verificar_proveedor(provider: str) -> dict:
    """
    Hace GET al endpoint /models del proveedor.
    Retorna dict: available, status, semaforo, titulo, mensaje, accion, retry_h, latency_ms
    0 tokens consumidos — solo autenticación + lectura de lista de modelos.
    """
    try:
        import requests
    except ImportError:
        return _estado("amarillo", provider, "ERROR INSTALACIÓN",
                       "El módulo 'requests' no está instalado.", "", 0)

    key = _get_api_key(provider)
    if not key:
        return _estado("gris", provider, "NO CONFIGURADO",
                       "No hay API key configurada para este proveedor.",
                       "Opcional: agregar la key en config.py.", 0, available=False)

    ep  = _ENDPOINTS[provider]
    url = ep["url"]
    hdrs   = ep.get("headers", lambda k: {})(key)
    params = ep.get("params",  lambda k: {})(key)

    try:
        t0 = time.time()
        r  = requests.get(url, headers=hdrs, params=params, timeout=10)
        latency = round((time.time() - t0) * 1000)
        code = r.status_code
        body = r.text.lower()

        if code == 200:
            return _estado("verde", provider, "OPERATIVO",
                           "API respondiendo correctamente (verificado sin tokens).",
                           "", 0, latency_ms=latency)

        if code == 402 or any(w in body for w in _KEYWORDS_PAGO):
            return _estado("rojo", provider, "SIN CRÉDITOS / SALDO",
                           "La API rechazó la solicitud por falta de saldo.",
                           _ACCIONES_PAGO.get(provider, "Revisar billing del proveedor."),
                           0, available=False, latency_ms=latency)

        if code in (401, 403):
            return _estado("rojo", provider, "CLAVE INVÁLIDA",
                           "La API key no es válida o fue revocada.",
                           "Revisar config.py con la clave correcta.",
                           0, available=False, latency_ms=latency)

        if code == 429:
            return _estado("amarillo", provider, "RATE LIMIT",
                           "Demasiadas solicitudes por minuto.",
                           "El sistema reintentará automáticamente.",
                           0.013, latency_ms=latency)

        return _estado("amarillo", provider, f"HTTP {code}",
                       f"Respuesta inesperada del servidor (código {code}).",
                       "Revisar estado del servicio.", 1,
                       available=False, latency_ms=latency)

    except requests.Timeout:
        return _estado("amarillo", provider, "SIN CONEXIÓN",
                       "Timeout de 10s al contactar la API.",
                       "Verificar conexión a internet.", 0.5, available=False)
    except Exception as e:
        return _estado("amarillo", provider, "ERROR DE RED",
                       f"No se pudo contactar la API: {str(e)[:80]}",
                       "Verificar conexión a internet.", 0.5, available=False)


def _estado(sem, provider, subtitulo, mensaje, accion, retry_h,
            available=True, latency_ms=None) -> dict:
    p = _NOMBRES_DISPLAY.get(provider, provider.title())
    return {
        "available":  available,
        "semaforo":   sem,
        "titulo":     f"{p} · {subtitulo}",
        "mensaje":    mensaje,
        "accion":     accion,
        "retry_h":    retry_h,
        "latency_ms": latency_ms,
        "fuente":     "health-check /models (0 tokens)",
    }


def _guardar_api_status(provider: str, resultado: dict):
    """Actualiza api_status.json con el resultado (mismo formato que multi_ai_router.py)."""
    API_STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    estado = {}
    if API_STATUS_FILE.exists():
        try:
            estado = json.loads(API_STATUS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass

    now = datetime.datetime.now().isoformat()
    entrada = {k: v for k, v in resultado.items() if k != "available"}
    entrada["chequeado_en"] = now

    if resultado.get("retry_h", 0) > 0:
        retry_dt = datetime.datetime.now() + datetime.timedelta(hours=resultado["retry_h"])
        entrada["retry_sugerido"] = retry_dt.strftime("%H:%M")

    anterior = estado.get(provider, {})
    if resultado["semaforo"] == "verde":
        entrada["ultima_ok"]    = now
        entrada["ultimo_error"] = anterior.get("ultimo_error", "")
    else:
        entrada["ultima_ok"]    = anterior.get("ultima_ok", "")
        entrada["ultimo_error"] = now

    estado[provider] = entrada
    API_STATUS_FILE.write_text(
        json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# ─────────────────────────────────────────────────────────────────────────────

class APIHealthChecker:
    """
    Verifica cada proveedor y actualiza api_status.json.
    Interfaz pública para uso desde el orquestador y el monitor background.
    """

    def __init__(self):
        self._monitor_thread: Optional[threading.Thread] = None
        self._monitor_stop   = threading.Event()

    def run_health_check(self, ciclo_actual: int = 1) -> dict:
        """
        Verifica todos los proveedores. 0 tokens consumidos.
        Retorna dict compatible con MultiAIRouter(api_status=...).
        """
        resultados = {}
        for provider in ["claude", "gemini", "deepseek", "openai"]:
            r = _verificar_proveedor(provider)
            _guardar_api_status(provider, r)
            resultados[provider] = r

        self._imprimir_tabla(resultados, ciclo_actual)
        return resultados

    def iniciar_monitor(self, intervalo_seg: int = 120):
        """
        Lanza hilo background que verifica APIs cada `intervalo_seg` segundos.
        No bloquea. Llama una vez al arrancar el sistema.
        Recomendado: 120s (2 min). No consume tokens.
        """
        if self._monitor_thread and self._monitor_thread.is_alive():
            return

        self._monitor_stop.clear()

        def _loop():
            # Primera verificación inmediata al arrancar
            for provider in ["claude", "gemini", "deepseek", "openai"]:
                r = _verificar_proveedor(provider)
                _guardar_api_status(provider, r)
            while not self._monitor_stop.wait(timeout=intervalo_seg):
                for provider in ["claude", "gemini", "deepseek", "openai"]:
                    r = _verificar_proveedor(provider)
                    _guardar_api_status(provider, r)

        self._monitor_thread = threading.Thread(
            target=_loop, daemon=True, name="api-health-monitor"
        )
        self._monitor_thread.start()
        print(f"[Health Monitor] Activo — verificación cada {intervalo_seg}s (0 tokens consumidos)")

    def detener_monitor(self):
        self._monitor_stop.set()

    def _imprimir_tabla(self, resultados: dict, ciclo_actual: int):
        ICONOS = {"verde": "✓", "amarillo": "~", "rojo": "✗", "gris": "-"}
        ancho = 60
        print("\n" + "┌" + "─" * ancho + "┐")
        titulo = f"  CONN-CURE · Estado APIs · Ciclo {ciclo_actual}  (0 tokens)"
        print(f"│{titulo:<{ancho}}│")
        print("├──────────────┬───────────────────────────────────────────┤")
        print("│ Proveedor    │ Estado                                    │")
        print("├──────────────┼───────────────────────────────────────────┤")
        for provider, r in resultados.items():
            p    = _NOMBRES_DISPLAY.get(provider, provider.title()).ljust(12)
            icon = ICONOS.get(r["semaforo"], "?")
            desc = r["titulo"].replace(f"{_NOMBRES_DISPLAY.get(provider,'')} · ", "")[:40].ljust(41)
            print(f"│ {p} │ {icon} {desc}│")
        print("└──────────────┴───────────────────────────────────────────┘")

        # Estrategia de routing activa
        print(f"\n  Routing activo este ciclo:")
        grupos: dict[str, list[int]] = {}
        fallback_order = ["claude", "gemini", "openai", "deepseek"]
        for agent_id, preferred in AGENT_OPTIMAL_PROVIDER.items():
            orden  = [preferred] + [p for p in fallback_order if p != preferred]
            elegido = next((p for p in orden if resultados.get(p, {}).get("available")), "claude")
            grupos.setdefault(elegido, []).append(agent_id)
        for proveedor, agentes in sorted(grupos.items()):
            ids = ", ".join(str(a) for a in sorted(agentes))
            print(f"    Agente(s) {ids:30s} → {proveedor}")
        print()


# ── Ejecución directa (diagnóstico sin arrancar el sistema) ──────────────────
if __name__ == "__main__":
    print("=" * 62)
    print("  CONN-CURE · Verificación de APIs  (SIN consumir tokens)")
    print("=" * 62)
    checker = APIHealthChecker()
    r = checker.run_health_check(ciclo_actual=0)
    verdes    = sum(1 for v in r.values() if v["semaforo"] == "verde")
    rojos     = sum(1 for v in r.values() if v["semaforo"] == "rojo")
    amarillos = sum(1 for v in r.values() if v["semaforo"] == "amarillo")
    total     = len(r)
    print(f"Resultado: {verdes}/{total} operativos · {amarillos} degradados · {rojos} requieren acción")
    print(f"Estado guardado en: {API_STATUS_FILE}")
