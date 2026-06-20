# CONN-CURE PA GUI

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> Plataforma **in silico** para exploración, falsación y priorización de hipótesis computacionales en Adenoma Productor de Aldosterona (APA / Síndrome de Conn).  
> **No es validación biológica, no es recomendación clínica, no contiene candidato terapéutico lab-ready y no afirma cura.** Ver [DISCLAIMER.md](DISCLAIMER.md).

## 🤝 Colaboración abierta (open science)

Este es un proyecto **abierto**: expertos de cualquier disciplina pueden ayudar a
mejorarlo. **No se edita el repo directamente** — el flujo seguro es:

1. Hacé un **fork** (tu copia) → 2. trabajá en una rama → 3. abrí un **Pull Request**
→ 4. un mantenedor lo revisa y lo integra si encaja.

Antes de empezar, leé **[CONTRIBUTING.md](CONTRIBUTING.md)** (incluye las reglas duras:
nada de "cura/validado/lab-ready", todo hipótesis para revisión experta) y el
**[Código de Conducta](CODE_OF_CONDUCT.md)**. Reportes de seguridad: **[SECURITY.md](SECURITY.md)**.
Licencia: **[Apache-2.0](LICENSE)**.

## Estado científico actual

La versión actual del proyecto está orientada a **descartar falsos positivos** y separar claramente:

- hipótesis diagnósticas / localización;
- delivery dirigido;
- silenciamiento;
- ablación / “misil” terapéutico;
- Peptide-HLA como rama exploratoria AMBER hasta inmunopeptidómica MS.

El reporte principal de seguridad científica es:

```text
docs/NO_LAB_READY_CANDIDATES_REPORT.md
```

Conclusión actual:

```text
0 candidatos terapéuticos seguros.
0 candidatos lab-ready / primarios.
Hay hipótesis diagnósticas AMBER y comparadores.
La siguiente barrera es validación tisular/proteica y experimental.
```

## Punto de entrada

Ejecutar únicamente:

```bash
python CONN_CURE_GUI.py
```

o en Windows:

```bat
INICIAR_GUI.bat
```

`CONN_CURE_GUI.py` solo inicia la interfaz. No debe modificar directamente `multiagente_conn/`.

## Ramas principales

```text
branches/theranostics/          Motor teranóstico y falsación por modalidad
branches/peptide_hla/           Gate de presentación natural / política AMBER hasta MS
dynamic_map/                    Estado dinámico y mapa visual
safety_gates/                   Gates de seguridad generales
docs/                           Manifiestos, reportes y decisiones
tests/                          Pruebas automáticas
```

## Comandos de validación local

Desde la raíz del proyecto:

```bash
python -m pytest tests -q
python -m compileall -q branches dynamic_map gui tests
python -m dynamic_map.status_builder
```

Smoke test GUI:

```bash
python scripts/local_smoke_test.py
```

En Windows también puede ejecutarse:

```bat
scripts\limpiar_y_probar_local.bat
```

## Comandos teranósticos principales

```bash
python -m branches.theranostics.fetch_gtex
python -m branches.theranostics.fetch_uniprot
python -m branches.theranostics.geo_apa
python -m branches.theranostics.report
python -m dynamic_map.status_builder
```

Ver inventario detallado:

```text
docs/MANIFEST_THERANOSTICS.md
```

## Política de interpretación

- `GREEN` significa que pasó filtros computacionales actuales.
- `GREEN` **no** significa lab-ready.
- `AMBER` significa hipótesis que requiere evidencia adicional.
- `RED` significa bloqueo por seguridad, falta de ventana molecular o falta de factibilidad.
- Peptide-HLA permanece AMBER hasta evidencia directa de inmunopeptidómica / MS.
- Teranóstica requiere ventana APA vs ZG/ZF, bajo off-target, proteína real, superficie/accesibilidad y ligando funcionalmente seguro.

## Archivos que no deben subirse

El repositorio no debe incluir:

```text
.env
.env.local
api_keys.json
kaggle.json
__pycache__/
.pytest_cache/
.claude/
backups/
private_data/
patient_data/
raw_clinical_data/
*.zip
*.log
```

Use:

```bash
python empaquetar.py
```

para crear un ZIP auditable y limpio.

## Advertencia científica

CONN-CURE es una plataforma computacional de hipótesis.  
Cualquier candidato requiere revisión experta, validación experimental, cumplimiento ético/regulatorio y análisis clínico independiente.
