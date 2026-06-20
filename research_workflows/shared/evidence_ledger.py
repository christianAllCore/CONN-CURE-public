"""CSV evidence ledger utilities for Phase A."""
from __future__ import annotations

import csv
from pathlib import Path

from .constants import LEDGER_COLUMNS, LEDGER_PATH
from .schema import LedgerRecord, record_to_dict


def ensure_ledger_exists(path: Path = LEDGER_PATH) -> Path:
    """Create the ledger with the required header if missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(LEDGER_COLUMNS))
            writer.writeheader()
    return path


def append_record(record: LedgerRecord | dict, path: Path = LEDGER_PATH) -> Path:
    """Append one normalized record to the ledger.

    Idempotent: a row identical to one already present is not re-appended, so
    re-running the same profile (or the test suite) does not bloat the ledger
    with duplicates.
    """
    ensure_ledger_exists(path)
    normalized = record_to_dict(record)
    key = tuple(str(normalized.get(col, "")) for col in LEDGER_COLUMNS)
    for existing in load_records(path):
        if tuple(str(existing.get(col, "")) for col in LEDGER_COLUMNS) == key:
            return path
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(LEDGER_COLUMNS))
        writer.writerow(normalized)
    return path


def load_records(path: Path = LEDGER_PATH) -> list[dict[str, str]]:
    """Load ledger records; returns an empty list when only header exists."""
    ensure_ledger_exists(path)
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def validate_record(record: LedgerRecord | dict) -> dict:
    """Return a validated normalized record without writing it."""
    return record_to_dict(record)
