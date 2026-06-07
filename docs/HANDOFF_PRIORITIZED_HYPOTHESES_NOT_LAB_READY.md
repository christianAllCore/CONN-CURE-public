# Handoff — Hipótesis priorizadas, NO lab-ready

## Estado

Claude quedó sin tokens. Se creó una capa documental conservadora para resolver el bloqueo conceptual de “0 candidatos” sin relajar filtros ni fabricar GREEN.

## Archivos agregados / modificados

- `docs/PRIORITIZED_HYPOTHESES_NOT_LAB_READY.md`
  - Documento nuevo.
  - Mantiene explícitamente: **Candidatos seguros / lab-ready: 0**.
  - Crea una capa separada de **hipótesis priorizadas**.
  - Divide en 3 buckets:
    1. MS-testable peptide-HLA hypotheses.
    2. Diagnostic / localization hypotheses.
    3. Surfaceome / protein-in-situ hypotheses pending evidence.
  - Para cada bucket define evidencia actual, evidencia faltante, qué lo tumbaría, qué lo rescataría y riesgo principal.

- `tests/test_ui_conservative_audit.py`
  - Agregados tests para blindar que el documento:
    - existe;
    - conserva lab-ready = 0;
    - no cambia scoring;
    - no convierte AMBER/RED en GREEN;
    - no se presenta como lista final de candidatos;
    - contiene tres buckets seguros;
    - mantiene la regla de no enviar secuencias por correo abierto.

## Reglas duras vigentes

- No tocar `multiagente_conn/`.
- No tocar scoring.
- No relajar filtros para fabricar candidatos.
- No convertir hipótesis priorizadas en candidatos seguros.
- No usar lenguaje de cura, intervención confirmada, validación biológica o uso clínico.

## Próximo paso recomendado

Correr localmente:

```bat
python -m pytest tests -q
python -m py_compile branches/theranostics/fetch_hpa.py branches/theranostics/packages.py gui/discovery_map_panel.py gui/status_strip.py empaquetar.py
python empaquetar.py
```

Si los tests pasan, el proyecto queda con una respuesta honesta al “sigo sin candidatos”:

> No hay candidatos lab-ready. Sí hay hipótesis priorizadas, auditables y falsables para revisión experta.
