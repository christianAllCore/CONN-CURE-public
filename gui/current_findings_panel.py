"""Current findings panel for CONN-CURE.

Reads existing JSON artifacts and renders the difference between software
progress and biological evidence. This is a read-only GUI/reporting layer; it
does not change gates, scores, engines or lab_ready.
"""
from __future__ import annotations

import html
import json
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import messagebox

import gui.i18n as i18n


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FACTORY_REPORTS = PROJECT_ROOT / "research_workflows" / "reports" / "apa_discovery_factory"
MASTER_REPORTS = PROJECT_ROOT / "research_workflows" / "reports" / "apa_master_permutator"
CURRENT_REPORTS = PROJECT_ROOT / "research_workflows" / "reports" / "current_findings"

FRONTIER_MANIFEST = FACTORY_REPORTS / "frontier_discovery_manifest.json"
BLOOD_MANIFEST = FACTORY_REPORTS / "blood_signature_compute_manifest.json"
PATH_STATUS_JSON = MASTER_REPORTS / "conn_cure_pipeline_status.json"
DYNAMIC_STATUS_JSON = PROJECT_ROOT / "dynamic_map" / "dynamic_status.json"

SNAPSHOT_JSON = CURRENT_REPORTS / "current_findings_snapshot.json"
SNAPSHOT_HTML = CURRENT_REPORTS / "current_findings_snapshot.html"

TRUTH_LEVELS = [
    "LEVEL_0_SYNTHETIC_SMOKE",
    "LEVEL_1_COMPUTED_WITH_ASSUMED_HLA",
    "LEVEL_2_COMPUTED_WITH_REAL_HLA",
    "LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION",
    "LEVEL_4_MS_PRESENTATION_CONFIRMED",
    "LEVEL_5_TCELL_RECOGNITION_CONFIRMED",
]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:
        return None


def _sum_truth_counts(*dicts: dict[str, Any]) -> dict[str, int]:
    counts = {level: 0 for level in TRUTH_LEVELS}
    for data in dicts:
        for level in TRUTH_LEVELS:
            try:
                counts[level] += int(data.get(level, 0) or 0)
            except Exception:
                pass
    return counts


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        clean = str(value or "").strip()
        if clean and clean not in seen:
            seen.add(clean)
            out.append(clean)
    return out


def _top_signatures(blood: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    rows = []
    for row in blood.get("top10_signatures", [])[:limit]:
        rows.append({
            "candidate_id": row.get("candidate_id", ""),
            "signature": row.get("signature", ""),
            "target": row.get("target", ""),
            "score": row.get("model_score", ""),
            "status": "synthetic_smoke_only",
        })
    return rows


def _top_frontier(frontier: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    rows = []
    for row in frontier.get("top10", [])[:limit]:
        rows.append({
            "candidate_id": row.get("candidate_id", ""),
            "description": row.get("description", ""),
            "score": row.get("frontier_score", ""),
            "truth_level": row.get("truth_level", ""),
        })
    return rows


def _dynamic_summary(dynamic_status: dict[str, Any]) -> dict[str, Any]:
    summary = dynamic_status.get("global_hypothesis_summary") or {}
    return {
        "best_hypothesis": summary.get("best_hypothesis", ""),
        "reserve_hypothesis": summary.get("reserve_hypothesis", ""),
        "lab_ready": int(summary.get("lab_ready") or 0),
        "note": summary.get("note", ""),
        "last_update": dynamic_status.get("last_update", ""),
        "overall_readiness_index": dynamic_status.get("overall_readiness_index", ""),
    }


def build_current_findings_snapshot(project_root: Path = PROJECT_ROOT) -> dict[str, Any]:
    """Build an honest, machine-readable snapshot from current project artifacts."""
    factory_reports = project_root / "research_workflows" / "reports" / "apa_discovery_factory"
    master_reports = project_root / "research_workflows" / "reports" / "apa_master_permutator"
    frontier = _read_json(factory_reports / "frontier_discovery_manifest.json")
    blood = _read_json(factory_reports / "blood_signature_compute_manifest.json")
    path_status = _read_json(master_reports / "conn_cure_pipeline_status.json")
    dynamic_status = _read_json(project_root / "dynamic_map" / "dynamic_status.json")

    truth_counts = _sum_truth_counts(
        frontier.get("truth_ladder_distribution") or {},
        blood.get("truth_ladder_leaderboard") or {},
        blood.get("truth_ladder_bridge") or {},
    )
    frontier_total = int(frontier.get("n_candidates_total_all_campaigns") or 0)
    frontier_level0 = int((frontier.get("truth_ladder_distribution") or {}).get("LEVEL_0_SYNTHETIC_SMOKE") or 0)
    blood_level0 = int((blood.get("truth_ladder_leaderboard") or {}).get("LEVEL_0_SYNTHETIC_SMOKE") or 0)
    bridge_level0 = int((blood.get("truth_ladder_bridge") or {}).get("LEVEL_0_SYNTHETIC_SMOKE") or 0)

    needs = _unique([str(x) for x in path_status.get("needs", [])])
    if path_status.get("synthetic_smoke"):
        needs.append("SYNTHETIC_SMOKE_PATH")
    if frontier.get("input_mode") == "synthetic_smoke":
        needs.append("FRONTIER_SYNTHETIC_SMOKE")
    if blood.get("synthetic_smoke"):
        needs.append("BLOOD_SIGNATURE_SYNTHETIC_SMOKE")
    if (path_status.get("hla_status") or "").upper() in {"PARTIAL", "MISSING", "NEEDS_HLA"}:
        needs.append("HLA_NOT_COMPLETE")
    if path_status.get("sequence_status") == "MISSING_FASTA":
        needs.append("FASTA_MISSING")

    dynamic_dt = _parse_dt(dynamic_status.get("last_update"))
    frontier_dt = _parse_dt(frontier.get("generated_at"))
    dynamic_stale = bool(dynamic_dt and frontier_dt and dynamic_dt < frontier_dt)

    safe_candidates = 0
    lab_ready = False
    if dynamic_status.get("laboratory_ready_portfolio"):
        for route in dynamic_status.get("laboratory_ready_portfolio", {}).values():
            try:
                safe_candidates += int(route.get("primary") or 0)
            except Exception:
                pass

    level_rows = [
        {
            "level": "Nivel 0",
            "name_es": "sintetico / smoke",
            "name_en": "synthetic / smoke",
            "count": truth_counts["LEVEL_0_SYNTHETIC_SMOKE"],
            "meaning_es": "El motor corre, pero no es evidencia biologica.",
            "meaning_en": "The engine runs, but this is not biological evidence.",
        },
        {
            "level": "Nivel 1",
            "name_es": "literatura / supuesto computacional",
            "name_en": "literature / assumed computation",
            "count": truth_counts["LEVEL_1_COMPUTED_WITH_ASSUMED_HLA"],
            "meaning_es": "Aun no hay cohorte real enlazada para este camino.",
            "meaning_en": "No linked real cohort exists for this path yet.",
        },
        {
            "level": "Nivel 2",
            "name_es": "cohorte real",
            "name_en": "real cohort",
            "count": truth_counts["LEVEL_2_COMPUTED_WITH_REAL_HLA"],
            "meaning_es": "Requiere datos reales y HLA real para empezar a subir.",
            "meaning_en": "Needs real data and real HLA to start climbing.",
        },
        {
            "level": "Nivel 3",
            "name_es": "HLA + mutacion real",
            "name_en": "real HLA + real mutation",
            "count": truth_counts["LEVEL_3_COMPUTED_WITH_REAL_HLA_AND_REAL_MUTATION"],
            "meaning_es": "Requiere HLA real y mutacion confirmada por tejido.",
            "meaning_en": "Requires real HLA and tissue-confirmed mutation.",
        },
        {
            "level": "Nivel 4",
            "name_es": "MS / T-cell",
            "name_en": "MS / T-cell",
            "count": (
                truth_counts["LEVEL_4_MS_PRESENTATION_CONFIRMED"]
                + truth_counts["LEVEL_5_TCELL_RECOGNITION_CONFIRMED"]
            ),
            "meaning_es": "Requiere presentacion por MS y/o reconocimiento T-cell.",
            "meaning_en": "Requires MS presentation and/or T-cell recognition.",
        },
    ]

    verdict = "NO_BIOLOGICAL_FINDING_YET"
    if any(row["count"] for row in level_rows[2:]):
        verdict = "DATA_GATED_SIGNAL_PRESENT"

    current_campaign = str(frontier.get("campaign_chosen") or "?")
    current_campaign_name = str(frontier.get("campaign_name") or "unknown")

    snapshot = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "verdict": verdict,
        "software_progress": {
            "frontier_cycle": frontier.get("cycle"),
            "frontier_campaign": frontier.get("campaign_chosen"),
            "frontier_campaign_name": frontier.get("campaign_name"),
            "frontier_total_candidates": frontier_total,
            "frontier_rejected_total": frontier.get("n_rejected_total_all_campaigns", 0),
            "frontier_level0": frontier_level0,
            "blood_level0": blood_level0,
            "bridge_level0": bridge_level0,
            "dynamic_status_stale": dynamic_stale,
            "dynamic_status_last_update": dynamic_status.get("last_update", ""),
            "frontier_generated_at": frontier.get("generated_at", ""),
        },
        "scientific_status": {
            "safe_candidates": safe_candidates,
            "lab_ready": lab_ready,
            "blood_signature_reliable": False,
            "blood_signature_input_mode": blood.get("input_mode", "missing"),
            "path_synthetic_smoke": bool(path_status.get("synthetic_smoke", False)),
            "frontier_input_mode": frontier.get("input_mode", "missing"),
            "dynamic_summary": _dynamic_summary(dynamic_status),
        },
        "truth_ladder": level_rows,
        "raw_truth_counts": truth_counts,
        "blockers": _unique(needs),
        "current_findings": [
            {
                "area": "frontier_loop",
                "status": "SOFTWARE_PROGRESS_ONLY",
                "summary_es": (
                    f"El loop llego a la campana {current_campaign} ({current_campaign_name}); "
                    "todos los candidatos siguen en Nivel 0."
                ),
                "summary_en": (
                    f"The loop reached campaign {current_campaign} ({current_campaign_name}); "
                    "all candidates remain at Level 0."
                ),
            },
            {
                "area": "blood_signature",
                "status": "NOT_RELIABLE_YET",
                "summary_es": "La firma sangre/orina/saliva es una prueba sintetica del motor, no una firma confiable.",
                "summary_en": "The blood/urine/saliva signature is a synthetic engine test, not a reliable signature.",
            },
            {
                "area": "target_hypotheses",
                "status": "REVIEW_ONLY",
                "summary_es": "HTR4 sigue como hipotesis lider para revision; MC2R queda como reserva con fondo adrenal.",
                "summary_en": "HTR4 remains the lead hypothesis for review; MC2R is a reserve with adrenal-background risk.",
            },
            {
                "area": "peptide_hla",
                "status": "BLOCKED_BY_PRESENTATION_EVIDENCE",
                "summary_es": "Peptidos predichos no equivalen a presentacion natural; faltan HLA/FASTA/NetMHCpan/BLAST/proteoma segun status.",
                "summary_en": "Predicted peptides do not equal natural presentation; HLA/FASTA/NetMHCpan/BLAST/proteome remain blockers.",
            },
        ],
        "top_blood_signatures": _top_signatures(blood),
        "top_frontier_items": _top_frontier(frontier),
        "honesty": (
            "Software progress is visible, but no current artifact raises the evidence ladder above synthetic smoke. "
            "Predicted does not mean presented or safe; lab_ready remains false."
        ),
    }
    return snapshot


def _snapshot_to_text(snapshot: dict[str, Any], english: bool = False) -> str:
    s = snapshot
    lines = []
    title = "Current findings" if english else "Hallazgos actuales"
    lines.append(title)
    lines.append("=" * len(title))
    lines.append("")
    if english:
        lines.append(f"Verdict: {s['verdict']}")
        lines.append(f"Safe candidates: {s['scientific_status']['safe_candidates']} | lab_ready: {s['scientific_status']['lab_ready']}")
        lines.append(f"Frontier: cycle {s['software_progress']['frontier_cycle']} / campaign {s['software_progress']['frontier_campaign']} ({s['software_progress']['frontier_campaign_name']})")
        lines.append(f"Generated candidates: {s['software_progress']['frontier_total_candidates']} | rejected: {s['software_progress']['frontier_rejected_total']}")
        if s["software_progress"]["dynamic_status_stale"]:
            lines.append("Map status is stale versus the latest frontier manifest.")
        lines.append("")
        lines.append("Truth ladder")
        for row in s["truth_ladder"]:
            lines.append(f"- {row['level']} {row['name_en']}: {row['count']} | {row['meaning_en']}")
        lines.append("")
        lines.append("Blocked by: " + (", ".join(s["blockers"]) or "none reported"))
        lines.append("")
        lines.append("Interpretation")
        for item in s["current_findings"]:
            lines.append(f"- {item['status']}: {item['summary_en']}")
    else:
        lines.append(f"Veredicto: {s['verdict']}")
        lines.append(f"Candidatos seguros: {s['scientific_status']['safe_candidates']} | lab_ready: {s['scientific_status']['lab_ready']}")
        lines.append(f"Frontier: ciclo {s['software_progress']['frontier_cycle']} / campana {s['software_progress']['frontier_campaign']} ({s['software_progress']['frontier_campaign_name']})")
        lines.append(f"Candidatos generados: {s['software_progress']['frontier_total_candidates']} | rechazados: {s['software_progress']['frontier_rejected_total']}")
        if s["software_progress"]["dynamic_status_stale"]:
            lines.append("El mapa principal esta desactualizado frente al ultimo manifiesto frontier.")
        lines.append("")
        lines.append("Escalera de evidencia")
        for row in s["truth_ladder"]:
            lines.append(f"- {row['level']} {row['name_es']}: {row['count']} | {row['meaning_es']}")
        lines.append("")
        lines.append("Bloqueado por: " + (", ".join(s["blockers"]) or "sin bloqueos reportados"))
        lines.append("")
        lines.append("Interpretacion")
        for item in s["current_findings"]:
            lines.append(f"- {item['status']}: {item['summary_es']}")

    lines.append("")
    lines.append("Top blood signatures / firmas:")
    for row in s["top_blood_signatures"]:
        lines.append(f"- {row['candidate_id']} {row['signature']} -> {row['target']} score={row['score']} ({row['status']})")
    lines.append("")
    lines.append("Top frontier items:")
    for row in s["top_frontier_items"]:
        lines.append(f"- {row['candidate_id']} score={row['score']} {row['description']} [{row['truth_level']}]")
    lines.append("")
    lines.append(s["honesty"])
    return "\n".join(lines)


def write_current_findings_reports(project_root: Path = PROJECT_ROOT) -> dict[str, Path]:
    snapshot = build_current_findings_snapshot(project_root)
    reports_dir = project_root / "research_workflows" / "reports" / "current_findings"
    reports_dir.mkdir(parents=True, exist_ok=True)
    json_path = reports_dir / "current_findings_snapshot.json"
    html_path = reports_dir / "current_findings_snapshot.html"
    json_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")

    text = _snapshot_to_text(snapshot, english=False)
    html_body = "<br>\n".join(html.escape(line) for line in text.splitlines())
    html_path.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CONN-CURE current findings</title>"
        "<style>body{font-family:Arial,sans-serif;background:#07101d;color:#e5eefb;"
        "line-height:1.45;margin:28px} h1{color:#7dd3fc} code{color:#fbbf24}"
        ".box{border:1px solid #1e3a5f;padding:18px;background:#020617}</style>"
        "</head><body><h1>CONN-CURE current findings</h1><div class='box'>"
        f"{html_body}</div></body></html>",
        encoding="utf-8",
    )
    return {"json": json_path, "html": html_path}


class CurrentFindingsPanel(tk.Frame):
    """Read-only current findings dashboard."""

    def __init__(self, parent):
        super().__init__(parent, bg="#07101d")
        self._buttons: list[tk.Button] = []
        self._build()
        try:
            i18n.on_change(self.apply_lang)
        except Exception:
            pass

    def _eng(self) -> bool:
        try:
            return i18n.is_english()
        except Exception:
            return False

    def _build(self) -> None:
        for child in list(self.winfo_children()):
            child.destroy()
        self._buttons = []
        header = tk.Frame(self, bg="#0b1628")
        header.pack(fill="x")
        tk.Label(
            header,
            text=i18n.t("findings_title"),
            bg="#0b1628",
            fg="#e0f2fe",
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(
            header,
            text=i18n.t("findings_subtitle"),
            bg="#0b1628",
            fg="#9fb0ca",
            font=("Segoe UI", 9),
            wraplength=1050,
            justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 4))
        tk.Label(
            header,
            text=i18n.t("findings_disclaimer"),
            bg="#0b1628",
            fg="#fca5a5",
            font=("Segoe UI", 8, "bold"),
            wraplength=1050,
            justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 10))

        bar = tk.Frame(self, bg="#07101d")
        bar.pack(fill="x", padx=12, pady=(8, 6))
        self._mk(bar, "findings_btn_refresh", self.refresh, "#2563eb")
        self._mk(bar, "findings_btn_write", self.write_reports, "#16a34a")
        self._mk(bar, "findings_btn_json", lambda: self._open(SNAPSHOT_JSON), "#f59e0b")
        self._mk(bar, "findings_btn_html", lambda: self._open(SNAPSHOT_HTML), "#f59e0b")
        self._mk(bar, "findings_btn_dir", lambda: self._open(CURRENT_REPORTS), "#475569")

        self.text = tk.Text(self, bg="#020617", fg="#dbeafe", relief="flat", wrap="word")
        self.text.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.refresh()

    def _mk(self, parent, key: str, command, color: str) -> tk.Button:
        btn = tk.Button(
            parent,
            text=i18n.t(key),
            command=command,
            bg=color,
            fg="white",
            activebackground=color,
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=9,
            pady=4,
            font=("Segoe UI", 8, "bold"),
        )
        btn.pack(side="left", padx=3)
        btn._i18n_key = key  # type: ignore[attr-defined]
        self._buttons.append(btn)
        return btn

    def refresh(self) -> None:
        snapshot = build_current_findings_snapshot(PROJECT_ROOT)
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("end", _snapshot_to_text(snapshot, english=self._eng()))
        self.text.configure(state="disabled")

    def write_reports(self) -> None:
        try:
            paths = write_current_findings_reports(PROJECT_ROOT)
            self.refresh()
            messagebox.showinfo(i18n.t("findings_title"), f"{paths['json']}\n{paths['html']}")
        except Exception as exc:
            messagebox.showerror(i18n.t("findings_title"), str(exc))

    def _open(self, path: Path) -> None:
        if path.exists():
            webbrowser.open(path.resolve().as_uri())
            return
        if path == CURRENT_REPORTS:
            path.mkdir(parents=True, exist_ok=True)
            webbrowser.open(path.resolve().as_uri())
            return
        messagebox.showinfo(i18n.t("findings_title"), i18n.t("findings_missing_report").format(path=str(path)))

    def apply_lang(self) -> None:
        self._build()
