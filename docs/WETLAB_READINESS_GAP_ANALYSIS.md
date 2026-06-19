# WET-LAB READINESS — ¿Qué falta para que el resultado sea tomado en serio por un wet-lab (y no se "caiga")?

> Documento COMPUTACIONAL, hypothesis-generating, NO clínico, NO validado.
> Para revisión experta. No contiene protocolos, dosis ni síntesis.
> Generado 2026-06-11 (Claude, `AI_MODE=CLAUDE_SOLO`).

> **ACTUALIZACIÓN 2026-06 (de-risk audit):** la `single_dataset_fragility` que abajo
> debilitaba a *todos* los candidatos por igual **ya NO aplica a los triple-confirmados.**
> Hay 3 datasets independientes ACTIVOS (GSE64957 + GSE156931 + GSE60042); HTR4, MC2R,
> CYP11B2 y KCNJ5 replican dirección en los 3 (`triple_confirmed`), mientras CACNA1D y
> AGTR1 son DISCORDANTES (descartados). Veredicto de gasto vigente:
> `docs/WETLAB_SPEND_DECISION_MATRIX.md` (HTR4 = único que justifica el experimento
> barato IHC primero; ningún piloto pagado caro todavía; lab_ready=False).

---

## 0. Encuadre honesto (no negociable)

Ningún paso de software vuelve un candidato "lab-ready". El objetivo de este
proyecto **no** es "no fallar en wet-lab" — eso no existe en este campo. El objetivo
es **fallar menos tontamente**: bajar la tasa típica de fracaso (~90% de hipótesis
in-silico que no se reproducen) a un rango más razonable (~30–50%) **antes** de
gastar una oportunidad experimental cara. (Ver `memory/project_risk_calibration_framing.md`.)

"Que el wet-lab no se caiga" se traduce, en términos operativos, a tres cosas:

1. Que la hipótesis que llegue al banco **ya haya sobrevivido a un intento serio de
   refutarla in silico** (no llevar al lab algo que un dataset público ya desmiente).
2. Que la **pregunta experimental** esté bien definida y sea **falsable y barata
   primero** (no diseñar un experimento caro para algo que un paso barato hubiera
   descartado).
3. Que el experto correcto (no "un adrenal-only", ver regla #7 de `AI_DECISIONS.md`)
   reciba material que **no sobre-afirme** y que enmarque la incertidumbre.

Estas tres cosas ahora tienen soporte computacional re-ejecutable (ver §4).

---

## 1. Estado real de la evidencia HOY

| Capa de evidencia | ¿La tenemos? | Fuente en el repo |
|---|---|---|
| Binding/procesamiento péptido-HLA (predictores) | Sí (soporte, AMBER) | `multiagente_conn/` + Risk Calibration |
| Modelo APA-vs-normal transparente (re-ranking) | Sí (CV AUC ~0.90) | `branches/apa_predictive_model/` |
| Diferencial APA vs adrenal normal (ZG/ZF) | Sí (1 dataset: GSE64957) | `branches/theranostics/geo_apa.py` |
| Co-expresión con el eje CYP11B2 | Sí (nuevo) | `branches/coexpression_hypothesis/` |
| Localización subcelular (UniProt) | Sí | `branches/theranostics/fetch_uniprot.py` |
| Superficie confirmada por HPA (proteína) | Parcial (3/12 genes) | `branches/theranostics/fetch_hpa.py` |
| Expresión whole-body / off-target (GTEx) | Sí (bulk) | `branches/theranostics/fetch_gtex.py` |
| **2do dataset APA independiente** | **NO** | brecha real (no hay uno limpio online) |
| **IHC de superficie en tejido APA** | **NO** | requiere patología |
| **Contraste proteína in-situ por zona** | **NO** | Dimensión 5 (espera datos Gomez-Sanchez) |
| **MS-inmunopeptidómica en APA con HLA tipado** | **NO** | requiere LC-MS + tejido (Arie Admon) |
| **Tipado HLA del tejido/paciente** | **NO** | requiere muestra clínica |

**Conclusión:** el cuello de botella ya **no es más cómputo**. Es **evidencia
externa**. Las cuatro últimas filas son lo que separa "hipótesis priorizada" de
"resultado que un wet-lab tomaría en serio".

---

## 2. Las brechas, en orden de COSTO CRECIENTE (cheapest-first)

El principio para "que el wet-lab no se caiga" es resolver primero lo barato que
puede **matar** la hipótesis. No tiene sentido pagar MS si un dataset público
gratis ya la desmiente.

### Brecha 1 — Réplica en un 2do dataset APA independiente  ⟵ *lo más barato*
- **Qué responde:** ¿la señal APA-vs-normal se **replica** o fue un artefacto de
  GSE64957 (microarray, n pequeño, un solo estudio)?
- **Por qué importa para no caerse:** hoy **ninguna** hipótesis sobrevive del todo
  al escrutinio adversarial porque *todas* están debilitadas por `single_dataset_fragility`
  (ver `branches/adversarial_falsifier/`). Un 2do dataset es lo único que puede
  pasar varias hipótesis de "WEAKENED" a "SURVIVES-SCRUTINY".
- **Qué hay:** scout online ya buscó (`fetch_second_dataset.py`); no hay un
  APA-vs-adrenal-normal limpio disponible — la mayoría son tumores adrenocorticales
  amplios o miRNA. Es una brecha de **dato**, no de software.
- **Costo:** bajo (curaduría bioinformática de datos públicos / colaborador con un
  set propio). **Revisor:** bioinformático / curador GEO-APA.

### Brecha 2 — Contraste real vs adrenal normal (ventana)
- **Qué responde:** ¿hay una **ventana** de expresión APA vs corteza adrenal sana,
  o el blanco se enciende también en glándula normal (caso MC2R, receptor ACTH)?
- **Por qué importa:** sin ventana, cualquier modalidad de localización/terapia
  fracasa por falta de contraste. El bulk RNA **diluye** la señal de la zona
  glomerulosa; la proteína in-situ por zona la rompe (Dimensión 5).
- **Qué hay:** esquema/plantilla/importador listos (`dimension5_adrenal.py`); falta
  el dato real (Gomez-Sanchez). **Revisor:** patología adrenal zona-específica.

### Brecha 3 — Confirmación de superficie por IHC
- **Qué responde:** ¿la proteína está realmente en la **membrana plasmática** del
  tejido APA (accesible) o es intracelular (no accesible a modalidades de superficie)?
- **Por qué importa:** HPA sólo confirma 3/12 a nivel proteína; el resto es
  "anotado" (no confirmado) o intracelular. GREEN-COMPUTACIONAL exige superficie
  **confirmada**, no anotada.
- **Costo:** medio (IHC dirigida). **Revisor:** patología / inmunohistoquímica.

### Brecha 4 — MS-inmunopeptidómica + tipado HLA  ⟵ *lo más caro / definitivo para péptido-HLA*
- **Qué responde:** ¿el péptido se **presenta de forma natural** en APA? (la mayoría
  de péptidos HLA predichos **no** se detectan — feedback Arie Admon).
- **Por qué importa:** es la única evidencia que vuelve GREEN la vía péptido-HLA.
  Sin ella, los predictores son sólo soporte (AMBER por diseño, regla #12).
- **Costo:** alto (LC-MS de calidad + tejido APA + HLA tipado). **Revisor:**
  inmunopeptidómica por espectrometría de masas.

---

## 3. Checklist de revisión experta (qué adjuntar / qué preguntar)

Para que un experto considere los resultados (sin que el outreach se "caiga"):

- [ ] Enmarcar TODO como *hypothesis-generating in silico* (sin "vaccine/cure/
      treatment/validated/proven" — regla #9).
- [ ] Presentar la **pregunta** falsable, no el "candidato validado".
- [ ] Mostrar que la hipótesis **sobrevivió a un intento de refutarla** (adjuntar
      el reporte del agente adversarial, no sólo el score positivo).
- [ ] Llevar la **pregunta más barata primero** (réplica en 2do dataset / contraste),
      no el experimento caro.
- [ ] Adjuntos sólo genéricos en primer contacto (BRIEF/ABSTRACT; regla #8). NUNCA
      secuencias/IC50/scores en correo abierto.
- [ ] Dirigir a MS-inmunopept experts para presentación; a patología para superficie/
      contraste; NO a adrenal-only para "validar la idea" (regla #7).
- [ ] Tono de incertidumbre, no interrogatorio (regla #4).

---

## 4. Soporte computacional nuevo (re-ejecutable) para este documento

Tres ramas-agente aditivas (no tocan `multiagente_conn/` ni el composite_scorer)
hacen operativa esta lógica y se pueden re-correr desde la pestaña **🧩 Roles**:

| Agente | Qué hace | Comando |
|---|---|---|
| 🧠 **Hypothesis Expander** | co-expresión con el eje CYP11B2 → nuevas hipótesis priorizadas | `python -m branches.coexpression_hypothesis` |
| ⚔️ **Adversarial Falsifier** | intenta refutar cada hipótesis; declara cuál sobrevive | `python -m branches.adversarial_falsifier` |
| 🧭 **Wet-lab Readiness** | qué evidencia externa falta + pregunta más barata primero | `python -m branches.wetlab_readiness` |

**Resultado actual (real, sobre GSE64957) — coherente con la historia del proyecto:**
- Expander: **MC2R, HTR4, KCNJ5** son las hipótesis más ligadas al eje de
  aldosterona-sintasa (re-descubre HTR4/MC2R sin sesgo manual).
- Adversarial: **0 sobreviven limpio**; **HTR4 y LHCGR** quedan sólo *debilitadas*
  (las demás refutadas) — y *todas* arrastran `single_dataset_fragility`.
- Readiness: **HTR4 (luego LHCGR)** = `NEEDS-EXTERNAL-EVIDENCE`; la **pregunta más
  barata primero** para casi todas es *"¿se replica en un 2do dataset APA
  independiente?"*.

El sistema converge, por tres caminos distintos, en la misma conclusión honesta:
**el primer paso para que un wet-lab no se caiga es conseguir un 2do dataset APA
independiente; luego superficie (IHC) y contraste; y la presentación natural (MS)
sólo después.** Ninguna hipótesis es lab-ready, por diseño.

---

## 4b. "Pocos candidatos / scores bajos" — qué se corrigió (2026-06-11)

El usuario notó que el pipeline llegaba con **muy pocos candidatos y scores bajos**.
Causa real (dos defectos de diseño, no falta de evidencia), corregidos SIN inflar
nada ni relajar gates:

1. **Aplanamiento por el caveat de dataset único.** El agente adversarial penalizaba
   a *todos* los candidatos por igual con "fragilidad de un solo dataset" → nadie
   sobrevivía. Esa limitación es del **dataset entero** (afecta a todos por igual),
   no de cada candidato: ahora es un **caveat GLOBAL** que no cambia el ranking
   relativo. Sólo una *discordancia real* entre datasets refuta a un candidato.
   Resultado: emerge una lista corta real (HTR4 lead, LHCGR superviviente).

2. **Score que sólo restaba.** El readiness sólo descontaba por evidencia que le
   falta a todos → todos quedaban bajos. Ahora hay un **lead_priority_score (0-100)**
   que combina evidencia A FAVOR (co-expresión con el eje) con la supervivencia a la
   refutación, separando de verdad a los líderes. Es **prioridad para revisión
   experta, NO probabilidad de éxito ni lab-readiness**. Distingue debilitadores
   *blandos* (superficie anotada → resoluble con IHC) de *riesgos duros* (ubicuidad /
   off-target). Con esto **HTR4 = LEAD-FOR-REVIEW (≈44)**, claramente separado, y
   MC2R queda *deferido* pese a su altísima co-expresión porque enciende también la
   adrenal normal (sin ventana) — exactamente la conclusión experta documentada.

3. **Más candidatos (universo más amplio).** Para "pocos candidatos" la vía honesta
   es ampliar el universo más allá de los 12 genes-semilla. Se implementó el
   **barrido GENOME-WIDE** (`--fetch-platform --genome-wide`): descarga (opt-in) la
   anotación completa de GPL10739 (242k probes → 20 438 genes) y co-expresa **todo el
   transcriptoma** con el eje CYP11B2. Devuelve **40 candidatos NUEVOS** fuera de la
   semilla (p.ej. ATP2B3 —driver APA conocido, sanidad biológica—, SLC24A3, CALN1,
   PRKCH, MCTP2: un clúster coherente de señalización de calcio). Siguen siendo
   **correlación, no presentación**: entran al mismo embudo de evidencia externa.

> Importante: nada de esto sube el *techo* de confianza (sigue sin haber lab-ready).
> Mejora la **separación** y la **justificación** del ranking, y **amplía el embudo**
> de hipótesis. Un experto premia un shortlist defendible + un siguiente experimento
> barato y claro, no un número alto sin evidencia.

---

## 5. Límite honesto (repetir siempre)

No existe un "modelo 100% fiable / seguro para laboratorio". Este sistema entrega
**hipótesis priorizada y de-riesgada para revisión experta**, nunca "validado". La
vía a más confianza es **evidencia externa** (2do dataset → IHC → contraste → MS),
no una bandera de software.
