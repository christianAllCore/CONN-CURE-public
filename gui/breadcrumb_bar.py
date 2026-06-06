"""
breadcrumb_bar.py — Barra de "donde estoy" arriba del notebook principal.

Se actualiza al cambiar de pestana top-level o sub-pestana dentro de
EtapaWrapper. Muestra:

  📍 Estás en: ETAPA 2 · Análisis → Risk Calibration

Asi el usuario siempre sabe en que punto del flujo esta parado.
"""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk

from gui.etapa_wrapper import EtapaWrapper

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


class BreadcrumbBar(tk.Frame):
    def __init__(self, parent, notebook: ttk.Notebook):
        super().__init__(parent, bg="#0e1116", height=32)
        self.notebook = notebook
        self.pack_propagate(False)

        # Pin emoji + texto
        tk.Label(self, text="📍",
                 font=("Segoe UI", 12),
                 fg="#f5b041", bg="#0e1116").pack(side="left", padx=(14, 4),
                                                   pady=4)
        self._youre_in_lbl = tk.Label(
            self, text=_t("breadcrumb_youre_in", "Estás en:"),
            font=("Segoe UI", 9),
            fg="#bdc3c7", bg="#0e1116",
        )
        self._youre_in_lbl.pack(side="left", pady=4)
        self._path_lbl = tk.Label(
            self,
            text="",
            font=("Segoe UI", 10, "bold"),
            fg="#ecf0f1", bg="#0e1116",
        )
        self._path_lbl.pack(side="left", padx=8, pady=4)

        # Suscripcion a cambios de tab
        notebook.bind("<<NotebookTabChanged>>", self._on_change, add="+")
        self._scan_sub_notebooks()
        self.after(150, self._refresh)

    def _scan_sub_notebooks(self):
        """Re-suscribe a los sub-notebook de cada EtapaWrapper."""
        for tab_id in self.notebook.tabs():
            widget = self.notebook.nametowidget(tab_id)
            if isinstance(widget, EtapaWrapper):
                widget.sub_notebook.bind("<<NotebookTabChanged>>",
                                         self._on_change, add="+")

    def _on_change(self, _evt=None):
        # Re-escanea por si se agregaron wrappers nuevos
        self._scan_sub_notebooks()
        self._refresh()

    def _refresh(self):
        try:
            top_tab_id = self.notebook.select()
            if not top_tab_id:
                self._path_lbl.configure(text="")
                return
            top_widget = self.notebook.nametowidget(top_tab_id)
            top_label = self.notebook.tab(top_tab_id, "text").strip()

            if isinstance(top_widget, EtapaWrapper):
                sub = top_widget.sub_notebook
                sub_tab_id = sub.select()
                sub_label = sub.tab(sub_tab_id, "text").strip() if sub_tab_id else ""
                path = f"{top_label}    ➜    {sub_label}"
                color = top_widget.color
            else:
                path = top_label
                color = "#3498db"
            self._path_lbl.configure(text=path, fg=color)
        except tk.TclError:
            self._path_lbl.configure(text="")

    def apply_lang(self):
        """Refrescar labels al cambiar idioma."""
        try:
            self._youre_in_lbl.configure(
                text=_t("breadcrumb_youre_in", "Estás en:"))
            self._refresh()
        except tk.TclError:
            pass
