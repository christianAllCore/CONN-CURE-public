# -*- coding: utf-8 -*-
"""V34.3 — Explicit Navigation Help Registry for CONN-CURE.

Final stable replacement for V34/V34.1 help patches.

Why this exists
---------------
Earlier help patches guessed the active screen from visible text. That failed
because the sidebar always contains words such as "Candidatos", "Procesos",
"Atlas", etc. This version does NOT guess from sidebar text.

Design
------
- One stable top button: "❔ Ayuda pantalla / ❔ Screen help".
- The active help context is stored as an explicit screen_key whenever the user
  navigates with the sidebar/main selectors.
- Notebook tab changes are tracked by selected widget identity, not by labels.
- The help modal reads buttons only from the active panel widget.
- No continuous scanners, no repeated widget creation/destruction, no help
  buttons inside cards.
- UX/documentation only: does not change scientific engines, gates, scoring,
  Candidate Factory, LAB_READY, or multiagente_conn.
"""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from typing import Any, Callable

try:
    from tkinter import ttk
except Exception:  # pragma: no cover
    ttk = None  # type: ignore

try:
    from gui import i18n  # type: ignore
except Exception:  # pragma: no cover
    class _I18N:
        def is_english(self) -> bool:
            return False
    i18n = _I18N()  # type: ignore


ROOT = Path(__file__).resolve().parent.parent
STATUS_JSON = ROOT / "dynamic_map" / "dynamic_status.json"
_PATCHED = False

COL = {
    "bg": "#f8fafc",
    "panel": "#ffffff",
    "head": "#0b1628",
    "ink": "#0f172a",
    "muted": "#475569",
    "blue": "#2563eb",
    "green": "#16a34a",
    "amber": "#f59e0b",
    "red": "#dc2626",
    "purple": "#7c3aed",
    "line": "#cbd5e1",
}


# ---------------------------------------------------------------------------
# i18n helpers
# ---------------------------------------------------------------------------

def is_en() -> bool:
    try:
        return bool(i18n.is_english())
    except Exception:
        return False


def T(es: str, en: str) -> str:
    return en if is_en() else es


def B(es: str, en: str) -> dict[str, str]:
    return {"es": es, "en": en}


def TR(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("en" if is_en() else "es") or value.get("es") or value.get("en") or "")
    return str(value or "")


def nums(items: list[str]) -> str:
    return "\n".join(f"{i}. {item}" for i, item in enumerate(items, 1))


def bullets(items: list[str]) -> str:
    return "\n".join("• " + item for item in items)


# ---------------------------------------------------------------------------
# Dynamic warning
# ---------------------------------------------------------------------------

def read_status_text() -> str:
    try:
        return json.dumps(json.loads(STATUS_JSON.read_text(encoding="utf-8")), ensure_ascii=False).lower()
    except Exception:
        return ""


def status_warning() -> str:
    raw = read_status_text()
    lines: list[str] = []

    if any(s in raw for s in [
        "lab_ready", "data_gap", "ihc", "ms", "dim 5", "dim5",
        "second dataset", "2º dataset", "insufficient"
    ]):
        lines.append(T(
            "No avanzar automáticamente: preparar paquete experto y revisar evidencia faltante.",
            "Do not advance automatically: prepare the expert package and review missing evidence.",
        ))

    if "fallback_rule_based" in raw or "insufficient_data" in raw:
        lines.append(T(
            "Modo fallback: reglas conservadoras por falta de datos/controles; no interpretarlo como ML robusto.",
            "Fallback mode: conservative rules due to missing data/controls; do not interpret it as robust ML.",
        ))

    if not lines:
        lines.append(T(
            "Revisar estados, brechas y siguiente acción segura antes de continuar.",
            "Review statuses, gaps and the next safe action before continuing.",
        ))

    return bullets(lines)


# ---------------------------------------------------------------------------
# Help registry
# ---------------------------------------------------------------------------

def screen(
    title_es: str,
    title_en: str,
    what_es: str,
    what_en: str,
    steps_es: list[str],
    steps_en: list[str],
    inputs_es: str,
    inputs_en: str,
    outputs_es: str,
    outputs_en: str,
    first_es: str,
    first_en: str,
    next_es: str,
    next_en: str,
    flow_es: str,
    flow_en: str,
) -> dict[str, Any]:
    return {
        "title": B(title_es, title_en),
        "what": B(what_es, what_en),
        "steps": B(nums(steps_es), nums(steps_en)),
        "inputs": B(inputs_es, inputs_en),
        "outputs": B(outputs_es, outputs_en),
        "first": B(first_es, first_en),
        "next": B(next_es, next_en),
        "flow": B(flow_es, flow_en),
    }


SCREEN_HELP: dict[str, dict[str, Any]] = {
    "map": screen(
        "Mapa / Ruta principal", "Map / Main route",
        "Muestra el mapa de avance del proyecto: predicción, atlas, localización, seguridad y revisión experta. Sirve para ubicar el bloqueo actual sin recalcular.",
        "Shows the project progress map: prediction, atlas, localization, safety and expert review. It helps locate the current blocker without recalculating.",
        ["Lee madurez y brecha superior.", "Ubica la etapa pendiente o con bajo avance.", "Si falta MS/IHC/segundo dataset/Dim 5, abre V33 o paquete experto.", "No repitas ciclos si el bloqueo es evidencia externa."],
        ["Read maturity and the top gap.", "Locate the pending or low-progress stage.", "If MS/IHC/second dataset/Dim 5 is missing, open V33 or the expert package.", "Do not repeat cycles if the blocker is external evidence."],
        "dynamic_status.json, reportes, Candidate Factory, Big Data, Cure Path y Safety.",
        "dynamic_status.json, reports, Candidate Factory, Big Data, Cure Path and Safety.",
        "Mapa de estado, etapa actual, bloqueo y siguiente acción segura.",
        "Status map, current stage, blocker and next safe action.",
        "Primero: mirar la barra superior y el nodo/etapa marcada como pendiente.",
        "First: check the top bar and the node/stage marked as pending.",
        "Ir a Evidencia V33 o paquete experto si el mapa marca evidencia faltante.",
        "Go to V33 Evidence or the expert package if the map shows missing evidence.",
        "Estado → Etapa → Brecha → Paquete experto",
        "Status → Stage → Gap → Expert package",
    ),

    "home": screen(
        "Etapas", "Stages",
        "Resume las etapas del proyecto y permite entrar a módulos principales. Es navegación conceptual, no validación.",
        "Summarizes the project stages and lets you enter the main modules. It is conceptual navigation, not validation.",
        ["Identifica la etapa.", "Abre el módulo correspondiente.", "Usa la ayuda de la pantalla activa para detalles.", "No uses esta pantalla como validación."],
        ["Identify the stage.", "Open the corresponding module.", "Use the active screen help for details.", "Do not treat this screen as validation."],
        "Estructura de etapas, EtapaWrapper e i18n.",
        "Stage structure, EtapaWrapper and i18n.",
        "Navegación hacia módulos.",
        "Navigation to modules.",
        "Primero: elegir la etapa que contiene la brecha actual.",
        "First: choose the stage containing the current gap.",
        "Abrir el módulo específico que contiene la brecha.",
        "Open the specific module containing the gap.",
        "Etapas → Módulo → Acción segura",
        "Stages → Module → Safe action",
    ),

    "process_center": screen(
        "Centro de Procesos", "Process Center",
        "Ejecuta pasos ordenados: preparar evidencia local, evaluar rutas científicas, fabricar candidatos, actualizar mapa y abrir reportes. No es la pantalla de Candidatos.",
        "Runs ordered steps: prepare local evidence, evaluate scientific routes, build candidates, update the map and open reports. It is not the Candidates screen.",
        ["Lee el bloque que estás ejecutando, por ejemplo 'Preparar evidencia local'.", "Usa 'Ejecutar flujo seguro completo' solo si necesitas actualizar todo.", "Usa 'Solo actualizar mapa' cuando ya existen reportes.", "Usa 'Abrir reportes' para revisar sin recalcular.", "Si la consola dice DATA_GAP, detén el ciclo y pasa a V33/Expertos."],
        ["Read the block you are running, for example 'Prepare local evidence'.", "Use 'Run full safe workflow' only if you need to update everything.", "Use 'Only update map' when reports already exist.", "Use 'Open reports' to review without recalculating.", "If the console says DATA_GAP, stop the loop and move to V33/Experts."],
        "Scripts locales, data, dynamic_status.json, fuentes de evidencia y reportes existentes.",
        "Local scripts, data, dynamic_status.json, evidence sources and existing reports.",
        "Consola, reportes actualizados, mapa dinámico y estado de proceso.",
        "Console, updated reports, dynamic map and process status.",
        "Primero: si ya existen reportes, usar 'Abrir reportes' o 'Solo actualizar mapa'; no recalcular de inmediato.",
        "First: if reports already exist, use 'Open reports' or 'Only update map'; do not recalculate immediately.",
        "Ejecutar una vez; si falta evidencia externa, abrir V33 o paquete experto.",
        "Run once; if external evidence is missing, open V33 or the expert package.",
        "Evidencia local → Rutas → Candidatos → Mapa → Reportes",
        "Local evidence → Routes → Candidates → Map → Reports",
    ),

    "candidates": screen(
        "Candidatos / Candidate Factory", "Candidates / Candidate Factory",
        "Gestiona la cartera computacional Candidate Factory + Matriz de Evidencia "
        "(modelo APA). Cada candidato se muestra con 6 ejes de evidencia "
        "(especificidad APA, penalización vs adrenal normal, off-target en órganos "
        "vitales, consistencia cross-dataset, superficie y score de validación) y un "
        "ESTADO: RED / AMBER / GREEN-COMPUTATIONAL / EXPERT-REVIEW-READY. Al hacer clic "
        "en una fila ves POR QUÉ está en ese estado, por qué NO es primario y qué "
        "evidencia falta. NO valida biología y NO promueve LAB_READY: "
        "GREEN-COMPUTATIONAL ≠ lab-ready.",
        "Manages the computational Candidate Factory + Evidence Matrix (APA model). "
        "Each candidate is shown with 6 evidence axes (APA specificity, normal-adrenal "
        "penalty, vital-organ off-target, cross-dataset consistency, surface and "
        "validation score) and a STATUS: RED / AMBER / GREEN-COMPUTATIONAL / "
        "EXPERT-REVIEW-READY. Clicking a row shows WHY it has that status, why it is "
        "NOT primary and which evidence is missing. It does not validate biology and "
        "does not promote LAB_READY: GREEN-COMPUTATIONAL ≠ lab-ready.",
        ["'Refrescar matriz' / 'Abrir reporte HTML': revisá la cartera actual sin recalcular nada.",
         "'Re-ranking APA (modelo)': reordena los candidatos con el modelo transparente "
         "(regresión logística L2, leave-one-patient-out CV sobre GSE64957). Entrena en "
         "segundos y NO queda corriendo en segundo plano.",
         "'Ejecutar cartera': sólo si cambió la evidencia o la configuración (recalcula todo).",
         "Hacé clic en una fila: leé los 6 ejes, el ESTADO y el BLOQUEADOR por candidato "
         "(qué evidencia externa concreta falta).",
         "'Abrir ficha': dossier por candidato (existe / falta / qué lo mataría / qué lo "
         "subiría / experto sugerido).",
         "Si el bloqueador es MS / IHC / 2º dataset / Dimensión 5, NO es computacional: "
         "pasá a Expertos / Outreach con un resumen NO confidencial."],
        ["'Refresh matrix' / 'Open HTML report': review the current portfolio without recomputing anything.",
         "'APA re-ranking (model)': reorders candidates with the transparent model "
         "(L2 logistic regression, leave-one-patient-out CV on GSE64957). It trains in "
         "seconds and does NOT keep running in the background.",
         "'Run portfolio': only if evidence or configuration changed (recomputes everything).",
         "Click a row: read the 6 axes, the STATUS and the per-candidate BLOCKER "
         "(which concrete external evidence is missing).",
         "'Open dossier': per-candidate dossier (exists / missing / what would kill it / "
         "what would raise it / suggested expert).",
         "If the blocker is MS / IHC / 2nd dataset / Dimension 5, it is NOT computational: "
         "move to Experts / Outreach with a NON-confidential summary."],
        "Seeds/rutas, modelo APA (GSE64957), gates de seguridad, cross-check HPA/GTEx/UniProt y candidate_factory/results.",
        "Seeds/routes, APA model (GSE64957), safety gates, HPA/GTEx/UniProt cross-check and candidate_factory/results.",
        "Matriz de evidencia (6 ejes + estado + por qué), portfolio, reporte HTML/CSV/MD, ficha por candidato y bloqueador por candidato. lab_ready = 0 siempre.",
        "Evidence matrix (6 axes + status + why), portfolio, HTML/CSV/MD report, per-candidate dossier and per-candidate blocker. lab_ready = 0 always.",
        "Primero 'Refrescar matriz' para ver la cartera; corré 'Re-ranking APA' o 'Ejecutar cartera' sólo si querés recalcular.",
        "First 'Refresh matrix' to see the portfolio; run 'APA re-ranking' or 'Run portfolio' only if you want to recompute.",
        "Resolver el bloqueador externo de cada candidato (2º dataset → contraste → IHC → MS) antes de interpretar nada como avance. Nunca declarar lab-ready.",
        "Resolve each candidate's external blocker (2nd dataset → contrast → IHC → MS) before interpreting anything as progress. Never declare lab-ready.",
        "Seeds → Modelo APA → 6 ejes → Estado → Bloqueador → Evidencia externa",
        "Seeds → APA model → 6 axes → Status → Blocker → External evidence",
    ),

    "v30_research": screen(
        "V30 Investigación / Evidencia real", "V30 Research / Real evidence",
        "Panel de investigación por grupos de agentes. Convierte AMBER en tareas, brief externo, paquete experto y plantillas V30.2 para evidencia real. V30.2 no inventa evidencia.",
        "Research-agent-groups panel. It converts AMBER into tasks, external brief, expert package and V30.2 templates for real evidence. V30.2 does not invent evidence.",
        ["Genera plan si necesitas reconstruir el roadmap.", "Usa T06 Expert Packet para paquete de revisión.", "Usa Brief externo/Paquete ZIP para material no confidencial.", "Crea plantillas V30.2 y llena CSV con evidencia real.", "Si los CSV quedan vacíos o ADD_REAL_..., el sistema seguirá marcando falta MS/IHC/dataset/Dim 5."],
        ["Generate plan if you need to rebuild the roadmap.", "Use T06 Expert Packet for the review package.", "Use External brief/ZIP package for non-confidential material.", "Create V30.2 templates and fill CSVs with real evidence.", "If CSVs remain empty or ADD_REAL_..., the system will keep marking missing MS/IHC/dataset/Dim 5."],
        "Planner V30, ejecutores V30.1, plantillas e ingesta V30.2.",
        "V30 planner, V30.1 executors, V30.2 templates and ingestion.",
        "Plan, reportes, brief externo, ZIP, plantillas, evidencia procesada y expansión controlada.",
        "Plan, reports, external brief, ZIP, templates, processed evidence and controlled expansion.",
        "Primero: 'Crear plantillas' si la brecha es evidencia real; si solo quieres paquete, T06/Brief/ZIP.",
        "First: 'Create templates' if the gap is real evidence; if you only need a package, use T06/Brief/ZIP.",
        "Llenar plantillas con evidencia real o preparar paquete experto no confidencial.",
        "Fill templates with real evidence or prepare the non-confidential expert package.",
        "Plan → T06 → Brief/ZIP → Plantillas V30.2 → Evidencia",
        "Plan → T06 → Brief/ZIP → V30.2 templates → Evidence",
    ),

    "setup": screen(
        "Setup / Configuración", "Setup / Configuration",
        "Configura parámetros de ejecución y rutas locales. No debe usarse para saltarse gates científicos.",
        "Configures execution parameters and local paths. It must not be used to bypass scientific gates.",
        ["Revisa rutas y parámetros.", "No cambies criterios de seguridad para forzar resultados.", "Guarda configuración solo si entiendes el impacto.", "Vuelve a Procesos o Mapa."],
        ["Review paths and parameters.", "Do not change safety criteria to force results.", "Save configuration only if you understand the impact.", "Return to Processes or Map."],
        "Configuración local y parámetros de GUI.",
        "Local configuration and GUI parameters.",
        "Configuración guardada para ejecución.",
        "Saved configuration for execution.",
        "Primero: verificar rutas antes de ejecutar procesos.",
        "First: verify paths before running processes.",
        "Volver a Procesos y ejecutar conservadoramente.",
        "Return to Processes and run conservatively.",
        "Config → Ejecución → Reportes",
        "Config → Execution → Reports",
    ),

    "discovery_explainer": screen(
        "Cómo funciona / Descubrimiento", "How it works / Discovery",
        ("Explica de punta a punta CÓMO se generan, filtran y priorizan los candidatos, "
         "y POR QUÉ ninguno es lab-ready. Los agentes leen evidencia computacional "
         "existente (datasets GEO, GTEx, UniProt/HPA), NO hacen experimentos. Todo es "
         "hypothesis-generating, NO clínico, para revisión experta."),
        ("Explains end-to-end HOW candidates are generated, filtered and prioritized, "
         "and WHY none is lab-ready. The agents read existing computational evidence "
         "(GEO datasets, GTEx, UniProt/HPA); they do NOT run experiments. Everything is "
         "hypothesis-generating, NOT clinical, for expert review."),
        ["LEER EVIDENCIA: los agentes leen expresión APA (GSE64957 primario) y la "
         "comparan con adrenal normal. No inventan datos.",
         "GENERAR: se buscan genes CO-EXPRESADOS con el eje de aldosterona-sintasa "
         "(CYP11B2) en todo el transcriptoma (genome-wide) = hipótesis 'guilt-by-association'.",
         "CONTROLAR RUIDO: cada gen lleva q-valor (FDR Benjamini-Hochberg). Ampliar el "
         "abanico SIN ruido escondido.",
         "REPLICAR: se confirma la dirección en datasets INDEPENDIENTES (2º GSE156931, "
         "3º GSE60042). 'TRIPLE' = confirmado en los 3 = más robusto (menos ruido).",
         "CRIBAR SEGURIDAD (gates): off-target en tejidos sanos (GTEx) + superficie "
         "accesible (UniProt/HPA) + dirección correcta. Aquí un candidato puede BLOQUEARSE.",
         "FALSIFICAR: el agente adversarial intenta REFUTAR cada candidato; el que "
         "sobrevive es más creíble (no 'probado').",
         "CONVERGER: se cuenta cuántas líneas INDEPENDIENTES lo apoyan; más líneas = "
         "candidato más sólido para REVISIÓN, no mayor probabilidad de éxito.",
         "POR QUÉ SE BLOQUEA: discordancia entre datasets, off-target alto, intracelular "
         "(no superficie), o falta de evidencia → estado conservador, no se infla.",
         "POR QUÉ GREEN-COMPUTACIONAL ≠ LAB-READY: GREEN solo dice que pasó los filtros "
         "in silico; NO prueba presentación real (requiere MS-inmunopeptidómica) ni "
         "superficie (requiere IHC). El máximo estado es EXPERT-REVIEW-READY."],
        ["READ EVIDENCE: agents read APA expression (GSE64957 primary) and compare it "
         "to normal adrenal. They do not invent data.",
         "GENERATE: genes CO-EXPRESSED with the aldosterone-synthase axis (CYP11B2) are "
         "searched transcriptome-wide (genome-wide) = 'guilt-by-association' hypotheses.",
         "CONTROL NOISE: each gene carries a q-value (Benjamini-Hochberg FDR). Widen the "
         "funnel WITHOUT hidden noise.",
         "REPLICATE: the direction is confirmed in INDEPENDENT datasets (2nd GSE156931, "
         "3rd GSE60042). 'TRIPLE' = confirmed in all 3 = more robust (less noise).",
         "SAFETY SCREEN (gates): off-target in healthy tissue (GTEx) + accessible "
         "surface (UniProt/HPA) + correct direction. Here a candidate may be BLOCKED.",
         "FALSIFY: the adversarial agent tries to REFUTE each candidate; the one that "
         "survives is more credible (not 'proven').",
         "CONVERGE: count how many INDEPENDENT lines support it; more lines = a more "
         "solid candidate for REVIEW, not a higher chance of success.",
         "WHY IT GETS BLOCKED: discordance across datasets, high off-target, intracellular "
         "(not surface), or missing evidence → conservative status, nothing inflated.",
         "WHY GREEN-COMPUTATIONAL ≠ LAB-READY: GREEN only means it passed the in-silico "
         "filters; it does NOT prove real presentation (requires MS-immunopeptidomics) nor "
         "surface (requires IHC). The maximum status is EXPERT-REVIEW-READY."],
        ("Datasets APA (GEO), GTEx (off-target), UniProt/HPA (superficie), reportes de los "
         "agentes (co-expresión, gates, convergencia, shortlist)."),
        ("APA datasets (GEO), GTEx (off-target), UniProt/HPA (surface), agent reports "
         "(co-expression, gates, convergence, shortlist)."),
        ("Hipótesis priorizadas en 2 niveles (Tier A de-riesgadas semilla, Tier B "
         "descubrimiento) + estado por candidato + qué evidencia falta. NUNCA lab-ready."),
        ("Two-tier prioritized hypotheses (Tier A de-risked seed, Tier B discovery) + "
         "per-candidate status + what evidence is missing. NEVER lab-ready."),
        "Primero: entender que esto PRIORIZA hipótesis para revisión, no las valida.",
        "First: understand this PRIORITIZES hypotheses for review, it does not validate them.",
        ("Siguiente: abrir el shortlist/convergencia (solo revisar) o correr los agentes "
         "desde Procesos/Roles; la validación real es externa (replicación → IHC → MS)."),
        ("Next: open the shortlist/convergence (review only) or run the agents from "
         "Processes/Roles; real validation is external (replication → IHC → MS)."),
        "Leer evidencia → Generar (co-expr) → FDR → Replicar (3 datasets) → Gates → Falsificar → Converger → REVISIÓN experta",
        "Read evidence → Generate (co-expr) → FDR → Replicate (3 datasets) → Gates → Falsify → Converge → Expert REVIEW",
    ),

    "dashboard": screen(
        "Dashboard / Descubrimiento", "Dashboard / Discovery",
        "Panel de estado de descubrimiento computacional y ejecución general.",
        "Computational discovery and general execution status panel.",
        ["Revisa estado y resultados visibles.", "Ejecuta solo acciones necesarias.", "Si hay bloqueo por evidencia, pasa a V33/Expertos.", "No interpretes dashboard como validación."],
        ["Review visible status and results.", "Run only needed actions.", "If evidence is the blocker, move to V33/Experts.", "Do not interpret dashboard as validation."],
        "Resultados y estado de ejecución.",
        "Results and execution status.",
        "Resumen operativo.",
        "Operational summary.",
        "Primero: revisar estado antes de ejecutar.",
        "First: review status before executing.",
        "Abrir reportes o V33 según brecha.",
        "Open reports or V33 according to the gap.",
        "Estado → Acción → Reporte",
        "Status → Action → Report",
    ),

    "console": screen(
        "Consola", "Console",
        "Muestra salida de ejecución y errores. Sirve para diagnosticar, no para validar biología.",
        "Shows execution output and errors. It is for diagnosis, not biological validation.",
        ["Lee mensajes de error o completado.", "Busca DATA_GAP/INSUFFICIENT_DATA.", "Corrige rutas o abre reportes.", "No repitas si el bloqueo es evidencia."],
        ["Read error or completion messages.", "Look for DATA_GAP/INSUFFICIENT_DATA.", "Fix paths or open reports.", "Do not repeat if the blocker is evidence."],
        "Subprocess output y logs.",
        "Subprocess output and logs.",
        "Diagnóstico de ejecución.",
        "Execution diagnosis.",
        "Primero: revisar la última línea de error o finalización.",
        "First: review the latest error/completion line.",
        "Resolver error técnico o preparar revisión externa.",
        "Resolve technical error or prepare external review.",
        "Ejecución → Log → Diagnóstico",
        "Execution → Log → Diagnosis",
    ),

    "kaggle": screen(
        "Kaggle / GPU", "Kaggle / GPU",
        "Panel auxiliar para estado o ejecución relacionada con Kaggle/GPU. No cambia el estado científico por sí solo.",
        "Auxiliary panel for Kaggle/GPU status or execution. It does not change scientific state by itself.",
        ["Revisa credenciales/estado.", "No trates límites GPU como conclusión científica.", "Vuelve a reportes cuando termine.", "Registra errores."],
        ["Review credentials/status.", "Do not treat GPU limits as scientific conclusions.", "Return to reports when finished.", "Record errors."],
        "Estado Kaggle, kernels, logs.",
        "Kaggle status, kernels, logs.",
        "Estado de ejecución remota.",
        "Remote execution status.",
        "Primero: confirmar estado del job antes de interpretar resultados.",
        "First: confirm job status before interpreting results.",
        "Volver a consola/reportes.",
        "Return to console/reports.",
        "Kaggle → Job → Log",
        "Kaggle → Job → Log",
    ),

    "big_data": screen(
        "Big Data / Atlas", "Big Data / Atlas",
        "Revisa datos, Feature Store, labels, fallback, predicciones y benchmark.",
        "Reviews data, Feature Store, labels, fallback, predictions and benchmark.",
        ["Abre Data Lake.", "Revisa Feature Store.", "Revisa Labels y controles.", "Si aparece FALLBACK_RULE_BASED, no es ML robusto.", "Usa Benchmark antes de interpretar Predictions."],
        ["Open Data Lake.", "Review Feature Store.", "Review Labels and controls.", "If FALLBACK_RULE_BASED appears, it is not robust ML.", "Use Benchmark before interpreting Predictions."],
        "Data Lake, features, labels, controles y predicciones.",
        "Data Lake, features, labels, controls and predictions.",
        "Predictions, benchmark, export CPF y reportes.",
        "Predictions, benchmark, CPF export and reports.",
        "Primero: abrir reportes/benchmark antes de reentrenar.",
        "First: open reports/benchmark before retraining.",
        "Si falta data/control, buscar evidencia externa antes de reentrenar.",
        "If data/control is missing, seek external evidence before retraining.",
        "Data → Features → Labels → Predict → Benchmark",
        "Data → Features → Labels → Predict → Benchmark",
    ),

    "validation_3d": screen(
        "Validación 3D", "3D validation",
        "Panel de estructura/dinámica o validación 3D. Es auxiliar y no reemplaza evidencia experimental.",
        "Structure/dynamics or 3D validation panel. It is auxiliary and does not replace experimental evidence.",
        ["Revisa entradas estructurales.", "Ejecuta validación si está disponible.", "Lee outputs con cautela.", "Cruza con Safety y V33."],
        ["Review structural inputs.", "Run validation if available.", "Read outputs cautiously.", "Cross-check with Safety and V33."],
        "Modelos/archivos estructurales y resultados previos.",
        "Structural models/files and previous results.",
        "Reportes estructurales auxiliares.",
        "Auxiliary structural reports.",
        "Primero: confirmar que los archivos estructurales corresponden al candidato correcto.",
        "First: confirm that structural files match the correct candidate.",
        "Usar como evidencia complementaria, no como lab-ready.",
        "Use as complementary evidence, not lab-ready.",
        "Estructura → Evaluación → Evidencia complementaria",
        "Structure → Assessment → Complementary evidence",
    ),

    "safety": screen(
        "Seguridad / gates", "Safety / gates",
        "Revisa falsación, off-target, tejido sano, adrenal normal, CYP11B1 y gates funcionales.",
        "Reviews falsification, off-target, healthy tissue, normal adrenal, CYP11B1 and functional gates.",
        ["Revisa tejido sano.", "Revisa adrenal normal.", "Revisa CYP11B1/CYP11B2.", "Resuelve AMBER.", "Mantén LAB_READY=0 si falta evidencia."],
        ["Review healthy tissue.", "Review normal adrenal.", "Review CYP11B1/CYP11B2.", "Resolve AMBER.", "Keep LAB_READY=0 if evidence is missing."],
        "BLAST, tejido sano, adrenal normal, CYP11B1 y esteroidogénesis.",
        "BLAST, healthy tissue, normal adrenal, CYP11B1 and steroidogenesis.",
        "Semáforo RED/AMBER/GREEN, blocker y preguntas de safety.",
        "RED/AMBER/GREEN state, blocker and safety questions.",
        "Primero: abrir el reporte/gate que explica RED o AMBER.",
        "First: open the report/gate explaining RED or AMBER.",
        "No avanzar hasta resolver off-target y evidencia externa.",
        "Do not advance until off-target and external evidence are resolved.",
        "Candidato → Off-target → Gates → Bloqueador",
        "Candidate → Off-target → Gates → Blocker",
    ),

    "experts": screen(
        "Expertos", "Experts",
        "Gestiona revisión experta, modelos de preguntas y roadmap de colaboración externa.",
        "Manages expert review, question templates and external collaboration roadmap.",
        ["Abre tracker/modelos/roadmap.", "Selecciona experto por brecha: PET, MS, IHC, dataset o safety.", "Usa preguntas concretas.", "No reveles contenido confidencial innecesario."],
        ["Open tracker/models/roadmap.", "Select expert by gap: PET, MS, IHC, dataset or safety.", "Use concrete questions.", "Do not reveal unnecessary confidential content."],
        "Brief, preguntas, plantillas y tracker.",
        "Brief, questions, templates and tracker.",
        "Preguntas, seguimiento y acciones derivadas.",
        "Questions, tracking and derived actions.",
        "Primero: abrir preguntas experto y elegir la brecha dominante.",
        "First: open expert questions and choose the dominant gap.",
        "Enviar solo resumen no confidencial y pregunta concreta.",
        "Send only non-confidential summary and concrete question.",
        "Brecha → Experto → Respuesta → Evidencia",
        "Gap → Expert → Response → Evidence",
    ),

    "outreach": screen(
        "Outreach", "Outreach",
        "Prepara comunicación externa conservadora y seguimiento. No debe pedir tratamiento ni prometer resultados.",
        "Prepares conservative external communication and tracking. It must not request treatment or promise outcomes.",
        ["Abre brief no confidencial.", "Prepara email o plantilla.", "Revisa destinatario.", "Registra respuesta.", "Actualiza evidencia solo si hay fundamento."],
        ["Open non-confidential brief.", "Prepare email or template.", "Review recipient.", "Record response.", "Update evidence only if grounded."],
        "Brief, blueprint, preguntas, plantillas y contactos.",
        "Brief, blueprint, questions, templates and contacts.",
        "Correo revisable, tracker, respuesta y acción derivada.",
        "Reviewable email, tracker, response and derived action.",
        "Primero: generar o abrir brief no confidencial.",
        "First: generate or open the non-confidential brief.",
        "Enviar solo resumen no confidencial al experto adecuado.",
        "Send only non-confidential summary to the suitable expert.",
        "Brief → Email → Respuesta → Acción",
        "Brief → Email → Response → Action",
    ),

    "ip": screen(
        "IP / trazabilidad", "IP / traceability",
        "Registra fechas, archivos críticos, .ots y trazabilidad antes de compartir.",
        "Records dates, critical files, .ots and traceability before sharing.",
        ["Selecciona archivos críticos.", "Estampa antes de compartir.", "Conserva .ots junto a reportes.", "Verifica si hace falta."],
        ["Select critical files.", "Timestamp before sharing.", "Keep .ots next to reports.", "Verify if needed."],
        "Archivos críticos, reportes, logs y .ots.",
        "Critical files, reports, logs and .ots.",
        "Timestamp, .ots, verificación y trazabilidad.",
        "Timestamp, .ots, verification and traceability.",
        "Primero: estampar el paquete antes de enviarlo a terceros.",
        "First: timestamp the package before sending it to third parties.",
        "Estampar paquete antes de compartir.",
        "Timestamp package before sharing.",
        "Archivo → Timestamp → .ots → Verificación",
        "File → Timestamp → .ots → Verification",
    ),

    "help_center": screen(
        "Centro de ayuda", "Help Center",
        "Documentación visual general. Para ayuda exacta usa el botón 'Ayuda pantalla' en la pantalla activa.",
        "General visual documentation. For exact help use the 'Screen help' button on the active screen.",
        ["Lee el mapa global.", "Vuelve a la pantalla específica.", "Pulsa Ayuda pantalla para contexto exacto.", "No uses ayuda general como salida científica."],
        ["Read the global map.", "Return to the specific screen.", "Click Screen help for exact context.", "Do not use general help as scientific output."],
        "Registro de ayuda e idioma activo.",
        "Help registry and active language.",
        "Guía visual y glosario.",
        "Visual guide and glossary.",
        "Primero: ir a la pantalla concreta que tienes dudas.",
        "First: go to the concrete screen you have questions about.",
        "Volver a la ventana concreta con la brecha.",
        "Return to the concrete screen with the gap.",
        "Ayuda general → Pantalla concreta → Acción segura",
        "General help → Concrete screen → Safe action",
    ),
}


# ---------------------------------------------------------------------------
# Explicit navigation maps
# ---------------------------------------------------------------------------

PANEL_KEYS: list[tuple[str, str]] = [
    ("discovery_map_panel", "map"),
    ("stages_panel", "home"),
    ("process_center_panel", "process_center"),
    ("candidate_factory_panel", "candidates"),
    ("v30_research_panel", "v30_research"),
    ("config_panel", "setup"),
    ("discovery_explainer", "discovery_explainer"),
    ("dashboard", "dashboard"),
    ("console", "console"),
    ("kaggle_panel", "kaggle"),
    ("atlas_panel", "big_data"),
    ("v3d_panel", "validation_3d"),
    ("risk_panel", "safety"),
    ("experts_panel", "experts"),
    ("outreach_panel", "outreach"),
    ("timestamps_panel", "ip"),
]

ETAPA_KEYS = {
    ("0", "subtab_config"): "setup",
    ("0", "config"): "setup",
    ("1", "subtab_discovery_explainer"): "discovery_explainer",
    ("1", "discovery_explainer"): "discovery_explainer",
    ("1", "subtab_dashboard"): "dashboard",
    ("1", "dashboard"): "dashboard",
    ("1", "subtab_console"): "console",
    ("1", "console"): "console",
    ("1", "subtab_kaggle"): "kaggle",
    ("1", "kaggle"): "kaggle",
    ("2", "subtab_atlas"): "big_data",
    ("2", "atlas"): "big_data",
    ("2", "subtab_v3d"): "validation_3d",
    ("2", "v3d"): "validation_3d",
    ("2", "subtab_risk"): "safety",
    ("2", "risk"): "safety",
    ("3", "subtab_experts"): "experts",
    ("3", "experts"): "experts",
    ("3", "subtab_outreach"): "outreach",
    ("3", "outreach"): "outreach",
    ("4", "subtab_notario"): "ip",
    ("4", "notario"): "ip",
    ("4", "timestamps"): "ip",
}

NAV_KEYS = {
    "map": "map",
    "home": "home",
    "candidates": "candidates",
    "processes": "process_center",
    "v30": "v30_research",
    "setup": "setup",
    "discovery": "dashboard",
    "console": "console",
    "analysis": "big_data",
    "atlas": "big_data",
    "risk": "safety",
    "v3d": "validation_3d",
    "outreach": "outreach",
    "experts": "experts",
    "ip": "ip",
    "help": "help_center",
}


def set_screen_key(app: Any, key: str) -> None:
    if key in SCREEN_HELP:
        app._conn_cure_screen_key = key


def widget_is_selected_in_notebook(app: Any, widget: Any) -> bool:
    try:
        return str(widget) == str(app.notebook.select())
    except Exception:
        return False


def collect_notebooks(root: Any) -> list[Any]:
    notebooks: list[Any] = []

    def walk(w: Any) -> None:
        try:
            children = w.winfo_children()
        except Exception:
            return
        for child in children:
            try:
                if ttk is not None and isinstance(child, ttk.Notebook):
                    notebooks.append(child)
            except Exception:
                pass
            walk(child)

    try:
        walk(root)
    except Exception:
        pass
    return notebooks


def find_selected_panel_key(app: Any) -> str | None:
    """Derive the selected screen from widget identity, never from sidebar text."""
    try:
        selected_main = str(app.notebook.select())
    except Exception:
        selected_main = ""

    # Main notebook direct panels.
    for attr, key in PANEL_KEYS:
        try:
            widget = getattr(app, attr, None)
            if widget is not None and str(widget) == selected_main:
                return key
        except Exception:
            pass

    # Nested notebooks, e.g. EtapaWrapper sub_notebook.
    selected_ids: set[str] = set()
    for nb in collect_notebooks(getattr(app, "root", None)):
        try:
            selected_ids.add(str(nb.select()))
        except Exception:
            pass

    for attr, key in PANEL_KEYS:
        try:
            widget = getattr(app, attr, None)
            if widget is not None and str(widget) in selected_ids:
                return key
        except Exception:
            pass

    return None


def current_screen_key(app: Any) -> str:
    # Selected panel identity is the strongest signal.
    selected_key = find_selected_panel_key(app)
    if selected_key:
        set_screen_key(app, selected_key)
        return selected_key

    key = getattr(app, "_conn_cure_screen_key", None)
    if key in SCREEN_HELP:
        return key

    nav = getattr(app, "_active_nav_key", None)
    if nav in NAV_KEYS:
        return NAV_KEYS[nav]

    return "map"


def current_panel_widget(app: Any, key: str) -> tk.Widget | None:
    # Candidate/process/V30/direct panels first.
    for attr, panel_key in PANEL_KEYS:
        if panel_key == key:
            try:
                widget = getattr(app, attr, None)
                if widget is not None:
                    return widget
            except Exception:
                pass
    return None


def collect_panel_buttons(panel: tk.Widget | None) -> list[str]:
    if panel is None:
        return []
    found: list[str] = []

    def walk(w: tk.Widget) -> None:
        try:
            children = w.winfo_children()
        except Exception:
            return
        for child in children:
            try:
                if child.winfo_viewable() and isinstance(child, tk.Button):
                    text = str(child.cget("text") or "").strip()
                    low = text.lower()
                    if text and "ayuda" not in low and "help" not in low and not low.startswith("❔"):
                        if text not in found:
                            found.append(text)
            except Exception:
                pass
            walk(child)

    walk(panel)
    return found


def explain_button(text: str) -> str:
    low = text.lower()
    if "ejecutar flujo" in low or "full safe" in low:
        return T(
            "Ejecuta el flujo completo del proceso. Úsalo una vez y luego revisa consola/reportes; no lo repitas si el bloqueo es evidencia externa.",
            "Runs the full process flow. Use it once, then review console/reports; do not repeat if the blocker is external evidence.",
        )
    if "solo actualizar mapa" in low or "update map" in low or "actualizar mapa" in low:
        return T("Refresca el mapa dinámico sin recalcular todo.", "Refreshes the dynamic map without recalculating everything.")
    if "abrir reportes" in low or "open reports" in low:
        return T("Abre reportes existentes para revisión.", "Opens existing reports for review.")
    if "limpiar consola" in low:
        return T("Limpia la consola visual; no cambia resultados.", "Clears the visual console; it does not change results.")
    if "ejecutar cartera" in low or "run portfolio" in low:
        return T("Regenera Candidate Factory. Úsalo solo si cambió la evidencia o configuración.", "Regenerates Candidate Factory. Use it only if evidence or configuration changed.")
    if "cargar reporte" in low or "load report" in low:
        return T("Carga el reporte existente sin recalcular.", "Loads the existing report without recalculating.")
    if "abrir carpeta" in low or "open folder" in low:
        return T("Abre la carpeta de resultados generados.", "Opens the generated results folder.")
    if "generar plan" in low:
        return T("Genera el plan V30 y sus tareas. No agrega evidencia experimental por sí mismo.", "Generates the V30 plan and tasks. It does not add experimental evidence by itself.")
    if "t06" in low or "expert packet" in low:
        return T("Genera paquete de revisión experta conservadora.", "Generates a conservative expert-review package.")
    if "brief" in low:
        return T("Genera un resumen externo no confidencial para revisión humana.", "Generates a non-confidential external summary for human review.")
    if "paquete zip" in low or "zip" in low:
        return T("Empaqueta material revisable; no envía automáticamente.", "Packages reviewable material; it does not send automatically.")
    if "crear plantillas" in low:
        return T("Crea CSV/plantillas para que se ingrese evidencia real. No inventa evidencia.", "Creates CSV/templates for entering real evidence. It does not invent evidence.")
    if "ingerir evidencia" in low:
        return T("Procesa evidencia local ingresada en plantillas. Si no hay evidencia real, no resuelve el bloqueo.", "Processes local evidence entered in templates. If no real evidence exists, it does not solve the blocker.")
    if "expandir candidatos" in low:
        return T("Expande candidatos con información controlada; requiere evidencia real para mejorar el estado.", "Expands candidates with controlled information; real evidence is required to improve state.")
    if "gap" in low:
        return T("Abre o genera la matriz de brechas.", "Opens or generates the gap matrix.")
    if "readiness" in low:
        return T("Resume preparación y bloqueos; LAB_READY sigue en 0 si falta evidencia.", "Summarizes readiness and blockers; LAB_READY remains 0 if evidence is missing.")
    if "reporte" in low or "report" in low:
        return T("Abre o genera un reporte revisable, no una conclusión biológica.", "Opens or generates a reviewable report, not a biological conclusion.")
    if "ejecutar" in low or "run" in low:
        return T("Ejecuta ese subpaso específico. Revisa salida y consola antes de continuar.", "Runs that specific sub-step. Review output and console before continuing.")
    if "abrir" in low or "open" in low:
        return T("Abre un archivo, carpeta o reporte existente para revisión.", "Opens an existing file, folder or report for review.")
    return T("Botón visible de esta pantalla. Revisa su salida antes de avanzar.", "Visible button on this screen. Review its output before advancing.")


# ---------------------------------------------------------------------------
# Modal UI
# ---------------------------------------------------------------------------

class ScrollFrame(tk.Frame):
    def __init__(self, parent: tk.Widget):
        super().__init__(parent, bg=COL["bg"])
        self.canvas = tk.Canvas(self, bg=COL["bg"], highlightthickness=0)
        self.inner = tk.Frame(self.canvas, bg=COL["bg"])
        sb = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        self.win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win, width=e.width))


def card(parent: tk.Widget, title: str, body: str, color: str | None = None) -> None:
    frame = tk.Frame(parent, bg=COL["panel"], highlightbackground="#d7e2f2", highlightthickness=1)
    frame.pack(fill="x", padx=12, pady=6)
    tk.Label(
        frame, text=title, bg=COL["panel"], fg=color or COL["blue"],
        font=("Segoe UI", 11, "bold"), anchor="w",
    ).pack(fill="x", padx=12, pady=(10, 2))
    tk.Label(
        frame, text=body, bg=COL["panel"], fg=COL["ink"], font=("Segoe UI", 9),
        justify="left", wraplength=900, anchor="w",
    ).pack(fill="x", padx=12, pady=(0, 10))


def draw_flow(canvas: tk.Canvas, info: dict[str, Any]) -> None:
    canvas.delete("all")
    width = max(900, canvas.winfo_width() or 900)
    labels = [x.strip() for x in TR(info["flow"]).split("→")]
    canvas.create_text(24, 24, anchor="nw", text=TR(info["title"]), font=("Segoe UI", 18, "bold"), fill=COL["ink"])
    y = 88
    if not labels:
        labels = [T("Entrada", "Input"), T("Proceso", "Process"), T("Salida", "Output")]
    step_w = max(150, int((width - 80) / max(1, len(labels))))
    for i, label in enumerate(labels):
        x = 32 + i * step_w
        fill = "#eff6ff" if i < 2 else "#f0fdf4" if i < len(labels) - 1 else "#fff7ed"
        outline = [COL["blue"], "#0284c7", COL["green"], COL["amber"], COL["purple"], "#0f766e"][i % 6]
        box_w = min(145, step_w - 18)
        canvas.create_rectangle(x, y, x + box_w, y + 78, fill=fill, outline=outline, width=2)
        canvas.create_text(x + box_w / 2, y + 39, text=label, width=max(120, box_w - 16),
                           font=("Segoe UI", 9, "bold"), justify="center", fill=COL["ink"])
        if i < len(labels) - 1:
            canvas.create_line(x + box_w + 3, y + 39, x + step_w - 10, y + 39,
                               arrow="last", width=2, fill="#64748b")
    canvas.create_text(32, y + 118, anchor="nw", width=width - 70, text=T(
        "Este flujo visual explica la pantalla actual. No cambia resultados, gates ni LAB_READY.",
        "This visual flow explains the current screen. It does not change results, gates or LAB_READY.",
    ), fill=COL["muted"], font=("Segoe UI", 10))


class ContextHelpModal(tk.Toplevel):
    def __init__(self, owner: tk.Widget, key: str, buttons: list[str]):
        self.key = key if key in SCREEN_HELP else "map"
        self.info = SCREEN_HELP[self.key]
        self.buttons = buttons
        super().__init__(owner)
        self.title("❔ " + TR(self.info["title"]))
        self.geometry("1000x730")
        self.minsize(820, 600)
        self.configure(bg=COL["bg"])
        try:
            self.transient(owner.winfo_toplevel())
        except Exception:
            pass
        self.build()
        # Re-render EN VIVO al cambiar idioma con la ventana abierta (ES<->EN).
        try:
            i18n.on_change(self._relang)
        except Exception:
            pass

    def _relang(self) -> None:
        """Reconstruye el contenido en el idioma activo sin cerrar la ventana."""
        try:
            if not self.winfo_exists():
                i18n.off(self._relang)
                return
            self.title("❔ " + TR(self.info["title"]))
            for w in self.winfo_children():
                w.destroy()
            self.build()
        except Exception:
            pass

    def destroy(self) -> None:  # noqa: D401 - limpia el listener al cerrar
        try:
            i18n.off(self._relang)
        except Exception:
            pass
        super().destroy()

    def build(self) -> None:
        header = tk.Frame(self, bg=COL["head"])
        header.pack(fill="x")
        tk.Label(header, text="❔ " + TR(self.info["title"]), bg=COL["head"], fg="#e0f2fe",
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(header, text=T("Ayuda exacta por navegación explícita — V34.3",
                                "Exact help by explicit navigation — V34.3"),
                 bg=COL["head"], fg="#9fb0ca", font=("Segoe UI", 10)).pack(anchor="w", padx=16, pady=(0, 10))

        warn = tk.Frame(self, bg="#fff7ed", highlightbackground=COL["amber"], highlightthickness=1)
        warn.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(warn, text=status_warning(), bg="#fff7ed", fg="#7c2d12", font=("Segoe UI", 9, "bold"),
                 justify="left", wraplength=920).pack(fill="x", padx=12, pady=8)

        if ttk is not None:
            nb = ttk.Notebook(self)
            nb.pack(fill="both", expand=True, padx=10, pady=8)
            self._add_tab(nb, T("Resumen", "Overview"), self._overview)
            self._add_flow_tab(nb)
            self._add_tab(nb, T("Paso a paso", "Step by step"), self._steps)
            self._add_tab(nb, T("Primer botón", "First button"), self._first)
            self._add_tab(nb, T("Botones de esta pantalla", "Buttons on this screen"), self._buttons)
            self._add_tab(nb, T("Entradas/salidas", "Inputs/outputs"), self._io)
            self._add_tab(nb, T("Estados", "Status"), self._status)
            self._add_tab(nb, T("Límites", "Limits"), self._limits)
            self._add_tab(nb, T("Siguiente paso", "Next step"), self._next)
        else:
            sf = ScrollFrame(self)
            sf.pack(fill="both", expand=True)
            for fn in (self._overview, self._steps, self._first, self._buttons, self._io, self._status, self._limits, self._next):
                fn(sf.inner)

        tk.Button(self, text=T("Cerrar", "Close"), command=self.destroy, bg="#64748b", fg="white",
                  relief="flat", padx=14, pady=6).pack(side="right", padx=12, pady=10)

    def _add_tab(self, nb: Any, title: str, fn: Callable[[tk.Widget], None]) -> None:
        sf = ScrollFrame(nb)
        nb.add(sf, text=title)
        fn(sf.inner)

    def _add_flow_tab(self, nb: Any) -> None:
        frame = tk.Frame(nb, bg=COL["bg"])
        nb.add(frame, text=T("Flujo visual", "Visual flow"))
        canvas = tk.Canvas(frame, bg=COL["bg"], height=430, highlightthickness=0)
        canvas.pack(fill="both", expand=True, padx=8, pady=8)
        canvas.bind("<Configure>", lambda _e: draw_flow(canvas, self.info))
        draw_flow(canvas, self.info)

    def _overview(self, parent: tk.Widget) -> None:
        card(parent, T("Qué hace esta ventana", "What this screen does"), TR(self.info["what"]), COL["blue"])
        card(parent, T("Por qué esta ayuda corresponde a la pantalla", "Why this help matches this screen"),
             T("La pantalla se identifica por navegación explícita y por el widget/panel seleccionado, no por texto del menú lateral.",
               "The screen is identified by explicit navigation and by the selected widget/panel, not by sidebar text."),
             COL["green"])

    def _steps(self, parent: tk.Widget) -> None:
        card(parent, T("Paso a paso recomendado", "Recommended step by step"), TR(self.info["steps"]), COL["green"])

    def _first(self, parent: tk.Widget) -> None:
        card(parent, T("Qué tocar primero", "What to click first"), TR(self.info["first"]), COL["amber"])

    def _buttons(self, parent: tk.Widget) -> None:
        if not self.buttons:
            card(parent, T("Sin botones visibles detectados", "No visible buttons detected"),
                 T("No se detectaron botones dentro del panel activo. Usa el paso a paso y las salidas descritas.",
                   "No buttons were detected inside the active panel. Use the step-by-step guidance and described outputs."),
                 COL["amber"])
            return
        for text in self.buttons:
            card(parent, text, explain_button(text), COL["blue"])

    def _io(self, parent: tk.Widget) -> None:
        card(parent, T("Entradas", "Inputs"), TR(self.info["inputs"]), COL["blue"])
        card(parent, T("Salidas", "Outputs"), TR(self.info["outputs"]), COL["green"])

    def _status(self, parent: tk.Widget) -> None:
        states = [
            ("LAB_READY = 0", T("No hay salida lista para avance automático.", "No output is ready for automatic advancement.")),
            ("FALLBACK_RULE_BASED", T("Reglas conservadoras por datos/controles insuficientes.", "Conservative rules due to insufficient data/controls.")),
            ("INSUFFICIENT_DATA", T("Faltan datos, controles o evidencia externa.", "Data, controls or external evidence are missing.")),
            ("DATA_GAP", T("Brecha de evidencia externa; no se resuelve repitiendo motores.", "External evidence gap; it is not solved by repeating engines.")),
            ("RED / AMBER / GREEN", T("RED bloquea; AMBER requiere evidencia; GREEN no implica avance automático.", "RED blocks; AMBER requires evidence; GREEN does not imply automatic advancement.")),
        ]
        for title, body in states:
            card(parent, title, body, COL["blue"])

    def _limits(self, parent: tk.Widget) -> None:
        card(parent, T("Qué NO significa", "What this does NOT mean"),
             T("No es confirmación biológica.\nNo declara avance automático.\nNo cambia gates, scoring ni LAB_READY.\nNo reemplaza revisión experta ni evidencia externa.",
               "It is not biological confirmation.\nIt does not declare automatic advancement.\nIt does not change gates, scoring or LAB_READY.\nIt does not replace expert review or external evidence."),
             COL["red"])
        card(parent, T("Lenguaje seguro", "Safe language"),
             T("Usar: hipótesis computacional, paquete para revisión experta, pendiente de evidencia externa, no uso clínico, revisión conservadora.",
               "Use: computational hypothesis, expert-review package, pending external evidence, no clinical use, conservative review."),
             COL["green"])

    def _next(self, parent: tk.Widget) -> None:
        card(parent, T("Siguiente acción segura", "Next safe action"), TR(self.info["next"]), COL["amber"])


# ---------------------------------------------------------------------------
# Installation helpers
# ---------------------------------------------------------------------------

def open_context_help(app: Any) -> None:
    key = current_screen_key(app)
    panel = current_panel_widget(app, key)
    buttons = collect_panel_buttons(panel)
    ContextHelpModal(app.root, key, buttons)


def remove_legacy_help_buttons(root: tk.Widget) -> None:
    """Remove old injected V34 buttons without touching native menus/sidebar."""
    try:
        children = list(root.winfo_children())
    except Exception:
        return

    for child in children:
        try:
            if isinstance(child, tk.Button):
                text = str(child.cget("text") or "").strip().lower()
                if (text.startswith("❔") or "v34" in text) and not getattr(child, "_v343_keep", False):
                    child.destroy()
                    continue
        except Exception:
            pass
        remove_legacy_help_buttons(child)


def install_header_button(app: Any) -> None:
    remove_legacy_help_buttons(app.root)
    header = getattr(app, "_header", None) or app.root
    existing = getattr(app, "_v343_help_btn", None)

    if existing is not None:
        try:
            existing.configure(text=T("❔ Ayuda pantalla", "❔ Screen help"), command=lambda a=app: open_context_help(a))
            return
        except Exception:
            pass

    btn = tk.Button(
        header,
        text=T("❔ Ayuda pantalla", "❔ Screen help"),
        command=lambda a=app: open_context_help(a),
        bg=COL["amber"],
        fg="#111827",
        activebackground="#fbbf24",
        activeforeground="#111827",
        relief="flat",
        cursor="hand2",
        font=("Segoe UI", 8, "bold"),
        padx=8,
        pady=3,
        bd=0,
    )
    setattr(btn, "_v343_keep", True)
    try:
        btn.pack(side="right", padx=3, pady=10)
    except Exception:
        btn.place(relx=1.0, x=-10, y=8, anchor="ne")
    app._v343_help_btn = btn


def bind_notebook_tracking(app: Any) -> None:
    if getattr(app, "_v343_notebook_tracking", False):
        return
    app._v343_notebook_tracking = True

    def update(_event=None) -> None:
        key = find_selected_panel_key(app)
        if key:
            set_screen_key(app, key)

    def walk(w: Any) -> None:
        try:
            children = w.winfo_children()
        except Exception:
            return
        for child in children:
            try:
                if ttk is not None and isinstance(child, ttk.Notebook):
                    child.bind("<<NotebookTabChanged>>", update, add="+")
            except Exception:
                pass
            walk(child)

    try:
        walk(app.root)
        app.root.after(300, update)
    except Exception:
        pass


def apply_v34_3_explicit_navigation_help_registry(MainWindow: Any) -> None:
    global _PATCHED
    if _PATCHED or getattr(MainWindow, "_v343_explicit_navigation_help_registry", False):
        return
    _PATCHED = True

    old_build = MainWindow._build_ui
    old_apply_lang = getattr(MainWindow, "_apply_lang", None)
    old_select_map = getattr(MainWindow, "_select_map", None)
    old_select_home = getattr(MainWindow, "_select_home", None)
    old_select_help = getattr(MainWindow, "_select_help", None)
    old_select_v30 = getattr(MainWindow, "_select_v30_research", None)
    old_select_etapa = getattr(MainWindow, "_select_etapa", None)
    old_select_process = getattr(MainWindow, "_select_process_center", None)
    old_select_candidates = getattr(MainWindow, "_select_candidate_factory", None)
    old_run_candidate_factory = getattr(MainWindow, "_run_candidate_factory_from_nav", None)
    old_navigate = getattr(MainWindow, "_navigate_from_infographic", None)

    def build(self: Any) -> None:
        old_build(self)
        set_screen_key(self, "map")
        bind_notebook_tracking(self)
        install_header_button(self)

    def apply_lang(self: Any) -> None:
        if callable(old_apply_lang):
            old_apply_lang(self)
        try:
            install_header_button(self)
        except Exception:
            pass

    def select_map(self: Any) -> None:
        if callable(old_select_map):
            old_select_map(self)
        set_screen_key(self, "map")

    def select_home(self: Any) -> None:
        if callable(old_select_home):
            old_select_home(self)
        set_screen_key(self, "home")

    def select_help(self: Any) -> None:
        if callable(old_select_help):
            old_select_help(self)
        set_screen_key(self, "help_center")

    def select_v30(self: Any) -> None:
        if callable(old_select_v30):
            old_select_v30(self)
        set_screen_key(self, "v30_research")

    def select_process(self: Any) -> None:
        if callable(old_select_process):
            old_select_process(self)
        set_screen_key(self, "process_center")

    def select_candidates(self: Any) -> None:
        if callable(old_select_candidates):
            old_select_candidates(self)
        set_screen_key(self, "candidates")

    def run_candidate_factory_from_nav(self: Any) -> None:
        if callable(old_run_candidate_factory):
            old_run_candidate_factory(self)
        set_screen_key(self, "candidates")

    def select_etapa(self: Any, etapa_num: str, subtab_label: str | None = None) -> None:
        if callable(old_select_etapa):
            old_select_etapa(self, etapa_num, subtab_label)
        key = ETAPA_KEYS.get((str(etapa_num), str(subtab_label))) if subtab_label is not None else None
        if key is None:
            key = {"0": "setup", "1": "dashboard", "2": "big_data", "3": "experts", "4": "ip"}.get(str(etapa_num), "map")
        set_screen_key(self, key)

    def navigate_from_infographic(self: Any, target: str) -> None:
        if callable(old_navigate):
            old_navigate(self, target)
        key = NAV_KEYS.get(str(target), None)
        if key:
            set_screen_key(self, key)

    MainWindow._build_ui = build
    if callable(old_apply_lang):
        MainWindow._apply_lang = apply_lang
    if callable(old_select_map):
        MainWindow._select_map = select_map
    if callable(old_select_home):
        MainWindow._select_home = select_home
    if callable(old_select_help):
        MainWindow._select_help = select_help
    if callable(old_select_v30):
        MainWindow._select_v30_research = select_v30
    if callable(old_select_etapa):
        MainWindow._select_etapa = select_etapa
    if callable(old_select_process):
        MainWindow._select_process_center = select_process
    if callable(old_select_candidates):
        MainWindow._select_candidate_factory = select_candidates
    if callable(old_run_candidate_factory):
        MainWindow._run_candidate_factory_from_nav = run_candidate_factory_from_nav
    if callable(old_navigate):
        MainWindow._navigate_from_infographic = navigate_from_infographic

    MainWindow._v343_explicit_navigation_help_registry = True
