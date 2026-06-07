# CONN-CURE v29.3 — MC2R Functional Risk Gate

## Purpose

The v29.2 portfolio produced one `GREEN_COMPUTATIONAL` item:

```text
SURF-MC2R
```

This was useful because it showed the Candidate Factory works, but it also exposed
a missing safety layer: surface accessibility and apparent APA window are not
enough for endocrine targets with known functional adrenal signaling roles.

## Rule added

If a candidate has:

```text
gene == MC2R
```

and it is classified as:

```text
GREEN_COMPUTATIONAL
EXPERT_REVIEW_READY
```

then v29.3 downgrades it to:

```text
AMBER_HYPOTHESIS
```

## Why

MC2R is treated conservatively because it is linked to ACTH/adrenal
steroidogenic signaling. A computationally attractive surface target can still
be risky if agonism, antagonism, internalization, adrenal-normal expression, or
steroidogenesis effects are unresolved.

## Required evidence before any promotion

- MC2R/ACTH functional risk review
- adrenal normal ZF/ZG context
- ligand agonism/antagonism/neutrality evidence
- cortisol/steroidogenesis pathway risk review
- protein-level APA vs normal adrenal confirmation

## Expected portfolio change

Before v29.3:

```text
GREEN_COMPUTATIONAL: 1
AMBER_HYPOTHESIS: 16
RED: 15
LAB_READY: 0
```

After v29.3, if MC2R was the only green:

```text
GREEN_COMPUTATIONAL: 0
AMBER_HYPOTHESIS: 17
RED: 15
LAB_READY: 0
```

This is not a setback. It is a stronger falsification gate.
