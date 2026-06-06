"""
stages_panel.py — Pestana "🧭 Etapas" del GUI CONN-CURE.

Dashboard de flujo del proyecto. Muestra las 5 etapas + soporte,
con estado de cada una y botones para saltar a la pestana relevante.

ETAPA 0 — Setup
  Pestanas: Configuracion
ETAPA 1 — Descubrimiento Computacional
  Pestanas: Dashboard, Consola, GPU Kaggle
ETAPA 2 — Analisis y Priorizacion
  Pestanas: Atlas Molecular, Validacion 3D, Risk Calibration
ETAPA 3 — Outreach Cientifico
  Pestanas: Expertos, Emails / Outreach
ETAPA 4 — Defensa IP / Trazabilidad
  Pestanas: Notario
SOPORTE
  Pestanas: Ayuda
"""
from __future__ import annotations
import json
from pathlib import Path

import tkinter as tk
from tkinter import ttk

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k):
            return k
    i18n = _Stub()  # type: ignore


def _t(key: str, fallback: str = "") -> str:
    try:
        val = i18n.t(key)
    except TypeError:
        val = i18n.t(key, fallback)  # type: ignore[arg-type]
    except Exception:
        return fallback or key
    if val is None or val == "" or val == key:
        return fallback or key
    return val


IP_REGISTROS = Path("C:/DATA_LEAD_EC/IP_REGISTROS")
PROJECT_DIR = Path("C:/DATA_LEAD_EC/PA_GUI/multiagente_conn")

# Mapeo etapa key → tuple (etapa_num, [sub-tab labels para mostrar como botones])
# Cada sub-tab label se busca por substring case-insensitive en el sub-notebook
# de la etapa correspondiente.
STAGE_TO_SUBTABS = {
    "setup":      ("0", ["Configuración"]),
    "discovery":  ("1", ["Dashboard", "Consola", "GPU Kaggle"]),
    "analysis":   ("2", ["Atlas", "Validación 3D", "Risk Calibration"]),
    "outreach":   ("3", ["Expertos", "Emails"]),
    "ip_defense": ("4", ["Notario"]),
}


# ============== ESTADO DEL PROYECTO ==============
def _status_discovery() -> dict:
    """Etapa 1: ultimo ciclo del pipeline core."""
    results = PROJECT_DIR / "results"
    if not results.exists():
        return {"done": False, "summary": "Sin runs detectados", "next": "Correr 'INICIAR CONTINUO' o '1 ciclo + pausa'"}
    # buscar el archivo mas reciente del cocktail final
    cocktail = list(results.glob("reportes/CONN_CURE_Cocktail_Final_*.csv"))
    if not cocktail:
        return {"done": False, "summary": "Sin cocktail final detectado", "next": "Correr pipeline (boton verde)"}
    latest = max(cocktail, key=lambda p: p.stat().st_mtime)
    from datetime import datetime
    ts = datetime.fromtimestamp(latest.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    return {
        "done": True,
        "summary": f"Último cocktail: {latest.name} ({ts})",
        "next": "Pasar a Etapa 2 (Análisis y Priorización)",
    }


def _status_analysis() -> dict:
    """Etapa 2: composite score + structural reports."""
    results = IP_REGISTROS / "_TOOLS" / "risk_calibration" / "results"
    if not results.exists():
        return {"done": False, "summary": "Risk Calibration no ejecutado", "next": "Correr 'Composite' en Risk Calibration"}
    composites = list(results.glob("composite_wetlab_*.csv"))
    if not composites:
        return {"done": False, "summary": "Sin composite score", "next": "Pestaña 📊 Risk Calibration → 'Composite'"}
    latest = max(composites, key=lambda p: p.stat().st_mtime)
    # contar candidatos por categoria
    try:
        import csv
        with latest.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        n_total = len(rows)
        n_mh = sum(1 for r in rows if "MEDIUM-HIGH" in r.get("feasibility_category", ""))
        return {
            "done": True,
            "summary": f"{n_total} candidatos analizados ({n_mh} MEDIUM-HIGH)",
            "next": "Outreach a expertos relevantes (Etapa 3)",
        }
    except Exception:
        return {"done": True, "summary": f"Composite disponible: {latest.name}", "next": "Etapa 3"}


def _status_outreach() -> dict:
    """Etapa 3: estado del Expert Feedback Tracker."""
    tracker = IP_REGISTROS / "04_OUTREACH_CIENTIFICO" / "_TRACKER" / "expert_feedback.json"
    if not tracker.exists():
        return {"done": False, "summary": "Tracker no inicializado", "next": "Pestaña 🧠 Expertos"}
    try:
        data = json.loads(tracker.read_text(encoding="utf-8"))
        entries = data.get("entries", [])
        n_total = len(entries)
        n_sent = sum(1 for e in entries if e.get("status", "").startswith("sent_") or e.get("status", "").startswith("responded_"))
        n_resp = sum(1 for e in entries if e.get("status", "").startswith("responded_"))
        n_ready = sum(1 for e in entries if e.get("status") == "ready_to_send")
        return {
            "done": n_sent > 0,
            "summary": f"{n_total} expertos · {n_sent} contactados · {n_resp} respondieron · {n_ready} listos por enviar",
            "next": "Enviar emails pendientes + actualizar Tracker cuando respondan" if n_ready > 0 else "Esperar respuestas",
        }
    except Exception:
        return {"done": False, "summary": "Error leyendo tracker", "next": "Revisar tracker JSON"}


def _status_ip_defense() -> dict:
    """Etapa 4: Notario / OpenTimestamps."""
    # contar .ots vs archivos vigilados
    ots_dir = IP_REGISTROS
    ots_files = list(ots_dir.rglob("*.ots"))
    if not ots_files:
        return {"done": False, "summary": "Sin timestamps", "next": "Pestaña 🔏 Notario → 'Estampar TODOS los nuevos'"}
    return {
        "done": True,
        "summary": f"{len(ots_files)} archivos timestampeados",
        "next": "Recordar: Upgrade blockchain cada 24h",
    }


def _status_setup() -> dict:
    """Etapa 0: configuracion."""
    return {
        "done": True,
        "summary": "Configuración del pipeline core",
        "next": "Solo tocar si cambias parámetros del pipeline",
    }


STAGES = [
    {
        "key": "setup",
        "num": "0",
        "icon": "⚙️",
        "title": "Setup",
        "subtitle": "Configuración del pipeline",
        "tabs": ["Configuración"],
        "status_fn": _status_setup,
        "color_done": "#7f8c8d",
    },
    {
        "key": "discovery",
        "num": "1",
        "icon": "🔬",
        "title": "Descubrimiento Computacional",
        "subtitle": "Pipeline multi-agente: mutaciones → péptidos → filtrado",
        "tabs": ["Dashboard", "Consola", "GPU Kaggle"],
        "status_fn": _status_discovery,
        "color_done": "#1e8449",
    },
    {
        "key": "analysis",
        "num": "2",
        "icon": "📊",
        "title": "Análisis y Priorización",
        "subtitle": "Atlas + Estructural pMHC + Risk Calibration",
        "tabs": ["Atlas Molecular", "Validación 3D", "Risk Calibration"],
        "status_fn": _status_analysis,
        "color_done": "#1e8449",
    },
    {
        "key": "outreach",
        "num": "3",
        "icon": "📧",
        "title": "Outreach Científico",
        "subtitle": "Contacto con expertos + tracking de respuestas",
        "tabs": ["Expertos", "Emails / Outreach"],
        "status_fn": _status_outreach,
        "color_done": "#16a085",
    },
    {
        "key": "ip_defense",
        "num": "4",
        "icon": "🔏",
        "title": "Defensa IP / Trazabilidad",
        "subtitle": "OpenTimestamps blockchain + notarización física",
        "tabs": ["Notario"],
        "status_fn": _status_ip_defense,
        "color_done": "#1e8449",
    },
]


# ============== PANEL ==============
class StagesPanel(tk.Frame):
    """Dashboard de etapas del proyecto. Primera pestana del GUI."""

    def __init__(self, parent, notebook_ref=None, project_dir=None):
        super().__init__(parent, bg="#1c1f26")
        self.notebook_ref = notebook_ref  # para hacer .select() de otra pestana
        self.project_dir = project_dir
        self.etapa_wrappers: dict = {}  # se rellena desde main_window
        self._build_ui()
        self.after(150, self.refresh)

    def _build_ui(self):
        # Header
        top = tk.Frame(self, bg="#1c1f26")
        top.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(top, text=_t("stages_title", "🧭 CONN-CURE — Flujo del Proyecto"),
                 font=("Segoe UI", 16, "bold"),
                 fg="#ecf0f1", bg="#1c1f26").pack(side="left")
        ttk.Button(top, text=_t("stages_btn_refresh", "Refrescar estado"),
                   command=self.refresh).pack(side="right")

        # Subtitle / next action
        self._next_action_lbl = tk.Label(
            self,
            text="",
            font=("Segoe UI", 10, "italic"),
            fg="#f39c12", bg="#1c1f26",
            wraplength=1100, justify="left",
        )
        self._next_action_lbl.pack(fill="x", padx=14, pady=(0, 8))

        # Etapas grid
        self.grid_frame = tk.Frame(self, bg="#1c1f26")
        self.grid_frame.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self._stage_widgets: dict[str, dict] = {}

        for idx, st in enumerate(STAGES):
            card = self._build_stage_card(self.grid_frame, st)
            row = idx // 2
            col = idx % 2
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            self.grid_frame.columnconfigure(col, weight=1)
            self.grid_frame.rowconfigure(row, weight=1)

        # Pie de pagina con regla
        footer = tk.Frame(self, bg="#0e1116", height=42)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(footer,
                 text=_t("stages_footer",
                         "Regla: completar etapas en orden. Solo hablar de 'therapeutic concept' "
                         "DESPUÉS de validar Etapa 2 + Etapa 3 con datos reales."),
                 font=("Segoe UI", 9, "italic"),
                 fg="#bdc3c7", bg="#0e1116").pack(pady=10)

    def _build_stage_card(self, parent, st: dict) -> tk.Frame:
        """Una tarjeta para cada etapa con titulo, status, acciones."""
        card = tk.Frame(parent, bg="#0e1116", bd=2, relief="solid",
                        highlightbackground="#34495e", highlightthickness=1)

        header = tk.Frame(card, bg=st["color_done"], height=42)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header,
                 text=f"{st['icon']}  ETAPA {st['num']} — {st['title']}",
                 font=("Segoe UI", 11, "bold"),
                 fg="white", bg=st["color_done"]).pack(side="left", padx=10, pady=8)
        status_lbl = tk.Label(header, text="●", font=("Segoe UI", 14),
                              fg="#bdc3c7", bg=st["color_done"])
        status_lbl.pack(side="right", padx=12)

        body = tk.Frame(card, bg="#0e1116")
        body.pack(fill="both", expand=True, padx=10, pady=8)

        tk.Label(body, text=st["subtitle"],
                 font=("Segoe UI", 9, "italic"),
                 fg="#95a5a6", bg="#0e1116",
                 wraplength=520, justify="left").pack(anchor="w")

        # Estado dinamico
        summary_lbl = tk.Label(body, text="...", font=("Segoe UI", 10),
                               fg="#ecf0f1", bg="#0e1116",
                               wraplength=520, justify="left")
        summary_lbl.pack(anchor="w", pady=(6, 4))

        # Pestanas dentro de la etapa
        tabs_str = " · ".join(st["tabs"])
        tk.Label(body, text=f"Pestañas: {tabs_str}",
                 font=("Segoe UI", 8),
                 fg="#7f8c8d", bg="#0e1116").pack(anchor="w", pady=(2, 6))

        # Botones para ir a cada sub-tab de la etapa
        btn_row = tk.Frame(body, bg="#0e1116")
        btn_row.pack(anchor="w", fill="x", pady=(2, 4))
        etapa_num, subtabs = STAGE_TO_SUBTABS.get(st["key"], (None, []))
        if etapa_num is not None:
            for subtab_label in subtabs:
                btn = ttk.Button(
                    btn_row, text=f"→ {subtab_label}",
                    command=lambda en=etapa_num, sl=subtab_label:
                        self._goto_subtab(en, sl)
                )
                btn.pack(side="left", padx=(0, 4), pady=2)

        # Próxima acción
        next_lbl = tk.Label(body, text="", font=("Segoe UI", 9, "bold"),
                            fg="#f39c12", bg="#0e1116",
                            wraplength=520, justify="left")
        next_lbl.pack(anchor="w", pady=(8, 0))

        self._stage_widgets[st["key"]] = {
            "summary_lbl": summary_lbl,
            "next_lbl": next_lbl,
            "status_lbl": status_lbl,
        }
        return card

    def refresh(self):
        next_actions = []
        for st in STAGES:
            try:
                stat = st["status_fn"]()
            except Exception as e:
                stat = {"done": False, "summary": f"Error: {e}", "next": ""}
            w = self._stage_widgets[st["key"]]
            w["summary_lbl"].configure(text=stat.get("summary", ""))
            nxt = stat.get("next", "")
            w["next_lbl"].configure(text=f"→ Próxima acción: {nxt}" if nxt else "")
            done = stat.get("done", False)
            w["status_lbl"].configure(text="●", fg="#27ae60" if done else "#e74c3c")
            if not done and nxt:
                next_actions.append(f"ETAPA {st['num']}: {nxt}")

        if next_actions:
            self._next_action_lbl.configure(
                text="⚠️  Próximas acciones recomendadas:  " + "  ·  ".join(next_actions))
        else:
            self._next_action_lbl.configure(
                text="✓  Todas las etapas están en marcha. Mantén ciclo: outreach + risk + IP defense.")

    def _goto_subtab(self, etapa_num: str, subtab_label: str):
        """Salta a la pestana top-level de la etapa y selecciona el sub-tab."""
        if not self.notebook_ref:
            return
        wrapper = self.etapa_wrappers.get(etapa_num)
        if wrapper is None:
            return
        # Seleccionar el top-level tab que contiene este wrapper
        for tab_id in self.notebook_ref.tabs():
            if str(wrapper) == tab_id:
                self.notebook_ref.select(tab_id)
                break
        # Luego seleccionar el sub-tab dentro del wrapper
        wrapper.select_tab(subtab_label)

    def apply_lang(self):
        self._next_action_lbl.configure(text="")
        self.refresh()
