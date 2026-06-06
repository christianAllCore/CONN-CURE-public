"""
theme.py — Gestor de temas (Light / Dark) para CONN-CURE GUI.

Uso:
    import gui.theme as theme
    t = theme.get()        # dict con colores actuales
    theme.toggle()         # cambia entre light/dark
    theme.on_change(cb)    # registra callback para repaints
    theme.apply_ttk(style) # aplica estilo ttk global
"""
from tkinter import ttk

# ── Paletas ──────────────────────────────────────────────────────────────────

LIGHT: dict = {
    "name":        "light",
    "BG_MAIN":     "#f5f5f5",
    "BG_CARD":     "#ffffff",
    "BG_HDR":      "#1a237e",
    "BG_CTRL":     "#e8eaf6",
    "BG_CTRL2":    "#d0d4f0",
    "BG_SB":       "#e0e0e0",
    "FG_HDR":      "#ffffff",
    "FG_HDR2":     "#90caf9",
    "FG_TEXT":     "#333333",
    "FG_MAIN":     "#333333",   # alias de FG_TEXT (compatibilidad)
    "FG_MUTED":    "#777777",
    "FG_BORDER":   "#e0e0e0",
    "SCORE_FG":    "#1b5e20",
    "SCORE_BAR_BG":"#e8f5e9",
    "DIM_BG":      "#e0e0e0",
    "RACE_BG":     "#e8eaf6",
    "RACE_BORDER": "#c5cae9",
    "FINDINGS_BG": "#fafafa",
    "CONSOLE_BG":  "#1e1e1e",
    "CONSOLE_FG":  "#d4d4d4",
    "CONSOLE_SB":  "#2d2d2d",
    "TOOLTIP_BG":  "#fffde7",
    "TOOLTIP_FG":  "#333333",
    "BTN_START":   {"bg":"#2e7d32","fg":"white","activebackground":"#1b5e20"},
    "BTN_STOP":    {"bg":"#c62828","fg":"white","activebackground":"#b71c1c"},
    "BTN_ONE":     {"bg":"#1565c0","fg":"white","activebackground":"#0d47a1"},
    "BTN_NEW":     {"bg":"#e65100","fg":"white","activebackground":"#bf360c"},
    "BTN_TOGGLE":  {"bg":"#37474f","fg":"white","activebackground":"#263238"},
}

DARK: dict = {
    "name":        "dark",
    "BG_MAIN":     "#121212",
    "BG_CARD":     "#1e1e1e",
    "BG_HDR":      "#0a0a2e",
    "BG_CTRL":     "#1a1a2e",
    "BG_CTRL2":    "#252540",
    "BG_SB":       "#1a1a1a",
    "FG_HDR":      "#e0e0e0",
    "FG_HDR2":     "#64b5f6",
    "FG_TEXT":     "#e0e0e0",
    "FG_MAIN":     "#e0e0e0",   # alias de FG_TEXT (compatibilidad)
    "FG_MUTED":    "#888888",
    "FG_BORDER":   "#333333",
    "SCORE_FG":    "#66bb6a",
    "SCORE_BAR_BG":"#1a2a1a",
    "DIM_BG":      "#2a2a2a",
    "RACE_BG":     "#1a1a2e",
    "RACE_BORDER": "#333366",
    "FINDINGS_BG": "#161616",
    "CONSOLE_BG":  "#0d0d0d",
    "CONSOLE_FG":  "#d4d4d4",
    "CONSOLE_SB":  "#111111",
    "TOOLTIP_BG":  "#2d2d2d",
    "TOOLTIP_FG":  "#e0e0e0",
    "BTN_START":   {"bg":"#1b5e20","fg":"#e0e0e0","activebackground":"#2e7d32"},
    "BTN_STOP":    {"bg":"#7f0000","fg":"#e0e0e0","activebackground":"#c62828"},
    "BTN_ONE":     {"bg":"#0d47a1","fg":"#e0e0e0","activebackground":"#1565c0"},
    "BTN_NEW":     {"bg":"#bf360c","fg":"#e0e0e0","activebackground":"#e65100"},
    "BTN_TOGGLE":  {"bg":"#546e7a","fg":"white",  "activebackground":"#37474f"},
}

# ── Estado global ─────────────────────────────────────────────────────────────

_current: dict = LIGHT
_listeners: list = []


def get() -> dict:
    return _current


def is_dark() -> bool:
    return _current["name"] == "dark"


def toggle():
    global _current
    _current = DARK if _current["name"] == "light" else LIGHT
    for cb in list(_listeners):
        try:
            cb()
        except Exception:
            pass


def on_change(callback):
    if callback not in _listeners:
        _listeners.append(callback)


def apply_ttk(style: ttk.Style):
    t = _current
    style.configure("TFrame",        background=t["BG_MAIN"])
    style.configure("TLabelframe",   background=t["BG_CARD"],
                    foreground=t["FG_TEXT"])
    style.configure("TNotebook",     background=t["BG_MAIN"])
    style.configure("TNotebook.Tab", font=("Arial", 9, "bold"), padding=[12, 6],
                    background=t["BG_CTRL"], foreground=t["FG_TEXT"])
    style.map("TNotebook.Tab",
              background=[("selected", t["BG_HDR"])],
              foreground=[("selected", t["FG_HDR"])])
    style.configure("Status.TLabel", background=t["BG_SB"], font=("Arial", 9),
                    foreground=t["FG_MUTED"])
    style.configure("TLabel",        background=t["BG_MAIN"], foreground=t["FG_TEXT"])
    style.configure("TCheckbutton",  background=t["BG_CTRL"], foreground=t["FG_TEXT"])
    style.configure("TRadiobutton",  background=t["BG_CTRL"], foreground=t["FG_TEXT"])
    style.configure("TEntry",        fieldbackground=t["BG_CARD"], foreground=t["FG_TEXT"])
    style.configure("TButton",       background=t["BG_CTRL"], foreground=t["FG_TEXT"])
    style.configure("TSeparator",    background=t["FG_MUTED"])
    style.configure("Treeview",
                    background=t["BG_CARD"],
                    fieldbackground=t["BG_CARD"],
                    foreground=t["FG_TEXT"],
                    rowheight=22,
                    bordercolor=t["FG_BORDER"],
                    lightcolor=t["FG_BORDER"],
                    darkcolor=t["FG_BORDER"])
    style.configure("Treeview.Heading",
                    background=t["BG_CTRL"],
                    foreground=t["FG_TEXT"],
                    relief="flat")
    style.map("Treeview",
              background=[("selected", t["BG_HDR"])],
              foreground=[("selected", t["FG_HDR"])])
