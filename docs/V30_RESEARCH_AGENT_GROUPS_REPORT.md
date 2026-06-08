# CONN-CURE v30 - Research Agent Groups / Candidate Expansion

Generated: 2026-06-07T22:50:14

> CONN-CURE v30 is a computational research-planning layer. It expands and falsifies hypotheses; it does not create lab-ready, clinically ready, or treatment-ready candidates.

## Source status from v29.3

- Total candidates/hypotheses: **32**
- AMBER_HYPOTHESIS: **17**
- RED: **15**

**Interpretation:** 0 GREEN/LAB_READY is not a software failure. It means the current computational gate refuses to promote hypotheses without external evidence.

## V30 agent groups

### Grupo A - Atlas / Proteoma / Tejido APA

Find evidence that a target is differentially present in APA versus normal adrenal zones.

- **V30-A16 - Atlas/Proteoma APA**: Map APA-vs-ZG/ZF/adrenal-normal expression evidence for AMBER targets.
- **V30-A17 - Surfaceome/Secretome**: Filter targets for membrane, extracellular, or secreted accessibility.
- **V30-A18 - Inmunopeptidomica / MS**: Define evidence needed to verify natural peptide-HLA presentation in APA tissue.

### Grupo B - Peptide-HLA / Neoantigenos

Expand peptide-HLA hypotheses conservatively without declaring biological presentation.

- **V30-A19 - Peptide-HLA Expansion**: Generate controlled peptide windows around recurrent APA somatic variants.
- **V30-A20 - HLA Ecuador / LatAm**: Prioritize HLA scenarios relevant to Ecuador/LatAm while keeping results computational.
- **V30-A21 - Procesamiento antigenico**: Review proteasomal processing/TAP context and identify missing evidence.
- **V30-A22 - Self-similarity / tejido sano**: Try to falsify peptide hypotheses against human self-similarity and healthy tissues.

### Grupo C - Teranostica / Surface Target

Find or falsify surface targets for imaging, delivery, or stratification hypotheses.

- **V30-A23 - Receptor Surface Target**: Rank surface-target hypotheses by APA window and adrenal-normal risk.
- **V30-A24 - Ligand / agonismo / antagonismo**: Check whether binding a target could trigger harmful endocrine signaling.
- **V30-A25 - Internalizacion / delivery**: Assess whether a target is compatible with imaging/delivery concepts.
- **V30-A26 - Off-target adrenal ZG/ZF**: Falsify surface targets against normal adrenal zones and endocrine physiology.

### Grupo D - Binder sintetico / Diseno molecular

Prepare safe computational design tasks only after a biological target is justified.

- **V30-A27 - De novo binder**: Create a design task only for targets that pass surface/accessibility prerequisites.
- **V30-A28 - Negative design**: Try to make binder hypotheses fail against similar human/adrenal targets.
- **V30-A29 - Estabilidad / manufactura**: Check whether a concept is practical as a research reagent.
- **V30-A30 - Toxicidad computacional**: Prepare computational toxicity/off-target review tasks without claiming safety.

### Grupo E - Consejo critico / Revision experta

Convert AMBER hypotheses into expert-review packages or demotions.

- **V30-A31 - Endocrinologo critico**: Challenge endocrine physiology assumptions and adrenal-zone risks.
- **V30-A32 - Inmunologo critico**: Challenge peptide-HLA and immune-mechanism assumptions.
- **V30-A33 - Farmacologo critico**: Challenge ligand, receptor, dose, and mechanism assumptions.
- **V30-A34 - Patologo adrenal**: Challenge tissue specificity and APA-vs-normal claims.
- **V30-A35 - Disenador experimental**: Translate AMBER hypotheses into minimum falsification experiments for experts.

## V30 work packages

| task_id | group | agents | candidates | status | objective |
|---|---|---|---|---|---|
| V30-T01 | atlas_proteome | V30-A16, V30-A17, V30-A18 | SURF-MC2R, THER-LIT003, SURF-HTR4, SURF-LHCGR, SURF-KCNJ5, SURF-DLK1, THER-LI... | PENDING_EVIDENCE | Build APA-vs-ZG/ZF/adrenal-normal evidence matrix for top AMBER surface/theranostic items. |
| V30-T02 | peptide_hla | V30-A19, V30-A20, V30-A21, V30-A22 | PHLA-CACNA1D-0001, PHLA-CACNA1D-0002, PHLA-ATP1A1-0003, PHLA-KCNJ5-0004, PHLA... | PENDING_EVIDENCE | Expand peptide-HLA hypotheses with controlled variant windows and evidence-gap tracking. |
| V30-T03 | surface_theranostic | V30-A23, V30-A24, V30-A25, V30-A26 | SURF-MC2R, THER-LIT003, SURF-HTR4, SURF-LHCGR, SURF-KCNJ5, SURF-DLK1, THER-LI... | PENDING_EVIDENCE | Separate imaging/diagnostic hypotheses from therapeutic/delivery hypotheses and keep endocrine risk explicit. |
| V30-T04 | surface_theranostic | V30-A24, V30-A26, V30-A31, V30-A33 | SURF-MC2R, THER-LIT003 | BLOCKED_UNTIL_EXPERT_REVIEW | MC2R special review: keep ACTH receptor biology as a hard blocker until expert evidence says otherwise. |
| V30-T05 | synthetic_binder | V30-A27, V30-A28, V30-A29, V30-A30 | SURF-MC2R, THER-LIT003, SURF-HTR4, SURF-LHCGR, SURF-KCNJ5 | BLOCKED_UNTIL_TARGET_VALIDATED | Prepare binder-design prerequisites only; do not design or optimize a therapeutic binder until target biology passes. |
| V30-T06 | critical_council | V30-A31, V30-A32, V30-A33, V30-A34, V30-A35 | SURF-MC2R, THER-LIT003, PHLA-CACNA1D-0001, SURF-HTR4, SURF-LHCGR, SURF-KCNJ5,... | PENDING_EVIDENCE | Convert the top AMBER items into a compact expert-review packet with falsification criteria. |

## Top AMBER hypotheses for review

| candidate_id | modality | gene | score | blocker | next evidence |
|---|---:|---:|---:|---|---|
| SURF-MC2R | surface_target | MC2R | 90.0 | No critical computational blocker in this factory.; MC2R_FUNCTIONAL_ENDOCRINE_RISK: MC2R is the ACTH receptor in adrenal steroidogenic ph... | independent expert review; protein-level APA confirmation; MC2R/ACTH functional risk review; adrenal normal ZF/ZG context; ligand agonism... |
| THER-LIT003 | theranostic | MC2R | 74.8 | Sin bloqueo critico in silico; requiere validacion en tejido APA.; MC2R_FUNCTIONAL_ENDOCRINE_RISK: MC2R is the ACTH receptor in adrenal s... | expert review; protein/surface confirmation; independent off-target review; MC2R/ACTH functional risk review; adrenal normal ZF/ZG contex... |
| PHLA-CACNA1D-0001 | peptide_hla | CACNA1D | 67.6 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; pept... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |
| SURF-HTR4 | surface_target | HTR4 | 65.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| SURF-LHCGR | surface_target | LHCGR | 65.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| SURF-KCNJ5 | surface_target | KCNJ5 | 65.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| PHLA-CACNA1D-0002 | peptide_hla | CACNA1D | 64.4 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; pept... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |
| PHLA-ATP1A1-0003 | peptide_hla | ATP1A1 | 55.4 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; pept... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |
| SURF-DLK1 | surface_target | DLK1 | 55.0 | APA-vs-ZG/ZF window=WEAK_WINDOW | replicate APA vs ZG/ZF dataset or add protein evidence |
| PHLA-KCNJ5-0004 | peptide_hla | KCNJ5 | 54.6 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; pept... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |
| THER-LIT011 | theranostic | KCNJ5 | 54.2 | Contraste APA vs adrenal normal modesto (log2 +0.33): ventana incierta. | expert review; protein/surface confirmation; independent off-target review |
| PHLA-KCNJ5-0005 | peptide_hla | KCNJ5 | 52.0 | Natural presentation in APA tissue is not demonstrated. Peptide-HLA remains AMBER until direct or expert-supported evidence exists.; pept... | APA tissue immunopeptidomics/MS or expert review of natural presentation feasibility. |

## Closure rule

V30 does not turn AMBER into GREEN by prompt. It creates falsifiable evidence requests. A candidate may only become stronger after external tissue/protein/MS/expert evidence, and even then it is not automatically LAB_READY.
