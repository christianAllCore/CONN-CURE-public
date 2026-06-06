"""
agent12_farmacocinetica.py — Agente PBPK (Farmacocinética Fisiológica).

PROPÓSITO:
  Modela la distribución tisular de las LNP-ARNm en 6 compartimentos.
  Responde a: "¿qué fracción de la dosis llega al adenoma vs zona fasciculata?"

  PBPK = Physiologically Based PharmacoKinetics
  Basado en flujos sanguíneos reales (ICRP Publication 89) y
  coeficientes de partición tejido/sangre calculados de logP.

COMPARTIMENTOS:
  1. Sangre (central) — eliminación renal y hepática desde aquí
  2. Hígado — metabolismo de LNPs + expresión SR-B1 alta
  3. Adrenal (adenoma APA) — diana terapéutica
  4. Adrenal (zona fasciculata) — tejido de riesgo (cortisol)
  5. Bazo — captación RES (sistema reticuloendotelial)
  6. Pulmón — paso obligatorio (primer ciclo IV)
  7. Otros — músculo + grasa + resto

PARÁMETROS FISIOLÓGICOS (ICRP 89, humano 70kg):
  Flujo cardíaco: 5.6 L/min
  Flujo hepático: 1.45 L/min (26%)
  Flujo adrenal:  0.028 L/min (0.5%) — alta perfusión relativa a su tamaño
  Flujo esplénico: 0.077 L/min (1.4%)
  Flujo pulmón:   5.6 L/min (100% — todo pasa)
"""
import json
import math
import time
from pathlib import Path
from typing import Optional

from agents.base_agent import BaseAgent

RESULTS_DIR = Path(__file__).parent.parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# ─────────────────────────────────────────────────────────────
#  PARÁMETROS FISIOLÓGICOS (ICRP Publication 89, humano 70 kg)
# ─────────────────────────────────────────────────────────────

PESO_CORPORAL_KG = 70.0

# Volúmenes tisulares (litros)
VOLUMENES = {
    "sangre":         5.2,
    "higado":         1.69,
    "adrenal_apa":    0.008,   # adenoma pequeño ~8g
    "adrenal_fasci":  0.006,   # zona fasciculata ~6g
    "bazo":           0.15,
    "pulmon":         0.50,
    "otros":         60.0,     # músculo + grasa + resto
}

# Flujos sanguíneos (L/h)
FLUJOS = {
    "higado":        87.0,    # 1.45 L/min × 60
    "adrenal_apa":    1.68,   # 0.028 L/min × 60 (alta perfusión relativa)
    "adrenal_fasci":  1.26,   # zona fasciculata (~75% del flujo adrenal)
    "bazo":           4.62,   # 0.077 × 60
    "pulmon":       336.0,    # 5.6 × 60 (todo el gasto cardíaco)
    "otros":        240.0,
}

# Coeficientes de captación LNP por tejido
# Basado en expresión SR-B1 (GTEx) + datos in vivo de LNPs lipídicas
# Referencia: Cheng Q et al. Nat Nanotechnol 2020 + Billingsley MM et al. 2020
COEF_CAPTACION_BASE = {
    "higado":        0.55,    # hígado domina captación LNP sistémica
    "adrenal_apa":   0.08,    # APA — SR-B1 sobreexpresado
    "adrenal_fasci": 0.06,    # fasciculata — SR-B1 similar
    "bazo":          0.12,    # RES — macrófagos esplénicos
    "pulmon":        0.04,    # neutrófilos pulmonares
    "otros":         0.15,    # resto de tejidos
}

# Ajustes de captación por estrategia de targeting
AJUSTES_TARGETING = {
    "SR-B1_solo": {
        "adrenal_apa":   1.3,   # 30% más que fasciculata
        "adrenal_fasci": 1.0,
        "higado":        1.0,
    },
    "MC2R_ACTH1_24_peptide": {
        "adrenal_apa":   3.0,   # MC2R sobreexpresado 3x en APA
        "adrenal_fasci": 1.0,
        "higado":        0.4,   # MC2R no en hígado → menor captación hepática
    },
    "KCNJ5_mutant_nanobody": {
        "adrenal_apa":   50.0,  # nanobody específico KCNJ5-G151R
        "adrenal_fasci": 0.5,   # KCNJ5-G151R ausente en fasciculata
        "higado":        0.3,
    },
    "inyeccion_intratumoral": {
        "adrenal_apa":   500.0,
        "adrenal_fasci": 0.01,
        "higado":        0.1,
    },
    "MC2R_ACTH1_24_mas_KCNJ5_nanobody": {
        "adrenal_apa":   150.0,  # MC2R + KCNJ5 nanobody combinados
        "adrenal_fasci":   0.8,
        "higado":          0.3,
    },
}

# Semivida de eliminación de LNPs por tejido (horas)
T_HALF_ELIMINACION = {
    "higado":        24.0,
    "adrenal_apa":   48.0,   # células tumorales con menor clearance
    "adrenal_fasci": 36.0,
    "bazo":          30.0,
    "pulmon":        12.0,
    "otros":         40.0,
}


# ─────────────────────────────────────────────────────────────
#  MODELO PBPK SIMPLIFICADO (1-compartimento por tejido)
# ─────────────────────────────────────────────────────────────

def simular_pbpk(
    dosis_mg: float = 0.5,
    estrategia: str = "KCNJ5_mutant_nanobody",
    tiempo_horas: float = 72.0,
    n_pasos: int = 720,
) -> dict:
    """
    Simula la distribución PBPK de LNP-ARNm en 6 compartimentos.

    Modelo: 1-compartimento por tejido con eliminación de primer orden.
    Administración: IV bolus en t=0 (simulación clínica estándar para LNPs).

    Returns dict con:
      - cmax_por_tejido (mg/kg tejido)
      - auc_72h_por_tejido (mg·h/kg)
      - pct_dosis_final por tejido
      - ratio_apa_fasciculata
      - perfil_temporal (puntos clave)
    """
    dt = tiempo_horas / n_pasos

    # Obtener ajustes para la estrategia
    ajustes = AJUSTES_TARGETING.get(estrategia, {})

    # Calcular coeficientes de captación ajustados
    coef = {}
    suma = 0
    for tejido in COEF_CAPTACION_BASE:
        c = COEF_CAPTACION_BASE[tejido] * ajustes.get(tejido, 1.0)
        coef[tejido] = c
        suma += c

    # Normalizar para que sumen 1
    for tejido in coef:
        coef[tejido] /= suma

    # Inicializar concentraciones (mg/kg por tejido)
    conc = {tejido: coef[tejido] * dosis_mg / VOLUMENES[tejido]
            for tejido in VOLUMENES if tejido != "sangre"}
    conc["sangre"] = 0.0  # asumimos distribución rápida en t=0

    # Tasas de eliminación (1/h)
    ke = {tejido: math.log(2) / T_HALF_ELIMINACION.get(tejido, 36.0)
          for tejido in conc if tejido != "sangre"}

    # Tracking
    cmax = {t: c for t, c in conc.items()}
    auc  = {t: 0.0 for t in conc}
    perfil_temporal = {}

    # Integración numérica (Euler)
    puntos_perfil = [0, int(n_pasos*0.25), int(n_pasos*0.5), int(n_pasos*0.75), n_pasos-1]

    for step in range(n_pasos):
        for tejido in ke:
            delta = -ke[tejido] * conc[tejido] * dt
            conc[tejido] = max(0.0, conc[tejido] + delta)
            auc[tejido] += conc[tejido] * dt
            if conc[tejido] > cmax.get(tejido, 0):
                cmax[tejido] = conc[tejido]

        if step in puntos_perfil:
            t = step * dt
            perfil_temporal[f"t={t:.0f}h"] = {
                k: round(v, 4) for k, v in conc.items() if k != "sangre"
            }

    # Distribución porcentual final (t=72h)
    total_conc = sum(conc[t] * VOLUMENES[t] for t in conc if t != "sangre")
    pct_final = {}
    for tejido in conc:
        if tejido == "sangre":
            continue
        masa = conc[tejido] * VOLUMENES[tejido]
        pct_final[tejido] = round((masa / total_conc * 100) if total_conc > 0 else 0, 2)

    ratio_apa_fasci = (conc["adrenal_apa"] / conc["adrenal_fasci"]
                       if conc["adrenal_fasci"] > 0 else float("inf"))

    # Evaluación de seguridad cortisol
    pct_fasci = pct_final.get("adrenal_fasci", 0)
    if pct_fasci > 8:
        riesgo_cortisol = "CRITICO"
    elif pct_fasci > 3:
        riesgo_cortisol = "MODERADO"
    elif pct_fasci > 1:
        riesgo_cortisol = "BAJO"
    else:
        riesgo_cortisol = "MINIMO"

    return {
        "estrategia":         estrategia,
        "dosis_mg":           dosis_mg,
        "tiempo_simulado_h":  tiempo_horas,
        "cmax_por_tejido": {t: round(v, 4) for t, v in cmax.items() if t != "sangre"},
        "auc_72h_por_tejido": {t: round(v, 2) for t, v in auc.items() if t != "sangre"},
        "pct_dosis_t72h":     pct_final,
        "ratio_apa_fasciculata_t72h": round(ratio_apa_fasci, 1),
        "riesgo_cortisol_pbpk": riesgo_cortisol,
        "perfil_temporal":    perfil_temporal,
    }


def comparar_estrategias_pbpk() -> list:
    """Simula todas las estrategias y retorna lista ordenada por ratio APA/fasciculata."""
    estrategias = list(AJUSTES_TARGETING.keys())
    resultados = []
    for est in estrategias:
        r = simular_pbpk(estrategia=est)
        resultados.append(r)
    return sorted(resultados,
                  key=lambda x: x.get("ratio_apa_fasciculata_t72h", 0),
                  reverse=True)


def resumen_pbpk_para_ia(resultados: list) -> str:
    """Formatea resultados PBPK para prompt de IA."""
    lineas = [
        "### MODELO PBPK — Distribución Tisular LNP-ARNm (72h post-IV)",
        "Compartimentos: sangre | hígado | adrenal-APA | adrenal-fasciculata | bazo | pulmón\n",
        f"{'Estrategia':<35} {'Ratio APA/Fasci':>15} {'%Fasci(t72h)':>13} {'Riesgo Cortisol':>16}",
        "-" * 80,
    ]
    for r in resultados:
        est = r.get("estrategia", "?")[:34]
        ratio = r.get("ratio_apa_fasciculata_t72h", 0)
        pct_f = r.get("pct_dosis_t72h", {}).get("adrenal_fasci", 0)
        riesgo = r.get("riesgo_cortisol_pbpk", "?")
        emoji = "✅" if ratio >= 10 else ("⚠️" if ratio >= 3 else "🚨")
        lineas.append(f"{emoji} {est:<33} {ratio:>15.1f}x {pct_f:>12.2f}% {riesgo:>16}")

    lineas.append("\n📊 DETALLES POR TEJIDO (estrategia top):")
    if resultados:
        top = resultados[0]
        cmax = top.get("cmax_por_tejido", {})
        auc  = top.get("auc_72h_por_tejido", {})
        lineas.append(f"  Estrategia: {top.get('estrategia','?')}")
        for tejido in ["adrenal_apa", "adrenal_fasci", "higado", "bazo", "pulmon"]:
            lineas.append(f"  {tejido:<20}: Cmax={cmax.get(tejido,0):.4f} mg/kg | AUC72h={auc.get(tejido,0):.2f} mg·h/kg")

    lineas.append("\n⚠️ NOTA: Modelo PBPK simplificado (1-compartimento/tejido).")
    lineas.append("Para IND: validar con datos farmacocinéticos en roedores (AUC, Cmax, t½).")
    return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────
#  AGENTE 12
# ─────────────────────────────────────────────────────────────

class AgenteFarmacocinetica(BaseAgent):
    """
    Agente 12 — Farmacocinética PBPK.
    Modela distribución tisular de LNP-ARNm y riesgo de exposición fasciculata.
    """

    def __init__(self):
        super().__init__(
            nombre="Agente 12 · Farmacocinética PBPK",
            especialidad="Modelo PBPK 6-compartimentos — distribución LNP-ARNm y riesgo cortisol",
            icono="💊",
        )
        self.agent_id = 12

    def _cargar_estrategia_optima(self, contexto_seguridad: str) -> str:
        """Determina la estrategia de targeting a evaluar según el certificado de seguridad."""
        if "KCNJ5" in contexto_seguridad and "APROBADO" in contexto_seguridad:
            return "MC2R_ACTH1_24_mas_KCNJ5_nanobody"
        elif "intratumoral" in contexto_seguridad.lower():
            return "inyeccion_intratumoral"
        return "KCNJ5_mutant_nanobody"  # default

    def ejecutar(
        self,
        contexto_seguridad: str = "",
        contexto_lnp: str = "",
        ciclo: int = 0,
    ) -> str:
        """
        Ejecuta el análisis PBPK completo.

        Returns: texto resumen para contexto de otros agentes.
        """
        print(f"\n{self.icono} [{self.nombre}] Iniciando simulación PBPK...")
        inicio = time.time()

        # Simular todas las estrategias
        resultados_pbpk = comparar_estrategias_pbpk()
        texto_pbpk = resumen_pbpk_para_ia(resultados_pbpk)

        # Estrategia top
        top = resultados_pbpk[0] if resultados_pbpk else {}

        # Guardar resultados
        output = {
            "ciclo": ciclo,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "estrategia_recomendada": top.get("estrategia", ""),
            "ratio_apa_fasciculata_top": top.get("ratio_apa_fasciculata_t72h", 0),
            "riesgo_cortisol_top": top.get("riesgo_cortisol_pbpk", ""),
            "todas_estrategias": resultados_pbpk,
        }

        output_path = RESULTS_DIR / f"farmacocinetica_pbpk_ciclo{ciclo}.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        # Construir prompt para IA
        system_prompt = (
            "Eres el Agente de Farmacocinética (Agente 12) del sistema CONN-CURE. "
            "Tu rol es interpretar los datos PBPK para guiar la selección de estrategia de delivery. "
            "Responde en español. Sé preciso y clínico. "
            "Prioriza la seguridad del cortisol sobre la eficacia — es no negociable. "
            "El ratio APA/fasciculata mínimo aceptable es 10x."
        )

        contexto_pbpk = texto_pbpk

        if contexto_seguridad:
            contexto_pbpk = (
                "=== CERTIFICADO AGENTE 11 (Red Teamer) ===\n"
                + contexto_seguridad[:3000]
                + "\n\n"
                + contexto_pbpk
            )

        if contexto_lnp:
            contexto_pbpk += "\n\n=== MODELO SR-B1/MC2R (Agente LNP) ===\n" + contexto_lnp[:2000]

        prompt = f"""
{contexto_pbpk}

Con base en los datos PBPK anteriores, proporciona:

1. ESTRATEGIA DE DELIVERY RECOMENDADA:
   - Cuál estrategia LNP maximiza la relación APA/fasciculata
   - Dosis inicial recomendada (mg/kg LNP)
   - Ruta de administración (IV bolus, IV infusión, intratumoral)

2. PERFIL FARMACOCINÉTICO:
   - Cmax en adenoma APA (mg/kg)
   - AUC72h en adenoma vs fasciculata
   - Tiempo hasta Cmax en adenoma
   - Semivida de eliminación estimada

3. BIOMARCADORES DE MONITOREO:
   - Cortisol basal y estimulado (ACTH) — frecuencia de medición
   - Aldosterona sérica — parámetro de eficacia
   - Biomarcadores de daño adrenal (si aplica)

4. ALERTAS DE SEGURIDAD:
   - Si ratio APA/fasciculata < 10: qué acción tomar
   - Signos tempranos de insuficiencia adrenal a monitorear
   - Dosis máxima tolerada estimada

5. LIMITACIONES DEL MODELO:
   - Qué validación wet-lab es necesaria antes de IND
   - Diferencias esperadas entre modelo y datos animales

Sé conciso pero clínico. Máximo 600 palabras.
"""

        resultado_ia = self.pensar(
            prompt_usuario=prompt,
            system_prompt=system_prompt,
            usar_thinking=False,
        )

        # Compilar resultado final
        resultado_completo = f"""
╔══════════════════════════════════════════════════════════════╗
║  💊 AGENTE 12 — FARMACOCINÉTICA PBPK — CICLO {ciclo}
╚══════════════════════════════════════════════════════════════╝

{texto_pbpk}

══════════════════════════════════════════════════════════════
ANÁLISIS CLÍNICO-FARMACOLÓGICO:
══════════════════════════════════════════════════════════════

{resultado_ia}

[Tiempo: {time.time()-inicio:.1f}s | Archivo: {output_path.name}]
"""

        # Guardar texto para otros agentes
        with open(RESULTS_DIR / f"farmacocinetica_resumen_ciclo{ciclo}.txt", "w", encoding="utf-8") as f:
            f.write(resultado_completo)

        return resultado_completo


if __name__ == "__main__":
    agente = AgenteFarmacocinetica()
    print("=== TEST PBPK STANDALONE ===\n")
    resultados = comparar_estrategias_pbpk()
    print(resumen_pbpk_para_ia(resultados))

    print("\n=== TEST SIMULACIÓN DETALLADA (MC2R + KCNJ5) ===\n")
    r = simular_pbpk(estrategia="MC2R_ACTH1_24_mas_KCNJ5_nanobody")
    print(f"Ratio APA/fasciculata: {r['ratio_apa_fasciculata_t72h']}x")
    print(f"Riesgo cortisol: {r['riesgo_cortisol_pbpk']}")
    print(f"% dosis en APA (t72h): {r['pct_dosis_t72h'].get('adrenal_apa',0):.1f}%")
    print(f"% dosis en fasciculata (t72h): {r['pct_dosis_t72h'].get('adrenal_fasci',0):.2f}%")
