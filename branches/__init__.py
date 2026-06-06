"""CONN-CURE v2 - discovery branches.

Each subfolder is an independent route:
  - peptide_hla: exploratory peptide-HLA / neoantigen route
  - immunopeptidomics_atlas: APA vs adrenal-normal differential atlas signature
  - universal_targets: mutation-independent APA target discovery
  - imaging_tracers: low-cost molecular localization
  - theranostics: diagnostic/action-pair concepts only
  - targeted_delivery: selective delivery hypotheses
  - functional_silencing: functional modulation hypotheses

Typical branch files:
  collector.py  - collect candidates
  scorer.py     - score candidates
  safety.py     - apply safety gates
  report.py     - emit branch report
  schema.json   - branch-specific candidate schema
"""
