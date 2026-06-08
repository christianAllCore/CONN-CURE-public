# CONN-CURE v29.2 — Candidate Factory Report

Generated: 2026-06-07T20:04:45

> CONN-CURE v29.2 Candidate Factory is a computational hypothesis portfolio only. GREEN_COMPUTATIONAL means the item passed current computational filters. It is not lab-ready, not clinically ready, not a treatment recommendation, and not biological validation.

## Summary

- Total candidates/hypotheses consolidated: **32**
- RED: **15**
- AMBER_HYPOTHESIS: **17**
- GREEN_COMPUTATIONAL: **0**
- EXPERT_REVIEW_READY: **0**
- Automatic LAB_READY: **0**

## Modalities

- peptide_hla: 8
- surface_target: 12
- theranostic: 12

## Top reviewable items

| candidate_id | modality | gene | status | score | main blocker | next evidence |
|---|---:|---:|---:|---:|---|---|
| SURF-MC2R | surface_target | MC2R | AMBER_HYPOTHESIS | 90.0 | No critical computational blocker in this factory.; MC2R_FUNCTIONAL_ENDOCRINE_RISK: MC2R is the ACTH receptor in adrenal steroidogenic physiology. Surface accessibility alone is... | independent expert review; protein-level APA confirmation; MC2R/ACTH functional risk review; adrenal normal ZF/ZG context; ligand agonism/antagonism/neutrality evidence; cortiso... |
| THER-LIT003 | theranostic | MC2R | AMBER_HYPOTHESIS | 74.8 | Sin bloqueo critico in silico; requiere validacion en tejido APA.; MC2R_FUNCTIONAL_ENDOCRINE_RISK: MC2R is the ACTH receptor in adrenal steroidogenic physiology. Surface accessi... | expert review; protein/surface confirmation; independent off-target review; MC2R/ACTH functional risk review; adrenal normal ZF/ZG context; ligand agonism/antagonism/neutrality ... |
| PHLA-CACNA1D-0001 | peptide_hla | CACNA1D | AMBER_HYPOTHESIS | 67.6 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; peptide-HLA requires natural presentation ev... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |
| SURF-HTR4 | surface_target | HTR4 | AMBER_HYPOTHESIS | 65.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| SURF-LHCGR | surface_target | LHCGR | AMBER_HYPOTHESIS | 65.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| SURF-KCNJ5 | surface_target | KCNJ5 | AMBER_HYPOTHESIS | 65.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| PHLA-CACNA1D-0002 | peptide_hla | CACNA1D | AMBER_HYPOTHESIS | 64.4 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; peptide-HLA requires natural presentation ev... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |
| PHLA-ATP1A1-0003 | peptide_hla | ATP1A1 | AMBER_HYPOTHESIS | 55.4 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; peptide-HLA requires natural presentation ev... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |
| SURF-DLK1 | surface_target | DLK1 | AMBER_HYPOTHESIS | 55.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| PHLA-KCNJ5-0004 | peptide_hla | KCNJ5 | AMBER_HYPOTHESIS | 54.6 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; peptide-HLA requires natural presentation ev... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |

## Interpretation

This report separates generation from falsification. Factories consolidate computational hypotheses from existing evidence; the safety/falsification gate demotes anything with missing or risky evidence.

## Recommended local refresh commands

```bash
python -m candidate_factory.dataset_validator
python -m branches.theranostics.fetch_gtex
python -m branches.theranostics.fetch_uniprot
python -m branches.theranostics.geo_apa
python -m branches.theranostics.report
python -m candidate_factory.portfolio_builder
python -m dynamic_map.status_builder
python scripts/v29_2_update_dynamic_status_runtime.py
```