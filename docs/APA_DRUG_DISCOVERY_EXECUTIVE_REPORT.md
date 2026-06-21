# APA DRUG DISCOVERY — reporte ejecutivo

> Pipeline de descubrimiento APA con gates de proteccion de organos. Clasifica A-F. A (disease-modifying) exige evidencia de modificacion del adenoma; baxdrostat-like = B (supresion de aldosterona), NUNCA cura. No recomienda uso, no da dosis, no infla score. Agresivo en busqueda, conservador en conclusiones. lab_ready=False; sin GREEN.

**run_status:** DEGRADED_SAFETY_GATES — Unresolved critical gates: ['KCNH2_hERG', 'CYP11B1', 'drivers>=2_or_1+CYP11B2'].
**scientific_verdict:** NO_DISEASE_MODIFYING_CANDIDATE_FOUND

**Conclusion:** Conclusion conservadora: 0 candidatos A (disease-modifying con evidencia de modificar el adenoma). Los CYP11B2-selectivos (baxdrostat/lorundrostat) son B (supresion de aldosterona), no cura, y NO accesibles en LATAM. Genericos mecanisticos = E. MRA = parche. Veredicto: NO hay candidato disease-modifying; primer experimento racional = H295R/HAC15 con medicion de aldosterona + comparacion CYP11B2/CYP11B1.

**counts_by_class:** {"B_ALDOSTERONE_SUPPRESSION_STRONG": 1, "E_INTERESTING_INSUFFICIENT_EVIDENCE": 8, "F_FAILED_MISSING_SAFETY_GATE": 1, "C_PATCH_SYMPTOMATIC_ONLY": 3, "D_TOXIC_UNSAFE": 5}

## Top supresores de aldosterona (B) / no-parche

| score | name | class | CYP11B1 | hERG | LATAM |
|---:|---|---|---|---|---|
| 90 | baxdrostat (CIN-107) | B_ALDOSTERONE_SUPPRESSION_STRONG | DESIGNED_SELECTIVE | AMBER | NOT_LATAM_FEASIBLE_NOW |

## Descartados por toxicidad (D)

MOCK ATP1A1 ligand, MOCK hERG-toxic compound, abiraterone, metyrapone, osilodrostat (LCI699)

## Primer experimento wet-lab racional

H295R/HAC15: medir aldosterona + CYP11B2 mRNA/proteina, comparar vs CYP11B1/cortisol, viabilidad; relevancia por mutacion si es posible. SIN dosis humana.