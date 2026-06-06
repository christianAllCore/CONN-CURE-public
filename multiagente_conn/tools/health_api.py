"""
CONN-CURE — Health Check API Server
Servidor HTTP mínimo (sin Flask) en puerto 5050.
El botón "Verificar Dependencias" del dashboard hace GET /check y obtiene estado unificado.

Corre en hilo daemon → no bloquea el sistema. Puede consultarse mientras se procesa.
Inicia con: iniciar_servidor()
"""
import json
import time
import threading
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import config

PUERTO = 5050

# ── Endpoints de IA — autenticados, detectan saldo ───────────────────────────
_AI_ENDPOINTS = {
    "claude": {
        "nombre":    "Claude (Anthropic)",
        "url":       "https://api.anthropic.com/v1/models",
        "headers":   lambda k: {"x-api-key": k, "anthropic-version": "2023-06-01"},
        "key_fn":    lambda: (getattr(config, "ANTHROPIC_API_KEY", "") or
                              getattr(config, "MULTI_AI_CONFIG", {})
                              .get("providers", {}).get("claude", {}).get("api_key", "")),
        "balance_fn": None,   # Anthropic no expone saldo vía API
    },
    "gemini": {
        "nombre":   "Gemini (Google)",
        "url":      "https://generativelanguage.googleapis.com/v1beta/models",
        "params":   lambda k: {"key": k},
        "key_fn":   lambda: (getattr(config, "MULTI_AI_CONFIG", {})
                             .get("providers", {}).get("gemini", {}).get("api_key", "")),
        "balance_fn": None,   # Google no expone saldo vía API (solo consola)
    },
    "deepseek": {
        "nombre":    "DeepSeek",
        "url":       "https://api.deepseek.com/v1/models",
        "headers":   lambda k: {"Authorization": f"Bearer {k}"},
        "key_fn":    lambda: (getattr(config, "MULTI_AI_CONFIG", {})
                              .get("providers", {}).get("deepseek", {}).get("api_key", "")),
        # DeepSeek SÍ expone saldo — sin consumir tokens
        "balance_url": "https://api.deepseek.com/user/balance",
        "balance_fn":  lambda k: _deepseek_balance(k),
    },
    "openai": {
        "nombre":   "OpenAI",
        "url":      "https://api.openai.com/v1/models",
        "headers":  lambda k: {"Authorization": f"Bearer {k}"},
        "key_fn":   lambda: (getattr(config, "MULTI_AI_CONFIG", {})
                             .get("providers", {}).get("openai", {}).get("api_key", "")),
        "balance_fn": None,
    },
}

# ── Endpoints de investigación — públicos, sin auth ──────────────────────────
_RESEARCH_ENDPOINTS = [
    {
        "id":      "iedb_nextgen",
        "nombre":  "IEDB NextGen (NetMHCpan)",
        "url":     "https://api-nextgen-tools.iedb.org/api/v1/",
        "uso":     "Predicción de epítopos MHC-I (CD8+)",
        "timeout": 12,
    },
    {
        "id":      "iedb_cluster",
        "nombre":  "IEDB Cluster Legacy",
        "url":     "https://tools-cluster-interface.iedb.org/tools_api/mhci/",
        "uso":     "Respaldo de predicción MHC-I",
        "timeout": 12,
    },
    {
        "id":      "ncbi_blast",
        "nombre":  "NCBI BLAST",
        "url":     "https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi",
        "uso":     "Homología de péptidos (seguridad)",
        "timeout": 15,
    },
    {
        "id":      "ebi_blast",
        "nombre":  "EBI BLAST (respaldo)",
        "url":     "https://www.ebi.ac.uk/Tools/services/rest/ncbiblast/",
        "uso":     "Respaldo EBI si NCBI falla",
        "timeout": 12,
    },
    {
        "id":      "pubmed",
        "nombre":  "PubMed / NCBI E-utils",
        "url":     "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi",
        "uso":     "Literatura científica (Agente 1)",
        "timeout": 10,
    },
    {
        "id":      "uniprot",
        "nombre":  "UniProt REST",
        "url":     "https://rest.uniprot.org/uniprotkb/search?query=CYP11B2&format=json&size=1",
        "uso":     "Proteínas y variantes genómicas",
        "timeout": 10,
    },
]

# ── Palabras clave de error ───────────────────────────────────────────────────
_KW_PAGO  = ("insufficient", "credit balance", "billing", "payment",
              "quota_exceeded", "resource_exhausted", "balance", "no funds",
              "exceeded your", "upgrade your plan", "payment_required")
_KW_LIMIT = ("rate limit", "too many requests", "quota", "resource_exhausted",
              "ratelimit", "throttl", "overloaded", "529")


def _get_key(provider: str) -> str:
    fn = _AI_ENDPOINTS[provider]["key_fn"]
    return (fn() or "").strip()


def _deepseek_balance(key: str) -> Optional[dict]:
    """Consulta el saldo real de DeepSeek (0 tokens consumidos)."""
    try:
        import requests as req
        r = req.get(
            "https://api.deepseek.com/user/balance",
            headers={"Authorization": f"Bearer {key}"},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json()
            infos = data.get("balance_infos", [])
            usd = next((b for b in infos if b.get("currency") == "USD"), None)
            if usd:
                total = float(usd.get("total_balance", 0))
                gratis = float(usd.get("granted_balance", 0))
                pagado = float(usd.get("topped_up_balance", 0))
                return {
                    "total_usd":  total,
                    "gratis_usd": gratis,
                    "pagado_usd": pagado,
                    "disponible": data.get("is_available", total > 0),
                }
    except Exception:
        pass
    return None


def _clasificar_fallo(code: int, body: str) -> str:
    """Devuelve el tipo de fallo para mostrar en dashboard."""
    if code == 402 or any(w in body for w in _KW_PAGO):
        return "pago"
    if code in (429, 529) or any(w in body for w in _KW_LIMIT):
        return "limite_gratuito"
    if code in (401, 403):
        return "clave_invalida"
    if code == 200:
        return "ok"
    return "red"


def _texto_fallo(tipo: str, provider: str) -> tuple[str, str, str]:
    """(semaforo, titulo_corto, mensaje_accion)"""
    _ACCIONES = {
        "claude":   "Recargar en console.anthropic.com → Billing → Add Credits",
        "gemini":   "Activar facturación en console.cloud.google.com o esperar reset diario (medianoche PT)",
        "deepseek": "Recargar en platform.deepseek.com → Top Up (mínimo $2 USD)",
        "openai":   "Recargar en platform.openai.com → Billing",
    }
    if tipo == "ok":
        return "verde", "Operativo", ""
    if tipo == "pago":
        return "rojo", "Sin créditos — falta dinero", _ACCIONES.get(provider, "Revisar billing del proveedor")
    if tipo == "limite_gratuito":
        horas = {"gemini": "~24h (reset medianoche)", "deepseek": "~1h", "claude": "~2min", "openai": "~1h"}
        return "amarillo", "Límite gratuito / rate limit", f"Esperar {horas.get(provider,'un momento')} y reintentar. NO es falta de dinero."
    if tipo == "clave_invalida":
        return "rojo", "Clave inválida o revocada", "Revisar la API key en config.py"
    if tipo == "red":
        return "amarillo", "Sin conexión", "Verificar internet. El sistema reintentará."
    if tipo == "no_configurado":
        return "gris", "No configurado", "Opcional: agregar key en config.py"
    return "gris", "Desconocido", ""


# ── Verificadores ─────────────────────────────────────────────────────────────

def _chequear_ai(provider: str) -> dict:
    import requests as req

    cfg = _AI_ENDPOINTS[provider]
    key = _get_key(provider)

    if not key:
        sem, tit, accion = _texto_fallo("no_configurado", provider)
        return {
            "id": provider, "nombre": cfg["nombre"], "tipo": "ai",
            "semaforo": sem, "titulo": tit, "accion": accion,
            "latencia_ms": None, "tipo_fallo": "no_configurado", "balance": None,
        }

    url    = cfg["url"]
    hdrs   = cfg.get("headers", lambda k: {})(key)
    params = cfg.get("params",  lambda k: {})(key)

    balance_info = None
    balance_txt  = ""

    # Consultar saldo si el proveedor lo expone (ej: DeepSeek)
    balance_fn = cfg.get("balance_fn")
    if balance_fn:
        balance_info = balance_fn(key)
        if balance_info:
            total = balance_info.get("total_usd", 0)
            gratis = balance_info.get("gratis_usd", 0)
            pagado = balance_info.get("topped_up_balance", 0)
            balance_txt = f"Saldo: ${total:.2f} USD (gratuito: ${gratis:.2f} | recargado: ${pagado:.2f})"
            if not balance_info.get("disponible", True):
                return {
                    "id": provider, "nombre": cfg["nombre"], "tipo": "ai",
                    "semaforo": "rojo",
                    "titulo":   "Sin saldo — falta dinero",
                    "accion":   "Recargar en platform.deepseek.com → Top Up (mínimo $2 USD)",
                    "latencia_ms": None,
                    "tipo_fallo":  "pago",
                    "balance":     balance_txt,
                }

    try:
        t0 = time.time()
        r  = req.get(url, headers=hdrs, params=params, timeout=10)
        latencia = round((time.time() - t0) * 1000)
        code = r.status_code
        body = r.text.lower()

        tipo_fallo = _clasificar_fallo(code, body)
        sem, tit, accion = _texto_fallo(tipo_fallo, provider)

        return {
            "id": provider, "nombre": cfg["nombre"], "tipo": "ai",
            "semaforo":   sem,
            "titulo":     tit,
            "accion":     accion,
            "latencia_ms": latencia,
            "tipo_fallo":  tipo_fallo,
            "balance":     balance_txt,
            "http_code":   code,
        }

    except req.Timeout:
        sem, tit, accion = _texto_fallo("red", provider)
        return {
            "id": provider, "nombre": cfg["nombre"], "tipo": "ai",
            "semaforo": "amarillo", "titulo": "Timeout (10s)",
            "accion": "Verificar conexión a internet.",
            "latencia_ms": 10000, "tipo_fallo": "red", "balance": balance_txt,
        }
    except Exception as e:
        return {
            "id": provider, "nombre": cfg["nombre"], "tipo": "ai",
            "semaforo": "amarillo", "titulo": "Error de red",
            "accion": str(e)[:100],
            "latencia_ms": None, "tipo_fallo": "red", "balance": balance_txt,
        }


def _chequear_research(ep: dict) -> dict:
    import requests as req
    url  = ep["url"]
    t0   = time.time()
    try:
        r = req.get(url, timeout=ep.get("timeout", 12), allow_redirects=True)
        latencia = round((time.time() - t0) * 1000)
        code = r.status_code

        if code < 500:
            return {
                "id": ep["id"], "nombre": ep["nombre"], "tipo": "research",
                "uso": ep["uso"],
                "semaforo":   "verde",
                "titulo":     f"Alcanzable (HTTP {code})",
                "accion":     "",
                "latencia_ms": latencia,
                "tipo_fallo":  "ok",
            }
        else:
            return {
                "id": ep["id"], "nombre": ep["nombre"], "tipo": "research",
                "uso": ep["uso"],
                "semaforo":   "amarillo",
                "titulo":     f"Error del servidor (HTTP {code})",
                "accion":     "El servicio externo puede estar en mantenimiento. Usar respaldo.",
                "latencia_ms": latencia,
                "tipo_fallo":  "red",
            }
    except req.Timeout:
        latencia = round((time.time() - t0) * 1000)
        return {
            "id": ep["id"], "nombre": ep["nombre"], "tipo": "research",
            "uso": ep["uso"],
            "semaforo":   "rojo",
            "titulo":     f"Timeout ({ep.get('timeout',12)}s) — no responde",
            "accion":     "El endpoint externo no respondió. Si es BLAST/IEDB, el sistema usará el respaldo automático.",
            "latencia_ms": latencia,
            "tipo_fallo":  "timeout",
        }
    except Exception as e:
        return {
            "id": ep["id"], "nombre": ep["nombre"], "tipo": "research",
            "uso": ep["uso"],
            "semaforo":   "amarillo",
            "titulo":     "Sin conexión",
            "accion":     str(e)[:120],
            "latencia_ms": None,
            "tipo_fallo":  "red",
        }


def ejecutar_check_completo() -> dict:
    """
    Verifica en paralelo todas las APIs de IA + todos los endpoints de investigación.
    Retorna dict listo para serializar a JSON.
    Tiempo típico: 10-15 segundos (limitado por el timeout más alto).
    """
    import datetime
    tareas = []
    for provider in ["claude", "gemini", "deepseek", "openai"]:
        tareas.append(("ai", provider))
    for ep in _RESEARCH_ENDPOINTS:
        tareas.append(("research", ep))

    resultados = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {}
        for tipo, dato in tareas:
            if tipo == "ai":
                f = pool.submit(_chequear_ai, dato)
            else:
                f = pool.submit(_chequear_research, dato)
            futures[f] = (tipo, dato)

        for f in as_completed(futures):
            try:
                resultados.append(f.result())
            except Exception as e:
                tipo, dato = futures[f]
                nombre = dato if isinstance(dato, str) else dato.get("nombre", "?")
                resultados.append({
                    "id": str(dato), "nombre": nombre, "tipo": tipo,
                    "semaforo": "gris", "titulo": "Error interno",
                    "accion": str(e)[:100], "latencia_ms": None, "tipo_fallo": "red",
                })

    # Incluir saldo Anthropic desde cache (el scraper lo actualiza aparte — no bloquea el check)
    from tools.balance_scraper import leer_saldo_cache
    balance_anthropic = leer_saldo_cache()

    return {
        "timestamp": datetime.datetime.now().isoformat(),
        "resultados": resultados,
        "resumen": {
            "verde":    sum(1 for r in resultados if r["semaforo"] == "verde"),
            "amarillo": sum(1 for r in resultados if r["semaforo"] == "amarillo"),
            "rojo":     sum(1 for r in resultados if r["semaforo"] == "rojo"),
            "gris":     sum(1 for r in resultados if r["semaforo"] == "gris"),
            "total":    len(resultados),
        },
        "balance_anthropic": balance_anthropic,
    }


# ── Servidor HTTP mínimo ──────────────────────────────────────────────────────

class _Handler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        pass  # Silenciar logs por defecto del servidor

    def _send_json(self, data: dict, code: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        # CORS: permite que el dashboard (abierto como archivo local) llame al servidor
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()

    def do_GET(self):
        if self.path in ("/check", "/check/"):
            resultado = ejecutar_check_completo()
            self._send_json(resultado)
        elif self.path in ("/ping", "/ping/"):
            self._send_json({"ok": True, "puerto": PUERTO})
        else:
            self._send_json({"error": "Ruta no encontrada. Usa /check"}, 404)


_servidor_thread: Optional[threading.Thread] = None
_servidor_inst:   Optional[HTTPServer]        = None


def iniciar_servidor(puerto: int = PUERTO) -> bool:
    """
    Lanza el servidor en un hilo daemon.
    Retorna True si arrancó, False si el puerto está ocupado.
    """
    global _servidor_thread, _servidor_inst

    if _servidor_thread and _servidor_thread.is_alive():
        return True  # Ya está corriendo

    try:
        _servidor_inst = HTTPServer(("127.0.0.1", puerto), _Handler)
        _servidor_inst.timeout = 2
    except OSError as e:
        print(f"[Health API] Puerto {puerto} ocupado o sin permiso: {e}")
        return False

    def _run():
        _servidor_inst.serve_forever()

    _servidor_thread = threading.Thread(target=_run, daemon=True, name="health-api-server")
    _servidor_thread.start()
    print(f"[Health API] Servidor en http://127.0.0.1:{puerto}/check (0 tokens)")
    return True


def detener_servidor():
    if _servidor_inst:
        _servidor_inst.shutdown()


# ── Ejecución directa ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    import datetime
    print("=" * 62)
    print("  CONN-CURE · Verificación completa de dependencias")
    print("=" * 62)
    resultado = ejecutar_check_completo()
    for r in sorted(resultado["resultados"], key=lambda x: x["tipo"]):
        ico = {"verde": "✓", "amarillo": "~", "rojo": "✗", "gris": "-"}.get(r["semaforo"], "?")
        lat = f" {r['latencia_ms']}ms" if r.get("latencia_ms") else ""
        print(f"  {ico} [{r['tipo'].upper():<8}] {r['nombre']:<30} {r['titulo']}{lat}")
        if r.get("balance"):
            print(f"             {r['balance']}")
        if r.get("accion") and r["semaforo"] != "verde":
            print(f"             → {r['accion']}")
    res = resultado["resumen"]
    print(f"\n  {res['verde']} OK · {res['amarillo']} Degradados · {res['rojo']} Fallos · {res['gris']} N/A")
    print(f"  Total: {res['total']} dependencias verificadas")
