"""STOP/GO validation ladders for CONN-CURE routes.

Presentation-only decision guidance. These ladders explain which external
evidence can move a route forward, which result stops it, and what adjustment is
allowed after a failure. They do not change scores, gates, ranking, or engines.
"""
from __future__ import annotations

from typing import Any


STEP_KEYS = {"gate", "go", "stop", "next", "adjustment"}


VALIDATION_LADDERS_ES: dict[str, dict[str, Any]] = {
    "diagnostic_stratification": {
        "title": "Estratificacion accesible (huella esteroidea) - escalera STOP/GO",
        "summary": "Validar un triage de subtipo accesible (sin AVS/PET) antes de cualquier uso.",
        "steps": [
            {"gate": "1. Asociacion publicada",
             "go": "GO si la huella esteroidea (18-oxocortisol) separa KCNJ5 de CACNA1D/ATP en literatura.",
             "stop": "STOP si la asociacion no esta replicada o es anecdotica.",
             "next": "Conseguir panel LC-MS/MS local.",
             "adjustment": "Marcar como hipotesis; no usar para clinica."},
            {"gate": "2. Cohorte local genotipada",
             "go": "GO si hay APA locales con genotipo conocido + panel de esteroides para calibrar.",
             "stop": "STOP si no hay forma de calibrar el corte localmente.",
             "next": "Calibrar el punto de corte de 18-oxocortisol.",
             "adjustment": "Registrar el solapamiento entre subtipos y la incertidumbre."},
            {"gate": "3. Triage, no diagnostico",
             "go": "GO si se reporta como triage accesible con su incertidumbre.",
             "stop": "STOP si se presenta como diagnostico o reemplazo de AVS/genotipado.",
             "next": "Revision por experto + validacion clinica local.",
             "adjustment": "Bajar la afirmacion a 'sugiere subtipo'; nunca lab-ready."},
        ],
    },
    "neoantigen_catalog": {
        "title": "Catalogo de neoantigenos - escalera STOP/GO",
        "summary": "De mutacion recurrente a neoantigeno candidato, sin inventar y sin pasar de AMBER.",
        "steps": [
            {"gate": "1. Mutacion recurrente real",
             "go": "GO si la mutacion esta documentada (ClinVar/COSMIC) como driver de APA.",
             "stop": "STOP si es una variante no verificada o de prevalencia desconocida.",
             "next": "Bajar la secuencia UniProt real.",
             "adjustment": "Marcar la mutacion como por-verificar; no catalogarla como driver."},
            {"gate": "2. Ventana desde secuencia REAL",
             "go": "GO si las ventanas se generan de UniProt y el wild-type coincide.",
             "stop": "STOP si no hay secuencia o el wild-type no coincide (isoforma).",
             "next": "Prediccion de union HLA (NetMHCpan/MHCflurry).",
             "adjustment": "Nunca inventar la secuencia; reportar el mismatch."},
            {"gate": "3. Presentacion natural (MS)",
             "go": "GO a OBSERVED solo si MS detecta el peptido en HLA de APA.",
             "stop": "STOP en AMBER mientras solo haya prediccion; sin ensayos de celulas T.",
             "next": "MS dirigida + control de reactividad cruzada con lo propio.",
             "adjustment": "Mantener AMBER; bloquear gasto en T-cell hasta MS."},
        ],
    },
    "molecular_concept_constructor": {
        "title": "Constructor conceptual molecular - escalera STOP/GO",
        "summary": "Construir arquetipos revisables sin emitir estructuras ni recetas.",
        "steps": [
            {"gate": "1. Guardrail de salida",
             "go": "GO si el reporte solo contiene clases abstractas, barreras y preguntas de falsacion.",
             "stop": "STOP si aparece estructura, SMILES, secuencia, dosis o sintesis.",
             "next": "Revisar el top 3 AMBER.",
             "adjustment": "Borrar salida accionable y bajar a arquetipo abstracto."},
            {"gate": "2. Barrera HTR4 periferica",
             "go": "GO si cada arquetipo declara riesgo corazon/SNC/rinon y el dato externo que lo resolveria.",
             "stop": "STOP si la union a HTR4 se trata como selectividad APA suficiente.",
             "next": "Pedir evidencia HTR4/proteina APA vs adrenal normal y tejidos criticos.",
             "adjustment": "Volver al falsificador o bajar prioridad."},
            {"gate": "3. Doble llave B2-vs-B1",
             "go": "GO solo como RED documentado hasta demostrar separacion B2-vs-B1.",
             "stop": "STOP si se propone grupo escindible o activacion concreta.",
             "next": "Revision experta de paralogos; si no separa, la estrategia muere.",
             "adjustment": "Mantener la estrategia como bloqueada, no como candidata."},
        ],
    },
    "drug_repurposing_selectivity": {
        "title": "Reposicionamiento + selectividad de genericos - escalera STOP/GO",
        "summary": "Priorizar genericos accesibles sin GREEN: la seguridad por organo manda y el cortisol no se toca.",
        "steps": [
            {"gate": "1. Gate de seguridad por organo",
             "go": "GO si no hay RED en hERG, cortisol/CYP11B1, SNC ni adrenal normal.",
             "stop": "STOP/RED si hay liability fuerte de hERG o riesgo de suprimir cortisol.",
             "next": "Revisar contra-blancos con datos reales (ChEMBL/literatura).",
             "adjustment": "Bajar a RED o DATA_GAP segun el dato faltante."},
            {"gate": "2. Selectividad por el driver",
             "go": "GO si el mecanismo ataca la lesion (KCNJ5 mutante, Cav1.3) y no el HTR4 compartido.",
             "stop": "STOP si depende solo de unir HTR4 (mismo receptor en corazon).",
             "next": "Conseguir evidencia mutante-vs-wild-type o de subtipo.",
             "adjustment": "HTR4 solo nunca es GREEN; tope AMBER_LOW."},
            {"gate": "3. Evidencia real + accesibilidad",
             "go": "GO a AMBER_REVIEW si hay literatura real y es generico accesible en LATAM.",
             "stop": "STOP si el cortisol no esta resuelto o la sinergia esta inventada.",
             "next": "Llevar a revision experta / literatura (Europe PMC).",
             "adjustment": "Mantener DATA_GAP hasta tener el dato; nunca lab-ready."},
        ],
    },
    "candidate_factory": {
        "title": "Fabrica de candidatos - escalera STOP/GO",
        "summary": (
            "Primero normaliza toda evidencia local; despues decide que ruta merece "
            "la siguiente pregunta externa barata."
        ),
        "steps": [
            {
                "gate": "1. Cartera integrada",
                "go": "GO si seed, teranostica, HPA/GTEx/UniProt y CSVs externos quedan en una tabla comparable.",
                "stop": "STOP si una fuente falta o contradice el estado previo sin explicacion.",
                "next": "Regenerar reporte y dynamic_status.",
                "adjustment": "Marcar la fuente como DATA_GAP; no fabricar GREEN por ausencia de datos.",
            },
            {
                "gate": "2. Duplicados y rutas",
                "go": "GO si cada candidato conserva route_id, evidencia faltante y razon de descarte.",
                "stop": "STOP si el mismo blanco aparece con estados incompatibles.",
                "next": "Enviar al falsificador o a pre-lab triage.",
                "adjustment": "Unificar por gen/blanco y guardar el motivo de conflicto.",
            },
            {
                "gate": "3. Paquete experto",
                "go": "GO si la salida dice que evidencia externa falta y quien debe revisarla.",
                "stop": "STOP si solo hay score sin pregunta falsable.",
                "next": "Abrir paquete presentable.",
                "adjustment": "Convertir el candidato en pregunta: MS, IHC, dataset o revision experta.",
            },
        ],
    },
    "universal_targets": {
        "title": "Blancos comunes - escalera STOP/GO",
        "summary": "Busca senales APA compartidas antes de depender de una mutacion aislada.",
        "steps": [
            {
                "gate": "1. Senal comun APA",
                "go": "GO si el blanco sube en APA en mas de un conjunto o fuente independiente.",
                "stop": "STOP si solo aparece por un dataset pequeno o por ruido de una muestra.",
                "next": "Cruzar contra adrenal normal.",
                "adjustment": "Subir exigencia de replicacion y bajar prioridad de blancos de dataset unico.",
            },
            {
                "gate": "2. Ventana vs adrenal normal",
                "go": "GO si APA se separa de ZG/ZF/adrenal adyacente.",
                "stop": "STOP si adrenal normal es igual o mayor.",
                "next": "Revisar superficie/proteina o modalidad diagnostica.",
                "adjustment": "Pedir dato de zona adrenal o pasar a otra ruta.",
            },
            {
                "gate": "3. Accesibilidad",
                "go": "GO si hay evidencia de superficie, secrecion util o lectura medible.",
                "stop": "STOP si el blanco es intracelular sin co-blanco de entrega.",
                "next": "Enviar a teranostica o imaging.",
                "adjustment": "Cambiar de blanco, no relajar la compuerta.",
            },
        ],
    },
    "apa_normal_safety_gate": {
        "title": "Safety APA vs adrenal - escalera STOP/GO",
        "summary": "Toda ruta pasa por contraste contra adrenal normal antes de gasto externo caro.",
        "steps": [
            {
                "gate": "1. Comparacion pareada",
                "go": "GO si APA supera claramente adrenal adyacente o ZG/ZF.",
                "stop": "STOP si la senal tambien es alta en adrenal normal.",
                "next": "Revisar off-target de organos vitales.",
                "adjustment": "Exigir tejido pareado o dato in-situ; no aceptar bulk ambiguo como final.",
            },
            {
                "gate": "2. Tejido sano critico",
                "go": "GO si GTEx/HPA no muestra alta expresion en organos criticos.",
                "stop": "STOP si corazon, SNC, higado u otro organo critico queda alto.",
                "next": "Revisar modalidad permitida.",
                "adjustment": "Bajar la ruta a diagnostica o descartar el blanco.",
            },
            {
                "gate": "3. Regla de costo",
                "go": "GO solo al experimento barato que responda la duda principal.",
                "stop": "STOP si el siguiente paso salta directo a gasto caro.",
                "next": "IHC, MS o dataset, segun ruta.",
                "adjustment": "Reordenar a cheapest-first.",
            },
        ],
    },
    "peptide_hla": {
        "title": "Peptido-HLA - escalera STOP/GO",
        "summary": "Binding predicho no basta; primero presentacion natural, luego respuesta celular.",
        "steps": [
            {
                "gate": "1. Presentacion natural",
                "go": "GO si MS detecta el peptido en HLA de APA con HLA tipado.",
                "stop": "STOP si MS no lo detecta en tejido APA adecuado.",
                "next": "Solo despues, evaluar respuesta de celulas T.",
                "adjustment": "Cambiar peptido/HLA o buscar muestra con el HLA correcto.",
            },
            {
                "gate": "2. Reactividad mutado vs wild-type",
                "go": "GO si la respuesta distingue mutado de wild-type.",
                "stop": "STOP si responde igual al wild-type o al proteoma humano cercano.",
                "next": "Subir a revision experta MS/inmunologia.",
                "adjustment": "Priorizar mutaciones con mejor residuo de contacto TCR.",
            },
            {
                "gate": "3. Frecuencia y reproducibilidad",
                "go": "GO si aparece en mas de una muestra APA compatible.",
                "stop": "STOP si es evento unico no reproducible.",
                "next": "Paquete experto con incertidumbres.",
                "adjustment": "Mantener AMBER y ampliar evidencia, no inflar estado.",
            },
        ],
    },
    "apa_immunopeptidome_signature": {
        "title": "Firma APA-HLA - escalera STOP/GO",
        "summary": "La firma necesita evidencia HLA natural, no solo prediccion.",
        "steps": [
            {
                "gate": "1. Dataset HLA-ligandome",
                "go": "GO si hay MS de tejido APA/adrenal con HLA tipado.",
                "stop": "STOP si solo hay atlas no adrenal o datos sinteticos.",
                "next": "Mapear peptidos a genes y mutaciones.",
                "adjustment": "Guardar como DATA_GAP y buscar colaborador MS.",
            },
            {
                "gate": "2. Diferencial APA",
                "go": "GO si el peptido/firma aparece en APA y no en adrenal normal comparable.",
                "stop": "STOP si aparece tambien en normal sin diferencia util.",
                "next": "Cruzar con peptide-HLA.",
                "adjustment": "Separar por subtipo/mutacion antes de descartar toda la ruta.",
            },
            {
                "gate": "3. Revision MS",
                "go": "GO si un experto puede revisar calidad LC-MS y FDR.",
                "stop": "STOP si la evidencia no permite trazabilidad tecnica.",
                "next": "Preparar pregunta focalizada.",
                "adjustment": "Pedir metadata minima antes de interpretar.",
            },
        ],
    },
    "imaging_tracers": {
        "title": "Localizacion molecular - escalera STOP/GO",
        "summary": "La primera meta es ver contraste APA vs fondo adrenal, no accion clinica.",
        "steps": [
            {
                "gate": "1. Blanco visible",
                "go": "GO si el blanco esta en superficie o accesible para imagen.",
                "stop": "STOP si es intracelular sin acceso real.",
                "next": "Evaluar fondo adrenal absoluto.",
                "adjustment": "Cambiar a marcador indirecto o descartar modalidad.",
            },
            {
                "gate": "2. Contraste tumor/fondo",
                "go": "GO si APA supera claramente adrenal normal y organos criticos.",
                "stop": "STOP si toda la adrenal se encenderia.",
                "next": "Buscar ligando no agonista y radioquimica revisable.",
                "adjustment": "Bajar prioridad aunque el fold-change parezca alto.",
            },
            {
                "gate": "3. Ligando revisable",
                "go": "GO si existe ligando/anticuerpo con afinidad y perfil razonable.",
                "stop": "STOP si solo hay agonista riesgoso o afinidad especulativa.",
                "next": "Revision experta de imagen molecular.",
                "adjustment": "Pedir evidencia de union real antes de gastar.",
            },
        ],
    },
    "theranostics": {
        "title": "Ruta teranostica - escalera STOP/GO",
        "summary": "Integra blanco, ventana, ligando y modalidad; cada paso puede matar el candidato.",
        "steps": [
            {
                "gate": "1. Replicacion APA",
                "go": "GO si la direccion se sostiene en datasets independientes.",
                "stop": "STOP si el blanco es discordante entre datasets.",
                "next": "Cruzar superficie/proteina.",
                "adjustment": "Bajar el blanco a reserva; no rescatarlo por score local.",
            },
            {
                "gate": "2. Superficie/proteina",
                "go": "GO si HPA/UniProt/IHC apoyan superficie o accesibilidad.",
                "stop": "STOP si es intracelular o no hay proteina en APA.",
                "next": "Evaluar adrenal normal y organos criticos.",
                "adjustment": "Pedir IHC/proteina in-situ antes de PET/ligando.",
            },
            {
                "gate": "3. Ligando y modalidad",
                "go": "GO si ligando/modalidad son coherentes con densidad, internalizacion y fondo.",
                "stop": "STOP si falta ligando, internalizacion o contraste.",
                "next": "Paquete experto diagnostico-primero.",
                "adjustment": "Cambiar modalidad: imagen antes que entrega si hay dudas.",
            },
        ],
    },
    "targeted_delivery": {
        "title": "Entrega dirigida - escalera STOP/GO",
        "summary": "Entrega es mas exigente que imagen: requiere acceso, union, internalizacion y seguridad.",
        "steps": [
            {
                "gate": "1. Co-blanco accesible",
                "go": "GO si hay blanco de superficie co-expresado en APA.",
                "stop": "STOP si el blanco principal es intracelular sin vehiculo dirigido.",
                "next": "Revisar internalizacion.",
                "adjustment": "Buscar co-blanco AND, no enviar carga a ciegas.",
            },
            {
                "gate": "2. Internalizacion",
                "go": "GO si hay evidencia de entrada celular o ruta endocitica.",
                "stop": "STOP si solo hay union externa.",
                "next": "Revisar tejido sano.",
                "adjustment": "Reclasificar como imagen, no entrega.",
            },
            {
                "gate": "3. Selectividad de tejido",
                "go": "GO si el mismo vehiculo no apunta a organos criticos.",
                "stop": "STOP si higado, adrenal normal u organo vital domina.",
                "next": "Revision experta de delivery.",
                "adjustment": "Cambiar vehiculo o descartar la ruta.",
            },
        ],
    },
    "functional_silencing": {
        "title": "Silenciamiento funcional - escalera STOP/GO",
        "summary": "No avanza si no existe direccionamiento selectivo; el blanco intracelular solo no basta.",
        "steps": [
            {
                "gate": "1. Blanco funcional",
                "go": "GO si bajar el blanco tendria lectura biologica clara en APA.",
                "stop": "STOP si el blanco no controla la senal de interes.",
                "next": "Buscar co-blanco de superficie.",
                "adjustment": "Volver a biologia conocida y no generar payload accionable.",
            },
            {
                "gate": "2. Direccionamiento",
                "go": "GO si hay co-blanco de superficie con ventana APA vs normal.",
                "stop": "STOP si no hay forma de dirigir la carga.",
                "next": "Evaluar seguridad de entrega.",
                "adjustment": "Mantener conceptual hasta resolver co-blanco.",
            },
            {
                "gate": "3. Off-target funcional",
                "go": "GO si organos criticos no dependen del mismo blanco.",
                "stop": "STOP si el knockdown esperable afectaria tejido sano.",
                "next": "Solo revision experta, sin protocolo.",
                "adjustment": "Cambiar blanco o volver a diagnostico.",
            },
        ],
    },
    "experimental_feasibility": {
        "title": "Revision externa - escalera STOP/GO",
        "summary": "La salida final es una pregunta barata y falsable para un colaborador.",
        "steps": [
            {
                "gate": "1. Pregunta minima",
                "go": "GO si el paquete tiene una pregunta de si/no y controles minimos.",
                "stop": "STOP si pide una revision amplia sin experimento claro.",
                "next": "Elegir experto correcto.",
                "adjustment": "Reducir a una sola pregunta por correo.",
            },
            {
                "gate": "2. Evidencia adjunta",
                "go": "GO si el brief muestra datos suficientes sin sobre-afirmar.",
                "stop": "STOP si incluye claims, protocolos o conclusion cerrada.",
                "next": "Enviar a MS, patologia o imagen segun ruta.",
                "adjustment": "Reescribir como hipotesis y duda concreta.",
            },
            {
                "gate": "3. Resultado externo",
                "go": "GO si el experto acepta revisar o sugiere prueba concreta.",
                "stop": "STOP si refuta una premisa central.",
                "next": "Registrar decision y actualizar mapa.",
                "adjustment": "Convertir la critica en nuevo gate o kill criterion.",
            },
        ],
    },
    "coexpression_hypothesis": {
        "title": "Co-expresion - escalera STOP/GO",
        "summary": "Amplia agresivamente el universo, pero cada hallazgo debe sobrevivir replicacion y safety.",
        "steps": [
            {
                "gate": "1. Barrido amplio",
                "go": "GO si el genome-wide produce candidatos con correlacion interpretable.",
                "stop": "STOP si el resultado depende de un outlier o FDR debil.",
                "next": "Cruzar datasets independientes.",
                "adjustment": "Usar eje denoised o bajar prioridad, no bajar filtros.",
            },
            {
                "gate": "2. Replicacion",
                "go": "GO si la direccion se mantiene en GSE156931/GSE60042.",
                "stop": "STOP si el gen es discordante.",
                "next": "Enviar a gates de superficie/off-target.",
                "adjustment": "Separar por subtipo; si no hay senal, descartar.",
            },
            {
                "gate": "3. Evidencia publica",
                "go": "GO si UniProt/HPA/literatura dan una ruta plausible.",
                "stop": "STOP si no hay accesibilidad ni lectura externa.",
                "next": "Candidate Factory o falsificador.",
                "adjustment": "Mantener como Tier bajo hasta nueva evidencia.",
            },
        ],
    },
    "adversarial_falsifier": {
        "title": "Falsificador - escalera STOP/GO",
        "summary": "Intenta matar candidatos antes de gastar; sobrevivir no equivale a confirmacion.",
        "steps": [
            {
                "gate": "1. Contradiccion publica",
                "go": "GO si ningun dato publico refuta la senal principal.",
                "stop": "STOP si dataset independiente o tejido sano contradice.",
                "next": "Revisar evidencia faltante.",
                "adjustment": "Documentar causa de muerte y ajustar el gate que fallo.",
            },
            {
                "gate": "2. Riesgo biologico",
                "go": "GO si no hay off-target obvio ni adrenal normal alto.",
                "stop": "STOP si organo critico o adrenal normal quedan altos.",
                "next": "Pasar a wetlab_readiness.",
                "adjustment": "Bajar a diagnostico o reserva.",
            },
            {
                "gate": "3. Superviviente priorizado",
                "go": "GO si tiene evidencia a favor y kill criterion claro.",
                "stop": "STOP si no se puede falsar con una prueba barata.",
                "next": "Definir cheapest-first.",
                "adjustment": "Reformular la hipotesis hasta que sea falsable.",
            },
        ],
    },
    "wetlab_readiness": {
        "title": "Pre-lab - escalera STOP/GO",
        "summary": "Ordena gasto por costo creciente: primero lo barato que mas puede matar.",
        "steps": [
            {
                "gate": "1. Experimento mas barato",
                "go": "GO si existe IHC, MS, dataset o revision corta que decide la duda central.",
                "stop": "STOP si el siguiente paso es caro sin filtro previo.",
                "next": "Preparar paquete externo.",
                "adjustment": "Dividir la ruta en subpreguntas cheapest-first.",
            },
            {
                "gate": "2. Kill criterion",
                "go": "GO si cada candidato tiene una condicion explicita de muerte.",
                "stop": "STOP si solo tiene razones a favor.",
                "next": "Registrar que lo rescata y que lo mata.",
                "adjustment": "Agregar criterio de muerte antes de contactar a un lab.",
            },
            {
                "gate": "3. Estado maximo",
                "go": "GO solo a revision experta si sigue como hipotesis.",
                "stop": "STOP si cualquier texto sugiere uso directo o seguridad establecida.",
                "next": "Actualizar docs y mapa.",
                "adjustment": "Sanitizar lenguaje y bajar estado.",
            },
        ],
    },
}


VALIDATION_LADDERS_EN: dict[str, dict[str, Any]] = {
    "diagnostic_stratification": {
        "title": "Accessible stratification (steroid fingerprint) - STOP/GO ladder",
        "summary": "Validate an accessible subtype triage (no AVS/PET) before any use.",
        "steps": [
            {"gate": "1. Published association",
             "go": "GO if the steroid fingerprint (18-oxocortisol) separates KCNJ5 from CACNA1D/ATP in literature.",
             "stop": "STOP if the association is not replicated or anecdotal.",
             "next": "Obtain a local LC-MS/MS panel.",
             "adjustment": "Mark as hypothesis; do not use clinically."},
            {"gate": "2. Local genotyped cohort",
             "go": "GO if there are local APAs with known genotype + steroid panel to calibrate.",
             "stop": "STOP if there is no way to calibrate the cutoff locally.",
             "next": "Calibrate the 18-oxocortisol cutoff.",
             "adjustment": "Record subtype overlap and uncertainty."},
            {"gate": "3. Triage, not diagnosis",
             "go": "GO if reported as an accessible triage with its uncertainty.",
             "stop": "STOP if presented as diagnosis or a replacement for AVS/genotyping.",
             "next": "Expert review + local clinical validation.",
             "adjustment": "Downgrade the claim to 'suggests subtype'; never lab-ready."},
        ],
    },
    "neoantigen_catalog": {
        "title": "Neoantigen catalog - STOP/GO ladder",
        "summary": "From recurrent mutation to candidate neoantigen, without inventing and never beyond AMBER.",
        "steps": [
            {"gate": "1. Real recurrent mutation",
             "go": "GO if the mutation is documented (ClinVar/COSMIC) as an APA driver.",
             "stop": "STOP if it is an unverified variant or of unknown prevalence.",
             "next": "Fetch the real UniProt sequence.",
             "adjustment": "Mark the mutation as to-verify; do not catalog it as a driver."},
            {"gate": "2. Window from REAL sequence",
             "go": "GO if windows are generated from UniProt and the wild-type matches.",
             "stop": "STOP if there is no sequence or the wild-type does not match (isoform).",
             "next": "HLA binding prediction (NetMHCpan/MHCflurry).",
             "adjustment": "Never invent the sequence; report the mismatch."},
            {"gate": "3. Natural presentation (MS)",
             "go": "GO to OBSERVED only if MS detects the peptide on APA HLA.",
             "stop": "STOP at AMBER while only prediction exists; no T-cell assays.",
             "next": "Targeted MS + self cross-reactivity control.",
             "adjustment": "Keep AMBER; block T-cell spend until MS."},
        ],
    },
    "molecular_concept_constructor": {
        "title": "Molecular concept constructor - STOP/GO ladder",
        "summary": "Build reviewable archetypes without emitting structures or recipes.",
        "steps": [
            {"gate": "1. Output guardrail",
             "go": "GO if the report only contains abstract classes, barriers and falsification questions.",
             "stop": "STOP if any structure, SMILES, sequence, dose or synthesis appears.",
             "next": "Review the AMBER top 3.",
             "adjustment": "Remove actionable output and downgrade to abstract archetype."},
            {"gate": "2. Peripheral HTR4 barrier",
             "go": "GO if each archetype states heart/CNS/kidney risk and the external data that would resolve it.",
             "stop": "STOP if HTR4 binding is treated as sufficient APA selectivity.",
             "next": "Request HTR4/protein evidence in APA vs normal adrenal and critical tissues.",
             "adjustment": "Return to falsifier or lower priority."},
            {"gate": "3. B2-vs-B1 dual key",
             "go": "GO only as documented RED until B2-vs-B1 separation is shown.",
             "stop": "STOP if a cleavable group or concrete activation is proposed.",
             "next": "Paralog expert review; if it does not separate, the strategy dies.",
             "adjustment": "Keep the strategy blocked, not candidate-like."},
        ],
    },
    "drug_repurposing_selectivity": {
        "title": "Generic repurposing + selectivity - STOP/GO ladder",
        "summary": "Prioritize accessible generics with no GREEN: per-organ safety wins and cortisol is untouched.",
        "steps": [
            {"gate": "1. Per-organ safety gate",
             "go": "GO if there is no RED in hERG, cortisol/CYP11B1, CNS or normal adrenal.",
             "stop": "STOP/RED on strong hERG liability or risk of suppressing cortisol.",
             "next": "Check counter-targets with real data (ChEMBL/literature).",
             "adjustment": "Drop to RED or DATA_GAP per the missing datum."},
            {"gate": "2. Driver selectivity",
             "go": "GO if the mechanism hits the lesion (mutant KCNJ5, Cav1.3), not the shared HTR4.",
             "stop": "STOP if it relies only on binding HTR4 (same receptor in the heart).",
             "next": "Get mutant-vs-wild-type or subtype evidence.",
             "adjustment": "HTR4 alone is never GREEN; cap at AMBER_LOW."},
            {"gate": "3. Real evidence + accessibility",
             "go": "GO to AMBER_REVIEW if there is real literature and it is a LATAM-accessible generic.",
             "stop": "STOP if cortisol is unresolved or synergy is fabricated.",
             "next": "Take to expert review / literature (Europe PMC).",
             "adjustment": "Keep DATA_GAP until the datum exists; never lab-ready."},
        ],
    },
    "candidate_factory": {
        "title": "Candidate Factory - STOP/GO ladder",
        "summary": "Normalize local evidence first; then pick the next cheap external question.",
        "steps": [
            {
                "gate": "1. Integrated portfolio",
                "go": "GO if seed, theranostic, HPA/GTEx/UniProt and external CSVs are comparable.",
                "stop": "STOP if a source is missing or contradicts prior state without explanation.",
                "next": "Regenerate report and dynamic_status.",
                "adjustment": "Mark DATA_GAP; do not manufacture GREEN from missing data.",
            },
            {
                "gate": "2. Duplicates and routes",
                "go": "GO if each candidate keeps route_id, missing evidence and discard reason.",
                "stop": "STOP if the same target has incompatible states.",
                "next": "Send to falsifier or pre-lab triage.",
                "adjustment": "Merge by gene/target and preserve the conflict reason.",
            },
            {
                "gate": "3. Expert package",
                "go": "GO if output states what external evidence is missing and who should review it.",
                "stop": "STOP if there is only a score without a falsifiable question.",
                "next": "Open the presentable package.",
                "adjustment": "Turn the candidate into a question: MS, IHC, dataset or expert review.",
            },
        ],
    },
    "universal_targets": {
        "title": "Common targets - STOP/GO ladder",
        "summary": "Look for shared APA signals before relying on one mutation.",
        "steps": [
            {
                "gate": "1. Shared APA signal",
                "go": "GO if the target rises in APA in more than one independent source.",
                "stop": "STOP if it depends on one small dataset or one sample.",
                "next": "Cross-check normal adrenal.",
                "adjustment": "Raise replication requirements and demote single-dataset targets.",
            },
            {
                "gate": "2. Window vs normal adrenal",
                "go": "GO if APA separates from ZG/ZF/adjacent adrenal.",
                "stop": "STOP if normal adrenal is equal or higher.",
                "next": "Review surface/protein or diagnostic modality.",
                "adjustment": "Request adrenal-zone data or switch route.",
            },
            {
                "gate": "3. Accessibility",
                "go": "GO if surface, useful secretion or measurable readout is supported.",
                "stop": "STOP if the target is intracellular with no delivery co-target.",
                "next": "Send to theranostics or imaging.",
                "adjustment": "Change target; do not relax the gate.",
            },
        ],
    },
    "apa_normal_safety_gate": {
        "title": "APA vs adrenal safety - STOP/GO ladder",
        "summary": "Every route checks normal-adrenal contrast before expensive external work.",
        "steps": [
            {
                "gate": "1. Paired comparison",
                "go": "GO if APA clearly exceeds adjacent adrenal or ZG/ZF.",
                "stop": "STOP if the signal is also high in normal adrenal.",
                "next": "Review vital-organ off-target.",
                "adjustment": "Require paired tissue or in-situ data; do not treat ambiguous bulk as final.",
            },
            {
                "gate": "2. Critical healthy tissue",
                "go": "GO if GTEx/HPA do not show high expression in critical organs.",
                "stop": "STOP if heart, CNS, liver or another critical organ is high.",
                "next": "Review allowed modality.",
                "adjustment": "Demote to diagnostic-only or discard the target.",
            },
            {
                "gate": "3. Cost rule",
                "go": "GO only to the cheap experiment that answers the main doubt.",
                "stop": "STOP if the next step jumps straight to expensive work.",
                "next": "IHC, MS or dataset, depending on route.",
                "adjustment": "Reorder to cheapest-first.",
            },
        ],
    },
    "peptide_hla": {
        "title": "Peptide-HLA - STOP/GO ladder",
        "summary": "Predicted binding is not enough; natural presentation comes before cellular response.",
        "steps": [
            {
                "gate": "1. Natural presentation",
                "go": "GO if MS detects the peptide on HLA from typed APA tissue.",
                "stop": "STOP if MS does not detect it in suitable APA tissue.",
                "next": "Only then evaluate T-cell response.",
                "adjustment": "Change peptide/HLA or look for a sample with the right HLA.",
            },
            {
                "gate": "2. Mutant vs wild-type reactivity",
                "go": "GO if response distinguishes mutant from wild-type.",
                "stop": "STOP if response is similar to wild-type or nearby human proteome.",
                "next": "Escalate to MS/immunology expert review.",
                "adjustment": "Prioritize mutations with better TCR-contact residue change.",
            },
            {
                "gate": "3. Frequency and reproducibility",
                "go": "GO if it appears in more than one compatible APA sample.",
                "stop": "STOP if it is a non-reproducible one-off event.",
                "next": "Expert package with uncertainty.",
                "adjustment": "Keep AMBER and broaden evidence; do not inflate state.",
            },
        ],
    },
    "apa_immunopeptidome_signature": {
        "title": "APA-HLA signature - STOP/GO ladder",
        "summary": "The signature needs natural HLA evidence, not prediction alone.",
        "steps": [
            {
                "gate": "1. HLA-ligandome dataset",
                "go": "GO if APA/adrenal MS exists with typed HLA.",
                "stop": "STOP if evidence is only non-adrenal atlas or synthetic data.",
                "next": "Map peptides to genes and mutations.",
                "adjustment": "Store DATA_GAP and look for an MS collaborator.",
            },
            {
                "gate": "2. APA differential",
                "go": "GO if peptide/signature appears in APA but not comparable normal adrenal.",
                "stop": "STOP if it also appears in normal without useful difference.",
                "next": "Cross-check with peptide-HLA.",
                "adjustment": "Split by subtype/mutation before discarding the route.",
            },
            {
                "gate": "3. MS review",
                "go": "GO if an expert can review LC-MS quality and FDR.",
                "stop": "STOP if evidence lacks technical traceability.",
                "next": "Prepare a focused question.",
                "adjustment": "Request minimum metadata before interpreting.",
            },
        ],
    },
    "imaging_tracers": {
        "title": "Molecular localization - STOP/GO ladder",
        "summary": "The first aim is APA vs adrenal-background contrast, not direct clinical action.",
        "steps": [
            {
                "gate": "1. Visible target",
                "go": "GO if the target is surface-accessible or otherwise image-accessible.",
                "stop": "STOP if it is intracellular with no real access.",
                "next": "Evaluate absolute adrenal background.",
                "adjustment": "Switch to indirect marker or drop the modality.",
            },
            {
                "gate": "2. Tumor/background contrast",
                "go": "GO if APA clearly exceeds normal adrenal and critical organs.",
                "stop": "STOP if the whole adrenal would light up.",
                "next": "Look for non-agonist ligand and reviewable radiochemistry.",
                "adjustment": "Demote even if fold-change looks high.",
            },
            {
                "gate": "3. Reviewable ligand",
                "go": "GO if ligand/antibody has affinity and a reasonable profile.",
                "stop": "STOP if only risky agonist or speculative affinity exists.",
                "next": "Molecular-imaging expert review.",
                "adjustment": "Request real binding evidence before spending.",
            },
        ],
    },
    "theranostics": {
        "title": "Theranostic route - STOP/GO ladder",
        "summary": "Integrates target, window, ligand and modality; each step can kill a candidate.",
        "steps": [
            {
                "gate": "1. APA replication",
                "go": "GO if direction holds across independent datasets.",
                "stop": "STOP if the target is discordant across datasets.",
                "next": "Cross-check surface/protein.",
                "adjustment": "Demote to reserve; do not rescue by local score alone.",
            },
            {
                "gate": "2. Surface/protein",
                "go": "GO if HPA/UniProt/IHC support surface or accessibility.",
                "stop": "STOP if intracellular or no APA protein evidence.",
                "next": "Evaluate normal adrenal and critical organs.",
                "adjustment": "Request IHC/in-situ protein before PET/ligand work.",
            },
            {
                "gate": "3. Ligand and modality",
                "go": "GO if ligand/modality matches density, internalization and background.",
                "stop": "STOP if ligand, internalization or contrast is missing.",
                "next": "Diagnosis-first expert package.",
                "adjustment": "Switch modality: imaging before delivery when unsure.",
            },
        ],
    },
    "targeted_delivery": {
        "title": "Targeted delivery - STOP/GO ladder",
        "summary": "Delivery is stricter than imaging: access, binding, internalization and safety are all needed.",
        "steps": [
            {
                "gate": "1. Accessible co-target",
                "go": "GO if a surface co-target is co-expressed in APA.",
                "stop": "STOP if the main target is intracellular with no directed vehicle.",
                "next": "Review internalization.",
                "adjustment": "Look for an AND co-target; do not send payload blindly.",
            },
            {
                "gate": "2. Internalization",
                "go": "GO if cellular entry or endocytic route is supported.",
                "stop": "STOP if there is only external binding.",
                "next": "Review healthy tissue.",
                "adjustment": "Reclassify as imaging, not delivery.",
            },
            {
                "gate": "3. Tissue selectivity",
                "go": "GO if the same vehicle does not point to critical organs.",
                "stop": "STOP if liver, normal adrenal or vital tissue dominates.",
                "next": "Delivery expert review.",
                "adjustment": "Change vehicle or drop the route.",
            },
        ],
    },
    "functional_silencing": {
        "title": "Functional silencing - STOP/GO ladder",
        "summary": "It does not advance without selective targeting; an intracellular target alone is not enough.",
        "steps": [
            {
                "gate": "1. Functional target",
                "go": "GO if lowering the target has a clear APA readout.",
                "stop": "STOP if the target does not control the signal of interest.",
                "next": "Look for surface co-target.",
                "adjustment": "Return to known biology and do not generate actionable payload.",
            },
            {
                "gate": "2. Targeting",
                "go": "GO if a surface co-target has APA vs normal window.",
                "stop": "STOP if there is no way to direct the payload.",
                "next": "Evaluate delivery safety.",
                "adjustment": "Keep conceptual until co-target is solved.",
            },
            {
                "gate": "3. Functional off-target",
                "go": "GO if critical organs do not depend on the same target.",
                "stop": "STOP if expected knockdown would affect healthy tissue.",
                "next": "Expert review only, no protocol.",
                "adjustment": "Change target or return to diagnosis-first.",
            },
        ],
    },
    "experimental_feasibility": {
        "title": "External review - STOP/GO ladder",
        "summary": "The final output is a cheap, falsifiable question for a collaborator.",
        "steps": [
            {
                "gate": "1. Minimal question",
                "go": "GO if the package has one yes/no question and minimal controls.",
                "stop": "STOP if it asks for broad review without a clear experiment.",
                "next": "Choose the right expert.",
                "adjustment": "Reduce to one question per email.",
            },
            {
                "gate": "2. Attached evidence",
                "go": "GO if the brief shows enough evidence without over-claiming.",
                "stop": "STOP if it includes claims, protocols or closed conclusions.",
                "next": "Send to MS, pathology or imaging according to route.",
                "adjustment": "Rewrite as hypothesis plus concrete uncertainty.",
            },
            {
                "gate": "3. External result",
                "go": "GO if the expert agrees to review or suggests a concrete test.",
                "stop": "STOP if a central premise is refuted.",
                "next": "Record decision and update map.",
                "adjustment": "Turn the critique into a new gate or kill criterion.",
            },
        ],
    },
    "coexpression_hypothesis": {
        "title": "Co-expression - STOP/GO ladder",
        "summary": "Aggressively expands the universe, but every hit must survive replication and safety.",
        "steps": [
            {
                "gate": "1. Broad scan",
                "go": "GO if genome-wide output yields interpretable correlated candidates.",
                "stop": "STOP if it depends on an outlier or weak FDR.",
                "next": "Cross-check independent datasets.",
                "adjustment": "Use denoised axis or demote; do not lower filters.",
            },
            {
                "gate": "2. Replication",
                "go": "GO if direction holds in GSE156931/GSE60042.",
                "stop": "STOP if the gene is discordant.",
                "next": "Send to surface/off-target gates.",
                "adjustment": "Split by subtype; if no signal remains, discard.",
            },
            {
                "gate": "3. Public evidence",
                "go": "GO if UniProt/HPA/literature give a plausible route.",
                "stop": "STOP if there is no accessibility or external readout.",
                "next": "Candidate Factory or falsifier.",
                "adjustment": "Keep low tier until new evidence exists.",
            },
        ],
    },
    "adversarial_falsifier": {
        "title": "Falsifier - STOP/GO ladder",
        "summary": "Tries to kill candidates before spending; survival is not confirmation.",
        "steps": [
            {
                "gate": "1. Public contradiction",
                "go": "GO if no public data refutes the main signal.",
                "stop": "STOP if an independent dataset or healthy tissue contradicts it.",
                "next": "Review missing evidence.",
                "adjustment": "Document death cause and tighten the failing gate.",
            },
            {
                "gate": "2. Biological risk",
                "go": "GO if there is no obvious off-target or high normal-adrenal signal.",
                "stop": "STOP if critical organ or normal adrenal is high.",
                "next": "Pass to wetlab_readiness.",
                "adjustment": "Demote to diagnostic-only or reserve.",
            },
            {
                "gate": "3. Prioritized survivor",
                "go": "GO if it has supporting evidence and a clear kill criterion.",
                "stop": "STOP if it cannot be falsified by a cheap test.",
                "next": "Define cheapest-first.",
                "adjustment": "Reframe the hypothesis until falsifiable.",
            },
        ],
    },
    "wetlab_readiness": {
        "title": "Pre-lab - STOP/GO ladder",
        "summary": "Orders spending by increasing cost: first the cheap question most likely to kill.",
        "steps": [
            {
                "gate": "1. Cheapest experiment",
                "go": "GO if IHC, MS, dataset or short review can decide the central doubt.",
                "stop": "STOP if the next step is expensive without a prior filter.",
                "next": "Prepare external package.",
                "adjustment": "Split the route into cheapest-first subquestions.",
            },
            {
                "gate": "2. Kill criterion",
                "go": "GO if every candidate has an explicit death condition.",
                "stop": "STOP if it only has reasons in favor.",
                "next": "Record what rescues it and what kills it.",
                "adjustment": "Add death criterion before contacting a lab.",
            },
            {
                "gate": "3. Maximum state",
                "go": "GO only to expert review while it remains a hypothesis.",
                "stop": "STOP if any text suggests direct use or established safety.",
                "next": "Update docs and map.",
                "adjustment": "Sanitize language and demote state.",
            },
        ],
    },
}


def _english() -> bool:
    try:
        from gui import i18n

        return i18n.is_english()
    except Exception:
        return False


def _source(english: bool | None = None) -> dict[str, dict[str, Any]]:
    if english is None:
        english = _english()
    return VALIDATION_LADDERS_EN if english else VALIDATION_LADDERS_ES


def get_ladder(route_id: str, english: bool | None = None) -> dict[str, Any]:
    """Return localized STOP/GO ladder for a route, with a safe fallback."""
    src = _source(english)
    if route_id in src:
        return src[route_id]
    if english is None:
        english = _english()
    if english:
        return {
            "title": f"{route_id} - STOP/GO ladder",
            "summary": "Pending route definition. Keep as hypothesis until reviewed.",
            "steps": [
                {
                    "gate": "1. Define evidence",
                    "go": "GO if the route has a falsifiable question.",
                    "stop": "STOP if the route has only a score.",
                    "next": "Ask for expert review.",
                    "adjustment": "Write the missing evidence before spending.",
                }
            ],
        }
    return {
        "title": f"{route_id} - escalera STOP/GO",
        "summary": "Ruta pendiente de definicion. Mantener como hipotesis hasta revision.",
        "steps": [
            {
                "gate": "1. Definir evidencia",
                "go": "GO si la ruta tiene una pregunta falsable.",
                "stop": "STOP si la ruta solo tiene un score.",
                "next": "Pedir revision experta.",
                "adjustment": "Escribir la evidencia faltante antes de gastar.",
            }
        ],
    }


def format_ladder(route_id: str, english: bool | None = None) -> str:
    """Plain text rendering for Tk Text widgets and logs."""
    ladder = get_ladder(route_id, english)
    lines = [str(ladder["title"]), "", str(ladder["summary"]), ""]
    for idx, step in enumerate(ladder.get("steps", []), start=1):
        lines.append(str(step.get("gate") or f"{idx}. Gate"))
        lines.append(f"  GO: {step.get('go', '-')}")
        lines.append(f"  STOP: {step.get('stop', '-')}")
        lines.append(f"  NEXT: {step.get('next', '-')}")
        lines.append(f"  ADJUST: {step.get('adjustment', '-')}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def known_ladder_routes() -> set[str]:
    return set(VALIDATION_LADDERS_ES) | set(VALIDATION_LADDERS_EN)
