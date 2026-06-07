# Brief no confidencial conservador - CONN-CURE

Generado: 2026-06-07T17:18:58

> Documento de presentacion y trazabilidad. Es una salida in silico generadora de hipotesis. No cambia gates, no fuerza GREEN y no declara validacion biologica.

## Veredicto ejecutivo

- **0 candidatos terapeuticos seguros.**
- **0 candidatos lab-ready / primarios.**
- **0 candidatos para uso clinico o experimental directo.**
- Existen hipotesis diagnosticas/revisables y comparadores.
- El siguiente paso real es revision experta y evidencia externa.

## Estado computacional

| Metrica | Valor |
|---|---:|
| Generados en cartera teranostica | 12 |
| Documentados en mapa | 23 |
| Excluidos | 8 |
| AMBER en mapa | 0 |
| PRIMARY | 0 |
| Lab-ready | 0 |

## Mejor hipotesis diagnostica/revisable

MC2R - hipotesis diagnostica/revisable; bloqueo principal: Sin bloqueo critico in silico; requiere validacion en tejido APA.

## Por que no hay PRIMARY

La logica exige simultaneamente ventana diferencial, seguridad, evidencia fuerte de ligando, accesibilidad/localizacion y ausencia de bloqueo funcional. Si una de esas piezas falta, la salida debe permanecer AMBER o RED.

## Que evidencia falta

- Revision experta independiente.
- Evidencia tisular/proteica donde corresponda.
- Confirmacion externa antes de promover cualquier hipotesis.
- Para Peptide-HLA: evidencia directa de presentacion natural antes de salir de AMBER.

## Mapa dinamico

| Ruta | Estado | Generados | Documentados | Excluidos | AMBER | Lab-ready | Accion segura |
|---|---|---:|---:|---:|---:|---:|---|
| Peptide-HLA / Neoantigen Route | DATA_AVAILABLE | 8 | 8 | 0 | 0 | 0 | Validacion por experto: inmunopeptidomica MS (empezar no dirigida, luego dirigida) en APA con... |
| APA Immunopeptidome Signature | DATA_AVAILABLE | 3 | 3 | 1 | 0 | 0 | Importar referencias publicas de atlas y, si hay, evidencia anonimizada APA/CYP11B2+; mantener... |
| Universal APA Target Discovery | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revision experta pendiente |
| Low-Cost Molecular Localization | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revision experta pendiente |
| Theranostic Route | DATA_AVAILABLE | 12 | 12 | 8 | 0 | 0 | Computacional hecho. Siguiente paso = experto/laboratorio (LC-MS / internalizacion / tejido AP... |
| Targeted Delivery | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revision experta pendiente |
| Functional Silencing / Neutralization | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revision experta pendiente |
| APA vs Normal Adrenal Safety (transversal) | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revision experta pendiente |
| Experimental Feasibility | NOT_STARTED | 0 | 0 | 0 | 0 | 0 | Revision experta pendiente |


## Cartera resumida

| Gen | Readiness | Imaging | Delivery | Silencing | Ablation | Safety | Bloqueo |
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


## Reporte base de honestidad cientifica

```text
# Reporte honesto — NO HAY CANDIDATO LAB-READY (2026-06-07)

> Computational signal only — NOT biological validation. Hypothesis-generating,
> in silico. GREEN = pasó filtros computacionales actuales; NO es lab-ready ni
> validado. Este documento protege al proyecto: dice la verdad antes que el score.

## Conclusión
- **0 candidatos terapéuticos seguros.**
- **0 candidatos lab-ready / primarios.**
- Hay **hipótesis diagnósticas** (AMBER) y **comparadores**.
- El sistema **descartó falsos positivos relevantes** con datos reales.
- La siguiente barrera es **validación tisular/proteica y experimental**, no más cómputo.

## Lectura por candidato (datos reales GTEx + UniProt + GSE64957 + validador A)
| Gen | imaging | delivery | silencing | ablation | Por qué |
|---|---|---|---|---|---|
| MC2R | AMBER | RED | RED | RED | Receptor ACTH: fondo adrenal alto (toda la glándula) + ligando AGONISTA (activa esteroidogénesis). Solo hipótesis diagnóstica. |
| CACNA1D | RED | RED | RED | RED | Sin ventana vs ZG/ZF (fold −0.15). Canal iónico; ligando scaffold. |
| CYP11B2 | RED | RED | RED | RED | Firma APA fuerte pero MITOCONDRIAL (no superficie) + riesgo CYP11B1/cortisol; silencing necesita co-blanco de superficie (ausente). |
| CXCR4 | RED | RED | RED | RED | Comparador diagnóstico (Pentixafor); alto en adrenal normal. No lead terapéutico. |
| GIPR/HTR4/LHCGR | RED/AMBER | RED | RED | RED | Subtype/patient-specific; agonistas (GIP/LH). No universales. |
| ATP1A1/KCNJ5/DLK1/NCAM1 | RED | RED | RED | RED | Ubicuos / sin ventana / scaffold. |

## Gates aplicados (validador de modalidad A — endurecido)
- Ventana DIFERENCIAL APA vs max(ZG,ZF); contraste <0.5 log2 no es PRIMARY.
- **Fondo absoluto alto → imagen no GREEN** (MC2R).
- **Activación funcional**: ligando agonista → terapia (del...
```

## Archivos usados

- docs/NO_LAB_READY_CANDIDATES_REPORT.md
- branches/theranostics/reports/theranostic_summary.json
- branches/theranostics/reports/theranostic_portfolio.csv
- dynamic_map/dynamic_status.json
