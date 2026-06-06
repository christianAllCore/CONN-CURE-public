# Prompt para filtrar la crítica de Gemini en Codex/Claude

> Después de recibir crítica de Gemini, NO la apliques directo.
> Pasa este prompt a Codex o a Claude para que clasifique cada
> observación. El usuario decide los cambios importantes.

---

## Texto a pegar a Codex o Claude

```
Esta es una revisión externa hecha por Gemini sobre [plan / arquitectura /
correo / módulo X].

Gemini se usa como revisor secundario de bajo poder decisional. Sus
observaciones NO se aplican automáticamente. Tu rol ahora es evaluarlas
críticamente como motor principal del proyecto.

REGLAS:
- No apliques ningún cambio todavía.
- No reescribas el documento original.
- No te dejes arrastrar por la presentación estructurada de Gemini —
  evalúa el fondo de cada observación.
- Si Gemini sugiere algo que viola decisiones cristalizadas en
  `docs/AI_DECISIONS.md`, márcalo como "Incorrecta" o "Riesgosa".
- Si Gemini sugiere algo que ya está contemplado en otro archivo del
  proyecto, márcalo como "Correcta pero no prioritaria" y cita el
  archivo donde ya está cubierto.
- Mantén el framing "hypothesis-generating, no terapéutico". Si Gemini
  empuja hacia claims clínicos, márcalo como "Riesgosa".

FORMATO DE RESPUESTA:

Para cada observación de Gemini, devuelve:

| # | Observación de Gemini (resumida) | Clasificación | Justificación | Acción |
|---|---|---|---|---|

Las clasificaciones permitidas son:
1. Correcta y accionable
2. Correcta pero no prioritaria
3. Dudosa
4. Incorrecta
5. Riesgosa para el proyecto

En "Acción" pon:
- "Aplicar ahora" (solo para Correcta y accionable + cambio pequeño)
- "Aplicar después de FASE X"
- "Documentar en AI_HANDOFF.md como considerada pero descartada"
- "Pasar al usuario para decisión"
- "Ignorar"

Al final, devuelve un resumen ejecutivo en máximo 5 líneas:

- ¿Cuántas observaciones útiles realmente identificó Gemini?
- ¿Cuántas eran ruido?
- ¿Hay alguna que el usuario debe decidir personalmente?
- ¿Recomiendas otra ronda con Gemini sobre algún punto específico?
- ¿Hay algún riesgo que Gemini detectó y que requiere actuar HOY?

CRÍTICA DE GEMINI A EVALUAR:
[ Aquí pegas la salida completa de Gemini ]
```

---

## Reglas adicionales para Codex/Claude

### Sesgos a evitar

- **Sesgo de cortesía**: no clasificar como "Correcta" algo solo porque
  Gemini lo escribió bien. Evaluar el fondo, no la forma.
- **Sesgo de novedad**: no aplicar una sugerencia solo porque es nueva.
  Verificar si ya está cubierta en otro archivo.
- **Sesgo de autoridad**: Gemini no es autoridad sobre el proyecto.
  Codex y Claude tienen el contexto histórico, Gemini no.

### Verificación obligatoria antes de marcar "Correcta y accionable"

1. ¿La sugerencia viola alguna regla en `AI_DECISIONS.md`?
   → Si sí, clasificar como "Incorrecta" o "Riesgosa".
2. ¿La sugerencia ya está implementada en algún archivo del proyecto?
   → Si sí, clasificar como "Correcta pero no prioritaria" + citar archivo.
3. ¿La sugerencia requiere tocar `multiagente_conn/`?
   → Si sí, escalar al usuario antes de aplicar.
4. ¿La sugerencia requiere divulgar contenido confidencial?
   → Clasificar como "Riesgosa para el proyecto" + descartar.

### Si Gemini sugiere algo que toca outreach científico

Aplicar reglas adicionales de `AI_DECISIONS.md` (§3, §4, §7, §8):
- Solo nombrar al referrer directo
- Tono de incertidumbre, no interrogatorio
- No mandar STRUCTURAL_ANNEX en primer contacto
- No agregar palabras prohibidas

---

## Output esperado

Una tabla de clasificación + resumen ejecutivo. NO un nuevo documento
arquitectónico. NO un parche aplicado. NO una serie de commits.

El usuario es quien aprueba "Aplicar ahora" sobre cualquier cambio que
toque más de 1 archivo o que afecte:
- Outreach científico
- Estructura del repo
- AI_DECISIONS.md (decisiones cristalizadas)
- Zonas bloqueadas según `AI_LOCK.md`
