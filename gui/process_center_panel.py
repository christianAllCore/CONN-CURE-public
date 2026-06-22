"""Process Center panel for CONN-CURE.

Single GUI place for executable local processes, organized by scientific flow.
Presentation/orchestration only: it does not change gates, scoring, thresholds,
or lab-ready logic.

Bilingue (ES/EN): toda la chrome usa i18n; los grupos llevan *_es/*_en y el panel
elige por idioma. apply_lang() re-renderiza al cambiar idioma.
"""
from __future__ import annotations

import queue
import subprocess
import sys
import threading
import webbrowser
import os
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import ttk, messagebox

import gui.i18n as i18n

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESS_GROUPS = [
    {
        "title_es": "0. Preparar evidencia local",
        "title_en": "0. Prepare local evidence",
        "why_es": "Actualiza fuentes que alimentan safety, localización y ventana APA vs ZG/ZF.",
        "why_en": "Updates sources that feed safety, localization and the APA vs ZG/ZF window.",
        "steps": [
            ("GTEx seguridad tejido sano", "GTEx healthy-tissue safety", "branches.theranostics.fetch_gtex"),
            ("UniProt localización subcelular", "UniProt subcellular localization", "branches.theranostics.fetch_uniprot"),
            ("GSE64957 APA vs ZG/ZF", "GSE64957 APA vs ZG/ZF", "branches.theranostics.geo_apa"),
            ("HPA / surfaceome cross-check", "HPA / surfaceome cross-check", "branches.theranostics.fetch_hpa"),
        ],
    },
    {
        "title_es": "1. Evaluar rutas científicas",
        "title_en": "1. Evaluate scientific routes",
        "why_es": "Recalcula rutas existentes sin relajar filtros ni promover candidatos.",
        "why_en": "Recomputes existing routes without relaxing filters or promoting candidates.",
        "steps": [
            ("Estratificacion accesible por esteroides", "Accessible steroid stratification", "branches.diagnostic_stratification"),
            ("Catalogo de neoantigenos", "Neoantigen catalog", "branches.neoantigen_catalog"),
            ("Cartera teranóstica", "Theranostic portfolio", "branches.theranostics.report"),
            ("Firma inmunopeptidómica APA", "APA immunopeptidome signature", "branches.immunopeptidomics_atlas.report"),
            ("Dossier reposicionamiento + selectividad", "Repurposing + selectivity dossier", "branches.molecular_concept_constructor.drug_repurposing_selectivity_engine"),
            ("Readiness herramientas/screening", "Tooling/screening readiness", "branches.molecular_concept_constructor.tooling_and_screening_readiness"),
            ("Triaje de espacio quimico (RDKit)", "Chemical-space triage (RDKit)", "branches.molecular_concept_constructor.chemical_space_explorer"),
            ("Vecindario de scaffolds (RDKit)", "Scaffold neighborhood (RDKit)", "branches.molecular_concept_constructor.scaffold_neighborhood"),
            ("Busqueda de universo molecular", "Molecular universe search", "branches.molecular_concept_constructor.molecular_universe_search"),
            ("Matriz repurposing genericos (ChEMBL/RDKit)", "Generic repurposing matrix (ChEMBL/RDKit)", "branches.molecular_concept_constructor.brute_force_repurposing_matrix"),
            ("Minero real ChEMBL (--online: paginado)", "Real ChEMBL miner (--online: paginated)", "branches.molecular_concept_constructor.real_chembl_repurposing_miner"),
            ("APA Drug Hunter v2 (base curada A-E)", "APA Drug Hunter v2 (curated A-E base)", "branches.molecular_concept_constructor.apa_drug_hunter_v2"),
            ("APA Discovery Pipeline (gates de organo, A-F)", "APA Discovery Pipeline (organ gates, A-F)", "branches.molecular_concept_constructor.apa_drug_discovery_pipeline"),
            ("APA Holy-Grail Target Engine (A-G)", "APA Holy-Grail Target Engine (A-G)", "branches.molecular_concept_constructor.apa_holy_grail_target_engine"),
            ("APA Double-Key LATAM (estrategia + 1-pager)", "APA Double-Key LATAM (strategy + 1-pager)", "branches.molecular_concept_constructor.apa_double_key_latam_engine"),
            ("APA Surfaceome AND-gate (combinaciones)", "APA Surfaceome AND-gate (combinations)", "branches.molecular_concept_constructor.apa_surfaceome_and_gate_discovery_engine"),
            ("APA Mutacion no-invasiva (sangre/orina)", "APA non-invasive mutation (blood/urine)", "branches.molecular_concept_constructor.apa_noninvasive_mutation_inference_engine"),
            ("APA Analogos naturales (preclinico, no consumo)", "APA natural-product analogs (preclinical, no use)", "branches.molecular_concept_constructor.apa_natural_product_analog_discovery_engine"),
            ("APA Firma sangre/orina -> mutacion (pipeline)", "APA blood/urine signature -> mutation (pipeline)", "branches.molecular_concept_constructor.apa_blood_urine_signature_mutation_discovery_pipeline"),
            ("APA Puente sangre -> neoantigeno", "APA blood signature -> neoantigen bridge", "branches.molecular_concept_constructor.apa_blood_signature_to_neoantigen_bridge"),
            ("APA Preparador secuencias/HLA/BLAST", "APA neoantigen sequence & prediction preparer", "branches.molecular_concept_constructor.apa_neoantigen_sequence_and_prediction_preparer"),
            ("APA Permutador maestro mutacion->peptido", "APA master mutation->peptide permutator", "branches.molecular_concept_constructor.apa_master_mutation_to_peptide_permutator"),
        ],
    },
    {
        "title_es": "2. Fabricar candidatos",
        "title_en": "2. Build candidates",
        "why_es": "Normaliza hipótesis desde seed, teranóstica, GSE64957, HPA, GTEx/UniProt y CSVs externos.",
        "why_en": "Normalizes hypotheses from seed, theranostics, GSE64957, HPA, GTEx/UniProt and external CSVs.",
        "steps": [
            ("Candidate Factory ampliada", "Extended Candidate Factory", "branches.candidate_factory.report"),
            ("Busqueda agresiva de hipotesis", "Aggressive hypothesis search", "branches.aggressive_hypothesis_search"),
            ("Constructor conceptual molecular", "Molecular concept constructor", "branches.molecular_concept_constructor"),
        ],
    },
    {
        "title_es": "★ Ruta Translacional CONN-CURE (camino completo, sin comandos)",
        "title_en": "★ CONN-CURE Translational Path (full path, no commands)",
        "why_es": ("Camino guiado: datos -> firma -> forma de enfermedad -> mutacion -> HLA -> peptido -> "
                   "gates de validacion. Cada paso muestra estado y NEEDS_*. NO es terapia ni cura."),
        "why_en": ("Guided path: data -> signature -> disease form -> mutation -> HLA -> peptide -> "
                   "validation gates. Each step shows status and NEEDS_*. NOT therapy or cure."),
        "steps": [
            {"es": "1. Inicializar plantillas", "en": "1. Initialize templates",
             "module": "branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator",
             "args": ["--init-templates"],
             "help_es": "Crea plantillas de cohorte (niveles 1-4) y diccionario de datos. Output: research_workflows/reports/. No necesita datos. NO terapia.",
             "help_en": "Creates cohort templates (levels 1-4) and data dictionary. Output: research_workflows/reports/. Needs no data. NOT therapy."},
            {"es": "2. Ejecutar dry-run completo (maestro)", "en": "2. Run full dry-run (master)",
             "module": "branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator",
             "args": ["--mode", "full-dry-run"],
             "help_es": "Corre el camino completo con cohorte sintetica y genera status + auditoria. Sin FFPE/senal molecular solo da hipotesis. NEEDS_* indica que falta.",
             "help_en": "Runs the full path on a synthetic cohort and writes status + audit. Without FFPE/molecular it only yields hypotheses. NEEDS_* shows what is missing."},
            {"es": "3. Firma sangre-orina-saliva", "en": "3. Blood-urine-saliva signature",
             "module": "branches.molecular_concept_constructor.apa_blood_urine_signature_mutation_discovery_pipeline",
             "help_es": "Genera features y busca firmas. Sin labels FFPE: EXPLORATORY_ONLY. Esteroides=probabilidad, no mutacion exacta.",
             "help_en": "Generates features and searches signatures. Without FFPE labels: EXPLORATORY_ONLY. Steroids=probability, not exact mutation."},
            {"es": "4. Ejecutar permutador maestro (forma+mutacion+neoantigeno)", "en": "4. Run master permutator (form+mutation+neoantigen)",
             "module": "branches.molecular_concept_constructor.apa_master_mutation_to_peptide_permutator",
             "help_es": "Integra forma de enfermedad, mutacion (prob/exacta), HLA, peptidos y gates. Recurrencia NO se asume 'mismo adenoma'. No produce terapia.",
             "help_en": "Integrates disease form, mutation (prob/exact), HLA, peptides and gates. Recurrence is NOT assumed to be the same adenoma. Produces no therapy."},
            {"es": "5. Conectar mutacion con neoantigeno", "en": "5. Bridge mutation to neoantigen",
             "module": "branches.molecular_concept_constructor.apa_blood_signature_to_neoantigen_bridge",
             "help_es": "Traduce mutacion a panel: probabilidad->panel genico; sangre->personalizado research-only; FFPE->confirmado. Predicho != presentado.",
             "help_en": "Maps mutation to a panel: probability->gene panel; blood->research-only personalized; FFPE->confirmed. Predicted != presented."},
            {"es": "6. Preparar secuencias UniProt / NetMHCpan / BLAST", "en": "6. Prepare UniProt sequences / NetMHCpan / BLAST",
             "module": "branches.molecular_concept_constructor.apa_neoantigen_sequence_and_prediction_preparer",
             "help_es": "Sin FASTA: MISSING_FASTA/NEEDS_SEQUENCE. Binding=NEEDS_NETMHCPAN (nunca inventado). BLAST=NEEDS_BLAST. Coloca FASTA en sequences/ (ver README).",
             "help_en": "No FASTA: MISSING_FASTA/NEEDS_SEQUENCE. Binding=NEEDS_NETMHCPAN (never fabricated). BLAST=NEEDS_BLAST. Place FASTA in sequences/ (see README)."},
            {"es": "7. Mutacion no invasiva (sangre/orina)", "en": "7. Non-invasive mutation (blood/urine)",
             "module": "branches.molecular_concept_constructor.apa_noninvasive_mutation_inference_engine",
             "help_es": "Evalua que se puede inferir/detectar sin adrenal. Esteroides=probabilidad; sEV/ddPCR+=research-only; germline!=somatica.",
             "help_en": "Evaluates what can be inferred/detected without the adrenal. Steroids=probability; sEV/ddPCR+=research-only; germline!=somatic."},
            {"es": "8. Analogos naturales (secundario, no consumo)", "en": "8. Natural-product analogs (secondary, no use)",
             "module": "branches.molecular_concept_constructor.apa_natural_product_analog_discovery_engine",
             "help_es": "Hipotesis preclinica in vitro. 'Natural'!=seguro; 'baja presion'!=baja aldosterona. NO consumir, sin dosis.",
             "help_en": "Preclinical in-vitro hypothesis. 'Natural'!=safe; 'lowers BP'!=lowers aldosterone. Do NOT consume, no dose."},
            {"es": "9. Ver estado completo NEEDS_*", "en": "9. View complete NEEDS_* status",
             "module": "branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator", "args": ["--status"],
             "help_es": "Muestra el estado del camino (mutacion/HLA/secuencia/peptido/MS/T-cell), los NEEDS_* y el nivel de preparacion. Escribe conn_cure_pipeline_status.json.",
             "help_en": "Shows path status (mutation/HLA/sequence/peptide/MS/T-cell), the NEEDS_*, and the readiness tier. Writes conn_cure_pipeline_status.json."},
            {"es": "10. Auditoria de integracion GUI", "en": "10. GUI integration audit",
             "module": "branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator", "args": ["--audit"],
             "help_es": "Lista que modulos estan conectados a la GUI y cuales no. Escribe docs/CONN_CURE_GUI_FULL_PATH_AUDIT.md.",
             "help_en": "Lists which modules are GUI-connected and which are not. Writes docs/CONN_CURE_GUI_FULL_PATH_AUDIT.md."},
        ],
    },
    {
        "title_es": "3. Actualizar mapa y trazabilidad",
        "title_en": "3. Update map and traceability",
        "why_es": "Refresca dynamic_status.json y deja la interfaz sincronizada.",
        "why_en": "Refreshes dynamic_status.json and keeps the interface in sync.",
        "steps": [
            ("Actualizar mapa dinámico", "Update dynamic map", "dynamic_map.status_builder"),
        ],
    },
]

REPORTS = [
    ("Accessible Stratification HTML", PROJECT_ROOT / "branches" / "diagnostic_stratification" / "reports" / "diagnostic_stratification.html"),
    ("Neoantigen Catalog HTML", PROJECT_ROOT / "branches" / "neoantigen_catalog" / "reports" / "neoantigen_catalog.html"),
    ("Candidate Factory HTML", PROJECT_ROOT / "branches" / "candidate_factory" / "reports" / "candidate_factory_report.html"),
    ("Candidate Factory CSV", PROJECT_ROOT / "branches" / "candidate_factory" / "reports" / "candidate_factory_portfolio.csv"),
    ("Aggressive Hypothesis Search", PROJECT_ROOT / "branches" / "aggressive_hypothesis_search" / "reports" / "aggressive_hypothesis_search.html"),
    ("Molecular Concept Constructor", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "molecular_concept_constructor.html"),
    ("Drug Repurposing Selectivity", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "drug_repurposing_selectivity_catalog.html"),
    ("Tooling Screening Readiness", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "tooling_and_screening_readiness.html"),
    ("Chemical Space Explorer", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "chemical_space_explorer.html"),
    ("Scaffold Neighborhood", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "scaffold_neighborhood.html"),
    ("Molecular Universe Search", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "molecular_universe_search_report.html"),
    ("Brute-force Repurposing Matrix", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "brute_force_repurposing_matrix.html"),
    ("Real ChEMBL Repurposing Miner", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "real_chembl_repurposing_miner.html"),
    ("APA Drug Hunter v2", PROJECT_ROOT / "branches" / "molecular_concept_constructor" / "reports" / "apa_drug_hunter_v2.html"),
    ("APA Discovery Pipeline", PROJECT_ROOT / "research_workflows" / "reports" / "apa_drug_discovery" / "apa_drug_discovery_report.html"),
    ("APA Holy-Grail Targets", PROJECT_ROOT / "research_workflows" / "reports" / "apa_holy_grail" / "APA_HOLY_GRAIL_REPORT.html"),
    ("APA Double-Key LATAM 1-pager", PROJECT_ROOT / "docs" / "APA_DOUBLE_KEY_LATAM_ONEPAGER.md"),
    ("APA Surfaceome AND-gate executive", PROJECT_ROOT / "docs" / "APA_SURFACEOME_AND_GATE_EXECUTIVE.md"),
    ("APA Non-invasive Mutation executive", PROJECT_ROOT / "docs" / "APA_NONINVASIVE_MUTATION_EXECUTIVE.md"),
    ("APA Natural-product executive", PROJECT_ROOT / "docs" / "APA_NATURAL_PRODUCT_EXECUTIVE.md"),
    ("APA Blood-signature executive", PROJECT_ROOT / "docs" / "APA_BLOOD_SIGNATURE_MUTATION_DISCOVERY_EXECUTIVE.md"),
    ("APA Blood->Neoantigen bridge executive", PROJECT_ROOT / "docs" / "APA_BLOOD_TO_NEOANTIGEN_BRIDGE_EXECUTIVE.md"),
    ("APA Sequence/Prediction preparer executive", PROJECT_ROOT / "docs" / "APA_SEQUENCE_AND_PREDICTION_PREPARER_EXECUTIVE.md"),
    ("APA Master mutation->peptide executive", PROJECT_ROOT / "docs" / "APA_MASTER_MUTATION_TO_PEPTIDE_EXECUTIVE.md"),
    ("CONN-CURE GUI full-path audit", PROJECT_ROOT / "docs" / "CONN_CURE_GUI_FULL_PATH_AUDIT.md"),
    ("CONN-CURE GUI integration audit", PROJECT_ROOT / "docs" / "CONN_CURE_GUI_INTEGRATION_AUDIT.md"),
    ("CONN-CURE pipeline status JSON", PROJECT_ROOT / "research_workflows" / "reports" / "apa_master_permutator" / "conn_cure_pipeline_status.json"),
    ("Theranostic HTML", PROJECT_ROOT / "branches" / "theranostics" / "reports" / "theranostic_report.html"),
    ("Brief no confidencial", PROJECT_ROOT / "docs" / "brief_no_confidencial" / "BRIEF_NO_CONFIDENCIAL_CONSERVADOR.html"),
]


def _eng() -> bool:
    try:
        return i18n.is_english()
    except Exception:
        return False


class ProcessCenterPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#07101d")
        self._queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self._running = False
        self._buttons: list[tk.Button] = []
        self._i18n_buttons: list[tuple[tk.Button, str]] = []
        self._build()
        self.after(120, self._drain_queue)

    def _build(self) -> None:
        header = tk.Frame(self, bg="#0b1628")
        header.pack(fill="x")
        self._title_lbl = tk.Label(
            header, text=i18n.t("pc_title"), bg="#0b1628", fg="#e0f2fe",
            font=("Segoe UI", 18, "bold"))
        self._title_lbl.pack(anchor="w", padx=18, pady=(14, 2))
        self._help_btn = tk.Button(
            header, text=i18n.t("pc_help_btn"), command=self.show_help,
            bg="#1e293b", fg="#e0f2fe", relief="flat", cursor="hand2",
            font=("Segoe UI", 9, "bold"))
        self._help_btn.place(relx=1.0, x=-16, y=16, anchor="ne")
        self._subtitle_lbl = tk.Label(
            header, text=i18n.t("pc_subtitle"), bg="#0b1628", fg="#9fb0ca",
            font=("Segoe UI", 10), wraplength=1000, justify="left")
        self._subtitle_lbl.pack(anchor="w", padx=18, pady=(0, 12))

        bar = tk.Frame(self, bg="#07101d")
        bar.pack(fill="x", padx=14, pady=10)
        self._btn_all = self._make_button(bar, i18n.t("pc_btn_all"), self.run_all, "#16a34a")
        self._btn_all.pack(side="left", padx=4)
        self._i18n_buttons.append((self._btn_all, "pc_btn_all"))
        self._btn_status = self._make_button(bar, i18n.t("pc_btn_status"),
                                             lambda: self.run_modules(["dynamic_map.status_builder"]), "#0284c7")
        self._btn_status.pack(side="left", padx=4)
        self._i18n_buttons.append((self._btn_status, "pc_btn_status"))
        self._btn_reports = self._make_button(bar, i18n.t("pc_btn_reports"), self._open_reports_menu, "#f59e0b")
        self._btn_reports.pack(side="left", padx=4)
        self._i18n_buttons.append((self._btn_reports, "pc_btn_reports"))
        self._btn_clear = self._make_button(bar, i18n.t("pc_btn_clear"), lambda: self._set_console(""), "#475569")
        self._btn_clear.pack(side="left", padx=4)
        self._i18n_buttons.append((self._btn_clear, "pc_btn_clear"))

        route_bar = tk.Frame(self, bg="#07101d")
        route_bar.pack(fill="x", padx=14, pady=(0, 10))
        self._route_label = tk.Label(
            route_bar, text=i18n.t("pc_route_label"), bg="#07101d",
            fg="#cbd5e1", font=("Segoe UI", 9, "bold"))
        self._route_label.pack(side="left", padx=(4, 8))
        self._route_var = tk.StringVar()
        self._route_combo = ttk.Combobox(
            route_bar, textvariable=self._route_var, state="readonly", width=46)
        self._route_combo.pack(side="left", padx=4)
        self._route_choices: dict[str, str] = {}
        self._btn_route = self._make_button(
            route_bar, i18n.t("pc_btn_run_route"), self.run_selected_route, "#7c3aed")
        self._btn_route.pack(side="left", padx=4)
        self._i18n_buttons.append((self._btn_route, "pc_btn_run_route"))
        self._refresh_route_picker()

        body = tk.Frame(self, bg="#07101d")
        body.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self._left = tk.Frame(body, bg="#07101d")
        self._left.pack(side="left", fill="both", expand=False, padx=(0, 10))
        right = tk.Frame(body, bg="#07101d")
        right.pack(side="left", fill="both", expand=True)

        self._render_cards()

        self._console_title_lbl = tk.Label(right, text=i18n.t("pc_console_title"),
                                            bg="#07101d", fg="#e0f2fe",
                                            font=("Segoe UI", 12, "bold"))
        self._console_title_lbl.pack(anchor="w")
        self.console = tk.Text(right, bg="#020617", fg="#dbeafe", insertbackground="#dbeafe",
                               relief="flat", wrap="word", height=22)
        self.console.pack(fill="both", expand=True, pady=(6, 0))
        self._write(i18n.t("pc_console_ready"))

    def _render_cards(self) -> None:
        for w in self._left.winfo_children():
            w.destroy()
        # Quitar de la lista de botones los que pertenecian a tarjetas viejas.
        persistent = tuple(
            b for b in (
                getattr(self, "_btn_all", None),
                getattr(self, "_btn_status", None),
                getattr(self, "_btn_reports", None),
                getattr(self, "_btn_clear", None),
                getattr(self, "_btn_route", None),
            ) if b is not None
        )
        self._buttons = [b for b in self._buttons if b in persistent]
        for group in PROCESS_GROUPS:
            self._group_card(self._left, group)

    def _make_button(self, parent, text: str, command, color: str) -> tk.Button:
        btn = tk.Button(
            parent, text=text, command=command, bg=color, fg="white",
            activebackground=color, activeforeground="white", relief="flat",
            cursor="hand2", padx=10, pady=5, font=("Segoe UI", 9, "bold"))
        self._buttons.append(btn)
        return btn

    @staticmethod
    def _norm_step(step: Any) -> tuple[str, str, str, list[str], str, str]:
        """Accept legacy 3-tuple (es,en,module) or dict {es,en,module,args,help_es,help_en}."""
        if isinstance(step, dict):
            return (step.get("es", ""), step.get("en", ""), step.get("module", ""),
                    [str(a) for a in step.get("args", [])], step.get("help_es", ""), step.get("help_en", ""))
        es, en, module = step[0], step[1], step[2]
        args = [str(a) for a in step[3]] if len(step) > 3 and step[3] else []
        he = step[4] if len(step) > 4 else ""
        hn = step[5] if len(step) > 5 else ""
        return es, en, module, args, he, hn

    def _group_card(self, parent, group: dict[str, Any]) -> None:
        eng = _eng()
        title = group["title_en"] if eng else group["title_es"]
        why = group["why_en"] if eng else group["why_es"]
        card = tk.Frame(parent, bg="#0f172a", highlightbackground="#1e3a5f", highlightthickness=1)
        card.pack(fill="x", pady=6)
        tk.Label(card, text=title, bg="#0f172a", fg="#7dd3fc", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        tk.Label(card, text=why, bg="#0f172a", fg="#cbd5e1", font=("Segoe UI", 9), wraplength=430, justify="left").pack(anchor="w", padx=12, pady=(0, 8))
        for step in group["steps"]:
            label_es, label_en, module, args, help_es, help_en = self._norm_step(step)
            label = label_en if eng else label_es
            row = tk.Frame(card, bg="#0f172a")
            row.pack(fill="x", padx=12, pady=3)
            tk.Label(row, text=label, bg="#0f172a", fg="#e5eefb", font=("Segoe UI", 9), anchor="w", width=34).pack(side="left")
            self._make_button(row, i18n.t("pc_btn_run"),
                              lambda m=module, a=args: self.run_module_args(m, a), "#2563eb").pack(side="right")
            if help_es or help_en:
                self._make_button(row, i18n.t("pc_btn_help_step"),
                                  lambda he=help_es, hn=help_en: self._show_step_help(he, hn),
                                  "#0891b2").pack(side="right", padx=(0, 4))
        tk.Frame(card, height=6, bg="#0f172a").pack()

    def run_module_args(self, module: str, args: list[str]) -> None:
        self.run_steps([{"kind": "module", "target": module, "args": list(args or [])}])

    def _show_step_help(self, help_es: str, help_en: str) -> None:
        text = (help_en if _eng() else help_es) or help_es or help_en
        messagebox.showinfo(i18n.t("pc_help_title"), text)

    def _set_busy(self, busy: bool) -> None:
        self._running = busy
        state = "disabled" if busy else "normal"
        for btn in self._buttons:
            try:
                btn.config(state=state)
            except Exception:
                pass

    def _set_console(self, text: str) -> None:
        self.console.delete("1.0", "end")
        if text:
            self.console.insert("end", text)

    def _write(self, text: str) -> None:
        self.console.insert("end", text)
        self.console.see("end")

    def _drain_queue(self) -> None:
        try:
            while True:
                kind, text = self._queue.get_nowait()
                if kind == "done":
                    self._write(text)
                    self._set_busy(False)
                else:
                    self._write(text)
        except queue.Empty:
            pass
        self.after(120, self._drain_queue)

    def _route_catalog(self) -> list[tuple[str, str]]:
        try:
            from gui import discovery_map_panel as dmp
            ids = set(dmp.ROUTE_EXEC_STEPS) | set(dmp.ROUTE_EXEC_ALIASES)
            def sort_key(rid: str) -> tuple[int, str]:
                title = dmp.get_guidance(rid).get("titulo", rid)
                return (dmp.ROUTE_STAGE.get(rid, 99), str(title).lower())
            return [(rid, str(dmp.get_guidance(rid).get("titulo", rid)))
                    for rid in sorted(ids, key=sort_key)]
        except Exception:
            return []

    def _refresh_route_picker(self) -> None:
        routes = self._route_catalog()
        self._route_choices = {f"{title}  [{rid}]": rid for rid, title in routes}
        values = list(self._route_choices)
        self._route_combo.configure(values=values)
        current = self._route_var.get()
        if values and current not in self._route_choices:
            self._route_var.set(values[0])

    def run_selected_route(self) -> None:
        rid = self._route_choices.get(self._route_var.get(), "")
        if rid:
            self.run_route(rid)

    def run_route(self, route_id: str) -> None:
        try:
            from gui import discovery_map_panel as dmp
            steps = list(dmp.ROUTE_EXEC_STEPS.get(route_id, []))
            alias = dmp.ROUTE_EXEC_ALIASES.get(route_id)
            if not steps and alias:
                steps = list(dmp.ROUTE_EXEC_STEPS.get(alias, []))
            if not steps:
                self._write(i18n.t("pc_route_none") + "\n")
                return
            title = dmp.get_guidance(route_id).get("titulo", route_id)
            self._write(f"\n--- {title} [{route_id}] ---\n")
            self.run_steps(steps)
        except Exception as exc:
            self._write(f"ERROR {route_id}: {exc}\n")

    def run_all(self) -> None:
        steps: list[dict[str, Any]] = []
        for group in PROCESS_GROUPS:
            for step in group["steps"]:
                _es, _en, module, args, _he, _hn = self._norm_step(step)
                steps.append({"kind": "module", "target": module, "args": args})
        self.run_steps(steps)

    def run_modules(self, modules: list[str]) -> None:
        self.run_steps([{"kind": "module", "target": module} for module in modules])

    def run_steps(self, steps: list[dict[str, Any]]) -> None:
        if self._running:
            return
        self._set_busy(True)
        thread = threading.Thread(target=self._worker, args=(steps,), daemon=True)
        thread.start()

    def _command_for_step(self, step: dict[str, Any]) -> tuple[list[str], str, str] | None:
        kind = step.get("kind", "module")
        if kind == "module":
            target = str(step.get("target", ""))
            args = [str(a) for a in step.get("args", [])]
            cmd = [sys.executable, "-u", "-m", target, *args]
            shown = "python -m " + " ".join([target, *args]).strip()
            return cmd, str(PROJECT_ROOT), shown
        target_path = (PROJECT_ROOT / str(step.get("target", ""))).resolve()
        cwd = (PROJECT_ROOT / str(step.get("cwd", "."))).resolve()
        if not target_path.exists():
            self._queue.put(("out", i18n.t("pc_script_missing").format(path=target_path)))
            return None
        args = [str(a) for a in step.get("args", [])]
        cmd = [sys.executable, "-u", str(target_path), *args]
        shown = "python " + " ".join([str(target_path), *args]).strip()
        return cmd, str(cwd), shown

    def _worker(self, steps: list[dict[str, Any]]) -> None:
        for step in steps:
            command = self._command_for_step(step)
            if command is None:
                continue
            cmd, cwd, shown = command
            self._queue.put(("out", i18n.t("pc_running").format(m=shown)))
            try:
                env = dict(os.environ)
                env["PYTHONIOENCODING"] = "utf-8"
                env["PYTHONPATH"] = str(PROJECT_ROOT)
                env["CONN_CURE_LANG"] = "en" if _eng() else "es"
                kwargs: dict[str, Any] = dict(
                    cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace", env=env)
                flag = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                if flag:
                    kwargs["creationflags"] = flag
                proc = subprocess.Popen(
                    cmd, **kwargs)
                assert proc.stdout is not None
                for line in proc.stdout:
                    self._queue.put(("out", line))
                code = proc.wait()
                self._queue.put(("out", i18n.t("pc_exit").format(code=code)))
                if code != 0:
                    self._queue.put(("out", i18n.t("pc_stopped")))
                    break
            except Exception as exc:
                self._queue.put(("out", f"ERROR {shown}: {exc}\n"))
                break
        self._queue.put(("done", i18n.t("pc_done")))

    def _open_reports_menu(self) -> None:
        existing = [(name, path) for name, path in REPORTS if path.exists()]
        if not existing:
            messagebox.showinfo(i18n.t("pc_reports_msg_title"), i18n.t("pc_reports_none"))
            return
        win = tk.Toplevel(self)
        win.title(i18n.t("pc_reports_window"))
        win.geometry("520x260")
        win.configure(bg="#07101d")
        tk.Label(win, text=i18n.t("pc_reports_available"), bg="#07101d", fg="#e0f2fe",
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=12)
        for name, path in existing:
            tk.Button(
                win, text=name, command=lambda p=path: webbrowser.open(p.resolve().as_uri()),
                bg="#0f172a", fg="#dbeafe", activebackground="#1e293b",
                activeforeground="#ffffff", relief="flat", cursor="hand2",
                padx=10, pady=7, anchor="w").pack(fill="x", padx=14, pady=4)

    def show_help(self) -> None:
        top = tk.Toplevel(self)
        top.title(i18n.t("pc_help_title"))
        top.configure(bg="#0b1220")
        top.geometry("680x440")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                    font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=vsb.set)
        t.insert("end", i18n.t("pc_help_en") if _eng() else i18n.t("pc_help_es"))
        t.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    def apply_lang(self) -> None:
        self._title_lbl.configure(text=i18n.t("pc_title"))
        self._subtitle_lbl.configure(text=i18n.t("pc_subtitle"))
        self._help_btn.configure(text=i18n.t("pc_help_btn"))
        self._console_title_lbl.configure(text=i18n.t("pc_console_title"))
        self._route_label.configure(text=i18n.t("pc_route_label"))
        for btn, key in self._i18n_buttons:
            try:
                btn.configure(text=i18n.t(key))
            except Exception:
                pass
        current_route = self._route_choices.get(self._route_var.get(), "")
        self._refresh_route_picker()
        if current_route:
            for label, rid in self._route_choices.items():
                if rid == current_route:
                    self._route_var.set(label)
                    break
        self._render_cards()
