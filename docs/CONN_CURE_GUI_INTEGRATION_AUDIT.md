# CONN-CURE GUI full-path audit

> Auditoria de integracion GUI. NO terapia/vector/dosis/uso humano/cura.

| module_name | python_file | has_cli | has_tests | generates_reports | connected_to_process_center | visible_in_gui | button_or_step_name | can_run_from_gui | output_location | status |
|---|---|---|---|---|---|---|---|---|---|---|
| apa_noninvasive_mutation_inference_engine | branches/molecular_concept_constructor/apa_noninvasive_mutation_inference_engine.py | True | True | True | True | True | APA non-invasive mutation (blood/urine) | True | research_workflows/reports/ or docs/ | GUI_CONNECTED |
| apa_blood_urine_signature_mutation_discovery_pipeline | branches/molecular_concept_constructor/apa_blood_urine_signature_mutation_discovery_pipeline.py | True | True | True | True | True | APA blood/urine signature -> mutation (pipeline) | True | research_workflows/reports/ or docs/ | GUI_CONNECTED |
| apa_blood_signature_to_neoantigen_bridge | branches/molecular_concept_constructor/apa_blood_signature_to_neoantigen_bridge.py | True | True | True | True | True | APA blood signature -> neoantigen bridge | True | research_workflows/reports/ or docs/ | GUI_CONNECTED |
| apa_neoantigen_sequence_and_prediction_preparer | branches/molecular_concept_constructor/apa_neoantigen_sequence_and_prediction_preparer.py | True | True | True | True | True | APA neoantigen sequence & prediction preparer | True | research_workflows/reports/ or docs/ | GUI_CONNECTED |
| apa_master_mutation_to_peptide_permutator | branches/molecular_concept_constructor/apa_master_mutation_to_peptide_permutator.py | True | True | True | True | True | APA master mutation->peptide permutator | True | research_workflows/reports/ or docs/ | FULL_PATH_CONNECTED |
| apa_natural_product_analog_discovery_engine | branches/molecular_concept_constructor/apa_natural_product_analog_discovery_engine.py | True | True | True | True | True | APA natural-product analogs (preclinical, no use) | True | research_workflows/reports/ or docs/ | GUI_CONNECTED |
| apa_conn_cure_gui_orchestrator | branches/molecular_concept_constructor/apa_conn_cure_gui_orchestrator.py | True | True | True | True | True | Molecular concept constructor | True | research_workflows/reports/ or docs/ | GUI_CONNECTED |
| neoantigen_catalog.engine | branches/neoantigen_catalog/engine.py | True | True | True | True | True | Neoantigen catalog | True | research_workflows/reports/ or docs/ | GUI_CONNECTED |

**Conectados al Process Center / GUI:** ['apa_noninvasive_mutation_inference_engine', 'apa_blood_urine_signature_mutation_discovery_pipeline', 'apa_blood_signature_to_neoantigen_bridge', 'apa_neoantigen_sequence_and_prediction_preparer', 'apa_master_mutation_to_peptide_permutator', 'apa_natural_product_analog_discovery_engine', 'apa_conn_cure_gui_orchestrator', 'neoantigen_catalog.engine']

**Solo CLI (pendientes de GUI):** ninguno

## Camino completo desde la GUI
Grupo **'Ruta Translacional CONN-CURE' / 'CONN-CURE Translational Path'** en el Process Center: cada paso tiene boton Ejecutar + Ayuda (ES/EN). El usuario puede correr el flujo principal SIN escribir comandos. El modo CLI (`python -m ...`) queda como modo avanzado.

## NEEDS_* que quedan
Tipicamente: NEEDS_COHORT, NEEDS_HLA_TYPING, NEEDS_FASTA/NEEDS_SEQUENCE, NEEDS_NETMHCPAN, NEEDS_BLAST/NEEDS_HUMAN_PROTEOME_DB, NEEDS_FFPE_LABELS, NEEDS_MS_IMMUNOPEPTIDOMICS, NEEDS_T_CELL_ASSAY. Son datos/herramientas externas, no software.

## Que sigue siendo manual
Colocar FASTA UniProt, instalar NetMHCpan/MHCflurry, tener proteoma humano para BLAST, aportar cohorte real con labels FFPE y correr MS/T-cell en laboratorio. El formulario visual de 'CONN-CURE Settings' edita config/conn_cure_gui_settings.json (backend listo).

## Veredicto honesto
El flujo principal es ejecutable desde la GUI sin comandos (pasos con boton + ayuda bilingue + estado NEEDS_* + apertura de reportes). Un investigador puede correr dry-run, exploratorio y country-ready sin tocar codigo. Lo que falta para uso pleno es DATO/WET-LAB, no integracion GUI. Ninguna salida equivale a terapia humana.
