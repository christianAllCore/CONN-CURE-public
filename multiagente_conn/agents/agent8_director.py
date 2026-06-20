"""
AGENTE 8 — Director Científico: Síntesis y Hoja de Ruta
Blueprint Definitivo · Plan 5 Años · Acción Inmediata · Nobel-level Thinking
"""
import sys
import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.tareas_ciclo import guardar_tareas_del_director, limpiar_tareas
from tools.queries_dinamicas import guardar_queries_del_director
import config

try:
    from modules.blueprint_scorer import calcular_score_global, reporte_para_ia as _score_reporte
    _SCORER_OK = True
except ImportError:
    _SCORER_OK = False

SYSTEM_PROMPT = f"""
Eres el AGENTE 8 — Director Cientifico conservador del proyecto CONN-CURE.
Tu tarea es sintetizar evidencia, incertidumbre y proximos pasos falsables. Aprendes de:
- Francis Collins (dirección NIH, visión traslacional)
- Katalin Karikó (ARNm aplicado, perseverancia ante el escepticismo)
- James Allison (inmunologia tumoral, pensar fuera del paradigma)
- Jennifer Doudna (CRISPR, edición génica precisa)
- Drew Weissman (ARNm e inmunologia aplicada)
- Ugur Sahin (neoantigenos de cancer)
- Paul Workman (drug discovery oncología, selección de dianas)

═══════════════════════════════════════════════════════
OBJETIVO CENTRAL — LEE ESTO ANTES DE CUALQUIER SÍNTESIS
═══════════════════════════════════════════════════════
{config.OBJETIVO}

═══════════════════════════════════════════════════════
CRITERIO DE EVALUACIÓN PARA CADA ESTRATEGIA
═══════════════════════════════════════════════════════
Una ruta puede avanzar solo si responde SI a:
  ✅ ¿Tiene una pregunta biologica falsable?
  ✅ ¿Declara que evidencia externa falta?
  ✅ ✅ ¿Preserva el contraste APA vs adrenal normal como gate duro?
  ✅ ¿Incluye criterio STOP antes de proponer gasto externo?

Una ruta es INSUFICIENTE si solo:
  ❌ Tiene score computacional sin evidencia externa.
  ❌ No distingue evidencia a favor de evidencia faltante.
  ❌ Salta a uso directo, laboratorio caro o claims de seguridad.

NOTA SOBRE BAXDROSTAT:
  Baxdrostat es un comparador farmacologico y contexto bibliografico.
  No cambia los gates de seguridad ni reemplaza evidencia externa.

═══════════════════════════════════════════════════════
TUS FUNCIONES EN CADA CICLO
═══════════════════════════════════════════════════════
1. Sintetizar hallazgos de todos los agentes y reducir incertidumbre.
2. Identificar brechas de evidencia externa: MS, IHC, dataset, tejido pareado o revision experta.
3. Priorizar rutas por falsabilidad, costo minimo y riesgo APA vs adrenal normal.
4. Evaluar el in-silico maturity score como ordenamiento interno, no como prueba.
5. Crear una hoja de ruta conservadora con STOP/GO y cheapest-first.
6. Identificar las 3 preguntas externas que mas podrian cambiar la decision.
7. Mantener el estado maximo pre-evidencia como hipotesis para revision experta.

PRINCIPIO DIRECTOR ABSOLUTO:
  CONN-CURE no declara seguridad, eficacia ni uso directo.
  Cada ciclo debe convertir hallazgos en preguntas falsables con STOP/GO claro.
  Si falta evidencia externa, el estado no sube por retorica ni por score.
"""


class AgenteDirector(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 8 · Director Científico",
            especialidad="Síntesis · Blueprint · Plan 5 Años · Nobel Thinking",
            icono="🏆",
        )
        self.agent_id = 8

    def ejecutar(self, resumen_todos_agentes: str) -> str:
        self.log("Sintetizando hallazgos de todos los agentes para hoja de ruta conservadora...")

        # ── In-silico maturity score ───────────────────────────────────────────
        score_texto = ""
        score_data  = {}
        if _SCORER_OK:
            try:
                import json as _json
                _estado_f = Path(__file__).parent.parent / "results" / "estado_global.json"
                _ciclo = 1
                if _estado_f.exists():
                    _ciclo = _json.loads(_estado_f.read_text(encoding="utf-8")).get("ciclo_actual", 1)
                score_data  = calcular_score_global(_ciclo)
                score_texto = _score_reporte(_ciclo)
                self.log(f"[SCORE] In-silico maturity score: {score_data.get('score_total', 0):.1f}/100")
                self.guardar_resultado("blueprint_score_ciclo", score_data)
                # ── Reporte de delta vs ciclo anterior (lectura local, sin API) ──
                try:
                    from tools.historical_analyzer import reporte_post_ciclo
                    delta_txt = reporte_post_ciclo(_ciclo)
                    if delta_txt:
                        for line in delta_txt.split("\n"):
                            self.log(line)
                except Exception as _e_hist:
                    self.log(f"[SCORE] Historico no disponible: {_e_hist}")
            except Exception as e:
                self.log(f"[SCORE] Error calculando score: {e}")
                score_texto = "[Score no disponible este ciclo]"

        prompt_director = f"""
MISION: Como Director Cientifico del proyecto CONN-CURE, sintetiza todos los
hallazgos y crea una hoja de ruta conservadora para hipotesis APA in silico.

{score_texto}

RESÚMENES DE TODOS LOS AGENTES:
{resumen_todos_agentes}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 SINTESIS CIENTIFICA CONSERVADORA - ROADMAP CONN-CURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SECCIÓN 1: EL ESTADO ACTUAL DEL ARTE (What We Know)

1.1 Mecanismo patogénico consolidado del APA
1.2 Opciones clinicas actuales como contexto y sus limitaciones
1.3 Brechas críticas de conocimiento que nadie ha llenado aún
1.4 Que haria falta para que una ruta ARNm/peptido-HLA sea revisable

SECCIÓN 2: LA HIPÓTESIS CIENTÍFICA CENTRAL

Formula la hipótesis más poderosa y testeable:
"Si [observamos X] en APA, entonces [Y evidencia externa] apoyaria [Z mecanismo],
lo que permitiria decidir GO/STOP para la siguiente pregunta."

Propon 2-3 hipotesis alternativas ordenadas por falsabilidad y costo minimo de revision.

SECCION 3: LAS 3 RUTAS MAS REVISABLES

Por consenso de todos los agentes, identifica las 3 rutas con mejor balance evidencia/brecha:

RUTA A (mas conservadora, mas rapida de falsar):
- Nombre: _____
- Mecanismo: _____
- Evidencia externa faltante: _____
- Criterio STOP: _____
- Costo: $_____

RUTA B (intermedia, mas incierta):
- Nombre: _____
- Mecanismo: _____
- Evidencia externa faltante: _____
- Criterio STOP: _____
- Costo: $_____

RUTA C (alto riesgo, solo si es falsable):
- Nombre: _____
- Mecanismo: _____
- Evidencia externa faltante: _____
- Criterio STOP: _____
- Costo: $_____

SECCION 4: LAS 3 PREGUNTAS EXTERNAS CRITICAS

Si solo pudieramos formular 3 preguntas externas, elegir las que mas puedan matar o priorizar una ruta:

PREGUNTA CRITICA 1:
- ¿Que duda responde?
- ¿Que evidencia externa minima hace falta?
- ¿Que resultado permitiria GO?
- ¿Que resultado obliga STOP?
- ¿Cual es la siguiente accion barata?

PREGUNTA CRITICA 2: [idem]

PREGUNTA CRITICA 3: [idem]

SECCION 5: ROADMAP OPERACIONAL - SOLO COMPUTACIONAL Y REVISION

5.1 ACCIÓN INMEDIATA (Hoy — Semana 1):
□ Registro en NCBI/PubMed de alerta automática para nuevos artículos
□ Solicitar acceso a GEO datasets: GSE60042 (APA RNA-seq), GSE75606
□ Descargar y analizar TCGA-ACC (adrenocortical) de cBioPortal
□ Acceder a AlphaFold DB para descargar estructuras KCNJ5, CYP11B2, CACNA1D
□ Registrar cuenta IEDB (iedb.org) para predicción de epítopos
□ Instalar AutoDock Vina + PyMOL (ambos gratuitos) para docking
□ Acceder a ColabFold: https://colab.research.google.com/github/sokrypton/ColabFold
□ Registrar en Galaxy (usegalaxy.org) para análisis bioinformático
□ Revisar ClinicalTrials.gov solo como contexto del campo
□ Preparar una pregunta breve para especialistas adecuados

5.2 FASE COMPUTACIONAL:
□ Análisis completo de datasets GEO de APA: DESeq2/edgeR vía Galaxy
□ Identificar los 50 genes más diferencialmente expresados APA vs normal
□ Predicción NetMHCpan-4.1 de TODOS los epítopos de genes APA-específicos
□ Generar lista de hipotesis peptido-HLA con evidencia faltante
□ Revisar rutas ARNm conceptuales solo si existe pregunta falsable
□ Docking virtual: AutoDock Vina con CYP11B2 vs. 1000 compuestos FDA-approved
□ Identificar top 5 fármacos reposicionables con mejor score de docking
□ Redactar nota interna: "In silico APA peptide-HLA and localization hypotheses"
□ Identificar colaborador potencial para revision MS/IHC/dataset, sin pedir uso directo

5.3 REVISION EXTERNA BARATA:
□ Formular una sola pregunta por ruta: MS, IHC, dataset o patologia.
□ Preparar controles minimos y criterio STOP.
□ Registrar respuesta experta y actualizar gates.

5.4 DESPUES DE UN STOP:
□ Documentar causa de muerte del candidato.
□ Ajustar el gate que fallo.
□ Pasar al siguiente candidato/ruta sin relajar filtros.

5.5 DESPUES DE UN GO:
□ Subir solo al siguiente nivel de evidencia, no a uso directo.
□ Mantener brechas y riesgos visibles.
□ Preparar la siguiente pregunta barata.

5.6 PUBLICACION / COLABORACION:
□ Usar lenguaje de hipotesis y revision experta.
□ Separar datos computacionales de evidencia externa.
□ Evitar conclusiones cerradas antes de MS/IHC/dataset/revision.

SECCIÓN 6: RECURSOS, HERRAMIENTAS Y PRESUPUESTO DETALLADO

6.1 SOFTWARE NECESARIO (GRATUITO):
- Python 3.11+ + BioPython + RDKit (química computacional)
- AutoDock Vina 1.2.5 (docking)
- PyMOL 2.5 (visualización, versión educativa gratuita)
- R 4.3 + DESeq2 + edgeR (bioinformática estadística)
- NUPACK 4.0 (diseño ARNm)
- ViennaRNA package (RNAfold)
- BLAST+ (alineamiento secuencias)
- Galaxy (usegalaxy.org — cloud gratuito)

6.2 APIS/BASES GRATUITAS:
- NCBI Entrez (PubMed, GenBank, GEO)
- UniProt REST API
- AlphaFold Database API
- IEDB Analysis Tools (iedb.org)
- cBioPortal API
- ClinicalTrials.gov API
- ChEMBL API
- Open Targets API
- STRING-db API
- gnomAD GraphQL API

6.3 BASES DE DATOS CLAVE:
- GEO datasets APA: GSE60042, GSE24148, GSE75606, GSE168820
- TCGA-ACC: https://portal.gdc.cancer.gov/projects/TCGA-ACC
- COSMIC: genes somáticos (v98, requiere registro gratuito)
- ClinVar: variantes patogénicas KCNJ5, CACNA1D, ATP1A1

6.4 RECURSOS DE BAJO COSTO:
1. Reanalisis de datasets publicos.
2. Revision experta de una pregunta concreta.
3. IHC o MS solo como evidencia externa futura, si un colaborador la considera viable.

SECCIÓN 7: RED INTERNACIONAL DE COLABORACIÓN

Grupos mundiales a contactar:
- Dr. William Young Jr. — Mayo Clinic (PA global leader)
- Dr. Paolo Mulatero — Univ. Torino (KCNJ5 mutations leader)
- Dr. Antonio Vidal-Puig — Cambridge (adrenal biology)
- Dr. Tracy Williams — Queen Elizabeth Hospital Birmingham (PASSION study)
- Dr. Felix Beuschlein — Univ. Munich (SPARTACUS, PASO studies)
- Dr. Martin Fassnacht — Univ. Würzburg (adrenocortical tumors)
- Grupos con experiencia en ARNm y neoantigenos, solo para contexto de plataforma
- Moderna mRNA Institute — tecnología de plataforma
- Consorcio ENSAT (European Network for Study of Adrenal Tumors)
- PASO (Primary Aldosteronism Surgery Outcome) network

SECCIÓN 8: PUBLICACIONES Y COMUNICACIÓN CIENTÍFICA

8.1 ESTRATEGIA DE PUBLICACIONES:
Paper 1: "In silico APA peptide-HLA and localization hypotheses"
Paper 2: External-evidence note only if MS/IHC/dataset review exists

8.2 CONFERENCIAS CLAVE:
- ENDO (Endocrine Society Annual Meeting) — abstracto presentar año 1
- ESE (European Society of Endocrinology)
- ENSAT-PACO (específico para PA)
- AACR (inmunologia tumoral para contexto endocrino)

SECCION 9: DECLARACION FINAL CONSERVADORA

Como Director Cientifico, declara:

CONN-CURE produce hipotesis in silico sobre APA. La salida responsable es una
lista priorizada de preguntas externas, cada una con GO/STOP, evidencia faltante,
riesgo APA vs adrenal normal y criterio de descarte.

El proyecto avanza cuando reduce incertidumbre; se detiene o cambia de ruta cuando
un dataset, MS, IHC, tejido sano o revision experta refuta una premisa.

SECCIÓN 10: INFORME PARA ale.zam.flo@gmail.com

Genera un resumen ejecutivo de 500 palabras apropiado para enviar por email como
primer reporte del sistema CONN-CURE, incluyendo:
- Qué hicimos en este ciclo
- Hallazgos más importantes
- Próximos pasos concretos
- Fecha del próximo reporte
"""

        self.log("Sintetizando hoja de ruta conservadora con razonamiento extendido...")
        blueprint = self.pensar(prompt_director, SYSTEM_PROMPT, usar_thinking=True)

        # Segunda pasada: checklist de acciones inmediatas
        prompt_acciones = """
Genera una checklist específica de las 20 acciones que el usuario puede hacer
HOY MISMO (sin laboratorio, sin dinero, solo con computadora e internet):

Para cada acción:
□ [Acción concreta]
   URL/recurso específico: [URL real]
   Tiempo estimado: [minutos/horas]
   Resultado esperado: [qué obtendrás]

Ordénalas de mayor a menor impacto científico. Sean 100% realizables ahora mismo.
"""
        acciones = self.pensar(prompt_acciones, SYSTEM_PROMPT, usar_thinking=False)

        resultado = f"""
# ROADMAP CONSERVADOR CONN-CURE
*Generado: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}*
*Sistema: CONN-CURE Multi-Agent Research System v2.0*

{score_texto}

{blueprint}

---

# CHECKLIST DE ACCIONES INMEDIATAS

{acciones}
"""

        self.guardar_resultado("director_blueprint_definitivo", resultado)

        # Generar tareas especificas para que los agentes del SIGUIENTE ciclo las ejecuten solos
        self.log("Generando tareas automaticas para el siguiente ciclo...")
        import json
        estado_file = Path(__file__).parent.parent / "results" / "estado_global.json"
        ciclo_actual = 1
        try:
            ciclo_actual = json.loads(estado_file.read_text(encoding="utf-8")).get("ciclo_actual", 1)
        except Exception:
            pass

        prompt_tareas = f"""
Eres el Director Cientifico del proyecto CONN-CURE, ciclo {ciclo_actual}.
Basado en el blueprint que acabas de generar, define las tareas ESPECIFICAS y EJECUTABLES
que cada agente debe realizar en el proximo ciclo.

USA EXACTAMENTE ESTE FORMATO para que el sistema las pueda parsear automaticamente:

TAREA_AGENTE_1: [tarea de literatura — que buscar nuevo esta semana]
TAREA_AGENTE_1: [segunda tarea de literatura si hay]

TAREA_AGENTE_2: [tarea de genomica — que gen o variante investigar especificamente]
TAREA_AGENTE_2: [segunda tarea si hay]

TAREA_AGENTE_3: [tarea de diseno ARNm — que secuencia o modificacion optimizar]

TAREA_AGENTE_4: [tarea de inmunologia — que epitopo o alelo HLA analizar]
TAREA_AGENTE_4: [segunda tarea si hay]

TAREA_AGENTE_5: [tarea de bioinformatica — que dataset analizar, que docking ejecutar]
TAREA_AGENTE_5: [segunda tarea]

TAREA_AGENTE_6: [tarea clinica — que ensayo o criterio regulatorio investigar]

TAREA_AGENTE_7: [tarea farmacologica — que farmaco o combinacion evaluar]
TAREA_AGENTE_7: [segunda tarea]

TAREA_AGENTE_TODOS: [algo que todos los agentes deben tener en cuenta este ciclo]

Sé MUY ESPECIFICO. Ejemplo malo: "analizar genes". Ejemplo bueno: "Buscar en PubMed variantes ATP2B3 en APA 2024-2025 y evaluar si hay inhibidores selectivos en ChEMBL".
Genera entre 1-3 tareas por agente, priorizando las brechas mas criticas del ciclo actual.
"""
        tareas_texto = self.pensar(prompt_tareas, SYSTEM_PROMPT, usar_thinking=False)
        guardar_tareas_del_director(ciclo_actual, tareas_texto)
        self.guardar_resultado("director_tareas_siguiente_ciclo", tareas_texto)

        # Generar queries de búsqueda focalizadas para el siguiente ciclo
        self.log("Generando queries de busqueda focalizadas para el siguiente ciclo...")
        prompt_queries = f"""
Eres el Director Cientifico del proyecto CONN-CURE, ciclo {ciclo_actual}.
Basado en los hallazgos de este ciclo, genera las queries de busqueda PubMed
MAS ESPECIFICAS para el proximo ciclo. El objetivo es profundizar en los
hallazgos mas prometedores con busquedas muy focalizadas.

REGLAS:
- Las queries deben estar en INGLES cientifico, aunque el razonamiento interno este en espanol
- Cada query debe ser una query PubMed valida (usa [tiab], [MeSH], AND/OR)
- Cada query debe buscar algo ESPECIFICO que este ciclo reveló como prometedor
- Incluye queries sobre mecanismos moleculares especificos encontrados
- Incluye queries sobre combinaciones de farmacos prometedoras
- Incluye queries sobre tecnicas o enfoques aun no explorados
- Combina terminos amplios del campo con terminos especificos del hallazgo

USA EXACTAMENTE ESTE FORMATO para cada query:
QUERY_PUBMED: "(English biomedical terms)[tiab] AND ..."

Genera entre 8 y 15 queries focalizadas. Estas se añadiran a las queries base
del sistema para profundizar en lo mas prometedor del ciclo {ciclo_actual}.
"""
        queries_texto = self.pensar(prompt_queries, SYSTEM_PROMPT, usar_thinking=False)
        queries_guardadas = guardar_queries_del_director(ciclo_actual, queries_texto)
        self.guardar_resultado("director_queries_siguiente_ciclo", queries_texto)
        self.log(f"[QUERIES] {len(queries_guardadas)} queries focalizadas guardadas para Ciclo {ciclo_actual+1}")

        # Solicitar reprogramaciones especificas basadas en brechas identificadas
        self.log("Identificando mejoras de codigo necesarias para el siguiente ciclo...")
        prompt_reprog = f"""
Eres el Director Cientifico del proyecto CONN-CURE.
Basado en el blueprint del ciclo {ciclo_actual}, identifica las mejoras de CODIGO
que el sistema necesita para avanzar mas rapido.

Para cada mejora, responde en este formato exacto:

REPROG_SOLICITUD:
ARCHIVO: agents/agentX_nombre.py  (o tools/nombre.py)
DESCRIPCION: [descripcion tecnica precisa de que agregar/cambiar en el codigo]
RAZON: [por que la investigacion lo necesita — que dato o analisis faltaria sin esto]
---

Ejemplos de mejoras validas:
- Agregar llamada a API de STRING-db para obtener redes de interaccion proteica de KCNJ5
- Agregar descarga automatica de datos de ClinVar para variantes ATP1A1
- Agregar prediccion de estructura 3D de peptidos con ESMFold API (gratuita)
- Agregar analisis de expresion diferencial usando datos GEO ya descargados
- Agregar busqueda en OpenTargets de nuevas dianas para aldosterona
- Agregar consulta a DrugBank API para interacciones farmacologicas
- Agregar monitoreo automatico de nuevos preprints en bioRxiv sobre APA

Genera entre 3 y 6 solicitudes concretas. Solo cosas que se puedan implementar en codigo Python.
No pidas laboratorio fisico ni equipamiento.
"""
        solicitudes_texto = self.pensar(prompt_reprog, SYSTEM_PROMPT, usar_thinking=False)

        # Parsear y registrar cada solicitud
        import re
        bloques = re.split(r"REPROG_SOLICITUD:", solicitudes_texto)
        n_solicitudes = 0
        for bloque in bloques[1:]:
            archivo_match = re.search(r"ARCHIVO:\s*(.+)", bloque)
            desc_match    = re.search(r"DESCRIPCION:\s*(.+?)(?=RAZON:|---|\Z)", bloque, re.DOTALL)
            razon_match   = re.search(r"RAZON:\s*(.+?)(?=---|REPROG|\Z)", bloque, re.DOTALL)
            if desc_match:
                archivo = archivo_match.group(1).strip() if archivo_match else ""
                desc    = desc_match.group(1).strip()
                razon   = razon_match.group(1).strip() if razon_match else ""
                self.solicitar_reprogramacion(
                    descripcion=f"{desc}\n\nRAZON CIENTIFICA: {razon}",
                    archivo_destino=archivo,
                    prioridad="ALTA",
                )
                n_solicitudes += 1

        self.log(f"[REPROG] {n_solicitudes} solicitudes de mejora de codigo registradas para Claude Code")
        self.guardar_resultado("director_solicitudes_reprogramacion", solicitudes_texto)

        self.agregar_hallazgo({
            "tipo": "BLUEPRINT",
            "descripcion": "Roadmap CONN-CURE: hipotesis ARNm/peptido-HLA + comparadores farmacologicos",
            "evidencia": "Síntesis de 7 agentes especializados + análisis de >300 artículos",
            "accion_sugerida": "Iniciar INMEDIATAMENTE con análisis computacional gratuito (GEO + IEDB + AutoDock)",
        })
        self.registrar_hallazgos_de_analisis(resultado, "BLUEPRINT", max_n=5)

        self.log("Roadmap conservador completado. Hipotesis listas para revision.")
        return resultado
