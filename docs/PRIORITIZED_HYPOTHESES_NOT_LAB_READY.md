# Hipótesis priorizadas — NO lab-ready

> Señal computacional solamente. Este documento NO cambia el scoring, NO convierte AMBER/RED en GREEN y NO declara candidatos seguros. Su función es ordenar hipótesis revisables y falsables para conversación experta.

## Estado ejecutivo

- **Candidatos seguros / lab-ready: 0**.
- **Hipótesis priorizadas: sí**, separadas en 3 grupos.
- **Objetivo:** explicar qué evidencia existe, qué falta, qué tumbaría cada hipótesis y qué evidencia podría rescatarla.
- **Regla dura:** ninguna hipótesis de esta tabla debe presentarse como lista final, salida clínica, producto, intervención confirmada ni recomendación médica.

## Cómo leer esta tabla

| Campo | Significado |
|---|---|
| Hipótesis | Pregunta concreta a revisar, no conclusión. |
| Evidencia actual | Señal computacional o documental ya registrada. |
| Evidencia faltante | Lo mínimo que falta antes de elevar el estado. |
| Qué la tumbaría | Resultado que debe bajar o cerrar la hipótesis. |
| Qué la rescataría | Resultado que permitiría mantenerla como AMBER más fuerte. |
| Riesgo principal | Razón por la que NO es lab-ready. |

---

## 1. MS-testable peptide-HLA hypotheses

**Pregunta de grupo:** ¿algún péptido-HLA priorizado se presenta naturalmente en tejido APA real?

**Estado:** AMBER computacional. Requiere inmunopeptidómica MS con tejido APA y HLA tipado. No debe exponerse lista de secuencias, IC50, scores ni ranking en primer contacto; esos detalles solo bajo NDA o colaboración formal.

| Hipótesis | Evidencia actual | Evidencia faltante | Qué la tumbaría | Qué la rescataría | Riesgo principal |
|---|---|---|---|---|---|
| Péptidos derivados de mutaciones APA recurrentes | Priorización in silico por binding/procesamiento/estructura en el pipeline base. | LC-MS/MS inmunopeptidómica en APA, HLA tipado y revisión experta de espectros. | No detección reproducible de pMHC en muestras APA compatibles; señal indistinguible de ruido. | Detección reproducible del péptido-HLA en APA con control de FDR y HLA compatible. | La unión predicha no demuestra presentación natural. |
| Subconjunto corto para MS dirigido | Existe como paquete presentable no confidencial sin secuencias. | Definir panel bajo NDA; protocolo targeted MS; trazabilidad de muestra. | El panel no detecta señales específicas o depende de una sola muestra no reproducible. | Señal MS consistente en más de una muestra o cohorte compatible. | Densidad pMHC baja; puede exigir enfoques de alta avidez no demostrados. |

**Acción segura:** preparar paquete no confidencial para experto MS: objetivo, criterios, evidencia faltante y condiciones de confidencialidad. No enviar secuencias por correo abierto.

---

## 2. Diagnostic / localization hypotheses

**Pregunta de grupo:** ¿algún blanco ayuda a localizar APA frente a adrenal normal sin asumir acción sobre el tejido?

**Estado:** AMBER de localización. La ruta diagnóstica debe mantenerse separada de delivery, ablation o silencing.

| Hipótesis | Evidencia actual | Evidencia faltante | Qué la tumbaría | Qué la rescataría | Riesgo principal |
|---|---|---|---|---|---|
| MC2R como comparador de localización | Señal computacional con fondo adrenal alto; útil como comparación conceptual, no como lead de acción. | Contraste real tumor/fondo, ligando no agonista radiomarcable, revisión endocrina/adrenal. | Captación alta en adrenal normal o señal no distinguible del fondo. | Contraste tumor/fondo suficiente en evidencia experimental o imagen molecular revisada. | Fondo adrenal alto; riesgo de falsa localización. |
| Receptores subtipo-específicos como GIPR / HTR4 / LHCGR | Señales subtipo/paciente-específicas; algunos tienen anotaciones de membrana o quedan como unknown según fuente. | Evidencia por subtipo APA, proteína in situ y contraste con adrenal normal. | Expresión comparable en adrenal normal o dependencia de subtipo muy estrecho. | Señal consistente en subtipo APA definido y baja señal normal relevante. | No universalidad; posible fondo funcional. |
| Comparadores de imagen existentes o reportados | Sirven como referencia para diseñar preguntas de localización, no como prueba del pipeline. | Revisión de literatura, disponibilidad de ligando, radioquímica y tumor/fondo real. | Bajo contraste, activación no deseada o señal normal dominante. | Evidencia independiente de contraste real y seguridad de uso diagnóstico. | Confundir diagnóstico con acción dirigida. |

**Acción segura:** construir una matriz diagnóstico-primero: blanco, ligando, agonista/no agonista, fondo adrenal, evidencia de contraste y pregunta a experto.

---

## 3. Surfaceome / protein-in-situ hypotheses pending evidence

**Pregunta de grupo:** ¿existe un blanco de superficie con ventana APA vs adrenal normal que sobreviva a proteína in situ?

**Estado:** AMBER/RED según blanco. El objetivo es falsar, no confirmar.

| Hipótesis | Evidencia actual | Evidencia faltante | Qué la tumbaría | Qué la rescataría | Riesgo principal |
|---|---|---|---|---|---|
| ATP1A1 / LHCGR / NCAM1 como superficie explícita HPA | HPA cross-check marca plasma membrane explícita en estos casos. | Ventana APA vs adrenal normal, proteína in situ por zona, ligando útil y revisión de especificidad. | Expresión normal alta, ausencia de ventana APA o señal ubicua. | Ventana clara en APA con proteína in situ y bajo fondo normal relevante. | Superficie no basta; puede ser ubicuo o no selectivo. |
| KCNJ5 / MC2R / HTR4 / CXCR4 como unknown subcelular HPA | HPA API no caracteriza algunos casos; unknown NO implica no superficie. | UniProt/HPA manual, IHC/proteína in situ y confirmación de localización real. | Evidencia manual o proteica muestra localización no accesible o fondo normal alto. | Confirmación independiente de superficie y contraste APA/normal. | Unknown puede inducir sobreinterpretación. |
| CYP11B2 como firma APA pero no superficie | Fuerte relevancia biológica APA, pero localización mitocondrial y riesgo de fondo CYP11B1/cortisol. | Co-blanco de superficie real si se evalúa como idea de entrega indirecta; proteína in situ por zona. | Ausencia de co-blanco selectivo o riesgo contra adrenal normal. | Identificación de co-blanco de superficie altamente selectivo y validación zonal. | Blanco intracelular; no sirve por sí solo como superficie. |
| CACNA1D como señal genética/funcional | Relevancia en APA por mutación/subtipo, pero HPA reporta nuclear membrane en cross-check. | Evidencia de accesibilidad real si se insiste; revisión manual estricta. | Falta de superficie accesible o ausencia de ventana APA/normal. | Evidencia independiente de localización accesible y selectividad. | Canal/estructura compleja; no hay ruta simple de superficie. |

**Acción segura:** no buscar GREEN inmediato. Completar Dimensión 5 con proteína in situ / IHC y segundo dataset APA independiente.

---

## Tabla de prioridad operativa

| Prioridad | Acción | Resultado esperado |
|---|---|---|
| P0 | Mantener “Candidatos seguros / lab-ready: 0”. | Evita sobreventa y protege la credibilidad del proyecto. |
| P1 | Preparar paquete MS no confidencial. | Permite pedir revisión sin revelar secuencias. |
| P1 | Completar matriz diagnóstico-primero. | Separa localización de acción dirigida. |
| P1 | Importar segundo dataset APA independiente. | Intenta tumbar o sostener señales actuales. |
| P1 | Integrar Dimensión 5 si hay dato real. | Reduce el problema de dilución bulk adrenal. |
| P2 | Revisión manual UniProt/HPA/literatura de unknowns. | Evita tratar unknown como no o como yes. |
| P2 | Surfaceome ampliado solo después de P1. | Evita expandir ruido sin evidencia zonal. |

## Frase oficial para GUI / outreach

> CONN-CURE no presenta candidatos lab-ready en el estado actual. Presenta hipótesis priorizadas, auditables y falsables para revisión experta: MS péptido-HLA, localización diagnóstica y surfaceome/proteína in situ pendiente de evidencia.

## Qué NO hacer

- No relajar filtros para fabricar GREEN.
- No mezclar hipótesis diagnósticas con acción dirigida.
- No afirmar seguridad, eficacia, aplicación médica ni confirmación experimental.
- No enviar secuencias, IC50, scores o ranking por correo abierto.
- No tocar `multiagente_conn/` ni scoring para resolver el 0.
