# -*- coding: utf-8 -*-
"""V34.1.2 authoritative per-screen help.
UX/documentation only. Does not touch engines, gates, scoring or LAB_READY.
"""
from __future__ import annotations
import json, tkinter as tk
from pathlib import Path
from typing import Any
try:
    from tkinter import ttk
except Exception:
    ttk = None
try:
    from gui import i18n
except Exception:
    class _I:
        def is_english(self): return False
    i18n = _I()

ROOT = Path(__file__).resolve().parent.parent
STATUS = ROOT / "dynamic_map" / "dynamic_status.json"
_PATCHED = False
C = {"bg":"#f8fafc","head":"#0b1628","ink":"#0f172a","muted":"#475569","card":"#fff","blue":"#2563eb","green":"#16a34a","amber":"#f59e0b","red":"#dc2626"}

def en():
    try: return bool(i18n.is_english())
    except Exception: return False

def T(es,en_): return en_ if en() else es
def B(es,en_): return {"es":es,"en":en_}
def TR(x):
    return x.get("en" if en() else "es", x.get("es","")) if isinstance(x,dict) else str(x or "")
def bullets(xs): return "\n".join("• "+x for x in xs)
def nums(xs): return "\n".join(f"{i}. {x}" for i,x in enumerate(xs,1))

HELP = {
"route_main": {
"title":B("Ruta principal","Main route"), "match":["Centro de Ruta CONN-CURE"],
"flow":B("Datos → Candidatos → Big Data → Cure Path → Safety → Paquete experto → Revisión externa","Data → Candidates → Big Data → Cure Path → Safety → Expert package → External review"),
"what":B("Resume el estado global, qué está bloqueado y cuál es la siguiente acción segura.","Summarizes global status, what is blocked and the next safe action."),
"steps":B(nums(["Leer Estado de ruta / qué sigue.","Confirmar LAB_READY = 0 si falta evidencia.","Revisar Big Data: FALLBACK/INSUFFICIENT_DATA no se arregla corriendo en bucle.","Revisar Cure Path y la ruta dominante.","Abrir paquete experto, Gap Matrix y Preguntas experto."]),
          nums(["Read Route status / what follows.","Confirm LAB_READY = 0 if evidence is missing.","Review Big Data: FALLBACK/INSUFFICIENT_DATA is not fixed by looping engines.","Review Cure Path and the dominant route.","Open expert package, Gap Matrix and Expert questions."])),
"buttons":[("Flujo completo seguro",B("Actualiza flujo conservador sin relajar gates.","Updates conservative workflow without relaxing gates.")),("Ejecutar Big Data",B("Actualiza predicciones computacionales.","Updates computational predictions.")),("Ejecutar Cure Path",B("Prioriza rutas revisables.","Ranks reviewable routes.")),("Abrir paquete experto",B("Abre material para revisión externa.","Opens material for external review."))],
"io":B("Entrada: dynamic_status, reportes, predicciones. Salida: estado global y acción segura.","Input: dynamic_status, reports, predictions. Output: global status and safe action."),
"next":B("No repetir motores si el bloqueo es evidencia. Preparar paquete experto.","Do not repeat engines if the blocker is evidence. Prepare expert package.")
},
"big_data": {
"title":B("Big Data","Big Data"), "match":["APA Big Data Model"],
"flow":B("Data Lake → Feature Store → Labels → Train/Fallback → Predict → Benchmark → Export CPF","Data Lake → Feature Store → Labels → Train/Fallback → Predict → Benchmark → Export CPF"),
"what":B("Explica Data Lake, Feature Store, labels, fallback, predicciones y benchmark.","Explains Data Lake, Feature Store, labels, fallback, predictions and benchmark."),
"steps":B(nums(["Abrir Data Lake y revisar fuentes.","Abrir Feature Store y variables.","Abrir Labels y controles.","Train/Fallback: si cae en FALLBACK, no es ML robusto.","Predict solo genera predicción computacional.","Benchmark revisa métricas y controles.","Export CPF envía resultados a Cure Path."]),
          nums(["Open Data Lake and review sources.","Open Feature Store and variables.","Open Labels and controls.","Train/Fallback: if it falls into FALLBACK, it is not robust ML.","Predict only generates computational prediction.","Benchmark checks metrics and controls.","Export CPF sends results to Cure Path."])),
"buttons":[("Data Lake",B("Inventario de evidencia.","Evidence inventory.")),("Feature Store",B("Variables usadas.","Used variables.")),("Labels",B("Clases/controles disponibles.","Available classes/controls.")),("Train/Fallback",B("Entrena o activa reglas conservadoras.","Trains or activates conservative rules.")),("Predict",B("Predicción computacional.","Computational prediction.")),("Benchmark",B("Métricas y controles.","Metrics and controls."))],
"io":B("Entrada: Data Lake, features, labels. Salida: predictions, benchmark, export CPF.","Input: Data Lake, features, labels. Output: predictions, benchmark, CPF export."),
"next":B("Si aparece INSUFFICIENT_DATA, buscar dataset/control/evidencia externa antes de interpretar.","If INSUFFICIENT_DATA appears, seek dataset/control/external evidence before interpreting.")
},
"cure_path": {
"title":B("Cure Path Finder","Cure Path Finder"), "match":["CURE PATH FINDER"],
"flow":B("Predicciones → PET / MS / IHC / Safety → Best Current Path → Expert Package","Predictions → PET / MS / IHC / Safety → Best Current Path → Expert Package"),
"what":B("Prioriza la ruta de avance más razonable según evidencia y bloqueadores.","Prioritizes the most reasonable route according to evidence and blockers."),
"steps":B(nums(["Leer Automatic LAB_READY.","Leer Best Current Path y Top route.","Leer Main blocker y Next required evidence.","Si es PET_IMAGING, es localización/diagnóstico a revisar, no acción directa.","Abrir reporte y paquete experto."]),
          nums(["Read Automatic LAB_READY.","Read Best Current Path and Top route.","Read Main blocker and Next required evidence.","If PET_IMAGING, it is localization/diagnostic review, not therapy.","Open report and expert package."])),
"buttons":[("PET score",B("Prioridad PET/localización.","PET/localization priority.")),("Homing/localizador",B("Hipótesis de localización molecular.","Molecular localization hypothesis.")),("Peptide-HLA MS priority",B("Prioriza brecha MS.","Prioritizes MS gap.")),("Best Current Cure Path",B("Ruta prioritaria actual.","Current prioritized route."))],
"io":B("Entrada: predictions, portfolio, safety, DATA_GAP. Salida: ruta, blocker, evidencia requerida.","Input: predictions, portfolio, safety, DATA_GAP. Output: route, blocker, required evidence."),
"next":B("Preparar revisión PET/MS/IHC según brecha dominante.","Prepare PET/MS/IHC review according to dominant gap.")
},
"evidence_v33": {
"title":B("Evidencia V33","Evidence V33"), "match":["V33 Evidencia","V33 Evidence"],
"flow":B("Ranking → DATA_GAP → Gap Matrix → Preguntas experto → Plantillas → Paquete experto","Ranking → DATA_GAP → Gap Matrix → Expert questions → Templates → Expert package"),
"what":B("Convierte evidencia faltante en acciones, preguntas y plantillas.","Turns missing evidence into actions, questions and templates."),
"steps":B(nums(["Ejecutar V33 completo una vez.","Abrir Gap CSV.","Abrir Readiness.","Abrir Preguntas experto.","Crear plantillas.","No repetir motores si la brecha es externa."]),
          nums(["Run full V33 once.","Open Gap CSV.","Open Readiness.","Open Expert questions.","Create templates.","Do not repeat engines if the gap is external."])),
"buttons":[("V33 completo",B("Genera reportes V33.","Generates V33 reports.")),("Gap matrix",B("Matriz de brechas.","Gap matrix.")),("Readiness",B("Preparación y bloqueo.","Readiness and blocker.")),("Preguntas experto",B("Preguntas para revisión externa.","Questions for external review."))],
"io":B("Entrada: ranking, DATA_GAP, safety, Cure Path. Salida: Gap CSV, readiness, preguntas y plantillas.","Input: ranking, DATA_GAP, safety, Cure Path. Output: Gap CSV, readiness, questions and templates."),
"next":B("Abrir Gap CSV, Readiness y Preguntas experto.","Open Gap CSV, Readiness and Expert questions.")
},
"results": {"title":B("Resultados","Results"),"match":["Resultados","Results","Reportes"],"flow":B("Reportes → Paquete experto → Revisión humana → Evidencia externa","Reports → Expert package → Human review → External evidence"),"what":B("Separa reportes computacionales, hipótesis presentables y evidencia faltante.","Separates computational reports, presentable hypotheses and missing evidence."),"steps":B(nums(["Abrir HTML/MD/CSV.","Verificar lenguaje seguro.","Abrir paquete experto.","Compartir solo resumen no confidencial."]),nums(["Open HTML/MD/CSV.","Verify safe language.","Open expert package.","Share only non-confidential summary."])),"buttons":[("Reporte HTML",B("Reporte visual.","Visual report.")),("Reporte MD",B("Reporte auditable.","Auditable report.")),("Brief visual",B("Resumen no confidencial.","Non-confidential summary."))],"io":B("Entrada: reportes. Salida: HTML/MD/CSV, brief y paquete experto.","Input: reports. Output: HTML/MD/CSV, brief and expert package."),"next":B("Verificar no uso clínico y pendiente de evidencia externa.","Verify no clinical use and pending external evidence.")},
"candidates": {"title":B("Candidatos","Candidates"),"match":["Candidatos","Candidates","Candidate Factory"],"flow":B("Seeds → Candidate Factory → Cartera → RED/AMBER/GREEN → Evidencia requerida","Seeds → Candidate Factory → Portfolio → RED/AMBER/GREEN → Required evidence"),"what":B("Explica cartera computacional, semáforos y bloqueadores.","Explains computational portfolio, color states and blockers."),"steps":B(nums(["Abrir cartera.","Filtrar RED/AMBER/GREEN.","Leer blocker.","Atacar MS/IHC/dataset/PET/safety."]),nums(["Open portfolio.","Filter RED/AMBER/GREEN.","Read blocker.","Attack MS/IHC/dataset/PET/safety."])),"buttons":[("Candidate Factory",B("Regenera cartera.","Regenerates portfolio.")),("Exportar CSV",B("Exporta trazabilidad.","Exports traceability."))],"io":B("Entrada: seeds, rutas y safety. Salida: portfolio, CSV, blocker.","Input: seeds, routes and safety. Output: portfolio, CSV, blocker."),"next":B("Resolver blocker específico antes de promover interpretación.","Resolve specific blocker before promoting interpretation.")},
"safety": {"title":B("Seguridad / gates","Safety / gates"),"match":["Seguridad","Safety","gates","Riesgo"],"flow":B("Candidato → BLAST / tejido sano / adrenal normal / CYP11B1 → Gate result","Candidate → BLAST / healthy tissue / normal adrenal / CYP11B1 → Gate result"),"what":B("Explica falsación, off-target y gates.","Explains falsification, off-target and gates."),"steps":B(nums(["Revisar tejido sano.","Revisar adrenal normal.","Revisar CYP11B1.","Resolver AMBER.","Mantener bloqueo si falta evidencia."]),nums(["Review healthy tissue.","Review normal adrenal.","Review CYP11B1.","Resolve AMBER.","Keep blocked if evidence is missing."])),"buttons":[("CYP11B1",B("Cruce CYP11B1/CYP11B2.","CYP11B1/CYP11B2 cross-risk.")),("Composite",B("Resumen de gates.","Gate summary."))],"io":B("Entrada: BLAST, tejido sano, adrenal normal. Salida: RED/AMBER/GREEN y blocker.","Input: BLAST, healthy tissue, normal adrenal. Output: RED/AMBER/GREEN and blocker."),"next":B("Mantener LAB_READY=0 hasta resolver off-target y evidencia externa.","Keep LAB_READY=0 until off-target and external evidence are resolved.")},
"experts": {"title":B("Expertos / outreach","Experts / outreach"),"match":["Expertos","Outreach","Experts"],"flow":B("Brief → Preguntas experto → Contacto → Respuesta → Evidencia","Brief → Expert questions → Contact → Response → Evidence"),"what":B("Guía revisión externa, plantillas y seguimiento.","Guides external review, templates and tracking."),"steps":B(nums(["Abrir brief no confidencial.","Abrir preguntas experto.","Elegir experto correcto.","Enviar preguntas concretas.","Registrar respuesta."]),nums(["Open non-confidential brief.","Open expert questions.","Choose suitable expert.","Send concrete questions.","Record response."])),"buttons":[("Preguntas experto",B("Preguntas concretas.","Concrete questions.")),("Plantillas",B("Templates de contacto.","Contact templates."))],"io":B("Entrada: brief, preguntas, plantillas. Salida: correo revisable y tracking.","Input: brief, questions, templates. Output: reviewable email and tracking."),"next":B("Enviar solo resumen no confidencial al experto adecuado.","Send only non-confidential summary to the suitable expert.")},
"ip": {"title":B("IP / trazabilidad","IP / traceability"),"match":["IP / trazabilidad","IP / traceability","Trazabilidad","Traceability"],"flow":B("Archivo crítico → timestamp → .ots → verificación","Critical file → timestamp → .ots → verification"),"what":B("Registra fechas, archivos críticos, .ots y trazabilidad.","Records dates, critical files, .ots and traceability."),"steps":B(nums(["Seleccionar archivos.","Estampar.","Conservar .ots.","Verificar antes de compartir."]),nums(["Select files.","Timestamp.","Keep .ots.","Verify before sharing."])),"buttons":[("Estampar",B("Registra fecha de archivos.","Records file date.")),("Verificar",B("Verifica .ots.","Verifies .ots."))],"io":B("Entrada: archivos/reportes. Salida: timestamp y .ots.","Input: files/reports. Output: timestamp and .ots."),"next":B("Estampar paquete antes de compartir.","Timestamp package before sharing.")}
}

STATUS = [("LAB_READY = 0",B("No hay salida lista para avance automático.","No output is ready for automatic advancement.")),("FALLBACK_RULE_BASED",B("Reglas conservadoras por datos/controles insuficientes.","Conservative rules due to insufficient data/controls.")),("INSUFFICIENT_DATA",B("Faltan datos o controles.","Data or controls are missing.")),("DATA_GAP",B("Brecha de evidencia externa.","External evidence gap.")),("RED/AMBER/GREEN",B("RED bloquea; AMBER requiere evidencia; GREEN no implica avance automático.","RED blocks; AMBER requires evidence; GREEN does not imply automatic advancement."))]

def warning():
    raw=""
    try: raw=json.dumps(json.loads((ROOT/"dynamic_map"/"dynamic_status.json").read_text(encoding="utf-8")), ensure_ascii=False).lower()
    except Exception: pass
    xs=[]
    if any(s in raw for s in ("lab_ready","data_gap","ihc","ms","dim 5","second dataset","insufficient")):
        xs.append(T("No avanzar automáticamente: preparar paquete experto y revisar evidencia faltante.","Do not advance automatically: prepare expert package and review missing evidence."))
    if any(s in raw for s in ("fallback_rule_based","insufficient_data")):
        xs.append(T("Modo fallback: reglas conservadoras, no ML robusto.","Fallback mode: conservative rules, not robust ML."))
    return bullets(xs or [T("Revisar estados, brechas y siguiente acción segura.","Review statuses, gaps and next safe action.")])

def detect(text):
    low=(text or "").lower()
    for k,inf in HELP.items():
        for m in inf["match"]:
            if m.lower() in low: return k
    return None

def current(root):
    texts=[]
    def walk(w):
        try:
            for c in w.winfo_children():
                try:
                    if isinstance(c,tk.Label): texts.append(str(c.cget("text") or ""))
                except Exception: pass
                walk(c)
        except Exception: pass
    walk(root)
    joined="\n".join(texts)
    return detect(joined) or "route_main"

class SF(tk.Frame):
    def __init__(self,p):
        super().__init__(p,bg=C["bg"]); self.cv=tk.Canvas(self,bg=C["bg"],highlightthickness=0); self.inner=tk.Frame(self.cv,bg=C["bg"]); sb=tk.Scrollbar(self,orient="vertical",command=self.cv.yview); self.cv.configure(yscrollcommand=sb.set); self.win=self.cv.create_window((0,0),window=self.inner,anchor="nw"); self.cv.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y"); self.inner.bind("<Configure>",lambda e:self.cv.configure(scrollregion=self.cv.bbox("all"))); self.cv.bind("<Configure>",lambda e:self.cv.itemconfigure(self.win,width=e.width))
def card(p,title,body,color=None):
    f=tk.Frame(p,bg=C["card"],highlightbackground="#d7e2f2",highlightthickness=1); f.pack(fill="x",padx=12,pady=6)
    tk.Label(f,text=title,bg=C["card"],fg=color or C["blue"],font=("Segoe UI",11,"bold"),anchor="w").pack(fill="x",padx=12,pady=(10,2))
    tk.Label(f,text=body,bg=C["card"],fg=C["ink"],font=("Segoe UI",9),justify="left",wraplength=880,anchor="w").pack(fill="x",padx=12,pady=(0,10))
def draw(cv,inf):
    cv.delete("all"); parts=[p.strip() for p in TR(inf["flow"]).split("→")]; w=max(900,cv.winfo_width() or 900); y=35
    cv.create_text(26,y,anchor="nw",text=TR(inf["title"]),font=("Segoe UI",18,"bold"),fill=C["ink"]); y+=55
    bw=min(155,max(110,int((w-80)/max(1,len(parts)))-18)); gap=max(16,int((w-60-len(parts)*bw)/max(1,len(parts)-1))) if len(parts)>1 else 30; x=30
    for i,p in enumerate(parts):
        fill="#eff6ff" if i<2 else "#f0fdf4" if i<len(parts)-2 else "#fff7ed"; outline=[C["blue"],"#0284c7",C["green"],C["amber"],"#7c3aed"][i%5]
        cv.create_rectangle(x,y,x+bw,y+78,fill=fill,outline=outline,width=2); cv.create_text(x+bw/2,y+39,text=p,width=bw-12,justify="center",font=("Segoe UI",9,"bold"))
        if i<len(parts)-1: cv.create_line(x+bw+2,y+39,x+bw+gap-4,y+39,arrow="last",width=2,fill="#64748b")
        x+=bw+gap

class Modal(tk.Toplevel):
    def __init__(self,owner,key):
        self.key=key if key in HELP else "route_main"; self.inf=HELP[self.key]; super().__init__(owner)
        self.title("❔ "+TR(self.inf["title"])); self.geometry("1020x780"); self.minsize(840,620); self.configure(bg=C["bg"]); self.build()
    def build(self):
        h=tk.Frame(self,bg=C["head"]); h.pack(fill="x")
        tk.Label(h,text="❔ "+TR(self.inf["title"]),bg=C["head"],fg="#e0f2fe",font=("Segoe UI",18,"bold")).pack(anchor="w",padx=16,pady=(12,2))
        tk.Label(h,text=T("Ayuda específica y paso a paso — V34.1.2","Specific step-by-step help — V34.1.2"),bg=C["head"],fg="#9fb0ca").pack(anchor="w",padx=16,pady=(0,10))
        w=tk.Frame(self,bg="#fff7ed",highlightbackground=C["amber"],highlightthickness=1); w.pack(fill="x",padx=12,pady=(10,4))
        tk.Label(w,text=warning(),bg="#fff7ed",fg="#7c2d12",justify="left",wraplength=930,font=("Segoe UI",9,"bold")).pack(fill="x",padx=12,pady=8)
        nb=ttk.Notebook(self) if ttk else None
        if nb:
            nb.pack(fill="both",expand=True,padx=10,pady=8); self.tab(nb,T("Resumen","Overview"),self.overview); self.flow(nb); self.tab(nb,T("Paso a paso","Step by step"),self.step); self.tab(nb,T("Botones","Buttons"),self.buttons); self.tab(nb,T("Entradas/salidas","Inputs/outputs"),self.io); self.tab(nb,T("Estados","Status"),self.status); self.tab(nb,T("Límites","Limits"),self.limits); self.tab(nb,T("Siguiente paso","Next step"),self.next)
        tk.Button(self,text=T("Cerrar","Close"),command=self.destroy,bg="#64748b",fg="white",relief="flat",padx=14,pady=6).pack(side="right",padx=12,pady=10)
    def tab(self,nb,title,fn): sf=SF(nb); nb.add(sf,text=title); fn(sf.inner)
    def flow(self,nb): f=tk.Frame(nb,bg=C["bg"]); nb.add(f,text=T("Flujo visual","Visual flow")); cv=tk.Canvas(f,bg=C["bg"],height=540,highlightthickness=0); cv.pack(fill="both",expand=True,padx=8,pady=8); cv.bind("<Configure>",lambda e:draw(cv,self.inf)); draw(cv,self.inf)
    def overview(self,p): card(p,T("Qué hace esta ventana","What this screen does"),TR(self.inf["what"]),C["blue"]); card(p,T("Cuándo usarla","When to use it"),T("Para entender esta pantalla, qué botón tocar y qué NO interpretar.","To understand this screen, what button to click and what NOT to interpret."),C["green"])
    def step(self,p): card(p,T("Paso a paso recomendado","Recommended step by step"),TR(self.inf["steps"]),C["green"])
    def buttons(self,p):
        for name,desc in self.inf["buttons"]: card(p,name,T(f"Qué hace: {TR(desc)}\nQué NO hace: no cambia gates ni reemplaza evidencia externa.","What it does: "+TR(desc)+"\nWhat it does NOT do: it does not change gates or replace external evidence."),C["blue"])
    def io(self,p): card(p,T("Entradas y salidas","Inputs and outputs"),TR(self.inf["io"]),C["blue"])
    def status(self,p):
        for k,v in STATUS: card(p,k,TR(v),C["blue"])
    def limits(self,p): card(p,T("Qué NO significa","What this does NOT mean"),T("No es conclusión confirmada.\nNo sustituye revisión experta.\nNo convierte una hipótesis en candidato seguro.\nNo relaja LAB_READY=0.","It is not a confirmed conclusion.\nIt does not replace expert review.\nIt does not turn a hypothesis into a safe candidate.\nIt does not relax LAB_READY=0."),C["red"])
    def next(self,p): card(p,T("Siguiente acción segura","Next safe action"),TR(self.inf["next"]),C["green"])

def open_help(owner,key): Modal(owner,key)

def add_btn(header,key):
    try:
        for ch in header.winfo_children():
            if isinstance(ch,tk.Button) and ("ayuda" in str(ch.cget("text")).lower() or "help" in str(ch.cget("text")).lower()):
                ch.configure(text=T("❔ Ayuda","❔ Help"),command=lambda h=header,k=key:open_help(h,k),bg=C["amber"],fg="#111827"); setattr(ch,"_v3412",True); return
        b=tk.Button(header,text=T("❔ Ayuda","❔ Help"),command=lambda h=header,k=key:open_help(h,k),bg=C["amber"],fg="#111827",relief="flat",cursor="hand2",font=("Segoe UI",9,"bold"),padx=10,pady=4,bd=0); setattr(b,"_v3412",True); b.pack(side="right",padx=10,pady=5)
    except Exception: pass

def scan(root):
    try: kids=root.winfo_children()
    except Exception: return
    for c in kids:
        try:
            txt=str(c.cget("text") or "") if isinstance(c,(tk.Label,tk.Button)) else ""
            key=detect(txt)
            if key: add_btn(c.master,key)
            if isinstance(c,tk.Button) and ("ayuda" in str(c.cget("text")).lower() or "help" in str(c.cget("text")).lower()):
                if not getattr(c,"_v3412",False): c.configure(text=T("❔ Ayuda","❔ Help"),command=lambda r=root:open_help(r,current(r)))
        except Exception: pass
        scan(c)

def loop(root,n=20):
    scan(root)
    if n>0:
        try: root.after(650,lambda:loop(root,n-1))
        except Exception: pass

def apply_v34_1_2_authoritative_screen_help(MainWindow):
    global _PATCHED
    if _PATCHED or getattr(MainWindow,"_v3412_authoritative_help",False): return
    _PATCHED=True; old=MainWindow._build_ui; old_lang=getattr(MainWindow,"_apply_lang",None)
    def build(self):
        old(self); loop(self.root,24)
    def lang_apply(self):
        if callable(old_lang): old_lang(self)
        loop(self.root,8)
    MainWindow._build_ui=build
    if callable(old_lang): MainWindow._apply_lang=lang_apply
    MainWindow._v3412_authoritative_help=True
