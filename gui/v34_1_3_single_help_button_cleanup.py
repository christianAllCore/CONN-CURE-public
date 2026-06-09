# -*- coding: utf-8 -*-
"""V34.1.3 — Single visible contextual help button cleanup.

Fixes the "varicela" problem:
- Removes duplicated injected help buttons from V34/V34.1/V34.1.1/V34.1.2.
- Keeps/creates only one contextual "❔ Ayuda / ❔ Help" button per real screen header.
- Uses strict header title matching, not broad words like "Procesos" or "Ayuda".

UX/documentation only. Does not touch engines, gates, scoring, LAB_READY or multiagente_conn.
"""
from __future__ import annotations

import tkinter as tk
from typing import Any

try:
    from gui import i18n  # type: ignore
except Exception:
    class _I:
        def is_english(self) -> bool:
            return False
    i18n = _I()  # type: ignore

_PATCHED = False

HELP_BG = "#f59e0b"
HELP_FG = "#111827"

# Strict real screen headers only.
# Do NOT use generic patterns like "Ayuda", "Procesos", "Seguridad" alone.
HEADER_TO_KEY = [
    ("Centro de Ruta CONN-CURE", "route_main"),
    ("APA Big Data Model", "big_data"),
    ("CURE PATH FINDER", "cure_path"),
    ("V33 Evidencia & Siguiente Frente", "evidence_v33"),
    ("V33 Evidence", "evidence_v33"),
    ("Centro de Procesos CONN-CURE", "process_center"),
    ("Resultados / paquete experto", "results"),
    ("Results", "results"),
    ("Candidate Factory", "candidates"),
    ("Candidatos", "candidates"),
    ("Safety / gates", "safety"),
    ("Seguridad / gates", "safety"),
    ("Expertos / outreach", "experts"),
    ("Experts / outreach", "experts"),
    ("IP / trazabilidad", "ip"),
    ("IP / traceability", "ip"),
]


def is_en() -> bool:
    try:
        return bool(i18n.is_english())
    except Exception:
        return False


def label() -> str:
    return "❔ Help" if is_en() else "❔ Ayuda"


def is_help_button(widget: tk.Widget) -> bool:
    if not isinstance(widget, tk.Button):
        return False
    try:
        txt = str(widget.cget("text") or "").strip().lower()
    except Exception:
        return False
    # Only remove injected help buttons, not the sidebar item "Ayuda" without icon.
    return (
        txt.startswith("❔")
        or "v34" in txt
        or txt in ("help center visual", "centro de ayuda visual")
        or txt.startswith("? ayuda")
        or txt.startswith("? help")
    )


def detect_key_from_label(text: str) -> str | None:
    clean = (text or "").strip().lower()
    if not clean:
        return None
    for pattern, key in HEADER_TO_KEY:
        if pattern.lower() in clean:
            return key
    return None


def open_context_help(owner: tk.Widget, key: str) -> None:
    # Prefer the latest authoritative modal if installed.
    try:
        from gui.v34_1_2_authoritative_screen_help import open_help  # type: ignore
        open_help(owner, key)
        return
    except Exception:
        pass

    # Fallback to deep help if present.
    try:
        from gui.v34_deep_help_system import open_deep_help  # type: ignore
        open_deep_help(owner, key)
        return
    except Exception:
        pass

    # Minimal fallback, only if the modal files are not present.
    win = tk.Toplevel(owner)
    win.title(label())
    title = "Contextual help" if is_en() else "Ayuda contextual"
    msg = (
        f"{title}\n\nScreen key: {key}\n\n"
        + ("This is a GUI/documentation helper. It does not change scientific engines, gates, scoring or LAB_READY."
           if is_en()
           else "Esta es ayuda de interfaz/documentación. No cambia motores científicos, gates, scoring ni LAB_READY.")
    )
    tk.Label(win, text=msg, justify="left", padx=18, pady=18, wraplength=560).pack(fill="both", expand=True)


def destroy_old_help_buttons(root: tk.Widget) -> None:
    try:
        children = list(root.winfo_children())
    except Exception:
        return

    for child in children:
        try:
            if is_help_button(child) and not getattr(child, "_v3413_keep", False):
                try:
                    child.destroy()
                    continue
                except Exception:
                    pass
        except Exception:
            pass
        destroy_old_help_buttons(child)


def header_has_keep_button(header: tk.Widget) -> tk.Button | None:
    try:
        for ch in header.winfo_children():
            if isinstance(ch, tk.Button) and getattr(ch, "_v3413_keep", False):
                return ch
    except Exception:
        pass
    return None


def remove_help_buttons_inside_header(header: tk.Widget) -> None:
    try:
        for ch in list(header.winfo_children()):
            if isinstance(ch, tk.Button) and is_help_button(ch) and not getattr(ch, "_v3413_keep", False):
                try:
                    ch.destroy()
                except Exception:
                    pass
    except Exception:
        pass


def add_single_button_to_header(header: tk.Widget, key: str) -> None:
    if header is None:
        return

    remove_help_buttons_inside_header(header)

    existing = header_has_keep_button(header)
    if existing is not None:
        try:
            existing.configure(text=label(), command=lambda h=header, k=key: open_context_help(h, k))
        except Exception:
            pass
        return

    try:
        btn = tk.Button(
            header,
            text=label(),
            command=lambda h=header, k=key: open_context_help(h, k),
            bg=HELP_BG,
            fg=HELP_FG,
            activebackground="#fbbf24",
            activeforeground=HELP_FG,
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
            bd=0,
        )
        setattr(btn, "_v3413_keep", True)
        setattr(header, "_v3413_screen_key", key)

        # Use the header's real geometry manager. Prefer pack unless children use grid only.
        managers = []
        try:
            managers = [c.winfo_manager() for c in header.winfo_children() if c is not btn]
        except Exception:
            managers = []

        if "grid" in managers and "pack" not in managers:
            try:
                header.grid_columnconfigure(98, weight=1)
                btn.grid(row=0, column=99, sticky="e", padx=10, pady=5)
            except Exception:
                btn.pack(side="right", padx=10, pady=5)
        else:
            btn.pack(side="right", padx=10, pady=5)
    except Exception:
        pass


def scan_real_headers(root: tk.Widget) -> None:
    try:
        children = list(root.winfo_children())
    except Exception:
        return

    for child in children:
        try:
            txt = ""
            if isinstance(child, tk.Label):
                txt = str(child.cget("text") or "")
            key = detect_key_from_label(txt)
            if key:
                add_single_button_to_header(child.master, key)
        except Exception:
            pass
        scan_real_headers(child)


def refresh_kept_button_labels(root: tk.Widget) -> None:
    try:
        children = list(root.winfo_children())
    except Exception:
        return
    for child in children:
        try:
            if isinstance(child, tk.Button) and getattr(child, "_v3413_keep", False):
                child.configure(text=label())
        except Exception:
            pass
        refresh_kept_button_labels(child)


def maintenance(root: tk.Widget) -> None:
    """Continuous cleanup because older V34 patches may reinject duplicated buttons."""
    try:
        destroy_old_help_buttons(root)
        scan_real_headers(root)
        refresh_kept_button_labels(root)
    except Exception:
        pass
    try:
        root.after(1000, lambda: maintenance(root))
    except Exception:
        pass


def apply_v34_1_3_single_help_button_cleanup(MainWindow: Any) -> None:
    global _PATCHED
    if _PATCHED or getattr(MainWindow, "_v3413_single_help_cleanup", False):
        return
    _PATCHED = True

    old_build = MainWindow._build_ui
    old_lang = getattr(MainWindow, "_apply_lang", None)

    def build(self: Any) -> None:
        old_build(self)
        try:
            maintenance(self.root)
        except Exception:
            pass

    def apply_lang(self: Any) -> None:
        if callable(old_lang):
            old_lang(self)
        try:
            maintenance(self.root)
        except Exception:
            pass

    MainWindow._build_ui = build
    if callable(old_lang):
        MainWindow._apply_lang = apply_lang
    MainWindow._v3413_single_help_cleanup = True
