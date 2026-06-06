"""
console_panel.py — Consola en vivo con output coloreado por agente/tipo.

Colores:
  • Agente N:     color único por número de agente
  • [ERROR]:      rojo brillante
  • [OK]:         verde
  • [ROUTER]:     azul
  • Timestamps:   gris
  • Normal:       blanco sobre fondo oscuro
"""
import tkinter as tk
from tkinter import ttk
import re
from datetime import datetime

import gui.theme as theme
import gui.i18n  as i18n


# Colores por número de agente
AGENT_COLORS = {
    "1":  "#80cbc4",  "2":  "#a5d6a7",  "3":  "#fff59d",
    "4":  "#ce93d8",  "5":  "#80deea",  "6":  "#ffcc80",
    "7":  "#ef9a9a",  "8":  "#ffe082",  "9":  "#b0bec5",
    "10": "#f48fb1",  "11": "#ff8a65",  "12": "#81d4fa",
    "13": "#a5d6a7",  "14": "#ce93d8",  "15": "#80cbc4",
}

CONSOLE_BG  = "#1e1e1e"
CONSOLE_FG  = "#d4d4d4"
TIMESTAMP_FG= "#6a9955"
ERROR_FG    = "#f44336"
OK_FG       = "#4caf50"
ROUTER_FG   = "#42a5f5"
WARN_FG     = "#ff9800"
BLUEPRINT_FG= "#ffd54f"
INFO_FG     = "#b0bec5"


class ConsolePanel(tk.Frame):
    def __init__(self, parent):
        t = theme.get()
        super().__init__(parent, bg=t["BG_MAIN"])
        self._auto_scroll = tk.BooleanVar(value=True)
        self._max_lines   = 2000
        self._line_count  = 0
        self._all_lines   = []
        self._build_ui()
        self._configure_tags()
        theme.on_change(self._apply_theme)
        i18n.on_change(self._apply_lang)

    def _build_ui(self):
        t = theme.get()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Toolbar
        self._toolbar = tk.Frame(self, bg=t["BG_CTRL"])
        self._toolbar.grid(row=0, column=0, sticky="ew", padx=5, pady=(4, 0))

        self._lbl_title = tk.Label(self._toolbar, text=i18n.t("con_title"),
                                   font=("Arial", 9, "bold"),
                                   bg=t["BG_CTRL"], fg=t["FG_TEXT"])
        self._lbl_title.pack(side="left")
        self._btn_clear = tk.Button(self._toolbar, text=i18n.t("con_clear"),
                                    command=self.limpiar,
                                    font=("Arial", 8), relief="flat",
                                    bg=t["BG_CTRL"], fg=t["FG_TEXT"],
                                    cursor="hand2", padx=6)
        self._btn_clear.pack(side="right", padx=3)
        self._chk_scroll = tk.Checkbutton(self._toolbar, text=i18n.t("con_autoscroll"),
                                          variable=self._auto_scroll,
                                          bg=t["BG_CTRL"], fg=t["FG_TEXT"],
                                          selectcolor=t["BG_CARD"],
                                          activebackground=t["BG_CTRL"])
        self._chk_scroll.pack(side="right", padx=3)

        self._lbl_filter = tk.Label(self._toolbar, text=i18n.t("con_filter"),
                                    bg=t["BG_CTRL"], fg=t["FG_MUTED"])
        self._lbl_filter.pack(side="right", padx=(10, 2))

        if not hasattr(self, "_filter_var"):
            self._filter_var = tk.StringVar()
            self._filter_var.trace_add("write", lambda *_: self._aplicar_filtro())
        ttk.Entry(self._toolbar, textvariable=self._filter_var, width=18).pack(side="right")

        # Texto
        frame_texto = tk.Frame(self, bg=t["CONSOLE_BG"])
        frame_texto.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        frame_texto.rowconfigure(0, weight=1)
        frame_texto.columnconfigure(0, weight=1)

        con_bg = theme.get()["CONSOLE_BG"]
        con_fg = theme.get()["CONSOLE_FG"]
        self.texto = tk.Text(
            frame_texto,
            bg=con_bg, fg=con_fg,
            font=("Consolas", 9), wrap="word",
            state="disabled", cursor="arrow",
            selectbackground="#264f78",
            insertbackground=con_fg,
        )
        vsb = ttk.Scrollbar(frame_texto, orient="vertical", command=self.texto.yview)
        self.texto.configure(yscrollcommand=vsb.set)
        self.texto.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        # Barra inferior: stats
        if not hasattr(self, "_status_var"):
            self._status_var = tk.StringVar(value=i18n.t("con_waiting"))
        self._lbl_status = tk.Label(self, textvariable=self._status_var,
                                    bg=t["CONSOLE_SB"], fg=t["FG_MUTED"],
                                    font=("Arial", 8), anchor="w")
        self._lbl_status.grid(row=2, column=0, sticky="ew", padx=5)

    def _configure_tags(self):
        t = self.texto
        t.tag_configure("timestamp",  foreground=TIMESTAMP_FG)
        t.tag_configure("error",      foreground=ERROR_FG, font=("Consolas", 9, "bold"))
        t.tag_configure("ok",         foreground=OK_FG)
        t.tag_configure("router",     foreground=ROUTER_FG)
        t.tag_configure("warn",       foreground=WARN_FG)
        t.tag_configure("blueprint",  foreground=BLUEPRINT_FG, font=("Consolas", 9, "bold"))
        t.tag_configure("info",       foreground=INFO_FG)
        t.tag_configure("separator",  foreground="#555555")
        for num, color in AGENT_COLORS.items():
            t.tag_configure(f"agent{num}", foreground=color)

    def agregar_linea(self, linea: str):
        """Agrega una línea al buffer y la muestra (respetando filtro)."""
        ts = datetime.now().strftime("%H:%M:%S")
        self._all_lines.append((ts, linea))
        self._line_count += 1

        # Aplicar filtro
        filtro = self._filter_var.get().lower()
        if filtro and filtro not in linea.lower():
            return

        self._renderizar_linea(ts, linea)

        if self._line_count % 100 == 0:
            self._status_var.set(
                f"{i18n.t('con_lines')}: {self._line_count} | {i18n.t('con_buffer')}: {len(self._all_lines)}"
            )

    def _renderizar_linea(self, ts: str, linea: str):
        t = self.texto
        t.configure(state="normal")

        # Limpiar si muy largo
        if float(t.index("end")) > self._max_lines + 200:
            t.delete("1.0", f"{200}.0")

        # Timestamp
        t.insert("end", f"[{ts}] ", "timestamp")

        # Detectar tipo de línea
        tag = self._detectar_tag(linea)
        t.insert("end", linea + "\n", tag)

        t.configure(state="disabled")
        if self._auto_scroll.get():
            t.see("end")

    def _detectar_tag(self, linea: str) -> str:
        l = linea.lower()
        # Agentes por número
        m = re.search(r'agente\s+(\d+)', linea, re.IGNORECASE)
        if m:
            num = m.group(1)
            if num in AGENT_COLORS:
                return f"agent{num}"
        if "[error]" in l or "error" in l[:15]:
            return "error"
        if "[ok]" in l or "completado" in l[:40]:
            return "ok"
        if "[router]" in l:
            return "router"
        if "[aviso]" in l or "aviso" in l[:15] or "warning" in l[:15]:
            return "warn"
        if "blueprint" in l or "[blueprint]" in l:
            return "blueprint"
        if "──" in linea or "═" in linea or "━" in linea:
            return "separator"
        return "info"

    def _apply_theme(self):
        t = theme.get()
        self.configure(bg=t["BG_MAIN"])
        self._toolbar.configure(bg=t["BG_CTRL"])
        self._lbl_title.configure(bg=t["BG_CTRL"], fg=t["FG_TEXT"])
        self._btn_clear.configure(bg=t["BG_CTRL"], fg=t["FG_TEXT"])
        self._chk_scroll.configure(bg=t["BG_CTRL"], fg=t["FG_TEXT"],
                                   selectcolor=t["BG_CARD"],
                                   activebackground=t["BG_CTRL"])
        self._lbl_filter.configure(bg=t["BG_CTRL"], fg=t["FG_MUTED"])
        self.texto.configure(bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"])
        self._lbl_status.configure(bg=t["CONSOLE_SB"], fg=t["FG_MUTED"])
        self._configure_tags()

    def _apply_lang(self):
        self._lbl_title.configure(text=i18n.t("con_title"))
        self._btn_clear.configure(text=i18n.t("con_clear"))
        self._chk_scroll.configure(text=i18n.t("con_autoscroll"))
        self._lbl_filter.configure(text=i18n.t("con_filter"))

    def limpiar(self):
        self.texto.configure(state="normal")
        self.texto.delete("1.0", "end")
        self.texto.configure(state="disabled")
        self._all_lines.clear()
        self._line_count = 0
        self._status_var.set(i18n.t("con_cleared"))

    def _aplicar_filtro(self):
        filtro = self._filter_var.get().lower()
        self.texto.configure(state="normal")
        self.texto.delete("1.0", "end")
        self.texto.configure(state="disabled")
        # Re-renderizar solo las que coinciden
        mostradas = self._all_lines if not filtro else [
            (ts, l) for ts, l in self._all_lines if filtro in l.lower()
        ]
        # Solo las últimas 500 para no congelar
        for ts, l in mostradas[-500:]:
            self._renderizar_linea(ts, l)
