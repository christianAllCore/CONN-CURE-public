"""
CONN-CURE — Multi-AI Router
Enrutamiento inteligente entre Claude, Gemini, GPT-o3 y DeepSeek.
Selecciona el modelo óptimo por agente y cae en cascada si no está disponible.
"""
import json
import time
import datetime
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import config

# ── Precios por proveedor (USD / 1M tokens) ─────────────────────────────────
_PRECIOS: dict[str, tuple[float, float]] = {
    "claude-opus-4-7":              (15.0, 75.0),
    "claude-sonnet-4-6":            (3.0,  15.0),
    "claude-haiku-4-5-20251001":    (0.80,  4.0),
    "gemini-2.5-pro":               (1.25, 10.0),
    "gemini-2.0-flash":             (0.10,  0.40),
    "o3":                           (10.0, 40.0),
    "gpt-4o":                       (2.50, 10.0),
    "deepseek-r1":                  (0.55,  2.19),
    "deepseek-chat":                (0.27,  1.10),
}

# ── Proveedor óptimo por agente ──────────────────────────────────────────────
AGENT_OPTIMAL_PROVIDER = {
    # GEMINI gratis: SOLO Agente 1 (literatura pública — PubMed, bioRxiv).
    # Google tier gratuito puede usar datos para entrenar. No enviar contenido propietario.
    1:  "gemini",   # Literatura y Auditoría de Seguridad (Inquisidor B)
    # CLAUDE: todo lo que genera IP o contiene síntesis interna del proyecto.
    # Anthropic NO entrena modelos con datos enviados por API.
    2:  "claude",   # Genómica — análisis de mutaciones propietario
    3:  "claude",   # ARNm — diseño de vacuna propietario
    4:  "claude",   # Inmunología — epítopos candidatos propietarios
    5:  "claude",   # Bioinformática — docking y análisis propietario
    6:  "claude",   # Clínico — estrategia regulatoria propietaria
    7:  "deepseek", # Farmacología y Auditoría Técnica (Inquisidor C)
    8:  "claude",   # Director — BLUEPRINT, síntesis crítica → siempre Claude
    9:  "claude",   # GEO Datasets — análisis de expresión propietario
    10: "claude",   # Evolución — estrategia interna propietaria
    11: "claude",   # Seguridad Red Teamer — veto cortisol, datos propietarios
    12: "claude",   # Farmacocinética PBPK — modelo LNP propietario
    13: "claude",   # QM/MM selectividad — cálculos propietarios
    14: "claude",   # TCR Repertoire — análisis inmune propietario
    15: "claude",   # Lab Virtual — docking + MD + blueprint propietario
}

# ── Orden global de fallback ─────────────────────────────────────────────────
# DeepSeek incluido como último recurso para crítica técnica (no datos propietarios sensibles)
FALLBACK_ORDER = ["claude", "gemini", "openai", "deepseek"]

# ── Archivo de log de routing ────────────────────────────────────────────────
ROUTING_LOG  = ROOT / "results" / "routing_log.json"
API_STATUS_FILE = ROOT / "results" / "api_status.json"

# ── Mensajes amigables por tipo de error ─────────────────────────────────────
_ERROR_GUIDE = {
    "claude": {
        "payment": {
            "semaforo": "rojo",
            "titulo":   "Claude · SIN CRÉDITOS",
            "mensaje":  "La API de Anthropic está suspendida por saldo insuficiente.",
            "accion":   "Recargar en console.anthropic.com → Billing → Add Credits",
            "retry_h":  0,   # requiere acción manual inmediata
        },
        "quota": {
            "semaforo": "amarillo",
            "titulo":   "Claude · LÍMITE DE TOKENS",
            "mensaje":  "Límite de tokens por minuto alcanzado (sobrecarga temporal).",
            "accion":   "El sistema reintentará automáticamente en 2 minutos.",
            "retry_h":  0.033,
        },
        "network": {
            "semaforo": "amarillo",
            "titulo":   "Claude · ERROR DE RED",
            "mensaje":  "No se pudo contactar a la API de Anthropic.",
            "accion":   "Verificar conexión a internet. Sistema reintentará.",
            "retry_h":  0.1,
        },
    },
    "gemini": {
        "payment": {
            "semaforo": "rojo",
            "titulo":   "Gemini · CUOTA DIARIA AGOTADA",
            "mensaje":  "Se alcanzó el límite gratuito diario de Google Gemini.",
            "accion":   "Reintentar mañana o activar facturación en console.cloud.google.com",
            "retry_h":  24,
        },
        "quota": {
            "semaforo": "amarillo",
            "titulo":   "Gemini · RATE LIMIT",
            "mensaje":  "Demasiadas solicitudes por minuto a Gemini.",
            "accion":   "Sistema esperará 45s y reintentará automáticamente.",
            "retry_h":  0.013,
        },
        "network": {
            "semaforo": "amarillo",
            "titulo":   "Gemini · ERROR DE RED",
            "mensaje":  "No se pudo contactar a la API de Google.",
            "accion":   "Verificar conexión. Sistema reintentará en el próximo ciclo.",
            "retry_h":  1,
        },
    },
    "deepseek": {
        "payment": {
            "semaforo": "rojo",
            "titulo":   "DeepSeek · SIN SALDO",
            "mensaje":  "La cuenta de DeepSeek no tiene saldo suficiente.",
            "accion":   "Recargar en platform.deepseek.com → Top Up. Mínimo $2 USD.",
            "retry_h":  0,
        },
        "quota": {
            "semaforo": "amarillo",
            "titulo":   "DeepSeek · RATE LIMIT",
            "mensaje":  "Límite de solicitudes alcanzado en DeepSeek.",
            "accion":   "Sistema reintentará en 2 horas.",
            "retry_h":  2,
        },
        "network": {
            "semaforo": "amarillo",
            "titulo":   "DeepSeek · ERROR DE RED",
            "mensaje":  "No se pudo contactar a la API de DeepSeek.",
            "accion":   "Sistema reintentará automáticamente.",
            "retry_h":  1,
        },
    },
    "openai": {
        "payment": {
            "semaforo": "rojo",
            "titulo":   "OpenAI · SIN CRÉDITOS",
            "mensaje":  "La cuenta de OpenAI no tiene créditos.",
            "accion":   "Recargar en platform.openai.com → Billing",
            "retry_h":  0,
        },
        "quota": {
            "semaforo": "amarillo",
            "titulo":   "OpenAI · RATE LIMIT",
            "mensaje":  "Límite de solicitudes OpenAI alcanzado.",
            "accion":   "Sistema reintentará en 1 hora.",
            "retry_h":  1,
        },
    },
}


def _clasificar_error(error: Exception, provider: str) -> str:
    """Clasifica el tipo de error: 'payment', 'quota' o 'network'."""
    msg = str(error).lower()
    code = getattr(error, "status_code", 0)

    # Errores de pago / crédito
    if any(k in msg for k in ("credit balance is too low", "insufficient balance",
                               "insufficient_quota", "billing", "payment",
                               "quota_exceeded", "402")):
        return "payment"
    if code == 402:
        return "payment"

    # Rate limit / cuota temporal
    if any(k in msg for k in ("rate limit", "429", "too many requests",
                               "quota", "resource_exhausted", "529", "overloaded")):
        return "quota"
    if code in (429, 529):
        return "quota"

    # Red / servicio caído
    return "network"


def _actualizar_api_status(provider: str, tipo_error: str, ok: bool = False):
    """
    Escribe el estado de cada API en api_status.json para el dashboard.
    ok=True resetea el semáforo a verde.
    """
    API_STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    estado = {}
    if API_STATUS_FILE.exists():
        try:
            estado = json.loads(API_STATUS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass

    now = datetime.datetime.now().isoformat()

    if ok:
        estado[provider] = {
            "semaforo": "verde",
            "titulo":   f"{provider.title()} · OPERATIVO",
            "mensaje":  "API respondiendo correctamente.",
            "accion":   "",
            "retry_h":  0,
            "ultima_ok": now,
            "ultimo_error": estado.get(provider, {}).get("ultimo_error", ""),
        }
    else:
        guia = _ERROR_GUIDE.get(provider, {}).get(tipo_error, {
            "semaforo": "amarillo",
            "titulo":   f"{provider.title()} · ERROR",
            "mensaje":  "Error desconocido en la API.",
            "accion":   "Revisar logs para más detalles.",
            "retry_h":  1,
        })
        retry_ts = ""
        if guia["retry_h"] > 0:
            retry_dt = datetime.datetime.now() + datetime.timedelta(hours=guia["retry_h"])
            retry_ts = retry_dt.strftime("%H:%M")

        estado[provider] = {
            **guia,
            "ultimo_error": now,
            "ultima_ok":    estado.get(provider, {}).get("ultima_ok", ""),
            "retry_sugerido": retry_ts,
        }

    API_STATUS_FILE.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


def _cargar_routing_log() -> list:
    if ROUTING_LOG.exists():
        try:
            return json.loads(ROUTING_LOG.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _guardar_routing_log(log: list):
    ROUTING_LOG.parent.mkdir(parents=True, exist_ok=True)
    ROUTING_LOG.write_text(json.dumps(log[-500:], ensure_ascii=False, indent=2), encoding="utf-8")


class MultiAIRouter:
    """
    Enrutador multi-proveedor para CONN-CURE.
    Selecciona el modelo óptimo por agente y cae en cascada automáticamente.
    Es ADITIVO: si solo hay key de Anthropic, funciona igual que antes.
    """

    def __init__(self, api_status: Optional[dict] = None):
        cfg = getattr(config, "MULTI_AI_CONFIG", {})
        self._providers_cfg = cfg.get("providers", {})
        self._cache_min = cfg.get("availability_cache_minutes", 10)
        self._availability_cache: dict[str, tuple[bool, float]] = {}
        # Inyectar estado pre-verificado desde APIHealthChecker si se pasa
        if api_status:
            for provider, status in api_status.items():
                self._availability_cache[provider] = (
                    status.get("available", False),
                    time.time() + self._cache_min * 60,
                )
        self._routing_log = _cargar_routing_log()
        self._clients: dict[str, object] = {}
        # Tokens reales de la última llamada — se sobreescribe en cada _call_*
        # Permite que _registrar_costo use datos reales en vez de estimación por chars
        self._last_usage: dict = {}

    # ─────────────────────────────────────────────────────────────────────────
    #  Verificación de disponibilidad
    # ─────────────────────────────────────────────────────────────────────────

    def check_api_available(self, provider: str) -> bool:
        """
        Verifica si un proveedor tiene key configurada, conectividad y créditos.
        Cachea el resultado por `_cache_min` minutos.
        """
        now = time.time()
        if provider in self._availability_cache:
            available, expires = self._availability_cache[provider]
            if now < expires:
                return available

        result = self._do_check(provider)
        self._availability_cache[provider] = (result, now + self._cache_min * 60)
        return result

    def _do_check(self, provider: str) -> bool:
        pcfg = self._providers_cfg.get(provider, {})
        # Priorizar la key del proveedor, si no, buscar en la config global (para Claude)
        api_key = pcfg.get("api_key", "").strip()

        if provider == "claude":
            api_key = api_key or getattr(config, "ANTHROPIC_API_KEY", "")
            
        if not api_key or "sk-ant-api" not in api_key:
            return False

        # Claude: siempre disponible si hay key (always_fallback)
        if provider == "claude" and pcfg.get("always_fallback", True):
            return True

        # Para otros: intentar ping ligero
        try:
            import requests
            base_url = pcfg.get("base_url", "")
            if not base_url:
                return False
            r = requests.get(base_url, timeout=5)
            # Cualquier respuesta HTTP (incluso 401/403) indica que el endpoint existe
            return r.status_code < 500
        except Exception:
            return False

    # ─────────────────────────────────────────────────────────────────────────
    #  Selección de modelo
    # ─────────────────────────────────────────────────────────────────────────

    def get_best_model_for_agent(self, agent_id: int, task_type: str = "SINTESIS_MODERADA") -> dict:
        """
        Retorna el mejor modelo disponible para el agente dado.
        Respeta la asignación óptima y cae en cascada si el proveedor no está disponible.
        """
        preferred = AGENT_OPTIMAL_PROVIDER.get(agent_id, "claude")
        ordered = [preferred] + [p for p in FALLBACK_ORDER if p != preferred]

        for provider in ordered:
            if self.check_api_available(provider):
                model_info = self._build_model_info(provider, agent_id, task_type)
                fallback_used = provider != preferred
                reason = (
                    f"Proveedor óptimo para agente {agent_id}"
                    if not fallback_used
                    else f"Fallback: {preferred} no disponible → usando {provider}"
                )
                self._log_routing(agent_id, preferred, provider, reason)
                model_info["fallback_used"] = fallback_used
                model_info["reason"] = reason
                return model_info

        # Último recurso: Claude Haiku (si hay key Anthropic siempre disponible)
        self._log_routing(agent_id, preferred, "claude_haiku", "Todos los proveedores no disponibles")
        return {
            "provider": "claude",
            "model": "claude-haiku-4-5-20251001",
            "client": self._get_claude_client(),
            "fallback_used": True,
            "reason": "Fallback mínimo — todos los proveedores no disponibles",
        }

    def _build_model_info(self, provider: str, agent_id: int, task_type: str) -> dict:
        pcfg = self._providers_cfg.get(provider, {})
        models = pcfg.get("models", {})

        if provider == "claude":
            # Elegir modelo Claude según task_type
            if task_type in ("RAZONAMIENTO_PROFUNDO", "DIRECTOR"):
                model = models.get("primary", "claude-opus-4-20250514")
            elif task_type in ("ANALISIS_RAPIDO",):
                model = models.get("fallback", "claude-haiku-4-5-20251001")
            else:
                model = models.get("secondary", "claude-sonnet-4-20250514")
            return {"provider": "claude", "model": model, "client": self._get_claude_client()}

        elif provider == "gemini":
            model = models.get("primary", "gemini-2.5-pro")
            return {"provider": "gemini", "model": model, "client": self._get_gemini_client(provider)}

        elif provider == "openai":
            model = models.get("primary", "o3")
            return {"provider": "openai", "model": model, "client": self._get_openai_client(provider)}

        elif provider == "deepseek":
            model = models.get("primary", "deepseek-chat")
            return {"provider": "deepseek", "model": model, "client": self._get_openai_client(provider)}

        return {"provider": "claude", "model": "claude-opus-4-20250514", "client": self._get_claude_client()}

    # ─────────────────────────────────────────────────────────────────────────
    #  Clientes por proveedor (lazy init, singleton por sesión)
    # ─────────────────────────────────────────────────────────────────────────

    def _get_claude_client(self):
        if "claude" not in self._clients:
            import anthropic
            api_key = self._providers_cfg.get("claude", {}).get("api_key", "") or \
                      getattr(config, "ANTHROPIC_API_KEY", "")
            self._clients["claude"] = anthropic.Anthropic(api_key=api_key)
        return self._clients["claude"]

    def _get_gemini_client(self, provider: str = "gemini"):
        if "gemini" not in self._clients:
            try:
                from google import genai
                api_key = self._providers_cfg.get(provider, {}).get("api_key", "")
                client = genai.Client(api_key=api_key)
                self._clients["gemini"] = client
            except ImportError:
                return None
        return self._clients.get("gemini")

    def _get_openai_client(self, provider: str):
        if provider not in self._clients:
            try:
                from openai import OpenAI
                pcfg = self._providers_cfg.get(provider, {})
                api_key = pcfg.get("api_key", "")
                base_url = pcfg.get("base_url", "https://api.openai.com/v1")
                self._clients[provider] = OpenAI(api_key=api_key, base_url=base_url)
            except ImportError:
                return None
        return self._clients.get(provider)

    # ─────────────────────────────────────────────────────────────────────────
    #  Método think() unificado
    # ─────────────────────────────────────────────────────────────────────────

    def think(self, agent_id: int, prompt: str, system_prompt: str = "",
              task_type: str = "SINTESIS_MODERADA", max_tokens: int = 4000,
              usar_thinking: bool = True) -> str:
        """
        Llamada unificada. Selecciona proveedor óptimo, normaliza la API,
        maneja errores 429/529 con backoff y cae al siguiente proveedor si falla.
        """
        model_info = self.get_best_model_for_agent(agent_id, task_type)
        provider = model_info["provider"]
        model = model_info["model"]
        client = model_info["client"]

        # Intentar con el proveedor elegido; si falla, recorrer fallbacks
        ordered_providers = [provider] + [p for p in FALLBACK_ORDER if p != provider]

        for current_provider in ordered_providers:
            if not self.check_api_available(current_provider):
                continue
            info = self._build_model_info(current_provider, agent_id, task_type)
            info["fallback_used"] = current_provider != provider
            try:
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                prefix = "⚔️ [INQUISIDOR]" if agent_id == 10 else "[ROUTER]"
                print(f"[{ts}]{prefix} Consultando a {current_provider} ({info['model']})...")
                texto = self._call_provider(
                    provider=current_provider,
                    client=info["client"],
                    model=info["model"],
                    prompt=prompt,
                    system_prompt=system_prompt,
                    max_tokens=max_tokens,
                    usar_thinking=usar_thinking,
                )
                self._registrar_costo(current_provider, info["model"], texto)
                _actualizar_api_status(current_provider, "", ok=True)
                return texto
            except Exception as e:
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                tipo = _clasificar_error(e, current_provider)
                _actualizar_api_status(current_provider, tipo, ok=False)
                guia = _ERROR_GUIDE.get(current_provider, {}).get(tipo, {})

                # Mensaje controlado — sin traceback crudo
                titulo  = guia.get("titulo",  f"{current_provider.upper()} · ERROR")
                accion  = guia.get("accion",  "Revisar conexión.")
                retry_h = guia.get("retry_h", 1)
                retry_msg = f"Reintentar sugerido: {retry_h*60:.0f} min" if 0 < retry_h < 1 \
                            else (f"Reintentar sugerido: {retry_h:.0f}h" if retry_h >= 1 else "Acción manual requerida")

                print(f"[{ts}] ⚠️  {titulo}")
                print(f"[{ts}]    {guia.get('mensaje', str(e)[:120])}")
                print(f"[{ts}]    → {accion}")
                if retry_h == 0:
                    print(f"[{ts}]    ⛔ Acción manual requerida — ver semáforo en dashboard")
                else:
                    print(f"[{ts}]    🕐 {retry_msg}")
                print(f"[{ts}]    Probando siguiente proveedor disponible...")

                # Invalidar cache: si es pago, bloquear por 6h; si es cuota, por retry_h
                block_s = 21600 if tipo == "payment" else max(300, int(retry_h * 3600))
                self._availability_cache[current_provider] = (False, time.time() + block_s)
                continue

        raise RuntimeError(f"[MultiAIRouter] Todos los proveedores fallaron para agente {agent_id}")

    def _call_provider(self, provider: str, client, model: str,
                       prompt: str, system_prompt: str,
                       max_tokens: int, usar_thinking: bool) -> str:
        """Despacha la llamada al proveedor correcto y retorna texto plano."""
        if provider == "claude":
            return self._call_claude(client, model, prompt, system_prompt, max_tokens, usar_thinking)
        elif provider == "gemini":
            return self._call_gemini(client, model, prompt, system_prompt, max_tokens)
        elif provider in ("openai", "deepseek"):
            return self._call_openai_compat(client, model, prompt, system_prompt, max_tokens)
        raise ValueError(f"Proveedor desconocido: {provider}")

    def _call_claude(self, client, model: str, prompt: str, system_prompt: str,
                     max_tokens: int, usar_thinking: bool) -> str:
        MODELOS_THINKING = {"claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5-20251001"}
        kwargs = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            kwargs["system"] = system_prompt
        if usar_thinking and model in MODELOS_THINKING:
            budget = getattr(config, "CLAUDE_THINKING_BUDGET", 10000)
            kwargs["thinking"] = {"type": "enabled", "budget_tokens": budget}
            # max_tokens must exceed budget_tokens
            if kwargs["max_tokens"] <= budget:
                kwargs["max_tokens"] = budget + 4000

        for intento in range(1, 6):
            try:
                respuesta = client.messages.create(**kwargs)
                # Capturar tokens reales de la respuesta (más precisos que estimación por chars)
                if hasattr(respuesta, "usage"):
                    self._last_usage = {
                        "input":  getattr(respuesta.usage, "input_tokens", 0),
                        "output": getattr(respuesta.usage, "output_tokens", 0),
                        "cache_read":   getattr(respuesta.usage, "cache_read_input_tokens", 0),
                        "cache_create": getattr(respuesta.usage, "cache_creation_input_tokens", 0),
                    }
                texto = ""
                for bloque in respuesta.content:
                    if bloque.type == "text":
                        texto += bloque.text
                return texto
            except Exception as e:
                codigo = getattr(e, "status_code", 0)
                if codigo in (429, 529) and intento < 5:
                    espera = min(120, 15 * intento)
                    print(f"  [Claude] {codigo} — reintentando en {espera}s ({intento}/5)...")
                    time.sleep(espera)
                else:
                    raise

    def _call_gemini(self, client, model: str, prompt: str,
                     system_prompt: str, max_tokens: int) -> str:
        if client is None:
            raise RuntimeError("Cliente Gemini no inicializado (google-genai no instalado?)")
        try:
            from google.genai import types as _genai_types
        except ImportError:
            raise RuntimeError("Instalar: pip install google-genai")

        cfg_kwargs = {"max_output_tokens": max_tokens, "temperature": 0.3}
        if system_prompt:
            cfg_kwargs["system_instruction"] = system_prompt
        gen_config = _genai_types.GenerateContentConfig(**cfg_kwargs)

        # Fallback intra-proveedor: si 2.5 Pro agota cuota → probar 2.0 Flash
        GEMINI_FALLBACK_MODEL = "gemini-2.0-flash"
        modelos_a_probar = [model]
        if model != GEMINI_FALLBACK_MODEL:
            modelos_a_probar.append(GEMINI_FALLBACK_MODEL)

        for modelo_actual in modelos_a_probar:
            for intento in range(1, 3):   # solo 2 reintentos por modelo (no desperdiciar tiempo)
                try:
                    response = client.models.generate_content(
                        model=modelo_actual,
                        config=gen_config,
                        contents=prompt,
                    )
                    if modelo_actual != model:
                        print(f"  [Gemini] Usando {modelo_actual} (fallback de {model})")
                    return response.text or ""
                except Exception as e:
                    msg = str(e).lower()
                    es_quota = "quota" in msg or "429" in msg or "resource_exhausted" in msg
                    if es_quota and intento == 1:
                        espera = 45
                        print(f"  [Gemini-{modelo_actual}] Quota — reintentando en {espera}s...")
                        time.sleep(espera)
                    elif es_quota:
                        # Cuota agotada incluso tras espera → probar siguiente modelo
                        print(f"  [Gemini-{modelo_actual}] Cuota agotada — probando modelo alternativo")
                        break   # salir del loop de reintentos, ir al siguiente modelo
                    else:
                        raise   # Error no relacionado con cuota → propagar

        # Si todos los modelos Gemini fallaron por cuota
        raise RuntimeError(f"Gemini cuota agotada para {model} y {GEMINI_FALLBACK_MODEL}")

    def _call_openai_compat(self, client, model: str, prompt: str,
                             system_prompt: str, max_tokens: int) -> str:
        if client is None:
            raise RuntimeError("Cliente OpenAI/DeepSeek no inicializado (openai no instalado?)")
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        kwargs = {"model": model, "messages": messages, "max_completion_tokens": max_tokens}

        for intento in range(1, 4):
            try:
                response = client.chat.completions.create(**kwargs)
                return response.choices[0].message.content or ""
            except Exception as e:
                msg = str(e).lower()
                if ("429" in msg or "rate" in msg) and intento < 3:
                    espera = 30 * intento
                    print(f"  [OpenAI/DeepSeek] 429 — reintentando en {espera}s ({intento}/3)...")
                    time.sleep(espera)
                else:
                    raise

    # ─────────────────────────────────────────────────────────────────────────
    #  Tracking de costos multi-proveedor
    # ─────────────────────────────────────────────────────────────────────────

    def _registrar_costo(self, provider: str, model: str, texto: str):
        """
        Registra tokens y costo en gasto_acumulado.json.
        Usa tokens REALES de la API cuando están disponibles (self._last_usage).
        Fallback: estimación por caracteres (1 token ≈ 4 chars).
        """
        precio_inp, precio_out = _PRECIOS.get(model, (5.0, 20.0))

        uso = self._last_usage
        if uso.get("input") or uso.get("output"):
            # Tokens reales de la respuesta API — exactos
            inp_tokens = uso.get("input", 0)
            out_tokens = uso.get("output", 0)
            costo = (inp_tokens * precio_inp + out_tokens * precio_out) / 1_000_000
            fuente_tokens = "real"
        else:
            # Estimación si no hay datos de API (Gemini, DeepSeek, OpenAI)
            inp_tokens = max(1, len(texto) // 4)
            out_tokens = max(1, len(texto) // 4)
            costo = (out_tokens * precio_out) / 1_000_000
            fuente_tokens = "estimado"

        self._last_usage = {}  # resetear para próxima llamada

        gasto_file = ROOT / "results" / "gasto_acumulado.json"
        try:
            gasto = json.loads(gasto_file.read_text(encoding="utf-8")) if gasto_file.exists() else {}
        except Exception:
            gasto = {}

        gasto.setdefault("costo_usd", 0.0)
        gasto.setdefault("llamadas", 0)
        gasto.setdefault("tokens_entrada", 0)
        gasto.setdefault("tokens_salida", 0)
        gasto.setdefault("por_proveedor", {})
        gasto.setdefault("ultima_actualizacion", "")

        gasto["costo_usd"]       = round(gasto["costo_usd"] + costo, 6)
        gasto["llamadas"]        += 1
        gasto["tokens_entrada"]  += inp_tokens
        gasto["tokens_salida"]   += out_tokens
        gasto["ultima_actualizacion"] = datetime.datetime.now().isoformat()

        # Saldo restante estimado basado en PRESUPUESTO_MAXIMO_USD de config
        presupuesto = getattr(config, "PRESUPUESTO_MAXIMO_USD", 0.0)
        if presupuesto > 0:
            gasto["presupuesto_usd"]  = presupuesto
            gasto["restante_est_usd"] = round(max(0.0, presupuesto - gasto["costo_usd"]), 4)
            gasto["pct_usado"]        = round((gasto["costo_usd"] / presupuesto) * 100, 1)

        p = gasto["por_proveedor"].setdefault(provider, {
            "llamadas": 0, "costo_usd": 0.0,
            "tokens_entrada": 0, "tokens_salida": 0,
        })
        p["llamadas"]       += 1
        p["costo_usd"]       = round(p.get("costo_usd", 0.0) + costo, 6)
        p["tokens_entrada"]  = p.get("tokens_entrada", 0) + inp_tokens
        p["tokens_salida"]   = p.get("tokens_salida",  0) + out_tokens
        p["fuente_tokens"]   = fuente_tokens

        gasto_file.parent.mkdir(parents=True, exist_ok=True)
        gasto_file.write_text(json.dumps(gasto, ensure_ascii=False, indent=2), encoding="utf-8")

    # ─────────────────────────────────────────────────────────────────────────
    #  Logging de routing
    # ─────────────────────────────────────────────────────────────────────────

    def _log_routing(self, agent_id: int, solicitado: str, usado: str, razon: str):
        entrada = {
            "timestamp": datetime.datetime.now().isoformat(),
            "agent_id": agent_id,
            "solicitado": solicitado,
            "usado": usado,
            "razon": razon,
        }
        self._routing_log.append(entrada)
        _guardar_routing_log(self._routing_log)

    def resumen_routing(self) -> str:
        """Imprime un resumen de qué proveedor usó cada agente."""
        if not self._routing_log:
            return "Sin registros de routing aún."
        conteo: dict[str, dict[str, int]] = {}
        for r in self._routing_log[-50:]:
            agente = f"Agente {r['agent_id']}"
            proveedor = r["usado"]
            conteo.setdefault(agente, {})
            conteo[agente][proveedor] = conteo[agente].get(proveedor, 0) + 1
        lineas = ["[MultiAIRouter] Resumen de uso por agente:"]
        for agente, proveedores in sorted(conteo.items()):
            detalle = ", ".join(f"{p}={n}" for p, n in proveedores.items())
            lineas.append(f"  {agente}: {detalle}")
        return "\n".join(lineas)
