# MOTOR DE SELECTIVIDAD (B2 vs B1)

> Señal in silico. NO diseña fármacos, NO garantiza selectividad, NO valida, NO lab-ready. Prioriza hipótesis por ESTRATEGIA de especificidad + evidencia computacional. Estado máximo: revisión por experto.

Generado: 2026-06-20T13:06:18

## El problema y la salida
CYP11B2 (aldosterona) es ~93% idéntica al VITAL CYP11B1 (cortisol): atacar la enzima arriesga insuficiencia adrenal (Addison). La especificidad NO viene del *vehículo* (radioligando/edición génica) sino de QUÉ blanco se elige. Hay selectividad molecular real (baxdrostat/lorundrostat en ensayos), pero la jugada más fuerte es atacar un blanco que marque SOLO a la célula enferma.

## Estrategias de especificidad
- **separate_surface_marker** — Marcador de superficie separado: atacar otra proteína de la superficie de la célula APA (no la enzima). Si está en APA y no en tejido vital, la similitud B1/B2 deja de importar.
- **mutation_neoantigen** — Neoantígeno de mutación: el péptido mutante (KCNJ5/CACNA1D/ATP1A1...) solo existe en las células del tumor. Máxima especificidad posible, pero BLOQUEADO hasta probar presentación natural por MS.
- **enzyme_paralog_risk** — Enzima con paralog VITAL: si el blanco es/parece una enzima con un paralog esencial muy parecido (CYP11B2 vs CYP11B1), la especificidad debe venir de selectividad molecular (alcanzable: baxdrostat/lorundrostat en ensayos) o conviene cambiar a un marcador separado.
- **intracellular_or_combination** — Intracelular / requiere combinación: sin un único marcador de superficie limpio; la especificidad puede necesitar una COMBINACIÓN de marcadores (lógica AND, tipo CAR-T). Ver rama de especificidad combinatoria.

## Candidatos por estrategia y confianza de especificidad
| Candidato | Estado | Estrategia | Separación APA-normal | Off-target | Riesgo paralog vital | Confianza | Test más barato de especificidad |
|---|---|---|---|---|---|---|---|
| HTR4 | EXPERT-REVIEW-READY | separate_surface_marker | good | low | sin paralog vital cercano conocido (revisar) | MEDIUM | IHC de superficie en APA vs adrenal normal + panel de tejido vital (confirmar que marca solo a la célula enferma). |
| KCNJ5 | AMBER-HYPOTHESIS | mutation_neoantigen | partial | low | sin paralog vital cercano conocido (revisar) | CONDITIONAL | MS de inmunopeptidómica: probar que el péptido mutante se PRESENTA en HLA de APA (antes de cualquier ensayo de células T). |
| AGTR1 | RED | intracellular_or_combination | none | medium | sin paralog vital cercano conocido (revisar) | LOW | NINGUNO — descartado por criterio de muerte. |
| ATP1A1 | RED | mutation_neoantigen | partial | high | sin paralog vital cercano conocido (revisar) | LOW | NINGUNO — descartado por criterio de muerte. |
| CACNA1D | RED | mutation_neoantigen | none | low | sin paralog vital cercano conocido (revisar) | LOW | NINGUNO — descartado por criterio de muerte. |
| CXCR4 | RED | separate_surface_marker | partial | high | sin paralog vital cercano conocido (revisar) | LOW | NINGUNO — descartado por criterio de muerte. |
| CYP11B2 | AMBER-HYPOTHESIS | enzyme_paralog_risk | partial | low | ALTO — paralog vital CYP11B1 (~93% idéntico): síntesis de cortisol (riesgo de Addison si se golpea). | LOW-MED (depende de selectividad molecular vs paralog vital) | IHC/co-tinción APA vs adrenal normal comparando el blanco con su paralog vital (ventana de selectividad antes de gastar en ligando). |
| DLK1 | AMBER-HYPOTHESIS | intracellular_or_combination | partial | medium | sin paralog vital cercano conocido (revisar) | LOW | IHC de superficie en APA vs adrenal normal + panel de tejido vital (confirmar que marca solo a la célula enferma). |
| GIPR | AMBER-HYPOTHESIS | intracellular_or_combination | partial | low | sin paralog vital cercano conocido (revisar) | LOW | IHC de superficie en APA vs adrenal normal + panel de tejido vital (confirmar que marca solo a la célula enferma). |
| LHCGR | AMBER-HYPOTHESIS | separate_surface_marker | partial | low | sin paralog vital cercano conocido (revisar) | LOW | IHC de superficie en APA vs adrenal normal + panel de tejido vital (confirmar que marca solo a la célula enferma). |
| MC2R | EXPERT-REVIEW-READY | separate_surface_marker | partial | low | sin paralog vital cercano conocido (revisar) | LOW | IHC de superficie en APA vs adrenal normal + panel de tejido vital (confirmar que marca solo a la célula enferma). |
| NCAM1 | RED | separate_surface_marker | partial | high | sin paralog vital cercano conocido (revisar) | LOW | NINGUNO — descartado por criterio de muerte. |

## Veredicto (honesto)
- **Mejores apuestas de especificidad (confianza HIGH):** ninguna con confianza HIGH (ningún candidato tiene especificidad APA ALTA + todo limpio).
- **Mejor apuesta realista (marcador de superficie, confianza MEDIA):** HTR4 — empezar por el test más barato de especificidad antes de gastar.
- Neoantígenos: máxima especificidad teórica, pero BLOQUEADOS hasta MS de presentación. Enzimas con paralog vital: solo si hay ventana de selectividad. lab_ready=False en todos.