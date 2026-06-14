"""
molecular_atlas_panel.py - Vista Atlas Molecular por candidato.

Muestra los candidatos peptidicos priorizados con:
  Peptido | Gen | Mutacion | HLA | MHCflurry | NetMHCpan | Score A+B+C
  Cobertura | Seguridad | Tier | Prioridad

Vista interna: muestra secuencias para inspeccion tecnica local. No esta pensada
para capturas publicas ni distribucion externa.
"""
from __future__ import annotations

import csv
import html
import json
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from datetime import datetime
import webbrowser

import gui.theme as theme
import gui.i18n as i18n


# Mapeo gen -> subtipo molecular descriptivo (publico, no revela receta)
SUBTYPE_LABELS = {
    "KCNJ5":   "potassium-channel APA",
    "CACNA1D": "calcium-channel APA",
    "ATP1A1":  "Na+/K+-ATPase APA",
    "ATP2B3":  "PMCA pump-driven APA",
    "CTNNB1":  "beta-catenin APA",
    "CYP11B2": "EXCLUDED (steroidogenic)",
    "CYP11B1": "EXCLUDED (steroidogenic)",
    "STAR":    "EXCLUDED (steroidogenic)",
    "CYP11A1": "EXCLUDED (steroidogenic)",
}

# Estado de seguridad segun veredicto BLAST
SAFETY_BADGE = {
    "OPTIMO":                    ("APPROVED",      "#1b5e20"),
    "BAJO_RIESGO":               ("LOW RISK",      "#33691e"),
    "RIESGO_MEDIO":              ("MEDIUM RISK",   "#f57f17"),
    "RIESGO_ALTO_AUTOINMUNIDAD": ("HIGH RISK",     "#b71c1c"),
    "SEGURO":                    ("SAFE",          "#1b5e20"),
    "SEGURO_PANEL_COMPLETO":      ("SAFE PANEL",    "#1b5e20"),
    "REVISAR":                   ("REVIEW",        "#f57f17"),
    "VETO_CRITICO":              ("VETO",          "#b71c1c"),
}

PRIORITY_LABEL = {
    "OPTIMO":                    "high",
    "BAJO_RIESGO":               "high",
    "RIESGO_MEDIO":              "medium",
    "RIESGO_ALTO_AUTOINMUNIDAD": "low / review",
    "SEGURO":                    "high",
    "SEGURO_PANEL_COMPLETO":      "high",
    "REVISAR":                   "review",
    "VETO_CRITICO":              "exclude",
}

SAFETY_SEVERITY = {
    "": 0,
    "OPTIMO": 1,
    "BAJO_RIESGO": 1,
    "SEGURO": 1,
    "SEGURO_PANEL_COMPLETO": 1,
    "RIESGO_MEDIO": 2,
    "REVISAR": 2,
    "RIESGO_ALTO_AUTOINMUNIDAD": 3,
    "VETO_CRITICO": 3,
}


class MolecularAtlasPanel(ttk.Frame):
    """Vista Atlas Molecular APA — agrupa candidatos por subtipo molecular."""

    def __init__(self, parent: tk.Widget, project_dir: Path,
                 notebook: ttk.Notebook | None = None,
                 console_panel: tk.Widget | None = None):
        super().__init__(parent)
        self.project_dir = Path(project_dir)
        # project_dir ya apunta a .../PA_GUI/multiagente_conn/ (no a PA_GUI/)
        self.sesiones_dir = self.project_dir / "results" / "sesiones"
        self.reportes_dir = self.project_dir / "results" / "reportes"
        self._current_rows: list[dict] = []
        self._current_cocktail: dict | None = None
        self._latest_report: Path | None = None
        # Referencias opcionales para embed de subprocess output en el panel
        # Consola de la GUI (mejor que ventana separada CREATE_NEW_CONSOLE)
        self._notebook = notebook
        self._console_panel = console_panel
        self._running_proc: subprocess.Popen | None = None

        self._build_ui()
        self.refresh()

    # ── Helpers para output al panel Consola embebido ─────────────────────────

    def _log_to_console(self, line: str):
        """Envia una linea al panel Consola de la GUI (si esta disponible)."""
        if self._console_panel is not None and hasattr(
                self._console_panel, "agregar_linea"):
            try:
                # Thread-safe: usar after() para llamar desde main thread
                self.after(0, self._console_panel.agregar_linea, line)
            except Exception:
                pass

    def _switch_to_console_tab(self):
        """Cambia automaticamente a la pestaña Consola si esta disponible."""
        if self._notebook is not None:
            try:
                # La pestaña Consola es la #1 segun el orden actual
                self._notebook.select(1)
            except Exception:
                pass

    def _spawn_subprocess_with_console_redirect(
            self, cmd: list[str], env: dict | None = None, prefix: str = ""):
        """Lanza subprocess en background y redirige stdout al panel Consola.

        Si no hay panel Consola disponible, cae a CREATE_NEW_CONSOLE como antes.
        """
        if self._console_panel is None:
            # Fallback: ventana nueva (comportamiento original)
            kwargs = {"cwd": str(self.project_dir)}
            if env is not None:
                kwargs["env"] = env
            if sys.platform == "win32":
                kwargs["creationflags"] = 0x00000010  # CREATE_NEW_CONSOLE
            subprocess.Popen(cmd, **kwargs)
            return

        # Modo embebido: capturar stdout y enviar al panel Consola
        self._switch_to_console_tab()
        self._log_to_console("=" * 78)
        self._log_to_console(f"{prefix} Iniciado: {datetime.now().strftime('%H:%M:%S')}")
        self._log_to_console(f"{prefix} Comando: {' '.join(cmd)}")
        self._log_to_console("=" * 78)

        def _reader_thread():
            try:
                kwargs = {
                    "cwd": str(self.project_dir),
                    "stdout": subprocess.PIPE,
                    "stderr": subprocess.STDOUT,
                    "text": True,
                    "bufsize": 1,
                    "encoding": "utf-8",
                    "errors": "replace",
                }
                if env is not None:
                    kwargs["env"] = env
                if sys.platform == "win32":
                    # Evita ventana negra fugaz en Windows
                    kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
                proc = subprocess.Popen(cmd, **kwargs)
                self._running_proc = proc
                assert proc.stdout is not None
                for line in proc.stdout:
                    self._log_to_console(line.rstrip())
                proc.wait()
                self._log_to_console("=" * 78)
                self._log_to_console(
                    f"{prefix} Terminado (exit={proc.returncode}) "
                    f"@ {datetime.now().strftime('%H:%M:%S')}"
                )
                self._log_to_console("=" * 78)
                self._running_proc = None
                # Auto-refresh Atlas al terminar
                self.after(500, self.refresh)
            except Exception as e:
                self._log_to_console(f"[ERROR runner] {type(e).__name__}: {e}")
                self._running_proc = None

        threading.Thread(target=_reader_thread, daemon=True).start()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _fill_menu(self, menu, items_keyed):
        """(Re)llena un menu desde items con CLAVES i18n -> permite re-traducir."""
        menu.delete(0, "end")
        for item in items_keyed:
            if item is None:
                menu.add_separator()
                continue
            label_key, command = item
            menu.add_command(label=i18n.t(label_key), command=command)

    def _add_menu_button(
            self,
            parent: tk.Widget,
            text_key: str,
            items_keyed: list[tuple[str, callable] | None],
    ):
        """Crea un menu compacto (etiquetas por CLAVE i18n). Guarda el spec para
        que apply_lang() pueda re-traducir boton + items."""
        button = ttk.Menubutton(parent, text=i18n.t(text_key))
        menu = tk.Menu(button, tearoff=0)
        self._fill_menu(menu, items_keyed)
        button["menu"] = menu
        button.menu = menu  # mantener referencia Tk/Python
        button.pack(side="right", padx=(0, 6))
        self._menu_specs.append((button, text_key, menu, items_keyed))
        return button

    def _build_ui(self):
        t = theme.get()

        # Refs para i18n / apply_lang
        self._i18n_widgets = []          # [(widget, key, prefix)]
        self._menu_specs = []            # [(button, text_key, menu, items_keyed)]
        self._col_keys = {}              # col -> i18n key (headings)

        # Header
        header = ttk.Frame(self)
        header.pack(fill="x", padx=10, pady=(10, 4))

        self._title_lbl = ttk.Label(
            header,
            text=i18n.t("atlas_title"),
            font=("Segoe UI", 14, "bold"),
            foreground=t.get("fg_strong", "#0d2c54"),
        )
        self._title_lbl.pack(side="left")
        self._i18n_widgets.append((self._title_lbl, "atlas_title", ""))

        self._refresh_btn = ttk.Button(
            header,
            text="↻ " + i18n.t("atlas_refresh"),
            command=self.refresh,
        )
        self._refresh_btn.pack(side="right")
        self._i18n_widgets.append((self._refresh_btn, "atlas_refresh", "↻ "))

        self._help_btn = ttk.Button(
            header, text=i18n.t("atlas_help_btn"), command=self.show_help)
        self._help_btn.pack(side="right", padx=(0, 6))
        self._i18n_widgets.append((self._help_btn, "atlas_help_btn", ""))

        self._add_menu_button(
            header,
            "atlas_menu_advanced",
            [
                ("atlas_run_all", self._run_full_pipeline),
            ],
        )

        self._add_menu_button(
            header,
            "atlas_menu_reports",
            [
                ("atlas_open_report", self._open_latest_report),
                ("atlas_export_cocktail", self._export_cocktail),
            ],
        )

        self._add_menu_button(
            header,
            "atlas_menu_actions",
            [
                ("atlas_optimize_latam", self._run_latam_optimizer),
                ("atlas_validate_latam_top", self._run_latam_top_validator),
                ("atlas_prelab_package", self._run_prelab_package),
                ("atlas_prelab_gate", self._run_prelab_gate_validator),
                ("atlas_survival_optimizer", self._run_survival_optimizer),
                ("atlas_close_prelab_lot", self._run_prelab_lot_closer),
                None,
                ("atlas_run_expansion", self._run_expansion),
            ],
        )

        # Subtitulo / disclaimer
        subtitle = ttk.Label(
            self,
            text=i18n.t("atlas_subtitle"),
            font=("Segoe UI", 9, "italic"),
            foreground="#555555",
            wraplength=900,
            justify="left",
        )
        subtitle.pack(fill="x", padx=10, pady=(0, 8))
        self._i18n_widgets.append((subtitle, "atlas_subtitle", ""))

        self.summary_var = tk.StringVar(value="")
        ttk.Label(
            self,
            textvariable=self.summary_var,
            font=("Segoe UI", 9, "bold"),
            foreground=t.get("fg", "#1f2933"),
            wraplength=1100,
            justify="left",
        ).pack(fill="x", padx=10, pady=(0, 6))

        # Marco para la tabla
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=10, pady=4)

        cols = (
            "peptide", "gene", "mutation", "subtype", "hla",
            "mhcflurry", "netmhc", "abc", "coverage",
            "safety", "tier", "priority",
        )
        self.tree = ttk.Treeview(
            table_frame, columns=cols, show="headings", height=14
        )

        headings = {
            "peptide":   i18n.t("atlas_col_peptide"),
            "gene":      i18n.t("atlas_col_gene"),
            "mutation":  i18n.t("atlas_col_mutation"),
            "subtype":   i18n.t("atlas_col_subtype"),
            "hla":       i18n.t("atlas_col_hla"),
            "mhcflurry": i18n.t("atlas_col_mhcflurry"),
            "netmhc":    i18n.t("atlas_col_netmhc"),
            "abc":       i18n.t("atlas_col_abc"),
            "coverage":  i18n.t("atlas_col_coverage"),
            "safety":    i18n.t("atlas_col_safety"),
            "tier":      i18n.t("atlas_col_tier"),
            "priority":  i18n.t("atlas_col_priority"),
        }
        widths = {
            "peptide":   115,
            "gene":       78,
            "mutation":   105,
            "subtype":    165,
            "hla":        135,
            "mhcflurry":  140,
            "netmhc":     150,
            "abc":        150,
            "coverage":    95,
            "safety":     120,
            "tier":       110,
            "priority":   150,
        }
        for c in cols:
            self.tree.heading(c, text=headings[c])
            self.tree.column(c, width=widths[c], anchor="center")
            self._col_keys[c] = f"atlas_col_{c}"

        # Scrollbar
        sb = ttk.Scrollbar(table_frame, orient="vertical",
                           command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal",
                            command=self.tree.xview)
        self.tree.configure(yscrollcommand=sb.set, xscrollcommand=hsb.set)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<Double-1>", lambda _event: self._open_latest_report())

        # Tags para colores por riesgo
        self.tree.tag_configure("optimo",
                                background="#e8f5e9", foreground="#1b5e20")
        self.tree.tag_configure("bajo",
                                background="#f1f8e9", foreground="#33691e")
        self.tree.tag_configure("medio",
                                background="#fff8e1", foreground="#e65100")
        self.tree.tag_configure("alto",
                                background="#ffebee", foreground="#b71c1c")
        self.tree.tag_configure("excluded",
                                background="#eceff1", foreground="#546e7a")

        # Pie con leyenda
        legend = ttk.Frame(self)
        legend.pack(fill="x", padx=10, pady=(6, 4))
        legend_lbl = ttk.Label(
            legend, text=i18n.t("atlas_legend"),
            font=("Segoe UI", 8, "italic"),
            foreground="#666",
            wraplength=900,
            justify="left",
        )
        legend_lbl.pack(side="left")
        self._i18n_widgets.append((legend_lbl, "atlas_legend", ""))

        # Footer con timestamp
        self.footer_var = tk.StringVar(value="")
        ttk.Label(
            self, textvariable=self.footer_var,
            font=("Segoe UI", 8),
            foreground="#888",
        ).pack(side="bottom", pady=4)

    # ── i18n ──────────────────────────────────────────────────────────────────

    def show_help(self):
        top = tk.Toplevel(self)
        top.title(i18n.t("atlas_help_title"))
        top.configure(bg="#0b1220")
        top.geometry("720x500")
        txt = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                      font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        txt.insert("end", i18n.t("atlas_help_en") if i18n.is_english()
                   else i18n.t("atlas_help_es"))
        txt.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    def apply_lang(self):
        """Re-traduce header/subtitulo/leyenda/botones, menus y headers de tabla."""
        for widget, key, prefix in getattr(self, "_i18n_widgets", []):
            try:
                widget.configure(text=prefix + i18n.t(key))
            except Exception:
                pass
        for button, text_key, menu, items_keyed in getattr(self, "_menu_specs", []):
            try:
                button.configure(text=i18n.t(text_key))
                self._fill_menu(menu, items_keyed)
            except Exception:
                pass
        for col, key in getattr(self, "_col_keys", {}).items():
            try:
                self.tree.heading(col, text=i18n.t(key))
            except Exception:
                pass

    # ── Run expansion ─────────────────────────────────────────────────────────

    def _run_expansion(self):
        """Lanza wrapper run_expanded_expansion.py en subprocess.

        Muestra confirmacion antes de ejecutar porque el proceso es largo
        (puede tardar varios minutos en epitope_expander, sin contar
        BLAST/NetMHCpan posteriores).
        """
        # Confirmacion explicita
        confirm = messagebox.askyesno(
            title=i18n.t("atlas_confirm_title"),
            message=i18n.t("atlas_confirm_msg"),
            default="no",
            icon="question",
        )
        if not confirm:
            return

        # Verificar que el wrapper existe (project_dir = .../multiagente_conn)
        wrapper = self.project_dir / "tools" / "run_expanded_expansion.py"
        if not wrapper.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_wrapper_missing").format(p=wrapper),
            )
            return

        # Verificar que el JSON input existe
        input_json = (self.project_dir / "inputs_expanded"
                      / "driver_mutations_expanded_v1.json")
        if not input_json.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_json_missing").format(p=input_json),
            )
            return

        # Entorno con UTF-8 + unbuffered para que el output se vea en vivo
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.run_expanded_expansion"],
                env=env,
                prefix="[EXPANSION]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_running_title"),
                message=i18n.t("atlas_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_expansion").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    # ── Run full pipeline (force re-run all 14 tools) ────────────────────────

    def _run_full_pipeline(self):
        """Lanza Asistente Maestro --run-all en subprocess.

        Re-corre TODAS las herramientas ignorando timestamps. Necesario despues
        de una expansion porque el dashboard normal NO detecta candidatos
        nuevos (solo mira si existe JSON reciente por herramienta).

        Tiempo total estimado: 30-50 minutos. BLAST EBI es el cuello de
        botella (~30s por candidato top).
        """
        # Confirmacion explicita con tiempo estimado
        confirm = messagebox.askyesno(
            title=i18n.t("atlas_runall_confirm_title"),
            message=i18n.t("atlas_runall_confirm_msg"),
            default="no",
            icon="warning",
        )
        if not confirm:
            return

        # Preparar entorno con flag para usar el set EXPANDIDO de mutaciones.
        env = os.environ.copy()
        env["CONN_CURE_EXPANDED_SET"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.asistente_maestro", "--run-all"],
                env=env,
                prefix="[RUN-ALL EXPANDED]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_runall_running_title"),
                message=i18n.t("atlas_runall_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_pipeline").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    def _run_latam_optimizer(self):
        """Genera reporte local para mejorar cobertura oficial South America."""
        tool = self.project_dir / "tools" / "latam_coverage_optimizer.py"
        if not tool.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_latam_missing").format(p=tool),
            )
            return

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.latam_coverage_optimizer", "--open"],
                env=env,
                prefix="[LATAM OPT]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_latam_running_title"),
                message=i18n.t("atlas_latam_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_latam").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    def _run_latam_top_validator(self):
        """Valida top 5 del optimizador LATAM con BLAST + seguridad + A+B+C."""
        tool = self.project_dir / "tools" / "latam_top_validator.py"
        if not tool.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_latam_top_missing").format(p=tool),
            )
            return

        confirm = messagebox.askyesno(
            title=i18n.t("atlas_latam_top_confirm_title"),
            message=i18n.t("atlas_latam_top_confirm_msg"),
            default="no",
            icon="warning",
        )
        if not confirm:
            return

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.latam_top_validator", "--top", "5", "--open"],
                env=env,
                prefix="[LATAM TOP5]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_latam_top_running_title"),
                message=i18n.t("atlas_latam_top_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_latam_top").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    # ── Data loading ──────────────────────────────────────────────────────────

    def _run_prelab_package(self):
        """Genera Top20/Reserva/Rescate para reducir fragilidad pre-lab."""
        tool = self.project_dir / "tools" / "prelab_expansion_package.py"
        if not tool.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_prelab_missing").format(p=tool),
            )
            return

        confirm = messagebox.askyesno(
            title=i18n.t("atlas_prelab_confirm_title"),
            message=i18n.t("atlas_prelab_confirm_msg"),
            default="yes",
            icon="question",
        )
        if not confirm:
            return

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.prelab_expansion_package",
                     "--include-synthetic", "--open"],
                env=env,
                prefix="[PRE-LAB]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_prelab_running_title"),
                message=i18n.t("atlas_prelab_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_prelab").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    def _run_prelab_gate_validator(self):
        """Valida pendientes del paquete pre-lab con BLAST + seguridad + A+B+C."""
        tool = self.project_dir / "tools" / "prelab_gate_validator.py"
        if not tool.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_prelab_gate_missing").format(p=tool),
            )
            return

        confirm = messagebox.askyesno(
            title=i18n.t("atlas_prelab_gate_confirm_title"),
            message=i18n.t("atlas_prelab_gate_confirm_msg"),
            default="no",
            icon="warning",
        )
        if not confirm:
            return

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.prelab_gate_validator",
                     "--top", "10", "--open"],
                env=env,
                prefix="[PRE-LAB GATE]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_prelab_gate_running_title"),
                message=i18n.t("atlas_prelab_gate_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_prelab_gate").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    def _run_survival_optimizer(self):
        """Calcula probabilidad conservadora de supervivencia wet-lab."""
        tool = self.project_dir / "tools" / "wetlab_survival_optimizer.py"
        if not tool.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_survival_missing").format(p=tool),
            )
            return

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.wetlab_survival_optimizer",
                     "--max-panel", "30", "--open"],
                env=env,
                prefix="[SURVIVAL]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_survival_running_title"),
                message=i18n.t("atlas_survival_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_survival").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    def _run_prelab_lot_closer(self):
        """Cierra un lote: paquete pre-lab + survival + decision siguiente."""
        tool = self.project_dir / "tools" / "prelab_lot_closer.py"
        if not tool.exists():
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_close_lot_missing").format(p=tool),
            )
            return

        confirm = messagebox.askyesno(
            title=i18n.t("atlas_close_lot_confirm_title"),
            message=i18n.t("atlas_close_lot_confirm_msg"),
            default="yes",
            icon="question",
        )
        if not confirm:
            return

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self._spawn_subprocess_with_console_redirect(
                cmd=[sys.executable, "-u", "-m",
                     "tools.prelab_lot_closer",
                     "--include-synthetic", "--open"],
                env=env,
                prefix="[CLOSE-LOT]",
            )
            messagebox.showinfo(
                title=i18n.t("atlas_close_lot_running_title"),
                message=i18n.t("atlas_close_lot_running_msg"),
            )
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=i18n.t("atlas_err_launch_close_lot").format(
                    err=f"{type(e).__name__}: {e}"),
            )

    def _load_latest_json(self, pattern: str) -> tuple[dict | None, Path | None]:
        """Lee el JSON mas reciente que matchee patron en sesiones/."""
        if not self.sesiones_dir.exists():
            return None, None
        files = sorted(self.sesiones_dir.glob(pattern),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        if not files:
            return None, None
        try:
            return json.loads(files[0].read_text(encoding="utf-8")), files[0]
        except Exception:
            return None, files[0]

    @staticmethod
    def _peptide_key(peptide: object) -> str:
        return str(peptide or "").strip().upper()

    @staticmethod
    def _fmt_number(value: object, decimals: int = 1) -> str:
        try:
            return f"{float(value):.{decimals}f}"
        except (TypeError, ValueError):
            return "-"

    def _new_row(self, peptide: str) -> dict:
        return {
            "peptide": peptide,
            "gene": "?",
            "mutation": "-",
            "subtype": "uncharacterized subtype",
            "hla": "-",
            "mhcflurry": "-",
            "netmhc": "-",
            "abc": "-",
            "coverage": "-",
            "safety": "not yet evaluated",
            "tier": "to classify",
            "priority": "to evaluate",
            "mhcflurry_ic50": None,
            "netmhc_ic50": None,
            "netmhc_rank": None,
            "abc_score": None,
            "abc_verdict": "",
            "coverage_pct": None,
            "tier_full": "",
            "safety_gate": "",
            "send_to_lab_allowed": "",
            "survival_prob_pct": None,
            "structure_ok": None,
            "source_section": "",
            "lot_decision": "",
            "_severity_key": "",
            "_in_cocktail": False,
            "_source": set(),
        }

    def _row_for(self, rows: dict[str, dict], peptide: object) -> dict | None:
        key = self._peptide_key(peptide)
        if not key:
            return None
        if key not in rows:
            rows[key] = self._new_row(key)
        return rows[key]

    @staticmethod
    def _set_gene(row: dict, gene: object, mutation: object = None):
        gen = str(gene or "").strip().upper()
        if gen:
            row["gene"] = gen
            row["subtype"] = SUBTYPE_LABELS.get(gen, "uncharacterized subtype")
        mut = str(mutation or "").strip()
        if mut:
            row["mutation"] = mut

    def _set_safety(self, row: dict, verdict: object):
        key = str(verdict or "").strip().upper()
        if not key:
            return
        current = row.get("_severity_key", "")
        if SAFETY_SEVERITY.get(key, 0) >= SAFETY_SEVERITY.get(current, 0):
            row["_severity_key"] = key
            row["safety"] = SAFETY_BADGE.get(key, (key, "#888"))[0]

    @staticmethod
    def _short_tier(tier: object) -> str:
        t = str(tier or "")
        if t.startswith("TIER_1"):
            return "TIER 1 driver"
        if t.startswith("TIER_2"):
            return "TIER 2 TAA"
        if t.startswith("TIER_X"):
            return "TIER X"
        return "to classify"

    def _compute_priority(self, row: dict) -> str:
        sev = row.get("_severity_key", "")
        tier = row.get("tier_full", "")
        subtype = row.get("subtype", "")
        score = row.get("abc_score")
        if "EXCLUDED" in subtype or tier.startswith("TIER_2") or sev == "VETO_CRITICO":
            return "exclude immunology"
        if row.get("safety_gate") == "READY_PRELAB_NATIVE" and row.get("send_to_lab_allowed") == "YES":
            if row.get("structure_ok") is True:
                return "shortlist pre-lab"
            return "needs 3D"
        if sev in ("RIESGO_ALTO_AUTOINMUNIDAD", "RIESGO_MEDIO", "REVISAR"):
            return "safety review"
        if row.get("_in_cocktail"):
            if isinstance(score, (int, float)) and score >= 55:
                return "top validation"
            return "cocktail support"
        if tier.startswith("TIER_1"):
            return "validate next"
        return PRIORITY_LABEL.get(sev, "to evaluate")

    def _ingest_netmhc(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        for c in data.get("candidatos", []):
            row = self._row_for(rows, c.get("peptide"))
            if not row:
                continue
            self._set_gene(row, c.get("gen_origen"), c.get("mutacion"))
            row["_source"].add("NetMHCpan")
            allele = c.get("netmhcpan_best_allele") or "-"
            strong = c.get("netmhcpan_n_strong")
            row["hla"] = allele
            if isinstance(strong, int) and strong > 1:
                row["hla"] = f"{allele} (+{strong - 1} strong)"
            row["mhcflurry_ic50"] = c.get("mhcflurry_ic50_min")
            row["mhcflurry"] = (
                f"{self._fmt_number(c.get('mhcflurry_ic50_min'))} nM "
                f"({c.get('mhcflurry_veredicto') or '-'})"
            )
            row["netmhc_ic50"] = c.get("netmhcpan_best_ic50")
            row["netmhc_rank"] = c.get("netmhcpan_best_percentile_rank")
            row["netmhc"] = (
                f"{self._fmt_number(c.get('netmhcpan_best_ic50'))} nM / "
                f"{self._fmt_number(c.get('netmhcpan_best_percentile_rank'), 2)}%"
            )

    def _ingest_mhcflurry(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        should_seed = not rows
        for c in data.get("candidatos_validados", []):
            peptide = c.get("secuencia")
            key = self._peptide_key(peptide)
            if not should_seed and key not in rows:
                continue
            row = self._row_for(rows, peptide)
            if not row:
                continue
            self._set_gene(row, c.get("gen"), c.get("mutacion"))
            row["_source"].add("MHCflurry")
            row["mhcflurry_ic50"] = c.get("ic50_min_nM")
            row["mhcflurry"] = (
                f"{self._fmt_number(c.get('ic50_min_nM'))} nM "
                f"({c.get('veredicto') or '-'})"
            )

    def _ingest_categorizer(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        should_seed = not rows
        for c in data.get("candidatos", []):
            peptide = c.get("peptide")
            key = self._peptide_key(peptide)
            if not should_seed and key not in rows:
                continue
            row = self._row_for(rows, peptide)
            if not row:
                continue
            self._set_gene(row, c.get("gen"), c.get("mutacion"))
            row["_source"].add("Categorizer")
            row["tier_full"] = c.get("tier") or ""
            row["tier"] = self._short_tier(c.get("tier"))

    def _ingest_extra_validations(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        for c in data.get("candidatos", []):
            row = self._row_for(rows, c.get("peptide"))
            if not row:
                continue
            self._set_gene(row, c.get("gen"))
            row["_source"].add("A+B+C")
            row["_in_cocktail"] = True
            if c.get("allele_referencia"):
                row["hla"] = c["allele_referencia"]
            if c.get("ic50_best_nM") is not None:
                row["netmhc_ic50"] = c.get("ic50_best_nM")
                row["netmhc"] = f"{self._fmt_number(c.get('ic50_best_nM'))} nM"
            score = c.get("score_abc") or {}
            row["abc_score"] = score.get("score_total_ABC")
            row["abc_verdict"] = score.get("veredicto") or ""
            if row["abc_score"] is not None:
                row["abc"] = (
                    f"{self._fmt_number(row['abc_score'])}/100 "
                    f"{row['abc_verdict']}"
                ).strip()
            cov = c.get("C_cobertura_hla") or {}
            row["coverage_pct"] = cov.get("cobertura_pct")
            if row["coverage_pct"] is not None:
                row["coverage"] = f"{self._fmt_number(row['coverage_pct'])}%"

    def _ingest_blast(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        for c in data.get("candidatos", []):
            row = self._row_for(rows, c.get("peptide"))
            if not row:
                continue
            self._set_gene(row, c.get("gen"))
            row["_source"].add("BLAST")
            self._set_safety(row, c.get("veredicto_seguridad"))

    def _ingest_cyp11b1(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        for c in data.get("candidatos", []):
            row = self._row_for(rows, c.get("peptide"))
            if not row:
                continue
            self._set_gene(row, c.get("gen_origen"), c.get("mutacion"))
            row["_source"].add("CYP11B1")
            self._set_safety(row, c.get("veredicto_cyp11b1"))

    def _ingest_steroidogenesis(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        for c in data.get("candidatos", []):
            row = self._row_for(rows, c.get("peptide"))
            if not row:
                continue
            self._set_gene(row, c.get("gen_origen"), c.get("mutacion"))
            row["_source"].add("Steroidogenesis")
            self._set_safety(row, c.get("veredicto_global"))

    def _ingest_prelab_package(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        sections = [
            "top20_experimental_screening",
            "top50_reserve",
            "review_required",
        ]
        for section in sections:
            for c in data.get(section) or []:
                row = self._row_for(rows, c.get("peptide"))
                if not row:
                    continue
                self._set_gene(row, c.get("gene"), c.get("mutation"))
                row["_source"].add("PreLab")
                row["safety_gate"] = c.get("safety_gate") or row.get("safety_gate", "")
                row["send_to_lab_allowed"] = c.get("send_to_lab_allowed") or row.get("send_to_lab_allowed", "")
                row["source_section"] = section
                if c.get("best_allele"):
                    row["hla"] = c["best_allele"]
                if c.get("ic50_min_nM") is not None:
                    row["mhcflurry_ic50"] = c.get("ic50_min_nM")
                    verdict = c.get("mhc_verdict") or "binder"
                    row["mhcflurry"] = f"{self._fmt_number(c.get('ic50_min_nM'))} nM ({verdict})"
                if c.get("abc_score") not in (None, ""):
                    row["abc_score"] = c.get("abc_score")
                    row["abc"] = f"{self._fmt_number(c.get('abc_score'))}/100"
                gate = str(c.get("safety_gate") or "")
                if gate == "READY_PRELAB_NATIVE":
                    row["safety"] = "READY PRELAB"
                    row["_severity_key"] = "OPTIMO"
                    row["tier"] = "PRELAB READY"
                    row["tier_full"] = "PRELAB_READY"
                elif gate == "REVIEW_METADATA_CONFLICT":
                    row["safety"] = "METADATA REVIEW"
                    row["_severity_key"] = "REVISAR"
                    row["tier"] = "REVIEW"
                elif gate:
                    row["tier"] = "PRELAB pending"

    def _ingest_survival_optimizer(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return
        for c in data.get("selected_panel") or []:
            row = self._row_for(rows, c.get("peptide"))
            if not row:
                continue
            self._set_gene(row, c.get("gene"), c.get("mutation"))
            row["_source"].add("Survival")
            row["safety_gate"] = c.get("safety_gate") or row.get("safety_gate", "")
            row["send_to_lab_allowed"] = c.get("send_to_lab_allowed") or row.get("send_to_lab_allowed", "")
            row["structure_ok"] = c.get("structure_ok")
            row["survival_prob_pct"] = c.get("survival_prob_pct")
            if c.get("hla"):
                row["hla"] = c["hla"]
            if c.get("ic50_min_nM") is not None:
                row["mhcflurry_ic50"] = c.get("ic50_min_nM")
                row["mhcflurry"] = f"{self._fmt_number(c.get('ic50_min_nM'))} nM"
            if c.get("abc_score") is not None:
                row["abc_score"] = c.get("abc_score")
                row["abc"] = f"{self._fmt_number(c.get('abc_score'))}/100"
            if c.get("survival_prob_pct") is not None:
                row["coverage"] = f"Psurv {self._fmt_number(c.get('survival_prob_pct'), 2)}%"
            if c.get("safety_gate") == "READY_PRELAB_NATIVE":
                row["safety"] = "READY PRELAB"
                row["_severity_key"] = "OPTIMO"
                row["tier"] = "PRELAB READY"
                row["tier_full"] = "PRELAB_READY"

    def _ingest_lot_closure(self, rows: dict[str, dict], data: dict | None):
        if not data:
            return

        def apply_row(c: dict, section: str):
            row = self._row_for(rows, c.get("peptide"))
            if not row:
                return
            self._set_gene(row, c.get("gene"), c.get("mutation"))
            row["_source"].add("LotClosure")
            row["source_section"] = section
            row["lot_decision"] = (data.get("decision") or {}).get("decision") or ""
            row["safety_gate"] = c.get("safety_gate") or row.get("safety_gate", "")
            row["send_to_lab_allowed"] = c.get("send_to_lab_allowed") or row.get("send_to_lab_allowed", "")
            row["structure_ok"] = c.get("structure_ok")
            row["survival_prob_pct"] = c.get("survival_prob_pct")
            if c.get("hla"):
                row["hla"] = c["hla"]
            if c.get("ic50_min_nM") is not None:
                row["mhcflurry_ic50"] = c.get("ic50_min_nM")
                row["mhcflurry"] = f"{self._fmt_number(c.get('ic50_min_nM'))} nM"
            if c.get("abc_score") is not None:
                row["abc_score"] = c.get("abc_score")
                row["abc"] = f"{self._fmt_number(c.get('abc_score'))}/100"
            if c.get("survival_prob_pct") is not None:
                row["coverage"] = f"Psurv {self._fmt_number(c.get('survival_prob_pct'), 2)}%"
            if c.get("safety_gate") == "READY_PRELAB_NATIVE":
                row["safety"] = "READY PRELAB"
                row["_severity_key"] = "OPTIMO"
                row["tier"] = "PRELAB READY"
                row["tier_full"] = "PRELAB_READY"
            elif c.get("safety_gate") == "REVIEW_METADATA_CONFLICT":
                row["safety"] = "METADATA REVIEW"
                row["_severity_key"] = "REVISAR"
                row["tier"] = "REVIEW"

        for c in data.get("ready_now") or []:
            apply_row(c, "ready_now")
        for c in data.get("pending_validation") or []:
            apply_row(c, "pending_validation")
        for c in data.get("review_only") or []:
            apply_row(c, "review_only")

    def _finalize_rows(self, rows: dict[str, dict]) -> list[dict]:
        out = []
        for row in rows.values():
            if "EXCLUDED" in row["subtype"] and not row.get("_severity_key"):
                row["safety"] = "EXCLUDED"
                row["_severity_key"] = "VETO_CRITICO"
            row["priority"] = self._compute_priority(row)
            row["_source"] = ", ".join(sorted(row["_source"]))
            out.append(row)

        def sort_key(row: dict):
            score = row.get("abc_score")
            score_sort = -float(score) if isinstance(score, (int, float)) else 999
            excluded = (
                "EXCLUDED" in row.get("subtype", "")
                or str(row.get("tier_full", "")).startswith("TIER_2")
                or row.get("_severity_key") == "VETO_CRITICO"
            )
            if row.get("safety_gate") == "READY_PRELAB_NATIVE" and row.get("send_to_lab_allowed") == "YES":
                group = 0
            elif row.get("safety_gate"):
                group = 1
            elif row.get("_in_cocktail") and row.get("_severity_key") not in {
                "RIESGO_ALTO_AUTOINMUNIDAD", "RIESGO_MEDIO", "REVISAR",
            }:
                group = 2
            elif row.get("_in_cocktail"):
                group = 4
            else:
                group = 3
            if excluded:
                group = 5
            survival = row.get("survival_prob_pct")
            survival_sort = -float(survival) if isinstance(survival, (int, float)) else 999
            return (group, survival_sort, score_sort, row.get("gene", ""), row.get("peptide", ""))

        return sorted(out, key=sort_key)

    def _build_summary(self, rows: list[dict], cocktail: dict | None) -> str:
        ready = [
            r for r in rows
            if r.get("safety_gate") == "READY_PRELAB_NATIVE"
            and r.get("send_to_lab_allowed") == "YES"
        ]
        if ready:
            top = ", ".join(r.get("peptide", "") for r in ready[:5])
            return i18n.t("atlas_summary_prelab").format(n=len(ready), top=top)
        if cocktail:
            cov = cocktail.get("cobertura_pct", "-")
            alleles = ", ".join(cocktail.get("alelos_union", [])[:5]) or "-"
            verdict = str(cocktail.get("veredicto") or "").split("—")[0].strip()
            n = len(cocktail.get("aporte_por_peptido", []))
            return i18n.t("atlas_summary_cocktail").format(
                n=n, cov=cov, alleles=alleles, verdict=verdict or "-"
            )
        if rows:
            return i18n.t("atlas_summary_rows").format(n=len(rows))
        return i18n.t("atlas_summary_empty")

    def _build_atlas_data(self) -> tuple[list[dict], str, dict | None]:
        """Construye dataset por peptido. Devuelve (filas, timestamp_str, cocktail)."""
        netmhc, netmhc_path = self._load_latest_json("*_netmhcpan_validator.json")
        mhcflurry, mhcflurry_path = self._load_latest_json("*_mhcflurry_validator.json")
        extra, extra_path = self._load_latest_json("*_extra_validations_CORREGIDA.json")
        categorizer, cat_path = self._load_latest_json("*_candidate_categorizer.json")
        blast, blast_path = self._load_latest_json("*_blast_human_proteome.json")
        cyp11b1, cyp_path = self._load_latest_json("*_cyp11b1_check.json")
        steroid, steroid_path = self._load_latest_json("*_steroidogenesis_safety.json")
        prelab, prelab_path = self._load_latest_json("*_prelab_expansion_package.json")
        survival, survival_path = self._load_latest_json("*_wetlab_survival_optimizer.json")
        closure, closure_path = self._load_latest_json("*_prelab_lot_closure.json")

        rows: dict[str, dict] = {}
        self._ingest_netmhc(rows, netmhc)
        self._ingest_mhcflurry(rows, mhcflurry)
        self._ingest_categorizer(rows, categorizer)
        self._ingest_extra_validations(rows, extra)
        self._ingest_blast(rows, blast)
        self._ingest_cyp11b1(rows, cyp11b1)
        self._ingest_steroidogenesis(rows, steroid)
        self._ingest_prelab_package(rows, prelab)
        self._ingest_survival_optimizer(rows, survival)
        self._ingest_lot_closure(rows, closure)

        final_rows = self._finalize_rows(rows)
        cocktail = extra.get("cobertura_cocktail") if extra else None

        source_paths = [
            ("MHCflurry", mhcflurry_path),
            ("NetMHCpan", netmhc_path),
            ("A+B+C", extra_path),
            ("Tier", cat_path),
            ("BLAST", blast_path),
            ("CYP11B1", cyp_path),
            ("Steroid", steroid_path),
            ("PreLab", prelab_path),
            ("Survival", survival_path),
            ("Closure", closure_path),
        ]
        ts_parts = [f"{name}: {path.stem[:15]}" for name, path in source_paths if path]
        ts_str = " | ".join(ts_parts) if ts_parts else "no data loaded"

        return final_rows, ts_str, cocktail

    def _latest_report_file(self) -> Path | None:
        """Reporte HTML mas util para interpretar el Atlas actual."""
        if not self.reportes_dir.exists():
            return None
        pattern_groups = [
            ["CONN_CURE_Validacion_Avanzada_ABC*.html"],
            ["CONN_CURE_Categorizer_*.html"],
            ["CONN_CURE_NetMHCpan_*.html"],
            ["CONN_CURE_MHCflurryValidator_*.html"],
            ["CONN_CURE_CYP11B1_Check_*.html",
             "CONN_CURE_Steroidogenesis_Safety_*.html"],
            ["CONN_CURE_EpitopeExpander_*.html"],
            ["CONN_CURE_*.html"],
        ]
        for group in pattern_groups:
            files = []
            for pattern in group:
                files.extend(self.reportes_dir.glob(pattern))
            files = sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)
            if files:
                return files[0]
        return None

    def _open_path(self, path: Path):
        if sys.platform == "win32":
            os.startfile(str(path))  # type: ignore[attr-defined]
        else:
            webbrowser.open(path.resolve().as_uri())

    def _open_latest_report(self):
        report = self._latest_report_file()
        if not report:
            messagebox.showwarning(
                title=i18n.t("atlas_report_missing_title"),
                message=i18n.t("atlas_report_missing_msg"),
            )
            return
        self._latest_report = report
        try:
            self._open_path(report)
        except Exception as e:
            messagebox.showerror(
                title=i18n.t("atlas_error_title"),
                message=f"{type(e).__name__}: {e}",
            )

    def _render_cocktail_html(self, rows: list[dict], cocktail: dict | None) -> str:
        esc = html.escape
        generated = datetime.now().strftime("%Y-%m-%d %H:%M")
        cov = cocktail.get("cobertura_pct", "-") if cocktail else "-"
        verdict = cocktail.get("veredicto", "-") if cocktail else "-"
        html_rows = []
        for r in rows:
            html_rows.append(
                "<tr>"
                f"<td><code>{esc(str(r['peptide']))}</code></td>"
                f"<td>{esc(str(r['gene']))}</td>"
                f"<td>{esc(str(r['mutation']))}</td>"
                f"<td>{esc(str(r['hla']))}</td>"
                f"<td>{esc(str(r['mhcflurry']))}</td>"
                f"<td>{esc(str(r['netmhc']))}</td>"
                f"<td>{esc(str(r['abc']))}</td>"
                f"<td>{esc(str(r['coverage']))}</td>"
                f"<td>{esc(str(r['safety']))}</td>"
                f"<td>{esc(str(r['tier']))}</td>"
                "</tr>"
            )
        return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Cocktail final computacional</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#18212f}}
h1{{font-size:24px;margin-bottom:6px}}
.muted{{color:#667085;font-size:13px}}
.box{{border-left:4px solid #2563eb;background:#eff6ff;padding:12px;margin:14px 0}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th{{background:#1f2937;color:white;text-align:left;padding:7px}}
td{{border:1px solid #d0d5dd;padding:7px}}
code{{font-family:Consolas,monospace;background:#f2f4f7;padding:2px 4px}}
</style></head><body>
<h1>CONN-CURE - Cocktail final computacional</h1>
<p class="muted">Generado: {esc(generated)}. Vista privada/interna.</p>
<div class="box">
<p><b>Cobertura combinada estimada:</b> {esc(str(cov))}% LATAM.</p>
<p><b>Veredicto del pipeline:</b> {esc(str(verdict))}</p>
<p class="muted">Resumen in silico. No demuestra seguridad ni eficacia clinica; requiere validacion experimental independiente.</p>
</div>
<table>
<tr><th>Peptido</th><th>Gen</th><th>Mutacion</th><th>HLA</th><th>MHCflurry</th><th>NetMHCpan</th><th>A+B+C</th><th>Cobertura</th><th>Seguridad</th><th>Tier</th></tr>
{''.join(html_rows)}
</table>
</body></html>"""

    def _export_cocktail(self):
        rows = [r for r in self._current_rows if r.get("_in_cocktail")]
        if not rows:
            messagebox.showwarning(
                title=i18n.t("atlas_export_none_title"),
                message=i18n.t("atlas_export_none_msg"),
            )
            return

        self.reportes_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = self.reportes_dir / f"CONN_CURE_Cocktail_Final_{ts}.csv"
        html_path = self.reportes_dir / f"CONN_CURE_Cocktail_Final_{ts}.html"

        fields = [
            "peptide", "gene", "mutation", "subtype", "hla",
            "mhcflurry", "netmhc", "abc", "coverage",
            "safety", "tier", "priority", "_source",
        ]
        with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for r in rows:
                writer.writerow({field: r.get(field, "") for field in fields})

        html_path.write_text(
            self._render_cocktail_html(rows, self._current_cocktail),
            encoding="utf-8",
        )

        messagebox.showinfo(
            title=i18n.t("atlas_export_done_title"),
            message=i18n.t("atlas_export_done_msg").format(
                csv=csv_path.name, html=html_path.name
            ),
        )
        try:
            self._open_path(html_path)
        except Exception:
            pass

    # ── Refresh ───────────────────────────────────────────────────────────────

    def refresh(self):
        """Recarga datos y repinta la tabla."""
        # Limpiar tabla
        for item in self.tree.get_children():
            self.tree.delete(item)

        rows, ts_str, cocktail = self._build_atlas_data()
        self._current_rows = rows
        self._current_cocktail = cocktail
        self._latest_report = self._latest_report_file()
        self.summary_var.set(self._build_summary(rows, cocktail))

        if not rows:
            self.tree.insert("", "end", values=(
                "—", "—", "—", i18n.t("atlas_no_data"), "—", "—",
                "—", "—", "—", "—", "—", "—"
            ))
            self.footer_var.set(i18n.t("atlas_footer_empty"))
            return

        for r in rows:
            sev = r["_severity_key"]
            tag = ""
            if sev == "VETO_CRITICO":
                tag = "alto"
            elif "EXCLUDED" in r["subtype"]:
                tag = "excluded"
            elif sev == "OPTIMO":
                tag = "optimo"
            elif sev == "BAJO_RIESGO":
                tag = "bajo"
            elif sev == "RIESGO_MEDIO":
                tag = "medio"
            elif sev == "RIESGO_ALTO_AUTOINMUNIDAD":
                tag = "alto"
            elif sev == "SEGURO" or sev == "SEGURO_PANEL_COMPLETO":
                tag = "optimo"
            elif sev == "REVISAR":
                tag = "medio"

            self.tree.insert("", "end", values=(
                r["peptide"],
                r["gene"],
                r["mutation"],
                r["subtype"],
                r["hla"],
                r["mhcflurry"],
                r["netmhc"],
                r["abc"],
                r["coverage"],
                r["safety"],
                r["tier"],
                r["priority"],
            ), tags=(tag,) if tag else ())

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.footer_var.set(
            f"{i18n.t('atlas_footer_prefix')} {now_str} — {ts_str}"
        )
