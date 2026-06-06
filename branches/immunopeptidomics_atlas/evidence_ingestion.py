"""Future anonymized evidence ingestion."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .atlas_parser import _read_table
from .hla_ligand_normalizer import normalize_atlas_record, normalize_hla_list
from .tissue_mapper import normalize_tissue_record


REQUIRED_COLUMNS = {
    "sample_id",
    "patient_id_anonymized",
    "tissue_type",
    "CYP11B2_status",
    "HLA_type",
    "gene_mutation",
    "peptide_sequence",
    "source_protein",
    "uniprot_id",
    "hla_class",
    "hla_allele",
    "ms_confidence",
    "dataset_id",
}

FORBIDDEN_PRIVATE_COLUMNS = {
    "patient_name",
    "name",
    "email",
    "phone",
    "address",
    "medical_record_number",
    "history_number",
    "birth_date",
    "exact_collection_date",
}


def validate_evidence_schema(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"ok": False, "missing_columns": sorted(REQUIRED_COLUMNS),
                "forbidden_columns": []}
    columns = set(rows[0])
    forbidden = sorted(columns & FORBIDDEN_PRIVATE_COLUMNS)
    missing = sorted(REQUIRED_COLUMNS - columns)
    return {"ok": not missing and not forbidden,
            "missing_columns": missing,
            "forbidden_columns": forbidden}


def load_future_lab_evidence(path: str | Path) -> list[dict[str, Any]]:
    rows = _read_table(path)
    verdict = validate_evidence_schema(rows)
    if not verdict["ok"]:
        raise ValueError(f"Evidence schema failed privacy/column checks: {verdict}")
    normalized = []
    for row in rows:
        r = normalize_tissue_record(normalize_atlas_record(row))
        r["hla_type_list"] = normalize_hla_list(row.get("HLA_type"))
        r["privacy_mode"] = "ANONYMIZED_ONLY"
        normalized.append(r)
    return normalized
