"""
model_router.py — Enrutamiento inteligente de modelos por tipo de tarea.

Qué hace: elige el modelo óptimo (Haiku/Sonnet/Opus) según la complejidad
          de la tarea, reduciendo el costo por ciclo de ~$4-10 a ~$1-3.
Qué necesita: config.py
Qué produce: nombre de modelo + parámetros listos para anthropic.messages.create()

LÓGICA DE ENRUTAMIENTO:
  BÚSQUEDA / EXTRACCIÓN simple  → haiku   ($0.8/$4 por M tokens)
  ANÁLISIS / VALIDACIÓN cruzada → sonnet  ($3/$15 por M tokens)
  SÍNTESIS / HIPÓTESIS nuevas   → sonnet  ($3/$15 por M tokens)
  REPORTE FINAL (1 vez/ciclo)   → sonnet  ($3/$15 por M tokens)
  OPUS reservado para: thinking extendido en Agent 8 director únicamente
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
import config

# Modelos disponibles en orden de capacidad/costo
MODELO_HAIKU  = "claude-haiku-4-5-20251001"
MODELO_SONNET = "claude-sonnet-4-6"
MODELO_OPUS   = "claude-opus-4-7"

# Precios por 1M tokens (entrada, salida)
PRECIOS = {
    MODELO_OPUS:   (15.0, 75.0),
    MODELO_SONNET: (3.0,  15.0),
    MODELO_HAIKU:  (0.8,   4.0),
}

# Tracker global de costos por modelo
_COSTO_CICLO: dict = {
    "haiku": 0.0, "sonnet": 0.0, "opus": 0.0,
    "llamadas_haiku": 0, "llamadas_sonnet": 0, "llamadas_opus": 0,
    "tokens_entrada": 0, "tokens_salida": 0, "costo_total_usd": 0.0,
}


# ─────────────────────────────────────────────────────────────
#  TIPOS DE TAREA
# ─────────────────────────────────────────────────────────────

class TipoTarea:
    BUSQUEDA_SIMPLE    = "busqueda_simple"      # leer/extraer info de papers
    EXTRACCION         = "extraccion"           # parsear datos estructurados
    VALIDACION_CRUZADA = "validacion_cruzada"   # confirmar hallazgo de otro agente
    ANALISIS           = "analisis"             # analizar un conjunto de datos
    HIPOTESIS          = "hipotesis"            # generar hipótesis nuevas
    SINTESIS           = "sintesis"             # sintetizar múltiples fuentes
    DISEÑO_VACUNA      = "diseño_vacuna"        # diseño molecular complejo
    REPORTE_FINAL      = "reporte_final"        # informe director (1x/ciclo)
    THINKING_PROFUNDO  = "thinking_profundo"    # razonamiento extendido (solo director)


# Mapeo tipo → modelo
_RUTA: dict[str, str] = {
    TipoTarea.BUSQUEDA_SIMPLE:    MODELO_HAIKU,
    TipoTarea.EXTRACCION:         MODELO_HAIKU,
    TipoTarea.VALIDACION_CRUZADA: MODELO_HAIKU,
    TipoTarea.ANALISIS:           MODELO_SONNET,
    TipoTarea.HIPOTESIS:          MODELO_SONNET,
    TipoTarea.SINTESIS:           MODELO_SONNET,
    TipoTarea.DISEÑO_VACUNA:      MODELO_SONNET,
    TipoTarea.REPORTE_FINAL:      MODELO_SONNET,
    TipoTarea.THINKING_PROFUNDO:  MODELO_OPUS,
}

# Máx tokens por tipo de tarea
_MAX_TOKENS: dict[str, int] = {
    TipoTarea.BUSQUEDA_SIMPLE:    4096,
    TipoTarea.EXTRACCION:         2048,
    TipoTarea.VALIDACION_CRUZADA: 2048,
    TipoTarea.ANALISIS:           8000,
    TipoTarea.HIPOTESIS:          8000,
    TipoTarea.SINTESIS:           12000,
    TipoTarea.DISEÑO_VACUNA:      12000,
    TipoTarea.REPORTE_FINAL:      16000,
    TipoTarea.THINKING_PROFUNDO:  16000,
}


# ─────────────────────────────────────────────────────────────
#  ROUTER PRINCIPAL
# ─────────────────────────────────────────────────────────────

def obtener_config_modelo(tipo_tarea: str,
                           forzar_modelo: str = None) -> dict:
    """
    Devuelve dict con model, max_tokens, y si aplica thinking.
    Listo para pasar a anthropic.messages.create(**config_modelo, ...).
    """
    if forzar_modelo:
        modelo = forzar_modelo
    else:
        modelo = _RUTA.get(tipo_tarea, MODELO_SONNET)

    max_tokens = _MAX_TOKENS.get(tipo_tarea, 8000)
    usar_thinking = (modelo == MODELO_OPUS and tipo_tarea == TipoTarea.THINKING_PROFUNDO)

    cfg = {
        "model":      modelo,
        "max_tokens": max_tokens,
    }
    if usar_thinking:
        cfg["thinking"] = {"type": "adaptive"}
        cfg["output_config"] = {"effort": "high"}

    return cfg


def registrar_uso(modelo: str, tokens_entrada: int, tokens_salida: int) -> float:
    """Registra el uso y devuelve el costo de esta llamada."""
    precio_e, precio_s = PRECIOS.get(modelo, PRECIOS[MODELO_SONNET])
    costo = (tokens_entrada * precio_e + tokens_salida * precio_s) / 1_000_000

    _COSTO_CICLO["tokens_entrada"] += tokens_entrada
    _COSTO_CICLO["tokens_salida"]  += tokens_salida
    _COSTO_CICLO["costo_total_usd"] += costo

    if modelo == MODELO_HAIKU:
        _COSTO_CICLO["haiku"] += costo
        _COSTO_CICLO["llamadas_haiku"] += 1
    elif modelo == MODELO_SONNET:
        _COSTO_CICLO["sonnet"] += costo
        _COSTO_CICLO["llamadas_sonnet"] += 1
    else:
        _COSTO_CICLO["opus"] += costo
        _COSTO_CICLO["llamadas_opus"] += 1

    return costo


def resumen_costo_ciclo() -> dict:
    """Devuelve el tracker de costos del ciclo actual."""
    total = _COSTO_CICLO["costo_total_usd"]
    return {
        "costo_usd":           round(total, 4),
        "tokens_entrada":      _COSTO_CICLO["tokens_entrada"],
        "tokens_salida":       _COSTO_CICLO["tokens_salida"],
        "llamadas_por_modelo": {
            "haiku":  _COSTO_CICLO["llamadas_haiku"],
            "sonnet": _COSTO_CICLO["llamadas_sonnet"],
            "opus":   _COSTO_CICLO["llamadas_opus"],
        },
        "costo_por_modelo_usd": {
            "haiku":  round(_COSTO_CICLO["haiku"], 4),
            "sonnet": round(_COSTO_CICLO["sonnet"], 4),
            "opus":   round(_COSTO_CICLO["opus"], 4),
        },
        "costo_proyectado_mes_usd": round(total * 30 / max(1, (
            _COSTO_CICLO["llamadas_haiku"] +
            _COSTO_CICLO["llamadas_sonnet"] +
            _COSTO_CICLO["llamadas_opus"]
        )) * 8, 2),   # proyección con 8 ciclos/día
    }


def resetear_tracker_ciclo():
    for k in _COSTO_CICLO:
        _COSTO_CICLO[k] = 0.0 if isinstance(_COSTO_CICLO[k], float) else 0


def imprimir_resumen_costos():
    r = resumen_costo_ciclo()
    print(f"\n{'─'*50}")
    print(f"  COSTO CICLO ACTUAL: ${r['costo_usd']:.4f} USD")
    print(f"  Haiku:  {r['llamadas_por_modelo']['haiku']:>3} llamadas  ${r['costo_por_modelo_usd']['haiku']:.4f}")
    print(f"  Sonnet: {r['llamadas_por_modelo']['sonnet']:>3} llamadas  ${r['costo_por_modelo_usd']['sonnet']:.4f}")
    print(f"  Opus:   {r['llamadas_por_modelo']['opus']:>3} llamadas  ${r['costo_por_modelo_usd']['opus']:.4f}")
    print(f"  Tokens: {r['tokens_entrada']:,} entrada / {r['tokens_salida']:,} salida")
    print(f"{'─'*50}\n")
