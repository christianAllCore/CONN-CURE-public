"""
drawer_notebook.py - Hidden ttk.Notebook with optional side navigation.

The app keeps a real ttk.Notebook for compatibility. Visible submenu controls
can be shown as a side drawer, or hidden when navigation is handled from the
top menubar.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k):
            return k
    i18n = _Stub()  # type: ignore


SUBMENU_ICONS = {
    "subtab_config": "\u2699\ufe0f",
    "subtab_discovery_explainer": "\U0001f9ed",
    "subtab_dashboard": "\U0001f4ca",
    "subtab_console": "\U0001f5a5\ufe0f",
    "subtab_kaggle": "\U0001f680",
    "subtab_atlas": "\U0001f5fa\ufe0f",
    "subtab_v3d": "\U0001f9ca",
    "subtab_risk": "\U0001f6e1\ufe0f",
    "subtab_experts": "\U0001f9e0",
    "subtab_outreach": "\u2709\ufe0f",
    "subtab_notario": "\U0001f50f",
    "experts_subtab_tracker": "\U0001f4cb",
    "experts_subtab_models": "\U0001f9ea",
    "experts_subtab_roadmap": "\U0001f5fa\ufe0f",
    "dx_tab_tour": "\U0001f3ac",
    "dx_tab_flow": "\U0001f9e9",
    "dx_tab_buttons": "\U0001f39b\ufe0f",
    "dx_tab_innov": "\U0001f31f",
    "dx_tab_prompt": "\U0001f3a8",
    "dx_tab_visual": "\U0001f5bc\ufe0f",
}


class DrawerNotebook(tk.Frame):
    """Hidden ttk.Notebook with optional second/third-level drawer controls."""

    def __init__(
        self,
        parent: tk.Widget,
        *,
        title: str = "SUBMENU",
        accent: str = "#38bdf8",
        drawer_width: int = 230,
        level: int = 2,
        start_open: bool = True,
        navigation_visible: bool = True,
    ):
        super().__init__(parent, bg="#020617")
        self.title = title
        self.accent = accent
        self.drawer_width = drawer_width
        self.level = max(2, int(level))
        self.navigation_visible = bool(navigation_visible)
        self._stair_offset = min(48, (self.level - 2) * 26)
        self._button_indent = min(28, (self.level - 2) * 14)
        self._items: list[dict] = []
        self._selected_index = 0
        self._drawer_open = bool(start_open) and self.navigation_visible

        self._stair: tk.Frame | None = None
        self._rail: tk.Frame | None = None
        self._rail_buttons: tk.Frame | None = None
        self._drawer: tk.Frame | None = None
        self._buttons_frame: tk.Frame | None = None

        self._ensure_hidden_notebook_style()

        self._body = tk.Frame(self, bg="#020617")
        self._body.pack(fill="both", expand=True)

        if self.navigation_visible:
            self._build_side_navigation()

        self.notebook = ttk.Notebook(self._body, style="DrawerHidden.TNotebook")
        self.notebook.pack(side="left", fill="both", expand=True)
        self.notebook.bind(
            "<<NotebookTabChanged>>",
            self._on_notebook_changed,
            add="+",
        )

        if self._drawer_open and self._drawer is not None:
            self._drawer.pack(side="left", fill="y", before=self.notebook)

    def _build_side_navigation(self) -> None:
        if self._stair_offset:
            self._stair = tk.Frame(self._body, bg="#000000",
                                   width=self._stair_offset)
            self._stair.pack(side="left", fill="y")
            self._stair.pack_propagate(False)
            for idx in range(self.level - 2):
                tk.Frame(self._stair, bg=self.accent, height=2).pack(
                    fill="x",
                    padx=(6 + idx * 6, 4),
                    pady=(18 + idx * 14, 0),
                )

        self._rail = tk.Frame(
            self._body,
            bg="#06111f",
            width=42,
            highlightthickness=1,
            highlightbackground="#123044",
        )
        self._rail.pack(side="left", fill="y")
        self._rail.pack_propagate(False)

        tk.Button(
            self._rail,
            text="\u2630",
            command=self.toggle_drawer,
            font=("Segoe UI Emoji", 13, "bold"),
            fg=self.accent,
            bg="#06111f",
            activeforeground="#e0f2fe",
            activebackground="#0b2236",
            bd=0,
            cursor="hand2",
        ).pack(fill="x", pady=(8, 10))

        self._rail_buttons = tk.Frame(self._rail, bg="#06111f")
        self._rail_buttons.pack(fill="both", expand=True)

        self._drawer = tk.Frame(
            self._body,
            bg="#071421",
            width=self.drawer_width,
            highlightthickness=1,
            highlightbackground="#1f4f6f",
        )
        self._drawer.pack_propagate(False)

        header = tk.Frame(self._drawer, bg="#071421")
        header.pack(fill="x", padx=10, pady=(10, 6))
        tk.Label(
            header,
            text=f"\u2630  N{self.level} - {self.title}",
            font=("Segoe UI", 9, "bold"),
            fg=self.accent,
            bg="#071421",
            anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Button(
            header,
            text="\u2715",
            command=self.toggle_drawer,
            font=("Segoe UI", 9, "bold"),
            fg="#93c5fd",
            bg="#071421",
            activeforeground="#e0f2fe",
            activebackground="#0b2236",
            bd=0,
            cursor="hand2",
        ).pack(side="right")

        self._buttons_frame = tk.Frame(self._drawer, bg="#071421")
        self._buttons_frame.pack(fill="both", expand=True, padx=8, pady=(2, 10))

    def add_tab(
        self,
        panel: tk.Widget,
        label_key: str,
        *,
        fallback: str = "",
        icon: str | None = None,
    ) -> None:
        label = _safe_t(label_key, fallback or label_key)
        resolved_icon = icon or SUBMENU_ICONS.get(label_key) or _extract_icon(label)
        clean_label = _strip_leading_icon(label)
        self.notebook.add(panel, text=label)

        idx = len(self._items)
        rail_btn = None
        full_btn = None
        if (
            self.navigation_visible
            and self._rail_buttons is not None
            and self._buttons_frame is not None
        ):
            rail_btn = tk.Button(
                self._rail_buttons,
                text=resolved_icon,
                command=lambda i=idx: self.select_tab(i),
                font=("Segoe UI Emoji", 12, "bold"),
                fg="#bfdbfe",
                bg="#06111f",
                activeforeground="#ffffff",
                activebackground="#0b2236",
                bd=0,
                cursor="hand2",
                width=2,
            )
            rail_btn.pack(fill="x", padx=4, pady=3)

            full_btn = tk.Button(
                self._buttons_frame,
                text=self._button_text(resolved_icon, clean_label),
                command=lambda i=idx: self.select_tab(i),
                font=("Segoe UI", 9, "bold"),
                fg="#dbeafe",
                bg="#0b1726",
                activeforeground="#ffffff",
                activebackground="#123044",
                bd=0,
                anchor="w",
                cursor="hand2",
                padx=10,
                pady=9,
                wraplength=max(120, self.drawer_width - 58),
                justify="left",
            )
            full_btn.pack(fill="x", padx=(self._button_indent, 0), pady=3)

        self._items.append({
            "panel": panel,
            "key": label_key,
            "fallback": fallback,
            "icon": resolved_icon,
            "rail": rail_btn,
            "button": full_btn,
        })
        self._refresh_selection()

    def select_tab(self, label_or_index: int | str) -> None:
        tab_ids = self.notebook.tabs()
        if isinstance(label_or_index, int):
            if 0 <= label_or_index < len(tab_ids):
                self.notebook.select(tab_ids[label_or_index])
            return

        needle = str(label_or_index).lower()
        for idx, tab_id in enumerate(tab_ids):
            text = str(self.notebook.tab(tab_id, "text")).lower()
            item = self._items[idx] if idx < len(self._items) else {}
            key = str(item.get("key", "")).lower()
            fallback = str(item.get("fallback", "")).lower()
            if needle in text or needle in key or needle in fallback:
                self.notebook.select(tab_id)
                return

    def refresh_labels(self) -> None:
        tab_ids = self.notebook.tabs()
        for idx, item in enumerate(self._items):
            label = _safe_t(item["key"], item.get("fallback") or item["key"])
            clean_label = _strip_leading_icon(label)
            icon = item.get("icon") or _extract_icon(label)
            if idx < len(tab_ids):
                self.notebook.tab(tab_ids[idx], text=label)
            rail = item.get("rail")
            button = item.get("button")
            if rail is not None:
                rail.configure(text=icon)
            if button is not None:
                button.configure(text=self._button_text(icon, clean_label))
        self._refresh_selection()

    def toggle_drawer(self) -> None:
        if not self.navigation_visible or self._drawer is None:
            return
        self._drawer_open = not self._drawer_open
        if self._drawer_open:
            self._drawer.pack(side="left", fill="y", before=self.notebook)
        else:
            self._drawer.pack_forget()

    def _on_notebook_changed(self, _event=None) -> None:
        tab_id = self.notebook.select()
        tabs = list(self.notebook.tabs())
        if tab_id in tabs:
            self._selected_index = tabs.index(tab_id)
        self._refresh_selection()

    def _refresh_selection(self) -> None:
        for idx, item in enumerate(self._items):
            active = idx == self._selected_index
            button = item.get("button")
            rail = item.get("rail")
            if button is not None:
                button.configure(
                    bg="#123044" if active else "#0b1726",
                    fg="#ffffff" if active else "#dbeafe",
                    highlightthickness=1 if active else 0,
                    highlightbackground=self.accent,
                )
            if rail is not None:
                rail.configure(
                    bg="#123044" if active else "#06111f",
                    fg="#ffffff" if active else "#bfdbfe",
                )

    def _button_text(self, icon: str, label: str) -> str:
        prefix = "\u2198\ufe0f  " if self.level >= 3 else ""
        return f"{prefix}{icon}  {label}"

    @staticmethod
    def _ensure_hidden_notebook_style() -> None:
        try:
            style = ttk.Style()
            style.layout("DrawerHidden.TNotebook.Tab", [])
            style.configure(
                "DrawerHidden.TNotebook",
                tabmargins=0,
                borderwidth=0,
                background="#020617",
            )
        except Exception:
            pass


def _safe_t(key: str, fallback: str = "") -> str:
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


def _extract_icon(text: str) -> str:
    first = (text or "").strip().split(maxsplit=1)[0:1]
    if first and _looks_like_icon(first[0]):
        return first[0]
    return "\u2022"


def _strip_leading_icon(text: str) -> str:
    parts = (text or "").strip().split(maxsplit=1)
    if len(parts) == 2 and _looks_like_icon(parts[0]):
        return parts[1].strip()
    return (text or "").strip()


def _looks_like_icon(token: str) -> bool:
    if not token:
        return False
    return any(ord(ch) > 9000 for ch in token) or token in {
        "\u2630",
        "\u2715",
        "\u2022",
    }
