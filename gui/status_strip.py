"""
status_strip.py — Barra de estado persistente arriba del notebook.

Siempre visible, sin importar en que pestana este el usuario. Muestra:

  🎯 Score 74.2  ·  Ciclo 28  ·  📡 APIs: configuradas  ·
  📅 Última corrida: hace 12 días  ·  📍 Etapa actual

Auto-refresh cada 30s. Lee de:
  - multiagente_conn/results/estado_global.json
  - multiagente_conn/results/reportes/CONN_CURE_Cocktail_Final_*.csv
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path

import tkinter as tk

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k):
            return k
    i18n = _Stub()  # type: ignore

try:
    from gui.conservative_language import phase_from_score, sanitize_text
except Exception:  # pragma: no cover - fallback defensivo
    def phase_from_score(score):  # type: ignore
        return "estado in silico — pendiente de evidencia experimental"

    def sanitize_text(text):  # type: ignore
        return text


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


PROJECT_DIR = Path("C:/DATA_LEAD_EC/PA_GUI/multiagente_conn")
RESULTS = PROJECT_DIR / "results"


def _read_estado_global() -> dict:
    p = RESULTS / "estado_global.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _latest_cocktail() -> tuple[Path | None, datetime | None]:
    reps = RESULTS / "reportes"
    if not reps.exists():
        return None, None
    files = list(reps.glob("CONN_CURE_Cocktail_Final_*.csv"))
    if not files:
        return None, None
    latest = max(files, key=lambda p: p.stat().st_mtime)
    return latest, datetime.fromtimestamp(latest.stat().st_mtime)


def _humanize_age(dt: datetime) -> str:
    delta = datetime.now() - dt
    secs = delta.total_seconds()
    if secs < 3600:
        return _t("status_ago_minutes", "hace {n} min").format(n=int(secs / 60))
    if secs < 86400:
        return _t("status_ago_hours", "hace {n} h").format(n=int(secs / 3600))
    return _t("status_ago_days", "hace {n} días").format(n=delta.days)


def _score_color(score: float) -> str:
    if score >= 80:
        return "#1e8449"  # verde
    if score >= 60:
        return "#16a085"  # teal
    if score >= 40:
        return "#d68910"  # naranja
    return "#c0392b"      # rojo


class StatusStrip(tk.Frame):
    """Barra de estado persistente del proyecto."""

    def __init__(self, parent):
        super().__init__(parent, bg="#0a0d12", height=36)
        self.pack_propagate(False)
        self._build_ui()
        self.refresh()
        # auto-refresh cada 30s
        self.after(30000, self._tick)

    def _build_ui(self):
        # Separador colorido a la izquierda
        sep = tk.Frame(self, bg="#3498db", width=4)
        sep.pack(side="left", fill="y")

        self._score_lbl = tk.Label(
            self, text=_t("status_maturity", "🧪 Madurez (in silico):"),
            font=("Segoe UI", 10, "bold"),
            fg="#ecf0f1", bg="#0a0d12",
        )
        self._score_lbl.pack(side="left", padx=(12, 6), pady=4)

        self._sep1 = tk.Label(self, text="│", fg="#34495e", bg="#0a0d12")
        self._sep1.pack(side="left")

        self._cycle_lbl = tk.Label(
            self, text=_t("status_cycle_pending", "Ciclo —"),
            font=("Segoe UI", 10),
            fg="#bdc3c7", bg="#0a0d12",
        )
        self._cycle_lbl.pack(side="left", padx=(8, 6), pady=4)

        self._sep2 = tk.Label(self, text="│", fg="#34495e", bg="#0a0d12")
        self._sep2.pack(side="left")

        self._trend_lbl = tk.Label(
            self, text="—",
            font=("Segoe UI", 10),
            fg="#bdc3c7", bg="#0a0d12",
        )
        self._trend_lbl.pack(side="left", padx=(8, 6), pady=4)

        self._sep3 = tk.Label(self, text="│", fg="#34495e", bg="#0a0d12")
        self._sep3.pack(side="left")

        self._cocktail_lbl = tk.Label(
            self, text=_t("status_last_run_pending", "📅 Última corrida: —"),
            font=("Segoe UI", 9),
            fg="#95a5a6", bg="#0a0d12",
        )
        self._cocktail_lbl.pack(side="left", padx=(8, 6), pady=4)

        # Lado derecho — recordatorio conservador (honestidad: nada lab-ready,
        # pero hay hipotesis presentables y se indica la evidencia que falta).
        self._labready_lbl = tk.Label(
            self,
            text=f"{_t('status_labready', 'Candidatos seguros: 0')}  ·  "
                 f"{_t('status_presentable', 'Hipótesis presentables: sí')}  ·  "
                 f"{_t('status_next_evidence', 'Falta: MS / IHC / 2º dataset / Dim 5')}",
            font=("Segoe UI", 9, "bold"),
            fg="#f1c40f", bg="#0a0d12",
        )
        self._labready_lbl.pack(side="right", padx=(6, 14), pady=4)

        self._sep4 = tk.Label(self, text="│", fg="#34495e", bg="#0a0d12")
        self._sep4.pack(side="right")

        # fase conservadora (derivada del score, NO de la narrativa del pipeline)
        self._phase_lbl = tk.Label(
            self, text="",
            font=("Segoe UI", 9, "italic"),
            fg="#85c1e9", bg="#0a0d12",
        )
        self._phase_lbl.pack(side="right", padx=(6, 8), pady=4)

    def refresh(self):
        try:
            estado = _read_estado_global()
            score = estado.get("probabilidad_exito_pct")
            ciclo = estado.get("ciclo_actual")
            tend = estado.get("tendencia", "")
            score_val = None

            if score is not None:
                try:
                    score_val = float(score)
                    col = _score_color(score_val)
                    # "Madurez del pipeline (in silico)", NO probabilidad de exito.
                    self._score_lbl.configure(
                        text=f"{_t('status_maturity', '🧪 Madurez (in silico):')} "
                             f"{score_val:.1f}/100",
                        fg=col)
                except Exception:
                    score_val = None

            if ciclo is not None:
                self._cycle_lbl.configure(
                    text=f"{_t('status_cycle', 'Ciclo')} {ciclo}")

            if tend:
                tl = tend.lower()
                if tl.startswith("sub"):
                    trend_icon, trend_word = "↗", _t("trend_rising", "subiendo")
                elif tl.startswith("baj"):
                    trend_icon, trend_word = "↘", _t("trend_falling", "bajando")
                else:
                    trend_icon, trend_word = "→", _t("trend_stable", "estable")
                self._trend_lbl.configure(
                    text=f"{_t('status_trend', 'Tendencia')} {trend_icon} {trend_word}")

            cocktail_path, cocktail_dt = _latest_cocktail()
            if cocktail_dt:
                age = _humanize_age(cocktail_dt)
                self._cocktail_lbl.configure(
                    text=f"{_t('status_last_run', '📅 Última corrida:')} {age}  "
                         f"({cocktail_dt:%Y-%m-%d %H:%M})")

            # Fase conservadora derivada SOLO del score de madurez computacional.
            # Se IGNORA la narrativa sobre-optimista del pipeline (fase_simple:
            # Frases sobre-afirmativas heredadas que no corresponden a salida in silico.
            fase_clean = sanitize_text(phase_from_score(score_val))
            if len(fase_clean) > 78:
                fase_clean = fase_clean[:75] + "..."
            self._phase_lbl.configure(
                text=f"{_t('status_phase', '🛈 Estado:')} {fase_clean}")
        except Exception:
            # nunca crashear el strip
            pass

    def _tick(self):
        self.refresh()
        self.after(30000, self._tick)

    def apply_lang(self):
        """Re-renderizar todas las labels cuando cambia idioma."""
        # Restaurar pending labels mientras refresh() recalcula
        self._score_lbl.configure(text=_t("status_maturity", "🧪 Madurez (in silico):"))
        self._cycle_lbl.configure(text=_t("status_cycle_pending", "Ciclo —"))
        self._cocktail_lbl.configure(
            text=_t("status_last_run_pending", "📅 Última corrida: —"))
        self._labready_lbl.configure(
            text=f"{_t('status_labready', 'Candidatos seguros: 0')}  ·  "
                 f"{_t('status_presentable', 'Hipótesis presentables: sí')}  ·  "
                 f"{_t('status_next_evidence', 'Falta: MS / IHC / 2º dataset / Dim 5')}")
        self.refresh()
