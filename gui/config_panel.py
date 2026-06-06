"""
config_panel.py — Panel de configuración visual.

Secciones:
  1. APIs (claves secretas → van a .env)
  2. Modelo de IA (Claude model, tokens)
  3. Presupuesto
  4. Email y destinatarios
  5. Ejecución (ciclo horas, modo continuo)
  6. Seguridad (outreach manual)
"""
import tkinter as tk
from tkinter import ttk, messagebox
from gui.config_manager import ConfigManager
import gui.i18n as i18n


TOOLTIP_BG  = "#ffffe0"
SECTION_FG  = "#1a237e"
LABEL_FG    = "#333333"
ENTRY_BG    = "#ffffff"
SAVE_BG     = "#1976d2"
SAVE_FG     = "#ffffff"
WARN_FG     = "#c62828"


def _tooltip(widget, text):
    tip = None
    def enter(e):
        nonlocal tip
        x, y = widget.winfo_rootx() + 20, widget.winfo_rooty() + 20
        tip = tk.Toplevel(widget)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{x}+{y}")
        tk.Label(tip, text=text, background=TOOLTIP_BG, relief="solid",
                 borderwidth=1, font=("Arial", 9), wraplength=300).pack()
    def leave(e):
        nonlocal tip
        if tip:
            tip.destroy()
            tip = None
    widget.bind("<Enter>", enter)
    widget.bind("<Leave>", leave)


class ConfigPanel(ttk.Frame):
    def __init__(self, parent, cfg_manager: ConfigManager):
        super().__init__(parent)
        self.cfg = cfg_manager
        self._vars = {}       # tk vars por key
        self._email_list = [] # lista de strings para destinatarios
        self._build_ui()
        self._cargar_valores()

    # ── Construcción UI ──────────────────────────────────────────────────────

    def _build_ui(self):
        # Contenedor con scroll
        canvas = tk.Canvas(self, highlightthickness=0)
        vsb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self._inner = ttk.Frame(canvas)
        self._inner.columnconfigure(1, weight=1)
        canvas_window = canvas.create_window((0, 0), window=self._inner, anchor="nw")

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(canvas_window, width=canvas.winfo_width())
        self._inner.bind("<Configure>", _on_configure)
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_window, width=e.width))

        # Mouse scroll
        def _on_mousewheel(e):
            canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        row = 0

        # ── SECCIÓN: APIs ───────────────────────────────────────────────────
        row = self._seccion(i18n.t("cfg_apis"), row)
        apis = [
            ("ANTHROPIC_API_KEY",  "Anthropic (Claude)",   "Obligatoria — console.anthropic.com", True),
            ("GEMINI_API_KEY",     "Google Gemini",         "Agente 1 literatura pública", True),
            ("DEEPSEEK_API_KEY",   "DeepSeek",              "Solo Agente 7 (datos públicos ChEMBL)", True),
            ("EMAIL_PASSWORD",     "Contraseña Email Gmail","Contraseña de App, no la normal — myaccount.google.com > Seguridad", True),
            ("HF_TOKEN",           "HuggingFace Token",     "huggingface.co/settings/tokens", True),
            ("KAGGLE_USERNAME",    "Kaggle Username",       "Tu nombre de usuario en kaggle.com", False),
            ("KAGGLE_API_TOKEN",   "Kaggle API Token",      "kaggle.com → Settings → Create New Token", True),
            ("NCBI_API_KEY",       "NCBI API Key",          "Opcional — aumenta rate limit PubMed. ncbi.nlm.nih.gov/account", True),
        ]
        for key, label, tip, masked in apis:
            row = self._campo_env(key, label, tip, row, masked=masked)

        # ── SECCIÓN: Modelo IA ──────────────────────────────────────────────
        row = self._seccion(i18n.t("cfg_model"), row)
        modelos = ["claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5-20251001"]
        row = self._campo_combo("CLAUDE_MODEL", "Modelo primario", modelos, row,
                                tip="Opus=máxima calidad/costo. Sonnet=equilibrio. Haiku=mínimo costo.")
        row = self._campo_spin("CLAUDE_MAX_TOKENS", "Tokens máx respuesta", 1000, 32000, 1000, row)
        row = self._campo_spin("CLAUDE_THINKING_BUDGET", "Tokens razonamiento extendido", 1000, 20000, 1000, row,
                               tip="Más tokens = análisis más profundo pero más caro")

        # ── SECCIÓN: Presupuesto ────────────────────────────────────────────
        row = self._seccion(i18n.t("cfg_budget"), row)
        row = self._campo_float("PRESUPUESTO_MAXIMO_USD", "Máximo USD (parar aquí)", row,
                                tip="El sistema se detiene cuando el tracker local llega a este valor.\nActualizar al recargar créditos en console.anthropic.com")
        row = self._campo_float("PRESUPUESTO_ALERTA_USD", "Alerta USD (email de aviso)", row)
        row = self._campo_float("PRESUPUESTO_PITIDO_USD", "Pitido USD (aviso sonoro)", row)

        # Botón reset gasto
        btn_reset = ttk.Button(self._inner, text=i18n.t("cfg_reset_btn"),
                               command=self._resetear_gasto)
        btn_reset.grid(row=row, column=0, columnspan=3, padx=15, pady=4, sticky="w")
        _tooltip(btn_reset, "Borra gasto_acumulado.json. Úsalo cuando recargues créditos en Anthropic.")
        row += 1

        # ── SECCIÓN: Email ──────────────────────────────────────────────────
        row = self._seccion(i18n.t("cfg_email_sec"), row)
        row = self._campo_text("EMAIL_REMITENTE", "Email remitente", row,
                               tip="Cuenta Gmail desde donde se envían los reportes")
        row = self._campo_spin("SMTP_PORT", "Puerto SMTP", 25, 587, 1, row)

        # Lista de destinatarios
        tk.Label(self._inner, text=i18n.t("cfg_recipients"),
                 font=("Arial", 9), fg=LABEL_FG).grid(
            row=row, column=0, padx=(15, 5), pady=3, sticky="ne")
        frame_emails = ttk.Frame(self._inner)
        frame_emails.grid(row=row, column=1, columnspan=2, padx=5, pady=3, sticky="ew")
        frame_emails.columnconfigure(0, weight=1)
        self._emails_listbox = tk.Listbox(frame_emails, height=4, font=("Arial", 9),
                                          selectmode=tk.SINGLE)
        self._emails_listbox.grid(row=0, column=0, columnspan=3, sticky="ew", padx=(0, 5))
        self._email_entry = ttk.Entry(frame_emails, font=("Arial", 9))
        self._email_entry.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        ttk.Button(frame_emails, text=i18n.t("cfg_add"),
                   command=self._agregar_email).grid(row=1, column=1, padx=3, pady=(3, 0))
        ttk.Button(frame_emails, text=i18n.t("cfg_remove"),
                   command=self._quitar_email).grid(row=1, column=2, pady=(3, 0))
        row += 1

        # ── SECCIÓN: Ejecución ──────────────────────────────────────────────
        row = self._seccion(i18n.t("cfg_exec"), row)
        row = self._campo_spin("CICLO_HORAS", "Horas entre ciclos", 1, 72, 1, row,
                               tip="Cada cuántas horas corre un ciclo completo (todos los agentes)")
        row = self._campo_spin("EMAIL_HORAS", "Horas entre reportes email", 1, 72, 1, row)
        row = self._campo_spin("MAX_ARTICULOS_PUBMED", "Artículos PubMed por búsqueda", 10, 500, 10, row)

        # ── SECCIÓN: Seguridad ──────────────────────────────────────────────
        row = self._seccion(i18n.t("cfg_security"), row)
        var_outreach = tk.BooleanVar()
        self._vars["OUTREACH_MODO_MANUAL"] = var_outreach
        cb = ttk.Checkbutton(
            self._inner,
            text=i18n.t("cfg_outreach_cb"),
            variable=var_outreach
        )
        cb.grid(row=row, column=0, columnspan=3, padx=15, pady=4, sticky="w")
        _tooltip(cb, "TRUE = los emails se preparan pero NO se envían solos.\nFALSE = envío automático (NO usar sin patente provisional SENADI).")
        row += 1

        # ── BOTÓN GUARDAR ────────────────────────────────────────────────────
        ttk.Separator(self._inner).grid(row=row, column=0, columnspan=3,
                                         sticky="ew", padx=10, pady=8)
        row += 1
        btn_save = tk.Button(self._inner, text=i18n.t("cfg_save"),
                             command=self._guardar,
                             bg=SAVE_BG, fg=SAVE_FG,
                             font=("Arial", 10, "bold"),
                             relief="flat", padx=20, pady=8, cursor="hand2")
        btn_save.grid(row=row, column=0, columnspan=3, padx=15, pady=10)
        row += 1

        nota = tk.Label(self._inner,
            text=i18n.t("cfg_note"),
            font=("Arial", 8), fg="#777", justify="center")
        nota.grid(row=row, column=0, columnspan=3, padx=15, pady=(0, 15))

    # ── Helpers de construcción ───────────────────────────────────────────────

    def _seccion(self, titulo, row):
        """Cabecera de sección."""
        tk.Label(self._inner, text=titulo,
                 font=("Arial", 10, "bold"), fg=SECTION_FG,
                 anchor="w").grid(
            row=row, column=0, columnspan=3, padx=10, pady=(14, 2), sticky="ew"
        )
        ttk.Separator(self._inner, orient="horizontal").grid(
            row=row+1, column=0, columnspan=3, sticky="ew", padx=10, pady=(0, 4)
        )
        return row + 2

    def _campo_env(self, key, label, tip, row, masked=False):
        """Campo de texto → se guarda en .env."""
        tk.Label(self._inner, text=label, font=("Arial", 9), fg=LABEL_FG).grid(
            row=row, column=0, padx=(15, 5), pady=3, sticky="e")
        var = tk.StringVar()
        self._vars[key] = var
        show = "•" if masked else ""
        entry = ttk.Entry(self._inner, textvariable=var, show=show, font=("Arial", 9))
        entry.grid(row=row, column=1, padx=5, pady=3, sticky="ew")
        # Toggle show/hide para campos masked
        if masked:
            visible = [False]
            def _toggle():
                visible[0] = not visible[0]
                entry.config(show="" if visible[0] else "•")
                btn_eye.config(text="🙈" if visible[0] else "👁")
            btn_eye = tk.Button(self._inner, text="👁", font=("Arial", 9),
                                command=_toggle, relief="flat", cursor="hand2")
            btn_eye.grid(row=row, column=2, padx=(0, 10))
        if tip:
            _tooltip(entry, tip)
        return row + 1

    def _campo_text(self, key, label, row, tip=""):
        tk.Label(self._inner, text=label, font=("Arial", 9), fg=LABEL_FG).grid(
            row=row, column=0, padx=(15, 5), pady=3, sticky="e")
        var = tk.StringVar()
        self._vars[key] = var
        e = ttk.Entry(self._inner, textvariable=var, font=("Arial", 9))
        e.grid(row=row, column=1, columnspan=2, padx=5, pady=3, sticky="ew")
        if tip:
            _tooltip(e, tip)
        return row + 1

    def _campo_combo(self, key, label, values, row, tip=""):
        tk.Label(self._inner, text=label, font=("Arial", 9), fg=LABEL_FG).grid(
            row=row, column=0, padx=(15, 5), pady=3, sticky="e")
        var = tk.StringVar()
        self._vars[key] = var
        cb = ttk.Combobox(self._inner, textvariable=var, values=values,
                          state="readonly", font=("Arial", 9))
        cb.grid(row=row, column=1, columnspan=2, padx=5, pady=3, sticky="ew")
        if tip:
            _tooltip(cb, tip)
        return row + 1

    def _campo_spin(self, key, label, from_, to_, incr, row, tip=""):
        tk.Label(self._inner, text=label, font=("Arial", 9), fg=LABEL_FG).grid(
            row=row, column=0, padx=(15, 5), pady=3, sticky="e")
        var = tk.StringVar()
        self._vars[key] = var
        spin = ttk.Spinbox(self._inner, from_=from_, to=to_, increment=incr,
                           textvariable=var, width=10, font=("Arial", 9))
        spin.grid(row=row, column=1, padx=5, pady=3, sticky="w")
        if tip:
            _tooltip(spin, tip)
        return row + 1

    def _campo_float(self, key, label, row, tip=""):
        tk.Label(self._inner, text=label, font=("Arial", 9), fg=LABEL_FG).grid(
            row=row, column=0, padx=(15, 5), pady=3, sticky="e")
        var = tk.StringVar()
        self._vars[key] = var
        e = ttk.Entry(self._inner, textvariable=var, width=12, font=("Arial", 9))
        e.grid(row=row, column=1, padx=5, pady=3, sticky="w")
        if tip:
            _tooltip(e, tip)
        return row + 1

    # ── Email list ────────────────────────────────────────────────────────────

    def _agregar_email(self):
        email = self._email_entry.get().strip()
        if email and "@" in email and email not in self._email_list:
            self._email_list.append(email)
            self._emails_listbox.insert(tk.END, email)
            self._email_entry.delete(0, tk.END)

    def _quitar_email(self):
        sel = self._emails_listbox.curselection()
        if sel:
            idx = sel[0]
            self._emails_listbox.delete(idx)
            del self._email_list[idx]

    # ── Carga de valores ──────────────────────────────────────────────────────

    def _cargar_valores(self):
        env = self.cfg.leer_env()
        cfg = self.cfg.leer_config()

        # Env vars
        for key in ["ANTHROPIC_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY",
                    "EMAIL_PASSWORD", "HF_TOKEN", "KAGGLE_USERNAME",
                    "KAGGLE_API_TOKEN", "NCBI_API_KEY"]:
            if key in self._vars and key in env:
                self._vars[key].set(env[key])

        # Config vars
        for key in ["CICLO_HORAS", "EMAIL_HORAS", "MAX_ARTICULOS_PUBMED",
                    "PRESUPUESTO_MAXIMO_USD", "PRESUPUESTO_ALERTA_USD",
                    "PRESUPUESTO_PITIDO_USD", "CLAUDE_MODEL", "CLAUDE_MAX_TOKENS",
                    "CLAUDE_THINKING_BUDGET", "SMTP_PORT"]:
            if key in self._vars and key in cfg:
                self._vars[key].set(cfg[key])

        if "EMAIL_REMITENTE" in self._vars:
            self._vars["EMAIL_REMITENTE"].set(
                env.get("EMAIL_REMITENTE", cfg.get("EMAIL_REMITENTE", ""))
            )

        # Outreach boolean
        outreach_val = cfg.get("OUTREACH_MODO_MANUAL", "True")
        if "OUTREACH_MODO_MANUAL" in self._vars:
            self._vars["OUTREACH_MODO_MANUAL"].set(outreach_val == "True")

        # Emails destinatarios
        self._email_list = list(cfg.get("EMAIL_DESTINATARIOS", []))
        self._emails_listbox.delete(0, tk.END)
        for em in self._email_list:
            self._emails_listbox.insert(tk.END, em)

    # ── Guardar ───────────────────────────────────────────────────────────────

    def _guardar(self):
        try:
            # .env
            env_cambios = {}
            for key in ["ANTHROPIC_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY",
                        "EMAIL_PASSWORD", "HF_TOKEN", "KAGGLE_USERNAME",
                        "KAGGLE_API_TOKEN", "NCBI_API_KEY"]:
                val = self._vars.get(key, tk.StringVar()).get().strip()
                if val:
                    env_cambios[key] = val
            remitente = self._vars.get("EMAIL_REMITENTE", tk.StringVar()).get().strip()
            if remitente:
                env_cambios["EMAIL_REMITENTE"] = remitente

            if env_cambios:
                self.cfg.escribir_env(env_cambios)

            # config.py
            cfg_cambios = {}
            for key in ["CICLO_HORAS", "EMAIL_HORAS", "MAX_ARTICULOS_PUBMED",
                        "PRESUPUESTO_MAXIMO_USD", "PRESUPUESTO_ALERTA_USD",
                        "PRESUPUESTO_PITIDO_USD", "CLAUDE_MAX_TOKENS",
                        "CLAUDE_THINKING_BUDGET", "SMTP_PORT"]:
                val = self._vars.get(key, tk.StringVar()).get().strip()
                if val:
                    cfg_cambios[key] = val

            model_val = self._vars.get("CLAUDE_MODEL", tk.StringVar()).get()
            if model_val:
                cfg_cambios["CLAUDE_MODEL"] = model_val

            outreach = self._vars.get("OUTREACH_MODO_MANUAL", tk.BooleanVar()).get()
            cfg_cambios["OUTREACH_MODO_MANUAL"] = "True" if outreach else "False"

            if self._email_list:
                cfg_cambios["EMAIL_DESTINATARIOS"] = self._email_list

            if cfg_cambios:
                self.cfg.escribir_config(cfg_cambios)

            messagebox.showinfo(i18n.t("cfg_saved_title"), i18n.t("cfg_saved_ok"))
        except Exception as e:
            messagebox.showerror(i18n.t("cfg_err_title"), str(e))

    def _resetear_gasto(self):
        if messagebox.askyesno(i18n.t("cfg_reset_title"), i18n.t("cfg_reset_q")):
            self.cfg.resetear_gasto()
            messagebox.showinfo(i18n.t("cfg_reset_ok"), i18n.t("cfg_reset_done"))
