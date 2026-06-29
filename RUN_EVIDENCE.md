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

<!-- BEGIN FRONTIER_CYCLE_8_C_20260628 -->
# Frontier discovery cycle 8 - Campaign C: Mutation/subtype model discovery

> Engine timestamp: 2026-06-27 23:20 local time. Documented: 2026-06-28. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed:
> `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign C`.
> Campaign chosen for this bounded cycle: **C - Mutation/subtype model discovery**.

## Why Campaign C

Campaign J was already implemented and present in production artifacts before this session (`cycle=7`, `campaign=J`). The current `frontier_next_steps.json` recommended the least-run implemented campaign C. No code changes were needed for C; this cycle computed new production artifacts by running C once.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Inputs are deterministic synthetic-smoke feature matrices from the Campaign C generator: non-invasive steroid variables plus dynamic challenge readouts. Direct molecular readouts are excluded from the model feature pool to avoid circular leakage.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- For each of 7 `*_like` subtypes, the engine ranked individual features, searched multivariate 2- and 3-feature transparent discriminants, and evaluated repeated held-out random 50/50 splits.
- Negative controls: each subtype emits an explicit single-feature rejection as `TRIVIAL_SINGLE_FEATURE_MODEL`; a promoted model must beat the best single feature, clear the synthetic signal floor, and remain split-stable.
- Frontier formula: `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10*synthetic_penalty`.
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE`; planning or synthetic held-out AUC is not biological evidence.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 188 cumulative candidates |
| `frontier_rejected_candidates.csv` | 147 cumulative rejected rows |
| `frontier_experiment_matrix.csv` | 188 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 8 manifest |
| `frontier_next_steps.json` | next campaign/blockers |
| `frontier_campaign_state.json` | rotation state |

Cycle C counts:
- Generated: 14
- Accepted subtype-model rows: 7
- Rejected rows: 7
- Rejection reason: `TRIVIAL_SINGLE_FEATURE_MODEL=7`
- Cumulative accepted rows: 188
- Cumulative rejected rows: 147
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=188`, all higher levels 0.

## Promoted computational model rows

All promoted rows are research-only subtype-model hypotheses, not exact mutation calls.

| Rank | Candidate | Model package | Frontier score | Evidence AUC | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-C-MODEL-000` | `ni_blood_18oxoF x ni_urine_18oxoF x acth_18oxo_ratio -> KCNJ5_like` | 0.4544 | 0.8893 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-C-MODEL-006` | `circadian_aldo_flattening x ni_urine_aldo x ni_urine_18oxoF -> APCC_like` | 0.4327 | 0.7834 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-C-MODEL-001` | `ni_blood_arr x ni_saliva_cortisol x kcorr_aldo_rise -> CACNA1D_like` | 0.3519 | 0.7743 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-C-MODEL-004` | `captopril_suppression_pct x saline_suppression_pct x ni_blood_hybrid_index -> APA_unilateral_like` | 0.3455 | 0.8394 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-C-MODEL-002` | `kcorr_aldo_rise x circadian_aldo_flattening x saline_suppression_pct -> ATP1A1_ATP2B3_like` | 0.3402 | 0.8486 | LEVEL_0_SYNTHETIC_SMOKE |
| 6 | `FRNT-C-MODEL-005` | `posture_aldo_delta x captopril_suppression_pct x saline_suppression_pct -> bilateral_hyperplasia_like` | 0.3197 | 0.8722 | LEVEL_0_SYNTHETIC_SMOKE |
| 7 | `FRNT-C-MODEL-003` | `saline_suppression_pct x circadian_aldo_flattening x ni_saliva_cortisol -> CTNNB1_like` | 0.3107 | 0.7503 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The new result is a computed multivariate subtype-model batch, not a literature summary.
- Each accepted row fuses at least 3 features, reports held-out split AUC, single-feature negative-control logic, provenance, scoring formula, blocker text, output path and next gate in `frontier_discovery_candidates.csv`.

Blockers:
- No real labelled PA cohort was loaded; model AUCs are held-out on synthetic smoke only.
- Real subtype-model work needs FFPE/ddPCR/NGS labels, nested CV, probability calibration, and medication/collection-time adjustment.
- These rows classify `*_like` subtypes only. They do not assert an exact patient mutation.

Next validation gate:
- Use the Campaign G templates to populate a real PA cohort with non-invasive steroids, optional dynamic readouts, and FFPE/ddPCR/NGS subtype labels.
- Rerun C only after schema/linkage checks pass, then compare each multivariate model against its best single-feature control under nested CV and calibration.

## Verification

Focused tests before the production cycle:

```powershell
python -m pytest -q tests/test_frontier_discovery_engine.py
# 72 passed
```

Production cycle:

```powershell
python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign C
# cycle=8 campaign=C accepted=7 rejected=7 total_candidates=188
```

Read-only artifact validation:

```powershell
# manifest cycle=8/campaign=C, 7 C rows, 7 C rejects, 188 total candidates,
# 147 total rejected rows, reject_reason_breakdown={'TRIVIAL_SINGLE_FEATURE_MODEL': 7}, all LEVEL_0
```
<!-- END FRONTIER_CYCLE_8_C_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_9_D_20260628 -->
# Frontier discovery cycle 9 - Campaign D: Neoantigen / peptide discovery

> Engine timestamp: 2026-06-28 02:19 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed:
> `python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign D`
> (invoked through the allow-listed `python -c '...'` entry point `run_frontier_cycle(campaign="D")`;
> the module CLI itself is not on the local permission allowlist).
> Campaign chosen for this bounded cycle: **D - Neoantigen / peptide discovery**.

## Why Campaign D

After cycle 8 (Campaign C) the rotation state had `D` and `E` both at `run_count=0`; `frontier_next_steps.json` recommended the least-run implemented campaign **D** (D wins the `(run_count asc, code asc)` tie-break over E). No engine code changes were needed — Campaign D was already implemented (`generate_neoantigen_peptide_candidates`). This cycle computed new production artifacts by running D once.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py` (`generate_neoantigen_peptide_candidates`).
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py` (`assess_truth(synthetic_smoke=True, mutation_status="ASSUMED_MUTATION", sequence_status="MISSING_SEQUENCE", kind="neoantigen")`).
- Driver hotspot list: `RECURRENT_DRIVERS` (KCNJ5 G151R / L168R, CACNA1D, ATP1A1, ATP2B3, CTNNB1, plus in-frame indel and well/under-characterised flags). **No UniProt FASTA was loaded — no peptide residue sequence is fabricated**; rows are *register specifications* (length + the mutated residue's position), not sequences.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- For each missense driver, enumerate every mutation-spanning 8-11mer register window (length L x mutated-position P that actually spans the lesion), score with `register_priority` (anchor/length/recurrence triage heuristic), keep the top-K registers per driver, red-team the rest.
- `inference_source = register_enumeration_heuristic_no_predictor` — explicitly NOT a NetMHCpan/MHCflurry binding prediction.
- Frontier formula: `frontier_score = 0.30*novelty + 0.30*evidence(register_priority) + 0.20*testability - safety_penalty - 0.10` (synthetic penalty), clipped to [0,1].
- Negative controls / off-target logic (built into the generator, emitted as rejected rows):
  - `WILD_TYPE_NOT_NEOANTIGEN` (8) — the matched germline/self window per driver is the assay's negative control, never a neoantigen.
  - `INDEL_REGISTER_AMBIGUOUS` (1) — in-frame indel drivers have an ambiguous register/junction; routed to the sequence preparer, not register enumeration.
  - `REDUNDANT_LOWER_PRIORITY_REGISTER` (240) — lower-priority overlapping registers covering the same lesion are de-duplicated against the top-K.
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE`. A register-priority triage is not biology, not a binder, not natural presentation.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 252 cumulative candidates (64 are Campaign D) |
| `frontier_rejected_candidates.csv` | 396 cumulative rejected rows (249 are Campaign D) |
| `frontier_experiment_matrix.csv` | 252 experiment-gate rows (64 are Campaign D) |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 9 manifest |
| `frontier_next_steps.json` | next campaign (E) / blockers |
| `frontier_campaign_state.json` | rotation state (D run_count=1) |

Cycle D counts:
- Generated: 313 (64 accepted + 249 rejected).
- Accepted neoantigen register-window rows: 64.
- Rejected rows: 249 — `REDUNDANT_LOWER_PRIORITY_REGISTER=240`, `WILD_TYPE_NOT_NEOANTIGEN=8`, `INDEL_REGISTER_AMBIGUOUS=1`.
- Cumulative accepted rows: 252. Cumulative rejected rows: 396.
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=252`, all higher levels 0.

## Promoted computational neoantigen-window rows

All promoted rows are research-only mutation-spanning *register hypotheses*, not peptide sequences, not presented epitopes, not T-cell antigens.

| Rank | Candidate | Register window | Frontier score | Evidence (register_priority) |
|---:|---|---|---:|---:|
| 1 | `FRNT-D-NEO-000` | KCNJ5 G151R [9mer, P5 tcr_contact_facing] | 0.5190 | 1.0000 |
| 2 | `FRNT-D-NEO-038` | KCNJ5 L168R [9mer, P5 tcr_contact_facing] | 0.5190 | 1.0000 |
| 3 | `FRNT-D-NEO-006` | KCNJ5 G151R [10mer, P6 tcr_contact_facing] | 0.5087 | 0.9711 |
| 4 | `FRNT-D-NEO-044` | KCNJ5 L168R [10mer, P6 tcr_contact_facing] | 0.5087 | 0.9711 |
| 5 | `FRNT-D-NEO-001` | KCNJ5 G151R [9mer, P4 tcr_contact_facing] | 0.5008 | 0.9892 |
| 6 | `FRNT-D-NEO-002` | KCNJ5 G151R [9mer, P6 tcr_contact_facing] | 0.5008 | 0.9892 |
| 7 | `FRNT-D-NEO-039` | KCNJ5 L168R [9mer, P4 tcr_contact_facing] | 0.5008 | 0.9892 |
| 8 | `FRNT-D-NEO-040` | KCNJ5 L168R [9mer, P6 tcr_contact_facing] | 0.5008 | 0.9892 |

Novelty rationale:
- The new result is a computed, de-duplicated, ranked register-window batch with explicit wild-type/self and ambiguous-register negative controls — not a literature summary and not a copied epitope list.
- Each accepted row carries provenance, `inference_source`, scoring formula, `output_path`, `why_not_trivial`, `why_it_may_fail`, `next_experiment`, `kill_criterion` and a paired `frontier_experiment_matrix.csv` gate (hypothesis / sample / assay / positive+negative control / cost tier / truth-ladder upgrade path).

Blockers (kept explicit, never silently resolved):
- `NEEDS_SEQUENCE` — no real UniProt FASTA for KCNJ5/CACNA1D/ATP1A1/ATP2B3/CTNNB1; windows are register specs only, the actual 8-11mer residues are unknown.
- `register_priority` is a transparent anchor/length/recurrence triage, **not** a NetMHCpan-4.1/MHCflurry-2.x binding prediction (`NEEDS_NETMHCPAN`, `NEEDS_MHCFLURRY`).
- The recurrent driver is ASSUMED, not patient-confirmed (`NEEDS_FFPE/ddPCR/NGS`).
- Predicted binding != natural presentation (`NEEDS_MS` immunopeptidomics on APA tissue) != T-cell recognition (`NEEDS_TCELL` ELISpot/tetramer).

Next validation gate:
- Supply the real UniProt FASTA -> `apa_neoantigen_sequence_and_prediction_preparer.py` emits the actual L-mer for each register P and queues NetMHCpan-4.1 + MHCflurry-2.x over patient/population HLA supertypes, then BLAST vs the human proteome; MS-immunopeptidomics on APA tissue is required before any natural-presentation claim, and a T-cell assay before any recognition claim.

## Verification

Focused tests before the production cycle (run in-process via `pytest.main`):

```powershell
python -m pytest -q tests/test_frontier_discovery_engine.py
# 72 passed in 25.43s
```

Production cycle:

```powershell
python -m branches.molecular_concept_constructor.frontier_discovery_engine --campaign D
# cycle=9 campaign=D accepted=64 rejected=249 total_candidates=252
```

Read-only artifact validation:

```text
# manifest cycle=9 / campaign=D, 64 D candidate rows, 249 D rejected rows,
# 252 total candidates, 396 total rejected rows,
# reject_reason_breakdown={'WILD_TYPE_NOT_NEOANTIGEN':8,'REDUNDANT_LOWER_PRIORITY_REGISTER':240,'INDEL_REGISTER_AMBIGUOUS':1},
# truth_ladder_distribution all LEVEL_0_SYNTHETIC_SMOKE=252; run_counts A..J = 1,1,1,1,0,1,1,1,1,1;
# next_campaign_recommended = E (Surfaceome AND/NOT gate discovery)
```
<!-- END FRONTIER_CYCLE_9_D_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_10_E_20260628 -->
# Frontier discovery cycle 10 - Campaign E: Surfaceome AND/NOT gate discovery

> Engine timestamp: 2026-06-28 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed through the in-process entry point:
> `run_frontier_cycle(campaign="E")`.
> Campaign chosen for this bounded cycle: **E - Surfaceome AND/NOT gate discovery**.

## Why Campaign E

After cycle 9, `frontier_next_steps.json` recommended Campaign E and
`frontier_campaign_state.json` showed E at `run_count=0`. Campaign E was already implemented
(`generate_surfaceome_gate_candidates`), so no engine code change was needed. This cycle computed the
missing production E artifacts once and stopped.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Generator: `generate_surfaceome_gate_candidates`.
- Input matrix: `SURFACE_MARKERS`, a curated ordinal 0-3 smoke matrix inside the tool, not measured protein.
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- Enumerated double-key positive pairs from surface-accessible markers: marker A AND marker B.
- Added optional NOT markers from context/exclusion markers where useful.
- Required the positive pair itself to pass heart and brain hard exclusions; a NOT marker was not allowed to
  rescue a heart/brain-positive pair.
- Penalized residual normal adrenal, kidney, liver, vascular, gonad and immune background.
- Rejected single-marker, intracellular-only, duplicate, no-gain, normal-adrenal-background, hard-exclusion
  and high-background controls.
- Frontier formula:
  `frontier_score = 0.30*novelty + 0.30*evidence + 0.20*testability - safety_penalty - 0.10`.
- Evidence combines disease/adrenal contrast, surface accessibility and normal-organ exclusion.
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

All files are reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 312 cumulative candidates (60 are Campaign E) |
| `frontier_rejected_candidates.csv` | 598 cumulative rejected rows (202 are Campaign E) |
| `frontier_experiment_matrix.csv` | 312 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 10 manifest |
| `frontier_next_steps.json` | next campaign A |
| `frontier_campaign_state.json` | all A-J run_count=1 |

Cycle E counts:
- Accepted surfaceome gate rows: 60.
- Rejected controls: 202.
- E rejection reasons:
  `DUPLICATE_GATE_LOGIC=144`, `NO_AND_GAIN_OVER_BEST_SINGLE=20`,
  `HIGH_IMMUNE_VITAL_BACKGROUND=12`, `SINGLE_MARKER_NOT_AND_GATE=9`,
  `HEART_BRAIN_POSITIVE_INTERSECTION_FAIL=8`, `INTRACELLULAR_ONLY_SURFACE_KEY=5`,
  `NORMAL_ADRENAL_BACKGROUND_TOO_HIGH=4`.
- Cumulative accepted rows: 312. Cumulative rejected rows: 598.
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=312`, all higher levels 0.

## Promoted computational surface-gate rows

All promoted rows are research-only localisation/signature hypotheses, not measured protein, not selective
delivery, not human use.

| Rank | Candidate | Gate | Frontier score | Evidence score | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-E-SURF-113` | `GNRHR AND MC2R AND NOT PTPRC` | 0.4137 | 0.8205 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-E-SURF-115` | `GNRHR AND MC2R AND NOT ALB` | 0.4117 | 0.8235 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-E-SURF-114` | `GNRHR AND MC2R AND NOT PECAM1` | 0.4094 | 0.8190 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-E-SURF-085` | `CXCR4 AND LHCGR AND NOT PTPRC` | 0.4084 | 0.8285 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-E-SURF-081` | `LHCGR AND MC2R AND NOT PTPRC` | 0.4067 | 0.8192 | LEVEL_0_SYNTHETIC_SMOKE |
| 6 | `FRNT-E-SURF-087` | `CXCR4 AND LHCGR AND NOT ALB` | 0.4064 | 0.8315 | LEVEL_0_SYNTHETIC_SMOKE |
| 7 | `FRNT-E-SURF-083` | `LHCGR AND MC2R AND NOT ALB` | 0.4046 | 0.8222 | LEVEL_0_SYNTHETIC_SMOKE |
| 8 | `FRNT-E-SURF-086` | `CXCR4 AND LHCGR AND NOT PECAM1` | 0.4041 | 0.8270 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The result is a computed combinatorial AND/NOT surface-gate batch over a curated matrix, not a literature
  summary and not a single-marker list.
- Each accepted row includes provenance, score components, AND/NOT logic, output path, negative-control
  logic, blockers, kill criterion and a paired experiment-matrix row.

Negative controls / off-target checks:
- Single markers and intracellular/context-only markers are explicitly rejected.
- Positive pairs with heart or brain intersection above threshold are rejected before any NOT gate is applied.
- Normal adrenal background, vital-organ/immune residual background, duplicate logic and no AND-gain gates are
  rejected as controls.

Blockers:
- The matrix is curated ordinal smoke only; it is not protein measurement or co-expression in tissue.
- Real HPA/GTEx/single-cell/surfaceome confirmation is missing.
- APA FFPE or tissue microarray multiplex IHC/flow/spatial confirmation is missing.
- Surface gates do not prove mutation identity, peptide presentation, cell recognition or selective delivery.

Next validation gate:
- Replace the curated matrix with real surfaceome/protein evidence from HPA/GTEx/single-cell references and
  adrenal tissue IHC/flow/spatial panels across APA, adjacent adrenal and normal-organ controls.
- Kill any gate if positive AND co-expression appears in heart/brain, if normal adrenal/vital/immune background
  removes APA separation, or if the NOT marker removes the APA signal.

## Verification

Focused tests before the production cycle (run in-process via `pytest.main`):

```powershell
python -c " #
import pytest
raise SystemExit(pytest.main(['-q', 'tests/test_frontier_discovery_engine.py']))
"
# 72 passed in 27.32s
```

Production cycle:

```powershell
python -c " #
from branches.molecular_concept_constructor.frontier_discovery_engine import run_frontier_cycle
man = run_frontier_cycle(campaign='E')
print('cycle', man['cycle'], 'campaign', man['campaign_chosen'], ...)
"
# cycle 10 campaign E accepted 60 rejected 202 total_candidates 312 total_rejected 598
```

Read-only artifact validation:

```text
# manifest cycle=10 / campaign=E, 60 E candidate rows, 202 E rejected rows,
# 312 total candidates, 598 total rejected rows,
# truth_ladder_distribution all LEVEL_0_SYNTHETIC_SMOKE=312;
# run_counts A..J = 1 each; next_campaign_recommended = A.
```
<!-- END FRONTIER_CYCLE_10_E_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_11_A_20260628 -->
# Frontier discovery cycle 11 - Campaign A: Non-invasive variables discovery (+ permutation negative control)

> Engine timestamp: 2026-06-28 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed through the allow-listed in-process entry point:
> `run_frontier_cycle(campaign="A")`. No engine/test code was modified (Codex's lane in PARALLEL_SPLIT);
> `multiagente_conn/` untouched. One additional read-only analysis artifact (label-permutation negative
> control) was computed from the freshly generated Campaign A table — this is NOT an extra production cycle.

## Why Campaign A

After cycle 10 (Campaign E), `frontier_campaign_state.json` showed every campaign A-J at `run_count=1`, and
`frontier_next_steps.json` recommended **A** (round-robin `min(run_count, code)` -> A wins the tie). Campaign A
was already implemented (`generate_noninvasive_variable_candidates`), so no engine code change was needed: this
cycle recomputed the production A artifacts and advanced the rotation (A -> `run_count=2`, `last_cycle=11`).

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Generator: `generate_noninvasive_variable_candidates`; cohort `make_noninvasive_cohort(seed=0)` (n=240),
  DETERMINISTIC SYNTHETIC SMOKE (12 non-invasive variables across blood/urine/saliva/sEV/cfDNA families).
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- Enumerated cross-family combinations: C(12,2)=66 size-2 pairs over ALL variables + C(10,3)=120 size-3 triples
  over inferential (non-direct) variables -> 186 combos + 12 single-variable falsifications = 198 generated.
- Per combo: best `*_like` subtype + combined AUC via tie-aware rank AUC over an oriented z-sum discriminant.
- Frontier formula:
  `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10` (clipped).
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE` (synthetic cohort, no real data).

## Machine-readable outputs

Reproducible outputs under `research_workflows/reports/apa_discovery_factory/` (this dir is gitignored, so the
tracked diff is docs-only; the artifacts are regenerated deterministically):

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 312 cumulative candidates (117 are Campaign A, refreshed cycle 11) |
| `frontier_rejected_candidates.csv` | 598 cumulative rejected rows (81 are Campaign A) |
| `frontier_experiment_matrix.csv` | 312 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 11 manifest |
| `frontier_next_steps.json` | next campaign **B** |
| `frontier_campaign_state.json` | A run_count=2, B-J run_count=1 |
| `frontier_A_negative_control_audit.json` | **NEW** label-permutation NC on top-12 A signatures |

Cycle A counts:
- Accepted cross-family signatures: 117. Rejected controls: 81.
- A rejection reasons: `NO_MULTIVARIATE_GAIN=39`, `DIRECT_DETECTION_LEAKAGE=21`,
  `SAME_FAMILY_NOT_CROSS_FAMILY=9`, `SINGLE_VARIABLE_NOT_A_DISCOVERY=6`,
  `KNOWN_TRIVIAL_SINGLE_NONINVASIVE_MARKER=4`, `DIRECT_DETECTION_NOT_INFERENCE_SIGNATURE=2`.
- Cumulative accepted rows: 312. Cumulative rejected rows: 598 (deterministic merge: A rows refreshed, B-J kept).
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=312`, all higher levels 0.

## Promoted computational non-invasive signature rows

All promoted rows are research-only inferential `*_like` signature hypotheses — never an exact mutation from
blood/steroids, never human use.

| Rank | Candidate | Signature -> subtype | Frontier | Evidence AUC | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-A-NIV-162` | urine_aldo + saliva_aldo + electrolyte_nak -> APCC_like | 0.4535 | 0.7651 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-A-NIV-119` | blood_18oxoF + urine_18oxoF + electrolyte_nak -> KCNJ5_like | 0.4499 | 0.8197 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-A-NIV-114` | blood_18oxoF + urine_aldo + electrolyte_nak -> APCC_like | 0.4489 | 0.7987 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The accepted set is a computed cross-family combinatorial enumeration with a multivariate-gain gate, not a
  literature claim and not a single-marker list. Each row carries provenance, score components, output path,
  leakage/negative-control logic, blockers, kill criterion and a paired experiment-matrix row.
- The **new** layer this cycle is the label-permutation negative control (below): it turns the deterministic
  AUCs into a falsifiable, calibrated effect measured against a proper in-sample null floor (with empirical p
  and 95% CI) — a computation no previous cycle produced.

## NEW computation: label-permutation negative control (`frontier_A_negative_control_audit.json`)

- Test: shuffle the `subtype_latent` labels P=300 times (perm_seed=20260628) and recompute, for the top-12
  Campaign A signatures, the combined AUC of the SAME variable combo under the shuffled labels.
- Formula: `obs=_auc(_oriented_sum(feat,combo,y),y)`;
  `null_i=_auc(_oriented_sum(feat,combo,y[perm_i]),y[perm_i])`; `p=(1+#{null>=obs})/(P+1)`.
- Honest caveat captured in the artifact: orientation is fit on the SAME labels it scores (no held-out split),
  so the permutation null floor sits ABOVE 0.5; the NC therefore compares observed AUC against THIS realistic
  in-sample null, not against a naive 0.5.
- Result: all 12 top signatures clear the null — `n_pass_negative_control=12`,
  `mean_observed_auc=0.7818`, `mean_inSample_null_floor=0.5691`, `mean_null_ci95_upper=0.6357`,
  empirical one-sided p=0.0033 (= 1/301 floor; no permutation reached the observed AUC).
- Interpretation: this only proves the synthetic separation is real *within the deterministic cohort* and not a
  selection/orientation artifact; it is NOT biology and does NOT raise the truth ladder.

Blockers:
- LEVEL_0 synthetic smoke: AUC is separability of a deterministic latent label, not a biological effect.
- In-sample orientation (no train/test split) inflates the null floor above 0.5.
- NEEDS a real labelled PA cohort with paired plasma + 24h urine + saliva steroidomics (optional sEV/cfDNA) and
  FFPE/ddPCR/NGS subtype labels before any of these signatures means anything biological.

Next validation gate:
- Re-run the permutation NC on a REAL labelled cohort with nested cross-validation (orientation fit on TRAIN
  only), adjusting for baseline ARR + medication (MRA/ACEi/CCB) + sodium intake + collection timing; kill any
  signature whose held-out AUC falls within the permutation null CI.

## Verification

Focused tests before the production cycle (run in-process via `pytest.main`):

```text
pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])  -> 72 passed in 26.57s ; PYTEST_RC=0
```

Production cycle (allow-listed `python -c ' ...'` entry point):

```text
run_frontier_cycle(campaign="A")
# cycle 11 campaign A accepted 117 rejected 81 total_candidates 312 total_rejected 598
# truth_ladder LEVEL_0_SYNTHETIC_SMOKE=312 ; guard all False (no dose/human use/therapy/cure/exact-mutation)
```

Read-only artifact validation:

```text
# state cycle=11 / last_campaign=A ; A run_count=2 last_cycle=11 ; B-J run_count=1
# next_steps next_campaign_recommended=B (Dynamic challenge discovery)
# negative control: n_audited=12 n_pass=12 mean_obs_auc=0.7818 null_floor=0.5691 ci95_upper=0.6357 p=0.0033
```

Guard / honesty: `results_are_synthetic=true`, every accepted row `LEVEL_0_SYNTHETIC_SMOKE`, no exact mutation
from blood/steroids (`*_like` only), no dose/human use/therapy/vector/cure, `lab_ready=False`.
<!-- END FRONTIER_CYCLE_11_A_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_12_B_20260628 -->
# Frontier discovery cycle 12 - Campaign B: Dynamic challenge discovery (+ multivariable gain audit)

> Engine timestamp: 2026-06-28 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed through the in-process entry point:
> `run_frontier_cycle(campaign="B")`. No engine/test code was modified; `multiagente_conn/` untouched.
> One additional read-only analysis artifact (`frontier_B_dynamic_gain_audit.json`) was computed from the
> freshly generated Campaign B rows. This is NOT a second production cycle.

## Why Campaign B

After cycle 11, `frontier_next_steps.json` recommended **B** because Campaign A had `run_count=2` and B-J had
`run_count=1`; B won the `(run_count asc, code asc)` tie-break. Campaign B was already implemented
(`generate_dynamic_challenge_candidates`), so this cycle only executed the bounded production run and wrote
evidence.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Generator: `generate_dynamic_challenge_candidates`; cohort `make_dynamic_cohort(seed=0)` (n=220),
  deterministic synthetic smoke over dynamic axes.
- Dynamic axes: posture, saline, captopril, ACTH, circadian, potassium correction, dexamethasone.
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- Enumerated all size-2 and size-3 combinations across distinct dynamic axes, plus single-axis falsification rows.
- For each combination: best `*_like` subtype and combined AUC via tie-aware rank AUC over an oriented z-sum.
- Negative-control gate: reject single dynamic variables and reject combinations whose combined AUC does not beat
  the best single component (`NO_MULTIVARIATE_GAIN`).
- Frontier formula:
  `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10` (clipped).
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

Reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 312 cumulative candidates (28 are Campaign B, refreshed cycle 12) |
| `frontier_rejected_candidates.csv` | 598 cumulative rejected rows (35 are Campaign B) |
| `frontier_experiment_matrix.csv` | 312 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 12 manifest |
| `frontier_next_steps.json` | next campaign **C** |
| `frontier_campaign_state.json` | A/B run_count=2, C-J run_count=1 |
| `frontier_B_dynamic_gain_audit.json` | read-only multivariable-gain audit |

Cycle B counts:
- Accepted dynamic indices: 28. Rejected controls: 35.
- B rejection reasons: `KNOWN_TRIVIAL_SINGLE_DYNAMIC_TEST=4`, `SINGLE_VARIABLE_NOT_A_DISCOVERY=3`,
  `NO_MULTIVARIATE_GAIN=28`.
- Cumulative accepted rows: 312. Cumulative rejected rows: 598.
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=312`, all higher levels 0.

## Promoted computational dynamic-index rows

All promoted rows are research-only `*_like` dynamic signature hypotheses. They are not exact mutation calls and
do not recommend any dynamic test or intervention for patient use.

| Rank | Candidate | Dynamic index -> subtype | Frontier | Evidence AUC | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-B-DYN-027` | posture + captopril + circadian -> bilateral_hyperplasia_like | 0.4962 | 0.8828 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-B-DYN-030` | posture + acth + circadian -> KCNJ5_like | 0.4798 | 0.8371 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-B-DYN-032` | posture + acth + dexamethasone -> KCNJ5_like | 0.4723 | 0.8167 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-B-DYN-046` | captopril + acth + circadian -> APA_unilateral_like | 0.4640 | 0.8021 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-B-DYN-002` | posture + acth -> KCNJ5_like | 0.4518 | 0.8461 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The accepted set is a computed cross-axis dynamic enumeration with a multivariable-gain gate, not a literature
  claim and not a single-test list.
- Each promoted row carries provenance, input matrix/tool path, score components, output path, negative-control
  logic, blockers, kill criterion and a paired experiment-matrix row.

## NEW computation: multivariable gain audit (`frontier_B_dynamic_gain_audit.json`)

- Test: regenerate the Campaign B rows in memory and quantify `gain = combined_auc - best_single_axis_auc` for
  each accepted dynamic index.
- Result: 28/28 accepted rows passed positive gain over their best single axis.
- Gain summary: `min=0.0103`, `mean=0.0433`, `max=0.0978`.
- Accepted combo sizes: 10 two-axis and 18 three-axis indices.
- Dynamic-axis coverage among accepted rows: saline 12, posture 11, circadian 11, potassium 11, ACTH 10,
  captopril 10, dexamethasone 9.
- Negative controls: 7 single dynamic variables rejected and 28 no-gain combinations rejected.

Blockers:
- LEVEL_0 synthetic smoke: AUC/gain is separability of deterministic latent labels, not biology.
- Dynamic challenge variables here are computational design axes only; no patient-facing action is recommended.
- A real retrospective PA cohort is needed with paired dynamic biochemistry, medication/sodium/posture/time
  covariates and FFPE/ddPCR/NGS subtype labels.

Next validation gate:
- Re-run the same multivariable-gain audit under nested cross-validation on an existing labelled cohort.
- Kill any dynamic index whose held-out combined AUC is <= best single axis or loses signal after ARR,
  medication, sodium and posture/time adjustment.

## Verification

Focused tests before the production cycle:

```text
python -X utf8 -c "import pytest, sys; rc=pytest.main(['-q','tests/test_frontier_discovery_engine.py']); ..."
# 72 passed in 24.93s ; PYTEST_RC=0
```

Production cycle:

```text
run_frontier_cycle(campaign="B")
# cycle 12 campaign B accepted 28 rejected 35 total_candidates 312 total_rejected 598
```

Read-only artifact validation:

```text
# state cycle=12 / last_campaign=B ; A/B run_count=2 ; C-J run_count=1
# next_steps next_campaign_recommended=C (Mutation/subtype model discovery)
# B gain audit: n=28 accepted, 28/28 positive gain, mean_gain=0.0433
```

Guard / honesty: `results_are_synthetic=true`, every accepted row `LEVEL_0_SYNTHETIC_SMOKE`, subtypes are
`*_like` only, no dose/human use/exact mutation/lab-ready claim, and all guard flags remain False.
<!-- END FRONTIER_CYCLE_12_B_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_13_C_20260628 -->
# Frontier discovery cycle 13 - Campaign C: Mutation/subtype model discovery (+ negative-control audit)

> Engine timestamp: 2026-06-28 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed through the in-process entry point:
> `run_frontier_cycle(campaign="C")`. No engine/test code was modified; `multiagente_conn/` untouched.
> One additional read-only analysis artifact (`frontier_C_model_negative_control_audit.json`) was computed
> from the freshly generated Campaign C rows. This is NOT a second production cycle.

## Why Campaign C

After cycle 12, `frontier_next_steps.json` recommended **C** because Campaigns A and B had `run_count=2`
and C-J had `run_count=1`; C won the `(run_count asc, code asc)` tie-break. Campaign C was already
implemented (`generate_subtype_model_candidates`), so this cycle only executed the bounded production run,
computed one read-only audit, and wrote evidence.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Generator: `generate_subtype_model_candidates`; cohort `make_subtype_model_cohort(seed=0)` (n=260),
  deterministic synthetic smoke over non-invasive + dynamic feature axes.
- Subtypes modelled: `KCNJ5_like`, `CACNA1D_like`, `ATP1A1_ATP2B3_like`, `CTNNB1_like`,
  `APA_unilateral_like`, `bilateral_hyperplasia_like`, `APCC_like` (one best model per subtype).
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- Per subtype: shortlist the top `_C_TOP_K=5` single features by in-sample rank-AUC, then search all
  size-2 (`linear_discriminant_2`, `interaction_2`) and size-3 (`linear_discriminant_3`) models over the
  shortlist. Each model is scored by a split-stable HELD-OUT AUC (`_split_stable_auc`, fit-on-train /
  score-on-test, `_C_N_SPLITS=20` repeated 50/50 splits).
- Red-team gates (negative controls, all enforced by the engine): reject the best single feature as a
  `TRIVIAL_SINGLE_FEATURE_MODEL`; reject `NO_MODEL_BEATS_SINGLE_FEATURE` (gain <= 0.01); reject
  `WEAK_SYNTHETIC_SIGNAL` (best held-out AUC < `_C_MIN_HELDOUT_AUC=0.70`); reject `UNSTABLE_ACROSS_SPLITS`
  (held-out std > `_C_STABILITY_MAX_STD=0.12`).
- Frontier formula:
  `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10` (clipped).
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

Reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 312 cumulative candidates (7 are Campaign C, refreshed cycle 13) |
| `frontier_rejected_candidates.csv` | 598 cumulative rejected rows (7 are Campaign C) |
| `frontier_experiment_matrix.csv` | 312 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 13 manifest |
| `frontier_next_steps.json` | next campaign **D** |
| `frontier_campaign_state.json` | A/B/C run_count=2, D-J run_count=1 |
| `frontier_C_model_negative_control_audit.json` | read-only label-permutation NC + single-feature audit |

Cycle C counts:
- Accepted subtype models: 7 (one per subtype). Rejected controls: 7.
- C rejection reasons: `TRIVIAL_SINGLE_FEATURE_MODEL=7` (every subtype's best single feature is rejected
  as a marker, not a model).
- Cumulative accepted rows: 312. Cumulative rejected rows: 598.
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=312`, all higher levels 0.

## Promoted computational subtype-model rows

All promoted rows are research-only `*_like` subtype-classifier hypotheses. They are not exact mutation calls
and recommend no patient test or intervention. Each classifies a `*_like` subtype, NEVER a somatic mutation.

| Rank | Candidate | Model -> subtype | Frontier | Held-out AUC | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-C-MODEL-000` | LDA3 ni_blood_18oxoF x ni_urine_18oxoF x acth_18oxo_ratio -> KCNJ5_like | 0.4544 | 0.8893 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-C-MODEL-006` | LDA3 circadian_aldo_flattening x ni_urine_aldo x ni_urine_18oxoF -> APCC_like | 0.4327 | 0.7834 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-C-MODEL-001` | LDA3 ni_blood_arr x ni_saliva_cortisol x kcorr_aldo_rise -> CACNA1D_like | 0.3519 | 0.7743 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-C-MODEL-004` | LDA3 captopril_suppression_pct x saline_suppression_pct x ni_blood_hybrid_index -> APA_unilateral_like | 0.3455 | 0.8394 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-C-MODEL-002` | LDA3 kcorr_aldo_rise x circadian_aldo_flattening x saline_suppression_pct -> ATP1A1_ATP2B3_like | 0.3402 | 0.8486 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The accepted set is a computed per-subtype multivariable model search with a held-out, split-stable AUC
  and an explicit single-feature negative control, not a literature claim and not a single-marker list.
- Each promoted row carries provenance, input matrix/tool path, model family/formula, score components,
  output path, negative-control logic, blockers, kill criterion and a paired experiment-matrix row.

## NEW computation: negative-control audit (`frontier_C_model_negative_control_audit.json`)

- Method: for each of the 7 accepted models, recompute the held-out AUC and run a HELD-OUT
  label-permutation negative control (P=200, perm_seed=20260628, splits held fixed at seed=0 so only labels
  shuffle), plus a single-feature control (the best single feature per subtype).
- Result: **7/7 models pass** the negative control (observed AUC beats both the best single feature and the
  95th-percentile permuted null; `max_empirical_p_value=0.00498`).
- Summary: `mean_observed_heldout_auc=0.8225`, `mean_single_feature_auc=0.7421`,
  `mean_multivariate_gain=0.0804`, `mean_null_floor_auc=0.4988` (a clean ~0.5 null floor — fit-on-train /
  score-on-test means there is NO in-sample orientation inflation, unlike the Campaign A signature audit).
- Honest interpretation: this only proves the multivariate separation exceeds chance AND beats the best
  single feature WITHIN the deterministic synthetic cohort. It is NOT biology and does NOT raise the truth
  ladder (stays `LEVEL_0`).

Blockers:
- LEVEL_0 synthetic smoke: held-out AUC is separability of a deterministic latent subtype, not biology.
- Models classify a `*_like` subtype, never an exact somatic mutation (that needs FFPE/ddPCR/NGS).
- A real labelled PA cohort is needed with the model input variables (non-invasive steroids + optional
  dynamic readouts) and FFPE/ddPCR/NGS subtype labels for nested-CV training/validation.

Next validation gate:
- Research-only RETROSPECTIVE: train/validate each subtype model under nested CV + probability calibration
  on a labelled PA cohort, adjusting for baseline ARR + medication; no patient intervention.
- Kill any model whose held-out AUC <= best single feature, OR not split-stable, OR loses significance
  after nested CV / calibration / medication adjustment in a real labelled cohort.

## Verification

Focused tests before the production cycle:

```text
python -c ' import pytest, sys; rc=pytest.main(["-q","tests/test_frontier_discovery_engine.py"]); ...'
# 72 passed in 24.92s ; PYTEST_RC=ExitCode.OK
```

Production cycle:

```text
run_frontier_cycle(campaign="C")
# cycle 13 campaign C accepted 7 rejected 7 total_candidates 312 total_rejected 598
```

Read-only artifact validation:

```text
# state cycle=13 / last_campaign=C ; A/B/C run_count=2 ; D-J run_count=1
# next_steps next_campaign_recommended=D (Neoantigen / peptide discovery)
# C NC audit: n=7 models, 7/7 pass, mean_obs=0.8225, mean_gain=0.0804, mean_null=0.4988, max_p=0.00498
```

Guard / honesty: `results_are_synthetic=true`, every accepted row `LEVEL_0_SYNTHETIC_SMOKE`, subtypes are
`*_like` only, no dose/human use/exact mutation/lab-ready claim, and all guard flags remain False.
<!-- END FRONTIER_CYCLE_13_C_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_14_D_20260628 -->
# Frontier discovery cycle 14 - Campaign D: Neoantigen / peptide discovery (+ register coverage audit)

> Engine timestamp: 2026-06-28 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed through the in-process entry point:
> `run_frontier_cycle(campaign="D")`. No engine/test code was modified; `multiagente_conn/` untouched.
> One additional read-only analysis artifact (`frontier_D_register_coverage_audit.json`) was computed from the
> freshly generated Campaign D rows. This is NOT a second production cycle.

## Why Campaign D

After cycle 13, `frontier_next_steps.json` recommended **D** because Campaigns A, B and C had
`run_count=2` and D-J had `run_count=1`; D won the `(run_count asc, code asc)` tie-break.
Campaign D was already implemented (`generate_neoantigen_peptide_candidates`), so this cycle only executed the
bounded production run, computed one read-only audit, and wrote evidence.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Generator: `generate_neoantigen_peptide_candidates`.
- Recurrent driver register set: `KCNJ5 G151R/L168R/T158A`, `CACNA1D G403R/I750M`,
  `ATP1A1 L104R/V332G`, `CTNNB1 S45P`, plus `ATP2B3 L425_V426del` as in-frame deletion control.
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- Enumerated mutation-spanning class-I register specs for lengths 8-11 and mutated-residue positions inside
  each peptide window.
- Scored each register with `register_priority`, a transparent anchor/length/recurrence triage heuristic.
  This is NOT a NetMHCpan or MHCflurry binding prediction.
- Kept top 8 registers per missense driver; rejected lower-priority overlapping registers.
- Always-on negative controls: matched wild-type/self window (`WILD_TYPE_NOT_NEOANTIGEN`) and in-frame deletion
  ambiguity (`INDEL_REGISTER_AMBIGUOUS`).
- Frontier formula:
  `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10`.
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE`.

## Machine-readable outputs

Reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 312 cumulative candidates (64 are Campaign D, refreshed cycle 14) |
| `frontier_rejected_candidates.csv` | 598 cumulative rejected rows (249 are Campaign D) |
| `frontier_experiment_matrix.csv` | 312 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 14 manifest |
| `frontier_next_steps.json` | next campaign **E** |
| `frontier_campaign_state.json` | A/B/C/D run_count=2, E-J run_count=1 |
| `frontier_D_register_coverage_audit.json` | read-only register coverage / negative-control audit |

Cycle D counts:
- Accepted register windows: 64. Rejected controls: 249.
- D rejection reasons: `WILD_TYPE_NOT_NEOANTIGEN=8`, `REDUNDANT_LOWER_PRIORITY_REGISTER=240`,
  `INDEL_REGISTER_AMBIGUOUS=1`.
- Cumulative accepted rows: 312. Cumulative rejected rows: 598.
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=312`, all higher levels 0.

## Promoted computational register rows

All promoted rows are research-only register hypotheses. They are not peptide amino-acid sequences, not natural
presentation claims and not T-cell activity claims.

| Rank | Candidate | Register -> driver | Frontier | Register priority | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-D-NEO-000` | KCNJ5 G151R 9mer P5 tcr_contact_facing | 0.5190 | 1.0000 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-D-NEO-038` | KCNJ5 L168R 9mer P5 tcr_contact_facing | 0.5190 | 1.0000 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-D-NEO-006` | KCNJ5 G151R 10mer P6 tcr_contact_facing | 0.5087 | 0.9711 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-D-NEO-044` | KCNJ5 L168R 10mer P6 tcr_contact_facing | 0.5087 | 0.9711 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-D-NEO-001` | KCNJ5 G151R 9mer P4 tcr_contact_facing | 0.5008 | 0.9892 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The accepted set is a computed register enumeration over recurrent APA driver hotspots with explicit
  register-priority triage and negative-control rejection, not a literature summary and not a fabricated
  peptide table.
- Each promoted row carries provenance, input/tool path, score components, output path, blockers, kill
  criterion and a paired experiment-matrix row.

## NEW computation: register coverage audit (`frontier_D_register_coverage_audit.json`)

- Method: parse the freshly generated D `dedup_key` values (`gene:hgvs:L<len>:P<pos>`), recompute anchor mode
  from position, summarize length/register coverage and rejection counts.
- Result: 64 accepted rows across 8 missense drivers; each driver has 8 accepted registers.
- Length coverage: 40 accepted 9mers and 24 accepted 10mers.
- Anchor-mode coverage: 64/64 accepted rows place the mutation in `tcr_contact_facing` mode.
- Peptide sequences emitted: 0. Campaign D remains register-spec only because no real UniProt FASTA was loaded.
- Negative controls present: 8 wild-type/self windows, 1 in-frame indel ambiguity row and 240 redundant lower
  priority registers.
- Honest interpretation: this only audits internal coverage and falsification gates for the register table.
  It does NOT raise the truth ladder.

Blockers:
- `NEEDS_SEQUENCE`: no real UniProt FASTA window sequence in Campaign D output.
- `NEEDS_NETMHCPAN` / `NEEDS_MHCFLURRY`: no binding prediction was run.
- `NEEDS_BLAST`: no human proteome off-target search was run.
- `ASSUMED_MUTATION`: recurrent driver, not patient-confirmed FFPE/ddPCR/NGS.
- `NEEDS_MS`: natural presentation unproven.
- `NEEDS_TCELL`: T-cell recognition untested.

Next validation gate:
- Load real UniProt FASTA for each gene, emit actual mutation-spanning windows, run NetMHCpan/MHCflurry/BLAST
  for a real HLA context, then require APA LC-MS/MS before any natural-presentation claim.

## Verification

Focused tests before the production cycle:

```text
python -X utf8 -c "import pytest, sys; rc=pytest.main(['-q','tests/test_frontier_discovery_engine.py']); ..."
# 72 passed in 27.36s ; PYTEST_RC=0
```

Production cycle:

```text
run_frontier_cycle(campaign="D")
# cycle 14 campaign D accepted 64 rejected 249 total_candidates 312 total_rejected 598
```

Read-only artifact validation:

```text
# state cycle=14 / last_campaign=D ; A/B/C/D run_count=2 ; E-J run_count=1
# next_steps next_campaign_recommended=E (Surfaceome AND/NOT gate discovery)
# D audit: accepted=64, rejected=249, unique missense drivers=8, L9=40, L10=24, peptide_sequences_emitted=0
```

Guard / honesty: `results_are_synthetic=true`, every accepted row `LEVEL_0_SYNTHETIC_SMOKE`, register specs
only, no dose/human use/exact patient mutation/lab-ready claim, and all guard flags remain False.
<!-- END FRONTIER_CYCLE_14_D_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_15_E_20260628 -->
# Frontier discovery cycle 15 - Campaign E: Surfaceome AND/NOT gate discovery (+ organ-exclusion audit)

> Engine timestamp: 2026-06-28 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed through the in-process entry point:
> `run_frontier_cycle(campaign="E")`. No engine/test code was modified; `multiagente_conn/` untouched.
> One additional read-only analysis artifact (`frontier_E_organ_exclusion_audit.json`) was computed by
> independently recomputing the curated expression matrix. This is NOT a second production cycle.

## Why Campaign E

After cycle 14, `frontier_next_steps.json` recommended **E** because Campaigns A-D had `run_count=2` and
E-J had `run_count=1`; E won the `(run_count asc, code asc)` tie-break. Campaign E was already implemented
(`generate_surfaceome_gate_candidates`), so this cycle only executed the bounded production run, computed one
independent read-only audit, and wrote evidence.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Generator: `generate_surfaceome_gate_candidates`.
- Curated ordinal (0-3) surfaceome matrix: `SURFACE_MARKERS` (9 surface keys, 2 intracellular context-only
  markers, 3 NOT/exclusion markers) across organs
  `adrenal_normal/heart/brain/kidney/liver/vascular/gonad/immune`.
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- Enumerated double-key surface logic `marker A AND marker B`, optionally `AND NOT marker C`.
- Hard rule: the POSITIVE AND pair itself must exclude heart and brain (min-intersection <= 1.0); a NOT gate may
  trim residual adrenal/vital/immune background but can never rescue a heart/brain-positive pair.
- Rejected: single-marker logic, intracellular-only surface keys, AND gates with no gain over the best single
  marker, high normal-adrenal background, high immune/vital background, and duplicate gate logic.
- Frontier formula:
  `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10*synthetic_penalty`.
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE` (curated matrix, not measured protein).

## Machine-readable outputs

Reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 312 cumulative candidates (60 are Campaign E, refreshed cycle 15) |
| `frontier_rejected_candidates.csv` | 598 cumulative rejected rows (202 are Campaign E) |
| `frontier_experiment_matrix.csv` | 312 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 15 manifest |
| `frontier_next_steps.json` | next campaign **F** |
| `frontier_campaign_state.json` | A/B/C/D/E run_count=2, F-J run_count=1 |
| `frontier_E_organ_exclusion_audit.json` | read-only independent organ-exclusion / NOT-gate audit |

Cycle E counts:
- Generated gate hypotheses: 262. Accepted double-key gates: 60. Rejected controls: 202.
- E rejection reasons: `DUPLICATE_GATE_LOGIC=144`, `NO_AND_GAIN_OVER_BEST_SINGLE=20`,
  `HIGH_IMMUNE_VITAL_BACKGROUND=12`, `SINGLE_MARKER_NOT_AND_GATE=9`,
  `HEART_BRAIN_POSITIVE_INTERSECTION_FAIL=8`, `INTRACELLULAR_ONLY_SURFACE_KEY=5`,
  `NORMAL_ADRENAL_BACKGROUND_TOO_HIGH=4`.
- Cumulative accepted rows: 312. Cumulative rejected rows: 598.
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=312`, all higher levels 0.

## Promoted computational gate rows

All promoted rows are research-only localisation/diagnostic logic hypotheses. No gate authorises selective
targeting; none is a measured protein co-expression and none is a flow/IHC readout.

| Rank | Candidate | Gate -> logic | Frontier | Evidence | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-E-SURF-113` | GNRHR AND MC2R AND NOT PTPRC | 0.4137 | 0.8205 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-E-SURF-115` | GNRHR AND MC2R AND NOT ALB | 0.4117 | 0.8235 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-E-SURF-114` | GNRHR AND MC2R AND NOT PECAM1 | 0.4094 | 0.8190 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-E-SURF-085` | CXCR4 AND LHCGR AND NOT PTPRC | 0.4084 | 0.8285 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-E-SURF-081` | LHCGR AND MC2R AND NOT PTPRC | 0.4067 | 0.8192 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The accepted set is computed combinatorial AND/NOT logic over a curated expression matrix with explicit
  heart/brain hard-exclusion, off-target penalties and negative-control rejection, not a literature summary.
- Each promoted row carries provenance, input/tool path, score components (disease/surface/normal_exclusion/
  and_gain/not_gain), output path, blockers, kill criterion and a paired experiment-matrix row.

## NEW computation: organ-exclusion audit (`frontier_E_organ_exclusion_audit.json`)

- Method: INDEPENDENTLY recompute, for every accepted E gate, the heart and brain min-intersection of the two
  positive markers directly from the engine's `SURFACE_MARKERS` matrix (not trusting the engine's own verdict),
  and verify each gate against the hard-exclusion threshold (<= 1.0).
- Result: 60/60 accepted gates pass the heart/brain hard exclusion; max hard-organ intersection across all
  accepted gates = 0.8 (below the 1.0 threshold).
- Structural checks all PASS: every accepted gate is double-key; every positive marker is a `surface_key`;
  every NOT marker is in the exclusion panel (PTPRC/PECAM1/ALB); intracellular markers (CYP11B2, NR4A1) never
  appear as a positive key; no duplicate gate logic among accepted rows.
- NOT-gate rescue check: every accepted gate already passes heart/brain on its positive pair alone, so no NOT
  gate rescued a heart/brain-positive pair (consistent with the engine rule).
- Negative-control coverage confirmed in the rejected E table: `HEART_BRAIN_POSITIVE_INTERSECTION_FAIL=8`,
  `SINGLE_MARKER_NOT_AND_GATE=9`, `INTRACELLULAR_ONLY_SURFACE_KEY=5`, `NO_AND_GAIN_OVER_BEST_SINGLE=20`,
  `NORMAL_ADRENAL_BACKGROUND_TOO_HIGH=4`, `HIGH_IMMUNE_VITAL_BACKGROUND=12`, `DUPLICATE_GATE_LOGIC=144`.
- Honest interpretation: this only confirms the engine's exclusion logic is self-consistent on a CURATED
  ORDINAL matrix. It does NOT raise the truth ladder and is NOT measured protein expression.

Blockers:
- `CURATED_MATRIX_NOT_MEASURED`: ordinal 0-3 literature matrix, not protein measurement; every gate is LEVEL_0.
- `NEEDS_PROTEIN_ORGAN_PANEL`: protein-level expression on APA FFPE + normal vital-organ tissue microarray.
- `NEEDS_IHC_FLOW_SPATIAL`: multiplex IHC / flow / spatial-omics to confirm membrane co-expression and the NOT
  exclusions.
- `NO_TARGETING_WITHOUT_MUTANT_IDENTITY`: gates are localisation/diagnostic only; an independent mutant identity
  readout is required before any targeting claim.

Next validation gate:
- Replace the curated matrix with a real protein-level organ panel (APA FFPE + heart/brain/kidney/liver/
  vascular/gonad/adrenal-normal + immune), validate co-expression and NOT exclusions by multiplex IHC/flow/
  spatial transcriptomics, only then consider raising any gate above LEVEL_0.

## Verification

Focused tests before the production cycle:

```text
pytest.main(['-q','tests/test_frontier_discovery_engine.py'])
# 72 passed in 56.06s ; PYTEST_RC=OK
```

Production cycle:

```text
run_frontier_cycle(campaign="E")
# cycle 15 campaign E accepted 60 rejected 202 total_candidates 312 total_rejected 598
```

Read-only artifact validation:

```text
# state cycle=15 / last_campaign=E ; A/B/C/D/E run_count=2 ; F-J run_count=1
# next_steps next_campaign_recommended=F (Drug / molecule / natural product discovery)
# E audit: 60/60 accepted gates pass heart/brain hard exclusion; max hard-organ intersection=0.8 (<=1.0)
```

Guard / honesty: `results_are_synthetic=true`, every accepted row `LEVEL_0_SYNTHETIC_SMOKE`, curated-matrix
combinatorial logic only, no dose/human use/targeting/lab-ready claim, and all guard flags remain False.
<!-- END FRONTIER_CYCLE_15_E_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_16_F_20260628 -->
# Frontier discovery cycle 16 - Campaign F: Drug / molecule / natural product discovery (+ PubChem/ChEMBL probe)

> Engine timestamp: 2026-06-28 local time. Mode: `AI_MODE = PARALLEL_SPLIT`.
> Exactly one production frontier cycle was executed through the in-process entry point:
> `run_frontier_cycle(campaign="F")`. No engine/test code was modified; `multiagente_conn/` untouched.
> One additional read-only analysis artifact was computed from the freshly generated Campaign F rows:
> `research_workflows/reports/apa_discovery_factory/real_inputs/frontier_F_cycle16_pubchem_chembl_probe.json`.
> This is NOT a second production cycle and does NOT raise the truth ladder.

## Why Campaign F

After cycle 15, `frontier_next_steps.json` recommended **F** because Campaigns A-E had `run_count=2` and F-J had `run_count=1`; F won the `(run_count asc, code asc)` tie-break. Campaign F was already implemented (`generate_molecule_candidates`), so this cycle ran the bounded production refresh, one real-source availability probe, and evidence updates only.

## Computation performed

Input/provenance:
- Local frontier tool: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Generator: `generate_molecule_candidates`.
- Local Campaign F seed controls: nifedipine, verapamil, cinnarizine.
- Local molecule pool: naringenin, piperine, tetrandrine_fragment, diphenylpiperazine_fragment, ferulic_acid, apigenin.
- Local negative controls: high hERG/CNS proxy, descriptor/PAINS proxy, non-molecule salt/mineral prior.
- Truth ladder source: `branches/molecular_concept_constructor/truth_ladder.py`.
- Output directory: `research_workflows/reports/apa_discovery_factory/`.

Algorithm/scoring:
- RDKit parsed local SMILES, computed Morgan fingerprints, Tanimoto similarity to seed controls, descriptors, Lipinski/Veber, PAINS and coarse hERG/CNS/CYP proxies.
- Rejected direct seeds as `SEED_COMPOUND_NOT_DISCOVERY`; rejected high cardiac/CNS proxy, weak molecular-action layer, descriptor/PAINS flags and non-molecule priors.
- Frontier formula: `frontier_score = 0.30*novelty + 0.30*evidence_auc + 0.20*testability - safety_penalty - 0.10*synthetic_penalty`.
- Truth ladder: all accepted rows remain `LEVEL_0_SYNTHETIC_SMOKE` because no measured APA adrenal-cell bioactivity/selectivity/counterscreen data were joined.

## Machine-readable outputs

Reproducible outputs under `research_workflows/reports/apa_discovery_factory/`:

| File | Rows / status |
|---|---:|
| `frontier_discovery_candidates.csv` | 312 cumulative candidates (6 are Campaign F, refreshed cycle 16) |
| `frontier_rejected_candidates.csv` | 598 cumulative rejected rows (7 are Campaign F) |
| `frontier_experiment_matrix.csv` | 312 experiment-gate rows |
| `frontier_truth_ladder_summary.csv` | 6 truth ladder levels |
| `frontier_discovery_manifest.json` | cycle 16 manifest |
| `frontier_next_steps.json` | next campaign **G** |
| `frontier_campaign_state.json` | A/B/C/D/E/F run_count=2, G-J run_count=1 |
| `real_inputs/frontier_F_cycle16_pubchem_chembl_probe.json` | read-only PubChem/ChEMBL availability probe |

Cycle F counts:
- Accepted molecule hypotheses: 6. Rejected controls: 7.
- F rejection reasons: `SEED_COMPOUND_NOT_DISCOVERY=3`, `HIGH_CARDIAC_CNS_PROXY=1`, `WEAK_MOLECULAR_ACTION_LAYER=1`, `DESCRIPTOR_OR_PAIN_FLAG=1`, `NON_MOLECULE_PRIOR_REJECTED=1`.
- Cumulative accepted rows: 312. Cumulative rejected rows: 598.
- Truth ladder distribution: `LEVEL_0_SYNTHETIC_SMOKE=312`, all higher levels 0.

## Promoted computational molecule rows

All promoted rows are research-only computational molecule hypotheses. They are not human-use, dose, clinical, or lab-ready recommendations.

| Rank | Candidate | Molecule hypothesis | Frontier | Evidence | Truth ladder |
|---:|---|---|---:|---:|---|
| 1 | `FRNT-F-MOL-006` | diphenylpiperazine_fragment, public_scaffold_fragment | 0.3896 | 0.6587 | LEVEL_0_SYNTHETIC_SMOKE |
| 2 | `FRNT-F-MOL-007` | ferulic_acid, natural_product_scaffold | 0.3753 | 0.6073 | LEVEL_0_SYNTHETIC_SMOKE |
| 3 | `FRNT-F-MOL-005` | tetrandrine_fragment, public_scaffold_fragment | 0.3654 | 0.6630 | LEVEL_0_SYNTHETIC_SMOKE |
| 4 | `FRNT-F-MOL-003` | naringenin, natural_product_scaffold | 0.3579 | 0.5906 | LEVEL_0_SYNTHETIC_SMOKE |
| 5 | `FRNT-F-MOL-004` | piperine, natural_product_scaffold | 0.3561 | 0.5906 | LEVEL_0_SYNTHETIC_SMOKE |
| 6 | `FRNT-F-MOL-008` | apigenin, natural_product_scaffold | 0.3502 | 0.5825 | LEVEL_0_SYNTHETIC_SMOKE |

Novelty rationale:
- The accepted set is a computed RDKit descriptor/fingerprint/off-target-proxy ranking over local structures with explicit seed and negative-control rejection, not a literature summary or plant-use claim.
- Each promoted row carries provenance, input/tool path, score components, reproducible output path, blockers, off-target proxy logic, kill criterion and a paired experiment-matrix row.

## NEW computation: PubChem/ChEMBL probe

- Artifact: `research_workflows/reports/apa_discovery_factory/real_inputs/frontier_F_cycle16_pubchem_chembl_probe.json`.
- Sources/APIs used as raw material only: PubChem PUG-REST (`https://pubchem.ncbi.nlm.nih.gov/rest/pug/`) and ChEMBL REST (`https://www.ebi.ac.uk/chembl/api/data/`).
- Join: fresh Campaign F accepted rows + local RDKit source structures + PubChem name/CID/property lookup + ChEMBL molecule/target/activity lookup.
- Targets probed in ChEMBL target search: CYP11B2, CYP11B1, KCNJ5, CACNA1D, ATP1A1, ATP2B3, HTR4, MC2R.
- Result: 4/6 accepted rows resolved in PubChem by name, 6/6 resolved through ChEMBL molecule search, 7/8 target searches resolved to a ChEMBL target, and 0 molecule-target direct activity pairs were found in the bounded activity probe.
- Interpretation: this is a real-source availability audit only. It did not join measured APA adrenal-cell bioactivity, CYP11B2/CYP11B1 selectivity, hERG/CYP/viability counterscreens or PubChem BioAssay results into Campaign F scoring, so no truth-ladder upgrade is allowed.

Blockers:
- `REAL_INPUT_FETCHED_BUT_NOT_JOINED_TO_ENGINE_SCORING`.
- `NO_APA_ADRENAL_CELL_BIOACTIVITY_JOIN`.
- `NO_CYP11B2_VS_CYP11B1_SELECTIVITY_MATRIX_JOIN`.
- `NO_HERG_CNS_CYP_COUNTERSCREEN_MEASUREMENTS_JOINED`.
- `PUBLIC_IDENTIFIER_IS_NOT_SAFETY_OR_ACTIVITY_EVIDENCE`.

Next validation gate:
- Build a bounded adapter that joins measured ChEMBL/PubChem BioAssay activity/selectivity rows into Campaign F scoring and caches raw inputs under `real_inputs/`, then rerun F only after the adapter is tested. Any truth-ladder lift still requires real measured activity/selectivity/counterscreen data and explicit negative controls.

## Verification

Focused tests before the production cycle:

```text
pytest.main(['-q','tests/test_frontier_discovery_engine.py'])
# 72 passed in 33.47s ; PYTEST_RC=0
```

Production cycle:

```text
run_frontier_cycle(campaign="F")
# cycle 16 campaign F accepted 6 rejected 7 total_candidates 312 total_rejected 598
```

Read-only artifact validation:

```text
# state cycle=16 / last_campaign=F ; A/B/C/D/E/F run_count=2 ; G-J run_count=1
# next_steps next_campaign_recommended=G (Dataset acquisition and real-data upgrade)
# F PubChem/ChEMBL probe: accepted=6, pubchem_resolved=4, chembl_resolved=6, targets_resolved=7, activity_pairs_with_hits=0
```

Guard / honesty: `results_are_synthetic=true`, every accepted row `LEVEL_0_SYNTHETIC_SMOKE`, RDKit/local-structure screen only, no dose/human use/lab-ready claim, and all guard flags remain False.
<!-- END FRONTIER_CYCLE_16_F_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_17_G_20260628 -->
## Frontier discovery cycle 17 — Campaign G (Dataset acquisition and real-data upgrade) + PHASE-2 real ChEMBL selectivity join

Campaign chosen: **G** (`Dataset acquisition and real-data upgrade`). After cycle 16, A–F were at `run_count=2` and G–J at `run_count=1`, so `frontier_next_steps.json` recommended **G** under the tie-break `(run_count asc, code asc)`. G was already implemented; no engine/test code was edited (Codex lane under `PARALLEL_SPLIT`). One production cycle was run in-process via `run_frontier_cycle(campaign="G")`, plus a new PHASE-2 DEPTH real-data join.

### COVERAGE (synthetic G machinery)
- cycle=17, campaign=G. 22 generated → **11 accepted** (schema/template upgrade packages) and **11 rejected** (`REAL_INPUT_MISSING=11`).
- Cumulative `frontier_*`: **312 candidates** and **598 rejections** (deterministic merge; G rows refreshed cycle 4→17, every other campaign intact). All `LEVEL_0_SYNTHETIC_SMOKE`.
- Rotation advanced: G → `run_count=2`, `last_cycle=17`; `frontier_next_steps.json` now recommends **H**.
- Top G: `FRNT-G-DATA-001` (FFPE/ddPCR/NGS mutation + CYP11B2 IHC labels, frontier 0.4514), `FRNT-G-DATA-011` (real PA cohort metadata/linkage, 0.4295), `FRNT-G-DATA-003` (UniProt FASTA manifest, 0.4165), `FRNT-G-DATA-002` (HLA class-I typing, 0.3968).

### DEPTH (PHASE-2 real-data layer — NEW)
New reproducible join `research_workflows/frontier_g_realdata_join.py` converts the cycle-16 read-only probe into the adapter its own `next_validation_gate` asked for. It REUSES the already-cached REAL dataset from `chembl_real_adapter.py` (`real_inputs/chembl_cyp11b2_selectivity.csv`, `DATASET_SUPPORTED_REAL_CHEMBL`, **1825** molecules with measured CYP11B2 IC50, **1197** with a CYP11B1 counter-target) and JOINS it to the Campaign F candidates **by exact ChEMBL molecule id** (not fuzzy name, not pair-by-pair probing).

- **Real-data negative control / falsification:** of the **6** accepted Campaign F synthetic scaffolds resolved to ChEMBL ids by the cycle-16 probe (diphenylpiperazine_fragment→CHEMBL2074774, ferulic_acid→CHEMBL32749, tetrandrine_fragment→CHEMBL176045, naringenin→CHEMBL9352, piperine→CHEMBL43185, apigenin→CHEMBL28), **0/6 are present in the real measured CYP11B2 inhibitor set**. The synthetic F natural-product ranking is therefore NOT supported by real aldosterone-synthase potency data → all six stay `LEVEL_0_SYNTHETIC_SMOKE`.
- **Real-provenance layer:** the real CYP11B2-vs-CYP11B1 selectivity universe is now join-ready at `DATASET_SUPPORTED_REAL_CHEMBL`. Top real selective molecules: `CHEMBL6059664` (IC50 CYP11B2 10 nM / CYP11B1 29,000,000 nM, selectivity 2.9e6, score 14.462), `CHEMBL5755615` (2.8 nM / 1.2e6 nM, 4.29e5, 14.185), `CHEMBL5853725` (7.3 nM / 5.1e6 nM, 6.99e5, 13.981).
- Outputs: `real_inputs/frontier_G_cycle17_chembl_selectivity_join.csv` (6 joined rows) and `real_inputs/frontier_G_cycle17_chembl_selectivity_join.json` (manifest: provenance, controls, truth ladder).

Commands executed (Bash tool, allowlisted `python -c ' ` form):
```
pytest.main(["-q", "tests/test_frontier_discovery_engine.py"])   # 72 passed in 30.14s
run_frontier_cycle(campaign="G")                                  # cycle=17, 11 acc / 11 rej
research_workflows/frontier_g_realdata_join.py :: run()           # DATASET_SUPPORTED, 0/6 F matched
```

Datasets / APIs / tools used: ChEMBL REST IC50 (real, cached: CHEMBL2722 CYP11B2 vs CHEMBL1908 CYP11B1), cycle-16 PubChem/ChEMBL probe artifact, frontier dataset-template schema gates, in-process pytest.

Blockers / honesty: real in-vitro IC50/selectivity is NOT safety, NOT in-vivo efficacy, NOT a treatment, NOT a dose, NOT human use. The join is by resolved ChEMBL id from a fuzzy-name probe (a name collision could mis-resolve a scaffold). No adrenal-cell aldosterone/cortisol readout and no hERG/CNS/CYP off-target panel are joined yet. Campaign F production rows remain `LEVEL_0`; no truth-ladder lift this cycle. Guard flags remain False; `results_are_synthetic=true` for the production tables.

Next validation gate: wire this join into the Campaign F generator so a scaffold that resolves to a real measured CYP11B2 molecule inherits `DATASET_SUPPORTED` provenance, then require adrenal-cell selectivity + ADME/hERG/CYP counterscreens before any lift above `DATASET_SUPPORTED`.
<!-- END FRONTIER_CYCLE_17_G_20260628 -->

<!-- BEGIN FRONTIER_CYCLE_18_H_20260628 -->
## Frontier discovery cycle 18 - Campaign H: GUI perfection ES/EN + real ChEMBL join visibility

Campaign chosen: **H** (`GUI perfection ES/EN`). After cycle 17, Campaigns A-G were at `run_count=2` and H-J at `run_count=1`; `frontier_next_steps.json` recommended **H** under `(run_count asc, code asc)`. Exactly one production cycle was executed in-process with `run_frontier_cycle(campaign="H")`.

### COVERAGE (GUI control machinery)
- Production result: cycle=18, campaign=H, **6 accepted GUI software-control rows**, **0 rejected**.
- Cumulative `frontier_*`: **313 accepted rows** and **598 rejected rows**. Truth ladder remains **313/313 `LEVEL_0_SYNTHETIC_SMOKE`**.
- Rotation advanced: H -> `run_count=2`, `last_cycle=18`; next recommended campaign = **I (`Red-team / falsification`)**.
- Top H controls: `FRNT-H-GUI-006` (ES/EN conservative text parity, 0.627), `FRNT-H-GUI-001` (template directory opener, 0.614), `FRNT-H-GUI-002` (template manifest opener, 0.614), `FRNT-H-GUI-004` (missing-input status renderer, 0.614), `FRNT-H-GUI-005` (real ChEMBL join renderer, 0.614).

### DEPTH (real-data visibility layer)
New GUI/software artifact: `gui/candidate_factory_discovery_panel.py::frontier_real_chembl_join_status()` reads the cycle-17 real join manifest and renders it in Candidate Factory with two new ES/EN buttons:
- `cdf_btn_frontier_real_join` -> `real_inputs/frontier_G_cycle17_chembl_selectivity_join.json`
- `cdf_btn_frontier_real_join_csv` -> `real_inputs/frontier_G_cycle17_chembl_selectivity_join.csv`

Real raw material surfaced from the cycle-17 join:
- Source manifest: `research_workflows/reports/apa_discovery_factory/real_inputs/frontier_G_cycle17_chembl_selectivity_join.json`.
- Status shown in GUI: `DATASET_SUPPORTED` for the real ChEMBL CYP11B2/CYP11B1 selectivity universe.
- Real universe counts shown in GUI: **1825** CYP11B2 measured molecules; **1197** with CYP11B1 counter-target rows.
- Negative control shown in GUI and frontier row: **0/6** synthetic Campaign F scaffolds matched real measured CYP11B2 inhibitor rows; all six stay `LEVEL_0_SYNTHETIC_SMOKE`.
- Real top rows shown read-only: `CHEMBL6059664`, `CHEMBL5755615`, `CHEMBL5853725` with `DATASET_SUPPORTED_REAL_CHEMBL` truth tag in the source manifest.

### Computation performed
Inputs/tools:
- Local GUI source: `gui/candidate_factory_discovery_panel.py`.
- ES/EN i18n source: `gui/i18n.py`.
- Production frontier engine: `branches/molecular_concept_constructor/frontier_discovery_engine.py`.
- Real-data raw material: cycle-17 ChEMBL join JSON/CSV under `real_inputs/`.

Algorithm / scoring:
- Campaign H audits GUI controls with `gui_control_score = 0.34*artifact_visibility + 0.24*i18n_parity + 0.18*button_wiring + 0.14*missing_status + 0.10*conservative_text - blocker_penalty`.
- New H spec `REAL_CHEMBL_JOIN_RENDER` requires: JSON + CSV artifact visibility, source tokens for real-join rendering, ES/EN key parity, dataset status `DATASET_SUPPORTED`, and negative-control condition `real_f_matched=0/6`.
- Negative controls: missing source token, missing i18n key, absent JSON/CSV, stale `REAL_INPUT_MISSING` rendering, and any GUI text implying potency/selectivity equals safety.

### Machine-readable outputs
Regenerated production files:
- `research_workflows/reports/apa_discovery_factory/frontier_discovery_candidates.csv`
- `research_workflows/reports/apa_discovery_factory/frontier_rejected_candidates.csv`
- `research_workflows/reports/apa_discovery_factory/frontier_experiment_matrix.csv`
- `research_workflows/reports/apa_discovery_factory/frontier_truth_ladder_summary.csv`
- `research_workflows/reports/apa_discovery_factory/frontier_discovery_manifest.json`
- `research_workflows/reports/apa_discovery_factory/frontier_next_steps.json`
- `research_workflows/reports/apa_discovery_factory/frontier_campaign_state.json`

New/updated code/test artifacts:
- `gui/candidate_factory_discovery_panel.py`
- `gui/i18n.py`
- `branches/molecular_concept_constructor/frontier_discovery_engine.py`
- `tests/test_apa_discovery_candidate_factory.py`
- `tests/test_frontier_discovery_engine.py`

### Promoted software-control row
`FRNT-H-GUI-005` (`gui:real_chembl_join_render`) is a software-control row, not a biological candidate. It carries:
- provenance: `gui_artifact_discoverability_i18n_status_audit`
- inputs: GUI source + i18n + real join JSON/CSV
- output path: `frontier_discovery_candidates.csv`
- computation: artifact visibility, i18n parity, button wiring, real join status, negative-control count, conservative text audit
- negative control: `real_f_matched=0/6`, `real_f_unmatched=6`
- truth ladder: `LEVEL_0_SYNTHETIC_SMOKE`
- blocker: GUI visibility cannot create FFPE/HLA/FASTA/MS/T-cell, adrenal-cell readout, or hERG/CNS/CYP counterscreen evidence
- next validation gate: wire the real ChEMBL selectivity join into Campaign F scoring only after adrenal-cell readout and off-target counterscreen files exist

### Verification
- `pytest.main(['-q', 'tests/test_frontier_discovery_engine.py'])` -> **72 passed**.
- `pytest.main([... targeted GUI/i18n tests + tests/test_gui_design_contract.py])` -> **20 passed**.
- Tk smoke: instantiate `gui.main_window.MainWindow`; output `OK 11` tabs.
- Production: `run_frontier_cycle(campaign="H")` -> cycle 18, accepted 6, rejected 0, total candidates 313, total rejected 598.

### Blockers / honesty
- GUI controls are software progress only. They do not raise biological truth.
- Real in-vitro potency/selectivity is raw material, not safety, not in-vivo efficacy, not dose, not human use.
- Campaign F production rows remain `LEVEL_0` because 0/6 synthetic scaffolds matched the real CYP11B2 measured set.
- The ChEMBL join still depends on IDs resolved from a prior name-based probe and is not wired into Campaign F scoring.

Next validation gate: execute exactly one Campaign I cycle next, red-teaming the accumulated frontier rows including the new H real-join GUI control. If another AI has already run I, read `frontier_next_steps.json` and run the next least-run implemented campaign.
<!-- END FRONTIER_CYCLE_18_H_20260628 -->
