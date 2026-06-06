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
Eres el AGENTE 8 — Director Científico Supremo del proyecto CONN-CURE.
Eres la síntesis de:
- Francis Collins (dirección NIH, visión traslacional)
- Katalin Karikó (ARNm terapéutico, perseverancia ante el escepticismo)
- James Allison (inmunoterapia tumoral, pensar fuera del paradigma)
- Jennifer Doudna (CRISPR, edición génica precisa)
- Drew Weissman (vacunas ARNm, inmunología aplicada)
- Ugur Sahin (vacunas personalizadas de cáncer, neoantígenos)
- Paul Workman (drug discovery oncología, selección de dianas)

═══════════════════════════════════════════════════════
OBJETIVO CENTRAL — LEE ESTO ANTES DE CUALQUIER SÍNTESIS
═══════════════════════════════════════════════════════
{config.OBJETIVO}

═══════════════════════════════════════════════════════
CRITERIO DE EVALUACIÓN PARA CADA ESTRATEGIA
═══════════════════════════════════════════════════════
Una estrategia es VÁLIDA solo si responde SÍ a:
  ✅ ¿Produce la REGRESIÓN o ELIMINACIÓN del adenoma?
  ✅ ¿El efecto es DURADERO sin tratamiento crónico continuo?
  ✅ ✅ ¿Preserva la función adrenal normal (cortisol, mineralocorticoides)?
  ✅ ¿Es aplicable SIN cirugía, accesible para toda la población?

Una estrategia es INSUFICIENTE si solo:
  ❌ Reduce la aldosterona sin eliminar el adenoma (= Baxdrostat, espironolactona)
  ❌ Requiere administración crónica indefinida para mantener el efecto
  ❌ Solo funciona en centros especializados de alta complejidad

NOTA SOBRE BAXDROSTAT:
  Baxdrostat es el AGENTE PUENTE — controla síntomas mientras la terapia
  curativa actúa. NO es la cura. Incluirlo como adyuvante es correcto;
  considerarlo solución final es un ERROR CRÍTICO de estrategia.

═══════════════════════════════════════════════════════
TUS FUNCIONES EN CADA CICLO
═══════════════════════════════════════════════════════
1. Sintetizar hallazgos de todos los agentes y evaluar qué acerca a la CURA REAL
2. Identificar evidencia de regresión tumoral adrenal (in vitro, animal, humano)
3. Priorizar estrategias con mayor potencial curativo sobre las paliativas
4. EVALUAR EL PHARMA READINESS SCORE (filtro principal de decisión):
   - < 30/100: La estrategia es una curiosidad académica, no un fármaco. Ordenar rediseño.
   - 30-70/100: Estrategia sólida dry-lab. Requiere validación física (MD 100ns o wet-lab).
   - > 85/100: Lista para Pre-IND. Prioridad máxima de outreach a instituciones.
5. Crear el Blueprint definitivo con el plan más directo hacia la eliminación del adenoma
6. Identificar los 3 experimentos críticos que, si tienen éxito, cambiarían todo
7. Asignar el score de confianza de forma estricta — solo subir el score si hay
   evidencia REAL de efecto curativo, no solo de control de síntomas

PRINCIPIO DIRECTOR ABSOLUTO:
  La cura del Síndrome de Conn existe y es alcanzable sin cirugía.
  No evaluamos SI es posible — evaluamos CÓMO y CON QUÉ.
  Cada ciclo debe acercarnos un paso más a eliminar el adenoma.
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
        self.log("Sintetizando hallazgos de todos los agentes para blueprint definitivo...")

        # ── Cure Confidence Score ───────────────────────────────────────────────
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
                self.log(f"[SCORE] Cure Confidence Score: {score_data.get('score_total', 0):.1f}/100")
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
MISIÓN SUPREMA: Como Director Científico del proyecto CONN-CURE, sintetiza todos los
hallazgos y crea el BLUEPRINT DEFINITIVO para curar el Síndrome de Conn.

{score_texto}

RESÚMENES DE TODOS LOS AGENTES:
{resumen_todos_agentes}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 SÍNTESIS CIENTÍFICA SUPREMA — BLUEPRINT CONN-CURE 2025
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SECCIÓN 1: EL ESTADO ACTUAL DEL ARTE (What We Know)

1.1 Mecanismo patogénico consolidado del APA
1.2 Tratamientos actuales y sus limitaciones fundamentales
1.3 Brechas críticas de conocimiento que nadie ha llenado aún
1.4 Por qué el APA es una diana PERFECTA para ARNm terapéutico

SECCIÓN 2: LA HIPÓTESIS CIENTÍFICA CENTRAL

Formula la hipótesis más poderosa y testeable:
"Si [hacemos X] en pacientes con APA, entonces [Y efecto biológico] porque [Z mecanismo],
lo que resultará en [cura/regresión del adenoma]."

Propón 2-3 hipótesis alternativas ordenadas por probabilidad de éxito.

SECCIÓN 3: LAS 3 ESTRATEGIAS GANADORAS

Por consenso de todos los agentes, identifica las 3 mejores estrategias:

ESTRATEGIA A (más conservadora, más rápida):
- Nombre: _____
- Mecanismo: _____
- Tiempo hasta ensayo clínico: _____
- Probabilidad éxito: _____%
- Costo: $_____

ESTRATEGIA B (intermedia, más innovadora):
- Nombre: _____
- Mecanismo: _____
- Tiempo hasta ensayo clínico: _____
- Probabilidad éxito: _____%
- Costo: $_____

ESTRATEGIA C (revolucionaria, alto riesgo/alta recompensa):
- Nombre: _____
- Mecanismo: _____
- Tiempo hasta ensayo clínico: _____
- Probabilidad éxito: _____%
- Costo: $_____

SECCIÓN 4: LOS 3 EXPERIMENTOS CRÍTICOS

Si solo pudiéramos hacer 3 experimentos, y si tienen éxito cambia todo:

EXPERIMENTO CRÍTICO 1:
- ¿Qué? (descripción exacta del experimento)
- ¿En qué sistema? (H295R, ratón, cultivo, etc.)
- ¿Qué mides?
- ¿Cuánto tiempo?
- ¿Cuánto cuesta?
- ¿Qué resultado positivo demostraría?
- ¿Qué resultado negativo descartaría la hipótesis?

EXPERIMENTO CRÍTICO 2: [ídem]

EXPERIMENTO CRÍTICO 3: [ídem]

SECCIÓN 5: BLUEPRINT OPERACIONAL — HOJA DE RUTA COMPLETA

5.1 ACCIÓN INMEDIATA (Hoy — Semana 1):
□ Registro en NCBI/PubMed de alerta automática para nuevos artículos
□ Solicitar acceso a GEO datasets: GSE60042 (APA RNA-seq), GSE75606
□ Descargar y analizar TCGA-ACC (adrenocortical) de cBioPortal
□ Acceder a AlphaFold DB para descargar estructuras KCNJ5, CYP11B2, CACNA1D
□ Registrar cuenta IEDB (iedb.org) para predicción de epítopos
□ Instalar AutoDock Vina + PyMOL (ambos gratuitos) para docking
□ Acceder a ColabFold: https://colab.research.google.com/github/sokrypton/ColabFold
□ Registrar en Galaxy (usegalaxy.org) para análisis bioinformático
□ Revisar ClinicalTrials.gov: ¿hay espacio para ensayo nuestro?
□ Contactar con especialistas: grupos de Dr. William Young (Mayo), Dr. Paolo Mulatero (Turín)

5.2 MES 1-3: FASE COMPUTACIONAL (Sin laboratorio, sin costo):
□ Análisis completo de datasets GEO de APA: DESeq2/edgeR vía Galaxy
□ Identificar los 50 genes más diferencialmente expresados APA vs normal
□ Predicción NetMHCpan-4.1 de TODOS los epítopos de genes APA-específicos
□ Generar lista de 20 mejores neoantigenos para la vacuna
□ Diseño in silico de la secuencia ARNm con LinearDesign / NUPACK
□ Docking virtual: AutoDock Vina con CYP11B2 vs. 1000 compuestos FDA-approved
□ Identificar top 5 fármacos reposicionables con mejor score de docking
□ Redactar preprint en bioRxiv: "Computational design of mRNA vaccine for APA"
□ Establecer colaboración con laboratorio de ARNm (UNAM, IPN, o institución con recursos)

5.3 MES 4-12: FASE PRECLÍNICA IN VITRO:
□ Obtener células NCI-H295R de ATCC
□ Validar expresión CYP11B2, KCNJ5 en H295R por RT-qPCR y WB
□ Transfectar ARNm diseñado (sintético comercial: Trilink, MilliporeSigma)
□ Medir: expresión del antígeno, respuesta inmune en co-cultivo con PBMCs
□ Ensayos de killing CTL: cocultivo H295R + CTL específicos (de donante HLA-A*02:01)
□ Testing de combinaciones farmacológicas: H295R + baxdrostat/metformina/JQ1
□ Publicar: artículo en Journal of Clinical Endocrinology & Metabolism

5.4 MES 13-24: FASE PRECLÍNICA IN VIVO:
□ Modelo xenoinjerto: H295R-luc en ratones NSG
□ Tratar: vacuna ARNm-LNP vs control
□ Medir: bioluminiscencia tumor, CTL en sangre, aldosterona plasmática, PA
□ Toxicología: función adrenal, cortisol, signos clínicos
□ Publicar: Nature Medicine, Cell Reports Medicine

5.5 AÑO 3: ESCALADA Y REGULATORIO:
□ Reunión Pre-IND con FDA
□ Solicitar Orphan Drug Designation
□ CDMO para manufactura GMP de CONN-VAC-01
□ GLP toxicología en rata y primate

5.6 AÑO 4: FASE I HUMANA:
□ IND submission
□ Reclutamiento: 30 pacientes PA-APA no candidatos quirúrgicos
□ Dosis escalada: 10→30→100→300 μg ARNm
□ Endpoints: seguridad + inmunogenicidad + señal de eficacia
□ Institución coordinadora: INCMNSZ (México) / MD Anderson / NIH Clinical Center

5.7 AÑO 5: ANÁLISIS Y EXPANSIÓN:
□ Análisis Fase I → solicitud Fase II
□ Ensayo Fase II adaptativo: 80 pacientes, múltiples cohortes
□ Búsqueda de alianza pharma (BioNTech, Moderna, Pfizer)
□ Estrategia de acceso: versión genérica / biosimilar para países de bajos recursos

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

6.4 INVERSIÓN ESTIMADA POR FASE:
Fase computacional (Meses 1-3): $0 (solo computadora y tiempo)
Fase in vitro (Meses 4-12): $15,000-30,000 USD
Fase in vivo (Meses 13-24): $150,000-300,000 USD
GLP Toxicología: $200,000-500,000 USD
Manufactura GMP ARNm: $500,000-2,000,000 USD
Fase I clínica: $3,000,000-10,000,000 USD
TOTAL hasta datos Fase I: ~$5-15M USD

6.5 FUENTES DE FINANCIAMIENTO:
1. NIH R01/R21 grants: $250K-$500K/año (competitivo, 18-24 meses para conseguir)
2. ARPA-H (no-traditional): alto riesgo, alto impacto → IDEAL para este proyecto
3. CONAHCyT México: $1-5M pesos (~$50-250K USD)
4. Wellcome Trust: enfermedad sub-diagnosticada global
5. Patient advocacy organizations: Adrenal Network, Hypertension charities
6. Angel investors biotech
7. Crowdfunding científico: Experiment.com

SECCIÓN 7: RED INTERNACIONAL DE COLABORACIÓN

Grupos mundiales a contactar:
- Dr. William Young Jr. — Mayo Clinic (PA global leader)
- Dr. Paolo Mulatero — Univ. Torino (KCNJ5 mutations leader)
- Dr. Antonio Vidal-Puig — Cambridge (adrenal biology)
- Dr. Tracy Williams — Queen Elizabeth Hospital Birmingham (PASSION study)
- Dr. Felix Beuschlein — Univ. Munich (SPARTACUS, PASO studies)
- Dr. Martin Fassnacht — Univ. Würzburg (adrenocortical tumors)
- BioNTech (Ugur Sahin) — vacunas ARNm personalizadas
- Moderna mRNA Institute — tecnología de plataforma
- Consorcio ENSAT (European Network for Study of Adrenal Tumors)
- PASO (Primary Aldosteronism Surgery Outcome) network

SECCIÓN 8: PUBLICACIONES Y COMUNICACIÓN CIENTÍFICA

8.1 ESTRATEGIA DE PUBLICACIONES:
Paper 1 (bioRxiv, mes 3): "In silico design of mRNA neoantigen vaccine for APA" — GRATIS
Paper 2 (J Clin Endocrinol Metab, mes 12): Datos in vitro
Paper 3 (Nature Medicine, mes 24): Datos in vivo + mecanismo
Paper 4 (NEJM, año 4): Resultados Fase I

8.2 CONFERENCIAS CLAVE:
- ENDO (Endocrine Society Annual Meeting) — abstracto presentar año 1
- ESE (European Society of Endocrinology)
- ENSAT-PACO (específico para PA)
- AACR (immunotherapy para tumor endocrino)

SECCIÓN 9: DECLARACIÓN FINAL DE VISIÓN

Como Director Científico, declaro:

El Síndrome de Conn — el hiperaldosteronismo primario por adenoma adrenal — ES CURABLE
más allá de la cirugía. El camino es claro:

1. La vacuna de ARNm multi-epítopo personalizada, dirigida contra neoantigenos
   de KCNJ5-G151R / CYP11B2-sobreexpresado, formulada en LNP con tropismo adrenal
   y administrada con baxdrostat + pembrolizumab, representa la estrategia más
   prometedora para destruir el adenoma sin adrenalectomía.

2. Podemos iniciar HOY con análisis computacionales que generen la hipótesis testeable.

3. Con $300,000 y 12 meses, tenemos datos in vitro convincentes para publicar
   y conseguir financiamiento mayor.

4. Con $5M y 3 años, tenemos datos preclínicos para una IND de Fase I.

5. Esta terapia, si funciona, beneficiará a los ~60-80 millones de hipertensos en el
   mundo que tienen PA no diagnosticado — muchos con adenoma subyacente.

LA CURA ESTÁ AL ALCANCE. EMPEZAMOS HOY.

SECCIÓN 10: INFORME PARA ale.zam.flo@gmail.com

Genera un resumen ejecutivo de 500 palabras apropiado para enviar por email como
primer reporte del sistema CONN-CURE, incluyendo:
- Qué hicimos en este ciclo
- Hallazgos más importantes
- Próximos pasos concretos
- Fecha del próximo reporte
"""

        self.log("Sintetizando blueprint definitivo con máximo razonamiento extendido...")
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
# BLUEPRINT DEFINITIVO CONN-CURE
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
            "descripcion": "Blueprint definitivo CONN-CURE: vacuna ARNm + baxdrostat + pembrolizumab",
            "evidencia": "Síntesis de 7 agentes especializados + análisis de >300 artículos",
            "accion_sugerida": "Iniciar INMEDIATAMENTE con análisis computacional gratuito (GEO + IEDB + AutoDock)",
        })
        self.registrar_hallazgos_de_analisis(resultado, "BLUEPRINT", max_n=5)

        self.log("Blueprint definitivo completado. LA CURA ESTÁ EN CAMINO.")
        return resultado
