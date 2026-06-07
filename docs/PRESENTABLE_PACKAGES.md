# Paquetes PRESENTABLES a laboratorio (reencuadre honesto)

> Señal in silico, hypothesis-generating. NO es validación biológica. No se afirma cura, tratamiento ni candidato seguro. El objetivo NO es forzar un GREEN, sino dejar 3 preguntas claras y falsables para un experto/lab.

## Resumen para la GUI / portada
- **Candidatos seguros (lab-ready): 0** (de 12 hipótesis generadas; 0 primarios).
- **Hipótesis presentables: SÍ** (3 paquetes abajo).
- **Siguiente evidencia requerida: MS / IHC / 2º dataset APA / Dimensión 5.**

---

## Paquete 1 — MS-inmunopeptidómica (péptido-HLA)
- **Pregunta:** ¿estos péptidos HLA se presentan NATURALMENTE en APA?
- **Salida:** lista corta NO confidencial (sin scores sensibles ni secuencias).
- **Estado:** hipótesis **AMBER** hasta LC-MS/MS inmunopeptidómica.
- **Siguiente evidencia:** LC-MS/MS en tejido APA con HLA tipado (feedback Arie Admon). Densidad pMHC baja → solo alta avidez (TCR/biespecífico/CAR), NO molécula pequeña.

## Paquete 2 — Surfaceome / proteína in situ (teranóstico)
- **Pregunta:** ¿existe un blanco de SUPERFICIE APA vs adrenal normal?
- **Salida:** matriz de candidatos A FALSAR (no a confirmar).
- **Estado:** sin blanco con ventana fuerte + ligando + superficie + internalización. Cross-check proteico HPA: pocos confirmados en plasma-membrana (CACNA1D = nuclear membrane; CYP11B2 = mitocondria).
- **Siguiente evidencia:** Dimensión 5 (proteína in-situ Gómez-Sánchez), IHC, y un 2º dataset APA independiente. Datos: GTEx + UniProt + GSE64957 + HPA (`fetch_hpa`).

## Paquete 3 — Diagnóstico-primero (localización)
- **Pregunta:** ¿algún blanco permite LOCALIZAR APA sin encender toda la adrenal?
- **Salida:** hipótesis DIAGNÓSTICAS (no terapéuticas): MC2R, KCNJ5, HTR4, LHCGR.
- **Estado:** MC2R y comparadores como **hipótesis diagnósticas** (imaging AMBER por fondo adrenal alto), NO leads terapéuticos.
- **Siguiente evidencia:** contraste tumor/fondo real (PET/SPECT), ligando no agonista radio-marcable, revisión experta.

---

## Qué NO hacer
No forzar GREEN. No inventar candidatos. No afirmar cura, tratamiento ni validación. Si no hay evidencia externa, la ruta queda como hipótesis pendiente.
