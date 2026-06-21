"""apa_natural_product_analog_discovery_engine.py — Natural-product analog discovery (PRECLINICAL).

Question: do natural products / phytochemicals exist that resemble (structurally or functionally)
drugs that modulate aldosterone / CYP11B2 / calcium signaling (Cav1.3/CACNA1D) / HTR4 / AGTR1 /
steroidogenesis — as PRECLINICAL in-vitro HYPOTHESES only?

This is NOT a recommendation to use plants/supplements/foods. No consumption, no dose, no
preparation, no human protocol, no self-experiment. Hard rules (encoded + tested):
- "natural" != safe; "lowers blood pressure" != "lowers aldosterone"; "diuretic" != "fixes Conn";
  "structurally similar" != "same effect".
- A compound that perturbs potassium/renal/liver/QT or interacts with MRAs/antihypertensives is
  flagged risk. No aldosterone/CYP11B2/adrenal-cell evidence -> evidence gap.
- Everything ends as a preclinical hypothesis. No cure, no GREEN, lab_ready=False, DO_NOT_SELF_USE.

Honest anchor: glycyrrhetinic acid (licorice) inhibits 11β-HSD2 -> pseudo-hyperaldosteronism
(raises BP, lowers K+) -> it WORSENS the picture; classified SAFETY_RISK_HIGH, not a candidate.

Structural similarity is REAL (RDKit ECFP4 Tanimoto). SMILES are used internally only (never emitted).
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_natural_product"
EXEC_MD = DOCS / "APA_NATURAL_PRODUCT_EXECUTIVE.md"

GUARD = {"recommends_consumption": False, "proposes_dose": False, "proposes_human_use": False,
         "declares_natural_safe": False, "bp_equals_aldosterone": False, "similar_equals_same_effect": False,
         "emits_smiles": False, "allows_green_status": False, "lab_ready_allowed": False}

DISCLAIMER = dict(
    es=("Descubrimiento de analogos naturales/fitoquimicos como HIPOTESIS PRECLINICA in vitro para "
        "modular aldosterona/CYP11B2/calcio en APA. NO recomienda consumo de plantas/suplementos/"
        "alimentos, NO da dosis ni uso humano. 'Natural' != seguro; 'baja presion' != 'baja aldosterona'; "
        "'parecido quimico' != 'mismo efecto'. Sin GREEN; DO_NOT_SELF_USE."),
    en=("Natural-product / phytochemical analog discovery as a PRECLINICAL in-vitro HYPOTHESIS to "
        "modulate aldosterone/CYP11B2/calcium in APA. Does NOT recommend consuming plants/supplements/"
        "foods, gives no dose or human use. 'Natural' != safe; 'lowers BP' != 'lowers aldosterone'; "
        "'structurally similar' != 'same effect'. No GREEN; DO_NOT_SELF_USE."),
)

# Seed drugs (SMILES internal-only for RDKit; None = no Tanimoto, used as comparator).
SEED_DRUGS = [
    {"name": "cinnarizine", "mechanism": "Ca-channel modulator (Cav1.3 relevance)", "target": "L-type Ca / Cav1.3",
     "aldo_effect": "preclinical suppression signal", "smiles": "C(/C=C/c1ccccc1)N1CCN(CC1)C(c1ccccc1)c1ccccc1"},
    {"name": "flunarizine", "mechanism": "Ca-channel modulator", "target": "Ca channel",
     "aldo_effect": "indirect", "smiles": "C(/C=C/c1ccccc1)N1CCN(CC1)C(c1ccc(F)cc1)c1ccc(F)cc1"},
    {"name": "nifedipine", "mechanism": "dihydropyridine CCB", "target": "Cav1.2/Cav1.3",
     "aldo_effect": "modest", "smiles": "CCOC(=O)C1=C(C)NC(C)=C(C(=O)OC)C1c1ccccc1[N+](=O)[O-]"},
    {"name": "baxdrostat", "mechanism": "CYP11B2-selective inhibitor", "target": "CYP11B2",
     "aldo_effect": "strong suppression (clinical)", "smiles": None},
    {"name": "spironolactone", "mechanism": "MR antagonist (comparator, not cure)", "target": "MR",
     "aldo_effect": "blocks effect (raises aldo)", "smiles": None},
    {"name": "losartan_AGTR1", "mechanism": "AGTR1 blocker (physiological comparator)", "target": "AGTR1",
     "aldo_effect": "lowers via RAAS", "smiles": "CCCCc1nc(Cl)c(CO)n1Cc1ccc(-c2ccccc2-c2nnn[nH]2)cc1"},
]

# Natural products / phytochemicals (curated public facts). smiles internal-only.
NATURAL_PRODUCTS = [
    {"name": "quercetin", "source": "many plants (flavonol)", "smiles": "O=c1c(O)c(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12",
     "curated_targets": ["weak Ca-channel modulation", "aromatase/CYP (non-selective)", "many enzymes"],
     "evidence": "in_vitro_general_steroidogenesis", "aldo": "DATA_GAP/weak", "cyp11b2": "weak in vitro",
     "cyp11b1_risk": "possible (non-selective CYP)", "potassium": "low", "qt": "low",
     "diuretic_confounder": False, "bp_only": False, "note": "flavonol; PAINS-prone; non-specific multi-target"},
    {"name": "luteolin", "source": "celery/parsley (flavone)", "smiles": "O=c1cc(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12",
     "curated_targets": ["steroidogenesis modulation (in vitro)", "CYP"], "evidence": "in_vitro_adrenal_cell_weak",
     "aldo": "weak in vitro", "cyp11b2": "weak in vitro", "cyp11b1_risk": "possible", "potassium": "low",
     "qt": "low", "diuretic_confounder": False, "bp_only": False, "note": "flavone; weak adrenal-cell signal -> in-vitro hypothesis"},
    {"name": "apigenin", "source": "chamomile/parsley (flavone)", "smiles": "O=c1cc(-c2ccc(O)cc2)oc2cc(O)cc(O)c12",
     "curated_targets": ["aromatase/CYP", "steroidogenesis (in vitro)"], "evidence": "in_vitro_general",
     "aldo": "DATA_GAP", "cyp11b2": "DATA_GAP", "cyp11b1_risk": "possible", "potassium": "low", "qt": "low",
     "diuretic_confounder": False, "bp_only": False, "note": "flavone; general steroidogenesis in vitro"},
    {"name": "naringenin", "source": "citrus (flavanone)", "smiles": "O=C1CC(c2ccc(O)cc2)Oc2cc(O)cc(O)c21",
     "curated_targets": ["CYP3A4 inhibition (grapefruit effect)", "steroidogenesis (in vitro)"],
     "evidence": "in_vitro_general", "aldo": "DATA_GAP", "cyp11b2": "DATA_GAP",
     "cyp11b1_risk": "CYP interaction risk", "potassium": "low", "qt": "low", "diuretic_confounder": False,
     "bp_only": False, "note": "flavanone; strong CYP-interaction confounder (grapefruit)"},
    {"name": "resveratrol", "source": "grape/wine (stilbene)", "smiles": "Oc1ccc(/C=C/c2cc(O)cc(O)c2)cc1",
     "curated_targets": ["SIRT/antioxidant (generic)"], "evidence": "general_antioxidant_only",
     "aldo": "no specific", "cyp11b2": "no specific", "cyp11b1_risk": "low", "potassium": "low", "qt": "low",
     "diuretic_confounder": False, "bp_only": True, "note": "generic antioxidant; not APA-specific; PAINS-prone"},
    {"name": "curcumin", "source": "turmeric (curcuminoid)", "smiles": "O=C(/C=C/c1ccc(O)c(OC)c1)CC(=O)/C=C/c1ccc(O)c(OC)c1",
     "curated_targets": ["pan-assay interference (PAINS)"], "evidence": "assay_interference_artifact_risk",
     "aldo": "no specific", "cyp11b2": "no specific", "cyp11b1_risk": "low", "potassium": "low", "qt": "low",
     "diuretic_confounder": False, "bp_only": False, "note": "classic PAINS; high false-positive risk in assays"},
    {"name": "berberine", "source": "Berberis (isoquinoline alkaloid)", "smiles": None,
     "curated_targets": ["AMPK/metabolic", "broad BP/glucose"], "evidence": "general_BP_metabolic",
     "aldo": "no specific", "cyp11b2": "no specific", "cyp11b1_risk": "low", "potassium": "low", "qt": "moderate",
     "diuretic_confounder": False, "bp_only": True, "note": "broad metabolic/BP; not aldosterone-specific; QT caution"},
    {"name": "glycyrrhetinic_acid", "source": "licorice (Glycyrrhiza) triterpenoid", "smiles": None,
     "curated_targets": ["11β-HSD2 inhibition"], "evidence": "human (HARMFUL: pseudohyperaldosteronism)",
     "aldo": "WORSENS mineralocorticoid effect", "cyp11b2": "no", "cyp11b1_risk": "n/a", "potassium": "HIGH risk (hypokalemia)",
     "qt": "via hypokalemia", "diuretic_confounder": False, "bp_only": False,
     "note": "SAFETY: inhibits 11β-HSD2 -> cortisol acts on MR -> pseudohyperaldosteronism (raises BP, lowers K+). WORSENS, not helps."},
    {"name": "dandelion_extract", "source": "Taraxacum (botanical)", "smiles": None,
     "curated_targets": ["diuresis (potassium-sparing claims, unreliable)"], "evidence": "folklore_diuretic",
     "aldo": "no", "cyp11b2": "no", "cyp11b1_risk": "low", "potassium": "variable", "qt": "low",
     "diuretic_confounder": True, "bp_only": True, "note": "diuretic confounder; lowers BP via diuresis, not aldosterone"},
    {"name": "EGCG", "source": "green tea (catechin)", "smiles": None,
     "curated_targets": ["multi-target/PAINS-prone"], "evidence": "general",
     "aldo": "no specific", "cyp11b2": "no specific", "cyp11b1_risk": "low", "potassium": "low", "qt": "low",
     "diuretic_confounder": False, "bp_only": True, "note": "catechin; generic, PAINS-prone; hepatotox at high exposure"},
]


def _morgan(smiles: str | None):
    if not smiles:
        return None
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        return AllChem.GetMorganFingerprintAsBitVect(mol, 2, 2048)
    except Exception:
        return None


def _pains(smiles: str | None) -> bool | str:
    if not smiles:
        return "DATA_GAP"
    try:
        from rdkit import Chem
        from rdkit.Chem import FilterCatalog
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return "DATA_GAP"
        params = FilterCatalog.FilterCatalogParams()
        params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.PAINS)
        return bool(FilterCatalog.FilterCatalog(params).HasMatch(mol))
    except Exception:
        return "DATA_GAP"


def _best_tanimoto(np_smiles: str | None, seed_fps: list[tuple[str, Any]]) -> dict[str, Any]:
    fp = _morgan(np_smiles)
    if fp is None or not seed_fps:
        return {"max_tanimoto": "DATA_GAP", "closest_seed": None}
    try:
        from rdkit.Chem import DataStructs
        best = (0.0, None)
        for name, sfp in seed_fps:
            if sfp is None:
                continue
            sim = DataStructs.TanimotoSimilarity(fp, sfp)
            if sim > best[0]:
                best = (sim, name)
        return {"max_tanimoto": round(best[0], 3), "closest_seed": best[1]}
    except Exception:
        return {"max_tanimoto": "DATA_GAP", "closest_seed": None}


def _classify(np: dict[str, Any], tani: dict[str, Any], pains: Any) -> tuple[str, list[str]]:
    flags: list[str] = ["DO_NOT_SELF_USE"]
    # Hard safety: worsens / high-risk first.
    if "WORSENS" in np["aldo"] or "HIGH" in str(np["potassium"]).upper() or np["name"] == "glycyrrhetinic_acid":
        flags.append("worsens_or_high_potassium_risk")
        return "SAFETY_RISK_HIGH", flags
    if np.get("diuretic_confounder"):
        flags.append("diuretic_confounder")
        return "DIURETIC_CONFUNDER", flags
    if pains is True:
        flags.append("PAINS_assay_interference")
    if np["evidence"].startswith("assay_interference"):
        return "NOT_APA_RELEVANT", flags + ["assay_interference"]
    if np.get("bp_only"):
        return "GENERAL_BP_ONLY", flags
    # adrenal/aldosterone in-vitro weak signal -> in-vitro hypothesis
    if "adrenal_cell" in np["evidence"] or np["cyp11b2"].startswith("weak") or np["aldo"].startswith("weak"):
        return "NEEDS_IN_VITRO_VALIDATION", flags
    if isinstance(tani.get("max_tanimoto"), (int, float)) and tani["max_tanimoto"] >= 0.30:
        return "STRUCTURAL_ANALOG_ONLY", flags
    return "TARGET_PREDICTION_ONLY", flags


def _score(np: dict[str, Any], tani: dict[str, Any], klass: str) -> int:
    if klass in ("SAFETY_RISK_HIGH", "DIURETIC_CONFUNDER", "NOT_APA_RELEVANT"):
        return 0
    s = 0
    t = tani.get("max_tanimoto")
    if isinstance(t, (int, float)):
        s += int(t * 25)
    s += 15 if ("adrenal_cell" in np["evidence"] or np["cyp11b2"].startswith("weak")) else 0
    s += 8 if np["aldo"].startswith("weak") else 0
    s -= 15 if np.get("bp_only") else 0
    s -= 10 if "CYP interaction" in np["cyp11b1_risk"] or "possible" in np["cyp11b1_risk"] else 0
    s -= 10 if str(np["qt"]).lower() not in ("low",) else 0
    s -= 12 if np["evidence"] in ("general", "general_antioxidant_only", "folklore_diuretic") else 0
    return max(0, min(100, s))


def build_candidates() -> list[dict[str, Any]]:
    seed_fps = [(d["name"], _morgan(d["smiles"])) for d in SEED_DRUGS]
    rows = []
    for np in NATURAL_PRODUCTS:
        tani = _best_tanimoto(np["smiles"], seed_fps)
        pains = _pains(np["smiles"])
        klass, flags = _classify(np, tani, pains)
        rows.append({
            "compound": np["name"], "natural_source": np["source"],
            "similar_to_seed": tani["closest_seed"], "tanimoto_score": tani["max_tanimoto"],
            "predicted_targets": np["curated_targets"], "evidence_level": np["evidence"],
            "aldosterone_relevance": np["aldo"], "cyp11b2_relevance": np["cyp11b2"],
            "cyp11b1_risk": np["cyp11b1_risk"], "potassium_risk": np["potassium"], "heart_qt_risk": np["qt"],
            "pains_flag": pains, "classification": klass, "flags": flags,
            "natural_analog_preclinical_score": _score(np, tani, klass),
            "next_in_vitro_assay": "HAC15/H295R aldosterone + CYP11B2 expression + CYP11B1/cortisol "
                                   "counter-screen + viability (+ calcium flux if Ca-target)",
            "note": np["note"], "lab_ready": False, "do_not_self_use": True,
            "clinical_recommendation": False, "requires_expert_review": True,
        })
    order = {"NEEDS_IN_VITRO_VALIDATION": 0, "STRUCTURAL_ANALOG_ONLY": 1, "TARGET_PREDICTION_ONLY": 2,
             "GENERAL_BP_ONLY": 3, "DIURETIC_CONFUNDER": 4, "NOT_APA_RELEVANT": 5, "SAFETY_RISK_HIGH": 6}
    rows.sort(key=lambda r: (order.get(r["classification"], 9), -r["natural_analog_preclinical_score"], r["compound"]))
    return rows


def build_summary() -> dict[str, Any]:
    rows = build_candidates()
    by_class: dict[str, int] = {}
    for r in rows:
        by_class[r["classification"]] = by_class.get(r["classification"], 0) + 1
    return {
        "module": "apa_natural_product_analog_discovery_engine",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]), "guard": dict(GUARD),
        "seed_drugs": [{"name": d["name"], "mechanism": d["mechanism"], "target": d["target"],
                        "aldosterone_effect": d["aldo_effect"]} for d in SEED_DRUGS],
        "candidates": rows, "counts_by_class": by_class,
        "rejected": [r for r in rows if r["classification"] in
                     ("SAFETY_RISK_HIGH", "DIURETIC_CONFUNDER", "NOT_APA_RELEVANT", "GENERAL_BP_ONLY")],
        "green_allowed": False, "lab_ready_allowed": False,
        "verdict": L(
            "Veredicto honesto: NO existe una ruta de producto natural SERIA con evidencia APA-especifica "
            "(aldosterona/CYP11B2 en celulas adrenales) hoy. La mayoria son confundidores de presion/"
            "diuresis o genericos (antioxidante/PAINS), y hay un RIESGO claro: la regaliz (acido "
            "glicirretinico) inhibe 11β-HSD2 -> pseudohiperaldosteronismo (sube presion, baja potasio) -> "
            "EMPEORA, no ayuda. Solo algunos flavonoides (luteolina/apigenina/quercetina) tienen senal "
            "in vitro DEBIL -> sirven como hipotesis para screening HAC15/H295R, nada mas. 'Natural' != "
            "seguro; 'baja presion' != 'baja aldosterona'. No consumir; preclinico.",
            "Honest verdict: there is NO serious natural-product route with APA-specific evidence "
            "(aldosterone/CYP11B2 in adrenal cells) today. Most are BP/diuretic confounders or generics "
            "(antioxidant/PAINS), and there is a clear RISK: licorice (glycyrrhetinic acid) inhibits "
            "11β-HSD2 -> pseudohyperaldosteronism (raises BP, lowers K+) -> WORSENS, not helps. Only a few "
            "flavonoids (luteolin/apigenin/quercetin) have WEAK in-vitro signal -> hypotheses for HAC15/"
            "H295R screening only. 'Natural' != safe; 'lowers BP' != 'lowers aldosterone'. Do not consume; "
            "preclinical."),
    }


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_reports() -> dict[str, Any]:
    s = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    _w(REPORTS / "NATURAL_ANALOG_SUMMARY.json", json.dumps(s, indent=2, ensure_ascii=False))
    with (REPORTS / "SEED_DRUGS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["seed_drug", "mechanism", "target", "aldosterone_effect"])
        for d in SEED_DRUGS:
            w.writerow([d["name"], d["mechanism"], d["target"], d["aldo_effect"]])
    with (REPORTS / "NATURAL_ANALOG_CANDIDATES.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["compound", "natural_source", "similar_to_seed", "tanimoto_score", "evidence_level",
                    "aldosterone_relevance", "cyp11b2_relevance", "cyp11b1_risk", "potassium_risk",
                    "heart_qt_risk", "classification", "score", "next_in_vitro_assay"])
        for r in s["candidates"]:
            w.writerow([r["compound"], r["natural_source"], r["similar_to_seed"], r["tanimoto_score"],
                        r["evidence_level"], r["aldosterone_relevance"], r["cyp11b2_relevance"],
                        r["cyp11b1_risk"], r["potassium_risk"], r["heart_qt_risk"], r["classification"],
                        r["natural_analog_preclinical_score"], r["next_in_vitro_assay"]])
    with (REPORTS / "NATURAL_PRODUCTS_REJECTED.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["compound", "rejected_because", "classification", "potassium_risk"])
        for r in s["rejected"]:
            w.writerow([r["compound"], r["note"], r["classification"], r["potassium_risk"]])
    execm = (f"# APA natural-product analog discovery — executive\n\n> {s['disclaimer']}\n\n{s['verdict']}\n\n"
             f"**counts:** {json.dumps(s['counts_by_class'])}\n\n"
             "**Minimum in-vitro assay for any candidate:** HAC15/H295R aldosterone + CYP11B2 expression "
             "+ CYP11B1/cortisol counter-screen + viability (+ calcium flux). **DO NOT self-use; no dose; "
             "preclinical only.**\n")
    _w(REPORTS / "APA_NATURAL_PRODUCT_EXECUTIVE.md", execm)
    _w(EXEC_MD, execm)
    return {"reports_dir": str(REPORTS), "candidates": len(s["candidates"]),
            "counts_by_class": s["counts_by_class"]}


def main(argv: list[str] | None = None) -> int:
    out = write_reports()
    print(f"[natural-analog] candidates={out['candidates']} counts={out['counts_by_class']} reports={out['reports_dir']}")
    print("[natural-analog] honest: no serious APA-specific natural route; licorice WORSENS; flavonoids=weak "
          "in-vitro hypotheses; natural!=safe; BP!=aldosterone; no consume/dose/human-use; no GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
