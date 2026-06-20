# AI_DECISIONS.md — Reglas operativas cristalizadas del proyecto

> Decisiones técnicas y de política que ya están tomadas. NO re-debatir
> con el usuario a menos que las cambie explícitamente. Si añades una
> regla nueva, ponla AL FINAL con fecha + razón.

---

## 1. NO TOCAR `multiagente_conn/`

**Regla**: El pipeline core en `multiagente_conn/` está **read-only**
para cualquier IA. Solo se puede agregar funcionalidad NUEVA opt-in
mediante variables de entorno (ej. `CONN_CURE_EXPANDED_SET=1`).

**Por qué**: el usuario ya pasó por un incidente donde modificaciones
"de mejora" rompieron comportamiento productivo. Su frase exacta:
*"no haras webadas cuidado dañas lo que esta hecho"*.

**Cómo aplicar**:
- ✅ Agregar archivos NUEVOS en `multiagente_conn/` (ej. wrappers)
- ✅ Modificar archivos solo si la nueva ruta es opt-in y default no cambia
- ❌ NO editar lógica core, agentes, scoring, ranking
- ❌ NO cambiar formatos de output esperados

---

## 2. Anchor optimization es SOLO comparativo

**Regla**: Las variantes anchor-enhanced (modificación de P2/PΩ para
maximizar binding teórico) son herramienta interna comparativa. NUNCA
reemplazan al péptido nativo en el ranking principal ni en outreach.

**Por qué**: El propósito biológico de inmunopeptidómica es detectar
lo que el tumor PRESENTA NATURALMENTE. Si optimizas el anchor, el
péptido resultante ya no es lo que el proteasoma del tumor produce.
Un experto te respondería: "eso ya no es lo que el tumor presenta".

**Cómo aplicar**:
- ✅ Mantener nativos como ranking primario (cocktail final)
- ✅ Variantes anchor-enhanced van en columna comparativa marcada
  "ANCHOR-ENHANCED (research tool, NOT presentation candidate)"
- ❌ NUNCA enviar variantes anchor-enhanced a expertos en outreach
- ❌ NUNCA poner variantes en el composite score principal

**Referencia**: `memory/feedback_anchor_optimization.md` (2026-06-03).

---

## 3. Outreach científico — solo nombrar al referrer directo

**Regla**: En cualquier email a un PI externo, solo se menciona por
nombre al PI que hizo el **referral directo**. Otros expertos
consultados se citan de forma anónima.

**Por qué**: Mencionar nombres de gente que no te conectó directamente
puede percibirse como name-dropping o como armar autoridad por afuera.
El usuario explicitó esta preocupación (2026-06-03) al recibir review
GPT sobre el email a Gomez-Sanchez donde aparecía "Prof. Anthony Purcell".

**Cómo aplicar**:
- ✅ Mencionar por nombre al referrer directo (Grim → Gomez-Sanchez OK)
- ✅ Mencionar al destinatario (obvio)
- ❌ NO mencionar a otros expertos que respondieron por canales
  independientes
- ✅ Usar: *"A specialist in [area] who reviewed the high-level
  question suggested..."* en EN
- ✅ Usar: *"Un especialista en [área] que revisó la pregunta a
  alto nivel sugirió..."* en ES

**Referencia**: `memory/feedback_outreach_referrals.md` (2026-06-03).

---

## 4. Tono email: incertidumbre, no interrogatorio

**Regla**: En cold-emails científicos, los bloques de preguntas a
expertos se redactan como **declaraciones de incertidumbre que
invitan**, no como preguntas directas que exigen.

**Por qué**: Las versiones con "Whether X? Whether Y?" se sienten como
interrogatorio aunque tengan opt-out. Cambiar a primera persona
("I am uncertain whether...", "I have not yet found...") reduce
sensación de demanda sin perder información.

**Cómo aplicar**:
- ✅ Apertura: *"On the [area] side, there are several points where I
  am still uncertain..."*
- ✅ Cada bullet: inicia con *"I am uncertain whether..."*,
  *"I do not have a clear sense of..."*, *"I have not yet found..."*,
  *"I do not know whether..."*
- ❌ NO usar: *"Whether X is..."*, *"Could you tell me..."*,
  *"Please advise..."*, *"What is your view on..."*
- ✅ Cierre: *"Any thoughts on any of these, even a brief directional
  comment, would substantially help..."*

**Referencia**: `memory/feedback_email_tone_uncertainty.md` (2026-06-03).

---

## 5. Risk Calibration framing: "fallar menos tontamente"

**Regla**: El módulo Risk Calibration de CONN-CURE **no promete
candidatos garantizados**. Nombre interno correcto: *"Wet-lab
feasibility risk calibration"*. Rol: filtrar biológicamente para no
gastar oportunidades experimentales en el modelo equivocado.

**Por qué**: Christian tiende a buscar "certeza pre-experimental"
porque cada oportunidad de wet-lab es costosa. Pero esa certeza no
existe en este campo. Frase mantra (de GPT, adoptada por usuario):
*"No se puede garantizar que no falle en wet-lab. Pero sí se puede
hacer que falle menos tontamente."*

**Cómo aplicar**:
- ✅ Composite score = **probabilidad informada** (0-100), no certeza
- ✅ Comunicar objetivo: bajar tasa de fracaso del ~90% típico al
  ~30-50% (NO a 0%)
- ❌ NO prometer al usuario "este candidato no falla" jamás
- ❌ NO usar "certeza", "garantizado", "validado"

**Referencia**: `memory/project_risk_calibration_framing.md` (2026-06-03).

---

## 6. Presentation vs Immunogenicity son rutas separadas

**Regla**: La validación experimental NO es una sola cosa. Son DOS
rutas que deben puntuarse y comunicarse por separado:

- **Ruta A — Presentation feasibility** (immunopeptidomics):
  Dim 1 (IEDB) + Dim 2 (stability) → 0-50
- **Ruta B — Immunogenicity feasibility** (PBMC/TIL):
  Dim 3 (Calis) + Dim 4 (anchor position) → 0-50

**Por qué**: Un péptido puede tener buen Presentation pero mala
Immunogenicity (y viceversa). Para comunicación con expertos y para
diseño experimental, hay que reportar AMBOS scores por separado.
Ruta secuencial: primero Presentation (más barata), después
Immunogenicity (más cara).

**Cómo aplicar**:
- ✅ `composite_scorer.py` produce `presentation_score_50`,
  `immunogenicity_score_50`, `composite_wetlab_score`
- ✅ GUI Risk Calibration muestra las 3 columnas
- ✅ A Purcell/Walz (immunopept): hablar de Presentation
- ✅ A futuros TCR/PBMC experts: hablar de Immunogenicity
- ❌ NO eliminar el composite total; agregar como sub-scores

**Referencia**: `memory/project_presentation_vs_immunogenicity.md` (2026-06-03).

---

## 7. Respuesta a experto adrenal escéptico

**Regla**: Cuando un experto adrenal/APA (NO immunopept) responde con
escepticismo técnico honesto, NO es rechazo. Es **calibración de
expectativas**. Responder corto + agradecido + reconocer + cerrar.

**Por qué**: Caso real con Gomez-Sanchez 2026-06-04: dijo que no hay
datos publicados de procesamiento antigénico de APA, que una sola
mutación es señal débil, y que la validación experimental es difícil
por heterogeneidad celular. Es VERDAD y es exactamente lo que el
proyecto busca explorar. Discutirle cerraría puertas futuras.

**Cómo aplicar** (4-6 párrafos máximo):
- ✅ Agradecer: *"Thank you for your honest and direct reply"*
- ✅ Reconocer cada punto: *"You are right that..."*
- ✅ Reafirmar framing: *"the project remains explicitly
  hypothesis-generating"*
- ✅ Cerrar: *"thank you for your kindness in being direct"*
- ❌ NO mandar adjuntos (NI STRUCTURAL_ANNEX, NI candidate-level table)
- ❌ NO mencionar AlphaFold, IEDB cross-check, scoring composite
- ❌ NO insistir, NO pedir otra revisión
- ❌ NO mencionar al referrer (Grim) — puede ser incómodo

**Implicación más amplia**: el outreach próximo debe enfocarse en
**MS-immunopept experts** (Purcell, Walz, Stevanovic, Rammensee,
Caron, Admon) y NO en adrenal-only experts. Los adrenal experts
pueden ayudar DESPUÉS de que un immunopept experiment demuestre
presentación natural — no antes.

**Referencia**: `memory/feedback_expert_response_calibration.md` (2026-06-04).

---

## 8. Adjuntos en outreach: SOLO genéricos en primer contacto

**Regla**:
- Primer contacto a cold experto → solo `_GENERIC_ATTACHMENTS/BRIEF_*.pdf`
  y `ABSTRACT_*.pdf` (2 archivos máximo)
- `STRUCTURAL_ANNEX.pdf` → reserva para 2ª interacción si piden detalle
- Candidate-level table (con secuencias, IC50, scores) → SOLO bajo
  NDA o canal confidencial formal

**Por qué**: Mandar mucho en primer contacto se ve como dossier
abrumador. Mandar secuencias en correo abierto rompe IP protection.

**Cómo aplicar**:
- ✅ Verificar antes de enviar: ¿adjuntos son genéricos?
- ❌ NO usar `PURCELL/ONE_PAGE.pdf` con otros expertos (dice "Prof.
  Purcell's guidance" en el subtítulo, sería raro)
- ❌ NO mandar ZIP, ni capturas de Atlas, ni screenshots con secuencias

---

## 9. Comunicación interna del proyecto

**Palabras prohibidas en cualquier comunicación externa**:
- "vaccine" / "vacuna"
- "cure" / "cura"
- "treatment" / "tratamiento"
- "validated" / "validado"
- "proven" / "probado"
- "therapeutic concept" hasta que haya datos wet-lab reales

**Palabras OK** (calibradas):
- "hypothesis-generating in silico framework"
- "subtype-stratified signal"
- "CACNA1D-related lead context"
- "immunopeptidomics feasibility review"
- "concise non-confidential brief"

---

## 10. Stamping de archivos críticos

**Regla**: Cualquier archivo crítico nuevo (CIF, PDF, MD, CSV de scoring)
debe quedar listed en `IP_REGISTROS/_TOOLS/ots_manager/ots_config.json`
para que el Notario lo estampe automáticamente.

**Workflow**:
1. Crear el archivo
2. Agregar pattern a `watched_patterns` en `ots_config.json`
3. Stamping: doble-click `ABRIR_OTS_MANAGER.bat` → opción 1
4. 3-24h después: opción 2 (upgrade blockchain)
5. NUNCA borrar los `.ots` resultantes

**Excepción**: archivos efímeros (logs, caches, temporales) NO se
estampan — solo los que tienen valor como prueba de fecha.

---

## 11. Rama Teranóstica: diagnóstico-primero, offline, sin payloads accionables

**Regla**: La rama `branches/theranostics/` (construida 2026-06-06 por Claude)
es **hypothesis-generating in silico**, **offline/metadata-only** y con enfoque
**diagnóstico-primero** (localización por imagen antes que terapia).

**Por qué**: (1) El feedback experto y el riesgo-framing del proyecto indican que
empezar por imagen/localización es lo más realista y seguro; la terapia
("misil"/silenciamiento) exige una ventana de seguridad mucho más estricta.
(2) El blanco seguro (alto en APA, bajo en adrenal normal y órganos vitales) es
lo MÁS difícil, no lo más fácil — por eso pasa por gates duros.

**Cómo aplicar**:
- ✅ Flujo correcto: descubrir blanco de superficie APA-enriquecido → surfaceome
  → safety (ventana adrenal normal, CYP11B1/cortisol, órganos vitales) → ligando
  → modalidad (imagen/entrega/silenciamiento) → score → cartera experta.
- ✅ NO "generar primero un receptor": se DESCUBRE qué receptor/marcador está
  enriquecido naturalmente en APA/CYP11B2+ y se verifica contra tejido sano.
- ✅ Composite diagnóstico-primero (pesos en `scorer.COMPOSITE_WEIGHTS`):
  seguridad + selectividad + localización pesan más; `cure_potential` se reporta
  pero pesa poco. Para cambiar a nanobody-first/terapia-primero: ajustar
  `COMPOSITE_WEIGHTS` y `REVERSIBILITY_BY_MODALITY`, no reescribir la rama.
- ✅ Datos reales son opt-in (HPA/GTEx/UniProt/BindingDB/ChEMBL + AlphaFold3/
  Boltz); ver `branches/theranostics/data_sources.py`. API keys SIEMPRE en `.env`.
- ❌ NUNCA generar dosis, síntesis, radioligandos accionables ni protocolos.
- ❌ NO tocar `multiagente_conn/`: la rama es additiva y se cablea al mapa vía
  `dynamic_map/status_builder.py::_augment_theranostics` (read-only del summary).

**Referencia**: sesión 2026-06-06 (Claude, CLAUDE_SOLO). Patrón espejo de
`branches/immunopeptidomics_atlas/`.

---

## 12. Peptide-HLA: AMBER hasta presentación natural (feedback Arie)

**Regla**: Ningún candidato péptido-HLA puede ser **GREEN terapéutico** sin
evidencia DIRECTA de presentación natural (inmunopeptidómica MS en APA con HLA
tipado). Predictores (NetMHCpan, MHCflurry, BLAST, NetCHOP/TAP, pMHC, AlphaFold)
= solo soporte → **AMBER**. Similitud self alta / presentación wild-type probable
/ riesgo adrenal → **RED**.

**Por qué**: Arie Admon (inmunopeptidómica, 2026-06-07) confirmó que la mayoría
de péptidos HLA predichos NO se detectan en ensayos reales; la presentación
natural solo se demuestra con MS (untargeted → targeted) y requiere LC-MS de
buena calidad + tejido APA.

**Cómo aplicar**:
- ✅ `branches/peptide_hla/presentation_gate.py` (`classify_presentation`,
  `route_presentation_fields`) — additivo, NO toca pipeline core ni composite_scorer.
- ✅ Ruta peptide_hla del Dynamic Map anotada con `natural_presentation_status`
  y campos MS (ver gate). GREEN solo con `immunopeptidomics_observed`.
- ✅ Coherente con regla #6 (Presentation vs Immunogenicity separadas).
- ❌ NO declarar péptidos "therapeutic-ready" por score de predictores.

**Referencia**: `docs/expert_feedback_arie_immunopeptidomics.md` (2026-06-07).

---

## 13. Validador de modalidad duro + Dimensión 5 (proteína in-situ)

**Regla** (auditoría comité 2026-06-07, A+B):

A) **Validador de modalidad** en `scorer.modality_statuses`:
- Imagen NO GREEN si el fondo adrenal ABSOLUTO es alto (toda la glándula se
  enciende; caso MC2R = receptor ACTH). Usa `normal_adrenal_level_effective`.
- Imagen/delivery/ablación NO viables si `target_density` es baja (radioligando
  de baja masa necesita alta densidad de copias/célula).
- Silenciamiento de un blanco INTRACELULAR requiere `surface_cotarget` (ancla de
  superficie para dirigir el LNP/siRNA); sin él → RED (si no, va al hígado).
- Peptido-HLA: densidad pMHC ~100-1000 copias/cél → `presentation_gate` marca
  `modality_constraint = high_avidity_only` (TCR/biespecífico/CAR-T), NO
  teranóstica de molécula pequeña.

B) **Dimensión 5** (`dimension5_adrenal.py`): proteína in-situ por zona
(Gomez-Sanchez) rompe la dilución del RNA bulk. Si `in_situ_available`, el motor
usa `glomerulosa_protein` como fondo adrenal real (`normal_adrenal_source =
in_situ_protein`) en vez del bulk. Esquema/plantilla/importador listos; espera
datos reales. Plantilla: `python -m branches.theranostics.dimension5_adrenal --template`.

**Por qué**: el comité (Nobel/patólogos/BioNTech) demostró que el sistema podía
coronar falsos ganadores (MC2R) por dilución bulk y por ignorar densidad
molecular / vía de entrega. Estas reglas alinean el motor con la realidad
radioquímica/anatómica.

**Cómo aplicar**: columnas opcionales en `TARGET_COLUMNS` (surface_cotarget,
target_density, glomerulosa_protein, cyp11b2_pos_fraction, in_situ_available).
Sin datos → comportamiento conservador (sin penalizar de más). NO toca
`multiagente_conn/` ni el composite_scorer.

**Referencia**: sesión 2026-06-07 (Claude, CLAUDE_SOLO); `docs/theranostics_audit_summary.md`.

---

## 14. Ramas-agente de hipótesis: Expandir → Refutar → Triage (nunca lab-ready)

**Regla** (sesión 2026-06-11, Claude CLAUDE_SOLO): el descubrimiento de hipótesis
se organiza como un trío de ramas-agente ADITIVAS, en pipeline:

1. `branches/coexpression_hypothesis/` — **Expandir**: co-expresión con el eje de
   enfermedad (CYP11B2) sobre datos reales (GSE64957). Genera hipótesis nuevas por
   guilt-by-association. Es **correlación, no causalidad ni presentación**.
2. `branches/adversarial_falsifier/` — **Refutar** (red-team): intenta matar cada
   hipótesis con pruebas de falsación. "SURVIVES-SCRUTINY" ≠ validado. **Reusa** las
   señales por-gen de `apa_predictive_model.validate` (NO duplica ciencia).
3. `branches/wetlab_readiness/` — **Triage**: qué evidencia externa falta + la
   "pregunta más barata primero" (PREGUNTA, no protocolo). Veredicto máximo
   `NEEDS-EXTERNAL-EVIDENCE`; **nunca** `READY`.

**Por qué**: encarna la regla #5 ("fallar menos tontamente"). Tres caminos
independientes convergen en la misma conclusión honesta: el primer paso para que un
wet-lab no se caiga es un **2do dataset APA independiente**, luego superficie/
contraste, y MS-inmunopeptidómica al final. El bloqueo es evidencia EXTERNA, no más
cómputo.

**Cómo aplicar**:
- ✅ Aditivo: cada rama tiene `report.build_branch_status()` cacheado, ruta en
  `conn_cure_route_registry.json`, hook defensivo en `status_builder._augment_branch`
  y rol en `research_roles/roles.py` (pestaña Roles).
- ✅ Reusar señales existentes (model APA, real_targets, HPA, cross_dataset). NO
  recalcular ciencia ni cambiar gates.
- ✅ Todo estado tope = EXPERT-REVIEW-READY / NEEDS-EXTERNAL-EVIDENCE. `lab_ready`
  siempre `False`.
- ❌ NO declarar lab-ready/validado por un score positivo de cualquiera de los 3.
- ❌ NO emitir protocolos/dosis/síntesis en el agente de readiness: sólo la pregunta.

**Referencia**: `docs/WETLAB_READINESS_GAP_ANALYSIS.md`; `tests/test_hypothesis_agents.py`.

---

## 15. Apertura del proyecto — ciencia abierta sin patente (2026-06-16)

**Regla**: El usuario decidió el **2026-06-16** **abrir CONN-CURE** como contribución
de ciencia abierta / publicación defensiva, **renunciando a la patente**. A partir de
esta fecha, las secuencias peptídicas, restricciones HLA y scores cuantitativos **YA
NO se gatean** en outreach abierto.

**Por qué**: Se le informó que la provisional USPTO (`01_IP_LEGAL/USPTO_PROVISIONAL/`)
está **redactada pero NO presentada**, y que divulgar antes de presentar anula la
patente fuera de EE.UU. (novelty bar). Se le ofreció "presentar primero (~$70,
prellenada) y abrir después"; eligió **abrir ya, sin patente**. La prioridad/fecha
queda respaldada por OpenTimestamps (Bitcoin) + invention records firmados
v27–v28.5.1-A + Copyright eCO #1-15173364301.

**Cómo aplicar**:
- ✅ Existe un dossier abierto: `04_OUTREACH_CIENTIFICO/MADSON/03_DOSSIER_TECNICO_ABIERTO.md`
  (con secuencias, HLA, composite y metodología). Reutilizable para otros expertos.
- ✅ Esto **supersede el gating-por-NDA/confidencialidad** de las reglas #3 y #8 y de
  los dossiers "no confidenciales" previos, **solo en cuanto a divulgar secuencias/
  scores**. La etiqueta "confidencial" en materiales nuevos ya no aplica.
- ❌ **NO cambia** la disciplina de lenguaje (regla #9: nunca cure/vaccine/treatment/
  validated/proven), el **nunca lab-ready** (regla #14), ni el tono de incertidumbre
  (regla #4). Abrir ≠ sobre-afirmar.
- ⚠️ **NO** tocar/borrar los `.ots`, invention records firmados ni el paquete USPTO
  (siguen siendo la prueba de prioridad que sostiene la publicación abierta).
- ✅ Discrepancia NYILLNVLL RESUELTA (2026-06-16): es **ATP1A1-L104R** (confirmado en
  `_TOOLS/risk_calibration/stability_proxy.py`, ligand_cross_check, candidate_portfolio.json,
  README estado). El `02_sequence_listing.txt` de la provisional (CACNA1D) era un TYPO.

**Referencia**: sesión 2026-06-16 (Claude, CLAUDE_SOLO); `memory/project_open_science_decision.md`.

---

## 16. Constructor conceptual molecular: arquetipos, no estructuras fabricables (2026-06-20)

**Regla**: cualquier "constructor" de molecula/sustancia dentro de CONN-CURE
debe emitir solo arquetipos abstractos, barreras de seguridad, preguntas de
falsacion y criterios STOP/GO.

**Por que**: el usuario necesita que el pipeline no se quede solo en falsificar;
tambien debe razonar sobre que clase de sustancia seria necesaria. Pero el
proyecto sigue siendo hypothesis-generating: no puede generar SMILES, estructuras,
payloads, secuencias accionables, dosis ni rutas de sintesis.

**Como aplicar**:
- ✅ Permitido: clases abstractas (p. ej. "ligando HTR4 periferico con control
  local"), matriz RED/AMBER, evidencia faltante, riesgo corazon/SNC/rinon,
  contraste APA vs adrenal normal, revision experta.
- ✅ Permitido: marcar estrategias bloqueadas, como doble llave CYP11B2, hasta
  demostrar separacion B2-vs-B1.
- ❌ Prohibido: SMILES, estructura exacta, warhead/payload concreto, grupo
  escindible, receta, dosis, secuencia accionable o protocolo.
- ❌ Prohibido: cambiar gates, scores o `lab_ready`; el constructor siempre deja
  `lab_ready=False` y `primary=0`.

**Referencia**: `branches/molecular_concept_constructor/` y
`docs/MOLECULAR_CONCEPT_CONSTRUCTOR.md` (sesion Codex 2026-06-20).

---

## 17. Repurposing de genericos = small molecules; 3 fronteras de honestidad (2026-06-20)

**Regla**: el catalogo de repurposing (Hipotesis 9, `branches/molecular_concept_constructor/repurposing.py`)
es de HIPOTESIS de farmacos genericos para hiperplasia bilateral. Tres correcciones
son obligatorias y estan hardcodeadas como guards; NO re-implementar la version
"literal" de los prompts Gemini/Mythos 5:

1. **netMHCpan/PRIME NO aplican a moleculas pequenas.** Predicen union peptido-MHC;
   un generico no tiene secuencia. Campo = `NOT_APPLICABLE_SMALL_MOLECULE`. El suite
   inmuno solo corre sobre la rama de peptidos/carrier-peptide.
2. **No inventar sinergia LINCS L1000.** No hay dataset L1000 local. Campo de sinergia =
   `DATA_GAP_BLOCKED`; la combinacion "1+1=5" queda RED hasta tener datos reales o
   evidencia publicada (Europe PMC via `branches.literature_evidence`).
3. **No predecir "% de cortisol".** El gate CYP11B2-vs-CYP11B1 es un criterio CONCEPTUAL
   de muerte para revision experta, no un numero (no hay docking dual instalado).

**Por que**: implementar el "final_therapeutic_product.json / perfect recipe" tal cual
fabricaria evidencia y romperia el ADN del proyecto (nunca lab-ready). El valor honesto
es catalogar hipotesis accesibles en LATAM, todas AMBER/RED, `lab_ready=False`.

**Como aplicar**:
- ✅ Repurposing como hipotesis con clase de farmaco generico, gate B2-vs-B1 conceptual,
  accesibilidad LATAM como criterio (no score decimal inventado).
- ✅ El catalogo se embebe en `molecular_concept_constructor` (ruta/boton/reporte ya
  existentes lo muestran); tambien corre solo: `python -m branches.molecular_concept_constructor.repurposing`.
- ❌ No pasar genericos por netMHCpan; no emitir numeros de sinergia o de cortisol.

**Referencia**: `branches/molecular_concept_constructor/repurposing.py`,
`tests/test_repurposing_catalog.py` (sesion Claude 2026-06-20).

---

## Decisiones futuras (placeholder)

> Cuando tomes una decisión nueva, añádela aquí con formato:
>
> ```
> ## N. Título corto de la regla
> **Regla**: ...
> **Por qué**: ...
> **Cómo aplicar**: ...
> **Referencia**: ... (sesión / archivo memory)
> ```
