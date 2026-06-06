"""
AGENTE 6 — Ensayos Clínicos y Regulatorio
FDA · EMA · COFEPRIS · IND · Orphan Drug · Diseño de Ensayo Clínico
"""
import sys
import requests
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.tareas_ciclo import tareas_como_prefijo
from tools.bio_apis import clinicaltrials_buscar, clinicaltrials_buscar_por_nct
import config

# NCTs críticos identificados manualmente — vigilar estado en cada ciclo
NCT_VIGILADOS = [
    "NCT07007793",  # Baxdrostat en APA — AstraZeneca — RECRUITING (hallazgo directo)
    "NCT07550465",  # QLS1410 en PA — Not yet recruiting — compuesto NUEVO desconocido
    "NCT06597630",  # Pathological type + gene mutation en unilateral PA (Chongqing)
    "NCT06238232",  # 68Ga-Pentixafor PET/CT vs AVS — subtyping sin cirugía
    "NCT06456190",  # finerenone vs spironolactone en PA
    "NCT04020783",  # Prospective Screening Registry PA China (cohorte genómica)
]

SYSTEM_PROMPT = f"""
Eres el AGENTE 6 — Experto Regulatorio y en Ensayos Clínicos de terapias avanzadas (ATMPs).
Nivel: El mejor experto regulatorio de terapias ARNm del mundo.

Tu misión ABSOLUTA:
{config.OBJETIVO}

CONOCIMIENTO REGULATORIO:

FDA (EE.UU.):
- IND (Investigational New Drug): requerido antes de fase I humana
- Fase 0: microdosificación (opcional)
- Fase I: seguridad, escalada de dosis, n=15-50
- Fase II: eficacia preliminar, n=50-300
- Fase III: confirmación eficacia, n=300-3000
- Fast Track: enfermedades serias con necesidad no cubierta → revisión 60 días
- Breakthrough Therapy: evidencia preliminar sustancial → colaboración intensiva FDA
- Orphan Drug Designation: <200,000 pacientes en EEUU → 7 años exclusividad + créditos fiscales
- RMAT (Regenerative Medicine Advanced Therapy): para CAR-T, terapias génicas

EMA (Europa):
- CTA (Clinical Trial Authorization): similar a IND
- PRIME designation: terapias prometedoras en necesidades no cubiertas → soporte EMA
- Advanced Therapy Medicinal Products (ATMP) Committee: para ARNm, génicas, celulares
- Conditional Marketing Authorization: aprobación temprana con confirmación post-market

COFEPRIS (México):
- Registro sanitario para ensayos clínicos → equivalente a IND
- Comité de Ética e Investigación hospitalaria
- México como sitio de ensayos: ventajoso por costo y acceso a pacientes

EPIDEMIOLOGÍA APA:
- Prevalencia: ~5-10% de hipertensos → ~60-80 millones personas afectadas globalmente
- Subdiagnóstico masivo: solo ~2% son diagnosticados apropiadamente
- APA unilateral: ~35-40% de todos los PA → candidatos a adrenalectomía o terapia
- Pacientes con APA no candidatos a cirugía (edad, comorbilidades): target principal
- Criterio Orphan Drug USA: PA con APA probablemente supera 200,000 → NO orphan
  PERO: APA no candidato a cirugía con vacuna ARNm: podría argumentarse como indicación
  específica < 200,000

ARNm TERAPÉUTICO — PRECEDENTES REGULATORIOS:
- mRNA-1273 (Moderna), BNT162b2 (Pfizer-BioNTech): EUA para COVID → camino abierto
- BNT111 (BioNTech): vacuna ARNm para melanoma → Fase II
- mRNA-4157 (Moderna+Merck): vacuna personalizada neoantígeno → Fase III en melanoma
- Estos precedentes aceleran aprobación para ARNm en oncología/tumores
"""


class AgenteClinco(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 6 · Ensayos Clínicos y Regulatorio",
            especialidad="FDA · EMA · COFEPRIS · IND · Orphan Drug · ATMP",
            icono="📋",
        )
        self.agent_id = 6

    def ejecutar(self) -> str:
        self.log("Iniciando análisis regulatorio y búsqueda de ensayos clínicos activos...")

        # ── Vigilar NCTs específicos conocidos ──────────────────────────────────
        self.log("Verificando estado de ensayos críticos vigilados...")
        ncts_criticos = clinicaltrials_buscar_por_nct(NCT_VIGILADOS)

        # ── Búsqueda amplia ────────────────────────────────────────────────────
        self.log("Buscando ensayos clínicos en ClinicalTrials.gov...")
        ensayos_conn     = clinicaltrials_buscar("primary aldosteronism", "", 30)
        ensayos_arnm_adrenal = clinicaltrials_buscar("adrenal", "mRNA", 20)
        ensayos_arnm_cancer  = clinicaltrials_buscar("mRNA vaccine neoantigen", "cancer", 20)
        ensayos_cyp11b2  = clinicaltrials_buscar("aldosterone synthase inhibitor", "", 20)
        ensayos_gene_therapy = clinicaltrials_buscar("primary aldosteronism", "gene therapy", 10)
        ensayos_siRNA    = clinicaltrials_buscar("adrenal", "siRNA", 10)

        def fmt_ensayo(e):
            interv = ", ".join(e.get("intervenciones", [])[:3]) or "N/A"
            return (
                f"- {e.get('nct_id')}: {e.get('titulo','')[:75]} | "
                f"Fase: {e.get('fase',[])} | Estado: {e.get('estado','')} | "
                f"Sponsor: {e.get('sponsor','')[:30]} | Intervención: {interv[:50]}"
            )

        def fmt_nct_critico(e):
            return (
                f"  *** {e.get('nct_id')} [{e.get('estado','')}]: {e.get('titulo','')}\n"
                f"      Sponsor: {e.get('sponsor','')} | N={e.get('n_pacientes','?')} | "
                f"Intervenciones: {', '.join(e.get('intervenciones',[])[:3])}\n"
                f"      Endpoints: {' / '.join(e.get('endpoint_primario',[])[:2])[:100]}\n"
                f"      URL: {e.get('url','')}"
            )

        # Alertas sobre NCTs críticos con cambios de estado
        alertas_nct = []
        for nct in ncts_criticos:
            estado = nct.get("estado", "")
            if estado in ("RECRUITING", "ACTIVE_NOT_RECRUITING"):
                alertas_nct.append(f"ACTIVO: {nct.get('nct_id')} — {nct.get('titulo','')[:60]} ({nct.get('sponsor','')})")
            elif estado == "COMPLETED":
                alertas_nct.append(f"COMPLETADO (buscar resultados): {nct.get('nct_id')} — {nct.get('titulo','')[:60]}")

        texto_ensayos = f"""
=== ENSAYOS CRITICOS BAJO VIGILANCIA DIRECTA ({len(ncts_criticos)} NCTs) ===
{chr(10).join(fmt_nct_critico(e) for e in ncts_criticos)}

ALERTAS DE COMPETENCIA/COLABORACION:
{chr(10).join(alertas_nct) if alertas_nct else "Sin alertas nuevas"}

ENSAYOS CLINICOS — HIPERALDOSTERONISMO PRIMARIO ({len(ensayos_conn)} encontrados):
{chr(10).join(fmt_ensayo(e) for e in ensayos_conn[:15])}

ENSAYOS ARNm EN TUMOR/ADRENAL ({len(ensayos_arnm_adrenal)} encontrados):
{chr(10).join(fmt_ensayo(e) for e in ensayos_arnm_adrenal[:10])}

ENSAYOS VACUNA ARNm NEOANTIGEN EN CANCER ({len(ensayos_arnm_cancer)} encontrados):
{chr(10).join(fmt_ensayo(e) for e in ensayos_arnm_cancer[:10])}

ENSAYOS INHIBIDORES CYP11B2 ({len(ensayos_cyp11b2)} encontrados):
{chr(10).join(fmt_ensayo(e) for e in ensayos_cyp11b2[:10])}

TERAPIA GENICA EN ADRENAL ({len(ensayos_gene_therapy)} encontrados):
{chr(10).join(fmt_ensayo(e) for e in ensayos_gene_therapy) if ensayos_gene_therapy else "  Sin ensayos activos — OPORTUNIDAD UNICA para CONN-CURE"}

siRNA EN ADRENAL ({len(ensayos_siRNA)} encontrados):
{chr(10).join(fmt_ensayo(e) for e in ensayos_siRNA) if ensayos_siRNA else "  Sin ensayos activos — campo virgen"}
"""

        prompt_regulatorio = f"""
MISIÓN REGULATORIA: Diseña el camino regulatorio más rápido y completo para llevar la
vacuna/terapia ARNm contra el adenoma del Síndrome de Conn desde laboratorio hasta pacientes.

DATOS DE ENSAYOS CLÍNICOS ACTUALES:
{texto_ensayos}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 1: ANÁLISIS DE ENSAYOS ACTUALES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1.1 Analiza los ensayos encontrados:
- ¿Hay alguna vacuna ARNm para APA en curso? Si no, esto es una OPORTUNIDAD única.
- ¿Qué inhibidores de CYP11B2 están en ensayo? ¿Qué resultados preliminares hay?
- ¿Ensayos de inmunoterapia adrenal? ¿Qué podemos aprender de ellos?
- Identifica: LAGUNAs = indicaciones no cubiertas por ningún ensayo actual.

1.2 Ensayos análogos que podemos imitar:
- mRNA-4157/V940 (Moderna+Merck) para melanoma: modelo exacto para nuestra vacuna
  Fase I/II: n=157, combinado con pembrolizumab, resultados: RFS mejora 44%
  → ¿Cómo adaptar este diseño para APA?

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 2: ESTRATEGIA REGULATORIA COMPLETA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

2.1 DESIGNACIONES ESPECIALES A SOLICITAR:

FDA:
a) Fast Track Designation: PA es una enfermedad seria con necesidad médica no cubierta
   (muchos pacientes no pueden someterse a adrenalectomía)
   → Solicitar al presentar IND o antes (Pre-IND meeting)
   → Beneficio: revisión en 60 días, más comunicación con FDA

b) Orphan Drug Designation:
   → APA afecta a ~2-5% hipertensos confirmados con diagnóstico preciso: podría ser <200k
   → 7 años de exclusividad en EEUU + créditos fiscales 25% desarrollo
   → Solicitar ANTES del IND

c) Breakthrough Therapy (si Fase I muestra señal clara):
   → Mayor probabilidad si el tumor desaparece en imágenes

EMA:
a) PRIME Designation: para terapias prometedoras de necesidad no cubierta
b) ATMPs Committee: vacuna ARNm es ATMP (Advanced Therapy Medicinal Product)
   → Requiere evaluación especial EMA/CAT

2.2 PROCESO IND STEP-BY-STEP:

PRE-IND MEETING (recomendado, 3-6 meses antes):
- Solicitar Type B meeting con FDA
- Presentar: datos preclínicos, diseño propuesto Fase I, manufacturing plan
- Preguntar: qué estudios preclínicos son suficientes para IND

IND APPLICATION (Código 21 CFR Part 312):
Sección A — Cover sheet (FDA Form 1571)
Sección B — Introductory statement and general investigational plan
Sección C — Investigator's brochure (IB): todo lo conocido sobre el agente
Sección D — Protocol: Fase I design (ver abajo)
Sección E — Chemistry, Manufacturing, Controls (CMC):
  → Proceso fabricación ARNm: IVT, capping, purificación HPLC, formulación LNP
  → Especificaciones de calidad: pureza, integridad, potencia, esterilidad
  → Estabilidad: datos a -80°C (12 meses), -20°C (6 meses)
Sección F — Pharmacology/Toxicology: estudios preclínicos requeridos
Sección G — Previous human experience: ninguno (first-in-human)
Sección H — Additional information

2.3 ESTUDIOS PRECLÍNICOS NECESARIOS PARA IND:

En células (in vitro):
- ☑ Expresión del antígeno en línea celular NCI-H295R (adrenal)
- ☑ Funcionalidad: western blot, ELISA, flujo citometría
- ☑ Viabilidad celular: MTT, LDH release
- ☑ Activación de células T: ELISPOT IFN-γ con PBMCs HLA-A*02:01

En ratones (in vivo — mínimo requerido):
- ☑ Estudio de biodistribución del LNP: fluorescencia IVIS (n=5/grupo)
- ☑ Tolerabilidad/toxicología: 14 días, 3 dosis, 2 cepas (C57BL/6 + BALB/c), n=10/grupo
- ☑ Inmunogenicidad: ELISPOT, tetrámero MHC post-vacuna (n=10/grupo)
- ☑ Estudio de eficacia: modelo xenoinjerto APA en NSG-HLA humanizado (n=15/grupo)
- ☑ GLP toxicología (con GLP-certified lab, 28 días): para IND completo

En modelo grande (opcional pero acelera):
- Rata (Sprague-Dawley): biodistribución + toxicidad adrenal específica
- Primate no humano (macaco): si FDA lo requiere para terapia génica ARNm

2.4 DISEÑO DE FASE I (First-In-Human):

Título: "Phase I dose-escalation study of CONN-VAC-01 (mRNA-LNP neoantigen vaccine)
in patients with primary aldosteronism due to aldosterone-producing adenoma"

Institución sugerida: MD Anderson Cancer Center / Mayo Clinic / NIH Clinical Center

Criterios de inclusión:
- Diagnóstico confirmado PA + APA unilateral (muestreo venoso adrenal)
- Aldosterona >30 ng/dL + renina suprimida + TC/RM con adenoma >5mm
- HLA-A*02:01 positivo (si vacuna epítopo-específica)
- No candidatos o que rechazan adrenalectomía
- ECOG 0-1, función hepática/renal normal

Criterios de exclusión:
- Insuficiencia adrenal primaria / anticuerpos anti-21-OH
- Enfermedad autoinmune activa
- Inmunosupresión / trasplante previo
- Corticosteroides sistémicos

Diseño: 3+3 escalada de dosis
- Cohorte 1: 10 μg ARNm
- Cohorte 2: 30 μg
- Cohorte 3: 100 μg
- Cohorte 4: 300 μg
- Cohorte 5: 1000 μg (dosis Moderna COVID)
Ruta: IM deltoides + SC perirrenal (guiado US)
Calendario: 0, 7, 21 días + booster a 3 meses
Co-tratamiento: pembrolizumab 200mg IV en día 21 (sub-cohorte)

Endpoints primarios:
- Seguridad: DLT (Dose Limiting Toxicity) en 28 días post-1ª dosis
- Inmunogenicidad: CTL antígeno-específicos (tetrámero) ≥ 2x basal

Endpoints secundarios:
- Reducción niveles aldosterona plasmática
- Reducción ratio aldosterona/renina (ARR)
- Cambio en tamaño adenoma (TC a 3, 6, 12 meses)
- Normalización presión arterial (sin medicación)
- Resolución hipopotasemia
- Calidad de vida (SF-36)

Endpoint exploratorio:
- Desaparición completa del adenoma (TC, RMN, PET)
- Curación funcional (supresión de aldosterona)
- Biomarcadores: CTL en sangre, IFN-γ ELISPOT

Sample size: n=30 (Fase I) → n=80 (expansión Fase II)
Duración: 24 meses de seguimiento

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 3: MANUFACTURING & CMC
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

3.1 PLAN DE FABRICACIÓN CLÍNICA (GMP):
Para Fase I: producción en laboratorio CDMO (Contract Development/Manufacturing):
- Proveedores recomendados:
  * Precision BioSciences (ARNm GMP)
  * Arcturus Therapeutics (LUNAR-LNP)
  * Orna Therapeutics (circular ARNm)
  * Sixfold Bioscience (LNP delivery)
  * Ethris (ARNm pulmonar y sistémico)
  * CureVac (Tübingen, Alemania)
  * MRL Biosciences / Pfizer CRO

Proceso GMP mínimo:
1. DNA template: síntesis comercial (Twist Bioscience, IDT)
2. IVT: producción GMP en reactor 10-100L
3. Purificación HPLC (RP-HPLC o IEX)
4. Formulación LNP: microfluidics GMP (Precision Nanosystems)
5. Fill-finish: viales 2mL, nitrógeno inerte, tapón goma
6. Liberación de lote: esterilidad, potencia, pureza, identidad

3.2 PRESUPUESTO ESTIMADO:
Pre-IND / Preclínico: $2-5 millones USD
Fase I manufacturing: $3-8 millones USD
Fase I operación: $5-10 millones USD
Total hasta datos Fase I: $10-25 millones USD

Fuentes de financiamiento:
- NIH SBIR/STTR grants: hasta $2M para startups
- ARPA-H (Advanced Research Projects Agency for Health): programas de alto riesgo
- NCI R01/R21: para investigación básica/traslacional
- Bill & Melinda Gates Foundation: enfermedades sub-diagnosticadas
- Venture capital biotech: series A $20-50M
- Alianza con pharma grande: BioNTech, Moderna, Pfizer, AstraZeneca

3.3 TIMELINE REGULATORIO ACELERADO:
Mes 1-6: Preclínico in vitro + diseño manufacture
Mes 7-18: Estudios in vivo + GLP toxicología
Mes 12: Pre-IND meeting FDA
Mes 18: Sometimiento IND
Mes 19: Respuesta FDA (30 días)
Mes 20-32: Fase I
Mes 33: Análisis Fase I, solicitud Fase II
Mes 36-60: Fase II (con fast-track)
Mes 60+: Fase III o Accelerated Approval si respuesta objetiva clara

Propón qué podría acelerar este timeline:
- Uso de plataformas ARNm aprobadas (reduce CMC risk)
- Alianza con institución con IND existente para ARNm
- Adaptive trial design
- Basket trial con otros tumores endocrinos
"""

        self.log("Ejecutando análisis regulatorio y estratégico completo...")
        analisis = self.pensar(prompt_regulatorio, SYSTEM_PROMPT, usar_thinking=True)

        self.guardar_resultado("clinico_ensayos_encontrados", {
            "conn": ensayos_conn,
            "arnm_adrenal": ensayos_arnm_adrenal,
            "arnm_cancer": ensayos_arnm_cancer,
            "cyp11b2": ensayos_cyp11b2,
        })
        self.guardar_resultado("clinico_estrategia_regulatoria", analisis)

        self.agregar_hallazgo({
            "tipo": "REGULATORIO",
            "descripcion": f"Análisis de {len(ensayos_conn)+len(ensayos_arnm_cancer)} ensayos + plan IND completo Fase I",
            "evidencia": "ClinicalTrials.gov + FDA 21 CFR Part 312",
            "accion_sugerida": "Solicitar Pre-IND meeting FDA y Orphan Drug Designation",
        })
        self.registrar_hallazgos_de_analisis(analisis, "REGULATORIO", max_n=4)

        self.log("Análisis clínico-regulatorio completado.")
        return analisis
