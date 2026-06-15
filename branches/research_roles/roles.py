"""roles.py — Definicion de los ROLES de investigacion (orquestacion visible).

Cada rol agrupa pasos computacionales REALES que ya existen en el proyecto.
NO son agentes LLM autonomos: cada paso se ejecuta a mano desde la interfaz y su
salida es visible. Cada rol declara que HACE y que NO prueba.

Bilingue: los campos canonicos (name/does/not_proves/label) estan en ES (los usan
los tests y el CLI); los campos *_en son la traduccion. La GUI elige idioma con
`localized(...)` pasando is_english (sin acoplar branches -> gui).
"""
from __future__ import annotations
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable


def _m(module: str, *args: str) -> list[str]:
    return [PY, "-u", "-m", module, *args]


def _script(rel: str, *args: str) -> list[str]:
    return [PY, "-u", str(PROJECT_ROOT / rel), *args]


def localized(obj: dict, field: str, english: bool) -> str:
    """Devuelve obj[field_en] si english y existe, si no obj[field] (ES)."""
    if english:
        en = obj.get(f"{field}_en")
        if en:
            return en
    return obj.get(field, "")


ROLES = [
    {
        "id": "scout",
        "name": "Scout — Recolector de evidencia",
        "name_en": "Scout — Evidence collector",
        "icon": "🔭",
        "does": ("Recolecta y cruza evidencia COMPUTACIONAL desde datasets/atlas "
                 "existentes (HPA proteina/subcelular, GEO APA en vivo)."),
        "does_en": ("Collects and cross-checks COMPUTATIONAL evidence from existing "
                    "datasets/atlases (HPA protein/subcellular, live GEO APA)."),
        "not_proves": ("NO prueba presencia biologica real ni presentacion en tejido; "
                       "solo reune señales para revisar."),
        "not_proves_en": ("Does NOT prove real biological presence or tissue "
                          "presentation; it only gathers signals to review."),
        "steps": [
            {"label": "HPA cross-check (proteina/subcelular)",
             "label_en": "HPA cross-check (protein/subcellular)",
             "cmd": _m("branches.theranostics.fetch_hpa"), "network": True},
            {"label": "Descubrir 2º dataset APA (GEO en vivo)",
             "label_en": "Discover 2nd APA dataset (live GEO)",
             "cmd": _m("branches.apa_predictive_model.fetch_second_dataset"),
             "network": True},
            {"label": "Activar 2º dataset APA (GSE156931 Illumina)",
             "label_en": "Activate 2nd APA dataset (GSE156931 Illumina)",
             "cmd": _m("branches.apa_predictive_model.import_second_dataset"),
             "network": True},
            {"label": "Activar 3er dataset APA (GSE60042 Agilent) — triple-replicación",
             "label_en": "Activate 3rd APA dataset (GSE60042 Agilent) — triple-replication",
             "cmd": _m("branches.apa_predictive_model.import_third_dataset"),
             "network": True},
        ],
    },
    {
        "id": "gatekeeper",
        "name": "Gatekeeper — Gates de seguridad + estado",
        "name_en": "Gatekeeper — Safety gates + status",
        "icon": "🛡️",
        "does": ("Entrena el modelo APA vs adrenal normal, aplica los gates "
                 "(off-target, fondo adrenal, superficie, cross-dataset) y asigna "
                 "el estado computacional por candidato. Tambien criba por seguridad "
                 "los candidatos de descubrimiento genome-wide."),
        "does_en": ("Trains the APA vs normal-adrenal model, applies the gates "
                    "(off-target, adrenal background, surface, cross-dataset) and "
                    "assigns the computational status per candidate. Also "
                    "safety-screens the genome-wide discovery candidates."),
        "not_proves": ("NO valida laboratorio. NUNCA asigna lab-ready. El maximo "
                       "estado es EXPERT-REVIEW-READY."),
        "not_proves_en": ("Does NOT validate the lab. NEVER assigns lab-ready. "
                          "Max status is EXPERT-REVIEW-READY."),
        "steps": [
            {"label": "Modelo APA + gates + re-ranking",
             "label_en": "APA model + gates + re-ranking",
             "cmd": _m("branches.apa_predictive_model"), "network": False},
            {"label": "Cribado de seguridad genome-wide (GTEx + UniProt)",
             "label_en": "Genome-wide safety screening (GTEx + UniProt)",
             "cmd": _m("branches.coexpression_hypothesis.genome_wide_gates",
                       "--online"), "network": True},
        ],
    },
    {
        "id": "reviewer",
        "name": "Reviewer — Lenguaje conservador / anti-overclaim",
        "name_en": "Reviewer — Conservative language / anti-overclaim",
        "icon": "🔍",
        "does": ("Audita que el proyecto no afirme cura/seguro/validado/lab-ready "
                 "y que los estados sean conservadores (guard del proyecto)."),
        "does_en": ("Audits that the project does not claim cure/safe/validated/"
                    "lab-ready and that statuses stay conservative (project guard)."),
        "not_proves": ("NO valida la ciencia; solo evita sobre-afirmaciones en "
                       "codigo, reportes y UI."),
        "not_proves_en": ("Does NOT validate the science; it only prevents "
                          "over-claims in code, reports and UI."),
        "steps": [
            {"label": "Guard de claims (auditoria del proyecto)",
             "label_en": "Claims guard (project audit)",
             "cmd": _script("v35_project_guard.py"), "network": False},
        ],
    },
    {
        "id": "reporter",
        "name": "Reporter — Reportes + mapa visibles",
        "name_en": "Reporter — Visible reports + map",
        "icon": "📊",
        "does": ("Reconstruye el mapa dinamico y deja los reportes/fichas visibles "
                 "en la interfaz (sin archivos solo-ocultos)."),
        "does_en": ("Rebuilds the dynamic map and keeps reports/cards visible in the "
                    "interface (no hidden-only files)."),
        "not_proves": "NO cambia gates ni resultados; solo da visibilidad.",
        "not_proves_en": "Does NOT change gates or results; it only provides visibility.",
        "steps": [
            {"label": "Reconstruir mapa dinamico (dynamic_status)",
             "label_en": "Rebuild dynamic map (dynamic_status)",
             "cmd": _m("dynamic_map.status_builder"), "network": False},
        ],
    },
    {
        "id": "qa",
        "name": "QA — Tests + guard",
        "name_en": "QA — Tests + guard",
        "icon": "✅",
        "does": ("Corre la bateria de tests del proyecto (incluye los guards "
                 "conservadores y la sanidad biologica del modelo)."),
        "does_en": ("Runs the project's test battery (includes the conservative "
                    "guards and the model's biological sanity)."),
        "not_proves": ("NO prueba eficacia biologica; verifica que el software se "
                       "comporta como se espera y no sobre-afirma."),
        "not_proves_en": ("Does NOT prove biological efficacy; it checks the software "
                          "behaves as expected and does not over-claim."),
        "steps": [
            {"label": "Tests (pytest -q)", "label_en": "Tests (pytest -q)",
             "cmd": _m("pytest", "tests", "-q"), "network": False},
        ],
    },
    {
        "id": "hypothesis_expander",
        "name": "Hypothesis Expander — co-expresion con el eje de enfermedad",
        "name_en": "Hypothesis Expander — co-expression with the disease axis",
        "icon": "🧠",
        "does": ("Mide, sobre datos reales (GSE64957), que genes co-varian con el "
                 "eje CYP11B2 (aldosterona-sintasa) en APA y propone hipotesis "
                 "priorizadas de guilt-by-association."),
        "does_en": ("Measures, on real data (GSE64957), which genes co-vary with the "
                    "CYP11B2 axis (aldosterone synthase) in APA and proposes "
                    "prioritized guilt-by-association hypotheses."),
        "not_proves": ("Es CORRELACION, no causalidad ni presentacion natural. "
                       "NUNCA lab-ready."),
        "not_proves_en": ("It is CORRELATION, not causality or natural presentation. "
                          "NEVER lab-ready."),
        "steps": [
            {"label": "Expandir hipotesis (co-expresion, semilla)",
             "label_en": "Expand hypotheses (co-expression, seed)",
             "cmd": _m("branches.coexpression_hypothesis"), "network": False},
            {"label": "MAS candidatos: barrido genome-wide",
             "label_en": "MORE candidates: genome-wide scan",
             "cmd": _m("branches.coexpression_hypothesis", "--fetch-platform",
                       "--genome-wide"), "network": True},
            {"label": "Triage de evidencia externa (genome-wide, UniProt)",
             "label_en": "External evidence triage (genome-wide, UniProt)",
             "cmd": _m("branches.coexpression_hypothesis.external_evidence",
                       "--online"), "network": True},
            {"label": "Eje DENOISED (module eigengene) — mejor/menos ruido",
             "label_en": "DENOISED axis (module eigengene) — better/less noise",
             "cmd": _m("branches.coexpression_hypothesis", "--module"),
             "network": False},
        ],
    },
    {
        "id": "adversarial",
        "name": "Adversarial Falsifier — intentar refutar (red-team)",
        "name_en": "Adversarial Falsifier — try to refute (red-team)",
        "icon": "⚔️",
        "does": ("Aplica pruebas de falsacion a cada candidato (ubicuidad adrenal, "
                 "off-target vital, no-superficie, no-especificidad APA, fragilidad "
                 "de 1 dataset) y declara cual SOBREVIVE al escrutinio."),
        "does_en": ("Applies falsification tests to each candidate (adrenal ubiquity, "
                    "vital off-target, non-surface, non-APA-specificity, "
                    "single-dataset fragility) and declares which SURVIVES scrutiny."),
        "not_proves": ("'Sobrevivir al escrutinio' NO es validado. Reusa señales "
                       "del modelo APA; no cambia gates ni asigna lab-ready."),
        "not_proves_en": ("'Surviving scrutiny' is NOT validated. It reuses APA model "
                          "signals; it does not change gates or assign lab-ready."),
        "steps": [
            {"label": "Refutar hipotesis (red-team)",
             "label_en": "Refute hypotheses (red-team)",
             "cmd": _m("branches.adversarial_falsifier"), "network": False},
        ],
    },
    {
        "id": "wetlab_readiness",
        "name": "Wet-lab Readiness — que falta antes del laboratorio",
        "name_en": "Wet-lab Readiness — what's missing before the lab",
        "icon": "🧭",
        "does": ("Por hipotesis: que evidencia computacional ya existe, que "
                 "evidencia EXTERNA falta (MS/IHC/2do dataset/HLA) y cual es la "
                 "pregunta experimental mas barata para falsar primero."),
        "does_en": ("Per hypothesis: what computational evidence already exists, what "
                    "EXTERNAL evidence is missing (MS/IHC/2nd dataset/HLA) and which "
                    "is the cheapest experimental question to falsify first."),
        "not_proves": ("El veredicto NUNCA es 'READY'; maximo "
                       "NEEDS-EXTERNAL-EVIDENCE. Define la PREGUNTA, no el "
                       "protocolo (sin dosis, sin sintesis, sin pasos de lab)."),
        "not_proves_en": ("The verdict is NEVER 'READY'; max NEEDS-EXTERNAL-EVIDENCE. "
                          "It defines the QUESTION, not the protocol (no doses, no "
                          "synthesis, no lab steps)."),
        "steps": [
            {"label": "Triage pre-wet-lab", "label_en": "Pre-wet-lab triage",
             "cmd": _m("branches.wetlab_readiness"), "network": False},
            {"label": "Shortlist unificado (Tier A semilla + Tier B descubrimiento)",
             "label_en": "Unified shortlist (Tier A seed + Tier B discovery)",
             "cmd": _m("branches.wetlab_readiness.shortlist"), "network": False},
            {"label": "Convergencia de evidencia (MEJORES candidatos)",
             "label_en": "Evidence convergence (BEST candidates)",
             "cmd": _m("branches.wetlab_readiness.convergence"), "network": False},
        ],
    },
]


def get_role(role_id: str) -> dict | None:
    for r in ROLES:
        if r["id"] == role_id:
            return r
    return None
