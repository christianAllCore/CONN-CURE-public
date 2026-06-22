# GUI Reality Check — CONN-CURE

Auditoría honesta de por qué la GUI seguía viéndose igual y qué se cambió de verdad.

## Diagnóstico honesto: por qué la captura seguía igual

El menú lateral visible lo construye `gui/interface_reengineering_patch.py` (lista `NAV`), aplicado
por el launcher `CONN_CURE_GUI.py`. La integración anterior añadió los módulos como **pasos dentro de
la pestaña "Procesos" (Process Center)** — que es una pestaña del notebook **oculta** (el strip de tabs
está deshabilitado en `main_window.py`: `self._style.layout("MapRoot.TNotebook.Tab", [])`). Resultado:
los módulos eran ejecutables, pero el **menú lateral no cambió**, así que la GUI se veía idéntica.
Conclusión: agregar pasos al Process Center NO es un cambio visible. Hay que tocar `NAV`.

## Clasificación de módulos (antes de este cambio)

| módulo | clasificación previa |
|---|---|
| apa_blood_urine_signature_mutation_discovery_pipeline | `PROCESS_CENTER_ONLY` (oculto en pestaña) |
| apa_blood_signature_to_neoantigen_bridge | `PROCESS_CENTER_ONLY` |
| apa_neoantigen_sequence_and_prediction_preparer | `PROCESS_CENTER_ONLY` |
| apa_master_mutation_to_peptide_permutator | `PROCESS_CENTER_ONLY` |
| apa_noninvasive_mutation_inference_engine | `PROCESS_CENTER_ONLY` |
| apa_natural_product_analog_discovery_engine | `PROCESS_CENTER_ONLY` |
| apa_conn_cure_gui_orchestrator | `CLI_ONLY` |
| (no había pantalla de camino) | `NEEDS_VISIBLE_BUTTON` + `NEEDS_WIZARD` |

## Después de este cambio

| elemento | clasificación |
|---|---|
| Sidebar `🧬 Ruta CONN-CURE` | `VISIBLE_IN_GUI` (nuevo ítem, 2º del menú) |
| Sidebar `🪄 Asistente / Wizard` | `VISIBLE_IN_GUI` (nuevo ítem, 3º del menú) |
| Panel `conn_cure_path_panel.ConnCurePathPanel` | `FULL_GUI_READY` (12 nodos ejecutables + estado + ayuda + wizard) |
| pipeline / master / bridge / preparer / orchestrator | `VISIBLE_IN_GUI` (botón Ejecutar en la Ruta) |
| Process Center (grupo Ruta Translacional) | `VISIBLE_IN_GUI` (sigue disponible como modo avanzado) |

## Respuestas a las 10 preguntas

1. **Módulos solo CLI:** ninguno del flujo principal; la CLI queda como modo avanzado.
2. **Visibles en GUI:** los 5 del camino + el orquestador, vía la nueva pantalla Ruta CONN-CURE.
3. **En Process Center:** todos (grupo "Ruta Translacional CONN-CURE") — modo avanzado.
4. **Sin menú:** ninguno del flujo principal.
5. **Botones reales:** Ejecutar/Ayuda por nodo + Inicializar, Cargar cohorte, Dry-run, Ver NEEDS_*,
   Abrir ejecutivo, Abrir reportes, Exportar resumen, Asistente, Idioma.
6. **Qué botón ejecuta cada módulo:** ver `conn_cure_path_panel.STEP_NODES` (cada nodo → un módulo).
7. **Reportes abribles:** ejecutivo del master, carpeta de reportes, status JSON, resumen colaborador.
8. **Qué seguía oculto:** todo el camino, porque vivía en la pestaña Procesos (oculta). Ahora no.
9. **Por qué la captura no mostraba los módulos:** el sidebar `NAV` no incluía ninguna entrada nueva.
10. **Cambios visuales:** 2 entradas nuevas en el menú lateral + una pantalla nueva "Ruta CONN-CURE"
    con flujo ejecutable, panel de estado NEEDS_* y asistente.

## Veredicto

El cambio es **visible** (menú lateral + pantalla nueva) y **funcional** (botones que corren módulos
reales en subproceso, sin comandos). Lo que falta para uso pleno es DATO/WET-LAB (FASTA, cohorte FFPE,
NetMHCpan, proteoma, MS, T-cell), no integración GUI. Ninguna salida equivale a terapia humana.
