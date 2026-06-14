"""
timestamps_panel.py — Pestana "Notario" de CONN-CURE GUI.

Interfaz visual al ots_manager:
  - Tabla de archivos vigilados con su estado (SIN ESTAMPAR / PENDIENTE / CONFIRMADO).
  - Botones para estampar, hacer upgrade, refrescar, verificar archivo individual.
  - Output en vivo en un text widget (no abre consola separada).

No toca el pipeline multiagente. Solo invoca el CLI ots_manager.py via subprocess.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import tkinter as tk
from tkinter import ttk

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k, default=None):
            return default if default else k
    i18n = _Stub()  # type: ignore


def _t(key: str, fallback: str = "") -> str:
    """Wrapper sobre i18n.t() que tolera fallback.

    La firma real de i18n.t() solo acepta 1 argumento; si la clave no
    existe devuelve la clave tal cual. Este wrapper detecta ese caso
    y usa el fallback si se provee.
    """
    try:
        val = i18n.t(key)
    except TypeError:
        # firma con default (stub)
        val = i18n.t(key, fallback)  # type: ignore[arg-type]
    except Exception:
        return fallback or key
    if val is None or val == "" or val == key:
        return fallback or key
    return val


# Rutas absolutas al ots_manager (vive fuera del proyecto PA_GUI).
IP_REGISTROS = Path("C:/DATA_LEAD_EC/IP_REGISTROS")
OTS_DIR = IP_REGISTROS / "_TOOLS" / "ots_manager"
OTS_MANAGER = OTS_DIR / "ots_manager.py"
OTS_CONFIG = OTS_DIR / "ots_config.json"


def _python_exe() -> str:
    """Forzar python.exe en vez de pythonw.exe.

    Si la GUI fue lanzada con pythonw.exe (sin consola), subprocess
    captura stdout/stderr vacios silenciosamente y el panel se queda
    en 0. Forzando python.exe se garantiza captura correcta del output.
    """
    exe = Path(sys.executable)
    if "pythonw" in exe.name.lower():
        candidate = exe.with_name("python.exe")
        if candidate.exists():
            return str(candidate)
    return str(exe)


PYTHON_EXE = _python_exe()

# Tag colores
COLOR_NO_OTS = "#c0392b"      # rojo
COLOR_PENDING = "#d68910"     # naranja
COLOR_CONFIRMED = "#1e8449"   # verde
COLOR_INFO = "#5d6d7e"


class TimestampsPanel(tk.Frame):
    """Pestana de gestion de OpenTimestamps integrada al GUI principal."""

    def __init__(self, parent, project_dir: Path | None = None):
        super().__init__(parent, bg="#1c1f26")
        self.project_dir = project_dir
        self._busy = False

        self._build_ui()
        self.after(200, self.refresh_status)

    # ---------- UI ----------
    def _build_ui(self) -> None:
        # Header
        top = tk.Frame(self, bg="#1c1f26")
        top.pack(fill="x", padx=12, pady=(10, 4))

        title = tk.Label(
            top,
            text=_t("notario_title", "Notario blockchain — OpenTimestamps"),
            font=("Segoe UI", 13, "bold"),
            fg="#ecf0f1", bg="#1c1f26",
        )
        title.pack(side="left")
        self._title_lbl = title

        subtitle = tk.Label(
            top,
            text=_t(
                "notario_subtitle",
                "Prueba criptografica de fecha de los archivos criticos del proyecto",
            ),
            font=("Segoe UI", 9, "italic"),
            fg="#95a5a6", bg="#1c1f26",
        )
        subtitle.pack(side="left", padx=(14, 0))
        self._subtitle_lbl = subtitle

        # Resumen counters
        counters = tk.Frame(self, bg="#1c1f26")
        counters.pack(fill="x", padx=12, pady=(6, 6))

        self._lbl_total = tk.Label(
            counters, text=f"{i18n.t('ts_total')}: 0", fg="#ecf0f1", bg="#1c1f26",
            font=("Segoe UI", 10, "bold"))
        self._lbl_total.pack(side="left", padx=(0, 14))

        self._lbl_no = tk.Label(
            counters, text=f"{i18n.t('ts_unstamped')}: 0", fg=COLOR_NO_OTS, bg="#1c1f26",
            font=("Segoe UI", 10, "bold"))
        self._lbl_no.pack(side="left", padx=14)

        self._lbl_pend = tk.Label(
            counters, text=f"{i18n.t('ts_pending')}: 0", fg=COLOR_PENDING, bg="#1c1f26",
            font=("Segoe UI", 10, "bold"))
        self._lbl_pend.pack(side="left", padx=14)

        self._lbl_conf = tk.Label(
            counters, text=f"{i18n.t('ts_confirmed')}: 0", fg=COLOR_CONFIRMED, bg="#1c1f26",
            font=("Segoe UI", 10, "bold"))
        self._lbl_conf.pack(side="left", padx=14)

        # Botones
        btns = tk.Frame(self, bg="#1c1f26")
        btns.pack(fill="x", padx=12, pady=(2, 8))

        self._btn_stamp = ttk.Button(
            btns,
            text=_t("notario_btn_stamp", "Estampar TODOS los nuevos"),
            command=self.action_stamp_new,
        )
        self._btn_stamp.pack(side="left", padx=(0, 8))

        self._btn_upgrade = ttk.Button(
            btns,
            text=_t("notario_btn_upgrade", "Upgrade a blockchain (pendientes)"),
            command=self.action_upgrade,
        )
        self._btn_upgrade.pack(side="left", padx=8)

        self._btn_all = ttk.Button(
            btns,
            text=_t("notario_btn_all", "Estampar + Upgrade"),
            command=self.action_all,
        )
        self._btn_all.pack(side="left", padx=8)

        self._btn_refresh = ttk.Button(
            btns,
            text=_t("notario_btn_refresh", "Refrescar estado"),
            command=self.refresh_status,
        )
        self._btn_refresh.pack(side="left", padx=8)

        self._btn_pick = ttk.Button(
            btns,
            text=_t("notario_btn_pick", "Estampar archivo especifico..."),
            command=self.action_pick_file,
        )
        self._btn_pick.pack(side="left", padx=8)

        # Tabla
        table_frame = tk.Frame(self, bg="#1c1f26")
        table_frame.pack(fill="both", expand=False, padx=12, pady=(0, 6))

        cols = ("file", "status")
        self.tree = ttk.Treeview(
            table_frame, columns=cols, show="headings", height=10,
        )
        self.tree.heading("file", text=_t("notario_col_file", "Archivo (relativo a IP_REGISTROS)"))
        self.tree.heading("status", text=_t("notario_col_status", "Estado"))
        self.tree.column("file", width=720, anchor="w")
        self.tree.column("status", width=140, anchor="center")
        self.tree.tag_configure("no-ots", foreground=COLOR_NO_OTS)
        self.tree.tag_configure("pending", foreground=COLOR_PENDING)
        self.tree.tag_configure("confirmed", foreground=COLOR_CONFIRMED)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Log/console output
        log_lbl = tk.Label(
            self, text=_t("notario_log_label", "Salida en vivo"),
            fg="#bdc3c7", bg="#1c1f26", font=("Segoe UI", 9, "bold"))
        log_lbl.pack(anchor="w", padx=12, pady=(4, 2))
        self._log_lbl = log_lbl

        log_frame = tk.Frame(self, bg="#1c1f26")
        log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.log = tk.Text(
            log_frame, bg="#0e1116", fg="#ecf0f1",
            font=("Cascadia Mono", 9), wrap="word", height=12,
            insertbackground="#ecf0f1",
        )
        lvsb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=lvsb.set, state="disabled")
        self.log.pack(side="left", fill="both", expand=True)
        lvsb.pack(side="right", fill="y")

    # ---------- helpers ----------
    def _log(self, line: str, tag: str | None = None) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n", tag if tag else ())
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        for b in (self._btn_stamp, self._btn_upgrade, self._btn_all,
                  self._btn_refresh, self._btn_pick):
            try:
                b.configure(state=state)
            except tk.TclError:
                pass

    def _check_setup(self) -> bool:
        if not OTS_MANAGER.exists():
            messagebox.showerror(
                i18n.t("ts_ots_missing"),
                f"No se encuentra:\n{OTS_MANAGER}\n\n"
                "Verifica que IP_REGISTROS/_TOOLS/ots_manager/ existe."
            )
            return False
        return True

    # ---------- actions ----------
    def refresh_status(self) -> None:
        """Llama a `ots_manager.py status` y rellena la tabla."""
        if self._busy or not self._check_setup():
            return
        self._set_busy(True)
        self._log("[refresh] consultando estado...", "info")

        def worker():
            try:
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                r = subprocess.run(
                    [sys.executable, str(OTS_MANAGER), "status"],
                    capture_output=True, text=True, encoding="utf-8",
                    timeout=180, env=env,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self.after(0, lambda: self._render_status(r.stdout or "", r.stderr or ""))
            except Exception as e:
                self.after(0, lambda: self._log(f"[ERROR] {e}", "info"))
            finally:
                self.after(0, lambda: self._set_busy(False))

        threading.Thread(target=worker, daemon=True).start()

    def _render_status(self, stdout: str, stderr: str) -> None:
        """Parsea la salida de `ots_manager.py status` y rellena la tabla."""
        # Limpiar tabla
        for it in self.tree.get_children():
            self.tree.delete(it)

        n_total = n_no = n_pe = n_co = 0
        # quitar ansi colores
        import re
        ansi_re = re.compile(r"\x1b\[[0-9;]*m")
        clean = ansi_re.sub("", stdout)
        for line in clean.splitlines():
            line = line.rstrip()
            if not line or line.startswith("Archivo ") or set(line) <= {"-", " "}:
                continue
            if line.startswith("  Total:"):
                try:
                    n_total = int(line.split(":")[1].strip())
                except Exception:
                    pass
                continue
            if line.startswith("  Sin estampar:"):
                try:
                    n_no = int(line.split(":")[1].strip())
                except Exception:
                    pass
                continue
            if line.startswith("  Pendientes:"):
                try:
                    n_pe = int(line.split(":")[1].strip())
                except Exception:
                    pass
                continue
            if line.startswith("  Confirmados:"):
                try:
                    n_co = int(line.split(":")[1].strip())
                except Exception:
                    pass
                continue
            # filas: "  ...path...   [ESTADO]"
            if "[SIN ESTAMPAR]" in line:
                fname = line.split("[SIN ESTAMPAR]")[0].strip()
                self.tree.insert("", "end", values=(fname, "SIN ESTAMPAR"), tags=("no-ots",))
            elif "[PENDIENTE]" in line:
                fname = line.split("[PENDIENTE]")[0].strip()
                self.tree.insert("", "end", values=(fname, "PENDIENTE"), tags=("pending",))
            elif "[CONFIRMADO]" in line:
                fname = line.split("[CONFIRMADO]")[0].strip()
                self.tree.insert("", "end", values=(fname, "CONFIRMADO"), tags=("confirmed",))

        self._counts = (n_total, n_no, n_pe, n_co)   # para re-traducir en apply_lang
        self._lbl_total.configure(text=f"{i18n.t('ts_total')}: {n_total}")
        self._lbl_no.configure(text=f"{i18n.t('ts_unstamped')}: {n_no}")
        self._lbl_pend.configure(text=f"{i18n.t('ts_pending')}: {n_pe}")
        self._lbl_conf.configure(text=f"{i18n.t('ts_confirmed')}: {n_co}")
        self._log(f"[OK] {n_total} archivos | "
                  f"{n_no} sin estampar | {n_pe} pendientes | {n_co} confirmados",
                  "info")
        if stderr.strip():
            self._log(f"[stderr] {stderr.strip()[:300]}", "info")

    def _run_subcommand(self, sub: str, after_done=None) -> None:
        """Lanza ots_manager.py <sub> en thread y vuelca stdout al log."""
        if self._busy or not self._check_setup():
            return
        self._set_busy(True)
        self._log(f"\n=== Ejecutando: {sub} ===", "info")

        def worker():
            try:
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                proc = subprocess.Popen(
                    [sys.executable, str(OTS_MANAGER), sub],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", env=env,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                import re
                ansi_re = re.compile(r"\x1b\[[0-9;]*m")
                assert proc.stdout is not None
                for line in proc.stdout:
                    line = ansi_re.sub("", line.rstrip())
                    if line:
                        self.after(0, lambda l=line: self._log(l))
                proc.wait()
                self.after(0, lambda: self._log(f"=== Fin: {sub} (exit {proc.returncode}) ===", "info"))
            except Exception as e:
                self.after(0, lambda: self._log(f"[ERROR] {e}", "info"))
            finally:
                self.after(0, lambda: self._set_busy(False))
                self.after(500, self.refresh_status)
                if after_done is not None:
                    self.after(700, after_done)

        threading.Thread(target=worker, daemon=True).start()

    def action_stamp_new(self) -> None:
        self._run_subcommand("stamp-new")

    def action_upgrade(self) -> None:
        self._run_subcommand("upgrade")

    def action_all(self) -> None:
        self._run_subcommand("all")

    def action_pick_file(self) -> None:
        if not self._check_setup():
            return
        path = filedialog.askopenfilename(
            title=i18n.t("ts_select_file"),
            initialdir=str(IP_REGISTROS),
        )
        if not path:
            return
        self._set_busy(True)
        self._log(f"\n[stamp custom] {path}", "info")

        def worker():
            try:
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                # detectar comando ots usando el wrapper si existe
                wrapper = OTS_DIR / "ots_wrap.py"
                if wrapper.exists():
                    cmd = [sys.executable, str(wrapper), "stamp", path]
                else:
                    cmd = ["ots", "stamp", path]
                r = subprocess.run(
                    cmd, capture_output=True, text=True, encoding="utf-8",
                    timeout=180, env=env,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                out = (r.stdout or "") + (r.stderr or "")
                ots_p = Path(path + ".ots")
                if r.returncode == 0 and ots_p.exists():
                    self.after(0, lambda: self._log(f"[OK] Estampado. .ots en {ots_p}", "info"))
                else:
                    msg = out.strip()[-300:] or f"rc={r.returncode}"
                    self.after(0, lambda: self._log(f"[FAIL] {msg}", "info"))
            except Exception as e:
                self.after(0, lambda: self._log(f"[ERROR] {e}", "info"))
            finally:
                self.after(0, lambda: self._set_busy(False))
                self.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    # i18n refresh
    def apply_lang(self) -> None:
        try:
            self._title_lbl.configure(
                text=_t("notario_title", "Notario blockchain — OpenTimestamps"))
            self._subtitle_lbl.configure(
                text=_t("notario_subtitle",
                        "Prueba criptografica de fecha de los archivos criticos"))
            self._btn_stamp.configure(
                text=_t("notario_btn_stamp", "Estampar TODOS los nuevos"))
            self._btn_upgrade.configure(
                text=_t("notario_btn_upgrade", "Upgrade a blockchain (pendientes)"))
            self._btn_all.configure(
                text=_t("notario_btn_all", "Estampar + Upgrade"))
            self._btn_refresh.configure(
                text=_t("notario_btn_refresh", "Refrescar estado"))
            self._btn_pick.configure(
                text=_t("notario_btn_pick", "Estampar archivo especifico..."))
            self._log_lbl.configure(
                text=_t("notario_log_label", "Salida en vivo"))
            self.tree.heading("file",
                              text=_t("notario_col_file",
                                      "Archivo (relativo a IP_REGISTROS)"))
            self.tree.heading("status",
                              text=_t("notario_col_status", "Estado"))
            nt, nn, npd, nc = getattr(self, "_counts", (0, 0, 0, 0))
            self._lbl_total.configure(text=f"{i18n.t('ts_total')}: {nt}")
            self._lbl_no.configure(text=f"{i18n.t('ts_unstamped')}: {nn}")
            self._lbl_pend.configure(text=f"{i18n.t('ts_pending')}: {npd}")
            self._lbl_conf.configure(text=f"{i18n.t('ts_confirmed')}: {nc}")
        except tk.TclError:
            pass
