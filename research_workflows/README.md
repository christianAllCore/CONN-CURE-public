# research_workflows — Fase A

`research_workflows/` es una zona opt-in para coordinar flujos de investigación y evidencia alrededor de CONN-CURE.

## Qué es

- Infraestructura mínima para ejecutar perfiles seguros.
- Un contenedor común para `summary.json` y `evidence_ledger.csv`.
- Una capa futura de adaptadores suaves hacia módulos existentes.
- Un mecanismo para fallar suave cuando falta evidencia real.

## Qué NO es

- No reemplaza `multiagente_conn/`.
- No ejecuta el flujo base automáticamente.
- No valida laboratorio.
- No genera candidatos nuevos en Fase A.
- No descarga datasets.
- No ejecuta MS, PET, teranóstica ni ablación.
- No cambia Candidate Factory, APA Predictive Model, GUI ni Dynamic Map.

## Principio de seguridad

`lab_ready` siempre debe ser `false`.

`WEB_LAB_REVIEW_READY` no equivale a `LAB_READY`. En esta fase los perfiles no implementados devuelven `NOT_IMPLEMENTED` o `DATA_GAP_BLOCKED` y no producen evidencia científica nueva.

## Uso

```bash
python -m research_workflows.shared.profile_runner --profile BASELINE_SAFE
python -m research_workflows.shared.profile_runner --profile DATASET_HUNTER
python -m research_workflows.shared.profile_runner --profile WEBLAB_REDTEAM
```

## BASELINE_SAFE

El flujo histórico sigue externo a esta carpeta:

```bash
cd multiagente_conn
python main.py
python main.py --nuevo
python main.py --agente 1
```

`BASELINE_SAFE` solo documenta esos comandos. No los ejecuta.

## Fases futuras

- Fase B: Dataset Hunter real para un segundo dataset APA-vs-normal verificable.
- Fase C: Hypothesis Expansion + Weblab Red Team básico.
- Fase D: integración GUI, `dynamic_status` e i18n.
- Fase E: paquetes MS / PET / Theranostic / Ablation para revisión experta.

## Claims prohibidos

Las palabras restringidas se mantienen como lista de control interno, no como afirmaciones científicas. Ningún reporte base debe afirmar certeza, resultado clínico ni validación experimental.
