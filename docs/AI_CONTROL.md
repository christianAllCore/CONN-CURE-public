# AI_CONTROL.md — Control simple de trabajo entre IAs

## VARIABLE PRINCIPAL

```
AI_MODE = PARALLEL_SPLIT
```

## Valores permitidos

- CODEX_SOLO
- CLAUDE_SOLO
- CODEX_LEAD_CLAUDE_REVIEW
- CLAUDE_LEAD_CODEX_REVIEW
- PARALLEL_SPLIT
- SYNC_ONLY
- GEMINI_REVIEW_ONLY

---

## Interpretación de AI_MODE

### CODEX_SOLO

Codex es el agente activo principal.

Usar cuando:
- Claude se quedó sin tokens;
- Claude no está disponible;
- Codex debe continuar solo.

Codex puede:
- leer contexto;
- modificar archivos permitidos;
- probar;
- documentar;
- actualizar `AI_CURRENT_TASK.md` y `AI_HANDOFF.md`.

Claude, si vuelve, entra primero en modo `SYNC_ONLY`.

---

### CLAUDE_SOLO

Claude es el agente activo principal.

Usar cuando:
- Codex se quedó sin tokens;
- Codex no está disponible;
- Claude debe continuar solo.

Claude puede:
- leer contexto;
- modificar archivos permitidos;
- probar si aplica;
- documentar;
- actualizar `AI_CURRENT_TASK.md` y `AI_HANDOFF.md`.

Codex, si vuelve, entra primero en modo `SYNC_ONLY`.

---

### CODEX_LEAD_CLAUDE_REVIEW

Codex lidera la implementación.

Codex puede editar:
- código;
- pruebas;
- scripts;
- componentes técnicos.

Claude puede:
- revisar;
- documentar;
- detectar riesgos;
- mejorar arquitectura;
- preparar handoff.

Claude no debe pisar archivos que Codex esté editando.

---

### CLAUDE_LEAD_CODEX_REVIEW

Claude lidera el proyecto temporalmente.

Claude puede editar:
- documentación;
- arquitectura;
- código si está autorizado;
- planificación;
- reportes;
- handoff.

Codex puede:
- revisar;
- ejecutar tareas técnicas puntuales;
- probar;
- sugerir correcciones.

Codex no debe pisar archivos que Claude esté editando.

---

### PARALLEL_SPLIT

Ambas IAs pueden trabajar en paralelo, pero en zonas separadas.

Regla obligatoria:

**Nadie edita el mismo archivo al mismo tiempo.**

División recomendada:

Codex:
- código;
- pruebas;
- scripts;
- errores técnicos.

Claude:
- documentación;
- arquitectura;
- revisión;
- handoff;
- prompts;
- análisis de riesgos.

Si hay conflicto, gana el último estado documentado en `AI_HANDOFF.md`.

---

### SYNC_ONLY

Modo de sincronización.

Usar cuando una IA vuelve después de quedarse sin tokens.

La IA que vuelve debe:

1. leer `AGENTS.md`;
2. leer `CLAUDE.md` si aplica;
3. leer `docs/AI_CONTEXT.md`;
4. leer `docs/AI_CURRENT_TASK.md`;
5. leer `docs/AI_HANDOFF.md`;
6. leer `docs/AI_DECISIONS.md`;
7. leer este `docs/AI_CONTROL.md`;
8. revisar `git status`;
9. revisar `git diff`;
10. resumir qué hizo la otra IA.

En `SYNC_ONLY` no se edita nada todavía.

Después de sincronizar, cambiar `AI_MODE` a uno de estos:

- `CODEX_SOLO`
- `CLAUDE_SOLO`
- `CODEX_LEAD_CLAUDE_REVIEW`
- `CLAUDE_LEAD_CODEX_REVIEW`
- `PARALLEL_SPLIT`

---

### GEMINI_REVIEW_ONLY

Gemini no trabaja dentro del proyecto.

Gemini solo revisa texto sanitizado.

Gemini puede:
- criticar planes;
- detectar contradicciones;
- encontrar riesgos;
- hacer preguntas;
- señalar supuestos débiles.

Gemini no puede:
- decidir;
- implementar;
- modificar archivos;
- pedir secretos;
- revisar material confidencial;
- reemplazar a Codex o Claude.

Toda crítica de Gemini debe pasar por Codex o Claude antes de aplicarse.
Detalles en `docs/AI_REVIEWERS.md` y `docs/prompts/`.

---

## Política AUTO-CONTINUE

**No preguntar "¿continúo?" salvo riesgo real.**

Continuar automáticamente si:
- la tarea está dentro del objetivo;
- los cambios son pequeños;
- los cambios son reversibles;
- no se tocan zonas protegidas;
- no se borran archivos;
- no se exponen secretos;
- no se ejecutan comandos destructivos.

Detenerse solo si:
- hay que borrar archivos;
- hay que tocar zonas protegidas;
- hay riesgo de pérdida de trabajo;
- hay decisión irreversible;
- hay credenciales o secretos;
- hay conflicto entre IAs;
- se rompe una prueba crítica.

---

## Zonas protegidas

No tocar sin permiso explícito:

- `multiagente_conn/.env` y secretos (API keys / password): nadie los toca/expone/commitea. El **código** de `multiagente_conn/` es editable con cuidado (aditivo, no romper default, smoke-test) pero **solo por Claude Code Opus 4.8**; Codex y otros modelos = READ-ONLY.
- Carpetas confidenciales (`02_CONFIDENCIAL_TRADE_SECRET/`)
- Archivos `.ots`
- PDFs firmados (`01_IP_LEGAL/INVENTION_RECORDS/*-signed.pdf`)
- Credenciales
- ConnectionStrings reales
- Claves / API keys
- Backups únicos
- Archivos legales
- Datos privados

---

## Regla final

La IA solo debe mirar esta variable:

```
AI_MODE
```

Y actuar según el modo indicado.

- No pedir nuevos prompts largos al usuario.
- No reinventar el sistema.
- No cambiar de rol sin actualizar este archivo.

---

## Operación diaria del usuario

Para cambiar de modo basta con editar la línea `AI_MODE = ...` arriba.

| Situación | Variable |
|---|---|
| Codex se quedó sin tokens | `AI_MODE = CLAUDE_SOLO` |
| Claude se quedó sin tokens | `AI_MODE = CODEX_SOLO` |
| Codex lidera y Claude revisa | `AI_MODE = CODEX_LEAD_CLAUDE_REVIEW` |
| Claude lidera y Codex revisa | `AI_MODE = CLAUDE_LEAD_CODEX_REVIEW` |
| Los dos trabajan al mismo tiempo | `AI_MODE = PARALLEL_SPLIT` |
| Una IA vuelve y debe ponerse al día | `AI_MODE = SYNC_ONLY` |
| Mandar algo a Gemini | `AI_MODE = GEMINI_REVIEW_ONLY` |

---

## Prompt mínimo desde ahora

> Lee `AGENTS.md`, `CLAUDE.md` si aplica, y `docs/AI_CONTROL.md`.
> Actúa según `AI_MODE`. Continúa sin preguntar "¿continúo?" salvo
> riesgo real.

Eso es todo.

---

## Historial de cambios de modo

Registrar aquí cada cambio de AI_MODE para trazabilidad.
Formato: fecha + de qué modo a qué modo + razón.

- **2026-06-06**: (sistema viejo `AI_LOCK.md`) → `CLAUDE_SOLO`.
  Razón: Codex se quedó sin tokens/créditos/contexto. Usuario autorizó
  a Claude tomar el rol principal con `AUTO_CONTINUE_CONTROLADO`.
  Reemplaza el sistema previo de `MODO: SINGLE_AGENT/DUAL_AGENT` por
  esta variable única.
