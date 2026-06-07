# CONN-CURE v29.2 Architecture

## Objetivo

Separar generación de hipótesis de falsación:

```text
Dataset Registry
→ Factories por modalidad
→ Candidate Registry
→ Safety/Falsification Gate
→ Portfolio Report
→ Dynamic Map
```

## Factories

### Surface Target Factory

Lee:

```text
branches/theranostics/examples/real_targets.csv
```

o fallback:

```text
branches/theranostics/examples/literature_seed_targets.csv
```

### Theranostic Factory

Lee:

```text
branches/theranostics/reports/theranostic_summary.json
```

### Peptide-HLA Factory

Lee CSVs existentes:

```text
composite_wetlab_*.csv
```

Genera hipótesis `peptide_hla`, siempre AMBER si no hay evidencia de presentación natural.

## Safety/Falsification Gate

- órgano crítico alto → RED
- no superficie para ruta externa → RED
- peptide-HLA sin presentación natural → AMBER
- datos faltantes críticos → AMBER
- lab-ready automático → prohibido
