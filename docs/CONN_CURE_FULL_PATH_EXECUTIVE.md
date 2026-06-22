# CONN-CURE FULL PATH — executive (GUI dry-run)

> Genera HIPOTESIS de investigacion. No produce uso clinico ni humano; sin farmaco, vector, dosis ni recomendacion medica.

Generado: 2026-06-21T22:36:48

**Resultado e2e:** REAL_GUI_PATH_EXECUTED (7/7 acciones OK)

## Acciones GUI ejecutadas (subprocess, sin escribir comandos)
- [OK] Initialize templates — `python -m branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator --init-templates` (exit 0)
- [OK] Run blood/urine/saliva signature — `python -m branches.molecular_concept_constructor.apa_blood_urine_signature_mutation_discovery_pipeline` (exit 0)
- [OK] Run master permutator (form+mutation) — `python -m branches.molecular_concept_constructor.apa_master_mutation_to_peptide_permutator` (exit 0)
- [OK] Bridge mutation -> neoantigen — `python -m branches.molecular_concept_constructor.apa_blood_signature_to_neoantigen_bridge` (exit 0)
- [OK] Prepare sequences/NetMHCpan/BLAST — `python -m branches.molecular_concept_constructor.apa_neoantigen_sequence_and_prediction_preparer` (exit 0)
- [OK] View NEEDS_* status — `python -m branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator --status` (exit 0)
- [OK] GUI audit — `python -m branches.molecular_concept_constructor.apa_conn_cure_gui_orchestrator --audit` (exit 0)

## Estado del camino
- mutation: EXACT_MUTATION_CONFIRMED_BY_TISSUE
- HLA: PARTIAL
- sequence: MISSING_FASTA
- peptide: GENERATED_SOME
- NetMHCpan: NEEDS_NETMHCPAN
- BLAST: NEEDS_BLAST
- MS: PRESENT
- T-cell: PRESENT
- NEEDS: NEEDS_COHORT, NEEDS_HLA_TYPING, NEEDS_FASTA, NEEDS_SEQUENCE, NEEDS_NETMHCPAN, NEEDS_BLAST, NEEDS_HUMAN_PROTEOME_DB
- tier: PEPTIDE_PREDICTION_READY > NOT_THERAPY_READY

## Honesto
Sin lab=hipotesis; sangre molecular=research-only; FFPE=confirmacion genetica; MS/T-cell=candidato experimental; nunca terapia humana.
Lo que falta para uso pleno es DATO/WET-LAB (FASTA, cohorte FFPE, NetMHCpan, proteoma, MS, T-cell), no integracion GUI. Ninguna salida = terapia humana.
