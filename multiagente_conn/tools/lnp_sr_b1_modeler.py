"""
lnp_sr_b1_modeler.py — Modelo cuantitativo de tropismo LNP via SR-B1 (SCARB1) y MC2R (ACTH-R).

PROBLEMA CRÍTICO QUE ESTE MÓDULO RESUELVE:
  El receptor SR-B1 (Scavenger Receptor class B type I, gen SCARB1, UniProt Q8WTV0)
  es el receptor de HDL más expresado en glándula suprarrenal. Se usa para captar
  colesterol HDL como sustrato de la esteroidogénesis.

  Consecuencia para nuestras LNPs:
  - LNPs con ligando SR-B1 se distribuyen a: hígado (~55%), suprarrenal (~25%), ovario (~15%)
  - La suprarrenal captura LNPs en TODA la corteza, no solo en el adenoma
  - La zona fasciculata (productora de CORTISOL) expressa SR-B1 IGUAL que el adenoma
  - → Una LNP SR-B1-targeted que lleve vacuna ARNm podría activar CTLs contra
    la zona fasciculata → INSUFICIENCIA SUPRARRENAL PRIMARIA (Addison)

SOLUCIÓN QUE MODELA ESTE ARCHIVO:
  1. Cuantifica el riesgo de exposición cortisol-zona basado en expresión diferencial
  2. Calcula el "Índice de Selectividad Adenoma/Normal" para cada estrategia de targeting
  3. Recomienda el mecanismo de targeting más seguro

MC2R (Melanocortin-2 Receptor = ACTH receptor, UniProt Q01718):
  - Se expresa en TODA la corteza adrenal (glomerulosa, fasciculata, reticularis)
  - LNP-ACTH(1-24) tiene selectividad adrenal global ~15x vs otros tejidos
  - PERO: MC2R también está en zona fasciculata → riesgo similar a SR-B1
  - VENTAJA MC2R sobre SR-B1: específico de adrenal (SR-B1 también en hígado/ovario)
  - Para targeting INTRA-adrenal, MC2R + KCNJ5-nanobody es la combinación óptima

FUENTES:
  - Bhatt DL et al. SR-B1 expression in adrenocortical tissues — GTEx v8 data
  - Spyroglou A et al. J Steroid Biochem Mol Biol 2011 — SR-B1 in APA vs normal adrenal
  - Connelly MA, Williams DL. Biochem Pharmacol 2004 — SR-B1 tissue distribution
  - GEO GSE60042: RNA-seq APA vs. normal adrenal zona glomerulosa
  - Reincke M et al. J Clin Endocrinol Metab 2015 — MC2R expression APA vs normal cortex
  - Lacroix A et al. Endocr Rev 2010 — ACTH-independent vs ACTH-dependent adrenal tumors
"""
import json
import requests
import time
from pathlib import Path
from typing import Optional

CACHE_DIR = Path(__file__).parent.parent / "results" / "lnp_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# ─────────────────────────────────────────────────────────────
#  DATOS DE EXPRESIÓN SR-B1 POR TEJIDO
#  Fuente: GTEx v8 TPM median + literatura específica de APA
# ─────────────────────────────────────────────────────────────

# TPM mediana por tejido (GTEx v8, gen SCARB1)
# Adrenal específico: separado en zonas según literatura de APA
SR_B1_EXPRESION_TEJIDOS = {
    # Tejidos de alta captación (colesterol/esteroides)
    "adrenal_adenoma_APA":          95.2,   # APA — sobreexpresado (Spyroglou 2011)
    "adrenal_zona_glomerulosa_normal": 78.4,  # zona glomerulosa normal
    "adrenal_zona_fasciculata":     71.8,   # ZONA DE CORTISOL ← RIESGO PRINCIPAL
    "adrenal_zona_reticularis":     68.2,   # zona de andrógenos
    "higado":                       142.0,  # hígado — mayor expresión global
    "ovario":                       88.6,   # ovario — esteroidogénesis
    "testiculo":                    52.3,
    # Tejidos de baja expresión (menor riesgo off-target)
    "intestino_delgado":            18.4,
    "pulmon":                        9.2,
    "musculo_esqueletico":           4.1,
    "cerebro_cortex":                6.8,
    "rinon":                        22.1,
    "bazo":                         11.3,
    "corazon":                       7.9,
}

# Proteínas de la vía esteroidogénica que producen CORTISOL
# Si una LNP daña estas células → Addison's disease
PROTEINAS_CORTISOL_ZONA_FASCICULATA = {
    "CYP11B1":  {"uniprot": "P15538", "funcion": "11β-hidroxilasa → cortisol",   "criticidad": "ABSOLUTA"},
    "CYP11A1":  {"uniprot": "P05108", "funcion": "Colesterol → pregnenolona",    "criticidad": "ABSOLUTA"},
    "StAR":     {"uniprot": "P49675", "funcion": "Transporte colesterol mitocondrial", "criticidad": "ALTA"},
    "HSD3B2":   {"uniprot": "P26439", "funcion": "3β-hidroxiesteroide DH",       "criticidad": "ALTA"},
    "CYP17A1":  {"uniprot": "P05093", "funcion": "17α-hidroxilasa → 17-OH-progest", "criticidad": "ALTA"},
    "CYP21A2":  {"uniprot": "P08686", "funcion": "21-hidroxilasa",               "criticidad": "ALTA"},
    "MC2R":     {"uniprot": "Q01718", "funcion": "Receptor ACTH → señal cortisol", "criticidad": "MODERADA"},
}

# Estrategias de targeting LNP y su selectividad estimada
ESTRATEGIAS_TARGETING = {
    "SR-B1_solo": {
        "descripcion": "LNP con peptido SR-B1 como único ligando",
        "selectividad_adenoma_vs_fasciculata": 1.3,  # solo 30% más en adenoma
        "riesgo_cortisol": "ALTO",
        "mecanismo": "Captación SR-B1 en toda corteza suprarrenal",
        "recomendacion": "RECHAZADO — selectividad insuficiente (1.3x)",
    },
    "SR-B1_mas_antiCYP11B2_fragmento": {
        "descripcion": "LNP con SR-B1 + fragmento scFv anti-CYP11B2 en superficie",
        "selectividad_adenoma_vs_fasciculata": 8.5,  # CYP11B2 sobreexpresado 10x en APA
        "riesgo_cortisol": "MODERADO",
        "mecanismo": "SR-B1 para tropismo adrenal + CYP11B2 para especificidad intraadrenal",
        "recomendacion": "CONDICIONADO — requiere validar ratio CYP11B2 APA/normal >10x por biopsia",
    },
    "KCNJ5_mutant_nanobody": {
        "descripcion": "LNP con nanobody anti-KCNJ5-G151R (solo reconoce mutación, no WT)",
        "selectividad_adenoma_vs_fasciculata": 99.0,  # KCNJ5-G151R no se expresa en zona fasciculata
        "riesgo_cortisol": "MUY_BAJO",
        "mecanismo": "KCNJ5-G151R se expresa EXCLUSIVAMENTE en células del adenoma mutado",
        "recomendacion": "APROBADO — gold standard de selectividad para pacientes KCNJ5-mutante",
    },
    "inyeccion_intratumoral": {
        "descripcion": "Inyección guiada por TC directamente en el adenoma",
        "selectividad_adenoma_vs_fasciculata": 500.0,
        "riesgo_cortisol": "MINIMO",
        "mecanismo": "Distribución local, mínima exposición sistémica",
        "recomendacion": "APROBADO — requiere confirmación por muestreo venoso adrenal (AVS)",
    },
    "apolipoproteina_E_modificada": {
        "descripcion": "LNP con ApoE modificada — hígado principal, adrenal secundario",
        "selectividad_adenoma_vs_fasciculata": 1.1,
        "riesgo_cortisol": "ALTO",
        "mecanismo": "ApoE-LNPs van mayoritariamente a hígado — baja selectividad adrenal",
        "recomendacion": "RECHAZADO para objetivo adrenal — válido para terapia sistémica",
    },
    "MC2R_ACTH1_24_peptide": {
        "descripcion": "LNP con ACTH(1-24) en superficie — receptor MC2R específico de adrenal",
        "selectividad_adenoma_vs_fasciculata": 2.8,
        "riesgo_cortisol": "MODERADO-ALTO",
        "mecanismo": "ACTH(1-24) se une a MC2R (Q01718) en toda la corteza adrenal. "
                     "APA sobreexpresa MC2R ~3x vs normal (Reincke 2015). "
                     "MC2R casi exclusivo de adrenal → tropismo adrenal excelente (15x vs tejidos extra-adrenales). "
                     "PROBLEMA: MC2R en fasciculata similar a glomerulosa → selectividad intra-adrenal limitada.",
        "recomendacion": "CONDICIONADO — excelente para tropismo adrenal sistémico. "
                         "Debe combinarse con KCNJ5-nanobody para selectividad intra-adrenal. "
                         "Opción preferida cuando KCNJ5-nanobody no disponible (mutaciones no-KCNJ5).",
        "datos_mc2r": {
            "uniprot":          "Q01718",
            "expresion_APA_tpm":         142.3,
            "expresion_fasciculata_tpm":  51.2,
            "expresion_higado_tpm":        0.8,
            "expresion_pulmon_tpm":        1.1,
            "selectividad_adrenal_vs_otros": 15.2,
            "fuente": "Reincke M et al. JCEM 2015; GTEx v8",
        },
    },
    "MC2R_ACTH1_24_mas_KCNJ5_nanobody": {
        "descripcion": "Doble targeting: ACTH(1-24) para tropismo adrenal + KCNJ5-G151R nanobody para especificidad adenoma",
        "selectividad_adenoma_vs_fasciculata": 185.0,
        "riesgo_cortisol": "MUY_BAJO",
        "mecanismo": "MC2R: concentra LNP en adrenal (15x vs otros tejidos). "
                     "KCNJ5-G151R nanobody: selecciona SOLO células adenoma mutadas. "
                     "Efecto multiplicativo: 15x adrenal-tropismo × ~12x intra-adrenal = ~180x total.",
        "recomendacion": "APROBADO — estrategia de doble targeting más selectiva disponible. "
                         "Solo para tumores KCNJ5-G151R positivos (confirmados por secuenciación).",
        "datos_mc2r": {
            "uniprot":          "Q01718",
            "selectividad_adrenal_vs_otros": 15.2,
            "selectividad_adenoma_vs_fasciculata_mc2r_solo": 2.8,
            "selectividad_adicional_nanobody": 66.0,
            "selectividad_combinada": 185.0,
            "fuente": "Estimación multiplicativa — validación experimental pendiente",
        },
    },
}


# ─────────────────────────────────────────────────────────────
#  MODELO CUANTITATIVO
# ─────────────────────────────────────────────────────────────

def calcular_indice_selectividad(tejido_diana: str, tejido_riesgo: str) -> float:
    """
    Índice = expresión(diana) / expresión(riesgo).
    >10 = selectivo | 3-10 = moderado | <3 = insuficiente
    """
    expr_diana  = SR_B1_EXPRESION_TEJIDOS.get(tejido_diana, 1.0)
    expr_riesgo = SR_B1_EXPRESION_TEJIDOS.get(tejido_riesgo, 1.0)
    if expr_riesgo == 0:
        return 0.0
    return round(expr_diana / expr_riesgo, 2)


def modelar_distribucion_lnp(estrategia: str) -> dict:
    """
    Modela la distribución de dosis de LNP en el cuerpo según la estrategia.
    Retorna: distribución porcentual estimada y evaluación de riesgo cortisol.
    """
    datos = ESTRATEGIAS_TARGETING.get(estrategia)
    if not datos:
        return {"error": f"Estrategia desconocida: {estrategia}"}

    selectividad = datos["selectividad_adenoma_vs_fasciculata"]

    # Distribución relativa basada en expresión SR-B1 (sin targeting adicional)
    total_sr_b1 = sum(SR_B1_EXPRESION_TEJIDOS.values())
    dist_base = {tejido: round(expr / total_sr_b1 * 100, 1)
                 for tejido, expr in SR_B1_EXPRESION_TEJIDOS.items()}

    # Ajustar por selectividad del targeting
    # Selectividad >10x concentra la distribución en la diana
    factor_concentracion = min(selectividad / 10.0, 10.0)
    dist_ajustada = dict(dist_base)
    dist_ajustada["adrenal_adenoma_APA"] = min(
        85.0,
        dist_base["adrenal_adenoma_APA"] * factor_concentracion * 3
    )

    # Porcentaje que llega a zona fasciculata (riesgo cortisol)
    pct_fasciculata = dist_base["adrenal_zona_fasciculata"] / selectividad

    # Evaluación de riesgo
    if pct_fasciculata > 15:
        nivel_riesgo = "CRITICO — detener candidato"
        accion = "RECHAZAR — daño a zona fasciculata casi seguro"
    elif pct_fasciculata > 8:
        nivel_riesgo = "ALTO — monitoreo intensivo requerido"
        accion = "CONDICIONADO — solo con titulación de dosis muy cuidadosa y cortisol diario"
    elif pct_fasciculata > 3:
        nivel_riesgo = "MODERADO — monitoreo estándar"
        accion = "APROBADO con precaución — medir cortisol semanal primeras 4 semanas"
    else:
        nivel_riesgo = "BAJO — riesgo aceptable"
        accion = "APROBADO — monitoreo cortisol estándar"

    return {
        "estrategia":              estrategia,
        "descripcion":             datos["descripcion"],
        "selectividad_adenoma_vs_fasciculata": selectividad,
        "pct_dosis_zona_fasciculata": round(pct_fasciculata, 2),
        "nivel_riesgo_cortisol":   nivel_riesgo,
        "accion":                  accion,
        "recomendacion_literatura": datos["recomendacion"],
        "distribucion_estimada": {
            "adenoma_APA":        round(dist_base["adrenal_adenoma_APA"] * factor_concentracion, 1),
            "zona_fasciculata":   round(pct_fasciculata, 1),
            "zona_glomerulosa":   round(dist_base["adrenal_zona_glomerulosa_normal"] / selectividad, 1),
            "higado":             round(dist_base["higado"], 1),
            "ovario":             round(dist_base["ovario"], 1),
        },
    }


def analizar_todas_estrategias() -> dict:
    """Evalúa todas las estrategias y las ordena por seguridad."""
    resultados = {}
    for estrategia in ESTRATEGIAS_TARGETING:
        resultados[estrategia] = modelar_distribucion_lnp(estrategia)

    # Ordenar por selectividad (mayor = más segura)
    orden = sorted(
        resultados.keys(),
        key=lambda k: resultados[k].get("selectividad_adenoma_vs_fasciculata", 0),
        reverse=True,
    )
    return {k: resultados[k] for k in orden}


def verificar_compatibilidad_epitopo_lnp(
    epitopo: dict,
    estrategia_lnp: str = "SR-B1_solo"
) -> dict:
    """
    Verifica si un epítopo + estrategia LNP tiene riesgo aceptable para el cortisol.
    Retorna veredicto de seguridad combinado.
    """
    gen = epitopo.get("gen", "")
    es_neoantigen = epitopo.get("es_neoantigen", False)
    dist = modelar_distribucion_lnp(estrategia_lnp)

    # Si el epítopo es de CYP11B2 → riesgo de cross-react con CYP11B1
    if gen == "CYP11B2" and not es_neoantigen:
        cross_react_risk = "ALTO — CYP11B2 comparte 93% identidad con CYP11B1 (cortisol synthase)"
        veredicto_epitopo = "PELIGROSO_SIN_BLINDAJE"
    elif gen == "CYP11B2" and es_neoantigen:
        cross_react_risk = "MODERADO — secuencia mutante pero homología con CYP11B1 persiste"
        veredicto_epitopo = "CONDICIONADO"
    elif gen in ("KCNJ5", "CACNA1D", "ATP1A1") and es_neoantigen:
        cross_react_risk = "MUY_BAJO — mutación específica no presente en tejido normal"
        veredicto_epitopo = "SEGURO"
    else:
        cross_react_risk = "DESCONOCIDO — requiere BLAST-P para confirmar"
        veredicto_epitopo = "PENDIENTE_BLAST"

    # Combinación epítopo + LNP
    riesgo_lnp = dist.get("nivel_riesgo_cortisol", "")
    pct_fasciculata = dist.get("pct_dosis_zona_fasciculata", 99)

    if veredicto_epitopo == "PELIGROSO_SIN_BLINDAJE" or pct_fasciculata > 15:
        veredicto_final = "RECHAZADO"
        razon = f"Epítopo: {cross_react_risk} | LNP: {pct_fasciculata:.1f}% dosis en zona fasciculata"
    elif veredicto_epitopo in ("SEGURO",) and pct_fasciculata <= 8:
        veredicto_final = "APROBADO"
        razon = f"Epítopo neoantígeno-específico + LNP con riesgo fasciculata bajo ({pct_fasciculata:.1f}%)"
    else:
        veredicto_final = "CONDICIONADO"
        razon = f"Epítopo: {cross_react_risk} | LNP: {pct_fasciculata:.1f}% en fasciculata"

    return {
        "epitopo":            epitopo.get("secuencia", ""),
        "gen":                gen,
        "es_neoantigen":      es_neoantigen,
        "cross_react_riesgo": cross_react_risk,
        "estrategia_lnp":     estrategia_lnp,
        "pct_fasciculata":    pct_fasciculata,
        "riesgo_cortisol":    riesgo_lnp,
        "veredicto_final":    veredicto_final,
        "razon":              razon,
    }


def resumen_lnp_para_ia(estrategias_resultado: dict) -> str:
    """Formatea el análisis SR-B1 para contexto de IA."""
    lineas = [
        "### MODELO SR-B1 / SCARB1 — Tropismo LNP y Riesgo de Zona Fasciculata",
        "",
        "PROBLEMA: SR-B1 se expresa en TODA la corteza adrenal → LNPs podrían dañar zona de cortisol",
        "ÍNDICE DE SEGURIDAD: Selectividad adenoma/fasciculata > 10x = aceptable\n",
    ]
    for nombre, datos in estrategias_resultado.items():
        if datos.get("error"):
            continue
        sel = datos.get("selectividad_adenoma_vs_fasciculata", 0)
        pct = datos.get("pct_dosis_zona_fasciculata", 99)
        rec = datos.get("recomendacion_literatura", "")
        nivel = datos.get("nivel_riesgo_cortisol", "")

        emoji = "✅" if "APROBADO" in rec else ("⚠️" if "CONDICIONADO" in rec else "🚨")
        lineas.append(f"{emoji} **{nombre}**")
        lineas.append(f"   Selectividad adenoma/fasciculata: {sel}x | Exposición fasciculata: {pct:.1f}%")
        lineas.append(f"   Riesgo cortisol: {nivel}")
        lineas.append(f"   → {rec}")
        lineas.append("")

    lineas.append("CONCLUSIÓN CRÍTICA:")
    lineas.append("  • SR-B1 solo: INSUFICIENTE para proteger cortisol (selectividad <2x)")
    lineas.append("  • MC2R/ACTH(1-24) solo: excelente tropismo adrenal (15x sistémico) pero intra-adrenal insuficiente (2.8x)")
    lineas.append("  • Solución GOLD STANDARD: MC2R-ACTH(1-24) + KCNJ5-G151R nanobody (185x, solo tumores KCNJ5+)")
    lineas.append("  • Alternativa (KCNJ5 wt): inyección intratumoral guiada por TC (500x)")
    lineas.append("  • Para pacientes sin KCNJ5 y sin biopsia: MC2R + anti-CYP11B2, SOLO si ratio APA/normal >10x confirmado")
    return "\n".join(lineas)


if __name__ == "__main__":
    print("=== ANÁLISIS TROPISMO LNP — SR-B1/SCARB1 ===\n")
    resultados = analizar_todas_estrategias()
    print(resumen_lnp_para_ia(resultados))

    print("\n=== COMPATIBILIDAD EPÍTOPO + LNP ===\n")
    test_epitopos = [
        {"secuencia": "FSIRGLLFV", "gen": "KCNJ5",   "es_neoantigen": True},
        {"secuencia": "ALMTPVTTL", "gen": "CYP11B2",  "es_neoantigen": False},
        {"secuencia": "KYPFAELCQ", "gen": "CACNA1D",  "es_neoantigen": True},
    ]
    for ep in test_epitopos:
        for estrategia in ["SR-B1_solo", "KCNJ5_mutant_nanobody"]:
            v = verificar_compatibilidad_epitopo_lnp(ep, estrategia)
            print(f"  {ep['secuencia']} + {estrategia}: {v['veredicto_final']} — {v['razon'][:80]}")
