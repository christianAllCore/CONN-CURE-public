# SCIENCE.md - Current scientific framing

*CONN-CURE research system - public-facing conservative note*

---

## Project frame

CONN-CURE is an in-silico, hypothesis-generating framework for aldosterone-
producing adenoma (APA). It prioritizes biological questions that may be worth
expert review, especially where a cheap external test can falsify a candidate.

This document does not establish biological safety, clinical use, or experimental
evidence. It is a map of open questions.

---

## Current route families

### 1. Peptide-HLA hypotheses

Computational outputs can nominate APA driver-mutation peptides and compatible
HLA contexts. The blocking question is whether any peptide is naturally presented
on HLA in APA tissue.

Required next evidence:

- HLA typing of the relevant APA tissue/sample.
- MS immunopeptidomics before any T-cell assay.
- Mutant-vs-wild-type comparison to assess cross-reactivity risk.

STOP condition:

- MS does not detect the peptide in suitable APA tissue.
- A cellular response cannot distinguish mutant from wild-type.

### 2. Surface / localization hypotheses

Targets such as HTR4 or other surfaceome candidates are treated as localization
or review hypotheses until protein-level evidence exists.

Required next evidence:

- IHC/protein-in-situ on APA and paired normal/adjacent adrenal where possible.
- CYP11B2 staining or equivalent tissue-orientation control.
- Normal-adrenal and vital-organ off-target review.

STOP condition:

- No surface protein in APA.
- Equal or higher signal in normal adrenal.
- Critical healthy tissue signal dominates.

### 3. Discovery expansion

Genome-wide co-expression and candidate-factory routes expand the candidate
universe beyond seed genes. Expansion is useful only if every hit keeps its
replication status, evidence gap and death criterion.

Required next evidence:

- Independent dataset direction check.
- Surface/protein or public-evidence triage.
- Red-team falsification before pre-lab prioritization.

STOP condition:

- Discordant independent datasets.
- Outlier-driven signal.
- No falsifiable external question.

---

## Known benchmark signals

The system should recover stable APA biology before asking anyone to believe a
new hypothesis. Examples used as sanity checks:

- CYP11B2 enrichment in APA context.
- Known APA driver genes and subtype context.
- Dataset replication direction across GSE64957, GSE156931 and GSE60042 where
  available.

If a new run fails to recover stable biology, the run is not interpreted as a
credible source of new candidates.

---

## What the system cannot do

- It cannot show natural peptide presentation without MS data.
- It cannot show protein localization in tissue without IHC/protein evidence.
- It cannot establish safety from a score.
- It cannot replace expert review.

---

## Collaborator questions

1. Is there APA/adrenal immunopeptidomics with HLA typing that can be reviewed or
   reanalyzed?
2. Can HTR4 or another surface candidate be tested by IHC on APA plus paired
   adrenal controls?
3. Are there additional APA-vs-normal adrenal datasets suitable for independent
   replication?
4. Which route has the cheapest decisive external test first?

See also: `docs/STOP_GO_VALIDATION_LADDERS.md`,
`docs/HTR4_CHEAPEST_FIRST_IHC_PLAN.md`, and
`docs/PEPTIDE_HLA_SPEND_GUARD.md`.
