# Paquetes PRESENTABLES a laboratorio (reencuadre honesto)

> Señal in silico, hypothesis-generating. NO es evidencia biológica confirmada. No se afirma una solución médica ni un candidato seguro. El objetivo NO es forzar un GREEN, sino dejar 3 preguntas claras y falsables para un experto/lab.

## Resumen para la GUI / portada
- **Candidatos seguros (lab-ready): 0** (de 12 hipótesis generadas; 0 primarios).
- **Hipótesis presentables: SÍ** (3 paquetes abajo).
- **Siguiente evidencia requerida: MS / IHC / 2º dataset APA / Dimensión 5.**

---

## Paquete 1 — MS-inmunopeptidómica (péptido-HLA)
- **Pregunta:** ¿estos péptidos HLA se presentan NATURALMENTE en APA?
- **Salida (primer contacto):** lista corta NO confidencial, sin scores sensibles ni secuencias.
- **Confidencialidad:** la lista a nivel de candidato (secuencias) solo se compartiría bajo NDA o colaboración formal (targeted MS sí requiere secuencias).
- **Estado:** hipótesis **AMBER** hasta LC-MS/MS inmunopeptidómica.
- **Siguiente evidencia:** LC-MS/MS en tejido APA con HLA tipado (feedback Arie Admon). Densidad pMHC baja → solo alta avidez (TCR/biespecífico/CAR), NO molécula pequeña.

## Paquete 2 — Surfaceome / proteína in situ (teranóstico)
- **Pregunta:** ¿existe un blanco de SUPERFICIE APA vs adrenal normal?
- **Salida:** matriz de candidatos A FALSAR (no a confirmar).
- **Estado:** sin blanco con ventana fuerte + ligando + superficie + internalización. HPA API anotó plasma-membrana EXPLÍCITA en 3/12; varios receptores quedan **UNKNOWN** (4/12, no caracterizados — NO implica 'no superficie') y requieren UniProt / HPA manual / IHC. CACNA1D = nuclear membrane y CYP11B2 = mitocondria (otra localización, no superficie).
- **Siguiente evidencia:** Dimensión 5 (proteína in-situ Gómez-Sánchez), IHC, y un 2º dataset APA independiente. Datos: GTEx + UniProt + GSE64957 + HPA (`fetch_hpa`, subcelular + RNA; no IHC completa).

## Paquete 3 — Diagnóstico-primero (localización)
- **Pregunta:** ¿algún blanco permite LOCALIZAR APA sin encender toda la adrenal?
- **Salida:** hipótesis DIAGNÓSTICAS (de localización): MC2R, KCNJ5, HTR4, LHCGR.
- **Alcance:** solo localización/contraste. NO entrega, NO ablación, NO silenciamiento, NO afirmación de intervención clínica.
- **Estado:** MC2R y comparadores como **hipótesis diagnósticas** (imaging AMBER por fondo adrenal alto), NO leads de intervención.
- **Siguiente evidencia:** contraste tumor/fondo real (PET/SPECT), ligando no agonista radio-marcable, revisión experta.

---

## Qué NO hacer
No forzar GREEN. No inventar candidatos. No afirmar una solución médica ni evidencia confirmada. Si no hay evidencia externa, la ruta queda como hipótesis pendiente.
