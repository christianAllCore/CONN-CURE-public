"""route_guidance.py — Guia ACCIONABLE por ruta del Mapa APA v2.

Cada ruta explica: etapa, que significa, que falta, POR QUE importa, COMO
cumplirlo (pasos), accion segura y botones. Asi ninguna ruta es un callejon
sin salida (incluso las que no tienen pipeline computacional muestran un
checklist y a quien pedir evidencia).

Lenguaje conservador (regla del proyecto): hipotesis in silico, pendiente de
evidencia externa y revision experta. NO sobre-afirma.

`botones` usa claves de accion que `discovery_map_panel` despacha:
  exec_steps | open_molecular_atlas | open_risk | open_outreach |
  open_checklist | mark_hypothesis_pending | back_to_map
"""
from __future__ import annotations
from typing import Any

ROUTE_GUIDANCE: dict[str, dict[str, Any]] = {
    "diagnostic_stratification": {
        "titulo": "Estratificacion accesible (huella esteroidea)",
        "etapa_actual": "Etapa 1/4 - Triage de subtipo",
        "tipo_ruta": "Capa de hipotesis/literatura (NO diagnostica)",
        "estado_visual": "Mapa de literatura disponible; requiere validacion local",
        "que_significa": "Propone una senal de bajo costo (18-oxocortisol por LC-MS/MS en sangre/orina) para sugerir el SUBTIPO de APA donde no hay AVS ni PET. Foco LATAM.",
        "que_falta": "Falta una cohorte local con genotipo conocido para calibrar el punto de corte de 18-oxocortisol.",
        "por_que_importa": "En LATAM el AVS y el PET-metomidato casi no estan disponibles; un test accesible de sangre/orina llena ese hueco para estratificar al paciente.",
        "como_cumplirlo": [
            "Revisar las asociaciones publicadas mutacion/subtipo -> huella esteroidea.",
            "Conseguir un panel de esteroides por LC-MS/MS (lab de referencia regional).",
            "Calibrar el corte de 18-oxocortisol con una cohorte local genotipada.",
            "Registrar la incertidumbre: hay solapamiento; NO reemplaza AVS ni genotipado.",
        ],
        "accion_segura": "Usar solo como triage de hipotesis; NO para decisiones clinicas. NO reemplaza AVS ni genotipado.",
        "botones": [
            {"label": "Ejecutar pasos", "action": "exec_steps"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "neoantigen_catalog": {
        "titulo": "Catalogo de neoantigenos",
        "etapa_actual": "Etapa 1/4 - Catalogo por mutacion",
        "tipo_ruta": "Pipeline computacional local + literatura",
        "estado_visual": "Catalogo disponible; secuencias de UniProt real; AMBER hasta MS",
        "que_significa": "Extiende la ruta peptide-HLA a TODAS las mutaciones driver recurrentes (KCNJ5, CACNA1D, ATP1A1, ATP2B3, ...) y genera las ventanas peptidicas desde UniProt real, no inventadas.",
        "que_falta": "Falta prediccion HLA (NetMHCpan/MHCflurry) y, sobre todo, MS de presentacion natural en tejido APA.",
        "por_que_importa": "Un neoantigeno solo sirve si el paciente tiene ESA mutacion; un panel de hotspots cubre la mayoria sin necesitar 'todas' las mutaciones.",
        "como_cumplirlo": [
            "Catalogar las mutaciones recurrentes (verificar ClinVar/COSMIC).",
            "Bajar la secuencia UniProt real y generar las ventanas (mutant_windows).",
            "Predecir union HLA (NetMHCpan/MHCflurry).",
            "Mantener AMBER hasta MS de presentacion; nunca inventar secuencias.",
        ],
        "accion_segura": "Mantener cada neoantigeno en AMBER hasta MS. Nunca inventar secuencias peptidicas.",
        "botones": [
            {"label": "Ejecutar pasos", "action": "exec_steps"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "molecular_concept_constructor": {
        "titulo": "Constructor conceptual molecular",
        "etapa_actual": "Etapa 3/4 - Constructor abstracto",
        "tipo_ruta": "Pipeline computacional local (no accionable)",
        "estado_visual": "Arquetipos disponibles; 0 salidas fabricables",
        "que_significa": "Convierte estrategias de sustancia en arquetipos abstractos: que blanco, que modalidad, que barrera de seguridad y que dato externo harian falta.",
        "que_falta": "Falta evidencia externa de contraste APA vs adrenal normal y proteccion de corazon/SNC/rinon. No hay estructura, SMILES, dosis ni sintesis.",
        "por_que_importa": "Evita quedarse solo en falsificador: ahora el pipeline tambien pregunta que clase de constructo seria necesaria, pero sin saltar a receta ni sobre-afirmar.",
        "como_cumplirlo": [
            "Ejecutar el constructor conceptual.",
            "Revisar el top 3 de arquetipos AMBER y la estrategia RED bloqueada.",
            "Cruzar cada arquetipo contra HTR4, selectividad, corazon/SNC/rinon y adrenal normal.",
            "Usar la pregunta barata de cada arquetipo como criterio de falsacion.",
        ],
        "accion_segura": "Usar como backlog de arquitectura para revision experta; bloquear estructuras, SMILES, secuencias, dosis y sintesis.",
        "botones": [
            {"label": "Ejecutar pasos (constructor)", "action": "exec_steps"},
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "drug_repurposing_selectivity": {
        "titulo": "Reposicionamiento + selectividad de genericos",
        "etapa_actual": "Etapa 3/4 - Dossier de revision experta",
        "tipo_ruta": "Pipeline computacional local (dossier no accionable)",
        "estado_visual": "Dossier disponible; ningun GREEN; lab_ready=False",
        "que_significa": "Reune hipotesis de farmacos genericos (macrolido/KCNJ5, Cav1.3/CACNA1D, metformina/mTOR, niclosamida/Wnt) y las pasa por gates de seguridad por organo (hERG, cortisol/CYP11B1, SNC, adrenal normal). Incluye triaje RDKit real y vecindario de scaffolds conocidos.",
        "que_falta": "Falta evidencia real de selectividad (electrofisiologia mutante-vs-wild-type, preservacion de cortisol) y revision experta. Sin docking (smina no instalado) ni librerias ultra-grandes (ZINC/Enamine).",
        "por_que_importa": "Reposicionar genericos baratos es la via mas accesible para LATAM; pero ningun candidato es GREEN ni lab-ready, y el HTR4 solo nunca basta (mismo receptor en corazon).",
        "como_cumplirlo": [
            "Ejecutar el dossier de reposicionamiento + selectividad.",
            "Revisar los gates por organo (hERG/cortisol/SNC/adrenal normal).",
            "Correr el triaje RDKit y el vecindario de scaffolds conocidos.",
            "Llevar los AMBER (macrolido/KCNJ5, cinarizina/Cav1.3) a literatura real y revision experta.",
        ],
        "accion_segura": "Usar como dossier de hipotesis para revision experta; bloquear estructuras, SMILES, dosis y sintesis. Nunca GREEN.",
        "botones": [
            {"label": "Ejecutar pasos", "action": "exec_steps"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "universal_targets": {
        "titulo": "Blancos comunes",
        "etapa_actual": "Etapa 1/4 — Priorizacion exploratoria",
        "tipo_ruta": "Compuerta exploratoria / requiere atlas",
        "estado_visual": "No iniciada / requiere datos de atlas o literatura",
        "que_significa": "Busca rasgos comunes de APA antes de depender de una mutacion individual.",
        "que_falta": "Faltan datos publicos/locales suficientes para diferenciar rasgos comunes APA vs adrenal normal.",
        "por_que_importa": "Un blanco comun puede ser mas robusto que una mutacion aislada, pero tambien puede aumentar el riesgo off-target si esta en tejido sano.",
        "como_cumplirlo": [
            "Buscar atlas moleculares APA / adrenal normal (HPA, GTEx, GEO).",
            "Importar matriz de expresion o literatura curada.",
            "Separar la senal comun APA de la senal adrenal normal (ventana).",
            "Registrar la incertidumbre si no hay datos suficientes.",
        ],
        "accion_segura": "No ejecutar un pipeline vacio. Abrir atlas / checklist y pedir evidencia externa.",
        "botones": [
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Checklist de blancos comunes", "action": "open_checklist"},
            {"label": "Marcar pendiente de evidencia", "action": "mark_hypothesis_pending"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": False,
    },
    "candidate_factory": {
        "titulo": "Fabrica de candidatos",
        "etapa_actual": "Etapa 1/4 - Normalizacion de cartera",
        "tipo_ruta": "Pipeline computacional local",
        "estado_visual": "Con datos; 0 primary automatico",
        "que_significa": "Integra fuentes locales ya generadas (seed, cartera teranostica, GSE64957, HPA, GTEx/UniProt y CSVs externos) para fabricar hipotesis comparables y construir arquetipos abstractos revisables.",
        "que_falta": "Falta evidencia externa amplia (MS, IHC/proteina de superficie, 2do dataset APA independiente y revision experta).",
        "por_que_importa": "Evita pedir mas ciclos al mismo pipeline sin normalizar primero la evidencia que ya existe.",
        "como_cumplirlo": [
            "Actualizar GTEx, UniProt, GSE64957 y HPA si cambiaron los datos.",
            "Regenerar la cartera teranostica base.",
            "Generar Candidate Factory ampliada.",
            "Generar busqueda agresiva opt-in para abrir rutas nuevas y falsarlas.",
            "Generar el constructor conceptual molecular para convertir rutas en arquetipos no accionables.",
            "Actualizar dynamic_status y revisar el reporte HTML.",
        ],
        "accion_segura": "Ejecutar los pasos en orden y usar el plan agresivo + constructor solo como backlog de hipotesis para revision, no como lab-ready.",
        "botones": [
            {"label": "Ejecutar pasos (factory)", "action": "exec_steps"},
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "apa_normal_safety_gate": {
        "titulo": "Filtro safety",
        "etapa_actual": "Etapa 2/4 — Compuerta de seguridad",
        "tipo_ruta": "Compuerta de decision, no pipeline computacional",
        "estado_visual": "No iniciada / requiere evidencia externa",
        "que_significa": "Compara la senal APA contra tejido adrenal normal para reducir el riesgo off-target.",
        "que_falta": "Faltan datos comparables APA vs adrenal normal y revision experta/laboratorio.",
        "por_que_importa": "La seguridad no puede inferirse solo por score computacional; se necesita evidencia diferencial y revision externa.",
        "como_cumplirlo": [
            "Revisar la expresion en tejido adrenal normal (ZG/ZF).",
            "Comparar contra atlas publicos o datasets externos.",
            "Registrar si hay senal compartida con tejido sano.",
            "Enviar solo un resumen no confidencial a revision experta.",
        ],
        "accion_segura": "Abrir checklist de safety y mantener la ruta bloqueada hasta tener evidencia externa.",
        "botones": [
            {"label": "Checklist safety", "action": "open_checklist"},
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Generar brief no confidencial", "action": "open_outreach"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": False,
    },
    "peptide_hla": {
        "titulo": "Peptido-HLA",
        "etapa_actual": "Etapa 2/4 — Rama base (predicha)",
        "tipo_ruta": "Pipeline computacional + bloqueo por evidencia (MS)",
        "estado_visual": "Con datos predichos; presentacion natural NO demostrada",
        "que_significa": "Genera candidatos peptido-HLA y los prioriza como hipotesis (binding, procesamiento, estructura).",
        "que_falta": "Evidencia DIRECTA de presentacion natural por inmunopeptidomica (MS) en tejido APA con HLA tipado.",
        "por_que_importa": "La mayoria de peptidos predichos NO se detectan en ensayos reales (feedback Arie Admon); sin MS, sigue siendo hipotesis, no candidato.",
        "como_cumplirlo": [
            "Re-agregar metricas locales (Risk Calibration composite).",
            "Buscar inmunopeptidomica MS APA (untargeted -> targeted).",
            "Conseguir colaborador con LC-MS de calidad + tejido APA + HLA tipado.",
            "Mantener AMBER hasta evidencia de presentacion natural.",
        ],
        "accion_segura": "Ejecutar el composite local y generar brief no confidencial para revision MS. NO declarar confirmado.",
        "botones": [
            {"label": "Ejecutar pasos (composite)", "action": "exec_steps"},
            {"label": "Abrir Risk Calibration", "action": "open_risk"},
            {"label": "Generar brief no confidencial", "action": "open_outreach"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "apa_immunopeptidome_signature": {
        "titulo": "Firma APA",
        "etapa_actual": "Etapa 3/4 — Bloqueo por evidencia externa",
        "tipo_ruta": "Ruta de evidencia / inmunopeptidomica",
        "estado_visual": "Con datos, pendiente de evidencia APA-HLA natural",
        "que_significa": "Usa candidatos peptido-HLA y atlas para buscar una firma diferencial APA.",
        "que_falta": "Evidencia publica o local de inmunopeptidomica especifica de APA (presentacion natural HLA en tejido APA/CYP11B2+).",
        "por_que_importa": "Sin esa evidencia el resultado sigue siendo hipotesis in silico y no debe comunicarse como evidencia confirmada.",
        "como_cumplirlo": [
            "Correr el analisis de firma (sintetico/local).",
            "Buscar datasets de HLA ligandome / inmunopeptidomica adrenal o APA.",
            "Importar evidencia anonimizada si un laboratorio la proporciona.",
            "Generar brief no confidencial para expertos MS-immunopeptidomics.",
        ],
        "accion_segura": "Importar referencias publicas si existen; si no, generar paquete no confidencial y mantener todo como hipotesis.",
        "botones": [
            {"label": "Ejecutar pasos (firma)", "action": "exec_steps"},
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Generar brief no confidencial", "action": "open_outreach"},
            {"label": "Marcar como hipotesis pendiente", "action": "mark_hypothesis_pending"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "imaging_tracers": {
        "titulo": "Localizacion molecular",
        "etapa_actual": "Etapa 3/4 — Diagnostico/localizacion",
        "tipo_ruta": "Modalidad evaluada en el motor teranostico",
        "estado_visual": "Se evalua como imaging_status por candidato",
        "que_significa": "Evalua si una ruta ayuda a LOCALIZAR tejido APA por imagen (PET/SPECT) con bajo fondo.",
        "que_falta": "Un blanco de superficie con contraste APA vs adrenal normal y bajo fondo absoluto; ligando radio-marcable real.",
        "por_que_importa": "Es la modalidad mas realista para empezar (ver antes que tratar), pero el fondo adrenal puede impedir el contraste.",
        "como_cumplirlo": [
            "Recalcular el motor teranostico (datos reales).",
            "Mirar imaging_status por candidato en el reporte.",
            "Priorizar contraste APA>>normal + bajo fondo absoluto.",
            "Confirmar ligando con radioquimica viable (revision experta).",
        ],
        "accion_segura": "Recalcular y revisar imaging_status; enviar mejores hipotesis de imagen a revision experta.",
        "botones": [
            {"label": "Ejecutar pasos (teranostico)", "action": "exec_steps"},
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "theranostics": {
        "titulo": "Ruta teranostica",
        "etapa_actual": "Etapa 4/4 — Integracion diagnostico/accion",
        "tipo_ruta": "Pipeline computacional (datos reales)",
        "estado_visual": "Con datos; 0 candidatos primarios (honesto)",
        "que_significa": "Integra descubrimiento de blanco de superficie + ligando + safety + modalidad (imagen/entrega/silencing) + replicacion cross-dataset (columna que marca discordantes como CACNA1D/AGTR1).",
        "que_falta": "Ningun blanco cumple ventana fuerte + ligando clinico + internalizacion. Falta proteina in-situ (Dim 5) y mas datasets.",
        "por_que_importa": "Es la apuesta central, pero la barrera es la ventana molecular APA vs adrenal normal y la accionabilidad real del blanco.",
        "como_cumplirlo": [
            "Correr los 4 pasos (GTEx, UniProt, GSE64957, report).",
            "Importar Dimension 5 (proteina in-situ Gomez-Sanchez) cuando llegue.",
            "Sumar un 2do dataset APA (geo_apa --gse / import_apa).",
            "Enviar la cartera diagnostico-primero a revision experta.",
        ],
        "accion_segura": "Ejecutar pasos, abrir reporte y enviar hipotesis diagnosticas a revision experta. NO declarar candidato seguro.",
        "botones": [
            {"label": "Ejecutar pasos", "action": "exec_steps"},
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Generar brief no confidencial", "action": "open_outreach"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "targeted_delivery": {
        "titulo": "Entrega dirigida",
        "etapa_actual": "Etapa 4/4 — Entrega (mas exigente)",
        "tipo_ruta": "Modalidad evaluada en el motor teranostico",
        "estado_visual": "Se evalua como delivery_status por candidato",
        "que_significa": "Evalua si un blanco permite dirigir una carga (no genera dosis ni protocolos).",
        "que_falta": "Evidencia de dominio extracelular, internalizacion, ligando fuerte; sin eso NO puede ser GREEN.",
        "por_que_importa": "Unirse a la superficie no basta: sin internalizacion ni selectividad, la entrega falla o es toxica.",
        "como_cumplirlo": [
            "Recalcular el motor teranostico.",
            "Mirar delivery_status (nunca GREEN sin internalizacion).",
            "Buscar evidencia de internalizacion / dominio extracelular (experto).",
            "Mantener como hipotesis hasta evidencia experimental.",
        ],
        "accion_segura": "Recalcular y revisar delivery_status; derivar a revision experta. NO declarar entrega viable.",
        "botones": [
            {"label": "Ejecutar pasos (teranostico)", "action": "exec_steps"},
            {"label": "Generar brief no confidencial", "action": "open_outreach"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "functional_silencing": {
        "titulo": "Silenciamiento funcional",
        "etapa_actual": "Etapa 4/4 — Conceptual (delivery-dependiente)",
        "tipo_ruta": "Modalidad evaluada en el motor teranostico",
        "estado_visual": "Se evalua como silencing_status por candidato",
        "que_significa": "Rama conceptual: bajar funcion (siRNA/ASO) requiere primero especificidad y vehiculo.",
        "que_falta": "Un CO-BLANCO de superficie para dirigir el LNP a un blanco intracelular (p.ej. CYP11B2); sin el -> higado.",
        "por_que_importa": "Silenciar sin direccionamiento envia el 95% al higado (hepatotoxicidad) y no toca el APA.",
        "como_cumplirlo": [
            "Recalcular el motor teranostico.",
            "Mirar silencing_status (RED si no hay co-blanco de superficie).",
            "Buscar un transportador/receptor de superficie co-expresado en APA.",
            "Mantener conceptual hasta resolver direccionamiento + seguridad.",
        ],
        "accion_segura": "Recalcular y revisar silencing_status; documentar como conceptual. NO generar secuencias siRNA/ASO accionables.",
        "botones": [
            {"label": "Ejecutar pasos (teranostico)", "action": "exec_steps"},
            {"label": "Marcar como hipotesis pendiente", "action": "mark_hypothesis_pending"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "experimental_feasibility": {
        "titulo": "Revision experta",
        "etapa_actual": "Etapa 4/4 — Cierre del ciclo",
        "tipo_ruta": "Compuerta de decision (humano/experto)",
        "estado_visual": "No iniciada / decision externa",
        "que_significa": "Resume que falta para una revision externa conservadora y bien delimitada.",
        "que_falta": "Definir la pregunta experimental minima y el experto/colaborador adecuado.",
        "por_que_importa": "El cierre del ciclo es humano: ningun candidato avanza sin revision experta y validacion experimental.",
        "como_cumplirlo": [
            "Revisar el reporte NO_LAB_READY_CANDIDATES_REPORT.md.",
            "Preparar brief no confidencial de 2 paginas.",
            "Listar 3-5 preguntas concretas para el experto.",
            "Contactar expertos (MS-immunopept / endocrinologia adrenal).",
        ],
        "accion_segura": "Abrir Outreach/Expertos y preparar el brief no confidencial.",
        "botones": [
            {"label": "Abrir Outreach / expertos", "action": "open_outreach"},
            {"label": "Checklist de revision", "action": "open_checklist"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": False,
    },
    "coexpression_hypothesis": {
        "titulo": "Co-expresion (eje)",
        "etapa_actual": "Etapa 1/4 — Expansion de hipotesis",
        "tipo_ruta": "Pipeline computacional (correlacion, no presentacion)",
        "estado_visual": "Con datos (GSE64957); barrido genome-wide disponible",
        "que_significa": "Mide que genes co-varian con el eje CYP11B2 en APA y propone hipotesis nuevas por guilt-by-association.",
        "que_falta": "Es correlacion, no causalidad ni presencia en superficie; falta un 2do dataset independiente y revision experta.",
        "por_que_importa": "Amplia el universo de candidatos mas alla de los genes-semilla; el mejor hallazgo puede estar fuera de la lista inicial.",
        "como_cumplirlo": [
            "Correr la co-expresion sobre la semilla.",
            "Ampliar con el barrido genome-wide (descarga opt-in).",
            "Triar la disponibilidad de evidencia publica de cada candidato.",
            "Pasar los candidatos al cribado de seguridad y a refutacion.",
        ],
        "accion_segura": "Ejecutar los pasos de co-expresion y tratar el resultado como hipotesis pendiente de evidencia externa.",
        "botones": [
            {"label": "Ejecutar pasos (co-expresion)", "action": "exec_steps"},
            {"label": "Abrir Atlas Molecular", "action": "open_molecular_atlas"},
            {"label": "Marcar pendiente de evidencia", "action": "mark_hypothesis_pending"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "adversarial_falsifier": {
        "titulo": "Falsificador",
        "etapa_actual": "Etapa 2/4 — De-riesgo (red-team)",
        "tipo_ruta": "Pipeline computacional de refutacion",
        "estado_visual": "Con datos; reusa las señales del modelo APA",
        "que_significa": "Intenta REFUTAR cada hipotesis con pruebas de falsacion y declara cual sobrevive al escrutinio in silico.",
        "que_falta": "Sobrevivir al escrutinio NO es evidencia a favor; falta un 2do dataset independiente y confirmacion externa.",
        "por_que_importa": "Llevar al laboratorio algo que un dato publico ya desmiente es el peor desperdicio; este paso lo evita.",
        "como_cumplirlo": [
            "Correr el re-ranking del modelo APA primero.",
            "Aplicar las pruebas de falsacion (red-team).",
            "Revisar que candidato sobrevive y por que.",
            "Pasar los supervivientes al triage pre-laboratorio.",
        ],
        "accion_segura": "Ejecutar la refutacion y tratar a los supervivientes como hipotesis prioritaria para revision, no como confirmada.",
        "botones": [
            {"label": "Ejecutar pasos (red-team)", "action": "exec_steps"},
            {"label": "Abrir Risk Calibration", "action": "open_risk"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
    "wetlab_readiness": {
        "titulo": "Pre-laboratorio",
        "etapa_actual": "Etapa 3/4 — Triage de evidencia",
        "tipo_ruta": "Pipeline computacional de priorizacion (pregunta, no protocolo)",
        "estado_visual": "Con datos; integra co-expresion + refutacion",
        "que_significa": "Por hipotesis: que evidencia computacional ya existe, que evidencia externa falta y cual es la pregunta mas barata para falsar primero.",
        "que_falta": "Evidencia externa real (2do dataset, IHC de superficie, contraste vs adrenal normal, MS + tipado HLA) y revision experta.",
        "por_que_importa": "Define el orden de costo creciente para no gastar una oportunidad experimental cara en la hipotesis equivocada.",
        "como_cumplirlo": [
            "Correr el triage pre-laboratorio.",
            "Generar el shortlist unificado (semilla + descubrimiento).",
            "Llevar la pregunta mas barata primero al experto adecuado.",
            "Conseguir la evidencia externa antes de cualquier paso caro.",
        ],
        "accion_segura": "Ejecutar el triage y el shortlist; el veredicto maximo es 'necesita evidencia externa', nunca listo para laboratorio.",
        "botones": [
            {"label": "Ejecutar pasos (triage + shortlist)", "action": "exec_steps"},
            {"label": "Generar brief no confidencial", "action": "open_outreach"},
            {"label": "Volver al mapa", "action": "back_to_map"},
        ],
        "has_computational_steps": True,
    },
}

# Etiquetas de boton ES -> EN (compartidas por todas las rutas).
_BTN_EN: dict[str, str] = {
    "Abrir Atlas Molecular": "Open Molecular Atlas",
    "Checklist de blancos comunes": "Common-target checklist",
    "Marcar pendiente de evidencia": "Mark pending evidence",
    "Marcar como hipotesis pendiente": "Mark as pending hypothesis",
    "Volver al mapa": "Back to map",
    "Checklist safety": "Safety checklist",
    "Checklist de revision": "Review checklist",
    "Generar brief no confidencial": "Generate non-confidential brief",
    "Abrir Risk Calibration": "Open Risk Calibration",
    "Abrir Outreach / expertos": "Open Outreach / experts",
    "Ejecutar pasos": "Run steps",
    "Ejecutar pasos (composite)": "Run steps (composite)",
    "Ejecutar pasos (firma)": "Run steps (signature)",
    "Ejecutar pasos (teranostico)": "Run steps (theranostic)",
    "Ejecutar pasos (factory)": "Run steps (factory)",
    "Ejecutar pasos (co-expresion)": "Run steps (co-expression)",
    "Ejecutar pasos (red-team)": "Run steps (red-team)",
    "Ejecutar pasos (triage + shortlist)": "Run steps (triage + shortlist)",
    "Ejecutar pasos (constructor)": "Run steps (constructor)",
    "Ver escalera STOP/GO": "View STOP/GO ladder",
}


def _btn_es_to_en(label: str) -> str:
    return _BTN_EN.get(label, label)


def _with_ladder_button(guidance: dict[str, Any], english: bool) -> dict[str, Any]:
    """Add the STOP/GO ladder action without repeating it in every route dict."""
    out = dict(guidance)
    buttons = [dict(b) for b in guidance.get("botones", [])]
    if not any(b.get("action") == "open_validation_ladder" for b in buttons):
        buttons.append({
            "label": "View STOP/GO ladder" if english else "Ver escalera STOP/GO",
            "action": "open_validation_ladder",
        })
    out["botones"] = buttons
    return out


# Traduccion EN por ruta (solo campos de texto; los botones se traducen via _BTN_EN).
ROUTE_GUIDANCE_EN: dict[str, dict[str, Any]] = {
    "diagnostic_stratification": {
        "titulo": "Accessible stratification (steroid fingerprint)",
        "etapa_actual": "Stage 1/4 - Subtype triage",
        "tipo_ruta": "Hypothesis/literature layer (NOT diagnostic)",
        "estado_visual": "Literature map available; needs local validation",
        "que_significa": "Proposes a low-cost signal (18-oxocortisol by LC-MS/MS in serum/urine) to suggest the APA SUBTYPE where AVS and PET are unavailable. LATAM focus.",
        "que_falta": "A local cohort with known genotype is needed to calibrate the 18-oxocortisol cutoff.",
        "por_que_importa": "In LATAM, AVS and metomidate-PET are barely available; an accessible blood/urine test fills that gap to stratify the patient.",
        "como_cumplirlo": [
            "Review published mutation/subtype -> steroid-fingerprint associations.",
            "Obtain a steroid panel by LC-MS/MS (regional reference lab).",
            "Calibrate the 18-oxocortisol cutoff with a local genotyped cohort.",
            "Record the uncertainty: subtypes overlap; does NOT replace AVS or genotyping.",
        ],
        "accion_segura": "Use only as a hypothesis triage; NOT for clinical decisions. Does NOT replace AVS or genotyping.",
    },
    "neoantigen_catalog": {
        "titulo": "Neoantigen catalog",
        "etapa_actual": "Stage 1/4 - Per-mutation catalog",
        "tipo_ruta": "Local computational pipeline + literature",
        "estado_visual": "Catalog available; sequences from real UniProt; AMBER until MS",
        "que_significa": "Extends the peptide-HLA route to ALL recurrent driver mutations (KCNJ5, CACNA1D, ATP1A1, ATP2B3, ...) and generates peptide windows from real UniProt, not invented.",
        "que_falta": "HLA prediction (NetMHCpan/MHCflurry) is missing and, above all, presentation MS in APA tissue.",
        "por_que_importa": "A neoantigen only works if the patient has THAT mutation; a hotspot panel covers most patients without needing 'all' mutations.",
        "como_cumplirlo": [
            "Catalog recurrent mutations (verify ClinVar/COSMIC).",
            "Fetch the real UniProt sequence and generate windows (mutant_windows).",
            "Predict HLA binding (NetMHCpan/MHCflurry).",
            "Keep AMBER until presentation MS; never invent sequences.",
        ],
        "accion_segura": "Keep each neoantigen in AMBER until MS. Never invent peptide sequences.",
    },
    "molecular_concept_constructor": {
        "titulo": "Molecular concept constructor",
        "etapa_actual": "Stage 3/4 - Abstract constructor",
        "tipo_ruta": "Local computational pipeline (non-actionable)",
        "estado_visual": "Archetypes available; 0 buildable outputs",
        "que_significa": "Turns substance strategies into abstract archetypes: target, modality, safety barrier and external evidence needed.",
        "que_falta": "External evidence is missing for APA vs normal-adrenal contrast and heart/CNS/kidney protection. No structure, SMILES, dose or synthesis is emitted.",
        "por_que_importa": "Prevents the pipeline from stopping at falsification only: it also asks what class of construct would be needed, without jumping to recipes or overclaiming.",
        "como_cumplirlo": [
            "Run the concept constructor.",
            "Review the top 3 AMBER archetypes and the blocked RED strategy.",
            "Cross-check each archetype against HTR4, selectivity, heart/CNS/kidney and normal adrenal.",
            "Use each archetype's cheap question as its falsification criterion.",
        ],
        "accion_segura": "Use as an architecture backlog for expert review; block structures, SMILES, sequences, dose and synthesis.",
    },
    "drug_repurposing_selectivity": {
        "titulo": "Generic repurposing + selectivity",
        "etapa_actual": "Stage 3/4 - Expert-review dossier",
        "tipo_ruta": "Local computational pipeline (non-actionable dossier)",
        "estado_visual": "Dossier available; no GREEN; lab_ready=False",
        "que_significa": "Gathers generic-drug hypotheses (macrolide/KCNJ5, Cav1.3/CACNA1D, metformin/mTOR, niclosamide/Wnt) and runs them through per-organ safety gates (hERG, cortisol/CYP11B1, CNS, normal adrenal). Includes real RDKit triage and a known-scaffold neighborhood.",
        "que_falta": "Real selectivity evidence is missing (mutant-vs-wild-type electrophysiology, cortisol sparing) plus expert review. No docking (smina not installed) and no ultra-large libraries (ZINC/Enamine).",
        "por_que_importa": "Repurposing cheap generics is the most LATAM-accessible path; but no candidate is GREEN or lab-ready, and HTR4 alone is never enough (same receptor in the heart).",
        "como_cumplirlo": [
            "Run the repurposing + selectivity dossier.",
            "Review the per-organ gates (hERG/cortisol/CNS/normal adrenal).",
            "Run the RDKit triage and the known-scaffold neighborhood.",
            "Take the AMBER leads (macrolide/KCNJ5, cinnarizine/Cav1.3) to real literature and expert review.",
        ],
        "accion_segura": "Use as a hypothesis dossier for expert review; block structures, SMILES, dose and synthesis. Never GREEN.",
    },
    "universal_targets": {
        "titulo": "Common targets",
        "etapa_actual": "Stage 1/4 — Exploratory prioritization",
        "tipo_ruta": "Exploratory gate / requires atlas",
        "estado_visual": "Not started / needs atlas or literature data",
        "que_significa": "Looks for common APA traits before depending on a single mutation.",
        "que_falta": "Not enough public/local data to tell common APA traits from normal adrenal.",
        "por_que_importa": "A common target may be more robust than an isolated mutation, but can also raise off-target risk if it is in healthy tissue.",
        "como_cumplirlo": [
            "Look for APA / normal-adrenal molecular atlases (HPA, GTEx, GEO).",
            "Import an expression matrix or curated literature.",
            "Separate the common APA signal from the normal adrenal signal (window).",
            "Record the uncertainty if there is not enough data.",
        ],
        "accion_segura": "Do not run an empty pipeline. Open atlas / checklist and request external evidence.",
    },
    "candidate_factory": {
        "titulo": "Candidate Factory",
        "etapa_actual": "Stage 1/4 - Portfolio normalization",
        "tipo_ruta": "Local computational pipeline",
        "estado_visual": "With data; 0 automatic primary candidates",
        "que_significa": "Integrates already-generated local sources (seed, theranostic portfolio, GSE64957, HPA, GTEx/UniProt and external CSVs) to build comparable hypotheses and abstract reviewable archetypes.",
        "que_falta": "Broader external evidence is missing (MS, IHC/surface protein, a 2nd independent APA dataset and expert review).",
        "por_que_importa": "Avoids asking the same pipeline for more cycles before normalizing the evidence that already exists.",
        "como_cumplirlo": [
            "Refresh GTEx, UniProt, GSE64957 and HPA if data changed.",
            "Regenerate the base theranostic portfolio.",
            "Generate the extended Candidate Factory.",
            "Generate the opt-in aggressive search plan to open new routes and falsify them.",
            "Generate the molecular concept constructor to turn routes into non-actionable archetypes.",
            "Update dynamic_status and review the HTML report.",
        ],
        "accion_segura": "Run the steps in order and use the aggressive plan + constructor only as a review-hypothesis backlog, not lab-ready.",
    },
    "apa_normal_safety_gate": {
        "titulo": "Safety filter",
        "etapa_actual": "Stage 2/4 — Safety gate",
        "tipo_ruta": "Decision gate, not a computational pipeline",
        "estado_visual": "Not started / needs external evidence",
        "que_significa": "Compares the APA signal against normal adrenal tissue to reduce off-target risk.",
        "que_falta": "Comparable APA vs normal-adrenal data and expert/lab review are missing.",
        "por_que_importa": "Safety cannot be inferred from a computational score alone; it needs differential evidence and external review.",
        "como_cumplirlo": [
            "Review expression in normal adrenal tissue (ZG/ZF).",
            "Compare against public atlases or external datasets.",
            "Record any signal shared with healthy tissue.",
            "Send only a non-confidential summary to expert review.",
        ],
        "accion_segura": "Open the safety checklist and keep the route blocked until there is external evidence.",
    },
    "peptide_hla": {
        "titulo": "Peptide-HLA",
        "etapa_actual": "Stage 2/4 — Base route (predicted)",
        "tipo_ruta": "Computational pipeline + evidence block (MS)",
        "estado_visual": "Predicted data; natural presentation NOT demonstrated",
        "que_significa": "Generates peptide-HLA candidates and prioritizes them as hypotheses (binding, processing, structure).",
        "que_falta": "DIRECT evidence of natural presentation by immunopeptidomics (MS) in APA tissue with typed HLA.",
        "por_que_importa": "Most predicted peptides are NOT detected in real assays (Arie Admon feedback); without MS it stays a hypothesis, not a candidate.",
        "como_cumplirlo": [
            "Re-aggregate local metrics (Risk Calibration composite).",
            "Look for APA MS-immunopeptidomics (untargeted -> targeted).",
            "Find a collaborator with quality LC-MS + APA tissue + typed HLA.",
            "Keep AMBER until evidence of natural presentation.",
        ],
        "accion_segura": "Run the local composite and generate a non-confidential brief for MS review. Do NOT declare it confirmed.",
    },
    "apa_immunopeptidome_signature": {
        "titulo": "APA signature",
        "etapa_actual": "Stage 3/4 — Blocked by external evidence",
        "tipo_ruta": "Evidence route / immunopeptidomics",
        "estado_visual": "With data, pending natural APA-HLA evidence",
        "que_significa": "Uses peptide-HLA candidates and atlases to look for a differential APA signature.",
        "que_falta": "Public or local APA-specific immunopeptidomics evidence (natural HLA presentation in APA/CYP11B2+ tissue).",
        "por_que_importa": "Without that evidence the result stays an in-silico hypothesis and must not be communicated as confirmed evidence.",
        "como_cumplirlo": [
            "Run the signature analysis (synthetic/local).",
            "Look for HLA-ligandome / adrenal or APA immunopeptidomics datasets.",
            "Import anonymized evidence if a lab provides it.",
            "Generate a non-confidential brief for MS-immunopeptidomics experts.",
        ],
        "accion_segura": "Import public references if they exist; otherwise generate a non-confidential package and keep everything as a hypothesis.",
    },
    "imaging_tracers": {
        "titulo": "Molecular localization",
        "etapa_actual": "Stage 3/4 — Diagnosis/localization",
        "tipo_ruta": "Modality evaluated in the theranostic engine",
        "estado_visual": "Evaluated as imaging_status per candidate",
        "que_significa": "Evaluates whether a route helps LOCATE APA tissue by imaging (PET/SPECT) with low background.",
        "que_falta": "A surface target with APA vs normal-adrenal contrast and low absolute background; a real radio-labelable ligand.",
        "por_que_importa": "It is the most realistic modality to start with (see before treating), but adrenal background can prevent contrast.",
        "como_cumplirlo": [
            "Recompute the theranostic engine (real data).",
            "Check imaging_status per candidate in the report.",
            "Prioritize APA>>normal contrast + low absolute background.",
            "Confirm the ligand with viable radiochemistry (expert review).",
        ],
        "accion_segura": "Recompute and review imaging_status; send the best imaging hypotheses to expert review.",
    },
    "theranostics": {
        "titulo": "Theranostic route",
        "etapa_actual": "Stage 4/4 — Diagnosis/action integration",
        "tipo_ruta": "Computational pipeline (real data)",
        "estado_visual": "With data; 0 primary candidates (honest)",
        "que_significa": "Integrates surface-target discovery + ligand + safety + modality (imaging/delivery/silencing) + cross-dataset replication (a column flagging discordant ones like CACNA1D/AGTR1).",
        "que_falta": "No target meets strong window + clinical ligand + internalization. In-situ protein (Dim 5) and more datasets are missing.",
        "por_que_importa": "It is the central bet, but the barrier is the APA vs normal-adrenal molecular window and the real actionability of the target.",
        "como_cumplirlo": [
            "Run the 4 steps (GTEx, UniProt, GSE64957, report).",
            "Import Dimension 5 (Gomez-Sanchez in-situ protein) when it arrives.",
            "Add a 2nd APA dataset (geo_apa --gse / import_apa).",
            "Send the diagnosis-first portfolio to expert review.",
        ],
        "accion_segura": "Run steps, open the report and send diagnostic hypotheses to expert review. Do NOT declare a safe candidate.",
    },
    "targeted_delivery": {
        "titulo": "Targeted delivery",
        "etapa_actual": "Stage 4/4 — Delivery (most demanding)",
        "tipo_ruta": "Modality evaluated in the theranostic engine",
        "estado_visual": "Evaluated as delivery_status per candidate",
        "que_significa": "Evaluates whether a target allows directing a payload (does not generate doses or protocols).",
        "que_falta": "Evidence of extracellular domain, internalization, strong ligand; without it it CANNOT be GREEN.",
        "por_que_importa": "Binding the surface is not enough: without internalization or selectivity, delivery fails or is toxic.",
        "como_cumplirlo": [
            "Recompute the theranostic engine.",
            "Check delivery_status (never GREEN without internalization).",
            "Look for internalization / extracellular-domain evidence (expert).",
            "Keep as a hypothesis until experimental evidence.",
        ],
        "accion_segura": "Recompute and review delivery_status; refer to expert review. Do NOT declare delivery viable.",
    },
    "functional_silencing": {
        "titulo": "Functional silencing",
        "etapa_actual": "Stage 4/4 — Conceptual (delivery-dependent)",
        "tipo_ruta": "Modality evaluated in the theranostic engine",
        "estado_visual": "Evaluated as silencing_status per candidate",
        "que_significa": "Conceptual branch: lowering function (siRNA/ASO) first requires specificity and a vehicle.",
        "que_falta": "A surface CO-TARGET to direct the LNP to an intracellular target (e.g. CYP11B2); without it -> liver.",
        "por_que_importa": "Silencing without targeting sends 95% to the liver (hepatotoxicity) and does not reach the APA.",
        "como_cumplirlo": [
            "Recompute the theranostic engine.",
            "Check silencing_status (RED if there is no surface co-target).",
            "Look for a surface transporter/receptor co-expressed in APA.",
            "Keep conceptual until targeting + safety are resolved.",
        ],
        "accion_segura": "Recompute and review silencing_status; document as conceptual. Do NOT generate actionable siRNA/ASO sequences.",
    },
    "experimental_feasibility": {
        "titulo": "Expert review",
        "etapa_actual": "Stage 4/4 — Closing the loop",
        "tipo_ruta": "Decision gate (human/expert)",
        "estado_visual": "Not started / external decision",
        "que_significa": "Summarizes what is missing for a conservative, well-scoped external review.",
        "que_falta": "Define the minimal experimental question and the right expert/collaborator.",
        "por_que_importa": "Closing the loop is human: no candidate advances without expert review and experimental validation.",
        "como_cumplirlo": [
            "Review the NO_LAB_READY_CANDIDATES_REPORT.md report.",
            "Prepare a 2-page non-confidential brief.",
            "List 3-5 concrete questions for the expert.",
            "Contact experts (MS-immunopept / adrenal endocrinology).",
        ],
        "accion_segura": "Open Outreach/Experts and prepare the non-confidential brief.",
    },
    "coexpression_hypothesis": {
        "titulo": "Co-expression (axis)",
        "etapa_actual": "Stage 1/4 — Hypothesis expansion",
        "tipo_ruta": "Computational pipeline (correlation, not presentation)",
        "estado_visual": "With data (GSE64957); genome-wide scan available",
        "que_significa": "Measures which genes co-vary with the CYP11B2 axis in APA and proposes new guilt-by-association hypotheses.",
        "que_falta": "It is correlation, not causality or surface presence; a 2nd independent dataset and expert review are missing.",
        "por_que_importa": "It widens the candidate universe beyond the seed genes; the best finding may be outside the initial list.",
        "como_cumplirlo": [
            "Run the co-expression on the seed.",
            "Extend with the genome-wide scan (opt-in download).",
            "Triage the public-evidence availability of each candidate.",
            "Pass the candidates to safety screening and refutation.",
        ],
        "accion_segura": "Run the co-expression steps and treat the result as a hypothesis pending external evidence.",
    },
    "adversarial_falsifier": {
        "titulo": "Falsifier",
        "etapa_actual": "Stage 2/4 — De-risking (red-team)",
        "tipo_ruta": "Computational refutation pipeline",
        "estado_visual": "With data; reuses the APA model signals",
        "que_significa": "Tries to REFUTE each hypothesis with falsification tests and declares which survives in-silico scrutiny.",
        "que_falta": "Surviving scrutiny is NOT evidence in favor; a 2nd independent dataset and external confirmation are missing.",
        "por_que_importa": "Taking to the lab something a public dataset already disproves is the worst waste; this step avoids it.",
        "como_cumplirlo": [
            "Run the APA model re-ranking first.",
            "Apply the falsification tests (red-team).",
            "Review which candidate survives and why.",
            "Pass the survivors to the pre-lab triage.",
        ],
        "accion_segura": "Run the refutation and treat survivors as a priority hypothesis for review, not as confirmed.",
    },
    "wetlab_readiness": {
        "titulo": "Pre-lab",
        "etapa_actual": "Stage 3/4 — Evidence triage",
        "tipo_ruta": "Computational prioritization pipeline (question, not protocol)",
        "estado_visual": "With data; integrates co-expression + refutation",
        "que_significa": "Per hypothesis: what computational evidence already exists, what external evidence is missing and which is the cheapest question to falsify first.",
        "que_falta": "Real external evidence (2nd dataset, surface IHC, contrast vs normal adrenal, MS + HLA typing) and expert review.",
        "por_que_importa": "It sets the increasing-cost order so as not to spend an expensive experimental opportunity on the wrong hypothesis.",
        "como_cumplirlo": [
            "Run the pre-lab triage.",
            "Generate the unified shortlist (seed + discovery).",
            "Take the cheapest question first to the right expert.",
            "Get the external evidence before any expensive step.",
        ],
        "accion_segura": "Run the triage and the shortlist; the maximum verdict is 'needs external evidence', never ready for the lab.",
    },
}


def get_guidance(route_id: str) -> dict[str, Any]:
    """Guia de una ruta, LOCALIZADA al idioma actual (fallback seguro si no existe)."""
    import gui.i18n as _i18n
    english = _i18n.is_english()
    base = ROUTE_GUIDANCE.get(route_id)
    if base is None:
        fallback = {
            "titulo": route_id,
            "etapa_actual": "—",
            "tipo_ruta": "Route" if english else "Ruta",
            "estado_visual": "—",
            "que_significa": "Exploratory route." if english else "Ruta exploratoria.",
            "que_falta": ("Pending evidence / definition." if english
                          else "Pendiente de evidencia / definicion."),
            "por_que_importa": ("Requires expert review." if english
                                else "Requiere revision experta."),
            "como_cumplirlo": (["Review available evidence.", "Request expert review."]
                               if english else
                               ["Revisar evidencia disponible.", "Pedir revision experta."]),
            "accion_segura": ("Keep as a pending hypothesis." if english
                              else "Mantener como hipotesis pendiente."),
            "botones": [{"label": "Back to map" if english else "Volver al mapa",
                         "action": "back_to_map"}],
            "has_computational_steps": False,
        }
        return _with_ladder_button(fallback, english=english)
    if not english:
        return _with_ladder_button(base, english=False)
    # Idioma EN: mezcla campos de texto EN + botones traducidos por etiqueta.
    en = ROUTE_GUIDANCE_EN.get(route_id, {})
    merged = dict(base)
    for k in ("titulo", "etapa_actual", "tipo_ruta", "estado_visual", "que_significa",
              "que_falta", "por_que_importa", "como_cumplirlo", "accion_segura"):
        if k in en:
            merged[k] = en[k]
    merged["botones"] = [{"label": _btn_es_to_en(b["label"]), "action": b["action"]}
                         for b in base.get("botones", [])]
    return _with_ladder_button(merged, english=True)
