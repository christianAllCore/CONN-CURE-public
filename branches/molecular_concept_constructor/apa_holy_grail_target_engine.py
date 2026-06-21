"""apa_holy_grail_target_engine.py — Hunt for an APA-mutant-specific vulnerability.

The 'holy grail': a target/strategy that hits mutant aldosterone-producing-adenoma cells
WITHOUT damaging vital organs. The inhibitors of CYP11B2 already exist (aldosterone
suppression, not cure); this engine asks the harder question honestly:

  is there (A) a target enriched in mutant APA and low in vital organs, or
            (B) a synthetic-lethal vulnerability of the mutant cell, or
            (F) an immune/neoantigen specificity from the mutation itself, or
            (B/E) a delivery/prodrug route that protects organs for a shared target?

It is hypothesis-generating only: a curated knowledge base of public facts (organ
expression, druggability, route) scored by HOLY_GRAIL_SCORE and classified A-G, with an
organ-protection matrix and an honest verdict. No cure claims, no dose, no human-use
advice, no GREEN, lab_ready=False. Online is opt-in, gentle, cached (HTTP error != 0).

Honest expectation baked into the data: every PROTEIN target is shared with some vital
organ EXCEPT the mutation-derived neoantigen (specificity comes from the MUTATION). So a
clean small-molecule holy-grail target is typically NOT_FOUND; the most APA-specific route
is the immune/neoantigen one (but it needs immunopeptidomics + T-cell, unvalidated).
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L
from branches.molecular_concept_constructor import apa_drug_hunter_v2 as v2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_holy_grail"

VITAL_ORGANS = ["heart", "brain", "kidney", "liver", "intestine", "adrenal_normal"]
GUARD = dict(v2.GUARD)
DISCLAIMER = dict(
    es=("Motor de busqueda del 'santo grial': un blanco/estrategia que ataque APA mutado sin "
        "danar organos vitales. Hipotesis curadas (expresion en organos, druggability, ruta) con "
        "HOLY_GRAIL_SCORE y matriz de proteccion. No declara cura, no da dosis, sin GREEN, "
        "lab_ready=False. Agresivo buscando, conservador concluyendo."),
    en=("'Holy grail' search engine: a target/strategy hitting mutant APA without harming vital "
        "organs. Curated hypotheses (organ expression, druggability, route) with HOLY_GRAIL_SCORE "
        "and a protection matrix. Declares no cure, gives no dose, no GREEN, lab_ready=False. "
        "Aggressive in search, conservative in conclusions."),
)

# Driver map (mechanism + downstream + direct-attack risk).
DRIVER_MAP = {
    "KCNJ5": {"mech": "GIRK4 mutant -> Na+ influx -> depolarization -> Ca2+ -> CYP11B2",
              "downstream": "calcium signaling / CYP11B2", "direct_risk": "GIRK in heart/brain (shared)"},
    "CACNA1D": {"mech": "Cav1.3 gain -> Ca2+ influx -> CYP11B2", "downstream": "calcium / CYP11B2",
                "direct_risk": "Cav1.3 in heart SAN/brain/ear (shared)"},
    "CACNA1H": {"mech": "Cav3.2 (T-type) -> Ca2+", "downstream": "calcium / CYP11B2",
                "direct_risk": "T-type in heart/CNS (shared)"},
    "ATP1A1": {"mech": "Na/K-ATPase mutant -> depolarization", "downstream": "ion stress / CYP11B2",
               "direct_risk": "essential pump everywhere"},
    "ATP2B3": {"mech": "PMCA3 mutant -> Ca2+ handling", "downstream": "calcium stress",
               "direct_risk": "essential calcium pump"},
    "CTNNB1": {"mech": "Wnt/beta-catenin activation -> growth/steroidogenesis",
               "downstream": "Wnt / proliferation", "direct_risk": "Wnt essential in many tissues"},
}

# Curated TARGET/STRATEGY hypotheses. organ = qualitative expression/function risk per organ
# (HIGH/MED/LOW/NONE). route = A..G. Public-knowledge facts; honest, not fabricated.
TARGETS: list[dict[str, Any]] = [
    {
        "id": "neoantigen_mutation_peptides", "name": "Mutation neoantigens (KCNJ5/CACNA1D/ATP1A1/CTNNB1)",
        "route": "F_IMMUNE_NEOANTIGEN_ROUTE", "modality": "immune (HLA peptide / T-cell)",
        "organ": {"heart": "NONE", "brain": "NONE", "kidney": "NONE", "liver": "NONE",
                  "intestine": "NONE", "adrenal_normal": "NONE"},
        "apa_enriched": "MUTANT_ONLY", "druggable": "immune_only", "evidence": "driver mutations documented; presentation unproven",
        "delivery_needed": False, "essential_risk": False,
        "note": "The ONLY truly APA-specific signal: the mutation exists only in tumor cells. But it "
                "is an IMMUNE route (needs MS-immunopeptidomics + T-cell), not a small-molecule cure; unvalidated.",
        "wetlab": "MS-immunopeptidomics of APA tissue (natural presentation) -> ELISpot/T-cell; proteome cross-reactivity check",
    },
    {
        "id": "cyp11b2_synthase", "name": "CYP11B2 (aldosterone synthase)",
        "route": "C_ALDOSTERONE_SUPPRESSION_TARGET", "modality": "small molecule (enzyme inhibition)",
        "organ": {"heart": "LOW", "brain": "LOW", "kidney": "LOW", "liver": "LOW",
                  "intestine": "LOW", "adrenal_normal": "HIGH"},
        "apa_enriched": "HIGH", "druggable": "YES (baxdrostat/lorundrostat exist)",
        "evidence": "strong: APA-enriched, clinical inhibitors", "delivery_needed": False, "essential_risk": False,
        "counter_target": "CYP11B1 (cortisol) 93% identical",
        "note": "Most APA-enriched druggable node, but inhibition = SUPPRESSION not cure, and CYP11B1 "
                "selectivity is the gate. Does not remove the adenoma.",
        "wetlab": "H295R/HAC15 aldosterone + CYP11B2 vs CYP11B1 selectivity assay",
    },
    {
        "id": "mc2r_acth_receptor", "name": "MC2R (ACTH receptor) as adrenal-homing address",
        "route": "E_DELIVERY_REQUIRED", "modality": "delivery/homing ligand",
        "organ": {"heart": "NONE", "brain": "LOW", "kidney": "LOW", "liver": "LOW",
                  "intestine": "NONE", "adrenal_normal": "HIGH"},
        "apa_enriched": "ADRENAL_CORTEX (not APA-specific)", "druggable": "ligand_concept",
        "evidence": "MC2R relatively adrenal-cortex specific", "delivery_needed": True, "essential_risk": False,
        "note": "Adrenal-cortex relatively specific -> homing address for delivery, but ALSO in normal "
                "adrenal (cortisol) -> risk to normal gland; not adenoma-only.",
        "wetlab": "MC2R expression APA vs normal adrenal (IHC); homing-ligand binding assay",
    },
    {
        "id": "cyp11b2_high_prodrug", "name": "CYP11B2-high / steroidogenic environment prodrug-activation",
        "route": "E_DELIVERY_REQUIRED", "modality": "prodrug / context-activation",
        "organ": {"heart": "NONE", "brain": "NONE", "kidney": "NONE", "liver": "MED",
                  "intestine": "NONE", "adrenal_normal": "MED"},
        "apa_enriched": "CONTEXTUAL", "druggable": "concept", "evidence": "concept; B2-vs-B1 unsolved",
        "delivery_needed": True, "essential_risk": False,
        "note": "Use CYP11B2-high context to activate -> but B2 vs B1 (93% identical) is the same unsolved "
                "selectivity wall. Concept only.",
        "wetlab": "non-actionable cleavage-selectivity assay B2 vs B1 (concept)",
    },
    {
        "id": "htr4_axis", "name": "HTR4 / serotonin-adrenal axis",
        "route": "E_DELIVERY_REQUIRED", "modality": "receptor antagonist",
        "organ": {"heart": "HIGH", "brain": "HIGH", "kidney": "LOW", "liver": "LOW",
                  "intestine": "HIGH", "adrenal_normal": "MED"},
        "apa_enriched": "OVEREXPRESSED (not exclusive)", "druggable": "YES",
        "evidence": "serotonin/HTR4 in APA physiopathology", "delivery_needed": True, "essential_risk": False,
        "note": "Overexpressed in APA but the SAME receptor in heart/gut/CNS -> never adenoma-only; needs "
                "delivery/peripheral-restriction.",
        "wetlab": "HTR4 APA vs heart/gut expression; aldosterone response to HTR4 antagonist in HAC15",
    },
    {
        "id": "kcnj5_mutant_channel", "name": "KCNJ5 mutant channel (mutant-selective)",
        "route": "B_DELIVERY_REQUIRED_TARGET", "modality": "small molecule (mutant-selective)",
        "organ": {"heart": "HIGH", "brain": "MED", "kidney": "LOW", "liver": "LOW",
                  "intestine": "LOW", "adrenal_normal": "LOW"},
        "apa_enriched": "MUTANT (subtype)", "druggable": "macrolide leads exist",
        "evidence": "mutant GIRK electrophysiology", "delivery_needed": True, "essential_risk": False,
        "note": "Wild-type GIRK in heart/brain -> only viable if MUTANT-selective; macrolides are leads "
                "but QT liability + selectivity unproven.",
        "wetlab": "mutant-vs-WT KCNJ5 electrophysiology selectivity; QT screen",
    },
    {
        "id": "cav13_cacna1d_channel", "name": "CACNA1D / Cav1.3 (vs cardiac Cav1.2)",
        "route": "B_DELIVERY_REQUIRED_TARGET", "modality": "small molecule (Cav1.3-selective)",
        "organ": {"heart": "HIGH", "brain": "HIGH", "kidney": "LOW", "liver": "LOW",
                  "intestine": "LOW", "adrenal_normal": "MED"},
        "apa_enriched": "MUTANT (subtype)", "druggable": "CCBs exist (non-selective)",
        "evidence": "Cav1.3 driver; cinnarizine signal", "delivery_needed": True, "essential_risk": False,
        "note": "Cav1.3 in heart SAN/brain -> Cav1.2 cardiac liability; needs Cav1.3-selectivity.",
        "wetlab": "Cav1.3 vs Cav1.2 selectivity; aldosterone in CACNA1D-mutant model",
    },
    {
        "id": "atp1a1_pump", "name": "ATP1A1 (Na/K-ATPase)",
        "route": "E_HIGH_RISK_ESSENTIAL_TARGET", "modality": "small molecule",
        "organ": {"heart": "HIGH", "brain": "HIGH", "kidney": "HIGH", "liver": "HIGH",
                  "intestine": "HIGH", "adrenal_normal": "HIGH"},
        "apa_enriched": "MUTANT (subtype)", "druggable": "cardiac glycosides (toxic)",
        "evidence": "essential pump", "delivery_needed": True, "essential_risk": True,
        "note": "Essential pump everywhere -> attacking it is broadly toxic unless strict mutant "
                "selectivity or adrenal delivery. High-risk.",
        "wetlab": "only as mutant-selectivity concept; not advanceable without it",
    },
    {
        "id": "atp2b3_pump", "name": "ATP2B3 (PMCA3 calcium pump)",
        "route": "E_HIGH_RISK_ESSENTIAL_TARGET", "modality": "small molecule",
        "organ": {"heart": "MED", "brain": "HIGH", "kidney": "MED", "liver": "MED",
                  "intestine": "MED", "adrenal_normal": "HIGH"},
        "apa_enriched": "MUTANT (subtype)", "druggable": "poor", "evidence": "essential calcium pump",
        "delivery_needed": True, "essential_risk": True,
        "note": "Essential calcium pump -> high-risk; needs very strong mutant selectivity.",
        "wetlab": "mutant-selectivity concept only",
    },
    {
        "id": "synthetic_lethality_ca_overload", "name": "Synthetic lethality: mutant Ca2+/ion overload",
        "route": "G_INSUFFICIENT_EVIDENCE", "modality": "hypothesis (dependency)",
        "organ": {"heart": "DATA_GAP", "brain": "DATA_GAP", "kidney": "DATA_GAP", "liver": "DATA_GAP",
                  "intestine": "DATA_GAP", "adrenal_normal": "DATA_GAP"},
        "apa_enriched": "MUTANT_DEPENDENCY (hypothesis)", "druggable": "depends on node",
        "evidence": "hypothesis: chronic Ca2+/Na+ load -> mito/ER stress -> apoptosis vulnerability",
        "delivery_needed": False, "essential_risk": False,
        "note": "Plausible mutant-cell dependency (Ca2+ overload -> stress) but UNPROVEN; would give "
                "selectivity if the normal cell lacks the dependency.",
        "wetlab": "CRISPR/drug screen in mutant vs WT adrenal cells for selective lethality",
    },
    {
        "id": "ctnnb1_wnt_dependency", "name": "CTNNB1/Wnt dependency (subset)",
        "route": "G_INSUFFICIENT_EVIDENCE", "modality": "hypothesis (dependency)",
        "organ": {"heart": "LOW", "brain": "MED", "kidney": "MED", "liver": "HIGH",
                  "intestine": "HIGH", "adrenal_normal": "MED"},
        "apa_enriched": "CTNNB1 subset", "druggable": "Wnt modulators (niclosamide)",
        "evidence": "Wnt in adrenal growth; CTNNB1 subset", "delivery_needed": True, "essential_risk": False,
        "note": "Wnt is essential in gut/liver -> systemic risk; only the CTNNB1 subset; needs adrenal "
                "selectivity.",
        "wetlab": "Wnt-dependency in CTNNB1-mutant adrenal cells vs normal",
    },
    {
        "id": "nr4a_steroidogenic_node", "name": "NR4A1/NR4A2 (NURR1) steroidogenic transcription node",
        "route": "G_INSUFFICIENT_EVIDENCE", "modality": "downstream node hypothesis",
        "organ": {"heart": "MED", "brain": "HIGH", "kidney": "LOW", "liver": "MED",
                  "intestine": "LOW", "adrenal_normal": "MED"},
        "apa_enriched": "downstream (drives CYP11B2)", "druggable": "poorly druggable TF",
        "evidence": "NR4A drive CYP11B2 transcription", "delivery_needed": True, "essential_risk": False,
        "note": "Downstream convergence node for CYP11B2 transcription, but broadly expressed (brain) and "
                "TFs are hard to drug.",
        "wetlab": "NR4A knockdown -> CYP11B2/aldosterone in HAC15",
    },
]
_ORGAN_SCORE = {"NONE": 0, "LOW": 1, "MED": 3, "HIGH": 6, "DATA_GAP": 2}


def _organ_matrix(t: dict[str, Any]) -> dict[str, str]:
    return dict(t["organ"])


def _holy_grail_score(t: dict[str, Any]) -> dict[str, int]:
    o = t["organ"]
    sub = {
        "APA_MUTANT_ENRICHMENT": 25 if t["apa_enriched"] in ("MUTANT_ONLY", "MUTANT (subtype)", "HIGH") else
                                 (15 if "MUTANT" in t["apa_enriched"] or "subset" in t["apa_enriched"] else 5),
        "DRUGGABILITY": 15 if "YES" in t["druggable"] or "exist" in t["druggable"] or "leads" in t["druggable"] else
                        (8 if t["druggable"] not in ("poor", "poorly druggable TF", "immune_only") else 0),
        "SYNTHETIC_LETHALITY": 15 if t["route"].startswith("G") else 0,
        "EVIDENCE": 10 if t["evidence"].startswith("strong") else (5 if "documented" in t["evidence"] or "electrophysiology" in t["evidence"] else 2),
        "DELIVERY_FEASIBILITY": 5 if t["delivery_needed"] else 10,
        "WETLAB_TESTABILITY": 10 if t.get("wetlab") else 0,
    }
    vital_penalty = sum(_ORGAN_SCORE.get(o[k], 2) for k in ("heart", "brain", "kidney", "liver", "intestine"))
    adrenal_pen = _ORGAN_SCORE.get(o.get("adrenal_normal", "DATA_GAP"), 2) if t.get("essential_risk") else \
        (_ORGAN_SCORE.get(o.get("adrenal_normal", "DATA_GAP"), 2) // 2)
    missing_pen = sum(4 for k in VITAL_ORGANS if o.get(k) == "DATA_GAP")
    essential_pen = 25 if t.get("essential_risk") else 0
    total = sum(sub.values()) - vital_penalty - adrenal_pen - missing_pen - essential_pen
    sub["VITAL_ORGAN_PENALTY"] = -vital_penalty
    sub["ADRENAL_ESSENTIALITY_PENALTY"] = -adrenal_pen
    sub["ESSENTIAL_TARGET_PENALTY"] = -essential_pen
    sub["MISSING_DATA_PENALTY"] = -missing_pen
    sub["HOLY_GRAIL_SCORE"] = max(0, min(100, total))
    return sub


def _classify(t: dict[str, Any]) -> str:
    # Honest A: enriched in mutant APA + low vital organ + druggable + evidence (none qualify cleanly).
    o = t["organ"]
    low_vital = all(o.get(k) in ("NONE", "LOW") for k in ("heart", "brain", "kidney", "liver", "intestine"))
    if t["route"] == "F_IMMUNE_NEOANTIGEN_ROUTE":
        return "F_IMMUNE_NEOANTIGEN_ROUTE"
    if t.get("essential_risk"):
        return "E_HIGH_RISK_ESSENTIAL_TARGET"
    if (t["apa_enriched"] in ("MUTANT_ONLY",) and low_vital and "YES" in t["druggable"]
            and t["evidence"].startswith("strong")):
        return "A_HOLY_GRAIL_TARGET_CANDIDATE"
    if t["route"].startswith("C"):
        return "C_ALDOSTERONE_SUPPRESSION_TARGET"
    if t["route"].startswith("G"):
        return "G_INSUFFICIENT_EVIDENCE"
    return "B_DELIVERY_REQUIRED_TARGET"


def build_targets() -> list[dict[str, Any]]:
    rows = []
    for t in TARGETS:
        scores = _holy_grail_score(t)
        rows.append({
            "id": t["id"], "name": t["name"], "route": t["route"], "modality": t["modality"],
            "organ_matrix": _organ_matrix(t), "apa_enriched": t["apa_enriched"], "druggable": t["druggable"],
            "evidence": t["evidence"], "delivery_needed": t["delivery_needed"], "essential_risk": t["essential_risk"],
            "classification": _classify(t), "scores": scores, "holy_grail_score": scores["HOLY_GRAIL_SCORE"],
            "counter_target": t.get("counter_target", ""), "note": t["note"], "wetlab": t.get("wetlab", ""),
            "lab_ready": False, "constructible_now": False, "clinical_recommendation": False,
            "requires_expert_review": True,
        })
    order = {"A_HOLY_GRAIL_TARGET_CANDIDATE": 0, "F_IMMUNE_NEOANTIGEN_ROUTE": 1,
             "B_DELIVERY_REQUIRED_TARGET": 2, "C_ALDOSTERONE_SUPPRESSION_TARGET": 3,
             "G_INSUFFICIENT_EVIDENCE": 4, "E_HIGH_RISK_ESSENTIAL_TARGET": 5}
    rows.sort(key=lambda r: (order.get(r["classification"], 9), -r["holy_grail_score"], r["name"]))
    return rows


def _verdict(rows: list[dict[str, Any]]) -> tuple[str, str]:
    classes = {r["classification"] for r in rows}
    if "A_HOLY_GRAIL_TARGET_CANDIDATE" in classes:
        return "HOLY_GRAIL_TARGET_PRESENT", "small_molecule"
    if "F_IMMUNE_NEOANTIGEN_ROUTE" in classes:
        return "NO_HOLY_GRAIL_TARGET_FOUND", "immune_neoantigen"
    if "C_ALDOSTERONE_SUPPRESSION_TARGET" in classes:
        return "ONLY_ALDOSTERONE_SUPPRESSION_FOUND", "cyp11b2_suppression"
    return "NO_HOLY_GRAIL_TARGET_FOUND", "delivery_required"


def _online_query(query: str, online: bool) -> dict[str, Any]:
    if not online:
        return {"state": "NOT_QUERIED", "hits": None}
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
           + v2.urllib.parse.quote(query) + "&pageSize=1&format=json")
    res = v2._fetch(url, "pubmed", "holy_" + query[:60], online)
    hits = None
    if res.get("data"):
        hits = res["data"].get("hitCount")
    return {"state": res["state"], "hits": hits, "query": query}


def build_summary(online: bool = False, query: str | None = None) -> dict[str, Any]:
    rows = build_targets()
    verdict, best_route = _verdict(rows)
    by_class: dict[str, int] = {}
    for r in rows:
        by_class[r["classification"]] = by_class.get(r["classification"], 0) + 1
    lit = _online_query(query, online) if query else {"state": "NOT_QUERIED", "hits": None}
    run_status = "PARTIAL_TARGET_DISCOVERY"
    if online and lit.get("state") in ("RATE_LIMITED", "SOURCE_FAILED"):
        run_status = "DEGRADED_SOURCES"
    gpu_jobs = [{"target_id": r["id"], "comparison": "docking/selectivity (external)",
                 "status": "PREPARED_NOT_RUN", "safety_question": "vital-organ shared target"}
                for r in rows if r["classification"] in ("B_DELIVERY_REQUIRED_TARGET",
                                                         "C_ALDOSTERONE_SUPPRESSION_TARGET")]
    return {
        "module": "apa_holy_grail_target_engine",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD), "driver_map": DRIVER_MAP,
        "run_status": run_status, "scientific_verdict": verdict, "best_route": best_route,
        "literature_probe": lit, "targets": rows, "counts_by_class": by_class,
        "gpu_jobs_prepared": gpu_jobs,
        "audit_ledger": {"targets": len(rows), "by_class": by_class,
                         "literature_probe_state": lit.get("state")},
        "online": bool(online), "green_allowed": False, "lab_ready_allowed": False,
        "conclusion": L(
            "Veredicto honesto: NO hay blanco 'santo grial' de molecula pequena (todo blanco PROTEICO "
            "se comparte con algun organo vital). La UNICA senal verdaderamente APA-especifica es el "
            "NEOANTIGENO de la mutacion (solo existe en el tumor) -> pero es ruta INMUNE (necesita "
            "MS-immunopeptidomica + celulas T), no cura de molecula pequena, y NO validada. CYP11B2 = "
            "supresion hormonal, no cura. Los canales/bombas mutados (KCNJ5/CACNA1D/ATP1A1/ATP2B3) "
            "estan en corazon/cerebro -> requieren selectividad-mutante o delivery (no resuelto). "
            "Primer experimento: MS-immunopeptidomica de tejido APA + H295R/HAC15 aldosterona.",
            "Honest verdict: there is NO small-molecule 'holy grail' target (every PROTEIN target is "
            "shared with some vital organ). The ONLY truly APA-specific signal is the mutation "
            "NEOANTIGEN (exists only in the tumor) -> but it is an IMMUNE route (needs MS-"
            "immunopeptidomics + T-cells), not a small-molecule cure, and unvalidated. CYP11B2 = "
            "hormonal suppression, not cure. Mutant channels/pumps (KCNJ5/CACNA1D/ATP1A1/ATP2B3) are "
            "in heart/brain -> need mutant-selectivity or delivery (unsolved). First experiment: "
            "MS-immunopeptidomics of APA tissue + H295R/HAC15 aldosterone."),
    }


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_reports(online: bool = False, query: str | None = None, prepare_gpu: bool = False) -> dict[str, Any]:
    s = build_summary(online=online, query=query)
    REPORTS.mkdir(parents=True, exist_ok=True)
    _w(REPORTS / "APA_HOLY_GRAIL_TARGETS.json", json.dumps(s, indent=2, ensure_ascii=False))
    _w(REPORTS / "APA_HOLY_GRAIL_AUDIT.json", json.dumps(s["audit_ledger"], indent=2, ensure_ascii=False))
    # CSV
    cols = ["holy_grail_score", "id", "name", "classification", "route", "apa_enriched",
            "heart", "brain", "kidney", "liver", "adrenal_normal", "essential_risk"]
    with (REPORTS / "APA_HOLY_GRAIL_TARGETS.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(cols)
        for r in s["targets"]:
            o = r["organ_matrix"]
            w.writerow([r["holy_grail_score"], r["id"], r["name"], r["classification"], r["route"],
                        r["apa_enriched"], o["heart"], o["brain"], o["kidney"], o["liver"],
                        o["adrenal_normal"], r["essential_risk"]])
    # organ-protection matrix CSV
    with (REPORTS / "APA_HOLY_GRAIL_ORGAN_PROTECTION_MATRIX.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh); w.writerow(["target"] + VITAL_ORGANS + ["classification"])
        for r in s["targets"]:
            o = r["organ_matrix"]
            w.writerow([r["id"]] + [o[k] for k in VITAL_ORGANS] + [r["classification"]])
    # HTML
    rows_html = "".join(
        f"<tr><td>{r['holy_grail_score']}</td><td>{r['name']}</td><td>{r['classification']}</td>"
        f"<td>{r['apa_enriched']}</td><td>{r['organ_matrix']['heart']}</td>"
        f"<td>{r['organ_matrix']['brain']}</td><td>{r['organ_matrix']['adrenal_normal']}</td></tr>"
        for r in s["targets"])
    _w(REPORTS / "APA_HOLY_GRAIL_REPORT.html",
       "<!doctype html><meta charset='utf-8'><body style='font-family:Segoe UI;background:#07101d;color:#e2e8f0;padding:20px'>"
       f"<h1>APA Holy-Grail Target Engine</h1><p>verdict: <b>{s['scientific_verdict']}</b> | best_route: {s['best_route']}</p>"
       f"<p>{s['conclusion']}</p><table border=1 cellpadding=5 style='border-collapse:collapse'>"
       "<tr><th>score</th><th>target</th><th>class</th><th>APA</th><th>heart</th><th>brain</th><th>adrenal</th></tr>"
       + rows_html + "</table></body>")
    # Markdown route files (concise, generated)
    by = {k: [r for r in s["targets"] if r["classification"].startswith(k)] for k in
          ("A", "B", "C", "E", "F", "G")}
    _w(DOCS / "APA_HOLY_GRAIL_EXECUTIVE.md",
       f"# APA Holy-Grail — executive\n\n> {s['disclaimer']}\n\n**verdict:** {s['scientific_verdict']} "
       f"(best_route: {s['best_route']})\n\n{s['conclusion']}\n\n**counts:** {json.dumps(s['counts_by_class'])}\n")
    _w(REPORTS / "APA_HOLY_GRAIL_IMMUNE_ROUTE.md",
       "# Immune / neoantigen route\n\n" + "\n".join(f"- {r['name']}: {r['note']} (wet-lab: {r['wetlab']})"
                                                     for r in by["F"]))
    _w(REPORTS / "APA_HOLY_GRAIL_SYNTHETIC_LETHALITY.md",
       "# Synthetic lethality hypotheses\n\n" + "\n".join(f"- {r['name']}: {r['note']}" for r in by["G"]))
    _w(REPORTS / "APA_HOLY_GRAIL_DELIVERY_ROUTE.md",
       "# Delivery-required targets\n\n" + "\n".join(f"- {r['name']}: {r['note']}" for r in by["B"]))
    _w(REPORTS / "APA_HOLY_GRAIL_WETLAB_PLAN.md",
       "# Wet-lab plan (top targets)\n\n" + "\n".join(f"- {r['name']}: {r['wetlab']}"
                                                      for r in s["targets"][:5]))
    _w(REPORTS / "APA_HOLY_GRAIL_FAILED_SOURCES.md",
       f"# Failed sources\n\nliterature_probe: {s['literature_probe']}\n")
    if prepare_gpu:
        _w(REPORTS / "APA_HOLY_GRAIL_GPU_JOBS.json", json.dumps(s["gpu_jobs_prepared"], indent=2))
    return {"reports_dir": str(REPORTS), "run_status": s["run_status"],
            "scientific_verdict": s["scientific_verdict"], "best_route": s["best_route"],
            "counts_by_class": s["counts_by_class"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    mode = "offline"
    query = None
    for i, a in enumerate(args):
        if a == "--mode" and i + 1 < len(args):
            mode = args[i + 1]
        elif a.startswith("--mode="):
            mode = a.split("=", 1)[1]
        if a == "--query" and i + 1 < len(args):
            query = args[i + 1]
        elif a.startswith("--query="):
            query = a.split("=", 1)[1]
    online = mode == "online-gentle"
    out = write_reports(online=online, query=query, prepare_gpu=(mode == "prepare-gpu-jobs"))
    print(f"[holy-grail] mode={mode} run_status={out['run_status']} verdict={out['scientific_verdict']} "
          f"best_route={out['best_route']}")
    print(f"[holy-grail] counts_by_class={out['counts_by_class']} reports={out['reports_dir']}")
    print("[holy-grail] honest: no small-molecule holy grail; neoantigen=most specific (immune,unvalidated); "
          "no GREEN; lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
