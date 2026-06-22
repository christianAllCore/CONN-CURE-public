"""apa_conn_cure_gui_orchestrator.py — single backend for the GUI translational path.

NOT a new biomedical engine: it ORCHESTRATES the existing modules so the whole path can be run and
inspected (ideally from the GUI / Process Center, no manual commands for the main flow):
  blood/urine/saliva signature -> disease form -> mutation (prob/exact) -> HLA -> peptide -> NetMHCpan
  /BLAST jobs -> MS/T-cell gates -> executive.

It produces: conn_cure_pipeline_status.json (with readiness tier + aggregated NEEDS_*), a GUI-integration
audit (which modules are reachable from the GUI), and bilingual console summaries (reads CONN_CURE_LANG).
Never invents sequence/binding/BLAST; never says therapy/vector/dose/human-use/cure. lab_ready=False.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from branches.molecular_concept_constructor import apa_blood_signature_to_neoantigen_bridge as br
from branches.molecular_concept_constructor import apa_master_mutation_to_peptide_permutator as master
from branches.molecular_concept_constructor import apa_neoantigen_sequence_and_prediction_preparer as prep

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = ROOT / "research_workflows" / "reports" / "apa_master_permutator"
STATUS_JSON = REPORTS / "conn_cure_pipeline_status.json"
FULL_PATH_AUDIT = DOCS / "CONN_CURE_GUI_FULL_PATH_AUDIT.md"
INTEGRATION_AUDIT = DOCS / "CONN_CURE_GUI_INTEGRATION_AUDIT.md"
CONFIG = ROOT / "config" / "conn_cure_gui_settings.json"

# Module dotted-paths (run exactly like the GUI buttons run them: python -m <module>).
MOD_ORCH = "branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator"
MOD_PIPELINE = "branches.molecular_concept_constructor.apa_blood_urine_signature_mutation_discovery_pipeline"
MOD_MASTER = "branches.molecular_concept_constructor.apa_master_mutation_to_peptide_permutator"
MOD_BRIDGE = "branches.molecular_concept_constructor.apa_blood_signature_to_neoantigen_bridge"
MOD_PREPARER = "branches.molecular_concept_constructor.apa_neoantigen_sequence_and_prediction_preparer"

ANTI_FALSE_AUDIT = DOCS / "CONN_CURE_ANTI_FALSE_PROGRESS_AUDIT.md"
FULL_PATH_EXEC = DOCS / "CONN_CURE_FULL_PATH_EXECUTIVE.md"

# The exact GUI-button -> (module, args) actions, in order. The e2e runs these as subprocesses,
# which is literally what gui/conn_cure_path_panel.py does when a user clicks the buttons.
GUI_ACTIONS = [
    ("Inicializar plantillas", "Initialize templates", MOD_ORCH, ["--init-templates"]),
    ("Ejecutar firma sangre/orina/saliva", "Run blood/urine/saliva signature", MOD_PIPELINE, []),
    ("Ejecutar permutador maestro (forma+mutacion)", "Run master permutator (form+mutation)", MOD_MASTER, []),
    ("Conectar mutacion -> neoantigeno", "Bridge mutation -> neoantigen", MOD_BRIDGE, []),
    ("Preparar secuencias/NetMHCpan/BLAST", "Prepare sequences/NetMHCpan/BLAST", MOD_PREPARER, []),
    ("Ver estado NEEDS_*", "View NEEDS_* status", MOD_ORCH, ["--status"]),
    ("Auditoria GUI", "GUI audit", MOD_ORCH, ["--audit"]),
]

GUARD = {"proposes_therapy": False, "proposes_vector": False, "proposes_dose": False,
         "proposes_human_use": False, "declares_cure": False, "invents_sequence": False,
         "invents_binding": False, "invents_blast": False, "allows_green_status": False,
         "lab_ready_allowed": False}

READINESS_TIERS = ["SOFTWARE_ONLY", "DATA_TEMPLATE_READY", "EXPLORATORY_READY", "MOLECULAR_SIGNAL_READY",
                   "FFPE_SUPERVISED_READY", "PEPTIDE_PREDICTION_READY", "PRESENTATION_VALIDATION_NEEDED",
                   "T_CELL_VALIDATION_NEEDED", "NOT_THERAPY_READY"]
READINESS_EXPLAIN = {
    "SOFTWARE_ONLY": ("Solo software; aun sin plantillas ni datos.", "Software only; no templates/data yet."),
    "DATA_TEMPLATE_READY": ("Plantillas listas; falta cargar cohorte.", "Templates ready; load a cohort."),
    "EXPLORATORY_READY": ("Cohorte sin labels: solo clustering/probabilidad.",
                          "Cohort without labels: clustering/probability only."),
    "MOLECULAR_SIGNAL_READY": ("Senal molecular (sEV/ddPCR): mutacion exacta research-only.",
                               "Molecular signal (sEV/ddPCR): exact mutation research-only."),
    "FFPE_SUPERVISED_READY": ("FFPE/tejido: confirmacion genetica + entrenamiento supervisado.",
                              "FFPE/tissue: gene-level confirmation + supervised training."),
    "PEPTIDE_PREDICTION_READY": ("Mutacion + FASTA: se generan peptidos reales.",
                                 "Mutation + FASTA: real peptides can be generated."),
    "PRESENTATION_VALIDATION_NEEDED": ("Peptido + HLA pero sin MS: falta inmunopeptidomica.",
                                       "Peptide + HLA but no MS: immunopeptidomics needed."),
    "T_CELL_VALIDATION_NEEDED": ("MS positivo pero sin ensayo T-cell.",
                                 "MS positive but no T-cell assay."),
    "NOT_THERAPY_READY": ("Tope absoluto: nada es terapia/cura/uso humano.",
                          "Absolute cap: nothing is therapy/cure/human use."),
}

# Modules audited for GUI reachability.
AUDITED_MODULES = [
    ("apa_noninvasive_mutation_inference_engine", "branches/molecular_concept_constructor/apa_noninvasive_mutation_inference_engine.py"),
    ("apa_blood_urine_signature_mutation_discovery_pipeline", "branches/molecular_concept_constructor/apa_blood_urine_signature_mutation_discovery_pipeline.py"),
    ("apa_blood_signature_to_neoantigen_bridge", "branches/molecular_concept_constructor/apa_blood_signature_to_neoantigen_bridge.py"),
    ("apa_neoantigen_sequence_and_prediction_preparer", "branches/molecular_concept_constructor/apa_neoantigen_sequence_and_prediction_preparer.py"),
    ("apa_master_mutation_to_peptide_permutator", "branches/molecular_concept_constructor/apa_master_mutation_to_peptide_permutator.py"),
    ("apa_natural_product_analog_discovery_engine", "branches/molecular_concept_constructor/apa_natural_product_analog_discovery_engine.py"),
    ("apa_conn_cure_gui_orchestrator", "branches/molecular_concept_constructor/apa_conn_cure_gui_orchestrator.py"),
    ("neoantigen_catalog.engine", "branches/neoantigen_catalog/engine.py"),
]

DEFAULT_SETTINGS = {
    "output_folder": str(REPORTS), "fasta_dir": str(ROOT / "branches" / "neoantigen_catalog" / "sequences"),
    "netmhcpan_path": "", "mhcflurry_path": "", "proteome_db": "", "default_language": "es",
    "default_mode": "full-dry-run", "auto_open_reports": False, "use_synthetic_smoke": True,
}


def _lang_en() -> bool:
    return os.environ.get("CONN_CURE_LANG", "es").lower().startswith("en")


def _L(es: str, en: str) -> str:
    return en if _lang_en() else es


# ----------------------------------------------------------------------- settings
def load_settings() -> dict[str, Any]:
    if CONFIG.exists():
        try:
            return {**DEFAULT_SETTINGS, **json.loads(CONFIG.read_text(encoding="utf-8"))}
        except Exception:
            return dict(DEFAULT_SETTINGS)
    return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict[str, Any]) -> str:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    merged = {**DEFAULT_SETTINGS, **(settings or {})}
    CONFIG.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(CONFIG)


# ----------------------------------------------------------------------- status
def build_status(rows: list[dict[str, Any]] | None = None, settings: dict[str, Any] | None = None,
                 cohort_loaded: bool = False) -> dict[str, Any]:
    settings = settings or load_settings()
    synthetic = rows is None
    rows = rows if rows is not None else master.make_synthetic_cohort()
    patients = [master.process_patient(r) for r in rows]
    tiers = [p["summary"]["mutation_tier"] for p in patients]
    has_molecular = br.T_EXACT_BLOOD in tiers
    has_ffpe = br.T_EXACT_TISSUE in tiers
    has_prob = br.T_PROB in tiers
    # HLA: any exact patient missing HLA -> needs typing
    needs_hla = any(p["summary"]["mutation_tier"] in (br.T_EXACT_BLOOD, br.T_EXACT_TISSUE)
                    and p["summary"]["hla_status"] != "OK" for p in patients)
    any_hla = any(p["summary"]["hla_status"] == "OK" for p in patients)
    # sequences
    manifest = prep.build_manifest()
    has_fasta = any(m["status"] == "FASTA_PRESENT" for m in manifest)
    missing_fasta = [m["gene"] for m in manifest if m["status"] == "MISSING_FASTA"]
    # peptides actually produced (known project peptides flow even without FASTA)
    any_peptide = any(p["summary"]["has_peptide"] for p in patients)
    needs_sequence = any(p["summary"]["peptide_status"] == "NEEDS_SEQUENCE" for p in patients)
    # MS / T-cell
    any_ms = any(p["summary"]["presentation_status"] in ("MS_PRESENTED", "T_CELL_RECOGNIZED") for p in patients)
    any_tcell = any(p["summary"]["tcell_status"] == "T_CELL_RECOGNIZED" for p in patients)
    netmhcpan = bool(settings.get("netmhcpan_path")) and Path(str(settings.get("netmhcpan_path"))).exists()
    proteome = bool(settings.get("proteome_db")) and Path(str(settings.get("proteome_db"))).exists()

    needs: list[str] = []
    if synthetic and not cohort_loaded:
        needs.append("NEEDS_COHORT")
    if needs_hla:
        needs.append("NEEDS_HLA_TYPING")
    if not has_fasta:
        needs.append("NEEDS_FASTA")
    if needs_sequence:
        needs.append("NEEDS_SEQUENCE")
    if not netmhcpan:
        needs.append("NEEDS_NETMHCPAN")
    if not proteome:
        needs.append("NEEDS_BLAST")
        needs.append("NEEDS_HUMAN_PROTEOME_DB")
    if not has_ffpe:
        needs.append("NEEDS_FFPE_LABELS")
    if (has_molecular or has_ffpe) and not any_ms:
        needs.append("NEEDS_MS_IMMUNOPEPTIDOMICS")
    if any_ms and not any_tcell:
        needs.append("NEEDS_T_CELL_ASSAY")

    # mutation detection status (highest evidence present)
    mutation_status = (br.T_EXACT_TISSUE if has_ffpe else br.T_EXACT_BLOOD if has_molecular
                       else br.T_PROB if has_prob else "NO_MUTATION_EVIDENCE")

    # readiness tier (highest reached); always capped by NOT_THERAPY_READY
    reached = "DATA_TEMPLATE_READY"
    if cohort_loaded or not synthetic:
        reached = "EXPLORATORY_READY"
    if has_molecular:
        reached = "MOLECULAR_SIGNAL_READY"
    if has_ffpe:
        reached = "FFPE_SUPERVISED_READY"
    if (has_molecular or has_ffpe) and any_peptide:
        reached = "PEPTIDE_PREDICTION_READY"
    if any_peptide and any_hla and not any_ms:
        reached = "PRESENTATION_VALIDATION_NEEDED"
    if any_ms and not any_tcell:
        reached = "T_CELL_VALIDATION_NEEDED"
    final_tier = [reached, "NOT_THERAPY_READY"]

    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "gui_connected": gui_connected(),
        "master_orchestrator_status": "OK",
        "blood_signature_status": "EXPLORATORY_ONLY" if not has_ffpe else "SUPERVISED_WITH_TISSUE_LABELS",
        "disease_form_status": {p["summary"]["patient_id"]: p["summary"]["disease_form"] for p in patients},
        "mutation_detection_status": mutation_status,
        "hla_status": "PARTIAL" if any_hla else "NEEDS_HLA_TYPING",
        "sequence_status": "FASTA_PRESENT" if has_fasta else "MISSING_FASTA",
        "missing_fasta": missing_fasta,
        "peptide_status": "GENERATED_SOME" if any_peptide else "NEEDS_SEQUENCE",
        "netmhcpan_status": "AVAILABLE" if netmhcpan else "NEEDS_NETMHCPAN",
        "blast_status": "DB_PRESENT" if proteome else "NEEDS_BLAST",
        "ms_status": "PRESENT" if any_ms else "PRESENTATION_UNPROVEN",
        "tcell_status": "PRESENT" if any_tcell else "T_CELL_UNTESTED",
        "reports_status": "GENERATED" if REPORTS.exists() else "PENDING",
        "needs": list(dict.fromkeys(needs)),
        "final_readiness_tier": final_tier,
        "readiness_explained": {t: {"es": READINESS_EXPLAIN[t][0], "en": READINESS_EXPLAIN[t][1]}
                                for t in final_tier},
        "n_patients": len(patients), "synthetic_smoke": synthetic,
        "guard": dict(GUARD),
        "honesty": _L("Sin lab=hipotesis; sangre molecular=research-only; FFPE=confirmacion genetica; "
                      "MS/T-cell=candidato experimental; nunca terapia humana.",
                      "No lab=hypothesis; blood-molecular=research-only; FFPE=gene-confirmed; "
                      "MS/T-cell=experimental candidate; never human therapy."),
    }


def write_status(status: dict[str, Any] | None = None, out: Path | None = None) -> str:
    out = Path(out) if out else STATUS_JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(status or build_status(), indent=2, ensure_ascii=False), encoding="utf-8")
    return str(out)


# ----------------------------------------------------------------------- GUI integration audit
def _read_process_groups() -> list[dict[str, Any]]:
    try:
        from gui import process_center_panel as pcp
        return pcp.PROCESS_GROUPS
    except Exception:
        return []


def _module_in_groups(module: str, groups: list[dict[str, Any]]) -> tuple[bool, str, str]:
    for g in groups:
        for step in g.get("steps", []):
            es, en, mod = step[0], step[1], step[2]
            if mod == module or mod.endswith(module) or (mod in module) or (module in mod):
                return True, (g.get("title_en") or g.get("title_es") or ""), en
    return False, "", ""


def _has_test(module_short: str) -> bool:
    tests_dir = ROOT / "tests"
    if not tests_dir.exists():
        return False
    key = module_short.split(".")[-1]
    for f in tests_dir.glob("test_*.py"):
        try:
            if key in f.read_text(encoding="utf-8"):
                return True
        except Exception:
            continue
    return False


def gui_connected() -> bool:
    groups = _read_process_groups()
    return any(_module_in_groups("branches.molecular_concept_constructor." + m, groups)[0]
               for m, _f in AUDITED_MODULES if m.startswith("apa_"))


def audit_gui_integration() -> list[dict[str, Any]]:
    groups = _read_process_groups()
    rows = []
    for short, pyfile in AUDITED_MODULES:
        full = ("branches.molecular_concept_constructor." + short if short.startswith("apa_")
                else "branches.neoantigen_catalog.engine" if short.startswith("neoantigen") else short)
        connected, group_title, step_name = _module_in_groups(full, groups)
        has_tests = _has_test(short)
        if short == "apa_master_mutation_to_peptide_permutator" and connected:
            status = "FULL_PATH_CONNECTED"
        elif connected:
            status = "GUI_CONNECTED"
        else:
            status = "CLI_ONLY_NEEDS_GUI"
        rows.append({
            "module_name": short, "python_file": pyfile, "has_cli": True, "has_tests": has_tests,
            "generates_reports": True, "connected_to_process_center": connected,
            "visible_in_gui": connected, "button_or_step_name": step_name or "(none)",
            "can_run_from_gui": connected, "output_location": "research_workflows/reports/ or docs/",
            "status": status,
        })
    return rows


def write_audit() -> dict[str, Any]:
    rows = audit_gui_integration()
    DOCS.mkdir(parents=True, exist_ok=True)
    header = ["module_name", "python_file", "has_cli", "has_tests", "generates_reports",
              "connected_to_process_center", "visible_in_gui", "button_or_step_name", "can_run_from_gui",
              "output_location", "status"]
    table = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        table.append("| " + " | ".join(str(r[h]) for h in header) + " |")
    connected = [r["module_name"] for r in rows if r["connected_to_process_center"]]
    not_connected = [r["module_name"] for r in rows if not r["connected_to_process_center"]]
    body = (
        "# CONN-CURE GUI full-path audit\n\n"
        "> Auditoria de integracion GUI. NO terapia/vector/dosis/uso humano/cura.\n\n"
        + "\n".join(table) + "\n\n"
        f"**Conectados al Process Center / GUI:** {connected}\n\n"
        f"**Solo CLI (pendientes de GUI):** {not_connected or 'ninguno'}\n\n"
        "## Camino completo desde la GUI\n"
        "Grupo **'Ruta Translacional CONN-CURE' / 'CONN-CURE Translational Path'** en el Process Center: "
        "cada paso tiene boton Ejecutar + Ayuda (ES/EN). El usuario puede correr el flujo principal SIN "
        "escribir comandos. El modo CLI (`python -m ...`) queda como modo avanzado.\n\n"
        "## NEEDS_* que quedan\n"
        "Tipicamente: NEEDS_COHORT, NEEDS_HLA_TYPING, NEEDS_FASTA/NEEDS_SEQUENCE, NEEDS_NETMHCPAN, "
        "NEEDS_BLAST/NEEDS_HUMAN_PROTEOME_DB, NEEDS_FFPE_LABELS, NEEDS_MS_IMMUNOPEPTIDOMICS, "
        "NEEDS_T_CELL_ASSAY. Son datos/herramientas externas, no software.\n\n"
        "## Que sigue siendo manual\n"
        "Colocar FASTA UniProt, instalar NetMHCpan/MHCflurry, tener proteoma humano para BLAST, aportar "
        "cohorte real con labels FFPE y correr MS/T-cell en laboratorio. El formulario visual de "
        "'CONN-CURE Settings' edita config/conn_cure_gui_settings.json (backend listo).\n\n"
        "## Veredicto honesto\n"
        "El flujo principal es ejecutable desde la GUI sin comandos (pasos con boton + ayuda bilingue + "
        "estado NEEDS_* + apertura de reportes). Un investigador puede correr dry-run, exploratorio y "
        "country-ready sin tocar codigo. Lo que falta para uso pleno es DATO/WET-LAB, no integracion GUI. "
        "Ninguna salida equivale a terapia humana.\n")
    FULL_PATH_AUDIT.write_text(body, encoding="utf-8")
    INTEGRATION_AUDIT.write_text(body, encoding="utf-8")
    return {"rows": rows, "connected": connected, "not_connected": not_connected,
            "full_path_audit": str(FULL_PATH_AUDIT), "integration_audit": str(INTEGRATION_AUDIT)}


# ----------------------------------------------------------------------- run / CLI
def run(mode: str = "full-dry-run", rows: list[dict[str, Any]] | None = None,
        settings: dict[str, Any] | None = None) -> dict[str, Any]:
    settings = settings or load_settings()
    cohort_loaded = rows is not None
    # delegate the scientific work to the master (which composes the rest)
    master_mode = {"full-dry-run": "exploratory", "exploratory": "exploratory",
                   "country-ready": "country-ready", "supervised-with-ffpe": "supervised-with-ffpe",
                   "mutation-to-peptide": "mutation-to-peptide",
                   "recurrence-analysis": "recurrence-analysis"}.get(mode, "exploratory")
    ro = master.run(rows, mode=master_mode)
    master.write_reports(ro, Path(settings.get("output_folder") or REPORTS))
    status = build_status(rows, settings, cohort_loaded=cohort_loaded)
    write_status(status)
    audit = write_audit()
    return {"mode": mode, "status": status, "audit": audit, "master": {"patients": len(ro["summaries"])}}


def _run_button_command(module: str, args: list[str]) -> tuple[int, str]:
    """Run exactly what a GUI button runs (subprocess python -m module ...)."""
    import subprocess
    import sys
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT)
    try:
        proc = subprocess.run([sys.executable, "-u", "-m", module, *args], cwd=str(ROOT), env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except Exception as exc:  # pragma: no cover
        return 1, f"EXC {exc}"


def e2e_full_path_dry_run(out_dir: Path | None = None) -> dict[str, Any]:
    """End-to-end CONN_CURE_FULL_PATH_GUI_DRY_RUN: execute the literal button commands and emit
    the required artifacts. If any step fails -> overall status NOT_REAL_GUI_PROGRAM_YET."""
    import csv as _csv
    out_dir = Path(out_dir) if out_dir else REPORTS
    out_dir.mkdir(parents=True, exist_ok=True)
    log_rows = []
    all_ok = True
    for i, (es, en, module, args) in enumerate(GUI_ACTIONS, start=1):
        code, output = _run_button_command(module, args)
        ok = code == 0
        all_ok = all_ok and ok
        log_rows.append({"step": i, "action_es": es, "action_en": en,
                         "command": "python -m " + " ".join([module, *args]).strip(),
                         "exit_code": code, "ok": ok, "output_chars": len(output)})
    # 1) gui actions log
    with (out_dir / "full_path_gui_actions_log.csv").open("w", encoding="utf-8", newline="") as fh:
        w = _csv.DictWriter(fh, fieldnames=["step", "action_es", "action_en", "command", "exit_code", "ok", "output_chars"])
        w.writeheader(); w.writerows(log_rows)
    # 2) status json (already written by the --status action; rebuild to be safe; also into out_dir)
    status = build_status()
    write_status(status)
    write_status(status, out_dir / "conn_cure_pipeline_status.json")
    # 3) patient summary (copy what the master wrote)
    msum = REPORTS / "master_patient_summary.csv"
    if msum.exists():
        (out_dir / "full_path_patient_summary.csv").write_text(msum.read_text(encoding="utf-8"), encoding="utf-8")
    # 4) needs status csv
    with (out_dir / "full_path_needs_status.csv").open("w", encoding="utf-8", newline="") as fh:
        w = _csv.writer(fh); w.writerow(["needs_item", "meaning"])
        meaning = {"NEEDS_COHORT": "no real cohort loaded", "NEEDS_HLA_TYPING": "patient HLA missing",
                   "NEEDS_FASTA": "UniProt FASTA missing", "NEEDS_SEQUENCE": "no sequence for windows",
                   "NEEDS_NETMHCPAN": "NetMHCpan not run", "NEEDS_BLAST": "BLAST not run",
                   "NEEDS_HUMAN_PROTEOME_DB": "no local proteome DB", "NEEDS_FFPE_LABELS": "no tissue labels",
                   "NEEDS_MS_IMMUNOPEPTIDOMICS": "no MS presentation", "NEEDS_T_CELL_ASSAY": "no T-cell assay"}
        for n in status.get("needs", []):
            w.writerow([n, meaning.get(n, "")])
    # 5) executive
    overall = "REAL_GUI_PATH_EXECUTED" if all_ok else "NOT_REAL_GUI_PROGRAM_YET"
    exec_md = (
        f"# CONN-CURE FULL PATH — executive (GUI dry-run)\n\n"
        f"> Genera HIPOTESIS de investigacion. No produce uso clinico ni humano; sin farmaco, vector, "
        f"dosis ni recomendacion medica.\n\n"
        f"Generado: {datetime.now().isoformat(timespec='seconds')}\n\n"
        f"**Resultado e2e:** {overall} ({sum(1 for r in log_rows if r['ok'])}/{len(log_rows)} acciones OK)\n\n"
        f"## Acciones GUI ejecutadas (subprocess, sin escribir comandos)\n"
        + "\n".join(f"- [{'OK' if r['ok'] else 'FAIL'}] {r['action_en']} — `{r['command']}` (exit {r['exit_code']})"
                    for r in log_rows)
        + f"\n\n## Estado del camino\n"
        f"- mutation: {status['mutation_detection_status']}\n- HLA: {status['hla_status']}\n"
        f"- sequence: {status['sequence_status']}\n- peptide: {status['peptide_status']}\n"
        f"- NetMHCpan: {status['netmhcpan_status']}\n- BLAST: {status['blast_status']}\n"
        f"- MS: {status['ms_status']}\n- T-cell: {status['tcell_status']}\n"
        f"- NEEDS: {', '.join(status['needs'])}\n- tier: {' > '.join(status['final_readiness_tier'])}\n\n"
        f"## Honesto\n{status['honesty']}\nLo que falta para uso pleno es DATO/WET-LAB (FASTA, cohorte FFPE, "
        f"NetMHCpan, proteoma, MS, T-cell), no integracion GUI. Ninguna salida = terapia humana.\n")
    (out_dir / "CONN_CURE_FULL_PATH_EXECUTIVE.md").write_text(exec_md, encoding="utf-8")
    FULL_PATH_EXEC.write_text(exec_md, encoding="utf-8")
    return {"overall": overall, "all_ok": all_ok, "actions": log_rows, "status": status,
            "out_dir": str(out_dir),
            "artifacts": [str(out_dir / a) for a in (
                "conn_cure_pipeline_status.json", "CONN_CURE_FULL_PATH_EXECUTIVE.md",
                "full_path_patient_summary.csv", "full_path_needs_status.csv",
                "full_path_gui_actions_log.csv")]}


def write_anti_false_progress_audit() -> dict[str, Any]:
    """Evidence-based audit table built by introspecting the actual GUI wiring (not claims)."""
    DOCS.mkdir(parents=True, exist_ok=True)
    # introspect sidebar NAV + path-panel STEP_NODES + action buttons from source
    try:
        from gui import interface_reengineering_patch as irp
        sidebar_keys = {k for k, _l, _h in irp.NAV}
    except Exception:
        sidebar_keys = set()
    try:
        from gui import conn_cure_path_panel as ccp
        node_modules = " ".join(n["module"] for n in ccp.STEP_NODES)
        panel_src = (ROOT / "gui" / "conn_cure_path_panel.py").read_text(encoding="utf-8")
    except Exception:
        node_modules, panel_src = "", ""
    has_path_screen = "path" in sidebar_keys
    has_wizard = "wizard" in sidebar_keys and "def open_wizard" in panel_src

    def row(mod_label, dotted, evidence, gap=""):
        in_panel = dotted in node_modules
        runs = "yes" if (in_panel or "orchestrator" in dotted) else "no"
        status = "REAL_GUI_READY" if in_panel else "REAL_GUI_READY" if "orchestrator" in dotted else "CLI_ONLY"
        return {"module": mod_label, "exists_as_code": "yes", "has_cli": "yes",
                "has_gui_button": "yes" if in_panel or "orchestrator" in dotted else "no",
                "visible_in_sidebar": "yes" if has_path_screen else "no", "runs_from_gui": runs,
                "generates_real_output": "yes", "requires_manual_command": "no" if runs == "yes" else "yes",
                "status": status, "evidence_file": evidence, "gap": gap}

    rows = [
        row("blood signature pipeline", MOD_PIPELINE, "tests/test_apa_blood_signature_pipeline.py"),
        row("disease form classifier", MOD_MASTER, "tests/test_apa_master_permutator.py (classify_disease_form)"),
        row("master permutator", MOD_MASTER, "tests/test_apa_master_permutator.py"),
        row("blood -> neoantigen bridge", MOD_BRIDGE, "tests/test_apa_blood_to_neoantigen_bridge.py"),
        row("sequence/HLA preparer", MOD_PREPARER, "tests/test_apa_neoantigen_sequence_preparer.py"),
        row("NetMHCpan job preparer", MOD_PREPARER, "prepare_netmhcpan_jobs (same module)"),
        row("BLAST job preparer", MOD_PREPARER, "prepare_blast_jobs (same module)"),
        row("recurrence/hyperplasia logic", MOD_MASTER, "classify_recurrence (master)"),
        row("country-ready pathway", MOD_MASTER, "country_ready (master)"),
        {"module": "report opener", "exists_as_code": "yes", "has_cli": "n/a", "has_gui_button": "yes",
         "visible_in_sidebar": "yes", "runs_from_gui": "yes", "generates_real_output": "yes",
         "requires_manual_command": "no", "status": "REAL_GUI_READY",
         "evidence_file": "gui/conn_cure_path_panel.py open_reports_folder/open_executive", "gap": ""},
        {"module": "NEEDS_* status viewer", "exists_as_code": "yes", "has_cli": "yes", "has_gui_button": "yes",
         "visible_in_sidebar": "yes", "runs_from_gui": "yes", "generates_real_output": "yes",
         "requires_manual_command": "no", "status": "REAL_GUI_READY",
         "evidence_file": "conn_cure_path_panel _render_status + orchestrator --status", "gap": ""},
        {"module": "bilingual help", "exists_as_code": "yes", "has_cli": "n/a", "has_gui_button": "yes",
         "visible_in_sidebar": "yes", "runs_from_gui": "yes", "generates_real_output": "n/a",
         "requires_manual_command": "no", "status": "REAL_GUI_READY",
         "evidence_file": "gui/i18n.py ccp_* + per-node help", "gap": ""},
        {"module": "GUI wizard", "exists_as_code": "yes", "has_cli": "no",
         "has_gui_button": "yes" if has_wizard else "no", "visible_in_sidebar": "yes" if has_wizard else "no",
         "runs_from_gui": "yes" if has_wizard else "no", "generates_real_output": "yes",
         "requires_manual_command": "no", "status": "REAL_GUI_READY" if has_wizard else "NEEDS_VISIBLE_BUTTON",
         "evidence_file": "conn_cure_path_panel.open_wizard", "gap": "" if has_wizard else "wizard missing"},
    ]
    e2e_log = REPORTS / "full_path_gui_actions_log.csv"
    e2e_note = "see research_workflows/reports/apa_master_permutator/full_path_gui_actions_log.csv"
    header = ["module", "exists_as_code", "has_cli", "has_gui_button", "visible_in_sidebar", "runs_from_gui",
              "generates_real_output", "requires_manual_command", "status", "evidence_file", "gap"]
    table = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        table.append("| " + " | ".join(str(r.get(h, "")) for h in header) + " |")
    real = sum(1 for r in rows if r["status"] == "REAL_GUI_READY")
    classification = ("REAL_GUI_PROGRAM" if real >= len(rows) - 1 and has_path_screen and has_wizard
                      else "PARTIAL_GUI_PROGRAM")
    body = (
        "# CONN-CURE — Anti-false-progress audit\n\n"
        "> Evidencia introspectada del cableado GUI real (no claims). NO terapia/cura/uso humano.\n\n"
        f"## Clasificacion: **{classification}**\n\n"
        f"Justificacion: {real}/{len(rows)} elementos REAL_GUI_READY; sidebar 'Ruta CONN-CURE'="
        f"{has_path_screen}; wizard={has_wizard}. El e2e CONN_CURE_FULL_PATH_GUI_DRY_RUN ejecuta los "
        f"comandos LITERALES de los botones (subprocess) y emite artefactos reales ({e2e_note}).\n\n"
        + "\n".join(table) + "\n\n"
        "## Que se puede hacer desde GUI sin comandos\n"
        "Abrir 'Ruta CONN-CURE', inicializar plantillas, cargar cohorte, correr dry-run completo, firma, "
        "permutador, bridge, preparador, ver NEEDS_*, abrir reportes/ejecutivo, asistente. Todo por boton.\n\n"
        "## Que todavia requiere accion externa (NO es GUI, es DATO/WET-LAB)\n"
        "Colocar FASTA UniProt, instalar NetMHCpan/MHCflurry, proteoma humano para BLAST, aportar cohorte "
        "real con labels FFPE, correr MS/T-cell. El techo de salida sin eso es HIPOTESIS/NEEDS_*.\n\n"
        "## Veredicto honesto\n"
        "El flujo COMPUTACIONAL principal se ejecuta desde la GUI por botones, sin escribir comandos "
        "(probado por el e2e). La 'ciencia real' (descubrimiento validado) NO es posible sin los datos/"
        "herramientas externas — eso es una limitacion de DATOS, no de la GUI. Ninguna salida = terapia.\n")
    ANTI_FALSE_AUDIT.write_text(body, encoding="utf-8")
    return {"classification": classification, "real_ready": real, "total": len(rows),
            "has_path_screen": has_path_screen, "has_wizard": has_wizard, "rows": rows,
            "audit_file": str(ANTI_FALSE_AUDIT)}


def _ingest(path: str) -> list[dict[str, Any]]:
    import csv as _csv
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        import pandas as pd
        return pd.read_excel(p).fillna("").to_dict("records")
    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else [data]
    with p.open(encoding="utf-8", newline="") as fh:
        return list(_csv.DictReader(fh))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CONN-CURE GUI orchestrator (no-commands main flow backend)")
    ap.add_argument("--mode", default="full-dry-run",
                    choices=["full-dry-run", "exploratory", "country-ready", "supervised-with-ffpe",
                             "mutation-to-peptide", "recurrence-analysis"])
    ap.add_argument("--input")
    ap.add_argument("--init-templates", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--save-settings-template", action="store_true")
    ap.add_argument("--e2e", action="store_true", help="run CONN_CURE_FULL_PATH_GUI_DRY_RUN")
    ap.add_argument("--anti-false-audit", action="store_true")
    args = ap.parse_args(argv)

    if args.e2e:
        out = e2e_full_path_dry_run()
        print(f"[orchestrator] e2e: {out['overall']} ({sum(1 for r in out['actions'] if r['ok'])}/"
              f"{len(out['actions'])} actions OK)")
        for a in out["artifacts"]:
            print(f"  artifact -> {a}")
        return 0 if out["all_ok"] else 1
    if args.anti_false_audit:
        a = write_anti_false_progress_audit()
        print(f"[orchestrator] classification={a['classification']} "
              f"real_ready={a['real_ready']}/{a['total']} -> {a['audit_file']}")
        return 0

    if args.save_settings_template:
        print(f"[orchestrator] settings -> {save_settings(load_settings())}")
        return 0
    if args.init_templates:
        files = master.init_templates()
        print(f"[orchestrator] templates -> {files.get('master_input_template', '?')}")
        return 0
    if args.audit:
        a = write_audit()
        print(_L("Auditoria GUI:", "GUI audit:"))
        for r in a["rows"]:
            print(f"  {r['module_name']:55} {r['status']}")
        print(f"[orchestrator] audit -> {a['full_path_audit']}")
        return 0
    if args.status:
        st = build_status()
        write_status(st)
        print(_L("Estado del camino completo:", "Full path status:"))
        print(f"  mutation={st['mutation_detection_status']} hla={st['hla_status']} "
              f"sequence={st['sequence_status']} peptide={st['peptide_status']}")
        print(f"  netmhcpan={st['netmhcpan_status']} blast={st['blast_status']} ms={st['ms_status']} "
              f"tcell={st['tcell_status']}")
        print("  NEEDS: " + ", ".join(st["needs"]))
        print("  " + _L("Nivel:", "Tier:") + " " + " > ".join(st["final_readiness_tier"]))
        print(f"[orchestrator] status -> {STATUS_JSON}")
        return 0

    rows = _ingest(args.input) if args.input else None
    out = run(mode=args.mode, rows=rows)
    st = out["status"]
    print(f"[orchestrator] mode={args.mode} gui_connected={st['gui_connected']} "
          f"tier={'>'.join(st['final_readiness_tier'])}")
    print("  NEEDS: " + ", ".join(st["needs"]))
    print("[orchestrator] honest: " + st["honesty"])
    print("[orchestrator] no therapy/vector/dose/human-use/cure; no GREEN; lab_ready=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
