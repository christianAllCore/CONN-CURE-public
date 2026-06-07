# Feedback experto — Arie Admon (inmunopeptidómica) — 2026-06-07

> Registro del correo recibido de Arie Admon (experto en inmunopeptidómica por
> MS) en respuesta a la pregunta sobre viabilidad de validar una señal in silico
> péptido-HLA de APA. Documento de contexto para cualquier IA/colaborador.
> NO contiene secuencias, IC50, ni datos confidenciales.

## Qué dijo Arie (resumen fiel)
1. El tema es interesante y posiblemente importante.
2. Analizar el inmunopeptidoma de tumores **no es técnicamente difícil**;
   técnicamente no difiere mucho del análisis de células en cultivo.
3. Se puede **mejorar la sensibilidad con MS dirigida**, pero normalmente es
   mejor **empezar con un análisis no dirigido (untargeted)**.
4. Pregunta clave / blocker: **¿hay acceso a un espectrómetro de masas con un
   buen sistema de cromatografía líquida (LC)?**
5. Advertencia central: **la mayoría de los péptidos HLA predichos NO se detectan
   en los ensayos de la vida real.**

## Lectura para el proyecto
- NO cierra la puerta: confirma que la inmunopeptidómica tumoral es factible.
- SÍ confirma la barrera que ya asumíamos: predicción de binding/procesamiento/
  pMHC/AlphaFold ≠ presentación natural. La validación pasa por MS real.
- Blocker práctico nuevo y concreto: **acceso a LC-MS de buena calidad** +
  tejido APA + HLA tipado.
- Ruta de validación sugerida: **untargeted primero → targeted MS después**.

## Impacto en el motor (implementado)
- Peptide-HLA queda en **AMBER hasta presentación natural demostrada** (ver
  `branches/peptide_hla/presentation_gate.py` y `AI_DECISIONS.md` regla #12).
  - GREEN terapéutico SOLO con MS directa en APA (`immunopeptidomics_observed`).
  - Predictores únicamente → AMBER.
  - Self / wild-type / riesgo adrenal → RED.
- Campos de ruta peptide_hla en el Dynamic Map: `natural_presentation_status`,
  `immunopeptidomics_required`, `targeted_ms_possible`,
  `untargeted_ms_first_recommended`, `hla_typed_apa_required`,
  `tissue_feasibility`, `expert_feedback_arie_registered`.

## Qué es computacional todavía vs qué requiere laboratorio
- Computacional (se puede seguir afinando): priorización de candidatos,
  ventana APA vs ZG/ZF, surfaceome, cross-check IEDB/HLA Ligand Atlas de
  presentación PREVIAMENTE OBSERVADA (no prueba APA, pero baja incertidumbre).
- Requiere laboratorio/colaborador: la presentación natural en APA solo se
  demuestra con **inmunopeptidómica MS (untargeted → targeted)** sobre tejido
  APA con HLA tipado y **LC-MS de buena calidad**.

## Preguntas concretas para experto LC-MS (siguiente contacto)
1. Para un estudio de factibilidad inicial untargeted de inmunopeptidoma APA,
   ¿qué cantidad mínima de tejido tumoral sería razonable?
2. ¿Qué profundidad/sensibilidad típica esperar en untargeted antes de pasar a
   targeted MS para confirmar candidatos específicos?
3. ¿El HLA-tipado del mismo tejido es imprescindible o puede inferirse?
4. ¿Qué controles (adrenal normal / ZG-ZF) recomendaría como comparador?
5. ¿Qué facilidades/colaboradores en LATAM o por envío serían apropiados?

## Reglas de outreach aplicadas
- Tono de incertidumbre, sin prometer cura ni validación.
- Sin secuencias, IC50, scores ni adjuntos de candidatos.
- Arie respondió por canal directo (no es referrer de un tercero) → no se
  nombra a otros expertos.
