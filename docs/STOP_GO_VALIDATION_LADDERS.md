# STOP/GO validation ladders

> CONN-CURE is an in-silico, hypothesis-generating framework. These ladders
> define the cheapest external question that can move each route forward, the
> result that stops it, and the allowed adjustment after failure. They do not
> change scores, gates, candidates, or engines.

## Why this exists

Christian asked what happens if the first few candidates fail. The answer is not
"start over" and not "relax filters". Each failure must say *why* it failed, then
the project either tests the next candidate, tightens the gate that failed, or
switches route.

The GUI source of truth is `gui/validation_ladders.py`. This document is the
human-readable version for collaborators.

## Route families

| Route | First external question | STOP condition | Adjustment |
|---|---|---|---|
| Peptide-HLA | Does MS detect the peptide on HLA from typed APA tissue? | MS does not detect it in suitable APA tissue. | Change peptide/HLA or find a matching sample. |
| APA-HLA signature | Is there APA/adrenal MS with typed HLA? | Evidence is only non-adrenal atlas or synthetic data. | Store DATA_GAP and look for an MS collaborator. |
| Theranostic route | Does the target replicate and remain accessible? | Discordant datasets, no surface/protein support, or no contrast. | Demote to reserve; request IHC/protein-in-situ before expensive work. |
| Molecular localization | Can APA be seen above normal-adrenal background? | Whole adrenal or critical tissue would dominate the signal. | Demote or switch modality; do not rely on fold-change alone. |
| Targeted delivery | Is there a surface co-target with internalization? | Intracellular target with no directed vehicle or no internalization. | Reclassify as imaging or search an AND co-target. |
| Functional silencing | Is there selective targeting for the intracellular function? | No co-target, or expected knockdown affects healthy tissue. | Keep conceptual; do not generate actionable payloads. |
| Co-expression expansion | Does a broad hit replicate outside the discovery dataset? | Outlier/FDR weakness or discordant independent datasets. | Use denoised axis, subtype split, or discard; do not lower filters. |
| Adversarial falsifier | Does public evidence refute the candidate? | Independent data, healthy tissue, or biology contradicts it. | Document death cause and tighten the failing gate. |
| Pre-lab triage | Is there a cheap yes/no experiment first? | The next step is expensive without a prior filter. | Split into cheapest-first subquestions. |
| Candidate Factory | Is the local evidence normalized and comparable? | Sources conflict or are missing without an explicit DATA_GAP. | Preserve conflict reason and keep the route as review hypothesis. |
| Safety APA vs adrenal | Does APA separate from ZG/ZF/adrenal normal? | Normal adrenal or critical tissue is high. | Require paired/in-situ data or demote route. |
| Common targets | Is the signal shared across APA sources but not normal adrenal? | Single-dataset signal, no window, or inaccessible target. | Raise replication/accessibility requirements. |
| External review | Is there one falsifiable question for the right expert? | Broad request, closed conclusion, or refuted premise. | Reduce to one question; update the relevant gate. |

## Spanish operator summary

- Si pasa una compuerta, solo gana derecho a la siguiente pregunta.
- Si falla, no se relajan filtros: se documenta la causa, se ajusta la compuerta
  o se pasa al siguiente candidato/ruta.
- Si el bloqueo es evidencia externa, repetir ciclos computacionales no lo
  resuelve.
- El estado maximo antes de evidencia externa sigue siendo hipotesis para
  revision experta.

## GUI

En el mapa de rutas, abre cualquier ruta y usa `STOP/GO` para ver su escalera.
En el Centro de Procesos de la ruta, el boton `STOP/GO ladder` imprime la misma
secuencia dentro de la consola de la ventana.
