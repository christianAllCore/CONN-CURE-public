# Inputs expandidos para pipeline CONN-CURE

**Carpeta SEGURA**: NO toca `results/sesiones/`, NO modifica scripts existentes, NO altera el pipeline en ejecución.

**Estado**: archivo de input documentado. NO se ejecuta automáticamente.

---

## Archivos en esta carpeta

### `driver_mutations_expanded_v1.json`

**Qué es**: set expandido de mutaciones driver documentadas en literatura, para alimentar `epitope_expander.py` en una ejecución futura.

**Contenido**:
- **6 mutaciones baseline** (las que YA están en `epitope_expander.py`)
- **22 mutaciones nuevas** documentadas en literatura
- **2 genes nuevos** que NO están en pipeline actual (ATP2B3, CTNNB1)
- **Total: 28 mutaciones** (vs 6 baseline)

**Distribución por gen**:

| Gen | Baseline (pipeline actual) | Expansión nueva | Total |
|---|---|---|---|
| KCNJ5 | 2 (G151R, L168R) | 6 (T158A, E145Q, I157S, G151E, W126R, T148I⚠️) | 8 |
| CACNA1D | 2 (S410L, F747L) | 5 (G403D, P1336R, V401L, I750M, V1153A⚠️) | 7 |
| ATP1A1 | 2 (L104R, V332G) | 3 (G99R, F100L, M102L⚠️) | 5 |
| ATP2B3 | 0 (gen no cubierto) | 3 (L425R, V426G, L425_V426del 🚨) | 3 |
| CTNNB1 | 0 (gen no cubierto) | 4 (S45F, S45P, T41A, D32H⚠️) | 4 |
| **TOTAL** | **6** | **22** | **28** |

⚠️ = `status: expansion_new_unverified` → **VERIFICAR posición en UniProt antes de procesar**
🚨 = deleción → REQUIERE handling especial, NO procesa con código actual

---

## Estimación de resultados con expansión completa

| Métrica | Baseline actual | Después de ejecutar con este input |
|---|---|---|
| Mutaciones procesadas | 6 | 28 (o 24 si descartas unverified) |
| Candidatos pre-filtros | ~428 | ~1500-2000 |
| Tier 1 después de safety filters | ~3 | ~15-30 |
| Subtipos moleculares cubiertos | 3/5 | 5/5 |
| Cobertura HLA LATAM | ~63.9% | sin cambio (depende de panel HLA, no de mutaciones) |

---

## Cómo se usaría (NO ejecutar todavía)

**Opción A — Edición directa** del `tools/epitope_expander.py`:

1. Abrir `tools/epitope_expander.py`
2. Reemplazar la lista `DRIVER_MUTATIONS` con las tuplas de este JSON
3. Ejecutar: `python -m tools.epitope_expander`
4. Resultado: nuevo JSON timestamped en `results/sesiones/`
5. Después ejecutar Asistente Maestro para pasar por NetMHCpan + BLAST + etc.

**Opción B — Loader externo** (requiere script puente):

1. Crear pequeño wrapper que cargue este JSON
2. Llama a `epitope_expander` con la lista cargada
3. Resultado igual

**Cualquiera de los 2 opciones**: los JSONs viejos en `results/sesiones/` quedan intactos. Solo se agregan archivos nuevos.

---

## CHECKLIST antes de ejecutar (cuando decidas)

- [ ] Backup hecho de `results/sesiones/` (✅ usuario confirmó)
- [ ] Revisar mutaciones marcadas `_unverified`:
  - KCNJ5/T148I — verificar en UniProt si existe
  - CACNA1D/V1153A — verificar posición
  - ATP1A1/M102L — verificar posición
  - CTNNB1/D32H — verificar en literatura APA
- [ ] Decidir qué hacer con la deleción ATP2B3/L425_V426del (skip o procesar manual)
- [ ] Tiempo estimado: 50-90 min de cómputo (BLAST EBI domina)
- [ ] Recursos: conexión internet estable para BLAST EBI API
- [ ] **NO ejecutar inmediatamente antes de eventos importantes** (puede tardar)

---

## Lo que NO se ha hecho (intencional)

- ❌ NO se modificó `epitope_expander.py`
- ❌ NO se modificó ningún script del pipeline
- ❌ NO se ejecutó ningún cómputo
- ❌ NO se tocaron archivos en `results/sesiones/`
- ❌ NO se cambió el GUI ni el Asistente Maestro

**Solo se creó este archivo de input documentado como referencia futura.**

---

## Referencias bibliográficas (mutaciones documentadas en literatura pública)

- Choi M et al. 2011 Science — descubrimiento KCNJ5 G151R, L168R
- Azizan EA et al. 2013 Nat Genet — CACNA1D mutations (G403D, P1336R), ATP1A1 L104R
- Beuschlein F et al. 2013 Nat Genet — ATP1A1 mutation spectrum
- Scholl UI et al. 2013 Nat Genet — CACNA1D additional mutations, ATP2B3 deletions
- Akerstrom T et al. 2014 PLoS One — KCNJ5 mutation spectrum review
- Fernandes-Rosa FL et al. 2014 Hypertension — comprehensive mutation review
- Akerstrom T et al. 2016 Sci Rep — CTNNB1 mutations in APA

Todas estas referencias son PÚBLICAS. Las mutaciones específicas también son públicas (literatura biomédica indexada en PubMed).
