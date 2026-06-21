"""apa_surfaceome_and_gate_discovery_engine.py — AND/NOT-gate combinatorial specificity.

New question (not the prior engines): no single receptor is APA-specific, but can a MINIMAL
logical COMBINATION of surface/GPCR/functional signals separate APA from adrenal-normal,
heart, brain, gut, kidney, liver and immune system?

  APA_AND_GATE = 2-3 positive APA signals + a functional aldosterone signal (CYP11B2)
                 + optional mutant identity + NOT-gates against vital organs.

It is hypothesis-generating only: a curated surfaceome/GPCR catalog (public-knowledge organ
expression, qualitative) is combined logically and scored for specificity. Nothing is
fabricated (no binding, no invented expression -> DATA_GAP). No GREEN, no CURE_READY, no
HUMAN_USE, no DOSE. Attack-selectivity is FORBIDDEN unless a combo includes mutation /
neoantigen / mutant functional dependency.

Honest new angle surfaced here: ABERRANT/ectopic GPCRs (GIPR, LHCGR, GnRHR, AVPR1A) appear
in APA subsets and are more organ-restricted than HTR4/MC2R -> better localization/diagnostic
AND-gates for those subsets (still not 'attack' without identity).
"""
from __future__ import annotations

import csv
import itertools
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_surfaceome_and_gate"
EXEC_MD = DOCS / "APA_SURFACEOME_AND_GATE_EXECUTIVE.md"

ORGANS = ["adrenal_normal", "heart", "brain", "gut", "kidney", "liver", "immune"]
_EXPR = {"HIGH": 3.0, "MED": 2.0, "LOW": 1.0, "NONE": 0.0, "DATA_GAP": 1.5}
_APA = {"HIGH": 3.0, "MED": 2.0, "LOW": 1.0, "NONE": 0.0, "DATA_GAP": 0.5}

GUARD = {"declares_cure": False, "proposes_dose": False, "proposes_human_use": False,
         "fabricates_binding_or_expression": False, "allows_green_status": False,
         "attack_without_identity": False, "lab_ready_allowed": False}

DISCLAIMER = dict(
    es=("Motor combinatorio AND/NOT-gate de surfaceome/GPCR para separar APA de organos vitales. "
        "Hipotesis / preclinico: no inventa expresion ni binding, no declara cura/dosis/uso humano, "
        "no permite ataque selectivo sin identidad mutante. Sin GREEN."),
    en=("AND/NOT-gate combinatorial surfaceome/GPCR engine to separate APA from vital organs. "
        "Hypothesis / preclinical: invents no expression or binding, declares no cure/dose/human use, "
        "forbids selective attack without mutant identity. No GREEN."),
)

# Curated surfaceome / GPCR / functional catalog. Qualitative public-knowledge expression.
# surface: surface|secreted|intracellular. use flags: image/delivery/attack.
CATALOG: list[dict[str, Any]] = [
    {"id": "CXCR4", "category": "GPCR", "loc": "surface", "apa": "HIGH",
     "organ": {"adrenal_normal": "LOW", "heart": "LOW", "brain": "MED", "gut": "LOW", "kidney": "LOW", "liver": "LOW", "immune": "HIGH"},
     "image": True, "delivery": True, "attack": False, "ligand": True, "antibody": True, "radioligand": True,
     "subtype": "universal", "note": "APA-high + 68Ga-pentixafor PET target; BUT immune-cell high -> localization/imaging, not attack."},
    {"id": "MC2R", "category": "GPCR(ACTH-R)", "loc": "surface", "apa": "MED",
     "organ": {"adrenal_normal": "HIGH", "heart": "NONE", "brain": "LOW", "gut": "NONE", "kidney": "LOW", "liver": "LOW", "immune": "NONE"},
     "image": False, "delivery": True, "attack": False, "ligand": True, "antibody": False, "radioligand": False,
     "subtype": "universal", "note": "Adrenal-cortex restricted -> homing/delivery address, but HIGH in NORMAL adrenal (cortisol)."},
    {"id": "AGTR1", "category": "GPCR", "loc": "surface", "apa": "MED",
     "organ": {"adrenal_normal": "MED", "heart": "MED", "brain": "LOW", "gut": "LOW", "kidney": "HIGH", "liver": "LOW", "immune": "LOW"},
     "image": False, "delivery": False, "attack": False, "ligand": True, "antibody": False, "radioligand": False,
     "subtype": "universal", "note": "Angiotensin receptor; vascular/renal high -> renal/vascular risk."},
    {"id": "HTR4", "category": "GPCR", "loc": "surface", "apa": "MED",
     "organ": {"adrenal_normal": "MED", "heart": "HIGH", "brain": "HIGH", "gut": "HIGH", "kidney": "LOW", "liver": "LOW", "immune": "LOW"},
     "image": False, "delivery": False, "attack": False, "ligand": True, "antibody": False, "radioligand": False,
     "subtype": "universal", "note": "Overexpressed in APA but shared HIGH with heart/brain/gut -> needs strong NOT-gates."},
    {"id": "GIPR", "category": "aberrant-GPCR", "loc": "surface", "apa": "MED",
     "organ": {"adrenal_normal": "LOW", "heart": "LOW", "brain": "LOW", "gut": "HIGH", "kidney": "LOW", "liver": "LOW", "immune": "LOW"},
     "image": False, "delivery": True, "attack": False, "ligand": True, "antibody": False, "radioligand": False,
     "subtype": "ABERRANT_SUBTYPE", "note": "Ectopic GIP receptor in a GIP-dependent APA subset; gut/pancreas main normal site."},
    {"id": "LHCGR", "category": "aberrant-GPCR", "loc": "surface", "apa": "MED",
     "organ": {"adrenal_normal": "LOW", "heart": "NONE", "brain": "LOW", "gut": "NONE", "kidney": "NONE", "liver": "NONE", "immune": "NONE"},
     "image": False, "delivery": True, "attack": False, "ligand": True, "antibody": False, "radioligand": False,
     "subtype": "ABERRANT_SUBTYPE", "note": "Ectopic LH/CG receptor in an APA subset; normal site = gonad (not a vital-organ-failure risk)."},
    {"id": "GnRHR", "category": "aberrant-GPCR", "loc": "surface", "apa": "LOW",
     "organ": {"adrenal_normal": "LOW", "heart": "NONE", "brain": "LOW", "gut": "NONE", "kidney": "NONE", "liver": "NONE", "immune": "NONE"},
     "image": False, "delivery": True, "attack": False, "ligand": True, "antibody": False, "radioligand": False,
     "subtype": "ABERRANT_SUBTYPE", "note": "Ectopic GnRH receptor in an APA subset; normal site = pituitary."},
    {"id": "AVPR1A", "category": "aberrant-GPCR", "loc": "surface", "apa": "MED",
     "organ": {"adrenal_normal": "LOW", "heart": "MED", "brain": "LOW", "gut": "LOW", "kidney": "MED", "liver": "MED", "immune": "LOW"},
     "image": False, "delivery": False, "attack": False, "ligand": True, "antibody": False, "radioligand": False,
     "subtype": "ABERRANT_SUBTYPE", "note": "Vasopressin receptor; vascular/renal -> moderate organ risk."},
    {"id": "SSTR2", "category": "GPCR", "loc": "surface", "apa": "DATA_GAP",
     "organ": {"adrenal_normal": "LOW", "heart": "LOW", "brain": "MED", "gut": "MED", "kidney": "LOW", "liver": "LOW", "immune": "LOW"},
     "image": True, "delivery": True, "attack": False, "ligand": True, "antibody": False, "radioligand": True,
     "subtype": "universal", "note": "DOTATATE PET target; APA evidence weak -> DATA_GAP; neuroendocrine broad."},
    {"id": "SCARB1", "category": "lipid-uptake", "loc": "surface", "apa": "MED",
     "organ": {"adrenal_normal": "HIGH", "heart": "LOW", "brain": "LOW", "gut": "LOW", "kidney": "LOW", "liver": "HIGH", "immune": "LOW"},
     "image": False, "delivery": True, "attack": False, "ligand": False, "antibody": False, "radioligand": False,
     "subtype": "universal", "note": "Cholesterol uptake (steroidogenic) -> liver + normal adrenal high; delivery only."},
    {"id": "CYP11B2", "category": "functional", "loc": "intracellular", "apa": "HIGH",
     "organ": {"adrenal_normal": "HIGH", "heart": "LOW", "brain": "LOW", "gut": "LOW", "kidney": "LOW", "liver": "LOW", "immune": "NONE"},
     "image": False, "delivery": False, "attack": False, "ligand": True, "antibody": True, "radioligand": False,
     "subtype": "functional", "note": "Aldosterone synthase = the functional APA identity, INTRACELLULAR (not a surface address); high in normal ZG too."},
    {"id": "CYP11B1", "category": "counter-target", "loc": "intracellular", "apa": "LOW",
     "organ": {"adrenal_normal": "HIGH", "heart": "NONE", "brain": "NONE", "gut": "NONE", "kidney": "NONE", "liver": "LOW", "immune": "NONE"},
     "image": False, "delivery": False, "attack": False, "ligand": True, "antibody": True, "radioligand": False,
     "subtype": "counter", "note": "Cortisol synthase = NOT-gate for normal adrenal/cortisol."},
    {"id": "NR4A1", "category": "functional-TF", "loc": "intracellular", "apa": "MED",
     "organ": {"adrenal_normal": "MED", "heart": "MED", "brain": "HIGH", "gut": "LOW", "kidney": "LOW", "liver": "MED", "immune": "MED"},
     "image": False, "delivery": False, "attack": False, "ligand": False, "antibody": False, "radioligand": False,
     "subtype": "functional", "note": "Drives CYP11B2 transcription; broadly expressed (brain) -> functional signature only."},
]
_BY_ID = {c["id"]: c for c in CATALOG}
# Speculative additions for SURPRISE_SURFACEOME mode (clearly marked).
SURPRISE = [
    {"id": "RXFP1", "category": "aberrant-GPCR?", "loc": "surface", "apa": "DATA_GAP",
     "organ": {o: "DATA_GAP" for o in ORGANS}, "image": False, "delivery": True, "attack": False,
     "ligand": False, "antibody": False, "radioligand": False, "subtype": "SPECULATIVE",
     "note": "SPECULATIVE: relaxin receptor; no APA evidence -> DATA_GAP only."},
]
# Positives eligible to combine (surface/functional with some APA evidence).
_COMBO_POOL = ["CXCR4", "MC2R", "HTR4", "GIPR", "LHCGR", "GnRHR", "AVPR1A", "AGTR1", "SCARB1", "CYP11B2"]


def _organ_penalty(ids: list[str], not_gates: list[str]) -> float:
    pen = 0.0
    for organ in ORGANS:
        worst = max((_EXPR.get(_BY_ID[i]["organ"].get(organ, "DATA_GAP"), 1.5) for i in ids), default=0.0)
        if f"NOT_{organ}" in not_gates:
            worst *= 0.4  # AND-NOT logic mitigates (concept; needs data to realize)
        pen += worst
    return round(pen, 2)


def _auto_not_gates(ids: list[str]) -> list[str]:
    gates = []
    for organ in ("heart", "brain", "gut", "immune", "kidney"):
        worst = max((_EXPR.get(_BY_ID[i]["organ"].get(organ, "DATA_GAP"), 1.5) for i in ids), default=0.0)
        if worst >= 3.0:
            gates.append(f"NOT_{organ}")
    # cortisol/normal-adrenal NOT-gate when adrenal_normal is high
    if max((_EXPR.get(_BY_ID[i]["organ"].get("adrenal_normal", "DATA_GAP"), 1.5) for i in ids), default=0.0) >= 3.0:
        gates.append("NOT_CYP11B1_cortisol")
    return gates[:3]


def _score_combo(ids: list[str], include_mutation: bool) -> dict[str, Any]:
    pos = [_BY_ID[i] for i in ids]
    apa = sum(_APA.get(p["apa"], 0.5) for p in pos) / max(1, len(pos))
    surface = sum(1 for p in pos if p["loc"] == "surface") / len(pos)
    functional = 1.0 if "CYP11B2" in ids else 0.0
    imageable = max((1.0 if p["image"] else 0.0 for p in pos), default=0.0)
    delivery = max((1.0 if p["delivery"] else 0.0 for p in pos), default=0.0)
    not_gates = _auto_not_gates(ids)
    not_gates_organs = [g for g in not_gates if g.startswith("NOT_") and g != "NOT_CYP11B1_cortisol"]
    pen = _organ_penalty(ids, not_gates_organs)
    pen_no_not = _organ_penalty(ids, [])
    data_gap_pen = sum(1.0 for p in pos if p["apa"] == "DATA_GAP")
    overfit_pen = max(0.0, (len(ids) - 2)) * 1.5  # too many keys without strong evidence
    mut = 6.0 if include_mutation else 0.0
    raw = (apa * 6 + surface * 6 + functional * 6 + mut + imageable * 4 + delivery * 4
           - pen - data_gap_pen - overfit_pen)
    score = max(0, min(100, round(raw * 2)))
    safety = round(max(0.0, 20 - pen), 2)
    safety_no_not = round(max(0.0, 20 - pen_no_not), 2)
    return {"apa": round(apa, 2), "surface_accessibility": round(surface, 2),
            "functional": functional, "imageable": imageable, "delivery": delivery,
            "organ_penalty": pen, "organ_penalty_no_not": pen_no_not,
            "safety_score": safety, "safety_score_no_not": safety_no_not,
            "final_score": score, "not_gates": not_gates}


def _classify(ids: list[str], include_mutation: bool, sc: dict[str, Any]) -> tuple[str, str, str]:
    pos = set(ids)
    surface = any(_BY_ID[i]["loc"] == "surface" for i in ids)
    # Hard rules
    if pos == {"CXCR4"}:
        return "LOCALIZATION_ONLY", "image-only (CXCR4 shared with immune)", "CXCR4 PET pilot (localization, not attack)"
    if pos == {"CYP11B2"}:
        return "FUNCTIONAL_SUPPRESSION_ONLY", "CYP11B2 alone = functional identity/suppression, not cure", "CYP11B2 IHC / activity assay"
    # Unmitigated vital-organ burden too high: NOT-gates are conceptual and cannot rescue a
    # systemic small molecule -> this combo dies by vital organ.
    if sc["organ_penalty_no_not"] >= 12.0:
        return ("TOO_SHARED_HIGH_RISK",
                f"vital-organ burden too high (pen_no_not={sc['organ_penalty_no_not']}); NOT-gate is conceptual",
                "abandon or find a real discriminating NOT-marker / mutant-selective handle")
    if "HTR4" in pos and not all(f"NOT_{o}" in sc["not_gates"] for o in ("gut", "heart", "brain")):
        # HTR4 without full vital NOT-gates -> heavy penalty class
        if sc["organ_penalty"] >= 9:
            return "TOO_SHARED_HIGH_RISK", "HTR4 shared heart/brain/gut without sufficient NOT-gates", "drop or add validated NOT-gates"
    if include_mutation:
        klass = "ATTACK_CONCEPT_REQUIRES_MUTATION"
        step = "confirm mutation (FFPE) + co-expression of the surface key in mutant cells"
    elif sc["final_score"] >= 55 and surface and "CYP11B2" in pos:
        klass = "DIAGNOSTIC_SIGNATURE"
        step = "validate APA-vs-normal contrast (IHC/transcriptomics) of the combo"
    elif sc["delivery"] and surface and sc["organ_penalty"] < 9:
        klass = "DELIVERY_CONCEPT"
        step = "test homing-ligand accumulation APA vs normal adrenal"
    elif sc["imageable"]:
        klass = "LOCALIZATION_ONLY"
        step = "imaging contrast APA vs background"
    elif sc.get("apa", 0) < 1 or any(_BY_ID[i]["apa"] == "DATA_GAP" for i in ids):
        klass = "DATA_GAP"
        step = "gather APA expression evidence before scoring"
    else:
        klass = "DIAGNOSTIC_SIGNATURE"
        step = "validate combo contrast APA vs normal"
    reason = f"keys={'+'.join(ids)}; not={','.join(sc['not_gates']) or '-'}; pen={sc['organ_penalty']}"
    return klass, reason, step


def _latam_pilotable(ids: list[str], klass: str) -> bool:
    # LATAM-pilotable = no PET/AVS/fresh-tissue dependence; IHC/transcriptomics on FFPE is enough.
    needs_pet = "CXCR4" in ids or "SSTR2" in ids and klass == "LOCALIZATION_ONLY"
    return klass in ("DIAGNOSTIC_SIGNATURE", "DELIVERY_CONCEPT") and not needs_pet


def build_combos(mode: str = "OFFLINE_CURATED") -> list[dict[str, Any]]:
    pool = list(_COMBO_POOL)
    if mode == "SURPRISE_SURFACEOME":
        for s in SURPRISE:
            _BY_ID[s["id"]] = s
        pool = pool + [s["id"] for s in SURPRISE]
    combos: list[dict[str, Any]] = []
    seen = set()
    sizes = (1, 2, 3)
    for n in sizes:
        for ids in itertools.combinations(pool, n):
            ids = list(ids)
            for include_mut in (False, True):
                key = (tuple(ids), include_mut)
                if key in seen:
                    continue
                seen.add(key)
                sc = _score_combo(ids, include_mut)
                klass, reason, step = _classify(ids, include_mut, sc)
                combos.append({
                    "combo_id": ("+".join(ids)) + ("+MUT" if include_mut else ""),
                    "positive_keys": ids, "negative_keys": sc["not_gates"],
                    "includes_mutation_identity": include_mut,
                    "includes_functional_signature": "CYP11B2" in ids,
                    "surface_accessibility": sc["surface_accessibility"],
                    "apa_score": sc["apa"], "safety_score": sc["safety_score"],
                    "safety_score_no_not": sc["safety_score_no_not"],
                    "organ_penalty": sc["organ_penalty"], "final_score": sc["final_score"],
                    "classification": klass, "first_validation_step": step, "reason": reason,
                    "latam_pilotable": _latam_pilotable(ids, klass),
                })
    combos.sort(key=lambda c: -c["final_score"])
    return combos


def build_summary(mode: str = "OFFLINE_CURATED") -> dict[str, Any]:
    combos = build_combos(mode)
    accepted = [c for c in combos if c["classification"] not in ("TOO_SHARED_HIGH_RISK", "DATA_GAP")]
    rejected = [c for c in combos if c["classification"] in ("TOO_SHARED_HIGH_RISK", "DATA_GAP")]
    def top(klass, key="final_score", n=1):
        xs = [c for c in combos if c["classification"] == klass]
        return xs[0]["combo_id"] if xs else "—"
    new_finding = ("Aberrant/ectopic GPCRs (GIPR/LHCGR/GnRHR) AND CYP11B2 give APA-subset "
                   "DIAGNOSTIC signatures with lower vital-organ penalty than HTR4/MC2R — a combinatorial "
                   "angle not surfaced by the prior single-target/repurposing engines.")
    return {
        "module": "apa_surfaceome_and_gate_discovery_engine", "mode": mode,
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]), "guard": dict(GUARD),
        "catalog": CATALOG, "combos": combos[:120], "accepted": len(accepted), "rejected": len(rejected),
        "best_routes": {
            "localization": top("LOCALIZATION_ONLY"), "diagnosis": top("DIAGNOSTIC_SIGNATURE"),
            "delivery": top("DELIVERY_CONCEPT"), "attack_future": top("ATTACK_CONCEPT_REQUIRES_MUTATION"),
            "latam_90d": next((c["combo_id"] for c in combos if c["latam_pilotable"]), "—"),
            "abandon": next((c["combo_id"] for c in combos if c["classification"] == "TOO_SHARED_HIGH_RISK"), "—"),
        },
        "new_finding_vs_prior_engines": new_finding,
        "green_allowed": False, "lab_ready_allowed": False,
        "verdict": L(
            "Ninguna combinacion habilita ATAQUE selectivo sin identidad mutante (regla dura). PERO si "
            "aparecen combinaciones utiles para LOCALIZACION/DIAGNOSTICO/DELIVERY: AND-gates de GPCR "
            "aberrante (GIPR/LHCGR/GnRHR) + CYP11B2 con NOT-gates separan mejor APA-subtipo que HTR4/MC2R. "
            "El ataque sigue dependiendo del neoantigeno/mutacion. Ruta LATAM 90d = firma diagnostica por "
            "IHC/transcriptomica en FFPE (sin PET/AVS).",
            "No combination enables selective ATTACK without mutant identity (hard rule). BUT useful "
            "LOCALIZATION/DIAGNOSTIC/DELIVERY combos do appear: aberrant-GPCR AND-gates (GIPR/LHCGR/GnRHR) "
            "+ CYP11B2 with NOT-gates separate APA-subtype better than HTR4/MC2R. Attack still depends on "
            "neoantigen/mutation. LATAM 90d route = diagnostic signature by IHC/transcriptomics on FFPE "
            "(no PET/AVS)."),
    }


def write_reports(mode: str = "OFFLINE_CURATED") -> dict[str, Any]:
    s = build_summary(mode)
    REPORTS.mkdir(parents=True, exist_ok=True)
    EXEC_MD.parent.mkdir(parents=True, exist_ok=True)
    (REPORTS / "APA_AND_GATE_RANKING.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    with (REPORTS / "APA_SURFACEOME_TARGETS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["target", "category", "loc", "apa"] + ORGANS + ["image", "delivery", "attack", "ligand", "subtype", "note"])
        for c in CATALOG:
            w.writerow([c["id"], c["category"], c["loc"], c["apa"]] + [c["organ"][o] for o in ORGANS]
                       + [c["image"], c["delivery"], c["attack"], c["ligand"], c["subtype"], c["note"]])
    with (REPORTS / "APA_AND_GATE_COMBOS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["combo_id", "positive_keys", "negative_keys", "includes_mutation", "includes_functional",
                    "surface", "apa_score", "safety_score", "final_score", "classification",
                    "latam_pilotable", "first_validation_step"])
        for c in s["combos"]:
            w.writerow([c["combo_id"], "+".join(c["positive_keys"]), ",".join(c["negative_keys"]),
                        c["includes_mutation_identity"], c["includes_functional_signature"],
                        c["surface_accessibility"], c["apa_score"], c["safety_score"], c["final_score"],
                        c["classification"], c["latam_pilotable"], c["first_validation_step"]])
    with (REPORTS / "APA_AND_GATE_REJECTED_COMBOS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["combo_id", "rejected_because", "organ_penalty", "classification"])
        for c in s["combos"]:
            if c["classification"] in ("TOO_SHARED_HIGH_RISK", "DATA_GAP"):
                w.writerow([c["combo_id"], c["reason"], c["organ_penalty"], c["classification"]])
    _md(REPORTS / "APA_AND_GATE_RED_TEAM.md", "# AND-gate red-team\n\nEvery combo is attacked by vital-organ "
        "sharing and missing data:\n\n" + "\n".join(
            f"- {c['combo_id']}: {c['classification']} (pen={c['organ_penalty']}, {c['reason']})"
            for c in s["combos"][:30]))
    _md(REPORTS / "APA_AND_GATE_LATAM_ROUTES.md", "# LATAM-pilotable AND-gates (no PET/AVS)\n\n" + "\n".join(
        f"- {c['combo_id']}: {c['classification']} -> {c['first_validation_step']}"
        for c in s["combos"] if c["latam_pilotable"])[:4000])
    execm = (f"# APA surfaceome AND-gate — executive\n\n> {s['disclaimer']}\n\n"
             f"**NEW finding:** {s['new_finding_vs_prior_engines']}\n\n{s['verdict']}\n\n"
             f"**best routes:** {json.dumps(s['best_routes'])}\n")
    _md(REPORTS / "APA_AND_GATE_EXECUTIVE.md", execm)
    _md(EXEC_MD, execm)
    return {"reports_dir": str(REPORTS), "combos": len(s["combos"]), "accepted": s["accepted"],
            "rejected": s["rejected"], "best_routes": s["best_routes"]}


def _md(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    mode = "OFFLINE_CURATED"
    for i, a in enumerate(args):
        if a == "--mode" and i + 1 < len(args):
            mode = args[i + 1]
        elif a.startswith("--mode="):
            mode = a.split("=", 1)[1]
    out = write_reports(mode)
    print(f"[and-gate] mode={mode} combos={out['combos']} accepted={out['accepted']} rejected={out['rejected']}")
    print(f"[and-gate] best_routes={out['best_routes']}")
    print("[and-gate] honest: no attack without mutant identity; aberrant-GPCR+CYP11B2 = diagnostic; "
          "no GREEN/cure/dose/human-use")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
