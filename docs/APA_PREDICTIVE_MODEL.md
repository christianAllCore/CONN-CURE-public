# APA Predictive Model — capa de re-ranking COMPUTACIONAL

> Señal in silico, hypothesis-generating. **NO valida para laboratorio.** Reordena,
> fortalece o debilita hipótesis de candidatos. Estado máximo: GREEN_COMPUTATIONAL /
> EXPERT_REVIEW_READY. Nunca asigna lab-ready. No cambia los gates científicos.

## Qué es
Un modelo **transparente** (regresión logística **regularizada L2**) que separa
**APA** de **tejido adrenal normal** (zona glomerulosa / fasciculata) usando
GSE64957, con **validación leave-one-patient-out** (sin fuga entre zonas del mismo
paciente). A propósito simple y defendible — pocas muestras → nada de deep learning.

## Resultado actual (GSE64957, Conn's)
- 14 APA vs 27 normal (ZG/ZF), 14 pacientes, 12 genes-semilla.
- **CV AUC (leave-one-patient-out) ≈ 0.90**, accuracy ≈ 0.83.
- Gen que más separa APA: **CYP11B2 (+0.91)** — la aldosterona sintasa, marcador
  definitivo: el modelo lo descubre solo (sanidad biológica). **CACNA1D (−0.41)**
  sale negativo (baja en APA vs ZG/ZF), coherente con que theranostics no le hallaba
  ventana.

## Los 6 ejes por candidato
1. **APA specificity** — del coeficiente del modelo (positivo = up en APA).
2. **Normal-adrenal penalty** — ¿también alto en adrenal normal? (GTEx/real_targets).
3. **Whole-body off-target penalty** — corazón/riñón/hígado/CNS (GTEx).
4. **Cross-dataset consistency** — `confirmed` / `discordant` / `weak` /
   `not_available`. Compara la dirección APA-vs-normal con un 2º dataset
   independiente (ver abajo). Sin 2º dataset = `not_available` (honesto).
5. **Model importance** — |coef|: ¿el modelo realmente usa ese gen?
6. **Candidate validation score** (0-100) + **final_status** + siguiente evidencia.

Estados: RED / AMBER-HYPOTHESIS / GREEN-COMPUTATIONAL / EXPERT-REVIEW-READY. lab_ready
siempre False.
- **Superficie**: `confirmed` (HPA plasma membrane) > `annotated` (anotación del
  target, HPA no la caracteriza) > `unknown` > `no` (intracelular).
- **GREEN-COMPUTATIONAL** exige superficie **confirmed** (HPA) + off-target bajo +
  adrenal normal no-alto + sin discordancia (raro a propósito).
- **EXPERT-REVIEW-READY** admite superficie **annotated**, pero deja la confirmación
  IHC/HPA como evidencia faltante (caso HTR4: condicionado, no confirmado).

## 2º dataset (cross-dataset consistency)
```
python -m branches.apa_predictive_model --second-template   # crea plantilla
# llenar examples/second_apa_dataset.csv con log2FC APA-vs-normal de OTRO estudio
python -m branches.apa_predictive_model                      # re-corre con consistencia
```
Cuando el 2º dataset existe, el eje cambia de `not_available` a `confirmed`
(misma dirección) / `discordant` (opuesta). Discordante baja el estado (no puede
ser GREEN/EXPERT) — detecta señales de un solo dataset (sesgo/sonda defectuosa).

## Uso (re-ejecutable)
```
python -m branches.apa_predictive_model
```
Salidas en `branches/apa_predictive_model/reports/` (gitignored, se regeneran):
- `apa_model_summary.json`
- `apa_model_candidate_validation.csv`
- `apa_model_report.html`

También accesible en la GUI: Mapa → Teranóstica → Centro de Procesos →
"7. Re-ranking predictivo APA". Se integra como **submódulo de Candidate Factory**
en `dynamic_status.json` (sin tocar el layout del mapa).

## Lo que el modelo SÍ y NO puede decir
- ✅ "Este candidato es más/menos compatible con firma APA vs normal."
- ✅ "Este candidato tiene riesgo de aparecer en tejido sano / no es específico."
- ✅ Sube/baja prioridad de hipótesis.
- ❌ NO: "funciona en laboratorio", "el péptido se presenta en HLA", "está en
  superficie real", "el radiofármaco se unirá en tejido". Para eso sigue faltando
  MS / IHC / proteína / tejido APA / revisión experta.

## Limitaciones (explícitas)
Single dataset, microarray, n pequeño. Modelo lineal transparente. Es una capa de
**re-ranking computacional**, no validación biológica. El siguiente salto NO es más
cómputo: es evidencia externa (2º dataset APA, IHC, MS, revisión experta).
