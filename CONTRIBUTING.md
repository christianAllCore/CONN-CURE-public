# Contributing to CONN-CURE

Thank you for your interest! CONN-CURE is an open, **in-silico hypothesis-generating**
research project on aldosterone-producing adenoma (APA / Conn's syndrome). The goal
is to make weak candidates **die before anyone spends lab money** — rigor and honesty
over hype. Please read the [DISCLAIMER](DISCLAIMER.md) first.

> Gracias por tu interés. Este es un proyecto de investigación **computacional,
> generador de hipótesis**. Abajo está todo en inglés (estándar open-source); si
> preferís, abrí un issue en español y te respondemos.

## How contributions work (you don't get direct write access)
You do **not** edit the repository directly. The standard, safe flow is:

1. **Fork** this repository (your own copy).
2. Create a branch: `git checkout -b feature/my-improvement`.
3. Make your change + add/keep tests.
4. Open a **Pull Request (PR)** against `main`.
5. A maintainer reviews it and merges if it fits. You stay in control of the project.

Open an **Issue** first for anything non-trivial, so we can discuss before you build.

## Setup & tests
- Python 3.10+. Install deps as needed (`numpy`, `scikit-learn`, `scipy`, `pandas` for
  the predictive model; Tkinter for the GUI).
- Run the test suite before opening a PR:
  ```
  python -m pytest tests -q
  ```
- Re-generate the de-risk / model artifacts if you change them:
  ```
  python -m branches.apa_predictive_model
  python -m branches.apa_predictive_model.derisk
  python -m branches.surfaceome_candidate_expansion
  python -m dynamic_map.status_builder
  ```

## HARD RULES (a PR that breaks these will not be merged)
1. **No overclaiming.** Never use "cure", "treatment", "therapy", "vaccine",
   "validated", "proven", "safe", "lab-ready", or "100% reliable" as a claim. The
   maximum status is `EXPERT-REVIEW-READY`. Tests enforce this
   (`tests/test_ui_conservative_audit.py`, `tests/test_wetlab_derisk.py`).
2. **No `lab_ready = true`.** Ever. No candidate becomes "safe" by software alone.
3. **Every candidate must have a kill criterion** and a cheapest-first STOP/GO plan.
   Do not relax safety/quality gates to produce more GREEN candidates.
4. **Reproducibility:** every dataset claim must be reproducible from files in the
   repo or from an explicit command. Don't claim `triple_confirmed` replication
   unless the independent dataset CSVs are present and non-empty.
5. **Protected zone:** do not change the default behaviour of `multiagente_conn/`.
   Add only opt-in, env-gated features that are invisible when the flag is off.
6. **No private/clinical data** in the repo (no patient data, no real secrets, no
   private outreach). `.env` and similar are gitignored — keep it that way.
7. **Bilingual UI:** new visible strings go in `gui/i18n.py` (ES + EN) and the panel
   must support `apply_lang()`.

## Good first contributions
- A **second/third independent APA dataset** importer (strengthens cross-dataset
  replication; see `branches/apa_predictive_model/cross_dataset.py`).
- Per-sample robustness for additional datasets (`sample_robustness.py`).
- Surfaceome gates with real GTEx/HPA off-target data
  (`branches/surfaceome_candidate_expansion/`).
- Better, honest reports and bilingual help text.

By contributing, you agree your contributions are licensed under the project's
[Apache-2.0 License](LICENSE).
