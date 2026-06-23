# PROMPT_BLOOD_COMPUTE_ONLY.md

OBJETIVO PRINCIPAL:
Construir un motor COMPUTACIONAL real para la rama blood/urine/saliva.

No quiero investigación narrativa.
No quiero reportes como producto.
No quiero que la IA escriba inferencias manuales.
Quiero que el resultado salga de código ejecutado por el pipeline.

La rama principal ahora es:

blood / urine / saliva signatures
→ feature generation
→ feature permutation
→ model training
→ cross-validation
→ bootstrap stability
→ permutation importance
→ ablation
→ mutation/subtype hypothesis
→ candidate gene
→ neoantigen prioritization.

Este trabajo debe ser COMPUTE-ONLY MODE.

---

## 0. Reglas absolutas

No hagas commit.
No hagas push.
No borres archivos.
No uses `git reset --hard`.
No uses `git clean`.
No toques `.env`, claves, tokens, credenciales ni datos privados.
No propongas dosis, consumo humano, tratamiento, vector, terapia ni cura.

No termines con un reporte narrativo.
Termina con código, CSVs, manifest, tests y RUN_EVIDENCE.md actualizado.

Toda salida debe diferenciar claramente:

* resultado computacional;
* smoke sintético;
* heurística de baja confianza;
* literatura solamente rechazada.

---

## 1. Archivos a revisar primero

Ejecuta y revisa:

```bash
git status --short
git diff --stat
python -m branches.molecular_concept_constructor.apa_discovery_candidate_factory
```

Lee:

```text
branches/molecular_concept_constructor/apa_discovery_candidate_factory.py
branches/molecular_concept_constructor/known_facts_registry.yaml
tests/test_apa_discovery_candidate_factory.py
gui/candidate_factory_discovery_panel.py
gui/i18n.py
RUN_EVIDENCE.md
```

Busca si ya existe alguna función de blood signatures. Si existe, mejórala. Si no existe, créala.

---

## 2. Motor obligatorio a implementar

Implementa o mejora una función pública llamada:

```python
run_blood_signature_permutation_engine()
```

y, si conviene, funciones auxiliares como:

```python
build_blood_signature_search_space()
generate_blood_feature_permutations()
train_blood_signature_models()
score_blood_signature_models()
build_blood_to_neoantigen_bridge()
```

El motor debe ejecutar cómputo real:

1. Construir espacio de búsqueda de features.
2. Permutar combinaciones de features.
3. Entrenar modelos.
4. Calcular validación cruzada.
5. Calcular bootstrap stability.
6. Calcular permutation importance.
7. Calcular feature ablation.
8. Detectar leakage.
9. Marcar confounders.
10. Conectar las mejores firmas con genes/mutaciones/neoantígenos candidatos.

---

## 3. Archivos obligatorios de salida

Debe generar estos archivos en:

```text
research_workflows/reports/apa_discovery_factory/
```

Archivos requeridos:

```text
blood_signature_search_space.csv
blood_signature_permutation_results.csv
blood_signature_model_leaderboard.csv
blood_to_neoantigen_signature_bridge.csv
blood_signature_compute_manifest.json
```

Además debe actualizar:

```text
novel_blood_signature_candidates.csv
candidate_validation_experiments.csv
rejected_known_or_trivial_candidates.csv
discovery_run_manifest.json
RUN_EVIDENCE.md
```

---

## 4. Columnas obligatorias: blood_signature_search_space.csv

Debe contener:

```text
feature_id
feature_name
sample_type
feature_family
raw_or_derived
formula
requires_real_data
synthetic_available
allowed_in_permutation
known_trivial_if_alone
notes
```

Feature families mínimas:

```text
aldosterone_axis
renin_axis
potassium_axis
hybrid_steroids
urine_steroids
saliva_steroids
dynamic_response
imaging_context
mutation_hint
medication_adjustment
```

---

## 5. Columnas obligatorias: blood_signature_permutation_results.csv

Cada fila debe tener:

```text
candidate_id
signature_formula
features_used
sample_type
dynamic_condition
target
algorithm
n_input_rows
n_features_tested
n_permutations
cv_score
cv_std
bootstrap_stability
permutation_importance
ablation_drop
leakage_flag
confounder_flags
synthetic_smoke
inference_source
confidence_tier
novelty_score
known_fact_overlap
next_experiment
why_not_trivial
```

Regla: ninguna fila puede entrar al leaderboard si falta:

```text
n_permutations
cv_score
bootstrap_stability
ablation_drop
next_experiment
inference_source
```

---

## 6. Columnas obligatorias: blood_signature_model_leaderboard.csv

Debe contener el ranking final computado:

```text
rank
candidate_id
signature_formula
features_used
target
algorithm
cv_score
cv_std
bootstrap_stability
permutation_importance
ablation_drop
model_score
synthetic_smoke
inference_source
confidence_tier
predicted_mutation_or_subtype
candidate_gene
neoantigen_priority_group
next_experiment
```

La fórmula del `model_score` debe estar en el código y en el manifest.

Ejemplo:

```text
model_score = 0.35*cv_score + 0.25*bootstrap_stability + 0.20*ablation_drop + 0.10*permutation_importance - leakage_penalty - synthetic_penalty - trivial_penalty
```

Puedes ajustar pesos, pero deben quedar explícitos.

---

## 7. Columnas obligatorias: blood_to_neoantigen_signature_bridge.csv

Este es el archivo más importante.

Debe conectar:

firma computada
→ mutación/subtipo probable
→ gen candidato
→ neoantígenos candidatos
→ HLA requerido
→ validaciones.

Columnas obligatorias:

```text
candidate_id
signature_formula
features_used
predicted_mutation_or_subtype
candidate_gene
neoantigen_candidates
neoantigen_source
hla_needed
needs_netmhcpan
needs_blast
needs_ms
needs_tcell
mutation_mapping_logic
inference_source
synthetic_smoke
confidence_tier
next_experiment
why_this_matters
do_not_overclaim
```

Regla crítica:

No afirmar mutación exacta sin FFPE/ddPCR/secuenciación.
Usar términos como:

```text
KCNJ5-like
CACNA1D-like
ATP1A1_ATP2B3_ion_pump_like
CTNNB1-like
APA_unilateral_like
bilateral_hyperplasia_like
APCC_micronodular_like
```

No usar lenguaje de certeza clínica.

---

## 8. Inference source obligatorio

Toda fila debe tener exactamente uno de estos valores:

```text
pipeline_computation
pipeline_computation_synthetic_smoke
heuristic_rule_low_confidence
literature_prior_only_rejected
```

Regla:

Solo pueden entrar al leaderboard:

```text
pipeline_computation
pipeline_computation_synthetic_smoke
```

Todo lo que sea:

```text
heuristic_rule_low_confidence
literature_prior_only_rejected
```

debe ir a:

```text
rejected_known_or_trivial_candidates.csv
```

No aceptar como candidato principal:

```text
ARR solo
aldosterone solo
renin solo
potassium solo
18oxoF solo
18OHF solo
cortisol solo
literatura sin cómputo
explicación en markdown sin CSV
fila sin n_permutations
fila sin cv_score
fila sin bootstrap_stability
fila sin ablation_drop
fila sin next_experiment
```

---

## 9. Features y combinaciones a permutar

Genera computacionalmente combinaciones de 2, 3 y 4 features.

No escribir manualmente 5 firmas bonitas. Debe haber permutación.

Incluir familias como:

```text
steroid ratios
aldosterone/renin/potassium interactions
18oxoF/cortisol × suppressed_renin
18OHF × potassium × CT nodule size
saliva/plasma steroid ratios
urine/plasma steroid ratios
dynamic_delta_aldosterone × hybrid_steroid_index
medication_adjusted_steroid_index
ACTH_response_features
posture_response_features
saline_response_features
captopril_response_features
sEV_ddPCR_signal × steroid_index
cfDNA_mutation_hint × steroid_index
```

Si no existe el dato real, crear feature sintética determinista solo para smoke test, con:

```text
synthetic_smoke=True
inference_source=pipeline_computation_synthetic_smoke
confidence_tier=SMOKE_ONLY_NOT_BIOLOGICAL_RESULT
```

---

## 10. Targets obligatorios

El motor debe intentar mapear firmas hacia:

```text
KCNJ5-like
CACNA1D-like
ATP1A1_ATP2B3_ion_pump_like
CTNNB1-like
APA_unilateral_like
bilateral_hyperplasia_like
APCC_micronodular_like
```

Si no existe cohorte real, crear labels sintéticos deterministas solo para smoke test, marcados claramente.

---

## 11. Algoritmos mínimos

Implementar al menos estos si están disponibles en sklearn:

```text
logistic_regression_l1
elastic_net_logistic
random_forest
gradient_boosting
mutual_information_filter
```

Si algún algoritmo no está disponible, registrarlo en manifest como `algorithm_unavailable`, no inventar resultados.

Cada algoritmo debe producir:

```text
cv_score
cv_std
bootstrap_stability
permutation_importance
ablation_drop
```

---

## 12. Smoke sintético

Si no hay cohorte real, crear una cohorte sintética determinista para probar el pipeline.

Debe ser reproducible:

```text
random_seed = 0
```

Pero marcar todo:

```text
synthetic_smoke=True
inference_source=pipeline_computation_synthetic_smoke
confidence_tier=SMOKE_ONLY_NOT_BIOLOGICAL_RESULT
```

No fingir que es dato biológico real.

---

## 13. Rechazo duro

Enviar a `rejected_known_or_trivial_candidates.csv`:

```text
ARR solo
aldosterone solo
renin solo
potassium solo
18oxoF solo
18OHF solo
cortisol solo
cualquier firma de un solo marcador estándar
cualquier literatura sin cómputo
cualquier heurística no computada
```

Cada rechazo debe tener:

```text
branch
candidate
reason
overlap
```

---

## 14. Manifest obligatorio

Crear:

```text
blood_signature_compute_manifest.json
```

Debe incluir:

```text
generated_at
input_mode
synthetic_smoke
random_seed
n_input_rows
n_raw_features
n_derived_features
n_total_features
n_feature_combinations
n_permutations
n_models_trained
algorithms_attempted
algorithms_available
algorithms_unavailable
score_formula
top10_candidate_ids
files_written
tests_run
honesty_warning
```

---

## 15. Tests obligatorios

Crear o actualizar tests para validar:

1. `blood_signature_search_space.csv` existe.
2. `blood_signature_permutation_results.csv` existe.
3. `blood_signature_model_leaderboard.csv` existe.
4. `blood_to_neoantigen_signature_bridge.csv` existe.
5. `blood_signature_compute_manifest.json` existe.
6. ARR solo se rechaza.
7. 18oxoF solo se rechaza.
8. blood genera combinaciones, no solo marcadores únicos.
9. cada fila del leaderboard tiene `n_permutations`.
10. cada fila del leaderboard tiene `cv_score`.
11. cada fila del leaderboard tiene `bootstrap_stability`.
12. cada fila del leaderboard tiene `ablation_drop`.
13. cada fila del bridge tiene `predicted_mutation_or_subtype`.
14. cada fila del bridge tiene `candidate_gene`.
15. cada fila del bridge tiene `neoantigen_candidates` o explicación computacional.
16. cada fila del bridge tiene `next_experiment`.
17. no se afirma mutación exacta sin FFPE/ddPCR/secuenciación.
18. `synthetic_smoke=True` si se usa cohorte sintética.
19. `inference_source` pertenece al enum permitido.
20. nada con `literature_prior_only_rejected` entra al leaderboard.

Ejecutar mínimo:

```bash
python -m pytest -q tests/test_apa_discovery_candidate_factory.py
```

Si creas un test nuevo, ejecutarlo también.

---

## 16. GUI

Actualizar Candidate Factory GUI para destacar una sección:

ES:

```text
Firma sanguínea → neoantígeno
```

EN:

```text
Blood signature → neoantigen
```

Debe mostrar:

```text
top blood signatures
predicted mutation/subtype
candidate gene
neoantigen candidates
next experiment
synthetic smoke warning
compute-only mode
```

Actualizar i18n ES/EN y tests si aplica.

---

## 17. RUN_EVIDENCE.md

Actualizar `RUN_EVIDENCE.md` con una sección nueva:

```text
Candidate Factory v3 — Blood Compute-Only Engine
```

Debe incluir:

```text
comandos ejecutados
archivos generados
número de features
número de combinaciones
número de permutaciones
número de modelos entrenados
algoritmos usados
top 10 firmas blood computadas
top 10 bridge hacia neoantígenos
qué es synthetic smoke
qué depende de datos reales
tests ejecutados
riesgos
```

---

## 18. Criterio de éxito

Solo puedes terminar si existen:

```text
blood_signature_search_space.csv
blood_signature_permutation_results.csv
blood_signature_model_leaderboard.csv
blood_to_neoantigen_signature_bridge.csv
blood_signature_compute_manifest.json
```

y además:

```text
tests ejecutados
RUN_EVIDENCE.md actualizado
git status revisado
sin commit
sin push
```

Si no puedes, crea:

```text
BLOCKER_REAL.md
```

con:

```text
comando exacto
error exacto
causa probable
3 alternativas intentadas
siguiente paso exacto
```

No termines con explicación.
Termina con CSVs, manifest, tests y RUN_EVIDENCE.md.


ADDENDUM CRÍTICO — TRUTH LADDER Y VERIFICACIÓN INMUNOINFORMÁTICA REAL

Antes de continuar o cerrar el objetivo, aplica esta regla adicional al PROMPT_BLOOD_COMPUTE_ONLY.md.

No aceptes ningún resultado como candidato serio si no tiene un nivel explícito de verdad computacional.

Implementa en el pipeline un campo obligatorio llamado:

truth_level

Valores permitidos:

LEVEL_0_SYNTHETIC_SMOKE
LEVEL_1_COMPUTED_WITH_ASSUMED_HLA
LEVEL_2_COMPUTED_WITH_REAL_HLA
LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION
LEVEL_4_MS_PRESENTATION_CONFIRMED
LEVEL_5_TCELL_RECOGNITION_CONFIRMED

Regla:

* LEVEL_0 solo prueba que el motor funciona. No es resultado biológico.
* LEVEL_1 usa HLA asumido/poblacional. Sirve para priorización débil.
* LEVEL_2 requiere HLA real del paciente.
* LEVEL_3 requiere HLA real + mutación real confirmada por FFPE/ddPCR/NGS.
* LEVEL_4 requiere inmunopeptidómica LC-MS/MS que confirme presentación natural.
* LEVEL_5 requiere ensayo T-cell, ELISpot, tetramer o equivalente.

Ningún candidato puede llamarse “strong”, “high confidence”, “validated”, “ready”, “lab-ready” ni “serious” si está debajo de LEVEL_3.

Ningún neoantígeno puede considerarse validado si está debajo de LEVEL_4.

Añade columnas obligatorias a:

blood_to_neoantigen_signature_bridge.csv
blood_signature_model_leaderboard.csv
neoantigen_candidate_factory.csv
discovery_candidates_master.csv si aplica

Columnas nuevas:

truth_level
hla_status
mutation_status
sequence_status
netmhcpan_status
mhcflurry_status
blast_status
ms_status
tcell_status
computational_reliability
biological_validation_status
do_not_overclaim_reason

Valores esperados:

hla_status:
REAL_HLA
ASSUMED_HLA
POPULATION_HLA
MISSING_HLA

mutation_status:
REAL_MUTATION_CONFIRMED
ASSUMED_MUTATION
SUBTYPE_LIKE_ONLY
MISSING_MUTATION_CONFIRMATION

sequence_status:
REAL_UNIPROT_SEQUENCE
PATIENT_DERIVED_SEQUENCE
SYNTHETIC_SMOKE_SEQUENCE
MISSING_SEQUENCE

netmhcpan_status:
RUN_OK
NEEDS_NETMHCPAN
NOT_AVAILABLE
FAILED_WITH_ERROR

mhcflurry_status:
RUN_OK
NEEDS_MHCFLURRY
NOT_AVAILABLE
FAILED_WITH_ERROR

blast_status:
RUN_OK
NEEDS_BLAST
NOT_AVAILABLE
FAILED_WITH_ERROR

ms_status:
MS_CONFIRMED
NEEDS_MS
NOT_DONE

tcell_status:
TCELL_CONFIRMED
NEEDS_TCELL
NOT_DONE

computational_reliability:
SMOKE_ONLY
LOW
MEDIUM
HIGH_COMPUTATIONAL_ONLY
EXPERIMENTALLY_SUPPORTED

biological_validation_status:
NOT_VALIDATED
MUTATION_CONFIRMED_ONLY
PRESENTATION_CONFIRMED
T_CELL_CONFIRMED

Reglas duras:

1. Si synthetic_smoke=True, entonces truth_level debe ser LEVEL_0_SYNTHETIC_SMOKE.
2. Si no hay HLA real, no puede pasar de LEVEL_1.
3. Si no hay mutación real confirmada por FFPE/ddPCR/NGS, no puede pasar de LEVEL_2.
4. Si no hay MS inmunopeptidómica, no puede pasar de LEVEL_3.
5. Si no hay T-cell assay, no puede pasar de LEVEL_4.
6. Si NetMHCpan o MHCflurry no se ejecutan, el candidato no puede tener computational_reliability=HIGH_COMPUTATIONAL_ONLY.
7. Si BLAST no se ejecuta, el candidato debe quedar con safety_status=NEEDS_BLAST y no puede estar en top tier.
8. Si la secuencia es SYNTHETIC_SMOKE_SEQUENCE, debe penalizarse fuertemente y quedar claramente como placeholder.
9. No inventes resultados de NetMHCpan, MHCflurry, BLAST, MS o T-cell. Si no están disponibles, escribe NEEDS_* o FAILED_WITH_ERROR.
10. Todo candidato debe tener do_not_overclaim_reason.

Añade tests obligatorios:

* test_truth_level_exists_in_bridge
* test_synthetic_smoke_is_level_0
* test_missing_hla_cannot_exceed_level_1
* test_missing_real_mutation_cannot_exceed_level_2
* test_missing_ms_cannot_exceed_level_3
* test_missing_tcell_cannot_exceed_level_4
* test_no_high_computational_reliability_without_netmhcpan_mhcflurry_blast
* test_no_validated_word_for_unvalidated_candidates
* test_do_not_overclaim_reason_present

Actualiza RUN_EVIDENCE.md con una sección:

“Truth ladder / reliability gate”

Debe explicar cuántos candidatos quedaron en cada nivel:

LEVEL_0_SYNTHETIC_SMOKE = ?
LEVEL_1_COMPUTED_WITH_ASSUMED_HLA = ?
LEVEL_2_COMPUTED_WITH_REAL_HLA = ?
LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION = ?
LEVEL_4_MS_PRESENTATION_CONFIRMED = ?
LEVEL_5_TCELL_RECOGNITION_CONFIRMED = ?

No cierres el trabajo hasta que esta compuerta exista en código, CSVs, manifest, tests y RUN_EVIDENCE.md.


ADDENDUM CRÍTICO — LATAM CORE / NO IMAGING DEPENDENCE

El motor blood/urine/saliva debe ser útil para LATAM, especialmente donde AVS, PET específico, lectura adrenal experta y pruebas avanzadas no están disponibles o no son confiables.

Regla principal:

NO permitas que el ranking principal dependa de imagen.

Las variables de imagen pueden existir solo como contexto opcional, pero no pueden dominar el modelo ni el Top-10 principal.

Crear un modo obligatorio:

LATAM_CORE_NO_IMAGING

Este modo debe generar un leaderboard separado:

research_workflows/reports/apa_discovery_factory/blood_signature_model_leaderboard_LATAM_CORE.csv

Este leaderboard debe excluir:

ct_lateralization_index
ct_nodule_size
AVS
adrenal_vein_sampling
Pentixafor
PET
imaging_lateralization
radiology_nodule_side

Si alguna de esas variables aparece en el Top-10 LATAM_CORE, el test debe fallar.

Crear también:

research_workflows/reports/apa_discovery_factory/blood_signature_model_leaderboard_OVERALL.csv

Diferencia:

* OVERALL puede usar imagen como contexto.
* LATAM_CORE_NO_IMAGING no puede usar imagen.
* El resultado principal para el usuario debe ser LATAM_CORE_NO_IMAGING.

Clasificar cada feature con:

latam_availability_tier

Valores permitidos:

LATAM_ROUTINE
LATAM_SENDOUT
LATAM_SPECIALIZED
NOT_LATAM_PRACTICAL

Ejemplos:

aldosterone = LATAM_ROUTINE
renin = LATAM_ROUTINE
ARR = LATAM_ROUTINE
potassium = LATAM_ROUTINE
cortisol = LATAM_ROUTINE
18oxocortisol = LATAM_SENDOUT
18hydroxycortisol = LATAM_SENDOUT
LCMS_steroid_panel = LATAM_SENDOUT
ACTH_dynamic_delta = LATAM_SPECIALIZED
posture_response = LATAM_ROUTINE_OR_SPECIALIZED
captopril_response = LATAM_ROUTINE_OR_SPECIALIZED
saline_response = LATAM_SPECIALIZED
HLA_typing = LATAM_SPECIALIZED
NGS_ddPCR_FFPE = LATAM_SPECIALIZED
MS_immunopeptidomics = NOT_LATAM_PRACTICAL
CT_lateralization = NOT_LATAM_CORE
AVS = NOT_LATAM_PRACTICAL

Crear columnas obligatorias:

latam_availability_tier
requires_imaging
requires_avs
requires_pet
requires_lcms
requires_hla_typing
requires_ffpe
usable_in_latam_core
latam_core_reason

Reglas duras:

1. Si requires_imaging=True, usable_in_latam_core=False.
2. Si requires_avs=True, usable_in_latam_core=False.
3. Si requires_pet=True, usable_in_latam_core=False.
4. El leaderboard LATAM_CORE no puede usar features con usable_in_latam_core=False.
5. El Top-10 LATAM_CORE debe contener solo sangre/orina/saliva/dinámica simple.
6. El motor debe reportar dos resultados:

   * best_overall
   * best_latam_core
7. RUN_EVIDENCE.md debe mostrar ambos rankings y explicar si el ranking overall depende de imagen.
8. Si el mejor candidato overall usa CT/AVS/PET, debe advertir:
   "NOT LATAM CORE — imaging-dependent".

Prioridad de variables LATAM_CORE:

Panel mínimo:

* aldosterone
* renin
* ARR
* potassium
* cortisol

Panel intermedio:

* 18oxocortisol
* 18hydroxycortisol
* hybrid_steroid_index
* urine steroid ratios
* saliva/plasma steroid ratios

Panel dinámico opcional:

* delta_aldosterone_ACTH
* posture_response
* captopril_response
* saline_response

Prohibido que el sistema diga que una firma es útil para LATAM si depende de:

* CT lateralization
* AVS
* PET
* inmunopeptidómica
* NGS/ddPCR de tejido
* HLA typing

Esas pruebas pueden aparecer como validación posterior, no como screening LATAM core.

Tests obligatorios:

test_latam_core_leaderboard_exists
test_latam_core_top10_has_no_imaging
test_ct_lateralization_not_in_latam_core
test_avs_not_in_latam_core
test_pet_not_in_latam_core
test_latam_availability_tier_present
test_best_overall_and_best_latam_core_both_reported
test_imaging_dependent_candidates_marked_not_latam_core
test_run_evidence_reports_latam_core_ranking

Actualizar RUN_EVIDENCE.md con sección:

"LATAM feasibility gate / no-imaging core"

Debe incluir:

* top 10 overall
* top 10 LATAM core
* qué variables fueron excluidas por imagen/AVS/PET
* qué panel mínimo se podría pedir en LATAM
* qué panel requiere envío externo
* qué panel es solo validación avanzada

ADDENDUM CRÍTICO — NO WEB RESEARCH / COMPUTE ONLY / TOOL EXECUTION ONLY

Este trabajo NO es revisión bibliográfica.

Prohibido producir resultados nuevos basados solo en:

* búsqueda web;
* lectura de papers;
* razonamiento narrativo;
* inferencia manual de IA;
* “según la literatura”;
* tablas escritas a mano.

Solo cuentan como resultados principales los que salgan de código ejecutado por el pipeline.

Regla:

1. Si el resultado sale de permutación/modelo/cross-validation/bootstrap/ablation/permutation-importance, puede entrar al CSV computacional.
2. Si el resultado sale de NetMHCpan/MHCflurry/BLAST realmente ejecutado, puede entrar como evidencia computacional.
3. Si el programa no está instalado o no se puede ejecutar, NO inventes el resultado. Marca:

   * NEEDS_NETMHCPAN
   * NEEDS_MHCFLURRY
   * NEEDS_BLAST
   * NOT_AVAILABLE
   * FAILED_WITH_ERROR
4. Si algo viene solo de literatura o de una regla manual, va a rejected_known_or_trivial_candidates.csv con:
   inference_source=literature_prior_only_rejected
   o
   inference_source=heuristic_rule_low_confidence

Crear un archivo obligatorio:

research_workflows/reports/apa_discovery_factory/tool_execution_audit.json

Ese archivo debe registrar para cada herramienta:

tool_name
expected_command
detected
version
command_executed
exit_code
stdout_excerpt
stderr_excerpt
status

Herramientas mínimas a auditar:

* python sklearn
* pandas/numpy
* RDKit
* BLAST/blastp si existe
* MHCflurry si existe
* NetMHCpan si existe
* HLA typing tool si existe localmente
* cualquier wrapper IEDB si existe localmente

No usar web como sustituto de ejecución local.

Si NetMHCpan/MHCflurry/BLAST no están disponibles localmente:

* no inventar scores;
* no poner RUN_OK;
* no subir truth_level;
* no poner computational_reliability=HIGH_COMPUTATIONAL_ONLY.

LATAM_CORE debe ser recalculado por código:

* reconstruir search space;
* filtrar variables con usable_in_latam_core=True;
* regenerar combinaciones;
* reentrenar modelos;
* recalcular cv_score;
* recalcular bootstrap_stability;
* recalcular permutation_importance;
* recalcular ablation_drop;
* escribir blood_signature_model_leaderboard_LATAM_CORE.csv.

No copiar el leaderboard OVERALL y borrar columnas. Debe ser un run computacional separado.

RUN_EVIDENCE.md debe incluir:

* comandos ejecutados;
* modelos entrenados para OVERALL;
* modelos entrenados para LATAM_CORE;
* features excluidas por imagen/AVS/PET;
* herramientas detectadas;
* herramientas no disponibles;
* qué resultados vienen de cómputo;
* qué resultados son smoke;
* qué resultados son solo NEEDS_*.

No cierres si no existe:
tool_execution_audit.json
blood_signature_model_leaderboard_LATAM_CORE.csv
RUN_EVIDENCE.md actualizado
tests de LATAM_CORE
tests de tool audit
