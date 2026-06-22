# CONN-CURE GUI — Visual Changelog

Cambios visibles en la interfaz (no solo "conectado al Process Center").

## 1. Menú lateral (sidebar) — antes vs después

- **Antes (14 ítems):** Mapa · Etapas · Candidatos · Procesos · V30 · Setup · Descubrir · Atlas ·
  Riesgo · 3D · Expertos · Outreach · IP · Ayuda. (ver `before_gui_menu.csv`)
- **Después (18 ítems):** Mapa · **🧬 Ruta CONN-CURE** · **🪄 Asistente** · **📋 Estado NEEDS_*** ·
  **📂 Reportes CONN-CURE** · Etapas · Candidatos · Procesos · V30 · Setup · Descubrir · Atlas ·
  Riesgo · 3D · Expertos · Outreach · IP · Ayuda. (ver `after_gui_menu.csv`)

Las **4 entradas nuevas** aparecen en posiciones 2-5 (debajo de "Mapa"), bilingües (ES/EN):
Ruta CONN-CURE (pantalla), Asistente (wizard), Estado NEEDS_* (refresca + muestra estado),
Reportes CONN-CURE (abre la carpeta de reportes).

## 1b. Evidencia ejecutada (anti-falso-avance)

`python -m branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator --e2e` ejecuta los
comandos LITERALES de los botones (subprocess) -> **REAL_GUI_PATH_EXECUTED (7/7 acciones OK, exit 0)**
y emite artefactos reales: conn_cure_pipeline_status.json, CONN_CURE_FULL_PATH_EXECUTIVE.md,
full_path_patient_summary.csv, full_path_needs_status.csv, full_path_gui_actions_log.csv. Auditoría:
`docs/CONN_CURE_ANTI_FALSE_PROGRESS_AUDIT.md` -> clasificación **REAL_GUI_PROGRAM** (13/13 REAL_GUI_READY).

## 2. Pantalla nueva: Ruta CONN-CURE (`gui/conn_cure_path_panel.py`)

- **12 nodos ejecutables** (Datos → Firma → Forma → Mutación → HLA → Secuencias → Péptidos →
  NetMHCpan → BLAST → Recurrencia → Gates → Auditoría/Reporte), cada uno con botón **Ejecutar** + **Ayuda**.
- **Barra de acciones:** Asistente · Inicializar plantillas · Cargar cohorte · Ejecutar dry-run completo ·
  Ver estado NEEDS_* · Idioma ES/EN · Ayuda.
- **2ª barra:** Abrir reporte ejecutivo · Abrir carpeta de reportes · Exportar resumen colaborador ·
  (etiqueta de cohorte cargada).
- **Panel de estado** que lee `conn_cure_pipeline_status.json` y muestra mutation/HLA/sequence/peptide/
  NetMHCpan/BLAST/MS/T-cell + lista NEEDS_* + nivel de preparación.
- **Consola** que transmite la salida real de cada módulo.

## 3. Asistente / Wizard

Toplevel paso a paso: idioma → modo (dry-run/exploratory/country-ready/supervised-with-ffpe/
mutation-to-peptide/recurrence) → cohorte (cargar o sintética) → ejecutar → abrir reportes → exportar.
Completable sin escribir comandos.

## 4. Botones → función real

| botón | función | módulo / acción |
|---|---|---|
| Inicializar plantillas | `_run(ORCH, --init-templates)` | orquestador |
| Ejecutar dry-run completo | `_run(ORCH, --mode full-dry-run)` | orquestador (compone master) |
| Ejecutar (nodo Firma) | `_run(PIPELINE)` | blood_urine_signature_pipeline |
| Ejecutar (nodo Forma/Recurrencia) | `_run(MASTER)` | master_permutator |
| Ejecutar (nodo Péptidos) | `_run(BRIDGE)` | blood→neoantigen bridge |
| Ejecutar (nodo Secuencias/NetMHCpan/BLAST) | `_run(PREPARER)` | sequence/prediction preparer |
| Ver estado NEEDS_* | `_run(ORCH, --status)` | orquestador (status JSON) |
| Cargar cohorte | `filedialog` → `--input` | cualquiera del camino |
| Abrir reporte ejecutivo | `webbrowser.open` | APA_MASTER_..._EXECUTIVE.md |
| Abrir carpeta de reportes | `webbrowser.open` | research_workflows/reports/apa_master_permutator |
| Exportar resumen colaborador | escribe + abre | collaborator_summary.txt |

## 5. Bilingüe + ayuda

- 2 claves nav (`nav_path`, `nav_wizard`) + ~30 claves `ccp_*` en ES y EN (`gui/i18n.py`).
- Ayuda por nodo (messagebox ES/EN) + Ayuda de pantalla (Toplevel ES/EN).
- Re-render en vivo al cambiar idioma (`apply_lang` + `i18n.on_change`).

## 6. Seguridad de redacción

Disclaimer fijo en la pantalla: "Genera HIPÓTESIS… NO produce terapia, cura, vector, dosis ni
recomendación clínica." Sin "cura/terapia lista/vector seguro/human-ready" (test lo verifica).

## Qué sigue siendo manual / CLI avanzado

- Colocar FASTA UniProt, instalar NetMHCpan/MHCflurry, proteoma humano para BLAST, cohorte FFPE real,
  correr MS/T-cell en laboratorio.
- Formulario visual de Settings (el backend `config/conn_cure_gui_settings.json` existe; se edita el JSON).
- La CLI `python -m ...` sigue disponible como modo avanzado.
