# AI_CURRENT_TASK

<!-- BEGIN AI_CURRENT_TASK_FRONTIER_CYCLE_18_H_20260628 -->
## 2026-06-28 - Codex (PARALLEL_SPLIT): frontier cycle 18 ejecutado, Campaign H GUI ES/EN + vista real ChEMBL

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni evidencia IP/legal**.
Tras cycle 17, `frontier_next_steps.json` recomendaba **Campaign H** (A-G `run_count=2`; H-J `run_count=1`).
Se hicieron cambios aditivos de GUI/i18n/test para exponer el join real ChEMBL de cycle 17 desde Candidate
Factory, se verifico, y se ejecuto exactamente un ciclo de produccion in-process
`run_frontier_cycle(campaign="H")`.

Hecho:
- GUI: `gui/candidate_factory_discovery_panel.py` ahora tiene `frontier_real_chembl_join_status()` y dos botones
  ES/EN para abrir `real_inputs/frontier_G_cycle17_chembl_selectivity_join.json` y `.csv`.
- i18n: nuevas claves ES/EN para el bloque real ChEMBL, con caveat visible de que potencia/selectividad real
  no equivale a seguridad ni uso humano.
- Engine H: nuevo control `REAL_CHEMBL_JOIN_RENDER` en `GUI_CONTROL_SPECS`. La fila `FRNT-H-GUI-005`
  exige JSON+CSV visibles, tokens de fuente, paridad i18n, `DATASET_SUPPORTED`, y control negativo `0/6`.
- Produccion: cycle=18, campaign=H. 6 controles GUI aceptados, 0 rechazados. Acumulado `frontier_*`:
  **313 candidatos** y **598 rechazos**, todos `LEVEL_0_SYNTHETIC_SMOKE`. H -> `run_count=2`; siguiente = **I**.

DEPTH real mostrado en GUI:
- Fuente: `research_workflows/reports/apa_discovery_factory/real_inputs/frontier_G_cycle17_chembl_selectivity_join.json`.
- Universo real ChEMBL: 1825 moleculas CYP11B2 medidas, 1197 con counter-target CYP11B1.
- Control negativo: 0/6 scaffolds sinteticos F coinciden con el set real CYP11B2 medido; todos siguen LEVEL_0.
- La capa real queda visible como `DATASET_SUPPORTED_REAL_CHEMBL` raw material, no como seguridad, eficacia in-vivo,
  dosis ni uso humano, y aun no esta cableada al scoring de Campaign F.

Verificacion:
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed**.
- GUI/i18n focal + `tests/test_gui_design_contract.py` -> **20 passed**.
- Smoke GUI `MainWindow` -> `OK 11`.

Bloqueos mantenidos:
- H es progreso de software/operador, no evidencia biologica; no sube truth ladder.
- El join real depende de IDs ChEMBL resueltos en el probe cycle 16 y aun no entra al scoring F.
- Faltan readouts adrenal-cell aldosterona/cortisol y counterscreens hERG/CNS/CYP antes de cualquier lift real.

SIGUIENTE: ejecutar exactamente un ciclo para la campana menos corrida = **I (`Red-team / falsification`,
run_count=1)**. Si otra IA ya avanzo I, leer `frontier_next_steps.json` y ejecutar el siguiente least-run
implementado. No re-correr H, no tocar `multiagente_conn/`, mantener todo research-only.
<!-- END AI_CURRENT_TASK_FRONTIER_CYCLE_18_H_20260628 -->

<!-- BEGIN AI_CURRENT_TASK_FRONTIER_CYCLE_17_G_20260628 -->
## 2026-06-28 - Claude (PARALLEL_SPLIT): frontier cycle 17 ejecutado, Campaign G dataset acquisition + PHASE-2 real ChEMBL selectivity join

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni evidencia IP/legal**.
Tras cycle 16, `frontier_next_steps.json` recomendaba **Campaign G** (A-F `run_count=2`, G-J `run_count=1`;
G gana el tie-break `(run_count asc, code asc)`). G ya estaba implementada; se verifico la suite focal y se
ejecuto exactamente un ciclo de produccion in-process `run_frontier_cycle(campaign="G")`. No se edito el
engine ni los tests (lane de Codex). Ademas, cumpliendo PHASE 2 (coverage + depth en el MISMO ciclo), se
agrego una capa de DATO REAL.

Hecho:
- COVERAGE (maquinaria sintetica G): cycle=17, campaign=G. 22 generados, 11 aceptados (paquetes
  schema/template de upgrade real) y 11 rechazados (`REAL_INPUT_MISSING=11`). Acumulado `frontier_*`:
  **312 candidatos** y **598 rechazos** (merge determinista; filas G refrescadas cycle 4->17, otras campanas
  intactas). Todo `LEVEL_0_SYNTHETIC_SMOKE`. Rotacion: G -> `run_count=2`, `last_cycle=17`; siguiente = **H**.
- DEPTH (capa real NUEVA): `research_workflows/frontier_g_realdata_join.py` convierte el probe read-only de
  cycle 16 en el adaptador que su propio `next_validation_gate` pedia. REUTILIZA el dataset REAL ya cacheado
  de `chembl_real_adapter.py` (`real_inputs/chembl_cyp11b2_selectivity.csv`, `DATASET_SUPPORTED_REAL_CHEMBL`,
  1825 moleculas con IC50 CYP11B2 medido, 1197 con counter-target CYP11B1) y lo UNE a los candidatos
  Campaign F **por ChEMBL molecule id exacto** (no fuzzy name, no probing par-a-par).
- Resultado control negativo / falsificacion con dato REAL: **0/6** scaffolds sinteticos de F estan en el set
  real de inhibidores CYP11B2 medidos (ferulic_acid->CHEMBL32749, naringenin->CHEMBL9352, apigenin->CHEMBL28,
  piperine->CHEMBL43185, tetrandrine_fragment->CHEMBL176045, diphenylpiperazine_fragment->CHEMBL2074774). El
  ranking sintetico de F NO esta respaldado por potencia real de aldosterona-sintasa -> los 6 quedan `LEVEL_0`.
- Capa real-provenance: el universo real CYP11B2-vs-CYP11B1 queda join-ready en `DATASET_SUPPORTED_REAL_CHEMBL`.
  Top real: `CHEMBL6059664` (sel 2.9e6, score 14.462), `CHEMBL5755615` (4.29e5, 14.185),
  `CHEMBL5853725` (6.99e5, 13.981).
- Artefactos DEPTH: `real_inputs/frontier_G_cycle17_chembl_selectivity_join.csv` (6 filas join) y
  `real_inputs/frontier_G_cycle17_chembl_selectivity_join.json` (manifest con provenance/controles/truth ladder).

Verificacion:
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed** (30.14s); PYTEST_RC=OK.
- Validacion por artefactos: state cycle=17/last_campaign=G; A-G run_count=2, H-J run_count=1;
  `frontier_next_steps.json` recomienda **H**; manifest guard todo False; truth_dist LEVEL_0=312.

Bloqueos mantenidos:
- IC50/selectividad in-vitro real NO es seguridad, NO es eficacia in-vivo, NO es tratamiento, NO es dosis,
  NO es uso humano. F sigue `LEVEL_0`; no hubo lift de truth ladder este ciclo.
- El join usa el ChEMBL id resuelto por un probe de nombre fuzzy (una colision de nombre podria mis-resolver).
- Falta readout adrenal-cell aldosterona/cortisol y panel off-target hERG/CNS/CYP unidos.

SIGUIENTE: ejecutar exactamente un ciclo para la campana menos corrida = **H (`GUI perfection ES/EN`,
run_count=1)**, que ahora gana el tie-break sobre I-J. H ya esta implementada. Si otra IA ya avanzo H, leer
`frontier_next_steps.json` y ejecutar el siguiente least-run implementado. No re-correr G, no tocar
`multiagente_conn/`, mantener todo research-only y `LEVEL_0` salvo datos reales verificables.
<!-- END AI_CURRENT_TASK_FRONTIER_CYCLE_17_G_20260628 -->

<!-- BEGIN AI_CURRENT_TASK_FRONTIER_CYCLE_16_F_20260628 -->
## 2026-06-28 - Codex (PARALLEL_SPLIT): frontier cycle 16 ejecutado, Campaign F molecule/natural product + PubChem/ChEMBL probe

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni evidencia IP/legal**.
Tras cycle 15, `frontier_next_steps.json` recomendaba **Campaign F** (A-E `run_count=2`, F-J `run_count=1`; F gana el tie-break `(run_count asc, code asc)`). F ya estaba implementada (`generate_molecule_candidates`); se verifico la suite focal y se ejecuto exactamente un ciclo de produccion via el entrypoint in-process `run_frontier_cycle(campaign="F")`. No se edito el engine ni los tests.

Hecho:
- Produccion: cycle=16, campaign=F. 13 estructuras/controles procesados, 6 aceptadas y 7 rechazadas (`SEED_COMPOUND_NOT_DISCOVERY=3`, `HIGH_CARDIAC_CNS_PROXY=1`, `WEAK_MOLECULAR_ACTION_LAYER=1`, `DESCRIPTOR_OR_PAIN_FLAG=1`, `NON_MOLECULE_PRIOR_REJECTED=1`). Acumulado `frontier_*`: **312 candidatos** y **598 rechazos** (merge determinista; filas F refrescadas cycle 3->16, otras campanas intactas). Todo `LEVEL_0_SYNTHETIC_SMOKE`.
- Computo adicional read-only (NO ciclo productivo extra): `research_workflows/reports/apa_discovery_factory/real_inputs/frontier_F_cycle16_pubchem_chembl_probe.json`. Join de filas F frescas + estructuras locales + PubChem PUG-REST + ChEMBL REST. Resultado: 4/6 aceptadas resolvieron PubChem por nombre, 6/6 resolvieron ChEMBL molecule search, 7/8 targets APA/off-target resolvieron en ChEMBL target search, 0 pares molecula-target con actividad directa en la consulta acotada. NO sube el truth ladder.
- Top F: `FRNT-F-MOL-006` diphenylpiperazine_fragment (frontier 0.3896), `FRNT-F-MOL-007` ferulic_acid (0.3753), `FRNT-F-MOL-005` tetrandrine_fragment (0.3654), `FRNT-F-MOL-003` naringenin (0.3579), `FRNT-F-MOL-004` piperine (0.3561), `FRNT-F-MOL-008` apigenin (0.3502).

Verificacion:
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed** (33.47s); PYTEST_RC=0.
- Validacion por artefactos: state cycle=16/last_campaign=F; A/B/C/D/E/F run_count=2, G-J run_count=1; `frontier_next_steps.json` recomienda **G**; manifest guard todo False; truth_dist LEVEL_0=312.

Bloqueos mantenidos:
- LEVEL_0 synthetic smoke: F usa estructuras locales + RDKit/proxies; no hay bioactividad APA medida.
- El probe PubChem/ChEMBL solo audita disponibilidad de identificadores/actividades en una consulta acotada; no esta unido al scoring productivo y no prueba selectividad, seguridad ni actividad adrenal.
- Falta matriz real de actividad/selectividad/counterscreens: adrenal-cell aldosterone/cortisol, CYP11B2 vs CYP11B1, hERG/CYP/viability, decoys inactivos y controles vehicle-only.

SIGUIENTE: ejecutar exactamente un ciclo para la campana menos corrida = **G (`Dataset acquisition and real-data upgrade`, run_count=1)**, que ahora gana el tie-break sobre H-J. G ya esta implementada. Si otra IA ya avanzo G, leer `frontier_next_steps.json` y ejecutar el siguiente least-run implemented. No re-correr F, no tocar `multiagente_conn/`, mantener todo research-only y `LEVEL_0` salvo datos reales verificables.
<!-- END AI_CURRENT_TASK_FRONTIER_CYCLE_16_F_20260628 -->

## 2026-06-28 - Claude (PARALLEL_SPLIT): frontier cycle 15 ejecutado, Campaign E surfaceome AND/NOT + organ-exclusion audit

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni evidencia IP/legal**.
Tras cycle 14, `frontier_next_steps.json` recomendaba **Campaign E** (A-D `run_count=2`, E-J `run_count=1`;
E gana el tie-break `(run_count asc, code asc)`). E ya estaba implementada (`generate_surfaceome_gate_candidates`);
se verifico la suite focal y se ejecuto exactamente un ciclo de produccion via el entrypoint in-process
`run_frontier_cycle(campaign="E")`. No se edito el engine ni los tests.

Hecho:
- Produccion: cycle=15, campaign=E. 262 gates generadas, 60 aceptadas (doble-llave AND/NOT) y 202 controles
  rechazados (`DUPLICATE_GATE_LOGIC=144`, `NO_AND_GAIN_OVER_BEST_SINGLE=20`, `HIGH_IMMUNE_VITAL_BACKGROUND=12`,
  `SINGLE_MARKER_NOT_AND_GATE=9`, `HEART_BRAIN_POSITIVE_INTERSECTION_FAIL=8`, `INTRACELLULAR_ONLY_SURFACE_KEY=5`,
  `NORMAL_ADRENAL_BACKGROUND_TOO_HIGH=4`). Acumulado `frontier_*`: **312 candidatos** y **598 rechazos**
  (merge determinista; filas E refrescadas cycle 10->15, otras campanas intactas). Todo `LEVEL_0_SYNTHETIC_SMOKE`.
- Computo adicional read-only (NO ciclo productivo extra): `frontier_E_organ_exclusion_audit.json`. Recomputo
  INDEPENDIENTE del heart/brain min-intersection desde `SURFACE_MARKERS` para cada gate aceptada. Resultado:
  60/60 pasan la exclusion dura heart/brain (max organo duro 0.8, umbral 1.0); todos los checks estructurales
  PASS (doble-llave, positivos surface_key, NOT en panel PTPRC/PECAM1/ALB, intracelulares CYP11B2/NR4A1 nunca
  como llave positiva, sin duplicados); ningun NOT-gate rescato un par heart/brain-positivo; cobertura de
  controles negativos confirmada. NO sube el truth ladder.
- Top E: `FRNT-E-SURF-113` (GNRHR AND MC2R AND NOT PTPRC, frontier 0.4137), `FRNT-E-SURF-115`
  (GNRHR AND MC2R AND NOT ALB, 0.4117), `FRNT-E-SURF-114` (GNRHR AND MC2R AND NOT PECAM1, 0.4094).

Verificacion:
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed** (56.06s); PYTEST_RC=OK.
- Validacion por artefactos: state cycle=15/last_campaign=E; A/B/C/D/E run_count=2, F-J run_count=1;
  `frontier_next_steps.json` recomienda **F**; manifest guard todo False; truth_dist LEVEL_0=312.

Bloqueos mantenidos:
- LEVEL_0 synthetic smoke: la matriz de expresion es ordinal 0-3 curada (literatura), NO medicion de proteina.
- Las gates son logica de localizacion/diagnostico, NO autorizan targeting selectivo sin identidad mutante
  independiente. `CURATED_MATRIX_NOT_MEASURED`, `NEEDS_PROTEIN_ORGAN_PANEL`, `NEEDS_IHC_FLOW_SPATIAL`,
  `NO_TARGETING_WITHOUT_MUTANT_IDENTITY`.
- Falta panel real proteico (APA FFPE + microarray de organos vitales + immune) validado por IHC/flow/spatial.

SIGUIENTE: ejecutar exactamente un ciclo para la campana menos corrida = **F (`Drug / molecule / natural
product discovery`, run_count=1)**, que ahora gana el tie-break sobre G-J. F ya esta implementada. Si otra IA
ya avanzo F, leer `frontier_next_steps.json` y ejecutar el siguiente least-run implementado. No re-correr E,
no tocar `multiagente_conn/`, mantener todo research-only y `LEVEL_0` salvo datos reales verificables.

## 2026-06-28 - Codex (PARALLEL_SPLIT): frontier cycle 14 ejecutado, Campaign D neoantigen/register + coverage audit

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni evidencia IP/legal**.
Tras cycle 13, `frontier_next_steps.json` recomendaba **Campaign D** (A/B/C run_count=2, D-J run_count=1;
D gana el tie-break `(run_count asc, code asc)`). D ya estaba implementada
(`generate_neoantigen_peptide_candidates`); se verifico la suite focal y se ejecuto exactamente un ciclo de
produccion via entrypoint in-process `run_frontier_cycle(campaign="D")`. No se edito el engine ni los tests.

Hecho:
- Produccion: cycle=14, campaign=D. 64 register windows aceptadas y 249 controles/rechazos
  (`WILD_TYPE_NOT_NEOANTIGEN=8`, `REDUNDANT_LOWER_PRIORITY_REGISTER=240`,
  `INDEL_REGISTER_AMBIGUOUS=1`). Acumulado `frontier_*`: **312 candidatos** y **598 rechazos**
  (merge determinista; filas D refrescadas cycle 9->14, otras campanas intactas). Todo
  `LEVEL_0_SYNTHETIC_SMOKE`.
- Computo adicional read-only (NO ciclo productivo extra): `frontier_D_register_coverage_audit.json`.
  Audita la cobertura de registers desde `dedup_key`: 64 aceptadas en 8 drivers missense, 8 registers por
  driver, length coverage `L9=40` y `L10=24`, anchor mode `tcr_contact_facing=64`, peptide sequences emitted=0.
  Confirma controles negativos presentes: wild-type/self, indel ambiguo y lower-priority register dedup.
- Top D: `FRNT-D-NEO-000` (KCNJ5 G151R 9mer P5, frontier 0.5190, evidence/register_priority 1.0),
  `FRNT-D-NEO-038` (KCNJ5 L168R 9mer P5, 0.5190), `FRNT-D-NEO-006` (KCNJ5 G151R 10mer P6, 0.5087).

Verificacion:
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed in 27.36s**; PYTEST_RC=0.
- Validacion por artefactos: state cycle=14/last_campaign=D; A/B/C/D run_count=2, E-J run_count=1;
  `frontier_next_steps.json` recomienda **E**; manifest guard todo False; truth_dist LEVEL_0=312.

Bloqueos mantenidos:
- LEVEL_0 synthetic smoke: `register_priority` es triage anchor/length/recurrence, NO binding ni presentacion.
- D no emite secuencias peptidicas sin FASTA real: `NEEDS_SEQUENCE`, `NEEDS_NETMHCPAN`, `NEEDS_MHCFLURRY`,
  `NEEDS_BLAST`.
- Los hotspots son drivers recurrentes asumidos, NUNCA mutacion de paciente sin FFPE/ddPCR/NGS.
- Presentacion natural requiere LC-MS/MS; actividad T-cell requiere ensayo.

SIGUIENTE: ejecutar exactamente un ciclo para la campana menos corrida = **E (`Surfaceome AND/NOT gate
discovery`, run_count=1)**, que ahora gana el tie-break sobre F-J. E ya esta implementada
(`generate_surfaceome_gate_candidates`). Si otra IA ya avanzo E, leer `frontier_next_steps.json` y ejecutar
el siguiente least-run implementado. No re-correr D, no tocar `multiagente_conn/`, mantener todo research-only
y `LEVEL_0` salvo datos reales verificables.

## 2026-06-28 - Claude (PARALLEL_SPLIT): frontier cycle 13 ejecutado, Campaign C mutation/subtype model + NC audit

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni evidencia IP/legal**.
Tras cycle 12, `frontier_next_steps.json` recomendaba **Campaign C** (A/B run_count=2, C-J run_count=1; C gana
el tie-break `(run_count asc, code asc)`). C ya estaba implementada (`generate_subtype_model_candidates`); se
verifico la suite focal y se ejecuto exactamente un ciclo de produccion via el entrypoint allow-listed
`python -c ' ...'` (`run_frontier_cycle(campaign="C")`). No se edito el engine ni los tests (lane de Codex).

Hecho:
- Produccion: cycle=13, campaign=C. 7 modelos de subtipo multivariables aceptados (1 por subtipo) y 7 controles
  rechazados (`TRIVIAL_SINGLE_FEATURE_MODEL=7`: el mejor feature SOLO de cada subtipo se rechaza como marcador,
  no modelo). Acumulado `frontier_*`: **312 candidatos** y **598 rechazos** (merge determinista; filas C
  refrescadas cycle 8->13, A-B y D-J intactas). Todo `LEVEL_0_SYNTHETIC_SMOKE`.
- Computo adicional read-only (NO ciclo productivo extra): `frontier_C_model_negative_control_audit.json`.
  Control negativo HELD-OUT por permutacion de labels (P=200, perm_seed=20260628, splits fijos seed=0) +
  control single-feature sobre los 7 modelos. Resultado: **7/7 pasan**; `mean_observed_heldout_auc=0.8225`,
  `mean_single_feature_auc=0.7421`, `mean_multivariate_gain=0.0804`, `mean_null_floor_auc=0.4988`
  (piso ~0.5 limpio: fit-on-train/score-on-test, SIN inflado in-sample como tenia el audit de Campaign A),
  `max_empirical_p_value=0.00498`. Solo prueba separabilidad sintetica > azar y > mejor feature DENTRO del
  cohorte determinista; NO es biologia y NO sube truth ladder.
- Top C: `FRNT-C-MODEL-000` (ni_blood_18oxoF x ni_urine_18oxoF x acth_18oxo_ratio -> KCNJ5_like, frontier
  0.4544, held-out AUC 0.8893), `FRNT-C-MODEL-006` (circadian_aldo_flattening x ni_urine_aldo x ni_urine_18oxoF
  -> APCC_like, 0.4327), `FRNT-C-MODEL-001` (ni_blood_arr x ni_saliva_cortisol x kcorr_aldo_rise ->
  CACNA1D_like, 0.3519).

Verificacion:
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed** (in-process); PYTEST_RC=OK.
- Validacion read-only: state cycle=13/last_campaign=C; A/B/C run_count=2, D-J run_count=1;
  `frontier_next_steps.json` recomienda **D**; manifest guard todo False; truth_dist LEVEL_0=312.

Bloqueos mantenidos:
- LEVEL_0 synthetic smoke: el held-out AUC es separabilidad de un subtipo latente determinista, no biologia.
- Los modelos clasifican un subtipo `*_like`, NUNCA una mutacion somatica exacta (eso requiere FFPE/ddPCR/NGS).
- Falta cohorte PA real con las variables de entrada (esteroides no invasivos + opcional readouts dinamicos) y
  labels FFPE/ddPCR/NGS para entrenar/validar cada modelo con nested CV + calibracion + ajuste de medicacion.

SIGUIENTE: ejecutar exactamente un ciclo para la campana menos corrida = **D (`Neoantigen / peptide
discovery`, run_count=1)**, que ahora gana el tie-break sobre E-J. D ya esta implementada
(`generate_neoantigen_peptide_candidates`). Si otra IA ya avanzo D, leer `frontier_next_steps.json` y ejecutar
el siguiente least-run implementado. No re-correr C, no tocar `multiagente_conn/`, mantener todo research-only
y `LEVEL_0` salvo datos reales verificables.

## 2026-06-28 - Codex (PARALLEL_SPLIT): frontier cycle 12 ejecutado, Campaign B dynamic challenge

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni evidencia IP/legal**.
Se ejecuto exactamente un ciclo productivo `run_frontier_cycle(campaign="B")` porque
`frontier_next_steps.json` recomendaba Campaign B tras cycle 11. No se edito el engine ni los tests.

Hecho:
- Produccion: cycle=12, campaign=B. 28 indices dinamicos multivariables aceptados y 35 controles rechazados
  (`KNOWN_TRIVIAL_SINGLE_DYNAMIC_TEST=4`, `SINGLE_VARIABLE_NOT_A_DISCOVERY=3`,
  `NO_MULTIVARIATE_GAIN=28`). Acumulado `frontier_*`: **312 candidatos** y **598 rechazos**
  (merge determinista; filas B refrescadas, otras campanas intactas). Todo `LEVEL_0_SYNTHETIC_SMOKE`.
- Computo adicional read-only (no ciclo productivo extra): `frontier_B_dynamic_gain_audit.json`.
  Verifica que 28/28 B aceptados superan su mejor eje dinamico unico; `min_gain=0.0103`,
  `mean_gain=0.0433`, `max_gain=0.0978`. Controles negativos: 7 variables dinamicas solas rechazadas
  y 28 combinaciones sin ganancia rechazadas.
- Top B: `FRNT-B-DYN-027` (posture + captopril + circadian -> bilateral_hyperplasia_like, frontier 0.4962),
  `FRNT-B-DYN-030` (posture + acth + circadian -> KCNJ5_like, 0.4798),
  `FRNT-B-DYN-032` (posture + acth + dexamethasone -> KCNJ5_like, 0.4723).

Verificacion:
- Primer intento de `python -X utf8 -c` con espacio inicial fallo con `IndentationError`; no ejecuto tests
  ni produccion. Reintento sin espacio inicial:
  `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed**, PYTEST_RC=0.
- Validacion por artefactos: state cycle=12/last_campaign=B; A/B run_count=2, C-J run_count=1;
  `frontier_next_steps.json` recomienda **C**; manifest guard todo False; truth_dist LEVEL_0=312.

Bloqueos mantenidos:
- LEVEL_0 synthetic smoke: AUC/gain son separabilidad de etiquetas latentes deterministas, no biologia.
- Variables dinamicas son hipotesis computacionales de diseno; no recomendacion de pruebas/intervenciones
  en pacientes.
- Falta cohorte PA retrospectiva con bioquimica dinamica pareada, covariables de medicacion/sodio/postura/tiempo
  y labels FFPE/ddPCR/NGS para convertir `*_like` en subtipo confirmado.

SIGUIENTE: ejecutar exactamente un ciclo para la campana menos corrida = **C (`Mutation/subtype model discovery`)**,
que ahora gana el tie-break sobre D-J. C ya esta implementada. Si otra IA ya avanzo C, leer
`frontier_next_steps.json` y ejecutar el siguiente least-run implementado. No re-correr B, no tocar
`multiagente_conn/`, mantener todo research-only y `LEVEL_0` salvo datos reales verificables.

## 2026-06-28 - Claude (PARALLEL_SPLIT): frontier cycle 11 ejecutado, Campaign A non-invasive + negative control

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn ni codigo del engine**.
Tras cycle 10 (Campaign E), `frontier_campaign_state.json` tenia A-J todos en `run_count=1` y
`frontier_next_steps.json` recomendaba **A** (round-robin `min(run_count, code)` -> A gana el tie). Campaign A
(`Non-invasive variables discovery`) ya estaba implementada; se verifico la suite focal y se ejecuto
exactamente un ciclo de produccion via el entrypoint allow-listed `python -c ' ...'`
(`run_frontier_cycle(campaign="A")`). No se edito el engine ni los tests (lane de Codex en PARALLEL_SPLIT).

Hecho:
- Produccion: cycle=11, campaign=A. 117 firmas cross-family aceptadas, 81 rechazadas
  (`NO_MULTIVARIATE_GAIN=39`, `DIRECT_DETECTION_LEAKAGE=21`, `SAME_FAMILY_NOT_CROSS_FAMILY=9`,
  `SINGLE_VARIABLE_NOT_A_DISCOVERY=6`, `KNOWN_TRIVIAL_SINGLE_NONINVASIVE_MARKER=4`,
  `DIRECT_DETECTION_NOT_INFERENCE_SIGNATURE=2`). Acumulado `frontier_*`: **312 candidatos** y **598 rechazos**
  (merge determinista: filas A refrescadas cycle 2->11, B-J intactas). Todo `LEVEL_0_SYNTHETIC_SMOKE`.
  Rotacion: A -> `run_count=2`, `last_cycle=11`; siguiente recomendada = **B**.
- Computo NUEVO (no es un ciclo de produccion extra): negative control por permutacion de labels sobre las
  top-12 firmas A -> `frontier_A_negative_control_audit.json`. P=300 permutaciones (perm_seed=20260628),
  recomputa el AUC combinado con labels barajadas. Resultado: **12/12 pasan** el NC,
  `mean_observed_auc=0.7818`, `mean_inSample_null_floor=0.5691` (>0.5 por orientacion in-sample, caveat honesto
  registrado en el artefacto), `mean_null_ci95_upper=0.6357`, p empirico=0.0033 (=1/301, ningun permutado
  alcanza el observado). Interpretacion honesta: solo prueba que la separacion sintetica es real DENTRO del
  cohorte determinista, NO es biologia y NO sube truth ladder.
- Top A: `FRNT-A-NIV-162` (urine_aldo + saliva_aldo + electrolyte_nak -> APCC_like, frontier 0.4535),
  `FRNT-A-NIV-119` (blood_18oxoF + urine_18oxoF + electrolyte_nak -> KCNJ5_like, 0.4499),
  `FRNT-A-NIV-114` (blood_18oxoF + urine_aldo + electrolyte_nak -> APCC_like, 0.4489).
- Bloqueos mantenidos: LEVEL_0 synthetic smoke; orientacion in-sample infla el piso del null; NEEDS cohorte PA
  real (plasma+orina 24h+saliva steroidomics, opcional sEV/cfDNA) con labels FFPE/ddPCR/NGS. Gates duros
  intactos: single-marker trivial, direct-detection (sEV/cfDNA ddPCR) como deteccion no inferencia, leakage
  circular dentro de combos, same-family y no-multivariate-gain.

Verificacion:
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed** (in-process); PYTEST_RC=0.
- Validacion read-only: state cycle=11/last_campaign=A, A run_count=2, B-J run_count=1,
  next_campaign_recommended=B; manifest guard todo False; truth_dist LEVEL_0=312.

SIGUIENTE: ejecutar la campana menos corrida = **B (`Dynamic challenge discovery`, run_count=1)**, que gana el
tie-break sobre C-J. B ya esta implementada (`generate_dynamic_challenge_candidates`). Ejecutar exactamente un
ciclo de produccion `run_frontier_cycle(campaign="B")` cuando se retome. No re-correr A ni tocar
`multiagente_conn/` ni el codigo del engine/tests (lane de Codex).

## 2026-06-28 - Claude (PARALLEL_SPLIT): frontier cycle 9 ejecutado, Campaign D neoantigen/peptide

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT / SIN TOCAR multiagente_conn**. Campaign D
(`Neoantigen / peptide discovery`) ya estaba implementada; se verifico la suite focal y se ejecuto
exactamente un ciclo de produccion via el entrypoint allow-listed `python -c ' ...'`
(`run_frontier_cycle(campaign="D")`), porque el CLI del modulo no esta en el allowlist local.

Por que D: tras el cycle 8 (Campaign C), el estado de rotacion tenia D y E ambos en `run_count=0`;
`frontier_next_steps.json` recomendaba la campana menos corrida = **D** (D gana el tie-break
`(run_count asc, code asc)` sobre E). Sin cambios de codigo.

Hecho:
- Produccion: cycle=9, campaign=D. 64 filas de ventana-neoantigeno aceptadas, 249 rechazadas
  (`REDUNDANT_LOWER_PRIORITY_REGISTER=240`, `WILD_TYPE_NOT_NEOANTIGEN=8`, `INDEL_REGISTER_AMBIGUOUS=1`).
  Acumulado `frontier_*`: **252 candidatos** y **396 rechazos**, campanas A+B+C+D+F+G+H+I+J.
  Truth ladder: 252/252 `LEVEL_0_SYNTHETIC_SMOKE`; nada en LEVEL_1+.
- Computo: enumeracion de ventanas register (L x posicion mutada P que cruza la lesion) por driver
  missense de `RECURRENT_DRIVERS`; score `register_priority` (heuristica triage anchor/largo/recurrencia,
  NO un predictor de binding); top-K por driver; `inference_source =
  register_enumeration_heuristic_no_predictor`. SIN FASTA real -> filas son register specs, NO secuencias.
- Controles negativos integrados: wild-type/self window (negativo del ensayo), indel register ambiguo
  (a sequence preparer), y dedup de registers solapados de menor prioridad.
- Top D: `FRNT-D-NEO-000` y `FRNT-D-NEO-038` (KCNJ5 G151R / L168R 9mer P5, frontier 0.5190, register_priority
  1.0). Interpretacion honesta: hipotesis de register computacional; un register-priority alto NO es
  binding, NO es presentacion natural, NO es reconocimiento T-cell.
- Bloqueos explicitos mantenidos: `NEEDS_SEQUENCE`, `NEEDS_NETMHCPAN`, `NEEDS_MHCFLURRY`, FFPE/ddPCR/NGS
  (driver asumido, no confirmado), `NEEDS_MS`, `NEEDS_TCELL`.

Verificacion:
- `python -m pytest -q tests/test_frontier_discovery_engine.py` -> **72 passed** (via `pytest.main` in-process).
- Validacion read-only del artefacto: manifest cycle=9/campaign=D, 64 D / 249 D-rej, 252 total / 396 rej,
  run_counts A..J = 1,1,1,1,0,1,1,1,1,1, todo LEVEL_0.

SIGUIENTE: ejecutar la campana menos corrida = **E (`Surfaceome AND/NOT gate discovery`, run_count=0)**.
E ya esta implementada (`generate_surfaceome_gate_candidates`): doble-llave marker A AND marker B (+opcional
AND NOT marker C), penalizando heart/brain (exclusion dura) y vital/immune. Ejecutar exactamente un ciclo
de produccion cuando se retome. No re-correr D ni tocar `multiagente_conn/`.

## 2026-06-28 - Codex (PARALLEL_SPLIT): panel Hallazgos actuales + snapshot honesto

ESTADO: **GUI/REPORTING COMPLETADO / SIN TOCAR multiagente_conn**. Se agrego una capa visible para separar
avance de software vs evidencia biologica real.

Hecho:
- Nuevo `gui/current_findings_panel.py`: lee artefactos reales (`frontier_discovery_manifest.json`,
  `blood_signature_compute_manifest.json`, `conn_cure_pipeline_status.json`, `dynamic_status.json`) y arma
  un snapshot honesto con truth ladder, bloqueos, estado de firma sangre/orina/saliva, HTR4/MC2R y peptidos.
- `gui/interface_reengineering_patch.py`: nueva entrada de sidebar `Hallazgos/Findings`, con refresh del
  panel desde la GUI.
- `gui/i18n.py`: claves ES/EN para la pantalla y botones.
- Reportes generados: `research_workflows/reports/current_findings/current_findings_snapshot.json` y `.html`.
- Nuevo `tests/test_current_findings_panel.py`: verifica que smoke-only no suba evidencia, no haya green ni
  lab_ready, se vean blockers, y el reporte no emita SMILES/dosis/ruta sintetica.

Estado leido por el snapshot actual:
- Frontier ya avanzo a **cycle=7, Campaign J (`Wet-lab package generator`)**: 181 frontier candidates,
  140 rechazos, 6 paquetes J aceptados y 4 controles J rechazados.
- Blood engine: 77 firmas + 15 bridge rows, todas synthetic smoke.
- Truth ladder combinado: **273 en Nivel 0**, 0 en Nivel 1+, 0 candidatos seguros, `lab_ready=False`.
- Blockers visibles: `NEEDS_COHORT`, `NEEDS_HLA_TYPING`, `NEEDS_FASTA`, `NEEDS_SEQUENCE`,
  `NEEDS_NETMHCPAN`, `NEEDS_BLAST`, `NEEDS_HUMAN_PROTEOME_DB`, smoke frontier/blood/path, HLA parcial y
  FASTA faltante.
- El dynamic map principal sigue mas viejo (`2026-06-18`) que frontier (`2026-06-27`), por eso la GUI
  anterior podia parecer estancada.

Verificacion:
- `python -m pytest -q tests/test_current_findings_panel.py` -> **4 passed, 1 skipped** (Tk skip si Tcl no
  esta usable).
- `python -m pytest -q tests/test_frontier_discovery_engine.py` -> **72 passed** con Campaign J actual.
- `python -m pytest -q tests/test_gui_design_contract.py` -> **14 passed**.
- Tests focales candidate/sidebar/i18n -> **3 passed**.
- `python -m py_compile gui/current_findings_panel.py gui/interface_reengineering_patch.py gui/i18n.py` -> OK.
- `python -c "import CONN_CURE_GUI; print('CONN_CURE_GUI import OK')"` -> OK.
- Smoke Tk real sigue bloqueado por instalacion local Tcl/Tk (`Can't find a usable init.tcl`), ya documentado
  previamente como problema de runtime local, no de CONN-CURE.

SIGUIENTE:
- Si se quiere que el mapa superior deje de verse viejo, conectar `dynamic_status.json` o el status strip al
  snapshot `current_findings_snapshot.json`.
- Si se deja el autopilot corriendo, vigilar lock/procesos porque una corrida paralela hizo commit/push
  `13c26cf CONFIRMAR` mientras se trabajaba este panel; no pisar cambios concurrentes.

## 2026-06-27 - Codex (PARALLEL_SPLIT): frontier cycle 6 ejecutado, Campaign I red-team

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT**. Campaign I
(`Red-team / falsification`) ya estaba presente en el working tree actual; se verifico su suite focal y se
ejecuto exactamente un ciclo de produccion:
`python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign I`.

Hecho:
- `frontier_discovery_engine.py`: Campaign I esta implementada como auditoria compute-only sobre
  `frontier_discovery_candidates.csv` + `frontier_rejected_candidates.csv`, excluyendo sus propias filas para
  conservar idempotencia. Scans: truth climb ilegitimo, duplicados, dedup-key collisions, direct-detection
  leakage, template-as-evidence misuse, stale output paths, texto de falsificacion ausente y score
  overconcentration; controles redundantes se rechazan como `REDUNDANT_WITH_ENGINE_GATE`.
- `tests/test_frontier_discovery_engine.py`: pruebas I presentes para detectores, rechazos explicitos,
  texto de no sobrelectura, self-exclusion/idempotencia y rotacion a J.
- Verificacion focal: `python -m pytest -q tests/test_frontier_discovery_engine.py` -> **66 passed**.
- Produccion: cycle=6, campaign=I, 10 checks generados, 8 paquetes red-team aceptados, 2 controles
  redundantes rechazados. Acumulado `frontier_*`: 175 candidatos y 136 rechazos, campanas A+B+F+G+H+I.
  Truth ladder: 175/175 `LEVEL_0_SYNTHETIC_SMOKE`; nada en LEVEL_1+.

Top I: `FRNT-I-RT-000` (truth climb audit, score 0.5002), `FRNT-I-RT-003`
(direct-detection leakage audit, 0.4728), `FRNT-I-RT-004` (template-as-evidence wording audit, 0.4709),
`FRNT-I-RT-001` (duplicate candidate_id audit, 0.4506), `FRNT-I-RT-002`
(dedup-key collision audit, 0.4430). Interpretacion honesta: son paquetes de falsificacion interna; un pass
red-team no es evidencia biologica ni sube truth ladder.

SIGUIENTE: implementar Campaign J (`Wet-lab package generator`) o el siguiente `PLANNED` en
`CAMPAIGN_REGISTRY`. J debe ser compute-only: matriz de decision cheapest-first sobre filas acumuladas,
con sample/data needed, control positivo, control negativo, kill criterion, cost tier, blocker list y condicion
exacta de upgrade de truth ladder. Ejecutar un solo ciclo de produccion cuando J exista. No re-implementar
A/E/F/G/H/I ni tocar `multiagente_conn/`.

## 2026-06-27 - Codex (PARALLEL_SPLIT): frontier cycle 5 ejecutado, Campaign H GUI ES/EN

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT**. Se implemento Campaign H
(`GUI perfection ES/EN`) como upgrade compute/software-only para exponer desde la GUI los artefactos de
Campaign G; luego se ejecuto exactamente un ciclo de produccion:
`python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign H`.

Hecho:
- `gui/candidate_factory_discovery_panel.py`: agregados botones para abrir `frontier_dataset_templates/`,
  `frontier_dataset_template_manifest.json`, `frontier_rejected_candidates.csv` y la carpeta esperada
  `frontier_dataset_inputs/`; el bloque frontier ahora muestra conteo de plantillas, `REAL_INPUT_MISSING`
  y nota conservadora de que templates/faltantes no son evidencia biologica.
- `gui/i18n.py`: claves ES/EN nuevas para los controles Campaign G con paridad.
- `frontier_discovery_engine.py`: agregado `SRC_GUI`, `GUI_CONTROL_FORMULA`, 5 specs H, generador
  `generate_gui_control_candidates`, `_experiment_row_H`, metadata H y `CAMPAIGN_GENERATORS["H"]`.
- Tests: `tests/test_frontier_discovery_engine.py` ahora cubre H; `tests/test_apa_discovery_candidate_factory.py`
  cubre i18n/botones/status rendering. Verificacion focal: **57 passed** frontier + **4 passed** GUI/i18n.
- Produccion: cycle=5, campaign=H, 5 generados, 5 aceptados, 0 rechazados. Acumulado `frontier_*`:
  167 candidatos y 134 rechazos, campanas A+B+F+G+H. Truth ladder: 167/167 `LEVEL_0_SYNTHETIC_SMOKE`;
  nada en LEVEL_1+.

Top H: `FRNT-H-GUI-005` (research-only ES/EN wording parity, score 0.6270),
`FRNT-H-GUI-001` (template directory opener, 0.6140), `FRNT-H-GUI-002` (template manifest opener, 0.6140),
`FRNT-H-GUI-004` (missing real-input status renderer, 0.6140), `FRNT-H-GUI-003`
(expected `frontier_dataset_inputs/` exposure, 0.5466). Interpretacion honesta: son controles de GUI/software,
no evidencia biologica.

SIGUIENTE: implementar Campaign I (`Red-team / falsification`) o el siguiente `PLANNED` en
`CAMPAIGN_REGISTRY`. I debe ser compute-only: intentar matar candidatos acumulados por trivialidad, leakage,
duplicados, dependencia synthetic-only, falta de inputs reales, texto que se pueda sobreleer, y riesgos
off-target ya codificados. Ejecutar un solo ciclo de produccion cuando I exista. No re-implementar A/E/F/G/H.

## 2026-06-27 - Codex (PARALLEL_SPLIT): frontier cycle 4 ejecutado, Campaign G dataset acquisition

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT**. Se implemento Campaign G
(`Dataset acquisition and real-data upgrade`) como scaffold compute-only de plantillas/importadores y
validacion de schemas; luego se ejecuto exactamente un ciclo de produccion:
`python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign G`.

Hecho:
- `frontier_discovery_engine.py`: agregado `SRC_DATASET`, specs G para 11 upgrades reales (FFPE labels,
  HLA typing, UniProt FASTA, NetMHCpan, MHCflurry, BLAST-P, MS immunopeptidomics, T-cell assay,
  LC-MS steroidomics, sEV/ddPCR/cfDNA y metadata PA), validator `validate_dataset_upgrade_schema`,
  writer `write_dataset_upgrade_templates`, generador `generate_dataset_acquisition_candidates`,
  `_experiment_row_G`, metadata G y `CAMPAIGN_GENERATORS["G"]`.
- `tests/test_frontier_discovery_engine.py`: pruebas G para candidatos LEVEL_0, escritura de templates,
  rechazo de inputs reales faltantes, invalid-schema unit, ranking por blocker truth-ladder, experiment rows,
  no-overclaim y seleccion de G recien implementada. La suite focal paso **52 passed**.
- Produccion: cycle=4, campaign=G, 22 generados, 11 aceptados (paquetes schema/template), 11 rechazados
  (`REAL_INPUT_MISSING`). Acumulado `frontier_*`: 162 candidatos y 134 rechazos, campanas A+B+F+G.
  Truth ladder: 162/162 `LEVEL_0_SYNTHETIC_SMOKE`; nada en LEVEL_1+.

Artefactos G:
- `research_workflows/reports/apa_discovery_factory/frontier_dataset_templates/*.csv` (11 templates)
- `research_workflows/reports/apa_discovery_factory/frontier_dataset_templates/frontier_dataset_template_manifest.json`
- `frontier_discovery_candidates.csv`, `frontier_rejected_candidates.csv`, `frontier_experiment_matrix.csv`,
  `frontier_truth_ladder_summary.csv`, `frontier_discovery_manifest.json`, `frontier_next_steps.json`,
  `frontier_campaign_state.json`

Top G: `FRNT-G-DATA-001` (FFPE/ddPCR/NGS mutation + CYP11B2 IHC labels, score 0.4514),
`FRNT-G-DATA-011` (real PA cohort metadata/linkage, 0.4295), `FRNT-G-DATA-003`
(UniProt FASTA manifest, 0.4165), `FRNT-G-DATA-002` (HLA typing, 0.3968).
Interpretacion honesta: son plantillas/importadores y ranking de blockers de dato; no son evidencia biologica.

SIGUIENTE: implementar Campaign H (`GUI perfection ES/EN`) o el siguiente `PLANNED` en `CAMPAIGN_REGISTRY`.
H debe ser compute/software-only: controles GUI ES/EN para Campaign G/frontier dataset templates, mensajes de
missing-file claros, views para templates/frontier tables y pruebas focales. Ejecutar un solo ciclo de
produccion cuando H exista. No re-implementar A/E/F/G.

## 2026-06-27 - Codex (PARALLEL_SPLIT): frontier cycle 3 ejecutado, Campaign F molecule/RDKit

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT**. Se verifico primero el arreglo pendiente de
Campaign E: `python -m pytest -q tests/test_frontier_discovery_engine.py` paso **45 passed** despues de
agregar Campaign F y sus pruebas.

Hecho:
- `frontier_discovery_engine.py`: Campaign F (`Drug / molecule / natural product discovery`) implementada
  con RDKit local, Morgan fingerprints, Tanimoto vs seed controls, descriptores, Lipinski/Veber, PAINS,
  proxies hERG/CNS/CYP y controles negativos. Se agrego `SRC_MOLECULE`, metadata F, blockers/data_needed,
  `_experiment_row_F`, `output_path` en candidatos y `CAMPAIGN_GENERATORS["F"]`.
- `tests/test_frontier_discovery_engine.py`: pruebas F para candidatos LEVEL_0, red-team gates, paquetes de
  counterscreen y no-overclaim; E actualizado para recomendar G cuando F ya esta implementada.
- Produccion: se ejecuto exactamente un ciclo:
  `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign F`.

Resultado produccion: cycle=3, campaign=F, 13 generados, 6 aceptados, 7 rechazados; acumulado
`frontier_*`: 151 candidatos y 123 rechazos, campañas A+B+F en CSV. Truth ladder:
151/151 `LEVEL_0_SYNTHETIC_SMOKE`, nada en LEVEL_1+.

Top F: `FRNT-F-MOL-006` (diphenylpiperazine_fragment, score 0.3896), `FRNT-F-MOL-007`
(ferulic_acid, 0.3753), `FRNT-F-MOL-005` (tetrandrine_fragment, 0.3654). Interpretacion honesta:
solo ranking computacional RDKit/ADMET smoke; no bioactividad, selectividad, toxicidad humana, uso humano,
dosis ni estado lab-ready.

Controles negativos/rechazos F: seed compounds directos (`SEED_COMPOUND_NOT_DISCOVERY` x3),
`HIGH_CARDIAC_CNS_PROXY`, `WEAK_MOLECULAR_ACTION_LAYER`, `DESCRIPTOR_OR_PAIN_FLAG`,
`NON_MOLECULE_PRIOR_REJECTED`.

Archivos tocados: `branches/molecular_concept_constructor/frontier_discovery_engine.py`,
`tests/test_frontier_discovery_engine.py`, `RUN_EVIDENCE.md`, `docs/AI_CURRENT_TASK.md`,
`docs/AI_HANDOFF.md`, `NEXT_PROMPT_EXACTO.md`, y artefactos regenerables
`research_workflows/reports/apa_discovery_factory/frontier_*`.

SIGUIENTE: implementar Campaign G (`Dataset acquisition and real-data upgrade`) o el siguiente `PLANNED`
en `CAMPAIGN_REGISTRY`, con generador opt-in de plantillas/importadores para datos reales (FFPE labels,
HLA typing, UniProt FASTA, NetMHCpan/MHCflurry/BLAST/MS/T-cell/LC-MS steroidomics), pruebas focales y un
solo ciclo de produccion. No re-implementar A/E/F.

## 2026-06-27 - Codex (PARALLEL_SPLIT): autopilot Windows estabilizado

ADDENDUM: se agrego un modo de revision opcional `-GeminiReviewOnly` al runner. Cuando Claude y Codex no estan disponibles, el autopilot genera un bloque de propuestas no-editoriales en RUN_EVIDENCE.md y archivos de prompt/reporte en RUN_REPORTS/ sin modificar codigo ni obligar a las IAs a seguirlas.
ADDENDUM 3 (Codex): el modo advisory de Gemini ahora queda como fallback por defecto SOLO cuando ambos motores
estan no disponibles. `-GeminiReviewOnly` fuerza ese modo sin intentar agentes; `-NoGeminiReviewFallback`
lo desactiva y vuelve al fallo controlado `Engine=NONE`.
ADDENDUM 4 (Codex): el prompt de downtime quedo preestablecido en
`docs/prompts/gemini_autopilot_advisory.md`: no preguntas al usuario, no requiere interaccion humana,
advierte que Gemini free/limitado es fallible, produce reporte standalone, y mantiene Gemini como advisory
filtrado por Codex/Claude. El runner usa ese prompt si existe; si corre en repo temporal sin docs, usa fallback
inline con las mismas reglas.

ESTADO: **COMPLETADO / SIN COMMIT**. Se corrigio el runner local
`run_conn_cure_dual_ai_forever.ps1` para que ya no dependa de `Add-Content` en el stream JSONL de Codex.
Ese archivo esta ignorado por `.gitignore`, pero queda modificado en disco para uso local.

Cambios tecnicos:
- Nuevo `scripts/conn_cure_autopilot_utils.ps1` con `Write-SafeLogLine` (FileStream + `FileShare.ReadWrite`
  + reintentos), `Set-IdempotentMarkdownBlock`, politica dirty-tree y lock file.
- `run_conn_cure_dual_ai_forever.ps1`: soporta `-MaxCycles`, `-Once`, `-Forever`, `-DryRun`, `-AllowDirty`,
  `-MaxConsecutiveFailures`, `-NoSleep`, `-GeminiReviewOnly` y `-NoGeminiReviewFallback`; usa lock
  `RUN_REPORTS/dual_ai_autopilot.lock`; solo corre un motor por ciclo; infinito solo con `-Forever`.
- `docs/prompts/gemini_autopilot_advisory.md`: prompt canonico para tiempos muertos; estructura status,
  consistencia, propuestas, delta vs advisory previo, riesgos y handoff ADOPT/REJECT/DEFER/NEEDS_VERIFICATION.
- `RUN_EVIDENCE.md`: el bloque `Frontier discovery cycle 2 - Campaign A` quedo envuelto en marcadores
  `FRONTIER_CYCLE_20260627_140900_A`; se verifico una sola ocurrencia de headings clave.
- Nuevo `tests/test_autopilot_logging_and_evidence.ps1`: valida logging concurrente, lock temporal, JSONL,
  idempotencia del bloque, dry-run `-MaxCycles 1`, politica dirty-tree, no duplicados documentales,
  `GeminiReviewOnly` no-editorial, fallback advisory por defecto sin motores, opt-out, y prompt fijo con
  warning free-tier/no-human-interaction.

Verificacion:
`powershell -NoProfile -ExecutionPolicy Bypass -File .\tests\test_autopilot_logging_and_evidence.ps1`
-> **PASS**. El warning esperado del test simula un archivo bloqueado de forma exclusiva; la funcion no
revienta y recupera escritura al soltar el bloqueo. La prueba tambien simula ausencia de `claude`/`codex`
en PATH y verifica que el fallback advisory escriba `GEMINI_REVIEW_ONLY_1`; con `-NoGeminiReviewFallback`
sale con `Engine=NONE`, `FinalExitCode=1`, sin escribir advisory. Tambien verifica que el prompt cite
`docs/prompts/gemini_autopilot_advisory.md`, advierta free-tier/limitaciones, prohiba preguntas al usuario
y prohiba edits del repo.
ADDENDUM: el primer intento real `-Forever -AllowDirty` se corto antes de lanzar agentes porque PowerShell
trato los warnings LF/CRLF de `git diff --stat` como excepcion bajo `$ErrorActionPreference=Stop`.
Corregido con `Invoke-SafeNativeLines` y modo `-Preflight`; `-Preflight -AllowDirty -NoSleep` ahora completa
snapshot Git con esos warnings y `FinalExitCode: 0`.
ADDENDUM 2: el segundo intento real llego a detectar `claude.ps1`/`codex.exe`, pero Windows PowerShell 5.1
no soporta `ProcessStartInfo.ArgumentList`. Corregido `Invoke-CaptureCommand` para usar `Arguments` con
quoting compatible PS 5.1 y shims `.ps1` via `powershell.exe -File`. Nuevo modo `-ProbeEngines` verifica la
ruta sin lanzar ciclo de trabajo. Resultado local: `Claude available: False`, `Codex available: True`,
`FinalExitCode: 0`.

Uso seguro:
- Un ciclo: `powershell -NoProfile -ExecutionPolicy Bypass -File .\run_conn_cure_dual_ai_forever.ps1 -MaxCycles 1 -AllowDirty`
- Infinito explicito: `powershell -NoProfile -ExecutionPolicy Bypass -File .\run_conn_cure_dual_ai_forever.ps1 -Forever -AllowDirty`
- Ensayo sin tocar agentes: `powershell -NoProfile -ExecutionPolicy Bypass -File .\run_conn_cure_dual_ai_forever.ps1 -DryRun -MaxCycles 1 -AllowDirty`
- Preflight de Git sin agentes: `powershell -NoProfile -ExecutionPolicy Bypass -File .\run_conn_cure_dual_ai_forever.ps1 -Preflight -AllowDirty -NoSleep`
- Probe de motores sin ciclo de trabajo: `powershell -NoProfile -ExecutionPolicy Bypass -File .\run_conn_cure_dual_ai_forever.ps1 -ProbeEngines -AllowDirty -NoSleep -ClaudeCheckTimeout 5 -CodexCheckTimeout 5`
- Desactivar fallback advisory: agregar `-NoGeminiReviewFallback`

SIGUIENTE: si se va a reanudar discovery, correr primero el dry-run anterior y luego un solo ciclo real.
La siguiente campana computacional pendiente es Campaign G (`Dataset acquisition and real-data upgrade`).

---

## 2026-06-27 - Codex (PARALLEL_SPLIT): frontier cycle 2 ejecutado, campaign A non-invasive

ESTADO: **CICLO COMPUTACIONAL COMPLETADO / SIN COMMIT**. Se ejecuto exactamente un ciclo de produccion
del motor frontier con la rotacion natural:
`python -m branches.molecular_concept_constructor.frontier_discovery_engine`.

Resultado: cycle=2, campaign=A (`Non-invasive variables discovery`), branch `noninvasive_variables`.
Se generaron/actualizaron los artefactos machine-readable `frontier_*` en
`research_workflows/reports/apa_discovery_factory/`: 117 aceptados y 81 rechazados para la campana A;
145 candidatos acumulados (A+B), 116 rechazos acumulados, todo `LEVEL_0_SYNTHETIC_SMOKE`.

Top A: `FRNT-A-NIV-162` (urine_aldo + saliva_aldo + electrolyte_nak -> APCC_like, score 0.4535),
`FRNT-A-NIV-119` (blood_18oxoF + urine_18oxoF + electrolyte_nak -> KCNJ5_like, score 0.4499),
`FRNT-A-NIV-114` (blood_18oxoF + urine_aldo + electrolyte_nak -> APCC_like, score 0.4489).
Interpretacion honesta: solo hipotesis computacionales sinteticas, no resultado biologico.

Controles negativos/rechazos A: single markers triviales, single-variable rows, direct-detection-only,
same-family combos, no multivariate gain y leakage de sEV/cfDNA. Bloqueo real: falta cohorte PA real con
plasma+orina+saliva steroidomics y labels FFPE/ddPCR/NGS.

Validacion: script read-only de artefactos OK (manifest cycle=2/campaign=A, CSV 145 filas, campañas A+B,
todo LEVEL_0). No se corrio pytest para no disparar ciclos frontier extra en fixtures temporales.

SIGUIENTE EXACTO: implementar campaign E (`Surfaceome AND/NOT gate discovery`) en
`frontier_discovery_engine.py`, con generador `generate_surfaceome_gate_candidates`, `SRC_SURFACE`,
experimentos `_experiment_row_E`, tests enfocados en `tests/test_frontier_discovery_engine.py`, y luego
ejecutar exactamente un ciclo para que la rotacion avance.

---

## 2026-06-27 - Codex (PARALLEL_SPLIT): auditoria, frontier GUI, suite completa y preparacion de push

ESTADO: **COMPLETADO TECNICAMENTE / PENDIENTE PUSH**. Se verifico el proyecto PA_GUI en rama
`blood-compute-only-engine`; `AI_MODE = PARALLEL_SPLIT`. Se agrego/corrigio el motor
`frontier_discovery_engine.py` (campanas A-D compute-only, truth ladder, gate `WEAK_SYNTHETIC_SIGNAL`
para que ruido puro no se promueva) y se cableo a la GUI Candidate Factory con botones ES/EN
(`cdf_btn_frontier_cycle`, `cdf_btn_view_frontier`) + resumen frontier.

Verificacion: `pytest -q tests` -> **505 passed, 8 skipped**. Chequeos e2e GUI backend:
`apa_conn_cure_gui_orchestrator --anti-false-audit` -> **REAL_GUI_PROGRAM 13/13** y `--e2e` ->
**REAL_GUI_PATH_EXECUTED 7/7**. Import GUI OK. Smoke Tk real bloqueado por entorno local:
Python 3.10 no inicializa Tcl/Tk (`Can't find a usable init.tcl`), aunque los archivos Tcl existen;
parece problema de instalacion/runtime, no fallo de CONN-CURE.

Limpieza pendiente antes de push: no versionar runners/logs temporales (`RUN_REPORTS`, `run_claude_*`,
`run_conn_cure_*forever*`, `FIX_CI_PR2*`, `nultype`). Subir a `main` requiere commit/push con git
safe.directory y red/GitHub disponibles. `multiagente_conn/` intacto.

---

## 2026-06-23 - Claude (CLAUDE_SOLO): Truth ladder / reliability gate (ADDENDUM)

ESTADO: **COMPLETADO**. NUEVO `truth_ladder.py` (assess_truth, 10 reglas, 12 columnas, niveles LEVEL_0..5).
Cableado en blood engine (leaderboard+bridge), fábrica (neoantigen_candidate_factory.csv + master) y manifest.
Conteos: leaderboard 77 + bridge 15 + neoantigen 114 = LEVEL_0; master 174 LEVEL_0 + 6 LEVEL_1 (análogos de
compuesto real); nada en LEVEL_3+. Tests: blood **38 passed**, fábrica **30 passed**. RUN_EVIDENCE: sección
"Truth ladder / reliability gate". GUI: línea de truth-gate. Sin commit/push. Subir de nivel = data-gated
(HLA real→L2, FFPE/ddPCR→L3, MS→L4, T-cell→L5).

---

## 2026-06-22 (PM) - Claude (CLAUDE_SOLO): Candidate Factory v3 — Blood COMPUTE-ONLY engine

Pedido (`PROMPT_BLOOD_COMPUTE_ONLY.md`): motor computacional real para blood/urine/saliva, COMPUTE-ONLY.
ESTADO: **COMPLETADO**. 5/5 archivos generados + 28 tests passed + 41 passed sin regresión + RUN_EVIDENCE
actualizado. Sin commit/push.

Entregables (en `research_workflows/reports/apa_discovery_factory/`):
`blood_signature_search_space.csv` (20 features/10 familias), `blood_signature_permutation_results.csv`
(88 filas = 77 computadas + 11 rechazadas), `blood_signature_model_leaderboard.csv` (77, model_score),
`blood_to_neoantigen_signature_bridge.csv` (15, subtipo→gen→neoantígeno), `blood_signature_compute_manifest.json`.

Código: NUEVO `branches/molecular_concept_constructor/apa_blood_signature_compute_engine.py`
(`run_blood_signature_permutation_engine()` + auxiliares). NUEVO `tests/test_blood_signature_compute_engine.py`
(28). GUI: sección "🩸 Firma sanguínea → neoantígeno (compute-only)" en candidate_factory_discovery_panel.py
+ i18n cdf_bsn_* / cdf_btn_blood_engine / cdf_btn_view_bridge (ES+EN).

Cómputo (seed=0): 20 features, 67 combos (2/3/4), 2624 permutaciones, 132 modelos, 5 algoritmos, 7 subtipos
en leaderboard. Cohorte SINTÉTICA -> todo SMOKE_ONLY_NOT_BIOLOGICAL_RESULT. ARR/18oxoF solos + literatura +
heurística = rechazados (nunca leaderboard). Bridge: `*_like` solo, sin mutación exacta; reutiliza péptido
real del proyecto (CPEGIILRL). Detalle completo en RUN_EVIDENCE.md sección "Candidate Factory v3".

SIGUIENTE: (1) cohorte FFPE real → input_mode=pipeline_computation; (2) FASTA UniProt real → bridge real.

---

## 2026-06-22 - Claude (CLAUDE_SOLO): Candidate Factory v2 (novelty estricto, dedup, anti-smoke, ranking)

Pedido (`PROMPT_CANDIDATE_FACTORY_V2.md`): mejorar la fábrica para candidatos NO triviales en 4 ramas,
con novelty más estricto, deduplicación, penalización de smoke sintético y ranking maestro recalibrado.
Terminar con CSVs + tests + RUN_EVIDENCE.md. Sin commit/push.

Hecho (en `branches/molecular_concept_constructor/apa_discovery_candidate_factory.py`):
- novelty_score MÁS ESTRICTO: combo con marcador conocido `0.18+0.13k−0.06(hits−1)` cap 0.6 (antes
  0.45+0.12k cap 0.85); péptido nuevo 0.55; de-novo 0.75; analog 0.6.
- `dedup_candidates()` con `dedup_key` canónico por rama (features / markers+NOT / SMILES canónico RDKit /
  péptido). Quita DUPLICATE_IN_RUN + ALREADY_EXISTS_IN_PROJECT (4 en este run).
- Penalización smoke sintético: neoantígeno sin FASTA real → `synthetic_smoke=True`, novelty ×0.4,
  tier `PREDICTED_ONLY_SYNTHETIC_SEQUENCE`, provenance `synthetic_smoke`; warning en manifest+GUI.
- Ranking recalibrado provenance-aware (peso 0.15 provenance + synthetic_penalty) → rompe el monocultivo
  surface del v1: Top-10 ahora molecule (análogos reales) + surface; smoke al fondo. Moléculas separadas
  por seed_similarity real (Tanimoto).
- Rejected CSV ahora con HTR4/CYP11B2/CXCR4/ARR + 3 seed drugs + péptidos del proyecto (etiqueta legible).
- Blood: garantiza singles triviales (ratio_arr/18oxoF) en rechazados. Molecule: seeds directos = rechazados.
- Manifest: total_generated=199, novel_total=180, synthetic_smoke=114, duplicates=4, branch_status,
  synthetic_smoke_warning, top10 con next_experiment+provenance.
- GUI panel: muestra total/nuevos/rechazados/Top-10/siguiente experimento/⚠ smoke. i18n cdf_total/
  cdf_synthetic_warning/cdf_next_exp (ES+EN, paridad verificada).
- Tests: +8 nuevos en `tests/test_apa_discovery_candidate_factory.py` → **27 passed**.
  `tests/test_gui_design_contract.py` → **14 passed**. Sidebar 19 items, panel render OK.
- Evidencia: NUEVO `RUN_EVIDENCE.md` (comandos, conteos antes/después, top10, rechazados, archivos,
  sintético vs real, tests, riesgos).

VEREDICTO: la fábrica v2 separa mejor el ranking (provenance real > sintético) y rechaza lo trivial de
forma auditable. Sigue siendo hipótesis in-silico: el techo lo pone el DATO/WET-LAB (FASTA, cohorte FFPE,
NetMHCpan, MS, T-cell), no el código. Sin commit/push.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): FABRICA REAL de candidatos (no reportes) + pantalla GUI

Pedido: dejar de generar reportes/NEEDS_* como producto; construir una fabrica que GENERE candidatos
nuevos/combinaciones, rechace lo trivial, con tablas + experimentos.

Hecho (genera TABLAS de candidatos, no reportes):
- NUEVO `branches/molecular_concept_constructor/apa_discovery_candidate_factory.py` (4 ramas):
  discover_blood_mutation_signatures (combinaciones via pipeline+CV, no solo ARR/18oxoF),
  discover_surface_and_gates (AND/NOT de marcadores con penalizacion off-target; single-marker=trivial),
  discover_molecule_candidates (RDKit: analogos del pool + de-novo BRICS marcado IN_SILICO_ONLY; Lipinski/
  Veber/PAINS; sin dosis/consumo), discover_neoantigen_candidates (peptidos nuevos vs ALREADY_IN_PROJECT).
  compute_novelty_score + tiers (KNOWN_TRIVIAL.. DE_NOVO_GENERATED). rank_discovery_candidates
  (discovery_priority_score). run_factory emite 8 archivos; si 0 -> raise NO_DISCOVERY_CANDIDATES_GENERATED.
  known_facts_registry.yaml (filtro de hechos conocidos; HTR4/CYP11B2/CXCR4/KCNJ5/peptidos del proyecto).
- RUN REAL: blood=12, surface=40, molecule=14, neoantigen=114 novel; rejected_trivial=14; master=180.
  Ej: `hybrid_steroid_index × log_ratio_arr` AUC 0.876 (NEW_COMBINATION); GATE LHCGR AND CYP11B2 AND NOT
  MC2R; moleculas con SMILES; de-novo BRICS IN_SILICO_ONLY. HTR4 solo/CYP11B2 solo/CPEGIILRL -> rejected.
- GUI: NUEVO panel `gui/candidate_factory_discovery_panel.py` + sidebar item "factory" (🏭 Fabrica de
  Candidatos / Candidate Factory) en interface_reengineering_patch (sidebar ahora 19). 8 botones (full/
  blood/surface/molecule/neo/ver nuevos/ver rechazados/experimentos) + summary del manifest + ayuda ES/EN.
  i18n nav_factory + cdf_* (ES/EN, sin palabras prohibidas por el contrato GUI). Reports gitignored.
- NUEVO `tests/test_apa_discovery_candidate_factory.py` (19): novelty, ramas generan candidatos reales,
  trivial rechazado, de-novo IN_SILICO_ONLY, ranking, 8 archivos, NO_DISCOVERY raise, sidebar+panel.
  `pytest -q tests` -> (corriendo; objetivo 0 fallos).

VEREDICTO: CONN-CURE ya NO es solo generador de reportes; es una FABRICA de candidatos computacionales
con tablas + experimentos, y rechaza lo trivial. Los candidatos son hipotesis (in-silico), NO terapias.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): AUDITORIA anti-falso-avance + e2e ejecutado + 4 items sidebar

Pedido: probar con EVIDENCIA si CONN-CURE es programa real-GUI o solo scripts/reports. Nada de "tests
verdes" como unica prueba.

Hecho (evidencia, no claims):
- `apa_conn_cure_gui_orchestrator.py`: NUEVO `e2e_full_path_dry_run()` que corre los comandos LITERALES
  de los botones (subprocess `python -m`), registra cada accion y emite 5 artefactos
  (conn_cure_pipeline_status.json, CONN_CURE_FULL_PATH_EXECUTIVE.md, full_path_patient_summary.csv,
  full_path_needs_status.csv, full_path_gui_actions_log.csv). CLI `--e2e`. RESULTADO REAL:
  **REAL_GUI_PATH_EXECUTED, 7/7 acciones OK, exit 0.** NUEVO `write_anti_false_progress_audit()` (CLI
  `--anti-false-audit`) introspecta el cableado real -> docs/CONN_CURE_ANTI_FALSE_PROGRESS_AUDIT.md,
  clasificacion **REAL_GUI_PROGRAM (13/13 REAL_GUI_READY)**.
- Sidebar: ahora 18 items (antes 14). 4 nuevos en pos 2-5: 🧬 Ruta CONN-CURE, 🪄 Asistente,
  📋 Estado NEEDS_*, 📂 Reportes CONN-CURE (interface_reengineering_patch NAV + _select_conn_cure_needs/
  _reports; i18n nav_needs/nav_reports ES/EN; responsive LABEL_KEYS).
- NUEVO `tests/test_conn_cure_full_path_e2e.py` (10): 4 items sidebar, e2e ejecuta 7 comandos reales,
  genera artefactos, log por boton, audit clasifica REAL_GUI_PROGRAM, sin claims prohibidos. Docs:
  after_gui_menu.csv (18), CONN_CURE_GUI_VISUAL_CHANGELOG.md actualizado. `pytest -q tests` ->
  **412 passed, 0 fallos**.

VEREDICTO HONESTO: el flujo COMPUTACIONAL principal se ejecuta desde la GUI por botones sin comandos
(probado por e2e: 7/7 subprocess OK). Clasificacion REAL_GUI_PROGRAM. Lo que NO es posible sin datos
externos (FASTA, cohorte FFPE, NetMHCpan, proteoma, MS, T-cell) es el descubrimiento VALIDADO -> techo
honesto = HIPOTESIS/NEEDS_*. Es limitacion de DATO/WET-LAB, no de GUI. Ninguna salida = terapia humana.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): GUI VISIBLE - pantalla "Ruta CONN-CURE" en el menu lateral

Pedido (usuario molesto, con razon): la GUI se veia IGUAL; agregar pasos al Process Center (pestana
oculta) NO cambia el menu lateral. Exigio cambio visible: item nuevo en sidebar + pantalla + wizard.

Diagnostico: el sidebar lo construye `gui/interface_reengineering_patch.py` (lista NAV), aplicado por
el launcher CONN_CURE_GUI.py. El strip de tabs del notebook esta OCULTO (main_window linea 247). Por eso
los pasos del Process Center no se veian. Hay que tocar NAV.

Hecho (cambio VISIBLE):
- NUEVO `gui/conn_cure_path_panel.py` (ConnCurePathPanel): pantalla con 12 nodos ejecutables (Datos->
  Firma->Forma->Mutacion->HLA->Secuencias->Peptidos->NetMHCpan->BLAST->Recurrencia->Gates->Reporte),
  cada uno boton Ejecutar + Ayuda; barra de acciones (Asistente, Init plantillas, Cargar cohorte, Dry-run,
  Ver NEEDS_*, Idioma, Ayuda, Abrir ejecutivo, Abrir reportes, Exportar resumen); panel de estado que lee
  conn_cure_pipeline_status.json; consola; WIZARD Toplevel paso a paso. Corre modulos en subproceso (sin
  comandos). Bilingue + apply_lang.
- `gui/interface_reengineering_patch.py`: NAV ahora incluye "path" y "wizard" (2o y 3er item del sidebar:
  🧬 Ruta CONN-CURE, 🪄 Asistente) + _ensure/_select_conn_cure_path + _select_conn_cure_wizard + rutas en _go.
- `gui/responsive_sidebar_patch.py`: LABEL_KEYS + _detect_selected incluyen path/wizard.
- `gui/i18n.py`: nav_path/nav_wizard + ~30 claves ccp_* (ES/EN). OJO: test_gui_design_contract prohibe
  palabras 'terapia/cura/cure...' en i18n -> disclaimers reescritos a "uso clinico/medical recommendation".
- NUEVO `tests/test_conn_cure_path_gui.py` (11). Docs: GUI_REALITY_CHECK.md, CONN_CURE_GUI_VISUAL_CHANGELOG.md,
  before/after_gui_menu.csv. GUI smoke: sidebar 16 items, panel crea (tabs 11->13). `pytest -q tests` ->
  **402 passed, 0 fallos**.

VEREDICTO: el menu lateral CAMBIO visiblemente (2 items nuevos) y abre una pantalla que ejecuta el camino
principal con botones, sin comandos. CLI = modo avanzado. Pendiente menor: formulario visual de Settings
(backend listo). Lo que falta para uso pleno es DATO/WET-LAB, no GUI.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): integracion GUI del camino completo (orquestador + Process Center)

Pedido: que TODO el camino APA se ejecute desde la GUI sin comandos, bilingue, con ayuda y estado.
Auditoria + orquestador + seccion nueva en Process Center.

Hallazgo de auditoria: los modulos NO eran "CLI-only" — el Process Center ya los corria como pasos
(grupo 1) con boton Run bilingue. Faltaba: grupo ordenado de camino completo, backend de estado/NEEDS_*,
y ayuda por paso.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_conn_cure_gui_orchestrator.py`: compone master/
  bridge/preparer. `build_status()` -> conn_cure_pipeline_status.json (mutation/hla/sequence/peptide/
  netmhcpan/blast/ms/tcell + NEEDS_* agregados + final_readiness_tier SOFTWARE_ONLY..NOT_THERAPY_READY).
  `audit_gui_integration()` lee PROCESS_GROUPS -> tabla (status GUI_CONNECTED/FULL_PATH_CONNECTED/
  CLI_ONLY_NEEDS_GUI). `write_audit()` -> docs/CONN_CURE_GUI_FULL_PATH_AUDIT.md + INTEGRATION_AUDIT.md.
  load/save_settings (config/conn_cure_gui_settings.json, gitignored; .example.json versionado). CLI
  --mode/--status/--audit/--init-templates. Bilingue por CONN_CURE_LANG.
- `gui/process_center_panel.py`: NUEVO grupo "Ruta Translacional CONN-CURE / CONN-CURE Translational
  Path" (10 pasos ordenados con args + AYUDA por paso ES/EN). _norm_step soporta dict {es,en,module,args,
  help_es,help_en} y tuplas legacy. run_module_args + _show_step_help. run_all actualizado. REPORTS +=
  audit MDs + status JSON. i18n: pc_btn_help_step ES/EN. Idioma reusa toggle existente.
- Auditoria final: los 8 modulos GUI_CONNECTED (master=FULL_PATH_CONNECTED, orchestrator y
  neoantigen_catalog ahora conectados). GUI MainWindow smoke OK (11 tabs).
- NUEVO `tests/test_apa_conn_cure_gui_orchestrator.py` (17). `pytest -q tests` -> **392 passed, 0 fallos**.

VEREDICTO: el flujo principal corre desde la GUI SIN comandos (pasos+boton+ayuda bilingue+NEEDS_*+abrir
reportes). CLI queda como modo avanzado. Lo que falta para uso pleno es DATO/WET-LAB (FASTA, cohorte FFPE,
NetMHCpan, proteoma, MS, T-cell), no integracion GUI. Pendiente menor: formulario visual de Settings
(backend listo; hoy se edita el JSON). Ninguna salida = terapia humana.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_master_mutation_to_peptide_permutator (orquestador maestro)

Pedido: permutador MAESTRO que cierra el ciclo (firma -> forma de enfermedad -> mutacion -> HLA ->
peptido -> gates), integrando los modulos previos. Motivado por historia de paciente real (ictus
hipertensivo, adrenalectomia izquierda, recurrencia contralateral derecha): la cirugia de 1 glandula
NO es cura universal (recurrencia/bilateral/micronodulos).

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_master_mutation_to_peptide_permutator.py`. NO motor
  aislado: COMPONE pipeline (features/feature_search/clustering/leakage) + bridge (tiers/peptidos/gates) +
  preparer (manifest/netmhcpan/blast) + neoantigen_catalog. ADYACENTE: M1 disease-form classifier
  (UNILATERAL/BILATERAL_HYPERPLASIA/MICRONODULAR_APCC/RECURRENT/UNKNOWN/NEEDS_FOLLOWUP; CT no confirma
  mutacion, AVS localiza no muta), M2 permutador de cohorte (supervised feature_search vs exploratory
  clustering), M3 dynamic response, M5 country-ready (niveles 1-4 + 4 templates), M6 recurrence/hiperplasia
  (NUNCA asume 'mismo adenoma volvio' -> contralateral/bilateral/micronodular/lateralizacion/multiclonal),
  M7 red team, M8 reportes (12). CLI 6 modos + cohorte sintetica A-H.
- Reglas duras: sin terapia/vector/dosis/vacuna/uso humano/destruccion de tejido; recurrencia!=mismo
  adenoma; hiperplasia!=APA unico; prediccion!=presentacion; sin GREEN; lab_ready=False.
- NUEVO `tests/test_apa_master_permutator.py` (23 = 22 contratos + smoke A-H). Process Center + executive
  + gitignore. `pytest -q tests` -> **375 passed, 0 fallos**.

VEREDICTO: CONN-CURE NO promete cura; cierra el ciclo computacional. Techo sin lab = hipotesis; con sangre
molecular = research-only; con FFPE = confirmacion genetica; con MS/T-cell = candidato experimental.
Ninguna salida = terapia humana. EMBUDO APA COMPLETO end-to-end en software.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_neoantigen_sequence_and_prediction_preparer (desbloquea NEEDS_*)

Pedido: infraestructura para desbloquear NEEDS_SEQUENCE/NEEDS_NETMHCPAN/NEEDS_BLAST del bridge, sin
inventar datos. NO motor exploratorio.

Hecho:
- NUEVO `branches/neoantigen_catalog/sequences/` con README.md (que FASTA poner, de donde, validacion) +
  uniprot_manifest.csv (6 genes, status MISSING_FASTA). FASTAs gitignored (*.fasta); README+manifest versionados.
- NUEVO `branches/molecular_concept_constructor/apa_neoantigen_sequence_and_prediction_preparer.py`
  (6 modulos): sequence manager (build_manifest -> MISSING_FASTA/FASTA_PRESENT), mutation validator
  (validate_mutation_against_sequence -> NEEDS_SEQUENCE/SEQUENCE_MISMATCH/MUTATION_POSITION_VALIDATED/
  INDEL_SUPPORT_LIMITED), peptide window generator (envuelve bridge.generate_mutation_spanning_peptides,
  8-11mer), NetMHCpan input preparer (prepare_netmhcpan_jobs -> NEEDS_HLA_TYPING/INVALID_HLA_FORMAT/
  PREPARED_NEEDS_NETMHCPAN; binding NEEDS_NETMHCPAN nunca inventado), BLAST input preparer (fasta + jobs;
  NEEDS_HUMAN_PROTEOME_DB/NEEDS_BLAST), reportes (7) + executive. CLI (--out/--hla/--proteome-db).
  Reusa neoantigen_catalog.UNIPROT/RECURRENT_DRIVERS + bridge._load_local_sequence/_HLA_RE.
- Sin FASTA real: 4 peptidos conocidos del proyecto (CPEGIILRL/FLAMAVDNL/GVLSGEFLK/RWIGAILCF) fluyen a
  jobs NetMHCpan; el resto NEEDS_SEQUENCE. Smoke usa secuencia SINTETICA (no finge ser UniProt) para G151R.
- NUEVO `tests/test_apa_neoantigen_sequence_preparer.py` (11). Process Center + executive + gitignore.
  `pytest -q tests` -> **352 passed, 0 fallos**.

VEREDICTO: no valida neoantigenos; solo desbloquea generacion reproducible de peptidos reales y prepara
jobs HLA/BLAST. Prediccion != presentacion; presentacion != terapia. Falta: que el usuario coloque los
FASTA en sequences/ (entonces validan mutaciones y generan ventanas reales) + NetMHCpan/proteoma local.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_blood_signature_to_neoantigen_bridge (puente firma->neoantigeno)

Pedido: puente entre el pipeline de sangre/orina/saliva y la rama neoantigen_catalog, con tiering
HONESTO de confianza (Niveles 0-5). NO motor nuevo desde cero; REUSAR neoantigen_catalog.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_blood_signature_to_neoantigen_bridge.py`. Reusa
  `branches.neoantigen_catalog.engine` (mutant_windows desde UniProt REAL, RECURRENT_DRIVERS, UNIPROT,
  ALREADY_IN_PROJECT p.ej. KCNJ5 L168R=CPEGIILRL). classify(row) -> mutation_tier (NO/PROBABILISTIC/
  EXACT_BLOOD research-only/EXACT_TISSUE) + confidence_tier (9 clases: +INSUFFICIENT_HLA/PRESENTATION_
  UNPROVEN/PRESENTED_NEOANTIGEN_VALIDATED/T_CELL_RECOGNIZED/REJECTED) + output tiers (POPULATION/
  PROBABILISTIC_GENE/PATIENT_SPECIFIC/TISSUE_CONFIRMED/PRESENTED_CANDIDATE/FUNCTIONAL_T_CELL +NEEDS_*).
  generate_mutation_spanning_peptides (missense desde secuencia real; sin secuencia->NEEDS_SEQUENCE o
  peptido conocido del proyecto con provenance; indel->INDEL_SUPPORT_LIMITED). HLA (NEEDS_HLA_TYPING/
  formato). Binding=NEEDS_NETMHCPAN (no fabrica). Safety=NEEDS_BLAST. 11 validation gates. Reportes
  (patient_summary, candidates, validation_gates, executive) + template (csv/xlsx/data_dictionary). CLI
  (--init-template/--input/--out/--mode all|probabilistic-panel|exact-detected|ffpe-confirmed). Cohorte
  sintetica A-G. Sin terapia/vector/dosis/uso humano/cura; predicho!=presentado; presentado!=seguridad.
- NUEVO `tests/test_apa_blood_to_neoantigen_bridge.py` (16 = 15 contratos + smoke). Process Center +
  executive + gitignore. `pytest -q tests` -> **341 passed, 0 fallos**.

VEREDICTO: probabilidad->panel genico probabilistico; exacta-en-sangre->panel personalizado research-only;
exacta-por-tejido->panel personalizado a nivel genetico; +MS->candidato presentado; +T-cell->candidato
funcional experimental. Nada de esto = terapia/cura/vector seguro/uso humano.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_blood_urine_signature_mutation_discovery_pipeline (ML escalable)

Pedido: pipeline ESCALABLE (no catalogo estatico) para descubrir firmas sangre/orina/saliva/sEV/
dinamicas que infieran/detecten mutaciones APA, validables contra FFPE/tejido. Regla absoluta: sin
labels de tejido NO se puede decir mutacion exacta; solo clustering exploratorio.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_blood_urine_signature_mutation_discovery_pipeline.py`
  (10 modulos): ingestion flexible (sinonimos->schema canonico), normalizacion (unidades aldo ng/dL->pmol/L,
  PRA vs DRC sin mezclar, LOD '<x', imputacion+flags, outliers, batch, flags de medicacion), generacion
  de features (ratios ARR/18oxoF, indices steroid fingerprint, liquid biopsy molecular, interacciones,
  no-lineales z/log), catalogo de dynamic challenges (descriptivo, exact_mutation_possible=False siempre),
  feature search (exhaustivo subconjuntos 1-3 + L1 + stability bootstrap + permutation, CV real sklearn),
  modelos (logistic/elasticnet/RF/GBM/SVM/calibrated; xgb/lgbm/shap opcionales), validacion + leakage
  (medicacion/batch/single-feature/missingness) + red team, classify_sample (reglas duras), reportes,
  CLI (--init-template / --input/--labels/--out / --feature-search --max-combinations / --mode
  exploratory|supervised-with-ffpe-labels|sev-ddpcr-only). Cohorte sintetica para smoke.
- Honestidad codificada: sin labels -> clustering EXPLORATORY_ONLY (NO AUC circular); esteroides/dynamic/
  CT -> probabilidad; EXACT solo por molecular ddPCR/NGS/sEV (research-only); germline!=somatica; <50/clase
  -> SMALL_N_WARNING; negativo NO descarta; ningun score habilita terapia/vector; sin GREEN.
- Smoke supervisado: mejor set ~AUC 0.93 (sEV_combined + hybrid_steroid_index). NUEVO
  `tests/test_apa_blood_signature_pipeline.py` (14, los 15 contratos). Process Center + executive + gitignore.
  `pytest -q tests` -> **325 passed, 0 fallos**. Deps: numpy/pandas/scipy/sklearn/openpyxl OK; pyarrow
  (parquet->csv fallback), xgboost/lightgbm/shap MISSING (opt, degradan).

VEREDICTO: no promete detectar la mutacion exacta desde esteroides; su valor es una PLATAFORMA
reproducible para descubrir firmas no invasivas, probar miles de combinaciones y validar contra FFPE.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_natural_product_analog_discovery_engine (preclinico, no consumo)

Pedido: buscar productos naturales/fitoquimicos analogos (estructural/funcional) a farmacos APA-
relevantes, SOLO como hipotesis preclinica in vitro. NO recomendar consumo/dosis/uso humano.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_natural_product_analog_discovery_engine.py`:
  seeds (cinarizina/flunarizina/nifedipino/baxdrostat/espironolactona/losartan) vs catalogo de 10
  naturales (flavonoides quercetina/luteolina/apigenina/naringenina, resveratrol, curcumina, berberina,
  EGCG, dandelion, **acido glicirretinico/regaliz**). **Tanimoto ECFP4 REAL (RDKit)** seed-vs-natural +
  PAINS real. SMILES solo internos (NUNCA en output, test lo verifica). NATURAL_ANALOG_PRECLINICAL_SCORE
  + clasificacion (NEEDS_IN_VITRO/STRUCTURAL_ANALOG/TARGET_PREDICTION/GENERAL_BP_ONLY/DIURETIC_CONFUNDER/
  NOT_APA_RELEVANT/SAFETY_RISK_HIGH; flag DO_NOT_SELF_USE). Reglas duras: natural!=seguro, BP!=aldosterona,
  diuretico!=corrige Conn, parecido!=mismo efecto. Sin GREEN/cura/dosis/uso humano.
- Resultado: 2 NEEDS_IN_VITRO (luteolina/apigenina), 2 TARGET_PREDICTION (quercetina/naringenina),
  3 GENERAL_BP (resveratrol/berberina/EGCG), 1 DIURETIC (dandelion), 1 NOT_APA (curcumina/PAINS),
  1 SAFETY_RISK_HIGH (**regaliz: inhibe 11β-HSD2 -> pseudohiperaldosteronismo, EMPEORA**).
- NUEVO `tests/test_apa_natural_product_analog.py` (8). Process Center: paso + executive.
  `pytest -q tests` -> **311 passed, 0 fallos**.

VEREDICTO: NO hay ruta de producto natural SERIA con evidencia APA-especifica hoy; mayoria =
confundidores BP/diuresis o genericos PAINS; la regaliz EMPEORA (riesgo). Solo flavonoides con senal
in vitro DEBIL como hipotesis de screening HAC15/H295R. No consumir; preclinico.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): UPDATE plasma sEV+LNA-ddPCR -> RESEARCH_ONLY_WITH_EARLY_EVIDENCE

Pedido: NO motor nuevo; actualizar `apa_noninvasive_mutation_inference_engine.py` con evidencia 2026.
- plasma_small_EV_exosomes: SPECULATIVE -> **RESEARCH_ONLY_WITH_EARLY_EVIDENCE**. Tech = HGMS-3D chip +
  LNA-ddPCR (KCNJ5 G151R/L168R). Campos nuevos: reported_LOD<=0.05% MAF, reported_sensitivity~64.58%,
  reported_specificity~96.88%, evidence_year=2026, validation_needed=plasma-vs-FFPE. Caveats mantenidos
  (no estandar clinico; NEGATIVO no descarta; depende de plataforma/aislamiento/LOD/cohorte; validar vs FFPE).
- RANKING_EXACT_DETECTION: A) sEV+LNA-ddPCR (early evidence) > B) cfDNA plasma > C) orina (speculative) >
  D) huella esteroidea (inferencia, no exacta). build_inference acepta `sev_lna_ddpcr_positive` -> EXACT
  pero RESEARCH_ONLY. Verdict + executive + CONN_CURE_NONINVASIVE_HYPOTHESIS (Nivel 2) actualizados.
- Reglas de seguridad SIN cambios: no vector/dosis/uso humano; mutacion detectada != terapia segura.
- 4 tests nuevos. `pytest -q tests` -> **303 passed, 0 fallos**.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_noninvasive_mutation_inference_engine (sangre/orina, sin adrenal)

Pedido: detectar/inferir la mutacion del APA SIN adrenal, sin PET/Ga-68/AVS, sin tejido fresco
(sangre/plasma/suero/orina), LATAM. No disenar terapia/vector/dosis/uso humano.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_noninvasive_mutation_inference_engine.py`:
  catalogo de liquid biopsy (cfDNA/sEV/exosomas/miRNA/metilacion/orina/AVS-cfDNA/germline) +
  catalogo de huella esteroidea (18-oxocortisol/18-OH-cortisol/etc.) + panel de hotspots (KCNJ5
  G151R/L168R = HIGHEST para ddPCR; CACNA1D/ATP1A1/ATP2B3/CTNNB1) + MUTATION_INFERENCE_SCORE +
  clasificacion (EXACT_MUTATION_CONFIRMED solo por ddPCR/NGS y RESEARCH_ONLY; steroid->probabilidad;
  clinica/CT->nunca exacto; germline->solo familiar) + 5 rutas LATAM + VECTOR_SAFETY_GATE (detectar
  mutacion = personalizacion candidata, NO vector seguro; pedido de vector/dosis -> NOT_DESIGNED_FOR_HUMAN_USE).
  Sin GREEN/cura/dosis/uso humano.
- NUEVO `tests/test_apa_noninvasive_mutation_inference.py` (10). Process Center: paso + executive.
  `pytest -q tests` -> **300 passed, 0 fallos**.

VEREDICTO: NO se puede confirmar la mutacion somatica sin tejido de forma fiable hoy (cfDNA periferico
sensibilidad BAJA por adenoma pequeno/benigno; sEV/orina SPECULATIVE; AVS-cfDNA invasivo). Ruta no
invasiva mas util HOY = HUELLA ESTEROIDEA (18-oxocortisol LC-MS/MS) -> probabilidad KCNJ5/unilateral,
NUNCA mutacion exacta. ddPCR G151R/L168R = tecnica barata ideal pero necesita muestra que lleve la
variante (tejido/FFPE; sangre periferica = research/baja sensibilidad). Germline = solo PA familiar.
Detectar la mutacion NO da vector seguro. Conecta con diagnostic_stratification (huella esteroidea).

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_surfaceome_and_gate_discovery_engine (combinatoria AND/NOT)

Pedido: explorar COMBINACIONES minimas de superficie/GPCR/firmas que separen APA de organos
vitales (AND/NOT-gate), antes de aceptar que todo depende del neoantigeno. No repetir motores.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_surfaceome_and_gate_discovery_engine.py`:
  catalogo curado de 14 targets (CXCR4/MC2R/AGTR1/HTR4 + GPCR ABERRANTES GIPR/LHCGR/GnRHR/AVPR1A +
  SSTR2/SCARB1 + CYP11B2/CYP11B1/NR4A1 funcionales) con expresion por 7 organos. Generador de
  combinaciones AND/OR/NOT (1-3 positivas + NOT-gates auto). APA_AND_GATE_SCORE + clasificacion
  (LOCALIZATION/DIAGNOSTIC/DELIVERY/ATTACK_REQUIRES_MUTATION/FUNCTIONAL/TOO_SHARED/DATA_GAP).
  Reglas duras: sin identidad mutante NO hay ATTACK; CXCR4 solo=localizacion; CYP11B2 solo=funcional;
  HTR4 penaliza gut/heart/brain; MC2R penaliza adrenal normal. Modos OFFLINE/RED_TEAM/LATAM/etc.
  Sin GREEN/cura/dosis/uso humano. 350 combos -> 96 aceptadas, 254 rechazadas.
- NUEVO `tests/test_apa_surfaceome_and_gate.py` (10). Process Center: paso + executive. `pytest -q tests`
  -> **290 passed, 0 fallos**.

HALLAZGO NUEVO (no estaba en motores previos): (1) los GPCR ABERRANTES/ectopicos (GIPR/LHCGR/GnRHR)
AND CYP11B2 dan firmas DIAGNOSTICAS de subtipo APA con MENOS penalizacion de organo vital que
HTR4/MC2R; (2) CXCR4 (el clasico blanco PET) queda penalizado por compartir con inmune -> sirve para
LOCALIZACION, no ataque; (3) ningun AND-gate habilita ataque selectivo sin identidad mutante. Ruta
LATAM 90d = firma diagnostica (GIPR+CYP11B2) por IHC/transcriptomica en FFPE, sin PET/AVS.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_double_key_latam_engine (estrategia translacional + 1-pager)

Pedido (el mas sano de la serie): estrategia translacional realista LATAM de "doble llave"
(localizacion + identidad mutante) por fases, SIN PET/AVS ni tejido fresco al inicio, + 1-pager
para universidad. Acepta el veredicto honesto (no santo grial; neoantigeno necesita validacion).

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_double_key_latam_engine.py`: 5 rutas de doble
  llave rankeadas por factibilidad LATAM (R1 panel neoantigeno in-silico = mas barata/publicable;
  R2 FFPE mutacion+CYP11B2-IHC; R3 AND-gate; R4 imagen; R5 dependencia funcional). Panel poblacional
  de neoantigenos CONCEPTUAL (mutaciones recurrentes KCNJ5/CACNA1D/ATP1A1/ATP2B3/CTNNB1; binding=
  NEEDS_NETMHCPAN, NO fabricado). Matriz de acceso a muestras + matriz de decision. Veredicto Modulo 7.
  Genera el **1-pager de colaboracion** (docs/APA_DOUBLE_KEY_LATAM_ONEPAGER.md): NOT therapy, no dosis,
  MS-immunopeptidomica = validacion critica. Sin GREEN/cura/uso humano.
- NUEVO `tests/test_apa_double_key_latam_engine.py` (7). Process Center: paso + 1-pager abrible.
  `pytest -q tests` -> **280 passed, 0 fallos**.

VEREDICTO: (1) PET/AVS evitable al inicio = SI. (2) tejido evitable del todo = parcial. (3) panel
poblacional LATAM = SI (in-silico). (4) reemplaza immunopeptidomica = NO (es la validacion critica).
(5) ruta mas barata publicable = R1 panel in-silico + R2 FFPE. (8) primer piloto universidad = panel
predicho + validacion FFPE retrospectiva, sin PET/AVS/tejido-fresco. El 1-pager esta listo para enviar.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_holy_grail_target_engine (target discovery + proteccion organos)

Pedido: buscar el "santo grial" = blanco en APA mutado y NO en organos vitales, o vulnerabilidad
(synthetic lethality), o especificidad inmune (neoantigeno), o delivery/prodrug. Target-discovery,
distinto de repurposing. Offline+tests primero; online-gentle 1 query.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_holy_grail_target_engine.py`: KB curada de 12
  blancos/estrategias por ruta A-G con matriz de expresion en 6 organos vitales, HOLY_GRAIL_SCORE
  (enriquecimiento APA-mutante + druggability + synthetic-lethality + safety + delivery + wetlab +
  evidencia - penalizaciones por organo vital/esencial/missing/patch), clasificacion A-G. GPU
  manifest (PREPARED_NOT_RUN). Modos offline/report/online-gentle --query/prepare-gpu-jobs.
  Reusa taxonomia de errores + cache de v2.
- Resultado: A=0 (no hay santo grial small-molecule), F=1 (neoantigeno), B=5 (delivery-required:
  HTR4/MC2R/KCNJ5/CACNA1D/CYP11B2-prodrug), C=1 (CYP11B2 supresion), G=3 (synthetic lethality
  hipotesis + NR4A node), E=2 (ATP1A1/ATP2B3 esenciales high-risk). run_status PARTIAL_TARGET_DISCOVERY,
  **scientific_verdict=NO_HOLY_GRAIL_TARGET_FOUND, best_route=immune_neoantigen**.
- Online-gentle 1 query EuropePMC -> OK (cache). NUEVO `tests/test_apa_holy_grail_target_engine.py` (9).
  Process Center: paso + reporte. Reports gitignored; exec MD en docs/. `pytest -q tests` -> **273 passed**.

INSIGHT HONESTO CLAVE: TODO blanco PROTEICO se comparte con algun organo vital. La UNICA senal
verdaderamente APA-especifica es el NEOANTIGENO de la mutacion (solo existe en el tumor) -> pero es
ruta INMUNE (MS-immunopeptidomica + celulas T), no cura de molecula pequena, y no validada. CYP11B2
= supresion. Canales/bombas mutados = en corazon/cerebro -> selectividad-mutante o delivery (no
resuelto). Primer experimento: MS-immunopeptidomica APA + H295R/HAC15. Conecta con neoantigen_catalog.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_drug_discovery_pipeline (gates de organo + A-F + veredicto)

Pedido: pipeline con "doble llave" (ataque + proteccion de organos), CURE_PLAUSIBILITY, A-F,
GPU manifest, modos CLI, status honesto. Offline+tests+reportes primero; online-gentle solo CYP11B2.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_drug_discovery_pipeline.py`: REUSA el KB de
  apa_drug_hunter_v2 (no duplica) + target_map (drivers + counter-targets esenciales). Matriz de
  PROTECCION DE ORGANOS por candidato (hERG/QT, Cav1.2 cardiaco, BBB/CNS, K+/renal, higado/CYP,
  cortisol/CYP11B1, selectividad adrenal, target esencial ATP1A1/ATP2B3). CURE_PLAUSIBILITY con
  subscores (RED->0; parche penalizado). Clasificacion A-F ESTRICTA: A exige evidencia de
  modificar el adenoma -> 0 candidatos; **baxdrostat=B (supresion), NUNCA cura**. GPU job manifest
  (PREPARED_NOT_RUN, --mode prepare-gpu-jobs). Modos CLI offline/online-gentle/report/prepare-gpu.
  Taxonomia de errores + cache reusados de v2.
- Resultado offline: B=1 (baxdrostat), E=8, F=1 (lorundrostat, hERG DATA_GAP), C=3 (parche),
  D=5 (toxico). run_status=DEGRADED_SAFETY_GATES, **scientific_verdict=NO_DISEASE_MODIFYING_CANDIDATE_FOUND**.
- Online-gentle CYP11B2 -> resuelto (cache), run_status DEGRADED_SAFETY_GATES (1 bucket no basta).
- NUEVO `tests/test_apa_drug_discovery_pipeline.py` (12). Process Center: paso + reporte. Cache +
  reports dir gitignored; exec MD en docs/. `pytest -q tests` -> **264 passed, 0 fallos**.

VEREDICTO CIENTIFICO (conservador, entregable): NO hay candidato disease-modifying para APA. Lo
mejor son supresores de aldosterona (CYP11B2-selectivos B) nuevos/caros/NO-LATAM; genericos
mecanisticos = E; MRA = parche; varios toxicos (D). Primer experimento racional = H295R/HAC15 con
medicion de aldosterona + comparacion CYP11B2/CYP11B1. Mas codigo NO cambiara este veredicto; el
cuello de botella es wet-lab/biologia. El paso que cuida la vida del usuario sigue siendo humano.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): apa_drug_hunter_v2 (caza honesta A-E de farmacos existentes)

Pedido: estrategia rigurosa/honesta para ver si existe un farmaco existente disease-modifying
para APA (no parche MRA), con cache, taxonomia de errores y CLEAN_SUCCESS gating.

Hecho:
- NUEVO `branches/molecular_concept_constructor/apa_drug_hunter_v2.py`: base curada de HECHOS
  publicos (14 farmacos/clases) clasificada A-E con analisis biologico + safety gates por
  candidato. Cache persistente + `_fetch` con taxonomia (OK/OK_CACHED/NOT_QUERIED/EMPTY_CONFIRMED/
  RATE_LIMITED/SOURCE_FAILED/PARSE_ERROR) -> error HTTP NUNCA = "0". Online gentle (1 bucket,
  backoff, resume cache). APA_DISEASE_MODIFYING_SCORE (D=0, parche cap<=15, cortisol RED=0).
  CLEAN_SUCCESS solo si hERG+CYP11B1+CYP11B2+>=2 drivers resuelven online; si no DEGRADED_*.
- Clasificacion honesta: A (baxdrostat/lorundrostat CYP11B2-selectivos; macrolido/KCNJ5;
  niclosamida/Wnt), B (osilodrostat -CYP11B1 RED->score 0-, CCB/Cav1.3, HTR4-antag), C PARCHE
  (espironolactona/eplerenona/amilorida), D toxico (metyrapona, abiraterona), E (T-type, metformina).
- Verificado online gentle: CYP11B2 -> CHEMBL2722 (cache); run_status=DEGRADED_SAFETY_GATES (1
  bucket no basta). NUEVO `tests/test_apa_drug_hunter_v2.py` (8). Process Center: paso + reporte.
- `pytest -q tests` -> **252 passed, 0 fallos**.

CONCLUSION HONESTA: NO hay farmaco existente probado disease-modifying (que elimine el adenoma)
para APA. Lo mas cercano al mecanismo (CYP11B2-selectivos) es nuevo/caro/NO-LATAM y reduce
produccion no masa; los genericos mecanisticos son hipotesis sin prueba en APA; los MRA son parche.
Veredicto: todavia NO hay candidato listo para wet-lab; hay hipotesis para revision experta.

---

## 2026-06-21 - Claude (CLAUDE_SOLO): minero implacable + corrida --online REAL + hardening honesto

Pedido: volver el minero implacable (targets KCNJ5/CACNA1H/ATP1A1/ATP2B3 + backoff + bulk +
TPSA>100) y CORRERLO --online de verdad.

Hecho:
- Endurecido `real_chembl_repurposing_miner.py`: +targets (KCNJ5_GIRK4, ATP1A1, ATP2B3, CACNA1H),
  backoff exponencial 429/503 + delay 0.5s/pagina, bulk `molecule_chembl_id__in`, boost TPSA>100
  para Cav1.3/KCNJ5 seguros, `targets_by_bucket` en el ledger.
- **CORRIDA REAL --online (acotada 3 pag/target, 250 meta)**: mining_status=REAL_MINING_OK,
  14 targets, 9623 actividades, **6459 moleculas unicas**. PERO DEGRADADA: 5 buckets (CACNA1D,
  CACNA1C, CACNA1H, hERG, CYP11B1) devolvieron 0 targets por RATE-LIMITING de ChEMBL; metadata
  bulk fallo -> passed_rdkit=0, red=0 (gates de seguridad sin datos), nombres = ChEMBL_IDs.
  Diagnostico con probes: CACNA1D SI tiene target humano (CHEMBL4138); el 0 fue throttling.
- **FIX de honestidad**: mining_status ya NO miente. Ahora exige targets criticos (hERG+CYP11B1)
  + >=1 driver resueltos + cobertura de metadata; si no -> `DEGRADED_RATE_LIMITED` con razon.
  Esa corrida habria sido DEGRADED, no OK. Audit: metadata_covered, missing_critical_buckets.
- Verificacion: `pytest -q tests` -> **244 passed, 0 fallos**.

HALLAZGO REAL: la mineria online masiva desde este entorno esta RATE-LIMITED; un "brute force
implacable" no es fiable aqui sin API key de ChEMBL / cadencia lenta. El minero ahora lo reporta
con honestidad en vez de fingir exito. multi_source_repurposing_hunter NO construido aun: chocaria
con el mismo muro de rate-limit (8 APIs). Pendiente decidir: API key + cadencia lenta, o hunter
offline-safe/graceful.

---

## 2026-06-20 - Claude (CLAUDE_SOLO): real_chembl_repurposing_miner (mineria real paginada)

Pedido: NO otra matriz curada de 7; mineria real de fondo desde ChEMBL con paginacion,
dedup y ledger auditable.

Hecho:
- NUEVO `branches/molecular_concept_constructor/real_chembl_repurposing_miner.py`: minero REAL.
  `--online` consulta ChEMBL (target/search + activity paginado por page_meta.next + molecule
  meta), deduplica por molecule_chembl_id, aplica iron gates con ACTIVIDAD REAL (hERG<=10uM->RED,
  CYP11B1<=5uM->RED, DATA_GAP bloquea esteroidogenesis), RDKit interno para BBB (NUNCA emite
  SMILES), LATAM por max_phase/molecule_type, opportunity_index = ordinal de triaje (RED=0).
  Ledger auditable (targets/activities/unique/passed/dropped por gate). `mining_status`:
  REAL_MINING_OK (>=50 unicas), INSUFFICIENT_REAL_MINING (<50, con razon), OFFLINE_FIXTURE.
  Offline = fixture determinista (8 mols). Costura de red unica `_http_get_json` (mockeable).
- NUEVO `tests/test_real_chembl_repurposing_miner.py` (6): offline honesto, RDKit corre,
  online MOCKEADO con >50 unicas (verifica paginacion + dedup + REAL_MINING_OK), <50 ->
  INSUFFICIENT, no SMILES en JSON/CSV/HTML, RED->opp 0, LATAM categorico.
- Integrado: molecular_universe_search agrega `repurposing_source` (prefiere miner real si
  REAL_MINING_OK, si no curated brute_force; muestra curated/real/unique/mining_status).
  Process Center: paso + reporte.
- Verificacion: `pytest -q tests` -> **244 passed, 0 fallos**.

Sigue sin tratamiento/cura: hipotesis de repurposing de farmacos existentes para revision experta.

---

## 2026-06-20 - Claude (CLAUDE_SOLO): brute_force_repurposing_matrix (genericos reales, ChEMBL/RDKit)

Pedido: "cerrar la capacidad real de busqueda molecular" sin de_novo NCE. tooling_and_screening
ya estaba (Codex). Construido el minado honesto de farmacos APROBADOS/conocidos:

- NUEVO `branches/molecular_concept_constructor/brute_force_repurposing_matrix.py`: 7 farmacos
  conocidos (cinarizina/flunarizina/isradipina = Cav1.3/CACNA1D AMBER_REVIEW; metformina
  DATA_GAP por cortisol; prucalopride AMBER_LOW htr4_only; cisapride RED hERG; metyrapona RED
  por apagar cortisol = control del gate anti-cortisol). Iron gates worsen-only. Identifica por
  ChEMBL_ID (resuelto --online) + nombre + arquetipo de scaffold; NUNCA emite SMILES (test lo
  verifica en JSON y CSV). opportunity_index = ORDINAL DE TRIAJE (0-100, RED=0), NO afinidad.
  RDKit real (Gate 2 BBB/TPSA): cinarizina/metformina/metyrapona computados. CSV en
  research_workflows/reports/ (gitignored). `--online` resuelve ChEMBL real.
- Process Center: paso + reporte. NUEVO `tests/test_brute_force_repurposing.py` (5).
- Verificacion: `pytest -q tests` -> **239 passed, 0 fallos**.

Incluye tambien el commit de la rama tooling_and_screening_readiness de Codex (untracked) +
sus tests + integracion (molecular_universe_search/status_builder/process_center).

de_novo NCE sigue fuera. Esto NO es un tratamiento ni una cura: son hipotesis de repurposing
para revision experta humana.

---

## 2026-06-20 - Codex (CODEX_SOLO): tooling_and_screening_readiness + micro-screening readiness

Pedido: cerrar la capacidad real de busqueda molecular antes de de_novo NCE. Objetivo:
detectar herramientas reales, no inventar docking, crear benchmark minimo, preparar
micro-screening de 100-1000 compuestos conocidos por IDs publicos, integrar GUI/reportes
y dejar tests anti-fake.

Hecho:
- NUEVO `branches/molecular_concept_constructor/tooling_and_screening_readiness.py`:
  detecta RDKit, smina, vina, gnina, obabel/OpenBabel, fpocket, ChEMBL/PubChem/Europe PMC
  opt-in online, y ZINC/Enamine local (`CONFIGURED_LOCAL` o `NOT_CONFIGURED`).
  Si no hay smina/vina/gnina marca `TOOL_MISSING`, da instrucciones tecnicas y deja
  `fake_scores_emitted=False`, `score_fields=[]`, `kd_estimated_from_docking=False`.
- Benchmark minimo: HTR4 conocidos/riesgo, hERG/KCNH2 como countertarget, CACNA1D/Cav1.3
  como comparador, y CYP11B1/cortisol como bloqueo DATA_GAP. Cisapride queda RED/BLOCK;
  metformina queda DATA_GAP/BLOCK. No calcula Kd real desde docking.
- Micro-screening preparado (no HTVS): limite 100-1000, solo IDs publicos, safety gates,
  LATAM feasibility y blockers. Reporte publico sin `smiles`, `dose` ni `synthesis`.
- `molecular_universe_search.py` ahora incluye `screening_readiness` y deja de ser solo
  ledger: expone capacidad `READY_FOR_SMALL_SCREEN`/`DATA_GAP`/`NOT_READY`, docking guard
  y plan de micro-screening.
- GUI: Process Center agrega paso/reporte `Tooling/screening readiness`; ruta
  `drug_repurposing_selectivity` lo corre como paso 2 y abre su HTML.
- Dynamic map: `status_builder` enriquece `drug_repurposing_selectivity` con el estado
  del universe/readiness; `dynamic_status.json` ya muestra `DATA_GAP`, 14 agregados,
  `primary=0`, `green=0`.
- Tests: NUEVO `tests/test_tooling_and_screening_readiness.py` (7) + contrato reforzado
  en `tests/test_scaffold_and_universe.py`, incluido status_builder.

Estado actual del entorno: reporte generado con `capacity=DATA_GAP`, `docking=TOOL_MISSING`,
4 semillas benchmark, `green=0`, `lab_ready=False`. Esto es correcto: no se chequeo online
ni hay libreria local configurada, asi que no se declara READY.

Verificacion:
- `python -m py_compile ...` -> OK.
- `python -m branches.molecular_concept_constructor.tooling_and_screening_readiness` -> OK.
- `python -m branches.molecular_concept_constructor.molecular_universe_search` -> OK.
- `python -m dynamic_map.status_builder` -> OK (con RuntimeWarning benigno de runpy por import previo).
- `python -m pytest -q tests` -> **232 passed, 2 skipped**.
- `python -m pytest -q` desde raiz NO es invocacion valida: recoge backups historicos con
  nombres duplicados y carpetas NetMHC con permisos/symlinks.
- `git diff --check` -> OK; solo avisos CRLF.

Pendiente real:
- Para pasar de `DATA_GAP` a `READY_FOR_SMALL_SCREEN`: correr `--online` con red aprobada
  o configurar subconjunto local ZINC/Enamine; opcional instalar y registrar smina/vina/gnina.
- No iniciar de_novo NCE hasta tener motor/fuentes/benchmark realmente listos.

---

## 2026-06-20 - Claude (CLAUDE_SOLO): "HAZ TODO" = A+B+C+D (scaffold + universe + route card + ChEMBL)

Pedido: de_novo NCE evolver (RECHAZADO: fabricaria afinidad sin docking, emitiria estructuras
nuevas accionables -viola AI_DECISIONS #16-, claim "aniquilar adenoma"). En su lugar, "HAZ TODO"
sobre las 4 opciones honestas ofrecidas. Hecho (todo lab_ready=False, ningun GREEN):

- **(A+D) NUEVO `scaffold_neighborhood.py`**: RDKit (Murcko/BRICS) caracteriza scaffolds de leads
  CONOCIDOS (cinarizina/metformina/niclosamida) -> familia + hash NO reversible + ring/atom counts
  (NUNCA emite SMILES/estructura). Vecinos = farmacos APROBADOS conocidos (flunarizina, etc.) +
  similitud ChEMBL real (opt-in). No inventa moleculas.
- **(B) NUEVO `molecular_universe_search.py`**: orquestador HONESTO de la cascada de 9 etapas.
  Marca con verdad que corre (RDKit) y que NO (generativo/docking/ZINC/Enamine = NOT_AVAILABLE).
  Agrega 14 candidatos REALES de los motores (selectivity + chemical_space). Ningun GREEN.
- **(C) Route card dedicada "drug_repurposing_selectivity"**: guidance ES/EN + escalera STOP/GO
  ES/EN (GREEN prohibido) + nodo en registry + 4 exec steps reales + Process Center. NO se toco
  ROUTE_FLOW_LABELS (contrato len==16) -> aparece via la franja "Rutas adicionales".
- Tests: NUEVO `tests/test_scaffold_and_universe.py` (4). Contratos guidance/ladder/ui-audit OK.
- Verificacion: `pytest -q tests` -> **226 passed, 0 fallos**.

de_novo NCE = NO (sin docking/estructura -> afinidad fabricada; emitir estructuras viola el core;
NCE = lo menos accesible para LATAM). El valor real sigue en repurposing + revision experta humana.

---

## 2026-06-20 - Claude (CLAUDE_SOLO): chemical_space_explorer (triaje RDKit honesto, sin docking)

Pedido (Gemini): HTVS de billones (ZINC/Enamine) + docking Smina. Verificado en el entorno:
RDKit SI instalado (2026.03.1); smina/vina/gnina/obabel/diffdock NO; sin librerias locales.
El usuario eligio "Triaje RDKit + ChEMBL real" (no el cascaron de docking inerte).

Hecho:
- NUEVO `branches/molecular_concept_constructor/chemical_space_explorer.py`: triaje
  quimioinformatico REAL con RDKit sobre 6 compuestos CONOCIDOS/aprobados de las rutas
  (cinarizina/CACNA1D, claritromicina/KCNJ5, metformina/mTOR, niclosamida/Wnt, +
  prucalopride y cisapride como marcadores de RIESGO HTR4). Descriptores reales
  (MW/TPSA/cLogP/HBD/HBA/rotables/Lipinski/PAINS + heuristica BBB). SMILES publicos
  solo como INPUT, nunca en el output. Gates -> sin GREEN; cisapride RED (hERG);
  metformina DATA_GAP (cortisol). Docking=TOOL_MISSING; ZINC/Enamine=NOT_CONFIGURED.
  `--online` real: PubChem CID + Europe PMC. lab_ready=False.
- Process Center: paso ejecutable + reporte HTML.
- NUEVO `tests/test_chemical_space_explorer.py` (8): sin GREEN, htr4-only capado, docking
  no hace lab_ready, tools NOT_INSTALLED, sources NOT_CONFIGURED, LATAM categorico,
  hERG RED -> RED, RDKit corre de verdad (cinarizina MW 368.5, BBB_RISK_AMBER).
- Verificacion: `pytest -q tests` -> **222 passed, 0 fallos**.

Honestidad clave comunicada: docking NO da selectividad de tejido (HTR4 mismo receptor);
minar billones para NCE = lo MENOS accesible para LATAM (contradice repurposing). RDKit
solo es util para triar compuestos conocidos, no para "minar billones".

PENDIENTE / OFFER: route card dedicada (acoplada a ladders) sigue pendiente.

---

## 2026-06-20 - Claude (CLAUDE_SOLO): drug_repurposing_selectivity_engine (dossier + gates A-F)

Tarea (spec alineada con la disciplina del proyecto): motor de reposicionamiento +
falsacion con gates A-F, rutas 16-22, organ-risk, esquema de dossier, LATAM categorico.

Hecho (gates intactos, `lab_ready=False`, ningun GREEN posible):
- NUEVO `branches/molecular_concept_constructor/drug_repurposing_selectivity_engine.py`:
  8 candidatos/conceptos (macrolido/KCNJ5 AMBER_REVIEW, Cav1.3/CACNA1D AMBER_REVIEW,
  local-delivery AMBER_REVIEW; metformina/niclosamida/shielding/HTR4-density DATA_GAP;
  estatina RED por cortisol). Gates A-F worsen-only. organ_risk 6 organos. Evidencia REAL
  embebida (Europe PMC: cinarizina MED:40052842, KCNJ5 MED:40725432/38888173/39765659,
  HTR4 PMC10554204, beta-catenina MED:33338548). Online opt-in reusa literature_evidence.
- Embebido en `engine.build_summary()` (`selectivity_dossier`) + counts en
  `build_branch_status()` -> dynamic_status enriquecido (total/red/data_gap/amber/HIGH_LATAM/blockers).
- Process Center: paso ejecutable + reporte HTML abrible.
- NUEVO `tests/test_drug_repurposing_selectivity.py` (7): no GREEN, no actionable, inmuno N/A,
  sinergia DATA_GAP, cortisol-uncertainty bloquea, LATAM categorico, gates demote estatina.
- Verificacion: `pytest -q tests` -> **214 passed, 0 fallos**.

PENDIENTE / OFFER: route card dedicada "Drug Repurposing Selectivity" con guidance ES/EN +
STOP/GO ladder + nodo registry. NO hecho aun: ROUTE_GUIDANCE esta ACOPLADO a ladders
(test exige que toda ruta de guidance tenga ladder) y posiblemente a flow-labels; requiere
pasada multi-archivo verificada aparte para no romper la suite. Hoy se ve via la ruta
molecular_concept_constructor (embebida) + Process Center.

---

## 2026-06-20 - Claude (CLAUDE_SOLO): repurposing Hipotesis 9 + 3 fronteras + limpieza

Tarea: activar Hipotesis 9 (repurposing de genericos para hiperplasia bilateral, LATAM)
dentro de `branches/molecular_concept_constructor/`, integrar y limpiar deuda.

Hecho (gates intactos, `lab_ready=False`):
- NUEVO `branches/molecular_concept_constructor/repurposing.py` (6 hipotesis con gate por
  mecanismo): macrolido/KCNJ5 (la mas fundada, AMBER), CCB/CACNA1D, metformina/mTOR,
  estatina, niclosamida/Wnt-CTNNB1, combo RED. Embebido en `engine.build_summary()` ->
  lo muestra el boton/reporte/status existentes (sin ruta nueva).
  Runnable: `python -m branches.molecular_concept_constructor.repurposing`.
- 3 correcciones honestas hardcodeadas (AI_DECISIONS #17): inmuno N/A para small molecules,
  sinergia LINCS = DATA_GAP_BLOCKED (no inventada), gate B2-vs-B1 conceptual (sin % cortisol).
- NUEVO `tests/test_repurposing_catalog.py` (4).
- Limpieza: `evidence_ledger.csv` 124->3 filas + `append_record` IDEMPOTENTE (research_workflows);
  `ip_protector.py` excluido del tracking (.gitignore + `git rm --cached`, archivo conservado).
- Verificacion: `pytest -q tests` -> **206 passed, 0 fallos**.

PENDIENTE: commit+push (incluye fuente de la rama de Codex + esta sesion; aun sin commitear).
Smoke Tk bloqueado por Tcl local (no es fallo de codigo).

---

## 2026-06-20 - Codex (CODEX_SOLO): constructor conceptual molecular integrado

Pedido: "agregar al pipeline no solo el falsificador sino tambien crear el constructor
de la molecula o sustancia". Se implemento con frontera segura: constructor SI, pero
solo de arquetipos abstractos revisables; NO SMILES, NO estructura exacta, NO payload,
NO dosis, NO sintesis, NO secuencias accionables.

Hecho:
- Nueva rama `branches/molecular_concept_constructor/` con CLI
  `python -m branches.molecular_concept_constructor`.
- El motor genera 4 arquetipos (estrategias A-D), promueve 3 AMBER a revision y deja
  la doble-llave CYP11B2 en RED por riesgo B2-vs-B1. Siempre `lab_ready=False`,
  `constructible_now=False`, `primary=0`, `green=0`.
- Reportes: `docs/MOLECULAR_CONCEPT_CONSTRUCTOR.md` + HTML/JSON regenerables en
  `branches/molecular_concept_constructor/reports/` (gitignored).
- Integracion GUI bilingue:
  - Mapa/route screen: labels ES/EN, reporte abrible, comando ejecutable y evidencia
    "arquetipos abstractos / abstract archetypes".
  - Process Center: boton `branches.molecular_concept_constructor`.
  - Candidate Factory: el flujo ahora corre busqueda agresiva y despues constructor
    conceptual antes de actualizar mapa.
  - Guia `ROUTE_GUIDANCE` ES/EN + escalera STOP/GO ES/EN.
- `dynamic_map/status_builder.py` ahora enriquece la nueva ruta; `dynamic_status.json`
  muestra `generated=4`, `reserve=3`, `excluded=1`, `amber=3`, `red=1`,
  `best_candidate=htr4_photo_local_activation`.
- `branches/aggressive_hypothesis_search` incluye el constructor en la familia de
  modalidades/rutas no quirurgicas como paso posterior.
- Nueva regla en `docs/AI_DECISIONS.md` #16: constructor conceptual = arquetipos, no
  estructuras fabricables.

Verificacion:
- `python -m py_compile ...` (nueva rama + GUI/status/tests tocados) -> OK.
- `python -m json.tool dynamic_map/conn_cure_route_registry.json` -> OK.
- `python -m pytest -q tests/test_molecular_concept_constructor.py tests/test_gui_design_contract.py tests/test_route_guidance.py tests/test_validation_ladders.py tests/test_aggressive_hypothesis_search.py` -> 28 passed.
- `python -m pytest -q tests` -> 200 passed, 2 skipped.
- `git -c safe.directory=C:/DATA_LEAD_EC/PA_GUI diff --check` -> OK; solo avisos CRLF.
- Smoke Tk oficial sigue bloqueado por entorno local Tcl:
  `_tkinter.TclError: Can't find a usable init.tcl...`.

Pendiente real:
- El arbol ya venia sucio con artefactos generados/timestamps de sesiones previas
  (`research_workflows/reports/evidence_ledger.csv`, V30, etc.). No limpiar ni revertir
  sin instruccion explicita.
- Decidir sanitizar/excluir legacy protegido `multiagente_conn/tools/ip_protector.py`
  sigue pendiente.

---

## 2026-06-20 - Codex (CODEX_SOLO): cierre de integracion bilingue GUI/mapa

Pedido: continuar tras auditoria profunda del trabajo de Claude y terminar huecos de
doble idioma / GUI para las rutas nuevas. Hecho:
- GUI subprocess ahora hereda idioma activo via `CONN_CURE_LANG` tanto desde
  `gui/process_center_panel.py` como desde la ventana de ruta en
  `gui/discovery_map_panel.py`; los reportes `branches.report_i18n` ya no caen
  siempre al espanol cuando la GUI esta en ingles.
- `diagnostic_stratification` y `neoantigen_catalog` quedaron como comandos de
  primera clase en Process Center y con reportes HTML abribles desde Process Center
  y desde la pantalla de ruta.
- El mapa visual conserva el flujo principal y agrega una franja bilingue de
  "Rutas adicionales" para rutas registradas que antes quedaban invisibles por el
  limite de 2 nodos por etapa (incluye safety overflow, coexpression/falsifier/
  wetlab, diagnostica y neoantigenos).
- `dynamic_map/status_builder.py` ahora enriquece `dynamic_status` para las dos
  rutas nuevas: score conservador, counts, blocker, next_action y validation_requirement.
- Framing visible suavizado: "Diagnostico accesible" -> "Estratificacion accesible"
  en GUI/ladder/registry/reporte generado, manteniendo advertencias "NO diagnostico".

Verificacion:
- `python -m pytest -q tests/test_gui_design_contract.py tests/test_route_guidance.py tests/test_validation_ladders.py tests/test_diagnostic_stratification.py tests/test_neoantigen_catalog.py tests/test_aggressive_hypothesis_search.py` -> 33 passed.
- `python -m pytest -q tests` -> 196 passed, 2 skipped (201.62s).
- `python -m pytest -q` desde raiz NO es una invocacion valida ahora: intenta recolectar
  backups historicos y `multiagente_conn/apps` (NetMHCpan) con permisos/symlinks.
- `python -m py_compile gui/discovery_map_panel.py gui/process_center_panel.py dynamic_map/status_builder.py branches/diagnostic_stratification/engine.py branches/neoantigen_catalog/engine.py` -> OK.
- Smoke Tkinter del proyecto BLOQUEADO por entorno: `_tkinter.TclError: Can't find a usable init.tcl...` incluso con `TCL_LIBRARY`/`TK_LIBRARY` apuntando a Python310/tcl. No parece fallo de codigo.

Pendiente real:
- Decidir sanitizar/excluir legacy protegido `multiagente_conn/tools/ip_protector.py`
  y otros tools antiguos con framing vacuna/cura/tratamiento.
- Limpiar artefactos generados/timestamps y duplicados de `research_workflows/reports/evidence_ledger.csv`
  antes de commit/push.

---

## 2026-06-20 (cont.) - Claude (CLAUDE_SOLO): rama diagnostica + catalogo neoantigenos + GUI

Pedido: explorar la rama diagnostica accesible (LATAM) y los neoantigenos para TODAS
las mutaciones, integrados al mapa bilingue con ayuda. Hecho (aditivo, honesto):
- **`branches/diagnostic_stratification/`**: subtipo de APA por HUELLA ESTEROIDEA
  (18-oxocortisol por LC-MS/MS), accesible donde no hay AVS/PET (foco LATAM). Mapea
  KCNJ5 (hibridos altos) vs CACNA1D/ATP (bajos). NO diagnostica, requiere validacion
  local. -> docs/DIAGNOSTIC_STRATIFICATION.md. test (4).
- **`branches/neoantigen_catalog/`**: cataloga 21 mutaciones driver recurrentes (6 genes),
  4 ya cubiertas por peptide_hla, 17 por generar. Generador `mutant_windows` produce
  ventanas SOLO desde secuencia UniProt REAL (no inventa; rechaza wt-mismatch). AMBER
  hasta MS. -> docs/NEOANTIGEN_CATALOG.md. test (5).
- **GUI bilingue**: ambas en ROUTE_EXEC_STEPS (ejecutables desde Process Center, label+
  label_en), ROUTE_GUIDANCE + ROUTE_GUIDANCE_EN (ayuda ES/EN), y como nodos en
  conn_cure_route_registry.json (15 rutas). status_builder OK, GUI importa OK.
- Verificacion: 27 tests (contrato GUI + guidance + 2 ramas) + suite completa re-corriendo.

Nota Codex: commit+push de esta seccion fue confirmado despues en `3283e8f`.
Sigue pendiente decision `ip_protector.py` legacy.

---

## 2026-06-20 - Claude (CLAUDE_SOLO): 3 ramas de especificidad + sanitizacion cura

El usuario pidio "exponenciar" sin relajar gates. Recalibrado honesto: el motor del
proyecto es elegir BLANCOS especificos (no diseniar farmacos ni perseguir CRISPR/
radioligando, que son etapa/escala equivocadas para solo). Hecho (todo aditivo, opt-in,
lab_ready=False, gates intactos):
- **#1 `branches/selectivity_engine/`** — clasifica cada candidato por ESTRATEGIA de
  especificidad (marcador separado / neoantigeno / enzima-paralog-vital B2vsB1 /
  combinacion) + test mas barato + riesgo de paralog. Honesto: 0 HIGH; HTR4 = unica
  apuesta realista (MEDIUM). -> docs/SELECTIVITY_ENGINE.md
- **#2 `branches/literature_evidence/`** — Europe PMC + OpenAlex (gratis, legal, sin
  Sci-Hub). Opt-in --online, offline-safe. Verificado: CYP11B2=3042 hits reales.
- **#3 `branches/combinatorial_specificity/`** — proponedor AND-gate (HTR4+LHCGR/MC2R)
  como HIPOTESIS; requiere co-expresion. No afirma co-ocurrencia.
- **#4 sanitizacion** de framing "cura" en multiagente_conn (zona protegida, SOLO
  texto: docstrings/prompts/print/HTML; NO logica/identificadores/literatura/PMIDs).
  results/ gitignored. Preservado lo factual (cirugia curativa = correcto) y campos de
  API (curated_source_antigens). Residual conocido: `tools/ip_protector.py` (8, tool
  legacy de narrativa-IP/patente abandonada) -> revisar o excluir, NO editado a ciegas.
- 12 tests nuevos + framing tests 21/21 OK.

SIGUIENTE: commitear prolijo (arbol mezcla trabajo de Codex + estas ramas) y decidir
push/Public. Pendiente usuario: que hacer con ip_protector.py (legacy).

---

## 2026-06-19 - Codex (CODEX_SOLO): auditoria bilingue + busqueda agresiva opt-in

Objetivo del usuario: revisar profundamente inconsistencias/fallas de doble idioma,
fallas de interfaz/logica GUI, comandos ejecutables en GUI, y hacer mas agresiva la
busqueda de candidatos/hipotesis sin tocar el core protegido ni sobre-afirmar.

Hecho sin tocar `multiagente_conn/`:
- `gui/brief_no_confidencial.py`: el patch runtime ya no borra el boton `STOP/GO`
  de la barra inferior del mapa; agrega `Visual brief` + `STOP/GO` + modulo +
  `Update map` + `Back`. Dialogos/avisos del brief ahora usan texto ES/EN y se
  retiraron frases publicas que sugerian salida clinica/directa.
- `gui/candidate_factory_panel.py` y `gui/v35_candidate_factory_panel_patch.py`:
  estados dinamicos, mensajes de error, encabezados de Evidence Matrix, detalle de
  candidato, reporte canonical y run status quedan bilingues. El boton de cartera
  tambien genera el nuevo plan agresivo.
- `gui/validation3d_panel.py`: fuente, file picker y logs accionables de
  AlphaFold Server / ColabFold / ESMFold / Importer quedan localizados ES/EN.
- `gui/discovery_map_panel.py`, `gui/candidate_factory_gui_patch.py`,
  `gui/process_center_panel.py`, `gui/route_guidance.py`: Candidate Factory gana
  paso ejecutable `branches.aggressive_hypothesis_search` desde la GUI y traduccion
  EN del paso. Process Center tambien lo expone como comando runnable.
- Nueva rama aditiva `branches/aggressive_hypothesis_search/`: coordinador opt-in
  que lee reportes locales, escribe JSON/MD/HTML auditable y propone familias de
  busqueda mas amplia (factory, genome-wide coexpression, evidencia externa, gates,
  modalidades no quirurgicas, falsificacion, backlog experto). No cambia gates,
  scores, parsers ni lab_ready.
- `gui/experts_panel.py` + `gui/i18n.py`: el roadmap ya no termina en palabra de
  framing prohibida; queda en `external review` / `revision externa`.
- Tests nuevos/actualizados: `tests/test_aggressive_hypothesis_search.py` y
  `tests/test_gui_design_contract.py` cubren la ruta agresiva, STOP/GO preservado
  en brief, Candidate Factory bilingue y logs 3D bilingues.

Verificacion:
- `python -m py_compile ...` OK en todos los archivos Python tocados.
- `pytest -q tests/test_aggressive_hypothesis_search.py tests/test_gui_design_contract.py tests/test_ui_conservative_audit.py tests/test_route_guidance.py tests/test_validation_ladders.py`
  = 39 passed, 2 skipped.
- `pytest -q tests` = 175 passed, 2 skipped.

Notas de estado:
- Git requiere `git -c safe.directory=C:/DATA_LEAD_EC/PA_GUI ...` por dubious
  ownership del workspace (SID distinto). No se cambio config global.
- El working tree sigue mostrando reportes/docs generados por suites previas y por
  la suite completa (`docs/V30_*`, `research_workflows/reports/*`,
  `v30_research/results/*`). No revertirlos sin instruccion explicita del usuario.
- Los reportes generados de `branches/aggressive_hypothesis_search/reports/` y
  `__pycache__/` estan ignorados.

Pendiente real:
- Si el usuario exige cero fallback espanol en paneles historicos completos
  (Expertos editor interno, Atlas molecular, Kaggle), hacerlo en una pasada
  separada con captura visual/Tk; los flujos criticos auditados ya tienen contrato.

---

## 2026-06-19 - Codex (CODEX_SOLO): STOP/GO bilingue + framing publico legacy

Objetivo del usuario: revisar profundamente lo trabajado con Claude y terminar lo
faltante: doble idioma, comandos GUI y limpieza del lenguaje publico del core legado.

Hecho:
- `gui/validation_ladders.py` + `docs/STOP_GO_VALIDATION_LADDERS.md`: escalera
  STOP/GO EN/ES para todas las rutas de `ROUTE_GUIDANCE`, con GO, STOP, siguiente
  paso y ajuste permitido.
- `gui/route_guidance.py` y `gui/discovery_map_panel.py`: cada ruta expone boton
  `STOP/GO`; en la ventana de proceso imprime la escalera localizada en consola.
- `multiagente_conn/README.md`, `SCIENCE.md`, `config.py`, `reporter.py` y
  `agents/agent8_director.py`: saneado textual conservador para repo publico.
  No se cambiaron parsers, scoring, formatos JSON ni nombres legacy.
- Tests nuevos: `tests/test_validation_ladders.py` y
  `tests/test_public_framing_contract.py`. Contratos GUI actualizados.

Verificacion:
- `python -m py_compile ...` OK en GUI, tests y archivos legacy tocados.
- `pytest -q tests/test_validation_ladders.py tests/test_public_framing_contract.py tests/test_gui_design_contract.py tests/test_route_guidance.py tests/test_ui_conservative_audit.py`
  = 39 passed, 2 skipped.
- `pytest tests -q` = 171 passed, 2 skipped.
- Smoke Tk oficial sigue bloqueado por entorno local Python/Tcl: falta `init.tcl`
  en `Python310\tcl\tcl8.6`.

Pendiente:
- Si se quiere sanitizacion total del arbol historico `multiagente_conn/`, hacerlo
  como una tarea separada y con matriz de compatibilidad, porque hay identificadores
  y artefactos v28/v29 que contienen vocabulario legacy por trazabilidad.

---

## 2026-06-19 - Claude (CLAUDE_SOLO): repo preparado para PUBLICO (open-source)

Estado: repo `CURE-CONN` LISTO para hacerse Public. Hecho: Apache-2.0 + CONTRIBUTING/
CODE_OF_CONDUCT/SECURITY/DISCLAIMER/PR-template, README ingles-primero, historial
limpiado (git-filter-repo) de outreach privado (borradores_email + outreach_package) y
dist/ ZIPs, ramas/tags backup borrados de GitHub (solo `main`). 165 tests OK. Detalle en
AI_HANDOFF 2026-06-19. Backup: `C:\DATA_LEAD_EC\CURE-CONN-backup-PRE-FILTER-20260619.bundle`.

SIGUIENTE (usuario, manual): GitHub Settings -> Public + branch protection en `main`
(PR+review) + activar Issues/Discussions. PENDIENTE decision: sanitizar lenguaje
"la cura existe" en `multiagente_conn/` (zona protegida) o excluirlo del repo publico.

---

## 2026-06-19 - Codex (CODEX_SOLO): comandos GUI + auditoria bilingue amplia

Objetivo del usuario: "los comandos deben poder ejecutarse en GUI" y revisar cada
detalle visible para que CONN-CURE sea una aplicacion doble idioma.

Hecho sin tocar `multiagente_conn/`:
- `gui/process_center_panel.py`: el Centro de Procesos ahora tiene selector de
  "comandos por ruta del mapa" y puede ejecutar cualquier ruta de `ROUTE_EXEC_STEPS`
  o alias (`python -m ...` y scripts locales) con salida en vivo.
- `gui/discovery_map_panel.py`: Candidate Factory queda en el catalogo base del mapa
  (10 rutas), con 7 pasos ejecutables, labels EN/ES, notas EN/ES, report HTML y
  botones que dicen `Run steps` solo si hay motor real; si no, `Open checklist`.
- `gui/main_window.py`: relabel de tabs por referencia de widget, no por indice fijo,
  para que la pestana Procesos no desordene idiomas al alternar ES/EN.
- `gui/route_guidance.py` + `gui/candidate_factory_gui_patch.py`: Candidate Factory
  tiene guia completa ES/EN y pasos traducidos.
- Auditoria de textos visibles: Dashboard, Roles, Candidate Factory, Brief visual,
  Stages, Experts/Roadmap, Outreach y ayuda V34.3/V34.2 limpian lenguaje viejo y
  usan framing conservador (hipotesis/revision/evidencia externa).
- `tests/test_gui_design_contract.py`: contratos nuevos para comandos GUI por ruta,
  relabel de tabs sin indices fijos y ausencia de claims prohibidos en fuentes GUI
  activas (excepto sanitizadores internos / nombre propio CONN-CURE).

Verificacion:
- `pytest -q tests/test_gui_design_contract.py tests/test_route_guidance.py tests/test_ui_conservative_audit.py`
  = 31 passed, 2 skipped.
- `pytest tests -q` = 163 passed, 2 skipped.
- Verificacion sin Tk: 11 rutas ejecutables/alias, `candidate_factory` con 7 pasos,
  ES `Ejecutar pasos / Fabrica de candidatos`, EN `Run steps / Candidate Factory`.
- Smoke Tk completo sigue bloqueado por entorno local Tcl: falta `init.tcl` en
  `Python310\tcl\tcl8.6`.

Pendiente real:
- Si se quiere "cero restos" tambien en paneles historicos inactivos/sanitizadores,
  hacerlo con cuidado porque algunos contienen esas palabras para bloquearlas.

---

## 2026-06-19 - Codex (CODEX_SOLO): cierre bilingue EN/ES en mapa de rutas

Objetivo del usuario: terminar el doble idioma bilingue visible en la pantalla
`PROCESO DE RUTA / ROUTE PROCESS`, especialmente al estar en modo EN.

Hecho sin tocar `multiagente_conn/`:
- `gui/discovery_map_panel.py`: pantalla activa de ruta usa claves i18n para titulo,
  volver, pasos Input/Evidence/Blocker/Output, panel de decision, linea de estado,
  hover cards y barra inferior.
- `gui/brief_no_confidencial.py`: boton naranja del header queda suscrito al cambio
  de idioma; override de barra inferior usa `Run steps`, `Visual brief`, `Update map`,
  `Back to flow` en EN.
- `tests/test_gui_design_contract.py`: contrato nuevo para evitar que la vista activa
  vuelva a hardcodear textos espanoles.

Verificacion:
- `python -m py_compile gui/discovery_map_panel.py gui/brief_no_confidencial.py tests/test_gui_design_contract.py`
- `pytest -q tests/test_gui_design_contract.py tests/test_route_guidance.py` = 13 passed.
- `pytest tests -q` = 160 passed, 2 skipped.
- Smoke Tk no pudo arrancar por entorno local: falta `init.tcl` en la instalacion de
  Python/Tcl, no por error de codigo. Verificacion i18n sin ventana OK:
  ES `PROCESO DE RUTA / Ejecutar pasos`; EN `ROUTE PROCESS / Run steps / Visual brief`.

Pendiente: si el usuario quiere, revisar despues textos internos del generador
`brief_no_confidencial` que producen el documento en espanol; la UI principal ya
queda bilingue en la ruta senalada.

---

## 2026-06-19 - Codex (CODEX_SOLO): cierre de tests para de-risk false-positive killer

Se reviso el ultimo texto de Claude: quedo cortado tras agregar robustez por-muestra,
doble riesgo IHC barato vs gasto caro, docs HTR4/peptide-HLA y surfaceome.

Codex cerro la brecha de pruebas sin tocar `multiagente_conn/`:
- `tests/test_wetlab_derisk.py`: HTR4 LOW solo para IHC, PET/ligando y delivery siguen
  HIGH; genes peptide-HLA bloquean T-cell hasta MS; LOW exige robustez por-muestra;
  no triple_confirmed sin dos datasets independientes no vacios.
- `tests/test_surfaceome_and_repro.py`: dynamic status vs manifest; surfaceome bloquea
  gasto caro hasta IHC.

Verificacion: `pytest -q tests/test_wetlab_derisk.py tests/test_surfaceome_and_repro.py`
= 23 passed. `pytest tests -q` = 159 passed, 2 skipped.

Pendiente de higiene: el working tree contiene cambios reales de Claude + reportes/cache
regenerados por pruebas (`candidate_factory`, `theranostics`, V30/research_workflows,
V35 audit). No limpiar con restore sin aprobacion explicita del usuario.

---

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

<!-- BEGIN AI_CURRENT_TASK_FRONTIER_CYCLE_8_C_20260628 -->
# Current task - after frontier cycle 8 / Campaign C

Documented: 2026-06-28. Latest production frontier state: `cycle=8`, `campaign=C` (`Mutation/subtype model discovery`).

What just happened:
- Campaign J was already present in production before this session, so this session followed `frontier_next_steps.json` and ran Campaign C exactly once.
- Command run: `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign C`.
- Result: 7 subtype-model rows accepted, 7 single-feature controls rejected as `TRIVIAL_SINGLE_FEATURE_MODEL`.
- Current cumulative artifacts: 188 accepted rows, 147 rejected rows, all `LEVEL_0_SYNTHETIC_SMOKE`.
- Focused test before production: `python -m pytest -q tests/test_frontier_discovery_engine.py` -> 72 passed.

Current blockers:
- No real PA cohort with non-invasive/dynamic inputs plus FFPE/ddPCR/NGS labels has been loaded.
- Campaign C models classify `*_like` subtypes only; they do not call an exact mutation.
- Truth ladder cannot move above LEVEL_0 from synthetic smoke.

Next task:
- Run exactly one bounded frontier cycle for Campaign D (`Neoantigen / peptide discovery`) unless another AI has already advanced it. If D is already done, read `frontier_next_steps.json` and run the next least-run implemented campaign.
<!-- END AI_CURRENT_TASK_FRONTIER_CYCLE_8_C_20260628 -->

<!-- BEGIN AI_CURRENT_TASK_FRONTIER_CYCLE_10_E_20260628 -->
# Current task - after frontier cycle 10 / Campaign E

Documented: 2026-06-28. Latest production frontier state: `cycle=10`, `campaign=E`
(`Surfaceome AND/NOT gate discovery`).

What just happened:
- Campaign E was still the least-run implemented campaign (`run_count=0`) in `frontier_next_steps.json`.
- Focused test before production: in-process `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])`
  -> 72 passed.
- Production run: in-process `run_frontier_cycle(campaign="E")`.
- Result: 60 surfaceome AND/NOT gate rows accepted, 202 controls rejected.
- Current cumulative artifacts: 312 accepted rows, 598 rejected rows, campaigns A+B+C+D+E+F+G+H+I+J all
  present with `run_count=1`, all `LEVEL_0_SYNTHETIC_SMOKE`.

Current blockers:
- Campaign E uses a curated ordinal 0-3 smoke matrix, not protein measurement.
- Positive-pair heart/brain exclusion, vital-organ/immune penalties and NOT-gate checks are computational
  controls only.
- No HPA/GTEx/single-cell surfaceome confirmation or adrenal tissue multiplex IHC/flow/spatial confirmation
  has been loaded.
- Surface gates are localisation/signature hypotheses only; they do not establish mutation identity,
  peptide presentation, cell recognition, human use or lab-ready status.

Next task:
- Run exactly one bounded frontier cycle for Campaign A (`Non-invasive variables discovery`) because all
  A-J campaigns now have `run_count=1` and `frontier_next_steps.json` recommends A by tie-break. If another
  AI has already advanced A, read `frontier_next_steps.json` and run the next least-run implemented campaign.
<!-- END AI_CURRENT_TASK_FRONTIER_CYCLE_10_E_20260628 -->
