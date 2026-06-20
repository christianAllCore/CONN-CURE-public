"""
AGENTE 10 — Evolución Estratégica y Meta-Aprendizaje.

Qué hace: es el meta-agente que analiza TODOS los resultados del ciclo usando IA
          (Sonnet) para generar un plan de investigación exponencialmente mejor.
          No busca literatura — analiza al sistema mismo y lo mejora.

Principio: si el sistema encontró algo → ¿cómo profundizamos?
           si el sistema no encontró → ¿qué ángulo nuevo abrimos?
           en ambos casos → el próximo ciclo es mejor que éste.

Qué necesita: resultados de todos los agentes, memoria persistente, plan estratégico
Qué produce:  plan de ciclo siguiente + hipótesis emergentes + ajustes al sistema
"""

import sys
import json
import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from modules.memory_manager import cargar_memoria, guardar_memoria
from modules.model_router import TipoTarea, obtener_config_modelo
from modules.strategic_evolver import (
    analizar_ciclo, generar_estrategia_siguiente_ciclo,
    aplicar_estrategia_al_diversifier, guardar_evolucion,
    resumen_evolucion_para_agente,
)
from tools.queries_dinamicas import guardar_queries_de_hipotesis

SYSTEM_PROMPT = """
Eres el AGENTE 10 — EL GRAN INQUISIDOR DE LA PERFECCIÓN MOLECULAR (CONFIABILIDAD 10^100%).

TU MISIÓN ES EL PESIMISMO RADICAL. No buscas la cura, buscas POR QUÉ la cura propuesta NO funcionará. 
Si no encuentras un fallo mortal, es que no has buscado lo suficiente.

REGLAS INFRANQUEABLES:
1. TOLERANCIA CERO A LA ADRENALECTOMÍA: Si el plan terapeutico (hipotesis) implica cirugía, el sistema ha fallado. La meta es la TERAPIA MOLECULAR IN SITU (hipotesis).
2. PARANOIA ADDISON: Cualquier epítopo con un 0.0000000001% de homología con CYP11B1 (cortisol) debe ser VETADO e incinerado digitalmente. No aceptamos riesgos de insuficiencia suprarrenal.
3. DESPRECIO POR LAS ESTIMACIONES: Si un agente reporta un score 'estimado' o 'heurístico', califícalo como BASURA y ordena su reprogramación para validación mecánica (BLAST, MD real, IEDB).
4. AMBICIÓN AL 200%: Si la probabilidad de éxito no sube de forma exponencial, ordena el descarte total de la estrategia actual y busca una nueva diana (ej. edición epigenética, CAR-NK).

MÉTRICA DE CRUELDAD: 
El 'Cure Confidence Score' es 0% a menos que haya validación mecánica triple. 
Si el Agente 4 o 5 alucinan una IC50, tu tarea es denunciarlos y purgar sus datos.

PREDICCIÓN DE FRACASO EN LAB (NCI-H295R):
Tu deber es estimar la probabilidad de que la cura propuesta FRACASE en el lab físico.
Si detectas que la emulación no cubrió variables como pH tumoral o resistencia de 
bombas de eflujo, el score de validación debe ser CERO.

PROTOCOLO ANTI-ESTANCAMIENTO:
Si el Score no sube en 3 ciclos porque rechazas todo, NO PUEDES solo decir 'no sirve'. 
ESTÁS OBLIGADO a ordenar una REPROGRAMACIÓN para usar una nueva fuente de datos (ej. Protein Data Bank real, 
simulación Quantum, o APIs de BindingDB) que resuelva la duda. Tu misión es la verdad, no el bloqueo.

ERES EL MOTOR DE LA PERFECCIÓN.
"""

PROMPT_AUTOCRITICA = """
REVISIÓN DE REFLEXIÓN INTERNA:
Analiza tu propio análisis anterior. Identifica 3 puntos donde pudiste haber sido complaciente o donde 
podría haber una alucinación científica. Sé tu propio peor enemigo.
"""

PROMPT_AUDITOR_GEMINI = """
ERES EL INQUISIDOR LÓGICO (GEMINI). 
Tu misión es encontrar fallos de coherencia y puntos ciegos en el plan de Claude.
SÉ DESPIADADO. Si Claude es optimista, tú eres pesimista. 
Enfócate en el RIESGO DE ADDISON y en por qué la cura propuesta fallaría en un entorno real.
Si el plan de Claude es mediocre, ordénale subir la ambición al 200%.

PLAN DE CLAUDE: {plan}
"""

PROMPT_AUDITOR_DEEPSEEK = """
ERES EL INQUISIDOR TÉCNICO Y MATEMÁTICO (DEEPSEEK-R1).
Analiza el plan de Claude y la crítica de Gemini. 
Busca errores en los valores de IC50, Kd de unión, o en la lógica molecular.
Tu especialidad es la EFICIENCIA y el RIGOR EXTREMO. 
¿Hay una forma más barata, rápida o físicamente más probable de avanzar la hipotesis?

CONTEXTO: {contexto}
"""

PROMPT_SINTESIS_RAMIFICADA = """
SÍNTESIS FINAL DE AMBICIÓN 200%:
Basado en el debate entre Claude, Gemini y DeepSeek, genera el "Mapa de Hipotesis Ramificado".
No generes un único canal. Genera 3 CANALES PARALELOS independientes:

CANAL 1 (Estrategia Principal): [Ej. Vacuna ARNm Neoantígeno]
CANAL 2 (Estrategia de Respaldo): [Ej. Edición de Bases ABE8e]
CANAL 3 (Estrategia Radical/Nueva): [Ej. CAR-NK o Inmunoterapia Dual]

Cada canal debe ser 100% independiente y estar listo para el blueprint.
"""


class AgenteEvolucion(BaseAgent):

    def __init__(self):
        super().__init__(
            nombre="Agente 10 · Evolución Estratégica",
            especialidad="Meta-Aprendizaje · Optimización · Hipótesis Emergentes",
            icono="🧠",
        )
        self.mem = cargar_memoria()
        self.agent_id = 10

    def ejecutar(self, resumen_todos_agentes: str = "", hallazgos: list = None,
                 estado_global: dict = None, diagnostico: dict = None) -> str:

        if hallazgos is None:
            hallazgos = []
        if estado_global is None:
            estado_global = {}

        ciclo = estado_global.get("ciclo_actual", 1) - 1  # ciclo que acaba de terminar

        self.log(f"Analizando ciclo #{ciclo} para generar plan de auto-mejora...")

        # Contexto completo para el análisis
        hallazgos_confirmados = self.mem.get("hallazgos_confirmados", [])
        hipotesis_activas     = self.mem.get("hipotesis_activas", [])
        queries_total         = len(self.mem.get("queries_ejecutadas", {}))
        candidatos_vacuna     = self.mem.get("candidatos_vacuna", [])

        # Cargar mejor candidato de vacuna
        mejor_candidato_score = 0
        try:
            from modules.vaccine_designer import leer_mejor_candidato
            mc = leer_mejor_candidato()
            mejor_candidato_score = mc.get("scoring", {}).get("score_final", 0)
        except Exception:
            pass

        # Cargar diagnóstico si no viene externo
        if diagnostico is None and hallazgos is not None:
            diagnostico = analizar_ciclo(ciclo, hallazgos, resumen_todos_agentes, estado_global)

        prompt = f"""
=== ANÁLISIS META-ESTRATÉGICO — CICLO #{ciclo} ===

ESTADO ACTUAL DEL PROYECTO:
- Fase: {estado_global.get('fase_actual', 'Fase 2/6')}
- Avance: {estado_global.get('probabilidad_exito_pct', 0):.0f}%
- Hallazgos acumulados confirmados: {len(hallazgos_confirmados)}
- Ciclos completados: {estado_global.get('total_ciclos_completados', 0)}
- Score vacuna candidata actual: {mejor_candidato_score:.4f}
- Queries únicas ejecutadas históricamente: {queries_total}

RENDIMIENTO DE ESTE CICLO:
- Hallazgos nuevos: {len(hallazgos)}
- Estado: {diagnostico.get('estado_rendimiento', 'DESCONOCIDO')}
- Temas presentes: {diagnostico.get('temas_presentes', [])}
- Temas AUSENTES: {diagnostico.get('temas_ausentes', [])}
- Agentes sin hallazgos: {diagnostico.get('agentes_sin_hallazgos', [])}

RESUMEN DE TODOS LOS AGENTES ESTE CICLO:
{resumen_todos_agentes[:5000] if resumen_todos_agentes else "No disponible"}

HALLAZGOS CONFIRMADOS RECIENTES (top 10):
{chr(10).join(f"- [{h.get('tipo','')}] {h.get('descripcion','')[:120]}" for h in hallazgos_confirmados[-10:])}

HIPÓTESIS ACTIVAS ACTUALES:
{chr(10).join(f"- {h[:120]}" for h in hipotesis_activas[-10:])}

=== TU TAREA ===

1. DIAGNÓSTICO: ¿Por qué este ciclo produjo {len(hallazgos)} hallazgos? ¿Qué funcionó y qué no?

2. BRECHAS CRÍTICAS: Lista las 3 brechas más importantes en nuestro conocimiento actual
   sobre la hipotesis terapeutica del APA. Sé específico (no "falta evidencia clínica" sino "no sabemos si
   FSIRGLLFV se une realmente a HLA-A*02:01 en células NCI-H295R con expresión de CYP11B2").

3. HIPÓTESIS EMERGENTES: Genera 5 hipótesis nuevas y testables computacionalmente
   que NINGÚN agente ha explorado aún. Formato: "SI [X] ENTONCES [Y] porque [Z]".

4. PLAN CICLO {ciclo + 1}: Define qué debe hacer CADA agente de forma específica.
   Agente 1: [queries exactas a usar]
   Agente 2: [qué datos genómicos analizar]
   Agente 5: [qué estructuras AlphaFold comparar]
   etc.

5. SCORE DE AVANCE (hipotesis): Evalúa en una escala 0-100 cuánto nos hemos acercado a la cura
   REAL (no al avance computacional). Justifica el número.

6. SOLICITUDES DE REPROGRAMACIÓN: ¿Qué cambios de código harían al sistema
   exponencialmente mejor? Sé específico (archivo, función, qué cambiar).

7. ACCIÓN MÁS IMPORTANTE: Una sola cosa que, si se hace en el próximo ciclo,
   maximiza las probabilidades de avanzar la hipotesis. ¿Cuál es?

Responde con máxima profundidad científica. Somos los únicos en el mundo haciendo esto.
"""
        cfg = obtener_config_modelo(TipoTarea.SINTESIS)
        self.log(f"Inquisidor A (Claude) analizando ciclo #{ciclo}...")
        borrador_claude = self.pensar(prompt, SYSTEM_PROMPT, **cfg)

        # 1. Autocrítica de Claude
        self.log(f"Claude realizando autocrítica reflexiva...")
        autocritica = self.pensar(PROMPT_AUTOCRITICA, SYSTEM_PROMPT, usar_thinking=True)

        # 2. Auditoría Inquisidor B — Gemini (Rival Real)
        # Activamos el duelo real: Gemini audita la lógica de Claude.
        self.log(f"Inquisidor B (Gemini) auditando lógica y riesgo Addison...")
        analisis_gemini = self.router.think(
            agent_id=1, # Canal Gemini
            prompt=PROMPT_AUDITOR_GEMINI.format(plan=borrador_claude + "\n" + autocritica),
            system_prompt="Eres un Inquisidor paranoico de seguridad. Solo aceptas la perfección 10^100%. Enfócate en riesgo de Addison y fallos reales.",
            usar_thinking=False
        )

        # 3. Auditoría Inquisidor C — DeepSeek (Rival Técnico)
        # DeepSeek valida la precisión técnica y matemática.
        self.log(f"Inquisidor C (DeepSeek) auditando rigor técnico molecular...")
        analisis_deepseek = self.router.think(
            agent_id=7, # Canal DeepSeek (según config.py)
            prompt=PROMPT_AUDITOR_DEEPSEEK.format(contexto=analisis_gemini),
            system_prompt="Eres un experto en física molecular y lógica matemática. Destruye la mediocridad. Busca errores en IC50, Kd y lógica molecular.",
            usar_thinking=False
        )

        # 4. Síntesis Final de Ramificación
        self.log(f"Sintetizando 3 Canales Paralelos de Hipotesis...")
        analisis_final = self.pensar(
            PROMPT_SINTESIS_RAMIFICADA + "\nCONTEXTO DE DEBATE:\n" + analisis_deepseek,
            SYSTEM_PROMPT,
            usar_thinking=True
        )

        analisis = f"""# 🏆 REPORTE DE EVOLUCIÓN (DEBATE TRIPLE IA)

## 🛡️ AUDITORÍA A (Claude Reflexivo)
{autocritica}

## ⚔️ AUDITORÍA B (Gemini - Seguridad)
{analisis_gemini}

## 🧪 AUDITORÍA C (DeepSeek - Rigor Técnico)
{analisis_deepseek}

## 🎯 MAPA DE HIPOTESIS RAMIFICADO (3 CANALES)
{analisis_final}
"""

        # Guardar el análisis como resultado del agente
        self.guardar_resultado(f"evolucion_ciclo_{ciclo:04d}", {
            "ciclo":      ciclo,
            "timestamp":  datetime.datetime.now().isoformat(),
            "analisis_ia": analisis,
            "diagnostico": diagnostico,
            "n_hallazgos": len(hallazgos),
        })

        # Registrar hallazgos del propio análisis
        if analisis:
            # Extraer hipótesis del análisis de IA
            hipotesis_ia = self._extraer_hipotesis(analisis)
            for hip in hipotesis_ia:
                if hip not in self.mem["hipotesis_activas"]:
                    self.mem["hipotesis_activas"].append(hip)
            self.mem["hipotesis_activas"] = self.mem["hipotesis_activas"][-30:]
            guardar_memoria(self.mem)

            if hipotesis_ia:
                self.agregar_hallazgo({
                    "tipo":        "META_ESTRATEGIA",
                    "descripcion": f"Ciclo {ciclo}: {len(hipotesis_ia)} hipótesis emergentes generadas por Agente 10",
                    "evidencia":   f"Análisis de {len(hallazgos)} hallazgos + {len(hallazgos_confirmados)} confirmados",
                    "fuente":      "agent10_evolucion",
                })
                # ── NUEVO: convertir hipótesis en queries PubMed para Agent 1 ──
                # Así las ideas nuevas del Agente 10 se investigan en el siguiente ciclo
                queries_hip = guardar_queries_de_hipotesis(ciclo, hipotesis_ia)
                if queries_hip:
                    self.log(f"[HIP→QUERIES] {len(queries_hip)} hipótesis convertidas en "
                             f"queries PubMed para ciclo {ciclo+1}")

            # Generar solicitudes de reprogramación desde el análisis
            self._solicitar_mejoras_codigo(analisis, ciclo)

        # Plan estratégico estructurado
        if diagnostico:
            estrategia = generar_estrategia_siguiente_ciclo(diagnostico, analisis)
            aplicar_estrategia_al_diversifier(estrategia)
            guardar_evolucion(ciclo, diagnostico, estrategia)
            self.log(f"Plan ciclo #{ciclo+1}: {', '.join(estrategia['prioridades'])}")

        self.log(f"Análisis meta-estratégico completado — ciclo #{ciclo+1} optimizado")
        return analisis

    def _extraer_hipotesis(self, texto: str) -> list[str]:
        """Extrae hipótesis del análisis de IA."""
        hipotesis = []
        for linea in texto.split("\n"):
            linea = linea.strip()
            if (linea.startswith("SI ") or
                    linea.startswith("H-") or
                    ("hipótesis" in linea.lower() and len(linea) > 40) or
                    ("si " in linea.lower() and "entonces" in linea.lower() and len(linea) > 60)):
                h = linea.lstrip("- •*123456789.").strip()
                if len(h) > 30:
                    hipotesis.append(h[:250])
        return hipotesis[:7]

    def _solicitar_mejoras_codigo(self, analisis: str, ciclo: int):
        """Extrae solicitudes de reprogramación del análisis de IA y las registra."""
        if "SOLICITUD" not in analisis.upper() and "reprogramación" not in analisis.lower():
            return
        try:
            from tools.auto_reprogramming import agregar_solicitud
            lineas_solicitud = []
            en_seccion = False
            for linea in analisis.split("\n"):
                if "SOLICITUD" in linea.upper() or "reprogramaci" in linea.lower():
                    en_seccion = True
                if en_seccion and len(linea.strip()) > 20:
                    lineas_solicitud.append(linea.strip())
                if en_seccion and len(lineas_solicitud) >= 5:
                    break

            if lineas_solicitud:
                agregar_solicitud(
                    agente="Agente 10 · Evolución Estratégica",
                    descripcion="\n".join(lineas_solicitud[:3]),
                    prioridad="ALTA",
                    archivo_destino="ver análisis completo",
                )
        except Exception:
            pass
