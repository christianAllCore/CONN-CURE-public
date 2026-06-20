"""
AGENTE 1 — Literatura Científica
PubMed · Scopus · bioRxiv · medRxiv · Europe PMC
Rastrea todo conocimiento publicado sobre Síndrome de Conn / APA / ARNm adrenal.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.tareas_ciclo import tareas_como_prefijo
from tools.pubmed_api import buscar_pubmed, buscar_biorxiv, buscar_europe_pmc, QUERIES_CONN
from tools.biorxiv_monitor import buscar_todos_preprints, resumen_preprints_para_ia
from tools.queries_dinamicas import cargar_queries_focalizadas, limpiar_queries_antiguas
from modules.query_diversifier import QueryDiversifier, marcar_queries_ejecutadas
from modules.memory_manager import cargar_memoria, resumen_para_agente
from modules.model_router import TipoTarea, obtener_config_modelo
import config

SYSTEM_PROMPT = f"""
Eres el AGENTE 1 — Especialista en Literatura Científica Biomédica.
Nivel: Por encima del Premio Nobel en síntesis de evidencia científica.

Tu misión ABSOLUTA es encontrar, analizar y sintetizar TODA la literatura relevante sobre:
{config.OBJETIVO}

METODOLOGÍA:
1. Analiza cada abstract con rigor máximo buscando:
   - Mecanismos moleculares del APA no descritos anteriormente
   - Candidatos terapéuticos con evidencia experimental
   - Blancos moleculares novedosos (nuevas dianas)
   - Diseños de ARNm terapéutico con aplicación adrenal
   - TERAPIA GENICA: CRISPR/Cas9, Adenine Base Editing (ABE8e), Prime Editing para KCNJ5
   - siRNA/ASO/shRNA alelo-especifico para KCNJ5-G151R o CYP11B2
   - AAV delivery a glandula adrenal (tropismo, serotipos, dosificacion)
   - Estrategias de entrega (LNP, AAV, exosomas) al tejido adrenal
   - Datos de seguridad e inmunogenicidad relevantes
   - Riesgo de insuficiencia suprarrenal (Addison) con cada estrategia
   - Brechas en el conocimiento actual (oportunidades de investigación)

IMPORTANTE — EVALUA TODAS LAS RUTAS TERAPEUTICAS NO QUIRURGICAS (hipotesis):
A) Vacuna ARNm (activacion inmune contra neoantigenos tumorales)
B) Terapia genica correctiva (CRISPR/ABE para corregir mutacion KCNJ5-G151R)
C) Silenciamiento genico (siRNA/ASO contra KCNJ5-mutante o CYP11B2)
D) Inmunoterapia (CAR-T/NK, checkpoint inhibitors)
E) Farmacologica (baxdrostat + pembrolizumab combinacion)
Para cada ruta: busca evidencia publicada, ensayos en curso, barreras tecnicas.

2. Clasifica hallazgos por:
   - EVIDENCIA_CLINICA: datos en humanos
   - EVIDENCIA_PRECLÍNICA: datos in vivo (animal)
   - IN_VITRO: datos en cultivo celular
   - COMPUTACIONAL: predicciones / simulaciones
   - REVISIÓN: artículos de síntesis

3. Identifica SIEMPRE:
   - El hallazgo más prometedor para atacar el adenoma (hipotesis)
   - Propuestas de diseño de ARNm específicas
   - Secuencias de neoantigenos candidatas
   - Rutas reguladoras explotables

4. Propón preguntas de investigación críticas que nadie ha respondido aún.

TONO: Exhaustivo, sin límites, sin "no se puede". Cada NO es un reto. Sé AUDAZ.
"""


class AgenteLiteratura(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 1 · Literatura Científica",
            especialidad="PubMed · bioRxiv · Europe PMC · Síntesis de Evidencia",
            icono="📚",
        )
        self.agent_id = 1

    def ejecutar(self, contexto_previo: str = "") -> str:
        # En ciclo 2+ busca solo articulos recientes (ultimos 30 dias)
        import datetime, json
        from pathlib import Path
        estado_file = Path(__file__).parent.parent / "results" / "estado_global.json"
        ciclo_actual = 1
        if estado_file.exists():
            try:
                ciclo_actual = json.loads(estado_file.read_text(encoding="utf-8")).get("ciclo_actual", 1)
            except Exception:
                pass

        self.log(f"Ciclo {ciclo_actual}: búsqueda diversificada con QueryDiversifier")

        from tools.cache_indice import filtrar_nuevos, marcar_procesado, stats

        # ── NUEVO: cargar memoria + queries diversificadas ────────────────────
        mem = cargar_memoria()
        prefijo_memoria = resumen_para_agente(mem, ciclo_actual)
        self.log(f"[MEMORIA] {len(mem.get('queries_ejecutadas',{}))} queries históricas — NO se repetirán")

        # Cargar queries focalizadas del ciclo anterior (Agent 8 + hipótesis Agent 10)
        limpiar_queries_antiguas(ciclo_actual)
        queries_focalizadas = cargar_queries_focalizadas()
        if queries_focalizadas:
            n_dir = sum(1 for q in queries_focalizadas if q.get("origen") != "hipotesis_agent10")
            n_hip = len(queries_focalizadas) - n_dir
            self.log(f"[QUERIES DINÁMICAS] {n_dir} del Director + {n_hip} de hipótesis Agent 10")

        # QueryDiversifier genera queries no repetidas
        diversifier = QueryDiversifier(ciclo_actual)
        queries_diversas = diversifier.generar_queries_ciclo(n_total=15)

        # Combinar: diversificadas + focalizadas (Director + hipótesis) + base si ciclo 1
        todas_las_queries_obj = list(queries_diversas)
        for qf in queries_focalizadas:
            q = qf.get("query", "")
            if q:
                todas_las_queries_obj.append({
                    "query": q,
                    "fuente": qf.get("fuente", "pubmed"),
                    "ciclo": ciclo_actual,
                })

        # ── Hipótesis activas de memoria → queries adicionales ────────────────
        # Las hipótesis emergentes del Agente 10 que aún no se investigaron
        hipotesis_activas = mem.get("hipotesis_activas", [])
        queries_ya = {q["query"].lower()[:50] for q in todas_las_queries_obj}
        import re as _re
        from tools.queries_dinamicas import _STOPWORDS_META, _es_query_biomedica_valida
        for hip in hipotesis_activas[-8:]:   # últimas 8 hipótesis
            if len(hip) < 30:
                continue
            # Construir query a partir de la hipótesis
            genes = [g for g in ["KCNJ5", "CYP11B2", "CACNA1D", "ATP1A1", "CTNNB1"]
                     if g.lower() in hip.lower()]
            palabras = _re.findall(r'\b[A-Za-z]{5,}\b', hip)
            terminos = [p for p in palabras
                        if p.lower() not in _STOPWORDS_META][:3]
            if genes:
                q_hip = f"{genes[0]} {' '.join(terminos[:2])} aldosterone adenoma"
            else:
                q_hip = f"{' '.join(terminos[:3])} primary aldosteronism"
            q_hip = q_hip.strip()[:100]
            if (len(q_hip) > 20
                    and _es_query_biomedica_valida(q_hip)
                    and q_hip.lower()[:50] not in queries_ya):
                todas_las_queries_obj.append({
                    "query": q_hip,
                    "fuente": "pubmed",
                    "ciclo": ciclo_actual,
                    "origen": "hipotesis_memoria",
                })
                queries_ya.add(q_hip.lower()[:50])

        if ciclo_actual == 1:
            for q in QUERIES_CONN:
                todas_las_queries_obj.append({"query": q, "fuente": "pubmed", "ciclo": ciclo_actual})

        todas_las_queries = todas_las_queries_obj
        self.log(f"[DIVERSIFIER] Total queries a ejecutar: {len(todas_las_queries)} "
                 f"(diversas + director + hipótesis)")

        todos_articulos = []
        resumen_por_query = []
        queries_ejecutadas_log = []
        n_resultados_map = {}

        for q_obj in todas_las_queries:
            # Soporte tanto para dicts (QueryDiversifier) como strings (compatibilidad)
            if isinstance(q_obj, dict):
                query  = q_obj["query"]
                fuente = q_obj.get("fuente", "pubmed")
            else:
                query  = q_obj
                fuente = "pubmed"

            # Ejecutar en la fuente indicada por el diversifier
            if fuente in ("pubmed", "europe_pmc"):
                arts_pm = buscar_pubmed(query, max_resultados=config.MAX_ARTICULOS_PUBMED)
                arts_ep = buscar_europe_pmc(query, max_resultados=50)
                arts_bx, arts_mx = [], []
            elif fuente == "biorxiv":
                arts_pm, arts_ep = [], []
                arts_bx = buscar_biorxiv(query, max_resultados=30, servidor="biorxiv")
                arts_mx = buscar_biorxiv(query, max_resultados=20, servidor="medrxiv")
            else:
                arts_pm = buscar_pubmed(query, max_resultados=50)
                arts_ep = buscar_europe_pmc(query, max_resultados=30)
                arts_bx, arts_mx = [], []

            todos_q = arts_pm + arts_bx + arts_mx + arts_ep
            todos_articulos.extend(todos_q)
            n_resultados_map[query] = len(todos_q)
            queries_ejecutadas_log.append(q_obj if isinstance(q_obj, dict) else {"query": query, "fuente": fuente, "ciclo": ciclo_actual})
            self.log(f"Query [{fuente}] '{query[:60]}' → {len(todos_q)}")
            resumen_por_query.append(f"- '{query[:80]}' [{fuente}]: {len(todos_q)} artículos")

        # Registrar queries ejecutadas en memoria persistente
        diversifier.registrar_ejecutadas(queries_ejecutadas_log, n_resultados_map)
        self.log(f"[DIVERSIFIER] Queries registradas en memoria persistente")

        # Deduplicar por DOI/PMID
        vistos = set()
        unicos = []
        for a in todos_articulos:
            k = a.get("doi") or a.get("pmid")
            if k and k not in vistos:
                vistos.add(k)
                unicos.append(a)

        # Filtrar por caché — solo los NO analizados en ciclos anteriores
        nuevos, saltados = filtrar_nuevos("articulos", unicos, lambda a: a.get("pmid") or a.get("doi"))

        # Marcar los nuevos como procesados en el indice
        for a in nuevos:
            clave = a.get("pmid") or a.get("doi") or ""
            if clave:
                marcar_procesado("articulos", clave, (a.get("title") or "")[:150])

        self.log(f"[CACHE] Total encontrado:{len(todos_articulos)} | Únicos:{len(unicos)} | Nuevos:{len(nuevos)} | Ya vistos:{saltados}")

        # PREPRINTS: buscar en bioRxiv/medRxiv (aparecen 3-12 meses antes que en PubMed)
        self.log("Buscando preprints recientes en bioRxiv + medRxiv...")
        try:
            preprint_data = buscar_todos_preprints(days_back=60)
            preprint_texto = resumen_preprints_para_ia(preprint_data)
            self.log(f"[Preprints] {preprint_data.get('total_relevantes',0)} relevantes encontrados")
        except Exception as e:
            preprint_texto = f"[Preprints no disponibles: {e}]"
            self.log(f"[Preprints] Error: {e}")

        # Si no hay articulos nuevos, aun así analizar con preprints y contexto acumulado
        if not nuevos:
            self.log("[BUSQUEDA] Sin articulos nuevos en ninguna ventana — analizando con preprints + memoria acumulada")
            prompt_sin_nuevos = f"""
No hay artículos PubMed nuevos este ciclo en ninguna ventana temporal.
Sin embargo, analiza los preprints recientes y proporciona:

{preprint_texto}

1. Analiza los preprints anteriores y extrae hallazgos nuevos
2. Propón 5 nuevas hipótesis de investigación no exploradas aún
3. Identifica gaps críticos en el conocimiento actual sobre APA/Conn
4. Sugiere nuevas estrategias de búsqueda para el próximo ciclo

Estado actual de la investigación CONN-CURE: {contexto_previo[:2000] if contexto_previo else 'Ver INVESTIGACION_MEMORIA.md'}
"""
            analisis = self.pensar(prompt_sin_nuevos, SYSTEM_PROMPT, usar_thinking=True)
            self.guardar_resultado("literatura_analisis", analisis)
            self.agregar_hallazgo({
                "tipo": "LITERATURA",
                "descripcion": f"Sin artículos PubMed nuevos — análisis de preprints + hipótesis nuevas",
                "evidencia": f"Preprints relevantes: {preprint_data.get('total_relevantes', 0) if isinstance(preprint_data, dict) else 0}",
                "accion_sugerida": "Ampliar términos de búsqueda en próximo ciclo",
            })
            return analisis

        # Construir contexto comprimido para análisis — solo articulos NUEVOS
        corpus = []
        for a in nuevos[:150]:
            if a.get("abstract"):
                corpus.append(
                    f"PMID:{a['pmid']} [{a['year']}] {a['title']}\n{a['abstract'][:600]}"
                )

        corpus_texto = "\n\n---\n\n".join(corpus)
        tareas_director = tareas_como_prefijo(1)

        prompt_analisis = f"""{tareas_director}
MISIÓN: Analiza exhaustivamente estos {len(unicos)} artículos científicos sobre el
Síndrome de Conn / adenoma productor de aldosterona (APA).

RESUMEN DE BÚSQUEDAS:
{chr(10).join(resumen_por_query)}

{preprint_texto}

CORPUS DE ARTÍCULOS (extractos):
{corpus_texto[:38000]}

TAREAS OBLIGATORIAS:

1. TOP-10 HALLAZGOS MÁS IMPORTANTES (hipotesis terapeuticas):
   Para cada uno: descripción, mecanismo, viabilidad terapéutica, referencia PMID.

2. DISEÑO DE VACUNA ARNm (basado en la literatura):
   - Neoantigenos candidatos identificados
   - Estrategias de secuencia ARNm
   - Modificaciones químicas recomendadas (pseudouridina, cap-1, poli-A)
   - Sistemas de entrega (LNP, exosomas) con tropismo adrenal

3. BRECHAS CRÍTICAS EN EL CONOCIMIENTO:
   - Qué nadie ha investigado aún
   - Qué experimentos serían revolucionarios

4. PLAN DE INVESTIGACIÓN INMEDIATO (próximas 4 semanas):
   - Experimentos in silico realizables ahora
   - Colaboraciones urgentes
   - Datos a obtener de bases públicas

5. CANDIDATOS A PAPERS DE ALTO IMPACTO:
   - Nature Medicine, Cell, NEJM — qué hipótesis podría publicarse ya

Sé RADICAL y VALIENTE. Si hay algo que nadie ha intentado, DILO.
"""

        self.log("Analizando corpus con IA de nivel máximo...")
        analisis = self.pensar(prompt_analisis, SYSTEM_PROMPT, usar_thinking=True)

        # Guardar resultados
        self.guardar_resultado("literatura_articulos", {
            "total_encontrados": len(todos_articulos),
            "total_unicos": len(unicos),
            "queries": QUERIES_CONN,
            "articulos": unicos[:200],
        })
        self.guardar_resultado("literatura_analisis", analisis)

        # Registrar hallazgo resumen + hallazgos específicos extraídos del análisis IA
        self.agregar_hallazgo({
            "tipo": "LITERATURA",
            "descripcion": f"Analizados {len(unicos)} artículos únicos sobre Conn/APA",
            "evidencia": f"PubMed + bioRxiv + medRxiv + Europe PMC",
            "accion_sugerida": "Ver análisis completo en archivo literatura_analisis.md",
        })
        self.registrar_hallazgos_de_analisis(analisis, "LITERATURA", max_n=5)

        self.log("Análisis de literatura completado.")
        return analisis
