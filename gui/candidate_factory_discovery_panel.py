"""candidate_factory_discovery_panel.py — VISIBLE 'Fábrica de Candidatos / Candidate Factory' screen.

Runs the real discovery factory (branches.molecular_concept_constructor.apa_discovery_candidate_factory)
from buttons (subprocess, no commands), and shows generated/novel/rejected counts + top candidates from
discovery_run_manifest.json. Opens the candidate tables. Honest: candidates are research hypotheses, not
therapy/cure; no dose/human use.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import messagebox

import gui.i18n as i18n

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FACTORY_MOD = "branches.molecular_concept_constructor.apa_discovery_candidate_factory"
BLOOD_ENGINE_MOD = "branches.molecular_concept_constructor.apa_blood_signature_compute_engine"
FRONTIER_MOD = "branches.molecular_concept_constructor.frontier_discovery_engine"
FAC_REPORTS = PROJECT_ROOT / "research_workflows" / "reports" / "apa_discovery_factory"
MANIFEST = FAC_REPORTS / "discovery_run_manifest.json"
MASTER_CSV = FAC_REPORTS / "discovery_candidates_master.csv"
REJECTED_CSV = FAC_REPORTS / "rejected_known_or_trivial_candidates.csv"
EXPERIMENTS_CSV = FAC_REPORTS / "candidate_validation_experiments.csv"
BLOOD_MANIFEST = FAC_REPORTS / "blood_signature_compute_manifest.json"
BLOOD_BRIDGE_CSV = FAC_REPORTS / "blood_to_neoantigen_signature_bridge.csv"
BLOOD_LEADERBOARD_CSV = FAC_REPORTS / "blood_signature_model_leaderboard.csv"
FRONTIER_MANIFEST = FAC_REPORTS / "frontier_discovery_manifest.json"
FRONTIER_CANDIDATES_CSV = FAC_REPORTS / "frontier_discovery_candidates.csv"


def _eng() -> bool:
    try:
        return i18n.is_english()
    except Exception:
        return False


class CandidateFactoryDiscoveryPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#07101d")
        self._queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self._running = False
        self._buttons: list[tk.Button] = []
        self._build()
        self.after(150, self._drain)
        try:
            i18n.on_change(self.apply_lang)
        except Exception:
            pass

    def _build(self) -> None:
        for w in list(self.winfo_children()):
            w.destroy()
        self._buttons = []
        h = tk.Frame(self, bg="#0b1628"); h.pack(fill="x")
        self._title = tk.Label(h, text=i18n.t("cdf_title"), bg="#0b1628", fg="#e0f2fe",
                               font=("Segoe UI", 17, "bold"))
        self._title.pack(anchor="w", padx=16, pady=(12, 2))
        tk.Label(h, text=i18n.t("cdf_subtitle"), bg="#0b1628", fg="#9fb0ca", font=("Segoe UI", 9),
                 wraplength=1000, justify="left").pack(anchor="w", padx=16, pady=(0, 4))
        tk.Label(h, text=i18n.t("cdf_disclaimer"), bg="#0b1628", fg="#fca5a5",
                 font=("Segoe UI", 8, "bold"), wraplength=1000, justify="left").pack(anchor="w", padx=16, pady=(0, 10))

        bar = tk.Frame(self, bg="#07101d"); bar.pack(fill="x", padx=12, pady=(8, 4))
        self._mk(bar, "cdf_btn_full", lambda: self._run(["--branch", "all"]), "#16a34a")
        self._mk(bar, "cdf_btn_blood", lambda: self._run(["--branch", "blood"]), "#2563eb")
        self._mk(bar, "cdf_btn_surface", lambda: self._run(["--branch", "surface"]), "#2563eb")
        self._mk(bar, "cdf_btn_molecule", lambda: self._run(["--branch", "molecule"]), "#2563eb")
        self._mk(bar, "cdf_btn_neo", lambda: self._run(["--branch", "neoantigen"]), "#2563eb")
        bar2 = tk.Frame(self, bg="#07101d"); bar2.pack(fill="x", padx=12, pady=(0, 6))
        self._mk(bar2, "cdf_btn_view_novel", lambda: self._open(MASTER_CSV), "#f59e0b")
        self._mk(bar2, "cdf_btn_view_rejected", lambda: self._open(REJECTED_CSV), "#f59e0b")
        self._mk(bar2, "cdf_btn_experiments", lambda: self._open(EXPERIMENTS_CSV), "#f59e0b")
        self._mk(bar2, "cdf_btn_help", self.show_help, "#334155")
        # Blood signature -> neoantigen (compute-only engine) — highlighted section controls
        bar3 = tk.Frame(self, bg="#07101d"); bar3.pack(fill="x", padx=12, pady=(0, 6))
        self._mk(bar3, "cdf_btn_blood_engine",
                 lambda: self._run([], module=BLOOD_ENGINE_MOD), "#db2777")
        self._mk(bar3, "cdf_btn_view_bridge", lambda: self._open(BLOOD_BRIDGE_CSV), "#f59e0b")
        self._mk(bar3, "cdf_btn_frontier_cycle",
                 lambda: self._run([], module=FRONTIER_MOD), "#7c3aed")
        self._mk(bar3, "cdf_btn_view_frontier", lambda: self._open(FRONTIER_CANDIDATES_CSV), "#f59e0b")

        body = tk.Frame(self, bg="#07101d"); body.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        tk.Label(body, text=i18n.t("cdf_summary_title"), bg="#07101d", fg="#e0f2fe",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.summary = tk.Text(body, bg="#020617", fg="#dbeafe", relief="flat", wrap="word", height=10)
        self.summary.pack(fill="x", pady=(4, 6))
        # highlighted Blood signature -> neoantigen panel
        tk.Label(body, text="🩸 " + i18n.t("cdf_bsn_title"), bg="#07101d", fg="#fbcfe8",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.blood_summary = tk.Text(body, bg="#1a0b18", fg="#fce7f3", relief="flat", wrap="word", height=11)
        self.blood_summary.pack(fill="x", pady=(4, 6))
        tk.Label(body, text=i18n.t("cdf_frontier_title"), bg="#07101d", fg="#ddd6fe",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.frontier_summary = tk.Text(body, bg="#140f2d", fg="#ede9fe", relief="flat", wrap="word", height=8)
        self.frontier_summary.pack(fill="x", pady=(4, 6))
        tk.Label(body, text=i18n.t("cdf_console"), bg="#07101d", fg="#e0f2fe",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.console = tk.Text(body, bg="#020617", fg="#dbeafe", relief="flat", wrap="word", height=8)
        self.console.pack(fill="both", expand=True, pady=(4, 0))
        self._render_summary()
        self._render_blood_section()
        self._render_frontier_section()

    def _mk(self, parent, key, cmd, color) -> tk.Button:
        b = tk.Button(parent, text=i18n.t(key), command=cmd, bg=color, fg="white", activebackground=color,
                      activeforeground="white", relief="flat", cursor="hand2", padx=9, pady=4,
                      font=("Segoe UI", 8, "bold"))
        b.pack(side="left", padx=3); b._i18n_key = key  # type: ignore[attr-defined]
        self._buttons.append(b)
        return b

    def _set_busy(self, busy: bool) -> None:
        self._running = busy
        for b in self._buttons:
            try:
                b.config(state="disabled" if busy else "normal")
            except Exception:
                pass

    def _run(self, args: list[str], module: str = FACTORY_MOD) -> None:
        if self._running:
            return
        self._set_busy(True)
        self.console.insert("end", i18n.t("cdf_running").format(m="python -m " + " ".join([module, *args])) + "\n")
        self.console.see("end")
        threading.Thread(target=self._worker, args=(args, module), daemon=True).start()

    def _worker(self, args: list[str], module: str = FACTORY_MOD) -> None:
        try:
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "utf-8"; env["PYTHONPATH"] = str(PROJECT_ROOT)
            env["CONN_CURE_LANG"] = "en" if _eng() else "es"
            kwargs: dict[str, Any] = dict(cwd=str(PROJECT_ROOT), stdout=subprocess.PIPE,
                                          stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                          errors="replace", env=env)
            flag = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if flag:
                kwargs["creationflags"] = flag
            proc = subprocess.Popen([sys.executable, "-u", "-m", module, *args], **kwargs)
            assert proc.stdout is not None
            for line in proc.stdout:
                self._queue.put(("out", line))
            code = proc.wait()
            self._queue.put(("out", f"[exit {code}]\n"))
            self._queue.put(("done", ""))
        except Exception as exc:
            self._queue.put(("out", f"ERROR: {exc}\n"))
            self._queue.put(("done", ""))

    def _drain(self) -> None:
        try:
            while True:
                kind, text = self._queue.get_nowait()
                if kind == "done":
                    self._set_busy(False)
                    self._render_summary()
                    self._render_blood_section()
                    self._render_frontier_section()
                elif text:
                    self.console.insert("end", text)
                    self.console.see("end")
        except queue.Empty:
            pass
        self.after(150, self._drain)

    def _render_summary(self) -> None:
        self.summary.delete("1.0", "end")
        if not MANIFEST.exists():
            self.summary.insert("end", i18n.t("cdf_summary_empty"))
            return
        try:
            man = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            self.summary.insert("end", i18n.t("cdf_summary_empty"))
            return
        c = man.get("counts", {})
        top = man.get("top10", [])
        lines = [
            f"{i18n.t('cdf_total')}: {c.get('total_generated')}   "
            f"{i18n.t('cdf_novel')}: {c.get('novel_total', c.get('master'))}   "
            f"{i18n.t('cdf_rejected')}: {c.get('rejected_trivial')}   master={c.get('master')}",
            f"{i18n.t('cdf_novel')}: blood={c.get('blood')} surface={c.get('surface')} "
            f"molecule={c.get('molecule')} neoantigen={c.get('neoantigen')}",
            f"⚠ {i18n.t('cdf_synthetic_warning')}: {man.get('synthetic_smoke_warning', '')}",
            "",
            i18n.t("cdf_top10") + ":",
        ]
        for t in top[:10]:
            lines.append(f"  [{t['novelty_tier']}] {t['branch']} {t['description']}  (score {t['score']})")
        if top:
            lines += ["", f"{i18n.t('cdf_next_exp')}: {top[0].get('next_experiment', '')}"]
        lines += ["", man.get("honesty", "")]
        self.summary.insert("end", "\n".join(lines))

    def _render_blood_section(self) -> None:
        """Highlighted 'Blood signature -> neoantigen (compute-only)' block from the compute manifest."""
        if not hasattr(self, "blood_summary"):
            return
        self.blood_summary.delete("1.0", "end")
        if not BLOOD_MANIFEST.exists():
            self.blood_summary.insert("end", i18n.t("cdf_bsn_empty"))
            return
        try:
            man = json.loads(BLOOD_MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            self.blood_summary.insert("end", i18n.t("cdf_bsn_empty"))
            return
        lines = [
            "⚙ " + i18n.t("cdf_bsn_compute_only"),
            (f"features={man.get('n_total_features')} · combos={man.get('n_feature_combinations')} · "
             f"permutations={man.get('n_permutations')} · models={man.get('n_models_trained')} · "
             f"algos={', '.join(man.get('algorithms_available', []))}"),
            ("truth ladder (leaderboard): " + " · ".join(
                f"{k.split('_')[0]}{k.split('_')[1]}={v}"
                for k, v in (man.get("truth_ladder_leaderboard") or {}).items() if v)
             + "  [todo LEVEL_0: synthetic smoke, no biológico]") if man.get("truth_ladder_leaderboard")
            else "",
            f"⚠ {i18n.t('cdf_bsn_warning')}",
            "",
            i18n.t("cdf_bsn_top") + ":",
        ]
        for r in man.get("top10_signatures", [])[:10]:
            lines.append(f"  #{r.get('candidate_id')} [{r.get('target')}/{r.get('algorithm')}] "
                         f"cv={r.get('cv_score')} boot={r.get('bootstrap_stability')} "
                         f"abl={r.get('ablation_drop')} score={r.get('model_score')} :: {r.get('signature')}")
        lines += ["", i18n.t("cdf_bsn_bridge") + ":"]
        for b in man.get("top10_bridge", [])[:10]:
            lines.append(f"  #{b.get('candidate_id')} {b.get('predicted_mutation_or_subtype')} → "
                         f"{b.get('candidate_gene')} → {b.get('neoantigen_candidates')}")
        lines += ["", man.get("honesty_warning", "")]
        self.blood_summary.insert("end", "\n".join(lines))

    def _render_frontier_section(self) -> None:
        """Autonomous frontier cycle summary: one bounded campaign per click, all truth-ladder gated."""
        if not hasattr(self, "frontier_summary"):
            return
        self.frontier_summary.delete("1.0", "end")
        if not FRONTIER_MANIFEST.exists():
            self.frontier_summary.insert("end", i18n.t("cdf_frontier_empty"))
            return
        try:
            man = json.loads(FRONTIER_MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            self.frontier_summary.insert("end", i18n.t("cdf_frontier_empty"))
            return
        lines = [
            i18n.t("cdf_frontier_compute_only"),
            f"cycle={man.get('cycle')} · campaign={man.get('campaign_chosen')} "
            f"({man.get('campaign_name')}) · accepted={man.get('n_accepted_this_campaign')} · "
            f"rejected={man.get('n_rejected_this_campaign')}",
            "truth ladder: " + " · ".join(
                f"{k.split('_')[0]}{k.split('_')[1]}={v}"
                for k, v in (man.get("truth_ladder_distribution") or {}).items() if v
            ),
            "",
            i18n.t("cdf_frontier_top") + ":",
        ]
        for row in man.get("top10", [])[:6]:
            lines.append(f"  {row.get('candidate_id')} score={row.get('frontier_score')} "
                         f"{row.get('description')}")
        lines += ["", man.get("honesty_warning", "")]
        self.frontier_summary.insert("end", "\n".join(lines))

    def _open(self, path: Path) -> None:
        if path.exists():
            webbrowser.open(path.resolve().as_uri())
        else:
            messagebox.showinfo(i18n.t("cdf_title"), i18n.t("cdf_summary_empty"))

    def show_help(self) -> None:
        top = tk.Toplevel(self); top.title(i18n.t("cdf_title")); top.configure(bg="#0b1220"); top.geometry("640x420")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0", font=("Segoe UI", 10), relief="flat")
        t.insert("end", i18n.t("cdf_help_en") if _eng() else i18n.t("cdf_help_es"))
        t.configure(state="disabled"); t.pack(fill="both", expand=True, padx=10, pady=10)

    def apply_lang(self) -> None:
        try:
            self._build()
        except Exception:
            pass
