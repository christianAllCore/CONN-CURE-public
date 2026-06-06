"""Base class para todos los agentes cientificos del sistema Conn-Cure."""
import anthropic
import json
import datetime
import time
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
import config

# Precios por modelo (USD por 1M tokens)
_PRECIOS = {
    "claude-opus-4-7":          (15.0, 75.0),
    "claude-sonnet-4-6":        (3.0,  15.0),
    "claude-haiku-4-5-20251001":(0.8,   4.0),
}
_PRECIO_DEFAULT = (15.0, 75.0)

# Archivo de gasto acumulado persistente (sobrevive reinicios)
_GASTO_FILE = Path(__file__).parent.parent / "results" / "gasto_acumulado.json"

def _cargar_gasto_persistente() -> dict:
    """Carga el gasto acumulado desde disco."""
    if _GASTO_FILE.exists():
        try:
            return json.loads(_GASTO_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"input_tokens": 0, "output_tokens": 0, "llamadas": 0, "costo_usd": 0.0,
            "inicio": datetime.datetime.now().isoformat()}

# ── Contador global de uso — persiste entre reinicios ────────────────────────
_USO_GLOBAL = _cargar_gasto_persistente()


def obtener_uso_global() -> dict:
    return dict(_USO_GLOBAL)


def resetear_uso_global():
    for k in ["input_tokens", "output_tokens", "llamadas", "costo_usd"]:
        _USO_GLOBAL[k] = 0
    _GASTO_FILE.write_text(json.dumps(_USO_GLOBAL, indent=2), encoding="utf-8")


class BaseAgent:
    def __init__(self, nombre: str, especialidad: str, icono: str = ""):
        self.nombre = nombre
        self.especialidad = especialidad
        self.icono = icono
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.historial = []
        self.hallazgos = []
        self.sesion_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.resultados_dir = Path(__file__).parent.parent / "results" / "sesiones"
        # agent_id se define en cada subclase; -1 = no configurado (solo Claude)
        self.agent_id: int = -1
        # Router multi-AI (lazy init para no importar dependencias opcionales al arrancar)
        self._router = None

    @property
    def router(self):
        if self._router is None:
            try:
                from modules.multi_ai_router import MultiAIRouter
                self._router = MultiAIRouter()
            except Exception:
                self._router = None
        return self._router

    @router.setter
    def router(self, value):
        self._router = value

    def log(self, msg: str):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        costo = _USO_GLOBAL["costo_usd"]
        linea = f"[{ts}][${costo:.3f}] {self.nombre}: {msg}"
        print(linea)
        return linea

    def pensar(self, prompt_usuario: str, system_prompt: str, usar_thinking: bool = True,
               model: str = None, max_tokens: int = None,
               usar_multi_ai: bool = True, task_type: str = "SINTESIS_MODERADA",
               **kwargs_extra) -> str:
        """
        Llama al LLM.
        Si usar_multi_ai=True y self.agent_id >= 1, delega en MultiAIRouter
        para seleccionar el proveedor óptimo (Gemini, GPT-o3, Claude, DeepSeek).
        Si usar_multi_ai=False o no hay router, usa la cascada Claude interna.
        """
        # ── Ruta multi-AI ────────────────────────────────────────────────────
        if usar_multi_ai and self.agent_id >= 1 and self.router is not None:
            try:
                return self.router.think(
                    agent_id=self.agent_id,
                    prompt=prompt_usuario,
                    system_prompt=system_prompt,
                    task_type=task_type,
                    max_tokens=max_tokens or config.CLAUDE_MAX_TOKENS,
                    usar_thinking=usar_thinking,
                )
            except Exception as e:
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                print(f"[{ts}][BaseAgent] MultiAIRouter falló ({e}) → fallback Claude interno")
                # Cae al código Claude original abajo

        # ── Ruta original solo-Claude (cascada Opus→Sonnet→Haiku) ────────────
        mensajes = self.historial + [{"role": "user", "content": prompt_usuario}]
        kwargs = {
            "model":      model or config.CLAUDE_MODEL,
            "max_tokens": max_tokens or config.CLAUDE_MAX_TOKENS,
            "system":     system_prompt,
            "messages":   mensajes,
        }
        # Pasar thinking/output_config si vienen del model_router
        for k, v in kwargs_extra.items():
            if k in ("thinking", "output_config"):
                kwargs[k] = v

        # Modelos con thinking solo en Opus/Sonnet, NO en Haiku
        MODELOS_THINKING = {"claude-opus-4-7", "claude-sonnet-4-6"}
        # Cascada de fallback por saturación — empieza en el modelo solicitado
        modelo_inicial = kwargs["model"]
        MODELOS = ["claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5-20251001"]
        # Posicionar en la cascada desde el modelo solicitado
        try:
            modelo_idx = MODELOS.index(modelo_inicial)
        except ValueError:
            modelo_idx = 0
        kwargs["model"] = MODELOS[modelo_idx]

        def aplicar_thinking(kw, modelo):
            # Quita thinking si el modelo no lo soporta
            kw.pop("thinking", None)
            kw.pop("output_config", None)
            if usar_thinking and modelo in MODELOS_THINKING:
                kw["thinking"] = {"type": "adaptive"}
                kw["output_config"] = {"effort": "high"}

        # Solo aplicar thinking automático si no se pasó modelo explícito
        if model is None:
            aplicar_thinking(kwargs, kwargs["model"])
        elif kwargs.get("model") not in MODELOS_THINKING:
            # Modelo explícito que no soporta thinking — limpiar
            kwargs.pop("thinking", None)
            kwargs.pop("output_config", None)
        todos_saturados_desde = None

        for intento in range(1, 30):
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            try:
                respuesta = self.client.messages.create(**kwargs)
                modelo_actual = kwargs["model"]
                if modelo_actual != MODELOS[0]:
                    print(f"[{ts}] [OK con {modelo_actual}]")
                    self._guardar_cola_pendiente(kwargs, modelo_actual)
                todos_saturados_desde = None
                break
            except anthropic.BadRequestError as e:
                if "thinking" in str(e).lower():
                    print(f"[{ts}] [WARN] Modelo no soporta 'thinking'. Reintentando sin budget...")
                    kwargs.pop("thinking", None)
                    kwargs.pop("output_config", None)
                    continue
                raise
            except anthropic.APIStatusError as e:
                if e.status_code != 529:
                    raise
                modelo_idx += 1
                if modelo_idx < len(MODELOS):
                    kwargs["model"] = MODELOS[modelo_idx]
                    aplicar_thinking(kwargs, kwargs["model"])
                    print(f"[{ts}] {MODELOS[modelo_idx-1]} saturado -> {MODELOS[modelo_idx]}")
                else:
                    # Todos saturados → guardar cola y esperar
                    modelo_idx = 0
                    kwargs["model"] = MODELOS[0]
                    aplicar_thinking(kwargs, kwargs["model"])
                    if todos_saturados_desde is None:
                        todos_saturados_desde = datetime.datetime.now()
                        self._guardar_tarea_cola(prompt_usuario, system_prompt, usar_thinking)
                    espera = min(300, 60 * (intento // 3 + 1))
                    print(f"[{ts}] TODOS SATURADOS. Cola guardada. Esperando {espera}s...")
                    time.sleep(espera)
                if intento == 29:
                    raise RuntimeError("Todos los modelos saturados. Tarea en cola pendiente.")

        # ── Registrar uso y costo ────────────────────────────────────────────
        uso = respuesta.usage
        inp = getattr(uso, "input_tokens", 0)
        out = getattr(uso, "output_tokens", 0)
        modelo_usado = kwargs.get("model", "claude-opus-4-7")
        precio_inp, precio_out = _PRECIOS.get(modelo_usado, _PRECIO_DEFAULT)
        costo = (inp * precio_inp + out * precio_out) / 1_000_000

        _USO_GLOBAL["input_tokens"]  += inp
        _USO_GLOBAL["output_tokens"] += out
        _USO_GLOBAL["llamadas"]      += 1
        _USO_GLOBAL["costo_usd"]     += costo

        # Persistir en disco tras cada llamada
        _GASTO_FILE.parent.mkdir(parents=True, exist_ok=True)
        _GASTO_FILE.write_text(json.dumps(_USO_GLOBAL, ensure_ascii=False, indent=2), encoding="utf-8")

        self._actualizar_archivo_presupuesto()

        texto = ""
        for bloque in respuesta.content:
            if bloque.type == "text":
                texto += bloque.text

        self.historial.append({"role": "user", "content": prompt_usuario})
        self.historial.append({"role": "assistant", "content": texto})
        return texto

    def _actualizar_archivo_presupuesto(self):
        ruta = Path(__file__).parent.parent / "results" / "uso_creditos.json"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        datos = {
            "ultima_actualizacion": datetime.datetime.now().isoformat(),
            "input_tokens_total":   _USO_GLOBAL["input_tokens"],
            "output_tokens_total":  _USO_GLOBAL["output_tokens"],
            "llamadas_api_total":   _USO_GLOBAL["llamadas"],
            "costo_usd_acumulado":  round(_USO_GLOBAL["costo_usd"], 4),
            "presupuesto_maximo_usd": config.PRESUPUESTO_MAXIMO_USD,
            "porcentaje_usado":     round(
                100 * _USO_GLOBAL["costo_usd"] / max(config.PRESUPUESTO_MAXIMO_USD, 0.01), 1
            ),
            "credito_restante_estimado_usd": round(
                config.PRESUPUESTO_MAXIMO_USD - _USO_GLOBAL["costo_usd"], 4
            ),
        }
        ruta.write_text(json.dumps(datos, indent=2), encoding="utf-8")


    def guardar_resultado(self, nombre_archivo: str, contenido):
        if not config.GUARDAR_RESULTADOS:
            return
        ruta = self.resultados_dir / f"{self.sesion_id}_{nombre_archivo}"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(contenido, dict):
            ruta = ruta.with_suffix(".json")
            ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8")
        elif isinstance(contenido, list): # Handle lists by saving as JSON
            ruta = ruta.with_suffix(".json")
            ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            ruta = ruta.with_suffix(".md")
            ruta.write_text(contenido, encoding="utf-8")
        self.log(f"Guardado: {ruta.name}")

    def agregar_hallazgo(self, hallazgo: dict):
        hallazgo["agente"] = self.nombre
        hallazgo["timestamp"] = datetime.datetime.now().isoformat()
        self.hallazgos.append(hallazgo)

    def registrar_hallazgos_de_analisis(self, texto: str, tipo: str, max_n: int = 4):
        """Extrae hallazgos concretos del texto de análisis IA y los registra automáticamente.

        Busca líneas numeradas, bullets con contenido sustantivo, y secciones marcadas
        con palabras clave científicas. Sin llamadas API — puro parsing de texto.
        """
        import re

        # Patrones que indican hallazgos concretos
        PALABRAS_CLAVE = re.compile(
            r"(candidat|epítop|epitop|diana|target|neoantígen|neoantigen|hallazgo|"
            r"finding|result|identif|descubr|predic|confirm|IC50|Ki=|Kd=|HLA|"
            r"KCNJ5|CYP11B|CACNA|baxdrostat|ARNm|mRNA|LNP|CAR-T|CRISPR|"
            r"p\s*<\s*0\.\d|fold.change|upregul|downregul|sobreexpress)",
            re.IGNORECASE,
        )
        EXCLUIR = re.compile(
            r"^(##+|={3,}|---|MISIÓN|TAREAS|INSTRUC|CONTEXTO|CORPUS|RESUMEN DE BÚSQUEDA)",
            re.IGNORECASE,
        )

        candidatos = []
        lineas = texto.split("\n")

        for i, linea in enumerate(lineas):
            linea_strip = linea.strip()

            # Saltar encabezados, separadores y líneas muy cortas/largas
            if not linea_strip or len(linea_strip) < 40 or len(linea_strip) > 400:
                continue
            if EXCLUIR.match(linea_strip):
                continue

            es_numerada  = bool(re.match(r"^\d+[\.\)]\s+", linea_strip))
            es_bullet    = bool(re.match(r"^[-•*]\s+\*{0,2}", linea_strip))
            tiene_kw     = bool(PALABRAS_CLAVE.search(linea_strip))

            if (es_numerada or es_bullet) and tiene_kw:
                # Limpiar markdown superficial
                clean = re.sub(r"\*+", "", linea_strip)
                clean = re.sub(r"^\d+[\.\)]\s+", "", clean).strip()
                clean = re.sub(r"^[-•*]\s+", "", clean).strip()
                if clean and clean not in [c["descripcion"] for c in candidatos]:
                    candidatos.append({"descripcion": clean})

        # Deduplicar y tomar los mejores (primero los que tienen más keywords)
        candidatos.sort(
            key=lambda c: len(PALABRAS_CLAVE.findall(c["descripcion"])),
            reverse=True,
        )

        registrados = 0
        for c in candidatos[:max_n]:
            self.agregar_hallazgo({
                "tipo":             tipo,
                "descripcion":      c["descripcion"][:250],
                "evidencia":        "Extraído del análisis IA de este ciclo",
                "accion_sugerida":  "Validar y profundizar en próximo ciclo",
            })
            registrados += 1

        if registrados:
            self.log(f"[HALLAZGOS] {registrados} hallazgos específicos extraídos del análisis")

    def solicitar_reprogramacion(self, descripcion: str, archivo_destino: str = "",
                                  ejemplo_codigo: str = "", prioridad: str = "ALTA"):
        """
        El agente solicita que Claude Code mejore el codigo del sistema.
        La solicitud queda en disco y se ejecuta al cerrar el ciclo.
        """
        try:
            from tools.auto_reprogramming import agregar_solicitud
            agregar_solicitud(
                agente=self.nombre,
                descripcion=descripcion,
                prioridad=prioridad,
                archivo_destino=archivo_destino,
                ejemplo_codigo=ejemplo_codigo,
            )
        except Exception as e:
            self.log(f"[REPROG] No se pudo registrar solicitud: {e}")

    def resumen_hallazgos(self) -> str:
        if not self.hallazgos:
            return f"{self.nombre}: Sin hallazgos registrados aun."
        lineas = [f"### {self.nombre} --- {len(self.hallazgos)} hallazgos\n"]
        for h in self.hallazgos:
            lineas.append(f"- [{h.get('tipo','hallazgo')}] {h.get('descripcion','')}")
            if h.get("evidencia"):
                lineas.append(f"  - Evidencia: {h['evidencia']}")
            if h.get("accion_sugerida"):
                lineas.append(f"  - Accion: {h['accion_sugerida']}")
        return "\n".join(lineas)

    def _guardar_tarea_cola(self, prompt: str, system: str, thinking: bool):
        """Guarda tarea pendiente en disco para retomarla."""
        cola_dir = Path(__file__).parent.parent / "results" / "cola_pendiente"
        cola_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        archivo = cola_dir / f"tarea_{ts}.json"
        datos = {
            "agente": self.nombre,
            "timestamp": datetime.datetime.now().isoformat(),
            "prompt_resumen": prompt[:500],
            "thinking": thinking,
            "estado": "PENDIENTE",
            "nota": "Guardada por saturacion de servidores. Se retomara automaticamente.",
        }
        archivo.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  [COLA] Tarea guardada: {archivo.name}")

    def _guardar_cola_pendiente(self, kwargs: dict, modelo_usado: str):
        """Nota que se uso modelo inferior — marcar para re-analizar con Opus."""
        cola_dir = Path(__file__).parent.parent / "results" / "cola_pendiente"
        cola_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        archivo = cola_dir / f"reanalizar_con_opus_{ts}.json"
        datos = {
            "agente": self.nombre,
            "timestamp": datetime.datetime.now().isoformat(),
            "modelo_usado": modelo_usado,
            "modelo_ideal": "claude-opus-4-7",
            "estado": "COMPLETADO_CON_FALLBACK",
            "nota": "Completado con modelo inferior. Reanalizar con Opus cuando este disponible.",
        }
        archivo.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")

    def ejecutar(self) -> str:
        raise NotImplementedError
