# LISTA CORTA UNIFICADA — hipótesis priorizadas (NO lab-ready)

> Documento COMPUTACIONAL, hypothesis-generating, NO clínico, NO validado, para revisión experta solamente. Sin secuencias, IC50, dosis ni protocolos. Ninguna hipótesis es lab-ready (por diseño). El estado máximo es revisión por experto.
> Generado 2026-06-15T17:59:59.

## Tier A — Hipótesis de-riesgadas (semilla)

Pasaron el filtro COMPLETO: co-expresión con el eje CYP11B2 + intento de refutación adversarial + triage de evidencia faltante. `lead_priority` = prioridad para REVISIÓN experta (evidencia a favor × supervivencia a la refutación), **NO** probabilidad de éxito ni lab-readiness.

| Gen | Prioridad | Lead score | Co-expr (eje) | Refutación | Pregunta más barata primero | Revisor |
|---|---|---|---|---|---|---|
| HTR4 | LEAD-FOR-REVIEW | 44.1 | 57.6 | WEAKENED | ¿La proteína es detectable en la SUPERFICIE celular del tejido APA? | Patología / inmunohistoquímica adrenal |
| MC2R | DEFER | 22.1 | 88.4 | LIKELY-FALSE | ¿Hay CONTRASTE de expresión APA vs adrenal normal en la misma muestra? | Patología adrenal con muestras zona-específicas (ZG/ZF vs APA) |
| LHCGR | DEFER | 18.1 | 16.9 | SURVIVES-SCRUTINY | ¿La señal se REPLICA en un 2do dataset APA independiente? | Bioinformática / curador de datasets GEO-APA |
| ATP1A1 | DEFER | 16.5 | 34.1 | LIKELY-FALSE | ¿Hay CONTRASTE de expresión APA vs adrenal normal en la misma muestra? | Patología adrenal con muestras zona-específicas (ZG/ZF vs APA) |
| KCNJ5 | DEFER | 12.2 | 49.0 | LIKELY-FALSE | ¿Hay CONTRASTE de expresión APA vs adrenal normal en la misma muestra? | Patología adrenal con muestras zona-específicas (ZG/ZF vs APA) |
| NCAM1 | DEFER | 9.2 | 7.8 | LIKELY-FALSE | ¿La señal se REPLICA en un 2do dataset APA independiente? | Bioinformática / curador de datasets GEO-APA |
| CXCR4 | DEFER | 8.5 | 40.1 | LIKELY-FALSE | ¿Hay CONTRASTE de expresión APA vs adrenal normal en la misma muestra? | Patología adrenal con muestras zona-específicas (ZG/ZF vs APA) |
| CACNA1D | DEFER | 1.6 | 32.7 | LIKELY-FALSE | ¿La señal se REPLICA en un 2do dataset APA independiente? | Bioinformática / curador de datasets GEO-APA |
| AGTR1 | DEFER | 0.5 | 9.4 | LIKELY-FALSE | ¿La señal se REPLICA en un 2do dataset APA independiente? | Bioinformática / curador de datasets GEO-APA |
| CYP11B2 | DEFER | 0.0 | 0.0 | LIKELY-FALSE | ¿Hay CONTRASTE de expresión APA vs adrenal normal en la misma muestra? | Patología adrenal con muestras zona-específicas (ZG/ZF vs APA) |
| DLK1 | DEFER | 0.0 | 0.0 | LIKELY-FALSE | ¿Hay CONTRASTE de expresión APA vs adrenal normal en la misma muestra? | Patología adrenal con muestras zona-específicas (ZG/ZF vs APA) |
| GIPR | DEFER | 0.0 | 0.0 | LIKELY-FALSE | ¿La señal se REPLICA en un 2do dataset APA independiente? | Bioinformática / curador de datasets GEO-APA |


## Tier B — Hipótesis de descubrimiento genome-wide

**Caveat fuerte:** son **CORRELACIÓN** con el eje de aldosterona-sintasa (CYP11B2) + evidencia pública DISPONIBLE para revisión. **AÚN NO pasan los gates de seguridad** (no hay datos de superficie / off-target para estos genes todavía). NO son presentación demostrada, NO son candidatos de-riesgados. Son nuevas hipótesis fuera de los 12 genes-semilla.

La columna **Replicación indep.** indica en cuántos datasets APA independientes (2º GSE156931 Illumina, 3º GSE60042 Agilent) se confirma la misma dirección. `TRIPLE` = confirmado en ambos + la señal primaria; `discordante` = al menos un dataset va en dirección opuesta (señal frágil). Es ROBUSTEZ computacional contra el ruido, no presentación ni lab-ready.

_Top 30 de 120 (barrido de 20438 genes)._

| Gen | Co-expr (eje) | Replicación indep. | APA vs normal (log2) | Estado hipótesis | Evidencia pública |
|---|---|---|---|---|---|
| CLRN1 | 89.2 | TRIPLE (2/2) | 1.971 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| ABCB4 | 86.6 | TRIPLE (2/2) | 1.602 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| PRKCH | 84.0 | TRIPLE (2/2) | 2.076 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| VPREB3 | 81.7 | TRIPLE (2/2) | 1.686 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| SLC24A3 | 78.2 | TRIPLE (2/2) | 1.183 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| NETO2 | 76.4 | TRIPLE (2/2) | 1.826 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| MCTP2 | 75.9 | TRIPLE (2/2) | 1.25 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| SACS | 75.7 | TRIPLE (2/2) | 1.38 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| TMEM110 | 75.4 | TRIPLE (2/2) | 1.079 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| LRRC39 | 75.0 | TRIPLE (2/2) | 2.364 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| ENO3 | 74.2 | TRIPLE (2/2) | 1.16 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| ABCA5 | 74.1 | TRIPLE (2/2) | 1.473 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| MED12L | 74.0 | TRIPLE (2/2) | 0.975 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| MTMR4 | 73.8 | TRIPLE (2/2) | 1.114 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| PPP4R4 | 72.5 | TRIPLE (2/2) | 1.12 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| VDR | 72.0 | TRIPLE (2/2) | 1.499 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| SEMA3D | 70.6 | TRIPLE (2/2) | 1.403 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| NPTX2 | 70.1 | TRIPLE (2/2) | 1.237 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| GPC4 | 70.0 | TRIPLE (2/2) | 0.861 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| OXCT1 | 69.4 | TRIPLE (2/2) | 0.858 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| ATP2B3 | 69.2 | TRIPLE (2/2) | 0.817 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| CALN1 | 69.2 | TRIPLE (2/2) | 0.595 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| HS6ST3 | 69.1 | TRIPLE (2/2) | 0.963 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| NPY6R | 68.7 | TRIPLE (2/2) | 1.036 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| CTNND2 | 68.6 | TRIPLE (2/2) | 1.114 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| TTC23L | 68.5 | TRIPLE (2/2) | 1.298 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| IFT81 | 68.2 | TRIPLE (2/2) | 0.639 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| ZNF704 | 67.9 | TRIPLE (2/2) | 0.809 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| CACNA1H | 67.8 | TRIPLE (2/2) | 0.673 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |
| RELN | 67.7 | TRIPLE (2/2) | 1.305 | DISCOVERY-CORRELATION | HAS-PARTIAL-EXTERNAL-EVIDENCE |


## Caveat GLOBAL (afecta a todos por igual)

Estas limitaciones son del **dataset entero**, no de un candidato concreto; no cambian el ranking relativo, pero sí el techo de confianza:

- Réplica en un 2do dataset APA independiente.

## Qué NO prueba esta lista

- NO prueba presentación natural (eso requiere MS-inmunopeptidómica).
- NO prueba que el blanco esté en la superficie (requiere IHC).
- La replicación cross-dataset (columna `Replicación indep.`) muestra que la DIRECCIÓN se repite en estudios independientes — eso es robustez, pero NO prueba presentación, superficie ni causalidad.
- NO hay ningún candidato lab-ready. La vía a más confianza es **evidencia externa** (replicación → superficie IHC → MS-inmunopeptidómica), no una bandera de software.
