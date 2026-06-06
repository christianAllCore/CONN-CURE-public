# AI_REVIEWERS.md — Revisores externos del proyecto CONN-CURE

> Complementa a `AGENTS.md`, `CLAUDE.md` y `docs/AI_LOCK.md`.
> Define **revisores secundarios** de bajo poder decisional.
> El usuario decidió esta política el 2026-06-06 al integrar a Gemini
> (versión gratuita) como ojo crítico externo.

---

## Jerarquía oficial del proyecto

```
Usuario
   │
   ├─ Codex     →  IMPLEMENTACIÓN (motor 1)
   ├─ Claude    →  ARQUITECTURA / DOCS / REVISIÓN PROFUNDA (motor 2)
   │
   └─ Gemini    →  REVISOR EXTERNO de bajo poder decisional
                   (no implementa, no decide, no modifica archivos)
```

**Codex y Claude son los dos motores principales** del proyecto.
**Gemini es el inspector que mira desde afuera** y dice "ojo, aquí
puede haber una contradicción". Sus observaciones nunca se aplican
directo: pasan primero por Codex o Claude.

---

## Rol de Gemini

Gemini se usa **solo como revisor externo de bajo poder decisional**.

### Lo que Gemini NO hace
- ❌ NO implementa código
- ❌ NO modifica archivos del proyecto
- ❌ NO decide arquitectura
- ❌ NO reemplaza a Codex ni a Claude
- ❌ NO toma el rol de `AGENTE_ACTIVO` ni `AGENTE_PAUSADO` en `AI_LOCK.md`
- ❌ NO recibe secretos, credenciales, datos confidenciales, secuencias
  específicas (FLAMAVDNL, etc.), IC50 cuantitativos, scores numéricos,
  ranking interno, emails reales de expertos, archivos legales,
  PDFs firmados, archivos `.ots`, ni contenido de
  `02_CONFIDENCIAL_TRADE_SECRET/`

### Lo que Gemini SÍ revisa
- ✅ Resúmenes y planes de Codex o Claude
- ✅ Arquitectura general (alto nivel)
- ✅ Fragmentos no confidenciales / sanitizados
- ✅ Diffs sanitizados (sin nombres de péptidos ni números cuantitativos)
- ✅ Documentación pública del proyecto
- ✅ Listas de riesgos
- ✅ Contradicciones internas detectables
- ✅ Claridad del razonamiento

---

## Valor esperado de Gemini

Gemini debe funcionar como:

- **Ojo frío** sin compromiso emocional con el proyecto
- **Crítico externo** no contaminado por el historial de la sesión
- **Detector de contradicciones** internas
- **Detector de supuestos débiles** o no justificados
- **Detector de riesgos** (técnicos, científicos, IP, comunicación)
- **Revisor de claridad** del razonamiento
- **Generador de preguntas** que Codex/Claude deberían responder antes
  de avanzar

---

## Regla de decisión

**Toda observación de Gemini pasa por Codex o Claude antes de aplicarse.**

```
Gemini sugiere          →  Codex/Claude evalúan la sugerencia
                        →  Clasifican como:
                              1. Correcta y accionable
                              2. Correcta pero no prioritaria
                              3. Dudosa
                              4. Incorrecta
                              5. Riesgosa para el proyecto
                        →  Usuario decide cambios importantes
                        →  Se aplica solo lo útil
```

Gemini **nunca** tiene autoridad directa sobre el proyecto. Si Codex o
Claude consideran que una observación de Gemini es incorrecta o
riesgosa, se descarta sin necesidad de pedir permiso a Gemini.

---

## Cuándo usar Gemini

Momentos óptimos:

1. **Antes de un rediseño grande** del proyecto
2. **Después de que Codex proponga un plan** detallado
3. **Después de que Claude escriba una arquitectura** o un módulo nuevo
4. **Antes de tocar archivos protegidos** o zonas de alto riesgo
5. **Antes de enviar un correo importante** a un PI externo
6. **Antes de cerrar una fase** (FASE 2, FASE 3, etc.)

Cuándo **NO** usar Gemini:

- Para programar directamente
- Para decidir arquitectura final
- Para manejar secretos o credenciales
- Para revisar material confidencial completo
- Para hacer cambios sobre la carpeta del proyecto
- Para reemplazar a Codex o Claude
- Para tareas de outreach que requieran información de expertos reales

---

## Sanitización antes de pegar contenido a Gemini

Ver `docs/prompts/sanitization_checklist.md` para la lista completa.

Reglas mínimas:

1. **Secuencias de péptidos** → reemplazar por placeholders `<PEPTIDE_A>`,
   `<PEPTIDE_B>`, etc. (ej. `FLAMAVDNL` → `<PEPTIDE_LEAD>`)
2. **Mutaciones específicas** → reemplazar por `<MUT_GENE>` (ej.
   `CACNA1D-I750M` → `<MUT_GENE_CALCIUM_CHANNEL>`)
3. **IC50 / Kd / scores cuantitativos** → omitir o reemplazar por
   rangos cualitativos (`STRONG`, `MEDIUM`, `WEAK`)
4. **Nombres de expertos reales** → genéricos
   (`Gomez-Sanchez` → `un PI del lado adrenal`)
5. **Emails reales** → omitir, usar `<email_anonimizado>`
6. **API keys, paths privados** → omitir
7. **Contenido de `IP_REGISTROS/02_CONFIDENCIAL_TRADE_SECRET/`** →
   nunca compartir
8. **Archivos `.ots`** → nunca compartir
9. **PDFs firmados de invención** → nunca compartir

---

## Prompts listos para usar

| Archivo | Para qué |
|---|---|
| `docs/prompts/gemini_critic_master.md` | Lo pegas a Gemini cuando quieras crítica |
| `docs/prompts/codex_claude_filter.md`  | Lo pegas a Codex o Claude para que filtren la crítica de Gemini |
| `docs/prompts/sanitization_checklist.md` | Checklist verificable antes de pegar a Gemini |

---

## Política de actualización

Esta política se puede modificar cuando:

- El usuario integre un nuevo revisor externo (ej. Perplexity, DeepSeek)
  con el mismo rol de bajo poder decisional
- Cambien las condiciones de uso de Gemini (pago, capacidad,
  privacidad)
- Codex o Claude detecten que Gemini introdujo ruido o contradicción
  importante que requiera ajustar las reglas

Cualquier cambio se registra en `AI_HANDOFF.md` con razón explícita.

---

## Frase clave

> Gemini debe ser **revisor externo de bajo poder decisional**.
> NO **tercer piloto del avión**.
