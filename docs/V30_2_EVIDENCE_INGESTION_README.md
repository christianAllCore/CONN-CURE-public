# CONN-CURE v30.2 - Evidence Ingestion / Candidate Expansion Real

v30.2 is the first layer intended to accept **new biological evidence**.

## What it does

- Creates local templates for evidence, variants, and HLA context.
- Ingests local evidence rows into candidate-level recommendations.
- Expands peptide-HLA review queues only from real user-provided variant context sequences.
- Produces reports for expert review.

## What it does not do

- It does not fetch private or paid data.
- It does not verify source truth automatically.
- It does not declare GREEN or LAB_READY.
- It does not recommend treatment or synthesis.

## Commands

Create templates:

```bash
python -m v30_research.evidence_ingestion_cli --mode templates
```

Fill these files with real evidence:

- `data/v30_2_evidence/v30_2_evidence_matrix.csv`
- `data/v30_2_evidence/v30_2_variants.csv`
- `data/v30_2_evidence/v30_2_hla.csv`

You can copy the `_template.csv` files and rename them.

Run ingestion:

```bash
python -m v30_research.evidence_ingestion_cli --mode ingest
```

Run controlled expansion:

```bash
python -m v30_research.evidence_ingestion_cli --mode expand
```

Run all:

```bash
python -m v30_research.evidence_ingestion_cli --mode all
```

## Outputs

- `docs/V30_2_EVIDENCE_INGESTION_REPORT.md`
- `docs/V30_2_CANDIDATE_EXPANSION_REPORT.md`
- `v30_research/results/v30_2_candidate_evidence_update.csv`
- `v30_research/results/v30_2_controlled_peptide_windows.csv`

## Key point

A candidate becomes stronger only if you add real evidence rows. Running v30.2 with empty templates will not create a lab-ready candidate.
