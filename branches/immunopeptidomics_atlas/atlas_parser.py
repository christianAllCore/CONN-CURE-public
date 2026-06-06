"""CSV/TSV parsers for candidates, atlas ligands, and future evidence."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from .hla_ligand_normalizer import normalize_atlas_record, normalize_candidate_record
from .peptide_matcher import AtlasLigand, Candidate, atlas_ligand_from_row, candidate_from_row
from .tissue_mapper import normalize_tissue_record


def _read_table(path: str | Path) -> list[dict[str, str]]:
    p = Path(path)
    delimiter = "\t" if p.suffix.lower() in {".tsv", ".tab"} else ","
    with p.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def load_candidates(path: str | Path) -> list[Candidate]:
    rows = [normalize_candidate_record(row) for row in _read_table(path)]
    return [candidate_from_row(row) for row in rows]


def load_atlas_ligands(path: str | Path) -> list[AtlasLigand]:
    rows = [
        normalize_tissue_record(normalize_atlas_record(row))
        for row in _read_table(path)
    ]
    return [atlas_ligand_from_row(row) for row in rows]


def rows_from_records(records: Iterable[dict]) -> list[dict]:
    return [dict(record) for record in records]


def write_csv(path: str | Path, rows: list[dict]) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        p.write_text("", encoding="utf-8")
        return p
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with p.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return p
