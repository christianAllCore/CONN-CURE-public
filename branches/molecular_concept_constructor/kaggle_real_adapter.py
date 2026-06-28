"""Real-data adapter (PHASE 2): catalog REAL Kaggle datasets relevant to APA / adrenal / endocrine.

Uses KAGGLE_USERNAME + KAGGLE_API_TOKEN (from multiagente_conn/.env via key_loader) with HTTP Basic auth
against the public Kaggle REST API. No kaggle pip package needed. The token is NEVER printed and is
redacted from provenance.

HONESTY: Kaggle is a general ML-dataset hub; APA-specific clinical cohorts are scarce there. This
adapter honestly reports what exists (often broader endocrine/clinical/omics ML datasets), as a real
catalog (`DATASET_CATALOG_REAL_KAGGLE`), not patient data and not a biological result. Downloading a
dataset still requires accepting its license/terms.
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

try:
    from branches.molecular_concept_constructor.key_loader import has_key, load_keys
except ImportError:
    from key_loader import has_key, load_keys  # type: ignore

KAGGLE_API = "https://www.kaggle.com/api/v1"
TRUTH_REAL = "DATASET_CATALOG_REAL_KAGGLE"
SRC_REAL = "kaggle_rest_real"

SEARCH_TERMS = ("aldosterone", "adrenal", "primary aldosteronism", "cushing", "endocrine",
                "steroid metabolomics", "pheochromocytoma", "hypertension steroid")
RELEVANCE_KEYWORDS = ("aldosteron", "adrenal", "cushing", "steroid", "endocrine", "cortisol",
                      "pheochromocytoma", "hyperaldosteron", "renin", "conn")

ROW_FIELDS = ["kaggle_ref", "title", "subtitle", "total_bytes", "download_count", "vote_count",
              "usability_rating", "last_updated", "matched_terms", "relevance_score",
              "inference_source", "truth_level", "provenance", "blockers", "next_step"]


# --------------------------------------------------------------------------------------
# Pure logic (offline-testable)
# --------------------------------------------------------------------------------------
def score_dataset(title: str, subtitle: str) -> dict[str, Any]:
    text = f"{title} {subtitle}".lower()
    matched = sorted({k for k in RELEVANCE_KEYWORDS if k in text})
    return {"matched_terms": "|".join(matched), "relevance_score": round(float(len(matched)), 3)}


def normalize_datasets(raw_by_term: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Dedupe by ref across all search terms, score by relevance, sort."""
    seen: dict[str, dict[str, Any]] = {}
    for _term, items in raw_by_term.items():
        for it in items or []:
            ref = it.get("ref")
            if not ref or ref in seen:
                continue
            sc = score_dataset(it.get("title", ""), it.get("subtitle", ""))
            seen[ref] = {
                "kaggle_ref": ref, "title": it.get("title", ""), "subtitle": it.get("subtitle", ""),
                "total_bytes": it.get("totalBytes", ""), "download_count": it.get("downloadCount", ""),
                "vote_count": it.get("voteCount", ""), "usability_rating": it.get("usabilityRating", ""),
                "last_updated": it.get("lastUpdated", ""),
                "inference_source": SRC_REAL, "truth_level": TRUTH_REAL,
                "provenance": f"Kaggle REST {KAGGLE_API}/datasets/list (Basic auth, token=***redacted***)",
                "blockers": "general ML hub; rarely APA-specific patient data; license/terms apply on download",
                "next_step": "if relevant: download via Kaggle API, inspect schema, then join into a campaign",
                **sc,
            }
    return sorted(seen.values(), key=lambda x: x["relevance_score"], reverse=True)


# --------------------------------------------------------------------------------------
# IO layer (network)
# --------------------------------------------------------------------------------------
def _auth_header() -> dict[str, str]:
    u = os.environ.get("KAGGLE_USERNAME", "")
    k = os.environ.get("KAGGLE_API_TOKEN", "")
    tok = base64.b64encode(f"{u}:{k}".encode()).decode()
    return {"Authorization": f"Basic {tok}", "User-Agent": "conn-cure-adapter"}


def search_datasets(term: str, page: int = 1, timeout: int = 30) -> list[dict[str, Any]]:
    url = f"{KAGGLE_API}/datasets/list?search={urllib.parse.quote(term)}&page={page}"
    req = urllib.request.Request(url, headers=_auth_header())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data if isinstance(data, list) else data.get("datasets", [])


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------
def run(out_dir: str | os.PathLike[str], timeout: int = 30) -> dict[str, Any]:
    load_keys()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "kaggle_apa_adrenal_catalog.csv"
    manifest_path = out / "kaggle_real_adapter_manifest.json"

    if not (has_key("KAGGLE_USERNAME") and has_key("KAGGLE_API_TOKEN")):
        manifest = {"status": "REAL_INPUT_MISSING", "source": "Kaggle REST",
                    "blocker": "KAGGLE_USERNAME / KAGGLE_API_TOKEN missing in multiagente_conn/.env"}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    raw_by_term: dict[str, list[dict[str, Any]]] = {}
    errors: dict[str, str] = {}
    for term in SEARCH_TERMS:
        try:
            raw_by_term[term] = search_datasets(term, timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - per-term best effort
            errors[term] = f"{type(exc).__name__}: {str(exc)[:120]}"

    rows = normalize_datasets(raw_by_term)
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=ROW_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    manifest = {
        "status": "DATASET_CATALOG" if rows else "REAL_INPUT_MISSING",
        "source": "Kaggle REST (datasets/list)",
        "kaggle_auth": ("<set>" if has_key("KAGGLE_API_TOKEN") else "<missing>"),
        "search_terms": list(SEARCH_TERMS),
        "errors": errors,
        "truth_level": TRUTH_REAL,
        "counts": {"unique_datasets": len(rows),
                   "with_relevance": sum(1 for r in rows if r["relevance_score"] > 0)},
        "honesty": ("Real Kaggle dataset metadata. Kaggle rarely has APA-specific patient data; mostly "
                    "general ML/clinical datasets. NOT patient data, NOT a biological result."),
        "outputs": {"catalog_csv": str(csv_path)},
        "top5": [{k: r[k] for k in ("kaggle_ref", "title", "matched_terms", "relevance_score")}
                 for r in rows[:5]],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description="Real Kaggle APA/adrenal/endocrine dataset catalog (PHASE 2).")
    ap.add_argument("--out", default=str(Path("research_workflows/reports/apa_discovery_factory/real_inputs")))
    args = ap.parse_args()
    m = run(args.out)
    print(json.dumps({k: m.get(k) for k in ("status", "kaggle_auth", "counts", "errors", "top5")}, indent=2))


if __name__ == "__main__":
    main()
