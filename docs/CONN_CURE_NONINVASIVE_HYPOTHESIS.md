# CONN-CURE — Hipótesis no invasiva de identidad mutante (falsable)

> Hipótesis de investigación / preclínica. NO es terapia, NO propone vector, dosis ni uso humano.
> Cada nivel se enuncia con su PREDICCIÓN FALSABLE, su MODO DE FALLO y el EXPERIMENTO de validación.
> Codificada en `branches/molecular_concept_constructor/apa_noninvasive_mutation_inference_engine.py`.

## Enunciado central
La mutación somática del adenoma productor de aldosterona (APA) **no será fácilmente detectable**
por cfDNA convencional en sangre periférica (tumor pequeño, benigno, baja liberación de ADN
tumoral). Pero podría existir una ruta no invasiva de **tres niveles**, con madurez de evidencia
muy distinta y el **riesgo concentrado en el Nivel 2**.

## Nivel 1 — Inferencia funcional (madurez ALTA, riesgo BAJO)
**Claim:** la huella de esteroides híbridos (18-oxocortisol, 18-hydroxycortisol por LC-MS/MS)
infiere **probabilidad** de APA KCNJ5-mutado / unilateralidad. NO confirma la mutación exacta.
- **Predicción falsable:** en una cohorte local genotipada, 18-oxocortisol separa KCNJ5 de
  CACNA1D/ATP con un AUC medible (>0.7 sería útil).
- **Modo de fallo:** solapamiento con subtipos no-KCNJ5; los APA CACNA1D/ATP tienden a hibridos
  BAJOS → un 18-oxocortisol bajo NO descarta APA (sugiere otro subtipo). Productores pequeños = FN.
- **Experimento:** panel LC-MS/MS sérico/urinario vs genotipo conocido (FFPE). Calibrar el corte local.
- **Estado:** `MODERATE/HIGH_PROBABILITY_KCNJ5` (probabilidad, nunca exacto). Publicable, barato, sin PET/AVS.

## Nivel 2 — Detección molecular dirigida (ACTUALIZADO 2026: evidencia temprana; riesgo MEDIO-ALTO)
**Claim:** plasma small EV/exosomas + LNA-ddPCR detecta hotspots KCNJ5 (G151R/L168R) en sangre.
**Estado:** `RESEARCH_ONLY_WITH_EARLY_EVIDENCE` (ya no SPECULATIVE puro).
- **Evidencia temprana (reportada, 2026):** plataforma HGMS-3D chip + LNA-ddPCR; **LOD <=0.05% MAF**,
  **sensibilidad ~64.58%**, **especificidad ~96.88%** en PA. *Métricas REPORTADAS de una sola
  plataforma, no confirmadas de forma independiente.*
- **Predicción falsable:** en pacientes con KCNJ5 confirmado en tejido, sEV+LNA-ddPCR detecta la
  variante en ~65% de casos (tasa de detección a replicar localmente).
- **Modo de fallo (sigue vigente):** sensibilidad ~65% → un **NEGATIVO no descarta** la mutación;
  el desempeño **depende de plataforma / aislamiento de sEV / LOD / cohorte**; carga de ADN en sEV
  variable. No es estándar clínico.
- **Experimento:** validación local de LOD/spike-in + **cohorte pareada plasma-vs-FFPE** con mutación
  conocida → reproducir sens/spec antes de afirmar.
- **Estado de inferencia:** `EXACT_MUTATION_CONFIRMED` posible si sEV-LNA-ddPCR/NGS detecta, pero
  `RESEARCH_ONLY` hasta validación clínica local contra tejido.

## Nivel 3 — Personalización (condicional al Nivel 2)
**Claim:** si la mutación se detecta de forma reproducible, CONN-CURE puede personalizar candidatos
neoantigénicos, AND-gates surfaceome y rutas de delivery. **Detectar la mutación NO habilita terapia
ni vector 100% seguro**; solo habilita la siguiente fase de validación.
- **Predicción falsable:** una mutación confirmada → un panel de neoantígenos predicho (NetMHCpan)
  para el HLA del paciente; PERO la presentación natural sigue siendo el gate (MS-immunopeptidómica).
- **Modo de fallo:** el neoantígeno predicho puede no presentarse naturalmente; el AND-gate de
  superficie puede no separar de órgano normal.
- **Gate de seguridad (6 puntos antes de cualquier concepto de ataque):** confirmación independiente
  de la mutación + localización adrenal/APA + expresión/presentación + seguridad off-target +
  modelo celular + revisión ética/experta. Pedido de vector/dosis → `NOT_DESIGNED_FOR_HUMAN_USE`.

## Lectura estratégica honesta
- **Nivel 1** = ancla publicable de bajo riesgo (empezar aquí).
- **Nivel 2** = ACTUALIZADO: ya hay evidencia temprana (2026, sens~65%/spec~97%, LOD<=0.05% MAF) →
  pasó de "apuesta a ciegas" a "lead reproducible-localmente". Riesgo MEDIO-ALTO (sens ~65% → negativo
  no descarta; depende de plataforma/cohorte). La validación pareada plasma-vs-FFPE es el siguiente paso.
- **Nivel 3** = aguas abajo, condicional, y aún detrás del gate de presentación + 6-gate de seguridad.

Veredicto: hipótesis sólida y falsable. No es cura ni terapia; es un programa de investigación
preclínico con un primer paso barato (Nivel 1) y una apuesta clara y acotada (Nivel 2).
