"""Real-data adapter (PHASE 2): ChEMBL aldosterone-synthase selectivity.

This is the FIRST non-synthetic input in the frontier factory. It pulls REAL measured
bioactivity from the public ChEMBL REST API (no API key) and computes a real CYP11B2 vs
CYP11B1 selectivity ranking.

Why this target pair: in primary aldosteronism, the drug-discovery problem is inhibiting
CYP11B2 (aldosterone synthase) WITHOUT inhibiting CYP11B1 (cortisol synthase). The two enzymes
share ~93% identity, so selectivity is the whole game. Selectivity here = IC50(CYP11B1)/IC50(CYP11B2):
ratio > 1 means more potent on the aldosterone target than on the cortisol counter-target.

HONESTY (hard rules, do not remove):
- These are REAL in-vitro biochemical IC50 values, so rows are DATASET_SUPPORTED, NOT LEVEL_0 smoke.
- Real potency/selectivity is NOT safety, NOT in-vivo efficacy, NOT a treatment and NOT a cure.
- Aggregating multiple assays by median hides assay heterogeneity; this is a screening prior only.
- A molecule with no CYP11B1 counter-measurement CANNOT claim selectivity.
- Next gate is wet-lab: real enzyme/cell selectivity assay, then ADME/tox, before any further claim.

Source: ChEMBL REST, https://www.ebi.ac.uk/chembl/api/data/ . Targets resolved at runtime;
human CYP11B2 = CHEMBL2722, human CYP11B1 = CHEMBL1908.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

CHEMBL_BASE = "https://www.ebi.ac.uk/chembl/api/data"
TARGET_CYP11B2 = "CHEMBL2722"   # aldosterone synthase (human) — the on-target
TARGET_CYP11B1 = "CHEMBL1908"   # 11-beta-hydroxylase / cortisol synthase (human) — the counter-target
STANDARD_TYPE = "IC50"
USER_AGENT = "CONN-CURE-frontier-chembl-adapter/1.0 (research-only; hypothesis-generating)"

# molecule output schema (kept close to the frontier candidate spirit, molecule track)
ROW_FIELDS = [
    "candidate_id", "candidate_type", "on_target", "counter_target",
    "cyp11b2_ic50_nM_median", "n_cyp11b2", "cyp11b1_ic50_nM_median", "n_cyp11b1",
    "has_counter_target_data", "selectivity_b1_over_b2", "pic50_cyp11b2",
    "selectivity_score", "inference_source", "truth_level", "provenance",
    "why_not_trivial", "why_it_may_fail", "next_experiment", "kill_criterion", "blockers",
]

TRUTH_REAL = "DATASET_SUPPORTED_REAL_CHEMBL"
SRC_REAL = "chembl_rest_real_ic50"


# --------------------------------------------------------------------------------------
# IO layer (network) — kept thin so the pure logic below stays unit-testable offline
# --------------------------------------------------------------------------------------
def _http_get_json(url: str, timeout: int = 40) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def resolve_human_target(query: str, timeout: int = 40) -> str | None:
    """Resolve a human target ChEMBL id by name; returns None on failure."""
    url = f"{CHEMBL_BASE}/target/search?q={urllib.parse.quote(query)}&format=json"
    data = _http_get_json(url, timeout=timeout)
    for t in data.get("targets", []):
        if t.get("organism") == "Homo sapiens":
            return t.get("target_chembl_id")
    return None


def fetch_ic50_activities(target_id: str, max_records: int = 6000, timeout: int = 40,
                          sleep_s: float = 0.2) -> list[dict[str, Any]]:
    """Page through ChEMBL IC50 activities for a target. Returns trimmed dicts."""
    out: list[dict[str, Any]] = []
    limit = 1000
    offset = 0
    while len(out) < max_records:
        url = (f"{CHEMBL_BASE}/activity?target_chembl_id={target_id}"
               f"&standard_type={STANDARD_TYPE}&limit={limit}&offset={offset}&format=json")
        data = _http_get_json(url, timeout=timeout)
        acts = data.get("activities", [])
        if not acts:
            break
        for a in acts:
            out.append({
                "molecule_chembl_id": a.get("molecule_chembl_id"),
                "standard_value": a.get("standard_value"),
                "standard_units": a.get("standard_units"),
                "standard_relation": a.get("standard_relation"),
            })
        offset += limit
        if not data.get("page_meta", {}).get("next"):
            break
        time.sleep(sleep_s)
    return out


# --------------------------------------------------------------------------------------
# Pure logic (offline-testable)
# --------------------------------------------------------------------------------------
def aggregate_median_potency(activities: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """molecule -> {median_nM, n}. Keeps only exact (=) nM measurements with positive value."""
    buckets: dict[str, list[float]] = {}
    for a in activities:
        mol = a.get("molecule_chembl_id")
        val = a.get("standard_value")
        units = a.get("standard_units")
        rel = a.get("standard_relation")
        if not mol or units != "nM" or val in (None, ""):
            continue
        if rel not in (None, "=", "'='"):
            continue
        try:
            f = float(val)
        except (TypeError, ValueError):
            continue
        if f <= 0:
            continue
        buckets.setdefault(mol, []).append(f)
    return {mol: {"median_nM": round(statistics.median(v), 3), "n": len(v)} for mol, v in buckets.items()}


def compute_selectivity(b2: dict[str, dict[str, Any]], b1: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Build per-molecule rows for every molecule with a real CYP11B2 IC50.

    selectivity_b1_over_b2 = IC50(CYP11B1)/IC50(CYP11B2); >1 favours the aldosterone target.
    selectivity_score = pIC50(CYP11B2) + log10(selectivity) when counter-data exists, else pIC50 only.
    """
    rows: list[dict[str, Any]] = []
    for mol, b2v in b2.items():
        ic50_b2 = b2v["median_nM"]
        pic50_b2 = round(9.0 - math.log10(ic50_b2), 3)  # nM -> pIC50
        b1v = b1.get(mol)
        if b1v:
            ic50_b1 = b1v["median_nM"]
            sel = round(ic50_b1 / ic50_b2, 3)
            score = round(pic50_b2 + math.log10(sel), 3)
        else:
            ic50_b1 = None
            sel = None
            score = round(pic50_b2 - 1.0, 3)  # penalise: no counter-target evidence => cannot claim selectivity
        rows.append({
            "molecule_chembl_id": mol,
            "cyp11b2_ic50_nM_median": ic50_b2, "n_cyp11b2": b2v["n"],
            "cyp11b1_ic50_nM_median": ic50_b1, "n_cyp11b1": (b1v["n"] if b1v else 0),
            "has_counter_target_data": bool(b1v),
            "selectivity_b1_over_b2": sel, "pic50_cyp11b2": pic50_b2,
            "selectivity_score": score,
        })
    rows.sort(key=lambda r: (r["has_counter_target_data"], r["selectivity_score"]), reverse=True)
    return rows


def build_candidate_rows(ranked: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prov = (f"ChEMBL REST {CHEMBL_BASE}; on-target={TARGET_CYP11B2} (CYP11B2); "
            f"counter-target={TARGET_CYP11B1} (CYP11B1); standard_type=IC50; agg=median(nM, relation '=')")
    out = []
    for i, r in enumerate(ranked):
        has = r["has_counter_target_data"]
        out.append({
            "candidate_id": f"REAL-CHEMBL-{r['molecule_chembl_id']}",
            "candidate_type": "molecule_real_bioactivity",
            "on_target": "CYP11B2_aldosterone_synthase",
            "counter_target": "CYP11B1_cortisol_synthase",
            "cyp11b2_ic50_nM_median": r["cyp11b2_ic50_nM_median"], "n_cyp11b2": r["n_cyp11b2"],
            "cyp11b1_ic50_nM_median": r["cyp11b1_ic50_nM_median"], "n_cyp11b1": r["n_cyp11b1"],
            "has_counter_target_data": has,
            "selectivity_b1_over_b2": r["selectivity_b1_over_b2"],
            "pic50_cyp11b2": r["pic50_cyp11b2"],
            "selectivity_score": r["selectivity_score"],
            "inference_source": SRC_REAL,
            "truth_level": TRUTH_REAL,
            "provenance": prov,
            "why_not_trivial": ("real measured IC50 on both aldosterone and cortisol synthase; "
                                "selectivity computed across two enzymes, not a single readout"
                                if has else "real measured CYP11B2 IC50, but no CYP11B1 counter-data"),
            "why_it_may_fail": ("in-vitro biochemical potency need not hold in cells/in-vivo; assay "
                                "heterogeneity collapsed by median; selectivity window may be too narrow"),
            "next_experiment": ("orthogonal CYP11B2-vs-CYP11B1 enzyme + adrenal-cell selectivity assay, "
                                "then ADME/hERG/CYP off-target panel"),
            "kill_criterion": ("selectivity_b1_over_b2 <= 1 in an orthogonal assay, or loss of potency in "
                               "cell-based CYP11B2 assay"),
            "blockers": ("real in-vitro != safety/efficacy; no in-vivo, no human use, no dose; "
                         "no counter-target data" if not has else "real in-vitro != safety/efficacy; "
                         "no in-vivo, no human use, no dose"),
        })
    return out


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------
def run(out_dir: str | os.PathLike[str], use_cache: bool = False, max_records: int = 6000,
        timeout: int = 40) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    raw_path = out / "chembl_cyp11b2_activities_raw.json"
    csv_path = out / "chembl_cyp11b2_selectivity.csv"
    manifest_path = out / "chembl_real_adapter_manifest.json"

    status = "DATASET_SUPPORTED"
    blocker = None
    try:
        if use_cache and raw_path.exists():
            cached = json.loads(raw_path.read_text(encoding="utf-8"))
            b2_acts, b1_acts = cached["cyp11b2"], cached["cyp11b1"]
        else:
            b2_acts = fetch_ic50_activities(TARGET_CYP11B2, max_records=max_records, timeout=timeout)
            b1_acts = fetch_ic50_activities(TARGET_CYP11B1, max_records=max_records, timeout=timeout)
            raw_path.write_text(json.dumps({"cyp11b2": b2_acts, "cyp11b1": b1_acts}), encoding="utf-8")
    except Exception as exc:  # noqa: BLE001 - network is best-effort; degrade honestly per PHASE 2
        status = "REAL_INPUT_MISSING"
        blocker = f"ChEMBL fetch failed: {type(exc).__name__}: {exc}. Re-run with network, or --use-cache."
        manifest = {"status": status, "blocker": blocker, "source": CHEMBL_BASE,
                    "on_target": TARGET_CYP11B2, "counter_target": TARGET_CYP11B1}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    b2 = aggregate_median_potency(b2_acts)
    b1 = aggregate_median_potency(b1_acts)
    ranked = compute_selectivity(b2, b1)
    rows = build_candidate_rows(ranked)

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=ROW_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    n_with_counter = sum(1 for r in rows if r["has_counter_target_data"])
    manifest = {
        "status": status,
        "source": CHEMBL_BASE,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "on_target": {"name": "CYP11B2_aldosterone_synthase", "chembl_id": TARGET_CYP11B2},
        "counter_target": {"name": "CYP11B1_cortisol_synthase", "chembl_id": TARGET_CYP11B1},
        "standard_type": STANDARD_TYPE,
        "selectivity_formula": "selectivity_b1_over_b2 = median_IC50_CYP11B1 / median_IC50_CYP11B2 (nM); "
                               "selectivity_score = pIC50_CYP11B2 + log10(selectivity)",
        "counts": {
            "cyp11b2_raw_activities": len(b2_acts), "cyp11b1_raw_activities": len(b1_acts),
            "cyp11b2_molecules": len(b2), "cyp11b1_molecules": len(b1),
            "candidate_rows": len(rows), "rows_with_counter_target": n_with_counter,
        },
        "truth_level": TRUTH_REAL,
        "honesty": ("Real in-vitro IC50 only. NOT safety, NOT in-vivo efficacy, NOT a treatment or cure. "
                    "Selectivity is a screening prior; molecules without CYP11B1 data cannot claim selectivity. "
                    "Next gate is wet-lab orthogonal selectivity + ADME/tox."),
        "outputs": {"candidates_csv": str(csv_path), "raw_cache": str(raw_path)},
        "top5_with_selectivity": [
            {k: r[k] for k in ("candidate_id", "cyp11b2_ic50_nM_median", "cyp11b1_ic50_nM_median",
                               "selectivity_b1_over_b2", "selectivity_score")}
            for r in rows if r["has_counter_target_data"]
        ][:5],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description="Real ChEMBL CYP11B2/CYP11B1 selectivity adapter (PHASE 2).")
    ap.add_argument("--out", default=str(Path("research_workflows/reports/apa_discovery_factory/real_inputs")))
    ap.add_argument("--use-cache", action="store_true", help="reuse local raw json instead of refetching")
    ap.add_argument("--max-records", type=int, default=6000)
    args = ap.parse_args()
    m = run(args.out, use_cache=args.use_cache, max_records=args.max_records)
    print(json.dumps(m if m.get("status") == "REAL_INPUT_MISSING" else
                     {k: m[k] for k in ("status", "counts", "truth_level", "top5_with_selectivity")}, indent=2))


if __name__ == "__main__":
    main()
