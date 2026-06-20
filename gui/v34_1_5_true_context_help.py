# -*- coding: utf-8 -*-
"""V34.1.5 — True contextual help.

Fixes two problems:
1) Help content must match the current screen, not generic help.
2) No "help button varicella" and no interface jitter.

Design:
- One stable top button: "❔ Ayuda pantalla / ❔ Screen help".
- Detects current screen only when the user clicks the button.
- Reads visible buttons from the current GUI and explains those actual buttons.
- Does not inject help buttons into modal cards or repeated containers.
- Does not use continuous layout-changing scans.

UX/documentation only. Does not touch engines, gates, scoring, Candidate Factory,
LAB_READY, or multiagente_conn.
"""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from typing import Any

try:
    from tkinter import ttk
except Exception:
    ttk = None  # type: ignore

try:
    from gui import i18n  # type: ignore
except Exception:
    class _I:
        def is_english(self) -> bool:
            return False
    i18n = _I()  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
STATUS_JSON = ROOT / "dynamic_map" / "dynamic_status.json"
_PATCHED = False

C = {
    "bg": "#f8fafc",
    "panel": "#ffffff",
    "head": "#0b1628",
    "ink": "#0f172a",
    "muted": "#475569",
    "blue": "#2563eb",
    "green": "#16a34a",
    "amber": "#f59e0b",
    "red": "#dc2626",
    "line": "#cbd5e1",
}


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
        return value.get("en" if is_en() else "es") or value.get("es") or value.get("en") or ""
    return str(value or "")


def nums(items: list[str]) -> str:
    return "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def bullets(items: list[str]) -> str:
    return "\n".join("• " + x for x in items)


SCREEN_HELP = {
    "map": {
        "title": B("Mapa / Ruta principal", "Map / Main route"),
        "matches": ["Centro de Ruta CONN-CURE", "Mapa", "Map"],
        "what": B(
            "Esta pantalla muestra el mapa conceptual de avance: predicción, atlas, localización, seguridad y revisión experta. Sirve para ver dónde está bloqueado el flujo y qué frente debe atacarse.",
            "This screen shows the conceptual progress map: prediction, atlas, localization, safety and expert review. It helps you see where the workflow is blocked and which front must be addressed.",
        ),
        "steps": B(
            nums([
                "Mira la barra superior: candidatos seguros, hipótesis presentables y brecha actual.",
                "Ubica la etapa con menor avance o marcada como pendiente.",
                "Si falta MS/IHC/segundo dataset/Dim 5, no corras ciclos en bucle.",
                "Abre V33 o paquete experto para convertir la brecha en preguntas externas.",
                "Vuelve al mapa solo para confirmar que el estado se actualizó.",
            ]),
            nums([
                "Check the top bar: safe candidates, presentable hypotheses and current gap.",
                "Locate the stage with the lowest progress or marked as pending.",
                "If MS/IHC/second dataset/Dim 5 is missing, do not run cycles in a loop.",
                "Open V33 or the expert package to turn the gap into external questions.",
                "Return to the map only to confirm the status was updated.",
            ]),
        ),
        "inputs": B("dynamic_status.json, reportes de Big Data/Cure Path/V33/Safety y estado de candidatos.",
                    "dynamic_status.json, Big Data/Cure Path/V33/Safety reports and candidate status."),
        "outputs": B("Visualización de etapa, bloqueo, score y siguiente acción segura.",
                     "Visualization of stage, blocker, score and next safe action."),
        "next": B("Si el mapa ya dice que falta evidencia, abre V33 Evidencia o paquete experto; no repitas motores.",
                  "If the map already says evidence is missing, open V33 Evidence or the expert package; do not repeat engines."),
    },
    "candidates": {
        "title": B("Candidatos / Candidate Factory", "Candidates / Candidate Factory"),
        "matches": ["Candidate Factory", "Evidence Portfolio", "Candidatos", "Candidates"],
        "what": B(
            "Esta pantalla trabaja con la cartera de hipótesis/candidatos computacionales. No valida biología. Su función es ejecutar o revisar la cartera, cargar el reporte y abrir la carpeta de resultados.",
            "This screen works with the computational hypothesis/candidate portfolio. It does not validate biology. Its role is to run or review the portfolio, load the report and open the results folder.",
        ),
        "steps": B(
            nums([
                "Presiona 'Ejecutar cartera' solo si necesitas regenerar el portfolio.",
                "Presiona 'Cargar reporte' para ver el reporte existente sin recalcular.",
                "Presiona 'Abrir carpeta resultados' para revisar CSV/MD/HTML generados.",
                "Lee el semáforo RED/AMBER/GREEN y el bloqueador de cada candidato.",
                "Si el bloqueador es evidencia externa, pasa a V33/Evidencia o Expertos, no sigas regenerando cartera.",
            ]),
            nums([
                "Click 'Run portfolio' only if you need to regenerate the portfolio.",
                "Click 'Load report' to view the existing report without recalculating.",
                "Click 'Open results folder' to inspect generated CSV/MD/HTML files.",
                "Read the RED/AMBER/GREEN status and the blocker for each candidate.",
                "If the blocker is external evidence, move to V33/Evidence or Experts instead of regenerating the portfolio.",
            ]),
        ),
        "inputs": B("Seeds/rutas, Candidate Factory, safety gates, reportes previos, carpeta candidate_factory/results.",
                    "Seeds/routes, Candidate Factory, safety gates, previous reports, candidate_factory/results folder."),
        "outputs": B("Portfolio computacional, reporte, CSV/MD/HTML y bloqueadores por candidato.",
                     "Computational portfolio, report, CSV/MD/HTML and blockers per candidate."),
        "next": B("Atacar el bloqueador de cada candidato: MS, IHC, segundo dataset, Dim 5, PET/localización o safety.",
                  "Address each candidate blocker: MS, IHC, second dataset, Dim 5, PET/localization or safety."),
    },
    "process": {
        "title": B("Procesos", "Processes"),
        "matches": ["Centro de Procesos CONN-CURE", "Procesos", "Processes"],
        "what": B(
            "Esta pantalla ejecuta pasos ordenados del flujo: preparar evidencia local, evaluar rutas, fabricar candidatos, actualizar mapa y revisar reportes.",
            "This screen runs ordered workflow steps: prepare local evidence, evaluate routes, build candidates, update map and review reports.",
        ),
        "steps": B(
            nums([
                "Usa 'Ejecutar flujo seguro completo' una sola vez si necesitas actualizar todo.",
                "Usa 'Solo actualizar mapa' cuando ya hay reportes y solo quieres refrescar el estado.",
                "Usa 'Abrir reportes' para revisar salidas sin recalcular.",
                "Lee la consola de ejecución.",
                "Si el resultado dice DATA_GAP o falta evidencia externa, detén el ciclo y prepara revisión experta.",
            ]),
            nums([
                "Use 'Run full safe flow' once if you need to update everything.",
                "Use 'Only update map' when reports already exist and you only want to refresh status.",
                "Use 'Open reports' to review outputs without recalculating.",
                "Read the execution console.",
                "If the result says DATA_GAP or missing external evidence, stop the loop and prepare expert review.",
            ]),
        ),
        "inputs": B("Scripts locales, data, dynamic_status.json y reportes existentes.",
                    "Local scripts, data, dynamic_status.json and existing reports."),
        "outputs": B("Consola, reportes actualizados, mapa dinámico y estado de proceso.",
                     "Console, updated reports, dynamic map and process status."),
        "next": B("Después de ejecutar una vez, abre reportes/V33. No repetir si el bloqueo es evidencia.",
                  "After running once, open reports/V33. Do not repeat if the blocker is evidence."),
    },
    "big_data": {
        "title": B("Big Data / Atlas", "Big Data / Atlas"),
        "matches": ["APA Big Data Model", "Atlas"],
        "what": B(
            "Esta pantalla revisa datos, variables, labels, fallback, predicciones y benchmark. Sirve para saber si el modelo tiene datos suficientes o está usando reglas conservadoras.",
            "This screen reviews data, variables, labels, fallback, predictions and benchmark. It tells whether the model has enough data or is using conservative rules.",
        ),
        "steps": B(
            nums([
                "Abre Data Lake para revisar fuentes.",
                "Abre Feature Store para revisar variables.",
                "Abre Labels para confirmar controles.",
                "Si Train/Fallback muestra FALLBACK_RULE_BASED, no interpretar como ML robusto.",
                "Usa Benchmark antes de interpretar Predictions.",
                "Export CPF solo alimenta Cure Path; no valida biología.",
            ]),
            nums([
                "Open Data Lake to review sources.",
                "Open Feature Store to review variables.",
                "Open Labels to confirm controls.",
                "If Train/Fallback shows FALLBACK_RULE_BASED, do not interpret it as robust ML.",
                "Use Benchmark before interpreting Predictions.",
                "Export CPF only feeds Cure Path; it does not validate biology.",
            ]),
        ),
        "inputs": B("Data Lake, Feature Store, labels, controles y predicciones.",
                    "Data Lake, Feature Store, labels, controls and predictions."),
        "outputs": B("Predictions, benchmark, export CPF y reportes Big Data.",
                     "Predictions, benchmark, CPF export and Big Data reports."),
        "next": B("Si hay INSUFFICIENT_DATA, buscar dataset/control/evidencia externa antes de reentrenar.",
                  "If there is INSUFFICIENT_DATA, obtain dataset/control/external evidence before retraining."),
    },
    "cure_path": {
        "title": B("Cure Path Finder", "Cure Path Finder"),
        "matches": ["CURE PATH FINDER", "V30 Investigación"],
        "what": B(
            "Esta pantalla prioriza rutas revisables: PET/localización, MS/Peptide-HLA, IHC/proteína, safety y revisión experta.",
            "This screen prioritizes reviewable routes: PET/localization, MS/Peptide-HLA, IHC/protein, safety and expert review.",
        ),
        "steps": B(
            nums([
                "Lee Automatic LAB_READY.",
                "Lee Top route y Best Current Path.",
                "Lee Main blocker.",
                "Si aparece PET_IMAGING, interprétalo como ruta de localización/diagnóstico a revisar, no como acción directa.",
                "Abre reporte completo y paquete experto.",
            ]),
            nums([
                "Read Automatic LAB_READY.",
                "Read Top route and Best Current Path.",
                "Read Main blocker.",
                "If PET_IMAGING appears, interpret it as a localization/diagnostic route to review, not as therapy.",
                "Open the full report and expert package.",
            ]),
        ),
        "inputs": B("Predictions, export Big Data, portfolio, safety gates y brechas.",
                    "Predictions, Big Data export, portfolio, safety gates and gaps."),
        "outputs": B("Best Current Path, Top route, Main blocker, Next evidence y Expert question.",
                     "Best Current Path, Top route, Main blocker, Next evidence and Expert question."),
        "next": B("Preparar paquete externo PET/MS/IHC según la brecha dominante.",
                  "Prepare external PET/MS/IHC package according to the dominant gap."),
    },
    "v33": {
        "title": B("Evidencia V33", "Evidence V33"),
        "matches": ["V33 Evidencia", "Evidence V33"],
        "what": B(
            "Esta pantalla convierte brechas en Gap Matrix, Readiness, preguntas experto y plantillas.",
            "This screen turns gaps into Gap Matrix, Readiness, expert questions and templates.",
        ),
        "steps": B(
            nums([
                "Ejecuta V33 completo una vez.",
                "Abre Gap CSV.",
                "Abre Readiness para saber por qué LAB_READY sigue en 0.",
                "Abre Preguntas experto.",
                "Crea plantillas de contacto o revisión.",
            ]),
            nums([
                "Run full V33 once.",
                "Open Gap CSV.",
                "Open Readiness to know why LAB_READY remains 0.",
                "Open Expert questions.",
                "Create contact or review templates.",
            ]),
        ),
        "inputs": B("Ranking, DATA_GAP, Cure Path, Safety y predicciones.",
                    "Ranking, DATA_GAP, Cure Path, Safety and predictions."),
        "outputs": B("Gap CSV, Readiness, preguntas experto, plantillas y Doc V33.",
                     "Gap CSV, Readiness, expert questions, templates and Doc V33."),
        "next": B("Usar preguntas experto y plantillas para atacar evidencia faltante.",
                  "Use expert questions and templates to address missing evidence."),
    },
    "safety": {
        "title": B("Seguridad / gates", "Safety / gates"),
        "matches": ["Riesgo", "Seguridad", "Safety", "gates"],
        "what": B(
            "Esta pantalla revisa falsación, off-target, tejido sano, adrenal normal, CYP11B1 y gates funcionales.",
            "This screen reviews falsification, off-target, healthy tissue, normal adrenal, CYP11B1 and functional gates.",
        ),
        "steps": B(
            nums([
                "Revisa tejido sano.",
                "Revisa adrenal normal.",
                "Revisa CYP11B1/CYP11B2.",
                "Resuelve AMBER.",
                "Mantén LAB_READY=0 si falta evidencia.",
            ]),
            nums([
                "Review healthy tissue.",
                "Review normal adrenal.",
                "Review CYP11B1/CYP11B2.",
                "Resolve AMBER.",
                "Keep LAB_READY=0 if evidence is missing.",
            ]),
        ),
        "inputs": B("BLAST, tejido sano, adrenal normal, CYP11B1 y esteroidogénesis.",
                    "BLAST, healthy tissue, normal adrenal, CYP11B1 and steroidogenesis."),
        "outputs": B("Semáforo RED/AMBER/GREEN, blocker y preguntas de safety.",
                     "RED/AMBER/GREEN state, blocker and safety questions."),
        "next": B("No avanzar hasta resolver off-target y evidencia externa.",
                  "Do not advance until off-target and external evidence are resolved."),
    },
    "experts": {
        "title": B("Expertos / outreach", "Experts / outreach"),
        "matches": ["Expertos", "Outreach", "Experts"],
        "what": B(
            "Esta pantalla prepara revisión externa, plantillas, preguntas y seguimiento.",
            "This screen prepares external review, templates, questions and tracking.",
        ),
        "steps": B(
            nums([
                "Abre brief no confidencial.",
                "Abre preguntas experto.",
                "Elige experto correcto.",
                "Envía solo preguntas concretas.",
                "Registra respuesta y acción derivada.",
            ]),
            nums([
                "Open non-confidential brief.",
                "Open expert questions.",
                "Choose the suitable expert.",
                "Send only concrete questions.",
                "Record response and derived action.",
            ]),
        ),
        "inputs": B("Brief, blueprint, preguntas, plantillas y tracker.",
                    "Brief, blueprint, questions, templates and tracker."),
        "outputs": B("Correo revisable, tracker, respuesta y acción derivada.",
                     "Reviewable email, tracker, response and derived action."),
        "next": B("Enviar solo resumen no confidencial al experto adecuado.",
                  "Send only non-confidential summary to the suitable expert."),
    },
    "ip": {
        "title": B("IP / trazabilidad", "IP / traceability"),
        "matches": ["IP", "Trazabilidad", "Traceability"],
        "what": B(
            "Esta pantalla registra fechas, archivos críticos, .ots y trazabilidad.",
            "This screen records dates, critical files, .ots and traceability.",
        ),
        "steps": B(
            nums([
                "Selecciona archivos críticos.",
                "Estampa antes de compartir.",
                "Conserva .ots junto a reportes.",
                "Verifica si hace falta.",
            ]),
            nums([
                "Select critical files.",
                "Timestamp before sharing.",
                "Keep .ots next to reports.",
                "Verify if needed.",
            ]),
        ),
        "inputs": B("Archivos críticos, reportes, logs y .ots.",
                    "Critical files, reports, logs and .ots."),
        "outputs": B("Timestamp, .ots, verificación y trazabilidad.",
                     "Timestamp, .ots, verification and traceability."),
        "next": B("Estampar paquete antes de compartir.",
                  "Timestamp package before sharing."),
    },
}


def read_status_warning() -> str:
    raw = ""
    try:
        raw = json.dumps(json.loads(STATUS_JSON.read_text(encoding="utf-8")), ensure_ascii=False).lower()
    except Exception:
        pass
    out = []
    if any(s in raw for s in ["lab_ready", "data_gap", "ihc", "ms", "dim 5", "second dataset", "insufficient"]):
        out.append(T("No avanzar automáticamente: preparar paquete experto y revisar evidencia faltante.",
                     "Do not advance automatically: prepare expert package and review missing evidence."))
    if "fallback_rule_based" in raw or "insufficient_data" in raw:
        out.append(T("Modo fallback: reglas conservadoras, no ML robusto.",
                     "Fallback mode: conservative rules, not robust ML."))
    if not out:
        out.append(T("Revisar estados, brechas y siguiente acción segura.",
                     "Review statuses, gaps and next safe action."))
    return bullets(out)


def get_visible_texts(root: tk.Widget) -> list[str]:
    texts = []
    def walk(w: tk.Widget):
        try:
            children = w.winfo_children()
        except Exception:
            return
        for child in children:
            try:
                if child.winfo_viewable() and isinstance(child, (tk.Label, tk.Button)):
                    txt = str(child.cget("text") or "").strip()
                    if txt:
                        texts.append(txt)
            except Exception:
                pass
            walk(child)
    walk(root)
    return texts


def get_visible_buttons(root: tk.Widget) -> list[str]:
    found = []
    def walk(w: tk.Widget):
        try:
            children = w.winfo_children()
        except Exception:
            return
        for child in children:
            try:
                if child.winfo_viewable() and isinstance(child, tk.Button):
                    txt = str(child.cget("text") or "").strip()
                    low = txt.lower()
                    if txt and not low.startswith("❔") and "ayuda" not in low and "help" not in low:
                        if txt not in found:
                            found.append(txt)
            except Exception:
                pass
            walk(child)
    walk(root)
    return found


def detect_screen(root: tk.Widget) -> str:
    # Priority: visible title/header content.
    joined = "\n".join(get_visible_texts(root)).lower()
    # Strongest first
    for key in ["candidates", "process", "cure_path", "v33", "big_data", "safety", "experts", "ip", "map"]:
        info = SCREEN_HELP[key]
        for m in info["matches"]:
            if m.lower() in joined:
                return key
    return "map"


def explain_button(text: str) -> str:
    low = text.lower()
    if "ejecutar cartera" in low or "run portfolio" in low:
        return T("Regenera la cartera Candidate Factory. Úsalo solo si cambió la evidencia o configuración.",
                 "Regenerates the Candidate Factory portfolio. Use only if evidence or configuration changed.")
    if "cargar reporte" in low or "load report" in low:
        return T("Carga el reporte existente sin recalcular. Es el primer botón seguro para revisar.",
                 "Loads the existing report without recalculating. It is the first safe review button.")
    if "abrir carpeta" in low or "open folder" in low:
        return T("Abre la carpeta de resultados para revisar CSV/MD/HTML generados.",
                 "Opens the results folder to inspect generated CSV/MD/HTML.")
    if "flujo" in low or "flow" in low:
        return T("Ejecuta un flujo de actualización. No lo repitas si el bloqueo es evidencia externa.",
                 "Runs an update flow. Do not repeat if the blocker is external evidence.")
    if "mapa" in low or "map" in low:
        return T("Actualiza o abre el mapa visual de estado.",
                 "Updates or opens the visual status map.")
    if "reporte" in low or "report" in low:
        return T("Abre o genera un reporte revisable.",
                 "Opens or generates a reviewable report.")
    if "gap" in low:
        return T("Abre brechas de evidencia.",
                 "Opens evidence gaps.")
    if "readiness" in low:
        return T("Resume preparación y bloqueos; LAB_READY sigue en 0 si falta evidencia.",
                 "Summarizes readiness and blockers; LAB_READY stays 0 if evidence is missing.")
    return T("Botón detectado en esta pantalla. Revisar su salida y estados antes de continuar.",
             "Button detected in this screen. Review its output and statuses before continuing.")


class SF(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["bg"])
        self.cv = tk.Canvas(self, bg=C["bg"], highlightthickness=0)
        self.inner = tk.Frame(self.cv, bg=C["bg"])
        sb = tk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set)
        self.win = self.cv.create_window((0, 0), window=self.inner, anchor="nw")
        self.cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.inner.bind("<Configure>", lambda _e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfigure(self.win, width=e.width))


def card(parent, title, body, color=None):
    f = tk.Frame(parent, bg=C["panel"], highlightbackground="#d7e2f2", highlightthickness=1)
    f.pack(fill="x", padx=12, pady=6)
    tk.Label(f, text=title, bg=C["panel"], fg=color or C["blue"], font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=12, pady=(10, 2))
    tk.Label(f, text=body, bg=C["panel"], fg=C["ink"], font=("Segoe UI", 9), justify="left", wraplength=880, anchor="w").pack(fill="x", padx=12, pady=(0, 10))


def draw_flow(canvas, info):
    canvas.delete("all")
    title = TR(info["title"])
    parts = TR(info.get("what", "")).split(".")
    w = max(860, canvas.winfo_width() or 860)
    canvas.create_text(24, 24, anchor="nw", text=title, font=("Segoe UI", 18, "bold"), fill=C["ink"])
    y = 84
    labels = [T("Entrada", "Input"), T("Proceso", "Process"), T("Salida", "Output"), T("Revisión", "Review")]
    for i, lab in enumerate(labels):
        x = 32 + i * max(190, int((w - 80) / 4))
        canvas.create_rectangle(x, y, x + 160, y + 80, fill=["#eff6ff", "#f0fdf4", "#fff7ed", "#f5f3ff"][i], outline=[C["blue"], C["green"], C["amber"], "#7c3aed"][i], width=2)
        canvas.create_text(x + 80, y + 40, text=lab, width=140, justify="center", font=("Segoe UI", 10, "bold"), fill=C["ink"])
        if i < 3:
            canvas.create_line(x + 162, y + 40, x + max(190, int((w - 80) / 4)) - 6, y + 40, arrow="last", width=2, fill="#64748b")
    canvas.create_text(32, y + 120, anchor="nw", width=w - 70, text=T(
        "El flujo visual es una guía de revisión. No cambia el estado científico ni reemplaza evidencia externa.",
        "The visual flow is a review guide. It does not change scientific state or replace external evidence."
    ), font=("Segoe UI", 10), fill=C["muted"])


class Modal(tk.Toplevel):
    def __init__(self, owner: tk.Widget, key: str, buttons: list[str]):
        self.key = key
        self.info = SCREEN_HELP.get(key, SCREEN_HELP["map"])
        self.detected_buttons = buttons
        super().__init__(owner)
        self.title("❔ " + TR(self.info["title"]))
        self.geometry("980x720")
        self.minsize(820, 600)
        self.configure(bg=C["bg"])
        self.build()

    def build(self):
        head = tk.Frame(self, bg=C["head"])
        head.pack(fill="x")
        tk.Label(head, text="❔ " + TR(self.info["title"]), bg=C["head"], fg="#e0f2fe", font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(head, text=T("Ayuda contextual real de la pantalla actual — V34.1.5", "True contextual help for the current screen — V34.1.5"), bg=C["head"], fg="#9fb0ca", font=("Segoe UI", 10)).pack(anchor="w", padx=16, pady=(0, 10))

        warn = tk.Frame(self, bg="#fff7ed", highlightbackground=C["amber"], highlightthickness=1)
        warn.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(warn, text=read_status_warning(), bg="#fff7ed", fg="#7c2d12", font=("Segoe UI", 9, "bold"), justify="left", wraplength=900).pack(fill="x", padx=12, pady=8)

        if ttk:
            nb = ttk.Notebook(self)
            nb.pack(fill="both", expand=True, padx=10, pady=8)
            self.add_tab(nb, T("Resumen", "Overview"), self.tab_overview)
            self.add_flow(nb)
            self.add_tab(nb, T("Paso a paso", "Step by step"), self.tab_steps)
            self.add_tab(nb, T("Botones detectados", "Detected buttons"), self.tab_buttons)
            self.add_tab(nb, T("Entradas/salidas", "Inputs/outputs"), self.tab_io)
            self.add_tab(nb, T("Límites", "Limits"), self.tab_limits)
            self.add_tab(nb, T("Siguiente paso", "Next step"), self.tab_next)
        else:
            sf = SF(self)
            sf.pack(fill="both", expand=True)
            self.tab_overview(sf.inner)
            self.tab_steps(sf.inner)
            self.tab_buttons(sf.inner)
            self.tab_io(sf.inner)
            self.tab_limits(sf.inner)
            self.tab_next(sf.inner)

        tk.Button(self, text=T("Cerrar", "Close"), command=self.destroy, bg="#64748b", fg="white", relief="flat", padx=14, pady=6).pack(side="right", padx=12, pady=10)

    def add_tab(self, nb, title, fn):
        sf = SF(nb)
        nb.add(sf, text=title)
        fn(sf.inner)

    def add_flow(self, nb):
        f = tk.Frame(nb, bg=C["bg"])
        nb.add(f, text=T("Flujo visual", "Visual flow"))
        cv = tk.Canvas(f, bg=C["bg"], height=440, highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=8, pady=8)
        cv.bind("<Configure>", lambda _e: draw_flow(cv, self.info))
        draw_flow(cv, self.info)

    def tab_overview(self, p):
        card(p, T("Qué hace esta ventana", "What this screen does"), TR(self.info["what"]), C["blue"])
        card(p, T("Cuándo usarla", "When to use it"),
             T("Úsala cuando estés en esta pantalla y necesites saber qué botón tocar primero, qué genera y qué no significa.",
               "Use it when you are on this screen and need to know what button to click first, what it generates and what it does not mean."),
             C["green"])

    def tab_steps(self, p):
        card(p, T("Paso a paso recomendado", "Recommended step by step"), TR(self.info["steps"]), C["green"])

    def tab_buttons(self, p):
        if not self.detected_buttons:
            card(p, T("No se detectaron botones visibles", "No visible buttons detected"),
                 T("La ayuda muestra el flujo conceptual de la pantalla. Usa las acciones visibles de la pantalla principal.",
                   "The help shows the conceptual flow of the screen. Use the visible actions on the main screen."),
                 C["amber"])
            return
        for btn in self.detected_buttons:
            card(p, btn, explain_button(btn), C["blue"])

    def tab_io(self, p):
        card(p, T("Entradas", "Inputs"), TR(self.info["inputs"]), C["blue"])
        card(p, T("Salidas", "Outputs"), TR(self.info["outputs"]), C["green"])

    def tab_limits(self, p):
        card(p, T("Qué NO significa", "What this does NOT mean"),
             T("No es confirmación biológica.\nNo declara avance automático.\nNo cambia gates, scoring ni LAB_READY.\nNo reemplaza revisión experta ni evidencia externa.",
               "It is not biological confirmation.\nIt does not declare automatic advancement.\nIt does not change gates, scoring or LAB_READY.\nIt does not replace expert review or external evidence."),
             C["red"])

    def tab_next(self, p):
        card(p, T("Siguiente acción segura", "Next safe action"), TR(self.info["next"]), C["amber"])


def remove_old_injected_help_buttons(root: tk.Widget):
    try:
        children = list(root.winfo_children())
    except Exception:
        return
    for child in children:
        try:
            if isinstance(child, tk.Button):
                txt = str(child.cget("text") or "").lower().strip()
                if (txt.startswith("❔") or "v34" in txt) and not getattr(child, "_v3415_keep", False):
                    child.destroy()
                    continue
        except Exception:
            pass
        remove_old_injected_help_buttons(child)


def open_current_help(root: tk.Widget):
    key = detect_screen(root)
    buttons = get_visible_buttons(root)
    Modal(root, key, buttons)


def add_stable_button(self: Any):
    root = self.root
    remove_old_injected_help_buttons(root)
    header = getattr(self, "_header", None) or root

    existing = getattr(self, "_v3415_context_help_btn", None)
    if existing is not None:
        try:
            existing.configure(text=T("❔ Ayuda pantalla", "❔ Screen help"), command=lambda r=root: open_current_help(r))
            return
        except Exception:
            pass

    btn = tk.Button(
        header,
        text=T("❔ Ayuda pantalla", "❔ Screen help"),
        command=lambda r=root: open_current_help(r),
        bg=C["amber"],
        fg="#111827",
        activebackground="#fbbf24",
        activeforeground="#111827",
        relief="flat",
        cursor="hand2",
        font=("Segoe UI", 9, "bold"),
        padx=10,
        pady=4,
        bd=0,
    )
    setattr(btn, "_v3415_keep", True)
    try:
        btn.pack(side="right", padx=3, pady=10)
    except Exception:
        btn.place(relx=1.0, x=-10, y=8, anchor="ne")
    self._v3415_context_help_btn = btn


def apply_v34_1_5_true_context_help(MainWindow: Any):
    global _PATCHED
    if _PATCHED or getattr(MainWindow, "_v3415_true_context_help", False):
        return
    _PATCHED = True
    old_build = MainWindow._build_ui
    old_lang = getattr(MainWindow, "_apply_lang", None)

    def build(self):
        old_build(self)
        try:
            add_stable_button(self)
        except Exception:
            pass

    def apply_lang(self):
        if callable(old_lang):
            old_lang(self)
        try:
            add_stable_button(self)
        except Exception:
            pass

    MainWindow._build_ui = build
    if callable(old_lang):
        MainWindow._apply_lang = apply_lang
    MainWindow._v3415_true_context_help = True
