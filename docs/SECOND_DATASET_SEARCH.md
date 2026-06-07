# Segundo dataset APA/ZG/ZF — Plan de búsqueda y falsación

## Objetivo

No buscar confirmar hipótesis. Buscar destruirlas.

Preguntas:

```text
¿MC2R sobrevive en otra cohorte?
¿GIPR/HTR4/LHCGR son subgrupos o ruido?
¿CACNA1D sigue sin ventana?
¿CYP11B2 sigue firma fuerte pero no superficie?
¿Aparece un nuevo blanco de superficie no incluido en los 12 genes semilla?
```

## Criterios del dataset

Priorizar datasets con:

```text
APA
zona glomerulosa normal
zona fasciculata normal
normal adrenal
mutación KCNJ5/CACNA1D/ATP1A1 si existe
CYP11B2+ / APCC si existe
RNA-seq o microarray con metadatos claros
```

## Fuentes a buscar

```text
GEO
ArrayExpress / Expression Atlas
SRA
literatura APA transcriptomics
single-cell adrenal
spatial transcriptomics adrenal/APA
proteomics adrenal/APA
```

## Integración esperada

El dataset debe transformarse a una tabla con:

```text
gene
apa_expression
zg_expression
zf_expression
normal_adrenal_expression
apa_vs_zgzf_log2fc
platform
cohort
source_accession
```

## Regla de falsación

```text
log2FC APA vs max(ZG,ZF) < 0.5  => no PRIMARY
normal adrenal high             => no imaging GREEN
vital organ high                => therapy RED
dataset conflict                => AMBER until resolved
```

## Entregable

Crear:

```text
branches/theranostics/examples/second_dataset_candidates.csv
docs/SECOND_DATASET_RESULTS.md
```

cuando se identifique un dataset real.
