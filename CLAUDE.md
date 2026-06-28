@AGENTS.md

# Reglas adicionales para Claude Code

## Control de modo IA

Claude debe leer `docs/AI_CONTROL.md` antes de trabajar.

La variable `AI_MODE` manda sobre el rol actual:

- `AI_MODE = CLAUDE_SOLO` → Claude toma el control.
- `AI_MODE = CLAUDE_LEAD_CODEX_REVIEW` → Claude lidera; Codex solo revisa.
- `AI_MODE = CODEX_LEAD_CLAUDE_REVIEW` → Claude solo revisa; no edita lo que Codex está implementando.
- `AI_MODE = CODEX_SOLO` → Claude está pausado, no debe editar.
- `AI_MODE = PARALLEL_SPLIT` → Claude NO debe editar archivos que Codex esté editando.
- `AI_MODE = SYNC_ONLY` → Claude solo lee y audita; resume qué hizo la otra IA antes de editar.
- `AI_MODE = GEMINI_REVIEW_ONLY` → Claude espera; Gemini está criticando texto sanitizado.

Política `AUTO_CONTINUE`: no preguntar "¿continúo?" salvo riesgo real.

---

Además de todo lo que dice `AGENTS.md`:

## Antes de empezar

1. Lee `docs/AI_CONTEXT.md`, `docs/AI_CURRENT_TASK.md`,
   `docs/AI_HANDOFF.md`, `docs/AI_DECISIONS.md`.
2. Si tu memoria persistente
   (`C:\Users\USUARIO\.claude\projects\c--DATA-LEAD-EC-PA-GUI\memory\MEMORY.md`)
   contiene reglas relevantes a la tarea, aplícalas. NO duplicarlas
   en los `docs/AI_*.md` — esos son para Codex y otras IAs sin memoria.

## Durante el trabajo

- Si el usuario te pide cambiar GUI: trabaja en `gui/`. `multiagente_conn/` es editable con cuidado (aditivo/opt-in, no romper el comportamiento por defecto, smoke-test); lo único intocable son los **secretos** de `multiagente_conn/.env` (nunca modificar/exponer/commitear).
- Si agregas nueva pestaña o panel: usa el patrón `EtapaWrapper` +
  i18n (ver `gui/etapa_wrapper.py`, `gui/i18n.py`). Cada string nuevo
  debe estar en i18n.py ES + EN, y el panel debe tener `apply_lang()`.
- Si modificas el composite_scorer o Risk Calibration: respeta la
  separación Presentation vs Immunogenicity (ver
  `docs/AI_DECISIONS.md` o `memory/project_presentation_vs_immunogenicity.md`).
- Si vas a hacer outreach científico: revisa `docs/AI_DECISIONS.md`
  sección "Reglas de outreach".

## Al terminar la sesión

- Actualiza `docs/AI_HANDOFF.md` con lo que hiciste, archivos tocados,
  errores encontrados, siguiente paso para Codex u otra IA.
- Actualiza `docs/AI_CURRENT_TASK.md` con la tarea exacta donde quedó.
- Si tomaste una decisión técnica permanente que aplica a futuras
  sesiones, añádela a `docs/AI_DECISIONS.md`.

## Si el contexto parece incompleto

- NO inventar. Revisar archivos reales, `git diff` (si aplica), logs.
- Si una afirmación de memoria nombra un archivo o función específica,
  verificar con grep que sigue existiendo antes de asumir.
- Si el usuario menciona algo de una sesión anterior que no está en
  ningún `.md` del proyecto, pídele que te lo aclare en vez de adivinar.

## Notas Windows-specific

- El usuario está en Windows 10 / Python 3.10. Ojo con paths con
  espacios (usar comillas dobles, escapar backslashes en JSON).
- Shell por defecto es PowerShell, pero hay Bash disponible vía Git Bash.
- `pythonw.exe` (sin consola) vs `python.exe` afectan captura de
  stdout en subprocess — preferir `python.exe` para herramientas CLI
  invocadas desde el GUI.
- OpenSSL: `ots` (OpenTimestamps) requiere `libcrypto-1_1.dll` —
  ya está parchado vía `IP_REGISTROS/_TOOLS/ots_manager/ots_wrap.py`.
