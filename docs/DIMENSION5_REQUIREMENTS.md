# Dimensión 5 — Requisitos de datos reales

> La Dimensión 5 es el punto donde el sistema deja de depender solo de mRNA/atlas y empieza a recibir evidencia tisular/proteica real.

## Por qué es necesaria

Los datos bulk como GTEx o GSE64957 ayudan, pero no prueban:

- proteína real;
- localización in situ;
- densidad en membrana;
- fracción CYP11B2+;
- fondo en zona glomerulosa/fasciculata;
- presentación HLA real;
- subtipo APA.

## Campos mínimos

```text
gene
glomerulosa_protein
fasciculata_protein
apa_protein
cyp11b2_pos_fraction
apa_subtype
mutation_context
surface_protein_evidence
extracellular_domain_evidence
internalization_evidence
peptide_ms_observed
hla_typing
notes
source
```

## Interpretación

### Un blanco de imagen se rescata si:

```text
APA protein high
ZG/ZF protein low or spatially manageable
ligand neutral/antagonist
tumor/background plausible
```

### Un blanco de delivery se rescata si:

```text
surface protein high
extracellular domain accessible
internalization evidence
ligand measured/clinical
not agonist
low vital organ expression
```

### CYP11B2/silencing se rescata solo si:

```text
CYP11B2+ fraction high
co-surface marker present
delivery route selective
normal adrenal risk manageable
```

### Peptide-HLA se rescata solo si:

```text
peptide_ms_observed = yes
hla_typing compatible
density sufficient
self/wildtype risk low
```

## Datos que matarían una hipótesis

```text
APA protein low
ZG/ZF protein high
vital organ protein high
ligand agonist
no internalization
no extracellular domain
MS negative in adequate sample
```

## Estado actual

La estructura está lista, pero sin datos reales la Dimensión 5 no puede desbloquear ningún candidato.
