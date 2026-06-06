# APA Differential Immunopeptidome Signature Discovery - Safe Integration Plan

## Scope

This extension evolves CONN-CURE from a primarily peptide-HLA prediction route
into an atlas-supported differential signature branch:

`branches/immunopeptidomics_atlas/`

The branch remains computational, hypothesis-generating, and oriented to expert
review. It does not claim natural presentation in APA tissue.

Required language:

> These results represent computational prioritization and atlas-supported
> hypothesis generation. Natural presentation in APA tissue requires
> experimental immunopeptidomics validation.

## Safety Boundaries

- No changes to `multiagente_conn/`.
- No patient data.
- No cloud upload of private medical data.
- No heavy dataset download by default.
- No wet-lab protocol, dose, synthesis, human administration, animal experiment,
  or executable gene-editing instruction.
- Public atlas work starts as `PUBLIC_ATLAS_ONLY` or `LOCAL_ONLY`.

## Implemented In This Phase

- HLA, peptide, tissue, gene, and UniProt normalization.
- Atlas-style CSV parser.
- Candidate CSV parser.
- Exact match, near match, overlap match, source protein match.
- Wild-type and adrenal-normal risk flags.
- Differential signature feature table.
- APA Differential Ligandome Signature Score.
- Synthetic candidate and atlas examples.
- JSON, CSV, and HTML reports.
- Future anonymized evidence schema checks.
- Dataset-hunter metadata plan.
- Dynamic Discovery Map branch:
  `apa_immunopeptidome_signature`.

## Later Phases

1. Add reviewed importers for user-provided HLA Ligand Atlas / IEDB / SysteMHC
   tables.
2. Add public metadata search wrappers for PRIDE, MassIVE, ProteomeXchange,
   GEO, and ArrayExpress.
3. Add source protein expression context from public local tables.
4. Add report export styling for expert review.
5. Add GUI branch screen for atlas reports.

## Data Gap Rule

If no direct APA/CYP11B2+ immunopeptidomics dataset is imported, reports must
emit:

`DATA_GAP_APA_SPECIFIC_IMMUNOPEPTIDOMICS`

This is a data gap, not a negative result.
