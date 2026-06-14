# Brief no confidencial conservador - CONN-CURE

Generado: 2026-06-13T20:40:45

> Documento de presentación y trazabilidad. Es una salida in silico generadora de hipótesis. No cambia gates, no fuerza GREEN y no declara validación biológica.

## Veredicto ejecutivo

- **0 candidatos terapéuticos seguros.**
- **0 candidatos lab-ready / primarios.**
- **0 candidatos para uso clínico o experimental directo.**
- Existen hipótesis diagnósticas/revisables y comparadores.
- El siguiente paso real es revisión experta y evidencia externa.

## Estado computacional

| Métrica | Valor |
|---|---:|
| Generados en cartera teranóstica | 12 |
| Documentados en mapa | 111 |
| Excluidos | 8 |
| AMBER por modalidad | 4 |
| PRIMARY | 0 |
| Lab-ready | 0 |

## Mejor hipótesis diagnóstica/revisable

MC2R — hipótesis diagnóstica/revisable; bloqueo principal: Sin bloqueo critico in silico; requiere validacion en tejido APA.

## Por qué no hay PRIMARY

La lógica exige simultáneamente ventana diferencial, seguridad, evidencia fuerte de ligando, accesibilidad/localización y ausencia de bloqueo funcional. Si una de esas piezas falta, la salida debe permanecer AMBER o RED.

## Qué evidencia falta

- Revisión experta independiente.
- Evidencia tisular/proteica donde corresponda.
- Confirmación externa antes de promover cualquier hipótesis.
- Para Peptide-HLA: evidencia directa de presentación natural antes de salir de AMBER.

## Conteo AMBER por modalidad

| Modalidad | AMBER |
|---|---:|
| Candidatos con al menos una modalidad AMBER | 4 |
| Imaging | 4 |
| Delivery | 0 |
| Silencing | 2 |
| Ablation | 0 |

> Conteo visual usando imaging_status, delivery_status, silencing_status y ablation_status. No modifica gates ni scoring.

## Mapa dinámico

| Ruta | Estado | Generados | Documentados | Excluidos | AMBER | Lab-ready | Acción segura |
|---|---|---:|---:|---:|---:|---:|---|
| Candidate Factory v1 | DATA_AVAILABLE | 53 | 53 | 20 | 33 | 0 | Add broader APA/ZG/ZF and surfaceome CSVs into branches/candidate factory/data/ or run the ups... |
| Peptide-HLA / Neoantigen Route | DATA_AVAILABLE | 8 | 8 | 0 | 0 | 0 | Validacion por experto: inmunopeptidomica MS en APA con HLA tipado. No es paso computacional;... |
| APA Immunopeptidome Signature | DATA_AVAILABLE | 3 | 3 | 1 | 0 | 0 | Importar referencias publicas de atlas y, si hay, evidencia anonimizada APA/CYP11B2+; mantener... |
| Universal APA Target Discovery | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revisión experta pendiente |
| Low-Cost Molecular Localization | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revisión experta pendiente |
| Theranostic Route | DATA_AVAILABLE | 12 | 12 | 8 | 0 | 0 | Computacional hecho. Siguiente paso = experto/laboratorio (LC-MS / internalizacion / tejido AP... |
| Targeted Delivery | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revisión experta pendiente |
| Functional Silencing / Neutralization | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revisión experta pendiente |
| APA vs Normal Adrenal Safety (transversal) | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revisión experta pendiente |
| Experimental Feasibility | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revisión experta pendiente |
| Co-expression Hypothesis Agent | DATA_AVAILABLE | 11 | 11 | 1 | 0 | 0 | Usar las hipótesis ligadas al eje para priorizar revisión experta. NO declarar validado: corre... |
| Adversarial Falsifier Agent | DATA_AVAILABLE | 12 | 12 | 10 | 0 | 0 | Enfocar evidencia externa en las hipótesis que SOBREVIVEN; descartar primero las refutadas. So... |
| Wet-lab Readiness Agent | DATA_AVAILABLE | 12 | 12 | 11 | 0 | 0 | Llevar al experto la 'pregunta más barata primero' del lead (mayor lead priority score); NO de... |


## Cartera resumida

| Gen | Score | Imaging | Delivery | Silencing | Ablation | Safety | Bloqueo |
|---|---:|---|---|---|---|---|---|
| MC2R | 74.8 | AMBER | RED | RED | RED | GREEN | Sin bloqueo critico in silico; requiere validacion en tejido APA. |
| CACNA1D | 74.8 | RED | RED | RED | RED | GREEN | Sin contraste: igual/mayor en adrenal normal (log2 -0.15). |
| GIPR | 59.9 | RED | RED | RED | RED | GREEN | Sin contraste: igual/mayor en adrenal normal (log2 -0.11). |
| AGTR1 | 54.8 | RED | RED | RED | RED | RED | Sin contraste: igual/mayor en adrenal normal (log2 -0.67). |
| KCNJ5 | 54.2 | AMBER | RED | AMBER | RED | GREEN | Contraste APA vs adrenal normal modesto (log2 +0.33): ventana incierta. |
| CXCR4 | 49.8 | RED | RED | RED | RED | RED | Expresión alta en órgano vital (corazón/riñón/hígado/SNC). |
| HTR4 | 47.5 | AMBER | RED | AMBER | RED | GREEN | Contraste APA vs adrenal normal modesto (log2 +0.15): ventana incierta. |
| LHCGR | 47.5 | AMBER | RED | RED | RED | GREEN | Contraste APA vs adrenal normal modesto (log2 +0.12): ventana incierta. |
| CYP11B2 | 47.0 | RED | RED | RED | RED | RED | Relacionado a CYP11B1/cortisol: riesgo endocrino grave. |
| DLK1 | 46.6 | RED | RED | RED | RED | RED | Expresión media en órgano vital (modo estricto). |
| NCAM1 | 46.6 | RED | RED | RED | RED | RED | Sin contraste: igual/mayor en adrenal normal (log2 -0.61). |
| ATP1A1 | 37.4 | RED | RED | RED | RED | RED | Expresión alta en órgano vital (corazón/riñón/hígado/SNC). |


## Archivos usados

- docs/NO_LAB_READY_CANDIDATES_REPORT.md
- branches/theranostics/reports/theranostic_summary.json
- branches/theranostics/reports/theranostic_portfolio.csv
- dynamic_map/dynamic_status.json
