# CAMBIOS_IMPLEMENTADOS.md — Resumen de Mejoras v2
*Implementado: 2026-05-15 | Sobre estado del Ciclo #7*

---

## FASE 0 — Auditoría
- **Creado:** `AUDITORIA.md` — mapa completo del sistema antes de cualquier cambio
- **Diagnóstico principal:** Ciclo #7 reportó 0 hallazgos por saturación del caché de artículos sin diversificación de queries

---

## FASE 3.1 — Memoria Persistente Inteligente
- **Creado:** `modules/memory_manager.py`
- **Qué resuelve:** El problema de "0 hallazgos nuevos" — registra todas las queries ejecutadas históricamente para no repetirlas
- **Capacidades:**
  - `hallazgos_confirmados` — evidencia validada por 2+ fuentes
  - `queries_ejecutadas` — hash-indexed para búsqueda O(1)
  - `hipotesis_activas/descartadas` — árbol de razonamiento persistente
  - `datasets_procesados` — evita re-descargar GEO datasets
  - `candidatos_vacuna` — historial de diseños con scores
  - `actualizar_fin_ciclo()` — sincroniza al cerrar cada ciclo
- **Archivo de estado:** `results/memoria/estado_memoria.json`

---

## FASE 3.2 — QueryDiversifier
- **Creado:** `modules/query_diversifier.py`
- **Qué resuelve:** La causa raíz de los 0 hallazgos — garantiza queries únicas cada ciclo
- **Estrategias de diversificación:**
  - Rotación de 6 categorías temáticas (alta prioridad, mecanismo, clínica, inmunología, genómica, fármacos)
  - Rotación de 5 fuentes (PubMed, Europe PMC, bioRxiv, Semantic Scholar, ClinicalTrials)
  - Rotación de períodos temporales (2018-2020, 2020-2022, 2022-2024, 2024-2026)
  - Rotación de tipos de evidencia (reviews, clinical trials, in vitro, etc.)
  - 180+ queries únicas en banco — suficiente para 12+ ciclos sin repetir
- **Integrado en:** `agents/agent1_literatura.py`

---

## FASE 4 — Optimización de Modelos
- **Creado:** `modules/model_router.py`
- **Qué resuelve:** Costo excesivo ($0.92/llamada) por usar Opus en todo
- **Lógica de enrutamiento:**
  | Tarea | Modelo | Precio relativo |
  |---|---|---|
  | Búsqueda/extracción simple | Haiku | 1x |
  | Análisis/validación | Sonnet | ~4x |
  | Síntesis/hipótesis | Sonnet | ~4x |
  | Thinking profundo (solo Director) | Opus | ~19x |
- **Ahorro estimado:** 60-75% de costo por ciclo (de ~$4-10 a ~$1-3)
- **Integrado en:** `agents/base_agent.py` (método `pensar()` acepta `model` y `max_tokens`)
- **Tracker de costos:** desglose por modelo en cada ciclo

---

## FASE 1 — Agente de Datasets Genómicos Reales
- **Creado:** `agents/genomic_dataset_agent.py` (Agente #9)
- **Capacidades:**
  - Consulta automática de 5 datasets GEO via NCBI E-utilities
  - Análisis de mutaciones driver: KCNJ5, CACNA1D, ATP1A1, ATP2B3, CTNNB1, CYP11B2
  - Búsqueda de frecuencias reales en PubMed + ClinVar
  - Ranking de neoantígenos: score = freq × relevancia × log(artículos) × bonus_clinvar
  - Análisis con IA (Sonnet) de datos reales vs literatura
- **Integrado en:** `main.py` como Agente 9
- **Outputs:** `results/genomics/mutation_frequency_analysis.json`, `neoantigen_candidates_ranked.json`, `dataset_coverage_report.md`

---

## FASE 2 — Herramientas Bioinformáticas
- **Creado:** `modules/bioinformatics_tools.py`
- **APIs integradas:**
  - **IEDB REST API** → predicción epítopos MHC clase I y B-cell (NetMHCpan vía IEDB)
  - **AlphaFold EBI API** → estructuras 3D de KCNJ5, CYP11B2, CACNA1D
  - **OpenTargets GraphQL** → tractabilidad y enfermedades asociadas para KCNJ5, CYP11B2, CACNA1D, CTNNB1
- **Funciones clave:**
  - `predecir_epitopos_mhci()` — evalúa 9/10-mers en HLA-A*02:01, A*01:01, B*07:02
  - `descargar_estructura_alphafold()` — con caché local en `results/biotools_cache/`
  - `consultar_opentargets()` — validación de drogabilidad de dianas
  - `calcular_cobertura_poblacional()` — estimación de % poblacional cubierto

---

## FASE 5 — Diseñador de Vacuna mRNA in Silico
- **Creado:** `modules/vaccine_designer.py`
- **Pipeline completo:**
  1. `seleccionar_epitopos()` — filtra CD8+ (8-11 mers) y CD4+ (13-17 mers) de candidatos
  2. `construir_cassette_mrna()` — estructura completa con linkers AAY/GPGPG/KK
  3. `optimizar_codones()` — tabla de codones humanos optimizados
  4. `sustituir_uridina()` — N1-metilpseudouridina (reduce inmunogenicidad del ARNm)
  5. `calcular_score_vacuna()` — Score = 0.4×MHC + 0.3×PobCob + 0.2×Antigen + 0.1×Estab
- **Cassette actual:** 5'UTR + péptido señal + epítopos CD4+/CD8+ intercalados + TLR4 + 3'UTR + polyA-120nt
- **Score del candidato actual:** calculado en cada ciclo
- **Integrado en:** `main.py` — corre al final de cada ciclo
- **Outputs:** `results/vaccine_candidates/candidato_NNN_cicloNNNN.json`

---

## FASE 6 — Dashboard en Tiempo Real
- **Creado:** `dashboard/index.html`
- **Sin servidor necesario** — lee JSONs locales via `fetch()` relativo
- **Secciones:**
  - Barra de progreso de fase (1-6) con indicador visual
  - Métricas principales: hallazgos, ciclos, queries, gasto
  - Mejor candidato de vacuna con desglose de scores
  - Hallazgos más recientes (últimos 3 ciclos)
  - Datasets genómicos procesados + tabla de mutaciones
  - Timeline de ciclos completados
  - Tracker de costos por modelo
  - Hipótesis activas
- **Auto-refresh:** cada 5 minutos si la página está abierta

---

## FASE 7 — Colaboración Internacional (GitHub-ready)
- **Creado:** `README.md` — bilingüe (ES/EN), instrucciones de instalación, cómo contribuir
- **Creado:** `SCIENCE.md` — en inglés científico con hipótesis, evidencia, preguntas abiertas, tabla de epítopos candidatos

---

## INTEGRACIONES EN ARCHIVOS EXISTENTES

### `agents/base_agent.py`
- Método `pensar()` acepta ahora `model=` y `max_tokens=` para enrutamiento inteligente
- Cascada de fallback comienza desde el modelo solicitado (no siempre desde Opus)
- `kwargs_extra` pasa `thinking` y `output_config` desde model_router

### `agents/agent1_literatura.py`
- Importa `QueryDiversifier` y `memory_manager`
- Genera queries diversificadas no-repetidas antes de buscar
- Registra todas las queries ejecutadas en `estado_memoria.json`
- Las queries son dicts `{query, fuente, ciclo}` — la fuente rota cada ciclo

### `main.py`
- Agente 9 (`AgenteGenomicaDatasets`) añadido al ciclo
- `ctx["genomica_datasets"]` en el contexto compartido
- Al final de cada ciclo: `memory_manager.actualizar_fin_ciclo()`
- Al final de cada ciclo: `vaccine_designer.disenar_vacuna_candidata()`
- Al final de cada ciclo: `model_router.imprimir_resumen_costos()`

---

## ARCHIVOS NUEVOS (RESUMEN)

```
modules/
  __init__.py
  memory_manager.py        — Memoria persistente inteligente
  query_diversifier.py     — Diversificación garantizada de búsquedas
  model_router.py          — Enrutamiento Haiku/Sonnet/Opus por tipo de tarea
  bioinformatics_tools.py  — IEDB, AlphaFold, OpenTargets
  vaccine_designer.py      — Pipeline in silico de vacuna mRNA

agents/
  genomic_dataset_agent.py — Agente #9: GEO, ClinVar, análisis de mutaciones

dashboard/
  index.html               — Dashboard estático en tiempo real

README.md                  — Bilingüe para GitHub
SCIENCE.md                 — Hipótesis científicas para colaboradores
AUDITORIA.md               — Mapa completo del sistema (pre-modificación)
CAMBIOS_IMPLEMENTADOS.md   — Este archivo
```

---

## MÉTRICAS DE ÉXITO ESPERADAS

| Métrica | Antes | Esperado tras cambios |
|---|---|---|
| Hallazgos nuevos por ciclo | 0 (ciclo 7) | 5-15 |
| Costo por ciclo | ~$4-10 | ~$1-3 |
| Datasets GEO analizados | 0 reales | 5 consultados |
| Score vacuna calculado | — | Número real |
| Queries diversificadas | Mismas queries | 15+ nuevas/ciclo |
| Dashboard | No | index.html funcional |
| GitHub-ready | No | README + SCIENCE.md |
