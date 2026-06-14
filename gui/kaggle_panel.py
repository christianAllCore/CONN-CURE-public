"""
kaggle_panel.py — Panel del Dashboard para gestionar simulaciones MD en Kaggle GPU.

Funcionalidad:
  • Semáforo de estado (🔴 NO HAY / 🟡 CORRIENDO / 🟢 TERMINADO / ❌ ERROR)
  • Botones con sincronía automática según estado del job
  • Auto-refresh al abrir el panel y cada 60 segundos si hay job activo
  • Persistencia: si cierras la app y vuelves, recupera el estado del job

Máquina de estados:
  NO_HAY      → [Iniciar ✅] [Refrescar ⚪] [Detener ⚪]
  CORRIENDO   → [Iniciar ⚪] [Refrescar ✅] [Detener ✅]
  TERMINADO   → [Iniciar ✅] [Refrescar ✅] [Detener ⚪]
  ERROR       → [Iniciar ✅] [Refrescar ✅] [Detener ⚪]
  DESCONOCIDO → [Iniciar ⚪] [Refrescar ✅] [Detener ⚪]
"""
import sys
import threading
import webbrowser
from pathlib import Path
from tkinter import messagebox

import tkinter as tk
from tkinter import ttk

import gui.theme as theme
import gui.i18n  as i18n


# Mapa de colores por estado
ESTADO_COLOR = {
    "NO_HAY":      ("#9e9e9e", "🔴"),   # gris + rojo
    "CORRIENDO":   ("#ffa726", "🟡"),   # naranja
    "TERMINADO":   ("#4caf50", "🟢"),   # verde
    "ERROR":       ("#e53935", "❌"),   # rojo
    "DESCONOCIDO": ("#757575", "❓"),   # gris oscuro
}


class KagglePanel(tk.Frame):
    def __init__(self, parent, project_dir: Path):
        t = theme.get()
        super().__init__(parent, bg=t["BG_MAIN"])
        self.project_dir = Path(project_dir)
        self._estado_actual = "DESCONOCIDO"
        self._job_thread = None
        self._auto_refresh_id = None
        self._theme_main_widgets = []
        self._theme_card_widgets = []
        self._theme_muted_widgets = []
        self._detail_value_labels = []

        # Importación robusta del runner — usa importlib para evitar conflictos de sys.path.
        # self.project_dir ya apunta a 'multiagente_conn' (asignado en main_window.py),
        # así que el archivo está directamente en project_dir/tools/kaggle_gpu_runner.py
        self._runner_disponible = False
        self._error_runner = ""
        try:
            import importlib.util
            runner_path = self.project_dir / "tools" / "kaggle_gpu_runner.py"
            if not runner_path.exists():
                # Fallback: tal vez project_dir es la raíz del repo y no multiagente_conn
                alt = self.project_dir / "multiagente_conn" / "tools" / "kaggle_gpu_runner.py"
                if alt.exists():
                    runner_path = alt

            if not runner_path.exists():
                self._error_runner = f"No se encontró kaggle_gpu_runner.py (busqué en {runner_path})"
            else:
                # Asegurar que la carpeta multiagente_conn esté en sys.path
                # para que el runner pueda hacer 'import config' internamente
                pkg_root = runner_path.parent.parent   # .../multiagente_conn
                if str(pkg_root) not in sys.path:
                    sys.path.insert(0, str(pkg_root))

                spec = importlib.util.spec_from_file_location(
                    "kaggle_gpu_runner_module", str(runner_path))
                runner = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(runner)

                self._obtener_estado     = runner.obtener_estado_job
                self._detener_job        = runner.detener_job_activo
                self._ejecutar_kaggle    = runner.ejecutar_md_en_kaggle
                self._listar_kernels     = runner.listar_kernels_recientes
                self._recuperar_kernel   = runner.recuperar_kernel_output
                self._recuperar_ultimo   = runner.recuperar_ultimo_kernel_completo
                self._runner_disponible  = True
        except Exception as e:
            import traceback
            self._error_runner = f"{type(e).__name__}: {e}"
            print("[KagglePanel] Error al cargar runner:")
            traceback.print_exc()

        self._build_ui()
        theme.on_change(self._apply_theme)
        self.after(500, self._refrescar_estado)   # auto-check al abrir

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        t = theme.get()

        # Refs i18n para apply_lang: [(widget, key, kind)] kind: text|labelframe
        self._i18n_widgets = []
        self._kg_row_labels = []   # [(label, key)] filas de detalle

        # Título
        title = tk.Label(self, text=i18n.t("kg_title"),
                         font=("Arial", 12, "bold"),
                         bg=t["BG_MAIN"], fg=t["FG_MAIN"])
        title.pack(anchor="w", padx=14, pady=(8, 2))
        self._theme_main_widgets.append(title)
        self._i18n_widgets.append((title, "kg_title"))

        subtitle = tk.Label(
            self,
            text=i18n.t("kg_subtitle"),
            font=("Arial", 8), bg=t["BG_MAIN"], fg=t["FG_MUTED"],
            wraplength=700, justify="left",
        )
        subtitle.pack(anchor="w", padx=14, pady=(0, 6))
        self._theme_muted_widgets.append(subtitle)
        self._i18n_widgets.append((subtitle, "kg_subtitle"))

        # ── Tarjeta de estado grande ─────────────────────────────────────────
        card = tk.Frame(self, bg=t["BG_CARD"], relief="flat", bd=0,
                        highlightthickness=1, highlightbackground=t["BG_CTRL"])
        card.pack(fill="x", padx=14, pady=(0, 6))
        self._theme_card_widgets.append(card)

        self._semaforo_lbl = tk.Label(
            card, text=i18n.t("kg_semaforo_unknown"),
            font=("Arial", 15, "bold"), bg=t["BG_CARD"], fg="#9e9e9e",
            padx=12, pady=5,
        )
        self._semaforo_lbl.pack(anchor="w")

        self._mensaje_lbl = tk.Label(
            card, text=i18n.t("kg_loading"),
            font=("Arial", 9), bg=t["BG_CARD"], fg=t["FG_TEXT"],
            wraplength=700, justify="left", anchor="w", padx=12,
        )
        self._mensaje_lbl.pack(anchor="w", fill="x", pady=(0, 2))
        self._theme_card_widgets.extend([self._semaforo_lbl, self._mensaje_lbl])

        # Grilla de detalles
        details = tk.Frame(card, bg=t["BG_CARD"])
        details.pack(fill="x", padx=12, pady=(0, 6))
        self._theme_card_widgets.append(details)
        details.columnconfigure(1, weight=1)
        details.columnconfigure(3, weight=1)

        self._detalle_vars = {
            "tiempo_inicio":       tk.StringVar(value="—"),
            "tiempo_transcurrido": tk.StringVar(value="—"),
            "tiempo_restante":     tk.StringVar(value="—"),
            "resultados":          tk.StringVar(value="0"),
            "url":                 tk.StringVar(value="—"),
        }

        rows = [
            ("kg_row_start",      "tiempo_inicio"),
            ("kg_row_elapsed",    "tiempo_transcurrido"),
            ("kg_row_remaining",  "tiempo_restante"),
            ("kg_row_results",    "resultados"),
            ("kg_row_url",        "url"),
        ]
        for i, (label_key, key) in enumerate(rows):
            grid_row = i // 2
            grid_col = (i % 2) * 2
            lbl = tk.Label(details, text=i18n.t(label_key), font=("Arial", 8, "bold"),
                           bg=t["BG_CARD"], fg=t["FG_MUTED"])
            self._kg_row_labels.append((lbl, label_key))
            lbl.grid(row=grid_row, column=grid_col, sticky="w", padx=(0, 6), pady=1)
            self._theme_card_widgets.append(lbl)
            self._theme_muted_widgets.append(lbl)
            val_lbl = tk.Label(details, textvariable=self._detalle_vars[key],
                               font=("Consolas", 8),
                               bg=t["BG_CARD"], fg=t["FG_TEXT"])
            val_lbl.grid(row=grid_row, column=grid_col + 1, sticky="w", padx=(0, 18), pady=1)
            self._theme_card_widgets.append(val_lbl)
            self._detail_value_labels.append(val_lbl)
            if key == "url":
                val_lbl.configure(fg="#42a5f5", cursor="hand2")
                val_lbl.bind("<Button-1>", self._abrir_url_kernel)

        # ── Botones con sincronía ─────────────────────────────────────────────
        btn_row = tk.Frame(self, bg=t["BG_MAIN"])
        btn_row.pack(fill="x", padx=14, pady=(0, 4))
        self._theme_main_widgets.append(btn_row)

        self._btn_iniciar = tk.Button(
            btn_row, text=i18n.t("kg_btn_start"),
            font=("Arial", 8, "bold"),
            bg="#1b5e20", fg="white",
            activebackground="#2e7d32", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_iniciar,
        )
        self._btn_iniciar.pack(side="left", padx=(0, 4))

        self._btn_test = tk.Button(
            btn_row, text=i18n.t("kg_btn_test"),
            font=("Arial", 8, "bold"),
            bg="#0277bd", fg="white",
            activebackground="#0288d1", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_test_rapido,
        )
        self._btn_test.pack(side="left", padx=(0, 4))

        self._btn_blast = tk.Button(
            btn_row, text=i18n.t("kg_blast"),
            font=("Arial", 8, "bold"),
            bg="#6a1b9a", fg="white",
            activebackground="#8e24aa", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_validar_blast,
        )
        self._btn_blast.pack(side="left", padx=(0, 4))
        self._blast_running = False

        # ── Segunda fila de botones: post-procesamiento (ADMET + mut vs WT) ─
        btn_row2 = tk.Frame(self, bg=t["BG_MAIN"])
        btn_row2.pack(fill="x", padx=14, pady=(0, 4))
        self._theme_main_widgets.append(btn_row2)

        self._btn_admet = tk.Button(
            btn_row2, text=i18n.t("kg_admet"),
            font=("Arial", 8, "bold"),
            bg="#00695c", fg="white",
            activebackground="#00897b", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_admet,
        )
        self._btn_admet.pack(side="left", padx=(0, 4))
        self._admet_running = False

        self._btn_mut_wt = tk.Button(
            btn_row2, text=i18n.t("kg_mut_wt"),
            font=("Arial", 8, "bold"),
            bg="#bf360c", fg="white",
            activebackground="#d84315", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_mut_vs_wt,
        )
        self._btn_mut_wt.pack(side="left", padx=(0, 4))

        # Leyenda informativa de cuándo se activa cada uno
        lbl_legend = tk.Label(
            btn_row2,
            text=i18n.t("kg_legend_post"),
            font=("Arial", 7, "italic"),
            bg=t["BG_MAIN"], fg=t["FG_MUTED"],
        )
        lbl_legend.pack(side="left", padx=(4, 0))
        self._theme_muted_widgets.append(lbl_legend)
        self._i18n_widgets.append((lbl_legend, "kg_legend_post"))

        # ── Tercera fila: shortcuts combo + utilidades sin GPU ──────────────
        btn_row3 = tk.Frame(self, bg=t["BG_MAIN"])
        btn_row3.pack(fill="x", padx=14, pady=(0, 4))
        self._theme_main_widgets.append(btn_row3)

        self._btn_combo = tk.Button(
            btn_row3, text=i18n.t("kg_md_blast_combo"),
            font=("Arial", 8, "bold"),
            bg="#0d47a1", fg="white",
            activebackground="#1565c0", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_combo_md_blast,
        )
        self._btn_combo.pack(side="left", padx=(0, 4))

        self._btn_recalc = tk.Button(
            btn_row3, text=i18n.t("kg_recalc"),
            font=("Arial", 8, "bold"),
            bg="#4a148c", fg="white",
            activebackground="#6a1b9a", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_recalcular,
        )
        self._btn_recalc.pack(side="left", padx=(0, 4))

        lbl_legend2 = tk.Label(
            btn_row3,
            text=i18n.t("kg_legend_combo"),
            font=("Arial", 7, "italic"),
            bg=t["BG_MAIN"], fg=t["FG_MUTED"],
        )
        lbl_legend2.pack(side="left", padx=(4, 0))
        self._theme_muted_widgets.append(lbl_legend2)
        self._i18n_widgets.append((lbl_legend2, "kg_legend_combo"))

        self._btn_refrescar = tk.Button(
            btn_row, text=i18n.t("kg_btn_refresh"),
            font=("Arial", 8),
            bg="#1565c0", fg="white",
            activebackground="#1976d2", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._refrescar_estado,
        )
        self._btn_refrescar.pack(side="left", padx=4)

        self._btn_detener = tk.Button(
            btn_row, text=i18n.t("kg_btn_stop"),
            font=("Arial", 8),
            bg="#b71c1c", fg="white",
            activebackground="#c62828", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_detener,
        )
        self._btn_detener.pack(side="left", padx=4)

        self._btn_recuperar = tk.Button(
            btn_row, text=i18n.t("kg_btn_recover"),
            font=("Arial", 8),
            bg="#5e35b1", fg="white",
            activebackground="#7e57c2", activeforeground="white",
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._on_recuperar_ultimo,
        )
        self._btn_recuperar.pack(side="left", padx=4)

        self._btn_carpeta = tk.Button(
            btn_row, text=i18n.t("kg_btn_folder"),
            font=("Arial", 8),
            bg=t["BG_CTRL"], fg=t["FG_TEXT"],
            relief="flat", cursor="hand2", padx=8, pady=4,
            command=self._abrir_carpeta_resultados,
        )
        self._btn_carpeta.pack(side="left", padx=4)

        self._btn_help = tk.Button(
            btn_row, text=i18n.t("kg_help_btn"),
            font=("Arial", 8),
            bg="#37474f", fg="white", relief="flat", cursor="hand2",
            padx=8, pady=4, command=self.show_help,
        )
        self._btn_help.pack(side="right", padx=4)

        # ── Log en vivo (lo que está pasando ahora mismo) ─────────────────────
        self._log_frame_lbl = tk.LabelFrame(
            self, text=i18n.t("kg_log_live"),
            font=("Arial", 9, "bold"),
            bg=t["BG_MAIN"], fg=t["FG_MAIN"], bd=1, relief="solid",
        )
        log_frame = self._log_frame_lbl
        log_frame.pack(fill="both", expand=True, padx=14, pady=(6, 2))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self._log_frame = log_frame
        self._theme_main_widgets.append(log_frame)

        log_inner = tk.Frame(log_frame, bg=t["CONSOLE_BG"])
        log_inner.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        log_inner.columnconfigure(0, weight=1)
        log_inner.rowconfigure(0, weight=1)
        self._log_inner = log_inner

        self._log_text = tk.Text(
            log_inner, height=16,
            bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
            font=("Consolas", 9), wrap="word",
            state="disabled", relief="flat",
            padx=8, pady=6,
            insertbackground=t["CONSOLE_FG"],
        )
        vsb = ttk.Scrollbar(log_inner, orient="vertical",
                            command=self._log_text.yview)
        self._log_text.configure(yscrollcommand=vsb.set)
        self._log_text.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        # Colores por tipo de mensaje
        self._log_text.tag_configure("info",  foreground="#80cbc4")
        self._log_text.tag_configure("ok",    foreground="#a5d6a7")
        self._log_text.tag_configure("warn",  foreground="#ffcc80")
        self._log_text.tag_configure("error", foreground="#ef9a9a",
                                     font=("Consolas", 9, "bold"))
        self._log_text.tag_configure("time",  foreground="#9e9e9e")

        # Nota inferior
        nota = tk.Label(
            self,
            text=("ℹ  Si cierras la app, el job sigue corriendo en los servidores de Kaggle. "
                  "Al volver, este panel reanuda el estado automáticamente."),
            font=("Arial", 8, "italic"),
            bg=t["BG_MAIN"], fg=t["FG_MUTED"],
            wraplength=700, justify="left",
        )
        nota.pack(anchor="w", padx=14, pady=(2, 6))
        self._theme_muted_widgets.append(nota)

        self._log("info", "Panel Kaggle inicializado. Esperando acción del usuario...")

    # ── Log en vivo ───────────────────────────────────────────────────────────

    def _log(self, tag: str, mensaje: str):
        """Escribe una línea al log en vivo con color por tipo."""
        from datetime import datetime as _dt
        if not hasattr(self, "_log_text"):
            return
        ts = _dt.now().strftime("%H:%M:%S")
        self._log_text.configure(state="normal")
        self._log_text.insert("end", f"[{ts}] ", "time")
        self._log_text.insert("end", f"{mensaje}\n", tag)
        # Limitar a 200 líneas para evitar acumulación
        n = int(self._log_text.index("end-1c").split(".")[0])
        if n > 200:
            self._log_text.delete("1.0", "50.0")
        self._log_text.see("end")
        self._log_text.configure(state="disabled")

    # ── Estados y sincronía de botones ────────────────────────────────────────

    def show_help(self):
        top = tk.Toplevel(self)
        top.title(i18n.t("kg_help_title"))
        top.configure(bg="#0b1220")
        top.geometry("700x460")
        txt = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                      font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        txt.insert("end", i18n.t("kg_help_en") if i18n.is_english() else i18n.t("kg_help_es"))
        txt.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    def apply_lang(self):
        """Re-traduce chrome estática (título, subtítulo, filas, botones, log, ayuda).
        Los mensajes de estado dinámicos se actualizan en el próximo refresco."""
        for widget, key in getattr(self, "_i18n_widgets", []):
            try:
                widget.configure(text=i18n.t(key))
            except Exception:
                pass
        for lbl, key in getattr(self, "_kg_row_labels", []):
            try:
                lbl.configure(text=i18n.t(key))
            except Exception:
                pass
        btn_keys = {
            "_btn_iniciar": "kg_btn_start", "_btn_test": "kg_btn_test",
            "_btn_blast": "kg_blast", "_btn_admet": "kg_admet",
            "_btn_mut_wt": "kg_mut_wt", "_btn_combo": "kg_md_blast_combo",
            "_btn_recalc": "kg_recalc", "_btn_refrescar": "kg_btn_refresh",
            "_btn_detener": "kg_btn_stop", "_btn_recuperar": "kg_btn_recover",
            "_btn_carpeta": "kg_btn_folder", "_btn_help": "kg_help_btn",
        }
        for attr, key in btn_keys.items():
            btn = getattr(self, attr, None)
            if btn is not None:
                try:
                    btn.configure(text=i18n.t(key))
                except Exception:
                    pass
        try:
            self._log_frame_lbl.configure(text=i18n.t("kg_log_live"))
        except Exception:
            pass

    def _apply_theme(self):
        """Reaplica light/dark a todos los widgets propios del panel."""
        t = theme.get()
        self.configure(bg=t["BG_MAIN"])

        for w in self._theme_main_widgets:
            try:
                w.configure(bg=t["BG_MAIN"])
                if isinstance(w, tk.LabelFrame):
                    w.configure(fg=t["FG_MAIN"])
                elif isinstance(w, tk.Label):
                    w.configure(fg=t["FG_MAIN"])
            except tk.TclError:
                pass

        for w in self._theme_card_widgets:
            try:
                w.configure(bg=t["BG_CARD"])
                if isinstance(w, tk.Frame):
                    w.configure(highlightbackground=t["BG_CTRL"])
            except tk.TclError:
                pass

        for w in self._theme_muted_widgets:
            try:
                w.configure(fg=t["FG_MUTED"])
            except tk.TclError:
                pass

        for w in self._detail_value_labels:
            try:
                w.configure(fg=t["FG_TEXT"])
            except tk.TclError:
                pass

        if hasattr(self, "_mensaje_lbl"):
            self._mensaje_lbl.configure(fg=t["FG_TEXT"])
        if hasattr(self, "_detalle_vars") and self._detalle_vars.get("url"):
            url_var_name = str(self._detalle_vars["url"])
            for w in self._detail_value_labels:
                if str(w.cget("textvariable")) == url_var_name:
                    w.configure(fg="#42a5f5")
        if hasattr(self, "_btn_carpeta"):
            self._btn_carpeta.configure(
                bg=t["BG_CTRL"], fg=t["FG_TEXT"],
                activebackground=t["BG_CTRL2"], activeforeground=t["FG_TEXT"])
        if hasattr(self, "_log_inner"):
            self._log_inner.configure(bg=t["CONSOLE_BG"])
        if hasattr(self, "_log_text"):
            self._log_text.configure(
                bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
                insertbackground=t["CONSOLE_FG"])

    def _aplicar_estado_ui(self, estado: dict):
        """Actualiza semáforo, detalles y estado activo/inactivo de los botones."""
        e = estado.get("estado", "DESCONOCIDO")
        color, icono = ESTADO_COLOR.get(e, ("#9e9e9e", "❓"))

        labels_estado = {
            "NO_HAY":      "🔴  NO HAY job activo",
            "CORRIENDO":   "🟡  CORRIENDO en Kaggle GPU",
            "TERMINADO":   "🟢  TERMINADO — resultados listos",
            "ERROR":       "❌  ERROR — job falló",
            "DESCONOCIDO": "❓  Estado desconocido",
        }
        self._semaforo_lbl.configure(text=labels_estado.get(e, e), fg=color)
        self._mensaje_lbl.configure(text=estado.get("mensaje", ""))

        # Detalles
        self._detalle_vars["tiempo_inicio"].set(
            (estado.get("tiempo_inicio") or "—").replace("T", " ")[:19]
        )
        t_trans = estado.get("tiempo_transcurrido_min", 0) or 0
        self._detalle_vars["tiempo_transcurrido"].set(
            f"{int(t_trans)} min ({t_trans/60:.1f} h)" if t_trans else "—"
        )
        t_rest = estado.get("tiempo_restante_min_est")
        self._detalle_vars["tiempo_restante"].set(
            f"~{int(t_rest)} min ({t_rest/60:.1f} h)" if t_rest else "—"
        )
        self._detalle_vars["resultados"].set(
            f"{estado.get('resultados_locales', 0)} archivos en results/md_real/"
        )
        url = estado.get("url") or "—"
        self._detalle_vars["url"].set(url[:80])

        # Sincronía de botones
        if e == "NO_HAY":
            self._set_btn(self._btn_iniciar,   True)
            self._set_btn(self._btn_test,      True)
            self._set_btn(self._btn_refrescar, True)
            self._set_btn(self._btn_detener,   False)
        elif e == "CORRIENDO":
            self._set_btn(self._btn_iniciar,   False)
            self._set_btn(self._btn_test,      False)
            self._set_btn(self._btn_refrescar, True)
            self._set_btn(self._btn_detener,   True)
        elif e in ("TERMINADO", "ERROR"):
            self._set_btn(self._btn_iniciar,   True)
            self._set_btn(self._btn_test,      True)
            self._set_btn(self._btn_refrescar, True)
            self._set_btn(self._btn_detener,   False)
        else:   # DESCONOCIDO
            self._set_btn(self._btn_iniciar,   False)
            self._set_btn(self._btn_test,      False)
            self._set_btn(self._btn_refrescar, True)
            self._set_btn(self._btn_detener,   False)

        self._estado_actual = e

        # Sincronizar botones independientes del estado Kaggle
        # (BLAST, ADMET corren en paralelo; MUT vs WT requiere no estar corriendo)
        self._sincronizar_blast_btn()
        self._sincronizar_botones_post()

        # Auto-refresh si está corriendo (cada 60s)
        if self._auto_refresh_id:
            self.after_cancel(self._auto_refresh_id)
            self._auto_refresh_id = None
        if e == "CORRIENDO":
            self._auto_refresh_id = self.after(60_000, self._refrescar_estado)

    def _set_btn(self, btn: tk.Button, activo: bool):
        btn.configure(state="normal" if activo else "disabled")

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _refrescar_estado(self):
        if not self._runner_disponible:
            self._semaforo_lbl.configure(text=i18n.t("kg_runner_unavail"), fg="#e53935")
            self._mensaje_lbl.configure(
                text=f"No se puede importar kaggle_gpu_runner: {self._error_runner}")
            return

        self._log("info", "🔄 Consultando estado del job en Kaggle…")
        # Consulta en hilo separado para no bloquear la UI
        def _worker():
            try:
                estado = self._obtener_estado()
                msg = f"Estado: {estado['estado']} — {estado.get('mensaje', '')}"
                self.after(0, lambda: self._log("ok", msg))
            except Exception as e:
                estado = {"estado": "DESCONOCIDO",
                          "mensaje": f"Error consultando Kaggle: {e}"}
                self.after(0, lambda: self._log("error", f"❌ {e}"))
            self.after(0, lambda: self._aplicar_estado_ui(estado))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_iniciar(self):
        if not self._runner_disponible:
            messagebox.showerror("Kaggle no disponible", self._error_runner)
            return

        if self._estado_actual == "CORRIENDO":
            if not messagebox.askyesno(
                "Job ya activo",
                "Ya hay un job corriendo en Kaggle.\n\n"
                "¿Cancelar el anterior e iniciar uno nuevo?\n"
                "(perderás las horas de GPU ya consumidas)",
            ):
                return
            self._detener_job()

        if not messagebox.askyesno(
            "Confirmar inicio",
            "Vas a iniciar una simulación MD en Kaggle GPU.\n\n"
            "• Duración estimada: 3-5 horas\n"
            "• Costo: $0 (cuenta gratis Kaggle)\n"
            "• Puedes cerrar la app — el job sigue en Kaggle\n\n"
            "¿Iniciar ahora?",
        ):
            return

        # Generar péptidos elite a partir de proteínas REALES de UniProt.
        # Corrección 2026-05-18: los hardcoded anteriores (KLVALGINL, ALGINGIRL...)
        # no existían en KCNJ5/CYP11B2. Ahora se derivan del proteoma canónico.
        try:
            import importlib.util
            tools_path = self.project_dir / "modules" / "bioinformatics_tools.py"
            if not tools_path.exists():
                tools_path = self.project_dir / "multiagente_conn" / "modules" / "bioinformatics_tools.py"
            spec = importlib.util.spec_from_file_location("bio_tools_dynamic", str(tools_path))
            bio = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bio)

            # Top 5: 1 mejor neoantígeno por driver + 1 TAA CYP11B2
            peptidos_top = []
            for mut_id, info in bio.MUTACIONES_APA.items():
                data = bio.extraer_9mers_neoantigen(
                    info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
                )
                if data.get("verificado"):
                    # Elegir el 9-mer central (mutación en posición 5 del péptido) si existe
                    central = next((p["peptido"] for p in data["mut"]
                                    if p["pos_mut_in_pep"] == 5), None)
                    if central:
                        peptidos_top.append(central)

            # Agregar 1 péptido CYP11B2 (TAA) con anclajes HLA-A*02:01
            cyp11b2 = bio.extraer_kmers_proteoma("P19099", k=9)
            for p in cyp11b2:
                pep = p["peptido"]
                if pep[1] in "LIVM" and pep[-1] in "LIV":
                    peptidos_top.append(pep)
                    break
            peptidos_top = peptidos_top[:5]   # cap a 5 para Kaggle

            self._log("info", "Péptidos generados desde UniProt real (no hardcoded):")
            for p in peptidos_top:
                self._log("info", f"  • {p}")
        except Exception as e:
            messagebox.showerror(
                "Error generando péptidos",
                f"No se pudieron derivar péptidos de UniProt:\n{type(e).__name__}: {e}\n\n"
                "Revisá modules/bioinformatics_tools.py.")
            return

        self._lanzar_kernel(peptidos_top, ns_override=0,
                            label_modo=f"Producción ({len(peptidos_top)} péptidos REALES)")

    def _on_test_rapido(self):
        """Lanza UN solo péptido con 25ns para validar el RMSD fix + ver si CUDA detecta."""
        if not self._runner_disponible:
            messagebox.showerror("Kaggle no disponible", self._error_runner)
            return

        if self._estado_actual == "CORRIENDO":
            messagebox.showwarning(
                "Job activo",
                "Ya hay un job corriendo. Esperá a que termine o detenelo antes de lanzar un test.")
            return

        if not messagebox.askyesno(
            "Test rápido — 1 péptido / 25ns",
            "Vas a lanzar UN solo péptido neoantigénico REAL de KCNJ5-G151R\n"
            "(derivado de UniProt P48544, NO inventado).\n\n"
            "• Duración esperada: ~45-90 min (depende si Kaggle asigna CUDA u OpenCL)\n"
            "• Sirve para validar:\n"
            "    1) El fix del RMSD (debería dar < 1 nm)\n"
            "    2) Si CUDA se detecta correctamente\n"
            "    3) Que el pipeline ahora usa péptidos derivados de proteínas reales\n\n"
            "¿Lanzar?",
        ):
            return

        # Generar el 9-mer central de KCNJ5-G151R (mutación en posición 5 del péptido)
        try:
            import importlib.util
            tools_path = self.project_dir / "modules" / "bioinformatics_tools.py"
            if not tools_path.exists():
                tools_path = self.project_dir / "multiagente_conn" / "modules" / "bioinformatics_tools.py"
            spec = importlib.util.spec_from_file_location("bio_tools_test", str(tools_path))
            bio = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bio)
            data = bio.extraer_9mers_neoantigen("P48544", 151, "G", "R", k=9)
            if not data.get("verificado"):
                raise RuntimeError(f"No verificado: {data.get('error','?')}")
            central = next(p for p in data["mut"] if p["pos_mut_in_pep"] == 5)
            seq = central["peptido"]
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), f"No se pudo generar el péptido real:\n{e}")
            return

        peptido_test = [{"nombre": f"KCNJ5_G151R_real_{seq}", "secuencia": seq}]
        self._log("info", f"Péptido neoantigénico real: {seq} (KCNJ5 mut posición 151)")
        self._lanzar_kernel(peptido_test, ns_override=25,
                            label_modo=f"TEST RÁPIDO ({seq} / 25ns)")

    def _lanzar_kernel(self, peptidos: list[dict], ns_override: int = 0, label_modo: str = "Producción"):
        """Sube el kernel con la lista dada — usado por _on_iniciar y _on_test_rapido."""
        import io
        import contextlib
        import traceback

        self._mensaje_lbl.configure(text=f"Subiendo kernel a Kaggle ({label_modo})…")
        self._set_btn(self._btn_iniciar, False)
        self._set_btn(self._btn_test, False)
        self._log("info", "═" * 60)
        self._log("info", f"Iniciando {label_modo} con {len(peptidos)} péptidos:")
        for p in peptidos:
            seq = p.get("secuencia", p) if isinstance(p, dict) else p
            self._log("info", f"  • {seq}")

        def _worker():
            captured = io.StringIO()

            class _LiveStream:
                def __init__(self, panel, tag):
                    self.panel = panel
                    self.tag   = tag
                    self.buf   = ""
                def write(self, txt):
                    captured.write(txt)
                    self.buf += txt
                    while "\n" in self.buf:
                        line, self.buf = self.buf.split("\n", 1)
                        if line.strip():
                            t = self.tag
                            low = line.lower()
                            if any(k in low for k in ["error", "❌", "failed", "traceback"]):
                                t = "error"
                            elif any(k in low for k in ["ok", "✓", "completado", "enviado"]):
                                t = "ok"
                            elif any(k in low for k in ["aviso", "warning", "timeout"]):
                                t = "warn"
                            self.panel.after(0, lambda L=line, T=t: self.panel._log(T, L))
                def flush(self):
                    pass

            try:
                stdout_capture = _LiveStream(self, "info")
                stderr_capture = _LiveStream(self, "warn")
                with contextlib.redirect_stdout(stdout_capture), \
                     contextlib.redirect_stderr(stderr_capture):
                    result = self._ejecutar_kaggle(peptidos, esperar=False, ns_override=ns_override)
                if result and result.get("estado") == "enviado":
                    self.after(0, lambda: self._log("ok",
                        f"✓ Kernel enviado a {result.get('url', 'Kaggle')}"))
            except Exception as e:
                err_full = traceback.format_exc()
                for line in err_full.splitlines():
                    if line.strip():
                        self.after(0, lambda L=line: self._log("error", L))
                self.after(0, lambda: self._log("error", f"❌ Falló: {type(e).__name__}: {e}"))
                self.after(0, lambda: messagebox.showerror(
                    "Error al iniciar",
                    f"No se pudo subir el kernel:\n\n{type(e).__name__}: {e}"))
            finally:
                self.after(2000, self._refrescar_estado)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_detener(self):
        if self._estado_actual != "CORRIENDO":
            return

        if not messagebox.askyesno(
            "¿Detener job?",
            "¿Estás seguro de detener el job de Kaggle?\n\n"
            "Perderás las horas de GPU ya consumidas.\n"
            "El job no se reanudará automáticamente.",
            icon="warning",
        ):
            return

        try:
            res = self._detener_job()
            messagebox.showinfo(
                "Job detenido" if res.get("ok") else "Resultado",
                res.get("mensaje", ""),
            )
        except Exception as e:
            messagebox.showerror("Error al detener", str(e))
        self._refrescar_estado()

    def _verificar_blast_habilitado(self) -> tuple[bool, str]:
        """
        Chequea las 3 condiciones para habilitar el botón Validar BLAST.
        Retorna (habilitado, razon_si_no).
        """
        # 1. Módulo bioinformatics_tools con las nuevas funciones
        try:
            import importlib.util
            tools_path = self.project_dir / "modules" / "bioinformatics_tools.py"
            if not tools_path.exists():
                tools_path = self.project_dir / "multiagente_conn" / "modules" / "bioinformatics_tools.py"
            if not tools_path.exists():
                return False, "modules/bioinformatics_tools.py no encontrado"
            spec = importlib.util.spec_from_file_location("bio_check", str(tools_path))
            bio = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bio)
            if not hasattr(bio, "extraer_9mers_neoantigen"):
                return False, "Falta refactor — módulo viejo detectado (sin extraer_9mers_neoantigen)"
            if not hasattr(bio, "validar_peptido_en_proteina"):
                return False, "Falta refactor — sin validar_peptido_en_proteina"

            # 2. Verificar al menos una mutación contra UniProt
            data = bio.extraer_9mers_neoantigen("P48544", 151, "G", "R", k=9)
            if not data.get("verificado"):
                err = data.get("error", "desconocido")
                return False, f"UniProt no responde correctamente: {err}"

            # 3. No hay otro BLAST corriendo
            if self._blast_running:
                return False, "BLAST ya está corriendo"

            return True, ""
        except Exception as e:
            return False, f"{type(e).__name__}: {e}"

    def _on_validar_blast(self):
        """Lanza Agent 11 BLAST sobre péptidos REALES derivados de UniProt."""
        ok, razon = self._verificar_blast_habilitado()
        if not ok:
            messagebox.showwarning("Validar BLAST no disponible",
                                   f"No se puede ejecutar BLAST ahora:\n\n{razon}")
            return

        if not messagebox.askyesno(
            "Validar BLAST — Agent 11",
            "Voy a validar los péptidos REALES contra el proteoma humano completo.\n\n"
            "• Genera los top péptidos desde UniProt (KCNJ5-G151R, CACNA1D, ATP1A1, CYP11B2)\n"
            "• Submite cada uno a NCBI BLAST-P (3-8 min por péptido)\n"
            "• Detecta cross-reactividad con CYP11B1/StAR (VETO_CORTISOL)\n"
            "• Tiempo total: ~5-40 min según carga NCBI\n"
            "• Resultados se cachean en results/blast_cache/\n\n"
            "¿Continuar?",
        ):
            return

        self._blast_running = True
        self._set_btn(self._btn_blast, False)
        self._btn_blast.configure(text=i18n.t("kg_blast_busy"))
        self._log("info", "═" * 60)
        self._log("info", "🛡️ Iniciando Validación BLAST (Agent 11) con péptidos reales")

        def _worker():
            from pathlib import Path
            import sys as _sys
            import json as _json
            import time as _time
            try:
                # Cargar módulos dinámicamente
                tools_path = self.project_dir / "modules" / "bioinformatics_tools.py"
                if not tools_path.exists():
                    tools_path = self.project_dir / "multiagente_conn" / "modules" / "bioinformatics_tools.py"
                proj_root = tools_path.parent.parent
                if str(proj_root) not in _sys.path:
                    _sys.path.insert(0, str(proj_root))

                from modules.bioinformatics_tools import (
                    MUTACIONES_APA, extraer_9mers_neoantigen, extraer_kmers_proteoma,
                )
                from tools.blast_validator import (
                    validar_especificidad_batch, PROTEINAS_VETO_CORTISOL,
                )

                # Generar los top péptidos: 1 central por neoantígeno + 1 TAA
                peptidos = []
                for mut_id, info in MUTACIONES_APA.items():
                    data = extraer_9mers_neoantigen(
                        info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
                    )
                    if data.get("verificado"):
                        central = next((p["peptido"] for p in data["mut"]
                                        if p["pos_mut_in_pep"] == 5), None)
                        if central:
                            peptidos.append(central)

                # +1 péptido CYP11B2 con anclajes HLA-A*02:01
                for p in extraer_kmers_proteoma("P19099", k=9):
                    pep = p["peptido"]
                    if pep[1] in "LIVM" and pep[-1] in "LIV":
                        peptidos.append(pep)
                        break

                self.after(0, lambda: self._log("info",
                    f"Péptidos a validar ({len(peptidos)}):"))
                for p in peptidos:
                    self.after(0, lambda P=p: self._log("info", f"  • {P}"))
                self.after(0, lambda: self._log("info",
                    f"Veto cortisol: {sorted(PROTEINAS_VETO_CORTISOL)}"))
                self.after(0, lambda: self._log("info",
                    "Lanzando BLAST a NCBI (1-8 min por péptido)..."))

                t0 = _time.time()
                resultados = validar_especificidad_batch(peptidos)
                elapsed_min = (_time.time() - t0) / 60

                # Resumen
                seguros = sum(1 for r in resultados if r.get("clasificacion") == "SEGURO")
                vetados = sum(1 for r in resultados if "VETO" in r.get("clasificacion", ""))
                otros = len(resultados) - seguros - vetados

                self.after(0, lambda: self._log("ok",
                    f"BLAST completado en {elapsed_min:.1f} min"))
                for r in resultados:
                    pep = r.get("peptide", "?")
                    clf = r.get("clasificacion", "?")
                    hits = len(r.get("hits", []))
                    icon = {"SEGURO": "🟢", "ATENCION": "🟡",
                            "RIESGO_AUTOINMUNIDAD": "🟠",
                            "VETO_CORTISOL": "🔴",
                            "SIN_DATOS": "⚪"}.get(clf, "?")
                    self.after(0, lambda P=pep, C=clf, H=hits, I=icon:
                        self._log("ok" if "VETO" not in C else "error",
                                  f"  {I} {P:11s} → {C} ({H} hits)"))

                # Guardar
                out_path = proj_root / "results" / f"agent11_blast_validation_{int(_time.time())}.json"
                out_path.write_text(_json.dumps(resultados, indent=2, ensure_ascii=False),
                                    encoding="utf-8")
                self.after(0, lambda: self._log("ok", f"Guardado: {out_path.name}"))

                # Popup final
                msg = (f"BLAST completado en {elapsed_min:.1f} min\n\n"
                       f"🟢 {seguros} SEGURO\n"
                       f"🟡 {otros} con observaciones\n"
                       f"🔴 {vetados} VETO_CORTISOL\n\n")
                if vetados > 0:
                    msg += "⚠ Hay péptidos vetados — NO usar para wet-lab"
                elif seguros >= 3:
                    msg += "✅ Pipeline listo para SENADI / wet-lab partnership"
                self.after(0, lambda M=msg: messagebox.showinfo("BLAST completado", M))

            except Exception as e:
                import traceback
                tb = traceback.format_exc()
                for line in tb.splitlines():
                    if line.strip():
                        self.after(0, lambda L=line: self._log("error", L))
                self.after(0, lambda E=e: messagebox.showerror(
                    "Error en BLAST", f"{type(E).__name__}: {E}"))
            finally:
                self._blast_running = False
                self.after(0, lambda: self._btn_blast.configure(
                    text=i18n.t("kg_blast")))
                self.after(0, lambda: self._sincronizar_blast_btn())

        threading.Thread(target=_worker, daemon=True).start()

    # ── Combo MD + BLAST ──────────────────────────────────────────────────────

    def _on_combo_md_blast(self):
        """
        Lanza Kaggle MD producción Y luego BLAST automáticamente en paralelo.
        Pueden correr en paralelo sin conflicto: MD corre en la nube Kaggle,
        BLAST corre local contra NCBI. No comparten recursos.
        """
        if not self._runner_disponible:
            messagebox.showerror("Kaggle no disponible", self._error_runner)
            return
        if self._estado_actual == "CORRIENDO":
            messagebox.showwarning(
                "Job Kaggle ya activo",
                "Ya hay un Kaggle MD corriendo. Esperá que termine o detenelo.")
            return

        if not messagebox.askyesno(
            "Combo MD + BLAST",
            "Va a lanzar DOS procesos paralelos:\n\n"
            "  1️⃣ Kaggle MD producción (5 péptidos REALES, 3-7h)\n"
            "  2️⃣ BLAST Agent 11 (validación NCBI, 5-40 min) — empieza 15s después\n\n"
            "Corren en paralelo SIN conflicto (uno en la nube, otro local).\n"
            "Resultados aparecen automáticamente en sus carpetas.\n\n"
            "¿Continuar?",
        ):
            return

        # 1) Lanzar Kaggle MD producción (reutiliza _on_iniciar sin confirmación)
        self._log("info", "═" * 60)
        self._log("info", "🚀 COMBO: lanzando Kaggle MD + BLAST en paralelo")
        try:
            # Generar péptidos reales (mismo código que _on_iniciar)
            import importlib.util
            tools_path = self.project_dir / "modules" / "bioinformatics_tools.py"
            if not tools_path.exists():
                tools_path = self.project_dir / "multiagente_conn" / "modules" / "bioinformatics_tools.py"
            spec = importlib.util.spec_from_file_location("bio_combo", str(tools_path))
            bio = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bio)

            peptidos_top = []
            for mut_id, info in bio.MUTACIONES_APA.items():
                data = bio.extraer_9mers_neoantigen(
                    info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
                )
                if data.get("verificado"):
                    central = next((p["peptido"] for p in data["mut"]
                                    if p["pos_mut_in_pep"] == 5), None)
                    if central:
                        peptidos_top.append(central)
            for p in bio.extraer_kmers_proteoma("P19099", k=9):
                pep = p["peptido"]
                if pep[1] in "LIVM" and pep[-1] in "LIV":
                    peptidos_top.append(pep)
                    break
            peptidos_top = peptidos_top[:5]

            self._log("info", f"Péptidos REALES generados: {peptidos_top}")
            self._lanzar_kernel(peptidos_top, ns_override=0,
                                label_modo=f"COMBO ({len(peptidos_top)} péptidos)")

            # 2) Lanzar BLAST 15 segundos después (le da tiempo al kernel a subir)
            self._log("info", "⏳ BLAST iniciará en 15 segundos (en paralelo)...")
            def _delayed_blast():
                if not self._blast_running:
                    self._log("info", "🛡️ Iniciando BLAST en paralelo con Kaggle MD")
                    self._on_validar_blast_silencioso(peptidos_top)
            self.after(15000, _delayed_blast)
        except Exception as e:
            messagebox.showerror("Error combo", f"{type(e).__name__}: {e}")

    def _on_validar_blast_silencioso(self, peptidos: list):
        """Variante de _on_validar_blast SIN diálogo de confirmación (para uso interno)."""
        ok, razon = self._verificar_blast_habilitado()
        if not ok:
            self._log("warn", f"BLAST no se puede lanzar: {razon}")
            return
        self._blast_running = True
        self._set_btn(self._btn_blast, False)
        self._btn_blast.configure(text=i18n.t("kg_blast_busy"))

        def _worker():
            import sys as _sys, json as _json, time as _time
            try:
                tools_path = self.project_dir / "modules" / "bioinformatics_tools.py"
                if not tools_path.exists():
                    tools_path = self.project_dir / "multiagente_conn" / "modules" / "bioinformatics_tools.py"
                proj_root = tools_path.parent.parent
                if str(proj_root) not in _sys.path:
                    _sys.path.insert(0, str(proj_root))
                from tools.blast_validator import validar_especificidad_batch
                t0 = _time.time()
                resultados = validar_especificidad_batch(peptidos)
                elapsed = (_time.time() - t0) / 60

                self.after(0, lambda: self._log("ok",
                    f"BLAST completado en {elapsed:.1f} min"))
                for r in resultados:
                    pep = r.get("peptide", "?")
                    clf = r.get("clasificacion", "?")
                    hits = len(r.get("hits", []))
                    self.after(0, lambda P=pep, C=clf, H=hits:
                        self._log("ok" if "VETO" not in C else "error",
                                  f"  {P:11s} → {C} ({H} hits)"))
                out_path = proj_root / "results" / f"agent11_blast_combo_{int(_time.time())}.json"
                out_path.write_text(_json.dumps(resultados, indent=2, ensure_ascii=False),
                                    encoding="utf-8")
            except Exception as e:
                self.after(0, lambda: self._log("error", f"BLAST falló: {e}"))
            finally:
                self._blast_running = False
                self.after(0, lambda: self._btn_blast.configure(text=i18n.t("kg_blast")))
                self.after(0, self._sincronizar_blast_btn)
        threading.Thread(target=_worker, daemon=True).start()

    # ── Recalcular sin GPU ────────────────────────────────────────────────────

    def _on_recalcular(self):
        """
        Aplica criterios actuales de estabilidad a JSONs existentes SIN re-correr Kaggle.
        Útil cuando se ajustan thresholds y queremos re-evaluar runs viejos.
        """
        if not messagebox.askyesno(
            "Recalcular veredictos (sin GPU)",
            "Voy a aplicar los criterios ACTUALES de estabilidad a todos los\n"
            "resultados Kaggle MD existentes:\n\n"
            "  • RMSD < 0.80 nm  (Knapp 2011, peptidos libres TIP3P)\n"
            "  • Fluctuación < 0.12 nm\n"
            "  • E_pot < -1500 kcal/mol\n\n"
            "No re-corre física. Solo aplica matemáticas a los datos guardados.\n"
            "Genera archivos *_recalc.json al lado de cada original.\n\n"
            "¿Continuar?",
        ):
            return

        def _worker():
            import subprocess
            try:
                script = self.project_dir / "tools" / "recalcular_veredictos.py"
                if not script.exists():
                    script = self.project_dir / "multiagente_conn" / "tools" / "recalcular_veredictos.py"
                cwd = script.parent.parent
                r = subprocess.run(
                    [sys.executable, str(script)],
                    cwd=str(cwd), capture_output=True, text=True, timeout=60,
                    encoding="utf-8", errors="replace",
                )
                for line in (r.stdout or "").splitlines():
                    if line.strip():
                        tag = "ok" if "PASA" in line or "[OK]" in line else "info"
                        self.after(0, lambda L=line, T=tag: self._log(T, L))
                if r.returncode != 0:
                    self.after(0, lambda: messagebox.showerror(
                        "Recalcular falló", (r.stderr or "")[:500]))
                else:
                    self.after(0, lambda: messagebox.showinfo(
                        "Recalculado",
                        "Veredictos actualizados.\n\n"
                        "Buscá los archivos *_recalc.json en results/md_real/\n"
                        "para ver qué péptidos pasan ahora con el threshold corregido."))
            except Exception as e:
                self.after(0, lambda: self._log("error", str(e)))
                self.after(0, lambda: messagebox.showerror(i18n.t("ui_error"), str(e)))
        threading.Thread(target=_worker, daemon=True).start()

    # ── ADMET ─────────────────────────────────────────────────────────────────

    def _verificar_admet_habilitado(self) -> tuple[bool, str]:
        """ADMET activo si: RDKit disponible + módulo bio importable + no corriendo."""
        try:
            from rdkit import Chem  # noqa: F401
        except ImportError:
            return False, "RDKit no instalado (pip install rdkit)"
        try:
            import importlib.util
            tools_path = self.project_dir / "modules" / "bioinformatics_tools.py"
            if not tools_path.exists():
                tools_path = self.project_dir / "multiagente_conn" / "modules" / "bioinformatics_tools.py"
            spec = importlib.util.spec_from_file_location("bio_admet", str(tools_path))
            bio = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bio)
            if not hasattr(bio, "extraer_9mers_neoantigen"):
                return False, "Módulo bio sin refactor"
        except Exception as e:
            return False, f"Error: {type(e).__name__}"
        if self._admet_running:
            return False, "ADMET ya corriendo"
        return True, ""

    def _on_admet(self):
        """Lanza ADMET sobre péptidos REALES — corre en <10 segundos."""
        ok, razon = self._verificar_admet_habilitado()
        if not ok:
            messagebox.showwarning("ADMET no disponible",
                                   f"No se puede ejecutar ADMET:\n\n{razon}")
            return

        if not messagebox.askyesno(
            "Correr ADMET",
            "Voy a calcular ADMET sobre los péptidos REALES (~9 péptidos).\n\n"
            "• Convierte cada péptido a SMILES con RDKit\n"
            "• Calcula: Lipinski Ro5, BBB, QED, alertas PAINS\n"
            "• Tiempo: <10 segundos\n"
            "• Resultados: results/admet/admet_peptidos_reales_TIMESTAMP.json\n\n"
            "¿Continuar?",
        ):
            return

        self._admet_running = True
        self._set_btn(self._btn_admet, False)
        self._btn_admet.configure(text=i18n.t("kg_admet_busy"))
        self._log("info", "═" * 60)
        self._log("info", "💊 Iniciando ADMET sobre péptidos reales")

        def _worker():
            import subprocess
            try:
                script = self.project_dir / "tools" / "run_admet_peptidos.py"
                if not script.exists():
                    script = self.project_dir / "multiagente_conn" / "tools" / "run_admet_peptidos.py"
                cwd = script.parent.parent
                r = subprocess.run(
                    [sys.executable, str(script)],
                    cwd=str(cwd), capture_output=True, text=True, timeout=180,
                    encoding="utf-8", errors="replace",
                )
                for line in (r.stdout or "").splitlines():
                    if line.strip():
                        tag = "error" if "ERR" in line or "FAIL" in line else "ok"
                        self.after(0, lambda L=line, T=tag: self._log(T, L))
                if r.returncode != 0:
                    self.after(0, lambda: self._log("error",
                        f"ADMET exit={r.returncode}: {(r.stderr or '')[:200]}"))
                    self.after(0, lambda: messagebox.showerror("ADMET falló",
                        (r.stderr or "Sin stderr")[:500]))
                else:
                    self.after(0, lambda: messagebox.showinfo(
                        "ADMET completado",
                        "Resultados en results/admet/admet_peptidos_reales_*.json\n\n"
                        "Para integrar al score, refrescá el dashboard."))
            except Exception as e:
                self.after(0, lambda: self._log("error", f"❌ {type(e).__name__}: {e}"))
                self.after(0, lambda: messagebox.showerror(i18n.t("ui_error"), str(e)))
            finally:
                self._admet_running = False
                self.after(0, lambda: self._btn_admet.configure(
                    text=i18n.t("kg_admet")))
                self.after(0, self._sincronizar_botones_post)

        threading.Thread(target=_worker, daemon=True).start()

    # ── Comparación MUT vs WT ────────────────────────────────────────────────

    def _verificar_mut_wt_habilitado(self) -> tuple[bool, str]:
        """
        Mut vs WT activo si:
          - Hay al menos 1 resultado Kaggle MD previo en md_real/
          - No hay job Kaggle corriendo actualmente
          - Runner Kaggle disponible
        """
        if not self._runner_disponible:
            return False, "Runner Kaggle no disponible"
        if self._estado_actual == "CORRIENDO":
            return False, "Esperá que termine el Kaggle MD actual"
        md_dir = self.project_dir / "results" / "md_real"
        if not md_dir.exists():
            md_dir = self.project_dir / "multiagente_conn" / "results" / "md_real"
        results = list(md_dir.glob("md_*.json")) if md_dir.exists() else []
        if not results:
            return False, "Necesitás al menos 1 corrida Kaggle MD previa"
        return True, ""

    def _on_mut_vs_wt(self):
        """Lanza la comparación MUT vs WT en Kaggle (8 péptidos, ~8-10h)."""
        ok, razon = self._verificar_mut_wt_habilitado()
        if not ok:
            messagebox.showwarning("Comparación MUT vs WT no disponible",
                                   f"No se puede lanzar:\n\n{razon}")
            return

        if not messagebox.askyesno(
            "Comparación MUT vs WT — Kaggle",
            "Va a lanzar un NUEVO kernel Kaggle con 8 péptidos:\n"
            "  • 4 mutantes (KCNJ5-G151R, KCNJ5-L168R, CACNA1D-S410L, ATP1A1-L104R)\n"
            "  • 4 wildtype equivalentes (mismas posiciones, sin la mutación)\n\n"
            "PROPÓSITO: validar que los neoantígenos se comportan DIFERENTE\n"
            "del WT — este es el control científico que distingue 'buen neoantígeno'\n"
            "de 'péptido random'.\n\n"
            "Duración estimada: 8-10h en Kaggle T4/OpenCL\n"
            "Costo: $0 (GPU gratis Kaggle)\n\n"
            "¿Continuar?",
        ):
            return

        # Generar pares y lanzar
        def _worker():
            try:
                import importlib.util
                script = self.project_dir / "tools" / "run_mut_vs_wt_kaggle.py"
                if not script.exists():
                    script = self.project_dir / "multiagente_conn" / "tools" / "run_mut_vs_wt_kaggle.py"
                spec = importlib.util.spec_from_file_location("mut_wt", str(script))
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                pares = mod.generar_pares_mut_vs_wt(None)

                self.after(0, lambda: self._log("info", "═" * 60))
                self.after(0, lambda: self._log("info",
                    f"🔬 Lanzando comparación MUT vs WT con {len(pares)} péptidos:"))
                for p in pares:
                    self.after(0, lambda P=p: self._log("info",
                        f"  [{P['meta']['tipo']:8s}] {P['secuencia']} ({P['nombre']})"))

                # Convertir al formato esperado por _ejecutar_kaggle (dict simple)
                peptidos_kaggle = [{"nombre": p["nombre"], "secuencia": p["secuencia"]}
                                    for p in pares]
                result = self._ejecutar_kaggle(peptidos_kaggle, esperar=False, ns_override=25)
                if result and result.get("estado") == "enviado":
                    self.after(0, lambda: self._log("ok",
                        f"✓ Kernel MUT vs WT enviado: {result.get('url','?')}"))
                    self.after(0, lambda: messagebox.showinfo(
                        "MUT vs WT lanzado",
                        "Kernel subido a Kaggle. Refrescá el estado para ver progreso.\n"
                        "Cuando termine: usá 'Recuperar último' para los resultados."))
            except Exception as e:
                import traceback
                tb = traceback.format_exc()
                for line in tb.splitlines():
                    if line.strip():
                        self.after(0, lambda L=line: self._log("error", L))
                self.after(0, lambda: messagebox.showerror(
                    "Error MUT vs WT", f"{type(e).__name__}: {e}"))
            finally:
                self.after(2000, self._refrescar_estado)

        threading.Thread(target=_worker, daemon=True).start()

    def _sincronizar_botones_post(self):
        """Refresca botones ADMET + MUT vs WT según condiciones."""
        ok_admet, razon_admet = self._verificar_admet_habilitado()
        self._set_btn(self._btn_admet, ok_admet)
        if not ok_admet and not self._admet_running:
            self._btn_admet.configure(text=f"💊  ADMET · {razon_admet[:25]}")
        elif not self._admet_running:
            self._btn_admet.configure(text=i18n.t("kg_admet"))

        ok_mw, razon_mw = self._verificar_mut_wt_habilitado()
        self._set_btn(self._btn_mut_wt, ok_mw)
        if not ok_mw:
            self._btn_mut_wt.configure(text=f"🔬  MUT vs WT · {razon_mw[:25]}")
        else:
            self._btn_mut_wt.configure(text=i18n.t("kg_mut_wt"))

    def _sincronizar_blast_btn(self):
        """Refresca el estado del botón BLAST según los 3 criterios."""
        ok, razon = self._verificar_blast_habilitado()
        self._set_btn(self._btn_blast, ok)
        if not ok:
            self._btn_blast.configure(text=f"🛡️  BLAST · {razon[:30]}")
        else:
            self._btn_blast.configure(text=i18n.t("kg_blast"))

    def _on_recuperar_ultimo(self):
        """Lista kernels remotos y baja el output del más reciente que esté completado."""
        if not self._runner_disponible:
            messagebox.showerror("Kaggle no disponible", self._error_runner)
            return

        self._log("info", "📥 Buscando el último kernel completado en Kaggle…")
        self._set_btn(self._btn_recuperar, False)

        def _worker():
            try:
                kernels = self._listar_kernels(limit=10)
                if not kernels:
                    self.after(0, lambda: self._log("warn", "No se encontraron kernels recientes."))
                    self.after(0, lambda: messagebox.showinfo(
                        "Recuperar",
                        "No se encontraron kernels recientes con prefijo conn-cure-openmm en tu cuenta de Kaggle."))
                    return

                # Mostrar los 5 más recientes en el log
                self.after(0, lambda: self._log("info", f"Encontrados {len(kernels)} kernels recientes:"))
                for k in kernels[:5]:
                    status = k.get("status", "?")
                    self.after(0, lambda K=k, S=status:
                        self._log("info", f"  • {K['slug']}  →  {S}"))

                completados = [k for k in kernels if any(s in k.get("status","") for s in ("complete","succeeded"))]
                if not completados:
                    self.after(0, lambda: self._log("warn",
                        "Ninguno está en estado COMPLETE. ¿Sigue corriendo o falló?"))
                    self.after(0, lambda: messagebox.showwarning(
                        "Sin kernels completados",
                        "Encontré kernels recientes pero ninguno está en estado COMPLETE.\n\n"
                        "Estados encontrados:\n" +
                        "\n".join(f"  {k['slug']}: {k.get('status','?')}" for k in kernels[:5])))
                    return

                objetivo = completados[0]
                self.after(0, lambda O=objetivo: self._log("info",
                    f"Descargando output de {O['slug']}…"))

                res = self._recuperar_kernel(objetivo["slug"])
                if res.get("ok"):
                    msg = res.get("mensaje","Recuperado")
                    self.after(0, lambda M=msg: self._log("ok", f"✓ {M}"))
                    self.after(0, lambda M=msg: messagebox.showinfo(
                        "Recuperación exitosa",
                        f"{M}\n\nArchivo guardado en results/md_real/"))
                    self.after(0, self._refrescar_estado)
                else:
                    err = res.get("mensaje","desconocido")
                    self.after(0, lambda E=err: self._log("error", f"❌ {E}"))
                    self.after(0, lambda E=err: messagebox.showerror(
                        "Recuperación falló",
                        f"No se pudo descargar el output:\n\n{E}"))
            except Exception as e:
                import traceback
                tb = traceback.format_exc()
                for line in tb.splitlines():
                    if line.strip():
                        self.after(0, lambda L=line: self._log("error", L))
                self.after(0, lambda: messagebox.showerror(
                    "Error inesperado", f"{type(e).__name__}: {e}"))
            finally:
                self.after(0, lambda: self._set_btn(self._btn_recuperar, True))

        threading.Thread(target=_worker, daemon=True).start()

    def _abrir_url_kernel(self, event=None):
        url = self._detalle_vars["url"].get()
        if url and url.startswith("http"):
            webbrowser.open(url)

    def _abrir_carpeta_resultados(self):
        import os
        # self.project_dir YA apunta a multiagente_conn/ — NO duplicar el nombre.
        # Corrección 2026-05-19: bug que creaba multiagente_conn/multiagente_conn/results/md_real
        ruta = self.project_dir / "results" / "md_real"
        if not ruta.exists():
            # Fallback histórico: si por alguna razón project_dir apunta más arriba
            alt = self.project_dir / "multiagente_conn" / "results" / "md_real"
            if alt.exists():
                ruta = alt
            else:
                # Solo crear si NINGUNA de las dos existe (caso primera vez)
                ruta.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(ruta))
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), f"No se pudo abrir la carpeta:\n{e}")
