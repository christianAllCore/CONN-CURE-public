# V35 Project Audit Report

Generado: 2026-06-08T21:28:57

## Resumen

- PASS: 12
- WARN: 0
- FAIL: 0

## Hallazgos

### PASS — GUI_HELP_V343

**Ayuda explícita activa**

CONN_CURE_GUI.py contiene V34.3.

### PASS — GUI_LEGACY_HELP_DISABLED

**Ayudas viejas desactivadas**

No hay activaciones antiguas sin comentar.

### PASS — GUI_CANDIDATE_CANONICAL

**Candidate Factory GUI canónica**

Parche V35 activo.

### PASS — LAB_TEST_NOT_ALLOWED

**LAB-TEST-CANDIDATE no permitido**

Vocabulario más conservador.

### PASS — TOP_FACTORY_FORBIDDEN

**Top-level bloquea lab-ready**

FORBIDDEN_AUTOMATIC_STATUS presente.

### PASS — STATUS_BUILDER_PORTABLE

**status_builder portable**

Admite rutas locales/env.

### PASS — PEPTIDE_FACTORY_PORTABLE

**peptide_hla_factory portable**

Admite CONN_CURE_RISK_RESULTS.

### PASS — OUTPUT_DYNAMIC_STATUS

**Existe dynamic_status**

dynamic_map\dynamic_status.json

### PASS — OUTPUT_LEGACY_CANDIDATE_JSON

**Existe legacy_candidate_json**

candidate_factory\results\candidate_portfolio.json

### PASS — OUTPUT_CANONICAL_CANDIDATE_SUMMARY

**Existe canonical_candidate_summary**

branches\candidate_factory\reports\candidate_factory_summary.json

### PASS — OUTPUT_CANONICAL_CANDIDATE_CSV

**Existe canonical_candidate_csv**

branches\candidate_factory\reports\candidate_factory_portfolio.csv

### PASS — COMPILEALL

**Compilación Python OK**

compileall no reportó errores.
