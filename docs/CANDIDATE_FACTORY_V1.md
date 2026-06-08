# Candidate Factory v1 — ampliar candidatos sin bajar seguridad

> Estado: propuesta técnica implementable.  
> Alcance: generación y priorización **in silico** de hipótesis.  
> Restricción: no declarar cura, no declarar candidato lab-ready, no generar instrucciones experimentales accionables, no relajar gates de seguridad.

## 1. Diagnóstico del estado actual

El proyecto ya hace algo correcto: evita falsos positivos y separa `GREEN` computacional de validación biológica. El problema actual no es que los gates sean demasiado duros; el problema es que el universo de entrada todavía es estrecho.

Actualmente la rama teranóstica parte principalmente de una lista semilla de blancos de literatura y luego la enriquece con GTEx, UniProt y GSE64957. Esto explica por qué ejecutar repetidamente los mismos pasos converge a la misma conclusión: los agentes están reordenando el mismo espacio de candidatos.

La salida `0 candidatos lab-ready` no debe interpretarse como fracaso. Debe interpretarse como un resultado conservador: los candidatos actuales no cumplen simultáneamente ventana APA vs ZG/ZF, seguridad whole-body, accesibilidad de superficie, ligando fuerte y factibilidad de modalidad.

## 2. Objetivo de Candidate Factory v1

Crear una fábrica de candidatos que aumente el espacio de búsqueda de forma controlada:

```text
nuevos datasets / nuevas ramas / nuevas hipótesis
→ normalización a esquema común
→ enriquecimiento con evidencia
→ gates de seguridad
→ red-team
→ cartera RED / AMBER / GREEN-COMPUTATIONAL
```

El objetivo no es forzar un candidato seguro, sino generar más hipótesis falsables y dejar claro qué evidencia falta para cada una.

## 3. Principio central

No se debe resolver el problema bajando umbrales. Se debe resolver ampliando la fuente de candidatos.

Correcto:

```text
más datasets APA/ZG/ZF
más blancos de superficie
más ligandos conocidos
más evidencia de proteína/localización
más comparación con tejidos críticos
más estados por modalidad
```

Incorrecto:

```text
marcar GREEN porque el score es alto
permitir lab-ready sin MS/proteína/tejido
mutar/permutar péptidos hasta que pasen filtros
usar LLM como fuente primaria de biología
ocultar bloqueos para que parezca que hay cura
```

## 4. Módulos propuestos

### 4.1 Dataset Registry

Crear un registro auditable de fuentes:

```text
source_id
source_type
modality
organism
disease_context
normal_comparator
license
local_path
last_checked
hash
status
notes
```

Tipos iniciales:

```text
apa_expression
normal_adrenal_expression
surfaceome
subcellular_location
protein_in_situ
ligand_binding
immunopeptidomics_atlas
literature_seed
```

Esto evita confundir “conector disponible” con “dato realmente integrado”.

### 4.2 Universal Target Candidate Factory

Genera blancos no dependientes de HLA ni de mutación individual.

Entrada:

```text
APA expression datasets
ZG/ZF normal comparator
surfaceome/subcellular data
whole-body expression
protein evidence
```

Salida:

```text
candidate_id
gene
protein_name
source_dataset
apa_expression
zg_expression
zf_expression
apa_vs_zgzf_log2
surface_accessible
protein_evidence
healthy_tissue_max
main_blocker
candidate_status
```

Regla:

```text
si no hay contraste APA vs max(ZG,ZF), no hay candidato terapéutico primario.
```

### 4.3 Surface Target / Theranostic Candidate Factory

Solo promueve blancos con posibilidad real de imagen/delivery.

Criterios:

```text
APA alto
ZG/ZF bajo o contraste positivo fuerte
superficie o accesibilidad extracelular
bajo en órganos críticos
ligando conocido o binder conceptualmente diseñable
no agonista peligroso
no CYP11B1/cortisol cross-risk
```

Estados por modalidad:

```text
imaging_status
delivery_status
silencing_status
ablation_status
```

### 4.4 Peptide-HLA Candidate Factory

Genera más candidatos por ventanas alrededor de mutaciones APA, pero mantiene la política:

```text
predicción HLA = AMBER
MS directa APA = requisito para GREEN de presentación natural
self/wild-type/adrenal risk = RED
```

No debe crear secuencias terapéuticas accionables ni optimizar “hasta que pasen”. La salida es una cartera para revisión experta, no instrucciones de fabricación.

### 4.5 Synthetic Binder Candidate Factory

Solo se activa si existe un blanco de superficie razonable.

Regla de bloqueo:

```text
si el blanco biológico no diferencia APA de adrenal normal, no se optimiza binder.
```

Salida permitida:

```text
binder_hypothesis_id
target_gene
binding_site_status
required_structure
negative_design_targets
main_blocker
expert_review_readiness
```

No debe producir protocolos, dosis, síntesis, ni instrucciones experimentales detalladas.

## 5. Estados permitidos

```text
RED
AMBER-HYPOTHESIS
GREEN-COMPUTATIONAL
EXPERT-REVIEW-READY
LAB-TEST-CANDIDATE
```

`LAB-READY` no debe asignarse automáticamente.

## 6. Cambios concretos sugeridos en el código

### 6.1 No truncar evidencia como única memoria

Problema a corregir:

```text
ctx recortado a 3000 caracteres o resúmenes parciales
```

Diseño propuesto:

```text
ctx_summary_short
ctx_summary_long
ctx_structured_tables
ctx_evidence_refs
ctx_full_archive_path
```

Los agentes deben leer tablas estructuradas y referencias, no solo texto comprimido.

### 6.2 Separar generación de destrucción

Arquitectura recomendada:

```text
CandidateFactory → EvidenceEnricher → SafetyGate → RedTeam → PortfolioReporter
```

El mismo módulo que genera un candidato no debe ser el que lo aprueba.

### 6.3 Normalizar todas las ramas a un esquema común

```text
candidate_id
modality
gene_or_peptide
source_dataset
evidence_level
surface_status
apa_vs_zgzf
healthy_tissue_risk
ligand_status
main_blocker
next_evidence_needed
final_status
```

Esto permitirá unir peptide-HLA, surfaceome, imaging, delivery y silencing sin mezclar significados.

## 7. Criterio de éxito de Candidate Factory v1

No es “encontrar la cura”.

Criterio correcto:

```text
generar 20–100 hipótesis nuevas
excluir la mayoría con razones claras
entregar 3–10 hipótesis AMBER/GREEN-COMPUTATIONAL para revisión experta
mostrar qué dato tumbaría o rescataría cada hipótesis
```

## 8. Próxima implementación mínima

1. Crear `branches/candidate_factory/`.
2. Crear `dataset_registry.json`.
3. Crear `candidate_schema.py` común.
4. Crear importador universal de candidatos desde CSV.
5. Crear normalizador hacia cartera común.
6. Conectar el resultado al Dynamic Map.
7. Mostrar en GUI: “0 lab-ready” como resultado útil, no como pantalla muerta.

## 9. Decisión científica

Si después de ampliar datasets y surfaceome sigue sin aparecer blanco diferencial, el proyecto no fracasa: demuestra que el camino terapéutico directo es débil y que la ruta responsable es diagnóstico/localización/validación experimental.

Si aparece un blanco diferencial de superficie, recién ahí se justifica abrir una rama de binder sintético o teranóstica más profunda.
