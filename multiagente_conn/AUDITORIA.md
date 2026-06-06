# AUDITORIA.md — Mapa Completo del Sistema CONN-CURE
*Generada automáticamente: 2026-05-15 | Antes de cualquier modificación*

---

## 1. ESTRUCTURA DE ARCHIVOS

```
multiagente_conn/
├── main.py                      # Orquestador principal — ciclo, checkpoint, email
├── config.py                    # Claves API, modelos, presupuesto, objetivo científico
├── reporter.py                  # Envío de emails HTML (4 secciones ES/EN)
├── keepawake.py                 # Previene suspensión de Windows durante ciclos
├── INVESTIGACION_MEMORIA.md     # Memoria actualizada cada ciclo (leída por Claude Code)
├── INSTRUCCIONES_SETUP.md       # Guía de instalación
├── ejecutar_continuo.bat        # Launcher Windows
├── INICIAR_AGENTES.bat          # Launcher alternativo
├── requirements.txt             # Dependencias Python
├── agents/
│   ├── base_agent.py            # Clase base: cliente Anthropic, tracker de costo, hallazgos
│   ├── agent1_literatura.py     # PubMed + bioRxiv + Europe PMC + cache de artículos
│   ├── agent2_genomica.py       # UniProt + gnomAD + OpenTargets + STRING-db
│   ├── agent3_arnm.py           # Diseño ARNm multi-epítopo in silico
│   ├── agent4_inmunologia.py    # Inmunología + predicción de epítopos
│   ├── agent5_bioinformatica.py # AlphaFold + cBioPortal + GEO + IEDB/NetMHCpan
│   ├── agent6_clinico.py        # ClinicalTrials.gov + análisis regulatorio FDA
│   ├── agent7_farmacologia.py   # ChEMBL + drug repurposing
│   └── agent8_director.py       # Blueprint + tareas próximo ciclo + solicitudes reprog.
└── tools/
    ├── pubmed_api.py             # PubMed, bioRxiv, Europe PMC (NCBI E-utilities)
    ├── bio_apis.py               # APIs biológicas varias
    ├── cache_indice.py           # Cache de artículos procesados (indice_procesado.json)
    ├── queries_dinamicas.py      # Queries focalizadas generadas por Agent 8
    ├── tareas_ciclo.py           # Tareas del director → prefijo para agentes
    ├── geo_downloader.py         # Descarga datasets GEO (GSE60042, etc.)
    ├── geo_expression_analyzer.py# Análisis de expresión génica GEO
    ├── iedb_api.py               # API REST de IEDB para predicción de epítopos
    ├── iedb_mhc_predictor.py     # NetMHCpan integration
    ├── alphafold_downloader.py   # Estructuras AlphaFold de proteínas APA
    ├── opentargets_client.py     # GraphQL de OpenTargets para validación targets
    ├── chembl_drug_search.py     # ChEMBL para drug repurposing
    ├── biorxiv_monitor.py        # Monitor de preprints bioRxiv/medRxiv
    └── auto_reprogramming.py     # Auto-reprogramación: agentes → solicitudes → Claude Code
```

---

## 2. FLUJO DE EJECUCIÓN

```
python main.py --continuo
  ↓
mostrar_estimacion() — verifica presupuesto
  ↓
modo_continuo() — loop infinito cada CICLO_HORAS horas
  ↓
ejecutar_ciclo(ciclo=N)
  ├── cargar_checkpoint()     — retoma si hubo interrupción
  ├── cargar_estado_global()  — hallazgos acumulados, resumen de ciclos previos
  ├── Agente 1 (Literatura)   — siempre re-ejecuta (AGENTES_SIEMPRE_FRESCOS)
  ├── Agente 2 (Genómica)     — usa checkpoint si ya completó
  ├── Agente 3 (ARNm)         — recibe ctx["genomica"]
  ├── Agente 4 (Inmunología)  — recibe ctx["genomica"] + ctx["arnm"]
  ├── Agente 5 (Bioinformática)
  ├── Agente 6 (Clínico)
  ├── Agente 7 (Farmacología)
  └── Agente 8 (Director)     — recibe resumen de todos los agentes
  ↓
evaluar_progreso() — actualiza probabilidad, fase, hallazgos acumulados
  ↓
enviar_email_ciclo() — HTML con 4 secciones (ES natural, ES técnico, EN natural, EN técnico)
  ↓
actualizar_memoria() — escribe INVESTIGACION_MEMORIA.md
  ↓
ejecutar_auto_reprogramacion() — invoca claude -p con solicitudes pendientes
  ↓
guardar_estado_global() — persiste en results/estado_global.json
  ↓
time.sleep(CICLO_HORAS * 3600) — espera al próximo ciclo
```

---

## 3. MODELOS Y COSTOS

| Componente | Modelo actual | Precio entrada | Precio salida |
|---|---|---|---|
| Todos los agentes (primario) | claude-opus-4-7 | $15/M tokens | $75/M tokens |
| Fallback 1 (si Opus saturado) | claude-sonnet-4-6 | $3/M tokens | $15/M tokens |
| Fallback 2 (si Sonnet saturado) | claude-haiku-4-5-20251001 | $0.8/M tokens | $4/M tokens |

**Problema identificado:** Opus se usa para TODO — incluyendo búsquedas simples, validaciones y extracción de datos. Esto encarece el ciclo ~5-10x innecesariamente.

**Costo observado:** ~$30.33 en 7 ciclos (≈ $4.30/ciclo promedio, pero Ciclo 1 fue ~$10).

---

## 4. ESTADO ACTUAL (Ciclo 7)

| Métrica | Valor |
|---|---|
| Ciclos completados | 7 |
| Hallazgos acumulados | 35 |
| Fase | 2/6 — Hipótesis sólidas identificadas |
| Avance | 32% |
| Costo total estimado | ~$30 USD |
| Ciclo 7 hallazgos | **0** (problema crítico) |

---

## 5. PROBLEMA CRÍTICO: 0 HALLAZGOS EN CICLO 7

**Causa raíz identificada:** El sistema `cache_indice.py` filtra artículos ya vistos. Después de 6 ciclos con las mismas queries, el caché cubre todos los artículos disponibles. El sistema no diversifica búsquedas ni registra qué queries ya ejecutó, por lo que repite exactamente las mismas búsquedas y el caché las elimina todas.

**Evidencia:**
- `queries_dinamicas.py` guarda queries del Director, pero solo si el texto contiene `QUERY_PUBMED: "..."` — formato que Agent 8 puede no generar consistentemente
- No existe un registro de "queries ejecutadas" por ciclo
- No existe lógica de rotación de bases de datos o variación temporal

---

## 6. APIs Y FUENTES DE DATOS ACTUALES

| API | Estado | Autenticación |
|---|---|---|
| PubMed/NCBI E-utilities | Activa | Sin clave (opcional NCBI_API_KEY) |
| Europe PMC | Activa | Sin clave |
| bioRxiv/medRxiv | Activa | Sin clave |
| UniProt REST | Activa | Sin clave |
| OpenTargets GraphQL | Activa | Sin clave |
| AlphaFold EBI | Activa | Sin clave |
| ClinicalTrials.gov v2 | Activa | Sin clave |
| ChEMBL | Activa | Sin clave |
| gnomAD | Activa | Sin clave |
| GEO NCBI | Activa | Sin clave |
| IEDB REST | Activa | Sin clave |
| STRING-db | Activa | Sin clave |

**Falta:** Semantic Scholar API, ClinVar API directa, OMIM.

---

## 7. PERSISTENCIA Y ARCHIVOS DE ESTADO

| Archivo | Propósito | Problema |
|---|---|---|
| `results/estado_global.json` | Ciclo actual, hallazgos acumulados, fase | OK |
| `results/checkpoint_sesion.json` | Retomar ciclo interrumpido | OK |
| `results/gasto_acumulado.json` | Tracker de costo persistente | OK |
| `results/indice_procesado.json` | Cache de artículos ya vistos | Demasiado agresivo — filtra todo |
| `results/queries_focalizadas.json` | Queries del Director para próximo ciclo | Parseo frágil |
| `INVESTIGACION_MEMORIA.md` | Contexto para Claude Code | Actualizado cada ciclo |
| `results/pending_reprogramming.md` | Solicitudes de mejora de código | Limpiar tras cada ciclo |

---

## 8. LO QUE FALTA (GAPS IDENTIFICADOS)

**Código (implementable sin laboratorio):**
- [ ] Memoria persistente inteligente con registro de queries ejecutadas
- [ ] QueryDiversifier con rotación de fuentes y variación temporal/temática
- [ ] Agente genómico real con análisis de GEO datasets
- [ ] Módulo bioinformático (NetMHCpan real, IEDB estructurado, AlphaFold comparativo)
- [ ] Diseñador de vacuna mRNA in silico con scoring
- [ ] Dashboard HTML en tiempo real
- [ ] Optimización de modelos (Haiku para búsqueda, Sonnet para síntesis)
- [ ] README bilingüe + SCIENCE.md para GitHub

**Laboratorio (no implementable con IA sola):**
- [ ] Validación in vitro en NCI-H295R
- [ ] Docking molecular con AutoDock Vina (local)
- [ ] Xenoinjertos en ratones
- [ ] Ensayo clínico Fase I

---

## 9. DECISIONES DE DISEÑO A PRESERVAR

- El sistema de checkpoint/resume funciona bien — NO tocar
- El sistema de email HTML 4 secciones está bien implementado — NO tocar
- La cascada de modelos (Opus→Sonnet→Haiku) por saturación existe — MEJORAR con enrutamiento inteligente por tipo de tarea
- El cache de artículos evita reprocesar — MEJORAR con diversificación de queries
- Auto-reprogramación con `claude -p` — funciona si Claude Code CLI está instalado

---
*Auditoría completada antes de cualquier modificación. Estado congelado del sistema en Ciclo 7.*
