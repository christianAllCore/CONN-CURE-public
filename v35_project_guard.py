# -*- coding: utf-8 -*-
"""V35 Project Consistency Guard.

Writes:
- docs/V35_PROJECT_AUDIT_REPORT.md
- docs/V35_PROJECT_AUDIT_REPORT.json

It audits integration and UX/safety-language consistency only.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
JSON_OUT = DOCS / "V35_PROJECT_AUDIT_REPORT.json"
MD_OUT = DOCS / "V35_PROJECT_AUDIT_REPORT.md"
CHECKS: list[dict] = []


def add(status: str, code: str, title: str, detail: str, recommendation: str = "") -> None:
    CHECKS.append({
        "status": status,
        "code": code,
        "title": title,
        "detail": detail,
        "recommendation": recommendation,
    })


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def check_gui_help() -> None:
    text = read(ROOT / "CONN_CURE_GUI.py")
    if "apply_v34_3_explicit_navigation_help_registry" in text:
        add("PASS", "GUI_HELP_V343", "Ayuda explícita activa", "CONN_CURE_GUI.py contiene V34.3.")
    else:
        add("FAIL", "GUI_HELP_V343_MISSING", "Ayuda explícita no activada", "No se encontró V34.3.", "Ejecuta APLICAR_V35_PROJECT_STABILIZATION.py.")

    legacy_active = []
    for marker in [
        "apply_v34_contextual_help_patch",
        "apply_v34_deep_help_system",
        "apply_v34_1_1_per_screen_help_buttons",
        "apply_v34_1_2_authoritative_screen_help",
        "apply_v34_1_3_single_help_button_cleanup",
        "apply_v34_1_4_stable_help_no_jitter",
        "apply_v34_1_5_true_context_help",
        "apply_v34_1_6_header_based_context_help",
        "apply_v34_2_explicit_context_help",
    ]:
        for line in text.splitlines():
            if marker in line and not line.lstrip().startswith("#"):
                legacy_active.append(marker)
    if legacy_active:
        add("FAIL", "GUI_LEGACY_HELP_ACTIVE", "Ayudas viejas activas", ", ".join(sorted(set(legacy_active))), "Desactivar bloques viejos.")
    else:
        add("PASS", "GUI_LEGACY_HELP_DISABLED", "Ayudas viejas desactivadas", "No hay activaciones antiguas sin comentar.")

    if "apply_v35_candidate_factory_panel_patch" in text:
        add("PASS", "GUI_CANDIDATE_CANONICAL", "Candidate Factory GUI canónica", "Parche V35 activo.")
    else:
        add("WARN", "GUI_CANDIDATE_CANONICAL_MISSING", "Candidate Factory GUI puede seguir duplicada", "No se encontró V35 GUI patch.")


def check_status_vocab() -> None:
    branch_schema = read(ROOT / "branches" / "candidate_factory" / "candidate_schema.py")
    if '"LAB-TEST-CANDIDATE"' in branch_schema and "ALLOWED_FINAL_STATUS" in branch_schema:
        add("FAIL", "LAB_TEST_ALLOWED", "Estado LAB-TEST-CANDIDATE permitido", "Puede sonar a wet-lab listo.", "Demotar a EXPERT-REVIEW-READY.")
    else:
        add("PASS", "LAB_TEST_NOT_ALLOWED", "LAB-TEST-CANDIDATE no permitido", "Vocabulario más conservador.")

    top_schema = read(ROOT / "candidate_factory" / "schema.py")
    if "FORBIDDEN_AUTOMATIC_STATUS" in top_schema and "LAB_READY" in top_schema:
        add("PASS", "TOP_FACTORY_FORBIDDEN", "Top-level bloquea lab-ready", "FORBIDDEN_AUTOMATIC_STATUS presente.")
    else:
        add("WARN", "TOP_FACTORY_FORBIDDEN_WEAK", "No se confirmó bloqueo top-level", "Revisar candidate_factory/schema.py.")


def check_portability() -> None:
    status_builder = read(ROOT / "dynamic_map" / "status_builder.py")
    if "CONN_CURE_RISK_RESULTS" in status_builder:
        add("PASS", "STATUS_BUILDER_PORTABLE", "status_builder portable", "Admite rutas locales/env.")
    elif 'Path("C:/DATA_LEAD_EC/IP_REGISTROS")' in status_builder:
        add("FAIL", "STATUS_BUILDER_ABSOLUTE", "status_builder depende de C:/", "Riesgo de fallo fuera de tu PC.", "Aplicar parche portable.")
    else:
        add("WARN", "STATUS_BUILDER_UNKNOWN", "No se reconoció lookup de composite", "Revisar _augment_peptide_hla.")

    peptide = read(ROOT / "candidate_factory" / "peptide_hla_factory.py")
    if "CONN_CURE_RISK_RESULTS" in peptide:
        add("PASS", "PEPTIDE_FACTORY_PORTABLE", "peptide_hla_factory portable", "Admite CONN_CURE_RISK_RESULTS.")
    elif "C:/DATA_LEAD_EC" in peptide:
        add("WARN", "PEPTIDE_FACTORY_ABSOLUTE", "peptide_hla_factory tiene C:/", "Tiene fallback relativo, pero conviene env var.")
    else:
        add("PASS", "PEPTIDE_FACTORY_NO_ABS", "peptide_hla_factory sin C:/", "OK.")


def check_outputs() -> None:
    outputs = [
        ("dynamic_status", ROOT / "dynamic_map" / "dynamic_status.json"),
        ("legacy_candidate_json", ROOT / "candidate_factory" / "results" / "candidate_portfolio.json"),
        ("canonical_candidate_summary", ROOT / "branches" / "candidate_factory" / "reports" / "candidate_factory_summary.json"),
        ("canonical_candidate_csv", ROOT / "branches" / "candidate_factory" / "reports" / "candidate_factory_portfolio.csv"),
    ]
    for code, path in outputs:
        if path.exists():
            add("PASS", f"OUTPUT_{code.upper()}", f"Existe {code}", str(path.relative_to(ROOT)))
        else:
            add("WARN", f"OUTPUT_{code.upper()}_MISSING", f"Falta {code}", str(path.relative_to(ROOT)), "Ejecuta Centro de Procesos o Candidate Factory.")


def check_compile() -> None:
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "compileall", "-q", "gui", "candidate_factory", "branches", "dynamic_map", "scripts"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if proc.returncode == 0:
            add("PASS", "COMPILEALL", "Compilación Python OK", "compileall no reportó errores.")
        else:
            add("FAIL", "COMPILEALL_FAILED", "Errores de compilación", (proc.stdout + "\n" + proc.stderr)[-4000:], "Corregir sintaxis.")
    except Exception as exc:
        add("WARN", "COMPILEALL_NOT_RUN", "No se pudo ejecutar compileall", str(exc))


def write_report() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "v35_project_audit",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "project_root": str(ROOT),
        "counts": {
            "pass": sum(1 for c in CHECKS if c["status"] == "PASS"),
            "warn": sum(1 for c in CHECKS if c["status"] == "WARN"),
            "fail": sum(1 for c in CHECKS if c["status"] == "FAIL"),
        },
        "checks": CHECKS,
    }
    JSON_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# V35 Project Audit Report",
        "",
        f"Generado: {payload['generated_at']}",
        "",
        "## Resumen",
        "",
        f"- PASS: {payload['counts']['pass']}",
        f"- WARN: {payload['counts']['warn']}",
        f"- FAIL: {payload['counts']['fail']}",
        "",
        "## Hallazgos",
        "",
    ]
    for c in CHECKS:
        lines.extend([f"### {c['status']} — {c['code']}", "", f"**{c['title']}**", "", c["detail"], ""])
        if c.get("recommendation"):
            lines.extend(["Recomendación:", "", c["recommendation"], ""])
    MD_OUT.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    check_gui_help()
    check_status_vocab()
    check_portability()
    check_outputs()
    check_compile()
    write_report()
    fails = sum(1 for c in CHECKS if c["status"] == "FAIL")
    print(f"V35 audit written: {MD_OUT}")
    print(f"PASS={sum(1 for c in CHECKS if c['status']=='PASS')} WARN={sum(1 for c in CHECKS if c['status']=='WARN')} FAIL={fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
