# Release notes — CONN-CURE PA GUI audit package

Fecha: 2026-06-07  
Estado: Post-falsación estricta / rama teranóstica auditable

## Resumen

Esta versión consolida la rama teranóstica como motor de falsación computacional, no como generador de claims terapéuticos.

Resultado científico actual:

```text
0 candidatos terapéuticos seguros.
0 candidatos lab-ready / primarios.
Hipótesis diagnósticas AMBER.
Comparadores documentados.
Peptide-HLA AMBER hasta inmunopeptidómica MS.
```

## Cambios principales

- Separación de estados por modalidad:
  - imaging
  - delivery
  - silencing
  - ablation
- Bloqueo de agonistas para terapia.
- Penalización de crossfire físico para emisores beta de largo alcance.
- Bloqueo de silenciamiento intracelular sin co-blanco de superficie.
- Peptide-HLA queda AMBER sin presentación natural demostrada por MS.
- Se documenta que CYP11B2 es firma APA fuerte, pero no blanco superficial directo.
- Se degrada MC2R a hipótesis diagnóstica AMBER, no lead terapéutico.
- Se crea reporte honesto: `docs/NO_LAB_READY_CANDIDATES_REPORT.md`
- Se mantiene manifiesto auditable: `docs/MANIFEST_THERANOSTICS.md`

## Validación local esperada

```bash
python -m pytest tests -q
python -m compileall -q branches dynamic_map gui tests
python -m dynamic_map.status_builder
python scripts/local_smoke_test.py
python empaquetar.py
```

## Barreras pendientes

- Dimensión 5: proteína in situ / IHC / fracción CYP11B2+.
- Segundo dataset APA/ZG/ZF independiente.
- Validación de ligando real, no solo conceptual.
- Dominio extracelular, internalización y retención.
- LC-MS/MS para Peptide-HLA.
- Radioquímica y contraste real si se avanza a imagen molecular.

## Advertencia

Este paquete es de investigación computacional. No contiene un candidato listo para uso clínico ni para laboratorio sin revisión experta.
