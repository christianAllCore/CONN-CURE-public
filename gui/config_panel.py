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


def _tooltip(widget, key):
    """Tooltip BILINGUE: resuelve la clave i18n en el momento del hover, asi cambia
    de idioma sin re-bindear. Acepta una clave i18n o un literal (fallback)."""
    tip = None
    def enter(e):
        nonlocal tip
        x, y = widget.winfo_rootx() + 20, widget.winfo_rooty() + 20
        tip = tk.Toplevel(widget)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{x}+{y}")
        tk.Label(tip, text=i18n.t(key), background=TOOLTIP_BG, relief="solid",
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
        self._i18n_labels = []   # [(widget, i18n_key)] -> re-traducir en apply_lang
        self._i18n_buttons = []  # [(widget, i18n_key)]
        self._wf_vars = {}       # tk vars de los parametros de workflow (JSON)
        self._build_ui()
        self._cargar_valores()
        self._cargar_workflow()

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

        # ── Barra de ayuda (bilingue) ───────────────────────────────────────
        help_bar = ttk.Frame(self._inner)
        help_bar.grid(row=row, column=0, columnspan=3, sticky="e", padx=10, pady=(6, 0))
        self._help_btn = tk.Button(help_bar, text=i18n.t("cfg_help_btn"),
                                   command=self.show_help, bg="#1e293b", fg="#ffffff",
                                   relief="flat", cursor="hand2",
                                   font=("Arial", 9, "bold"))
        self._help_btn.pack(side="right")
        row += 1

        # ── SECCIÓN: APIs ───────────────────────────────────────────────────
        row = self._seccion("cfg_apis", row)
        apis = [
            ("ANTHROPIC_API_KEY",  "cfg_lbl_anthropic",    "cfg_tip_anthropic", True),
            ("GEMINI_API_KEY",     "cfg_lbl_gemini",       "cfg_tip_gemini", True),
            ("DEEPSEEK_API_KEY",   "cfg_lbl_deepseek",     "cfg_tip_deepseek", True),
            ("EMAIL_PASSWORD",     "cfg_lbl_emailpass",    "cfg_tip_emailpass", True),
            ("HF_TOKEN",           "cfg_lbl_hf",           "cfg_tip_hf", True),
            ("KAGGLE_USERNAME",    "cfg_lbl_kaggle_user",  "cfg_tip_kaggle_user", False),
            ("KAGGLE_API_TOKEN",   "cfg_lbl_kaggle_token", "cfg_tip_kaggle_token", True),
            ("NCBI_API_KEY",       "cfg_lbl_ncbi",         "cfg_tip_ncbi", True),
        ]
        for key, label_key, tip_key, masked in apis:
            row = self._campo_env(key, label_key, tip_key, row, masked=masked)

        # ── SECCIÓN: Modelo IA ──────────────────────────────────────────────
        row = self._seccion("cfg_model", row)
        modelos = ["claude-opus-4-7", "claude-sonnet-4-6", "claude-haiku-4-5-20251001"]
        row = self._campo_combo("CLAUDE_MODEL", "cfg_lbl_model", modelos, row,
                                tip_key="cfg_tip_model")
        row = self._campo_spin("CLAUDE_MAX_TOKENS", "cfg_lbl_maxtokens", 1000, 32000, 1000, row)
        row = self._campo_spin("CLAUDE_THINKING_BUDGET", "cfg_lbl_thinking", 1000, 20000, 1000, row,
                               tip_key="cfg_tip_thinking")

        # ── SECCIÓN: Presupuesto ────────────────────────────────────────────
        row = self._seccion("cfg_budget", row)
        row = self._campo_float("PRESUPUESTO_MAXIMO_USD", "cfg_lbl_budget_max", row,
                                tip_key="cfg_tip_budget_max")
        row = self._campo_float("PRESUPUESTO_ALERTA_USD", "cfg_lbl_budget_alert", row)
        row = self._campo_float("PRESUPUESTO_PITIDO_USD", "cfg_lbl_budget_beep", row)

        # Botón reset gasto
        btn_reset = ttk.Button(self._inner, text=i18n.t("cfg_reset_btn"),
                               command=self._resetear_gasto)
        btn_reset.grid(row=row, column=0, columnspan=3, padx=15, pady=4, sticky="w")
        _tooltip(btn_reset, "cfg_tip_reset")
        self._i18n_buttons.append((btn_reset, "cfg_reset_btn"))
        row += 1

        # ── SECCIÓN: Email ──────────────────────────────────────────────────
        row = self._seccion("cfg_email_sec", row)
        row = self._campo_text("EMAIL_REMITENTE", "cfg_lbl_sender", row,
                               tip_key="cfg_tip_sender")
        row = self._campo_spin("SMTP_PORT", "cfg_lbl_smtp", 25, 587, 1, row)

        # Lista de destinatarios
        lbl_recip = tk.Label(self._inner, text=i18n.t("cfg_recipients"),
                             font=("Arial", 9), fg=LABEL_FG)
        lbl_recip.grid(row=row, column=0, padx=(15, 5), pady=3, sticky="ne")
        self._i18n_labels.append((lbl_recip, "cfg_recipients"))
        frame_emails = ttk.Frame(self._inner)
        frame_emails.grid(row=row, column=1, columnspan=2, padx=5, pady=3, sticky="ew")
        frame_emails.columnconfigure(0, weight=1)
        self._emails_listbox = tk.Listbox(frame_emails, height=4, font=("Arial", 9),
                                          selectmode=tk.SINGLE)
        self._emails_listbox.grid(row=0, column=0, columnspan=3, sticky="ew", padx=(0, 5))
        self._email_entry = ttk.Entry(frame_emails, font=("Arial", 9))
        self._email_entry.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        btn_add = ttk.Button(frame_emails, text=i18n.t("cfg_add"), command=self._agregar_email)
        btn_add.grid(row=1, column=1, padx=3, pady=(3, 0))
        self._i18n_buttons.append((btn_add, "cfg_add"))
        btn_rm = ttk.Button(frame_emails, text=i18n.t("cfg_remove"), command=self._quitar_email)
        btn_rm.grid(row=1, column=2, pady=(3, 0))
        self._i18n_buttons.append((btn_rm, "cfg_remove"))
        row += 1

        # ── SECCIÓN: Ejecución ──────────────────────────────────────────────
        row = self._seccion("cfg_exec", row)
        row = self._campo_spin("CICLO_HORAS", "cfg_lbl_cycle_hours", 1, 72, 1, row,
                               tip_key="cfg_tip_cycle_hours")
        row = self._campo_spin("EMAIL_HORAS", "cfg_lbl_email_hours", 1, 72, 1, row)
        row = self._campo_spin("MAX_ARTICULOS_PUBMED", "cfg_lbl_pubmed", 10, 500, 10, row)

        # ── SECCIÓN: Seguridad ──────────────────────────────────────────────
        row = self._seccion("cfg_security", row)
        var_outreach = tk.BooleanVar()
        self._vars["OUTREACH_MODO_MANUAL"] = var_outreach
        cb = ttk.Checkbutton(
            self._inner,
            text=i18n.t("cfg_outreach_cb"),
            variable=var_outreach
        )
        cb.grid(row=row, column=0, columnspan=3, padx=15, pady=4, sticky="w")
        _tooltip(cb, "cfg_tip_outreach")
        self._i18n_buttons.append((cb, "cfg_outreach_cb"))
        row += 1

        # ── SECCIÓN: Workflow de descubrimiento (agentes, JSON configurable) ──
        row = self._build_workflow_section(row)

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
        self._i18n_buttons.append((btn_save, "cfg_save"))
        row += 1

        nota = tk.Label(self._inner,
            text=i18n.t("cfg_note"),
            font=("Arial", 8), fg="#777", justify="center")
        nota.grid(row=row, column=0, columnspan=3, padx=15, pady=(0, 15))
        self._i18n_labels.append((nota, "cfg_note"))

    # ── Helpers de construcción ───────────────────────────────────────────────

    def _mk_label(self, label_key, row, sticky="e"):
        lbl = tk.Label(self._inner, text=i18n.t(label_key), font=("Arial", 9), fg=LABEL_FG)
        lbl.grid(row=row, column=0, padx=(15, 5), pady=3, sticky=sticky)
        self._i18n_labels.append((lbl, label_key))
        return lbl

    def _seccion(self, titulo_key, row):
        """Cabecera de sección (i18n)."""
        lbl = tk.Label(self._inner, text=i18n.t(titulo_key),
                       font=("Arial", 10, "bold"), fg=SECTION_FG, anchor="w")
        lbl.grid(row=row, column=0, columnspan=3, padx=10, pady=(14, 2), sticky="ew")
        self._i18n_labels.append((lbl, titulo_key))
        ttk.Separator(self._inner, orient="horizontal").grid(
            row=row+1, column=0, columnspan=3, sticky="ew", padx=10, pady=(0, 4)
        )
        return row + 2

    def _campo_env(self, key, label_key, tip_key, row, masked=False):
        """Campo de texto → se guarda en .env."""
        self._mk_label(label_key, row)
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
        if tip_key:
            _tooltip(entry, tip_key)
        return row + 1

    def _campo_text(self, key, label_key, row, tip_key=""):
        self._mk_label(label_key, row)
        var = tk.StringVar()
        self._vars[key] = var
        e = ttk.Entry(self._inner, textvariable=var, font=("Arial", 9))
        e.grid(row=row, column=1, columnspan=2, padx=5, pady=3, sticky="ew")
        if tip_key:
            _tooltip(e, tip_key)
        return row + 1

    def _campo_combo(self, key, label_key, values, row, tip_key=""):
        self._mk_label(label_key, row)
        var = tk.StringVar()
        self._vars[key] = var
        cb = ttk.Combobox(self._inner, textvariable=var, values=values,
                          state="readonly", font=("Arial", 9))
        cb.grid(row=row, column=1, columnspan=2, padx=5, pady=3, sticky="ew")
        if tip_key:
            _tooltip(cb, tip_key)
        return row + 1

    def _campo_spin(self, key, label_key, from_, to_, incr, row, tip_key=""):
        self._mk_label(label_key, row)
        var = tk.StringVar()
        self._vars[key] = var
        spin = ttk.Spinbox(self._inner, from_=from_, to=to_, increment=incr,
                           textvariable=var, width=10, font=("Arial", 9))
        spin.grid(row=row, column=1, padx=5, pady=3, sticky="w")
        if tip_key:
            _tooltip(spin, tip_key)
        return row + 1

    def _campo_float(self, key, label_key, row, tip_key=""):
        self._mk_label(label_key, row)
        var = tk.StringVar()
        self._vars[key] = var
        e = ttk.Entry(self._inner, textvariable=var, width=12, font=("Arial", 9))
        e.grid(row=row, column=1, padx=5, pady=3, sticky="w")
        if tip_key:
            _tooltip(e, tip_key)
        return row + 1

    # ── i18n ────────────────────────────────────────────────────────────────

    def show_help(self):
        top = tk.Toplevel(self)
        top.title(i18n.t("cfg_help_title"))
        top.configure(bg="#0b1220")
        top.geometry("680x460")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                    font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=vsb.set)
        t.insert("end", i18n.t("cfg_help_en") if i18n.is_english() else i18n.t("cfg_help_es"))
        t.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    def apply_lang(self):
        try:
            self._help_btn.configure(text=i18n.t("cfg_help_btn"))
        except Exception:
            pass
        for lbl, key in self._i18n_labels:
            try:
                lbl.configure(text=i18n.t(key))
            except Exception:
                pass
        for btn, key in self._i18n_buttons:
            try:
                btn.configure(text=i18n.t(key))
            except Exception:
                pass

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

    # ── Workflow de descubrimiento (parametros de agentes, JSON) ───────────────

    def _build_workflow_section(self, row):
        """Sección editable de los parámetros de los agentes (workflow_config.json).
        Independiente del config legacy: guarda/restaura JSON con validación."""
        row = self._seccion("cfg_wf_section", row)
        # (key_json, label_key, tip_key, (from,to,incr) o None=entry float)
        specs = [
            ("genome_wide_top_n", "cfg_wf_topn", "cfg_wf_tip_topn", (10, 2000, 10)),
            ("genome_wide_min_abs_corr", "cfg_wf_mincorr", "cfg_wf_tip_mincorr", None),
            ("genome_wide_fdr_alpha", "cfg_wf_fdr", "cfg_wf_tip_fdr", None),
            ("cross_dataset_flat", "cfg_wf_flat", "cfg_wf_tip_flat", None),
            ("convergence_coexpr_threshold", "cfg_wf_coexpr", "cfg_wf_tip_coexpr", (0, 100, 1)),
        ]
        for key, label_key, tip_key, spin in specs:
            self._mk_label(label_key, row)
            var = tk.StringVar()
            self._wf_vars[key] = var
            if spin:
                w = ttk.Spinbox(self._inner, from_=spin[0], to=spin[1], increment=spin[2],
                                textvariable=var, width=10, font=("Arial", 9))
            else:
                w = ttk.Entry(self._inner, textvariable=var, width=12, font=("Arial", 9))
            w.grid(row=row, column=1, padx=5, pady=3, sticky="w")
            _tooltip(w, tip_key)
            row += 1
        btn_save = tk.Button(self._inner, text=i18n.t("cfg_wf_save"),
                             command=self._guardar_workflow, bg=SAVE_BG, fg=SAVE_FG,
                             font=("Arial", 9, "bold"), relief="flat", padx=12, pady=4,
                             cursor="hand2")
        btn_save.grid(row=row, column=0, padx=15, pady=(6, 2), sticky="w")
        self._i18n_buttons.append((btn_save, "cfg_wf_save"))
        btn_reset = ttk.Button(self._inner, text=i18n.t("cfg_wf_reset"),
                               command=self._reset_workflow)
        btn_reset.grid(row=row, column=1, columnspan=2, padx=5, pady=(6, 2), sticky="w")
        self._i18n_buttons.append((btn_reset, "cfg_wf_reset"))
        return row + 1

    def _cargar_workflow(self):
        try:
            from branches.workflow_config import load as _wf_load
            vals = _wf_load()
        except Exception:
            return
        for key, var in self._wf_vars.items():
            if key in vals:
                var.set(str(vals[key]))

    def _guardar_workflow(self):
        try:
            from branches.workflow_config import save as _wf_save
            cambios = {}
            for key, var in self._wf_vars.items():
                raw = var.get().strip()
                if raw == "":
                    continue
                cambios[key] = raw  # workflow_config valida/coacciona tipo y rango
            final = _wf_save(cambios)
            # reflejar los valores ya validados (p.ej. fuera de rango -> default)
            for key, var in self._wf_vars.items():
                if key in final:
                    var.set(str(final[key]))
            messagebox.showinfo(i18n.t("cfg_saved_title"), i18n.t("cfg_wf_saved"))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(i18n.t("cfg_err_title"), str(e))

    def _reset_workflow(self):
        if not messagebox.askyesno(i18n.t("cfg_reset_title"), i18n.t("cfg_wf_reset_q")):
            return
        try:
            from branches.workflow_config import reset_to_defaults as _wf_reset
            vals = _wf_reset()
            for key, var in self._wf_vars.items():
                if key in vals:
                    var.set(str(vals[key]))
            messagebox.showinfo(i18n.t("cfg_reset_ok"), i18n.t("cfg_wf_reset_done"))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(i18n.t("cfg_err_title"), str(e))
