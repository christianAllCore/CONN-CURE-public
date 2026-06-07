# Checklist local de calidad — CONN-CURE PA GUI

## Pruebas mínimas

```bash
python -m compileall -q branches dynamic_map gui tests
python -m pytest tests -q
python -m dynamic_map.status_builder
python scripts/local_smoke_test.py
```

## Empaquetado

```bash
python empaquetar.py
```

Debe crear:

```text
dist/CONN_CURE_PA_GUI_AUDIT_YYYY-MM-DD.zip
```

El ZIP no debe contener:

```text
.env
.env.local
api_keys.json
kaggle.json
__pycache__
.pytest_cache
.claude
private_data
patient_data
raw_clinical_data
```

## Limpieza Git si ya subiste caches por error

```bash
git status
git ls-files | findstr /i "__pycache__"
git ls-files | findstr /i ".pytest_cache"
git ls-files | findstr /i ".claude"
```

Eliminar de Git solo si aparecen como tracked:

```bash
git rm -r --cached .pytest_cache
git rm -r --cached .claude
```

Para `__pycache__`, eliminar las rutas concretas que muestre `git ls-files`.

## Revisión científica mínima

Antes de enviar a terceros, abrir:

```text
docs/NO_LAB_READY_CANDIDATES_REPORT.md
docs/MANIFEST_THERANOSTICS.md
docs/RELEASE_NOTES_2026-06-07.md
```

Confirmar que todos declaran:

```text
Computational signal only — NOT biological validation.
No lab-ready candidates.
No therapeutic safe candidates.
```
