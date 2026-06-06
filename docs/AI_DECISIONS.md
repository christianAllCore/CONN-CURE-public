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
