# APA master mutation -> peptide permutator — executive

> CONN-CURE NO promete una cura. Cierra el ciclo computacional: detectar/inferir mutacion -> clasificar forma -> peptido candidato -> priorizar por HLA -> abrir gates de validacion. Sin terapia/vector/dosis/vacuna/uso humano/destruccion de tejido. Prediccion != presentacion; presentacion != terapia.

mode=exploratory · patients=8 · permutation_mode=EXPLORATORY_ONLY · small_n=True

- **Forma de enfermedad:** {"UNKNOWN_FORM": ["A"], "POSSIBLE_MICRONODULAR_APCC_PATTERN": ["B"], "NEEDS_LONGITUDINAL_FOLLOWUP": ["C", "D", "G", "H"], "LIKELY_BILATERAL_HYPERPLASIA": ["E"], "POSSIBLE_RECURRENT_PA": ["F"]}
- **Tier de mutacion:** {"NO_MUTATION_EVIDENCE": ["A", "E", "F"], "PROBABILISTIC_MUTATION_ONLY": ["B"], "EXACT_MUTATION_DETECTED_RESEARCH_ONLY": ["C"], "EXACT_MUTATION_CONFIRMED_BY_TISSUE": ["D", "G", "H"]}
- **Solo probabilidad:** ['B'] · **Exacta en sangre (research-only):** ['C'] · **Confirmada por tejido:** ['D', 'G', 'H']
- **HLA:** depende del paciente (NEEDS_HLA_TYPING si falta) · **Peptidos:** reales solo con FASTA (si no, NEEDS_SEQUENCE; salvo peptidos ya conocidos del proyecto) · **Binding:** NEEDS_NETMHCPAN · **BLAST:** NEEDS_BLAST · **MS:** PRESENTATION_UNPROVEN sin MS · **T-cell:** T_CELL_UNTESTED sin ensayo.

**Que NO se puede concluir:** nada aqui es terapia/cura/listo-para-paciente. La recurrencia NO se interpreta como 'el mismo adenoma volvio'. La hiperplasia bilateral NO se trata como APA unico. Sin laboratorio el techo es HIPOTESIS; con sangre molecular es RESEARCH-ONLY; con FFPE es confirmacion genetica; con MS/T-cell es CANDIDATO EXPERIMENTAL.

**Veredicto:** la salida maxima sin laboratorio es hipotesis; ninguna salida equivale a terapia humana.
