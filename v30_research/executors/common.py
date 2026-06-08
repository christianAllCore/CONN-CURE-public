from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Dict, Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CANDIDATE_JSON = PROJECT_ROOT / "candidate_factory" / "results" / "candidate_portfolio.json"
CANDIDATE_CSV = PROJECT_ROOT / "candidate_factory" / "results" / "candidate_registry.csv"
RESULTS_DIR = PROJECT_ROOT / "v30_research" / "results"
DOCS_DIR = PROJECT_ROOT / "docs"

DISCLAIMER = (
    "CONN-CURE v30.1 executor output is a computational research artifact. "
    "It is not lab-ready, not clinically ready, not a treatment recommendation, "
    "and not biological validation."
)


def ensure_dirs() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(str(value).strip())
    except Exception:
        return default


def short(text: Any, n: int = 180) -> str:
    s = str(text or "").replace("\n", " ").replace("|", "/").strip()
    return s if len(s) <= n else s[: n - 3] + "..."


def load_candidates() -> List[Dict[str, Any]]:
    if CANDIDATE_JSON.exists():
        try:
            payload = json.loads(CANDIDATE_JSON.read_text(encoding="utf-8"))
            rows = payload.get("candidates", [])
            if isinstance(rows, list):
                return list(rows)
        except Exception:
            pass
    if CANDIDATE_CSV.exists():
        with CANDIDATE_CSV.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    return []


def amber_candidates(rows: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in rows if str(r.get("status", "")).upper() == "AMBER_HYPOTHESIS"]


def top(rows: Iterable[Dict[str, Any]], n: int = 20) -> List[Dict[str, Any]]:
    return sorted(rows, key=lambda r: safe_float(r.get("score", 0)), reverse=True)[:n]


def write_json(path: Path, payload: Any) -> None:
    ensure_dirs()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path: Path, rows: List[Dict[str, Any]], fieldnames: List[str]) -> None:
    ensure_dirs()
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})


def write_md(path: Path, content: str) -> None:
    ensure_dirs()
    path.write_text(content, encoding="utf-8")


def modality(row: Dict[str, Any]) -> str:
    return str(row.get("modality", "")).lower()


def gene(row: Dict[str, Any]) -> str:
    return str(row.get("gene", "")).upper()


def cid(row: Dict[str, Any]) -> str:
    return str(row.get("candidate_id", "")).strip()


def blocker(row: Dict[str, Any]) -> str:
    return str(row.get("main_blocker", "") or row.get("blocker", "")).strip()


def next_evidence(row: Dict[str, Any]) -> str:
    return str(row.get("next_required_evidence", "") or row.get("next_evidence", "")).strip()


def candidate_line(row: Dict[str, Any]) -> str:
    return f"{cid(row)} / {row.get('modality','')} / {row.get('gene','')} / score {row.get('score','')}"


def risk_bucket(row: Dict[str, Any]) -> str:
    b = blocker(row)
    g = gene(row)
    m = modality(row)
    if "MC2R_FUNCTIONAL_ENDOCRINE_RISK" in b or g == "MC2R":
        return "HARD_FUNCTIONAL_ENDOCRINE_RISK"
    if "Natural presentation" in b or "peptide" in m:
        return "NATURAL_PRESENTATION_NOT_DEMONSTRATED"
    if "WEAK_WINDOW" in b or "ventana" in b.lower() or "window" in b.lower():
        return "WEAK_APA_VS_NORMAL_WINDOW"
    if "off-target" in b.lower() or "adrenal normal" in b.lower():
        return "OFF_TARGET_REVIEW_REQUIRED"
    return "GENERAL_EVIDENCE_GAP"


def success_criteria(row: Dict[str, Any]) -> str:
    rb = risk_bucket(row)
    if rb == "HARD_FUNCTIONAL_ENDOCRINE_RISK":
        return "Independent endocrine/pharmacology review supports a diagnostic-only or safely bounded hypothesis with no ACTH-like activation claim."
    if rb == "NATURAL_PRESENTATION_NOT_DEMONSTRATED":
        return "APA tissue immunopeptidomics/MS or expert-supported evidence indicates plausible natural peptide-HLA presentation."
    if rb == "WEAK_APA_VS_NORMAL_WINDOW":
        return "Replicated APA-vs-ZG/ZF/adrenal-normal evidence shows a stronger differential window plus protein-level support."
    if rb == "OFF_TARGET_REVIEW_REQUIRED":
        return "Independent off-target review finds no hard adrenal-normal or critical-tissue blocker."
    return "A specific missing evidence item is satisfied by external data or expert review."


def stop_criteria(row: Dict[str, Any]) -> str:
    rb = risk_bucket(row)
    if rb == "HARD_FUNCTIONAL_ENDOCRINE_RISK":
        return "Any ACTH-like agonism, cortisol/steroidogenesis activation concern, or unresolved normal adrenal risk remains."
    if rb == "NATURAL_PRESENTATION_NOT_DEMONSTRATED":
        return "Natural presentation is implausible, unsupported, or contradicted by MS/expert review."
    if rb == "WEAK_APA_VS_NORMAL_WINDOW":
        return "Normal adrenal ZG/ZF expression is comparable to APA or protein evidence is absent."
    if rb == "OFF_TARGET_REVIEW_REQUIRED":
        return "Meaningful similarity/expression/off-target risk is found in adrenal normal or critical healthy tissue."
    return "No falsifiable evidence path can be defined."


def expert_question(row: Dict[str, Any]) -> str:
    rb = risk_bucket(row)
    c = cid(row)
    g = gene(row) or str(row.get("gene", ""))
    if rb == "HARD_FUNCTIONAL_ENDOCRINE_RISK":
        return f"For {c} ({g}), can the hypothesis be restricted to diagnostic/stratification use without ACTH-like receptor activation or adrenal steroidogenesis risk?"
    if rb == "NATURAL_PRESENTATION_NOT_DEMONSTRATED":
        return f"For {c} ({g}), is natural peptide-HLA presentation in APA tissue biologically plausible, and what MS/immunopeptidomics evidence would be required?"
    if rb == "WEAK_APA_VS_NORMAL_WINDOW":
        return f"For {c} ({g}), is there credible APA-vs-ZG/ZF/adrenal-normal protein-level differential expression, or should it be demoted?"
    if rb == "OFF_TARGET_REVIEW_REQUIRED":
        return f"For {c} ({g}), what healthy tissue or adrenal-normal off-target evidence would kill this hypothesis?"
    return f"For {c} ({g}), what minimum external evidence would strengthen or kill this AMBER hypothesis?"
