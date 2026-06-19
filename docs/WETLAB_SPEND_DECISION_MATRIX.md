# WET-LAB SPEND DECISION MATRIX

> Señal in silico. NO cura, NO tratamiento, NO validado, NO lab-ready. GREEN/score = solo computacional. Cada candidato tiene criterio de MUERTE. No gastar en wet-lab sin plan cheapest-first con STOP/GO.

Generado: 2026-06-18T20:06:05

## Datasets activos
- **GSE64957** (primary_model, Affymetrix GPL10739): APA vs ZG/ZF (Conn's) · genes=12 seed (modelo) / matrix completo · CYP11B2 sanity=PASS (model coef +0.91) · active=True
- **GSE156931** (independent_replication, Illumina GPL6883): APA vs AAG (adrenal adyacente) · genes=17544 · CYP11B2 sanity=PASS (up, log2FC 1.41) · active=True
- **GSE60042** (independent_replication, Agilent GPL14550): APA vs AAG (pareado) · genes=22070 · CYP11B2 sanity=PASS (up, log2FC 2.41) · active=True

**Triple-replicacion activa:** True (consistencia confiable solo donde los 3 coinciden).

## Ruta teranostica / superficie (re-ranking del modelo APA)
| Candidato | Ruta | Estado | Replicacion | Superficie | Adrenal-normal | Off-target | Experimento mas barato | Criterio de MUERTE | Riesgo de gasto |
|---|---|---|---|---|---|---|---|---|---|
| HTR4 | teranostico de superficie (candidato) | EXPERT-REVIEW-READY | triple_confirmed | annotated | low | low | IHC de proteina en tejido APA vs adrenal normal (lo MAS barato) ANTES de ligando/PET/anticuerpo. Confirmar superficie + ventana APA>normal. | MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). | **LOW** |
| CYP11B2 | marcador/silencing (intracelular) | AMBER-HYPOTHESIS | triple_confirmed | no | high | low | No es blanco de superficie (intracelular). Solo IHC confirmatoria de marcador APA; NO gastar en ligando/PET/entrega. | MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **MEDIUM** |
| DLK1 | marcador/silencing (intracelular) | AMBER-HYPOTHESIS | confirmed | no | high | medium | No es blanco de superficie (intracelular). Solo IHC confirmatoria de marcador APA; NO gastar en ligando/PET/entrega. | MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **MEDIUM** |
| GIPR | marcador/silencing (intracelular) | AMBER-HYPOTHESIS | not_available | no | low | low | No es blanco de superficie (intracelular). Solo IHC confirmatoria de marcador APA; NO gastar en ligando/PET/entrega. | MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). | **MEDIUM** |
| KCNJ5 | imaging/diagnostico (fondo adrenal alto) | AMBER-HYPOTHESIS | triple_confirmed | unknown | high | low | IHC de proteina en tejido APA vs adrenal normal (lo MAS barato) ANTES de ligando/PET/anticuerpo. Confirmar superficie + ventana APA>normal. | MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **MEDIUM** |
| LHCGR | teranostico de superficie (candidato) | AMBER-HYPOTHESIS | not_available | confirmed | low | low | IHC de proteina en tejido APA vs adrenal normal (lo MAS barato) ANTES de ligando/PET/anticuerpo. Confirmar superficie + ventana APA>normal. | MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). | **MEDIUM** |
| MC2R | imaging/diagnostico (fondo adrenal alto) | EXPERT-REVIEW-READY | triple_confirmed | annotated | high | low | IHC de proteina en tejido APA vs adrenal normal (lo MAS barato) ANTES de ligando/PET/anticuerpo. Confirmar superficie + ventana APA>normal. | MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **MEDIUM** |
| AGTR1 | marcador/silencing (intracelular) | RED | discordant | no | high | medium | NINGUNO — no gastar. Ver criterio de muerte. | YA discordante entre datasets independientes (señal poco fiable). baja en APA vs adrenal normal (no especifico). MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **HIGH** |
| ATP1A1 | imaging/diagnostico (fondo adrenal alto) | RED | confirmed | confirmed | high | high | NINGUNO — no gastar. Ver criterio de muerte. | off-target ALTO en tejido vital (riesgo sistemico). MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **HIGH** |
| CACNA1D | marcador/silencing (intracelular) | RED | discordant | no | high | low | NINGUNO — no gastar. Ver criterio de muerte. | YA discordante entre datasets independientes (señal poco fiable). baja en APA vs adrenal normal (no especifico). MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **HIGH** |
| CXCR4 | imaging/diagnostico (fondo adrenal alto) | RED | triple_confirmed | annotated | high | high | NINGUNO — no gastar. Ver criterio de muerte. | off-target ALTO en tejido vital (riesgo sistemico). MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **HIGH** |
| NCAM1 | imaging/diagnostico (fondo adrenal alto) | RED | not_available | confirmed | high | high | NINGUNO — no gastar. Ver criterio de muerte. | off-target ALTO en tejido vital (riesgo sistemico). MUERE si IHC no muestra proteina en superficie de APA, o si es igual/mayor en adrenal normal (sin ventana). MUERE como terapia si IHC confirma expresion alta en corteza normal. | **HIGH** |

## Ruta Peptido-HLA (neoantigenos de mutaciones driver: FLAMAVDNL/CACNA1D, GVLSGEFLK/CACNA1D, CPEGIILRL/KCNJ5, RWIGAILCF/ATP1A1, ...)
- Estado: **AMBER** (presentacion natural NO probada).
- REGLA DE GASTO: **NO gastar en ensayos de celulas T (ELISpot/tetrameros) todavia.** Primero probar PRESENTACION NATURAL.
- Cheapest-first: (1) buscar inmunopeptidomica MS publica de APA; (2) tipado HLA del tejido + MS dirigida del peptido. Solo si el peptido se DETECTA por MS -> recien ahi ELISpot de IFN-gamma (neoantigeno vs wild-type, control de reactividad cruzada).
- Riesgo si se gasta antes: **ALTO** — la mayoria de peptidos predichos no se presentan; pagar T-cell sin MS es plata probablemente perdida.
- Criterio de muerte: si MS no detecta el peptido en HLA de APA, o si difiere del wild-type en <2 residuos en posiciones de contacto TCR (riesgo autoinmune).

## Veredicto de gasto (honesto)
- **Vale el experimento MAS BARATO (IHC) primero:** HTR4.
- **Muertos (no gastar):** AGTR1, ATP1A1, CACNA1D, CXCR4, NCAM1.
- **Ningun candidato merece un piloto pagado caro todavia.** El paso barato (IHC en tejido APA vs adrenal normal) decide GO/STOP antes de cualquier ligando/PET/T-cell. lab_ready=False en todos.