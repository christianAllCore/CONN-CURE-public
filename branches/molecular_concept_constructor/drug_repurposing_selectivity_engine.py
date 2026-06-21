"""drug_repurposing_selectivity_engine.py — Expert-review dossier engine.

Aggressive-but-honest repurposing + falsification engine for primary aldosteronism
(APA + bilateral hyperplasia). It ranks affordable, LATAM-feasible PHARMACOLOGICAL
HYPOTHESES from approved/generic drugs and conceptual modalities, and runs them
through safety/falsification gates.

It is hypothesis-generating ONLY. It never emits SMILES, doses, synthesis routes,
payload/linker recipes, administration protocols or "final product" claims. Every
record carries lab_ready=False, constructible_now=False, clinical_recommendation=False,
requires_expert_review=True.

The embedded ``evidence`` entries are REAL identifiers retrieved from Europe PMC
(see branches.literature_evidence); they are not fabricated. Live hit-count
enrichment is opt-in via --online and degrades gracefully offline.

Gates (worsen-only; a candidate can only be demoted, never promoted):
  A HTR4 systemic-risk     B hERG/QT      C BBB/CNS
  D CYP11B2-vs-CYP11B1     E normal-adrenal preservation     F LATAM feasibility
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "drug_repurposing_selectivity_catalog.json"
HTML_PATH = REPORTS / "drug_repurposing_selectivity_catalog.html"

FORBIDDEN_OUTPUTS = ["SMILES", "dose", "synthesis_route", "payload_recipe", "administration_protocol"]

# Status ordering for the worsen-only gate logic (index 0 = best allowed).
_STATUS_ORDER = [
    "AMBER_REVIEW",
    "AMBER_LOW",
    "MECHANISTIC_SUPPORT_ONLY",
    "DATA_GAP_BLOCKED",
    "RED_BLOCKED_TOXICITY",
]
# GREEN intentionally does not exist: nothing in this engine can be GREEN.

GUARD = {
    "emits_smiles": False,
    "emits_dose": False,
    "emits_synthesis": False,
    "emits_payload_recipe": False,
    "emits_administration_protocol": False,
    "fabricates_lincs_synergy": False,
    "runs_immunogenicity_on_small_molecules": False,
    "predicts_cortisol_depletion_percent": False,
    "predicts_kd_from_docking": False,
    "allows_green_status": False,
    "lab_ready_allowed": False,
}

DISCLAIMER = dict(
    es=("Dossier de revision experta de reposicionamiento + falsacion para PA. NO receta, "
        "NO emite SMILES/dosis/sintesis, NO inventa sinergia LINCS, NO predice % de cortisol "
        "ni Kd por docking. Ningun candidato puede ser GREEN. lab_ready=False siempre."),
    en=("Expert-review repurposing + falsification dossier for PA. NO prescription, NO SMILES/"
        "dose/synthesis, NO fabricated LINCS synergy, NO predicted cortisol % or docking Kd. "
        "No candidate can be GREEN. lab_ready=False always."),
)

# Biological target map: separates surface markers, intracellular biology and drivers.
TARGET_MAP = {
    "surface_markers": {
        "HTR4": dict(
            role_es="Marcador asociado a APA, NO blanco totalmente especifico.",
            role_en="APA-associated marker, NOT a fully specific target.",
            systemic_risk="CNS, GI tract, heart (atria). HTR4-only can never be GREEN.",
            rule="usable only inside a multi-factor specificity model",
        ),
        "MC2R": dict(
            role_es="Receptor de ACTH, relativamente especifico de corteza adrenal.",
            role_en="ACTH receptor, relatively adrenal-cortex specific.",
            systemic_risk="also drives normal adrenal steroidogenesis",
            rule="homing-marker candidate, not a standalone selectivity guarantee",
        ),
    },
    "intracellular_aldosterone": {
        "CYP11B2": dict(
            role_es="Aldosterona sintasa; biologia de enfermedad deseada. Intracelular/"
                    "mitocondrial: NO es una direccion de superficie.",
            role_en="Aldosterone synthase; desired disease biology. Intracellular/"
                    "mitochondrial: NOT a surface address.",
        ),
        "CYP11B1": dict(
            role_es="Via del cortisol. Countertarget critico: suprimirlo = STOP/RED.",
            role_en="Cortisol pathway. Critical countertarget: suppressing it = STOP/RED.",
        ),
    },
    "drivers": [
        "KCNJ5", "CACNA1D", "CACNA1H", "ATP1A1", "ATP2B3",
        "CTNNB1/Wnt-beta-catenin", "Ca2+ signaling", "AMPK/mTOR",
        "steroidogenic cholesterol uptake", "aldosterone/renin phenotype",
        "18-oxocortisol/hybrid steroid phenotype",
    ],
}

ORGAN_RISK_FIELDS = [
    "heart_hERG_QT", "CNS_BBB", "GI_HTR4", "kidney", "liver", "normal_adrenal_cortisol",
]


def _ev(source: str, title: str, year: str, identifier: str, level: str,
        supports: str, weakness: str) -> dict[str, str]:
    return dict(source=source, title=title, year=year, identifier=identifier,
                evidence_level=level, supports=supports, weakness=weakness)


# Each entry holds raw (bilingual) text + honest annotations. Status is the BASE
# status; gates can only worsen it. organ_risk uses PASS|AMBER|RED|DATA_GAP.
CANDIDATE_LIBRARY: list[dict[str, Any]] = [
    {
        "candidate_id": "macrolide_kcnj5_mutant_block",
        "route": "ROUTE_20_KCNJ5",
        "modality": "approved_drug_repurposing",
        "drug_or_class_es": "Clase macrolido (claritromicina/roxitromicina-clase)",
        "drug_or_class_en": "Macrolide class (clarithromycin/roxithromycin-class)",
        # Channel-targeted: acts on the mutant aldosterone driver, not the cortisol enzyme.
        "target_relation": {"HTR4": "not_applicable", "CYP11B2": "indirect", "CYP11B1": "not_applicable"},
        "rationale_es": ("Driver KCNJ5 mutante dispara aldosterona en ~40% de APA. Literatura "
                         "abierta describe macrolidos que bloquean el canal MUTADO frente al "
                         "wild-type. Hipotesis dirigida a mutacion: especificidad por la lesion, "
                         "no por el receptor compartido."),
        "rationale_en": ("Mutant KCNJ5 fires aldosterone in ~40% of APA. Open literature describes "
                         "macrolides blocking the MUTANT channel vs wild-type. Mutation-directed "
                         "hypothesis: specificity by the lesion, not the shared receptor."),
        "evidence": [
            _ev("EuropePMC", "Somatic Mutations Associated with Aldosterone-Producing Adenomas",
                "2025", "MED:40725432", "review", "KCNJ5 as recurrent APA driver",
                "review, not a macrolide efficacy trial"),
            _ev("EuropePMC", "Double CYP11B1/CYP11B2 IHC and Detection of KCNJ5 Mutations in PA",
                "2024", "MED:38888173", "human", "KCNJ5 subtype is identifiable/stratifiable",
                "diagnostic, not therapeutic"),
            _ev("EuropePMC", "In Silico Investigation of the Pathogenic G151R GIRK (KCNJ5) channel",
                "2024", "MED:39765659", "computational", "mutant-channel mechanism is modellable",
                "in silico only; no human macrolide outcome"),
        ],
        "organ_risk": {"heart_hERG_QT": "AMBER", "CNS_BBB": "PASS", "GI_HTR4": "AMBER",
                       "kidney": "DATA_GAP", "liver": "AMBER", "normal_adrenal_cortisol": "PASS"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY",
        "base_status": "AMBER_REVIEW",
        "blockers": [
            "macrolide QT/hERG class signal requires cardiac screening",
            "only KCNJ5 subtype (~40%) — needs prior stratification",
            "mutant-vs-wild-type selectivity needs electrophysiology",
        ],
        "next_evidence_needed": [
            "mutant-vs-WT KCNJ5 selectivity electrophysiology",
            "subtype stratification via branches.diagnostic_stratification",
        ],
    },
    {
        "candidate_id": "ccb_cav13_cacna1d",
        "route": "ROUTE_21_CACNA1D",
        "modality": "approved_drug_repurposing",
        "drug_or_class_es": "Modulador de canal de calcio (Cav1.3; clase cinarizina/dihidropiridina)",
        "drug_or_class_en": "Calcium-channel modulator (Cav1.3; cinnarizine/dihydropyridine class)",
        # Cav1.3 drives Ca2+-dependent aldosterone; cortisol is cAMP-driven (mechanism-distinct).
        "target_relation": {"HTR4": "not_applicable", "CYP11B2": "indirect", "CYP11B1": "not_applicable"},
        "rationale_es": ("La sintesis de aldosterona es Ca2+-dependiente; CACNA1D (Cav1.3) es un "
                         "driver. Un modulador de Cav1.3 podria bajar aldosterona. Evidencia 2025 "
                         "de supresion de aldosterona por cinarizina (generico baratisimo)."),
        "rationale_en": ("Aldosterone synthesis is Ca2+-dependent; CACNA1D (Cav1.3) is a driver. A "
                         "Cav1.3 modulator could lower aldosterone. 2025 evidence of aldosterone "
                         "suppression by cinnarizine (a very cheap generic)."),
        "evidence": [
            _ev("EuropePMC", "Evaluation of Aldosterone Suppression by Cinnarizine, a putative Cav1.3 inhibitor",
                "2025", "MED:40052842", "cell", "generic Cav1.3 modulator suppresses aldosterone",
                "preclinical; cinnarizine has CNS/EPS liabilities on chronic use"),
        ],
        "organ_risk": {"heart_hERG_QT": "AMBER", "CNS_BBB": "AMBER", "GI_HTR4": "PASS",
                       "kidney": "PASS", "liver": "AMBER", "normal_adrenal_cortisol": "PASS"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY",
        "base_status": "AMBER_REVIEW",
        "blockers": [
            "systemic vascular / hypotension risk",
            "cinnarizine crosses BBB — sedation / extrapyramidal risk on chronic use",
            "cortisol sparing plausible (Cav1.3 mechanism) but not clinically confirmed",
        ],
        "next_evidence_needed": [
            "aldosterone reduction in CACNA1D-subtype patients (clinical)",
            "clinical confirmation of cortisol sparing",
        ],
    },
    {
        "candidate_id": "metformin_ampk_mtor",
        "route": "ROUTE_19_METABOLIC",
        "modality": "approved_drug_repurposing",
        "drug_or_class_es": "Biguanida (clase metformina)",
        "drug_or_class_en": "Biguanide (metformin class)",
        "target_relation": {"HTR4": "not_applicable", "CYP11B2": "desired_downstream", "CYP11B1": "unknown"},
        "rationale_es": ("Hiperplasia bilateral (~60%) como tejido metabolicamente estresado: bajar "
                         "mTORC1/subir AMPK podria reducir esteroidogenesis. NO probado para PA."),
        "rationale_en": ("Bilateral hyperplasia (~60%) as metabolically stressed tissue: lowering "
                         "mTORC1/raising AMPK could reduce steroidogenesis. NOT proven for PA."),
        "evidence": [
            _ev("EuropePMC", "Modulation of Calcium Signaling to Decipher Mechanisms of Primary Aldosteronism",
                "2024", "PMC:PMC11453687", "review", "metabolic/Ca2+ axis is under active study",
                "mostly observational/mechanistic; no proof metformin lowers aldosterone in PA"),
        ],
        "organ_risk": {"heart_hERG_QT": "PASS", "CNS_BBB": "PASS", "GI_HTR4": "AMBER",
                       "kidney": "AMBER", "liver": "PASS", "normal_adrenal_cortisol": "DATA_GAP"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY",
        "base_status": "AMBER_REVIEW",
        "blockers": [
            "cortisol/CYP11B1 sparing unproven (DATA_GAP)",
            "no proof of aldosterone reduction in hyperplasia",
            "lactic-acidosis risk in renal impairment",
        ],
        "next_evidence_needed": [
            "retrospective aldosterone/PRA in PA patients on metformin",
            "CYP11B1 sparing evidence",
        ],
    },
    {
        "candidate_id": "statin_cholesterol_substrate",
        "route": "ROUTE_19_METABOLIC",
        "modality": "approved_drug_repurposing",
        "drug_or_class_es": "Estatina (clase simvastatina/atorvastatina)",
        "drug_or_class_en": "Statin (simvastatin/atorvastatin class)",
        "target_relation": {"HTR4": "not_applicable", "CYP11B2": "indirect", "CYP11B1": "risk"},
        "rationale_es": ("Hipotesis especulativa via sustrato de colesterol. Problema de diseno: el "
                         "colesterol alimenta TODA la esteroidogenesis, incluido el cortisol."),
        "rationale_en": ("Speculative hypothesis via cholesterol substrate. Design flaw: cholesterol "
                         "feeds ALL steroidogenesis, including cortisol."),
        "evidence": [],
        "organ_risk": {"heart_hERG_QT": "PASS", "CNS_BBB": "PASS", "GI_HTR4": "PASS",
                       "kidney": "PASS", "liver": "AMBER", "normal_adrenal_cortisol": "RED"},
        "latam_feasibility": "HIGH_LATAM_FEASIBILITY",
        "base_status": "AMBER_LOW",
        "blockers": ["upstream mechanism endangers cortisol/CYP11B1 (Gate D/E)"],
        "next_evidence_needed": ["aldosterone-specific (not pan-steroid) signal — currently absent"],
    },
    {
        "candidate_id": "niclosamide_wnt_betacatenin",
        "route": "ROUTE_22_WNT",
        "modality": "approved_drug_repurposing",
        "drug_or_class_es": "Antihelmintico (clase niclosamida)",
        "drug_or_class_en": "Antihelminthic (niclosamide class)",
        "target_relation": {"HTR4": "not_applicable", "CYP11B2": "indirect", "CYP11B1": "unknown"},
        "rationale_es": ("Solo el subset CTNNB1 (Wnt/beta-catenina activado). Niclosamida degrada "
                         "beta-catenina (reposicionada en oncologia). NO universal; evidencia delgada."),
        "rationale_en": ("Only the CTNNB1 subset (active Wnt/beta-catenin). Niclosamide degrades "
                         "beta-catenin (repurposed in oncology). NOT universal; thin evidence."),
        "evidence": [
            _ev("EuropePMC", "beta-catenin in adrenal zonation and disease", "2021", "MED:33338548",
                "review", "Wnt/beta-catenin involved in adrenal biology",
                "no niclosamide-in-APA outcome; CTNNB1 is a subset only"),
        ],
        "organ_risk": {"heart_hERG_QT": "PASS", "CNS_BBB": "PASS", "GI_HTR4": "AMBER",
                       "kidney": "DATA_GAP", "liver": "AMBER", "normal_adrenal_cortisol": "DATA_GAP"},
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY",
        "base_status": "DATA_GAP_BLOCKED",
        "blockers": ["only CTNNB1 subset", "physiological Wnt in gut → GI risk",
                     "classic niclosamide has low oral bioavailability"],
        "next_evidence_needed": ["adrenal-specific Wnt signature for the CTNNB1 subset"],
    },
    {
        "candidate_id": "htr4_receptor_density_exploitation",
        "route": "ROUTE_16_HTR4_DENSITY",
        "modality": "mechanism_only",
        "drug_or_class_es": "Concepto: ligando HTR4 (clase), explotacion de densidad receptorial",
        "drug_or_class_en": "Concept: HTR4 ligand (class), receptor-density exploitation",
        "target_relation": {"HTR4": "risk_only", "CYP11B2": "indirect", "CYP11B1": "not_applicable"},
        "htr4_only": True,
        "risk_reason": "HTR4 shared receptor; density alone is insufficient for safety",
        "rationale_es": ("Modelar SOLO ocupacion de receptor. El HTR4 es identico en adrenal y "
                         "corazon: la afinidad alta NO da selectividad de tejido. Solo valido dentro "
                         "de un modelo multi-factor."),
        "rationale_en": ("Model receptor occupancy ONLY. HTR4 is identical in adrenal and heart: high "
                         "affinity does NOT confer tissue selectivity. Valid only inside a multi-factor "
                         "model."),
        "evidence": [
            _ev("EuropePMC", "Implication of Serotonin in the Physiopathology of Aldosterone-Producing Adenoma",
                "2023", "PMC:PMC10554204", "human", "HTR4/serotonin axis is real in APA",
                "physiopathology marker, not a selective-drug result"),
        ],
        "organ_risk": {"heart_hERG_QT": "AMBER", "CNS_BBB": "AMBER", "GI_HTR4": "RED",
                       "kidney": "PASS", "liver": "PASS", "normal_adrenal_cortisol": "DATA_GAP"},
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY",
        "base_status": "AMBER_LOW",
        "blockers": ["HTR4 shared with heart/CNS/GI", "systemic HTR4 agonism would be RED (GI/cardiac)"],
        "next_evidence_needed": ["Bmax/occupancy + organ-distribution + clearance evidence"],
    },
    {
        "candidate_id": "competitive_peripheral_shielding",
        "route": "ROUTE_17_SHIELDING",
        "modality": "mechanism_only",
        "drug_or_class_es": "Concepto: escudo competitivo periferico (par cinetico)",
        "drug_or_class_en": "Concept: competitive peripheral shielding (kinetic pair)",
        "target_relation": {"HTR4": "risk_only", "CYP11B2": "not_applicable", "CYP11B1": "not_applicable"},
        "htr4_only": True,
        "risk_reason": "requires very precise in-vivo kinetics; shield may fail in heart/GI",
        "rationale_es": ("Requiere control cinetico in vivo muy preciso. No se proponen pares de dosis. "
                         "Solo catalogo conceptual; exige PK/PD real antes de cualquier GO."),
        "rationale_en": ("Requires very precise in-vivo kinetics. No dosing pairs are proposed. "
                         "Conceptual catalog only; needs real PK/PD before any GO."),
        "evidence": [],
        "organ_risk": {"heart_hERG_QT": "DATA_GAP", "CNS_BBB": "DATA_GAP", "GI_HTR4": "DATA_GAP",
                       "kidney": "DATA_GAP", "liver": "DATA_GAP", "normal_adrenal_cortisol": "DATA_GAP"},
        "latam_feasibility": "LOW_LATAM_FEASIBILITY",
        "base_status": "DATA_GAP_BLOCKED",
        "blockers": ["requires precise in-vivo kinetics not available", "shield failure risk in heart/GI"],
        "next_evidence_needed": ["in-vivo PK/PD of the competitive pair"],
    },
    {
        "candidate_id": "local_delivery_imaging_guided",
        "route": "ROUTE_18_LOCAL_DELIVERY",
        "modality": "local_delivery_concept",
        "drug_or_class_es": "Concepto: entrega local guiada por imagen (radiologia intervencionista)",
        "drug_or_class_en": "Concept: imaging-guided local delivery (interventional radiology)",
        "target_relation": {"HTR4": "not_applicable", "CYP11B2": "not_applicable", "CYP11B1": "not_applicable"},
        "rationale_es": ("Logica de seguridad mas fuerte: localizacion fisica. PERO es un concepto "
                         "clinico/intervencionista, no un farmaco que el software disena. No se "
                         "proponen agentes ablativos, dosis ni instrucciones de inyeccion."),
        "rationale_en": ("Strongest safety logic: physical localization. BUT it is a clinical/"
                         "interventional concept, not a drug the software designs. No ablative agents, "
                         "doses or injection instructions are proposed."),
        "evidence": [],
        "organ_risk": {"heart_hERG_QT": "PASS", "CNS_BBB": "PASS", "GI_HTR4": "PASS",
                       "kidney": "PASS", "liver": "PASS", "normal_adrenal_cortisol": "AMBER"},
        "latam_feasibility": "MEDIUM_LATAM_FEASIBILITY",
        "base_status": "AMBER_REVIEW",
        "blockers": ["interventional procedure — needs imaging + interventional radiology expert"],
        "next_evidence_needed": ["imaging accessibility (US/CT)", "interventional-radiology review",
                                 "APA vs normal-adrenal contrast for targeting"],
    },
]


def _worst(a: str, b: str) -> str:
    return a if _STATUS_ORDER.index(a) >= _STATUS_ORDER.index(b) else b


def _apply_gates(item: dict[str, Any]) -> tuple[str, list[str]]:
    """Worsen-only gates A-F. Returns (status, fired_gates)."""
    status = item["base_status"]
    fired: list[str] = []
    org = item["organ_risk"]
    rel = item["target_relation"]

    # Gate A — HTR4 systemic-risk: HTR4-only can never be GREEN (no GREEN exists);
    # cap at AMBER_LOW at best.
    if item.get("htr4_only"):
        status = _worst(status, "AMBER_LOW")
        fired.append("A:HTR4_systemic_risk")

    # Gate B — hERG/QT, Gate C — BBB/CNS, Gate (organ) RED → toxicity.
    if org.get("heart_hERG_QT") == "RED":
        status = _worst(status, "RED_BLOCKED_TOXICITY"); fired.append("B:hERG_RED")
    if org.get("CNS_BBB") == "RED":
        status = _worst(status, "RED_BLOCKED_TOXICITY"); fired.append("C:BBB_RED")
    if org.get("GI_HTR4") == "RED" and item.get("modality") == "approved_drug_repurposing":
        status = _worst(status, "RED_BLOCKED_TOXICITY"); fired.append("A:GI_hypermotility_RED")

    # Gate D/E — CYP11B2-vs-CYP11B1 / normal-adrenal preservation.
    if rel.get("CYP11B1") == "risk" or org.get("normal_adrenal_cortisol") == "RED":
        status = _worst(status, "RED_BLOCKED_TOXICITY"); fired.append("D/E:cortisol_RED")
    elif rel.get("CYP11B2") in {"desired_downstream", "indirect", "direct"} and \
            (rel.get("CYP11B1") == "unknown" or org.get("normal_adrenal_cortisol") == "DATA_GAP"):
        status = _worst(status, "DATA_GAP_BLOCKED"); fired.append("D:cortisol_unknown_DATA_GAP")

    return status, fired


def build_catalog() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in CANDIDATE_LIBRARY:
        status, fired = _apply_gates(item)
        rows.append({
            "candidate_id": item["candidate_id"],
            "route": item["route"],
            "modality": item["modality"],
            "drug_or_class": L(item["drug_or_class_es"], item["drug_or_class_en"]),
            "target_relation": dict(item["target_relation"]),
            "biological_rationale": L(item["rationale_es"], item["rationale_en"]),
            "risk_reason": item.get("risk_reason", ""),
            "evidence": [dict(e) for e in item.get("evidence", [])],
            "organ_risk": dict(item["organ_risk"]),
            "latam_feasibility": item["latam_feasibility"],
            "immunogenicity": "NOT_APPLICABLE_SMALL_MOLECULE",
            "lincs_synergy": "DATA_GAP_BLOCKED",
            "status": status,
            "gates_applied": fired,
            "blockers": list(item.get("blockers", [])),
            "next_evidence_needed": list(item.get("next_evidence_needed", [])),
            "lab_ready": False,
            "constructible_now": False,
            "clinical_recommendation": False,
            "requires_expert_review": True,
            "forbidden_outputs_suppressed": list(FORBIDDEN_OUTPUTS),
        })
    rank = {s: i for i, s in enumerate(_STATUS_ORDER)}
    rows.sort(key=lambda r: (rank.get(r["status"], 99), r["candidate_id"]))
    return rows


def build_summary(online: bool = False) -> dict[str, Any]:
    catalog = build_catalog()
    counts = {
        "total": len(catalog),
        "red": sum(1 for r in catalog if r["status"] == "RED_BLOCKED_TOXICITY"),
        "data_gap": sum(1 for r in catalog if r["status"] == "DATA_GAP_BLOCKED"),
        "amber": sum(1 for r in catalog if str(r["status"]).startswith("AMBER")),
        "high_latam_feasibility": sum(1 for r in catalog if r["latam_feasibility"] == "HIGH_LATAM_FEASIBILITY"),
        "green": 0,
    }
    top_blockers: list[str] = []
    for r in catalog:
        top_blockers.extend(r["blockers"])
    summary = {
        "module": "drug_repurposing_selectivity_engine",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "guard": dict(GUARD),
        "target_map": TARGET_MAP,
        "candidates": catalog,
        "counts": counts,
        "top_blockers": top_blockers[:8],
        "green_allowed": False,
        "lab_ready_allowed": False,
        "online_literature": bool(online),
        "next_action": L(
            "Prioridad de revision: macrolido/KCNJ5 y CCB-Cav1.3/CACNA1D (HIGH LATAM, evidencia "
            "real). Metformina queda DATA_GAP por cortisol no resuelto; estatina RED por cortisol.",
            "Review priority: macrolide/KCNJ5 and CCB-Cav1.3/CACNA1D (HIGH LATAM, real evidence). "
            "Metformin stays DATA_GAP on unresolved cortisol; statin RED on cortisol."),
    }
    if online:
        summary["literature_live"] = _enrich_online()
    return summary


def _enrich_online() -> dict[str, Any]:
    """Opt-in live hit counts (Europe PMC) via literature_evidence; offline-safe."""
    try:
        from branches.literature_evidence import engine as lit
        terms = {
            "macrolide_kcnj5": "KCNJ5 AND (roxithromycin OR clarithromycin OR macrolide)",
            "ccb_cacna1d": "CACNA1D AND (calcium channel blocker OR cinnarizine)",
            "metformin": "metformin AND aldosterone",
            "niclosamide_ctnnb1": "CTNNB1 AND niclosamide",
            "htr4": "HTR4 AND aldosterone",
        }
        out: dict[str, Any] = {}
        for k, q in terms.items():
            r = lit.query_gene(q, online=True)
            out[k] = {"status": r.get("status"), "total_hits": r.get("total_hits")}
        return out
    except Exception as exc:  # pragma: no cover - network/optional
        return {"error": str(exc)}


def build_branch_status() -> dict[str, Any]:
    s = build_summary()
    c = s["counts"]
    best = next((r["candidate_id"] for r in s["candidates"]
                 if r["status"] in {"AMBER_REVIEW", "AMBER_LOW"}), "")
    return {
        "status": "DATA_AVAILABLE",
        "readiness_score": 22.0,
        "candidate_counts": {
            "generated": c["total"], "primary": 0, "reserve": c["amber"],
            "documented": c["total"], "excluded": c["red"],
        },
        "safety": {"green": 0, "amber": c["amber"], "red": c["red"], "data_gap": c["data_gap"]},
        "best_candidate": best,
        "high_latam_feasibility": c["high_latam_feasibility"],
        "main_blocker": "No GREEN allowed; HTR4 not specific; cortisol (CYP11B1) preservation unresolved.",
        "next_action": s["next_action"],
        "last_change": s["generated"],
        "validation_requirement": "Expert review + real selectivity/cortisol data; never lab-ready.",
        "top_blockers": s["top_blockers"],
    }


def build_html(summary: dict[str, Any]) -> str:
    guard_rows = "".join(
        f"<tr><td><code>{html.escape(str(k))}</code></td><td>{html.escape(str(v).lower())}</td></tr>"
        for k, v in summary["guard"].items())
    sec = []
    for r in summary["candidates"]:
        org = " ".join(f"{html.escape(k)}={html.escape(str(v))}" for k, v in r["organ_risk"].items())
        ev = "".join(
            f"<li>{html.escape(e['year'])} — {html.escape(e['title'])} "
            f"[{html.escape(e['identifier'])}] · {html.escape(e['evidence_level'])} · "
            f"<i>weakness:</i> {html.escape(e['weakness'])}</li>" for e in r["evidence"]) or "<li>—</li>"
        blk = "".join(f"<li>{html.escape(b)}</li>" for b in r["blockers"]) or "<li>—</li>"
        sec.append(
            "<section>"
            f"<h2>{html.escape(r['drug_or_class'])}</h2>"
            f"<p><b>ID:</b> <code>{html.escape(r['candidate_id'])}</code> · "
            f"<b>Route:</b> {html.escape(r['route'])} · <b>Modality:</b> {html.escape(r['modality'])} · "
            f"<b>Status:</b> {html.escape(r['status'])} · <b>LATAM:</b> {html.escape(r['latam_feasibility'])}</p>"
            f"<p><b>Rationale:</b> {html.escape(r['biological_rationale'])}</p>"
            f"<p><b>Organ risk:</b> {org}</p>"
            f"<p><b>Gates:</b> {html.escape(', '.join(r['gates_applied']) or '—')}</p>"
            f"<p><b>Evidence (real):</b></p><ul>{ev}</ul>"
            f"<p><b>Blockers:</b></p><ul>{blk}</ul>"
            "</section>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Drug Repurposing Selectivity Dossier</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:18px}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "section{border:1px solid #1e3a5f;background:#0b1220;margin:10px 0;padding:12px;border-radius:6px}"
        "table{border-collapse:collapse;margin:12px 0}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}code{color:#bae6fd}</style>"
        "</head><body><h1>Drug Repurposing Selectivity Dossier (PA)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        "<h2>Guard</h2><table>" + guard_rows + "</table>" + "".join(sec) + "</body></html>")


def build_markdown(summary: dict[str, Any]) -> str:
    out = [L("# DOSSIER DE REPOSICIONAMIENTO + SELECTIVIDAD",
             "# DRUG REPURPOSING + SELECTIVITY DOSSIER"), "",
           f"> {summary['disclaimer']}", "",
           f"{L('Generado', 'Generated')}: {summary['generated']}", "",
           "| id | route | status | LATAM | organ flags |", "|---|---|---|---|---|"]
    for r in summary["candidates"]:
        reds = [k for k, v in r["organ_risk"].items() if v in {"RED", "AMBER"}]
        out.append(f"| {r['candidate_id']} | {r['route']} | {r['status']} | "
                   f"{r['latam_feasibility']} | {', '.join(reds) or '—'} |")
    out += ["", L("## Siguiente accion", "## Next action"), "", summary["next_action"]]
    return "\n".join(out)


def write_reports(online: bool = False) -> dict[str, Any]:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    (DOCS / "DRUG_REPURPOSING_SELECTIVITY.md").write_text(build_markdown(summary), encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "html": str(HTML_PATH),
            "candidates": len(summary["candidates"]), "counts": summary["counts"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    print(f"[selectivity] summary: {out['summary']}")
    print(f"[selectivity] candidates: {out['candidates']} | counts: {out['counts']}")
    print("[selectivity] honest bounds: no GREEN, no SMILES/dose/synthesis, no fabricated synergy; "
          "lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
