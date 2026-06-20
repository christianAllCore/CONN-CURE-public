# CONN-CURE PA GUI

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

> **In-silico, hypothesis-generating** platform for exploring, **falsifying**, and
> prioritizing computational hypotheses in aldosterone-producing adenoma
> (APA / Conn's syndrome).
> **This is NOT biological validation, NOT clinical advice, contains NO lab-ready
> therapeutic candidate, and makes NO claim of a cure.** See [DISCLAIMER.md](DISCLAIMER.md).
>
> *ES — Plataforma in-silico para explorar, falsar y priorizar hipótesis
> computacionales en Adenoma Productor de Aldosterona. No es validación biológica
> ni recomendación clínica; no afirma cura. Ver [DISCLAIMER.md](DISCLAIMER.md).*

## 🤝 Open collaboration

This is an **open project** — experts from any discipline are welcome to improve it.
**You do not edit the repository directly.** The safe flow is:

1. **Fork** it (your own copy) → 2. work on a branch → 3. open a **Pull Request**
→ 4. a maintainer reviews it and merges it if it fits. You stay in control.

Before you start, read **[CONTRIBUTING.md](CONTRIBUTING.md)** (it includes the hard
rules: no "cure / validated / lab-ready" language — everything is a hypothesis for
expert review), the **[Code of Conduct](CODE_OF_CONDUCT.md)**, and report security
issues via **[SECURITY.md](SECURITY.md)**. License: **[Apache-2.0](LICENSE)**.

> *ES — Proyecto abierto: cualquiera puede proponer mejoras vía fork + Pull Request,
> que el mantenedor revisa. No se edita el repo directamente. Podés abrir issues en
> español.*

## Current scientific status

The project is oriented toward **ruling out false positives** and clearly separating:

- diagnostic / localization hypotheses;
- targeted delivery;
- silencing;
- ablation / therapeutic "missile";
- Peptide-HLA as an exploratory **AMBER** branch until MS immunopeptidomics.

Main scientific-safety report: `docs/NO_LAB_READY_CANDIDATES_REPORT.md`

```text
Current conclusion:
0 "safe" therapeutic candidates.
0 lab-ready / primary candidates.
There are AMBER diagnostic hypotheses and comparators.
The next barrier is tissue/protein and experimental validation.
```

## Entry point

```bash
python CONN_CURE_GUI.py      # or, on Windows: INICIAR_GUI.bat
```

`CONN_CURE_GUI.py` only starts the interface. It must not directly modify
`multiagente_conn/`.

## Main components

```text
branches/apa_predictive_model/   Transparent L2 model + cross-dataset replication + wet-lab de-risk
branches/surfaceome_candidate_expansion/   Genome-wide surface-candidate scan (honest, gated)
branches/theranostics/           Theranostic engine + per-modality falsification
branches/peptide_hla/            Natural-presentation gate / AMBER policy until MS
dynamic_map/                     Dynamic status + visual map
safety_gates/                    General safety gates
docs/                            Manifests, reports and decisions
tests/                           Automated tests
```

## Local validation

```bash
python -m pytest tests -q
python -m compileall -q branches dynamic_map gui tests
python -m dynamic_map.status_builder
python scripts/local_smoke_test.py          # GUI smoke test
```

## Key pipelines

```bash
python -m branches.apa_predictive_model            # train transparent model (LOGO-CV)
python -m branches.apa_predictive_model.derisk     # wet-lab spend decision matrix
python -m branches.surfaceome_candidate_expansion  # surface-candidate scan
python -m branches.theranostics.report             # theranostic falsification report
python -m dynamic_map.status_builder               # rebuild dynamic status
```

## Interpretation policy

- `GREEN` means it passed the current **computational** filters — **not** lab-ready.
- `AMBER` means a hypothesis that needs additional evidence.
- `RED` means blocked for safety, missing molecular window, or feasibility.
- Peptide-HLA stays AMBER until direct immunopeptidomics / MS evidence.
- Replication across datasets means **statistical robustness**, not biological success.
- Every candidate must carry a **kill criterion** and a cheapest-first STOP/GO plan.

## Do not commit

```text
.env  .env.local  api_keys.json  kaggle.json   (secrets)
__pycache__/  .pytest_cache/  .claude/  backups/  *.log  *.zip
private_data/  patient_data/  raw_clinical_data/   (private/clinical data)
```

Use `python empaquetar.py` to build a clean, auditable ZIP.

## Scientific warning / Advertencia científica

CONN-CURE is a computational **hypothesis** platform. Any candidate requires expert
review, experimental validation, ethical/regulatory compliance, and independent
clinical analysis before it means anything for patients.

*ES — CONN-CURE es una plataforma computacional de hipótesis. Cualquier candidato
requiere revisión experta, validación experimental, cumplimiento ético/regulatorio
y análisis clínico independiente.*
