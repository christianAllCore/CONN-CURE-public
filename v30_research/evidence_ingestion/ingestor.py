from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from v30_research.executors.common import load_candidates, amber_candidates, safe_float, cid, gene, modality, short

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "v30_2_evidence"
RESULTS = PROJECT_ROOT / "v30_research" / "results"
DOCS = PROJECT_ROOT / "docs"

EVIDENCE_FILE = DATA_DIR / "v30_2_evidence_matrix.csv"
EVIDENCE_TEMPLATE = DATA_DIR / "v30_2_evidence_matrix_template.csv"

OUT_JSON = RESULTS / "v30_2_evidence_ingestion.json"
OUT_CSV = RESULTS / "v30_2_candidate_evidence_update.csv"
OUT_MD = DOCS / "V30_2_EVIDENCE_INGESTION_REPORT.md"

DISCLAIMER = (
    "CONN-CURE v30.2 evidence ingestion uses user-provided/local evidence tables. "
    "It does not verify the truth of sources automatically and does not declare "
    "GREEN or LAB_READY candidates."
)


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _read_csv(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _is_blank_or_placeholder(value: Any) -> bool:
    s = str(value or "").strip()
    if not s:
        return True
    bad = ["ADD_", "Replace this example", "unknown"]
    return any(s.startswith(x) or x.lower() == x.lower() for x in [] ) or s.upper().startswith("ADD_")


def _has_real_ref(row: Dict[str, Any]) -> bool:
    ref = str(row.get("source_url_or_ref", "")).strip()
    src = str(row.get("source_name", "")).strip()
    return bool(ref and not ref.upper().startswith("ADD_") and src and not src.upper().startswith("ADD_"))


def _confidence(row: Dict[str, Any]) -> str:
    c = str(row.get("confidence", "")).strip().lower()
    return c if c in {"low", "medium", "high"} else "low"


def _has_protein(row: Dict[str, Any]) -> bool:
    return str(row.get("protein_evidence", "")).strip().lower() in {"yes", "true", "present", "supported", "positive"}


def _has_surface(row: Dict[str, Any]) -> bool:
    return str(row.get("surface_evidence", "")).strip().lower() in {"yes", "true", "present", "supported", "positive"}


def _has_presentation(row: Dict[str, Any]) -> bool:
    return str(row.get("peptide_presentation_evidence", "")).strip().lower() in {"yes", "true", "present", "supported", "positive"}


def _apa_window(row: Dict[str, Any]) -> float | None:
    apa = safe_float(row.get("apa_signal", ""), None)
    normal_values = [
        safe_float(row.get("zg_signal", ""), None),
        safe_float(row.get("zf_signal", ""), None),
        safe_float(row.get("normal_adrenal_signal", ""), None),
    ]
    normal_values = [v for v in normal_values if v is not None]
    if apa is None or not normal_values:
        return None
    return apa - max(normal_values)


def _evidence_strength(row: Dict[str, Any], candidate: Dict[str, Any]) -> str:
    if not _has_real_ref(row):
        return "PLACEHOLDER_OR_UNREFERENCED"

    m = modality(candidate)
    window = _apa_window(row)
    conf = _confidence(row)

    if "peptide" in m:
        if _has_presentation(row) and conf in {"medium", "high"}:
            return "PRESENTATION_EVIDENCE_REVIEW_PRIORITY"
        return "PEPTIDE_PRESENTATION_STILL_MISSING"

    if "surface" in m or "theranostic" in m:
        if window is not None and window > 0 and (_has_protein(row) or _has_surface(row)):
            if conf == "high":
                return "APA_WINDOW_WITH_PROTEIN_REVIEW_PRIORITY"
            return "APA_WINDOW_WITH_PARTIAL_EVIDENCE"
        if window is not None and window <= 0:
            return "NO_APA_WINDOW_OR_NORMAL_ADRENAL_CONCERN"
        return "SURFACE_PROTEIN_EVIDENCE_STILL_MISSING"

    return "GENERAL_EVIDENCE_REVIEW"


def _recommendation(strengths: List[str]) -> str:
    if not strengths:
        return "NO_NEW_EVIDENCE"
    if any(s in strengths for s in ["PRESENTATION_EVIDENCE_REVIEW_PRIORITY", "APA_WINDOW_WITH_PROTEIN_REVIEW_PRIORITY"]):
        return "AMBER_REVIEW_PRIORITY"
    if any(s in strengths for s in ["NO_APA_WINDOW_OR_NORMAL_ADRENAL_CONCERN"]):
        return "DEMOTE_OR_KEEP_BLOCKED_PENDING_REVIEW"
    if any(s in strengths for s in ["APA_WINDOW_WITH_PARTIAL_EVIDENCE"]):
        return "AMBER_NEEDS_REPLICATION"
    return "AMBER_EVIDENCE_STILL_MISSING"


def ingest() -> Dict[str, Any]:
    RESULTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)

    candidates = amber_candidates(load_candidates())
    by_candidate = {cid(c): c for c in candidates}
    by_gene = defaultdict(list)
    for c in candidates:
        by_gene[gene(c)].append(c)

    evidence_path = EVIDENCE_FILE if EVIDENCE_FILE.exists() else EVIDENCE_TEMPLATE
    rows = _read_csv(evidence_path)

    evidence_by_candidate = defaultdict(list)
    unmatched = []
    for row in rows:
        candidate_id = str(row.get("candidate_id", "")).strip()
        g = str(row.get("gene", "")).strip().upper()

        if candidate_id and candidate_id in by_candidate:
            evidence_by_candidate[candidate_id].append(row)
        elif g and g in by_gene:
            for c in by_gene[g]:
                evidence_by_candidate[cid(c)].append(row)
        else:
            unmatched.append(row)

    updates = []
    for c in candidates:
        evs = evidence_by_candidate.get(cid(c), [])
        strengths = [_evidence_strength(e, c) for e in evs]
        updates.append({
            "candidate_id": cid(c),
            "gene": c.get("gene", ""),
            "modality": c.get("modality", ""),
            "score": c.get("score", ""),
            "current_status": c.get("status", ""),
            "evidence_rows": len(evs),
            "strengths": ";".join(strengths),
            "v30_2_recommendation": _recommendation(strengths),
            "note": "This is not GREEN/LAB_READY. It is evidence routing for expert review.",
        })

    fields = list(updates[0].keys()) if updates else [
        "candidate_id", "gene", "modality", "score", "current_status", "evidence_rows",
        "strengths", "v30_2_recommendation", "note"
    ]

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in updates:
            w.writerow(row)

    payload = {
        "generated_at": now(),
        "schema_version": "v30.2",
        "disclaimer": DISCLAIMER,
        "evidence_file_used": str(evidence_path.relative_to(PROJECT_ROOT)),
        "candidate_updates": updates,
        "unmatched_rows": unmatched,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# CONN-CURE v30.2 - Evidence Ingestion Report",
        "",
        f"Generated: {payload['generated_at']}",
        "",
        f"> {DISCLAIMER}",
        "",
        f"- Evidence file used: `{payload['evidence_file_used']}`",
        f"- AMBER candidates evaluated: **{len(candidates)}**",
        f"- Unmatched evidence rows: **{len(unmatched)}**",
        "",
        "## Candidate evidence update",
        "",
        "| candidate_id | gene | modality | evidence rows | v30.2 recommendation | strengths |",
        "|---|---:|---:|---:|---|---|",
    ]

    for row in updates:
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            row["candidate_id"],
            row["gene"],
            row["modality"],
            row["evidence_rows"],
            row["v30_2_recommendation"],
            short(row["strengths"], 160),
        ))

    lines.extend([
        "",
        "## Interpretation",
        "",
        "v30.2 does not convert candidates to GREEN or LAB_READY. It routes candidates into: AMBER_REVIEW_PRIORITY, AMBER_NEEDS_REPLICATION, DEMOTE_OR_KEEP_BLOCKED_PENDING_REVIEW, or AMBER_EVIDENCE_STILL_MISSING.",
        "",
    ])

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    return {
        "report": str(OUT_MD.relative_to(PROJECT_ROOT)),
        "csv": str(OUT_CSV.relative_to(PROJECT_ROOT)),
        "json": str(OUT_JSON.relative_to(PROJECT_ROOT)),
        "evidence_file_used": str(evidence_path.relative_to(PROJECT_ROOT)),
        "updates": len(updates),
    }


def main() -> int:
    print(json.dumps(ingest(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
