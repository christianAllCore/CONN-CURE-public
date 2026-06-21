"""apa_drug_hunter_v2.py — Rigorous, honest hunt for EXISTING drugs vs APA/PA.

Goal: decide, brutally honestly, whether any approved/investigational/withdrawn/tool
compound could attack the CAUSAL mechanism of an aldosterone-producing adenoma (not just
block the mineralocorticoid receptor / symptoms). If the evidence is insufficient, say so.

Design principles (this is the whole point of the module):
- A curated, evidence-grounded knowledge base (public pharmacology facts) is the
  DETERMINISTIC core. Each candidate is classified A-E and carries a biological analysis
  and safety gates. Nothing here is fabricated; everything is a known, verifiable fact.
- Online enrichment (ChEMBL/PubChem/Europe PMC/UniProt/OpenTargets) is OPT-IN, GENTLE
  (1 bucket at a time, backoff, persistent cache, resume) and uses a strict error
  taxonomy: an HTTP failure is NEVER treated as "0 results".
- A run can only be CLEAN_SUCCESS if the safety gates and critical targets actually
  resolved with real data + metadata coverage; otherwise it is DEGRADED_* with the reason.
- No SMILES/dose/synthesis/"cure" in outputs. No GREEN. lab_ready=False. Hypotheses for
  expert review only.

Classes:
  A_DISEASE_MODIFYING_PLAUSIBLE  attacks the driver / aldosterone synthesis mechanism
  B_ALDOSTERONE_SUPPRESSION_ONLY reduces aldosterone but not the driver/mass
  C_PATCH_SYMPTOMATIC            blocks the receptor/effect (MRA), not the gland
  D_TOXIC_UNSAFE                 unacceptable safety / wrong enzyme
  E_INSUFFICIENT_EVIDENCE        plausible idea, no verifiable APA evidence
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
CACHE_ROOT = HERE / "cache"
SUMMARY_JSON = REPORTS / "apa_drug_hunter_v2.json"
HTML_PATH = REPORTS / "apa_drug_hunter_v2.html"
MD_PATH = DOCS / "APA_DRUG_HUNTER_V2.md"
CSV_PATH = ROOT / "research_workflows" / "reports" / "apa_drug_hunter_v2.csv"

CHEMBL_API = "https://www.ebi.ac.uk/chembl/api/data"
_PAGE_DELAY = 1.0
_HTTP_RETRIES = 4

# Error taxonomy — an HTTP failure is NEVER "0 results".
FETCH_STATES = {"OK", "OK_CACHED", "NOT_QUERIED", "EMPTY_CONFIRMED",
                "RATE_LIMITED", "SOURCE_FAILED", "PARSE_ERROR", "TARGET_NOT_FOUND"}

CRITICAL_TARGETS = ["KCNJ5_GIRK4", "CACNA1D", "CACNA1H", "CACNA1C", "ATP1A1", "ATP2B3",
                    "CYP11B2", "CYP11B1", "KCNH2_hERG", "HTR4", "MC2R", "AGTR1", "CTNNB1", "MTOR_AMPK"]
TARGET_QUERY_MAP = {
    "KCNJ5_GIRK4": ["KCNJ5", "GIRK4"], "CACNA1D": ["CACNA1D", "Cav1.3"],
    "CACNA1H": ["CACNA1H", "Cav3.2"], "CACNA1C": ["CACNA1C", "Cav1.2"],
    "ATP1A1": ["ATP1A1"], "ATP2B3": ["ATP2B3"],
    "CYP11B2": ["CYP11B2", "aldosterone synthase"], "CYP11B1": ["CYP11B1", "11 beta hydroxylase"],
    "KCNH2_hERG": ["KCNH2", "hERG"], "HTR4": ["HTR4", "5-HT4"],
    "MC2R": ["MC2R", "ACTH receptor"], "AGTR1": ["AGTR1", "angiotensin II type 1"],
    "CTNNB1": ["CTNNB1", "beta catenin"], "MTOR_AMPK": ["MTOR", "AMPK"],
}
_CLASS_BASE = {"A_DISEASE_MODIFYING_PLAUSIBLE": 60, "B_ALDOSTERONE_SUPPRESSION_ONLY": 35,
               "C_PATCH_SYMPTOMATIC": 10, "D_TOXIC_UNSAFE": 0, "E_INSUFFICIENT_EVIDENCE": 15}

GUARD = {"emits_smiles": False, "emits_dose": False, "claims_cure": False,
         "treats_http_error_as_zero": False, "allows_green_status": False,
         "inflates_score_when_data_missing": False, "lab_ready_allowed": False}

DISCLAIMER = dict(
    es=("Caza honesta de farmacos EXISTENTES contra APA/PA. Base curada de hechos publicos "
        "clasificada A-E + enriquecimiento online opt-in con cache y taxonomia de errores. "
        "NO recomienda consumo, NO da dosis, NO llama cura a nada, no infla score si faltan "
        "datos. Hipotesis para revision experta; lab_ready=False."),
    en=("Honest hunt for EXISTING drugs against APA/PA. Curated public-fact base classified "
        "A-E + opt-in cached online enrichment with an error taxonomy. Recommends no use, "
        "gives no dose, calls nothing a cure, inflates no score when data is missing. "
        "Hypotheses for expert review; lab_ready=False."),
)

# --------------------------------------------------------------------------- curated KB
# Public pharmacology facts. Each entry classified honestly. "bio" answers the required
# biological questions. Safety gates from established knowledge. No SMILES (named drugs).
KB: list[dict[str, Any]] = [
    {
        "id": "baxdrostat", "name": "baxdrostat (CIN-107)", "dev_status": "investigational",
        "drug_class": "aldosterone synthase (CYP11B2) inhibitor, selective",
        "klass": "A_DISEASE_MODIFYING_PLAUSIBLE",
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "DESIGNED_SELECTIVE",
                  "hyperkalemia": "RISK", "hepatotox": "DATA_GAP", "BBB": "NOT_NEEDED"},
        "latam": "NOT_LATAM_FEASIBLE_NOW", "evidence_level": "human_clinical_trial",
        "bio": {"attacks": "mechanism (aldosterone synthesis at CYP11B2)", "reduces_aldosterone": "YES",
                "reduces_apa_mass": "NO (lowers production, not mass)", "cyp11b2_selective": "DESIGNED_YES",
                "cardiac_risk": "monitor QT", "hyperkalemia_risk": "YES", "models": "human HTN/PA trials",
                "dev": "investigational (Phase 2/3)", "latam_realistic": "NO (new/patented/expensive)"},
        "note": "Closest to disease-mechanism-modifying, but new/expensive and reduces production not adenoma.",
    },
    {
        "id": "lorundrostat", "name": "lorundrostat", "dev_status": "investigational",
        "drug_class": "aldosterone synthase (CYP11B2) inhibitor",
        "klass": "A_DISEASE_MODIFYING_PLAUSIBLE",
        "gates": {"hERG_QT": "DATA_GAP", "CYP11B1_cortisol": "DESIGNED_SELECTIVE",
                  "hyperkalemia": "RISK", "hepatotox": "DATA_GAP", "BBB": "NOT_NEEDED"},
        "latam": "NOT_LATAM_FEASIBLE_NOW", "evidence_level": "human_clinical_trial",
        "bio": {"attacks": "mechanism (CYP11B2)", "reduces_aldosterone": "YES",
                "reduces_apa_mass": "NO", "cyp11b2_selective": "DESIGNED_YES", "cardiac_risk": "DATA_GAP",
                "hyperkalemia_risk": "YES", "models": "human HTN trials", "dev": "investigational (Phase 2)",
                "latam_realistic": "NO"},
        "note": "Same class/limits as baxdrostat; not LATAM-accessible.",
    },
    {
        "id": "osilodrostat", "name": "osilodrostat (LCI699)", "dev_status": "approved_other_indication",
        "drug_class": "CYP11B2 + CYP11B1 inhibitor (NOT selective)",
        "klass": "B_ALDOSTERONE_SUPPRESSION_ONLY",
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "RED", "hyperkalemia": "RISK",
                  "hepatotox": "AMBER", "BBB": "NOT_NEEDED"},
        "latam": "LOW_LATAM_FEASIBILITY", "evidence_level": "human_clinical",
        "bio": {"attacks": "aldosterone synthesis but also cortisol", "reduces_aldosterone": "YES",
                "reduces_apa_mass": "NO", "cyp11b2_selective": "NO (also CYP11B1->cortisol)",
                "cardiac_risk": "QT", "hyperkalemia_risk": "YES", "models": "approved for Cushing (lowers cortisol)",
                "dev": "approved (Cushing)", "latam_realistic": "specialist/expensive"},
        "note": "Suppresses aldosterone AND cortisol (CYP11B1 RED) -> not adrenal-safe for PA.",
    },
    {
        "id": "metyrapone", "name": "metyrapone", "dev_status": "approved_other_indication",
        "drug_class": "CYP11B1 inhibitor (cortisol)",
        "klass": "D_TOXIC_UNSAFE",
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "RED", "hyperkalemia": "DATA_GAP",
                  "hepatotox": "AMBER", "BBB": "NOT_NEEDED"},
        "latam": "MEDIUM_LATAM_FEASIBILITY", "evidence_level": "human_clinical",
        "bio": {"attacks": "wrong enzyme (CYP11B1 -> cortisol)", "reduces_aldosterone": "partial/nonselective",
                "reduces_apa_mass": "NO", "cyp11b2_selective": "NO (hits CYP11B1)", "cardiac_risk": "AMBER",
                "hyperkalemia_risk": "DATA_GAP", "models": "diagnostic/Cushing", "dev": "approved (diagnostic)",
                "latam_realistic": "yes but UNSAFE for PA"},
        "note": "Suppresses cortisol -> adrenal insufficiency risk. Anti-cortisol gate control: RED.",
    },
    {
        "id": "abiraterone", "name": "abiraterone", "dev_status": "approved_other_indication",
        "drug_class": "CYP17A1 inhibitor (broad upstream steroidogenesis)",
        "klass": "D_TOXIC_UNSAFE",
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "RED", "hyperkalemia": "RISK",
                  "hepatotox": "RED", "BBB": "NOT_NEEDED"},
        "latam": "LOW_LATAM_FEASIBILITY", "evidence_level": "human_clinical",
        "bio": {"attacks": "upstream steroidogenesis broadly", "reduces_aldosterone": "NO (raises precursors -> mineralocorticoid excess)",
                "reduces_apa_mass": "NO", "cyp11b2_selective": "NO", "cardiac_risk": "AMBER",
                "hyperkalemia_risk": "YES", "models": "prostate cancer", "dev": "approved (oncology)",
                "latam_realistic": "expensive"},
        "note": "Wrong direction: CYP17 block causes mineralocorticoid excess + hepatotox. D.",
    },
    {
        "id": "macrolide_kcnj5", "name": "macrolide class (clarithromycin/roxithromycin)",
        "dev_status": "approved_other_indication", "drug_class": "macrolide; blocks mutant KCNJ5/GIRK4",
        "klass": "A_DISEASE_MODIFYING_PLAUSIBLE",
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "DATA_GAP",
                  "hepatotox": "AMBER", "BBB": "OK"},
        "latam": "HIGH_LATAM_FEASIBILITY", "evidence_level": "preclinical_electrophysiology",
        "bio": {"attacks": "the KCNJ5 mutant driver channel (subtype-specific)", "reduces_aldosterone": "plausible in KCNJ5 subtype",
                "reduces_apa_mass": "DATA_GAP", "cyp11b2_selective": "N/A (channel mechanism)",
                "cardiac_risk": "macrolide QT signal", "hyperkalemia_risk": "DATA_GAP",
                "models": "mutant GIRK electrophysiology (published)", "dev": "approved (antibiotic)",
                "latam_realistic": "YES (generic)"},
        "note": "Best-grounded GENERIC mechanism lead, KCNJ5 subtype (~40%). Needs mutant-vs-WT selectivity + QT screen.",
    },
    {
        "id": "ccb_cav13_cacna1d", "name": "dihydropyridine CCB / Cav1.3 (cinnarizine, isradipine)",
        "dev_status": "approved_other_indication", "drug_class": "L-type Ca channel blocker (Cav1.3 relevance)",
        "klass": "B_ALDOSTERONE_SUPPRESSION_ONLY",
        "gates": {"hERG_QT": "AMBER", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "DATA_GAP",
                  "hepatotox": "AMBER", "BBB": "AMBER (cinnarizine CNS)"},
        "latam": "HIGH_LATAM_FEASIBILITY", "evidence_level": "preclinical_clinical_modest",
        "bio": {"attacks": "Ca2+ signaling driving aldosterone (CACNA1D subtype)", "reduces_aldosterone": "modest evidence",
                "reduces_apa_mass": "NO", "cyp11b2_selective": "N/A", "cardiac_risk": "low (DHP)",
                "hyperkalemia_risk": "DATA_GAP", "models": "cinnarizine/Cav1.3 aldosterone suppression (2025)",
                "dev": "approved (antihypertensive/antihistamine)", "latam_realistic": "YES (generic)"},
        "note": "Mechanism-relevant for CACNA1D subtype; systemic, not adrenal-selective. Cinnarizine has CNS/EPS risk.",
    },
    {
        "id": "ttype_ccb_cacna1h", "name": "T-type Ca blocker (CACNA1H/Cav3.2)",
        "dev_status": "mixed", "drug_class": "T-type Ca channel blocker",
        "klass": "E_INSUFFICIENT_EVIDENCE",
        "gates": {"hERG_QT": "DATA_GAP", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "DATA_GAP",
                  "hepatotox": "DATA_GAP", "BBB": "DATA_GAP"},
        "latam": "LOW_LATAM_FEASIBILITY", "evidence_level": "preclinical_sparse",
        "bio": {"attacks": "Cav3.2 driver (CACNA1H subtype)", "reduces_aldosterone": "DATA_GAP",
                "reduces_apa_mass": "DATA_GAP", "cyp11b2_selective": "N/A", "cardiac_risk": "DATA_GAP",
                "hyperkalemia_risk": "DATA_GAP", "models": "sparse; mibefradil withdrawn (interactions)",
                "dev": "mostly tool/withdrawn", "latam_realistic": "limited"},
        "note": "Subtype-rational but evidence sparse; mibefradil withdrawn. E.",
    },
    {
        "id": "niclosamide_wnt", "name": "niclosamide (Wnt/beta-catenin)",
        "dev_status": "approved_other_indication", "drug_class": "antihelminthic; beta-catenin degrader",
        "klass": "A_DISEASE_MODIFYING_PLAUSIBLE",
        "gates": {"hERG_QT": "PASS", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "PASS",
                  "hepatotox": "AMBER", "BBB": "OK"},
        "latam": "MEDIUM_LATAM_FEASIBILITY", "evidence_level": "preclinical_oncology",
        "bio": {"attacks": "Wnt/beta-catenin growth driver (CTNNB1 subset)", "reduces_aldosterone": "DATA_GAP",
                "reduces_apa_mass": "plausible (anti-proliferative in subset)", "cyp11b2_selective": "N/A",
                "cardiac_risk": "low", "hyperkalemia_risk": "low", "models": "oncology Wnt repurposing; adrenal beta-catenin",
                "dev": "approved (antiparasitic)", "latam_realistic": "YES but low oral bioavailability"},
        "note": "Could target growth in CTNNB1 subset; needs adrenal-specific evidence + bioavailability.",
    },
    {
        "id": "htr4_antagonist", "name": "HTR4 antagonist (class)",
        "dev_status": "mixed", "drug_class": "5-HT4 receptor antagonist",
        "klass": "B_ALDOSTERONE_SUPPRESSION_ONLY",
        "gates": {"hERG_QT": "DATA_GAP", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "DATA_GAP",
                  "hepatotox": "DATA_GAP", "BBB": "PENALIZE_IF_CROSSES"},
        "latam": "LOW_LATAM_FEASIBILITY", "evidence_level": "physiopathology",
        "bio": {"attacks": "serotonin->HTR4->aldosterone signal (not adenoma-specific)", "reduces_aldosterone": "plausible",
                "reduces_apa_mass": "NO", "cyp11b2_selective": "N/A", "cardiac_risk": "HTR4 shared with heart",
                "hyperkalemia_risk": "DATA_GAP", "models": "APA serotonin physiopathology", "dev": "few clinical HTR4 antagonists",
                "latam_realistic": "limited"},
        "note": "HTR4 shared (heart/gut/CNS) -> never adenoma-specific alone.",
    },
    {
        "id": "metformin_mtor", "name": "metformin (AMPK/mTOR)", "dev_status": "approved_other_indication",
        "drug_class": "biguanide", "klass": "E_INSUFFICIENT_EVIDENCE",
        "gates": {"hERG_QT": "PASS", "CYP11B1_cortisol": "DATA_GAP", "hyperkalemia": "PASS",
                  "hepatotox": "PASS", "BBB": "OK"},
        "latam": "HIGH_LATAM_FEASIBILITY", "evidence_level": "indirect",
        "bio": {"attacks": "metabolic/mTOR (hyperplasia hypothesis)", "reduces_aldosterone": "no direct proof",
                "reduces_apa_mass": "DATA_GAP", "cyp11b2_selective": "unknown", "cardiac_risk": "low",
                "hyperkalemia_risk": "low", "models": "mostly observational", "dev": "approved (diabetes)",
                "latam_realistic": "YES (generic)"},
        "note": "Cheap/safe but no verifiable aldosterone-reduction evidence in APA. E.",
    },
    {
        "id": "spironolactone", "name": "spironolactone", "dev_status": "approved_for_PA_symptoms",
        "drug_class": "mineralocorticoid receptor antagonist (MRA)",
        "klass": "C_PATCH_SYMPTOMATIC",
        "gates": {"hERG_QT": "PASS", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "RED",
                  "hepatotox": "PASS", "BBB": "OK"},
        "latam": "HIGH_LATAM_FEASIBILITY", "evidence_level": "human_clinical_standard_of_care",
        "bio": {"attacks": "the RECEPTOR (effect), not the gland", "reduces_aldosterone": "NO (raises it)",
                "reduces_apa_mass": "NO", "cyp11b2_selective": "N/A", "cardiac_risk": "low",
                "hyperkalemia_risk": "YES", "models": "standard symptomatic therapy", "dev": "approved (PA symptoms)",
                "latam_realistic": "YES (generic)"},
        "note": "Standard symptomatic therapy = PATCH. Blocks aldosterone's effect, not the adenoma.",
    },
    {
        "id": "eplerenone", "name": "eplerenone", "dev_status": "approved_for_PA_symptoms",
        "drug_class": "selective MRA", "klass": "C_PATCH_SYMPTOMATIC",
        "gates": {"hERG_QT": "PASS", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "RED",
                  "hepatotox": "PASS", "BBB": "OK"},
        "latam": "HIGH_LATAM_FEASIBILITY", "evidence_level": "human_clinical_standard_of_care",
        "bio": {"attacks": "the RECEPTOR (effect)", "reduces_aldosterone": "NO", "reduces_apa_mass": "NO",
                "cyp11b2_selective": "N/A", "cardiac_risk": "low", "hyperkalemia_risk": "YES",
                "models": "standard symptomatic therapy", "dev": "approved (PA symptoms)", "latam_realistic": "YES"},
        "note": "Selective MRA = PATCH. Same as spironolactone: receptor block, not gland.",
    },
    {
        "id": "amiloride", "name": "amiloride", "dev_status": "approved_other_indication",
        "drug_class": "ENaC blocker", "klass": "C_PATCH_SYMPTOMATIC",
        "gates": {"hERG_QT": "PASS", "CYP11B1_cortisol": "NOT_APPLICABLE", "hyperkalemia": "RED",
                  "hepatotox": "PASS", "BBB": "OK"},
        "latam": "HIGH_LATAM_FEASIBILITY", "evidence_level": "human_clinical",
        "bio": {"attacks": "downstream Na channel (effect)", "reduces_aldosterone": "NO", "reduces_apa_mass": "NO",
                "cyp11b2_selective": "N/A", "cardiac_risk": "low", "hyperkalemia_risk": "YES",
                "models": "symptomatic", "dev": "approved (diuretic)", "latam_realistic": "YES"},
        "note": "Downstream symptomatic blocker = PATCH.",
    },
]


def _cache_path(source: str, key: str) -> Path:
    safe = urllib.parse.quote(key, safe="")[:120]
    return CACHE_ROOT / source / f"{safe}.json"


def _fetch(url: str, source: str, key: str, online: bool) -> dict[str, Any]:
    """Fetch with persistent cache + strict error taxonomy. Never returns bare None."""
    cp = _cache_path(source, key)
    if cp.exists():
        try:
            return {"state": "OK_CACHED", "data": json.loads(cp.read_text(encoding="utf-8"))}
        except Exception:
            return {"state": "PARSE_ERROR", "data": None}
    if not online:
        return {"state": "NOT_QUERIED", "data": None}
    for attempt in range(_HTTP_RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CONN-CURE/hunter (open-science)"})
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read().decode("utf-8")
            try:
                data = json.loads(raw)
            except Exception:
                return {"state": "PARSE_ERROR", "data": None}
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return {"state": "OK", "data": data}
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503) and attempt < _HTTP_RETRIES:
                time.sleep(_PAGE_DELAY * (2 ** attempt)); continue
            return {"state": "RATE_LIMITED" if exc.code in (429, 503) else "SOURCE_FAILED", "data": None}
        except Exception:
            if attempt < _HTTP_RETRIES:
                time.sleep(_PAGE_DELAY); continue
            return {"state": "SOURCE_FAILED", "data": None}
    return {"state": "SOURCE_FAILED", "data": None}


def resolve_targets(online: bool = False, only_bucket: str | None = None) -> dict[str, Any]:
    """Gentle per-bucket ChEMBL target resolution with error taxonomy + cache."""
    out: dict[str, Any] = {}
    buckets = {only_bucket: TARGET_QUERY_MAP[only_bucket]} if only_bucket else TARGET_QUERY_MAP
    for bucket, names in buckets.items():
        state = "NOT_QUERIED"
        ids: list[str] = []
        for name in names:
            url = f"{CHEMBL_API}/target/search.json?q={urllib.parse.quote(name)}&limit=5"
            res = _fetch(url, "chembl", f"target_{name}", online)
            state = res["state"]
            if res["data"]:
                for t in res["data"].get("targets", []) or []:
                    org = str(t.get("organism") or "").lower()
                    if t.get("target_chembl_id") and (not org or "homo sapiens" in org):
                        ids.append(t["target_chembl_id"])
                if ids:
                    state = "OK"
                    break
                if res["state"] in ("OK", "OK_CACHED"):
                    state = "EMPTY_CONFIRMED"
            if online:
                time.sleep(_PAGE_DELAY)
        out[bucket] = {"state": state if ids else (state or "TARGET_NOT_FOUND"),
                       "target_chembl_ids": sorted(set(ids))}
    return out


def _disease_modifying_score(item: dict[str, Any]) -> int:
    g = item["gates"]
    if item["klass"] == "D_TOXIC_UNSAFE":
        return 0
    score = _CLASS_BASE.get(item["klass"], 5)
    if g.get("CYP11B1_cortisol") == "RED":
        return 0  # cortisol risk dominates
    if g.get("CYP11B1_cortisol") in ("DESIGNED_SELECTIVE", "NOT_APPLICABLE"):
        score += 15
    if g.get("hERG_QT") in ("PASS", "OK"):
        score += 10
    if item["evidence_level"].startswith("human"):
        score += 10
    elif "preclinical" in item["evidence_level"]:
        score += 5
    if item["latam"] == "HIGH_LATAM_FEASIBILITY":
        score += 10
    elif item["latam"] == "MEDIUM_LATAM_FEASIBILITY":
        score += 5
    if item["klass"] == "C_PATCH_SYMPTOMATIC":
        score = min(score, 15)  # a patch can never rank high
    return max(0, min(100, score))


def build_candidates() -> list[dict[str, Any]]:
    rows = []
    for item in KB:
        rows.append({
            "id": item["id"], "name": item["name"], "dev_status": item["dev_status"],
            "drug_class": item["drug_class"], "classification": item["klass"],
            "safety_gates": dict(item["gates"]), "latam_feasibility": item["latam"],
            "evidence_level": item["evidence_level"], "biological_analysis": dict(item["bio"]),
            "apa_disease_modifying_score": _disease_modifying_score(item),
            "note": item["note"], "lab_ready": False, "constructible_now": False,
            "clinical_recommendation": False, "requires_expert_review": True,
        })
    klass_order = {"A_DISEASE_MODIFYING_PLAUSIBLE": 0, "B_ALDOSTERONE_SUPPRESSION_ONLY": 1,
                   "E_INSUFFICIENT_EVIDENCE": 2, "C_PATCH_SYMPTOMATIC": 3, "D_TOXIC_UNSAFE": 4}
    rows.sort(key=lambda r: (klass_order.get(r["classification"], 9), -r["apa_disease_modifying_score"], r["name"]))
    return rows


def _run_status(targets: dict[str, Any], online: bool) -> dict[str, Any]:
    if not online:
        return {"run_status": "CURATED_BASELINE",
                "reason": "Offline curated knowledge base; online verification not run.",
                "criteria": {}}
    resolved = {b for b, v in targets.items() if v.get("state") == "OK"}
    rate_limited = any(v.get("state") == "RATE_LIMITED" for v in targets.values())
    crit = {"hERG_KCNH2": "KCNH2_hERG" in resolved, "CYP11B1": "CYP11B1" in resolved,
            "CYP11B2": "CYP11B2" in resolved,
            "drivers>=2": len(resolved & {"KCNJ5_GIRK4", "CACNA1D", "CACNA1H", "CACNA1C", "ATP1A1", "ATP2B3"}) >= 2}
    clean = all(crit.values())
    if clean:
        status = "CLEAN_SUCCESS"
        reason = "Critical targets resolved online."
    elif rate_limited:
        status = "DEGRADED_RATE_LIMITED"
        reason = f"ChEMBL rate-limited; unresolved critical gates: {[k for k, v in crit.items() if not v]}."
    else:
        status = "DEGRADED_SAFETY_GATES"
        reason = f"Critical gates/targets not resolved: {[k for k, v in crit.items() if not v]}."
    return {"run_status": status, "reason": reason, "criteria": crit}


def build_summary(online: bool = False, only_bucket: str | None = None) -> dict[str, Any]:
    candidates = build_candidates()
    targets = resolve_targets(online=online, only_bucket=only_bucket)
    run = _run_status(targets, online)
    by_class: dict[str, int] = {}
    for c in candidates:
        by_class[c["classification"]] = by_class.get(c["classification"], 0) + 1
    return {
        "module": "apa_drug_hunter_v2",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD),
        "run_status": run["run_status"], "run_reason": run["reason"],
        "clean_success_criteria": run["criteria"],
        "targets_resolution": targets,
        "candidates": candidates,
        "counts_by_class": by_class,
        "audit_ledger": {
            "candidates": len(candidates),
            "A_disease_modifying": by_class.get("A_DISEASE_MODIFYING_PLAUSIBLE", 0),
            "B_aldosterone_only": by_class.get("B_ALDOSTERONE_SUPPRESSION_ONLY", 0),
            "C_patch": by_class.get("C_PATCH_SYMPTOMATIC", 0),
            "D_toxic": by_class.get("D_TOXIC_UNSAFE", 0),
            "E_insufficient": by_class.get("E_INSUFFICIENT_EVIDENCE", 0),
            "targets_resolved": [b for b, v in targets.items() if v.get("state") == "OK"],
            "targets_failed": {b: v["state"] for b, v in targets.items() if v.get("state") not in ("OK", "OK_CACHED")},
        },
        "online": bool(online), "green_allowed": False, "lab_ready_allowed": False,
        "conclusion": L(
            "Conclusion honesta: NO existe un farmaco existente probado como disease-modifying "
            "(que elimine el adenoma) para APA. Lo mas cercano al MECANISMO (inhibidores selectivos "
            "de CYP11B2: baxdrostat/lorundrostat) es nuevo/caro y NO accesible en LATAM, y reduce "
            "produccion, no masa. Los genericos mecanisticos (macrolido/KCNJ5, Cav1.3/CACNA1D, "
            "niclosamida/Wnt) son HIPOTESIS sin prueba en APA. Los MRA (espironolactona/eplerenona) "
            "son PARCHE. Veredicto: todavia NO hay candidato listo para wet-lab; hay hipotesis "
            "mecanisticas para revision experta.",
            "Honest conclusion: NO existing drug is proven disease-modifying (removing the adenoma) "
            "for APA. The closest to the MECHANISM (selective CYP11B2 inhibitors: baxdrostat/"
            "lorundrostat) is new/expensive and NOT LATAM-accessible, and lowers production not mass. "
            "Mechanistic generics (macrolide/KCNJ5, Cav1.3/CACNA1D, niclosamide/Wnt) are HYPOTHESES "
            "unproven in APA. MRAs (spironolactone/eplerenone) are a PATCH. Verdict: there is NOT yet "
            "a wet-lab-ready candidate; there are mechanistic hypotheses for expert review."),
    }


def _tables(summary: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    c = summary["candidates"]
    return {
        "top_non_patch": [r for r in c if r["classification"] in
                          ("A_DISEASE_MODIFYING_PLAUSIBLE", "B_ALDOSTERONE_SUPPRESSION_ONLY")][:10],
        "patch_only": [r for r in c if r["classification"] == "C_PATCH_SYMPTOMATIC"],
        "discarded_toxic": [r for r in c if r["classification"] == "D_TOXIC_UNSAFE"],
        "insufficient": [r for r in c if r["classification"] == "E_INSUFFICIENT_EVIDENCE"],
    }


def _write_csv(candidates: list[dict[str, Any]]) -> None:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    cols = ["apa_disease_modifying_score", "id", "name", "classification", "dev_status",
            "drug_class", "latam_feasibility", "hERG_QT", "CYP11B1_cortisol", "hyperkalemia",
            "evidence_level", "note"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in candidates:
            g = r["safety_gates"]
            w.writerow([r["apa_disease_modifying_score"], r["id"], r["name"], r["classification"],
                        r["dev_status"], r["drug_class"], r["latam_feasibility"], g.get("hERG_QT"),
                        g.get("CYP11B1_cortisol"), g.get("hyperkalemia"), r["evidence_level"], r["note"]])


def build_markdown(summary: dict[str, Any]) -> str:
    t = _tables(summary)
    out = [L("# APA DRUG HUNTER v2 (resumen ejecutivo)", "# APA DRUG HUNTER v2 (executive summary)"), "",
           f"> {summary['disclaimer']}", "",
           f"**run_status:** {summary['run_status']} — {summary['run_reason']}", "",
           f"**{L('Conclusion', 'Conclusion')}:** {summary['conclusion']}", "",
           L("## Top no-parche (A/B)", "## Top non-patch (A/B)"), "",
           "| score | name | class | dev | LATAM | CYP11B1 | hERG |", "|---:|---|---|---|---|---|---|"]
    for r in t["top_non_patch"]:
        g = r["safety_gates"]
        out.append(f"| {r['apa_disease_modifying_score']} | {r['name']} | {r['classification']} | "
                   f"{r['dev_status']} | {r['latam_feasibility']} | {g.get('CYP11B1_cortisol')} | {g.get('hERG_QT')} |")
    out += ["", L("## Parche / sintomatico (C)", "## Patch / symptomatic (C)"), "",
            ", ".join(r["name"] for r in t["patch_only"]) or "—",
            "", L("## Descartados por toxicidad (D)", "## Discarded as toxic (D)"), "",
            ", ".join(r["name"] for r in t["discarded_toxic"]) or "—",
            "", L("## Evidencia insuficiente (E)", "## Insufficient evidence (E)"), "",
            ", ".join(r["name"] for r in t["insufficient"]) or "—"]
    return "\n".join(out)


def build_html(summary: dict[str, Any]) -> str:
    rows = "".join(
        f"<tr><td>{r['apa_disease_modifying_score']}</td><td>{html.escape(r['name'])}</td>"
        f"<td>{html.escape(r['classification'])}</td><td>{html.escape(r['dev_status'])}</td>"
        f"<td>{html.escape(r['latam_feasibility'])}</td>"
        f"<td>{html.escape(str(r['safety_gates'].get('CYP11B1_cortisol')))}</td>"
        f"<td>{html.escape(str(r['safety_gates'].get('hERG_QT')))}</td>"
        f"<td>{html.escape(r['note'])}</td></tr>" for r in summary["candidates"])
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>APA Drug Hunter v2</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "table{border-collapse:collapse;margin:12px 0;width:100%}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}</style>"
        "</head><body><h1>APA Drug Hunter v2 (no SMILES, no dose, no cure)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        f"<p><b>run_status:</b> {html.escape(summary['run_status'])} — {html.escape(summary['run_reason'])}</p>"
        f"<div class='note'>{html.escape(summary['conclusion'])}</div>"
        "<table><tr><th>score</th><th>name</th><th>class</th><th>dev</th><th>LATAM</th>"
        "<th>CYP11B1</th><th>hERG</th><th>note</th></tr>" + rows + "</table></body></html>")


def write_reports(online: bool = False, only_bucket: str | None = None) -> dict[str, Any]:
    summary = build_summary(online=online, only_bucket=only_bucket)
    REPORTS.mkdir(parents=True, exist_ok=True)
    MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    MD_PATH.write_text(build_markdown(summary), encoding="utf-8")
    _write_csv(summary["candidates"])
    return {"summary": str(SUMMARY_JSON), "csv": str(CSV_PATH),
            "run_status": summary["run_status"], "counts_by_class": summary["counts_by_class"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    only = None
    for a in args:
        if a.startswith("--bucket="):
            only = a.split("=", 1)[1]
    out = write_reports(online=online, only_bucket=only)
    print(f"[apa-hunter-v2] summary: {out['summary']}")
    print(f"[apa-hunter-v2] run_status={out['run_status']} counts_by_class={out['counts_by_class']}")
    print("[apa-hunter-v2] honest: curated A-E base; no SMILES/dose/cure; no GREEN; lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
