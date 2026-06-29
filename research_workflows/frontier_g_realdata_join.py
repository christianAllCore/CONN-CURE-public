"""Campaign G PHASE-2 DEPTH join (cycle 17): real ChEMBL selectivity x Campaign F probe.

Purpose
-------
Campaign G's synthetic machinery only generates dataset/import templates and rejects missing
real inputs (REAL_INPUT_MISSING). PHASE 2 requires that the SAME cycle also pushes one campaign
toward REAL data. The cycle-16 read-only probe
(`real_inputs/frontier_F_cycle16_pubchem_chembl_probe.json`) resolved each accepted Campaign F
candidate to a ChEMBL molecule id by fuzzy name search, but it probed activity pair-by-pair and
found 0 measured molecule-target activity hits. Its own `next_validation_gate` said:

    "Convert this probe into a small adapter that joins measured ChEMBL/PubChem BioAssay
     activity/selectivity rows into Campaign F scoring..."

This module is that join. It REUSES the already-cached REAL dataset produced by
`chembl_real_adapter.py` (`real_inputs/chembl_cyp11b2_selectivity.csv`,
DATASET_SUPPORTED_REAL_CHEMBL, 1825 molecules with measured CYP11B2 IC50, 1197 with a CYP11B1
counter-target) and JOINS it to the Campaign F candidates BY ChEMBL molecule id (not fuzzy name,
not pair-by-pair probing). It answers two questions with real measured data:

  Q1 (negative control / falsification): do the synthetic Campaign F natural-product/scaffold
      candidates actually appear as REAL measured CYP11B2 (aldosterone synthase) inhibitors?
  Q2 (real-provenance layer): what does the real CYP11B2-vs-CYP11B1 selectivity universe look
      like, expressed as DATASET_SUPPORTED rows that CAN feed Campaign F scoring later?

HONESTY (hard rules, do not weaken):
- Real in-vitro IC50/selectivity is NOT safety, NOT in-vivo efficacy, NOT a treatment or cure,
  NOT a dose and NOT human use.
- A Campaign F row only lifts to DATASET_SUPPORTED if its resolved ChEMBL id is actually present
  in the real measured CYP11B2 set; otherwise it STAYS LEVEL_0_SYNTHETIC_SMOKE. We do not infer
  activity from name similarity.
- The real ChEMBL inhibitors are DATASET_SUPPORTED_REAL_CHEMBL (a screening prior across two
  enzymes), still gated by orthogonal selectivity + ADME/hERG/CYP wet-lab before any further claim.

Inputs (all real, already cached locally; no network needed):
- research_workflows/reports/apa_discovery_factory/real_inputs/chembl_cyp11b2_selectivity.csv
- research_workflows/reports/apa_discovery_factory/real_inputs/frontier_F_cycle16_pubchem_chembl_probe.json

Outputs:
- real_inputs/frontier_G_cycle17_chembl_selectivity_join.csv   (machine-readable joined rows)
- real_inputs/frontier_G_cycle17_chembl_selectivity_join.json  (manifest: provenance, controls, truth ladder)
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

REPORTS = Path("research_workflows/reports/apa_discovery_factory")
REAL = REPORTS / "real_inputs"
SELECTIVITY_CSV = REAL / "chembl_cyp11b2_selectivity.csv"
PROBE_JSON = REAL / "frontier_F_cycle16_pubchem_chembl_probe.json"
OUT_CSV = REAL / "frontier_G_cycle17_chembl_selectivity_join.csv"
OUT_JSON = REAL / "frontier_G_cycle17_chembl_selectivity_join.json"

TRUTH_REAL = "DATASET_SUPPORTED_REAL_CHEMBL"
TRUTH_SMOKE = "LEVEL_0_SYNTHETIC_SMOKE"

JOIN_FIELDS = [
    "join_id", "f_candidate_id", "f_name", "f_frontier_score",
    "resolved_chembl_id", "resolved_via",
    "matched_real_cyp11b2_measurement",
    "real_cyp11b2_ic50_nM_median", "real_cyp11b1_ic50_nM_median",
    "real_has_counter_target", "real_selectivity_b1_over_b2", "real_selectivity_score",
    "joined_truth_level", "interpretation",
]


def load_real_selectivity(path: Path = SELECTIVITY_CSV) -> dict[str, dict[str, Any]]:
    """molecule_chembl_id -> real selectivity record (from chembl_real_adapter output)."""
    index: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return index
    with path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            cid = row.get("candidate_id", "")
            mol = cid.replace("REAL-CHEMBL-", "") if cid.startswith("REAL-CHEMBL-") else cid
            if not mol:
                continue
            index[mol] = row
    return index


def load_probe_resolutions(path: Path = PROBE_JSON) -> list[dict[str, Any]]:
    """Extract each Campaign F candidate's resolved ChEMBL molecule id from the cycle-16 probe."""
    if not path.exists():
        return []
    probe = json.loads(path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for rec in probe.get("candidate_records", []):
        chembl = (rec.get("chembl_molecule") or {}).get("selected") or {}
        out.append({
            "f_candidate_id": rec.get("candidate_id"),
            "f_name": rec.get("name"),
            "f_frontier_score": rec.get("frontier_score"),
            "resolved_chembl_id": chembl.get("molecule_chembl_id"),
        })
    return out


def _to_float(v: Any) -> float | None:
    try:
        if v in (None, "", "None"):
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def build_join(real_index: dict[str, dict[str, Any]],
               resolutions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Join Campaign F resolved ChEMBL ids against the real measured CYP11B2 selectivity set."""
    rows: list[dict[str, Any]] = []
    for i, r in enumerate(resolutions):
        mol = r.get("resolved_chembl_id")
        real = real_index.get(mol) if mol else None
        matched = bool(real)
        if matched:
            has_counter = str(real.get("has_counter_target_data")).strip().lower() in ("true", "1", "yes")
            interp = ("resolved ChEMBL id IS present in the real measured CYP11B2 set; "
                      "row carries real aldosterone-synthase potency provenance"
                      + (" with a CYP11B1 counter-target (real selectivity)" if has_counter
                         else " but NO CYP11B1 counter-target (cannot claim selectivity)"))
            row = {
                "join_id": f"GJOIN-17-{i:03d}",
                "f_candidate_id": r.get("f_candidate_id"),
                "f_name": r.get("f_name"),
                "f_frontier_score": r.get("f_frontier_score"),
                "resolved_chembl_id": mol,
                "resolved_via": "chembl_molecule_search_fuzzy_name (cycle16 probe)",
                "matched_real_cyp11b2_measurement": True,
                "real_cyp11b2_ic50_nM_median": _to_float(real.get("cyp11b2_ic50_nM_median")),
                "real_cyp11b1_ic50_nM_median": _to_float(real.get("cyp11b1_ic50_nM_median")),
                "real_has_counter_target": has_counter,
                "real_selectivity_b1_over_b2": _to_float(real.get("selectivity_b1_over_b2")),
                "real_selectivity_score": _to_float(real.get("selectivity_score")),
                "joined_truth_level": TRUTH_REAL,
                "interpretation": interp,
            }
        else:
            row = {
                "join_id": f"GJOIN-17-{i:03d}",
                "f_candidate_id": r.get("f_candidate_id"),
                "f_name": r.get("f_name"),
                "f_frontier_score": r.get("f_frontier_score"),
                "resolved_chembl_id": mol,
                "resolved_via": "chembl_molecule_search_fuzzy_name (cycle16 probe)",
                "matched_real_cyp11b2_measurement": False,
                "real_cyp11b2_ic50_nM_median": None,
                "real_cyp11b1_ic50_nM_median": None,
                "real_has_counter_target": False,
                "real_selectivity_b1_over_b2": None,
                "real_selectivity_score": None,
                "joined_truth_level": TRUTH_SMOKE,
                "interpretation": ("resolved ChEMBL id NOT in the real measured CYP11B2 set; "
                                   "synthetic Campaign F scaffold has no real aldosterone-synthase "
                                   "potency evidence -> stays LEVEL_0 (negative control)"),
            }
        rows.append(row)
    return rows


def top_real_selective(real_index: dict[str, dict[str, Any]], k: int = 10) -> list[dict[str, Any]]:
    """The k most CYP11B2-selective REAL molecules (real-provenance DATASET_SUPPORTED rows)."""
    with_counter = []
    for mol, row in real_index.items():
        has = str(row.get("has_counter_target_data")).strip().lower() in ("true", "1", "yes")
        if not has:
            continue
        with_counter.append({
            "molecule_chembl_id": mol,
            "cyp11b2_ic50_nM_median": _to_float(row.get("cyp11b2_ic50_nM_median")),
            "cyp11b1_ic50_nM_median": _to_float(row.get("cyp11b1_ic50_nM_median")),
            "selectivity_b1_over_b2": _to_float(row.get("selectivity_b1_over_b2")),
            "selectivity_score": _to_float(row.get("selectivity_score")),
            "truth_level": TRUTH_REAL,
        })
    with_counter.sort(key=lambda r: (r["selectivity_score"] is not None, r["selectivity_score"]),
                      reverse=True)
    return with_counter[:k]


def run() -> dict[str, Any]:
    real_index = load_real_selectivity()
    resolutions = load_probe_resolutions()

    if not real_index:
        manifest = {
            "artifact": "frontier_G_cycle17_chembl_selectivity_join",
            "status": "REAL_INPUT_MISSING",
            "blocker": (f"missing real selectivity cache {SELECTIVITY_CSV}; "
                        "run branches/molecular_concept_constructor/chembl_real_adapter.py first"),
        }
        OUT_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    rows = build_join(real_index, resolutions)
    n_matched = sum(1 for r in rows if r["matched_real_cyp11b2_measurement"])
    n_total = len(rows)
    top_real = top_real_selective(real_index, k=10)

    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=JOIN_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    n_counter = sum(1 for v in real_index.values()
                    if str(v.get("has_counter_target_data")).strip().lower() in ("true", "1", "yes"))

    manifest = {
        "artifact": "frontier_G_cycle17_chembl_selectivity_join",
        "generated_for_cycle": 17,
        "campaign": "G",
        "phase2_role": "DEPTH (real-data layer joined to Campaign F probe by ChEMBL molecule id)",
        "status": "DATASET_SUPPORTED",
        "inputs": {
            "real_selectivity_csv": str(SELECTIVITY_CSV),
            "real_selectivity_provenance": "chembl_real_adapter.py -> ChEMBL REST IC50 (CHEMBL2722 vs CHEMBL1908)",
            "cycle16_probe": str(PROBE_JSON),
        },
        "computation": {
            "join_key": "molecule_chembl_id (exact), NOT fuzzy name and NOT pair-by-pair probing",
            "negative_control": ("Campaign F synthetic scaffolds keep LEVEL_0 unless their resolved ChEMBL id "
                                 "is a REAL measured CYP11B2 inhibitor"),
            "selectivity_formula": "selectivity_b1_over_b2 = IC50(CYP11B1)/IC50(CYP11B2); >1 favours aldosterone target",
        },
        "real_universe_counts": {
            "real_cyp11b2_molecules": len(real_index),
            "real_molecules_with_cyp11b1_counter_target": n_counter,
        },
        "join_summary": {
            "f_candidates_probed": n_total,
            "f_candidates_matched_to_real_cyp11b2": n_matched,
            "f_candidates_unmatched_stay_level0": n_total - n_matched,
            "negative_control_result": ("0 of the synthetic Campaign F scaffolds are real measured CYP11B2 "
                                        "inhibitors" if n_matched == 0 else
                                        f"{n_matched} Campaign F scaffold(s) map to a real measured CYP11B2 molecule"),
        },
        "truth_ladder_effect": (
            "Campaign F production rows remain LEVEL_0_SYNTHETIC_SMOKE (no scaffold matched a real measured "
            "CYP11B2 inhibitor). The real CYP11B2-vs-CYP11B1 selectivity universe stands at "
            "DATASET_SUPPORTED_REAL_CHEMBL and is now JOIN-READY for Campaign F scoring, but real in-vitro "
            "potency/selectivity is not safety, not in-vivo efficacy, not a treatment, not a dose, not human use."
            if n_matched == 0 else
            "Matched Campaign F rows may carry DATASET_SUPPORTED_REAL_CHEMBL provenance for the joined molecule "
            "only; this is real in-vitro potency, still not safety/efficacy."),
        "top10_real_selective_molecules": top_real,
        "blockers": [
            "real in-vitro IC50/selectivity != safety, != in-vivo efficacy, != treatment, != dose, != human use",
            "join is by resolved ChEMBL id from a fuzzy-name probe; a name collision could mis-resolve a scaffold",
            "no adrenal-cell aldosterone/cortisol readout, no hERG/CNS/CYP off-target panel joined yet",
        ],
        "next_validation_gate": (
            "Wire this join into the Campaign F generator so a scaffold that resolves to a real measured "
            "CYP11B2 molecule inherits DATASET_SUPPORTED provenance; then require adrenal-cell selectivity + "
            "ADME/hERG/CYP counterscreens before any truth-ladder lift above DATASET_SUPPORTED."),
        "outputs": {"join_csv": str(OUT_CSV), "manifest_json": str(OUT_JSON)},
    }
    OUT_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    print(json.dumps(run(), indent=2)[:2000])
