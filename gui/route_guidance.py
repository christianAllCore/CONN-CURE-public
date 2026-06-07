"""route_guidance.py — Guia ACCIONABLE por ruta del Mapa APA v2.

Cada ruta explica: etapa, que significa, que falta, POR QUE importa, COMO
cumplirlo (pasos), accion segura y botones. Asi ninguna ruta es un callejon
sin salida (incluso las que no tienen pipeline computacional muestran un
checklist y a quien pedir evidencia).

Lenguaje conservador (regla del proyecto): hipotesis in silico, pendiente de
evidencia, requiere validacion experimental / revision experta. NO afirma cura,
tratamiento, validado ni terapia.

`botones` usa claves de accion que `discovery_map_panel` despacha:
  exec_steps | open_molecular_atlas | open_risk | open_outreach |
  open_checklist | mark_hypothesis_pending | back_to_map
"""
from __future__ import annotations
from typing import Any

ROUTE_GUIDANCE: dict[str, dict[str, Any]] = {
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
        "que_significa": "Integra descubrimiento de blanco de superficie + ligando + safety + modalidad (imagen/entrega/silencing).",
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
}


def get_guidance(route_id: str) -> dict[str, Any]:
    """Devuelve la guia de una ruta (o un fallback seguro si no esta definida)."""
    g = ROUTE_GUIDANCE.get(route_id)
    if g:
        return g
    return {
        "titulo": route_id,
        "etapa_actual": "—",
        "tipo_ruta": "Ruta",
        "estado_visual": "—",
        "que_significa": "Ruta exploratoria.",
        "que_falta": "Pendiente de evidencia / definicion.",
        "por_que_importa": "Requiere revision experta.",
        "como_cumplirlo": ["Revisar evidencia disponible.",
                           "Pedir revision experta."],
        "accion_segura": "Mantener como hipotesis pendiente.",
        "botones": [{"label": "Volver al mapa", "action": "back_to_map"}],
        "has_computational_steps": route_id in (),
    }
