# Aplicar CONN-CURE v29.3 — MC2R Functional Risk Gate

## Qué hace

Este parche agrega un gate funcional para MC2R.

Si MC2R aparece como:

```text
GREEN_COMPUTATIONAL
```

lo baja a:

```text
AMBER_HYPOTHESIS
```

hasta resolver riesgo funcional endocrino/adrenal.

## Cómo aplicar

1. Descomprime este ZIP sobre la raíz de `CURE-CONN`.
2. Ejecuta:

```bat
run_v29_3_MC2R_gate.bat
```

## Resultado esperado

Si MC2R era el único verde:

```text
GREEN_COMPUTATIONAL: 0
AMBER_HYPOTHESIS: 17
RED: 15
LAB_READY: 0
```

## Archivos agregados/modificados

```text
candidate_factory/functional_risk_gate.py
candidate_factory/safety_falsification_gate.py
scripts/v29_3_update_dynamic_status_runtime.py
tests/test_candidate_factory_v29_3.py
docs/V29_3_MC2R_FUNCTIONAL_RISK_GATE.md
run_v29_3_MC2R_gate.bat
```

## Nota

Esto no elimina MC2R. Lo conserva como hipótesis fuerte pero no resuelta.
