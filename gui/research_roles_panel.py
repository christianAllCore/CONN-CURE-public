"""research_roles_panel.py — Panel VISIBLE de roles de investigacion.

Muestra los 5 roles (Scout/Gatekeeper/Reviewer/Reporter/QA), cada paso ejecutable
desde la interfaz con salida en vivo, el ESTADO del modelo (entrenado/no), y ayuda
bilingue. Nada autonomo: todo se dispara a mano y la salida es visible.
NUNCA lab-ready / seguro / cura.
"""
from __future__ import annotations
import json
import os
import queue
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from branches.research_roles.roles import ROLES

ROOT = Path(__file__).resolve().parent.parent
APA_SUMMARY = ROOT / "branches" / "apa_predictive_model" / "reports" / "apa_model_summary.json"

HELP = (
    "═══ ESPAÑOL ═══\n\n"
    "ROLES DE INVESTIGACIÓN: organizan los pasos computacionales del proyecto en\n"
    "5 roles claros. NO son agentes autónomos: cada paso lo disparás vos y ves la\n"
    "salida completa.\n\n"
    "  🔭 Scout: recolecta/cruza evidencia (HPA, GEO en vivo).\n"
    "  🛡️ Gatekeeper: entrena el modelo APA y aplica los gates de seguridad/estado.\n"
    "  🔍 Reviewer: audita que no se afirme cura/seguro/validado/lab-ready.\n"
    "  📊 Reporter: reconstruye el mapa y deja los reportes visibles.\n"
    "  ✅ QA: corre los tests/guards.\n\n"
    "SOBRE EL MODELO: entrena en SEGUNDOS cada vez que corrés Gatekeeper y escribe\n"
    "su resultado. NO queda 'entrenando' en segundo plano. El indicador de arriba\n"
    "te dice si está entrenado y de cuándo.\n\n"
    "ESTO *NO* PRUEBA: no es lab-ready, no es seguro, no es validación biológica,\n"
    "no es cura. El máximo estado es EXPERT-REVIEW-READY (hipótesis para experto).\n\n"
    "═══ ENGLISH ═══\n\n"
    "RESEARCH ROLES organize the project's computational steps into 5 clear roles.\n"
    "They are NOT autonomous agents: you trigger each step and see the full output.\n"
    "The model TRAINS IN SECONDS each time you run Gatekeeper; it does not run in\n"
    "the background. This screen does NOT prove lab-readiness, safety, validation\n"
    "or a cure. Max status is EXPERT-REVIEW-READY."
)


class ResearchRolesPanel(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#0b1220")
        self._running = False
        self._build()

    def _build(self):
        header = tk.Frame(self, bg="#0f172a")
        header.pack(fill="x")
        tk.Label(header, text="🧩 Roles de Investigación — ejecutables desde la interfaz",
                 bg="#0f172a", fg="white", font=("Segoe UI", 12, "bold"),
                 pady=8).pack(side="left", padx=12)
        tk.Button(header, text="❓ Ayuda / Help", command=self.show_help,
                  bg="#1e293b", fg="white", relief="flat").pack(side="right", padx=10)

        # Estado del modelo (resuelve "no sé si está entrenado")
        self.model_lbl = tk.Label(self, text="", anchor="w",
                                  font=("Segoe UI", 9, "bold"))
        self.model_lbl.pack(fill="x", padx=10, pady=(6, 2))

        tk.Label(self, text="Hipótesis computacionales para revisión experta · "
                 "lab_ready = False · no es cura / seguro / validación",
                 bg="#fef9c3", fg="#854d0e", anchor="w",
                 font=("Segoe UI", 9, "bold")).pack(fill="x", padx=10, pady=(0, 4))

        roles_frame = tk.Frame(self, bg="#0b1220")
        roles_frame.pack(fill="x", padx=10, pady=2)
        self._role_buttons = []
        for role in ROLES:
            self._build_role_card(roles_frame, role)

        out_frame = tk.Frame(self, bg="#0b1220")
        out_frame.pack(fill="both", expand=True, padx=10, pady=(4, 8))
        self.out = tk.Text(out_frame, bg="#020617", fg="#d1fae5", wrap="word",
                           font=("Consolas", 9), relief="flat")
        vsb = ttk.Scrollbar(out_frame, orient="vertical", command=self.out.yview)
        self.out.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.out.pack(side="left", fill="both", expand=True)
        self._log("Elegí un rol y un paso para ejecutar. La salida aparece acá.\n")
        self.refresh_model_state()

    def _build_role_card(self, parent, role):
        card = tk.Frame(parent, bg="#111827", bd=1, relief="solid")
        card.pack(fill="x", pady=3)
        top = tk.Frame(card, bg="#111827")
        top.pack(fill="x", padx=8, pady=(6, 0))
        tk.Label(top, text=f"{role['icon']}  {role['name']}", bg="#111827",
                 fg="#a78bfa", font=("Segoe UI", 10, "bold")).pack(side="left")
        btns = tk.Frame(card, bg="#111827")
        btns.pack(side="right", anchor="e", padx=8, pady=4)
        for st in role["steps"]:
            label = st["label"] + ("  🌐" if st.get("network") else "")
            b = tk.Button(btns, text=f"▶ {label}", anchor="w",
                          bg="#0b3a4a", fg="#7dd3fc", relief="flat",
                          font=("Segoe UI", 8, "bold"), cursor="hand2",
                          command=lambda s=st, rn=role["name"]: self._run_step(s, rn))
            b.pack(side="left", padx=3)
            self._role_buttons.append(b)
        tk.Label(card, text=f"Hace: {role['does']}", bg="#111827", fg="#cbd5e1",
                 font=("Segoe UI", 8), wraplength=1100, justify="left",
                 anchor="w").pack(fill="x", padx=10)
        tk.Label(card, text=f"NO prueba: {role['not_proves']}", bg="#111827",
                 fg="#fca5a5", font=("Segoe UI", 8), wraplength=1100,
                 justify="left", anchor="w").pack(fill="x", padx=10, pady=(0, 6))

    def _log(self, text):
        self.out.configure(state="normal")
        self.out.insert("end", text)
        self.out.see("end")
        self.out.configure(state="disabled")

    def refresh_model_state(self):
        if not APA_SUMMARY.exists():
            self.model_lbl.configure(
                text="⚪ Modelo APA: NO entrenado todavía — pulsá Gatekeeper "
                     "(entrena en segundos, no queda corriendo).",
                bg="#fef3c7", fg="#92400e")
            return
        try:
            data = json.loads(APA_SUMMARY.read_text(encoding="utf-8"))
            gen = data.get("generated", "?")
            auc = data.get("model", {}).get("cv_auc")
            n = len(data.get("candidates", []))
            auc_txt = f"AUC CV {auc:.2f}" if isinstance(auc, (int, float)) else "AUC n/d"
            self.model_lbl.configure(
                text=f"🟢 Modelo APA ENTRENADO: {gen} · {auc_txt} · {n} candidatos · "
                     "entrena en segundos (no queda corriendo en segundo plano).",
                bg="#d1fae5", fg="#065f46")
        except Exception:
            self.model_lbl.configure(text="🟡 Modelo APA: reporte ilegible; re-corré Gatekeeper.",
                                     bg="#fef3c7", fg="#92400e")

    def _run_step(self, step, role_name):
        if self._running:
            self._log("\n[ocupado] esperá a que termine el paso actual.\n")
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
                    self._log(f"\n[fin] código: {item[1]}\n")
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
        top.title("Ayuda / Help — Roles de Investigación")
        top.configure(bg="#0b1220")
        top.geometry("760x560")
        t = tk.Text(top, wrap="word", bg="#0b1220", fg="#e2e8f0",
                    font=("Segoe UI", 10), relief="flat")
        vsb = ttk.Scrollbar(top, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=vsb.set)
        t.insert("end", HELP)
        t.configure(state="disabled")
        vsb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True, padx=8, pady=8)

    def apply_lang(self):
        self.refresh_model_state()
