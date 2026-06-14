"""
etapa_wrapper.py — Contenedor visual de etapa con sub-notebook.

Acepta keys de i18n para que el switch ES/EN funcione en tiempo real.

Uso:

    wrapper = EtapaWrapper(
        parent_notebook, num="1", icon="🔬",
        title_key="etapa1_title",
        subtitle_key="etapa1_subtitle",
        what_does_key="etapa1_what_does",
        what_affects_key="etapa1_what_affects",
        safe_keys=["etapa1_safe_1", "etapa1_safe_2", ...],
        critical_keys=["etapa1_critical_1", ...],
    )
"""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk

from gui.drawer_notebook import DrawerNotebook

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k):
            return k
    i18n = _Stub()  # type: ignore


# Paleta de colores por etapa
STAGE_COLORS = {
    "0": "#5d6d7e",
    "1": "#16a085",
    "2": "#2980b9",
    "3": "#d68910",
    "4": "#8e44ad",
}


class EtapaWrapper(tk.Frame):
    """Contenedor visual de una etapa del proyecto, con sub-notebook + info-panel."""

    def __init__(
        self,
        parent: ttk.Notebook | tk.Widget,
        num: str,
        icon: str,
        title_key: str,
        subtitle_key: str = "",
        what_does_key: str = "",
        what_affects_key: str = "",
        safe_keys: list[str] | None = None,
        critical_keys: list[str] | None = None,
        color: str | None = None,
    ):
        super().__init__(parent, bg="#1c1f26")
        self.num = num
        self.icon = icon
        self._title_key = title_key
        self._subtitle_key = subtitle_key
        self._what_does_key = what_does_key
        self._what_affects_key = what_affects_key
        self._safe_keys = list(safe_keys or [])
        self._critical_keys = list(critical_keys or [])
        self.color = color or STAGE_COLORS.get(num, "#34495e")

        # === HEADER coloreado ===
        self._header = tk.Frame(self, bg=self.color, height=50)
        self._header.pack(fill="x")
        self._header.pack_propagate(False)

        self._title_lbl = tk.Label(
            self._header,
            text="",
            font=("Segoe UI", 13, "bold"),
            fg="white",
            bg=self.color,
        )
        self._title_lbl.pack(side="left", padx=14, pady=12)

        self._subtitle_lbl = tk.Label(
            self._header,
            text="",
            font=("Segoe UI", 9, "italic"),
            fg="white",
            bg=self.color,
        )
        self._subtitle_lbl.pack(side="left", padx=12, pady=12)

        self._info_visible = tk.BooleanVar(value=True)
        self._toggle_btn = tk.Button(
            self._header,
            text="",
            font=("Segoe UI", 9, "bold"),
            fg="white", bg=self.color, bd=0, activebackground=self.color,
            activeforeground="white",
            cursor="hand2",
            command=self._toggle_info,
        )
        self._toggle_btn.pack(side="right", padx=10)

        # === INFO-PANEL ===
        self._info_frame = tk.Frame(self, bg="#262a32", bd=0,
                                     highlightthickness=2,
                                     highlightbackground=self.color)
        self._info_frame.pack(fill="x", padx=6, pady=(6, 0))

        body = tk.Frame(self._info_frame, bg="#262a32")
        body.pack(fill="x", padx=10, pady=8)

        # "que hace"
        self._what_does_title = tk.Label(body, text="",
                                          font=("Segoe UI", 9, "bold"),
                                          fg="#85c1e9", bg="#262a32",
                                          anchor="w")
        self._what_does_text = tk.Label(body, text="",
                                         font=("Segoe UI", 9),
                                         fg="#ecf0f1", bg="#262a32",
                                         wraplength=1100, justify="left",
                                         anchor="w")

        # "que afecta"
        self._what_affects_title = tk.Label(body, text="",
                                             font=("Segoe UI", 9, "bold"),
                                             fg="#f5b041", bg="#262a32",
                                             anchor="w")
        self._what_affects_text = tk.Label(body, text="",
                                            font=("Segoe UI", 9),
                                            fg="#ecf0f1", bg="#262a32",
                                            wraplength=1100, justify="left",
                                            anchor="w")

        # Pack si hay contenido
        if what_does_key:
            self._what_does_title.pack(fill="x", pady=(0, 1))
            self._what_does_text.pack(fill="x", padx=(20, 0), pady=(0, 4))
        if what_affects_key:
            self._what_affects_title.pack(fill="x", pady=(0, 1))
            self._what_affects_text.pack(fill="x", padx=(20, 0), pady=(0, 4))

        # Tabla acciones — guardamos referencias para re-renderizar
        self._actions_row: tk.Frame | None = None
        self._safe_col_widgets: list[tk.Label] = []
        self._critical_col_widgets: list[tk.Label] = []
        self._safe_title_lbl: tk.Label | None = None
        self._critical_title_lbl: tk.Label | None = None

        if self._safe_keys or self._critical_keys:
            self._actions_row = tk.Frame(body, bg="#262a32")
            self._actions_row.pack(fill="x", pady=(4, 0))

            # SEGURO col
            safe_col = tk.Frame(self._actions_row, bg="#1e3a30", bd=0,
                                 highlightthickness=1,
                                 highlightbackground="#27ae60")
            safe_col.pack(side="left", fill="both", expand=True, padx=(0, 4))
            self._safe_title_lbl = tk.Label(safe_col, text="",
                                             font=("Segoe UI", 9, "bold"),
                                             fg="#27ae60", bg="#1e3a30",
                                             anchor="w")
            self._safe_title_lbl.pack(fill="x", padx=8, pady=(6, 2))
            for k in self._safe_keys:
                lbl = tk.Label(safe_col, text="",
                                font=("Segoe UI", 9),
                                fg="#a9dfbf", bg="#1e3a30",
                                anchor="w",
                                wraplength=540, justify="left")
                lbl.pack(fill="x", padx=8, pady=1)
                lbl._i18n_key = k  # type: ignore
                self._safe_col_widgets.append(lbl)
            tk.Frame(safe_col, height=4, bg="#1e3a30").pack(fill="x")

            # CRITICO col
            crit_col = tk.Frame(self._actions_row, bg="#3a1e1e", bd=0,
                                 highlightthickness=1,
                                 highlightbackground="#c0392b")
            crit_col.pack(side="right", fill="both", expand=True, padx=(4, 0))
            self._critical_title_lbl = tk.Label(crit_col, text="",
                                                 font=("Segoe UI", 9, "bold"),
                                                 fg="#e74c3c", bg="#3a1e1e",
                                                 anchor="w")
            self._critical_title_lbl.pack(fill="x", padx=8, pady=(6, 2))
            for k in self._critical_keys:
                lbl = tk.Label(crit_col, text="",
                                font=("Segoe UI", 9),
                                fg="#f5b7b1", bg="#3a1e1e",
                                anchor="w",
                                wraplength=540, justify="left")
                lbl.pack(fill="x", padx=8, pady=1)
                lbl._i18n_key = k  # type: ignore
                self._critical_col_widgets.append(lbl)
            tk.Frame(crit_col, height=4, bg="#3a1e1e").pack(fill="x")

        # === Banner próxima acción (opcional) ===
        self._action_bar = tk.Frame(self, bg="#2c2f36", height=0)
        self._action_bar.pack(fill="x")
        self._action_lbl: tk.Label | None = None

        # === SUBMENU APILADO + NOTEBOOK OCULTO ===
        self._sub_drawer = DrawerNotebook(
            self,
            title=i18n.t("ew_submenu"),
            accent=self.color,
            drawer_width=240,
            level=2,
            start_open=False,
            navigation_visible=False,
        )
        self._sub_drawer.pack(fill="both", expand=True, padx=4, pady=4)
        self.sub_notebook = self._sub_drawer.notebook

        self._tabs: list[tuple[tk.Widget, str]] = []
        self._sub_tab_keys: dict[tk.Widget, str] = {}

        # Aplicar lang inicial
        self.apply_lang()

    def add_tab(self, panel: tk.Widget, label_key: str) -> None:
        """Anade un sub-panel. label_key es una key de i18n."""
        text = _safe_t(label_key)
        self._sub_drawer.add_tab(panel, label_key, fallback=text)
        self._tabs.append((panel, label_key))
        self._sub_tab_keys[panel] = label_key

    def select_tab(self, label_or_index: int | str) -> None:
        self._sub_drawer.select_tab(label_or_index)

    def set_next_action(self, message: str) -> None:
        if not message:
            if self._action_lbl is not None:
                self._action_lbl.destroy()
                self._action_lbl = None
            self._action_bar.configure(height=0)
            return
        if self._action_lbl is None:
            self._action_lbl = tk.Label(
                self._action_bar,
                text=message,
                font=("Segoe UI", 9, "bold"),
                fg="#f39c12", bg="#2c2f36",
                anchor="w", padx=14, pady=6,
            )
            self._action_lbl.pack(fill="x")
        else:
            self._action_lbl.configure(text=message)
        self._action_bar.configure(height=28)

    def _toggle_info(self):
        if self._info_visible.get():
            self._info_frame.pack_forget()
            self._info_visible.set(False)
        else:
            self._info_frame.pack(fill="x", padx=6, pady=(6, 0),
                                   before=self._action_bar)
            self._info_visible.set(True)
        # Re-renderizar boton
        self._toggle_btn.configure(
            text=_safe_t("etapa_info_btn_hide" if self._info_visible.get()
                         else "etapa_info_btn_show"))

    def apply_lang(self):
        """Refresca todas las labels usando el idioma actual de i18n."""
        prefix = _safe_t("etapa_prefix", "ETAPA")
        title = _safe_t(self._title_key)
        subtitle = _safe_t(self._subtitle_key) if self._subtitle_key else ""

        try:
            self._title_lbl.configure(
                text=f"{self.icon}  {prefix} {self.num} — {title}")
            if subtitle:
                self._subtitle_lbl.configure(text=subtitle)
            self._toggle_btn.configure(
                text=_safe_t("etapa_info_btn_hide" if self._info_visible.get()
                             else "etapa_info_btn_show"))

            if self._what_does_key:
                self._what_does_title.configure(
                    text=_safe_t("etapa_info_what_does"))
                self._what_does_text.configure(
                    text=_safe_t(self._what_does_key))
            if self._what_affects_key:
                self._what_affects_title.configure(
                    text=_safe_t("etapa_info_what_affects"))
                self._what_affects_text.configure(
                    text=_safe_t(self._what_affects_key))

            if self._safe_title_lbl is not None:
                self._safe_title_lbl.configure(
                    text=_safe_t("etapa_info_safe_title"))
            if self._critical_title_lbl is not None:
                self._critical_title_lbl.configure(
                    text=_safe_t("etapa_info_critical_title"))

            for lbl in self._safe_col_widgets:
                k = getattr(lbl, "_i18n_key", "")
                if k:
                    lbl.configure(text=f"  •  {_safe_t(k)}")
            for lbl in self._critical_col_widgets:
                k = getattr(lbl, "_i18n_key", "")
                if k:
                    lbl.configure(text=f"  •  {_safe_t(k)}")

            # Sub-tabs
            self._sub_drawer.refresh_labels()
        except tk.TclError:
            pass


def _safe_t(key: str, fallback: str = "") -> str:
    """i18n.t() resistente a errores y a kwargs."""
    if not key:
        return fallback
    try:
        val = i18n.t(key)
    except TypeError:
        val = i18n.t(key, fallback)  # type: ignore[arg-type]
    except Exception:
        return fallback or key
    if val is None or val == "":
        return fallback or key
    if val == key and fallback:
        return fallback
    return val
