"""
risk_calibration_panel.py — Pestana "Risk Calibration" del GUI CONN-CURE.

Muestra el composite wet-lab feasibility score por candidato,
con las 4 dimensiones desglosadas en columnas separadas.

Permite re-ejecutar cualquiera de los 4 modulos individuales o
recomputar el composite.
"""
from __future__ import annotations
import csv
import os
import subprocess
import sys
import threading
from pathlib import Path

import tkinter as tk
from tkinter import ttk

try:
    from gui import i18n  # type: ignore
except Exception:
    class _Stub:
        def t(self, k):
            return k
    i18n = _Stub()  # type: ignore


def _t(key: str, fallback: str = "") -> str:
    try:
        val = i18n.t(key)
    except TypeError:
        val = i18n.t(key, fallback)  # type: ignore[arg-type]
    except Exception:
        return fallback or key
    if val is None or val == "" or val == key:
        return fallback or key
    return val


IP_REGISTROS = Path("C:/DATA_LEAD_EC/IP_REGISTROS")
RISK_DIR = IP_REGISTROS / "_TOOLS" / "risk_calibration"
RESULTS = RISK_DIR / "results"

MODULES = [
    ("ligand_cross_check.py",       "Dim 1 — IEDB ligand cross-check"),
    ("stability_proxy.py",          "Dim 2 — Stability proxy"),
    ("immunogenicity_calis.py",     "Dim 3 — Immunogenicity (Calis)"),
    ("anchor_position_scoring.py",  "Dim 4 — Anchor position"),
    ("composite_scorer.py",         "Composite — Wet-lab feasibility"),
]


def _python_exe() -> str:
    exe = Path(sys.executable)
    if "pythonw" in exe.name.lower():
        candidate = exe.with_name("python.exe")
        if candidate.exists():
            return str(candidate)
    return str(exe)


PYTHON_EXE = _python_exe()


class RiskCalibrationPanel(tk.Frame):
    """Pestana Risk Calibration — composite wet-lab feasibility score."""

    def __init__(self, parent, project_dir: Path | None = None):
        super().__init__(parent, bg="#1c1f26")
        self.project_dir = project_dir
        self._busy = False

        self._build_ui()
        self.after(200, self.refresh_composite)

    def _build_ui(self) -> None:
        # Header
        top = tk.Frame(self, bg="#1c1f26")
        top.pack(fill="x", padx=12, pady=(10, 4))

        self._title_lbl = tk.Label(
            top,
            text=_t("risk_title", "Wet-lab Feasibility Risk Calibration"),
            font=("Segoe UI", 13, "bold"),
            fg="#ecf0f1", bg="#1c1f26",
        )
        self._title_lbl.pack(side="left")

        self._subtitle_lbl = tk.Label(
            top,
            text=_t("risk_subtitle",
                    "Probabilidad informada pre-experimental (NO certeza). "
                    "Objetivo: fallar menos tontamente."),
            font=("Segoe UI", 9, "italic"),
            fg="#95a5a6", bg="#1c1f26",
        )
        self._subtitle_lbl.pack(side="left", padx=(14, 0))

        # Botones por modulo
        btn_frame = tk.Frame(self, bg="#1c1f26")
        btn_frame.pack(fill="x", padx=12, pady=(4, 8))

        self._buttons: dict[str, ttk.Button] = {}
        for mod_file, label in MODULES:
            btn = ttk.Button(
                btn_frame, text=f"▶ {label}",
                command=lambda m=mod_file: self._run_module(m),
            )
            btn.pack(side="left", padx=(0, 6))
            self._buttons[mod_file] = btn

        self._btn_refresh = ttk.Button(
            btn_frame, text=_t("risk_btn_refresh", "Refrescar tabla"),
            command=self.refresh_composite,
        )
        self._btn_refresh.pack(side="right")

        # Tabla composite
        table_frame = tk.Frame(self, bg="#1c1f26")
        table_frame.pack(fill="both", expand=True, padx=12, pady=(0, 6))

        cols = ("peptide", "gene_mut", "hla",
                "present", "present_cat",
                "immuno", "immuno_cat",
                "composite", "cat")
        self.tree = ttk.Treeview(
            table_frame, columns=cols, show="headings", height=12,
        )
        headers = [
            ("peptide", "Peptide", 100),
            ("gene_mut", "Gen-Mut", 120),
            ("hla", "HLA", 100),
            ("present", "🅐 Presentation", 110),
            ("present_cat", "Cat A", 95),
            ("immuno", "🅑 Immunogenicity", 120),
            ("immuno_cat", "Cat B", 95),
            ("composite", "COMPOSITE", 90),
            ("cat", "Total Cat", 120),
        ]
        for col, label, width in headers:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="center")
        self.tree.tag_configure("high", foreground="#1e8449")        # verde
        self.tree.tag_configure("mh", foreground="#16a085")          # teal
        self.tree.tag_configure("med", foreground="#d68910")         # naranja
        self.tree.tag_configure("low", foreground="#c0392b")         # rojo
        self.tree.tag_configure("native", background="#0e1116")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Log
        log_frame = tk.Frame(self, bg="#1c1f26")
        log_frame.pack(fill="both", expand=False, padx=12, pady=(0, 12))
        log_lbl = tk.Label(
            log_frame, text=_t("risk_log_label", "Salida en vivo"),
            fg="#bdc3c7", bg="#1c1f26", font=("Segoe UI", 9, "bold"))
        log_lbl.pack(anchor="w")
        self.log = tk.Text(
            log_frame, bg="#0e1116", fg="#ecf0f1",
            font=("Cascadia Mono", 9), wrap="word", height=8,
            insertbackground="#ecf0f1",
        )
        lvsb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=lvsb.set, state="disabled")
        self.log.pack(side="left", fill="both", expand=True)
        lvsb.pack(side="right", fill="y")

    def _log(self, line: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        for b in list(self._buttons.values()) + [self._btn_refresh]:
            try:
                b.configure(state=state)
            except tk.TclError:
                pass

    def _run_module(self, mod_file: str) -> None:
        if self._busy:
            return
        script = RISK_DIR / mod_file
        if not script.exists():
            self._log(f"[ERROR] No existe: {script}")
            return
        self._set_busy(True)
        self._log(f"\n=== Ejecutando: {mod_file} ===")

        def worker():
            try:
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                proc = subprocess.Popen(
                    [PYTHON_EXE, str(script)],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", env=env,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                assert proc.stdout is not None
                for line in proc.stdout:
                    line = line.rstrip()
                    if line:
                        self.after(0, lambda l=line: self._log(l))
                proc.wait()
                self.after(0, lambda: self._log(
                    f"=== Fin: {mod_file} (exit {proc.returncode}) ==="))
            except Exception as e:
                self.after(0, lambda: self._log(f"[ERROR] {e}"))
            finally:
                self.after(0, lambda: self._set_busy(False))
                # Si fue composite, refrescar tabla automaticamente
                if mod_file == "composite_scorer.py":
                    self.after(500, self.refresh_composite)

        threading.Thread(target=worker, daemon=True).start()

    def refresh_composite(self) -> None:
        """Lee el composite_wetlab_*.csv mas reciente y rellena la tabla."""
        if not RESULTS.exists():
            self._log("[refresh] no hay results/")
            return
        files = sorted(RESULTS.glob("composite_wetlab_*.csv"))
        if not files:
            self._log("[refresh] no hay composite CSV. Corre 'Composite' primero.")
            return
        latest = files[-1]
        self._log(f"[refresh] cargando {latest.name}")

        # Limpiar tabla
        for it in self.tree.get_children():
            self.tree.delete(it)

        with latest.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        for r in rows:
            comp = float(r.get("composite_wetlab_score", 0))
            cat = r.get("feasibility_category", "?")
            if "HIGH" in cat and "MEDIUM" not in cat:
                tag = "high"
            elif "MEDIUM-HIGH" in cat:
                tag = "mh"
            elif "MEDIUM" in cat:
                tag = "med"
            else:
                tag = "low"
            # Backward compat: si el CSV es viejo, usar dims sumadas como fallback
            pres = r.get("presentation_score_50") or str(
                round(float(r.get("dim1_ligand_25", 0)) +
                      float(r.get("dim2_stability_25", 0)), 1))
            immuno = r.get("immunogenicity_score_50") or str(
                round(float(r.get("dim3_immunogenicity_25", 0)) +
                      float(r.get("dim4_anchor_pos_25", 0)), 1))
            pres_cat = r.get("presentation_category", "")
            immuno_cat = r.get("immunogenicity_category", "")
            self.tree.insert("", "end", values=(
                r.get("peptide", ""),
                f"{r.get('gene','')}-{r.get('mutation','')}",
                r.get("hla", ""),
                pres,
                pres_cat,
                immuno,
                immuno_cat,
                r.get("composite_wetlab_score", "0"),
                cat,
            ), tags=(tag,))
        self._log(f"[OK] {len(rows)} candidatos cargados desde {latest.name}")

    def apply_lang(self) -> None:
        try:
            self._title_lbl.configure(
                text=_t("risk_title", "Wet-lab Feasibility Risk Calibration"))
            self._subtitle_lbl.configure(
                text=_t("risk_subtitle",
                        "Probabilidad informada pre-experimental (NO certeza). "
                        "Objetivo: fallar menos tontamente."))
            self._btn_refresh.configure(
                text=_t("risk_btn_refresh", "Refrescar tabla"))
        except tk.TclError:
            pass
