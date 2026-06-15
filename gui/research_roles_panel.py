"""research_roles_panel.py — Panel VISIBLE de roles de investigacion.

Muestra los roles (Scout/Gatekeeper/Reviewer/Reporter/QA + agentes), cada paso
ejecutable desde la interfaz con salida en vivo, el ESTADO del modelo, un
file-picker para cargar un 2do dataset APA, y ayuda bilingue. Nada autonomo: todo
se dispara a mano y la salida es visible. NUNCA lab-ready / seguro / cura.

Multiidioma (ES/EN): toda la chrome usa i18n.t(); las etiquetas de rol/paso usan
roles.localized(). apply_lang() re-renderiza todo al cambiar idioma.
"""
from __future__ import annotations
import json
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

import gui.i18n as i18n
from branches.research_roles.roles import ROLES, _m, localized

ROOT = Path(__file__).resolve().parent.parent
APA_SUMMARY = ROOT / "branches" / "apa_predictive_model" / "reports" / "apa_model_summary.json"

HELP_ES = (
    "ROLES DE INVESTIGACIÓN: organizan los pasos computacionales del proyecto en\n"
    "roles claros. NO son agentes autónomos: cada paso lo disparás vos y ves la\n"
    "salida completa.\n\n"
    "  🔭 Scout: recolecta/cruza evidencia (HPA, GEO en vivo).\n"
    "  🛡️ Gatekeeper: entrena el modelo APA y aplica los gates de seguridad/estado.\n"
    "  🔍 Reviewer: audita que no se afirme cura/seguro/validado/lab-ready.\n"
    "  📊 Reporter: reconstruye el mapa y deja los reportes visibles.\n"
    "  ✅ QA: corre los tests/guards.\n"
    "  🧠 Hypothesis Expander: co-expresión con el eje + barrido genome-wide.\n"
    "  ⚔️ Adversarial: intenta refutar cada hipótesis (red-team).\n"
    "  🧭 Wet-lab Readiness: qué evidencia externa falta + shortlist unificado.\n\n"
    "CARGAR 2º DATASET: el botón de arriba abre un CSV APA-vs-normal y regenera la\n"
    "cartera teranóstica (evidencia externa para cruzar). NO lo vuelve lab-ready.\n\n"
    "SOBRE EL MODELO: entrena en SEGUNDOS cada vez que corrés Gatekeeper y escribe\n"
    "su resultado. NO queda 'entrenando' en segundo plano.\n\n"
    "ESTO *NO* PRUEBA: no es lab-ready, no es seguro, no es validación biológica,\n"
    "no es cura. El máximo estado es EXPERT-REVIEW-READY (hipótesis para experto)."
)

HELP_EN = (
    "RESEARCH ROLES organize the project's computational steps into clear roles.\n"
    "They are NOT autonomous agents: you trigger each step and see the full output.\n\n"
    "  🔭 Scout: collects/cross-checks evidence (HPA, live GEO).\n"
    "  🛡️ Gatekeeper: trains the APA model and applies safety/status gates.\n"
    "  🔍 Reviewer: audits there is no cure/safe/validated/lab-ready claim.\n"
    "  📊 Reporter: rebuilds the map and keeps reports visible.\n"
    "  ✅ QA: runs tests/guards.\n"
    "  🧠 Hypothesis Expander: axis co-expression + genome-wide scan.\n"
    "  ⚔️ Adversarial: tries to refute each hypothesis (red-team).\n"
    "  🧭 Wet-lab Readiness: what external evidence is missing + unified shortlist.\n\n"
    "LOAD 2nd DATASET: the button above opens an APA-vs-normal CSV and regenerates\n"
    "the theranostic portfolio (external evidence to cross-check). NOT lab-ready.\n\n"
    "ABOUT THE MODEL: it trains in SECONDS every time you run Gatekeeper and writes\n"
    "its result. It does NOT keep training in the background.\n\n"
    "THIS DOES *NOT* PROVE: not lab-ready, not safe, not biological validation, not\n"
    "a cure. Max status is EXPERT-REVIEW-READY (hypothesis for an expert)."
)


class ResearchRolesPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#0b1220")
        self._running = False
        self._role_buttons: list[tk.Button] = []
        self._build()

    def _build(self):
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x")
        self.header_lbl = tk.Label(header, text=i18n.t("roles_header"),
                                   bg="#0f172a", fg="white",
                                   font=("Segoe UI", 12, "bold"), pady=8)
        self.header_lbl.pack(side="left", padx=12)
        self.help_btn = tk.Button(header, text=i18n.t("roles_help_btn"),
                                  command=self.show_help, bg="#1e293b", fg="white",
                                  relief="flat")
        self.help_btn.pack(side="right", padx=10)
        self.load_btn = tk.Button(header, text=i18n.t("roles_load_btn"),
                                  command=self._load_dataset, bg="#0b3a4a",
                                  fg="#7dd3fc", relief="flat",
                                  font=("Segoe UI", 9, "bold"), cursor="hand2")
        self.load_btn.pack(side="right", padx=6)

        self.model_lbl = tk.Label(self, text="", anchor="w",
                                  font=("Segoe UI", 9, "bold"))
        self.model_lbl.pack(fill="x", padx=10, pady=(6, 2))

        self.reminder_lbl = tk.Label(self, text=i18n.t("roles_reminder"),
                                     bg="#fef9c3", fg="#854d0e", anchor="w",
                                     font=("Segoe UI", 9, "bold"))
        self.reminder_lbl.pack(fill="x", padx=10, pady=(0, 4))

        self._roles_container = tk.Frame(self, bg="#0b1220")
        self._roles_container.pack(fill="x", padx=10, pady=2)
        self._render_roles()

        out_frame = tk.Frame(self, bg="#0b1220")
        out_frame.pack(fill="both", expand=True, padx=10, pady=(4, 8))
        self.out = tk.Text(out_frame, bg="#020617", fg="#d1fae5", wrap="word",
                           font=("Consolas", 9), relief="flat")
        vsb = ttk.Scrollbar(out_frame, orient="vertical", command=self.out.yview)
        self.out.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.out.pack(side="left", fill="both", expand=True)
        self._log(i18n.t("roles_log_intro"))
        self.refresh_model_state()

    def _render_roles(self):
        for w in self._roles_container.winfo_children():
            w.destroy()
        self._role_buttons = [self.load_btn]
        eng = i18n.is_english()
        for role in ROLES:
            self._build_role_card(self._roles_container, role, eng)

    def _build_role_card(self, parent, role, eng):
        card = tk.Frame(parent, bg="#111827", bd=1, relief="solid")
        card.pack(fill="x", pady=3)
        top = tk.Frame(card, bg="#111827")
        top.pack(fill="x", padx=8, pady=(6, 0))
        tk.Label(top, text=f"{role['icon']}  {localized(role, 'name', eng)}",
                 bg="#111827", fg="#a78bfa",
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        btns = tk.Frame(card, bg="#111827")
        btns.pack(side="right", anchor="e", padx=8, pady=4)
        for st in role["steps"]:
            label = localized(st, "label", eng) + ("  🌐" if st.get("network") else "")
            b = tk.Button(btns, text=f"▶ {label}", anchor="w",
                          bg="#0b3a4a", fg="#7dd3fc", relief="flat",
                          font=("Segoe UI", 8, "bold"), cursor="hand2",
                          command=lambda s=st, rn=localized(role, "name", eng): self._run_step(s, rn))
            b.pack(side="left", padx=3)
            self._role_buttons.append(b)
        tk.Label(card, text=i18n.t("roles_does").format(text=localized(role, "does", eng)),
                 bg="#111827", fg="#cbd5e1", font=("Segoe UI", 8), wraplength=1100,
                 justify="left", anchor="w").pack(fill="x", padx=10)
        tk.Label(card, text=i18n.t("roles_not_proves").format(text=localized(role, "not_proves", eng)),
                 bg="#111827", fg="#fca5a5", font=("Segoe UI", 8), wraplength=1100,
                 justify="left", anchor="w").pack(fill="x", padx=10, pady=(0, 6))

    def _log(self, text):
        self.out.configure(state="normal")
        self.out.insert("end", text)
        self.out.see("end")
        self.out.configure(state="disabled")

    def refresh_model_state(self):
        if not APA_SUMMARY.exists():
            self.model_lbl.configure(text=i18n.t("roles_model_untrained"),
                                     bg="#fef3c7", fg="#92400e")
            return
        try:
            data = json.loads(APA_SUMMARY.read_text(encoding="utf-8"))
            gen = data.get("generated", "?")
            auc = data.get("model", {}).get("cv_auc")
            n = len(data.get("candidates", []))
            auc_txt = f"AUC CV {auc:.2f}" if isinstance(auc, (int, float)) else "AUC n/d"
            self.model_lbl.configure(
                text=i18n.t("roles_model_trained").format(gen=gen, auc=auc_txt, n=n),
                bg="#d1fae5", fg="#065f46")
        except Exception:
            self.model_lbl.configure(text=i18n.t("roles_model_unreadable"),
                                     bg="#fef3c7", fg="#92400e")

    def _load_dataset(self):
        """File-picker: elige un CSV APA-vs-normal y corre import_apa <csv>."""
        if self._running:
            self._log(i18n.t("roles_busy"))
            return
        path = filedialog.askopenfilename(
            title=i18n.t("roles_load_title"),
            filetypes=[(i18n.t("roles_load_filter"), "*.csv"), ("*", "*.*")])
        if not path:
            self._log(i18n.t("roles_load_none"))
            return
        self._log(i18n.t("roles_load_run").format(path=path))
        step = {"label": "import_apa",
                "cmd": _m("branches.theranostics.import_apa", path)}
        self._run_step(step, "Scout")

    def _run_step(self, step, role_name):
        if self._running:
            self._log(i18n.t("roles_busy"))
            return
        self._running = True
        for b in self._role_buttons:
            b.configure(state="disabled")
        self._log(f"\n=== {role_name} · {step['label']} ===\n")
        q: "queue.Queue" = queue.Queue()

        def worker():
            try:
                env = dict(os.environ)
                env["PYTHONIOENCODING"] = "utf-8"
                env["PYTHONPATH"] = str(ROOT)
                # Pasa el idioma activo de la GUI a los agentes para reportes bilingues.
                env["CONN_CURE_LANG"] = "en" if i18n.is_english() else "es"
                kw = dict(cwd=str(ROOT), stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                          errors="replace", env=env)
                flag = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                if flag:
                    kw["creationflags"] = flag
                p = subprocess.Popen(step["cmd"], **kw)
                assert p.stdout is not None
                for line in p.stdout:
                    q.put(line)
                p.wait()
                q.put(("__done__", p.returncode))
            except Exception as exc:  # noqa: BLE001
                q.put(("__done__", f"ERROR {exc}"))

        threading.Thread(target=worker, daemon=True).start()
        self._poll(q)

    def _poll(self, q):
        try:
            while True:
                item = q.get_nowait()
                if isinstance(item, tuple) and item and item[0] == "__done__":
                    self._log(i18n.t("roles_fin").format(code=item[1]))
                    self._running = False
                    for b in self._role_buttons:
                        b.configure(state="normal")
                    self.refresh_model_state()
                    return
                self._log(str(item))
        except queue.Empty:
            pass
        self.after(120, lambda: self._poll(q))

    def show_help(self):
        top = tk.Toplevel(self)
        top.title(i18n.t("roles_help_title"))
        top.configure(bg="#0b1220")
        top.geometry("760x560")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                    font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=vsb.set)
        t.insert("end", HELP_EN if i18n.is_english() else HELP_ES)
        t.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    def apply_lang(self):
        """Re-traduce toda la chrome y re-renderiza las tarjetas de rol."""
        self.header_lbl.configure(text=i18n.t("roles_header"))
        self.help_btn.configure(text=i18n.t("roles_help_btn"))
        self.load_btn.configure(text=i18n.t("roles_load_btn"))
        self.reminder_lbl.configure(text=i18n.t("roles_reminder"))
        self._render_roles()
        self.refresh_model_state()
