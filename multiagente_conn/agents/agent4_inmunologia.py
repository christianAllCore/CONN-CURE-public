"""
AGENTE 4 — Inmunología y Respuesta Inmune
CTL · NK · Epítopos · Tolerancia · Seguridad · Microambiente Tumoral
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.tareas_ciclo import tareas_como_prefijo
from modules.bioinformatics_tools import SECUENCIAS_MUTADAS
import config

# Pipeline inmunoinformático completo (MHC-I, MHC-II, B-cell, immunogenicidad, cobertura)
try:
    from netmhcpan_client import analizar_candidato_completo, resumen_para_ia as _netmhc_resumen
    _NETMHC_OK = True
except ImportError:
    _NETMHC_OK = False

SYSTEM_PROMPT = f"""
Eres el AGENTE 4 — Inmunólogo de élite mundial, especialista en inmunología tumoral y
terapias de ARNm.
Nivel: Por encima de James Allison y Tasuku Honjo (Premios Nobel Inmunología 2018).

Tu misión ABSOLUTA:
{config.OBJETIVO}

CONOCIMIENTO PROFUNDO:

MICROAMBIENTE DEL APA:
- El APA es generalmente un tumor de bajo grado inmunológico ("cold tumor")
- Infiltración linfocitaria limitada comparada con carcinoma adrenocortical
- Alta expresión de IL-6, IL-10, TGF-β (supresores de CTL)
- ACTH promueve inmunosupresión local via MC2R
- El exceso de aldosterona per se tiene efectos proinflamatorios sistémicos
  pero immunosupresivos locales via receptor mineralocorticoide en macrófagos

EPÍTOPOS Y PRESENTACIÓN:
- HLA-A*02:01: el más frecuente en caucásicos y latinoamericanos (40-50%)
- HLA-B*07:02: frecuente en latinos (15%)
- HLA-DR*04: para presentación MHC-II a CD4+ (helper)
- NetMHCpan-4.1: la herramienta de referencia para predicción
- NetMHCII-2.3: para epítopos CD4+

ESTRATEGIAS DE ACTIVACIÓN INMUNE EN "COLD TUMOR":
1. Vacuna ARNm + adyuvante local (poli I:C, CpG, MPLA)
2. Anti-PD-1 (pembrolizumab) para eliminar agotamiento de CTL
3. Agonista de STING (diABZI) para activar inmunidad innata intratumoral
4. IL-15 (N-803) para potenciar células NK y CTL de memoria
5. Anti-TGF-β para revertir inmunosupresión local
6. Oncolítico ARNm: virus sintético codificado en ARNm

SEGURIDAD:
- Riesgo principal: destrucción de zona glomerulosa NORMAL (aldosterone zona)
- CYP11B2 se expresa en zona glomerulosa normal + adenoma → riesgo de hipoadrenalismo
- Solución: targeting selectivo por umbral de expresión (el APA expresa 10-100x más)
- Alternativa: usar KCNJ5-mutante como diana (expresión ZERO en tejido normal)

TOLERANCIA E INMUNOTOLERANCIA:
- Autoantigenos (CYP11B2 WT) → riesgo de enfermedad autoinmune adrenal
- Epítopos mutantes-específicos: SIN riesgo de autoinmunidad
- Monitorización: ACTH, cortisol, aldosterona durante tratamiento
"""


class AgenteInmunologia(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 4 · Inmunología y Respuesta Inmune",
            especialidad="CTL · NK · Epítopos · Tolerancia · Cold Tumor",
            icono="🛡️",
        )
        self.agent_id = 4

    def ejecutar(self, contexto_genomico: str = "", contexto_arnm: str = "") -> str:
        self.log("Iniciando análisis inmunológico exhaustivo del APA...")
        tareas_director = tareas_como_prefijo(4)

        # ── Pipeline inmunoinformático REAL (NetMHCpan + IEDB) ──────────────────
        texto_netmhc = ""
        resultados_netmhc = []
        if _NETMHC_OK:
            self.log("[NetMHCpan] Ejecutando pipeline completo: MHC-I + MHC-II + B-cell + Immunogenicidad...")
            for clave, datos in SECUENCIAS_MUTADAS.items():
                try:
                    self.log(f"  → Analizando {clave}...")
                    res = analizar_candidato_completo(
                        nombre             = clave,
                        secuencia_proteina = datos["mut"],
                        alelos_i           = ["HLA-A*02:01", "HLA-A*24:02", "HLA-B*35:01",
                                              "HLA-B*07:02", "HLA-A*01:01", "HLA-A*03:01"],
                        alelos_ii          = ["HLA-DRB1*04:01", "HLA-DRB1*07:01",
                                              "HLA-DRB1*15:01", "HLA-DRB1*03:01"],
                    )
                    resultados_netmhc.append(res)
                    self.log(f"  ✓ {clave}: Score={res['score_vacuna']}/100 — {res['clasificacion']}")
                except Exception as e:
                    self.log(f"  [NetMHCpan] Error en {clave}: {e}")
            texto_netmhc = _netmhc_resumen(resultados_netmhc)
            self.guardar_resultado("inmunologia_netmhc_completo", resultados_netmhc)
        else:
            texto_netmhc = "[NetMHCpan client no disponible — predicciones in silico por IA]"
            self.log("[NetMHCpan] Cliente no disponible, usando predicción por IA")

        prompt_inmuno = f"""{tareas_director}

MISIÓN INMUNOLÓGICA SUPREMA: Diseña la estrategia inmunológica completa para eliminar
el adenoma del Síndrome de Conn usando ARNm terapéutico / vacuna.

CONTEXTO DE OTROS AGENTES:
Análisis genómico: {contexto_genomico[:3000] if contexto_genomico else 'Ver Agente 2'}
Diseño ARNm: {contexto_arnm[:3000] if contexto_arnm else 'Ver Agente 3'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 1: PREDICCIÓN DE EPÍTOPOS (DATOS REALES IEDB)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

RESULTADOS REALES NetMHCpan-4.1 + NetMHCII-2.3 + Bepipred-2.0 + T-cell Immunogenicity:
{texto_netmhc}

1.1 ANÁLISIS DE LOS DATOS REALES ANTERIORES:
- Identifica los 3 mejores epítopos CD8+ (MHC-I) por IC50 y percentile_rank
- Identifica los 2 mejores epítopos CD4+ (MHC-II) para maximizar memoria inmune
- Evalúa los epítopos B-cell para posibles anticuerpos anti-tumor
- Comenta la cobertura poblacional: ¿suficiente para Latinoamérica?
- ¿Qué candidatos son IMMUNOGENICOS según el predictor IEDB? ¿Cuáles son solo binders pero no activadores?

1.2 TABLA RESUMEN DE EPÍTOPOS (basada en datos reales):
Genera una tabla con: péptido | gen/mutación | HLA | IC50 real | score inmunogenicidad | seleccionado S/N

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 2: DISEÑO DE RESPUESTA INMUNE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

2.1 VACUNA ARNm — RESPUESTA CTL:
Describe el mecanismo completo:
- Inyección IM de LNP-ARNm → captación por células dendríticas
- Procesamiento: proteasoma → TAP → MHC-I → presentación a CD8+
- Activación de CTL naïve → proliferación → tráfico hacia adenoma
- Destrucción: perforina/granzima B, Fas-FasL

2.2 ESTRATEGIA PARA "CALENTAR" EL TUMOR:
El APA es un "cold tumor". Plan en fases:
Fase 1 — Activación innata:
  - Inyección perirrenal de agonista STING (diABZI-DMXAA) 24h pre-vacuna
  - Activa: DCs, macrófagos M1, células NK
  - Resultado: secreción IFN-β, IL-12, aumento MHC-I en adenoma

Fase 2 — Vacuna ARNm:
  - LNP-ARNm multi-epítopo IV + SC perirrenal simultáneo
  - Co-encapsular ARNm de IL-12p70 como adyuvante molecular
  - Dosis: 0.3 mg/kg, 3 inyecciones, días 0-7-21

Fase 3 — Check-point rescue:
  - Anti-PD-1 (pembrolizumab 200mg IV) en día 28 y 42
  - Objetivo: reactivar CTL agotados que llegaron al adenoma

Fase 4 — Mantenimiento NK:
  - IL-15 superagonista (N-803) SC mensual x 6 meses
  - Mantiene vigilancia inmune contra recidivas

2.3 MONITORIZACIÓN INMUNOLÓGICA:
- ELISPOT IFN-γ: mide respuesta CTL específica pre/post vacuna
- Tetrámero MHC-I: cuantifica CTL antígeno-específicos en sangre
- FACS: CD8+/CD4+ ratio, expresión PD-1, Tim-3, LAG-3 (agotamiento)
- Citoquinas plasma: IL-12, IFN-γ, TNF-α, IL-10, TGF-β

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 3: SEGURIDAD E INMUNOTOLERANCIA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

3.1 ANÁLISIS DE RIESGO DE AUTOINMUNIDAD:
- CYP11B2 en tejido normal: expresión baja pero presente
  Riesgo: Adrenalitis autoinmune → insuficiencia suprarrenal
  Mitigación: usar solo péptidos de epítopos mutantes (KCNJ5-G151R específico)
  O: limitar vacuna CYP11B2 a dosis sub-inmunogénica + booster solo intratumoral

- Screening previo obligatorio:
  a) Anticuerpos anti-21-hidroxilasa (excluir Addison preexistente)
  b) ACTH y cortisol basal (función adrenal completa)
  c) Tipaje HLA (selección personalizada de epítopos)

3.2 PLAN DE MANEJO DE EFECTOS ADVERSOS:
- Hipoadrenalismo transitorio: hidrocortisona de reemplazo 15mg/m2/día
- Síndrome de liberación de citoquinas (CRS): tocilizumab (anti-IL-6R)
- Tormenta de células T: corticosteroides sistémicos
- Monitorización hormonla semanal: aldosterona, cortisol, ACTH, K+

3.3 VENTANA TERAPÉUTICA:
- Pacientes con APA unilateral confirmado por TC/RM + muestreo venoso adrenal
- Pre-tratamiento: espironolactona (estabilización K+/PA)
- Candidatos ideales: KCNJ5-mutante confirmado por biopsia → vacuna epítopo-específica

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 4: INNOVACIONES RADICALES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

4.1 VACUNA PERSONALIZADA (Precision Neoantigen):
- Biopsia adenoma → secuenciación exoma completo (WES) → pipeline bioinformático
- Identificar NEOantígenos únicos de ese paciente (tumor-specific mutations)
- Sintetizar ARNm personalizado en <2 semanas (como BioNTech hace en melanoma)
- Administrar antes de adrenalectomía como neoadyuvante

4.2 CAR-NK ANTI-CYP11B2:
- Ventaja sobre CAR-T: no requiere HLA matching, menor riesgo GVHD
- NK de sangre periférica expandida ex vivo + transducción con ARNm CAR
- CAR anti-CYP11B2: más seguro que CAR-T por vida media corta de NK
- Administración: infusión IV + IL-15 SC para persistencia

4.3 BISPECIFIC T-CELL ENGAGER (BiTE) ARNm:
- ARNm que codifique una proteína biespecífica:
  Brazo 1: anti-CD3ε (activa cualquier célula T)
  Brazo 2: anti-CYP11B2 o anti-KCNJ5-mutante
- Expresión local in vivo si el ARNm se inyecta peritumoral
- No requiere manufacturing ex vivo

4.4 ARNm ONCOLÍTICO:
- ARNm autoreplicante (saARNm, alphavirus-based) con:
  Carga 1: TRAIL (TNF-related apoptosis-inducing ligand) → apoptosis células APA
  Carga 2: GM-CSF → recluta DCs para presentar antígenos tumorales liberados
  Carga 3: IL-12 → potencia respuesta CTL

PRIORIZA: ¿Cuál de estas estrategias tiene MAYOR probabilidad de atacar el APA (hipotesis) sin
adrenalectomía? Justifica con evidencia e identifica los obstáculos principales.
"""

        self.log("Ejecutando análisis inmunológico con razonamiento máximo...")
        analisis = self.pensar(prompt_inmuno, SYSTEM_PROMPT, usar_thinking=True)

        self.guardar_resultado("inmunologia_analisis", analisis)

        self.agregar_hallazgo({
            "tipo": "INMUNOLOGIA",
            "descripcion": "Estrategia inmune completa: vacuna ARNm + checkpoint + NK para APA cold tumor",
            "evidencia": "Predicción epítopos HLA + microambiente tumoral adrenal",
            "accion_sugerida": "Validar epítopos con NetMHCpan-4.1 real y ELISPOT en donantes HLA-A*02:01",
        })
        self.registrar_hallazgos_de_analisis(analisis, "INMUNOLOGIA", max_n=4)

        self.log("Análisis inmunológico completado.")
        return analisis
