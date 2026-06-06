# AI_LOCK.md - DEPRECATED

> ⚠️ **Este archivo quedó deprecado el 2026-06-06.**
>
> Reemplazado por `docs/AI_CONTROL.md` con una sola variable `AI_MODE`.
>
> Razón: el usuario pidió simplificar el control de IAs a UNA variable
> en UN archivo, sin prompts largos ni múltiples modos mezclados.
>
> Se mantiene este archivo solo como historia.
> NO modificar.
> NO usar para decidir el modo actual.
> Leer `docs/AI_CONTROL.md` para conocer el modo activo.

---

## Contenido histórico (referencia)

Este archivo evita que dos IAs se pisen cambios cuando trabajan sobre
`C:\DATA_LEAD_EC\PA_GUI`.

## Estado actual

MODO: SINGLE_AGENT + AUTO_CONTINUE_CONTROLADO
AGENTE_ACTIVO: CLAUDE
AGENTE_PAUSADO: CODEX

> Nota 2026-06-06: el usuario autorizó a Claude tomar el rol principal
> temporalmente porque Codex se quedó sin tokens/créditos/contexto.
> Claude avanza con cambios pequeños, reversibles y verificables.
> Áreas autorizadas: `gui/`, `assets/`, `branches/`, `dynamic_map/`,
> `tests/`, `docs/AI_*.md`. NO toca `multiagente_conn/`. Si hay riesgo
> real, Claude se detiene y pregunta. Si no, continúa.

## Regla principal

- Si una IA esta pausada por tokens/creditos, la otra puede tomar el rumbo.
- La IA activa debe leer `AGENTS.md` y `docs/AI_*.md` antes de modificar.
- La IA activa debe actualizar `docs/AI_CURRENT_TASK.md` y
  `docs/AI_HANDOFF.md` al terminar cada bloque importante.
- La IA que vuelve entra primero en SOLO_LECTURA / AUDITORIA.
- La IA que vuelve no edita codigo hasta leer el handoff y entender que cambio.

## Areas autorizadas en modo SINGLE_AGENT

El agente activo puede editar:

- `gui/`
- `assets/`
- `branches/`
- `dynamic_map/`
- `tests/`
- `docs/AI_CURRENT_TASK.md`
- `docs/AI_HANDOFF.md`
- `docs/AI_LOCK.md`

Debe pedir permiso antes de editar otros archivos.

## Zonas bloqueadas

Nadie puede tocar sin autorizacion explicita:

- `multiagente_conn/`
- Archivos `.ots`
- PDFs firmados
- Carpetas confidenciales o trade secret fuera de `PA_GUI`
- Credenciales, API keys o connection strings reales

## Cuando el agente pausado vuelve

Cambiar temporalmente:

```text
MODO: DUAL_AGENT_SYNC
AGENTE_ACTIVO: CODEX
AGENTE_RETORNANDO: CLAUDE
```

Reglas de `DUAL_AGENT_SYNC`:

- El agente retornando solo lee y audita.
- Debe revisar `AGENTS.md`, `CLAUDE.md` si aplica, `docs/AI_*.md` y este
  archivo.
- Debe revisar el estado de archivos modificados.
- Debe responder que hizo el agente activo, que archivos cambio, riesgos y
  que tarea puede tomar sin pisar trabajo.

## Modo dual estable

Cuando ambos esten sincronizados:

```text
MODO: DUAL_AGENT
CODEX: IMPLEMENTACION
CLAUDE: AUDITORIA_DOCS
```

Division recomendada:

- CODEX edita codigo, tests, UI y validaciones.
- CLAUDE revisa arquitectura, documentacion, riesgos y handoff.
- No editar el mismo archivo a la vez.
- Si ambos necesitan el mismo archivo, volver a `SINGLE_AGENT`.

## Prompt para la IA que queda sola

```text
La otra IA se quedo sin tokens/creditos. Tu quedas como agente activo unico.

Antes de modificar archivos:
1. Lee AGENTS.md.
2. Lee docs/AI_CONTEXT.md.
3. Lee docs/AI_CURRENT_TASK.md.
4. Lee docs/AI_HANDOFF.md.
5. Lee docs/AI_DECISIONS.md.
6. Lee docs/AI_LOCK.md.
7. Revisa estado de archivos modificados.

Trabaja en modo SINGLE_AGENT.
No reinventes el proyecto, no crees copia, no toques multiagente_conn/.
Actualiza AI_CURRENT_TASK.md y AI_HANDOFF.md al terminar cada bloque.
Primero resume en maximo 10 lineas el estado actual y el siguiente paso seguro.
```

## Prompt para la IA que vuelve

```text
Estuviste pausado por tokens/creditos. Durante tu pausa, la otra IA trabajo
como agente activo.

Modo inicial: SOLO LECTURA / AUDITORIA.

Antes de modificar archivos:
1. Lee AGENTS.md.
2. Lee CLAUDE.md si eres Claude.
3. Lee docs/AI_CONTEXT.md.
4. Lee docs/AI_CURRENT_TASK.md.
5. Lee docs/AI_HANDOFF.md.
6. Lee docs/AI_DECISIONS.md.
7. Lee docs/AI_LOCK.md.
8. Revisa estado de archivos modificados.

No edites todavia.
Primero informa: que se hizo, que archivos cambiaron, riesgos y que tarea
puedes tomar sin pisar trabajo.
```

## Revisores externos (Gemini)

Además de Codex y Claude, el proyecto usa **Gemini** como revisor
externo de bajo poder decisional. Ver `docs/AI_REVIEWERS.md`.

Reglas dentro de `AI_LOCK.md`:

- Gemini NUNCA puede ser `AGENTE_ACTIVO` ni `AGENTE_PAUSADO`.
- Gemini NUNCA toma el rumbo del proyecto.
- Las observaciones de Gemini pasan por Codex o Claude antes de
  aplicarse.
- Gemini NO recibe secretos, secuencias específicas, IC50, scores,
  nombres de expertos reales, ni contenido de
  `02_CONFIDENCIAL_TRADE_SECRET/`.
- Antes de pegar cualquier contenido a Gemini, aplicar
  `docs/prompts/sanitization_checklist.md`.
- Si Gemini detecta algún riesgo importante que afecte zonas
  bloqueadas (`multiagente_conn/`, `.ots`, IP), el descubrimiento
  se documenta en `AI_HANDOFF.md` y el usuario decide la acción.

---

## Checkpoint recomendado

`PA_GUI` no siempre esta inicializado como repo Git. Si hay Git disponible,
antes de cambiar de IA:

```powershell
git status
git diff
git add .
git commit -m "checkpoint: handoff entre Codex y Claude"
```

Si no hay Git, hacer backup liviano en `backups/` antes de editar archivos
existentes.
