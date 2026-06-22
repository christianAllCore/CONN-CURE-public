# CONN-CURE — Anti-false-progress audit

> Evidencia introspectada del cableado GUI real (no claims). NO terapia/cura/uso humano.

## Clasificacion: **REAL_GUI_PROGRAM**

Justificacion: 13/13 elementos REAL_GUI_READY; sidebar 'Ruta CONN-CURE'=True; wizard=True. El e2e CONN_CURE_FULL_PATH_GUI_DRY_RUN ejecuta los comandos LITERALES de los botones (subprocess) y emite artefactos reales (see research_workflows/reports/apa_master_permutator/full_path_gui_actions_log.csv).

| module | exists_as_code | has_cli | has_gui_button | visible_in_sidebar | runs_from_gui | generates_real_output | requires_manual_command | status | evidence_file | gap |
|---|---|---|---|---|---|---|---|---|---|---|
| blood signature pipeline | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | tests/test_apa_blood_signature_pipeline.py |  |
| disease form classifier | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | tests/test_apa_master_permutator.py (classify_disease_form) |  |
| master permutator | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | tests/test_apa_master_permutator.py |  |
| blood -> neoantigen bridge | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | tests/test_apa_blood_to_neoantigen_bridge.py |  |
| sequence/HLA preparer | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | tests/test_apa_neoantigen_sequence_preparer.py |  |
| NetMHCpan job preparer | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | prepare_netmhcpan_jobs (same module) |  |
| BLAST job preparer | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | prepare_blast_jobs (same module) |  |
| recurrence/hyperplasia logic | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | classify_recurrence (master) |  |
| country-ready pathway | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | country_ready (master) |  |
| report opener | yes | n/a | yes | yes | yes | yes | no | REAL_GUI_READY | gui/conn_cure_path_panel.py open_reports_folder/open_executive |  |
| NEEDS_* status viewer | yes | yes | yes | yes | yes | yes | no | REAL_GUI_READY | conn_cure_path_panel _render_status + orchestrator --status |  |
| bilingual help | yes | n/a | yes | yes | yes | n/a | no | REAL_GUI_READY | gui/i18n.py ccp_* + per-node help |  |
| GUI wizard | yes | no | yes | yes | yes | yes | no | REAL_GUI_READY | conn_cure_path_panel.open_wizard |  |

## Que se puede hacer desde GUI sin comandos
Abrir 'Ruta CONN-CURE', inicializar plantillas, cargar cohorte, correr dry-run completo, firma, permutador, bridge, preparador, ver NEEDS_*, abrir reportes/ejecutivo, asistente. Todo por boton.

## Que todavia requiere accion externa (NO es GUI, es DATO/WET-LAB)
Colocar FASTA UniProt, instalar NetMHCpan/MHCflurry, proteoma humano para BLAST, aportar cohorte real con labels FFPE, correr MS/T-cell. El techo de salida sin eso es HIPOTESIS/NEEDS_*.

## Veredicto honesto
El flujo COMPUTACIONAL principal se ejecuta desde la GUI por botones, sin escribir comandos (probado por el e2e). La 'ciencia real' (descubrimiento validado) NO es posible sin los datos/herramientas externas — eso es una limitacion de DATOS, no de la GUI. Ninguna salida = terapia.
