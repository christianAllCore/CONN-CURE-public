"""apa_discovery_candidate_factory.py — a REAL candidate factory (not a report generator).

Generates non-trivial candidate hypotheses for APA/PA across 4 branches and emits candidate TABLES,
rejecting known/trivial facts. Branches:
  1) blood/urine/saliva mutation/disease-form signatures (combinations, not just ARR/18oxoF)
  2) surface AND/NOT-gate targets (combinations, not single markers like HTR4 alone)
  3) molecule analogs + de-novo (RDKit/BRICS), preclinical only (no dose/consumption/human use)
  4) neoantigen peptides (new vs ALREADY_IN_PROJECT)

It computes novelty/evidence/testability/safety scores, ranks, and writes the 8 contract files. If a
branch cannot produce candidates it says exactly why; if NOTHING is generated it raises
NO_DISCOVERY_CANDIDATES_GENERATED. No therapy/vector/dose/human-use/cure; predicted != presented.
"""
from __future__ import annotations

import csv
import itertools
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as bridge
from branches.molecular_concept_constructor import apa_blood_urine_signature_mutation_discovery_pipeline as pl
from branches.molecular_concept_constructor import truth_ladder as tl
from branches.neoantigen_catalog import engine as neo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPORTS = ROOT / "research_workflows" / "reports" / "apa_discovery_factory"
REGISTRY_YAML = HERE / "known_facts_registry.yaml"


class NO_DISCOVERY_CANDIDATES_GENERATED(RuntimeError):
    pass


GUARD = {"proposes_therapy": False, "proposes_vector": False, "proposes_dose": False,
         "proposes_human_use": False, "declares_cure": False, "recommends_consumption": False,
         "allows_green_status": False, "lab_ready_allowed": False}

NOVEL_TIERS_OK = {"NEW_COMBINATION", "NEW_CANDIDATE_COMPUTATIONAL", "NEW_MECHANISTIC_HYPOTHESIS",
                  "DE_NOVO_GENERATED", "KNOWN_BUT_REPURPOSED"}

_BUILTIN_FACTS = {
    "blood_markers_trivial": ["aldosterone", "renin", "pra", "drc", "arr", "potassium", "sodium",
                              "cortisol", "18-oxocortisol", "18-hydroxycortisol", "ratio_arr",
                              "ratio_18oxof_cortisol"],
    "surface_markers_trivial": ["htr4", "cyp11b2", "cxcr4", "mc2r", "agtr1"],
    "compounds_known": ["cinnarizine", "flunarizine", "nifedipine", "verapamil", "diltiazem",
                        "benidipine", "mibefradil", "baxdrostat", "lorundrostat", "spironolactone",
                        "eplerenone", "finerenone", "amiloride"],
    "peptides_already_in_project": ["CPEGIILRL", "FLAMAVDNL", "GVLSGEFLK", "RWIGAILCF"],
}


def load_known_facts() -> dict[str, Any]:
    facts = {k: list(v) for k, v in _BUILTIN_FACTS.items()}
    try:
        import yaml
        if REGISTRY_YAML.exists():
            data = yaml.safe_load(REGISTRY_YAML.read_text(encoding="utf-8")) or {}
            for k, v in data.items():
                if isinstance(v, list):
                    facts.setdefault(k, [])
                    facts[k] = list({*facts.get(k, []), *v})
    except Exception:
        pass
    # known project peptides also from the catalog
    facts["peptides_already_in_project"] = list(
        {*facts.get("peptides_already_in_project", []), *neo.ALREADY_IN_PROJECT.values()})
    return facts


FACTS = load_known_facts()


# ---------------------------------------------------------------- novelty
def compute_novelty_score(text: str, kind: str, *, components: int = 1,
                          extra_known: list[str] | None = None) -> tuple[str, float, str]:
    """Return (novelty_tier, novelty_score 0..1, known_fact_overlap)."""
    low = str(text).lower()
    known_pool: list[str] = list(extra_known or [])
    if kind == "blood":
        known_pool += [m.lower() for m in FACTS.get("blood_markers_trivial", [])]
    elif kind == "surface":
        known_pool += [m.lower() for m in FACTS.get("surface_markers_trivial", [])]
    elif kind == "molecule":
        known_pool += [m.lower() for m in FACTS.get("compounds_known", [])]
    elif kind == "peptide":
        known_pool += [p.upper() for p in FACTS.get("peptides_already_in_project", [])]

    if kind == "peptide":
        overlap = "ALREADY_IN_PROJECT" if str(text).upper() in [p.upper() for p in known_pool] else ""
        if overlap:
            return "KNOWN_TRIVIAL", 0.0, overlap
        # stricter base: a brand-new predicted peptide is a weak hypothesis until presentation is proven
        return "NEW_CANDIDATE_COMPUTATIONAL", 0.55, ""

    hits = [k for k in known_pool if k and k in low]
    n_hits = len(set(hits))
    # a single known marker/compound/ratio with no new combination -> trivial
    if components <= 1 and hits:
        return "KNOWN_TRIVIAL", 0.0, ";".join(sorted(set(hits)))
    if components >= 2 and hits:
        # uses KNOWN parts in a NEW combination: reward the combination but penalize how much of it
        # is already-known (each extra known marker erodes novelty). Stricter than v1 (was 0.45+0.12k).
        score = 0.18 + 0.13 * components - 0.06 * max(0, n_hits - 1)
        score = max(0.25, min(0.6, score))
        return "NEW_COMBINATION", round(score, 3), ";".join(sorted(set(hits)))
    if components >= 2:
        # an entirely new mechanistic combination (no known parts) — still a hypothesis, not a fact
        return "NEW_MECHANISTIC_HYPOTHESIS", round(min(0.7, 0.4 + 0.1 * components), 3), ""
    return ("NEW_CANDIDATE_COMPUTATIONAL", 0.5, "") if not hits else ("KNOWN_TRIVIAL", 0.0, ";".join(hits))


def _is_novel(tier: str) -> bool:
    return tier in NOVEL_TIERS_OK


# ---------------------------------------------------------------- BRANCH 1: blood signatures
def discover_blood_mutation_signatures(cohort: list[dict[str, Any]] | None = None,
                                       max_subset: int = 3) -> list[dict[str, Any]]:
    import pandas as pd
    rows = cohort if cohort is not None else _synthetic_blood_cohort()
    df = pd.DataFrame(rows)
    norm = pl.normalize_units(pl.map_columns(df))
    feat_df, feats = pl.generate_features(norm)
    # candidate-rich derived features (interactions/ratios beyond ARR/18oxoF alone)
    label = pd.Series([1 if str(r.get("ffpe_mutation_label", "")).upper().startswith("KCNJ5") else 0
                       for r in rows])
    usable = [f for f in feats if f in feat_df.columns]
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    cid = 0
    # enumerate 1-3 feature combinations. k=1 mostly trivial (ARR/18oxoF alone) -> rejected later;
    # k>=2 are NEW_COMBINATION candidates.
    base_combos = []
    for feat in ("ratio_arr", "ratio_18oxoF_cortisol"):  # explicit trivial singles to show rejection
        if feat in usable:
            base_combos.append((feat,))
    for k in (2, 3):
        for sub in itertools.combinations(usable, min(k, len(usable))):
            base_combos.append(sub)
    # rank combos by CV auc (reuse pipeline machinery for honesty)
    scored = []
    for sub in base_combos[:400]:
        try:
            from sklearn.linear_model import LogisticRegression
            X = feat_df[list(sub)].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy()
            auc, ns = pl._safe_cv_auc(X, label.to_numpy(), LogisticRegression(max_iter=1000))
        except Exception:
            auc, ns = float("nan"), 0
        if auc == auc:
            scored.append((sub, auc, ns))
    scored.sort(key=lambda t: t[1], reverse=True)

    def _row(sub, auc, ns):
        nonlocal cid
        formula = " × ".join(sub)
        tier, nov, overlap = compute_novelty_score(formula, "blood", components=len(sub))
        cid += 1
        return {
            "candidate_id": f"BLOOD-{cid:03d}", "signature_formula": formula,
            "input_variables": ";".join(sub), "target": "KCNJ5_vs_non_KCNJ5", "model_type": "logreg_cv",
            "cv_score": round(float(auc), 4), "bootstrap_stability": ns,
            "novelty_score": nov, "novelty_tier": tier, "known_fact_overlap": overlap,
            "confounder_risk": "medium (medication/batch) — leakage-checked",
            "provenance": "synthetic_cohort" if cohort is None else "real_cohort",
            "dedup_key": "blood:" + "|".join(sorted(sub)),
            "needs_ffpe": True, "needs_sev_ddpcr": True, "needs_external_validation": True,
            "next_experiment": "Retrospective FFPE-labeled cohort: fit + nested CV; confirm vs ddPCR KCNJ5.",
        }

    # 1) always surface the trivial singles FIRST so ARR / 18oxoF-alone are auditable as rejected.
    for sub, auc, ns in scored:
        if len(sub) == 1 and sub[0] in ("ratio_arr", "ratio_18oxoF_cortisol") and sub not in seen:
            seen.add(sub)
            out.append(_row(sub, auc, ns))
    # 2) then the best novel multi-variable combinations.
    for sub, auc, ns in scored:
        if sub in seen or len(sub) < 2:
            continue
        seen.add(sub)
        out.append(_row(sub, auc, ns))
        if len([r for r in out if _is_novel(r["novelty_tier"])]) >= 12:
            break
    return out


def _synthetic_blood_cohort(n: int = 90, seed: int = 0) -> list[dict[str, Any]]:
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        k = int(rng.integers(0, 2))
        rows.append({
            "patient_id": f"P{i:03d}", "aldosterone": round(float(rng.normal(28, 7) + k * 4), 2),
            "renin": round(float(max(0.05, rng.normal(0.6, 0.3))), 3),
            "potassium": round(float(rng.normal(3.6, 0.4)), 2), "sodium": round(float(rng.normal(140, 2)), 1),
            "cortisol": round(float(max(1, rng.normal(12, 3))), 2),
            "s18oxocortisol": round(float(max(0, rng.normal(1.0, 0.6) + k * 0.8)), 3),
            "s18hydroxycortisol": round(float(max(0, rng.normal(2.0, 0.8) + k * 0.5)), 3),
            "saliva_18oxocortisol": round(float(max(0, rng.normal(0.4, 0.2) + k * 0.25)), 3),
            "ct_nodule_size": round(float(max(3, rng.normal(13, 5))), 1), "batch": rng.choice(["b1", "b2"]),
            "medication_status": rng.choice(["none", "amlodipine_ccb", "losartan_arb"]),
            "ffpe_mutation_label": "KCNJ5_G151R" if k else "CACNA1D_G403R",  # distinct (no KCNJ5 substring)
        })
    return rows


# ---------------------------------------------------------------- BRANCH 2: surface AND/NOT gates
# Curated marker catalog with per-compartment expression (0..10). Synthetic-but-grounded for smoke;
# real expression data plugs in via the same schema.
MARKERS = {
    "HTR4": {"apa": 7, "adrenal_normal": 3, "heart": 5, "liver": 1, "kidney": 2, "immune": 1, "surface": 8, "drug": 7},
    "GIPR": {"apa": 6, "adrenal_normal": 1, "heart": 1, "liver": 2, "kidney": 1, "immune": 1, "surface": 8, "drug": 6},
    "LHCGR": {"apa": 5, "adrenal_normal": 1, "heart": 0, "liver": 0, "kidney": 0, "immune": 0, "surface": 7, "drug": 5},
    "GnRHR": {"apa": 5, "adrenal_normal": 1, "heart": 0, "liver": 0, "kidney": 0, "immune": 1, "surface": 7, "drug": 5},
    "MC2R": {"apa": 8, "adrenal_normal": 8, "heart": 0, "liver": 0, "kidney": 0, "immune": 0, "surface": 7, "drug": 6},
    "CXCR4": {"apa": 7, "adrenal_normal": 2, "heart": 2, "liver": 3, "kidney": 2, "immune": 9, "surface": 9, "drug": 8},
    "CYP11B2": {"apa": 9, "adrenal_normal": 4, "heart": 0, "liver": 0, "kidney": 0, "immune": 0, "surface": 1, "drug": 4},
    "AGTR1": {"apa": 6, "adrenal_normal": 6, "heart": 6, "liver": 3, "kidney": 8, "immune": 2, "surface": 8, "drug": 8},
    "VAV3": {"apa": 6, "adrenal_normal": 2, "heart": 1, "liver": 1, "kidney": 2, "immune": 3, "surface": 4, "drug": 3},
    "RXFP1": {"apa": 5, "adrenal_normal": 2, "heart": 2, "liver": 1, "kidney": 1, "immune": 1, "surface": 7, "drug": 5},
    "NEFM": {"apa": 6, "adrenal_normal": 2, "heart": 1, "liver": 0, "kidney": 0, "immune": 0, "surface": 3, "drug": 2},
}
VITAL = ("heart", "liver", "kidney")


def discover_surface_and_gates() -> list[dict[str, Any]]:
    names = list(MARKERS)
    out: list[dict[str, Any]] = []
    cid = 0
    combos: list[tuple[tuple[str, ...], str | None]] = [((a,), None) for a in names]  # singles -> trivial
    for a, b in itertools.combinations(names, 2):
        combos.append(((a, b), None))           # A AND B
        for c in names:
            if c not in (a, b) and MARKERS[c]["adrenal_normal"] >= 6:
                combos.append(((a, b), c))       # A AND B AND NOT C
    for markers, notc in combos:
        m = [MARKERS[x] for x in markers]
        apa = sum(x["apa"] for x in m) / len(m)
        adrenal_pen = sum(x["adrenal_normal"] for x in m) / len(m)
        vital_pen = sum(max(x[o] for x in m) for o in VITAL) / len(VITAL)
        immune_pen = max(x["immune"] for x in m)
        surface = min(x["surface"] for x in m)
        drug = sum(x["drug"] for x in m) / len(m)
        if notc:
            adrenal_pen = max(0.0, adrenal_pen - MARKERS[notc]["adrenal_normal"] * 0.5)
        subtype = round(apa / (adrenal_pen + 1.0), 3)
        logic = f"{' AND '.join(markers)}" + (f" AND NOT {notc}" if notc else "")
        gate_score = round(apa - 0.6 * adrenal_pen - 0.5 * vital_pen - 0.4 * immune_pen, 3)
        tier, nov, overlap = compute_novelty_score(logic, "surface", components=len(markers) + (1 if notc else 0))
        if len(markers) == 1 and not notc:  # a single surface marker is NOT an AND-gate discovery
            tier, nov = "KNOWN_TRIVIAL", 0.0
        # hard rejects: single-marker handled by components; reject too-shared / too-risky
        risk = "HIGH" if (adrenal_pen >= 6 or vital_pen >= 6 or immune_pen >= 7) else \
               "MEDIUM" if (adrenal_pen >= 3 or vital_pen >= 4) else "LOW"
        cid += 1
        out.append({
            "candidate_gate": f"GATE-{cid:03d}", "markers": ";".join(markers), "logic": logic,
            "apa_score": round(apa, 3), "normal_adrenal_penalty": round(adrenal_pen, 3),
            "vital_organ_penalty": round(vital_pen, 3), "immune_penalty": immune_pen,
            "subtype_specificity": subtype, "surface_accessibility": surface, "drugability": round(drug, 3),
            "gate_score": gate_score, "novelty_score": nov, "novelty_tier": tier,
            "known_fact_overlap": overlap, "risk_class": risk,
            # MARKERS is a curated synthetic-but-grounded expression matrix -> flagged so ranking penalizes it.
            "provenance": "synthetic_grounded_expression",
            "dedup_key": "surface:" + "|".join(sorted(markers)) + (f"|NOT:{notc}" if notc else ""),
            "next_validation_experiment": "IHC/flow co-stain on FFPE APA vs adjacent normal adrenal + "
                                          "vital-organ reference; quantify AND-gate separation.",
        })
    # return novel (best separation) + a sample of trivial singles so rejection is auditable
    trivial = [r for r in out if not _is_novel(r["novelty_tier"])]
    novel = [r for r in out if _is_novel(r["novelty_tier"]) and r["risk_class"] != "HIGH"]
    novel.sort(key=lambda r: (r["gate_score"], r["subtype_specificity"]), reverse=True)
    return novel[:40] + trivial[:10]


# ---------------------------------------------------------------- BRANCH 3: molecules / analogs / de-novo
_SEEDS = {
    "cinnarizine": "C(/C=C/c1ccccc1)N1CCN(CC1)C(c1ccccc1)c1ccccc1",
    "nifedipine": "CCOC(=O)C1=C(C)NC(C)=C(C(=O)OC)C1c1ccccc1[N+](=O)[O-]",
    "verapamil": "COc1ccc(CCN(C)CCCC(C#N)(C(C)C)c2ccc(OC)c(OC)c2)cc1OC",
}
# candidate pool to find analogs from (public natural products / fragments; SMILES internal use is fine)
_POOL = {
    "luteolin": "O=c1cc(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12",
    "apigenin": "O=c1cc(-c2ccc(O)cc2)oc2cc(O)cc(O)c12",
    "naringenin": "O=C1CC(c2ccc(O)cc2)Oc2cc(O)cc(O)c21",
    "piperine": "O=C(/C=C/C=C/c1ccc2c(c1)OCO2)N1CCCCC1",
    "tetrandrine_frag": "COc1ccc2c(c1)CCN(C)C2Cc1ccc(OC)c(OC)c1",
    "diphenylpiperazine": "C(c1ccccc1)(c1ccccc1)N1CCNCC1",
}


def _mol(sm: str):
    try:
        from rdkit import Chem
        return Chem.MolFromSmiles(sm)
    except Exception:
        return None


def _fp(mol):
    from rdkit.Chem import AllChem
    return AllChem.GetMorganFingerprintAsBitVect(mol, 2, 2048)


def _tanimoto(a, b) -> float:
    from rdkit.Chem import DataStructs
    return float(DataStructs.TanimotoSimilarity(a, b))


def _lipinski_veber_pains(mol) -> dict[str, Any]:
    from rdkit.Chem import Descriptors, Lipinski
    try:
        from rdkit.Chem import FilterCatalog
        params = FilterCatalog.FilterCatalogParams()
        params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.PAINS)
        pains = FilterCatalog.FilterCatalog(params).HasMatch(mol)
    except Exception:
        pains = "DATA_GAP"
    mw = Descriptors.MolWt(mol)
    logp = Descriptors.MolLogP(mol)
    hbd = Lipinski.NumHDonors(mol)
    hba = Lipinski.NumHAcceptors(mol)
    rotb = Lipinski.NumRotatableBonds(mol)
    tpsa = Descriptors.TPSA(mol)
    lip = sum([mw <= 500, logp <= 5, hbd <= 5, hba <= 10]) >= 3
    veber = (rotb <= 10 and tpsa <= 140)
    return {"mw": round(mw, 1), "logp": round(logp, 2), "lipinski_ok": lip, "veber_ok": veber,
            "pains": pains, "rotb": rotb, "tpsa": round(tpsa, 1)}


def discover_molecule_candidates(max_denovo: int = 8) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seed_mols = {n: _mol(s) for n, s in _SEEDS.items()}
    seed_fps = {n: _fp(m) for n, m in seed_mols.items() if m is not None}
    cid = 0
    # 0) the seed drugs THEMSELVES are NOT new candidates -> emit them as KNOWN_TRIVIAL so the
    #    rejection of "seed drugs directos" is auditable (rule: seed drugs directos = rejected).
    for name, sm in _SEEDS.items():
        mol = _mol(sm)
        props = _lipinski_veber_pains(mol) if mol is not None else {"mw": 0, "logp": 0, "lipinski_ok": False,
                                                                     "veber_ok": False, "pains": "DATA_GAP",
                                                                     "rotb": 0, "tpsa": 0}
        cid += 1
        row = _mol_row(f"MOL-{cid:03d}", sm, f"seed_drug_{name}", 1.0,
                       "seed drug itself (already a known compound)", props, "KNOWN_BUT_REPURPOSED",
                       "yes", "IN_VITRO_SCREEN")
        row["novelty_tier"] = "KNOWN_TRIVIAL"
        row["novelty_score"] = 0.0
        row["known_drug_overlap"] = name
        out.append(row)
    # 1) analogs from the public pool (known-but-repurposed / new combination of scaffold)
    for name, sm in _POOL.items():
        mol = _mol(sm)
        if mol is None:
            continue
        fp = _fp(mol)
        best = max(((n, _tanimoto(fp, sf)) for n, sf in seed_fps.items()), key=lambda t: t[1], default=("", 0.0))
        props = _lipinski_veber_pains(mol)
        known = name.lower() in [c.lower() for c in FACTS.get("compounds_known", [])]
        tier = "KNOWN_BUT_REPURPOSED" if known else ("NEW_CANDIDATE_COMPUTATIONAL" if 0.15 <= best[1] <= 0.9 else "NEW_CANDIDATE_COMPUTATIONAL")
        cid += 1
        out.append(_mol_row(f"MOL-{cid:03d}", sm, f"pool_analog_of_{best[0]}", round(best[1], 3),
                            "CACNA1D/Cav1.3 or HTR4 perturbation (hypothesis)", props, tier,
                            "yes" if known else "", "IN_VITRO_SCREEN"))
    # 2) de-novo via BRICS recombination of seed fragments (clearly IN_SILICO_ONLY)
    denovo = _brics_denovo(list(seed_mols.values()), max_denovo)
    for sm in denovo:
        mol = _mol(sm)
        if mol is None:
            continue
        fp = _fp(mol)
        best = max(((n, _tanimoto(fp, sf)) for n, sf in seed_fps.items()), key=lambda t: t[1], default=("", 0.0))
        props = _lipinski_veber_pains(mol)
        if not (props["lipinski_ok"] and props["veber_ok"]):
            continue
        cid += 1
        out.append(_mol_row(f"MOL-{cid:03d}", sm, "de_novo_BRICS", round(best[1], 3),
                            "scaffold-hop around CCB pharmacophore (hypothesis)", props, "DE_NOVO_GENERATED",
                            "", "IN_VITRO_SCREEN", in_silico_only=True))
    return out


def _canon(smiles: str) -> str:
    try:
        from rdkit import Chem
        m = Chem.MolFromSmiles(smiles)
        return Chem.MolToSmiles(m) if m is not None else smiles
    except Exception:
        return smiles


def _mol_row(cid, smiles, source, sim, target_hyp, props, tier, known_overlap, assay,
             in_silico_only=False) -> dict[str, Any]:
    # stricter: de-novo structures are INVENTED in-silico (no real compound) -> lower than a known analog;
    # a known-but-repurposed scaffold is the least novel.
    nov = {"KNOWN_BUT_REPURPOSED": 0.4, "NEW_CANDIDATE_COMPUTATIONAL": 0.6, "DE_NOVO_GENERATED": 0.75}.get(tier, 0.5)
    return {
        "candidate_id": cid, "smiles": smiles, "source": source, "seed_similarity": sim,
        "provenance": "de_novo_in_silico" if in_silico_only else "known_analog_real_compound",
        "dedup_key": "molecule:" + _canon(smiles),
        "target_hypothesis": target_hyp,
        "predicted_activity_type": "perturber (in-silico hypothesis, NOT validated)",
        "selectivity_hypothesis": "CYP11B2>CYP11B1 / Cav1.3>Cav1.2 — NEEDS_ASSAY",
        "admet_flags": f"MW{props['mw']} logP{props['logp']} Lipinski={props['lipinski_ok']} Veber={props['veber_ok']}",
        "hERG_risk": "NEEDS_PREDICTION", "cyp_risk": "NEEDS_PREDICTION",
        "cardiac_risk": "NEEDS_PREDICTION", "cns_risk": "NEEDS_PREDICTION",
        "novelty_score": nov, "novelty_tier": ("DE_NOVO_GENERATED" if in_silico_only else tier),
        "known_drug_overlap": known_overlap, "pains": props["pains"],
        "synthetic_accessibility_proxy": "rotb=%s tpsa=%s" % (props["rotb"], props["tpsa"]),
        "preclinical_assay": "HAC15/H295R aldosterone + CYP11B2/CYP11B1 selectivity + hERG + viability",
        "do_not_consume_warning": "IN_SILICO_ONLY — preclinical hypothesis; no dose, no consumption, no human use",
        "in_silico_only": in_silico_only,
    }


def _brics_denovo(seed_mols: list, n: int) -> list[str]:
    try:
        from rdkit import Chem
        from rdkit.Chem import BRICS
        frags = set()
        for m in seed_mols:
            if m is None:
                continue
            for f in BRICS.BRICSDecompose(m):
                frags.add(f)
        if not frags:
            return []
        built = []
        rng = np.random.default_rng(0)
        gen = BRICS.BRICSBuild([Chem.MolFromSmiles(f) for f in frags if Chem.MolFromSmiles(f)])
        for i, mol in enumerate(gen):
            if i > n * 6:
                break
            try:
                Chem.SanitizeMol(mol)
                built.append(Chem.MolToSmiles(mol))
            except Exception:
                continue
            if len(built) >= n:
                break
        return built
    except Exception:
        return []


# ---------------------------------------------------------------- BRANCH 4: neoantigens
# Synthetic mini-sequences for SMOKE ONLY (clearly not UniProt) so we can generate real windows;
# when a real local FASTA exists, bridge._load_local_sequence is used instead.
_SMOKE_SEQ = {
    "KCNJ5": "M" + "ARLPQSTVWYKDEFGHIN" * 12,   # contains varied residues; positions are synthetic
    "CACNA1D": "M" + "GLVANDEFIKRSTWYQHP" * 60,
    "ATP1A1": "M" + "RWIGAILCFKDEPQSTVN" * 30,
}


def _neo_truth(*, synthetic_smoke: bool, sequence_source: str, already_in_project: bool) -> dict[str, Any]:
    """Truth ladder for a factory neoantigen row (peptide context). Synthetic-smoke sequence -> LEVEL_0;
    a real/known-project peptide with no real HLA + no FFPE-confirmed mutation -> ceiling LEVEL_1."""
    up = sequence_source.upper()
    if synthetic_smoke or "SYNTHETIC_SMOKE" in up:
        seq = "SYNTHETIC_SMOKE_SEQUENCE"
    elif "UNIPROT" in up or already_in_project:
        seq = "REAL_UNIPROT_SEQUENCE"
    else:
        seq = "MISSING_SEQUENCE"
    return tl.assess_truth(synthetic_smoke=bool(synthetic_smoke), hla_status="MISSING_HLA",
                           mutation_status="ASSUMED_MUTATION", sequence_status=seq,
                           netmhcpan_status="NEEDS_NETMHCPAN", mhcflurry_status="NEEDS_MHCFLURRY",
                           blast_status="NEEDS_BLAST", ms_status="NEEDS_MS", tcell_status="NEEDS_TCELL",
                           kind="neoantigen")


def _master_truth(branch: str, provenance: str) -> dict[str, Any]:
    """Truth ladder for a master-ranking row. Peptide branches use the peptide ladder; other branches get
    LEVEL_0 when synthetic and LEVEL_1 when grounded in a real compound/sequence/cohort (immuno-specific
    statuses are NOT_AVAILABLE/NOT_DONE — they do not apply outside the neoantigen branch)."""
    synth = provenance in ("synthetic_smoke", "synthetic_cohort", "synthetic_grounded_expression",
                           "de_novo_in_silico")
    if branch == "neoantigen":
        if provenance == "synthetic_smoke":
            return tl.assess_truth(synthetic_smoke=True, hla_status="MISSING_HLA",
                                   mutation_status="ASSUMED_MUTATION",
                                   sequence_status="SYNTHETIC_SMOKE_SEQUENCE", kind="neoantigen")
        seq = "REAL_UNIPROT_SEQUENCE" if provenance == "real_uniprot_sequence" else "MISSING_SEQUENCE"
        return tl.assess_truth(synthetic_smoke=False, hla_status="MISSING_HLA",
                               mutation_status="ASSUMED_MUTATION", sequence_status=seq, kind="neoantigen")
    return tl.assess_truth(synthetic_smoke=synth, hla_status="MISSING_HLA",
                           mutation_status="MISSING_MUTATION_CONFIRMATION", sequence_status="MISSING_SEQUENCE",
                           netmhcpan_status="NOT_AVAILABLE", mhcflurry_status="NOT_AVAILABLE",
                           blast_status="NOT_AVAILABLE", ms_status="NOT_DONE", tcell_status="NOT_DONE",
                           kind=branch)


def discover_neoantigen_candidates() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    cid = 0
    # include the peptides ALREADY in the project so the trivial rejection is auditable
    for (gene, mut), pep in neo.ALREADY_IN_PROJECT.items():
        cid += 1
        out.append({
            "candidate_id": f"NEO-{cid:03d}", "gene": gene, "mutation": mut, "peptide": pep,
            "hla": "NEEDS_HLA_TYPING", "binding_score": "NEEDS_NETMHCPAN",
            "processing_score": "NEEDS_PREDICTION", "stability_score": "NEEDS_PREDICTION",
            "blast_risk": "NEEDS_BLAST", "organ_risk": "NEEDS_BLAST", "already_in_project": True,
            "novelty_score": 0.0, "novelty_tier": "KNOWN_TRIVIAL",
            "presentation_status": "PRESENTATION_UNPROVEN", "tcell_status": "T_CELL_UNTESTED",
            "sequence_source": "ALREADY_IN_PROJECT", "candidate_tier": "KNOWN_TRIVIAL",
            "synthetic_smoke": False, "provenance": "already_in_project",
            "dedup_key": f"peptide:{pep.upper()}",
            "next_validation_experiment": "already covered in project (peptide_hla); not a new candidate.",
            **_neo_truth(synthetic_smoke=False, sequence_source="ALREADY_IN_PROJECT", already_in_project=True),
        })
    for gene, muts in neo.RECURRENT_DRIVERS.items():
        for mut, kind in muts:
            if kind != "missense":
                continue
            real = bridge._load_local_sequence(gene)
            seq, src = (real, "UNIPROT_LOCAL") if real else (_synth_seq_for(gene, mut), "SYNTHETIC_SMOKE")
            pep = bridge.generate_mutation_spanning_peptides(gene, mut, protein_sequence=seq)
            for p in pep.get("peptides", [])[:6]:
                peptide = p["peptide"]
                tier, nov, overlap = compute_novelty_score(peptide, "peptide")
                is_smoke = src == "SYNTHETIC_SMOKE"
                # PENALIZE synthetic-smoke provenance: the peptide window came from a fabricated sequence,
                # NOT real UniProt -> it is a placeholder, not a real candidate until a FASTA is provided.
                if is_smoke and _is_novel(tier):
                    nov = round(nov * 0.4, 3)
                cid += 1
                out.append({
                    "candidate_id": f"NEO-{cid:03d}", "gene": gene, "mutation": mut, "peptide": peptide,
                    "hla": "NEEDS_HLA_TYPING", "binding_score": "NEEDS_NETMHCPAN",
                    "processing_score": "NEEDS_PREDICTION", "stability_score": "NEEDS_PREDICTION",
                    "blast_risk": "NEEDS_BLAST", "organ_risk": "NEEDS_BLAST",
                    "already_in_project": overlap == "ALREADY_IN_PROJECT",
                    "novelty_score": nov, "novelty_tier": tier,
                    "presentation_status": "PRESENTATION_UNPROVEN", "tcell_status": "T_CELL_UNTESTED",
                    "sequence_source": src,
                    "synthetic_smoke": is_smoke,
                    "provenance": "synthetic_smoke" if is_smoke else "real_uniprot_sequence",
                    "dedup_key": f"peptide:{peptide.upper()}",
                    "candidate_tier": "PREDICTED_ONLY_SYNTHETIC_SEQUENCE" if is_smoke else "PREDICTED_ONLY",
                    "next_validation_experiment": "NetMHCpan/MHCflurry for patient HLA -> MS-immunopeptidomics "
                                                  "-> T-cell assay; confirm gene/mutation on real UniProt seq.",
                    **_neo_truth(synthetic_smoke=is_smoke, sequence_source=src,
                                 already_in_project=overlap == "ALREADY_IN_PROJECT"),
                })
    return out


def _synth_seq_for(gene: str, mutation: str) -> str:
    """Build a synthetic sequence (SMOKE) with the WT residue at the mutation position so windows generate."""
    m = re.match(r"^([A-Z])(\d+)([A-Z])$", mutation)
    base = list((_SMOKE_SEQ.get(gene, "M" + "ARNDCEQGHILKMFPSTWYV" * 20)))
    if m:
        wt, pos1 = m.group(1), int(m.group(2))
        while len(base) <= pos1:
            base.append("A")
        base[pos1 - 1] = wt
    return "".join(base)


# ---------------------------------------------------------------- master ranking
# provenance -> (provenance_score 0..1, synthetic_penalty). Recalibration is provenance-aware so a
# real compound / real UniProt sequence outranks a curated-synthetic table or a smoke sequence.
_PROVENANCE = {
    "real_uniprot_sequence": (1.0, 0.0),
    "known_analog_real_compound": (0.85, 0.0),
    "real_cohort": (0.8, 0.0),
    "de_novo_in_silico": (0.6, 0.15),
    "synthetic_cohort": (0.45, 0.05),
    "synthetic_grounded_expression": (0.45, 0.08),
    "synthetic_smoke": (0.1, 0.25),
}


def rank_discovery_candidates(blood, surface, molecule, neoantigen) -> list[dict[str, Any]]:
    master = []

    def add(branch, ctype, desc, cid, nov_tier, nov, evidence, testability, subtype, safety, data_avail,
            off_pen, provenance, required, nextexp, why_not_trivial):
        prov_score, synth_pen = _PROVENANCE.get(provenance, (0.5, 0.05))
        # recalibrated: provenance carries real weight (0.15) and synthetic provenance is penalized,
        # so the top is no longer a single-branch monoculture of curated-synthetic gates.
        score = (0.22 * nov + 0.16 * evidence + 0.16 * testability + 0.14 * subtype
                 + 0.10 * safety + 0.07 * data_avail + 0.15 * prov_score) - off_pen - synth_pen
        master.append({
            "candidate_id": cid, "branch": branch, "candidate_type": ctype,
            "description": desc, "novelty_tier": nov_tier, "novelty_score": round(float(nov), 3),
            "discovery_priority_score": round(score, 4),
            "evidence_score": evidence, "testability_score": testability,
            "provenance": provenance, "provenance_score": prov_score,
            "synthetic_penalty": synth_pen,
            "safety_risk_score": round(1 - safety, 3), "known_fact_overlap": "",
            "required_validation": required, "next_experiment": nextexp,
            "why_not_trivial": why_not_trivial,
            "why_not_ready_for_humans": "predicted/in-silico only; no presentation/selectivity/safety proven; "
                                        "no dose/human use.",
            **_master_truth(branch, provenance),
        })
    for r in blood:
        if not _is_novel(r["novelty_tier"]):
            continue
        add("blood", "signature", f"{r['candidate_id']} {r['signature_formula']}", r["candidate_id"],
            r["novelty_tier"], r["novelty_score"], 0.4, 0.8, 0.5, 0.7, 0.4, 0.0,
            r.get("provenance", "synthetic_cohort"),
            "FFPE-labeled cohort + nested CV", r["next_experiment"],
            "multi-variable combination, not single ARR/18oxoF")
    for r in surface:
        if not _is_novel(r["novelty_tier"]):
            continue
        add("surface", "and_gate", f"{r['candidate_gate']} {r['logic']}", r["candidate_gate"],
            r["novelty_tier"], r["novelty_score"], 0.45, 0.7, min(1.0, r["subtype_specificity"] / 5), 0.6, 0.5,
            0.05 * r["vital_organ_penalty"], r.get("provenance", "synthetic_grounded_expression"),
            "IHC/flow co-stain APA vs normal adrenal",
            r["next_validation_experiment"], "AND/NOT combination with off-target penalty, not a single marker")
    for r in molecule:
        if not _is_novel(r["novelty_tier"]):
            continue
        # use the REAL computed seed similarity so analogs spread instead of tying: moderate similarity
        # to a known-active seed is the most informative band (too low = unrelated, too high = the seed).
        sim = float(r.get("seed_similarity", 0.0) or 0.0)
        evidence = round(0.30 + 0.30 * (1.0 - abs(sim - 0.45) / 0.45 if sim <= 0.9 else 0.0), 3)
        add("molecule", "compound", f"{r['candidate_id']} {r['source']}", r["candidate_id"],
            r["novelty_tier"], r["novelty_score"], evidence, 0.75, 0.5, 0.5, 0.5, 0.0,
            r.get("provenance", "de_novo_in_silico"),
            "HAC15/H295R + CYP11B2/CYP11B1 selectivity", r["preclinical_assay"],
            "analog/de-novo with novelty band, not the seed drug itself")
    for r in neoantigen:
        if r["already_in_project"] or not _is_novel(r["novelty_tier"]):
            continue
        add("neoantigen", "peptide", f"{r['candidate_id']} {r['gene']} {r['mutation']} {r['peptide']}",
            r["candidate_id"], r["novelty_tier"], r["novelty_score"], 0.3, 0.7, 0.6, 0.5, 0.4, 0.0,
            r.get("provenance", "synthetic_smoke"),
            "NetMHCpan -> MS -> T-cell", r["next_validation_experiment"],
            "peptide not in ALREADY_IN_PROJECT")
    # deterministic tie-break by id so equal scores keep a stable order
    master.sort(key=lambda r: (-r["discovery_priority_score"], r["candidate_id"]))
    return master


# ---------------------------------------------------------------- dedup
def _existing_candidate_keys() -> set[str]:
    """Keys of candidates ALREADY present in the project (so we don't re-propose them as 'new')."""
    keys = {f"peptide:{p.upper()}" for p in FACTS.get("peptides_already_in_project", [])}
    return keys


def dedup_candidates(rows: list[dict[str, Any]], existing: set[str] | None = None
                     ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Drop rows whose dedup_key repeats within the run OR already exists in the project.
    Returns (unique_rows, duplicate_rows). Rows without a dedup_key are always kept."""
    existing = set(existing or set())
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    dups: list[dict[str, Any]] = []
    for r in rows:
        key = r.get("dedup_key")
        if not key:
            unique.append(r)
            continue
        if key in existing:
            r = {**r, "_dup_reason": "ALREADY_EXISTS_IN_PROJECT"}
            dups.append(r)
            continue
        if key in seen:
            r = {**r, "_dup_reason": "DUPLICATE_IN_RUN"}
            dups.append(r)
            continue
        seen.add(key)
        unique.append(r)
    return unique, dups


# ---------------------------------------------------------------- orchestration / output
def _csv(path: Path, rows: list[dict[str, Any]], header: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    header = header or (list(rows[0].keys()) if rows else ["note"])
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


_MISSING_INPUT = {
    "blood": "a labeled blood/urine/saliva cohort (FFPE mutation labels) to fit signatures",
    "surface": "per-organ surface/GPCR expression data for AND/NOT-gate marker combinations",
    "molecule": "RDKit + a seed/pool of public compounds to derive analogs / de-novo fragments",
    "neoantigen": "recurrent driver mutations + a real UniProt sequence to generate peptide windows",
}


def _reject_label(r: dict[str, Any]) -> str:
    """Human-readable identity for the rejected table (shows HTR4/CYP11B2/CXCR4/ARR explicitly)."""
    return (r.get("logic") or r.get("markers") or r.get("signature_formula") or r.get("peptide")
            or r.get("source") or r.get("candidate_id") or r.get("candidate_gate") or "?")


def run_factory(out_dir: Path | None = None, branches: tuple[str, ...] = ("blood", "surface", "molecule", "neoantigen")) -> dict[str, Any]:
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    blood = discover_blood_mutation_signatures() if "blood" in branches else []
    surface = discover_surface_and_gates() if "surface" in branches else []
    molecule = discover_molecule_candidates() if "molecule" in branches else []
    neoantigen = discover_neoantigen_candidates() if "neoantigen" in branches else []

    # dedup (within-run + against candidates already in the project) BEFORE splitting/ranking
    existing = _existing_candidate_keys()
    blood, b_dup = dedup_candidates(blood, existing)
    surface, s_dup = dedup_candidates(surface, existing)
    molecule, m_dup = dedup_candidates(molecule, existing)
    neoantigen, n_dup = dedup_candidates(neoantigen, existing)
    dups = ([{"branch": "blood", **r} for r in b_dup] + [{"branch": "surface", **r} for r in s_dup]
            + [{"branch": "molecule", **r} for r in m_dup] + [{"branch": "neoantigen", **r} for r in n_dup])

    # split novel vs rejected (known/trivial)
    def split(rows):
        novel = [r for r in rows if _is_novel(r.get("novelty_tier", ""))]
        rej = [r for r in rows if not _is_novel(r.get("novelty_tier", ""))]
        return novel, rej
    b_novel, b_rej = split(blood)
    s_novel, s_rej = split(surface)
    m_novel, m_rej = split(molecule)
    n_novel = [r for r in neoantigen if not r["already_in_project"] and _is_novel(r.get("novelty_tier", ""))]
    n_rej = [r for r in neoantigen if r["already_in_project"] or not _is_novel(r.get("novelty_tier", ""))]

    _csv(out_dir / "novel_blood_signature_candidates.csv", b_novel)
    _csv(out_dir / "surface_and_gate_candidates.csv", s_novel)
    _csv(out_dir / "molecule_analog_candidates.csv", m_novel)
    _csv(out_dir / "neoantigen_candidate_factory.csv", neoantigen)  # full table (flags already_in_project)

    master = rank_discovery_candidates(b_novel, s_novel, m_novel, n_novel)
    _csv(out_dir / "discovery_candidates_master.csv", master)

    experiments = [{"candidate_id": r["candidate_id"], "branch": r["branch"],
                    "next_experiment": r["next_experiment"], "required_validation": r["required_validation"]}
                   for r in master]
    _csv(out_dir / "candidate_validation_experiments.csv", experiments,
         header=["candidate_id", "branch", "next_experiment", "required_validation"])

    # rejected table: known/trivial singles + seed drugs + already-in-project peptides + de-duplicated rows.
    rejected_rows = ([{"branch": "blood", **r} for r in b_rej] + [{"branch": "surface", **r} for r in s_rej]
                     + [{"branch": "molecule", **r} for r in m_rej] + [{"branch": "neoantigen", **r} for r in n_rej])
    rejected_out = []
    for r in rejected_rows:
        reason = "ALREADY_IN_PROJECT" if r.get("already_in_project") else "KNOWN_TRIVIAL"
        rejected_out.append({
            "branch": r.get("branch"), "candidate": _reject_label(r), "reason": reason,
            "overlap": r.get("known_fact_overlap", "") or r.get("known_drug_overlap", "")
            or ("already_in_project" if r.get("already_in_project") else "")})
    for r in dups:
        rejected_out.append({"branch": r.get("branch"), "candidate": _reject_label(r),
                             "reason": r.get("_dup_reason", "DUPLICATE"), "overlap": r.get("dedup_key", "")})
    _csv(out_dir / "rejected_known_or_trivial_candidates.csv", rejected_out,
         header=["branch", "candidate", "reason", "overlap"])

    # totals: a candidate is anything generated that carries a real identity (NEEDS_* placeholders are
    # part of a peptide row, never counted on their own; markdown is never a candidate).
    novel_counts = {"blood": len(b_novel), "surface": len(s_novel), "molecule": len(m_novel),
                    "neoantigen": len(n_novel)}
    total_generated = (len(blood) + len(surface) + len(molecule) + len(neoantigen)
                       + len(dups))
    synthetic_smoke_count = sum(1 for r in neoantigen if r.get("synthetic_smoke"))
    branch_status = {}
    for b in ("blood", "surface", "molecule", "neoantigen"):
        if b not in branches:
            branch_status[b] = "NOT_REQUESTED"
        elif novel_counts[b] >= 5:
            branch_status[b] = "OK"
        elif novel_counts[b] == 0:
            branch_status[b] = f"NO_DISCOVERY_CANDIDATES_GENERATED: missing {_MISSING_INPUT[b]}"
        else:
            branch_status[b] = f"ONLY_{novel_counts[b]}_LT_5: provide {_MISSING_INPUT[b]}"

    counts = {**novel_counts, "rejected_trivial": len(rejected_out), "duplicates": len(dups),
              "master": len(master), "total_generated": total_generated,
              "novel_total": sum(novel_counts.values()), "synthetic_smoke": synthetic_smoke_count}
    smoke_warn = (f"{synthetic_smoke_count} neoantigen candidate(s) used a SYNTHETIC_SMOKE sequence "
                  "(no real FASTA present): heavily down-weighted, treat as placeholders until a UniProt "
                  "sequence is provided.") if synthetic_smoke_count else "no synthetic-smoke candidates"
    manifest = {
        "generated": datetime.now().isoformat(timespec="seconds"), "guard": dict(GUARD),
        "counts": counts, "branches_run": list(branches),
        "branch_status": branch_status,
        "synthetic_smoke_warning": smoke_warn,
        "top10": [{"candidate_id": r["candidate_id"], "branch": r["branch"],
                   "description": r["description"], "score": r["discovery_priority_score"],
                   "novelty_tier": r["novelty_tier"], "provenance": r["provenance"],
                   "next_experiment": r["next_experiment"]} for r in master[:10]],
        "honesty": "Candidatos = hipotesis computacionales nuevas/combinadas, NO terapias. Predicho != "
                   "presentado; presentado != seguro. Sin dosis/uso humano/cura.",
        "minimum_contract": {b: ("OK" if novel_counts.get(b, 0) >= 5 else branch_status[b])
                             for b in ("blood", "surface", "molecule", "neoantigen")},
    }
    (out_dir / "discovery_run_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    total_novel = sum(novel_counts.values())
    if total_novel == 0:
        raise NO_DISCOVERY_CANDIDATES_GENERATED(
            "No novel candidates across requested branches. Minimum input missing per branch: "
            + "; ".join(f"{b}={_MISSING_INPUT[b]}" for b in branches if b in _MISSING_INPUT))
    manifest["out_dir"] = str(out_dir)
    return manifest


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="APA discovery candidate factory")
    ap.add_argument("--out", default=str(REPORTS))
    ap.add_argument("--branch", choices=["all", "blood", "surface", "molecule", "neoantigen"], default="all")
    args = ap.parse_args(argv)
    branches = ("blood", "surface", "molecule", "neoantigen") if args.branch == "all" else (args.branch,)
    try:
        man = run_factory(Path(args.out), branches=branches)
    except NO_DISCOVERY_CANDIDATES_GENERATED as exc:
        print(f"[factory] NO_DISCOVERY_CANDIDATES_GENERATED: {exc}")
        return 2
    c = man["counts"]
    print(f"[factory] novel: blood={c['blood']} surface={c['surface']} molecule={c['molecule']} "
          f"neoantigen={c['neoantigen']} | rejected_trivial={c['rejected_trivial']} | master={c['master']}")
    print("[factory] top:", ", ".join(f"{t['candidate_id']}({t['branch']},{t['score']})" for t in man["top10"][:5]))
    print(f"[factory] tables -> {man['out_dir']}")
    print("[factory] honest: candidatos = hipotesis nuevas/combinadas, NO terapia/cura/dosis/uso humano.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
