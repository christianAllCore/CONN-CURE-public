OBJETIVO: Candidate Factory v2 para CONN-CURE / PA_GUI.

No quiero reportes como producto final. Quiero CSVs de candidatos, rechazo de triviales, ranking y tests.

Primero ejecuta:
git status
git diff --stat
python -m branches.molecular_concept_constructor.apa_discovery_candidate_factory

Lee:
branches/molecular_concept_constructor/apa_discovery_candidate_factory.py
branches/molecular_concept_constructor/known_facts_registry.yaml
gui/candidate_factory_discovery_panel.py
tests relacionados con candidate factory

TAREA PRINCIPAL:
Mejorar la fábrica de candidatos para que genere candidatos no triviales en 4 ramas:
1. blood / urine / saliva signatures
2. surface AND/NOT gates
3. molecule analog / de-novo screening
4. neoantigen / peptide candidates

REGLAS:
- HTR4 solo = rejected.
- CYP11B2 solo = rejected.
- CXCR4 solo = rejected.
- ARR solo = rejected.
- 18oxoF solo = rejected.
- seed drugs directos = rejected como candidatos nuevos.
- péptidos ya presentes en el proyecto = rejected.
- No contar NEEDS_* como candidato.
- No contar markdown como candidato.
- No proponer dosis, consumo humano, tratamiento, cura ni recomendación clínica.
- No hacer commit.
- No hacer push.

OUTPUTS OBLIGATORIOS:
research_workflows/reports/apa_discovery_factory/discovery_candidates_master.csv
research_workflows/reports/apa_discovery_factory/novel_blood_signature_candidates.csv
research_workflows/reports/apa_discovery_factory/surface_and_gate_candidates.csv
research_workflows/reports/apa_discovery_factory/molecule_analog_candidates.csv
research_workflows/reports/apa_discovery_factory/neoantigen_candidate_factory.csv
research_workflows/reports/apa_discovery_factory/candidate_validation_experiments.csv
research_workflows/reports/apa_discovery_factory/rejected_known_or_trivial_candidates.csv
research_workflows/reports/apa_discovery_factory/discovery_run_manifest.json

Cada rama debe generar al menos 5 candidatos o fallar con NO_DISCOVERY_CANDIDATES_GENERATED explicando qué input mínimo falta.

MEJORAS TÉCNICAS:
- novelty_score más estricto.
- deduplicación contra candidatos ya existentes.
- penalización por smoke sintético.
- ranking maestro recalibrado.
- rejected_known_or_trivial_candidates.csv debe contener HTR4, CYP11B2, CXCR4, ARR y péptidos conocidos si aparecen.
- GUI Candidate Factory debe mostrar total candidates, novel candidates, rejected known/trivial, top 10, next experiment y synthetic smoke warning.

TESTS:
Crear o actualizar tests para:
- triviales rechazados;
- blood genera combinaciones;
- surface genera AND/NOT gates;
- molecules tienen SMILES;
- de-novo marcado IN_SILICO_ONLY;
- no dosis/no human-use;
- master CSV generado;
- manifest con conteos;
- GUI contiene Candidate Factory;
- cero candidatos lanza NO_DISCOVERY_CANDIDATES_GENERATED.

EVIDENCIA:
Crear RUN_EVIDENCE.md con:
- comandos ejecutados;
- conteos antes/después;
- top 10 candidatos;
- rechazados por trivial;
- archivos generados;
- qué es sintético;
- qué depende de datos reales;
- tests ejecutados;
- riesgos.

No termines con explicación. Termina con CSVs generados, tests ejecutados y RUN_EVIDENCE.md.