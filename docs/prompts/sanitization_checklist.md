# Checklist de sanitización antes de pegar contenido a Gemini

> ✋ Antes de pegar CUALQUIER contenido del proyecto a Gemini,
> recorre esta checklist en orden. Si algo no se puede sanitizar,
> NO mandes ese material.

---

## Bloque A — Datos científicos

| Verificar | Acción si aparece |
|---|---|
| Secuencias de péptidos (ej. `FLAMAVDNL`, `GVLSGEFLK`, `RWIGAILCF`, `SIETETTIEY`, `CPEGIILRL`, `SIETETTIRY`) | Reemplazar por `<PEPTIDE_LEAD>`, `<PEPTIDE_BACKUP_1>`, etc. |
| Mutaciones específicas (ej. `CACNA1D-I750M`, `KCNJ5-G151E`, `ATP1A1-L104R`) | Reemplazar por `<MUT_CALCIUM_CHANNEL_A>`, `<MUT_POTASSIUM_CHANNEL_A>`, etc. |
| IC50 / Kd cuantitativos (ej. `21.8 nM`, `45.4 nM`) | Reemplazar por `STRONG_BINDER`, `MEDIUM_BINDER`, `WEAK_BINDER` |
| Scores numéricos del composite (ej. `67.6`, `74.2/100`) | Reemplazar por rangos cualitativos `MEDIUM-HIGH`, `MEDIUM` |
| Alelos HLA específicos del cocktail (ej. `HLA-A*02:01`) | OK mantener si es plural y agregado. ⚠️ No revelar el cocktail exacto |
| Cobertura LATAM exacta (62%) | OK como aproximación cualitativa ("estimated regional coverage") |
| Lista completa de los 4 candidatos del cocktail | NUNCA. Usar `<COCKTAIL_FINAL>` agregado |
| Datos de CIFs AlphaFold (pLDDT exacto, interface coverage) | NUNCA. Usar `STRUCTURE_OK_HIGH_CONFIDENCE` cualitativo |

---

## Bloque B — Datos de outreach científico

| Verificar | Acción si aparece |
|---|---|
| Nombres reales de expertos contactados | Reemplazar por roles: `un PI del lado adrenal`, `un especialista en immunopeptidomics`, `un referrer del foro de pacientes` |
| Direcciones de email reales (ej. `cgomez-sanchez@umc.edu`) | Reemplazar por `<email_anonimizado>` |
| Texto literal de respuestas de expertos | Resumir en máximo 3 líneas, omitir nombre. Foco en la crítica técnica, no en quién la dijo |
| Estado del tracker (`responded_with_technical_concerns`) | OK como categoría, NO citar al experto específico |
| Listas de los 18-20 científicos a contactar | NUNCA enviar la lista completa |
| Borradores de email completos con destinatario real | Sanitizar destinatario antes de pegar |

---

## Bloque C — Datos de IP y legal

| Verificar | Acción si aparece |
|---|---|
| Cualquier contenido de `IP_REGISTROS/02_CONFIDENCIAL_TRADE_SECRET/` | NUNCA compartir |
| Cualquier contenido de `IP_REGISTROS/01_IP_LEGAL/INVENTION_RECORDS/` | NUNCA compartir (registros firmados) |
| Hashes o paths a archivos `.ots` | NUNCA compartir |
| PDFs firmados de invención | NUNCA compartir |
| Datos de cuenta USPTO, ID.me, notaría | NUNCA compartir |
| Información de pasaporte / cédula | NUNCA compartir |
| Referencias a próximas patentes o trámites de IP | OK solo a nivel cualitativo abstracto ("intellectual property filings") |

---

## Bloque D — Credenciales y rutas

| Verificar | Acción si aparece |
|---|---|
| Cualquier API key (NVIDIA, NCBI, Kaggle, HuggingFace, OpenAI, Anthropic) | NUNCA compartir |
| Contenido literal de `.env` | NUNCA compartir |
| Connection strings de bases de datos | NUNCA compartir |
| Paths absolutos a carpetas personales del usuario (`C:\Users\USUARIO\...`) | Reemplazar por `<USER_HOME>` |
| Tokens de Gmail, Outlook u otros | NUNCA compartir |

---

## Bloque E — Código sensible

| Verificar | Acción si aparece |
|---|---|
| Algoritmos completos del pipeline core (`multiagente_conn/`) | NUNCA mandar archivos completos. Solo descripciones de alto nivel |
| Lógica de scoring del composite (`composite_scorer.py`) | OK mandar la estructura sin los pesos y constantes específicos |
| Datasets de mutaciones expandidas (`inputs_expanded/`) | NUNCA mandar la lista completa |
| Tablas internas de candidatos con ranking | NUNCA. Mandar solo categorías agregadas |

---

## Bloque F — Información médica privada

> Aunque CONN-CURE no maneja PHI directamente, el usuario es paciente
> de hiperaldosteronismo primario. NUNCA compartir información médica
> personal del usuario con Gemini ni con ninguna IA externa.

| Verificar | Acción si aparece |
|---|---|
| Historial clínico del usuario | NUNCA compartir |
| Resultados de laboratorio personales | NUNCA compartir |
| Imágenes médicas | NUNCA compartir |
| Detalles de cirugías, medicación, dosis | NUNCA compartir |

---

## Verificación final antes de pegar

Marca las 6 casillas mentalmente:

- [ ] No hay secuencias de péptidos específicas
- [ ] No hay nombres de expertos reales
- [ ] No hay credenciales ni API keys
- [ ] No hay contenido de carpetas confidenciales
- [ ] No hay datos médicos personales del usuario
- [ ] El contenido sigue siendo útil para que Gemini critique
  (si sanitizar lo dejó vacío, no hay nada que mandar)

Si las 6 están OK → pegar a Gemini con el prompt de
`gemini_critic_master.md`.

Si alguna falla → NO mandar. Replantear qué quieres revisar.

---

## Casos especiales

### "Pero quiero que Gemini revise mi correo a Walz"

Reemplaza:
- "Walz" → "un experto en immunopeptidomics"
- "Purcell" → "un especialista en immunopeptidomics que ya respondió"
- "Grim" → "un referrer del foro de pacientes"
- Cualquier email real → `<email_anonimizado>`
- Lista de péptidos → `<COCKTAIL_FINAL>` o `<MULTI_EPITOPE_HYPOTHESIS>`

Así Gemini puede criticar tono, longitud, framing y claridad sin tener
información sensible.

### "Pero quiero que Gemini revise el composite_scorer.py"

Manda solo la descripción de alto nivel + la estructura de funciones,
NO el archivo completo con constantes y pesos. Gemini puede criticar
si la arquitectura es robusta sin conocer los números específicos.

### "Pero quiero que Gemini revise el plan de FASE N"

OK siempre que el plan no incluya:
- Lista completa de candidatos
- Decisiones que toquen IP
- Nombres reales de PIs

Resumir como "expand the project into [route_type] route, integrating
existing branches A, B, C, with safety gates X, Y, Z".
