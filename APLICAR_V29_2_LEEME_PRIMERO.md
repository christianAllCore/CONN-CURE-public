# CONN-CURE v29.2 Full Pack

## Qué agrega

- Candidate Factory por modalidad.
- Dataset Registry.
- Evidence Memory.
- Safety/Falsification Gate.
- Reporte CSV/JSON/Markdown.
- Integración runtime con `dynamic_status.json`.
- GUI standalone.
- Panel GUI opcional dentro de `CONN_CURE_GUI.py`.
- Parches opcionales de textos y memoria.
- Tests mínimos.
- BATs para ejecutar todo.

## Instalación

1. Cierra la GUI.
2. Haz backup o commit.
3. Descomprime el ZIP en la raíz de `CURE-CONN`.
4. Ejecuta:

```bat
run_v29_2_all.bat
```

## Refrescar evidencia opt-in

```bat
run_v29_2_refresh_data_and_factory.bat
```

## Aplicar parches opcionales

```bat
run_v29_2_apply_optional_patches.bat
```

## GUI

Standalone:

```bat
run_v29_2_standalone_gui.bat
```

Integrada:

```bat
run_v29_2_apply_optional_patches.bat
python CONN_CURE_GUI.py
```

## Salidas

- `candidate_factory/results/candidate_registry.csv`
- `candidate_factory/results/candidate_portfolio.json`
- `candidate_factory/results/candidate_portfolio.md`
- `docs/V29_CANDIDATE_FACTORY_REPORT.md`
- `data_registry/dataset_status.json`
- `evidence_memory/manifest.json`

## Estados

- RED
- AMBER_HYPOTHESIS
- GREEN_COMPUTATIONAL
- EXPERT_REVIEW_READY

Automático:

- LAB_READY = 0
- THERAPEUTIC_READY = 0
- CLINICAL_READY = 0
