from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "v30_2_evidence"
RESULTS = PROJECT_ROOT / "v30_research" / "results"
DOCS = PROJECT_ROOT / "docs"

VARIANTS_FILE = DATA_DIR / "v30_2_variants.csv"
VARIANTS_TEMPLATE = DATA_DIR / "v30_2_variants_template.csv"
HLA_FILE = DATA_DIR / "v30_2_hla.csv"
HLA_TEMPLATE = DATA_DIR / "v30_2_hla_template.csv"

OUT_CSV = RESULTS / "v30_2_controlled_peptide_windows.csv"
OUT_JSON = RESULTS / "v30_2_controlled_peptide_windows.json"
OUT_MD = DOCS / "V30_2_CANDIDATE_EXPANSION_REPORT.md"

DISCLAIMER = (
    "CONN-CURE v30.2 controlled expansion generates review queues from user-provided "
    "real variant/HLA context. It does not validate binding, natural presentation, "
    "safety, or lab readiness."
)


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _read_csv(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _placeholder(value: Any) -> bool:
    s = str(value or "").strip()
    return not s or s.upper().startswith("ADD_")


def _valid_seq(seq: str) -> bool:
    seq = str(seq or "").strip().upper()
    if _placeholder(seq):
        return False
    allowed = set("ACDEFGHIKLMNPQRSTVWY")
    return bool(seq) and all(ch in allowed for ch in seq)


def _windows(seq: str, center: int, min_len: int = 8, max_len: int = 11) -> List[str]:
    seq = seq.strip().upper()
    out = []
    for length in range(min_len, max_len + 1):
        for start in range(center - length + 1, center + 1):
            end = start + length
            if start < 0 or end > len(seq):
                continue
            if start <= center < end:
                pep = seq[start:end]
                if pep not in out:
                    out.append(pep)
    return out


def expand() -> Dict[str, Any]:
    RESULTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)

    variants_path = VARIANTS_FILE if VARIANTS_FILE.exists() else VARIANTS_TEMPLATE
    hla_path = HLA_FILE if HLA_FILE.exists() else HLA_TEMPLATE

    variants = _read_csv(variants_path)
    hlas = _read_csv(hla_path)

    hla_rows = [
        h for h in hlas
        if not _placeholder(h.get("allele")) and not _placeholder(h.get("source_name"))
    ]

    rows = []
    skipped = []
    for v in variants:
        wt = str(v.get("wildtype_context_seq", "")).strip().upper()
        mt = str(v.get("mutant_context_seq", "")).strip().upper()
        if not (_valid_seq(wt) and _valid_seq(mt)):
            skipped.append({**v, "skip_reason": "missing_or_placeholder_context_sequence"})
            continue
        try:
            center = int(str(v.get("variant_index_0_based", "")).strip())
        except Exception:
            center = min(len(mt), len(wt)) // 2
        if center < 0 or center >= len(mt):
            skipped.append({**v, "skip_reason": "variant_index_out_of_range"})
            continue

        wt_windows = set(_windows(wt, center))
        mt_windows = _windows(mt, center)

        for pep in mt_windows:
            differs_from_wt = pep not in wt_windows
            for h in (hla_rows or [{"allele": "HLA_CONTEXT_REQUIRED", "population": "", "frequency": "", "source_name": "", "source_url_or_ref": ""}]):
                rows.append({
                    "gene": v.get("gene", ""),
                    "mutation_id": v.get("mutation_id", ""),
                    "protein_change": v.get("protein_change", ""),
                    "peptide": pep,
                    "peptide_length": len(pep),
                    "differs_from_wildtype_window": "yes" if differs_from_wt else "no",
                    "hla_allele": h.get("allele", ""),
                    "hla_population": h.get("population", ""),
                    "hla_frequency": h.get("frequency", ""),
                    "variant_source": v.get("source_name", ""),
                    "hla_source": h.get("source_name", ""),
                    "status": "EXPANSION_REVIEW_QUEUE" if differs_from_wt else "LOW_PRIORITY_WILDTYPE_OVERLAP",
                    "required_next_step": "run binding/stability/processing + natural presentation review; do not promote automatically",
                })

    fields = [
        "gene", "mutation_id", "protein_change", "peptide", "peptide_length",
        "differs_from_wildtype_window", "hla_allele", "hla_population",
        "hla_frequency", "variant_source", "hla_source", "status", "required_next_step",
    ]

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow(row)

    payload = {
        "generated_at": now(),
        "schema_version": "v30.2",
        "disclaimer": DISCLAIMER,
        "variants_file_used": str(variants_path.relative_to(PROJECT_ROOT)),
        "hla_file_used": str(hla_path.relative_to(PROJECT_ROOT)),
        "windows_generated": len(rows),
        "skipped_variants": skipped,
        "rows": rows,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# CONN-CURE v30.2 - Controlled Candidate Expansion Report",
        "",
        f"Generated: {payload['generated_at']}",
        "",
        f"> {DISCLAIMER}",
        "",
        f"- Variants file used: `{payload['variants_file_used']}`",
        f"- HLA file used: `{payload['hla_file_used']}`",
        f"- Peptide-HLA review rows generated: **{len(rows)}**",
        f"- Skipped variants: **{len(skipped)}**",
        "",
        "## Top generated review rows",
        "",
        "| gene | mutation | peptide | len | HLA | status |",
        "|---|---|---:|---:|---|---|",
    ]

    for row in rows[:50]:
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            row["gene"], row["mutation_id"], row["peptide"], row["peptide_length"],
            row["hla_allele"], row["status"],
        ))

    if skipped:
        lines.extend(["", "## Skipped variants", ""])
        for row in skipped:
            lines.append(f"- {row.get('gene','')} / {row.get('mutation_id','')}: {row.get('skip_reason','')}")

    lines.extend([
        "",
        "## Interpretation",
        "",
        "Generated windows are not candidates by themselves. They are a controlled review queue that still requires binding/stability/processing checks and natural presentation evidence.",
    ])
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    return {
        "report": str(OUT_MD.relative_to(PROJECT_ROOT)),
        "csv": str(OUT_CSV.relative_to(PROJECT_ROOT)),
        "json": str(OUT_JSON.relative_to(PROJECT_ROOT)),
        "windows_generated": len(rows),
        "skipped_variants": len(skipped),
    }


def main() -> int:
    print(json.dumps(expand(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
