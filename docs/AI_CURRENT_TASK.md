# AI_CURRENT_TASK

## 2026-06-10 - Claude (CLAUDE_SOLO): WET-LAB SPEND de-risk audit (triple-replicacion + matriz)

De-risk antes de gastar en lab. NO cura, NO lab-ready, cada candidato con kill criterion.
- Datasets: GSE64957 (modelo) + GSE156931 + GSE60042 ACTIVOS y NO vacios.
  Triple-replicacion REAL. CYP11B2 sanity PASS en los 3 (control biologico).
  NUEVO `branches/apa_predictive_model/dataset_manifest.json`.
- NUEVO `branches/apa_predictive_model/derisk.py` -> `docs/WETLAB_SPEND_DECISION_MATRIX`
  .{md,csv,html}: por candidato evidencia a favor/en contra, replicacion, superficie,
  riesgos, experimento MAS BARATO, criterio de MUERTE, criterio GO, riesgo de
  desperdiciar plata (LOW/MED/HIGH). lab_ready=False en todos.
- Veredicto: HTR4 = unico riesgo LOW (vale el IHC barato primero). Muertos:
  AGTR1, CACNA1D (DISCORDANTES entre datasets), ATP1A1/CXCR4/NCAM1 (off-target alto).
  Ningun piloto pagado caro justificado. Peptido-HLA: NO gastar en T-cell hasta MS
  de presentacion natural.
- Consistencia: corregido APA_PREDICTIVE_MODEL.md y WETLAB_READINESS_GAP_ANALYSIS.md
  (ya no "single dataset/not_available"; triple-replicacion activa). RESUELTO el
  conflicto de merge que estaba en este archivo.
- Tests: NUEVO tests/test_wetlab_derisk.py. pytest 147 OK, smoke 11 tabs.

multiagente_conn intacto. Reglas duras respetadas.

---

## 2026-06-16 - Claude (CLAUDE_SOLO): proyecto ABIERTO + responder correo (BLOQUEADO en input)

Decision del usuario (informada): abrir CONN-CURE sin patente (provisional USPTO NO
presentada). Ver AI_DECISIONS #15. Creado dossier abierto
`04_OUTREACH_CIENTIFICO/MADSON/03_DOSSIER_TECNICO_ABIERTO.md` (secuencias+scores+metodo).

CORREO IDENTIFICADO: NO era Madson. Es la **Primary Aldosteronism Foundation**
(Michael McGowan) respondiendo al formulario "Contact Us" (referido por Grim);
deriva a **John Giacona** (research coordinator), que contactara. Hand-off calido.

HECHO ESTA SESION (continuacion):
- NUEVO `04_OUTREACH_CIENTIFICO/PAF_FOUNDATION/`: 01_correo_entrante (archivado),
  02_respuesta_christian_2026-06-16.md (carta EN, lista para Reply-All), generador +
  03_DOSSIER_TECNICO_ABIERTO.pdf (9.4KB, generado OK con reportlab).
- DISCREPANCIA NYILLNVLL RESUELTA: = ATP1A1-L104R (confirmado en stability_proxy.py,
  ligand_cross_check, candidate_portfolio.json, README estado). El sequence_listing de
  la provisional (CACNA1D) era TYPO; moot porque se abandona la patente. Dossier corregido.

SIGUIENTE PASO (cuando el usuario confirme):
1. Enviar: Gmail -> abrir correo de McGowan -> Responder a todos (mantiene a Giacona) ->
   pegar cuerpo de 02_respuesta + adjuntar 03_DOSSIER_TECNICO_ABIERTO.pdf.
2. Opcional: version "todo" con pLDDT/RMSD por candidato + sub-scores por dimension
   (viven en 02_CONFIDENCIAL_TRADE_SECRET/ y _TOOLS/risk_calibration/results/).
3. Opcional: reubicar el dossier abierto a 03_PUBLICO_NO_CONFIDENCIAL/ (es reusable,
   hoy el .md esta en MADSON/ y el .pdf en PAF_FOUNDATION/).

---

## 2026-06-09 - Claude (CLAUDE_SOLO): Evidence Matrix en la GUI (resultados desde la interfaz)

Diagnostico: la tabla rica del modelo APA (6 ejes/why/next-evidence) vivia en
archivos JSON/CSV/HTML/MD, NO en la interfaz (el panel solo volcaba texto).
Corregido (conservador, sin tocar gates/scoring/multiagente_conn):

* `validate.py`: nuevos campos `why_status` (por que ese estado) y
  `why_not_primary` por candidato. `report.py` CSV incluye why_status.
* `gui/candidate_factory_panel.py` reescrito: TABLA Evidence Matrix (ttk.Treeview)
  con los 6 ejes + Estado + lab_ready=False; clic en fila -> detalle (por que /
  por que no primary / evidencia que falta). Botones: Ejecutar cartera, Re-ranking
  APA (corre el modelo), Refrescar matriz, Abrir reporte HTML, Abrir ficha, Ayuda
  bilingue (ES+EN, explica que NO prueba: no lab-ready/seguro/cura). Recordatorio
  conservador siempre visible. Coexiste con el patch V35 (self.status/self.text).
* Ayuda usa Text (no Notebook) -> no rompe el contrato de notebooks.
* Test Fase 3: `test_evidence_matrix_panel_is_conservative` (sin afirmaciones
  inseguras; declara lab_ready=False).

Verif: pytest 91 OK; smoke 10 tabs; guard 12 PASS. NO se cambio lab_ready ni se
elimino el modelo APA ni el layout del mapa.

### Update (mismo dia): Roles de investigacion + indicador de modelo

* NUEVO branches/research_roles/roles.py: 5 roles (Scout/Gatekeeper/Reviewer/
  Reporter/QA) mapeados a pasos computacionales REALES existentes; cada uno declara
  que HACE y que NO prueba. No autonomo.
* NUEVO gui/research_roles_panel.py (pestana "🧩 Roles"): ejecuta cada paso desde
  la interfaz con salida en vivo (threaded), INDICADOR claro de estado del modelo
  ("entrenado el <fecha>, en segundos, no queda corriendo"), ayuda bilingue.
* main_window registra la pestana (11 tabs). Test conservador de roles.
* Verif: pytest 92 OK; smoke 11 tabs; guard 12 PASS.

PUNTOS DEBILES detectados (honestos, NO resueltos por software):

1. cross_dataset = not_available (1 solo dataset) -> el mejor hallazgo seria
   confirmar HTR4 en un 2do dataset independiente. 2) HTR4 superficie = annotated
   (HPA no la confirma) -> falta IHC. 3) Universo = solo 12 genes-semilla -> el
   mejor hallazgo podria estar FUERA (barrido surfaceome genome-wide del matrix
   completo de GSE64957, pendiente). 4) off-target = tabla curada, no consulta
   dinamica full GTEx.

---

## 2026-06-09 - GPT: Fase A research_workflows scaffold implementado

Se implemento el nucleo minimo opt-in `research_workflows/` pedido en PROMPT 1.

### Creado

* `research_workflows/README.md`
* `research_workflows/__init__.py`
* `research_workflows/shared/__init__.py`
* `research_workflows/shared/constants.py`
* `research_workflows/shared/guards.py`
* `research_workflows/shared/schema.py`
* `research_workflows/shared/evidence_ledger.py`
* `research_workflows/shared/status.py`
* `research_workflows/shared/adapters.py`
* `research_workflows/shared/profile_runner.py`
* 8 perfiles JSON en `research_workflows/profiles/`
* `research_workflows/reports/evidence_ledger.csv`
* `research_workflows/reports/summary.json`
* `tests/test_research_workflows_core.py`
* `docs/AI_HANDOFF_RESEARCH_WORKFLOWS_PHASE_A.md`

### Reglas mantenidas

* `multiagente_conn/` no tocado.
* `branches/` no tocado.
* GUI no tocada.
* `dynamic_map/` no tocado.
* No se genero evidencia cientifica nueva.
* No se generaron candidatos nuevos.
* `lab_ready` se fuerza a `False` en `research_workflows/shared/guards.py`.
* Perfiles no implementados devuelven `NOT_IMPLEMENTED` o `DATA_GAP_BLOCKED`.

### Comandos esperados

```bash
python -m research_workflows.shared.profile_runner --profile BASELINE_SAFE
python -m research_workflows.shared.profile_runner --profile DATASET_HUNTER
pytest tests -q
```

### Limitacion de esta sesion

La implementacion se hizo via conector GitHub, no desde un clon local. No se pudo ejecutar realmente `git status`, `pytest tests -q` ni los comandos CLI desde este entorno. Deben correrse localmente por Codex/Claude.

### Siguiente paso

FASE B: Dataset Hunter real. Debe descargar/leer un dataset APA-vs-normal verificable, clasificar muestras, mapear probes a genes, calcular `log2FC` real y alimentar `branches/apa_predictive_model/examples/second_apa_dataset.csv` solo con valores reales.

---

## 2026-06-09 - Claude (CLAUDE_SOLO): fixes UX honestidad + ficha HTR4 + scout 2do dataset online

Sobre el APA Predictive Model:

* 3 fixes UX (GPT, "parece lab-ready"): (1) global_hypothesis_summary en
  status_builder = best HTR4 / reserva MC2R / control CYP11B2 / lab_ready 0
  (reconcilia el best inconsistente). (2) peptide_hla primary -> 0 +
  primary_computational (los 3 de feasibility alta van a reserva; siguen
  bloqueados por MS). (3) GUI: "Seguridad: verde X" -> "Off-target sub-gate ...
  (NO = candidato seguro)".
* NUEVO dossier.py: ficha evidence-debt por candidato (existe/falta/mataria/
  subiria/experto/respaldo). HTR4 lider condicionado. No confidencial. ->
  reports/candidate_dossiers.md.
* NUEVO fetch_second_dataset.py: Dataset Scout ONLINE (NCBI eutils en vivo, no se
  desactualiza). Hallazgo honesto: no hay un 2do APA-vs-adrenal-normal limpio
  disponible online (los resultados son tumores adrenocorticales amplios/miRNA)
  -> el 2do dataset es brecha REAL de evidencia externa, no fix de software.
  cross_dataset queda not_available hasta procesar uno. CLI: --scout / --second-template.

NO se construyo la v2 completa de GPT (target_universe_expander + 11 agentes):
seria codigo superficial meterla toda de golpe; queda como roadmap para iterar.
LIMITE honesto reiterado: no existe "modelo 100% fiable / lab-ready"; el sistema
da hipotesis priorizada para revision experta.

Verif: pytest 90 OK; smoke 10 tabs; guard 12 PASS. multiagente_conn intacto.

---

## 2026-06-08 - Claude (CLAUDE_SOLO): NUEVO branches/apa_predictive_model (capa re-ranking)

Capa que faltaba (idea GPT): modelo predictivo APA vs adrenal normal que reordena
candidatos. Construido como modelo TRANSPARENTE (regresion logistica L2 regularizada,
leave-one-patient-out CV) sobre GSE64957. NO valida para lab; tope GREEN_COMPUTATIONAL.

* `branches/apa_predictive_model/`: data_loader (parsea GSE64957 por-muestra),
  model (LOGO-CV, coeficientes), validate (6 ejes de GPT + estado), report
  (summary.json/csv/html + build_branch_status que LEE cache), **main** (CLI).
* Resultado real: CV AUC ~0.90; CYP11B2 +0.91 (sanidad biologica), CACNA1D -0.41.
  Re-ranking: RED=5 AMBER=6 EXPERT_REVIEW=1 (HTR4) GREEN_COMP=0 lab-ready=0.
* Integrado como SUBMODULO de candidate_factory en status_builder (data-level, sin
  tocar layout del mapa). Paso ejecutable: Teranostica -> Centro de Procesos -> "7.
  Re-ranking predictivo APA". reports/ gitignored (se regeneran).
* Doc: docs/APA_PREDICTIVE_MODEL.md. Tests: tests/test_apa_predictive_model.py (5).

Update (mismo dia): eje CROSS-DATASET real (cross_dataset.py): confirmed/discordant/
weak/not_available comparando con un 2do dataset (plantilla via
`--second-template`); sin 2do dataset = not_available (honesto, ya no el falso
"single_dataset"). Superficie ahora confirmed (HPA) / annotated (anotacion, NO HPA)
/ no / unknown: GREEN exige confirmed; EXPERT admite annotated (HTR4 = EXPERT
CONDICIONADO, no confirmado). discordant baja el estado. Re-ranking: EXPERT=2
(HTR4, MC2R), GREEN=0, lab-ready=0.

IMPORTANTE (limite honesto): el usuario pidio "modelo 100% fiable / seguro para
laboratorio". NO es posible y NO se implemento: ningun modelo in-silico garantiza
wet-lab (eso es el laboratorio). El sistema entrega HIPOTESIS PRIORIZADA para
revision experta, nunca "validado/lab-ready". La via para mas confianza es
evidencia externa (2do dataset, IHC, MS), no una bandera de software.

Verif: pytest 89 OK; smoke 10 tabs; guard 12 PASS; modelo visible en dynamic_status.
No se toco multiagente_conn ni scoring de otras ramas. Conservador (nunca lab-ready).

---

## 2026-06-08 - Claude (CLAUDE_SOLO): limpieza de residuales V34/V35 + fix inconsistencias

Tras tu parcheo V34/V35:

* LIMPIEZA (reversible, estilo tu LIMPIAR.bat): 41 residuales de parche movidos a
  `_ARCHIVO_LIMPIEZA_PARCHES_<fecha>/` (APLICAR_*, README_V*, ZIP de parche,
  duplicados v34_*/v35_* de RAIZ -byte-identicos a gui/-, y .bak_* dispersos).
  Raiz limpia. 23 **pycache**/.pytest_cache borrados. gui/v34_*/v35_* CONSERVADOS
  (los importa CONN_CURE_GUI). La carpeta de limpieza es borrable cuando confirmes.
* FIX suite rota: `empaquetar.py` se habia perdido del working tree (lo importa un
  test) -> restaurado desde el ZIP de auditoria. Coleccion OK.
* FIX test sobre-estricto `test_visible_notebooks_are_consolidated`: ahora permite
  que los modales de AYUDA (v34_*_help, Toplevel) tengan su propio notebook; la
  app principal sigue con un solo notebook.
* FIX inconsistencia del audit (FAIL LAB_TEST_ALLOWED): `candidate_schema.py`
  generaliza el demote a `startswith("LAB-")` -> EXPERT-REVIEW-READY (sin la string
  "LAB-TEST-CANDIDATE"); `report.py` quita el contador lab_test (siempre 0).
  `v35_project_guard.py` ahora PASS=12 WARN=0 FAIL=0.
* .gitignore endurecido (*.bak_*, *ARCHIVO_LIMPIEZA**/, APLICAR_V*, README_V3*, etc.).
* FIX (review GPT): CONN_CURE_GUI.py activaba V34.3 DOS veces -> dejada UNA sola,
  despues de V35.1 (orden correcto: registra ayuda de la pestana Candidate Factory).
  Comentario de cabecera obsoleto ("v34_contextual_help_patch") corregido a V34.3+V35.1.
* FIX (review GPT): mensaje global desactualizado en status_builder
  ("Candidate Factory v1 is minimal seed-only") -> ahora dice que ya integra
  fuentes locales y que el bloqueo real es evidencia externa (MS/IHC/2o dataset).
  dynamic_status.json regenerado.

Verif: pytest 83 OK; smoke GUI 10 tabs; guard 12 PASS; launcher importa sin error. No se toco multiagente_conn
ni scoring. Conservador intacto (subtitulo "MOLECULAR", StatusStrip "Candidatos
seguros: 0"). Los `M` en V30_*/v30_research/status_builder son tus cambios V35.

---

Estado: CONN-CURE v30.2 Evidence Ingestion / Candidate Expansion implementado.

Validacion:

1. Abrir GUI -> V30 Investigacion.
2. Ejecutar `V30.2 plantillas`.
3. Llenar/copiar CSV reales en `data/v30_2_evidence/`.
4. Ejecutar `V30.2 evidencia`, `V30.2 expansion` o `V30.2 todo`.
5. Revisar `docs/V30_2_EVIDENCE_INGESTION_REPORT.md` y `docs/V30_2_CANDIDATE_EXPANSION_REPORT.md`.

Regla:

* Sin evidencia real nueva, no aparecera candidato lab-ready.


---

## 2026-06-09 - Claude (CLAUDE_SOLO): fixes UX honestidad + ficha HTR4 + scout 2do dataset online

Sobre el APA Predictive Model:
- 3 fixes UX (GPT, "parece lab-ready"): (1) global_hypothesis_summary en
  status_builder = best HTR4 / reserva MC2R / control CYP11B2 / lab_ready 0
  (reconcilia el best inconsistente). (2) peptide_hla primary -> 0 +
  primary_computational (los 3 de feasibility alta van a reserva; siguen
  bloqueados por MS). (3) GUI: "Seguridad: verde X" -> "Off-target sub-gate ...
  (NO = candidato seguro)".
- NUEVO dossier.py: ficha evidence-debt por candidato (existe/falta/mataria/
  subiria/experto/respaldo). HTR4 lider condicionado. No confidencial. ->
  reports/candidate_dossiers.md.
- NUEVO fetch_second_dataset.py: Dataset Scout ONLINE (NCBI eutils en vivo, no se
  desactualiza). Hallazgo honesto: no hay un 2do APA-vs-adrenal-normal limpio
  disponible online (los resultados son tumores adrenocorticales amplios/miRNA)
  -> el 2do dataset es brecha REAL de evidencia externa, no fix de software.
  cross_dataset queda not_available hasta procesar uno. CLI: --scout / --second-template.

NO se construyo la v2 completa de GPT (target_universe_expander + 11 agentes):
seria codigo superficial meterla toda de golpe; queda como roadmap para iterar.
LIMITE honesto reiterado: no existe "modelo 100% fiable / lab-ready"; el sistema
da hipotesis priorizada para revision experta.

Verif: pytest 90 OK; smoke 10 tabs; guard 12 PASS. multiagente_conn intacto.

---

## 2026-06-08 - Claude (CLAUDE_SOLO): NUEVO branches/apa_predictive_model (capa re-ranking)

Capa que faltaba (idea GPT): modelo predictivo APA vs adrenal normal que reordena
candidatos. Construido como modelo TRANSPARENTE (regresion logistica L2 regularizada,
leave-one-patient-out CV) sobre GSE64957. NO valida para lab; tope GREEN_COMPUTATIONAL.
- `branches/apa_predictive_model/`: data_loader (parsea GSE64957 por-muestra),
  model (LOGO-CV, coeficientes), validate (6 ejes de GPT + estado), report
  (summary.json/csv/html + build_branch_status que LEE cache), __main__ (CLI).
- Resultado real: CV AUC ~0.90; CYP11B2 +0.91 (sanidad biologica), CACNA1D -0.41.
  Re-ranking: RED=5 AMBER=6 EXPERT_REVIEW=1 (HTR4) GREEN_COMP=0 lab-ready=0.
- Integrado como SUBMODULO de candidate_factory en status_builder (data-level, sin
  tocar layout del mapa). Paso ejecutable: Teranostica -> Centro de Procesos -> "7.
  Re-ranking predictivo APA". reports/ gitignored (se regeneran).
- Doc: docs/APA_PREDICTIVE_MODEL.md. Tests: tests/test_apa_predictive_model.py (5).

Update (mismo dia): eje CROSS-DATASET real (cross_dataset.py): confirmed/discordant/
weak/not_available comparando con un 2do dataset (plantilla via
`--second-template`); sin 2do dataset = not_available (honesto, ya no el falso
"single_dataset"). Superficie ahora confirmed (HPA) / annotated (anotacion, NO HPA)
/ no / unknown: GREEN exige confirmed; EXPERT admite annotated (HTR4 = EXPERT
CONDICIONADO, no confirmado). discordant baja el estado. Re-ranking: EXPERT=2
(HTR4, MC2R), GREEN=0, lab-ready=0.

IMPORTANTE (limite honesto): el usuario pidio "modelo 100% fiable / seguro para
laboratorio". NO es posible y NO se implemento: ningun modelo in-silico garantiza
wet-lab (eso es el laboratorio). El sistema entrega HIPOTESIS PRIORIZADA para
revision experta, nunca "validado/lab-ready". La via para mas confianza es
evidencia externa (2do dataset, IHC, MS), no una bandera de software.

Verif: pytest 89 OK; smoke 10 tabs; guard 12 PASS; modelo visible en dynamic_status.
No se toco multiagente_conn ni scoring de otras ramas. Conservador (nunca lab-ready).

---

## 2026-06-08 - Claude (CLAUDE_SOLO): limpieza de residuales V34/V35 + fix inconsistencias

Tras tu parcheo V34/V35:
- LIMPIEZA (reversible, estilo tu LIMPIAR.bat): 41 residuales de parche movidos a
  `_ARCHIVO_LIMPIEZA_PARCHES_<fecha>/` (APLICAR_*, README_V*, ZIP de parche,
  duplicados v34_*/v35_* de RAIZ -byte-identicos a gui/-, y .bak_* dispersos).
  Raiz limpia. 23 __pycache__/.pytest_cache borrados. gui/v34_*/v35_* CONSERVADOS
  (los importa CONN_CURE_GUI). La carpeta de limpieza es borrable cuando confirmes.
- FIX suite rota: `empaquetar.py` se habia perdido del working tree (lo importa un
  test) -> restaurado desde el ZIP de auditoria. Coleccion OK.
- FIX test sobre-estricto `test_visible_notebooks_are_consolidated`: ahora permite
  que los modales de AYUDA (v34_*_help, Toplevel) tengan su propio notebook; la
  app principal sigue con un solo notebook.
- FIX inconsistencia del audit (FAIL LAB_TEST_ALLOWED): `candidate_schema.py`
  generaliza el demote a `startswith("LAB-")` -> EXPERT-REVIEW-READY (sin la string
  "LAB-TEST-CANDIDATE"); `report.py` quita el contador lab_test (siempre 0).
  `v35_project_guard.py` ahora PASS=12 WARN=0 FAIL=0.
- .gitignore endurecido (*.bak_*, _ARCHIVO_LIMPIEZA_*/, APLICAR_V*, README_V3*, etc.).
- FIX (review GPT): CONN_CURE_GUI.py activaba V34.3 DOS veces -> dejada UNA sola,
  despues de V35.1 (orden correcto: registra ayuda de la pestana Candidate Factory).
  Comentario de cabecera obsoleto ("v34_contextual_help_patch") corregido a V34.3+V35.1.
- FIX (review GPT): mensaje global desactualizado en status_builder
  ("Candidate Factory v1 is minimal seed-only") -> ahora dice que ya integra
  fuentes locales y que el bloqueo real es evidencia externa (MS/IHC/2o dataset).
  dynamic_status.json regenerado.

Verif: pytest 83 OK; smoke GUI 10 tabs; guard 12 PASS; launcher importa sin error. No se toco multiagente_conn
ni scoring. Conservador intacto (subtitulo "MOLECULAR", StatusStrip "Candidatos
seguros: 0"). Los `M` en V30_*/v30_research/status_builder son tus cambios V35.

---

Estado: CONN-CURE v30.2 Evidence Ingestion / Candidate Expansion implementado.

Validacion:
1. Abrir GUI -> V30 Investigacion.
2. Ejecutar `V30.2 plantillas`.
3. Llenar/copiar CSV reales en `data/v30_2_evidence/`.
4. Ejecutar `V30.2 evidencia`, `V30.2 expansion` o `V30.2 todo`.
5. Revisar `docs/V30_2_EVIDENCE_INGESTION_REPORT.md` y `docs/V30_2_CANDIDATE_EXPANSION_REPORT.md`.

Regla:
- Sin evidencia real nueva, no aparecera candidato lab-ready.
