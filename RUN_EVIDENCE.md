# RUN_EVIDENCE.md — Candidate Factory v2 (CONN-CURE / PA_GUI)

> Evidencia de ejecución de `PROMPT_CANDIDATE_FACTORY_V2.md`.
> Generado: 2026-06-22 · Modo: `AI_MODE = CLAUDE_SOLO`.
> **Sin commit / sin push** (por instrucción explícita del objetivo).
> Todos los candidatos son **hipótesis computacionales**, NO terapias. Predicho ≠ presentado;
> presentado ≠ seguro. Ninguna salida propone dosis, consumo humano, tratamiento ni cura.

---

## 1. Comandos ejecutados

```bash
# baseline
git status --short
git diff --stat
python -m branches.molecular_concept_constructor.apa_discovery_candidate_factory

# tras las mejoras v2 (regenera las 8 tablas + manifest)
python -m branches.molecular_concept_constructor.apa_discovery_candidate_factory

# tests del módulo
python -m pytest -q tests/test_apa_discovery_candidate_factory.py     # 27 passed
python -m pytest -q tests/test_gui_design_contract.py                 # 14 passed

# smoke GUI (sidebar + panel + render del resumen con métricas nuevas)
python -c "from gui.candidate_factory_discovery_panel import CandidateFactoryDiscoveryPanel; ..."
```

Salida del run final:

```
[factory] novel: blood=12 surface=40 molecule=14 neoantigen=114 | rejected_trivial=19 | master=180
[factory] top: MOL-009(molecule,0.6302), MOL-008(molecule,0.6099), MOL-007(molecule,0.598), ...
[factory] tables -> research_workflows/reports/apa_discovery_factory
```

---

## 2. Conteos antes / después de v2

| Métrica | Antes (v1) | Después (v2) | Comentario |
|---|---|---|---|
| novel blood | 12 | 12 | igual (combinaciones CV) |
| novel surface | 40 | 40 | igual (AND/NOT gates) |
| novel molecule | 14 | 14 | igual; +3 seeds ahora **rechazados** explícitamente |
| novel neoantigen | 114 | 114 | igual en conteo, pero **penalizados** por smoke sintético |
| rejected trivial | 14 | **19** | +5: añade ARR, 18oxoF, 3 seed drugs + más singles de superficie |
| duplicados detectados | 0 (no había dedup) | **4** | de-novo BRICS / péptidos ya en proyecto |
| master (ranking) | 180 | 180 | mismo universo, **ranking recalibrado** |
| total_generated | (no se reportaba) | **199** | 180 master + 19 rechazados |
| synthetic_smoke | (no se reportaba) | **114** | neoantígenos sin FASTA real (placeholders) |

**Cambio cualitativo clave (recalibración del ranking maestro):**

- **Antes:** el Top-10 era 100 % `surface` (monocultivo): GATE-074/075/093… todos empatados en 0.6925.
- **Después:** el Top-10 mezcla **molecule (análogos de compuesto real)** + **surface**, y los neoantígenos
  smoke caen al fondo. La diferencia es honesta: un compuesto real / una secuencia UniProt real pesa
  más que una matriz de expresión sintética-pero-fundamentada o que una secuencia smoke.

---

## 3. Top 10 candidatos (recalibrados, provenance-aware)

| # | Rama | ID | Descripción | Score | Provenance | Tier |
|---|---|---|---|---|---|---|
| 1 | molecule | MOL-009 | pool_analog_of_cinnarizine | 0.6302 | known_analog_real_compound | NEW_CANDIDATE_COMPUTATIONAL |
| 2 | molecule | MOL-008 | pool_analog_of_verapamil | 0.6099 | known_analog_real_compound | NEW_CANDIDATE_COMPUTATIONAL |
| 3 | molecule | MOL-007 | pool_analog_of_cinnarizine | 0.5980 | known_analog_real_compound | NEW_CANDIDATE_COMPUTATIONAL |
| 4 | molecule | MOL-006 | pool_analog_of_nifedipine | 0.5916 | known_analog_real_compound | NEW_CANDIDATE_COMPUTATIONAL |
| 5 | molecule | MOL-005 | pool_analog_of_nifedipine | 0.5902 | known_analog_real_compound | NEW_CANDIDATE_COMPUTATIONAL |
| 6 | molecule | MOL-004 | pool_analog_of_nifedipine | 0.5900 | known_analog_real_compound | NEW_CANDIDATE_COMPUTATIONAL |
| 7 | surface | GATE-066 | LHCGR AND GnRHR AND NOT MC2R | 0.5319 | synthetic_grounded_expression | NEW_COMBINATION |
| 8 | surface | GATE-067 | LHCGR AND GnRHR AND NOT AGTR1 | 0.5319 | synthetic_grounded_expression | NEW_COMBINATION |
| 9 | surface | GATE-074 | LHCGR AND CYP11B2 AND NOT MC2R | 0.5187 | synthetic_grounded_expression | NEW_COMBINATION |
| 10 | surface | GATE-075 | LHCGR AND CYP11B2 AND NOT AGTR1 | 0.5187 | synthetic_grounded_expression | NEW_COMBINATION |

> Siguiente experimento del candidato #1: *HAC15/H295R aldosterone + CYP11B2/CYP11B1 selectivity + hERG +
> viability* (ensayo in vitro, sin dosis ni uso humano). Cada candidato del master lleva su `next_experiment`.

---

## 4. Rechazados por trivial / conocido / duplicado (19)

`rejected_known_or_trivial_candidates.csv`:

| Rama | Candidato | Razón | Overlap |
|---|---|---|---|
| blood | ratio_18oxoF_cortisol | KNOWN_TRIVIAL | cortisol;ratio_18oxof_cortisol |
| blood | **ratio_arr (ARR)** | KNOWN_TRIVIAL | arr;ratio_arr |
| surface | **HTR4** | KNOWN_TRIVIAL | htr4 |
| surface | GIPR / LHCGR / GnRHR | KNOWN_TRIVIAL | (single-marker = no es AND-gate) |
| surface | MC2R | KNOWN_TRIVIAL | mc2r |
| surface | **CXCR4** | KNOWN_TRIVIAL | cxcr4 |
| surface | **CYP11B2** | KNOWN_TRIVIAL | cyp11b2 |
| surface | AGTR1 / VAV3 / RXFP1 | KNOWN_TRIVIAL | single-marker |
| molecule | **seed_drug_cinnarizine / nifedipine / verapamil** | KNOWN_TRIVIAL | seed drug directo |
| neoantigen | FLAMAVDNL / GVLSGEFLK / CPEGIILRL / RWIGAILCF | ALREADY_EXISTS_IN_PROJECT | dedup vs proyecto |

✅ Cumple la regla del prompt: **HTR4, CYP11B2, CXCR4, ARR** y los péptidos conocidos del proyecto
aparecen explícitamente en el CSV de rechazados. **Seed drugs directos = rechazados.**

---

## 5. Archivos generados (8 obligatorios, en `research_workflows/reports/apa_discovery_factory/`)

| Archivo | Filas | Bytes |
|---|---|---|
| discovery_candidates_master.csv | 180 | 74 887 |
| novel_blood_signature_candidates.csv | 12 | 4 674 |
| surface_and_gate_candidates.csv | 40 | 11 751 |
| molecule_analog_candidates.csv | 14 | 8 993 |
| neoantigen_candidate_factory.csv | 114 | 46 711 |
| candidate_validation_experiments.csv | 180 | 29 143 |
| rejected_known_or_trivial_candidates.csv | 19 | 907 |
| discovery_run_manifest.json | — | 5 099 |

> Estas tablas están **gitignored** (output regenerable). El código de la fábrica, el registro de hechos
> conocidos, el panel GUI y los tests sí están versionados.

---

## 6. Qué es SINTÉTICO (no fingir que es dato real)

- **Neoantígenos (114):** TODOS provienen de `SYNTHETIC_SMOKE` porque NO hay FASTA real de UniProt local.
  La fábrica lo marca con `synthetic_smoke=True`, `provenance="synthetic_smoke"`,
  `candidate_tier="PREDICTED_ONLY_SYNTHETIC_SEQUENCE"` y **penaliza la novelty ×0.4** (≈0.22 en vez de 0.55).
  El manifest lleva `synthetic_smoke_warning` y la GUI lo muestra como ⚠. → son **placeholders** hasta que
  se coloque un FASTA real en `branches/neoantigen_catalog/sequences/`.
- **Cohorte de sangre:** cohorte sintética determinista (`_synthetic_blood_cohort`, seed=0) para el smoke;
  `provenance="synthetic_cohort"` y penalización de provenance. Con una cohorte real (`cohort=...`) pasa a
  `real_cohort`.
- **Matriz de superficie (MARKERS):** tabla de expresión **curada sintética-pero-fundamentada**
  (`provenance="synthetic_grounded_expression"`, penalizada). Datos reales por-órgano se enchufan con el
  mismo esquema.
- **Moléculas de-novo (BRICS):** estructuras **inventadas in-silico** (`in_silico_only=True`,
  `provenance="de_novo_in_silico"`, penalización 0.15). NO son compuestos reales.

## 7. Qué depende de DATOS REALES (cuello de botella honesto)

- **blood:** una cohorte etiquetada (labels FFPE) para ajustar firmas con CV anidada real.
- **surface:** datos de expresión de superficie/GPCR por órgano para los AND/NOT-gates.
- **molecule:** RDKit (presente, 2026.03.1) + pool/semillas públicas → análogos reales por Tanimoto ECFP4.
- **neoantigen:** mutaciones recurrentes (presentes) **+ secuencia UniProt real** para ventanas peptídicas;
  luego NetMHCpan/MHCflurry (HLA del paciente) → MS-immunopeptidómica → ensayo de células T.
- `binding_score`, `processing_score`, `blast_risk`, `organ_risk` = `NEEDS_*` (NUNCA inventados).
  Un `NEEDS_*` no se cuenta como candidato por sí solo; markdown nunca es candidato.

---

## 8. Mejoras técnicas v2 implementadas

1. **novelty_score más estricto** — combinaciones con marcador conocido: `0.18 + 0.13·k − 0.06·(hits−1)`,
   cap 0.6 (antes `0.45 + 0.12·k`, cap 0.85). Péptido nuevo base 0.55 (antes 0.7). De-novo 0.75 (antes 0.9).
2. **Deduplicación** — `dedup_candidates()` con `dedup_key` canónico por rama (set de features / set de
   marcadores+NOT / SMILES canónico RDKit / secuencia peptídica). Quita duplicados dentro del run
   (`DUPLICATE_IN_RUN`) y contra candidatos ya existentes del proyecto (`ALREADY_EXISTS_IN_PROJECT`).
   En este run detectó **4**.
3. **Penalización por smoke sintético** — provenance `synthetic_smoke` → novelty ×0.4 + penalización 0.25 en
   el ranking; warning en manifest y GUI.
4. **Ranking maestro recalibrado** — score provenance-aware:
   `0.22·nov + 0.16·evidence + 0.16·testability + 0.14·subtype + 0.10·safety + 0.07·data + 0.15·provenance
   − off_target − synthetic_penalty`. Rompe el monocultivo de superficie del v1.
   Moléculas se diferencian por la **seed_similarity real** (Tanimoto), evitando empates planos.
5. **rejected_known_or_trivial_candidates.csv** ahora contiene HTR4, CYP11B2, CXCR4, ARR, seed drugs y
   péptidos conocidos con etiqueta legible.
6. **GUI Candidate Factory** muestra: total generados, nuevos, rechazados, **Top-10**, **siguiente
   experimento** del top, y **aviso de smoke sintético**. (i18n ES/EN con paridad verificada.)

---

## 9. Tests ejecutados

`python -m pytest -q tests/test_apa_discovery_candidate_factory.py` → **27 passed** (328.88 s; RDKit/BRICS lento).

Cobertura nueva (además de los 19 previos):
- `test_novelty_score_is_stricter` — combo con marcador conocido < 0.5.
- `test_dedup_drops_duplicates_and_project_existing` — dedup in-run + vs proyecto.
- `test_synthetic_smoke_neoantigens_penalized` — novelty ≤ 0.30 + tier sintético.
- `test_rejected_csv_lists_known_targets_and_seeds` — HTR4/CYP11B2/CXCR4/ARR/seed_drug en rechazados.
- `test_master_ranking_recalibrated_and_diverse` — Top-10 ≥ 2 ramas, neoantigeno no lidera.
- `test_manifest_has_totals_and_smoke_warning` — total_generated / novel_total / synthetic_smoke / duplicates.
- `test_no_needs_or_markdown_counted_as_candidate` — ningún candidate_id es `NEEDS_*` ni `*.md`.
- `test_gui_shows_new_metric_keys` — cdf_total / cdf_synthetic_warning / cdf_next_exp (ES+EN).

`python -m pytest -q tests/test_gui_design_contract.py` → **14 passed** (sin palabras prohibidas; paridad i18n).

Smoke GUI: sidebar = 19 items (incluye `factory`); panel construye y `_render_summary` imprime
Total generados / Aviso smoke / Siguiente experimento / Top candidatos.

---

## 10. Riesgos / límites honestos

- **El techo no sube por más código.** El cuello de botella es DATO/WET-LAB: sin FASTA real los
  neoantígenos son placeholders (smoke); sin cohorte etiquetada las firmas de sangre son exploratorias;
  la matriz de superficie es curada-sintética. Esto es limitación de dato, no de software.
- **Riesgo de sobre-lectura del Top-10:** los análogos de molécula lideran por `provenance` real, NO por
  afinidad demostrada — `predicted_activity_type` es "in-silico hypothesis, NOT validated" y todos los
  riesgos (hERG/CYP/cardiaco/CNS) son `NEEDS_PREDICTION`. No usar el ranking como prioridad clínica.
- **De-novo BRICS:** estructuras inventadas; NO sintetizar/consumir. Solo cribado in-silico conceptual.
- **AND-gates de superficie:** ningún gate habilita ataque selectivo sin identidad mutante; son firmas
  diagnósticas/localización, validables por IHC/flow en FFPE.
- **Determinismo:** seeds fijos (cohorte synthetic seed=0, BRICS rng=0) → reproducible, pero el conteo de
  de-novo puede variar levemente con la versión de RDKit.
- Ninguna salida = terapia / vector seguro / dosis / uso humano. `GUARD` todo en `False`; `lab_ready=False`.

---

# Candidate Factory v3 — Blood Compute-Only Engine

> Evidencia de ejecución de `PROMPT_BLOOD_COMPUTE_ONLY.md`.
> Generado: 2026-06-22 · Modo: `AI_MODE = CLAUDE_SOLO` · **Sin commit / sin push**.
> **COMPUTE-ONLY**: cada número sale de código ejecutado (no narrativa, no inferencia manual de la IA).
> La rama de sangre/orina/saliva corre como motor real: *search space → permutación → modelos → CV →
> bootstrap → permutation importance → ablación → leakage/confounders → puente a neoantígenos*.

## 11.1 Comandos ejecutados

```bash
git status --short                                            # solo PROMPT_BLOOD_COMPUTE_ONLY.md (M)
python -m branches.molecular_concept_constructor.apa_discovery_candidate_factory      # baseline
python -m branches.molecular_concept_constructor.apa_blood_signature_compute_engine   # motor compute-only
python -m pytest -q tests/test_blood_signature_compute_engine.py                      # 28 passed (121 s)
python -m pytest -q tests/test_apa_discovery_candidate_factory.py tests/test_gui_design_contract.py  # 41 passed (335 s)
```

Salida del motor:

```
[blood-engine] features=20 permutable=18 combos=67 permutations=2624 models=132
[blood-engine] leaderboard=77 rejected=11 algos=[elastic_net_logistic, gradient_boosting,
               logistic_regression_l1, mutual_information_filter, random_forest]
```

## 11.2 Archivos generados (5 obligatorios, en `research_workflows/reports/apa_discovery_factory/`)

| Archivo | Filas | Bytes |
|---|---|---|
| blood_signature_search_space.csv | 20 features | 3 184 |
| blood_signature_permutation_results.csv | 88 (77 computadas + 11 rechazadas) | 57 831 |
| blood_signature_model_leaderboard.csv | 77 | 38 095 |
| blood_to_neoantigen_signature_bridge.csv | 15 | 14 761 |
| blood_signature_compute_manifest.json | — | 9 797 |

Tablas de la fábrica v2 **actualizadas** en el mismo run (regeneradas por sus tests):
`novel_blood_signature_candidates.csv`, `candidate_validation_experiments.csv`,
`rejected_known_or_trivial_candidates.csv`, `discovery_run_manifest.json`.

## 11.3 Cómputo realizado (del manifest, reproducible con `random_seed=0`)

| Métrica | Valor |
|---|---|
| n_input_rows (cohorte sintética) | 150 |
| features (raw / derived / total) | 7 / 13 / **20** |
| features permutables | 18 (las 2 de `mutation_hint` se excluyen: leakage de su propia etiqueta) |
| combinaciones de features (2/3/4) | **67** distintas → 77 candidatos (combo × subtipo) |
| permutaciones ejecutadas (permutation-importance shuffles) | **2 624** |
| modelos entrenados/evaluados | **132** |
| algoritmos | logistic_regression_l1 · elastic_net_logistic · random_forest · gradient_boosting · mutual_information_filter (5/5 disponibles, 0 unavailable) |
| familias de features | aldosterone_axis, renin_axis, potassium_axis, hybrid_steroids, urine_steroids, saliva_steroids, dynamic_response, imaging_context, mutation_hint, medication_adjustment (10/10) |

`model_score = 0.35·cv + 0.25·bootstrap_stability + 0.20·ablation_drop_norm + 0.10·permutation_importance
− leakage_penalty(0.15) − synthetic_penalty(0.10) − trivial_penalty(0.25)` (en código y en el manifest).

## 11.4 Top 10 firmas blood computadas (leaderboard)

| # | ID | Firma (features ×) | Subtipo probable | Algoritmo | cv | boot | ablación | model_score |
|---|---|---|---|---|---|---|---|---|
| 1 | BSIG-057 | plasma_renin × ct_lateralization_index | bilateral_hyperplasia_like | gradient_boosting | 0.981 | 1.0 | 0.062 | **0.631** |
| 2 | BSIG-059 | ARR × ct_lateralization_index | bilateral_hyperplasia_like | random_forest | 0.985 | 1.0 | 0.067 | 0.624 |
| 3 | BSIG-060 | ARR × ct_nodule_size | bilateral_hyperplasia_like | random_forest | 0.916 | 1.0 | 0.088 | 0.615 |
| 4 | BSIG-001 | hybrid_steroid_index × delta_aldo_acth | KCNJ5_like | logistic_regression_l1 | 0.940 | 1.0 | 0.076 | 0.610 |
| 5 | BSIG-005 | delta_aldo_acth × 18oxoF | KCNJ5_like | logistic_regression_l1 | 0.925 | 1.0 | 0.061 | 0.597 |
| 6 | BSIG-064 | plasma_renin × ct_lateral × ct_nodule_size | bilateral_hyperplasia_like | gradient_boosting | 0.986 | 1.0 | 0.005 | 0.578 |
| 7 | BSIG-007 | hybrid_steroid_index × delta_aldo_acth × ct_lateral | KCNJ5_like | random_forest | 0.942 | 1.0 | 0.028 | 0.576 |
| 8 | BSIG-062 | plasma_renin × ARR × ct_lateral | bilateral_hyperplasia_like | gradient_boosting | 0.987 | 1.0 | 0.006 | 0.576 |
| 9 | BSIG-066 | plasma_renin × ARR × ct_lateral × ct_nodule_size | bilateral_hyperplasia_like | logistic_regression_l1 | 0.992 | 1.0 | 0.000 | 0.572 |
| 10 | BSIG-061 | ct_lateralization_index × ct_nodule_size | bilateral_hyperplasia_like | elastic_net_logistic | 0.945 | 1.0 | 0.003 | 0.571 |

> El leaderboard mapea hacia los **7 subtipos** (no es monocultivo). `ablation_drop` positivo = la
> combinación multivariable supera a sus sub-firmas; cuando cae a ~0 (BSIG-066) significa que un solo par ya
> capturaba la señal — el score baja en consecuencia, que es lo correcto.

## 11.5 Top bridge firma → neoantígeno

| ID | Subtipo probable | Gen candidato | Neoantígenos candidatos | Fuente |
|---|---|---|---|---|
| BSIG-001/005/007 | KCNJ5_like | KCNJ5 | G151R:INARLPQR · **L168R:CPEGIILRL** · T158A:STVWYKDA | SMOKE + ALREADY_IN_PROJECT |
| BSIG-057/059/060/061/062/064/066 | bilateral_hyperplasia_like | no_single_somatic_driver | *explicación computacional*: sin driver somático recurrente → rama neoantígeno no aplica; requiere FFPE para excluir APCC focal | NOT_APPLICABLE |

- El gen KCNJ5 reutiliza el péptido **real ya del proyecto** (`CPEGIILRL`, L168R, vía
  `neoantigen_catalog.ALREADY_IN_PROJECT`); G151R/T158A se generan como ventanas desde **secuencia
  SYNTHETIC_SMOKE** (no hay FASTA UniProt local) → marcados `synthetic_smoke=True`.
- `bilateral_hyperplasia_like` honestamente **no** propone neoantígeno (no hay driver somático único);
  da explicación computacional, satisfaciendo el contrato sin inventar.
- Todo el bridge: `hla_needed=NEEDS_HLA_TYPING`, `needs_netmhcpan/blast/ms/tcell=yes`, subtipos `*_like`
  (jamás mutación exacta sin FFPE/ddPCR/secuenciación), `do_not_overclaim` en cada fila.

## 11.6 Qué es SYNTHETIC SMOKE (no fingir dato real)

- **Cohorte (150 sujetos):** `make_blood_cohort(seed=0)` — un subtipo latente determinista genera
  distribuciones de features con **solape realista** (AUC 0.7–0.99, no separación perfecta). Toda fila:
  `inference_source=pipeline_computation_synthetic_smoke`, `synthetic_smoke=True`,
  `confidence_tier=SMOKE_ONLY_NOT_BIOLOGICAL_RESULT`.
- **Secuencias de neoantígeno:** ventanas desde secuencia smoke (sin FASTA local) → `SYNTHETIC_SMOKE`,
  excepto el péptido real ya del proyecto.
- **Diferenciación obligatoria del prompt:** resultado computacional (`BSIG-*`, smoke) ≠ heurística de baja
  confianza (`BHEUR-*`, `heuristic_rule_low_confidence`) ≠ literatura rechazada (`BLIT-*`,
  `literature_prior_only_rejected`) ≠ marcador estándar trivial solo (`BTRIV-*`, `KNOWN_TRIVIAL_SINGLE`).
  Solo `pipeline_computation*` y no-trivial entran al leaderboard.

## 11.7 Qué depende de DATOS REALES (cuello de botella honesto)

- **Cohorte etiquetada FFPE/ddPCR/NGS**: sin ella NO hay resultado biológico — solo prueba de que el motor
  corre. Enchufar una cohorte real cambia `input_mode` a `pipeline_computation` (no smoke).
- **Secuencia UniProt real** en `branches/neoantigen_catalog/sequences/`: convierte las ventanas de SMOKE a
  reales (mismo código, `bridge._load_local_sequence`).
- **HLA del paciente + NetMHCpan/MHCflurry + MS-immunopeptidómica + ensayo de células T**: todo `NEEDS_*`,
  nunca inventado.

## 11.8 Tests ejecutados

`python -m pytest -q tests/test_blood_signature_compute_engine.py` → **28 passed** (121 s). Cubre las 20
validaciones de la sección 15 (existencia de los 5 archivos; ARR/18oxoF solos rechazados; combinaciones
2/3/4 reales; leaderboard con n_permutations/cv/bootstrap/ablation; bridge con subtipo/gen/neoantígeno/
next_experiment; sin mutación exacta; synthetic_smoke flag; enum de inference_source; nada
`literature_prior_only_rejected` en el leaderboard) + extras (columnas de contrato, orden por model_score,
diversidad de subtipos, fórmula/algoritmos del manifest, guard sin uso humano, paridad i18n ES/EN del panel
"Firma sanguínea → neoantígeno").

`python -m pytest -q tests/test_apa_discovery_candidate_factory.py tests/test_gui_design_contract.py` →
**41 passed** (335 s) — sin regresiones tras tocar i18n y el panel de la fábrica.

## 11.9 GUI

Panel **Fábrica de Candidatos** ampliado con sección destacada **🩸 Firma sanguínea → neoantígeno
(motor compute-only)**: botón que corre el motor (subprocess, sin comandos), botón "Ver puente
firma→neoantígeno", y un bloque que lee `blood_signature_compute_manifest.json` y muestra modo
compute-only, conteos (features/combos/permutaciones/modelos/algoritmos), **aviso de smoke sintético**,
top firmas (subtipo · gen · score) y top bridge (gen → péptidos → siguiente experimento). i18n ES/EN con
paridad verificada por test.

## 11.10 Riesgos / límites honestos

- **El techo lo pone el dato, no el código.** Con cohorte sintética todo es SMOKE; los AUC altos son
  separabilidad sintética, no evidencia biológica. Nunca lab-ready.
- **No sobre-leer el leaderboard:** `bilateral_hyperplasia_like` lidera porque `ct_lateralization_index`
  separa fuerte en el sintético; en datos reales eso es justamente un confounder de imagen a ajustar
  (`confounder_flags` lo marca).
- **Leakage:** las features `mutation_hint` (sEV/ddPCR, cfDNA) se excluyen de la permutación porque
  predicen su propia etiqueta; viven solo en el bridge como readout molecular.
- **Determinismo:** seeds fijos → reproducible; el conteo exacto de combos puede variar si cambia la
  selección MI por versión de sklearn.
- Ninguna salida = terapia / vector / dosis / uso humano / cura. `GUARD` todo en `False`; `lab_ready=False`.

---

# Truth ladder / reliability gate (ADDENDUM CRÍTICO)

> Compuerta de verdad computacional. Ningún candidato es "strong/high-confidence/validated/ready/lab-ready/
> serious" por debajo de **LEVEL_3**; ningún neoantígeno es "validado" por debajo de **LEVEL_4**. La regla
> vive en **código** (`branches/molecular_concept_constructor/truth_ladder.py`, fuente única reutilizada),
> en los **CSVs** (12 columnas nuevas), en el **manifest** y en **tests**.

## 12.1 Las 6 niveles y la escalera

| Nivel | Requiere | En este run |
|---|---|---|
| LEVEL_0_SYNTHETIC_SMOKE | nada — solo prueba que el motor corre | cohorte sintética |
| LEVEL_1_COMPUTED_WITH_ASSUMED_HLA | cómputo con HLA asumido/poblacional (HLA no real) | análogos de compuesto **real** |
| LEVEL_2_COMPUTED_WITH_REAL_HLA | HLA real del paciente | — (no hay HLA real) |
| LEVEL_3_..._REAL_MUTATION | HLA real + mutación FFPE/ddPCR/NGS | — |
| LEVEL_4_MS_PRESENTATION_CONFIRMED | inmunopeptidómica LC-MS/MS | — |
| LEVEL_5_TCELL_RECOGNITION_CONFIRMED | ensayo T-cell / ELISpot / tetramer | — |

12 columnas añadidas a `blood_signature_model_leaderboard.csv`, `blood_to_neoantigen_signature_bridge.csv`,
`neoantigen_candidate_factory.csv` y `discovery_candidates_master.csv`: `truth_level`, `hla_status`,
`mutation_status`, `sequence_status`, `netmhcpan_status`, `mhcflurry_status`, `blast_status`, `ms_status`,
`tcell_status`, `computational_reliability`, `biological_validation_status`, `do_not_overclaim_reason`.

## 12.2 Reglas duras codificadas (`truth_ladder.assess_truth`)

1. `synthetic_smoke=True` → `LEVEL_0`. 2. Sin HLA real → no pasa de `LEVEL_1`. 3. Sin mutación real
confirmada → no pasa de `LEVEL_2`. 4. Sin MS → no pasa de `LEVEL_3`. 5. Sin T-cell → no pasa de `LEVEL_4`.
6. Sin NetMHCpan+MHCflurry ejecutados → `computational_reliability` no puede ser `HIGH_COMPUTATIONAL_ONLY`.
7. Sin BLAST → `blast_status=NEEDS_BLAST` y no califica a top tier (`top_tier_eligible`). 8. Secuencia
`SYNTHETIC_SMOKE_SEQUENCE` → penalizada, placeholder. 9. NetMHCpan/MHCflurry/BLAST/MS/T-cell **nunca**
inventados → `NEEDS_*`/`NOT_AVAILABLE`/`FAILED_WITH_ERROR`. 10. Todo candidato lleva `do_not_overclaim_reason`.

## 12.3 Cuántos candidatos quedaron en cada nivel

| Tabla | LEVEL_0 | LEVEL_1 | LEVEL_2 | LEVEL_3 | LEVEL_4 | LEVEL_5 |
|---|---|---|---|---|---|---|
| blood_signature_model_leaderboard.csv (77) | **77** | 0 | 0 | 0 | 0 | 0 |
| blood_to_neoantigen_signature_bridge.csv (15) | **15** | 0 | 0 | 0 | 0 | 0 |
| neoantigen_candidate_factory.csv (114) | **114** | 0 | 0 | 0 | 0 | 0 |
| discovery_candidates_master.csv (180) | **174** | **6** | 0 | 0 | 0 | 0 |

- **Por qué los 6 LEVEL_1 del master:** son los **análogos de compuesto REAL** (`molecule`, provenance
  `known_analog_real_compound`) — cómputo real sin HLA/ensayo → tope `LEVEL_1`. Todo lo sintético
  (de-novo BRICS, cohorte de sangre, matriz de superficie, secuencias smoke de neoantígeno) queda en
  `LEVEL_0`. La escalera **diferencia honestamente** dato real (LEVEL_1) de smoke (LEVEL_0).
- **Nada llega a LEVEL_3+**: correcto — no hay HLA real ni mutación FFPE/ddPCR ni MS ni T-cell en este run.
- Todas las firmas/péptidos: `computational_reliability ∈ {SMOKE_ONLY, LOW}`, `blast_status=NEEDS_BLAST`,
  `netmhcpan_status=NEEDS_NETMHCPAN` → ninguno `HIGH_COMPUTATIONAL_ONLY` (regla 6/7 cumplidas).

## 12.4 Tests de la compuerta

En `tests/test_blood_signature_compute_engine.py` (**38 passed** total): `test_truth_level_exists_in_bridge`,
`test_synthetic_smoke_is_level_0`, `test_missing_hla_cannot_exceed_level_1`,
`test_missing_real_mutation_cannot_exceed_level_2`, `test_missing_ms_cannot_exceed_level_3`,
`test_missing_tcell_cannot_exceed_level_4`,
`test_no_high_computational_reliability_without_netmhcpan_mhcflurry_blast`,
`test_no_validated_word_for_unvalidated_candidates`, `test_do_not_overclaim_reason_present`,
`test_manifest_truth_ladder_gate`.

En `tests/test_apa_discovery_candidate_factory.py` (**30 passed** total): `test_truth_ladder_in_neoantigen_table`,
`test_truth_ladder_in_master_table`, `test_no_strength_words_below_level3_in_master`.

## 12.5 Cómo sube la escalera (data-gated, no por código)

`LEVEL_1`→`LEVEL_2`: HLA real del paciente. `LEVEL_2`→`LEVEL_3`: mutación confirmada por FFPE/ddPCR/NGS.
`LEVEL_3`→`LEVEL_4`: MS-inmunopeptidómica que confirme presentación natural (entonces `netmhcpan_status`/
`mhcflurry_status` pasan a `RUN_OK` y `computational_reliability` puede subir a `HIGH_COMPUTATIONAL_ONLY`/
`EXPERIMENTALLY_SUPPORTED`). `LEVEL_4`→`LEVEL_5`: ensayo T-cell/ELISpot/tetramer. El motor **no** puede
subir de nivel solo: el techo lo pone el experimento, no el software.

---

*Fin de la evidencia. Estado v2: 8/8 CSVs + 27+14 tests. Estado v3: 5/5 CSVs compute-only + TRUTH LADDER
(truth_ladder.py + 12 columnas en 4 tablas + manifest gate). Tests: blood engine **38 passed**, fábrica
**30 passed** (sin regresión). RUN_EVIDENCE.md actualizado con "Truth ladder / reliability gate". Sin commit,
sin push.*
