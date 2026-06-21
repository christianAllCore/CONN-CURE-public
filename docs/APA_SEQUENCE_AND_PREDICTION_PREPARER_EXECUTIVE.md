# APA neoantigen sequence & prediction preparer — executive

> Desbloquea NEEDS_* del bridge de forma reproducible: secuencias reales, validacion de mutaciones, ventanas peptidicas e inputs NetMHCpan/BLAST. NO valida neoantigenos. Prediccion != presentacion; presentacion != terapia. Sin terapia/vector/dosis/uso humano/cura.

Generado: 2026-06-21T18:11:25

- **Secuencias que faltan (MISSING_FASTA):** ['KCNJ5', 'CACNA1D', 'ATP1A1', 'ATP2B3', 'CTNNB1', 'CACNA1H']
- **Mutaciones validadas contra FASTA (MUTATION_POSITION_VALIDATED):** 0 (ninguna sin FASTA)
- **Peptidos generados (8-11mer + known-project):** 4
- **NetMHCpan:** estado=PREPARED_NEEDS_NETMHCPAN (binding queda NEEDS_NETMHCPAN; nunca inventado)
- **BLAST:** db=NEEDS_HUMAN_PROTEOME_DB, estado=NEEDS_BLAST (nunca inventado)

**Que NO se puede concluir:** nada aqui demuestra presentacion ni reconocimiento; sin FASTA real la mayoria de mutaciones quedan NEEDS_SEQUENCE; sin NetMHCpan no hay binding; sin DB de proteoma humano no hay BLAST. Coloca los FASTA (ver sequences/README.md) y vuelve a correr.

**Veredicto:** este modulo solo desbloquea la generacion reproducible de peptidos reales y prepara jobs HLA/BLAST. Prediccion != presentacion; presentacion != terapia.
