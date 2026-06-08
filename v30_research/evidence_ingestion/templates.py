from __future__ import annotations

import csv
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "v30_2_evidence"

EVIDENCE_TEMPLATE = DATA_DIR / "v30_2_evidence_matrix_template.csv"
VARIANTS_TEMPLATE = DATA_DIR / "v30_2_variants_template.csv"
HLA_TEMPLATE = DATA_DIR / "v30_2_hla_template.csv"

EVIDENCE_FIELDS = [
    "candidate_id",
    "gene",
    "evidence_type",
    "source_name",
    "source_kind",
    "source_url_or_ref",
    "apa_signal",
    "zg_signal",
    "zf_signal",
    "normal_adrenal_signal",
    "protein_evidence",
    "surface_evidence",
    "peptide_presentation_evidence",
    "hla_context",
    "confidence",
    "notes",
]

VARIANT_FIELDS = [
    "gene",
    "mutation_id",
    "protein_change",
    "wildtype_context_seq",
    "mutant_context_seq",
    "variant_index_0_based",
    "source_name",
    "source_url_or_ref",
    "notes",
]

HLA_FIELDS = [
    "allele",
    "population",
    "frequency",
    "source_name",
    "source_url_or_ref",
    "notes",
]


def _write_template(path: Path, fields: list[str], examples: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in examples:
            w.writerow(row)


def create_templates() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    _write_template(
        EVIDENCE_TEMPLATE,
        EVIDENCE_FIELDS,
        [
            {
                "candidate_id": "PHLA-CACNA1D-0001",
                "gene": "CACNA1D",
                "evidence_type": "immunopeptidomics_or_expert_review",
                "source_name": "ADD_REAL_SOURCE_NAME_HERE",
                "source_kind": "paper_or_lab_or_expert",
                "source_url_or_ref": "ADD_REFERENCE_OR_LOCAL_NOTE",
                "apa_signal": "",
                "zg_signal": "",
                "zf_signal": "",
                "normal_adrenal_signal": "",
                "protein_evidence": "unknown",
                "surface_evidence": "not_applicable",
                "peptide_presentation_evidence": "unknown",
                "hla_context": "",
                "confidence": "low",
                "notes": "Replace this example row with real evidence.",
            },
            {
                "candidate_id": "SURF-HTR4",
                "gene": "HTR4",
                "evidence_type": "apa_vs_normal_adrenal_expression",
                "source_name": "ADD_REAL_SOURCE_NAME_HERE",
                "source_kind": "paper_or_dataset_or_proteomics",
                "source_url_or_ref": "ADD_REFERENCE_OR_LOCAL_NOTE",
                "apa_signal": "",
                "zg_signal": "",
                "zf_signal": "",
                "normal_adrenal_signal": "",
                "protein_evidence": "unknown",
                "surface_evidence": "unknown",
                "peptide_presentation_evidence": "not_applicable",
                "hla_context": "",
                "confidence": "low",
                "notes": "Replace this example row with real evidence.",
            },
        ],
    )

    _write_template(
        VARIANTS_TEMPLATE,
        VARIANT_FIELDS,
        [
            {
                "gene": "CACNA1D",
                "mutation_id": "ADD_REAL_VARIANT_ID",
                "protein_change": "ADD_REAL_PROTEIN_CHANGE",
                "wildtype_context_seq": "ADD_WILDTYPE_AA_CONTEXT",
                "mutant_context_seq": "ADD_MUTANT_AA_CONTEXT",
                "variant_index_0_based": "",
                "source_name": "ADD_REAL_SOURCE_NAME_HERE",
                "source_url_or_ref": "ADD_REFERENCE_OR_LOCAL_NOTE",
                "notes": "Windows are generated only if real context sequences are supplied.",
            }
        ],
    )

    _write_template(
        HLA_TEMPLATE,
        HLA_FIELDS,
        [
            {
                "allele": "HLA-A*02:01",
                "population": "Ecuador_or_LatAm_or_target_population",
                "frequency": "",
                "source_name": "ADD_REAL_SOURCE_NAME_HERE",
                "source_url_or_ref": "ADD_REFERENCE_OR_LOCAL_NOTE",
                "notes": "Replace with real HLA frequency/source.",
            }
        ],
    )

    return {
        "data_dir": str(DATA_DIR.relative_to(PROJECT_ROOT)),
        "evidence_template": str(EVIDENCE_TEMPLATE.relative_to(PROJECT_ROOT)),
        "variants_template": str(VARIANTS_TEMPLATE.relative_to(PROJECT_ROOT)),
        "hla_template": str(HLA_TEMPLATE.relative_to(PROJECT_ROOT)),
    }


def main() -> int:
    import json
    print(json.dumps(create_templates(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
