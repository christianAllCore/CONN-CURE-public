"""Fullscreen infographic Discovery Map for CONN-CURE v2.

The first screen is a full-canvas scientific infographic. Clicking a
route opens a focused branch screen. The data still comes from
dynamic_map/dynamic_status.json and the route registry.
"""
from __future__ import annotations

import copy
import json
import math
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import messagebox

from gui.route_guidance import get_guidance
from gui.validation_ladders import format_ladder

try:
    from PIL import Image, ImageTk  # type: ignore
except Exception:
    Image = None  # type: ignore
    ImageTk = None  # type: ignore

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def is_english(self) -> bool:
            return False
    i18n = _Stub()  # type: ignore


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DYNAMIC_DIR = PROJECT_ROOT / "dynamic_map"
STATUS_PATH = DYNAMIC_DIR / "dynamic_status.json"
REGISTRY_PATH = DYNAMIC_DIR / "conn_cure_route_registry.json"
GENERATED_MAP_DIR = PROJECT_ROOT / "assets" / "generated_map"

BG = "#07101d"
BG2 = "#0b1628"
INK = "#f8fafc"
MUTED = "#9fb0ca"
LINE = "#2a3a57"
CYAN = "#38bdf8"
AMBER = "#f59e0b"
GREEN = "#22c55e"
RED = "#ef4444"

ROUTE_IMAGE_FILES = {
    "universal_targets": "universal_targets.png",
    "apa_normal_safety_gate": "apa_normal_safety_gate.png",
    "apa_immunopeptidome_signature": "apa_immunopeptidome_signature.png",
    "imaging_tracers": "imaging_tracers.png",
    "theranostics": "theranostics.png",
    "peptide_hla": "peptide_hla.png",
    "targeted_delivery": "targeted_delivery.png",
    "functional_silencing": "functional_silencing.png",
    "experimental_feasibility": "experimental_feasibility.png",
}

UI_ASSET_FILES = {
    "central_apa": "central_apa_medallion.png",
    "filter_stack": "filter_stack_ai.png",
    "route_frame": "route_island_frame_ai.png",
    "compass": "compass_medallion_ai.png",
    "flow_cyan": "flow_cyan_ai.png",
    "flow_amber": "flow_amber_ai.png",
    "flow_green": "flow_green_ai.png",
    "flow_purple": "flow_purple_ai.png",
    "flow_gray": "flow_gray_ai.png",
}

ROUTE_FLOW_LABELS_ES = {
    "candidate_factory": ("Fabrica", "candidatos"),
    "diagnostic_stratification": ("Triage subtipo", "esteroides"),
    "neoantigen_catalog": ("Neoantigenos", "hotspots"),
    "molecular_concept_constructor": ("Constructor", "molecular"),
    "universal_targets": ("Blancos comunes", "inicio"),
    "apa_normal_safety_gate": ("Filtro safety", "APA vs adrenal"),
    "peptide_hla": ("Peptido-HLA", "paso base"),
    "apa_immunopeptidome_signature": ("Firma APA", "despues de HLA"),
    "imaging_tracers": ("Localizacion", "molecular"),
    "targeted_delivery": ("Entrega", "dirigida"),
    "functional_silencing": ("Silenciamiento", "funcional"),
    "theranostics": ("Ruta", "teranostica"),
    "experimental_feasibility": ("Revision", "experta"),
    "coexpression_hypothesis": ("Coexpresion", "genome-wide"),
    "adversarial_falsifier": ("Falsificador", "adversarial"),
    "wetlab_readiness": ("Pre-lab", "evidencia"),
}

ROUTE_FLOW_LABELS_EN = {
    "candidate_factory": ("Candidate Factory", "portfolio"),
    "diagnostic_stratification": ("Subtype triage", "steroids"),
    "neoantigen_catalog": ("Neoantigens", "hotspots"),
    "molecular_concept_constructor": ("Constructor", "molecular"),
    "universal_targets": ("Common targets", "start"),
    "apa_normal_safety_gate": ("Safety filter", "APA vs adrenal"),
    "peptide_hla": ("Peptide-HLA", "base step"),
    "apa_immunopeptidome_signature": ("APA signature", "after HLA"),
    "imaging_tracers": ("Localization", "molecular"),
    "targeted_delivery": ("Delivery", "targeted"),
    "functional_silencing": ("Silencing", "functional"),
    "theranostics": ("Theranostic", "route"),
    "experimental_feasibility": ("Review", "expert"),
    "coexpression_hypothesis": ("Co-expression", "genome-wide"),
    "adversarial_falsifier": ("Falsifier", "adversarial"),
    "wetlab_readiness": ("Pre-lab", "evidence"),
}


def _flow_label(rid, default):
    """(titulo, subtitulo) de la ruta en el idioma actual; default si no existe."""
    try:
        is_en = i18n.is_english()
    except Exception:
        is_en = False
    src = ROUTE_FLOW_LABELS_EN if is_en else ROUTE_FLOW_LABELS_ES
    return src.get(rid, default)

ROUTE_STAGE = {
    "candidate_factory": 0,
    "universal_targets": 0,
    "apa_normal_safety_gate": 0,
    "peptide_hla": 1,
    "apa_immunopeptidome_signature": 1,
    "imaging_tracers": 2,
    "targeted_delivery": 2,
    "functional_silencing": 3,
    "theranostics": 3,
    "molecular_concept_constructor": 3,
    "experimental_feasibility": 4,
}

ROUTE_MODULE_ACTIONS = {
    "candidate_factory": ("Abrir cartera factory", "analysis"),
    "universal_targets": ("Abrir Atlas / analisis", "analysis"),
    "apa_normal_safety_gate": ("Abrir Risk Calibration", "risk"),
    "peptide_hla": ("Abrir Risk Calibration", "risk"),
    "apa_immunopeptidome_signature": ("Abrir Atlas Molecular", "analysis"),
    "imaging_tracers": ("Abrir Atlas Molecular", "analysis"),
    "targeted_delivery": ("Abrir revision experta", "experts"),
    "functional_silencing": ("Abrir revision experta", "experts"),
    "theranostics": ("Abrir Outreach / expertos", "experts"),
    "experimental_feasibility": ("Abrir Expertos", "experts"),
}

# Pasos COMPUTACIONALES ejecutables por ruta desde la GUI (Centro de Procesos).
# Cada paso: dict con icon(png), label, kind ("module" -> python -m target |
# "script" -> python <ruta> con cwd). Corre como subprocess, salida en vivo.
ROUTE_EXEC_STEPS = {
    "molecular_concept_constructor": [
        {"icon": "analysis", "label": "1. Construir arquetipos moleculares abstractos (sin SMILES/sintesis)",
         "label_en": "1. Build abstract molecular archetypes (no SMILES/synthesis)",
         "kind": "module", "target": "branches.molecular_concept_constructor"},
    ],
    "drug_repurposing_selectivity": [
        {"icon": "analysis", "label": "1. Dossier reposicionamiento + selectividad (gates por organo, sin GREEN)",
         "label_en": "1. Repurposing + selectivity dossier (per-organ gates, no GREEN)",
         "kind": "module", "target": "branches.molecular_concept_constructor.drug_repurposing_selectivity_engine"},
        {"icon": "analysis", "label": "2. Readiness herramientas/screening (sin docking fake)",
         "label_en": "2. Tooling/screening readiness (no fake docking)",
         "kind": "module", "target": "branches.molecular_concept_constructor.tooling_and_screening_readiness"},
        {"icon": "analysis", "label": "3. Triaje de espacio quimico (RDKit, sin docking)",
         "label_en": "3. Chemical-space triage (RDKit, no docking)",
         "kind": "module", "target": "branches.molecular_concept_constructor.chemical_space_explorer"},
        {"icon": "analysis", "label": "4. Vecindario de scaffolds de leads conocidos (RDKit)",
         "label_en": "4. Known-lead scaffold neighborhood (RDKit)",
         "kind": "module", "target": "branches.molecular_concept_constructor.scaffold_neighborhood"},
        {"icon": "report", "label": "5. Busqueda de universo molecular (orquestador honesto)",
         "label_en": "5. Molecular universe search (honest orchestrator)",
         "kind": "module", "target": "branches.molecular_concept_constructor.molecular_universe_search"},
    ],
    "diagnostic_stratification": [
        {"icon": "report", "label": "1. Mapa subtipo APA por huella esteroidea (accesible, sin AVS/PET)",
         "label_en": "1. APA subtype map by steroid fingerprint (accessible, no AVS/PET)",
         "kind": "module", "target": "branches.diagnostic_stratification"},
    ],
    "neoantigen_catalog": [
        {"icon": "report", "label": "1. Catalogo de neoantigenos (todas las mutaciones driver)",
         "label_en": "1. Neoantigen catalog (all driver mutations)",
         "kind": "module", "target": "branches.neoantigen_catalog"},
    ],
    "candidate_factory": [
        {"icon": "download", "label": "1. GTEx seguridad tejido sano",
         "kind": "module", "target": "branches.theranostics.fetch_gtex"},
        {"icon": "download", "label": "2. UniProt localizacion subcelular",
         "kind": "module", "target": "branches.theranostics.fetch_uniprot"},
        {"icon": "download", "label": "3. GSE64957 APA vs ZG/ZF",
         "kind": "module", "target": "branches.theranostics.geo_apa"},
        {"icon": "download", "label": "4. HPA / surfaceome cross-check",
         "kind": "module", "target": "branches.theranostics.fetch_hpa"},
        {"icon": "report", "label": "5. Regenerar cartera teranostica base",
         "kind": "module", "target": "branches.theranostics.report"},
        {"icon": "report", "label": "6. Generar Candidate Factory ampliada",
         "kind": "module", "target": "branches.candidate_factory.report"},
        {"icon": "analysis", "label": "7. Busqueda agresiva de hipotesis (opt-in)",
         "kind": "module", "target": "branches.aggressive_hypothesis_search"},
        {"icon": "analysis", "label": "8. Constructor conceptual molecular (sin SMILES/sintesis)",
         "kind": "module", "target": "branches.molecular_concept_constructor"},
        {"icon": "report", "label": "9. Actualizar mapa dinamico",
         "kind": "module", "target": "dynamic_map.status_builder"},
    ],
    "theranostics": [
        {"icon": "download", "label": "1. Bajar GTEx (seguridad tejido sano)",
         "kind": "module", "target": "branches.theranostics.fetch_gtex"},
        {"icon": "download", "label": "2. UniProt (localizacion subcelular)",
         "kind": "module", "target": "branches.theranostics.fetch_uniprot"},
        {"icon": "download", "label": "3. APA vs ZG/ZF (GSE64957)",
         "kind": "module", "target": "branches.theranostics.geo_apa"},
        {"icon": "report", "label": "4. Regenerar cartera (report)",
         "kind": "module", "target": "branches.theranostics.report"},
        {"icon": "download", "label": "5. Cruzar con HPA (subcelular + RNA, no IHC)",
         "kind": "module", "target": "branches.theranostics.fetch_hpa"},
        {"icon": "lab", "label": "6. Dimension 5: crear plantilla in-situ (Gomez-Sanchez)",
         "kind": "module", "target": "branches.theranostics.dimension5_adrenal",
         "args": ["--template"]},
        {"icon": "analysis", "label": "7. Re-ranking predictivo APA (modelo CV, transparente)",
         "kind": "module", "target": "branches.apa_predictive_model"},
        {"icon": "analysis", "label": "8. Expansion de descubrimiento (exploratoria, sin relajar filtro)",
         "kind": "module", "target": "branches.theranostics.discovery_expansion"},
        {"icon": "analysis", "label": "9. Expansion de surfaceome (blancos candidatos)",
         "kind": "module", "target": "branches.theranostics.surfaceome_expansion"},
        {"icon": "report", "label": "10. Matriz de rescate / falsacion",
         "kind": "module", "target": "branches.theranostics.rescue_matrix"},
    ],
    "apa_immunopeptidome_signature": [
        {"icon": "report", "label": "Correr analisis de firma (sintetico/local)",
         "kind": "module", "target": "branches.immunopeptidomics_atlas.report"},
    ],
    # Silenciamiento: se EVALUA dentro del motor teranostico (silencing_status por
    # candidato). Recalcular regenera ese estado. Requiere co-blanco de superficie.
    "functional_silencing": [
        {"icon": "lab", "label": "1. Datos reales APA vs ZG/ZF (GSE64957)",
         "kind": "module", "target": "branches.theranostics.geo_apa"},
        {"icon": "report", "label": "2. Recalcular silenciamiento (motor teranostico)",
         "kind": "module", "target": "branches.theranostics.report"},
    ],
    # Peptido-HLA: los pasos de binding/proc/estructura son el PIPELINE BASE
    # (multiagente_conn, protegido) -> se corren con 'INICIAR CONTINUO'. Aqui se
    # re-agrega el composite de Risk Calibration (stdlib, sin tocar el core).
    "peptide_hla": [
        {"icon": "lab",
         "label": "Re-agregar metricas locales (composite) - NO re-corre el pipeline core",
         "kind": "script",
         "target": "../IP_REGISTROS/_TOOLS/risk_calibration/composite_scorer.py",
         "cwd": "../IP_REGISTROS/_TOOLS/risk_calibration"},
    ],
    # Revision experta: genera los 3 paquetes presentables a laboratorio (doc).
    "experimental_feasibility": [
        {"icon": "report",
         "label": "Generar 3 paquetes presentables (MS / surfaceome / diagnostico)",
         "kind": "module", "target": "branches.theranostics.packages"},
    ],
    # Agentes de descubrimiento/de-riesgo (mismos procesos que la pestaña Roles;
    # ejecutables tambien desde el mapa donde estas rutas se dibujan).
    "coexpression_hypothesis": [
        {"icon": "analysis", "label": "1. Expandir hipotesis (co-expresion, semilla)",
         "kind": "module", "target": "branches.coexpression_hypothesis"},
        {"icon": "download", "label": "2. MAS candidatos: barrido genome-wide (red)",
         "kind": "module", "target": "branches.coexpression_hypothesis",
         "args": ["--fetch-platform", "--genome-wide"]},
        {"icon": "download", "label": "3. Triage de evidencia externa (UniProt, red)",
         "kind": "module", "target": "branches.coexpression_hypothesis.external_evidence",
         "args": ["--online"]},
        {"icon": "lab", "label": "4. Cribado de seguridad genome-wide (GTEx+UniProt, red)",
         "kind": "module", "target": "branches.coexpression_hypothesis.genome_wide_gates",
         "args": ["--online"]},
        {"icon": "analysis", "label": "5. Eje DENOISED (module eigengene) — menos ruido",
         "kind": "module", "target": "branches.coexpression_hypothesis",
         "args": ["--module"]},
    ],
    "adversarial_falsifier": [
        {"icon": "analysis", "label": "Refutar hipotesis (red-team)",
         "kind": "module", "target": "branches.adversarial_falsifier"},
    ],
    "wetlab_readiness": [
        {"icon": "report", "label": "1. Triage pre-wet-lab",
         "kind": "module", "target": "branches.wetlab_readiness"},
        {"icon": "report", "label": "2. Shortlist unificado (Tier A + Tier B)",
         "kind": "module", "target": "branches.wetlab_readiness.shortlist"},
        {"icon": "analysis", "label": "3. Convergencia de evidencia (MEJORES candidatos)",
         "kind": "module", "target": "branches.wetlab_readiness.convergence"},
    ],
}

# Rutas-modalidad que NO tienen motor propio: se RECALCULAN dentro de otra ruta.
# Evita botones placebo: un boton 'exec_steps' siempre apunta a pasos reales
# (propios o via alias). La ventana avisa que la modalidad se recalcula alli.
ROUTE_EXEC_ALIASES = {
    "imaging_tracers": "theranostics",
    "targeted_delivery": "theranostics",
}

# Nota explicativa por ruta (cabecera del Centro de Procesos).
ROUTE_EXEC_NOTE = {
    "candidate_factory": (
        "Candidate Factory v1 ahora lee fuentes locales ya generadas: seed, cartera "
        "teranostica, real_targets, GSE64957, HPA cross-check y CSVs adicionales en "
        "branches/candidate_factory/data/. Ejecuta los pasos en orden para ampliar "
        "hipotesis sin relajar gates. El paso 7 genera un plan agresivo opt-in "
        "para explorar mas rutas y falsarlas. Mantiene 0 lab-ready automatico."
    ),
    "peptide_hla": (
        "Los pasos computacionales de peptido-HLA SON el PIPELINE BASE del inicio "
        "(MHCflurry, NetMHCpan, NetCHOP/TAP, BLAST, IEDB, AlphaFold pMHC) + Risk "
        "Calibration. YA se corrieron (por eso hay candidatos / score). Para "
        "re-correr TODO el pipeline usa 'INICIAR CONTINUO' (barra superior). Aqui "
        "podes re-agregar el composite. Lo que FALTA NO es computacional: es "
        "validacion por inmunopeptidomica MS = LABORATORIO (feedback Arie Admon)."),
    "theranostics": (
        "Corre los 4 pasos en orden: bajan/cruzan datos reales (GTEx, UniProt, "
        "GSE64957) y regeneran la cartera. Al terminar: 'Actualizar mapa'."),
    "apa_immunopeptidome_signature": (
        "Corre el analisis de firma diferencial (sintetico/local). "
        "Al terminar: 'Actualizar mapa'."),
    "functional_silencing": (
        "El silenciamiento (siRNA/ASO) se EVALUA dentro del motor teranostico "
        "(columna silencing_status por candidato). REGLA DURA: un blanco "
        "INTRACELULAR (p.ej. CYP11B2) necesita un CO-BLANCO de superficie para "
        "dirigir el LNP; sin el, el 95% va al higado -> RED. Corre los pasos y "
        "mira silencing_status en el reporte. Senal in silico, NO validacion."),
}

ROUTE_EXEC_NOTE_EN = {
    "candidate_factory": (
        "Candidate Factory v1 reads already-generated local sources: seed, "
        "theranostic portfolio, real_targets, GSE64957, HPA cross-check and "
        "additional CSVs in branches/candidate_factory/data/. Run the steps in "
        "order to broaden hypotheses without relaxing gates. Step 7 generates an "
        "opt-in aggressive plan to explore more routes and falsify them. It keeps "
        "0 automatic lab-ready candidates."
    ),
    "peptide_hla": (
        "The peptide-HLA computational steps are the BASE pipeline from the first "
        "stage (MHCflurry, NetMHCpan, NetCHOP/TAP, BLAST, IEDB, AlphaFold pMHC) "
        "+ Risk Calibration. They already ran, which is why candidates/scores "
        "exist. To rerun the full protected pipeline use START CONTINUOUS in the "
        "top bar. Here you can re-aggregate the composite. The missing piece is "
        "not more computation: it is MS immunopeptidomics evidence."
    ),
    "theranostics": (
        "Runs the data steps in order: GTEx, UniProt, GSE64957 and portfolio "
        "regeneration. When it finishes, click Update map."
    ),
    "apa_immunopeptidome_signature": (
        "Runs the differential signature analysis (synthetic/local). When it "
        "finishes, click Update map."
    ),
    "functional_silencing": (
        "Silencing (siRNA/ASO) is evaluated inside the theranostic engine "
        "(silencing_status per candidate). Hard rule: an intracellular target "
        "needs a surface co-target for directed delivery; otherwise it stays RED. "
        "Run the steps and review silencing_status in the report. In-silico "
        "signal, not validation."
    ),
}

# Reporte HTML por ruta (boton "Abrir reporte" en el Centro de Procesos).
ROUTE_REPORT_HTML = {
    "diagnostic_stratification":
        "branches/diagnostic_stratification/reports/diagnostic_stratification.html",
    "neoantigen_catalog":
        "branches/neoantigen_catalog/reports/neoantigen_catalog.html",
    "molecular_concept_constructor":
        "branches/molecular_concept_constructor/reports/molecular_concept_constructor.html",
    "drug_repurposing_selectivity":
        "branches/molecular_concept_constructor/reports/tooling_and_screening_readiness.html",
    "candidate_factory": "branches/candidate_factory/reports/candidate_factory_report.html",
    "theranostics": "branches/theranostics/reports/theranostic_report.html",
    "apa_immunopeptidome_signature":
        "branches/immunopeptidomics_atlas/reports/atlas_match_report.html",
    "functional_silencing":
        "branches/theranostics/reports/theranostic_report.html",
    # Agentes de descubrimiento/de-riesgo: abrir su reporte desde el mapa.
    # coexpression -> el reporte genome-wide con p-valor/q-valor (FDR).
    "coexpression_hypothesis":
        "branches/coexpression_hypothesis/reports/coexpression_genomewide_report.html",
    "adversarial_falsifier":
        "branches/adversarial_falsifier/reports/falsification_report.html",
    "wetlab_readiness":
        "branches/wetlab_readiness/reports/readiness_report.html",
}

ROUTE_DECISION_TEXT = {
    "molecular_concept_constructor": "Convierte estrategias de sustancia en arquetipos abstractos con barreras STOP/GO; no emite estructuras ni recetas.",
    "candidate_factory": "Fabrica hipotesis desde multiples fuentes locales y coordina busqueda agresiva opt-in antes de pedir mas ciclos a los mismos agentes.",
    "universal_targets": "Primer filtro: buscar rasgos comunes de APA antes de depender de una mutacion.",
    "apa_normal_safety_gate": "Control de seguridad: pregunta si la senal APA se separa de adrenal normal.",
    "peptide_hla": "Rama base HLA: genera candidatos peptido-HLA y los prioriza como hipotesis.",
    "apa_immunopeptidome_signature": "Paso posterior: usa candidatos Peptido-HLA y atlas para buscar firma APA.",
    "imaging_tracers": "Evalua si una ruta ayuda a localizar tejido APA de forma computacional.",
    "targeted_delivery": "Solo avanza si localizacion y seguridad son razonables en revision experta.",
    "functional_silencing": "Rama conceptual; primero debe resolver especificidad y riesgo contra adrenal normal.",
    "theranostics": "Integra diagnostico y accion conceptual; depende de evidencia previa suficiente.",
    "experimental_feasibility": "Resume que falta para una revision externa conservadora y bien delimitada.",
}

ROUTE_PREREQ_TEXT = {
    "molecular_concept_constructor": "Depende de selectividad, safety, contraste APA vs adrenal normal y revision externa; bloquea salidas accionables.",
    "candidate_factory": "Usa GTEx, UniProt, GSE64957, HPA y CSVs externos si existen localmente. No relaja safety ni sobre-afirma.",
    "universal_targets": "Inicio: define blancos generales antes de rutas mas especificas.",
    "apa_normal_safety_gate": "Depende de una hipotesis/blanco previo; compara APA contra adrenal normal.",
    "peptide_hla": "Base de la rama HLA: genera candidatos peptido-HLA y los filtra.",
    "apa_immunopeptidome_signature": "Depende de Peptido-HLA + atlas; primero candidatos, luego firma diferencial.",
    "imaging_tracers": "Depende de saber que rasgo podria distinguir APA.",
    "targeted_delivery": "Depende de localizacion selectiva y seguridad previa.",
    "functional_silencing": "Depende de un blanco plausible y de seguridad contra adrenal normal.",
    "theranostics": "Depende de localizacion + seguridad + revision experta.",
    "experimental_feasibility": "Cierra el ciclo: decide que merece revision experta.",
}

ROUTE_MODULE_ACTIONS_EN = {
    "Abrir cartera factory": "Open Candidate Factory portfolio",
    "Abrir Atlas / analisis": "Open Atlas / analysis",
    "Abrir Risk Calibration": "Open Risk Calibration",
    "Abrir Atlas Molecular": "Open Molecular Atlas",
    "Abrir revision experta": "Open expert review",
    "Abrir Outreach / expertos": "Open Outreach / experts",
    "Abrir Expertos": "Open Experts",
}

STAGE_HOVER_TEXT = {
    0: ("PREDICCION", "Primero se proponen hipotesis y se descartan rutas obviamente debiles."),
    1: ("ATLAS", "Despues se buscan senales de presentacion natural o referencias publicas/locales."),
    2: ("LOCALIZACION", "Aqui se pregunta si la ruta ayuda a distinguir tejido APA de tejido normal."),
    3: ("SEGURIDAD", "Aqui se revisa riesgo contra adrenal normal u off-target biologico."),
    4: ("REVISION", "La salida es una decision para revision experta, no una conclusion biologica."),
}

STAGE_HOVER_TEXT_EN = {
    0: ("PREDICTION", "First, hypotheses are proposed and obviously weak routes are discarded."),
    1: ("ATLAS", "Then the map looks for natural-presentation signals or public/local references."),
    2: ("LOCALIZATION", "Here the question is whether the route helps distinguish APA from normal tissue."),
    3: ("SAFETY", "Here risk against normal adrenal tissue or biological off-target signal is reviewed."),
    4: ("REVIEW", "The output is a decision for expert review, not a biological conclusion."),
}


def _rgb(color: str) -> tuple[int, int, int]:
    color = (color or "#94a3b8").strip()
    if not color.startswith("#") or len(color) != 7:
        color = "#94a3b8"
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def _blend(a: str, b: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    ar, ag, ab = _rgb(a)
    br, bg, bb = _rgb(b)
    return f"#{int(ar + (br - ar) * t):02x}{int(ag + (bg - ag) * t):02x}{int(ab + (bb - ab) * t):02x}"


def _darken(color: str, amount: float) -> str:
    return _blend(color, "#020617", amount)


def _brighten(color: str, amount: float) -> str:
    return _blend(color, "#f8fafc", amount)

COPY = {
    "es": {
        "title": "CONN-CURE v2",
        "subtitle": "APA MOLECULAR DISCOVERY MAP",
        "tagline": "Mapa vivo para descubrir, comparar y madurar rutas computacionales hacia localizacion, targeting y revision experta.",
        "signal": "Solo senal computacional - no es validacion biologica.",
        "old": "ANTES",
        "old_body": "Una sola rama dominaba: peptidos HLA derivados de mutaciones APA.",
        "now": "AHORA",
        "now_body": "Un mapa multi-ruta: blancos universales, localizacion, delivery, factibilidad y safety transversal.",
        "central": "TEJIDO APA PRODUCTOR DE ALDOSTERONA ANORMAL",
        "central_sub": "CYP11B2-positive / mutation-diverse / HLA no siempre relevante",
        "readiness": "Readiness",
        "best": "Ruta actual",
        "universal": "Mas universal",
        "localization": "Localizacion",
        "blocker": "Bloqueador",
        "refresh": "REFRESH",
        "reload": "RELOAD",
        "focus": "FOCUS MAP",
        "exit_map": "< INICIO",
        "close_focus": "CERRAR",
        "nav_home": "INICIO",
        "nav_setup": "SETUP",
        "nav_discovery": "DESCUBRIMIENTO",
        "nav_analysis": "ANALISIS",
        "nav_outreach": "OUTREACH",
        "nav_ip": "IP / NOTARIO",
        "nav_help": "AYUDA",
        "route_hint": "Click en una ruta para abrir su pantalla dedicada",
        "filter_data": "DATOS",
        "filter_safety": "SAFETY",
        "filter_portfolio": "PORTFOLIO",
        "footer_1": "Que rutas existen",
        "footer_2": "Que depende de HLA o mutacion",
        "footer_3": "Que sirve para localizar",
        "footer_4": "Que podria madurar como hipotesis selectiva",
        "footer_5": "Que bloquea el siguiente ciclo",
        "back": "< VOLVER AL MAPA",
        "branch": "PANTALLA DE RAMA",
        "status": "Estado",
        "priority": "Prioridad",
        "maturity": "Madurez",
        "score": "Score",
        "counts": "Candidatos",
        "safety": "Safety",
        "best_candidate": "Mejor candidato",
        "blocker_label": "Bloqueador principal",
        "next": "Siguiente accion",
        "validation": "Validacion requerida",
        "badges": "Badges",
        "goal": "Objetivo de la ruta",
        "changes": "Cambios desde ultimo snapshot",
        "no_changes": "Sin cambios estructurales registrados.",
        "load_error": "No se pudo leer dynamic_status.json.",
        "refreshed": "Mapa actualizado desde status_builder.",
        "refresh_error": "No se pudo refrescar el mapa",
        "not_started": "no iniciada",
        "exploratory": "exploratoria",
        "data": "con datos",
        "blocked": "bloqueada",
        "compass": "MAPA DE RUTAS",
        "readiness_short": "LRI",
        "legend_green": "con datos",
        "legend_amber": "exploratoria",
        "legend_gray": "pendiente",
        "flow_title": "FLUJO DEL PROCESO",
        "flow_prediction": "Prediccion",
        "flow_atlas": "Atlas",
        "flow_signature": "Firma diferencial",
        "flow_safety": "Safety",
        "flow_panel": "Panel experto",
        "st_gate": "compuerta",
        "st_external_evidence": "evidencia externa",
        "st_expert_review": "revision experta",
        "st_data": "datos",
        "st_no_labready": "sin lab-ready",
        "dep_after": "despues",
        "dep_safety": "safety",
        "map_apa_tissue": "Tejido APA productor de aldosterona anormal",
        "map_not_validation": "No es validacion biologica; define que falta para revision experta.",
        "map_insilico_signal": "Senal in silico: muestra decision, bloqueo y modulo recomendado.",
        "map_route_decision": "DECISION DE LA RUTA",
        "route_process_title": "PROCESO DE RUTA",
        "route_back_flow": "< volver al flujo",
        "route_default_subtitle": "hipotesis computacional",
        "route_step_input": "Entrada",
        "route_step_evidence": "Evidencia",
        "route_step_blocker": "Bloqueo",
        "route_step_output": "Salida",
        "route_detail_prediction": "prediccion in silico",
        "route_expert_review_pending": "revision experta pendiente",
        "route_col_meaning": "Que significa",
        "route_col_missing": "Que falta",
        "route_col_safe_action": "Accion segura",
        "route_col_why": "Por que importa",
        "route_col_how": "Como cumplirlo",
        "route_status_label": "Estado",
        "route_candidates_label": "Candidatos",
        "route_primary": "primarios",
        "route_generated": "generados",
        "route_green": "verde",
        "route_amber": "ambar",
        "route_red": "rojo",
        "route_btn_run_steps": "Ejecutar pasos",
        "route_btn_checklist": "Abrir checklist",
        "route_btn_stop_go": "STOP/GO",
        "route_btn_update_map": "Actualizar mapa",
        "route_btn_back_flow": "Volver al flujo",
        "route_fallback_review": "Abrir revision experta",
        "route_signal_note": "Senal in silico - NO es validacion biologica.",
        "route_pick_prompt": "Elige un boton abajo. Senal in silico - NO validacion biologica.",
        "route_alias_note": "Esta modalidad se recalcula dentro de '{alias}'. Los pasos de abajo corren ese motor.",
        "route_done_ok": "OK. Vuelve al mapa y pulsa 'Actualizar mapa'.",
        "route_done_error": "Revisa el error de arriba.",
        "route_exit_code": "codigo",
        "route_nav_atlas": "Abriendo Atlas Molecular...",
        "route_nav_risk": "Abriendo Risk Calibration...",
        "route_nav_outreach": "Abriendo Outreach / Expertos...",
        "route_checklist_title": "CHECKLIST (como cumplirlo):",
        "route_pending_marked": "Ruta marcada como HIPOTESIS PENDIENTE (nota de estado; NO cambia el score).",
        "route_pending_toast": "Hipotesis pendiente",
        "route_report_opened": "reporte abierto",
        "route_report_missing": "el reporte aun no existe; corre los pasos primero.",
        "route_ladder_title": "Escalera STOP/GO",
        "route_ladder_opened": "Escalera STOP/GO abierta.",
        "route_window_title": "Centro de Procesos",
        "route_no_blocker": "sin bloqueo registrado",
        "route_exploratory_review": "Ruta exploratoria para revision experta.",
        "route_requires_expert_review": "Requiere revision experta.",
        "route_hover_what": "Que es",
        "route_hover_done": "Hecho",
        "route_hover_missing": "Falta",
        "route_hover_path": "Camino",
        "route_hover_action": "Accion",
        "route_more_title": "Rutas adicionales",
    },
    "en": {
        "title": "CONN-CURE v2",
        "subtitle": "APA MOLECULAR DISCOVERY MAP",
        "tagline": "Living map to discover, compare and mature computational routes toward localization, targeting and expert review.",
        "signal": "Computational signal only - not biological validation.",
        "old": "BEFORE",
        "old_body": "One branch dominated: HLA peptides derived from APA mutations.",
        "now": "NOW",
        "now_body": "A multi-route map: universal targets, localization, delivery, feasibility and transversal safety.",
        "central": "ABNORMAL ALDOSTERONE-PRODUCING APA TISSUE",
        "central_sub": "CYP11B2-positive / mutation-diverse / HLA not always relevant",
        "readiness": "Readiness",
        "best": "Current route",
        "universal": "Most universal",
        "localization": "Localization",
        "blocker": "Blocker",
        "refresh": "REFRESH",
        "reload": "RELOAD",
        "focus": "FOCUS MAP",
        "exit_map": "< HOME",
        "close_focus": "CLOSE",
        "nav_home": "HOME",
        "nav_setup": "SETUP",
        "nav_discovery": "DISCOVERY",
        "nav_analysis": "ANALYSIS",
        "nav_outreach": "OUTREACH",
        "nav_ip": "IP / NOTARY",
        "nav_help": "HELP",
        "route_hint": "Click a route to open its dedicated screen",
        "filter_data": "DATA",
        "filter_safety": "SAFETY",
        "filter_portfolio": "PORTFOLIO",
        "footer_1": "Which routes exist",
        "footer_2": "What depends on HLA or mutation",
        "footer_3": "What helps localization",
        "footer_4": "What may mature as a selective hypothesis",
        "footer_5": "What blocks the next cycle",
        "back": "< BACK TO MAP",
        "branch": "BRANCH SCREEN",
        "status": "Status",
        "priority": "Priority",
        "maturity": "Maturity",
        "score": "Score",
        "counts": "Candidates",
        "safety": "Safety",
        "best_candidate": "Best candidate",
        "blocker_label": "Main blocker",
        "next": "Next action",
        "validation": "Validation required",
        "badges": "Badges",
        "goal": "Route goal",
        "changes": "Changes since last snapshot",
        "no_changes": "No structural changes recorded.",
        "load_error": "Could not read dynamic_status.json.",
        "refreshed": "Map refreshed from status_builder.",
        "refresh_error": "Could not refresh the map",
        "not_started": "not started",
        "exploratory": "exploratory",
        "data": "data available",
        "blocked": "blocked",
        "compass": "ROUTE MAP",
        "readiness_short": "LRI",
        "legend_green": "data",
        "legend_amber": "exploratory",
        "legend_gray": "pending",
        "flow_title": "PROCESS FLOW",
        "flow_prediction": "Prediction",
        "flow_atlas": "Atlas",
        "flow_signature": "Differential signature",
        "flow_safety": "Safety",
        "flow_panel": "Expert panel",
        "st_gate": "gate",
        "st_external_evidence": "external evidence",
        "st_expert_review": "expert review",
        "st_data": "data",
        "st_no_labready": "not lab-ready",
        "dep_after": "after",
        "dep_safety": "safety",
        "map_apa_tissue": "Abnormal aldosterone-producing APA tissue",
        "map_not_validation": "Not biological validation; it defines what is missing for expert review.",
        "map_insilico_signal": "In-silico signal: shows the decision, blocker and recommended module.",
        "map_route_decision": "ROUTE DECISION",
        "route_process_title": "ROUTE PROCESS",
        "route_back_flow": "< back to flow",
        "route_default_subtitle": "computational hypothesis",
        "route_step_input": "Input",
        "route_step_evidence": "Evidence",
        "route_step_blocker": "Blocker",
        "route_step_output": "Output",
        "route_detail_prediction": "in-silico prediction",
        "route_expert_review_pending": "expert review pending",
        "route_col_meaning": "What it means",
        "route_col_missing": "What is missing",
        "route_col_safe_action": "Safe action",
        "route_col_why": "Why it matters",
        "route_col_how": "How to complete it",
        "route_status_label": "Status",
        "route_candidates_label": "Candidates",
        "route_primary": "primary",
        "route_generated": "generated",
        "route_green": "green",
        "route_amber": "amber",
        "route_red": "red",
        "route_btn_run_steps": "Run steps",
        "route_btn_checklist": "Open checklist",
        "route_btn_stop_go": "STOP/GO",
        "route_btn_update_map": "Update map",
        "route_btn_back_flow": "Back to flow",
        "route_fallback_review": "Open expert review",
        "route_signal_note": "In-silico signal - NOT biological validation.",
        "route_pick_prompt": "Choose a button below. In-silico signal - NOT biological validation.",
        "route_alias_note": "This modality is recalculated inside '{alias}'. The steps below run that engine.",
        "route_done_ok": "OK. Return to the map and click 'Update map'.",
        "route_done_error": "Review the error above.",
        "route_exit_code": "code",
        "route_nav_atlas": "Opening Molecular Atlas...",
        "route_nav_risk": "Opening Risk Calibration...",
        "route_nav_outreach": "Opening Outreach / Experts...",
        "route_checklist_title": "CHECKLIST (how to complete it):",
        "route_pending_marked": "Route marked as PENDING HYPOTHESIS (status note; does NOT change score).",
        "route_pending_toast": "Pending hypothesis",
        "route_report_opened": "report opened",
        "route_report_missing": "the report does not exist yet; run the steps first.",
        "route_ladder_title": "STOP/GO ladder",
        "route_ladder_opened": "STOP/GO ladder opened.",
        "route_window_title": "Process Center",
        "route_no_blocker": "no blocker recorded",
        "route_exploratory_review": "Exploratory route for expert review.",
        "route_requires_expert_review": "Requires expert review.",
        "route_hover_what": "What it is",
        "route_hover_done": "Done",
        "route_hover_missing": "Missing",
        "route_hover_path": "Path",
        "route_hover_action": "Action",
        "route_more_title": "Additional routes",
    },
}


def _lang() -> str:
    try:
        return "en" if i18n.is_english() else "es"
    except Exception:
        return "es"


# Etiquetas EN de los pasos del Centro de Procesos (ES canonico en ROUTE_EXEC_STEPS).
_STEP_LABEL_EN: dict[str, str] = {
    "1. GTEx seguridad tejido sano": "1. GTEx healthy-tissue safety",
    "2. UniProt localizacion subcelular": "2. UniProt subcellular localization",
    "3. GSE64957 APA vs ZG/ZF": "3. GSE64957 APA vs ZG/ZF",
    "4. HPA / surfaceome cross-check": "4. HPA / surfaceome cross-check",
    "5. Regenerar cartera teranostica base": "5. Regenerate base theranostic portfolio",
    "6. Generar Candidate Factory ampliada": "6. Generate extended Candidate Factory",
    "7. Busqueda agresiva de hipotesis (opt-in)": "7. Aggressive hypothesis search (opt-in)",
    "8. Constructor conceptual molecular (sin SMILES/sintesis)": "8. Molecular concept constructor (no SMILES/synthesis)",
    "9. Actualizar mapa dinamico": "9. Update dynamic map",
    "8. Actualizar mapa dinamico": "8. Update dynamic map",
    "7. Actualizar mapa dinamico": "7. Update dynamic map",
    "1. Bajar GTEx (seguridad tejido sano)": "1. Download GTEx (healthy-tissue safety)",
    "2. UniProt (localizacion subcelular)": "2. UniProt (subcellular localization)",
    "3. APA vs ZG/ZF (GSE64957)": "3. APA vs ZG/ZF (GSE64957)",
    "4. Regenerar cartera (report)": "4. Regenerate portfolio (report)",
    "5. Cruzar con HPA (subcelular + RNA, no IHC)": "5. Cross-check with HPA (subcellular + RNA, not IHC)",
    "6. Dimension 5: crear plantilla in-situ (Gomez-Sanchez)": "6. Dimension 5: create in-situ template (Gomez-Sanchez)",
    "7. Re-ranking predictivo APA (modelo CV, transparente)": "7. APA predictive re-ranking (transparent CV model)",
    "8. Expansion de descubrimiento (exploratoria, sin relajar filtro)": "8. Discovery expansion (exploratory, no gate relaxing)",
    "9. Expansion de surfaceome (blancos candidatos)": "9. Surfaceome expansion (candidate targets)",
    "10. Matriz de rescate / falsacion": "10. Rescue / falsification matrix",
    "Correr analisis de firma (sintetico/local)": "Run signature analysis (synthetic/local)",
    "1. Datos reales APA vs ZG/ZF (GSE64957)": "1. Real APA vs ZG/ZF data (GSE64957)",
    "2. Recalcular silenciamiento (motor teranostico)": "2. Recompute silencing (theranostic engine)",
    "Re-agregar metricas locales (composite) - NO re-corre el pipeline core":
        "Re-aggregate local metrics (composite) - does NOT re-run the core pipeline",
    "Generar 3 paquetes presentables (MS / surfaceome / diagnostico)":
        "Generate 3 presentable packages (MS / surfaceome / diagnostic)",
    "1. Expandir hipotesis (co-expresion, semilla)": "1. Expand hypotheses (co-expression, seed)",
    "2. MAS candidatos: barrido genome-wide (red)": "2. MORE candidates: genome-wide scan (network)",
    "3. Triage de evidencia externa (UniProt, red)": "3. External evidence triage (UniProt, network)",
    "4. Cribado de seguridad genome-wide (GTEx+UniProt, red)": "4. Genome-wide safety screening (GTEx+UniProt, network)",
    "5. Eje DENOISED (module eigengene) — menos ruido": "5. DENOISED axis (module eigengene) — less noise",
    "Refutar hipotesis (red-team)": "Refute hypotheses (red-team)",
    "1. Triage pre-wet-lab": "1. Pre-wet-lab triage",
    "2. Shortlist unificado (Tier A + Tier B)": "2. Unified shortlist (Tier A + Tier B)",
    "3. Convergencia de evidencia (MEJORES candidatos)": "3. Evidence convergence (BEST candidates)",
}


def _step_label(step: dict) -> str:
    """Etiqueta del paso en el idioma actual (label_en si existe, si no tabla EN)."""
    label = step.get("label", "")
    if _lang() == "en":
        return step.get("label_en") or _STEP_LABEL_EN.get(label, label)
    return label


def L(key: str) -> str:
    return COPY[_lang()].get(key, key)


def _route_action_label(label: str) -> str:
    if _lang() == "en":
        return ROUTE_MODULE_ACTIONS_EN.get(label, label)
    return label


def _route_exec_note(route_id: str) -> str:
    if _lang() == "en":
        return ROUTE_EXEC_NOTE_EN.get(route_id, ROUTE_EXEC_NOTE.get(route_id, ""))
    return ROUTE_EXEC_NOTE.get(route_id, "")


def _score(value: Any) -> str:
    try:
        return f"{float(value):.1f}"
    except Exception:
        return "0.0"


def _short(value: Any, limit: int) -> str:
    text = str(value or "").strip()
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "..."


class DiscoveryMapPanel(tk.Frame):
    """Fullscreen two-screen infographic for the dynamic discovery map."""

    def __init__(self, parent, allow_focus: bool = True, navigate=None):
        super().__init__(parent, bg="#000000")
        self.allow_focus = allow_focus
        self.navigate = navigate
        self.status: dict[str, Any] = {}
        self.registry: dict[str, dict[str, Any]] = {}
        self.diff: dict[str, Any] = {}
        self.selected_route_id = ""
        self.view = "map"
        self._photo_cache: dict[tuple[Any, ...], Any] = {}
        self._hover_after: Any = None
        self._hover_target: Any = None
        self.canvas = tk.Canvas(self, bg="#000000", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _event: self._draw())
        self.refresh_from_disk(select_first=True)

    # Data -----------------------------------------------------------------
    def refresh_from_disk(self, select_first: bool = False) -> None:
        self.registry = self._load_registry()
        loaded = self._load_status()
        if loaded is None:
            self.status = {"routes": [], "most_critical_blocker": L("load_error")}
            self.diff = {}
        else:
            self.status = loaded
            self.diff = loaded.get("changes_since_last_run", {}) or {}
        if select_first or not self.selected_route_id:
            routes = self.status.get("routes", [])
            self.selected_route_id = routes[0].get("route_id", "") if routes else ""
        self._draw()

    def refresh_from_builder(self) -> bool:
        previous = copy.deepcopy(self.status) if self.status else (self._load_status() or {})
        try:
            from dynamic_map.status_builder import write_status_to_disk
            from dynamic_map.change_tracker import diff_statuses

            path = write_status_to_disk()
            current = self._load_status(path) or {}
            self.status = current
            self.registry = self._load_registry()
            self.diff = diff_statuses(previous, current)
            self._draw()
            return True
        except Exception as exc:
            messagebox.showerror("Discovery Map", f"{L('refresh_error')}:\n{exc}")
            return False

    def _load_status(self, path: Path | None = None) -> dict[str, Any] | None:
        try:
            return json.loads((path or STATUS_PATH).read_text(encoding="utf-8"))
        except Exception:
            return None

    def _load_registry(self) -> dict[str, dict[str, Any]]:
        try:
            from dynamic_map.route_registry import load_route_registry
            return {route.route_id: route.to_dict() for route in load_route_registry()}
        except Exception:
            pass
        try:
            data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
            return {route.get("route_id", ""): route for route in data.get("routes", [])}
        except Exception:
            return {}

    # Drawing ---------------------------------------------------------------
    def _draw(self) -> None:
        self.canvas.delete("all")
        self._bindings_clear()
        w = max(self.canvas.winfo_width(), 980)
        h = max(self.canvas.winfo_height(), 470)
        self._draw_background(w, h)
        if self.view == "route":
            self._draw_route_screen(w, h)
        else:
            self._draw_map_screen(w, h)

    def _draw_background(self, w: int, h: int) -> None:
        self.canvas.create_rectangle(0, 0, w, h, fill="#000000", outline="")

    def _draw_map_screen(self, w: int, h: int) -> None:
        self._draw_clean_flow_map(w, h)

    def _draw_title(self, w: int) -> None:
        self.canvas.create_rectangle(28, 27, 32, 106, fill=CYAN, outline="")
        self.canvas.create_text(38, 28, anchor="nw", text=L("title"),
                                fill="#0b1220", font=("Segoe UI", 26, "bold"))
        self.canvas.create_text(36, 25, anchor="nw", text=L("title"),
                                fill=INK, font=("Segoe UI", 26, "bold"))
        self.canvas.create_line(36, 58, 304, 58, fill="#164f7b", width=3)
        self.canvas.create_line(36, 58, 216, 58, fill=CYAN, width=3)
        self.canvas.create_text(36, 61, anchor="nw", text=L("subtitle"),
                                fill=CYAN, font=("Segoe UI", 12, "bold"))
        self.canvas.create_text(36, 86, anchor="nw", text=L("tagline"),
                                fill="#cfdbeb", font=("Segoe UI", 9),
                                width=w - 360)
        self.canvas.create_line(36, 113, 360, 113, fill="#3f2b10", width=6)
        self.canvas.create_text(40, 105, anchor="nw", text=L("signal"),
                                fill="#facc15", font=("Segoe UI", 8, "bold"))

    def _draw_strategy_cards(self, w: int) -> None:
        y = 158
        left_w = int((w - 92) * 0.35)
        right_w = w - 68 - left_w - 14
        self._card(34, y, left_w, 58, "#131b2c", "#3d4b65")
        self.canvas.create_text(52, y + 12, anchor="nw", text=L("old"),
                                fill="#fca5a5", font=("Segoe UI", 10, "bold"))
        self.canvas.create_text(52, y + 31, anchor="nw", text=L("old_body"),
                                fill="#d7deea", font=("Segoe UI", 9),
                                width=left_w - 32)
        x2 = 34 + left_w + 14
        self._card(x2, y, right_w, 58, "#0c2740", CYAN, width=2)
        self.canvas.create_text(x2 + 18, y + 12, anchor="nw", text=L("now"),
                                fill="#7dd3fc", font=("Segoe UI", 10, "bold"))
        self.canvas.create_text(x2 + 18, y + 31, anchor="nw", text=L("now_body"),
                                fill=INK, font=("Segoe UI", 9),
                                width=right_w - 36)

    def _draw_metric_ribbon(self, w: int) -> None:
        y = 222
        items = [
            (L("readiness"), f"{_score(self.status.get('overall_readiness_index'))}/100"),
            (L("best"), self._route_label(self.status.get("best_current_route"))),
            (L("universal"), self._route_label(self.status.get("most_universal_route"))),
            (L("localization"), self._route_label(self.status.get("best_localization_route"))),
            (L("blocker"), _short(self.status.get("most_critical_blocker"), 58)),
        ]
        gap = 9
        bw = max(145, int((w - 68 - gap * 4) / 5))
        x = 34
        for label, value in items:
            self._card(x, y, bw, 48, "#0f1c30", "#22324d")
            self.canvas.create_text(x + 12, y + 9, anchor="nw", text=label,
                                    fill=MUTED, font=("Segoe UI", 8, "bold"))
            self.canvas.create_text(x + 12, y + 27, anchor="nw", text=value or "-",
                                    fill=INK, font=("Segoe UI", 8, "bold"),
                                    width=bw - 24)
            x += bw + gap

    def _draw_process_nav(self, w: int, y: int = 48) -> None:
        items = [
            ("home", L("nav_home")),
            ("setup", L("nav_setup")),
            ("discovery", L("nav_discovery")),
            ("analysis", L("nav_analysis")),
            ("outreach", L("nav_outreach")),
            ("ip", L("nav_ip")),
            ("help", L("nav_help")),
        ]
        x0 = 180 if y < 80 else 44
        x1 = min(w - 360, 780)
        if x1 < x0 + 360:
            x1 = w - 150
        step = (x1 - x0) / max(1, len(items) - 1)
        self.canvas.create_line(x0, y, x1, y, fill="#164266", width=2)
        self.canvas.create_line(x0, y, x0 + step * 2, y, fill=CYAN, width=3)
        for idx, (target, label) in enumerate(items):
            x = int(x0 + idx * step)
            tag = f"nav_{target}"
            active = target == "discovery"
            r = 8 if active else 6
            self.canvas.create_oval(x - r - 5, y - r - 5, x + r + 5, y + r + 5,
                                    fill="#071421", outline="#173454",
                                    tags=(tag,))
            self.canvas.create_oval(x - r, y - r, x + r, y + r,
                                    fill=CYAN if active else "#1f3652",
                                    outline="#dbeafe" if active else "#5c718f",
                                    width=2 if active else 1, tags=(tag,))
            self.canvas.create_text(x, y + 16, text=label,
                                    fill=INK if active else "#aebdd2",
                                    font=("Segoe UI", 6, "bold"),
                                    width=max(58, int(step) + 8),
                                    justify="center", tags=(tag,))
            self.canvas.tag_bind(tag, "<Button-1>",
                                 lambda _event, t=target: self._navigate(t))
            self.canvas.tag_bind(tag, "<Enter>",
                                 lambda _event: self.canvas.configure(cursor="hand2"))
            self.canvas.tag_bind(tag, "<Leave>",
                                 lambda _event: self.canvas.configure(cursor=""))

    def _draw_map_compass(self, w: int, h: int) -> None:
        x, y = 34, 78
        if not self._draw_ui_asset("compass", x + 24, y + 23, 56, 56):
            self.canvas.create_oval(x - 5, y - 5, x + 49, y + 49,
                                    fill="#06111f", outline="#123454",
                                    width=1)
            self.canvas.create_oval(x, y, x + 44, y + 44, fill="#08243a",
                                    outline=CYAN, width=2)
            self.canvas.create_polygon(x + 22, y + 5, x + 28, y + 22,
                                       x + 22, y + 39, x + 16, y + 22,
                                       fill="#e0f2fe", outline=CYAN)
        self.canvas.create_text(x + 62, y + 2, anchor="nw", text=L("compass"),
                                fill=CYAN, font=("Segoe UI", 9, "bold"))
        self.canvas.create_text(
            x + 62, y + 24, anchor="nw",
            text=f"{L('readiness_short')} {_score(self.status.get('overall_readiness_index'))}/100",
            fill=INK, font=("Segoe UI", 10, "bold"),
        )
        lx = w - 300
        ly = y + 8
        for idx, (label, color) in enumerate([
            (L("legend_green"), GREEN),
            (L("legend_amber"), AMBER),
            (L("legend_gray"), "#94a3b8"),
        ]):
            yy = ly + idx * 18
            self.canvas.create_oval(lx - 3, yy - 3, lx + 13, yy + 13,
                                    fill=_darken(color, 0.72), outline="")
            self.canvas.create_oval(lx, yy, lx + 10, yy + 10,
                                    fill=color, outline="")
            self.canvas.create_text(lx + 16, yy - 3, anchor="nw", text=label,
                                    fill=MUTED, font=("Segoe UI", 8, "bold"))

    def _draw_process_flow_ribbon(self, w: int) -> None:
        labels = [
            L("flow_prediction"),
            L("flow_atlas"),
            L("flow_signature"),
            L("flow_safety"),
            L("flow_panel"),
        ]
        y = 102
        x0 = max(280, int(w * 0.24))
        x1 = min(w - 330, int(w * 0.78))
        if x1 <= x0 + 240:
            return
        self.canvas.create_text(
            x0, y - 18, anchor="nw", text=L("flow_title"),
            fill="#7dd3fc", font=("Segoe UI", 7, "bold"),
        )
        self.canvas.create_line(x0 + 10, y, x1 - 10, y,
                                fill="#10314d", width=3)
        step = (x1 - x0) / max(1, len(labels) - 1)
        for idx, label in enumerate(labels, start=1):
            x = int(x0 + (idx - 1) * step)
            fill = "#38bdf8" if idx <= 3 else "#64748b"
            self.canvas.create_oval(x - 10, y - 10, x + 10, y + 10,
                                    fill="#06111f", outline=fill, width=2)
            self.canvas.create_text(x, y, text=str(idx), fill="#e0f2fe",
                                    font=("Segoe UI", 7, "bold"))
            self.canvas.create_text(x, y + 18, text=label,
                                    fill="#cbd5e1", font=("Segoe UI", 6, "bold"),
                                    width=max(72, int(step) - 8),
                                    justify="center")

    def _draw_clean_flow_map(self, w: int, h: int) -> None:
        margin = max(54, int(w * 0.055))
        y_flow = 72 if h >= 560 else 76
        x0 = margin
        x1 = w - margin
        step_count = 5
        step_gap = (x1 - x0) / max(1, step_count - 1)
        step_x = [int(x0 + idx * step_gap) for idx in range(step_count)]
        if _lang() == "en":
            stage_labels = [
                ("1", "PREDICTION", "computational hypotheses"),
                ("2", "ATLAS", "natural presentation"),
                ("3", "LOCALIZATION", "distinguish APA tissue"),
                ("4", "SAFETY", "avoid normal adrenal"),
                ("5", "REVIEW", "expert decision"),
            ]
        else:
            stage_labels = [
                ("1", "PREDICCION", "hipotesis computacional"),
                ("2", "ATLAS", "presentacion natural"),
                ("3", "LOCALIZACION", "distinguir tejido APA"),
                ("4", "SEGURIDAD", "evitar adrenal normal"),
                ("5", "REVISION", "decision experta"),
            ]

        self.canvas.create_line(
            x0, y_flow, x1, y_flow,
            fill="#164266", width=3, arrow="last", arrowshape=(14, 16, 6),
        )
        for idx, (num, label, sublabel) in enumerate(stage_labels):
            x = step_x[idx]
            active = idx <= 2
            outline = CYAN if active else "#64748b"
            tag = f"flow_stage_{idx}"
            self.canvas.create_oval(x - 23, y_flow - 23, x + 23, y_flow + 23,
                                    fill="#000000", outline=outline, width=2,
                                    tags=(tag,))
            self.canvas.create_text(x, y_flow, text=num, fill="#e0f2fe",
                                    font=("Segoe UI", 11, "bold"),
                                    tags=(tag,))
            self.canvas.create_text(x, y_flow + 36, text=label,
                                    fill="#dbeafe", font=("Segoe UI", 10, "bold"),
                                    width=max(110, int(step_gap) - 12),
                                    justify="center", tags=(tag,))
            self.canvas.create_text(x, y_flow + 56, text=sublabel,
                                    fill="#94a3b8", font=("Segoe UI", 8),
                                    width=max(120, int(step_gap) - 10),
                                    justify="center", tags=(tag,))
            self.canvas.tag_bind(tag, "<Enter>",
                                 lambda _event, i=idx, xx=x: self._show_stage_hover(i, xx, y_flow + 92))
            self.canvas.tag_bind(tag, "<Leave>",
                                 lambda _event: self._hide_hover_card())
            self.canvas.tag_bind(tag, "<Enter>",
                                 lambda _event: self.canvas.configure(cursor="hand2"),
                                 add="+")
            self.canvas.tag_bind(tag, "<Leave>",
                                 lambda _event: self.canvas.configure(cursor=""),
                                 add="+")

        layout = self._flow_route_layout(w, h)
        self._draw_flow_dependencies(layout)
        for route, x, y, lane_width in layout:
            self._draw_flow_route_icon(route, x, y, lane_width)
        self._draw_secondary_route_strip(w, h, layout)

        if h >= 560:
            self._draw_status_legend(margin, h - 56)

    def _draw_status_legend(self, x: int, y: int) -> None:
        items = [
            (GREEN, "con datos"),
            (AMBER, "exploratoria"),
            ("#94a3b8", "pendiente"),
        ]
        xx = x
        for color, label in items:
            self.canvas.create_oval(xx, y, xx + 12, y + 12,
                                    fill=color, outline="")
            self.canvas.create_text(xx + 18, y - 1, anchor="nw",
                                    text=label, fill="#94a3b8",
                                    font=("Segoe UI", 8, "bold"))
            xx += 116

    def _flow_route_layout(self, w: int, h: int) -> list[tuple[dict[str, Any], int, int, int]]:
        margin = max(54, int(w * 0.055))
        y_flow = 72 if h >= 560 else 76
        step_count = 5
        step_gap = ((w - margin) - margin) / max(1, step_count - 1)
        step_x = [int(margin + idx * step_gap) for idx in range(step_count)]
        lane_width = max(126, min(210, int(step_gap * 0.82)))
        # Bajar la 1a fila de iconos para que NO la pise el strip de rutas secundarias
        # (chips en y=148..182). Antes 124 -> el circulo (icon_top-40) arrancaba en 156 y
        # se solapaba con las cajas. Con 160 -> arranca en ~192, debajo del strip. row_gap
        # sigue clamp>=150, asi que no choca la 2a fila. En ventanas chicas (h<560) no hay
        # espacio para empujar sin desbordar, se deja el valor original.
        icon_top = y_flow + (160 if h >= 560 else 118)
        # Lower the 2nd row as far as the window allows (without colliding with
        # the legend / bottom edge) so stacked routes don't look glued together.
        bottom_limit = (h - 70) if h >= 560 else (h - 20)
        row_gap = int(max(150, min(232, bottom_limit - 104 - icon_top)))

        routes_by_stage: list[list[dict[str, Any]]] = [[] for _ in range(step_count)]
        for route in self.status.get("routes", []):
            rid = str(route.get("route_id", ""))
            if rid in ROUTE_STAGE:
                routes_by_stage[ROUTE_STAGE[rid]].append(route)

        layout: list[tuple[dict[str, Any], int, int, int]] = []
        for stage_idx, routes in enumerate(routes_by_stage):
            for route_idx, route in enumerate(routes[:2]):
                y = icon_top + route_idx * row_gap
                layout.append((route, step_x[stage_idx], y, lane_width))
        return layout

    def _draw_secondary_route_strip(
        self,
        w: int,
        h: int,
        primary_layout: list[tuple[dict[str, Any], int, int, int]],
    ) -> None:
        primary_ids = {str(route.get("route_id", "")) for route, *_ in primary_layout}
        routes = [
            route for route in self.status.get("routes", [])
            if str(route.get("route_id", "")) not in primary_ids
        ]
        if not routes:
            return
        margin = max(54, int(w * 0.055))
        y = 148 if h >= 560 else 154
        label_x = margin
        self.canvas.create_text(
            label_x, y - 22, anchor="nw", text=L("route_more_title"),
            fill="#94a3b8", font=("Segoe UI", 7, "bold"),
        )
        available = max(420, w - margin * 2)
        gap = 8
        max_chips = min(len(routes), 6)
        chip_w = max(118, min(176, int((available - gap * (max_chips - 1)) / max_chips)))
        x = margin
        for route in routes[:max_chips]:
            self._draw_secondary_route_chip(route, x, y, chip_w, 34)
            x += chip_w + gap

    def _draw_secondary_route_chip(
        self, route: dict[str, Any], x: int, y: int, w: int, h: int
    ) -> None:
        rid = str(route.get("route_id", ""))
        meta = self.registry.get(rid, {})
        color = meta.get("visualization_color") or "#94a3b8"
        title, subtitle = _flow_label(rid, (_short(route.get("route_name", rid), 18), ""))
        tag = f"secondary_route_{rid}"
        self.canvas.create_rectangle(
            x, y, x + w, y + h,
            fill="#050b16", outline=_darken(color, 0.25), width=1,
            tags=(tag,),
        )
        self.canvas.create_rectangle(x, y, x + 4, y + h, fill=color, outline=color, tags=(tag,))
        self.canvas.create_oval(x + 11, y + 10, x + 23, y + 22,
                                fill=self._status_color(str(route.get("status", ""))),
                                outline="", tags=(tag,))
        self.canvas.create_text(
            x + 30, y + 5, anchor="nw", text=title,
            fill="#e2e8f0", font=("Segoe UI", 7, "bold"),
            width=w - 36, tags=(tag,),
        )
        self.canvas.create_text(
            x + 30, y + 19, anchor="nw", text=subtitle or self._status_word(str(route.get("status", ""))),
            fill="#94a3b8", font=("Segoe UI", 6),
            width=w - 36, tags=(tag,),
        )
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, route_id=rid: self._open_route(route_id))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _draw_flow_dependencies(self, layout: list[tuple[dict[str, Any], int, int, int]]) -> None:
        coords = {
            str(route.get("route_id", "")): (x, y, lane_width)
            for route, x, y, lane_width in layout
        }
        dependencies = [
            ("peptide_hla", "apa_immunopeptidome_signature", "dep_after"),
            ("imaging_tracers", "targeted_delivery", "dep_after"),
            ("universal_targets", "apa_normal_safety_gate", "dep_safety"),
        ]
        for src, dst, label in dependencies:
            if src not in coords or dst not in coords:
                continue
            sx, sy, _ = coords[src]
            dx, dy, _ = coords[dst]
            self.canvas.create_line(
                sx, sy + 104, dx, dy - 46,
                fill="#1e3a5f", width=2,
                dash=(4, 5), arrow="last", arrowshape=(10, 12, 5),
            )
            self.canvas.create_text(
                (sx + dx) // 2 + 20, (sy + dy) // 2,
                text=L(label), fill="#64748b",
                font=("Segoe UI", 7, "bold"),
            )

    def _draw_flow_route_icon(self, route: dict[str, Any], cx: int, cy: int,
                              lane_width: int) -> None:
        rid = str(route.get("route_id", ""))
        meta = self.registry.get(rid, {})
        color = meta.get("visualization_color") or "#94a3b8"
        tag = f"flow_route_{rid}"
        icon_size = max(54, min(74, lane_width // 2))

        self.canvas.create_oval(cx - 40, cy - 40, cx + 40, cy + 40,
                                fill="#000000", outline=_darken(color, 0.32),
                                width=2, tags=(tag,))
        if not self._draw_route_asset(rid, cx, cy, icon_size, tag):
            self._draw_route_icon(rid, cx, cy, icon_size - 8, color, tag)
        status_color = self._status_color(str(route.get("status", "")))
        self.canvas.create_oval(cx + 28, cy - 38, cx + 42, cy - 24,
                                fill=status_color, outline="", tags=(tag,))

        title, subtitle = _flow_label(
            rid, (_short(route.get("route_name", rid), 18), "")
        )
        self.canvas.create_text(cx, cy + 54, text=title, fill="#f8fafc",
                                font=("Segoe UI", 9, "bold"),
                                width=lane_width, justify="center",
                                tags=(tag,))
        self.canvas.create_text(cx, cy + 73, text=subtitle, fill="#cbd5e1",
                                font=("Segoe UI", 8),
                                width=lane_width, justify="center",
                                tags=(tag,))
        self.canvas.create_text(
            cx, cy + 91,
            text=self._route_state_label(route),
            fill="#94a3b8", font=("Segoe UI", 8),
            width=lane_width, justify="center", tags=(tag,),
        )
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, route_id=rid: self._open_route(route_id))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event, r=route, xx=cx, yy=cy, c=color: self._show_route_hover(r, xx, yy, c))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self._hide_hover_card())
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"),
                             add="+")
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""),
                             add="+")

    def _show_stage_hover(self, stage_idx: int, cx: int, cy: int) -> None:
        hover_text = STAGE_HOVER_TEXT_EN if _lang() == "en" else STAGE_HOVER_TEXT
        title, body = hover_text.get(stage_idx, ("STAGE" if _lang() == "en" else "FASE", ""))
        self._show_hover_card(
            cx, cy,
            title,
            body,
            CYAN if stage_idx <= 2 else "#64748b",
        )

    def _show_route_hover(self, route: dict[str, Any], cx: int, cy: int,
                          color: str) -> None:
        rid = str(route.get("route_id", ""))
        title, subtitle = _flow_label(
            rid, (_short(route.get("route_name", rid), 26), "")
        )
        counts = route.get("candidate_counts", {}) or {}
        guidance = get_guidance(rid)
        blocker = str(guidance.get("que_falta") or route.get("main_blocker") or L("route_no_blocker")).replace("_", " ")
        next_action = guidance.get("accion_segura") or route.get("next_action") or L("route_expert_review_pending")
        candidate_text = f"{counts.get('primary', 0)} {L('route_primary')} / {counts.get('generated', 0)} {L('route_generated')}"
        body = (
            f"{subtitle}\n\n"
            f"{L('route_hover_what')}:  {guidance.get('que_significa') or ROUTE_DECISION_TEXT.get(rid, L('route_exploratory_review'))}\n\n"
            f"{L('route_hover_done')}:  {self._status_word(str(route.get('status', '')))}; "
            f"{candidate_text}.\n\n"
            f"{L('route_hover_missing')}:  {_short(blocker, 150)}\n\n"
            f"{L('route_hover_path')}:  {guidance.get('tipo_ruta') or ROUTE_PREREQ_TEXT.get(rid, L('route_requires_expert_review'))}\n\n"
            f"{L('route_hover_action')}:  {_short(next_action, 140)}"
        )
        self._show_hover_card(cx, cy + 106, title, body, color)

    def _show_hover_card(self, cx: int, cy: int, title: str,
                         body: str, color: str) -> None:
        # Re-entrancy guard + cancel any pending hide. If the same card is
        # already shown, keep it (recreating on every <Enter> caused flicker).
        target = (title, int(cx), int(cy))
        self._cancel_hide_hover()
        if getattr(self, "_hover_target", None) == target and \
                self.canvas.find_withtag("hover_card"):
            return
        self.canvas.delete("hover_card")
        self._hover_target = target
        cw = max(self.canvas.winfo_width(), 980)
        ch = max(self.canvas.winfo_height(), 470)

        tag = "hover_card"
        pad = 14
        wrap_w = 360
        title_h = 24
        # Measure the wrapped body so the card adapts to the text length
        # instead of clipping it inside a fixed-size box.
        probe = self.canvas.create_text(
            0, 0, anchor="nw", text=body,
            font=("Segoe UI", 9), width=wrap_w,
        )
        bbox = self.canvas.bbox(probe)
        body_h = (bbox[3] - bbox[1]) if bbox else 96
        self.canvas.delete(probe)

        width = wrap_w + pad * 2
        height = pad + title_h + 8 + body_h + pad
        x = int(cx + 24)
        y = int(cy - 16)
        if x + width > cw - 16:
            x = int(cx - width - 24)
        if x < 14:
            x = 14
        if y + height > ch - 16:
            y = max(14, ch - height - 16)
        if y < 14:
            y = 14

        self.canvas.create_rectangle(
            x + 6, y + 6, x + width + 6, y + height + 6,
            fill="#000000", outline="", tags=(tag,),
        )
        self.canvas.create_rectangle(
            x, y, x + width, y + height,
            fill="#06111f", outline=color, width=2, tags=(tag,),
        )
        self.canvas.create_text(
            x + pad, y + pad - 2, anchor="nw", text=title,
            fill=color, font=("Segoe UI", 11, "bold"),
            width=width - pad * 2, tags=(tag,),
        )
        self.canvas.create_line(
            x + pad, y + pad + title_h - 4, x + width - pad,
            y + pad + title_h - 4, fill="#1e3a5f", width=1, tags=(tag,),
        )
        self.canvas.create_text(
            x + pad, y + pad + title_h + 6, anchor="nw", text=body,
            fill="#dbeafe", font=("Segoe UI", 9),
            width=wrap_w, tags=(tag,),
        )
        self.canvas.tag_raise(tag)
        # Keep the card alive while the pointer is over it; only (deferred)
        # hide when it truly leaves. This breaks the <Enter>/<Leave> feedback
        # loop that occurred when the card overlapped the hovered icon and
        # previously froze the canvas.
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self._cancel_hide_hover())
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self._hide_hover_card())

    def _hide_hover_card(self) -> None:
        # Deferred: a follow-up <Enter> (over the card itself or a neighbour)
        # can cancel this before it runs, which is what prevents the loop.
        self._cancel_hide_hover()
        try:
            self._hover_after = self.canvas.after(60, self._do_hide_hover_card)
        except Exception:
            self._do_hide_hover_card()

    def _do_hide_hover_card(self) -> None:
        self._hover_after = None
        self._hover_target = None
        self.canvas.delete("hover_card")

    def _cancel_hide_hover(self) -> None:
        after_id = getattr(self, "_hover_after", None)
        if after_id is not None:
            try:
                self.canvas.after_cancel(after_id)
            except Exception:
                pass
            self._hover_after = None

    def _toast(self, message: str, color: str = "#22c55e") -> None:
        # Transient confirmation drawn on top of the current view; auto-removed.
        self.canvas.delete("toast")
        w = max(self.canvas.winfo_width(), 980)
        tx, ty = w // 2, 70
        text_id = self.canvas.create_text(
            tx, ty, text=message, fill="#04110a",
            font=("Segoe UI", 11, "bold"), tags=("toast",),
        )
        bb = self.canvas.bbox(text_id)
        if bb:
            self.canvas.create_rectangle(
                bb[0] - 16, bb[1] - 9, bb[2] + 16, bb[3] + 9,
                fill=color, outline="", tags=("toast",),
            )
            self.canvas.tag_raise(text_id)
        try:
            self.canvas.after(1500, lambda: self.canvas.delete("toast"))
        except Exception:
            pass

    def _draw_flow_apa_core(self, cx: int, cy: int, w: int, h: int) -> None:
        size = max(92, min(128, int(h * 0.18)))
        if not self._draw_ui_asset("central_apa", cx, cy, size, int(size * 1.05)):
            self.canvas.create_oval(cx - 46, cy - 34, cx + 46, cy + 34,
                                    fill="#111827", outline=CYAN, width=2)
            self.canvas.create_oval(cx - 38, cy - 27, cx + 2, cy + 27,
                                    fill="#d99d31", outline="#fde68a", width=1)
            self.canvas.create_oval(cx - 4, cy - 27, cx + 40, cy + 27,
                                    fill="#c85a4e", outline="#fb7185", width=1)
        self.canvas.create_text(cx, cy + size // 2 + 20,
                                text=L("map_apa_tissue"),
                                fill="#f8fafc", font=("Segoe UI", 8, "bold"),
                                width=300, justify="center")

    def _draw_map_regions(self, w: int, h: int) -> None:
        top = 118 if h < 660 else 132
        bottom = h - 38
        cx = w // 2
        cy = int(top + (bottom - top) * 0.50)
        self._draw_map_watermark(cx, cy, w, bottom - top)

        regions = self._region_layout(w, h, top, bottom)
        for rid, (rx, ry, rw, rh) in regions.items():
            route = self._route(rid)
            if not route:
                continue
            meta = self.registry.get(rid, {})
            color = meta.get("visualization_color") or "#94a3b8"
            tx, ty = self._route_anchor(cx, cy, rx, ry, rw, rh)
            self._draw_flow_path(cx, cy, tx, ty, color)
        for rid, box in regions.items():
            route = self._route(rid)
            if route:
                self._draw_route_region(route, *box)

        self._draw_central_scene_at(cx, cy, w, h)
        self.canvas.create_text(
            cx, bottom + 12, text=L("route_hint"),
            fill="#7dd3fc", font=("Segoe UI", 9, "bold"),
        )

    def _route_anchor(self, cx: int, cy: int, x: int, y: int,
                      w: int, h: int) -> tuple[float, float]:
        center_x = x + w / 2
        center_y = y + h / 2
        if abs(center_x - cx) > abs(center_y - cy):
            ax = x + (w if center_x < cx else 0)
            ay = center_y
        else:
            ax = center_x
            ay = y + (h if center_y < cy else 0)
        return ax, ay

    def _region_layout(self, w: int, h: int, top: int,
                       bottom: int) -> dict[str, tuple[int, int, int, int]]:
        span_h = max(260, bottom - top)
        compact = h < 700 or span_h < 470 or w < 1240

        def clamp(x: float, y: float, rw: int, rh: int) -> tuple[int, int, int, int]:
            return (
                int(max(30, min(w - rw - 30, x))),
                int(max(top + 4, min(bottom - rh - 4, y))),
                rw,
                rh,
            )

        def bottom_slots(rw: int) -> list[int]:
            margin = 30
            count = 5
            available = max(1, w - margin * 2 - rw * count)
            gap = max(22, available / max(1, count - 1))
            return [int(margin + i * (rw + gap)) for i in range(count)]

        if compact:
            row_w = max(160, min(210, int((w - 164) / 5)))
            side_w = max(186, min(226, int(w * 0.17)))
            rh = 86 if span_h >= 380 else 74
            row_gap = max(18, min(34, int((span_h - (rh * 3)) / 2)))
            top_y = top + 28
            mid_y = top_y + rh + row_gap
            low_y = bottom - rh - 4
            if mid_y + rh + 18 > low_y:
                mid_y = max(top_y + rh + 14, low_y - rh - 20)
            bx = bottom_slots(row_w)
            return {
                "universal_targets": clamp(34, top_y, side_w, rh),
                "apa_normal_safety_gate": clamp(56, mid_y, side_w, rh),
                "imaging_tracers": clamp(w - side_w - 34, top_y, side_w, rh),
                "theranostics": clamp(w - side_w - 56, mid_y, side_w, rh),
                "peptide_hla": clamp(bx[0], low_y, row_w, rh),
                "targeted_delivery": clamp(bx[1], low_y, row_w, rh),
                "apa_immunopeptidome_signature": clamp(bx[2], low_y, row_w, rh),
                "functional_silencing": clamp(bx[3], low_y, row_w, rh),
                "experimental_feasibility": clamp(bx[4], low_y, row_w, rh),
            }
        rw = max(218, min(264, int(w * 0.17)))
        rh = 104
        top_y = top + 36
        mid_y = top + span_h * 0.47 - rh / 2
        low_y = bottom - rh - 18
        bx = bottom_slots(rw)
        return {
            "universal_targets": clamp(44, top_y, rw, rh),
            "apa_normal_safety_gate": clamp(72, mid_y, rw, rh),
            "imaging_tracers": clamp(w - rw - 44, top_y, rw, rh),
            "theranostics": clamp(w - rw - 72, mid_y, rw, rh),
            "peptide_hla": clamp(bx[0], low_y, rw, rh),
            "targeted_delivery": clamp(bx[1], low_y, rw, rh),
            "apa_immunopeptidome_signature": clamp(bx[2], low_y, rw, rh),
            "functional_silencing": clamp(bx[3], low_y, rw, rh),
            "experimental_feasibility": clamp(bx[4], low_y, rw, rh),
        }

    def _draw_flow_path(self, cx: int, cy: int, tx: float, ty: float,
                        color: str) -> None:
        dx = tx - cx
        dy = ty - cy
        side = -1 if dx < 0 else 1
        lift = -18 if ty < cy else 18
        p0 = (cx, cy)
        p1 = (cx + dx * 0.25, cy + lift)
        p2 = (cx + dx * 0.72, ty - lift * 0.35 + side * 8)
        p3 = (tx, ty)
        points = [p0[0], p0[1], p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]]
        for width, line_color in [
            (5, _darken(color, 0.76)),
            (2, _darken(color, 0.32)),
        ]:
            self.canvas.create_line(*points, fill=line_color, width=width,
                                    smooth=True, splinesteps=28)
        px, py = self._bezier_point(p0, p1, p2, p3, 0.72)
        self.canvas.create_oval(px - 3, py - 3, px + 3, py + 3,
                                fill=_brighten(color, 0.28), outline="")

    def _bezier_point(self, p0: tuple[float, float], p1: tuple[float, float],
                      p2: tuple[float, float], p3: tuple[float, float],
                      t: float) -> tuple[float, float]:
        mt = 1.0 - t
        x = (mt ** 3) * p0[0] + 3 * (mt ** 2) * t * p1[0] + 3 * mt * (t ** 2) * p2[0] + (t ** 3) * p3[0]
        y = (mt ** 3) * p0[1] + 3 * (mt ** 2) * t * p1[1] + 3 * mt * (t ** 2) * p2[1] + (t ** 3) * p3[1]
        return x, y

    def _draw_map_watermark(self, cx: int, cy: int, w: int, span_h: int) -> None:
        return

    def _draw_central_scene_at(self, cx: int, cy: int, w: int, h: int) -> None:
        halo = max(68, min(112, int(h * 0.14)))
        central_w = max(180, min(228, int(h * 0.31)))
        central_h = int(central_w * 1.10)
        if self._draw_ui_asset("central_apa", cx, cy - 10,
                               central_w, central_h):
            filter_x = min(w - 92, cx + central_w // 2 + 96)
            filter_h = max(168, min(230, int(h * 0.34)))
            if not self._draw_ui_asset("filter_stack", filter_x, cy - 4,
                                       int(filter_h * 0.48), filter_h):
                self._draw_filter_stack(filter_x - 38, cy - 102)
            label_y = cy + halo + (4 if h >= 640 else -2)
            self.canvas.create_text(cx, label_y, text=L("central"), fill=INK,
                                    font=("Segoe UI", 9, "bold"), width=300,
                                    justify="center")
            if h >= 610:
                self.canvas.create_text(cx, label_y + 20,
                                        text=L("central_sub"),
                                        fill="#cbd5e1",
                                        font=("Segoe UI", 8), width=330,
                                        justify="center")
            return
        for radius, color in [(halo + 28, "#0a2542"),
                              (halo + 10, "#0d3357"),
                              (halo - 14, "#123e64")]:
            self.canvas.create_oval(cx - radius, cy - radius, cx + radius,
                                    cy + radius, fill=color, outline="")
        self.canvas.create_oval(cx - 82, cy - 60, cx + 82, cy + 60,
                                fill="#082235", outline="#7dd3fc", width=2)
        self.canvas.create_oval(cx - 72, cy - 51, cx + 72, cy + 51,
                                fill="#1d5a73", outline="#216b8b", width=2)
        self.canvas.create_oval(cx - 58, cy - 39, cx + 8, cy + 39,
                                fill="#d99d31", outline="#fde68a", width=2)
        self.canvas.create_oval(cx - 10, cy - 40, cx + 62, cy + 38,
                                fill="#c85a4e", outline="#fb7185", width=2)
        self.canvas.create_oval(cx - 38, cy - 50, cx + 28, cy - 5,
                                fill="#f6c458", outline="#fef3c7", width=1)
        self.canvas.create_oval(cx + 6, cy + 4, cx + 72, cy + 48,
                                fill="#9f4b5a", outline="#fecdd3", width=1)
        for idx, (dx, dy, color) in enumerate([
            (-46, -14, "#fff1a8"), (-28, 16, "#fbbf24"),
            (-8, -24, "#fde68a"), (24, -17, "#fb7185"),
            (42, 15, "#fecaca"), (6, 25, "#fda4af"),
        ]):
            r = 5 + (idx % 2)
            self.canvas.create_oval(cx + dx - r, cy + dy - r,
                                    cx + dx + r, cy + dy + r,
                                    fill=color, outline="")
        for pts in [
            (cx - 58, cy - 12, cx - 15, cy - 5, cx + 44, cy - 22),
            (cx - 54, cy + 16, cx - 10, cy + 22, cx + 55, cy + 10),
            (cx - 28, cy - 34, cx - 8, cy - 4, cx + 15, cy + 34),
        ]:
            self.canvas.create_line(*pts, fill="#f8fafc", width=2,
                                    smooth=True)
        self.canvas.create_oval(cx - 86, cy - 64, cx + 86, cy + 64,
                                outline="#bae6fd", width=1)
        filter_x = min(w - 126, cx + halo + 46)
        self._draw_filter_stack(filter_x, cy - halo + 4)
        label_y = cy + halo + (4 if h >= 640 else -2)
        self.canvas.create_text(cx, label_y, text=L("central"), fill=INK,
                                font=("Segoe UI", 9, "bold"), width=280,
                                justify="center")
        if h >= 610:
            self.canvas.create_text(cx, label_y + 20, text=L("central_sub"),
                                    fill="#cbd5e1", font=("Segoe UI", 8),
                                    width=330, justify="center")

    def _draw_route_region(self, route: dict[str, Any], x: int, y: int,
                           w: int, h: int) -> None:
        rid = route.get("route_id", "")
        meta = self.registry.get(rid, {})
        color = meta.get("visualization_color") or "#94a3b8"
        status = str(route.get("status", "NOT_STARTED"))
        tag = f"route_{rid}"
        selected = rid == self.selected_route_id
        outline = "#f8fafc" if selected else color
        fill = _blend("#071421", _darken(color, 0.62), 0.42)
        if not self._draw_route_frame_asset(x, y, w, h, outline, tag):
            self._organic_region(x, y, w, h, fill, outline,
                                 3 if selected else 2, tag)

        # FIX 2026-06-06: icon_size se reduce en cajas estrechas para no pisar texto.
        max_icon = min(86, max(48, w // 4))  # antes: 86 fijo; ahora limitado por ancho
        icon_size = min(max_icon, max(54, h - 22))
        icon_cx = x + min(58, max(44, int(w * 0.21)))
        icon_cy = y + h // 2
        self.canvas.create_oval(icon_cx - icon_size // 2 - 10,
                                icon_cy - icon_size // 2 - 10,
                                icon_cx + icon_size // 2 + 10,
                                icon_cy + icon_size // 2 + 10,
                                fill=_darken(color, 0.82),
                                outline=_darken(color, 0.34), width=2,
                                tags=(tag,))
        if not self._draw_route_asset(rid, icon_cx, icon_cy, icon_size, tag):
            self.canvas.create_oval(icon_cx - icon_size // 2,
                                    icon_cy - icon_size // 2,
                                    icon_cx + icon_size // 2,
                                    icon_cy + icon_size // 2,
                                    fill="#071421", outline=color, width=1,
                                    tags=(tag,))
            self._draw_route_icon(rid, icon_cx, icon_cy, icon_size - 12,
                                  color, tag)

        status_color = self._status_color(status)
        self.canvas.create_oval(x + w - 31, y + 13, x + w - 15, y + 29,
                                fill=_darken(status_color, 0.65), outline="",
                                tags=(tag,))
        self.canvas.create_oval(x + w - 27, y + 17, x + w - 19, y + 25,
                                fill=status_color, outline="", tags=(tag,))

        text_x = x + min(104, max(92, int(w * 0.36)))
        text_w = max(94, w - (text_x - x) - 44)
        title_limit = 24 if w < 210 else 32
        self.canvas.create_text(text_x, y + 13, anchor="nw",
                                text=_short(route.get("route_name", rid),
                                            title_limit),
                                fill=INK, font=("Segoe UI", 8, "bold"),
                                width=text_w, tags=(tag,))
        self.canvas.create_text(text_x, y + 40, anchor="nw",
                                text=self._status_word(status),
                                fill="#cbd5e1", font=("Segoe UI", 7, "bold"),
                                width=text_w, tags=(tag,))
        score = _score(route.get("readiness_score"))
        if h >= 104:
            self.canvas.create_text(text_x, y + 59, anchor="nw",
                                    text=f"{score}/100",
                                    fill="#dbeafe", font=("Segoe UI", 7, "bold"),
                                    width=text_w, tags=(tag,))
        bar_x = text_x
        bar_y = y + h - 20
        bar_w = max(54, text_w)
        self.canvas.create_line(bar_x, bar_y, bar_x + bar_w, bar_y,
                                fill="#1b3554", width=4, tags=(tag,))
        try:
            pct = max(0.0, min(1.0, float(score) / 100.0))
        except Exception:
            pct = 0.0
        self.canvas.create_line(bar_x, bar_y, bar_x + bar_w * pct, bar_y,
                                fill=color, width=4, tags=(tag,))
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, route_id=rid: self._open_route(route_id))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _organic_region(self, x: int, y: int, w: int, h: int, fill: str,
                        outline: str, width: int, tag: str) -> None:
        points = [
            x + 18, y + 8, x + w - 26, y + 2, x + w - 6, y + 28,
            x + w - 16, y + h - 12, x + int(w * 0.55), y + h - 4,
            x + 20, y + h - 8, x + 4, y + int(h * 0.45),
        ]
        shadow = []
        for idx, value in enumerate(points):
            shadow.append(value + (4 if idx % 2 == 0 else 6))
        self.canvas.create_polygon(shadow, fill="#020817", outline="",
                                   smooth=True, tags=(tag,))
        glow = []
        for idx, value in enumerate(points):
            glow.append(value + (2 if idx % 2 == 0 else 2))
        self.canvas.create_polygon(glow, fill=_darken(outline, 0.82),
                                   outline="", smooth=True, tags=(tag,))
        self.canvas.create_polygon(points, fill=fill, outline=outline,
                                   width=width, smooth=True, tags=(tag,))
        self.canvas.create_line(x + 28, y + h - 12, x + w - 42, y + h - 16,
                                fill=_darken(outline, 0.50), width=1,
                                tags=(tag,))
        self.canvas.create_line(x + 26, y + 14, x + w - 48, y + 10,
                                fill=_brighten(outline, 0.28), width=1,
                                tags=(tag,))

    def _draw_central_scene(self, w: int, h: int) -> None:
        cx = w // 2
        cy = self._map_center_y(h)
        halo = max(66, min(126, int(h * 0.18)))
        # Halo and "image-like" tissue object.
        for radius, color in [(halo + 38, "#0a2542"),
                              (halo + 16, "#0d3357"),
                              (halo - 10, "#123e64")]:
            self.canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                                    fill=color, outline="")
        self.canvas.create_oval(cx - 78, cy - 58, cx + 78, cy + 58,
                                fill="#1d5a73", outline="#7dd3fc", width=2)
        self.canvas.create_oval(cx - 58, cy - 38, cx + 8, cy + 38,
                                fill="#e0a93b", outline="#fcd34d", width=2)
        self.canvas.create_oval(cx - 8, cy - 38, cx + 58, cy + 38,
                                fill="#cc5b45", outline="#fb7185", width=2)
        for dx, dy, color in [(-44, -12, "#ffe08a"), (-20, 20, "#f59e0b"),
                              (26, -18, "#fb7185"), (42, 19, "#fecaca")]:
            self.canvas.create_oval(cx + dx - 6, cy + dy - 6, cx + dx + 6,
                                    cy + dy + 6, fill=color, outline="")
        for pts in [
            (cx - 60, cy - 14, cx - 18, cy - 6, cx + 46, cy - 24),
            (cx - 56, cy + 16, cx - 10, cy + 23, cx + 58, cy + 10),
            (cx - 30, cy - 36, cx - 9, cy - 4, cx + 16, cy + 36),
        ]:
            self.canvas.create_line(*pts, fill="#f8fafc", width=2, smooth=True)
        self._draw_filter_stack(cx + halo - 22, cy - halo + 16)
        self.canvas.create_text(cx, cy + halo - 4, text=L("central"), fill=INK,
                                font=("Segoe UI", 11, "bold"), width=330,
                                justify="center")
        self.canvas.create_text(cx, cy + halo + 22, text=L("central_sub"), fill="#cbd5e1",
                                font=("Segoe UI", 8), width=360, justify="center")

    def _draw_filter_stack(self, x: int, y: int) -> None:
        labels = [(L("filter_data"), "#38bdf8"),
                  (L("filter_safety"), "#f59e0b"),
                  (L("filter_portfolio"), "#22c55e")]
        for idx, (label, color) in enumerate(labels):
            fy = y + idx * 52
            self.canvas.create_oval(x - 8, fy - 5, x + 90, fy + 45,
                                    fill="#06111f", outline="")
            self._draw_funnel(x, fy, 78, 34, color)
            self.canvas.create_text(x + 39, fy + 39, text=label, fill=color,
                                    font=("Segoe UI", 6, "bold"))

    def _draw_routes_around_center(self, w: int, h: int) -> None:
        cx = w // 2
        cy = self._map_center_y(h)
        if h < 620:
            self._draw_compact_route_orbit(w, h, cx, cy)
            return
        cw = 270
        ch = 104
        top_y = max(286, int(h * 0.47))
        mid_y = max(402, int(h * 0.66))
        bottom_y = min(h - ch - 52, max(420, int(h * 0.78)))
        positions = {
            "universal_targets": (40, top_y),
            "apa_normal_safety_gate": (62, mid_y),
            "imaging_tracers": (w - cw - 40, top_y),
            "theranostics": (w - cw - 62, mid_y),
            "peptide_hla": (w * 0.17 - cw / 2, bottom_y),
            "targeted_delivery": (w * 0.39 - cw / 2, bottom_y),
            "functional_silencing": (w * 0.61 - cw / 2, bottom_y),
            "experimental_feasibility": (w * 0.83 - cw / 2, bottom_y),
        }
        for rid, (x, y) in positions.items():
            route = self._route(rid)
            if not route:
                continue
            x = int(max(32, min(w - cw - 32, x)))
            y = int(max(242, min(h - ch - 48, y)))
            self.canvas.create_line(cx, cy, x + cw / 2, y + ch / 2,
                                    fill="#1e3a5f", width=2, smooth=True)
        for rid, (x, y) in positions.items():
            route = self._route(rid)
            if route:
                x = int(max(32, min(w - cw - 32, x)))
                y = int(max(242, min(h - ch - 48, y)))
                self._draw_route_card(route, x, y, cw, ch)
        self.canvas.create_text(cx, min(h - 48, cy + 118), text=L("route_hint"),
                                fill="#7dd3fc", font=("Segoe UI", 10, "bold"))

    def _map_center_y(self, h: int) -> int:
        if h < 620:
            return min(max(338, int(h * 0.68)), h - 118)
        return min(max(328, int(h * 0.58)), h - 140)

    def _draw_compact_route_orbit(self, w: int, h: int, cx: int, cy: int) -> None:
        rx = int(w * 0.38)
        ry = max(62, min(92, int(h * 0.16)))
        node_r = 34
        order = [
            ("universal_targets", -150),
            ("apa_normal_safety_gate", -118),
            ("imaging_tracers", -62),
            ("theranostics", -28),
            ("experimental_feasibility", 28),
            ("functional_silencing", 62),
            ("targeted_delivery", 118),
            ("peptide_hla", 150),
        ]
        import math
        for rid, degrees in order:
            route = self._route(rid)
            if not route:
                continue
            angle = math.radians(degrees)
            x = int(cx + rx * math.sin(angle))
            y = int(cy - ry * math.cos(angle))
            x = max(node_r + 28, min(w - node_r - 28, x))
            y = max(286, min(h - node_r - 46, y))
            self.canvas.create_line(cx, cy, x, y, fill="#1e3a5f",
                                    width=2, smooth=True)
        for rid, degrees in order:
            route = self._route(rid)
            if not route:
                continue
            meta = self.registry.get(rid, {})
            color = meta.get("visualization_color") or "#94a3b8"
            angle = math.radians(degrees)
            x = int(cx + rx * math.sin(angle))
            y = int(cy - ry * math.cos(angle))
            x = max(node_r + 28, min(w - node_r - 28, x))
            y = max(286, min(h - node_r - 46, y))
            self._draw_route_bubble(route, x, y, node_r, color)
        self.canvas.create_text(cx, min(h - 34, cy + 104), text=L("route_hint"),
                                fill="#7dd3fc", font=("Segoe UI", 9, "bold"))

    def _draw_route_bubble(self, route: dict[str, Any], cx: int, cy: int,
                           radius: int, color: str) -> None:
        rid = route.get("route_id", "")
        tag = f"route_{rid}"
        selected = rid == self.selected_route_id
        self.canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                                fill="#0d1729",
                                outline="#f8fafc" if selected else color,
                                width=3 if selected else 2,
                                tags=(tag,))
        self._draw_route_icon(rid, cx, cy, radius + 10, color, tag)
        self.canvas.create_oval(cx + radius - 14, cy - radius + 4,
                                cx + radius - 2, cy - radius + 16,
                                fill=self._status_color(str(route.get("status", ""))),
                                outline="", tags=(tag,))
        self.canvas.create_text(cx, cy + radius + 8, text=_short(route.get("route_name", rid), 26),
                                fill=INK, font=("Segoe UI", 7, "bold"),
                                width=150, justify="center", tags=(tag,))
        self.canvas.create_text(cx, cy + radius + 27,
                                text=f"{_score(route.get('readiness_score'))}/100",
                                fill=MUTED, font=("Segoe UI", 7),
                                tags=(tag,))
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, route_id=rid: self._open_route(route_id))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _draw_route_card(self, route: dict[str, Any], x: int, y: int,
                         w: int, h: int) -> None:
        rid = route.get("route_id", "")
        meta = self.registry.get(rid, {})
        color = meta.get("visualization_color") or "#94a3b8"
        status = str(route.get("status", "NOT_STARTED"))
        selected = rid == self.selected_route_id
        tag = f"route_{rid}"
        self._card(x, y, w, h, "#0d1729", "#f8fafc" if selected else "#31415f",
                   width=2 if selected else 1, tags=(tag,))
        self.canvas.create_rectangle(x, y, x + 12, y + h, fill=color,
                                     outline=color, tags=(tag,))
        self._draw_route_icon(rid, x + 52, y + 52, 58, color, tag)
        self.canvas.create_oval(x + w - 33, y + 12, x + w - 17, y + 28,
                                fill=self._status_color(status), outline="",
                                tags=(tag,))
        text_x = x + 92
        self.canvas.create_text(text_x, y + 10, anchor="nw",
                                text=_short(route.get("route_name", rid), 33),
                                fill=INK, font=("Segoe UI", 9, "bold"),
                                width=w - 125, tags=(tag,))
        self.canvas.create_text(text_x, y + 38, anchor="nw",
                                text=self._route_state_label(route, sep="|"),
                                fill="#dbeafe", font=("Segoe UI", 8, "bold"),
                                width=w - 110, tags=(tag,))
        counts = route.get("candidate_counts", {}) or {}
        blocker = route.get("main_blocker") or meta.get("notes") or ""
        self.canvas.create_text(text_x, y + 61, anchor="nw",
                                text=f"{counts.get('primary', 0)} primary | {_short(blocker, 52)}",
                                fill=MUTED, font=("Segoe UI", 7),
                                width=w - 105, tags=(tag,))
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, route_id=rid: self._open_route(route_id))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _asset_photo(self, asset_name: str, width: int, height: int,
                     tint: str | None = None, angle: float = 0.0) -> Any | None:
        if Image is None or ImageTk is None:
            return None
        filename = UI_ASSET_FILES.get(asset_name)
        if not filename:
            return None
        path = GENERATED_MAP_DIR / filename
        if not path.exists():
            return None
        key = ("ui", asset_name, int(width), int(height), tint or "",
               int(round(angle * 10)))
        try:
            if key not in self._photo_cache:
                im = Image.open(path).convert("RGBA")
                if tint:
                    im = self._tint_asset(im, tint)
                im = im.resize((max(1, int(width)), max(1, int(height))),
                               Image.Resampling.LANCZOS)
                if angle:
                    im = im.rotate(angle, expand=True,
                                   resample=Image.Resampling.BICUBIC)
                self._photo_cache[key] = ImageTk.PhotoImage(im)
            return self._photo_cache[key]
        except Exception:
            return None

    def _draw_ui_asset(self, asset_name: str, cx: int | float,
                       cy: int | float, width: int | float,
                       height: int | float, tags: tuple[str, ...] = (),
                       tint: str | None = None,
                       angle: float = 0.0) -> bool:
        photo = self._asset_photo(asset_name, int(width), int(height),
                                  tint=tint, angle=angle)
        if photo is None:
            return False
        self.canvas.create_image(cx, cy, image=photo, tags=tags)
        return True

    def _draw_route_frame_asset(self, x: int, y: int, w: int, h: int,
                                color: str, tag: str) -> bool:
        return self._draw_ui_asset("route_frame", x + w / 2, y + h / 2,
                                   w + 8, h + 6, tags=(tag,),
                                   tint=color)

    def _draw_flow_asset(self, cx: int, cy: int, tx: float, ty: float,
                         color: str) -> bool:
        dx = tx - cx
        dy = ty - cy
        length = max(140, int((dx * dx + dy * dy) ** 0.5))
        angle = math.degrees(math.atan2(dy, dx))
        asset_name = self._flow_asset_name(color)
        return self._draw_ui_asset(asset_name, (cx + tx) / 2, (cy + ty) / 2,
                                   length, max(74, int(length * 0.24)),
                                   angle=angle)

    def _flow_asset_name(self, color: str) -> str:
        r, g, b = _rgb(color)
        if max(r, g, b) - min(r, g, b) < 38:
            return "flow_gray"
        if g > r and g > b:
            return "flow_green"
        if r > 170 and g > 110 and b < 90:
            return "flow_amber"
        if r > 120 and b > 130:
            return "flow_purple"
        return "flow_cyan"

    def _tint_asset(self, image: Any, color: str) -> Any:
        target = _rgb(color)
        im = image.copy().convert("RGBA")
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                lum = max(r, g, b) / 255.0
                mix = 0.18 + 0.46 * lum
                nr = int(r * (1 - mix) + target[0] * mix)
                ng = int(g * (1 - mix) + target[1] * mix)
                nb = int(b * (1 - mix) + target[2] * mix)
                px[x, y] = (nr, ng, nb, a)
        return im

    def _draw_route_asset(self, rid: str, cx: int, cy: int, size: int,
                          tag: str) -> bool:
        filename = ROUTE_IMAGE_FILES.get(rid)
        if not filename:
            return False
        path = GENERATED_MAP_DIR / filename
        if not path.exists():
            return False
        key = (rid, int(size))
        try:
            if key not in self._photo_cache:
                if Image is not None and ImageTk is not None:
                    im = Image.open(path).convert("RGBA")
                    im = im.resize((int(size), int(size)), Image.Resampling.LANCZOS)
                    self._photo_cache[key] = ImageTk.PhotoImage(im)
                else:
                    photo = tk.PhotoImage(file=str(path))
                    factor = max(1, int(photo.width() / max(1, int(size))))
                    if factor > 1:
                        photo = photo.subsample(factor, factor)
                    self._photo_cache[key] = photo
            self.canvas.create_image(cx, cy, image=self._photo_cache[key],
                                     tags=(tag,))
            return True
        except Exception:
            return False

    def _draw_route_icon(self, rid: str, cx: int, cy: int, size: int,
                         color: str, tag: str) -> None:
        if rid == "universal_targets":
            self._icon_target(cx, cy, size, color, tag)
        elif rid == "apa_normal_safety_gate":
            self._icon_shield_funnel(cx, cy, size, color, tag)
        elif rid == "imaging_tracers":
            self._icon_magnifier(cx, cy, size, color, tag)
        elif rid == "theranostics":
            self._icon_bridge(cx, cy, size, color, tag)
        elif rid == "targeted_delivery":
            self._icon_delivery(cx, cy, size, color, tag)
        elif rid == "functional_silencing":
            self._icon_silencing(cx, cy, size, color, tag)
        elif rid == "peptide_hla":
            self._icon_hla_peptide(cx, cy, size, color, tag)
        elif rid == "experimental_feasibility":
            self._icon_feasibility(cx, cy, size, color, tag)
        else:
            self._icon_target(cx, cy, size, color, tag)

    def _icon_target(self, cx: int, cy: int, s: int, color: str, tag: str) -> None:
        for r, outline in [(s // 2, color), (s // 3, "#f8fafc"), (s // 6, color)]:
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                    outline=outline, width=2, tags=(tag,))
        self.canvas.create_line(cx - s // 2, cy, cx + s // 2, cy,
                                fill=color, width=2, tags=(tag,))
        self.canvas.create_line(cx, cy - s // 2, cx, cy + s // 2,
                                fill=color, width=2, tags=(tag,))

    def _icon_shield_funnel(self, cx: int, cy: int, s: int, color: str,
                            tag: str) -> None:
        self.canvas.create_polygon(cx - 24, cy - 25, cx + 24, cy - 25,
                                   cx + 18, cy + 10, cx, cy + 28,
                                   cx - 18, cy + 10,
                                   fill="#10243a", outline=color, width=2,
                                   tags=(tag,))
        self._draw_funnel(cx - 19, cy - 12, 38, 24, color, tags=(tag,))
        self.canvas.create_line(cx - 10, cy + 15, cx - 1, cy + 24,
                                cx + 14, cy + 2, fill="#22c55e",
                                width=3, smooth=True, tags=(tag,))

    def _icon_magnifier(self, cx: int, cy: int, s: int, color: str,
                        tag: str) -> None:
        self.canvas.create_oval(cx - 22, cy - 22, cx + 18, cy + 18,
                                outline=color, width=4, tags=(tag,))
        self.canvas.create_line(cx + 13, cy + 13, cx + 30, cy + 30,
                                fill=color, width=5, tags=(tag,))
        self.canvas.create_oval(cx - 7, cy - 7, cx + 7, cy + 7,
                                fill="#f59e0b", outline="#fcd34d",
                                tags=(tag,))

    def _icon_bridge(self, cx: int, cy: int, s: int, color: str,
                     tag: str) -> None:
        self.canvas.create_arc(cx - 30, cy - 8, cx + 30, cy + 42,
                               start=0, extent=180, outline=color,
                               width=4, style="arc", tags=(tag,))
        for dx in (-22, -8, 8, 22):
            self.canvas.create_line(cx + dx, cy + 16, cx + dx, cy + 34,
                                    fill="#dbeafe", width=2, tags=(tag,))
        self.canvas.create_text(cx - 17, cy - 18, text="DX", fill="#7dd3fc",
                                font=("Segoe UI", 8, "bold"), tags=(tag,))
        self.canvas.create_text(cx + 18, cy - 18, text="TX", fill="#f0abfc",
                                font=("Segoe UI", 8, "bold"), tags=(tag,))

    def _icon_delivery(self, cx: int, cy: int, s: int, color: str,
                       tag: str) -> None:
        self.canvas.create_oval(cx - 25, cy - 11, cx + 22, cy + 11,
                                fill="#13263f", outline=color, width=2,
                                tags=(tag,))
        self.canvas.create_polygon(cx + 22, cy - 11, cx + 35, cy,
                                   cx + 22, cy + 11, fill=color,
                                   outline=color, tags=(tag,))
        for dx in (-13, 0, 13):
            self.canvas.create_oval(cx + dx - 4, cy - 4, cx + dx + 4,
                                    cy + 4, fill="#f8fafc", outline="",
                                    tags=(tag,))
        self.canvas.create_line(cx - 34, cy, cx - 48, cy - 8,
                                fill="#7dd3fc", width=2, tags=(tag,))
        self.canvas.create_line(cx - 34, cy, cx - 48, cy + 8,
                                fill="#7dd3fc", width=2, tags=(tag,))

    def _icon_silencing(self, cx: int, cy: int, s: int, color: str,
                        tag: str) -> None:
        points = []
        for i in range(0, 52, 4):
            x = cx - 26 + i
            y = cy + (10 if (i // 4) % 2 == 0 else -10)
            points.extend([x, y])
        self.canvas.create_line(*points, fill=color, width=3, smooth=True,
                                tags=(tag,))
        self.canvas.create_line(cx + 13, cy - 23, cx + 33, cy - 3,
                                fill="#ef4444", width=4, tags=(tag,))
        self.canvas.create_line(cx + 33, cy - 23, cx + 13, cy - 3,
                                fill="#ef4444", width=4, tags=(tag,))

    def _icon_hla_peptide(self, cx: int, cy: int, s: int, color: str,
                          tag: str) -> None:
        self.canvas.create_arc(cx - 28, cy - 5, cx + 28, cy + 32,
                               start=180, extent=180, outline=color,
                               width=4, style="arc", tags=(tag,))
        for i, dx in enumerate([-24, -16, -8, 0, 8, 16, 24]):
            fill = "#fbbf24" if i == 3 else "#dbeafe"
            self.canvas.create_oval(cx + dx - 4, cy - 18, cx + dx + 4,
                                    cy - 10, fill=fill, outline="",
                                    tags=(tag,))
        self.canvas.create_line(cx - 27, cy - 14, cx + 27, cy - 14,
                                fill="#dbeafe", width=2, tags=(tag,))
        self.canvas.create_text(cx, cy + 25, text="HLA?", fill="#f59e0b",
                                font=("Segoe UI", 8, "bold"), tags=(tag,))

    def _icon_feasibility(self, cx: int, cy: int, s: int, color: str,
                          tag: str) -> None:
        self.canvas.create_rectangle(cx - 19, cy - 24, cx + 19, cy + 28,
                                     fill="#10243a", outline=color, width=2,
                                     tags=(tag,))
        self.canvas.create_rectangle(cx - 10, cy - 30, cx + 10, cy - 20,
                                     fill=color, outline=color, tags=(tag,))
        for i, yy in enumerate([cy - 8, cy + 4, cy + 16]):
            self.canvas.create_line(cx - 10, yy, cx + 11, yy,
                                    fill="#dbeafe", width=2, tags=(tag,))
            self.canvas.create_oval(cx - 15, yy - 3, cx - 9, yy + 3,
                                    fill="#22c55e" if i == 0 else "#f59e0b",
                                    outline="", tags=(tag,))

    def _draw_funnel(self, x: int, y: int, w: int, h: int, color: str,
                     tags: tuple[str, ...] = ()) -> None:
        self.canvas.create_polygon(x, y, x + w, y, x + int(w * 0.58),
                                   y + int(h * 0.58), x + int(w * 0.58),
                                   y + h, x + int(w * 0.42), y + h,
                                   x + int(w * 0.42), y + int(h * 0.58),
                                   fill="#0b1728", outline=color,
                                   width=2, tags=tags)
        self.canvas.create_line(x + 7, y + 7, x + w - 7, y + 7,
                                fill="#dbeafe", width=1, tags=tags)

    def _draw_footer_answer_bar(self, w: int, h: int) -> None:
        items = [L("footer_1"), L("footer_2"), L("footer_3"), L("footer_4"), L("footer_5")]
        y = h - 40
        gap = 8
        bw = max(128, int((w - 68 - gap * 4) / 5))
        x = 34
        for i, item in enumerate(items, start=1):
            self.canvas.create_text(x, y, anchor="nw", text=f"{i}. {item}",
                                    fill="#cbd5e1", font=("Segoe UI", 8, "bold"),
                                    width=bw)
            x += bw + gap

    def _draw_route_screen_legacy(self, w: int, h: int) -> None:
        route = self._route(self.selected_route_id)
        if route is None:
            self.view = "map"
            self._draw_map_screen(w, h)
            return
        rid = route.get("route_id", "")
        meta = self.registry.get(rid, {})
        color = meta.get("visualization_color") or CYAN
        self._draw_text_action(34, 28, "← volver al flujo", "back")
        title, subtitle = _flow_label(
            rid, (_short(route.get("route_name", rid), 26), "")
        )
        self.canvas.create_text(34, 78, anchor="nw",
                                text=f"PROCESO DE RUTA · {title}",
                                fill=color, font=("Segoe UI", 17, "bold"),
                                width=w - 80)
        self.canvas.create_text(34, 108, anchor="nw",
                                text=subtitle or "hipotesis computacional",
                                fill="#cbd5e1", font=("Segoe UI", 10, "bold"),
                                width=w - 80)
        self.canvas.create_text(34, 132, anchor="nw",
                                text=L("map_not_validation"),
                                fill="#facc15", font=("Segoe UI", 8, "bold"),
                                width=w - 80)

        icon_x, icon_y = 116, 252
        self.canvas.create_oval(icon_x - 72, icon_y - 72, icon_x + 72,
                                icon_y + 72, fill="#000000", outline=color,
                                width=3)
        if not self._draw_route_asset(rid, icon_x, icon_y - 10, 78, "branch_icon"):
            self._draw_route_icon(rid, icon_x, icon_y - 8, 58, color, "branch_icon")
        self.canvas.create_text(icon_x, icon_y + 48,
                                text=f"{_score(route.get('readiness_score'))}/100",
                                fill=INK, font=("Segoe UI", 18, "bold"))
        self.canvas.create_text(icon_x, icon_y + 72,
                                text=self._status_word(str(route.get("status", ""))),
                                fill=MUTED, font=("Segoe UI", 8, "bold"))

        start_x = 260
        end_x = w - 70
        y = 230
        steps = [
            ("1", "Entrada", "prediccion in silico"),
            ("2", "Evidencia", self._route_evidence_label(route, meta)),
            ("3", "Bloqueador", _short(route.get("main_blocker") or meta.get("notes") or "-", 46)),
            ("4", "Siguiente", _short(route.get("next_action") or "revision experta", 46)),
        ]
        gap = (end_x - start_x) / max(1, len(steps) - 1)
        self.canvas.create_line(start_x, y, end_x, y, fill="#164266",
                                width=3, arrow="last", arrowshape=(14, 16, 6))
        for idx, (num, label, detail) in enumerate(steps):
            x = int(start_x + idx * gap)
            fill = color if idx <= 1 else (AMBER if idx == 2 else GREEN)
            self.canvas.create_oval(x - 22, y - 22, x + 22, y + 22,
                                    fill="#000000", outline=fill, width=2)
            self.canvas.create_text(x, y, text=num, fill=INK,
                                    font=("Segoe UI", 10, "bold"))
            self.canvas.create_text(x, y + 36, text=label, fill=fill,
                                    font=("Segoe UI", 10, "bold"),
                                    width=max(110, int(gap) - 18),
                                    justify="center")
            self.canvas.create_text(x, y + 60, text=detail, fill="#cbd5e1",
                                    font=("Segoe UI", 8),
                                    width=max(130, int(gap) - 12),
                                    justify="center")

        detail_y = min(h - 155, 386)
        self._draw_route_process_notes(34, detail_y, w - 68, route, meta, color)

    def _draw_text_action(self, x: int, y: int, label: str, action: str) -> None:
        tag = f"action_{action}"
        self.canvas.create_text(x, y, anchor="nw", text=label,
                                fill="#7dd3fc", font=("Segoe UI", 10, "bold"),
                                tags=(tag,))
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, name=action: self._run_action(name))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _route_evidence_label(self, route: dict[str, Any], meta: dict[str, Any]) -> str:
        rid = str(route.get("route_id", ""))
        if _lang() == "en":
            if rid == "molecular_concept_constructor":
                return "abstract archetypes"
            if rid == "diagnostic_stratification":
                return "steroid fingerprint"
            if rid == "neoantigen_catalog":
                return "real-sequence windows"
            if rid in {"peptide_hla", "apa_immunopeptidome_signature"}:
                return "requires APA immunopeptidomics"
            if rid in {"universal_targets", "apa_normal_safety_gate"}:
                return "compare APA vs normal adrenal"
            if rid in {"imaging_tracers", "targeted_delivery"}:
                return "selective localization"
            return "safety + feasibility"
        if rid == "molecular_concept_constructor":
            return "arquetipos abstractos"
        if rid == "diagnostic_stratification":
            return "huella esteroidea"
        if rid == "neoantigen_catalog":
            return "ventanas de secuencia real"
        if rid in {"peptide_hla", "apa_immunopeptidome_signature"}:
            return "requiere inmunopeptidomica APA"
        if rid in {"universal_targets", "apa_normal_safety_gate"}:
            return "comparar APA vs adrenal normal"
        if rid in {"imaging_tracers", "targeted_delivery"}:
            return "localizacion selectiva"
        return "seguridad + factibilidad"

    def _draw_route_process_notes(self, x: int, y: int, w: int,
                                  route: dict[str, Any],
                                  meta: dict[str, Any], color: str) -> None:
        counts = route.get("candidate_counts", {}) or {}
        safety = route.get("safety", {}) or {}
        lines = [
            ("Estado", self._status_word(str(route.get("status", "")))),
            ("Candidatos", f"{counts.get('primary', 0)} primarios / {counts.get('generated', 0)} generados"),
            ("Off-target sub-gate", f"verde {safety.get('green', 0)} · ambar {safety.get('amber', 0)} · rojo {safety.get('red', 0)} (NO = candidato seguro)"),
            ("Validacion", _short(route.get("validation_requirement") or "revision experta pendiente", 86)),
        ]
        col_w = max(160, int(w / len(lines)))
        for idx, (label, value) in enumerate(lines):
            xx = x + idx * col_w
            self.canvas.create_line(xx, y, xx + col_w - 22, y,
                                    fill=color if idx == 0 else "#1e3a5f",
                                    width=2)
            self.canvas.create_text(xx, y + 14, anchor="nw", text=label,
                                    fill=color, font=("Segoe UI", 9, "bold"),
                                    width=col_w - 24)
            self.canvas.create_text(xx, y + 40, anchor="nw", text=value,
                                    fill="#dbeafe", font=("Segoe UI", 8),
                                    width=col_w - 24)

    def _draw_route_screen(self, w: int, h: int) -> None:
        route = self._route(self.selected_route_id)
        if route is None:
            self.view = "map"
            self._draw_map_screen(w, h)
            return

        rid = str(route.get("route_id", ""))
        meta = self.registry.get(rid, {})
        color = meta.get("visualization_color") or CYAN
        title, subtitle = _flow_label(
            rid, (_short(route.get("route_name", rid), 26), "")
        )

        self._draw_text_action(34, 26, L("route_back_flow"), "back")
        self.canvas.create_text(
            34, 72, anchor="nw",
            text=f"{L('route_process_title')} - {title}",
            fill=color, font=("Segoe UI", 17, "bold"),
            width=w - 80,
        )
        self.canvas.create_text(
            34, 102, anchor="nw",
            text=subtitle or L("route_default_subtitle"),
            fill="#cbd5e1", font=("Segoe UI", 10, "bold"),
            width=w - 80,
        )
        self.canvas.create_text(
            34, 126, anchor="nw",
            text=L("map_insilico_signal"),
            fill="#facc15", font=("Segoe UI", 8, "bold"),
            width=w - 80,
        )

        icon_x, icon_y = 120, 242
        self.canvas.create_oval(
            icon_x - 80, icon_y - 80, icon_x + 80, icon_y + 80,
            fill="#000000", outline=color, width=3,
        )
        if not self._draw_route_asset(rid, icon_x, icon_y - 20, 78, "branch_icon"):
            self._draw_route_icon(rid, icon_x, icon_y - 18, 60, color, "branch_icon")
        self.canvas.create_text(
            icon_x, icon_y + 44,
            text=f"{_score(route.get('readiness_score'))}/100",
            fill=INK, font=("Segoe UI", 20, "bold"),
        )
        self.canvas.create_text(
            icon_x, icon_y + 66,
            text=self._status_word(str(route.get("status", ""))),
            fill=MUTED, font=("Segoe UI", 9, "bold"),
        )

        self._draw_route_step_flow(250, 224, w - 390, route, meta, color)
        # Layout robusto: los BOTONES van SIEMPRE anclados al fondo (visibles en
        # cualquier alto de ventana) y el panel se ajusta por encima sin colisionar.
        action_y = max(icon_y + 100, h - 52)
        max_bottom = action_y - 12
        # El panel arranca SIEMPRE debajo del circulo del icono (radio 80) para no
        # solaparlo, y se ajusta hacia abajo si hay espacio.
        circle_bottom = icon_y + 80
        panel_y = max(circle_bottom + 14, min(370, max_bottom - 176))
        self._draw_route_decision_panel(34, panel_y, w - 68, route, meta, color,
                                        max_bottom=max_bottom)
        self._draw_route_action_bar(34, action_y, w - 68, route, color)

    def _draw_route_step_flow(self, x: int, y: int, w: int,
                              route: dict[str, Any],
                              meta: dict[str, Any], color: str) -> None:
        safe_w = max(520, w)
        start_x = x
        end_x = x + safe_w
        rid = str(route.get("route_id", ""))
        guidance = get_guidance(rid)
        steps = [
            ("1", L("route_step_input"), L("route_detail_prediction")),
            ("2", L("route_step_evidence"), self._route_evidence_label(route, meta)),
            ("3", L("route_step_blocker"), _short(str(guidance.get("que_falta") or route.get("main_blocker") or meta.get("notes") or "-").replace("_", " "), 64)),
            ("4", L("route_step_output"), _short(str(guidance.get("accion_segura") or route.get("next_action") or L("route_expert_review_pending")), 64)),
        ]
        gap = (end_x - start_x) / max(1, len(steps) - 1)
        self.canvas.create_line(
            start_x, y, end_x, y,
            fill="#164266", width=3, arrow="last", arrowshape=(14, 16, 6),
        )
        for idx, (num, label, detail) in enumerate(steps):
            cx = int(start_x + idx * gap)
            fill = color if idx <= 1 else (AMBER if idx == 2 else GREEN)
            text_w = max(150, min(250, int(gap) - 18))
            self.canvas.create_oval(
                cx - 24, y - 24, cx + 24, y + 24,
                fill="#000000", outline=fill, width=2,
            )
            self.canvas.create_text(
                cx, y, text=num, fill=INK, font=("Segoe UI", 12, "bold")
            )
            self.canvas.create_text(
                cx, y + 40, text=label, fill=fill,
                font=("Segoe UI", 11, "bold"), width=text_w, justify="center",
            )
            self.canvas.create_text(
                cx, y + 62, text=detail, fill="#cbd5e1",
                font=("Segoe UI", 9), width=text_w, justify="center",
            )

    def _draw_route_decision_panel(self, x: int, y: int, w: int,
                                   route: dict[str, Any],
                                   meta: dict[str, Any], color: str,
                                   max_bottom: int | None = None) -> None:
        rid = str(route.get("route_id", ""))
        guidance = get_guidance(rid)
        counts = route.get("candidate_counts", {}) or {}
        safety = route.get("safety", {}) or {}
        blocker = guidance.get("que_falta") or route.get("main_blocker") or meta.get("notes") or L("route_no_blocker")
        next_action = guidance.get("accion_segura") or route.get("next_action") or L("route_expert_review_pending")
        status = self._status_word(str(route.get("status", "")))
        candidate_text = f"{counts.get('primary', 0)} {L('route_primary')} / {counts.get('generated', 0)} {L('route_generated')}"
        safety_text = f"{L('route_green')} {safety.get('green', 0)} | {L('route_amber')} {safety.get('amber', 0)} | {L('route_red')} {safety.get('red', 0)}"

        # El panel termina por encima de la barra de botones (max_bottom). Si no se
        # pasa, cae al comportamiento previo. Nunca colisiona con los botones.
        ch = max(self.canvas.winfo_height(), 470)
        limit = max_bottom if max_bottom is not None else (ch - 86)
        panel_h = int(max(70, min(176, limit - y)))
        self.canvas.create_rectangle(x, y, x + w, y + panel_h,
                                     fill="#020617", outline="#1e3a5f", width=1)
        self.canvas.create_line(x, y, x + w, y, fill=color, width=3)
        self.canvas.create_text(
            x + 16, y + 12, anchor="nw", text=L("map_route_decision"),
            fill=color, font=("Segoe UI", 11, "bold"),
        )

        col_w = max(210, int((w - 44) / 3))
        columns = [
            (L("route_col_meaning"), guidance.get("que_significa") or ROUTE_DECISION_TEXT.get(rid, L("route_exploratory_review"))),
            (L("route_col_missing"), _short(str(blocker).replace("_", " "), 200)),
            (L("route_col_safe_action"), _short(str(next_action), 200)),
        ]
        for idx, (label, body) in enumerate(columns):
            xx = x + 16 + idx * col_w
            self.canvas.create_text(
                xx, y + 40, anchor="nw", text=label,
                fill="#93c5fd", font=("Segoe UI", 9, "bold"),
                width=col_w - 18,
            )
            self.canvas.create_text(
                xx, y + 60, anchor="nw", text=body,
                fill="#e2e8f0", font=("Segoe UI", 9),
                width=col_w - 18,
            )

        stat_y = y + panel_h - 22
        self.canvas.create_text(
            x + 16, stat_y, anchor="nw",
            text=f"{L('route_status_label')}: {status}     {L('route_candidates_label')}: {candidate_text}     Off-target sub-gate: {safety_text}",
            fill="#94a3b8", font=("Segoe UI", 9),
            width=w - 32,
        )

    def _draw_route_action_bar(self, x: int, y: int, w: int,
                               route: dict[str, Any], color: str) -> None:
        rid = str(route.get("route_id", ""))
        module_label, target = ROUTE_MODULE_ACTIONS.get(
            rid, (L("route_fallback_review"), "experts")
        )
        module_label = _route_action_label(module_label)
        exec_label = L("route_btn_run_steps") if (
            rid in ROUTE_EXEC_STEPS or rid in ROUTE_EXEC_ALIASES
        ) else L("route_btn_checklist")
        buttons = [(f"▶ {exec_label}", "exec", rid, GREEN)]
        buttons += [
            (module_label, "navigate", target, color),
            (L("route_btn_stop_go"), "ladder", rid, AMBER),
            (L("route_btn_update_map"), "action", "refresh", "#38bdf8"),
            (L("route_btn_back_flow"), "action", "back", "#94a3b8"),
        ]
        n = len(buttons)
        gap = 12
        bw = min(260, max(150, int((w - gap * (n - 1)) / n)))
        total = bw * n + gap * (n - 1)
        start = x + max(0, int((w - total) / 2))
        for idx, (label, mode, value, accent) in enumerate(buttons):
            self._draw_route_button(start + idx * (bw + gap), y, bw, 38,
                                    label, mode, value, accent)

    def _draw_route_button(self, x: int, y: int, w: int, h: int,
                           label: str, mode: str, value: str,
                           color: str) -> None:
        tag = f"route_btn_{mode}_{value}"
        self.canvas.create_rectangle(
            x, y, x + w, y + h,
            fill="#071421", outline=color, width=2, tags=(tag,),
        )
        self.canvas.create_oval(x + 12, y + h / 2 - 4, x + 20,
                                y + h / 2 + 4, fill=color, outline="",
                                tags=(tag,))
        self.canvas.create_text(
            x + 30, y + h / 2, anchor="w", text=label,
            fill="#e0f2fe", font=("Segoe UI", 9, "bold"),
            width=w - 40, tags=(tag,),
        )
        if mode == "navigate":
            self.canvas.tag_bind(tag, "<Button-1>",
                                 lambda _event, target=value: self._navigate(target))
        elif mode == "exec":
            self.canvas.tag_bind(tag, "<Button-1>",
                                 lambda _event, rid=value: self._open_process_center(rid))
        elif mode == "ladder":
            self.canvas.tag_bind(tag, "<Button-1>",
                                 lambda _event, rid=value: self._open_validation_ladder(rid))
        else:
            self.canvas.tag_bind(tag, "<Button-1>",
                                 lambda _event, action=value: self._run_action(action))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _info_box(self, x: int, y: int, w: int, h: int, title: str,
                  body: Any, accent: str) -> None:
        self._card(x, y, w, h, "#0d1729", "#293b5a")
        self.canvas.create_rectangle(x, y, x + 7, y + h, fill=accent, outline=accent)
        self.canvas.create_text(x + 18, y + 12, anchor="nw", text=title,
                                fill=accent, font=("Segoe UI", 10, "bold"),
                                width=w - 30)
        self.canvas.create_text(x + 18, y + 38, anchor="nw",
                                text=str(body), fill=INK, font=("Segoe UI", 9),
                                width=w - 30)

    def _draw_changes(self, w: int, h: int) -> None:
        y = h - 104
        self._card(34, y, w - 68, 70, "#0b1728", "#23324c")
        self.canvas.create_text(52, y + 10, anchor="nw", text=L("changes"),
                                fill=CYAN, font=("Segoe UI", 10, "bold"))
        lines: list[str] = []
        if isinstance(self.diff, dict):
            for key in ("promoted", "demoted", "score_changes", "new_blockers",
                        "branches_advanced", "branches_stalled"):
                items = self.diff.get(key, [])
                if items:
                    lines.append(f"{key}: {items[:3]}")
        self.canvas.create_text(52, y + 34, anchor="nw",
                                text=" | ".join(lines) if lines else L("no_changes"),
                                fill="#dbe4f0", font=("Segoe UI", 8),
                                width=w - 104)

    # Small primitives ------------------------------------------------------
    def _card(self, x: int | float, y: int | float, w: int | float, h: int | float,
              fill: str, outline: str, width: int = 1,
              tags: tuple[str, ...] = ()) -> None:
        x2, y2 = x + w, y + h
        self.canvas.create_rectangle(x + 5, y, x2 - 5, y2, fill=fill,
                                     outline=outline, width=width, tags=tags)
        self.canvas.create_rectangle(x, y + 5, x2, y2 - 5, fill=fill,
                                     outline=outline, width=width, tags=tags)
        for ox, oy in ((0, 0), (w - 10, 0), (0, h - 10), (w - 10, h - 10)):
            self.canvas.create_oval(x + ox, y + oy, x + ox + 10, y + oy + 10,
                                    fill=fill, outline=outline, width=width,
                                    tags=tags)

    def _draw_action_button(self, x: int, y: int, w: int, h: int,
                            label: str, action: str) -> None:
        tag = f"action_{action}"
        if not self._draw_ui_asset("route_frame", x + w / 2, y + h / 2,
                                   w + 18, h + 16, tags=(tag,),
                                   tint=CYAN):
            self.canvas.create_rectangle(x + 3, y + 4, x + w + 3, y + h + 4,
                                         fill="#020817", outline="",
                                         tags=(tag,))
            self._card(x, y, w, h, "#071421", "#305371", tags=(tag,))
        self.canvas.create_oval(x + 10, y + h / 2 - 3, x + 16,
                                y + h / 2 + 3, fill=CYAN, outline="",
                                tags=(tag,))
        self.canvas.create_text(x + w / 2 + 7, y + h / 2, text=label,
                                fill="#dbeafe", font=("Segoe UI", 8, "bold"),
                                tags=(tag,))
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, name=action: self._run_action(name))
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _draw_top_actions(self, w: int) -> None:
        buttons = [("reload", L("reload"), 72), ("refresh", L("refresh"), 78)]
        if self.allow_focus:
            buttons.append(("focus", L("focus"), 92))
        total = sum(item[2] for item in buttons) + 8 * (len(buttons) - 1)
        x = w - total - 30
        for action, label, bw in buttons:
            self._draw_action_button(x, 26, bw, 30, label, action)
            x += bw + 8

    def _run_action(self, action: str) -> None:
        if action == "reload":
            self.refresh_from_disk(False)
        elif action == "refresh":
            if self.refresh_from_builder():
                self._toast("Mapa actualizado")
        elif action == "home":
            self._navigate("home")
        elif action == "close":
            try:
                self.winfo_toplevel().destroy()
            except Exception:
                pass
        elif action == "back":
            self.view = "map"
            self._draw()
        elif action == "focus":
            self._open_focus_window()

    def _navigate(self, target: str) -> None:
        if callable(self.navigate):
            self.navigate(target)

    def _open_focus_window(self) -> None:
        top = tk.Toplevel(self)
        top.title("CONN-CURE v2 - Focus Map")
        top.configure(bg="#000000")
        try:
            top.state("zoomed")
        except Exception:
            try:
                top.attributes("-fullscreen", True)
            except Exception:
                top.geometry("1280x760")
        top.bind("<Escape>", lambda _event: top.destroy())
        panel = DiscoveryMapPanel(top, allow_focus=False, navigate=self.navigate)
        panel.status = copy.deepcopy(self.status)
        panel.registry = copy.deepcopy(self.registry)
        panel.diff = copy.deepcopy(self.diff)
        panel.selected_route_id = self.selected_route_id
        panel.view = self.view
        panel._draw()

    def _open_validation_ladder(self, route_id: str) -> None:
        """Show the localized STOP/GO ladder for a route."""
        top = tk.Toplevel(self)
        top.title(f"{L('route_ladder_title')} - {route_id}")
        top.configure(bg="#0b1220")
        top.geometry("780x560")

        tk.Label(
            top, text=L("route_ladder_title"), bg="#0b1220", fg="#facc15",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", padx=14, pady=(12, 4))

        body = tk.Frame(top, bg="#0b1220")
        body.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        text = tk.Text(
            body, wrap="word", bg="#020617", fg="#e2e8f0",
            insertbackground="#e2e8f0", relief="flat",
            font=("Consolas", 10)
        )
        scroll = tk.Scrollbar(body, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.insert("end", format_ladder(route_id, english=(_lang() == "en")))
        text.configure(state="disabled")
        scroll.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)

    def _open_process_center(self, route_id: str) -> None:
        """Ventana ejecutable: corre los pasos computacionales de la ruta.

        Cada paso lanza un subprocess (modulo `python -m` o script con cwd) en un
        hilo y muestra la salida en vivo (sin congelar la GUI). Botones con icono
        PNG a color. Tras correr -> 'Actualizar mapa'. Senal in silico, no validacion.
        """
        steps = ROUTE_EXEC_STEPS.get(route_id, [])
        note = _route_exec_note(route_id)
        # Modalidad sin motor propio -> usa los pasos de la ruta-alias (no placebo).
        alias = ROUTE_EXEC_ALIASES.get(route_id)
        if not steps and alias:
            steps = ROUTE_EXEC_STEPS.get(alias, [])
            alias_label = get_guidance(alias).get("titulo", alias)
            note = (L("route_alias_note").format(alias=alias_label) + " " + note).strip()
        project_root = Path(__file__).resolve().parents[1]
        icons_dir = project_root / "gui" / "assets" / "icons"
        top = tk.Toplevel(self)
        top.title(f"{L('route_window_title')} - {route_id}")
        top.configure(bg="#0b1220")
        top.geometry("900x640")

        self._pc_icons: list = []
        try:
            from PIL import Image, ImageTk  # type: ignore
        except Exception:
            Image = ImageTk = None  # type: ignore

        def icon(name: str):
            if ImageTk is None:
                return None
            p = icons_dir / f"{name}.png"
            if not p.exists():
                return None
            try:
                ph = ImageTk.PhotoImage(Image.open(p))
                self._pc_icons.append(ph)
                return ph
            except Exception:
                return None

        g = get_guidance(route_id)
        tk.Label(top, text=f"\U0001F9ED  {g['titulo'].upper()}", bg="#0b1220",
                 fg="#a78bfa", font=("Segoe UI", 14, "bold")).pack(
                     anchor="w", padx=14, pady=(12, 0))
        tk.Label(top, text=f"{g['etapa_actual']}  ·  {g['tipo_ruta']}",
                 bg="#0b1220", fg="#7dd3fc", font=("Segoe UI", 9, "bold")).pack(
                     anchor="w", padx=14)
        tk.Label(top, text=note or L("route_signal_note"),
                 bg="#0b1220", fg="#94a3b8", font=("Segoe UI", 8),
                 wraplength=860, justify="left").pack(anchor="w", padx=14, pady=(0, 4))

        btns = tk.Frame(top, bg="#0b1220")
        btns.pack(fill="x", padx=14, pady=8)
        out = tk.Text(top, bg="#020617", fg="#d1fae5", insertbackground="#d1fae5",
                      font=("Consolas", 9), height=18, wrap="word", relief="flat")
        out.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        briefing = (
            f"{L('route_col_meaning').upper()}:\n  {g['que_significa']}\n\n"
            f"{L('route_col_missing').upper()}:\n  {g['que_falta']}\n\n"
            f"{L('route_col_why').upper()}:\n  {g['por_que_importa']}\n\n"
            f"{L('route_col_how').upper()}:\n"
            + "".join(f"  {i}. {p}\n" for i, p in enumerate(g["como_cumplirlo"], 1))
            + f"\n{L('route_col_safe_action').upper()}:\n  {g['accion_segura']}\n\n"
            f"({L('route_pick_prompt')})\n"
        )
        out.insert("end", briefing)
        out.configure(state="disabled")

        state = {"running": False}
        step_buttons: list[tk.Button] = []

        def append(text: str) -> None:
            out.configure(state="normal")
            out.insert("end", text)
            out.see("end")
            out.configure(state="disabled")

        def _external_script_missing_message(script: Path) -> str:
            try:
                import gui.i18n as _i18n
                english = _i18n.is_english()
            except Exception:
                english = False
            if english:
                return (
                    "\n[notice] This local tool is not included in the auditable package:\n"
                    f"  {script}\n"
                    "This button depends on the sibling repo IP_REGISTROS on your PC. "
                    "The auditable ZIP keeps the GUI/docs/tests, but not that local tool.\n"
                )
            return (
                "\n[aviso] Esta herramienta local no está incluida en el paquete auditable:\n"
                f"  {script}\n"
                "Este botón depende del repo hermano IP_REGISTROS en tu PC. "
                "El ZIP auditable conserva la GUI/docs/tests, pero no incluye esa herramienta local.\n"
            )

        def run(step: dict) -> None:
            if state["running"]:
                return
            kind = step.get("kind", "module")
            if kind == "module":
                cmd = [sys.executable, "-u", "-m", step["target"], *step.get("args", [])]
                cwd = str(project_root)
                shown = f"python -m {step['target']}"
            else:  # script con ruta + cwd (p.ej. Risk Calibration en IP_REGISTROS)
                script = (project_root / step["target"]).resolve()
                cwd = str((project_root / step.get("cwd", ".")).resolve())
                if not script.exists():
                    append(_external_script_missing_message(script))
                    return
                cmd = [sys.executable, "-u", str(script)]
                shown = f"python {script.name}  (cwd={cwd})"
            state["running"] = True
            for b in step_buttons:
                b.configure(state="disabled")
            append(f"\n$ {shown}\n")
            q: "queue.Queue" = queue.Queue()

            def worker() -> None:
                try:
                    env = dict(os.environ)
                    env["PYTHONIOENCODING"] = "utf-8"
                    env["PYTHONPATH"] = str(project_root)
                    env["CONN_CURE_LANG"] = _lang()
                    kwargs: dict[str, Any] = dict(
                        cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace", env=env)
                    flag = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    if flag:
                        kwargs["creationflags"] = flag
                    proc = subprocess.Popen(cmd, **kwargs)
                    assert proc.stdout is not None
                    for line in proc.stdout:
                        q.put(line)
                    proc.wait()
                    q.put(("__done__", proc.returncode))
                except Exception as exc:  # noqa: BLE001
                    q.put(("__done__", f"ERROR {exc}"))

            threading.Thread(target=worker, daemon=True).start()

            def poll() -> None:
                try:
                    while True:
                        item = q.get_nowait()
                        if isinstance(item, tuple) and item and item[0] == "__done__":
                            code = item[1]
                            ok = code == 0
                            append(f"\n[fin] {L('route_exit_code')}: {code}\n" + (
                                L("route_done_ok") + "\n" if ok
                                else L("route_done_error") + "\n"))
                            state["running"] = False
                            for b in step_buttons:
                                b.configure(state="normal")
                            return
                        append(str(item))
                except queue.Empty:
                    pass
                top.after(120, poll)

            top.after(120, poll)

        def make_button(text, icon_name, cmd, bg="#111827", fg="#e0f2fe"):
            ph = icon(icon_name)
            kw = dict(anchor="w", bg=bg, fg=fg, activebackground="#1f2937",
                      activeforeground=fg, relief="flat", padx=12, pady=7,
                      cursor="hand2", command=cmd)
            if ph is not None:
                return tk.Button(btns, image=ph, text=f"  {text}", compound="left",
                                 font=("Segoe UI", 10, "bold"), **kw)
            return tk.Button(btns, text=text, font=("Segoe UI Emoji", 10, "bold"), **kw)

        # Dispatcher de los botones de GUIA (acciones seguras / navegacion).
        guidance_icon = {
            "open_molecular_atlas": "analysis", "open_risk": "lab",
            "open_outreach": "outreach", "open_checklist": "report",
            "open_validation_ladder": "help", "mark_hypothesis_pending": "help",
            "back_to_map": "map",
        }

        def do_action(action: str) -> None:
            if action == "open_molecular_atlas":
                self._navigate("analysis")
                append(f"\n[nav] {L('route_nav_atlas')}\n")
            elif action == "open_risk":
                self._navigate("risk")
                append(f"\n[nav] {L('route_nav_risk')}\n")
            elif action == "open_outreach":
                self._navigate("experts")
                append(f"\n[nav] {L('route_nav_outreach')}\n")
            elif action == "open_checklist":
                append(f"\n{L('route_checklist_title')}\n"
                       + "".join(f"  [ ] {p}\n" for p in g["como_cumplirlo"]))
            elif action == "open_validation_ladder":
                append("\n" + format_ladder(route_id, english=(_lang() == "en")))
            elif action == "mark_hypothesis_pending":
                self._toast(L("route_pending_toast"))
                append(f"\n[estado] {L('route_pending_marked')}\n")
            elif action == "back_to_map":
                try:
                    top.destroy()
                except Exception:
                    pass
                self._run_action("back")

        if not steps:
            _no_steps = ("No computational steps in the engine: this is a DECISION "
                         "GATE. Use the checklist / safe action below (not a dead end)."
                         if _lang() == "en" else
                         "Sin pasos computacionales en el motor: es una COMPUERTA de "
                         "decision. Usa el checklist / accion segura de abajo (no es un "
                         "callejon sin salida).")
            tk.Label(btns, text=_no_steps, bg="#0b1220",
                     fg="#facc15", font=("Segoe UI", 9, "bold"),
                     wraplength=840, justify="left").pack(anchor="w", pady=4)
        for step in steps:
            b = make_button(_step_label(step), step.get("icon", "run"),
                            lambda s=step: run(s))
            b.pack(fill="x", pady=3)
            step_buttons.append(b)

        # Botones de GUIA (sin duplicar 'exec_steps', que ya son los pasos).
        for gb in g.get("botones", []):
            act = gb.get("action", "")
            if act == "exec_steps":
                continue
            make_button(gb.get("label", act), guidance_icon.get(act, "help"),
                        lambda a=act: do_action(a)).pack(fill="x", pady=2)

        report_rel = ROUTE_REPORT_HTML.get(route_id)
        if report_rel:
            report_path = project_root / report_rel

            def open_report() -> None:
                if report_path.exists():
                    try:
                        os.startfile(str(report_path))  # type: ignore[attr-defined]
                    except Exception:
                        import webbrowser
                        webbrowser.open(report_path.as_uri())
                    append(f"\n[reporte] {L('route_report_opened')}: {report_path.name}\n")
                else:
                    append(f"\n[reporte] {L('route_report_missing')}\n")

            _rep_lbl = ("Open report (HTML)" if _lang() == "en"
                        else "Abrir reporte (HTML)")
            make_button(_rep_lbl, "report", open_report,
                        bg="#1e293b", fg="#fde68a").pack(fill="x", pady=(10, 3))

        _upd_lbl = ("Update map (after running)" if _lang() == "en"
                    else "Actualizar mapa (tras correr)")
        make_button(_upd_lbl, "refresh",
                    lambda: self._run_action("refresh"),
                    bg="#0b3a4a", fg="#7dd3fc").pack(fill="x", pady=(4, 3))

    def _open_route(self, route_id: str) -> None:
        self.selected_route_id = route_id
        self.view = "route"
        self._draw()

    def _bindings_clear(self) -> None:
        # Canvas tags are removed with delete("all"); this method exists for
        # readability and future cleanup hooks.
        return

    def _route(self, route_id: str) -> dict[str, Any] | None:
        for route in self.status.get("routes", []):
            if route.get("route_id") == route_id:
                return route
        return None

    def _route_label(self, route_id: Any) -> str:
        rid = str(route_id or "")
        if not rid:
            return "-"
        meta = self.registry.get(rid)
        if meta:
            return str(meta.get("route_name") or rid)
        route = self._route(rid)
        return str(route.get("route_name") or rid) if route else rid

    def _status_color(self, status: str) -> str:
        value = status.upper()
        if value in ("GREEN", "READY_FOR_EXPERT_REVIEW", "DATA_AVAILABLE"):
            return GREEN
        if value in ("RED", "BLACK", "BLOCKED", "EXCLUDED"):
            return RED
        if value == "NOT_STARTED":
            return "#94a3b8"
        return AMBER

    def _status_word(self, status: str) -> str:
        value = status.upper()
        if value == "NOT_STARTED":
            return L("not_started")
        if value in ("DATA_AVAILABLE", "GREEN", "READY_FOR_EXPERT_REVIEW"):
            return L("data")
        if value in ("RED", "BLACK", "BLOCKED", "EXCLUDED"):
            return L("blocked")
        return L("exploratory")

    def _route_state_label(self, route: dict[str, Any], sep: str = "·") -> str:
        """Etiqueta de estado CONSERVADORA y honesta para nodos de ruta.

        - Ruta NO computacional -> 'compuerta · evidencia externa' (o revision
          experta), NUNCA 'no iniciada · 0.0/100' (que parece fracaso).
        - Computacional CON datos pero 0 lab-ready -> 'datos · sin lab-ready'
          (bloqueo por laboratorio/evidencia), no un score que parezca exito.
        """
        rid = str(route.get("route_id", ""))
        g = get_guidance(rid)
        if not g.get("has_computational_steps", True):
            if rid == "experimental_feasibility":
                return f"{L('st_gate')} {sep} {L('st_expert_review')}"
            return f"{L('st_gate')} {sep} {L('st_external_evidence')}"
        status = str(route.get("status", ""))
        score = _score(route.get("readiness_score"))
        counts = route.get("candidate_counts", {}) or {}
        if (status.upper() in ("DATA_AVAILABLE", "GREEN", "READY_FOR_EXPERT_REVIEW")
                and int(counts.get("primary", 0) or 0) == 0):
            return f"{L('st_data')} {sep} {L('st_no_labready')} {sep} {score}/100"
        return f"{self._status_word(status)} {sep} {score}/100"

    def apply_lang(self) -> None:
        self._draw()
