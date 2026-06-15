"""report_i18n.py — Idioma para los reportes que generan los agentes (ES/EN).

Los agentes corren como subprocess lanzado por la GUI. La GUI pasa el idioma activo
via la variable de entorno CONN_CURE_LANG ("en"|"es"). Asi los reportes (HTML/MD que
se abren desde la interfaz) salen en el idioma elegido SIN acoplar branches -> gui
(solo se lee una env var; no se importa gui.i18n, evitando dependencias circulares).

Default = "es" (comportamiento previo si no hay GUI ni env var).

Uso:
    from branches.report_i18n import lang, L
    titulo = L("Convergencia", "Convergence")        # segun idioma activo
    if lang() == "en": ...
"""
from __future__ import annotations
import os


def lang() -> str:
    """'en' o 'es' segun CONN_CURE_LANG (default 'es')."""
    v = (os.environ.get("CONN_CURE_LANG") or "es").strip().lower()
    return "en" if v.startswith("en") else "es"


def is_english() -> bool:
    return lang() == "en"


def L(es: str, en: str) -> str:
    """Devuelve el texto en el idioma activo del reporte."""
    return en if lang() == "en" else es
