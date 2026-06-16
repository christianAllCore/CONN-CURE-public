# CONN-CURE v30.2 - Evidence Ingestion Report

Generated: 2026-06-15T22:07:16

> CONN-CURE v30.2 evidence ingestion uses user-provided/local evidence tables. It does not verify the truth of sources automatically and does not declare GREEN or LAB_READY candidates.

- Evidence file used: `data\v30_2_evidence\v30_2_evidence_matrix_template.csv`
- AMBER candidates evaluated: **17**
- Unmatched evidence rows: **0**

## Candidate evidence update

| candidate_id | gene | modality | evidence rows | v30.2 recommendation | strengths |
|---|---:|---:|---:|---|---|
| SURF-MC2R | MC2R | surface_target | 0 | NO_NEW_EVIDENCE |  |
| SURF-HTR4 | HTR4 | surface_target | 1 | AMBER_EVIDENCE_STILL_MISSING | PLACEHOLDER_OR_UNREFERENCED |
| SURF-LHCGR | LHCGR | surface_target | 0 | NO_NEW_EVIDENCE |  |
| SURF-DLK1 | DLK1 | surface_target | 0 | NO_NEW_EVIDENCE |  |
| SURF-KCNJ5 | KCNJ5 | surface_target | 0 | NO_NEW_EVIDENCE |  |
| THER-LIT003 | MC2R | theranostic | 0 | NO_NEW_EVIDENCE |  |
| THER-LIT011 | KCNJ5 | theranostic | 0 | NO_NEW_EVIDENCE |  |
| THER-LIT005 | HTR4 | theranostic | 0 | NO_NEW_EVIDENCE |  |
| THER-LIT007 | LHCGR | theranostic | 0 | NO_NEW_EVIDENCE |  |
| PHLA-CACNA1D-0001 | CACNA1D | peptide_hla | 1 | AMBER_EVIDENCE_STILL_MISSING | PLACEHOLDER_OR_UNREFERENCED |
| PHLA-CACNA1D-0002 | CACNA1D | peptide_hla | 0 | NO_NEW_EVIDENCE |  |
| PHLA-ATP1A1-0003 | ATP1A1 | peptide_hla | 0 | NO_NEW_EVIDENCE |  |
| PHLA-KCNJ5-0004 | KCNJ5 | peptide_hla | 0 | NO_NEW_EVIDENCE |  |
| PHLA-KCNJ5-0005 | KCNJ5 | peptide_hla | 0 | NO_NEW_EVIDENCE |  |
| PHLA-KCNJ5-0006 | KCNJ5 | peptide_hla | 0 | NO_NEW_EVIDENCE |  |
| PHLA-ATP1A1-0007 | ATP1A1 | peptide_hla | 0 | NO_NEW_EVIDENCE |  |
| PHLA-ATP1A1-0008 | ATP1A1 | peptide_hla | 0 | NO_NEW_EVIDENCE |  |

## Interpretation

v30.2 does not convert candidates to GREEN or LAB_READY. It routes candidates into: AMBER_REVIEW_PRIORITY, AMBER_NEEDS_REPLICATION, DEMOTE_OR_KEEP_BLOCKED_PENDING_REVIEW, or AMBER_EVIDENCE_STILL_MISSING.
