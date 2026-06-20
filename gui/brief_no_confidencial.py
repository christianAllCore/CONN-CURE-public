"""Brief no confidencial + diseño visual conservador para CONN-CURE.

Capa de presentación solamente:
- no cambia gates;
- no relaja filtros;
- no toca multiagente_conn/;
- no convierte AMBER/RED en GREEN.
"""
from __future__ import annotations

import gui.i18n as i18n

import html
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import messagebox

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "docs" / "brief_no_confidencial"
OUT_MD = OUT_DIR / "BRIEF_NO_CONFIDENCIAL_CONSERVADOR.md"
OUT_HTML = OUT_DIR / "BRIEF_NO_CONFIDENCIAL_CONSERVADOR.html"
NO_LAB_REPORT = PROJECT_ROOT / "docs" / "NO_LAB_READY_CANDIDATES_REPORT.md"
THERA_SUMMARY = PROJECT_ROOT / "branches" / "theranostics" / "reports" / "theranostic_summary.json"
DYNAMIC_STATUS = PROJECT_ROOT / "dynamic_map" / "dynamic_status.json"

_PATCHED = False


def _read_text(path: Path, default: str = "") -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return default


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value or 0)
    except Exception:
        return default


def _short(value: Any, limit: int = 120) -> str:
    text = str(value or "").strip().replace("_", " ")
    return text if len(text) <= limit else text[: max(0, limit - 1)].rstrip() + "..."


def _esc(value: Any) -> str:
    return html.escape(str(value or ""))


BRIEF_DIALOG_TEXT = {
    "es": {
        "title": "Brief no confidencial",
        "gen_error": "No se pudo generar el brief:\n{error}",
        "generated": "Brief no confidencial visual generado.",
        "keeps_safe": "Mantiene la salida conservadora: 0 lab-ready / 0 primary.",
        "warnings": "Avisos no fatales:",
        "ask_open": "Abrir el HTML ahora?",
        "thera_warn": "No se pudo regenerar theranostics.report: {error}",
        "status_warn": "No se pudo actualizar dynamic_status.json: {error}",
        "toast": "Brief visual generado",
    },
    "en": {
        "title": "Non-confidential brief",
        "gen_error": "Could not generate the brief:\n{error}",
        "generated": "Non-confidential visual brief generated.",
        "keeps_safe": "Keeps the conservative output: 0 lab-ready / 0 primary.",
        "warnings": "Non-fatal warnings:",
        "ask_open": "Open the HTML now?",
        "thera_warn": "Could not regenerate theranostics.report: {error}",
        "status_warn": "Could not update dynamic_status.json: {error}",
        "toast": "Visual brief generated",
    },
}


def _bt(key: str, **kwargs) -> str:
    try:
        lang = "en" if i18n.is_english() else "es"
    except Exception:
        lang = "es"
    value = BRIEF_DIALOG_TEXT[lang].get(key, key)
    return value.format(**kwargs) if kwargs else value


def _refresh_reports() -> list[str]:
    warnings: list[str] = []
    try:
        from branches.theranostics.report import run_default_analysis, write_reports
        write_reports(run_default_analysis())
    except Exception as exc:
        warnings.append(_bt("thera_warn", error=exc))
    try:
        from dynamic_map.status_builder import write_status_to_disk
        write_status_to_disk()
    except Exception as exc:
        warnings.append(_bt("status_warn", error=exc))
    return warnings


def _route_counts(route: dict[str, Any]) -> dict[str, int]:
    counts = route.get("candidate_counts", {}) or {}
    safety = route.get("safety", {}) or {}
    generated = _safe_int(counts.get("generated"))
    documented = _safe_int(counts.get("documented"), generated) or generated
    return {
        "generated": generated,
        "documented": documented,
        "primary": _safe_int(counts.get("primary")),
        "excluded": _safe_int(counts.get("excluded")),
        "amber": _safe_int(safety.get("amber")),
        "red": _safe_int(safety.get("red")),
        "green": _safe_int(safety.get("green")),
        "lab_ready": 0,
    }


def _status_class(value: Any) -> str:
    v = str(value or "").upper()
    if v in ("GREEN", "DATA_AVAILABLE", "READY_FOR_EXPERT_REVIEW"):
        return "ok"
    if v in ("RED", "BLACK", "BLOCKED", "EXCLUDED"):
        return "bad"
    if v == "NOT_STARTED":
        return "gray"
    return "warn"


def _gate_class(value: Any) -> str:
    v = str(value or "").upper()
    if v == "GREEN":
        return "ok"
    if v in ("RED", "BLACK"):
        return "bad"
    if v == "AMBER":
        return "warn"
    return "gray"


def _best_revisable(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "No disponible: no hay cartera teranóstica cargada."
    for row in rows:
        if str(row.get("imaging_status", "")).upper() != "RED":
            gene = row.get("gene") or row.get("candidate_id") or "-"
            return f"{gene} — hipótesis diagnóstica/revisable; bloqueo principal: {_short(row.get('main_blocker'), 120)}"
    row = rows[0]
    return f"{row.get('gene') or row.get('candidate_id') or '-'} — mejor fila disponible, sin promoción a primary."


def _route_table_md(status: dict[str, Any]) -> tuple[str, dict[str, int]]:
    totals = {"generated": 0, "documented": 0, "primary": 0, "excluded": 0, "amber": 0}
    lines = [
        "| Ruta | Estado | Generados | Documentados | Excluidos | AMBER | Lab-ready | Acción segura |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for route in status.get("routes", []) or []:
        if not isinstance(route, dict):
            continue
        c = _route_counts(route)
        for key in totals:
            totals[key] += c.get(key, 0)
        lines.append(
            "| {route} | {status} | {generated} | {documented} | {excluded} | {amber} | 0 | {action} |".format(
                route=str(route.get("route_name") or route.get("route_id") or "-").replace("|", "/"),
                status=str(route.get("status") or "-").replace("|", "/"),
                generated=c["generated"],
                documented=c["documented"],
                excluded=c["excluded"],
                amber=c["amber"],
                action=_short(route.get("next_action") or "Revisión experta pendiente", 95).replace("|", "/"),
            )
        )
    return "\n".join(lines) + "\n", totals


def _candidate_table_md(rows: list[dict[str, Any]], limit: int = 20) -> str:
    lines = [
        "| Gen | Score | Imaging | Delivery | Silencing | Ablation | Safety | Bloqueo |",
        "|---|---:|---|---|---|---|---|---|",
    ]
    if not rows:
        lines.append("| - | - | - | - | - | - | - | Sin cartera cargada |")
        return "\n".join(lines) + "\n"
    for row in rows[:limit]:
        lines.append(
            "| {gene} | {score} | {imaging} | {delivery} | {silencing} | {ablation} | {safety} | {blocker} |".format(
                gene=str(row.get("gene") or row.get("candidate_id") or "-").replace("|", "/"),
                score=str(row.get("THERANOSTIC_FEASIBILITY_SCORE", "")).replace("|", "/"),
                imaging=str(row.get("imaging_status", "-")).replace("|", "/"),
                delivery=str(row.get("delivery_status", "-")).replace("|", "/"),
                silencing=str(row.get("silencing_status", "-")).replace("|", "/"),
                ablation=str(row.get("ablation_status", "-")).replace("|", "/"),
                safety=str(row.get("safety_color", "-")).replace("|", "/"),
                blocker=_short(row.get("main_blocker"), 95).replace("|", "/"),
            )
        )
    return "\n".join(lines) + "\n"


def _route_rows_html(status: dict[str, Any]) -> str:
    rows: list[str] = []
    for route in status.get("routes", []) or []:
        if not isinstance(route, dict):
            continue
        c = _route_counts(route)
        name = route.get("route_name") or route.get("route_id") or "-"
        state = route.get("status") or "-"
        action = _short(route.get("next_action") or "Revisión experta pendiente", 140)
        rows.append(
            "<tr>"
            f"<td class='name'>{_esc(name)}</td>"
            f"<td><span class='badge {_status_class(state)}'>{_esc(state)}</span></td>"
            f"<td>{c['generated']}</td>"
            f"<td>{c['documented']}</td>"
            f"<td>{c['excluded']}</td>"
            f"<td><span class='pill warn'>{c['amber']}</span></td>"
            f"<td><span class='pill bad'>0</span></td>"
            f"<td class='action'>{_esc(action)}</td>"
            "</tr>"
        )
    return "\n".join(rows) or "<tr><td colspan='8'>Sin rutas cargadas.</td></tr>"


def _candidate_rows_html(rows: list[dict[str, Any]], limit: int = 20) -> str:
    out: list[str] = []
    if not rows:
        return "<tr><td colspan='8'>Sin cartera cargada.</td></tr>"
    for row in rows[:limit]:
        gene = row.get("gene") or row.get("candidate_id") or "-"
        score = row.get("THERANOSTIC_FEASIBILITY_SCORE", "")
        blocker = _short(row.get("main_blocker"), 145)
        out.append(
            "<tr>"
            f"<td class='gene'>{_esc(gene)}</td>"
            f"<td class='score'>{_esc(score)}</td>"
            f"<td><span class='badge {_gate_class(row.get('imaging_status'))}'>{_esc(row.get('imaging_status', '-'))}</span></td>"
            f"<td><span class='badge {_gate_class(row.get('delivery_status'))}'>{_esc(row.get('delivery_status', '-'))}</span></td>"
            f"<td><span class='badge {_gate_class(row.get('silencing_status'))}'>{_esc(row.get('silencing_status', '-'))}</span></td>"
            f"<td><span class='badge {_gate_class(row.get('ablation_status'))}'>{_esc(row.get('ablation_status', '-'))}</span></td>"
            f"<td><span class='badge {_gate_class(row.get('safety_color'))}'>{_esc(row.get('safety_color', '-'))}</span></td>"
            f"<td class='blocker'>{_esc(blocker)}</td>"
            "</tr>"
        )
    return "\n".join(out)


def _render_html(summary: dict[str, Any], status: dict[str, Any], rows: list[dict[str, Any]], totals: dict[str, int], generated_at: str, warnings: list[str]) -> str:
    portfolio = summary.get("portfolio", {}) if isinstance(summary.get("portfolio"), dict) else {}
    generated = portfolio.get("generated", totals["generated"])
    excluded = portfolio.get("excluded", totals["excluded"])
    primary = portfolio.get("primary", totals["primary"])
    amber = totals["amber"]
    best = _best_revisable(rows)
    no_lab_excerpt = _short(_read_text(NO_LAB_REPORT, ""), 1600)
    warning_html = ""
    if warnings:
        warning_html = "<div class='notice small'><b>Avisos no fatales:</b><br>" + "<br>".join(_esc(w) for w in warnings[:4]) + "</div>"

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Brief no confidencial conservador — CONN-CURE</title>
<style>
:root {{
  --bg:#07101d; --panel:#0f172a; --panel2:#111827; --ink:#e5eefb; --muted:#9fb0ca;
  --line:#263a58; --cyan:#38bdf8; --amber:#f59e0b; --green:#22c55e; --red:#ef4444;
  --paper:#f8fafc; --paperInk:#0f172a;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:linear-gradient(135deg,#05070d 0%,#07101d 45%,#0b1728 100%); color:var(--ink); font-family:"Segoe UI",Arial,sans-serif; line-height:1.45; }}
.page {{ max-width:1180px; margin:0 auto; padding:32px 26px 46px; }}
.hero {{ border:1px solid #1e3a5f; border-radius:26px; padding:30px; background:radial-gradient(circle at top right,rgba(56,189,248,.22),transparent 34%),linear-gradient(135deg,#0b1220,#101b31); box-shadow:0 24px 70px rgba(0,0,0,.38); }}
.kicker {{ color:var(--cyan); text-transform:uppercase; letter-spacing:.16em; font-size:12px; font-weight:800; }}
h1 {{ margin:8px 0 8px; font-size:34px; line-height:1.1; }}
.subtitle {{ max-width:880px; color:#cbd5e1; font-size:15px; }}
.verdict {{ display:flex; flex-wrap:wrap; gap:10px; margin-top:20px; }}
.verdict span {{ border-radius:999px; padding:8px 12px; font-weight:800; font-size:13px; border:1px solid rgba(255,255,255,.12); }}
.v-red {{ background:rgba(239,68,68,.16); color:#fecaca; }}
.v-amber {{ background:rgba(245,158,11,.16); color:#fde68a; }}
.v-cyan {{ background:rgba(56,189,248,.16); color:#bae6fd; }}
.grid {{ display:grid; grid-template-columns:repeat(6,1fr); gap:14px; margin:22px 0; }}
.card {{ background:rgba(15,23,42,.88); border:1px solid #243653; border-radius:18px; padding:16px; box-shadow:0 12px 30px rgba(0,0,0,.24); }}
.kpi {{ grid-column:span 2; min-height:116px; }}
.kpi .label {{ color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.08em; font-weight:800; }}
.kpi .value {{ margin-top:8px; font-size:34px; font-weight:900; }}
.kpi .hint {{ margin-top:4px; color:#cbd5e1; font-size:12px; }}
.good .value {{ color:var(--green); }} .danger .value {{ color:var(--red); }} .warncard .value {{ color:var(--amber); }} .cyan .value {{ color:var(--cyan); }}
.section {{ margin-top:22px; }}
.section h2 {{ font-size:20px; margin:0 0 12px; color:#e0f2fe; }}
.two {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; }}
.notice {{ border-left:5px solid var(--amber); background:rgba(245,158,11,.12); border-radius:14px; padding:16px; color:#fff7ed; }}
.success {{ border-left-color:var(--cyan); background:rgba(56,189,248,.10); color:#e0f2fe; }}
.small {{ font-size:13px; color:#dbeafe; }}
.table-wrap {{ overflow:auto; border:1px solid #22344f; border-radius:16px; background:#08111f; }}
table {{ width:100%; border-collapse:collapse; min-width:860px; }}
th {{ text-align:left; background:#0b2036; color:#bae6fd; font-size:12px; text-transform:uppercase; letter-spacing:.06em; padding:11px 12px; position:sticky; top:0; }}
td {{ border-top:1px solid #1e2f4a; padding:11px 12px; vertical-align:top; color:#dbeafe; font-size:13px; }}
tr:nth-child(even) td {{ background:rgba(148,163,184,.035); }}
.name,.gene {{ font-weight:800; color:#f8fafc; }}
.score {{ font-weight:900; color:#fde68a; }}
.action,.blocker {{ color:#cbd5e1; }}
.badge,.pill {{ display:inline-block; border-radius:999px; padding:4px 8px; font-size:11px; font-weight:900; letter-spacing:.03em; }}
.ok {{ background:rgba(34,197,94,.15); color:#86efac; border:1px solid rgba(34,197,94,.35); }}
.warn {{ background:rgba(245,158,11,.16); color:#fde68a; border:1px solid rgba(245,158,11,.35); }}
.bad {{ background:rgba(239,68,68,.16); color:#fecaca; border:1px solid rgba(239,68,68,.35); }}
.gray {{ background:rgba(148,163,184,.15); color:#cbd5e1; border:1px solid rgba(148,163,184,.28); }}
.timeline {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }}
.step {{ padding:14px; border:1px solid #263a58; border-radius:16px; background:#0b1628; }}
.step b {{ color:#7dd3fc; }}
pre {{ white-space:pre-wrap; background:#020617; border:1px solid #1f3554; border-radius:16px; padding:16px; color:#dbeafe; }}
.footer {{ margin-top:26px; color:#94a3b8; font-size:12px; text-align:center; }}
@media (max-width:900px) {{ .grid,.two,.timeline {{ grid-template-columns:1fr; }} .kpi {{ grid-column:span 1; }} h1 {{ font-size:28px; }} .page {{ padding:18px; }} }}
@media print {{ body {{ background:white; color:#111827; }} .hero,.card,.notice,.table-wrap,pre {{ box-shadow:none; }} }}
</style>
</head>
<body>
<div class="page">
  <section class="hero">
    <div class="kicker">CONN-CURE · Brief no confidencial</div>
    <h1>Veredicto conservador: 0 lab-ready, 0 primary</h1>
    <div class="subtitle">Salida computacional in silico para trazabilidad y revisión externa. El diseño comunica claramente qué está completo, qué fue excluido, qué queda AMBER/RED y cuál es la acción segura. No establece seguridad ni evidencia biológica.</div>
    <div class="verdict">
      <span class="v-red">0 candidatos seguros</span>
      <span class="v-red">0 lab-ready</span>
      <span class="v-amber">Hipótesis revisables</span>
      <span class="v-cyan">Siguiente paso: experto/evidencia externa</span>
    </div>
  </section>

  <section class="grid">
    <div class="card kpi cyan"><div class="label">Generados</div><div class="value">{_esc(generated)}</div><div class="hint">Cartera teranóstica computacional</div></div>
    <div class="card kpi warncard"><div class="label">Documentados</div><div class="value">{totals['documented']}</div><div class="hint">Rutas y filas en mapa dinámico</div></div>
    <div class="card kpi danger"><div class="label">Excluidos</div><div class="value">{_esc(excluded)}</div><div class="hint">Bloqueados por safety/ventana/factibilidad</div></div>
    <div class="card kpi warncard"><div class="label">AMBER mapa</div><div class="value">{amber}</div><div class="hint">Hipótesis que requieren evidencia</div></div>
    <div class="card kpi danger"><div class="label">PRIMARY</div><div class="value">{_esc(primary)}</div><div class="hint">No hay candidato primario</div></div>
    <div class="card kpi danger"><div class="label">Lab-ready</div><div class="value">0</div><div class="hint">Solo revision externa</div></div>
  </section>

  <section class="section two">
    <div class="notice success">
      <h2>Mejor hipótesis diagnóstica/revisable</h2>
      <p>{_esc(best)}</p>
    </div>
    <div class="notice">
      <h2>Por qué no hay PRIMARY</h2>
      <p>La lógica exige simultáneamente ventana diferencial, seguridad, evidencia fuerte de ligando, accesibilidad/localización y ausencia de bloqueo funcional. Si una pieza falta, permanece AMBER o RED.</p>
    </div>
  </section>

  <section class="section">
    <h2>Qué evidencia falta para avanzar</h2>
    <div class="timeline">
      <div class="step"><b>1. Revisión experta</b><br>Endocrinología adrenal, biología APA y factibilidad real.</div>
      <div class="step"><b>2. Evidencia tisular/proteica</b><br>Confirmar señal en tejido APA y controles relevantes.</div>
      <div class="step"><b>3. MS / presentación natural</b><br>Para Peptide-HLA, inmunopeptidómica antes de salir de AMBER.</div>
      <div class="step"><b>4. Unión/selectividad</b><br>Antes de hablar de delivery, silenciamiento o ablación.</div>
    </div>
  </section>

  {warning_html}

  <section class="section">
    <h2>Mapa dinámico por ruta</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Ruta</th><th>Estado</th><th>Generados</th><th>Documentados</th><th>Excluidos</th><th>AMBER</th><th>Lab-ready</th><th>Acción segura</th></tr></thead>
        <tbody>{_route_rows_html(status)}</tbody>
      </table>
    </div>
  </section>

  <section class="section">
    <h2>Cartera resumida</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Gen</th><th>Score</th><th>Imaging</th><th>Delivery</th><th>Silencing</th><th>Ablation</th><th>Safety</th><th>Bloqueo</th></tr></thead>
        <tbody>{_candidate_rows_html(rows)}</tbody>
      </table>
    </div>
  </section>

  <section class="section">
    <h2>Reporte base de honestidad científica</h2>
    <pre>{_esc(no_lab_excerpt)}</pre>
  </section>

  <section class="section card small">
    <b>Archivos usados:</b><br>
    docs/NO_LAB_READY_CANDIDATES_REPORT.md<br>
    branches/theranostics/reports/theranostic_summary.json<br>
    branches/theranostics/reports/theranostic_portfolio.csv<br>
    dynamic_map/dynamic_status.json
  </section>

  <div class="footer">Generado: {_esc(generated_at)} · Documento conservador, in silico, no lab-ready.</div>
</div>
</body>
</html>"""


def generate_brief() -> dict[str, Any]:
    warnings = _refresh_reports()
    summary = _read_json(THERA_SUMMARY)
    status = _read_json(DYNAMIC_STATUS)
    rows = summary.get("candidate_rows", [])
    if not isinstance(rows, list):
        rows = []
    route_table, totals = _route_table_md(status)
    portfolio = summary.get("portfolio", {}) if isinstance(summary.get("portfolio"), dict) else {}
    generated_at = datetime.now().isoformat(timespec="seconds")

    md = f"""# Brief no confidencial conservador - CONN-CURE

Generado: {generated_at}

> Documento de presentación y trazabilidad. Es una salida in silico generadora de hipótesis. No cambia gates, no fuerza GREEN y no declara validación biológica.

## Veredicto ejecutivo

- **0 candidatos seguros.**
- **0 candidatos lab-ready / primarios.**
- **0 candidatos para uso directo.**
- Existen hipótesis diagnósticas/revisables y comparadores.
- El siguiente paso real es revisión experta y evidencia externa.

## Estado computacional

| Métrica | Valor |
|---|---:|
| Generados en cartera teranóstica | {portfolio.get('generated', totals['generated'])} |
| Documentados en mapa | {totals['documented']} |
| Excluidos | {portfolio.get('excluded', totals['excluded'])} |
| AMBER en mapa | {totals['amber']} |
| PRIMARY | {portfolio.get('primary', totals['primary'])} |
| Lab-ready | 0 |

## Mejor hipótesis diagnóstica/revisable

{_best_revisable(rows)}

## Por qué no hay PRIMARY

La lógica exige simultáneamente ventana diferencial, seguridad, evidencia fuerte de ligando, accesibilidad/localización y ausencia de bloqueo funcional. Si una de esas piezas falta, la salida debe permanecer AMBER o RED.

## Qué evidencia falta

- Revisión experta independiente.
- Evidencia tisular/proteica donde corresponda.
- Confirmación externa antes de promover cualquier hipótesis.
- Para Peptide-HLA: evidencia directa de presentación natural antes de salir de AMBER.

## Mapa dinámico

{route_table}

## Cartera resumida

{_candidate_table_md(rows)}

## Archivos usados

- docs/NO_LAB_READY_CANDIDATES_REPORT.md
- branches/theranostics/reports/theranostic_summary.json
- branches/theranostics/reports/theranostic_portfolio.csv
- dynamic_map/dynamic_status.json
"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text(md, encoding="utf-8")
    OUT_HTML.write_text(_render_html(summary, status, rows, totals, generated_at, warnings), encoding="utf-8")
    return {"md": OUT_MD, "html": OUT_HTML, "warnings": warnings}


def _open_path(path: Path) -> None:
    try:
        os.startfile(str(path))  # type: ignore[attr-defined]
    except Exception:
        import webbrowser
        webbrowser.open(path.as_uri())


def show_brief_dialog(parent: Any | None = None) -> None:
    try:
        result = generate_brief()
    except Exception as exc:
        messagebox.showerror(_bt("title"), _bt("gen_error", error=exc))
        return
    msg = (
        _bt("generated") + "\n\n"
        f"Markdown:\n{result['md']}\n\n"
        f"HTML:\n{result['html']}\n\n"
        + _bt("keeps_safe")
    )
    warnings = result.get("warnings") or []
    if warnings:
        msg += "\n\n" + _bt("warnings") + "\n" + "\n".join(f"- {w}" for w in warnings[:4])
    if messagebox.askyesno(_bt("title"), msg + "\n\n" + _bt("ask_open")):
        _open_path(Path(result["html"]))


def apply_runtime_patch() -> None:
    global _PATCHED
    if _PATCHED:
        return
    _PATCHED = True

    try:
        from gui.main_window import MainWindow
    except Exception:
        MainWindow = None  # type: ignore

    if MainWindow is not None:
        orig_build_ui = MainWindow._build_ui
        orig_build_menubar = MainWindow._build_menubar

        def _generar_brief_no_confidencial(self):  # noqa: ANN001
            show_brief_dialog(self.root)

        def _patched_build_ui(self):  # noqa: ANN001
            orig_build_ui(self)
            try:
                if hasattr(self, "_header") and not hasattr(self, "_btn_no_lab_brief"):
                    self._btn_no_lab_brief = tk.Button(
                        self._header,
                        text=i18n.t("br_brief_visual"),
                        command=self._generar_brief_no_confidencial,
                        font=("Arial", 8, "bold"), relief="flat", padx=8, pady=3,
                        cursor="hand2", borderwidth=0,
                        bg="#f59e0b", fg="#111827",
                        activebackground="#fbbf24", activeforeground="#111827",
                    )
                    self._btn_no_lab_brief.pack(side="right", padx=3, pady=10)
                if hasattr(self, "_btn_no_lab_brief"):
                    self._btn_no_lab_brief.configure(text=i18n.t("br_brief_visual"))
                    if not getattr(self, "_no_lab_brief_i18n_registered", False):
                        def _refresh_no_lab_brief_label():  # noqa: ANN202
                            try:
                                self._btn_no_lab_brief.configure(text=i18n.t("br_brief_visual"))
                            except Exception:
                                pass

                        self._refresh_no_lab_brief_label = _refresh_no_lab_brief_label
                        i18n.on_change(self._refresh_no_lab_brief_label)
                        self._no_lab_brief_i18n_registered = True
            except Exception:
                pass

        def _patched_build_menubar(self):  # noqa: ANN001
            orig_build_menubar(self)
            try:
                self._menu_file.insert_command(
                    2,
                    label=i18n.t("br_generate"),
                    command=self._generar_brief_no_confidencial,
                )
                self._menu_file.insert_separator(3)
            except Exception:
                pass

        MainWindow._generar_brief_no_confidencial = _generar_brief_no_confidencial
        MainWindow._build_ui = _patched_build_ui
        MainWindow._build_menubar = _patched_build_menubar

    try:
        import gui.discovery_map_panel as dmp
        DiscoveryMapPanel = dmp.DiscoveryMapPanel
    except Exception:
        DiscoveryMapPanel = None  # type: ignore
        dmp = None  # type: ignore

    if DiscoveryMapPanel is not None and dmp is not None:
        orig_run_action = getattr(DiscoveryMapPanel, "_run_action", None)

        def _patched_run_action(self, action: str):  # noqa: ANN001
            if action == "brief":
                show_brief_dialog(self)
                try:
                    self._toast(_bt("toast"), "#f59e0b")
                except Exception:
                    pass
                return
            if orig_run_action is not None:
                return orig_run_action(self, action)
            return None

        def _patched_draw_route_action_bar(self, x: int, y: int, w: int, route: dict[str, Any], color: str) -> None:
            rid = str(route.get("route_id", ""))
            module_label, target = dmp.ROUTE_MODULE_ACTIONS.get(rid, (dmp.L("route_fallback_review"), "experts"))
            module_label = dmp._route_action_label(module_label)
            exec_label = dmp.L("route_btn_run_steps") if (
                rid in dmp.ROUTE_EXEC_STEPS or rid in dmp.ROUTE_EXEC_ALIASES
            ) else dmp.L("route_btn_checklist")
            buttons = [
                (f"▶ {exec_label}", "exec", rid, dmp.GREEN),
                (i18n.t("br_brief_visual"), "action", "brief", "#f59e0b"),
                (module_label, "navigate", target, color),
                (dmp.L("route_btn_stop_go"), "ladder", rid, dmp.AMBER),
                (dmp.L("route_btn_update_map"), "action", "refresh", "#38bdf8"),
                (dmp.L("route_btn_back_flow"), "action", "back", "#94a3b8"),
            ]
            gap = 8
            n = len(buttons)
            bw = min(205, max(118, int((w - gap * (n - 1)) / n)))
            total = bw * n + gap * (n - 1)
            start = x + max(0, int((w - total) / 2))
            for idx, (label, mode, value, accent) in enumerate(buttons):
                self._draw_route_button(start + idx * (bw + gap), y, bw, 38, label, mode, value, accent)

        DiscoveryMapPanel._run_action = _patched_run_action
        DiscoveryMapPanel._draw_route_action_bar = _patched_draw_route_action_bar

# PATCH_AMBER_MODALITY_COUNTS_2026_06_07
# Ajuste visual solamente: cuenta AMBER por modalidad.
# No modifica gates, scoring, RED/AMBER/GREEN, ni lab-ready.
try:
    import re as _re_amber_modality

    _ORIGINAL_GENERATE_BRIEF_AMBER_MODALITY = generate_brief

    def _modality_counts(rows):
        fields = ("imaging_status", "delivery_status", "silencing_status", "ablation_status")
        counts = {
            "amber_any": 0,
            "amber_imaging": 0,
            "amber_delivery": 0,
            "amber_silencing": 0,
            "amber_ablation": 0,
        }

        for row in rows or []:
            values = {field: str(row.get(field, "")).upper() for field in fields}

            if any(value == "AMBER" for value in values.values()):
                counts["amber_any"] += 1

            if values["imaging_status"] == "AMBER":
                counts["amber_imaging"] += 1

            if values["delivery_status"] == "AMBER":
                counts["amber_delivery"] += 1

            if values["silencing_status"] == "AMBER":
                counts["amber_silencing"] += 1

            if values["ablation_status"] == "AMBER":
                counts["amber_ablation"] += 1

        return counts


    def _patch_md_amber_modality(text, counts):
        text = text.replace("AMBER en mapa", "AMBER por modalidad")
        text = _re_amber_modality.sub(
            r"\| AMBER por modalidad \|\s*\d+\s*\|",
            f"| AMBER por modalidad | {counts['amber_any']} |",
            text,
        )

        block = f"""## Conteo AMBER por modalidad

| Modalidad | AMBER |
|---|---:|
| Candidatos con al menos una modalidad AMBER | {counts['amber_any']} |
| Imaging | {counts['amber_imaging']} |
| Delivery | {counts['amber_delivery']} |
| Silencing | {counts['amber_silencing']} |
| Ablation | {counts['amber_ablation']} |

> Conteo visual usando imaging_status, delivery_status, silencing_status y ablation_status. No modifica gates ni scoring.

"""

        marker_md = "## Mapa dinámico"
        if marker_md in text and "## Conteo AMBER por modalidad" not in text:
            text = text.replace(marker_md, block + marker_md)

        return text


    def _patch_html_amber_modality(text, counts):
        text = text.replace("AMBER mapa", "AMBER por modalidad")
        text = text.replace(
            "Hipótesis que requieren evidencia",
            "Candidatos con al menos una modalidad AMBER",
        )

        text = _re_amber_modality.sub(
            r'(<div class="label">AMBER por modalidad</div><div class="value">)\d+(</div>)',
            rf'\g<1>{counts["amber_any"]}\g<2>',
            text,
        )

        block = f"""
  <section class="section">
    <h2>Conteo AMBER por modalidad</h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Modalidad</th><th>AMBER</th></tr></thead>
        <tbody>
          <tr><td>Candidatos con al menos una modalidad AMBER</td><td><span class="pill warn">{counts['amber_any']}</span></td></tr>
          <tr><td>Imaging</td><td>{counts['amber_imaging']}</td></tr>
          <tr><td>Delivery</td><td>{counts['amber_delivery']}</td></tr>
          <tr><td>Silencing</td><td>{counts['amber_silencing']}</td></tr>
          <tr><td>Ablation</td><td>{counts['amber_ablation']}</td></tr>
        </tbody>
      </table>
    </div>
    <div class="notice small">Conteo visual por modalidad. No modifica gates ni scoring.</div>
  </section>
"""

        marker_html = '  <section class="section">\n    <h2>Mapa dinámico por ruta</h2>'
        if marker_html in text and "Conteo AMBER por modalidad" not in text:
            text = text.replace(marker_html, block + "\n" + marker_html)

        return text


    def generate_brief():
        result = _ORIGINAL_GENERATE_BRIEF_AMBER_MODALITY()

        summary = _read_json(THERA_SUMMARY)
        rows = summary.get("candidate_rows", [])
        if not isinstance(rows, list):
            rows = []

        counts = _modality_counts(rows)

        try:
            md_path = result.get("md") or OUT_MD
            md_text = md_path.read_text(encoding="utf-8")
            md_path.write_text(_patch_md_amber_modality(md_text, counts), encoding="utf-8")
        except Exception:
            pass

        try:
            html_path = result.get("html") or OUT_HTML
            html_text = html_path.read_text(encoding="utf-8")
            html_path.write_text(_patch_html_amber_modality(html_text, counts), encoding="utf-8")
        except Exception:
            pass

        return result

except Exception:
    pass

