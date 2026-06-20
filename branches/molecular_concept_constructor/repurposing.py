"""Concept-level drug-repurposing hypothesis catalog for primary aldosteronism.

This module catalogs GENERIC, off-patent small-molecule repurposing HYPOTHESES
for primary aldosteronism (Conn's), spanning two honest mechanism families:

- Mutation-targeted: drugs that act on the driver lesion of a PA subtype
  (e.g. macrolides on mutant KCNJ5, calcium-channel blockers on CACNA1D).
- Metabolic / mTOR: drugs that lower the energy/growth state hyperplastic
  tissue needs to over-produce aldosterone (e.g. metformin class).

It is hypothesis-generating only. Three honesty boundaries are enforced in code
because the upstream prompts (Gemini / "Mythos 5") asked for things that would
be scientifically false if implemented literally:

1. NO fabricated LINCS L1000 synergy. There is no L1000 dataset bundled in this
   repo, so any transcriptomic-synergy field is ``DATA_GAP_BLOCKED`` and never
   invented. The real evidence path is ``branches.literature_evidence`` (Europe
   PMC, free/legal).
2. NO immunogenicity screening of small molecules. netMHCpan / PRIME predict
   PEPTIDE-MHC binding; generic drugs have no amino-acid sequence, so the field
   is ``NOT_APPLICABLE_SMALL_MOLECULE``. Those tools only apply to the peptide /
   carrier-peptide branch.
3. NO predicted "cortisol depletion %" or "Kd < 1 nM". Selectivity gates are
   CONCEPTUAL kill-criteria for expert review, not numbers, because they cannot
   be predicted without tools (dual docking) or data this repo does not have.

Every entry is ``lab_ready=False`` and ``constructible_now=False``. No structures,
SMILES, doses or synthesis routes are emitted. Subtype hypotheses cross-link to
``branches.neoantigen_catalog`` (driver genes) and
``branches.diagnostic_stratification`` (patient subtype).
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "repurposing_catalog.json"
HTML_PATH = REPORTS / "repurposing_catalog.html"

# Fields this module refuses to emit, for the same reason as the constructor.
FORBIDDEN_OUTPUTS = [
    "canonical_smiles",
    "exact_structure",
    "dose",
    "synthesis_route",
    "actionable_sequence",
]

# Honesty guard surfaced in the report so reviewers can see the boundaries.
REPURPOSING_GUARD = {
    "emits_structures": False,
    "emits_smiles": False,
    "emits_dose": False,
    "fabricates_lincs_synergy": False,
    "runs_immunogenicity_on_small_molecules": False,
    "predicts_cortisol_depletion_percent": False,
    "predicts_kd_from_docking": False,
    "relaxes_gates": False,
    "lab_ready_allowed": False,
}

SCORING = {
    "AMBER_REVIEW": 3,
    "AMBER_LOW": 2,
    "RED_BLOCKED": 1,
}

DISCLAIMER = {
    "es": (
        "Catalogo de HIPOTESIS de reposicionamiento de genericos para aldosteronismo "
        "primario (dirigido a mutacion + metabolico). No prueba eficacia ni seguridad, "
        "no inventa sinergia LINCS, no corre inmunogenicidad sobre moleculas pequenas y "
        "no predice % de cortisol ni Kd por docking. Cada entrada queda AMBER/RED para "
        "revision experta (lab_ready=False)."
    ),
    "en": (
        "Catalog of generic-drug REPURPOSING HYPOTHESES for primary aldosteronism "
        "(mutation-targeted + metabolic). It proves no efficacy or safety, fabricates "
        "no LINCS synergy, runs no immunogenicity on small molecules and predicts no "
        "cortisol % or docking Kd. Each entry stays AMBER/RED for expert review "
        "(lab_ready=False)."
    ),
}

# Existing standard-of-care context (NOT a discovery; stated to stay honest).
STANDARD_OF_CARE_NOTE = {
    "es": (
        "Contexto: los antagonistas del receptor mineralocorticoide (espironolactona, "
        "eplerenona) ya son el tratamiento sintomatico estandar. Bloquean el efecto de "
        "la aldosterona, no apagan la glandula. Las hipotesis de abajo NO los reemplazan; "
        "exploran si un generico podria reducir la produccion. Es investigacion, no pauta."
    ),
    "en": (
        "Context: mineralocorticoid-receptor antagonists (spironolactone, eplerenone) "
        "are already the standard symptomatic therapy. They block aldosterone's effect, "
        "they do not switch off the gland. The hypotheses below do NOT replace them; they "
        "explore whether a generic could lower production. Research, not a guideline."
    ),
}

# Per-mechanism conceptual gates (no predicted number). Each kills its hypothesis.
_GATE_B2_B1 = {
    "es": (
        "Gate B2-vs-B1 (conceptual): debe reducir la sintesis de aldosterona (via "
        "CYP11B2) SIN suprimir el cortisol basal sano (via CYP11B1). Sin dato real de "
        "selectividad, queda bloqueado."
    ),
    "en": (
        "B2-vs-B1 gate (conceptual): must lower aldosterone synthesis (CYP11B2 path) "
        "WITHOUT suppressing healthy basal cortisol (CYP11B1 path). Without real "
        "selectivity data, it stays blocked."
    ),
}
_GATE_MUTANT_VS_WT = {
    "es": (
        "Gate canal MUTADO-vs-wild-type (conceptual): debe bloquear el canal KCNJ5 "
        "mutante sin tocar el GIRK sano sistemico. Aplica solo al subtipo KCNJ5; exige "
        "datos de electrofisiologia de selectividad."
    ),
    "en": (
        "Mutant-vs-wild-type channel gate (conceptual): must block the mutant KCNJ5 "
        "channel without touching healthy systemic GIRK. Applies only to the KCNJ5 "
        "subtype; requires selectivity electrophysiology data."
    ),
}
_GATE_ADRENAL_VS_VASCULAR = {
    "es": (
        "Gate adrenal-vs-vascular (conceptual): debe bajar aldosterona sin que domine el "
        "efecto hipotensor sistemico. Mas plausible en subtipo CACNA1D/CACNA1H; exige "
        "evidencia de reduccion real de aldosterona, no solo de presion."
    ),
    "en": (
        "Adrenal-vs-vascular gate (conceptual): must lower aldosterone without the "
        "systemic hypotensive effect dominating. More plausible in the CACNA1D/CACNA1H "
        "subtype; needs evidence of real aldosterone reduction, not just blood pressure."
    ),
}
_GATE_WNT_ACTIVE_VS_NORMAL = {
    "es": (
        "Gate Wnt-activo-vs-normal (conceptual): debe actuar solo donde la via "
        "Wnt/beta-catenina esta hiperactiva (subtipo CTNNB1). Riesgo intestinal por Wnt "
        "fisiologico; exige firma transcriptomica real, no asumida."
    ),
    "en": (
        "Wnt-active-vs-normal gate (conceptual): must act only where Wnt/beta-catenin is "
        "hyperactive (CTNNB1 subtype). Intestinal risk from physiological Wnt; requires a "
        "real transcriptomic signature, not an assumed one."
    ),
}

REPURPOSING_LIBRARY: list[dict[str, Any]] = [
    {
        "candidate_id": "macrolide_kcnj5_mutant_block",
        "family": "mutation_targeted",
        "drug_class_es": "Macrolido generico (clase claritromicina/roxitromicina)",
        "drug_class_en": "Generic macrolide (clarithromycin/roxithromycin class)",
        "target_es": "Subtipo KCNJ5 (~40% de APA, adenoma e hiperplasia)",
        "target_en": "KCNJ5 subtype (~40% of APA, adenoma and hyperplasia)",
        "mechanism_es": (
            "Hipotesis con respaldo en literatura abierta: ciertos macrolidos bloquean "
            "selectivamente el canal de potasio KCNJ5 MUTADO (no el wild-type sano). La "
            "mutacion es el driver que dispara aldosterona en ~40% de los casos. Es la "
            "hipotesis de reposicionamiento mejor fundamentada de este catalogo."
        ),
        "mechanism_en": (
            "Hypothesis backed by open literature: certain macrolides selectively block "
            "the MUTANT KCNJ5 potassium channel (not the healthy wild-type). The mutation "
            "is the driver firing aldosterone in ~40% of cases. The best-grounded "
            "repurposing hypothesis in this catalog."
        ),
        "gate": _GATE_MUTANT_VS_WT,
        "primary_evidence_axis": "electrophysiology: mutant-vs-WT KCNJ5 selectivity (published)",
        "safety_barriers_es": [
            "Solo aplica al subtipo KCNJ5: requiere estratificar al paciente primero.",
            "Macrolidos prolongan QT y tienen interacciones (CYP3A4): vigilar cardio.",
            "Bloqueo del canal sano sistemico debe descartarse con datos de selectividad.",
        ],
        "safety_barriers_en": [
            "Only applies to the KCNJ5 subtype: needs patient stratification first.",
            "Macrolides prolong QT and have interactions (CYP3A4): watch cardiac.",
            "Blockade of the healthy systemic channel must be ruled out with selectivity data.",
        ],
        "cheapest_question_es": (
            "Revision de literatura abierta (Europe PMC) sobre macrolido + KCNJ5 mutante; "
            "cruzar con neoantigen_catalog (KCNJ5) y diagnostic_stratification (subtipo)."
        ),
        "cheapest_question_en": (
            "Open-literature review (Europe PMC) on macrolide + mutant KCNJ5; cross with "
            "neoantigen_catalog (KCNJ5) and diagnostic_stratification (subtype)."
        ),
        "status": "AMBER_REVIEW",
    },
    {
        "candidate_id": "metformin_ampk_mtor",
        "family": "metabolic",
        "drug_class_es": "Biguanida generica (clase metformina)",
        "drug_class_en": "Generic biguanide (metformin class)",
        "target_es": "Hiperplasia bilateral (~60% de PA)",
        "target_en": "Bilateral hyperplasia (~60% of PA)",
        "mechanism_es": (
            "Hipotesis: activar AMPK / bajar mTORC1 reduce proliferacion y expresion de "
            "enzimas esteroidogenicas en tejido hiperplasico. NO establecido para PA; "
            "evidencia humana directa escasa."
        ),
        "mechanism_en": (
            "Hypothesis: activating AMPK / lowering mTORC1 reduces proliferation and "
            "steroidogenic-enzyme expression in hyperplastic tissue. NOT established for "
            "PA; direct human evidence is sparse."
        ),
        "gate": _GATE_B2_B1,
        "primary_evidence_axis": "transcriptomic + clinical retrospective (aldosterone/PRA)",
        "safety_barriers_es": [
            "No hay prueba de que baje aldosterona en pacientes con hiperplasia.",
            "Riesgo gastrointestinal y acidosis lactica en insuficiencia renal.",
            "Efecto sistemico: no es selectivo de la suprarrenal.",
        ],
        "safety_barriers_en": [
            "No proof it lowers aldosterone in hyperplasia patients.",
            "GI risk and lactic acidosis in renal impairment.",
            "Systemic effect: not adrenal-selective.",
        ],
        "cheapest_question_es": (
            "Revision de literatura + analisis retrospectivo de aldosterona/PRA en "
            "pacientes con PA que ya toman metformina por diabetes."
        ),
        "cheapest_question_en": (
            "Literature review + retrospective analysis of aldosterone/PRA in PA patients "
            "already on metformin for diabetes."
        ),
        "status": "AMBER_REVIEW",
    },
    {
        "candidate_id": "dihydropyridine_ccb_cacna1d",
        "family": "mutation_targeted",
        "drug_class_es": "Calcioantagonista dihidropiridinico generico (clase amlodipino)",
        "drug_class_en": "Generic dihydropyridine calcium-channel blocker (amlodipine class)",
        "target_es": "Subtipo CACNA1D/CACNA1H (drivers de canal de calcio)",
        "target_en": "CACNA1D/CACNA1H subtype (calcium-channel drivers)",
        "mechanism_es": (
            "Hipotesis: la sintesis de aldosterona depende de Ca2+ (CACNA1D/CACNA1H son "
            "canales de calcio); un CCB podria atenuar la entrada de Ca2+ y bajar CYP11B2. "
            "Coherente con la biologia del driver, pero el CCB no es selectivo de la "
            "suprarrenal (actua sobre todo en vasos)."
        ),
        "mechanism_en": (
            "Hypothesis: aldosterone synthesis is Ca2+-dependent (CACNA1D/CACNA1H are "
            "calcium channels); a CCB could blunt Ca2+ influx and lower CYP11B2. "
            "Consistent with driver biology, but a CCB is not adrenal-selective (acts "
            "mainly on vessels)."
        ),
        "gate": _GATE_ADRENAL_VS_VASCULAR,
        "primary_evidence_axis": "clinical/pharmacology (aldosterone reduction in CACNA1D subtype)",
        "safety_barriers_es": [
            "Efecto antihipertensivo sistemico (edema, hipotension), no selectivo.",
            "Evidencia de reduccion real de aldosterona en PA es debil/indirecta.",
            "Requiere estratificar al subtipo CACNA1D antes de tener sentido.",
        ],
        "safety_barriers_en": [
            "Systemic antihypertensive effect (edema, hypotension), not selective.",
            "Evidence of real aldosterone reduction in PA is weak/indirect.",
            "Requires stratifying to the CACNA1D subtype before it makes sense.",
        ],
        "cheapest_question_es": (
            "Cruzar con diagnostic_stratification (subtipo CACNA1D) y revisar literatura; "
            "la hipotesis Ca2+ es mas plausible en ese subtipo."
        ),
        "cheapest_question_en": (
            "Cross with diagnostic_stratification (CACNA1D subtype) and review literature; "
            "the Ca2+ hypothesis is more plausible in that subtype."
        ),
        "status": "AMBER_LOW",
    },
    {
        "candidate_id": "niclosamide_wnt_betacatenin",
        "family": "pathway_targeted",
        "drug_class_es": "Antihelmintico generico (clase niclosamida)",
        "drug_class_en": "Generic antihelminthic (niclosamide class)",
        "target_es": "Subtipo CTNNB1 / Wnt-beta-catenina hiperactivo",
        "target_en": "CTNNB1 / hyperactive Wnt-beta-catenin subtype",
        "mechanism_es": (
            "Hipotesis: la niclosamida degrada beta-catenina; en APA con via "
            "Wnt/beta-catenina activada (subset CTNNB1) podria apagar el interruptor de "
            "crecimiento. Reposicionada en oncologia. OJO: solo un SUBSET de APA tiene "
            "Wnt activado; no es universal."
        ),
        "mechanism_en": (
            "Hypothesis: niclosamide degrades beta-catenin; in APA with activated "
            "Wnt/beta-catenin (CTNNB1 subset) it could switch off the growth driver. "
            "Repurposed in oncology. NOTE: only a SUBSET of APA has active Wnt; it is "
            "not universal."
        ),
        "gate": _GATE_WNT_ACTIVE_VS_NORMAL,
        "primary_evidence_axis": "transcriptomic (Wnt/beta-catenin signature) - CTNNB1 subset",
        "safety_barriers_es": [
            "Solo aplica al subset con Wnt activo: no es 'la mayoria' de APA.",
            "Wnt es fisiologico en intestino/cripta: riesgo de toxicidad GI.",
            "Biodisponibilidad oral baja de la niclosamida clasica.",
        ],
        "safety_barriers_en": [
            "Only applies to the active-Wnt subset: not 'most' of APA.",
            "Wnt is physiological in gut/crypt: GI-toxicity risk.",
            "Classic niclosamide has low oral bioavailability.",
        ],
        "cheapest_question_es": (
            "Revision de literatura sobre CTNNB1/Wnt en APA; cruzar con neoantigen_catalog "
            "(CTNNB1). No justifica gasto experimental sin firma real del subset."
        ),
        "cheapest_question_en": (
            "Literature review on CTNNB1/Wnt in APA; cross with neoantigen_catalog "
            "(CTNNB1). Does not justify experimental spend without a real subset signature."
        ),
        "status": "AMBER_LOW",
    },
    {
        "candidate_id": "statin_cholesterol_substrate",
        "family": "metabolic",
        "drug_class_es": "Estatina generica (clase simvastatina/atorvastatina)",
        "drug_class_en": "Generic statin (simvastatin/atorvastatin class)",
        "target_es": "Hiperplasia bilateral (especulativo)",
        "target_en": "Bilateral hyperplasia (speculative)",
        "mechanism_es": (
            "Hipotesis especulativa: modular el sustrato de colesterol o senales "
            "downstream podria afectar esteroidogenesis. Muy indirecto; alto riesgo de "
            "tocar cortisol. Evidencia floja."
        ),
        "mechanism_en": (
            "Speculative hypothesis: modulating cholesterol substrate or downstream "
            "signaling could affect steroidogenesis. Very indirect; high cortisol risk. "
            "Weak evidence."
        ),
        "gate": _GATE_B2_B1,
        "primary_evidence_axis": "literature only (speculative)",
        "safety_barriers_es": [
            "Mecanismo demasiado upstream: afecta toda la esteroidogenesis, no solo B2.",
            "Riesgo directo sobre cortisol (falla el gate B2-vs-B1 por diseno).",
            "Sin senal especifica de aldosterona en la literatura.",
        ],
        "safety_barriers_en": [
            "Mechanism too upstream: affects all steroidogenesis, not only B2.",
            "Direct cortisol risk (fails the B2-vs-B1 gate by design).",
            "No aldosterone-specific signal in the literature.",
        ],
        "cheapest_question_es": "Solo revision de literatura; no justifica gasto hoy.",
        "cheapest_question_en": "Literature review only; does not justify spend today.",
        "status": "AMBER_LOW",
    },
    {
        "candidate_id": "metformin_plus_ccb_combo",
        "family": "combination",
        "drug_class_es": "Combinacion de dos genericos (biguanida + CCB)",
        "drug_class_en": "Two-generic combination (biguanide + CCB)",
        "target_es": "Combinacion sistemica (no demostrada)",
        "target_en": "Systemic combination (not demonstrated)",
        "mechanism_es": (
            "La idea '1+1=5' (sinergia metformina + CCB) NO se puede afirmar: requiere "
            "datos de sinergia transcriptomica (LINCS L1000) que este repo no tiene. Sin "
            "esos datos, la sinergia es DATA_GAP_BLOCKED, no inventada."
        ),
        "mechanism_en": (
            "The '1+1=5' idea (metformin + CCB synergy) CANNOT be claimed: it needs "
            "transcriptomic-synergy data (LINCS L1000) this repo does not have. Without "
            "that data the synergy is DATA_GAP_BLOCKED, not invented."
        ),
        "gate": _GATE_B2_B1,
        "primary_evidence_axis": "LINCS L1000 synergy - DATA_GAP_BLOCKED",
        "safety_barriers_es": [
            "Sinergia no demostrada; bloqueada hasta tener datos reales.",
            "Doble efecto sistemico (metabolico + antihipertensivo) suma riesgos.",
            "RED por defecto: no avanzar como combinacion sin evidencia.",
        ],
        "safety_barriers_en": [
            "Synergy not demonstrated; blocked until real data exist.",
            "Double systemic effect (metabolic + antihypertensive) compounds risk.",
            "RED by default: do not advance as a combination without evidence.",
        ],
        "cheapest_question_es": (
            "Conseguir/procesar firmas LINCS L1000 reales O evidencia publicada de la "
            "combinacion. Sin eso, permanece bloqueada."
        ),
        "cheapest_question_en": (
            "Obtain/process real LINCS L1000 signatures OR published evidence for the "
            "combination. Without that, it stays blocked."
        ),
        "status": "RED_BLOCKED",
    },
]


def build_repurposing_catalog() -> list[dict[str, Any]]:
    """Return the localized, honesty-bounded repurposing hypotheses."""
    rows: list[dict[str, Any]] = []
    for item in REPURPOSING_LIBRARY:
        gate = item["gate"]
        rows.append(
            {
                "candidate_id": item["candidate_id"],
                "modality": "small_molecule_repurposing",
                "family": item["family"],
                "drug_class": L(item["drug_class_es"], item["drug_class_en"]),
                "mechanism_hypothesis": L(item["mechanism_es"], item["mechanism_en"]),
                "target_population": L(item["target_es"], item["target_en"]),
                "selectivity_gate": L(gate["es"], gate["en"]),
                "primary_evidence_axis": item["primary_evidence_axis"],
                "lincs_synergy": "DATA_GAP_BLOCKED",
                "lincs_synergy_note": L(
                    "Sin dataset LINCS L1000 local; no se inventa sinergia.",
                    "No local LINCS L1000 dataset; synergy is not fabricated.",
                ),
                "immunogenicity": "NOT_APPLICABLE_SMALL_MOLECULE",
                "immunogenicity_note": L(
                    "netMHCpan/PRIME predicen union peptido-MHC; un farmaco generico no "
                    "tiene secuencia de aminoacidos. No aplica.",
                    "netMHCpan/PRIME predict peptide-MHC binding; a generic drug has no "
                    "amino-acid sequence. Not applicable.",
                ),
                "latam_access": L(
                    "Generico oral, fuera de patente, ampliamente disponible y barato.",
                    "Oral generic, off-patent, widely available and cheap.",
                ),
                "evidence_source": "branches.literature_evidence (Europe PMC, open)",
                "safety_barriers": L(item["safety_barriers_es"], item["safety_barriers_en"]),
                "cheapest_question": L(
                    item["cheapest_question_es"], item["cheapest_question_en"]
                ),
                "status": item["status"],
                "max_status": "expert-review-hypothesis",
                "constructible_now": False,
                "lab_ready": False,
                "blocked_outputs": list(FORBIDDEN_OUTPUTS),
            }
        )
    rows.sort(key=lambda r: (-SCORING.get(r["status"], 0), r["candidate_id"]))
    return rows


def build_summary() -> dict[str, Any]:
    catalog = build_repurposing_catalog()
    amber = sum(1 for r in catalog if str(r["status"]).startswith("AMBER"))
    red = sum(1 for r in catalog if str(r["status"]).startswith("RED"))
    families: dict[str, int] = {}
    for r in catalog:
        families[r["family"]] = families.get(r["family"], 0) + 1
    return {
        "module": "repurposing_catalog",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "mode": "generic_drug_repurposing_hypotheses",
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "standard_of_care_context": L(
            STANDARD_OF_CARE_NOTE["es"], STANDARD_OF_CARE_NOTE["en"]
        ),
        "honesty_guard": dict(REPURPOSING_GUARD),
        "hypotheses": catalog,
        "counts": {
            "total": len(catalog),
            "amber": amber,
            "red": red,
            "lab_ready": 0,
            "by_family": families,
        },
        "lab_ready_allowed": False,
        "next_action": L(
            "Llevar las hipotesis AMBER (empezando por macrolido/KCNJ5, la mas fundada) a "
            "la rama de literatura (Europe PMC) y a su gate de selectividad con datos "
            "reales; la combinacion sigue RED hasta tener LINCS real.",
            "Take the AMBER hypotheses (starting with macrolide/KCNJ5, the best-grounded) "
            "to the literature branch (Europe PMC) and their selectivity gate with real "
            "data; the combination stays RED until real LINCS.",
        ),
    }


def build_html(summary: dict[str, Any]) -> str:
    guard_rows = "".join(
        "<tr><td><code>{}</code></td><td>{}</td></tr>".format(
            html.escape(str(k)), html.escape(str(v).lower())
        )
        for k, v in summary["honesty_guard"].items()
    )
    sections = []
    for row in summary["hypotheses"]:
        barriers = "".join(f"<li>{html.escape(str(x))}</li>" for x in row["safety_barriers"])
        sections.append(
            "<section>"
            f"<h2>{html.escape(row['drug_class'])}</h2>"
            f"<p><b>ID:</b> <code>{html.escape(row['candidate_id'])}</code> "
            f"<b>Family:</b> {html.escape(row['family'])} "
            f"<b>Status:</b> {html.escape(row['status'])}</p>"
            f"<p><b>Target:</b> {html.escape(row['target_population'])}</p>"
            f"<p><b>Mechanism (hypothesis):</b> {html.escape(row['mechanism_hypothesis'])}</p>"
            f"<p><b>Selectivity gate:</b> {html.escape(row['selectivity_gate'])}</p>"
            f"<p><b>Evidence axis:</b> {html.escape(row['primary_evidence_axis'])} "
            f"&middot; <b>LINCS:</b> {html.escape(row['lincs_synergy'])} "
            f"&middot; <b>Immunogenicity:</b> {html.escape(row['immunogenicity'])}</p>"
            f"<p><b>LATAM access:</b> {html.escape(row['latam_access'])}</p>"
            f"<p><b>Cheap question:</b> {html.escape(row['cheapest_question'])}</p>"
            f"<ul>{barriers}</ul>"
            "</section>"
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Repurposing Hypothesis Catalog</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#07101d;color:#e2e8f0;margin:0;padding:20px}"
        "h1{color:#7dd3fc}h2{color:#fde68a;font-size:18px}.note{background:#0f172a;border-left:4px solid #f59e0b;padding:10px;margin:12px 0}"
        "section{border:1px solid #1e3a5f;background:#0b1220;margin:10px 0;padding:12px;border-radius:6px}"
        "table{border-collapse:collapse;margin:12px 0}td,th{border:1px solid #1e3a5f;padding:6px;font-size:12px}code{color:#bae6fd}</style>"
        "</head><body>"
        "<h1>Repurposing Hypothesis Catalog (PA generics)</h1>"
        f"<div class='note'>{html.escape(summary['disclaimer'])}</div>"
        f"<div class='note'>{html.escape(summary['standard_of_care_context'])}</div>"
        "<h2>Honesty Guard</h2><table>"
        f"{guard_rows}</table>"
        + "".join(sections)
        + "</body></html>"
    )


def write_reports() -> dict[str, Any]:
    summary = build_summary()
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    HTML_PATH.write_text(build_html(summary), encoding="utf-8")
    return {
        "summary": str(SUMMARY_JSON),
        "html": str(HTML_PATH),
        "hypotheses": len(summary["hypotheses"]),
        "counts": summary["counts"],
    }


def main() -> int:
    out = write_reports()
    print(f"[repurposing] summary: {out['summary']}")
    print(f"[repurposing] hypotheses: {out['hypotheses']} | counts: {out['counts']}")
    print(
        "[repurposing] honest bounds: no fabricated LINCS synergy, "
        "no immunogenicity on small molecules, no cortisol %/Kd; lab_ready=False"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
