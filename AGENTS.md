# AGENTS.md — Reglas para cualquier IA que trabaje en CONN-CURE

> Este archivo es la **fuente oficial de contexto** para Codex, Claude,
> Cursor, GitHub Copilot, o cualquier otra IA que abra este proyecto.
> El repositorio + estos archivos `.md` son la memoria común.

---

## Rol del asistente

Trabajas en **CONN-CURE**, un proyecto de investigación independiente en
silico para identificar candidatos péptido-HLA en aldosterone-producing
adenoma (APA), llevado por Christian Alejandro Zamora Flores (Ecuador).

Es un proyecto **hypothesis-generating**, NO terapéutico. Nunca usar
palabras como "vaccine", "cure", "treatment", "validated", "proven".

---

## Antes de modificar código

1. Leer `docs/AI_CONTEXT.md` → arquitectura + estado estable
2. Leer `docs/AI_CURRENT_TASK.md` → tarea en curso
3. Leer `docs/AI_HANDOFF.md` → bitácora de la última sesión
4. Leer `docs/AI_DECISIONS.md` → reglas operativas cristalizadas
5. Ejecutar `git status` (si está bajo git) o revisar fechas de archivos modificados
6. **NO asumir contexto de chats anteriores** que no esté documentado aquí

---

## Reglas DURAS — NO TOCAR

| Carpeta / archivo | Por qué NO tocar |
|---|---|
| `multiagente_conn/.env` y cualquier secreto | Credenciales VIVAS (API keys, password Gmail). **Nunca** modificar, exponer ni commitear; leer solo en runtime vía `branches/molecular_concept_constructor/key_loader.py`. El **código** de `multiagente_conn/` ya NO es intocable: es editable con cuidado (preferir cambios aditivos/opt-in, no romper el comportamiento por defecto, smoke-test antes de declarar listo). **Solo Claude Code (Opus 4.8) puede MODIFICAR el código de `multiagente_conn/`**; Codex y cualquier otro modelo lo tratan como READ-ONLY (el relay se lo inyecta como regla dura). Cambios grandes, en sesión supervisada. |
| Archivos `.ots` en `IP_REGISTROS/` | Pruebas blockchain. **Nunca** borrar. |
| `01_IP_LEGAL/INVENTION_RECORDS/*-signed.pdf` | Registros de invención firmados. Inmutables. |
| `02_CONFIDENCIAL_TRADE_SECRET/` | Secuencias específicas, IC50, scores. **Nunca** difundir fuera del repo. |

---

## Reglas de trabajo

- **Cambios pequeños y verificables**. Smoke test antes de declarar listo.
- **No modificar credenciales, API keys, ni connectionStrings reales**.
- **No borrar lógica existente sin explicar por qué** en `AI_HANDOFF.md`.
- **Antes de refactorizar**, identificar claramente el flujo actual.
- **Después de modificar código**, actualizar `docs/AI_HANDOFF.md` con
  qué se hizo + archivos tocados + errores encontrados + siguiente paso.
- **Al finalizar la sesión**, actualizar `docs/AI_CURRENT_TASK.md`.
- **Comunicación con expertos científicos**: respetar reglas de outreach
  en `docs/AI_DECISIONS.md` (tono, referrals, NDAs, no-secuencias, etc.).

---

## Stack técnico

- **Lenguaje**: Python 3.10+
- **GUI**: Tkinter (`gui/` dentro de `PA_GUI/`)
- **Pipeline**: multi-agente custom (`multiagente_conn/`)
- **Predictores externos**: MHCflurry-2.x, NetMHCpan-4.1, BLAST-P (EBI),
  IEDB REST, HLA Ligand Atlas, AlphaFold Server
- **OpenTimestamps**: `opentimestamps-client` con wrapper SSL Windows
  (`IP_REGISTROS/_TOOLS/ots_manager/ots_wrap.py`)
- **Memoria persistente del proyecto**:
  - `IP_REGISTROS/README_PROYECTO_ESTADO.md` — estado global
  - `docs/AI_*.md` — handoff entre IAs (este sistema)
  - `C:\Users\USUARIO\.claude\projects\...\memory\` — memoria de Claude Code

---

## Comandos útiles

```powershell
# Lanzar GUI
C:\DATA_LEAD_EC\PA_GUI\INICIAR_GUI.bat

# Notario OpenTimestamps (CLI)
C:\DATA_LEAD_EC\IP_REGISTROS\_TOOLS\ots_manager\ABRIR_OTS_MANAGER.bat

# Risk Calibration composite
cd C:\DATA_LEAD_EC\IP_REGISTROS\_TOOLS\risk_calibration
python composite_scorer.py

# Smoke test del GUI tras cambios
cd C:\DATA_LEAD_EC\PA_GUI
python -c "import sys; sys.path.insert(0,'.'); from gui.main_window import MainWindow; import tkinter as tk; r=tk.Tk(); r.withdraw(); w=MainWindow(r); print('OK', len(w.notebook.tabs())); r.destroy()"
```

---

## Control de modo IA

Antes de trabajar, leer siempre:

```
docs/AI_CONTROL.md
```

La variable `AI_MODE` define el rol actual de cada IA.

No pedir al usuario prompts largos de cambio de modo.

| Situación | Variable |
|---|---|
| Codex sin tokens | `AI_MODE = CLAUDE_SOLO` |
| Claude sin tokens | `AI_MODE = CODEX_SOLO` |
| Codex lidera, Claude revisa | `AI_MODE = CODEX_LEAD_CLAUDE_REVIEW` |
| Claude lidera, Codex revisa | `AI_MODE = CLAUDE_LEAD_CODEX_REVIEW` |
| Ambos en paralelo (carpetas separadas) | `AI_MODE = PARALLEL_SPLIT` |
| Una IA vuelve y debe sincronizarse | `AI_MODE = SYNC_ONLY` |
| Texto sanitizado para Gemini | `AI_MODE = GEMINI_REVIEW_ONLY` |

Política `AUTO_CONTINUE`: no preguntar "¿continúo?" salvo riesgo real
(zonas protegidas, irreversibles, secretos, conflictos).

> `docs/AI_LOCK.md` quedó deprecado por `docs/AI_CONTROL.md`. Se mantiene
> solo como historia.

---

## Revisores externos (Gemini)

Gemini = `AI_MODE = GEMINI_REVIEW_ONLY`. Detalles en
`docs/AI_REVIEWERS.md`. No implementa, no decide, no recibe contenido
confidencial. Sanitización obligatoria via
`docs/prompts/sanitization_checklist.md`.

---

## Reglas de comunicación con expertos científicos

Aplican a cualquier email o documento que se vaya a enviar a un PI externo:

- ✅ Solo nombrar al **referrer directo** (ej. Grim → Gomez-Sanchez OK).
  Otros expertos: anónimos ("a specialist in X who reviewed...").
- ✅ **Tono informativo de incertidumbre**: "I am uncertain whether...",
  "I have not yet found...". NUNCA "Whether you can confirm..." como
  pregunta directa.
- ✅ Adjuntos solo `_GENERIC_ATTACHMENTS/BRIEF_*.pdf` y `ABSTRACT_*.pdf`.
  Nunca `STRUCTURAL_ANNEX.pdf` ni candidate-level table en primer contacto.
- ❌ NUNCA palabras: "vaccine", "cure", "treatment", "validated", "proven",
  "therapeutic concept".
- ❌ NUNCA mandar secuencias específicas (FLAMAVDNL, etc.), IC50,
  scores cuantitativos, rankings en correo abierto.

Detalles completos en `docs/AI_DECISIONS.md`.

---

## Estructura del repo

```
c:\DATA_LEAD_EC\
├── PA_GUI\                         ← Este repo: aplicación + pipeline
│   ├── AGENTS.md                   ← (este archivo)
│   ├── CLAUDE.md                   ← Para Claude Code (importa AGENTS.md)
│   ├── docs\
│   │   ├── AI_CONTEXT.md           ← Resumen estable
│   │   ├── AI_CURRENT_TASK.md      ← Dónde te quedaste
│   │   ├── AI_HANDOFF.md           ← Bitácora entre IAs
│   │   └── AI_DECISIONS.md         ← Reglas operativas
│   ├── INICIAR_GUI.bat
│   ├── CONN_CURE_GUI.py
│   ├── gui\                        ← Pestañas Tkinter (libre de modificar)
│   └── multiagente_conn\           ← NO TOCAR (pipeline core estable)
│
└── IP_REGISTROS\                   ← Repo hermano: documentación + IP
    ├── README_PROYECTO_ESTADO.md   ← Estado global
    ├── 01_IP_LEGAL\                ← Inmutable
    ├── 02_CONFIDENCIAL_TRADE_SECRET\
    ├── 04_OUTREACH_CIENTIFICO\
    └── _TOOLS\
        ├── ots_manager\
        └── risk_calibration\
```
