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

*Fin de la evidencia. Estado: CSVs generados (8/8), tests ejecutados (27+14 passed), RUN_EVIDENCE.md escrito.
Sin commit, sin push.*
