# CONN-CURE — Patch Fase 2 Científica

Este paquete agrega la siguiente fase después del P0 operativo:

1. Matriz de rescate por candidato.
2. Expansión computacional de blancos de superficie / GPCR / transportadores / receptores internalizantes.
3. Plan de segundo dataset APA/ZG/ZF.
4. Requisitos concretos de Dimensión 5.
5. Script BAT para correr esta fase localmente.

No afirma cura, no cambia `multiagente_conn/`, no genera protocolos wet-lab accionables y no modifica secretos.

## Copiar en

```text
C:\DATA_LEAD_EC\PA_GUI\
```

Debe quedar:

```text
C:\DATA_LEAD_EC\PA_GUI\branches\theranostics\rescue_matrix.py
C:\DATA_LEAD_EC\PA_GUI\branches\theranostics\surfaceome_expansion.py
C:\DATA_LEAD_EC\PA_GUI\tests\test_phase2_scientific.py
C:\DATA_LEAD_EC\PA_GUI\docs\RESCUE_MATRIX.md
C:\DATA_LEAD_EC\PA_GUI\docs\DIMENSION5_REQUIREMENTS.md
C:\DATA_LEAD_EC\PA_GUI\docs\SECOND_DATASET_SEARCH.md
C:\DATA_LEAD_EC\PA_GUI\docs\SURFACEOME_EXPANSION_PLAN.md
C:\DATA_LEAD_EC\PA_GUI\scripts\run_phase2_scientific.bat
```

## Probar

```bat
cd C:\DATA_LEAD_EC\PA_GUI
scripts\run_phase2_scientific.bat
```

O manualmente:

```bat
python -m branches.theranostics.rescue_matrix
python -m branches.theranostics.surfaceome_expansion
python -m pytest tests -q
python -m compileall -q branches dynamic_map gui tests
python -m dynamic_map.status_builder
```

## Resultado esperado

Se generan o actualizan:

```text
docs\RESCUE_MATRIX.md
docs\SURFACEOME_EXPANSION_PLAN.md
branches\theranostics\reports\rescue_matrix.csv
branches\theranostics\reports\surfaceome_expansion_priorities.csv
```

## Interpretación

Esta fase no busca "forzar GREEN". Busca ampliar el universo de blancos y decir, con trazabilidad, qué dato rescata o mata cada hipótesis.
