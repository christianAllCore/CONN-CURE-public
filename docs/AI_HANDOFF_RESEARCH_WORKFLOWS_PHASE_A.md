# Handoff — Research Workflows Fase A

## 2026-06-09 - GPT: Fase A research_workflows scaffold

Implementado núcleo mínimo opt-in `research_workflows/`.

### Qué se creó

- `research_workflows/README.md`
- `research_workflows/__init__.py`
- `research_workflows/shared/__init__.py`
- `research_workflows/shared/constants.py`
- `research_workflows/shared/guards.py`
- `research_workflows/shared/schema.py`
- `research_workflows/shared/evidence_ledger.py`
- `research_workflows/shared/status.py`
- `research_workflows/shared/adapters.py`
- `research_workflows/shared/profile_runner.py`
- 8 perfiles JSON en `research_workflows/profiles/`
- `research_workflows/reports/evidence_ledger.csv`
- `research_workflows/reports/summary.json`
- `tests/test_research_workflows_core.py`

### Reglas mantenidas

- `multiagente_conn/` intacto.
- `branches/` intacto.
- GUI intacta.
- `dynamic_map/` intacto.
- No evidencia nueva generada.
- No candidatos nuevos generados.
- `lab_ready` forzado a `False` por `guards.py`.
- Los perfiles no implementados devuelven `NOT_IMPLEMENTED` o `DATA_GAP_BLOCKED`.

### Limitación de esta sesión

La implementación se hizo vía conector GitHub, no en un clon local. Por eso no se pudo ejecutar realmente `pytest tests -q` ni los comandos CLI. Los tests y comandos quedaron preparados para ejecución local por Codex/Claude.

### Siguiente paso

FASE B: Dataset Hunter real. Debe convertir un dataset APA-vs-normal verificable en `log2FC` por gen y alimentar `branches/apa_predictive_model/examples/second_apa_dataset.csv` solo con valores reales.
