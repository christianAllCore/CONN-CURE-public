"""Real-data adapter (PHASE 2): discover REAL public APA / adrenal datasets via NCBI GEO (eutils).

Turns Campaign G from empty templates into a real CATALOG of public datasets that actually exist for
primary aldosteronism / aldosterone-producing adenoma / adrenal cortex. This is the bridge the
blood-signature, mutation/subtype and expression branches need: it finds the real series (accession,
title, sample count, platform, modality, mutation/steroid keywords) so a later cycle can pull a
specific expression matrix and labels.

Keys: uses NCBI_API_KEY from `multiagente_conn/.env` (via key_loader) if present for a higher rate
limit; works without it too. The key is NEVER printed and is redacted from all provenance strings.

HONESTY (hard rules): this is real dataset METADATA, not patient-level data and not the expression
matrices themselves. A real catalog hit is `DATASET_CATALOG_REAL_GEO`, above LEVEL_0 synthetic but
NOT a biological result and NOT a targeting/diagnostic/treatment claim. Paired steroidomics + confirmed
mutation cohorts may sit behind controlled access (dbGaP/EGA). Next gate: pull a matrix + labels, then wet-lab.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

try:
    from branches.molecular_concept_constructor.key_loader import has_key, load_keys
except ImportError:  # running as a plain script: sys.path[0] is this folder
    from key_loader import has_key, load_keys  # type: ignore

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
USER_AGENT = "CONN-CURE-frontier-geo-adapter/1.0 (research-only; hypothesis-generating)"
TRUTH_REAL = "DATASET_CATALOG_REAL_GEO"
SRC_REAL = "ncbi_geo_eutils_real"

MUTATION_GENES = ("KCNJ5", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1", "CLCN2", "CACNA1H", "MCOLN3")
STEROID_TERMS = ("aldosterone", "cortisol", "18-oxo", "18-hydroxy", "cyp11b", "steroid", "renin")
DISEASE_TERMS = ("aldosteron", "adrenal", "zona glomerulosa", "conn syndrome", "apa", "adenoma", "hyperplasia")
MODALITY_TERMS = {
    "rna_seq": ("rna-seq", "rna sequencing", "high throughput sequencing", "transcriptom"),
    "single_cell": ("single cell", "single-cell", "scrna", "snrna"),
    "microarray": ("array", "microarray"),
    "methylation": ("methylation", "methylome"),
    "proteomics": ("proteom", "mass spectrometry", "lc-ms"),
    "spatial": ("spatial",),
}

ROW_FIELDS = [
    "gse_accession", "title", "n_samples", "taxon", "gdstype", "platform_gpl",
    "data_modality", "mutation_genes_found", "has_mutation_keyword", "has_steroid_keyword",
    "is_human", "pubmed_ids", "relevance_score", "inference_source", "truth_level",
    "provenance", "why_relevant", "blockers", "next_step",
]


# --------------------------------------------------------------------------------------
# Pure logic (offline-testable)
# --------------------------------------------------------------------------------------
def build_query() -> str:
    return ('("primary aldosteronism"[All Fields] OR "aldosterone producing adenoma"[All Fields] '
            'OR "aldosterone-producing"[All Fields] OR aldosteronism[All Fields] '
            'OR ("adrenal cortex"[All Fields] AND (aldosterone[All Fields] OR steroid[All Fields]))) '
            'AND "Homo sapiens"[Organism]')


def classify_modality(text: str) -> str:
    t = text.lower()
    found = [name for name, terms in MODALITY_TERMS.items() if any(term in t for term in terms)]
    return "|".join(found) if found else "unknown"


def score_record(title: str, summary: str, n_samples: int, taxon: str) -> dict[str, Any]:
    """Transparent relevance scoring from real metadata. Pure -> unit-testable offline."""
    text = f"{title} {summary}".lower()
    genes = sorted({g for g in MUTATION_GENES if g.lower() in text})
    has_mut = bool(genes) or "mutation" in text or "somatic" in text
    has_steroid = any(s in text for s in STEROID_TERMS)
    n_disease = sum(1 for d in DISEASE_TERMS if d in text)
    is_human = "homo sapiens" in (taxon or "").lower()
    modality = classify_modality(text)

    score = 0.0
    score += 2.0 * min(n_disease, 3)          # on-topic disease terms (capped)
    score += 3.0 if genes else 0.0            # names a real APA driver gene
    score += 1.5 if has_steroid else 0.0
    score += 1.0 if has_mut else 0.0
    score += 1.0 if is_human else 0.0
    score += 0.5 if modality != "unknown" else 0.0
    score += min(max(n_samples, 0), 100) / 50.0  # mild reward for cohort size (cap)
    return {
        "data_modality": modality,
        "mutation_genes_found": "|".join(genes),
        "has_mutation_keyword": has_mut,
        "has_steroid_keyword": has_steroid,
        "is_human": is_human,
        "relevance_score": round(score, 3),
    }


def normalize_records(esummary_result: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    uids = esummary_result.get("uids", [])
    for uid in uids:
        r = esummary_result.get(uid, {})
        if str(r.get("entrytype", "")).upper() not in ("GSE", "GDS"):
            continue
        try:
            n = int(r.get("n_samples") or 0)
        except (TypeError, ValueError):
            n = 0
        sc = score_record(r.get("title", ""), r.get("summary", ""), n, r.get("taxon", ""))
        acc = r.get("accession") or (f"GSE{r.get('gse')}" if r.get("gse") else uid)
        prov = f"NCBI GEO eutils db=gds uid={uid} (api_key=***redacted***)"
        rows.append({
            "gse_accession": acc, "title": r.get("title", ""), "n_samples": n,
            "taxon": r.get("taxon", ""), "gdstype": r.get("gdstype", ""),
            "platform_gpl": r.get("gpl", ""), "pubmed_ids": "|".join(str(x) for x in r.get("pubmedids", []) or []),
            "inference_source": SRC_REAL, "truth_level": TRUTH_REAL, "provenance": prov,
            "why_relevant": ("real public dataset metadata; on-topic disease/gene/steroid terms scored, "
                             "not a biological result"),
            "blockers": ("metadata only — expression matrix + labels not yet downloaded; paired "
                         "steroidomics+confirmed-mutation cohorts may need controlled access (dbGaP/EGA)"),
            "next_step": "download series matrix + sample labels, QC, then join into the relevant campaign",
            **sc,
        })
    rows.sort(key=lambda x: x["relevance_score"], reverse=True)
    return rows


# --------------------------------------------------------------------------------------
# IO layer (network)
# --------------------------------------------------------------------------------------
def _api_key_suffix() -> str:
    key = os.environ.get("NCBI_API_KEY")
    return f"&api_key={urllib.parse.quote(key)}" if key else ""


def _http_get_json(url: str, timeout: int = 40) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def esearch_ids(term: str, retmax: int = 60, timeout: int = 40) -> list[str]:
    url = (f"{EUTILS}/esearch.fcgi?db=gds&term={urllib.parse.quote(term)}"
           f"&retmax={retmax}&retmode=json{_api_key_suffix()}")
    return _http_get_json(url, timeout=timeout).get("esearchresult", {}).get("idlist", [])


def esummary(ids: list[str], timeout: int = 40) -> dict[str, Any]:
    if not ids:
        return {"uids": []}
    url = (f"{EUTILS}/esummary.fcgi?db=gds&id={','.join(ids)}&retmode=json{_api_key_suffix()}")
    return _http_get_json(url, timeout=timeout).get("result", {"uids": []})


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------
def run(out_dir: str | os.PathLike[str], retmax: int = 60, timeout: int = 40) -> dict[str, Any]:
    load_keys()  # pulls NCBI_API_KEY etc. from multiagente_conn/.env if present (values never printed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "geo_apa_adrenal_catalog.csv"
    manifest_path = out / "geo_real_adapter_manifest.json"

    try:
        ids = esearch_ids(build_query(), retmax=retmax, timeout=timeout)
        result = esummary(ids, timeout=timeout)
    except Exception as exc:  # noqa: BLE001 - degrade honestly per PHASE 2
        manifest = {"status": "REAL_INPUT_MISSING", "source": "NCBI GEO eutils",
                    "blocker": f"{type(exc).__name__}: {exc}", "ncbi_api_key": ("<set>" if has_key("NCBI_API_KEY") else "<missing>")}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    rows = normalize_records(result)
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=ROW_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    manifest = {
        "status": "DATASET_CATALOG",
        "source": "NCBI GEO eutils (db=gds)",
        "ncbi_api_key": ("<set>" if has_key("NCBI_API_KEY") else "<missing>"),
        "query": build_query(),
        "truth_level": TRUTH_REAL,
        "counts": {"ids_found": len(ids), "catalog_rows": len(rows),
                   "with_mutation_keyword": sum(1 for r in rows if r["has_mutation_keyword"]),
                   "with_driver_gene": sum(1 for r in rows if r["mutation_genes_found"])},
        "honesty": ("Real dataset metadata only. NOT patient data, NOT expression matrices, NOT a "
                    "biological/diagnostic/treatment claim. Next gate: pull matrix+labels, then wet-lab."),
        "outputs": {"catalog_csv": str(csv_path)},
        "top5": [{k: r[k] for k in ("gse_accession", "title", "n_samples", "mutation_genes_found", "relevance_score")}
                 for r in rows[:5]],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description="Real NCBI GEO APA/adrenal dataset catalog (PHASE 2).")
    ap.add_argument("--out", default=str(Path("research_workflows/reports/apa_discovery_factory/real_inputs")))
    ap.add_argument("--retmax", type=int, default=60)
    args = ap.parse_args()
    m = run(args.out, retmax=args.retmax)
    print(json.dumps({k: m.get(k) for k in ("status", "ncbi_api_key", "counts", "truth_level", "top5")}, indent=2))


if __name__ == "__main__":
    main()
