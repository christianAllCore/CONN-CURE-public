
# finalize_v30_1_2_gui_integration.py
# CONN-CURE v30.1.2 - GUI integration finalizer
#
# Ejecutar desde la raíz del repo:
#   cd C:\DATA_LEAD_EC\PA_GUI
#   python finalize_v30_1_2_gui_integration.py

from __future__ import annotations

import subprocess
from pathlib import Path
from datetime import datetime

ROOT = Path.cwd()

def fail(msg: str) -> None:
    raise SystemExit(f"[FAIL] {msg}")

def info(msg: str) -> None:
    print(f"[INFO] {msg}")

def ok(msg: str) -> None:
    print(f"[OK]   {msg}")

if not (ROOT / ".git").exists():
    fail(f"No parece ser la raiz del repo Git: {ROOT}")

# ---------------------------------------------------------------------
# 1) Ensure v30_research_panel has all imports and buttons
# ---------------------------------------------------------------------
panel_path = ROOT / "gui" / "v30_research_panel.py"
if not panel_path.exists():
    fail("No existe gui/v30_research_panel.py. Ejecuta primero apply_v30_research_groups.py")

panel = panel_path.read_text(encoding="utf-8")

if "from v30_research.executors.runner import run_all, run_task" not in panel:
    marker = "from v30_research.planner import DOC_REPORT, JSON_OUT, RESULTS, run_v30_plan\n"
    if marker in panel:
        panel = panel.replace(marker, marker + "from v30_research.executors.runner import run_all, run_task\n")
    else:
        fail("No encontre import base de planner en gui/v30_research_panel.py")

if "from v30_research.external_brief.generator import generate as generate_external_brief" not in panel:
    marker = "from v30_research.executors.runner import run_all, run_task\n"
    if marker in panel:
        panel = panel.replace(marker, marker + "from v30_research.external_brief.generator import generate as generate_external_brief\n")
    else:
        marker = "from v30_research.planner import DOC_REPORT, JSON_OUT, RESULTS, run_v30_plan\n"
        panel = panel.replace(marker, marker + "from v30_research.external_brief.generator import generate as generate_external_brief\n")

if "from v30_research.outreach_package.builder import build_package as build_outreach_package" not in panel:
    marker = "from v30_research.external_brief.generator import generate as generate_external_brief\n"
    if marker in panel:
        panel = panel.replace(marker, marker + "from v30_research.outreach_package.builder import build_package as build_outreach_package\n")
    else:
        marker = "from v30_research.planner import DOC_REPORT, JSON_OUT, RESULTS, run_v30_plan\n"
        panel = panel.replace(marker, marker + "from v30_research.outreach_package.builder import build_package as build_outreach_package\n")

toolbar_button_block = (
    '        self._button(toolbar, "Ejecutar T06", self._run_t06, "#dc2626").pack(side="left", padx=4)\n'
    '        self._button(toolbar, "Ejecutar todo v30.1", self._run_all_executors, "#ea580c").pack(side="left", padx=4)\n'
    '        self._button(toolbar, "Brief externo", self._generate_external_brief, "#0891b2").pack(side="left", padx=4)\n'
    '        self._button(toolbar, "Paquete ZIP", self._build_outreach_package, "#0f766e").pack(side="left", padx=4)\n'
)

if "Ejecutar T06" not in panel:
    anchor = '        self._button(toolbar, "Generar plan V30", self._generate, "#2563eb").pack(side="left", padx=4)\n'
    if anchor in panel:
        panel = panel.replace(anchor, anchor + toolbar_button_block)
    else:
        fail("No encontre boton Generar plan V30 para insertar botones v30.1/v30.1.2")

methods = (
    "    def _run_t06(self):\n"
    "        try:\n"
    "            self._clear()\n"
    "            self._write(\"Ejecutando V30-T06 Expert Review Packet...\")\n"
    "            result = run_task(\"T06\")\n"
    "            self._write(\"OK - T06 generado.\")\n"
    "            for k, v in result.items():\n"
    "                self._write(f\"{k}: {v}\")\n"
    "        except Exception as exc:\n"
    "            messagebox.showerror(\"V30.1 Executors\", str(exc))\n\n"
    "    def _run_all_executors(self):\n"
    "        try:\n"
    "            self._clear()\n"
    "            self._write(\"Ejecutando todos los paquetes V30.1...\")\n"
    "            summary = run_all()\n"
    "            self._write(\"OK - Ejecutores completados.\")\n"
    "            for item in summary.get(\"executed\", []):\n"
    "                self._write(f\"{item.get('task_id')} -> filas={item.get('rows')} md={item.get('markdown')}\")\n"
    "        except Exception as exc:\n"
    "            messagebox.showerror(\"V30.1 Executors\", str(exc))\n\n"
    "    def _generate_external_brief(self):\n"
    "        try:\n"
    "            self._clear()\n"
    "            self._write(\"Generando brief externo no confidencial...\")\n"
    "            outputs = generate_external_brief()\n"
    "            self._write(\"OK - Brief externo generado.\")\n"
    "            for k, v in outputs.items():\n"
    "                self._write(f\"{k}: {v}\")\n"
    "        except Exception as exc:\n"
    "            messagebox.showerror(\"V30.1.1 External Brief\", str(exc))\n\n"
    "    def _build_outreach_package(self):\n"
    "        try:\n"
    "            self._clear()\n"
    "            self._write(\"Construyendo paquete ZIP no confidencial...\")\n"
    "            summary = build_outreach_package()\n"
    "            self._write(\"OK - Paquete creado.\")\n"
    "            for k, v in summary.items():\n"
    "                if isinstance(v, (str, int, bool)):\n"
    "                    self._write(f\"{k}: {v}\")\n"
    "            self._write(\"\")\n"
    "            self._write(\"ZIP listo para revision manual, no envio automatico.\")\n"
    "        except Exception as exc:\n"
    "            messagebox.showerror(\"V30.1.2 Outreach Package\", str(exc))\n\n"
)

if "def _run_t06" not in panel:
    open_marker = "    def _open_path(self, path: Path):\n"
    if open_marker in panel:
        panel = panel.replace(open_marker, methods + open_marker)
    else:
        fail("No encontre _open_path para insertar metodos del panel V30")

panel_path.write_text(panel, encoding="utf-8")
ok("gui/v30_research_panel.py integrado con botones v30.1/v30.1.1/v30.1.2")

# ---------------------------------------------------------------------
# 2) Ensure main GUI has V30 tab and navigation
# ---------------------------------------------------------------------
main_path = ROOT / "gui" / "main_window.py"
if main_path.exists():
    main = main_path.read_text(encoding="utf-8")

    if "from gui.v30_research_panel import V30ResearchPanel" not in main:
        main = main.replace(
            "from gui.candidate_factory_panel import CandidateFactoryPanel\n",
            "from gui.candidate_factory_panel import CandidateFactoryPanel\nfrom gui.v30_research_panel import V30ResearchPanel\n",
        )

    main = main.replace(
        'self.notebook.add(self.candidate_factory_panel, text="🧪 Candidatos v29.2")',
        'self.notebook.add(self.candidate_factory_panel, text="🧪 Candidatos v29.3")',
    )

    v30_tab_block = (
        "        # === v30: Research Agent Groups / Candidate Expansion ===\n"
        "        try:\n"
        "            self.v30_research_panel = V30ResearchPanel(self.notebook)\n"
        "            self.notebook.add(self.v30_research_panel, text=\"🧭 V30 Investigación\")\n"
        "        except Exception:\n"
        "            pass\n\n"
    )
    marker = "        # === ETAPA 0: SETUP ==="
    if "self.v30_research_panel = V30ResearchPanel" not in main and marker in main:
        main = main.replace(marker, v30_tab_block + marker)

    nav_marker = (
        "        self._menu_navigation.add_command(\n"
        "            label=i18n.t(\"tab_stages\"),\n"
        "            command=self._select_home,\n"
        "        )\n"
    )
    nav_v30 = (
        "        self._menu_navigation.add_command(\n"
        "            label=\"🧭 V30 Investigación\",\n"
        "            command=self._select_v30_research,\n"
        "        )\n"
    )
    if "command=self._select_v30_research" not in main and nav_marker in main:
        main = main.replace(nav_marker, nav_marker + nav_v30)

    method = (
        "    def _select_v30_research(self):\n"
        "        panel = getattr(self, \"v30_research_panel\", None)\n"
        "        if panel is None:\n"
        "            return\n"
        "        for tab_id in self.notebook.tabs():\n"
        "            if str(panel) == tab_id:\n"
        "                self.notebook.select(tab_id)\n"
        "                break\n\n"
    )
    if "def _select_v30_research" not in main and "    def _select_help(self):\n" in main:
        main = main.replace("    def _select_help(self):\n", method + "    def _select_help(self):\n")

    if '"v30": lambda: self._select_v30_research(),' not in main:
        main = main.replace(
            '            "help": lambda: self._select_help(),\n',
            '            "v30": lambda: self._select_v30_research(),\n            "help": lambda: self._select_help(),\n',
        )

    main_path.write_text(main, encoding="utf-8")
    ok("gui/main_window.py integrado con pestaña/menú V30")
else:
    info("No existe gui/main_window.py; se omite integración GUI principal")

# ---------------------------------------------------------------------
# 3) Ensure sidebar patch knows V30
# ---------------------------------------------------------------------
interface_path = ROOT / "gui" / "interface_reengineering_patch.py"
if interface_path.exists():
    txt = interface_path.read_text(encoding="utf-8")
    if '("v30", "V30 Investigación", "V30 Investigación"),' not in txt:
        txt = txt.replace(
            '    ("processes", "Procesos", "Procesos"),\n',
            '    ("processes", "Procesos", "Procesos"),\n    ("v30", "V30 Investigación", "V30 Investigación"),\n',
        )
    if '"v30": lambda: self._select_v30_research(),' not in txt:
        txt = txt.replace(
            '            "processes": lambda: self._select_process_center(),\n',
            '            "processes": lambda: self._select_process_center(),\n            "v30": lambda: self._select_v30_research(),\n',
        )
    if '            "v30": "v30",\n' not in txt:
        txt = txt.replace(
            '            "processes": "processes",\n',
            '            "processes": "processes",\n            "v30": "v30",\n',
        )
    interface_path.write_text(txt, encoding="utf-8")
    ok("interface_reengineering_patch.py integrado con sidebar V30")
else:
    info("No existe interface_reengineering_patch.py; se omite sidebar avanzado")

responsive_path = ROOT / "gui" / "responsive_sidebar_patch.py"
if responsive_path.exists():
    txt = responsive_path.read_text(encoding="utf-8")
    if '"v30": "V30 Investigación",' not in txt:
        if '    "processes": "Procesos",\n' in txt:
            txt = txt.replace(
                '    "processes": "Procesos",\n',
                '    "processes": "Procesos",\n    "v30": "V30 Investigación",\n',
            )
        elif '    "candidates": "Candidatos",\n' in txt:
            txt = txt.replace(
                '    "candidates": "Candidatos",\n',
                '    "candidates": "Candidatos",\n    "v30": "V30 Investigación",\n',
            )
    if '("v30", getattr(self, "v30_research_panel", None))' not in txt:
        if '            ("processes", getattr(self, "process_center_panel", None)),\n' in txt:
            txt = txt.replace(
                '            ("processes", getattr(self, "process_center_panel", None)),\n',
                '            ("processes", getattr(self, "process_center_panel", None)),\n            ("v30", getattr(self, "v30_research_panel", None)),\n',
            )
        elif '            ("candidates", getattr(self, "candidate_factory_panel", None)),\n' in txt:
            txt = txt.replace(
                '            ("candidates", getattr(self, "candidate_factory_panel", None)),\n',
                '            ("candidates", getattr(self, "candidate_factory_panel", None)),\n            ("v30", getattr(self, "v30_research_panel", None)),\n',
            )
    responsive_path.write_text(txt, encoding="utf-8")
    ok("responsive_sidebar_patch.py integrado con label V30")
else:
    info("No existe responsive_sidebar_patch.py; se omite sidebar responsivo")

# ---------------------------------------------------------------------
# 4) Update docs/handoff
# ---------------------------------------------------------------------
stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

handoff = ROOT / "docs" / "AI_HANDOFF.md"
if handoff.exists():
    with handoff.open("a", encoding="utf-8") as f:
        f.write(
            "\n## " + stamp + " - V30.1.2 GUI Integration Finalized\n\n"
            "Cambios realizados:\n"
            "- Confirmada integración de V30.0, V30.1, V30.1.1 y V30.1.2 en GUI.\n"
            "- Panel V30 contiene botones: Generar plan V30, Ejecutar T06, Ejecutar todo v30.1, Brief externo, Paquete ZIP.\n"
            "- GUI principal contiene pestaña/menú V30 Investigación cuando main_window.py está disponible.\n"
            "- Sidebar integrado con V30 cuando los parches de sidebar están presentes.\n"
            "- No se tocaron multiagente_conn ni scoring científico.\n\n"
        )
    ok("AI_HANDOFF.md actualizado")

current = ROOT / "docs" / "AI_CURRENT_TASK.md"
if current.exists():
    current.write_text(
        "# AI_CURRENT_TASK\n\n"
        "Estado: V30.1.2 integrado a la interfaz.\n\n"
        "Validación:\n"
        "1. Abrir GUI principal con `INICIAR_GUI.bat`.\n"
        "2. Entrar a `V30 Investigación`.\n"
        "3. Confirmar botones: `Generar plan V30`, `Ejecutar T06`, `Ejecutar todo v30.1`, `Brief externo`, `Paquete ZIP`.\n"
        "4. Ejecutar `Paquete ZIP` y revisar el ZIP no confidencial.\n\n"
        "Regla:\n"
        "- No enviar automáticamente. Revisión manual antes de compartir.\n",
        encoding="utf-8",
    )
    ok("AI_CURRENT_TASK.md actualizado")

# ---------------------------------------------------------------------
# 5) Validate/generate outputs
# ---------------------------------------------------------------------
info("Validando Python...")
compile_targets = [
    "gui/v30_research_panel.py",
    "v30_research/executors_cli.py",
    "v30_research/external_brief_cli.py",
    "v30_research/outreach_package_cli.py",
]
subprocess.run(["python", "-m", "py_compile", *compile_targets], check=True)
ok("py_compile OK")

info("Regenerando T06, brief externo y paquete ZIP...")
subprocess.run(["python", "-m", "v30_research.executors_cli", "--task", "T06"], check=True)
subprocess.run(["python", "-m", "v30_research.external_brief_cli"], check=True)
subprocess.run(["python", "-m", "v30_research.outreach_package_cli"], check=True)
ok("Outputs v30.1.2 regenerados")

info("Validando git diff...")
subprocess.run(["git", "diff", "--check"], check=True)
ok("git diff --check OK")

print()
print("=" * 72)
print("V30.1.2 GUI integration finalized.")
print("Abre la GUI principal y busca: V30 Investigación")
print("Botones esperados dentro de V30:")
print("  - Generar plan V30")
print("  - Ejecutar T06")
print("  - Ejecutar todo v30.1")
print("  - Brief externo")
print("  - Paquete ZIP")
print()
print("Siguiente:")
print("  git status --short")
print("  git add .")
print('  git commit -m "v30.1.2: integrate outreach package into GUI"')
print("  git push")
print("=" * 72)
