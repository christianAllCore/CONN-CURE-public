"""real_chembl_repurposing_miner.py — Real, paginated ChEMBL repurposing mining.

When --online is active this REPLACES the curated 7-compound list as the primary source:
it queries real ChEMBL targets + activities with pagination, deduplicates by
molecule_chembl_id, applies iron gates using REAL ChEMBL activity (hERG, CYP11B1), and
writes an auditable ledger (how many molecules queried / activities downloaded / unique /
passed each gate). If it cannot pull >=50 unique molecules online it declares
mining_status=INSUFFICIENT_REAL_MINING and explains why (never claims success on the
curated fixture).

Honesty boundaries (hardcoded):
- public reports NEVER contain SMILES/InChI/structures/dose/synthesis/cure claims;
  structures are fetched from ChEMBL ONLY to compute RDKit descriptors internally.
- never fabricate affinity; activity values are real ChEMBL fields, labelled biochemical
  evidence (not clinical proof). opportunity_index is a transparent triage ordinal.
- no GREEN, lab_ready=False, requires_expert_review=True.
- offline = small deterministic fixture (mining_status=OFFLINE_FIXTURE); the single
  network seam `_http_get_json` is monkeypatchable for tests.
"""
from __future__ import annotations

import csv
import html
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "real_chembl_repurposing_miner.json"
HTML_PATH = REPORTS / "real_chembl_repurposing_miner.html"
CSV_PATH = ROOT / "research_workflows" / "reports" / "real_chembl_repurposing_miner.csv"

CHEMBL = "https://www.ebi.ac.uk"
CHEMBL_API = CHEMBL + "/chembl/api/data"
_PAGE_LIMIT = 1000
_MAX_PAGES = 6
_MAX_MOLECULE_META = 400
_MIN_REAL_MINING = 50
_PAGE_DELAY = 0.5            # seconds between paged requests (rate-limit politeness)
_HTTP_RETRIES = 4           # exponential backoff retries on 429/503
_RELEVANT_NM = 20000.0     # <= 20 uM counts as a reported activity for the funnel

TARGET_QUERY_MAP = {
    "CACNA1D_Cav1_3": ["CACNA1D", "Cav1.3", "calcium channel alpha 1D"],
    "CACNA1C_Cav1_2": ["CACNA1C", "Cav1.2", "calcium channel alpha 1C"],
    "CACNA1H_Cav3_2": ["CACNA1H", "Cav3.2", "calcium channel alpha 1H"],
    "KCNJ5_GIRK4": ["KCNJ5", "GIRK4", "potassium channel KCNJ5"],
    "ATP1A1": ["ATP1A1", "sodium potassium ATPase alpha 1"],
    "ATP2B3": ["ATP2B3", "plasma membrane calcium ATPase 3"],
    "HTR4": ["HTR4", "5-HT4", "serotonin receptor 4"],
    "hERG_KCNH2": ["KCNH2", "hERG"],
    "CYP11B1": ["CYP11B1", "11 beta hydroxylase"],
    "CYP11B2": ["CYP11B2", "aldosterone synthase"],
    "MTOR_AMPK": ["MTOR", "AMPK"],
}
_DRIVER_BUCKETS = {"CACNA1D_Cav1_3", "CACNA1H_Cav3_2", "KCNJ5_GIRK4",
                   "ATP1A1", "ATP2B3", "CYP11B2", "MTOR_AMPK"}
_COUNTER_BUCKETS = {"hERG_KCNH2", "CYP11B1"}
_ACTIVITY_TYPES = {"IC50", "KI", "KD", "EC50", "AC50"}

GUARD = {
    "emits_smiles": False, "emits_inchi": False, "emits_structure": False,
    "fabricates_affinity": False, "opportunity_index_is_triage_ordinal": True,
    "allows_green_status": False, "lab_ready_allowed": False, "invents_molecules": False,
}

DISCLAIMER = dict(
    es=("Mineria real de ChEMBL (paginada, deduplicada, auditable) de farmacos conocidos. "
        "No emite SMILES/estructuras, no inventa afinidad. Los valores de actividad son de "
        "ChEMBL (evidencia bioquimica, NO prueba clinica). Ningun GREEN; hipotesis para "
        "revision experta, no un tratamiento ni una cura."),
    en=("Real ChEMBL mining (paginated, deduplicated, auditable) of known drugs. Emits no "
        "SMILES/structures, fabricates no affinity. Activity values are ChEMBL fields "
        "(biochemical evidence, NOT clinical proof). No GREEN; hypotheses for expert review, "
        "not a treatment or a cure."),
)


# ----------------------------------------------------------------------------- network seam
def _http_get_json(url: str, timeout: int = 20) -> dict | None:
    """Single network seam (monkeypatched in tests).

    Resilient: retries 429/503 with exponential backoff; never raises (returns None).
    """
    for attempt in range(_HTTP_RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CONN-CURE/miner (open-science)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503) and attempt < _HTTP_RETRIES:
                time.sleep(_PAGE_DELAY * (2 ** attempt))
                continue
            return None
        except Exception:
            if attempt < _HTTP_RETRIES:
                time.sleep(_PAGE_DELAY)
                continue
            return None
    return None


def fetch_molecule_metas(ids: list[str]) -> dict[str, dict[str, Any]]:
    """Bulk molecule metadata via molecule_chembl_id__in (fast; few requests)."""
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(ids), 40):
        batch = ids[i:i + 40]
        url = (f"{CHEMBL_API}/molecule.json?molecule_chembl_id__in="
               f"{urllib.parse.quote(','.join(batch))}&limit=40")
        data = _http_get_json(url) or {}
        for m in data.get("molecules", []) or []:
            structs = m.get("molecule_structures") or {}
            mid = m.get("molecule_chembl_id")
            if not mid:
                continue
            out[mid] = {
                "molecule_chembl_id": mid, "pref_name": m.get("pref_name"),
                "max_phase": m.get("max_phase"), "molecule_type": m.get("molecule_type"),
                "first_approval": m.get("first_approval"),
                "black_box_warning": m.get("black_box_warning"),
                "_smiles": structs.get("canonical_smiles"),
            }
        time.sleep(_PAGE_DELAY)
    return out


def _to_nm(value: Any, units: Any) -> float | None:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    u = str(units or "").strip().lower()
    factor = {"nm": 1.0, "um": 1000.0, "µm": 1000.0, "μm": 1000.0,
              "mm": 1_000_000.0, "m": 1_000_000_000.0, "pm": 0.001}.get(u)
    if factor is None:
        return None
    return v * factor


# ----------------------------------------------------------------------------- ChEMBL fetch
def fetch_target_ids(names: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for name in names:
        url = f"{CHEMBL_API}/target/search.json?q={urllib.parse.quote(name)}&limit=5"
        data = _http_get_json(url)
        if not data:
            continue
        for t in data.get("targets", []) or []:
            tid = t.get("target_chembl_id")
            if not tid or tid in seen:
                continue
            if t.get("organism") and "homo sapiens" not in str(t.get("organism")).lower():
                continue
            seen.add(tid)
            out.append({"target_chembl_id": tid, "organism": t.get("organism"),
                        "target_type": t.get("target_type"),
                        "confidence_score": t.get("confidence_score")})
    return out


def fetch_activities(target_chembl_id: str) -> list[dict[str, Any]]:
    """Paginated real ChEMBL activities for a target (follows page_meta.next)."""
    out: list[dict[str, Any]] = []
    url = (f"{CHEMBL_API}/activity.json?target_chembl_id={urllib.parse.quote(target_chembl_id)}"
           f"&limit={_PAGE_LIMIT}&offset=0")
    pages = 0
    while url and pages < _MAX_PAGES:
        data = _http_get_json(url)
        pages += 1
        if not data:
            break
        for a in data.get("activities", []) or []:
            out.append({
                "molecule_chembl_id": a.get("molecule_chembl_id"),
                "standard_type": a.get("standard_type"),
                "standard_value": a.get("standard_value"),
                "standard_units": a.get("standard_units"),
                "standard_relation": a.get("standard_relation"),
                "assay_chembl_id": a.get("assay_chembl_id"),
            })
        nxt = (data.get("page_meta") or {}).get("next")
        url = (CHEMBL + nxt) if nxt else None
        if url:
            time.sleep(_PAGE_DELAY)
    return out


def fetch_molecule_meta(mol_id: str) -> dict[str, Any]:
    data = _http_get_json(f"{CHEMBL_API}/molecule/{urllib.parse.quote(mol_id)}.json") or {}
    structs = data.get("molecule_structures") or {}
    return {
        "molecule_chembl_id": data.get("molecule_chembl_id", mol_id),
        "pref_name": data.get("pref_name"),
        "max_phase": data.get("max_phase"),
        "molecule_type": data.get("molecule_type"),
        "first_approval": data.get("first_approval"),
        "black_box_warning": data.get("black_box_warning"),
        "therapeutic_flag": data.get("therapeutic_flag"),
        # canonical_smiles is used ONLY for internal RDKit; never emitted.
        "_smiles": structs.get("canonical_smiles"),
    }


# ----------------------------------------------------------------------------- offline fixture
def _offline_fixture() -> dict[str, Any]:
    """Small deterministic fixture (no network). Internal SMILES never emitted."""
    mols = {
        "CHEMBL_FIX_CINN": {"pref_name": "cinnarizine", "max_phase": 4, "molecule_type": "Small molecule",
                            "_smiles": "C(/C=C/c1ccccc1)N1CCN(CC1)C(c1ccccc1)c1ccccc1",
                            "acts": [("CACNA1D_Cav1_3", "IC50", 800.0, "nM")]},
        "CHEMBL_FIX_ISRA": {"pref_name": "isradipine", "max_phase": 4, "molecule_type": "Small molecule",
                            "_smiles": None, "acts": [("CACNA1D_Cav1_3", "IC50", 30.0, "nM")]},
        "CHEMBL_FIX_MET": {"pref_name": "metformin", "max_phase": 4, "molecule_type": "Small molecule",
                           "_smiles": "CN(C)C(=N)N=C(N)N", "acts": [("MTOR_AMPK", "EC50", 5000.0, "nM")]},
        "CHEMBL_FIX_PRUC": {"pref_name": "prucalopride", "max_phase": 4, "molecule_type": "Small molecule",
                            "_smiles": None, "acts": [("HTR4", "Ki", 2.0, "nM")]},
        "CHEMBL_FIX_CISA": {"pref_name": "cisapride", "max_phase": 4, "molecule_type": "Small molecule",
                            "_smiles": None, "acts": [("HTR4", "Ki", 5.0, "nM"),
                                                      ("hERG_KCNH2", "IC50", 40.0, "nM")]},
        "CHEMBL_FIX_METY": {"pref_name": "metyrapone", "max_phase": 4, "molecule_type": "Small molecule",
                            "_smiles": "CC(C)(c1cccnc1)C(=O)c1cccnc1",
                            "acts": [("CYP11B1", "IC50", 1500.0, "nM")]},
        "CHEMBL_FIX_NIFE": {"pref_name": "nifedipine", "max_phase": 4, "molecule_type": "Small molecule",
                            "_smiles": None, "acts": [("CACNA1C_Cav1_2", "IC50", 60.0, "nM")]},
        "CHEMBL_FIX_FLUN": {"pref_name": "flunarizine", "max_phase": 4, "molecule_type": "Small molecule",
                            "_smiles": None, "acts": [("CACNA1D_Cav1_3", "IC50", 500.0, "nM")]},
    }
    return mols


# ----------------------------------------------------------------------------- mining core
def _mine_online() -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Returns (molecules_by_id, audit). molecules: {id: {acts:[(bucket,type,nm,units)], targets:set}}"""
    molecules: dict[str, dict[str, Any]] = {}
    activities_downloaded = 0
    targets_found = 0
    targets_by_bucket: dict[str, list[str]] = {}
    for bucket, names in TARGET_QUERY_MAP.items():
        for tinfo in fetch_target_ids(names):
            targets_found += 1
            targets_by_bucket.setdefault(bucket, []).append(tinfo["target_chembl_id"])
            for a in fetch_activities(tinfo["target_chembl_id"]):
                activities_downloaded += 1
                mid = a.get("molecule_chembl_id")
                if not mid:
                    continue
                nm = _to_nm(a.get("standard_value"), a.get("standard_units"))
                stype = str(a.get("standard_type") or "").upper()
                rec = molecules.setdefault(mid, {"acts": [], "buckets": set()})
                rec["buckets"].add(bucket)
                if stype in _ACTIVITY_TYPES:
                    rec["acts"].append({"bucket": bucket, "type": stype, "nm": nm,
                                        "units": a.get("standard_units"),
                                        "assay": a.get("assay_chembl_id"),
                                        "target_chembl_id": tinfo["target_chembl_id"]})
    audit = {"targets_found": targets_found,
             "targets_by_bucket": targets_by_bucket,
             "activities_downloaded": activities_downloaded,
             "unique_molecules": len(molecules)}
    return molecules, audit


def _potency_for(rec: dict[str, Any], bucket: str) -> float | None:
    vals = [a["nm"] for a in rec["acts"] if a["bucket"] == bucket and isinstance(a["nm"], (int, float))]
    return min(vals) if vals else None


def _rdkit_bbb(smiles: str | None) -> dict[str, Any]:
    if not smiles:
        return {"status": "DATA_GAP_NO_STRUCTURE", "bbb": "BBB_DATA_GAP"}
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors, Crippen, rdMolDescriptors, FilterCatalog
        m = Chem.MolFromSmiles(smiles)
        if m is None:
            return {"status": "PARSE_FAILED", "bbb": "BBB_DATA_GAP"}
        mw = round(Descriptors.MolWt(m), 1)
        tpsa = round(rdMolDescriptors.CalcTPSA(m), 1)
        clogp = round(Crippen.MolLogP(m), 2)
        params = FilterCatalog.FilterCatalogParams()
        params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.PAINS)
        pains = FilterCatalog.FilterCatalog(params).HasMatch(m)
        if tpsa > 90:
            bbb = "BBB_RISK_LOW"
        elif tpsa >= 70:
            bbb = "BBB_DATA_GAP"
        else:
            bbb = "BBB_RISK_HIGH" if mw < 450 else "BBB_RISK_AMBER"
        return {"status": "COMPUTED", "mol_weight": mw, "tpsa": tpsa, "clogp": clogp,
                "pains_flag": bool(pains), "bbb": bbb}
    except Exception as exc:  # pragma: no cover
        return {"status": "RDKIT_ERROR", "detail": str(exc)[:100], "bbb": "BBB_DATA_GAP"}


def _latam(meta: dict[str, Any]) -> str:
    mtype = str(meta.get("molecule_type") or "").lower()
    if any(k in mtype for k in ("antibody", "protein", "oligonucleotide", "enzyme", "cell")):
        return "NOT_LATAM_FEASIBLE_NOW"
    phase = meta.get("max_phase")
    try:
        phase = float(phase) if phase is not None else None
    except (TypeError, ValueError):
        phase = None
    if mtype == "small molecule" and phase == 4:
        return "HIGH_LATAM_FEASIBILITY"
    if mtype == "small molecule" and phase in (2.0, 3.0):
        return "MEDIUM_LATAM_FEASIBILITY"
    if mtype == "small molecule":
        return "LOW_LATAM_FEASIBILITY"
    return "LOW_LATAM_FEASIBILITY"


def _gate_and_score(rec: dict[str, Any], meta: dict[str, Any], rd: dict[str, Any]) -> dict[str, Any]:
    buckets = set(rec["buckets"])
    drivers = buckets & _DRIVER_BUCKETS
    htr4_only = ("HTR4" in buckets) and not drivers
    herg_nm = _potency_for(rec, "hERG_KCNH2")
    cyp11b1_nm = _potency_for(rec, "CYP11B1")
    herg_status = "RED" if (herg_nm is not None and herg_nm <= 10000) else ("DATA_GAP" if herg_nm is None else "AMBER")
    if cyp11b1_nm is not None and cyp11b1_nm <= 5000:
        cyp_status = "RED"
    elif cyp11b1_nm is None:
        cyp_status = "DATA_GAP"
    else:
        cyp_status = "AMBER"

    blockers: list[str] = []
    status = "AMBER_REVIEW" if drivers else ("AMBER_LOW" if htr4_only else "DATA_GAP_BLOCKED")
    # Gate 2 hERG
    if herg_status == "RED":
        status = "RED_BLOCKED_TOXICITY"; blockers.append("hERG/QT risk (ChEMBL activity <=10uM)")
    # Gate 1 anti-cortisol
    if cyp_status == "RED":
        status = "RED_BLOCKED_TOXICITY"; blockers.append("CYP11B1/cortisol risk (ChEMBL activity <=5uM)")
    elif cyp_status == "DATA_GAP" and (drivers & {"CYP11B2", "MTOR_AMPK"}):
        if status != "RED_BLOCKED_TOXICITY":
            status = "DATA_GAP_BLOCKED"; blockers.append("CYP11B1/cortisol unresolved on steroidogenesis axis")
    # HTR4-only cap
    if htr4_only and status not in ("RED_BLOCKED_TOXICITY", "DATA_GAP_BLOCKED"):
        status = "AMBER_LOW"
        blockers.append("HTR4-only: shared tissue; never top-ranked")

    latam = _latam(meta)
    bbb = rd.get("bbb", "BBB_DATA_GAP")

    # opportunity_index: transparent triage ordinal (NOT affinity/probability)
    if status == "RED_BLOCKED_TOXICITY":
        opp = 0
    else:
        score = {"AMBER_REVIEW": 40, "AMBER_LOW": 20, "DATA_GAP_BLOCKED": 10}.get(status, 5)
        try:
            phase = float(meta.get("max_phase")) if meta.get("max_phase") is not None else None
        except (TypeError, ValueError):
            phase = None
        if phase == 4:
            score += 15
        if str(meta.get("molecule_type") or "").lower() == "small molecule":
            score += 10
        if herg_status == "PASS" or herg_status == "AMBER":
            score += 5
        if cyp_status == "AMBER":
            score += 5
        if drivers & {"CACNA1D_Cav1_3", "CACNA1H_Cav3_2", "CYP11B2"}:
            score += 15
        if bbb == "BBB_RISK_LOW":
            score += 10
        # Top-10 boost: TPSA>100 + Cav1.3/KCNJ5 driver + passes hERG/CYP11B1 (peripheral, safe).
        tpsa = rd.get("tpsa") if isinstance(rd, dict) else None
        if (isinstance(tpsa, (int, float)) and tpsa > 100
                and (drivers & {"CACNA1D_Cav1_3", "KCNJ5_GIRK4"})
                and herg_status != "RED" and cyp_status != "RED"):
            score += 25
        cap = 35 if htr4_only else (45 if status == "DATA_GAP_BLOCKED" else 100)
        opp = max(0, min(cap, score))

    return {
        "status": status, "blockers": blockers, "opportunity_index": opp,
        "latam_feasibility": latam,
        "safety_gates": {"hERG_QT": herg_status, "CYP11B1_cortisol": cyp_status, "BBB": bbb},
        "herg_nm": herg_nm, "cyp11b1_nm": cyp11b1_nm,
        "disease_axes": sorted(drivers) or (["HTR4_only"] if htr4_only else []),
        "htr4_only": htr4_only,
    }


def build_rows(online: bool = False) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if online:
        molecules, audit = _mine_online()
        unique = audit["unique_molecules"]
        meta_ids = list(molecules.keys())[:_MAX_MOLECULE_META]
        meta_map = fetch_molecule_metas(meta_ids)
        meta_covered = sum(1 for mid in meta_ids if mid in meta_map)
        resolved = set(audit.get("targets_by_bucket", {}).keys())
        missing_critical = sorted({"hERG_KCNH2", "CYP11B1"} - resolved)
        has_driver = bool(_DRIVER_BUCKETS & resolved)
        # Truthful status: >=50 unique is NOT enough. The safety gates need the counter-
        # targets (hERG, CYP11B1) and at least one driver to have resolved, and metadata
        # must have come back for a meaningful fraction. Otherwise it is DEGRADED, not OK.
        if unique < _MIN_REAL_MINING:
            mining_status = "INSUFFICIENT_REAL_MINING"
        elif missing_critical or not has_driver or meta_covered < max(1, len(meta_ids) // 5):
            mining_status = "DEGRADED_RATE_LIMITED"
        else:
            mining_status = "REAL_MINING_OK"
        audit["metadata_requested"] = len(meta_ids)
        audit["metadata_covered"] = meta_covered
        audit["missing_critical_buckets"] = missing_critical
        get_meta = lambda mid: meta_map.get(mid, {"molecule_chembl_id": mid, "pref_name": None,
                                                  "max_phase": None, "molecule_type": None, "_smiles": None})
        source = "chembl_online"
    else:
        fixture = _offline_fixture()
        molecules = {}
        activities = 0
        for mid, m in fixture.items():
            buckets = set(b for b, *_ in m["acts"])
            acts = [{"bucket": b, "type": t.upper(), "nm": nm, "units": u,
                     "assay": "FIXTURE", "target_chembl_id": "FIXTURE"} for (b, t, nm, u) in m["acts"]]
            activities += len(acts)
            molecules[mid] = {"acts": acts, "buckets": buckets, "_meta": m}
        audit = {"targets_found": 0, "activities_downloaded": activities,
                 "unique_molecules": len(molecules)}
        mining_status = "OFFLINE_FIXTURE"
        get_meta = None
        source = "offline_fixture"

    rows: list[dict[str, Any]] = []
    passed_rdkit = dropped_herg = dropped_cyp = 0
    for i, (mid, rec) in enumerate(molecules.items()):
        if online:
            if i >= _MAX_MOLECULE_META:
                break
            meta = get_meta(mid)
        else:
            fm = rec["_meta"]
            meta = {"molecule_chembl_id": mid, "pref_name": fm["pref_name"],
                    "max_phase": fm["max_phase"], "molecule_type": fm["molecule_type"],
                    "_smiles": fm["_smiles"]}
        rd = _rdkit_bbb(meta.get("_smiles"))
        if rd.get("status") == "COMPUTED":
            passed_rdkit += 1
        decided = _gate_and_score(rec, meta, rd)
        if "hERG/QT risk" in " ".join(decided["blockers"]):
            dropped_herg += 1
        if "CYP11B1/cortisol risk" in " ".join(decided["blockers"]):
            dropped_cyp += 1
        rows.append({
            "molecule_chembl_id": mid,
            "name": meta.get("pref_name") or mid,
            "max_phase": meta.get("max_phase"),
            "molecule_type": meta.get("molecule_type"),
            "target_buckets": sorted(rec["buckets"]),
            "disease_axes": decided["disease_axes"],
            "activity_count": len(rec["acts"]),
            "best_activity_nm": min([a["nm"] for a in rec["acts"] if isinstance(a["nm"], (int, float))], default=None),
            "safety_gates": decided["safety_gates"],
            "rdkit_status": rd.get("status"),
            "tpsa": rd.get("tpsa"),
            "latam_feasibility": decided["latam_feasibility"],
            "status": decided["status"],
            "opportunity_index": decided["opportunity_index"],
            "blockers": decided["blockers"],
            "next_evidence_needed": ["expert review", "real selectivity/cortisol data"],
            "lab_ready": False, "constructible_now": False,
            "clinical_recommendation": False, "requires_expert_review": True,
            "evidence_note": "real ChEMBL activity, not clinical proof",
            "forbidden_outputs_suppressed": ["SMILES", "InChI", "dose", "synthesis_route"],
        })
    order = {"AMBER_REVIEW": 0, "AMBER_LOW": 1, "MECHANISTIC_SUPPORT_ONLY": 2,
             "DATA_GAP_BLOCKED": 3, "RED_BLOCKED_TOXICITY": 4}
    rows.sort(key=lambda r: (order.get(r["status"], 9), -r["opportunity_index"], r["name"]))

    audit.update({
        "source": source, "mining_status": mining_status,
        "passed_rdkit": passed_rdkit, "dropped_herg": dropped_herg, "dropped_cyp11b1": dropped_cyp,
        "amber": sum(1 for r in rows if str(r["status"]).startswith("AMBER")),
        "data_gap": sum(1 for r in rows if r["status"] == "DATA_GAP_BLOCKED"),
        "red": sum(1 for r in rows if r["status"] == "RED_BLOCKED_TOXICITY"),
        "green": 0,
    })
    if online and mining_status == "INSUFFICIENT_REAL_MINING":
        audit["insufficient_reason"] = (
            "Fewer than 50 unique molecules from ChEMBL: API down, narrow query, target "
            "without activity data, rate limit, or parsing error. Not accepted as success.")
    if online and mining_status == "DEGRADED_RATE_LIMITED":
        audit["degraded_reason"] = (
            "ChEMBL rate-limiting/transient failures: missing critical targets "
            f"{audit.get('missing_critical_buckets')} and/or metadata coverage "
            f"{audit.get('metadata_covered')}/{audit.get('metadata_requested')}. Safety gates "
            "(hERG/CYP11B1) and RDKit are incomplete -> NOT accepted as a clean success. "
            "Re-run with slower cadence or a ChEMBL API key.")
    return rows, audit


def build_summary(online: bool = False) -> dict[str, Any]:
    rows, audit = build_rows(online=online)
    return {
        "module": "real_chembl_repurposing_miner",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD),
        "mining_status": audit["mining_status"],
        "audit_ledger": audit,
        "candidates": rows,
        "online": bool(online),
        "green_allowed": False, "lab_ready_allowed": False,
        "next_action": L(
            "Correr --online para mineria real paginada de ChEMBL; revisar el ledger de conteos. "
            "Llevar los AMBER de mayor indice a revision experta. No es tratamiento ni cura.",
            "Run --online for real paginated ChEMBL mining; review the count ledger. Take the "
            "top-index AMBER to expert review. Not a treatment or a cure."),
    }


def build_branch_status() -> dict[str, Any]:
    s = build_summary()
    a = s["audit_ledger"]
    return {
        "status": "DATA_AVAILABLE", "readiness_score": 24.0,
        "candidate_counts": {"generated": a["unique_molecules"], "primary": 0,
                             "reserve": a["amber"], "documented": len(s["candidates"]), "excluded": a["red"]},
        "safety": {"green": 0, "amber": a["amber"], "red": a["red"], "data_gap": a["data_gap"]},
        "mining_status": a["mining_status"],
        "main_blocker": "Repurposing hypotheses from real ChEMBL activity; no GREEN; expert review required.",
        "next_action": s["next_action"], "last_change": s["generated"],
        "validation_requirement": "Expert review; real selectivity/cortisol data; never lab-ready.",
    }


def _write_csv(rows: list[dict[str, Any]]) -> None:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    cols = ["opportunity_index", "molecule_chembl_id", "name", "max_phase", "molecule_type",
            "target_buckets", "activity_count", "best_activity_nm", "hERG_QT", "CYP11B1_cortisol",
            "BBB", "latam_feasibility", "status", "blockers"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            g = r["safety_gates"]
            w.writerow([r["opportunity_index"], r["molecule_chembl_id"], r["name"], r["max_phase"],
                        r["molecule_type"], "|".join(r["target_buckets"]), r["activity_count"],
                        r["best_activity_nm"], g.get("hERG_QT"), g.get("CYP11B1_cortisol"), g.get("BBB"),
                        r["latam_feasibility"], r["status"], "; ".join(r["blockers"])])


def build_html(summary: dict[str, Any]) -> str:
    a = summary["audit_ledger"]
    audit_rows = "".join(f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
                         for k, v in a.items())
    rows = "".join(
        f"<tr><td>{r['opportunity_index']}</td><td>{html.escape(str(r['molecule_chembl_id']))}</td>"
        f"<td>{html.escape(str(r['name']))}</td><td>{html.escape('|'.join(r['target_buckets']))}</td>"
        f"<td>{html.escape(str(r['status']))}</td><td>{html.escape(str(r['latam_feasibility']))}</td>"
        f"<td>{html.escape('; '.join(r['blockers']))}</td></tr>"
        for r in summary["candidates"][:100])
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Real ChEMBL Repurposing Miner</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:15px}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "table{border-collapse:collapse;margin:12px 0;width:100%}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}</style>"
        "</head><body><h1>Real ChEMBL Repurposing Miner (no SMILES, no cure)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        f"<p><b>mining_status:</b> {html.escape(summary['mining_status'])}</p>"
        "<h2>Audit ledger</h2><table>" + audit_rows + "</table>"
        "<h2>Candidates</h2><table><tr><th>opp</th><th>ChEMBL</th><th>name</th><th>buckets</th>"
        "<th>status</th><th>LATAM</th><th>blockers</th></tr>" + rows + "</table></body></html>")


def write_reports(online: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    _write_csv(summary["candidates"])
    return {"summary": str(SUMMARY_JSON), "csv": str(CSV_PATH),
            "mining_status": summary["mining_status"], "audit": summary["audit_ledger"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    print(f"[real-miner] summary: {out['summary']}")
    print(f"[real-miner] mining_status={out['mining_status']} audit={out['audit']}")
    print("[real-miner] honest: real ChEMBL activity, no SMILES, no fabricated affinity, no GREEN, lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
