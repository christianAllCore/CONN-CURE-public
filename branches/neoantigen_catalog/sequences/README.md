# UniProt sequences for APA neoantigen window generation

This folder holds **real UniProt FASTA sequences** used to generate mutation-spanning peptide
windows (8–11mer) for the APA driver genes. The pipeline never invents sequences: if a FASTA is
missing, the preparer returns `MISSING_FASTA` / `NEEDS_SEQUENCE` instead of fabricating residues.

## What to put here

One FASTA per gene, named by its UniProt accession (preferred) or gene symbol:

| Gene | UniProt | Expected protein | FASTA filename |
|---|---|---|---|
| KCNJ5 | P48544 | G protein-activated inward rectifier K+ channel 4 (GIRK4) | `P48544.fasta` |
| CACNA1D | Q01668 | Voltage-dependent L-type Ca channel subunit alpha-1D (Cav1.3) | `Q01668.fasta` |
| ATP1A1 | P05023 | Na/K-transporting ATPase subunit alpha-1 | `P05023.fasta` |
| ATP2B3 | Q16720 | Plasma membrane Ca-transporting ATPase 3 (PMCA3) | `Q16720.fasta` |
| CTNNB1 | P35222 | Catenin beta-1 | `P35222.fasta` |
| CACNA1H | O95180 | Voltage-dependent T-type Ca channel subunit alpha-1H (Cav3.2) | `O95180.fasta` |

`{gene}.fasta` (e.g. `KCNJ5.fasta`) is also accepted as a fallback name.

## Where to get them

Download the **canonical** sequence from UniProt:

```
https://rest.uniprot.org/uniprotkb/P48544.fasta      # KCNJ5
https://rest.uniprot.org/uniprotkb/Q01668.fasta      # CACNA1D
https://rest.uniprot.org/uniprotkb/P05023.fasta      # ATP1A1
https://rest.uniprot.org/uniprotkb/Q16720.fasta      # ATP2B3
https://rest.uniprot.org/uniprotkb/P35222.fasta      # CTNNB1
https://rest.uniprot.org/uniprotkb/O95180.fasta      # CACNA1H
```

Save each file with the matching accession name. FASTA files are **gitignored** (they are external
reference data); only this README and `uniprot_manifest.csv` are versioned.

## How sequences are validated

For each recurrent mutation (e.g. `G151R`), the preparer checks that the **wild-type residue** at the
expected 1-based position matches the FASTA:

- match -> `MUTATION_POSITION_VALIDATED`, then windows are generated;
- mismatch -> `SEQUENCE_MISMATCH` (likely a different isoform — do not force it);
- no FASTA -> `MISSING_FASTA` / `NEEDS_SEQUENCE`.

Isoform note: UniProt positions must match the numbering used by the literature mutation. If they
differ, the residue check will flag `SEQUENCE_MISMATCH` rather than silently mis-generating peptides.

## Mutations tested (recurrent APA drivers)

KCNJ5: G151R, L168R, T158A, E145Q, G151E · CACNA1D: G403R, I750M, V259D, F747L, S410L, P1336R ·
ATP1A1: L104R, V332G, G99R · ATP2B3: in-frame indels (`INDEL_SUPPORT_LIMITED`) · CTNNB1: S45P/S45F/G34R.

> This is preclinical hypothesis infrastructure. Prediction != presentation; presentation != therapy.
> No therapy, no vector, no dose, no human use, no cure.
