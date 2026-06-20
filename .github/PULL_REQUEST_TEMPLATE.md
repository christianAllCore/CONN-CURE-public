<!-- Thanks for contributing to CONN-CURE! Please confirm the checklist. -->

## What does this PR do?
<!-- Brief description + the issue it addresses (link it). -->

## Checklist (required)
- [ ] `python -m pytest tests -q` passes locally.
- [ ] No overclaiming language: no "cure", "treatment", "therapy", "validated",
      "proven", "safe", "lab-ready", or "100% reliable" as a claim.
- [ ] No candidate is marked `lab_ready = true`. Max status is `EXPERT-REVIEW-READY`.
- [ ] Any new candidate has a **kill criterion** and a cheapest-first STOP/GO note;
      safety/quality gates were not relaxed to produce more GREEN.
- [ ] Dataset claims are reproducible from files/commands in the repo (no false
      `triple_confirmed` without non-empty independent datasets).
- [ ] Default behaviour of `multiagente_conn/` is unchanged (only opt-in additions).
- [ ] No private/clinical data, secrets, or personal correspondence added.
- [ ] New visible UI strings are bilingual (ES + EN in `gui/i18n.py`).

## Notes for reviewers
<!-- Anything the maintainer should know: trade-offs, what was NOT done, open questions. -->
