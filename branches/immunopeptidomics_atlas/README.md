# APA Differential Immunopeptidome Signature Discovery

This branch extends CONN-CURE from peptide-HLA prediction toward atlas-supported
signature discovery.

It remains an in-silico, hypothesis-generating module. It compares predicted
candidates with atlas-style HLA ligand records, normal adrenal references,
source protein evidence, and future anonymized APA/CYP11B2+ evidence files.

Required framing:

> These results represent computational prioritization and atlas-supported
> hypothesis generation. Natural presentation in APA tissue requires
> experimental immunopeptidomics validation.

## What It Does

- Normalize HLA alleles, peptide strings, source genes, UniProt IDs, and tissues.
- Compare predicted candidates against public-atlas-style ligand records.
- Detect exact, near, overlap, source protein, HLA motif, and wild-type matches.
- Estimate adrenal-normal and essential-tissue risk.
- Compute an APA Differential Ligandome Signature Score.
- Export JSON, CSV, and HTML reports.
- Provide synthetic examples only; no real patient data is included.

## Safe Modes

- `SYNTHETIC_ONLY`
- `LOCAL_ONLY`
- `PUBLIC_ATLAS_ONLY`

Network download is not enabled by default. Large raw datasets must be imported
manually or added through a reviewed, explicit downloader path.

## Smoke Test

```powershell
cd C:\DATA_LEAD_EC\PA_GUI
python -m branches.immunopeptidomics_atlas.report
python -m pytest tests\test_immunopeptidomics_atlas.py
```

If `pytest` is unavailable, the test file can still be run with:

```powershell
python tests\test_immunopeptidomics_atlas.py
```
