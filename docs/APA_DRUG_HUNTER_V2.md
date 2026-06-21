# APA DRUG HUNTER v2 (resumen ejecutivo)

> Caza honesta de farmacos EXISTENTES contra APA/PA. Base curada de hechos publicos clasificada A-E + enriquecimiento online opt-in con cache y taxonomia de errores. NO recomienda consumo, NO da dosis, NO llama cura a nada, no infla score si faltan datos. Hipotesis para revision experta; lab_ready=False.

**run_status:** CURATED_BASELINE — Offline curated knowledge base; online verification not run.

**Conclusion:** Conclusion honesta: NO existe un farmaco existente probado como disease-modifying (que elimine el adenoma) para APA. Lo mas cercano al MECANISMO (inhibidores selectivos de CYP11B2: baxdrostat/lorundrostat) es nuevo/caro y NO accesible en LATAM, y reduce produccion, no masa. Los genericos mecanisticos (macrolido/KCNJ5, Cav1.3/CACNA1D, niclosamida/Wnt) son HIPOTESIS sin prueba en APA. Los MRA (espironolactona/eplerenona) son PARCHE. Veredicto: todavia NO hay candidato listo para wet-lab; hay hipotesis mecanisticas para revision experta.

## Top no-parche (A/B)

| score | name | class | dev | LATAM | CYP11B1 | hERG |
|---:|---|---|---|---|---|---|
| 95 | niclosamide (Wnt/beta-catenin) | A_DISEASE_MODIFYING_PLAUSIBLE | approved_other_indication | MEDIUM_LATAM_FEASIBILITY | NOT_APPLICABLE | PASS |
| 90 | macrolide class (clarithromycin/roxithromycin) | A_DISEASE_MODIFYING_PLAUSIBLE | approved_other_indication | HIGH_LATAM_FEASIBILITY | NOT_APPLICABLE | AMBER |
| 85 | baxdrostat (CIN-107) | A_DISEASE_MODIFYING_PLAUSIBLE | investigational | NOT_LATAM_FEASIBLE_NOW | DESIGNED_SELECTIVE | AMBER |
| 85 | lorundrostat | A_DISEASE_MODIFYING_PLAUSIBLE | investigational | NOT_LATAM_FEASIBLE_NOW | DESIGNED_SELECTIVE | DATA_GAP |
| 65 | dihydropyridine CCB / Cav1.3 (cinnarizine, isradipine) | B_ALDOSTERONE_SUPPRESSION_ONLY | approved_other_indication | HIGH_LATAM_FEASIBILITY | NOT_APPLICABLE | AMBER |
| 50 | HTR4 antagonist (class) | B_ALDOSTERONE_SUPPRESSION_ONLY | mixed | LOW_LATAM_FEASIBILITY | NOT_APPLICABLE | DATA_GAP |
| 0 | osilodrostat (LCI699) | B_ALDOSTERONE_SUPPRESSION_ONLY | approved_other_indication | LOW_LATAM_FEASIBILITY | RED | AMBER |

## Parche / sintomatico (C)

amiloride, eplerenone, spironolactone

## Descartados por toxicidad (D)

abiraterone, metyrapone

## Evidencia insuficiente (E)

T-type Ca blocker (CACNA1H/Cav3.2), metformin (AMPK/mTOR)