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

---

<!-- BEGIN FRONTIER_CYCLE_20260627_140900_A -->
# Frontier discovery cycle 2 - Campaign A: Non-invasive variables discovery

> Generated: 2026-06-27 14:09 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed:
> `python -m branches.molecular_concept_constructor.frontier_discovery_engine`.
> Campaign chosen by rotation: **A - Non-invasive variables discovery**.

## Computation performed

Input/provenance:
- Local tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.
- Dataset mode: deterministic synthetic smoke cohort, `random_seed=0`.
- Evidence layers combined: PA/APA subtype-like latent labels, cross-matrix non-invasive variables
  (blood, urine, saliva, electrolyte, sEV/cfDNA metadata), multivariate rank-AUC separation,
  red-team rejection gates, truth ladder.

Algorithm/scoring:
- Enumerated non-invasive signatures across distinct feature families.
- Rejected single markers, same-family combinations, direct molecular readout leakage, direct-detection-only
  rows, and combinations without multivariate gain.
- Score formula from manifest:
  `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10*synthetic_penalty`.
- Truth ladder applied to every accepted row. All rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 145 cumulative candidates (campaigns A+B) |
| `frontier_rejected_candidates.csv` | 116 cumulative rejected rows |
| `frontier_experiment_matrix.csv` | 145 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 2 manifest |
| `frontier_next_steps.json` | next campaign/blockers |
| `frontier_campaign_state.json` | rotation state |

Cycle A counts:
- Generated: 198
- Accepted: 117
- Rejected: 81
- Cumulative accepted candidates: 145
- Cumulative rejected rows: 116
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=145`, all higher levels 0.

Reject reasons for this campaign:
- `KNOWN_TRIVIAL_SINGLE_NONINVASIVE_MARKER`: 4
- `SINGLE_VARIABLE_NOT_A_DISCOVERY`: 6
- `DIRECT_DETECTION_NOT_INFERENCE_SIGNATURE`: 2
- `SAME_FAMILY_NOT_CROSS_FAMILY`: 9
- `NO_MULTIVARIATE_GAIN`: 39
- `DIRECT_DETECTION_LEAKAGE`: 21

## Top promoted computational hypotheses

All promoted rows are synthetic smoke, subtype-like only, and not biological results.

| Rank | Candidate | Signature | Frontier score | Evidence AUC | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-A-NIV-162` | urine_aldo + saliva_aldo + electrolyte_nak -> APCC_like | 0.4535 | 0.7651 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-A-NIV-119` | blood_18oxoF + urine_18oxoF + electrolyte_nak -> KCNJ5_like | 0.4499 | 0.8197 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-A-NIV-114` | blood_18oxoF + urine_aldo + electrolyte_nak -> APCC_like | 0.4489 | 0.7987 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-A-NIV-118` | blood_18oxoF + urine_18oxoF + sev_mirna -> KCNJ5_like | 0.4481 | 0.8137 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-A-NIV-093` | blood_arr + urine_THaldo + saliva_cortisol -> CTNNB1_like | 0.4448 | 0.7671 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- These are newly enumerated cross-family signatures in the frontier accumulator, not single ARR/urinary
  aldosterone/sEV/cfDNA readouts.
- The engine forces cross-family combinations and positive multivariate gain over best single component.

Negative controls / off-target checks:
- Single standard non-invasive markers were routed to rejected rows.
- Direct molecular readouts (`sEV/cfDNA`) were treated as detection/leakage controls, not inference
  signatures.
- Same-family combinations and no-gain combinations were killed by explicit gates.
- Experiment matrix includes negative controls: essential hypertension / non-PA biochemical suppressors.

Blockers:
- No real labelled PA cohort with paired plasma + urine + saliva steroidomics.
- No FFPE/ddPCR/NGS subtype labels for these signatures.
- Cross-matrix harmonisation, medication state and collection timing are unmeasured in this synthetic run.

Next validation gate:
- Retrospective PA biobank with paired plasma, 24h urine and saliva steroidomics, optional sEV/cfDNA,
  and FFPE/ddPCR/NGS labels.
- Re-run nested CV/calibration on real labels and keep candidates at low truth level until external data
  removes the synthetic-smoke ceiling.

## Verification

Read-only artifact validation script:

```powershell
@'
from pathlib import Path
import csv, json
p = Path("research_workflows/reports/apa_discovery_factory")
man = json.loads((p / "frontier_discovery_manifest.json").read_text(encoding="utf-8"))
assert man["cycle"] == 2
assert man["campaign_chosen"] == "A"
assert man["n_accepted_this_campaign"] == 117
assert man["truth_ladder_distribution"]["LEVEL_0_SYNTHETIC_SMOKE"] == 145
rows = list(csv.DictReader((p / "frontier_discovery_candidates.csv").open(encoding="utf-8")))
assert len(rows) == 145
assert {r["campaign"] for r in rows} == {"A", "B"}
assert all(r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE" for r in rows)
'@ | python -
```

No pytest was run for this cycle to avoid triggering extra frontier cycles in temporary test fixtures.
The validation above only reads the generated artifacts.
<!-- END FRONTIER_CYCLE_20260627_140900_A -->

---

<!-- BEGIN FRONTIER_CYCLE_20260627_172247_F -->
# Frontier discovery cycle 3 - Campaign F: Drug / molecule / natural product discovery

> Generated: 2026-06-27 17:22 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed:
> `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign F`.
> Campaign chosen for this bounded cycle: **F - Drug / molecule / natural product discovery**.

## Computation performed

Input/provenance:
- Local tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.
- Structure tool: local RDKit `2026.03.2`.
- Input pool: local public seed controls (`nifedipine`, `verapamil`, `cinnarizine`), natural-product/public
  scaffold hypotheses (`naringenin`, `piperine`, `tetrandrine_fragment`, `diphenylpiperazine_fragment`,
  `ferulic_acid`, `apigenin`) and negative controls (`terfenadine_high_hERG_control`,
  `digoxin_descriptor_control`, `long_alkane_descriptor_control`, `potassium_chloride_non_molecule_control`).

Algorithm/scoring:
- RDKit parsed local SMILES, computed Morgan fingerprints, Tanimoto similarity to seed controls, molecular
  descriptors, Lipinski/Veber checks, PAINS, aromatic-ring count, coarse hERG/CNS/CYP promiscuity proxies.
- Rejected direct seed compounds, non-molecule/mineral priors, high cardiac/CNS proxy control, weak
  molecular-action layer and descriptor/PAINS failures.
- Evidence score combined four layers:
  `0.40*action_layer + 0.30*admet_score + 0.20*selectivity_proxy + 0.10*axis_score`.
- Frontier score used the engine formula:
  `frontier_score = 0.30*novelty + 0.30*evidence + 0.20*testability - safety_penalty - 0.10*synthetic_penalty`.
- Truth ladder applied to every accepted row. All rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 151 cumulative candidates (campaigns A+B+F) |
| `frontier_rejected_candidates.csv` | 123 cumulative rejected rows |
| `frontier_experiment_matrix.csv` | 151 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 3 manifest |
| `frontier_next_steps.json` | next campaign/blockers |
| `frontier_campaign_state.json` | rotation state |

Cycle F counts:
- Generated: 13
- Accepted: 6
- Rejected: 7
- Cumulative accepted candidates: 151
- Cumulative rejected rows: 123
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=151`, all higher levels 0.

Reject reasons for this campaign:
- `SEED_COMPOUND_NOT_DISCOVERY`: 3
- `HIGH_CARDIAC_CNS_PROXY`: 1
- `WEAK_MOLECULAR_ACTION_LAYER`: 1
- `DESCRIPTOR_OR_PAIN_FLAG`: 1
- `NON_MOLECULE_PRIOR_REJECTED`: 1

## Top promoted computational hypotheses

All promoted rows are synthetic-smoke computational hypotheses, not biological or clinical results.

| Rank | Candidate | Structure hypothesis | Frontier score | Evidence score | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-F-MOL-006` | diphenylpiperazine_fragment / public scaffold fragment | 0.3896 | 0.6587 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-F-MOL-007` | ferulic_acid / natural-product scaffold | 0.3753 | 0.6073 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-F-MOL-005` | tetrandrine_fragment / public scaffold fragment | 0.3654 | 0.6630 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-F-MOL-003` | naringenin / natural-product scaffold | 0.3579 | 0.5906 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-F-MOL-004` | piperine / natural-product scaffold | 0.3561 | 0.5906 | LEVEL_0_SYNTHETIC_SMOKE |
| 6 | `FRNT-F-MOL-008` | apigenin / natural-product scaffold | 0.3502 | 0.5825 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The promoted rows are not direct seed compounds. The new result is the computed RDKit ranking that joins
  fingerprint similarity, adrenal-axis proxy, descriptor/PAINS ADMET screen and off-target proxy filters.
- Natural-product/public-compound identity is treated only as raw material; no online or literature claim is
  accepted as a conclusion.

Negative controls / off-target checks:
- Direct seed compounds were rejected as non-discovery controls.
- A high hERG/CNS proxy control was rejected.
- A descriptor/PAINS control and a non-molecule salt/mineral control were rejected.
- Every accepted row carries a kill criterion requiring loss on adrenal-cell signal, CYP11B1/cortisol,
  hERG/CYP/off-target or viability counterscreens, or inactive structural-decoy retest.

Blockers:
- No measured APA bioactivity, CYP11B2/CYP11B1 selectivity, hERG, CNS, endocrine or adrenal-cell toxicity
  data are present.
- RDKit descriptors and coarse proxies can miss real off-target liabilities.
- All findings remain `LEVEL_0` until independent preclinical assay data exist.

Next validation gate:
- Curated compound library with measured adrenal-cell aldosterone/cortisol readouts, CYP11B2 vs CYP11B1
  selectivity, viability, hERG and broad CYP/off-target panels.
- Orthogonal negative controls: inactive structural decoys, known broad ion-channel blockers,
  high-CNS/high-hERG controls and vehicle-only adrenal-cell assays.

## Verification

Focused tests:

```powershell
python -m pytest -q tests/test_frontier_discovery_engine.py
# 45 passed
```

Read-only artifact validation script:

```powershell
@'
from pathlib import Path
import csv, json
p = Path("research_workflows/reports/apa_discovery_factory")
man = json.loads((p / "frontier_discovery_manifest.json").read_text(encoding="utf-8"))
assert man["cycle"] == 3
assert man["campaign_chosen"] == "F"
assert man["n_accepted_this_campaign"] == 6
assert man["n_rejected_this_campaign"] == 7
rows = list(csv.DictReader((p / "frontier_discovery_candidates.csv").open(encoding="utf-8")))
assert len(rows) == 151
assert {r["campaign"] for r in rows} == {"A", "B", "F"}
assert all(r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE" for r in rows)
assert all(r["output_path"].endswith("frontier_discovery_candidates.csv") for r in rows)
'@ | python -
```
<!-- END FRONTIER_CYCLE_20260627_172247_F -->

<!-- BEGIN AUTOPILOT_GEMINI_FALLBACK_20260627 -->
# Autopilot Gemini advisory fallback - 2026-06-27

## Change

The Windows autopilot now uses Gemini review-only as a non-editing advisory fallback by default only when
both primary engines are unavailable.

Behavior:
- If Claude or Codex is available, the runner keeps the normal one-engine-per-cycle relay.
- If both engines are unavailable, it writes a review-only prompt/report under `RUN_REPORTS/` and an
  idempotent advisory block in `RUN_EVIDENCE.md`.
- `-GeminiReviewOnly` forces advisory mode without attempting agents.
- `-NoGeminiReviewFallback` disables the fallback and returns the controlled no-engine failure path.
- The canonical downtime prompt is fixed at `docs/prompts/gemini_autopilot_advisory.md`.
- The prompt explicitly says: no human questions, no human interaction requirement, free-tier/limited Gemini
  warning, standalone advisory report, and Codex/Claude filtering before action.

Guardrails:
- The fallback does not call an external Gemini process.
- The fallback does not edit code, tests, docs, scientific artifacts, or repository state beyond the
  advisory prompt/report/evidence block.
- The advisory is non-binding: Codex/Claude must still filter any external review before applying it.

## Verification

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tests\test_autopilot_logging_and_evidence.ps1
```

Result:
- PASS: autopilot logging, evidence idempotence, safe mode, and documentation checks.
- The test simulates no `claude`/`codex` in PATH and verifies advisory fallback marker
  `GEMINI_REVIEW_ONLY_1`.
- The test also verifies `-NoGeminiReviewFallback` exits through `Engine=NONE` without writing advisory
  evidence.
- The test verifies the prompt contains the free-tier warning, forbids follow-up questions, forbids repo
  edits, and cites `docs/prompts/gemini_autopilot_advisory.md`.
<!-- END AUTOPILOT_GEMINI_FALLBACK_20260627 -->

---

<!-- BEGIN FRONTIER_CYCLE_20260627_174242_G -->
# Frontier discovery cycle 4 - Campaign G: Dataset acquisition and real-data upgrade

> Generated: 2026-06-27 17:42 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed:
> `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign G`.
> Campaign chosen for this bounded cycle: **G - Dataset acquisition and real-data upgrade**.

## Computation performed

Input/provenance:
- Local tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.
- Template artifacts: `research_workflows/reports/apa_discovery_factory/frontier_dataset_templates/`.
- Expected real-input directory checked by the validator:
  `research_workflows/reports/apa_discovery_factory/frontier_dataset_inputs/`.
- Inference source: `dataset_schema_template_validator_no_real_input`.

Algorithm/scoring:
- Enumerated 11 real-data upgrade schemas: FFPE labels, HLA typing, UniProt FASTA manifest,
  NetMHCpan, MHCflurry, BLAST-P, MS immunopeptidomics, T-cell assay, LC-MS steroidomics,
  sEV/ddPCR or cfDNA, and real PA cohort metadata.
- Wrote one CSV template per schema plus `frontier_dataset_template_manifest.json`.
- Validated expected real-input files for presence, required columns, non-empty rows, primary-key blanks
  or duplicates, and simple enum domains.
- Missing real-input files were rejected explicitly as `REAL_INPUT_MISSING`.
- Ranking formula:
  `real_data_upgrade_score = 0.42*truth_blocker + 0.20*campaign_coverage + 0.16*schema_readiness + 0.12*negative_control + 0.10*latam_feasibility - dependency_penalty`.
- Frontier score used the engine formula:
  `frontier_score = 0.30*novelty + 0.30*evidence + 0.20*testability - safety_penalty - 0.10*synthetic_penalty`.
- Truth ladder applied to every accepted row. All rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 162 cumulative candidates (campaigns A+B+F+G) |
| `frontier_rejected_candidates.csv` | 134 cumulative rejected rows |
| `frontier_experiment_matrix.csv` | 162 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 4 manifest |
| `frontier_next_steps.json` | next campaign/blockers |
| `frontier_campaign_state.json` | rotation state |
| `frontier_dataset_templates/*.csv` | 11 CSV templates |
| `frontier_dataset_templates/frontier_dataset_template_manifest.json` | template manifest |

Cycle G counts:
- Generated: 22
- Accepted schema/import packages: 11
- Rejected real-input checks: 11
- Cumulative accepted candidates: 162
- Cumulative rejected rows: 134
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=162`, all higher levels 0.

Reject reasons for this campaign:
- `REAL_INPUT_MISSING`: 11

## Top promoted computational scaffold rows

All promoted rows are schema/template/importer packages, not biological results.

| Rank | Candidate | Upgrade package | Frontier score | Evidence score | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-G-DATA-001` | FFPE/ddPCR/NGS mutation and CYP11B2 IHC labels | 0.4514 | 0.8672 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-G-DATA-011` | real PA cohort metadata and linkage table | 0.4295 | 0.7712 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-G-DATA-003` | UniProt FASTA sequence manifest | 0.4165 | 0.7324 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-G-DATA-002` | patient HLA class-I typing | 0.3968 | 0.7532 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-G-DATA-009` | paired plasma/urine/saliva LC-MS steroidomics cohort | 0.3700 | 0.7116 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The new result is a computed truth-blocker ranking of real-data upgrades, not a literature summary.
- Each accepted row carries template path, expected input path, validator path, score components,
  blockers, negative-control logic, output path and next gate in `frontier_discovery_candidates.csv`.
- The top row is FFPE/ddPCR/NGS labels because it removes the largest mutation/subtype truth-ladder blocker
  shared by multiple campaigns.

Negative controls / off-target checks:
- Missing real-input files are explicit rejected rows, not silent assumptions.
- The validator rejects missing required columns, empty files, blank or duplicated primary keys, and enum
  domain failures.
- Each template includes positive-control and negative-control row expectations.
- Schema pass alone is not enough: provenance, linked IDs and orthogonal controls remain blockers.

Blockers:
- No real FFPE/ddPCR/NGS, HLA, UniProt FASTA, predictor-output, BLAST, LC-MS/MS or T-cell files were loaded.
- The created schemas remove format ambiguity but cannot raise truth level without real files and linked
  sample provenance.
- Downstream campaigns must not treat templates as evidence.

Next validation gate:
- Populate `research_workflows/reports/apa_discovery_factory/frontier_dataset_inputs/` using the templates.
- Rerun Campaign G so schema-valid real files can replace `REAL_INPUT_MISSING` rejects.
- Then rerun downstream campaigns only after the relevant real inputs pass schema and linkage checks.

## Verification

Focused tests:

```powershell
python -m pytest -q tests/test_frontier_discovery_engine.py
# 52 passed
```

Read-only artifact validation script:

```powershell
@'
from pathlib import Path
import csv, json
p = Path("research_workflows/reports/apa_discovery_factory")
man = json.loads((p / "frontier_discovery_manifest.json").read_text(encoding="utf-8"))
assert man["cycle"] == 4
assert man["campaign_chosen"] == "G"
assert man["n_accepted_this_campaign"] == 11
assert man["n_rejected_this_campaign"] == 11
assert man["truth_ladder_distribution"]["LEVEL_0_SYNTHETIC_SMOKE"] == 162
rows = list(csv.DictReader((p / "frontier_discovery_candidates.csv").open(encoding="utf-8")))
assert len(rows) == 162
assert {"A", "B", "F", "G"} <= {r["campaign"] for r in rows}
assert all(r["truth_level"] == "LEVEL_0_SYNTHETIC_SMOKE" for r in rows)
grows = [r for r in rows if r["campaign"] == "G"]
assert len(grows) == 11
tdir = p / "frontier_dataset_templates"
assert (tdir / "frontier_dataset_template_manifest.json").exists()
tm = json.loads((tdir / "frontier_dataset_template_manifest.json").read_text(encoding="utf-8"))
assert tm["template_count"] == 11
'@ | python -
```
<!-- END FRONTIER_CYCLE_20260627_174242_G -->

<!-- BEGIN FRONTIER_CYCLE_20260627_180200_H -->
# Frontier discovery cycle 5 - Campaign H: GUI perfection ES/EN

> Generated: 2026-06-27 18:02 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed:
> `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign H`.
> Campaign chosen for this bounded cycle: **H - GUI perfection ES/EN**.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- GUI source audited by H: `gui/candidate_factory_discovery_panel.py`.
- ES/EN source audited by H: `gui/i18n.py`.
- Campaign G artifacts exposed by GUI controls:
  `research_workflows/reports/apa_discovery_factory/frontier_dataset_templates/`,
  `research_workflows/reports/apa_discovery_factory/frontier_dataset_templates/frontier_dataset_template_manifest.json`,
  `research_workflows/reports/apa_discovery_factory/frontier_rejected_candidates.csv`, and expected
  `research_workflows/reports/apa_discovery_factory/frontier_dataset_inputs/`.
- Inference source: `gui_artifact_discoverability_i18n_status_audit`.

Algorithm/scoring:
- Enumerated 5 GUI-control packages: ES/EN wording parity, Campaign G template directory opener, Campaign G
  template manifest opener, missing real-input status renderer, and expected input-directory exposure.
- Joined five software evidence layers: artifact visibility, ES/EN key parity, source-code button wiring,
  `REAL_INPUT_MISSING` status visibility, and conservative wording audit.
- Score formula:
  `gui_control_score = 0.34*artifact_visibility + 0.24*i18n_parity + 0.18*button_wiring + 0.14*missing_status + 0.10*conservative_text - blocker_penalty`.
- Negative-control logic: missing source token, missing ES/EN key, absent template/manifest, mismatch against
  `REAL_INPUT_MISSING` rows, and wording that could imply templates or missing files are biological evidence.
- Truth ladder applied to every accepted row. All rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 167 cumulative candidates (campaigns A+B+F+G+H) |
| `frontier_rejected_candidates.csv` | 134 cumulative rejected rows |
| `frontier_experiment_matrix.csv` | 167 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 5 manifest |
| `frontier_next_steps.json` | next campaign/blockers |
| `frontier_campaign_state.json` | rotation state |

Cycle H counts:
- Generated: 5
- Accepted GUI-control rows: 5
- Rejected H rows: 0
- Cumulative accepted candidates: 167
- Cumulative rejected rows: 134
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=167`, all higher levels 0.

## Top promoted software-control hypotheses

All promoted rows are GUI/software controls, not biological results.

| Rank | Candidate | GUI-control package | Frontier score | Evidence score | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-H-GUI-005` | research-only ES/EN wording parity | 0.6270 | 0.9900 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-H-GUI-001` | Campaign G template directory opener | 0.6140 | 0.9800 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-H-GUI-002` | Campaign G template manifest opener | 0.6140 | 0.9800 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-H-GUI-004` | missing real-input status renderer | 0.6140 | 0.9800 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-H-GUI-003` | expected `frontier_dataset_inputs/` directory exposure | 0.5466 | 0.8612 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The new result is a computed GUI-control audit that joins source-code wiring, i18n parity, real artifact paths,
  Campaign G rejected-row status, and conservative-text checks.
- It is not a literature summary and not a new biological candidate.

Blockers:
- GUI controls expose paths and status only; they cannot create real FFPE/HLA/FASTA/MS/T-cell or steroidomics data.
- Tkinter runtime, local path movement or stale `frontier_*` artifacts can break operator visibility.
- Campaign G still has no real files in `frontier_dataset_inputs/`; downstream campaigns must not treat templates
  or missing-file rows as evidence.

Next validation gate:
- Run a GUI smoke check where `CandidateFactoryDiscoveryPanel` opens the Campaign G templates, manifest, rejected
  table and expected input directory while ES/EN labels remain paired.
- Populate `frontier_dataset_inputs/` with real files from Campaign G templates, rerun Campaign G, then rerun only
  the downstream campaign whose required input layer passed schema and linkage checks.

## Verification

Focused tests:

```powershell
python -m pytest -q tests/test_frontier_discovery_engine.py
# 57 passed

python -m pytest -q tests/test_apa_discovery_candidate_factory.py::test_gui_shows_new_metric_keys tests/test_apa_discovery_candidate_factory.py::test_factory_panel_has_real_buttons tests/test_apa_discovery_candidate_factory.py::test_frontier_dataset_status_reads_g_missing_inputs tests/test_gui_design_contract.py::test_visible_gui_text_avoids_forbidden_research_claim_words
# 4 passed
```

Read-only artifact check:

```powershell
# manifest cycle=5/campaign=H, 5 H rows, 167 total candidates, 134 total rejected rows, all LEVEL_0
```
<!-- END FRONTIER_CYCLE_20260627_180200_H -->

<!-- BEGIN FRONTIER_CYCLE_20260627_221702_I -->
# Frontier discovery cycle 6 - Campaign I: Red-team / falsification

> Generated: 2026-06-27 22:17 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed:
> `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign I`.
> Campaign chosen for this bounded cycle: **I - Red-team / falsification**.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Red-team source: `SRC_REDTEAM = red_team_falsification_over_accumulated_frontier_rows`.
- Cumulative inputs read before writing Campaign I rows:
  `frontier_discovery_candidates.csv`, `frontier_rejected_candidates.csv`,
  `frontier_discovery_manifest.json`, `frontier_truth_ladder_summary.csv`, and Campaign G template status.
- Campaign I self-excludes prior I rows, so it audits accumulated rows from A+B+F+G+H only.

Algorithm/scoring:
- Enumerated 10 deterministic red-team checks: illegitimate truth climb, duplicate candidate IDs,
  dedup-key collisions, direct-detection leakage, template-as-evidence misuse, stale output paths, absent
  falsification text, score overconcentration, and 2 deliberately redundant non-checks.
- Accepted rows score falsification packages, not biological candidates.
- Redundant checks are explicitly rejected as `REDUNDANT_WITH_ENGINE_GATE`, which is a negative control on the
  red-team itself.
- Score formula:
  `red_team_score = 0.30*novelty + 0.30*falsification_evidence + 0.20*testability - safety_penalty - 0.10`;
  `falsification_evidence = 0.40*falsification_power + 0.24*coverage + 0.18*reproducibility + 0.18*negative_control_strength`.
- Truth ladder applied to every accepted row. All rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 175 cumulative candidates (campaigns A+B+F+G+H+I) |
| `frontier_rejected_candidates.csv` | 136 cumulative rejected rows |
| `frontier_experiment_matrix.csv` | 175 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 6 manifest |
| `frontier_next_steps.json` | next campaign/blockers |
| `frontier_campaign_state.json` | rotation state |

Cycle I counts:
- Generated checks: 10
- Accepted red-team packages: 8
- Rejected non-falsifying controls: 2
- Cumulative accepted candidates: 175
- Cumulative rejected rows: 136
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=175`, all higher levels 0.

Reject reasons for this campaign:
- `REDUNDANT_WITH_ENGINE_GATE`: 2

## Top promoted falsification packages

All promoted rows are internal consistency audits, not biological results.

| Rank | Candidate | Red-team package | Frontier score | Evidence score | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-I-RT-000` | synthetic-smoke rows that illegitimately climbed above LEVEL_0 | 0.5002 | 0.8588 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-I-RT-003` | Campaign A signatures leaking a direct-molecular readout | 0.4728 | 0.7953 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-I-RT-004` | template / missing-file wording misuse | 0.4709 | 0.8120 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-I-RT-001` | duplicate candidate_id across accumulated candidates | 0.4506 | 0.7916 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-I-RT-002` | dedup_key collision within a campaign | 0.4430 | 0.7604 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The new result is a computed falsification batch over accumulated machine-readable rows, not a literature
  summary.
- Each accepted row joins candidate + rejected tables, applies a named detector, reports scanned rows, score
  components, negative-control logic, blockers, output path and next gate.
- No red-team pass is promoted as evidence of biology; it only indicates that this detector did not find an
  internal consistency defect in the scanned fields.

Negative controls / off-target checks:
- Two redundant probes were rejected because they restate gates already enforced by the engine.
- Detector unit tests inject false rows for truth climb, duplicate IDs, dedup-key collision, direct leakage,
  template-as-evidence wording, stale output path and absent falsification text.
- The production cycle found no new flagged internal defect; it produced only the 2 expected redundant-control
  rejects.

Blockers:
- Red-team checks audit CSV consistency only. They cannot create real FFPE/HLA/FASTA/MS/steroidomics/T-cell data.
- All audited rows remain synthetic-smoke LEVEL_0.
- Checks can miss defects outside the columns they scan.
- Campaign G still has no real files in `frontier_dataset_inputs/`.

Next validation gate:
- Implement Campaign J (`Wet-lab package generator`) as a compute-only decision matrix over the accumulated
  frontier rows, with sample/data needed, positive and negative controls, kill criteria, cost tier and truth
  ladder upgrade condition.
- Keep J conservative: it should define validation packages and blockers, not imply readiness or human use.

## Verification

Focused tests:

```powershell
python -m pytest -q tests/test_frontier_discovery_engine.py
# 66 passed
```

Read-only artifact check:

```powershell
# manifest cycle=6/campaign=I, 8 I rows, 175 total candidates, 136 total rejected rows,
# reject_reason_breakdown={'REDUNDANT_WITH_ENGINE_GATE': 2}, all LEVEL_0
```
<!-- END FRONTIER_CYCLE_20260627_221702_I -->
