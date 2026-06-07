# Matriz de rescate y falsación — CONN-CURE

> Computational signal only — NOT biological validation.
> Esta matriz no busca forzar GREEN; define qué dato rescata o mata cada hipótesis.

## Lectura ejecutiva

- No hay candidato terapéutico seguro.
- No hay candidato lab-ready.
- El siguiente avance depende de datos nuevos y expansión de blancos.
- Cada hipótesis debe sobrevivir falsación, no solo mejorar score.

## Matriz

| Candidato | Estado actual | Qué lo rescata | Qué lo mata | Dato faltante | Prioridad |
|---|---|---|---|---|---|
| MC2R | imaging=AMBER; delivery/silencing/ablation=RED | Proteína MC2R alta en APA, baja o espacialmente separada en ZG/ZF; ligando antagonista o neutro; contraste tumor/adrenal suficiente en otra cohorte. | IHC/proteína alta en zona fasciculata/glomerulosa normal; señal PET/SPECT de adrenal completa; activación funcional por el ligando. | IHC/proteína in situ; segundo dataset APA/ZG/ZF; clase funcional de ligando no agonista. | P1 |
| CACNA1D | RED en todas las modalidades | Subtipo con sobreexpresión proteica específica de APA y bajo tejido normal; dominio extracelular accesible; ligando de imagen neutro con afinidad real. | Expresión proteica similar en adrenal normal o tejidos excitables; falta de dominio extracelular útil; ligando scaffold sin afinidad selectiva. | Proteína in situ; dominio extracelular útil; ligando real; subtipo APA/mutación. | P3 |
| CYP11B2 | firma APA fuerte; surface_target=RED; silencing=RED/AMBER conceptual | Co-blanco de superficie específico de CYP11B2+ APA que permita delivery; datos in situ de fracción CYP11B2+; estrategia reversible de silenciamiento. | Co-blanco ausente; delivery no dirigido a adrenal; riesgo CYP11B1/cortisol; señal similar en zona glomerulosa normal. | Co-blanco de superficie; fracción CYP11B2+; proteína in situ; safety cortisol. | P1 |
| CXCR4 | diagnostic comparator; therapy=RED | Solo como control/comparador; podría rescatarse para diagnóstico si demuestra contraste tumor/fondo superior en APA real. | Alto fondo adrenal en segunda cohorte o bajo contraste lesión/adrenal. | Contraste imagen real; segundo dataset; proteína en APA vs ZG/ZF. | P2 |
| GIPR / HTR4 / LHCGR | subtype-specific; no universal; terapia=RED | Subgrupo APA con alta proteína tumoral y bajo fondo; ligando antagonista/neutro; estratificación por subtipo. | Expresión baja/ausente en APA; expresión alta en adrenal normal; solo ligandos agonistas disponibles. | Subtipo APA; proteína/IHC; ligando funcionalmente seguro; prevalencia. | P2 |
| Peptide-HLA | AMBER hasta inmunopeptidómica MS | Detección directa por LC-MS/MS en APA HLA-tipado; densidad suficiente; baja similitud self y baja presentación wildtype. | No detección en MS no dirigida/dirigida; presentación wildtype/self; densidad demasiado baja. | Inmunopeptidómica APA; HLA typing; targeted/untargeted MS; densidad pMHC. | P1 |
| Nuevo surfaceome / co-blanco AND | NO EXPLORADO suficientemente | Blanco de superficie alto en APA, bajo en ZG/ZF y órganos críticos, con ligando neutro/internalizante. | Ubiquidad, falta de proteína, ligando agonista, falta de internalización o alto fondo adrenal. | Lista amplia de surfaceome; segundo dataset; HPA/UniProt/GTEx; Dimensión 5. | P0 |

## Siguiente acción

1. Ejecutar `python -m branches.theranostics.surfaceome_expansion`.
2. Buscar segundo dataset APA/ZG/ZF para intentar tumbar MC2R/GIPR/HTR4/LHCGR.
3. Preparar Dimensión 5 con IHC/proteína/fracción CYP11B2+.
4. Mantener Peptide-HLA en AMBER hasta MS.
