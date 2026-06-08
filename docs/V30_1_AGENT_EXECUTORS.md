# CONN-CURE v30.1 - Agent Executors

v30.1 adds deterministic local executors for V30 work packages.

## Commands

Run all:

```bash
python -m v30_research.executors_cli --task all
```

Run only the expert packet:

```bash
python -m v30_research.executors_cli --task T06
```

Windows launchers:

```bat
run_v30_1_executors_all.bat
run_v30_1_expert_packet.bat
```

## Outputs

- `v30_research/results/t01_atlas_surface_evidence_matrix.*`
- `v30_research/results/t02_peptide_hla_expansion_queue.*`
- `v30_research/results/t03_surface_theranostic_risk_matrix.*`
- `v30_research/results/t04_mc2r_functional_endocrine_risk_review.*`
- `v30_research/results/t05_synthetic_binder_prerequisites.*`
- `docs/V30_EXPERT_REVIEW_PACKET.md`

## Safety boundary

These executors produce evidence requests and expert-review artifacts. They do not create lab-ready candidates.
