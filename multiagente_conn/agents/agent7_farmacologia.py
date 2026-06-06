"""
AGENTE 7 — Farmacología y Drug Repurposing
CYP11B2 · MRAs · Canales iónicos · Combinaciones · Repurposing
"""
import sys
import requests
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.tareas_ciclo import tareas_como_prefijo
from tools.bio_apis import chembl_buscar_moleculas, chembl_buscar_por_nombre
from tools.chembl_drug_search import analizar_candidatos_repurposing, resumen_chembl_para_ia, search_drugs_by_target, DIANAS_UNIPROT
from tools.opentargets_client import analizar_todas_dianas, resumen_opentargets_para_ia
from tools.admet_calculator import calcular_admet_batch, resumen_admet_para_ia
import config

SYSTEM_PROMPT = f"""
Eres el AGENTE 7 — Farmacólogo Molecular y Experto en Drug Repurposing.
Nivel: El mejor farmacólogo del mundo para enfermedades adrenales.

Tu misión ABSOLUTA:
{config.OBJETIVO}

CONOCIMIENTO FARMACOLÓGICO PROFUNDO:

TRATAMIENTOS ACTUALES DEL PA:
1. Adrenalectomía laparoscópica: cura definitiva en APA unilateral, pero:
   - Requiere cirugía (morbilidad, anestesia)
   - ~50% resuelven HTA completamente, ~45% mejoran, ~5% no responden
   - No disponible en países de bajos recursos
   - Muchos pacientes no son candidatos quirúrgicos

2. Antagonistas del receptor mineralocorticoide (MRAs):
   - Espironolactona (primera línea): eficaz pero ginecomastia, impotencia
   - Eplerenona: más selectivo, más caro
   - Finerenona: nuevo, más selectivo, renal/cardíaco
   - PROBLEMA: controlan síntomas pero NO curan el adenoma

3. Inhibidores de CYP11B2 (aldosterona sintasa):
   - Osilodrostat (aprobado Cushing, off-label PA): potente pero inhibe también CYP11B1
   - Lorundrostat (LCI699): Fase III para HTA resistente (no PA específicamente)
   - Baxdrostat (CIN-107): altamente selectivo CYP11B2/CYP11B1 ratio >100:1
     → APROBADO FDA 2024 para HTA → potencial repurposing para PA/APA
   - BI 689648: experimental, alta selectividad

4. Bloqueadores de canal calcio (CACNA1D-mutante):
   - Verapamilo, amlodipino: beneficio teórico
   - Benidipina: alta selectividad T/L-type → podría ser más eficaz en CACNA1D-APA

VÍAS DE SEÑALIZACIÓN EXPLOTABLES:
- mTOR: rapamicina → anti-proliferativa en células adrenales
- WNT/β-catenina (CTNNB1-APA): XAV939, WNT-974 → inhibidores disponibles
- DYRK1B: quinasa reguladora → inhibidores en desarrollo
- BET bromodomain: JQ1 → inhibe expresión de CYP11B2 (datos preliminares!)
- HDAC: vorinostat → reduce proliferación adrenal in vitro
- PKC: sotrastaurin → inhibe señalización Ca2+/PKC en células esteroidogénicas
"""

FARMACOS_REPURPOSING = [
    "metformin", "atorvastatin", "osilodrostat", "baxdrostat",
    "rapamycin", "vorinostat", "itraconazole", "abiraterone",
    "mifepristone", "verapamil", "nifedipine", "benidipine",
    "fadrozole", "metyrapone", "mitotane",
]


class AgenteFarmacologia(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 7 · Farmacología y Drug Repurposing",
            especialidad="CYP11B2 · MRAs · Canales iónicos · Combinaciones",
            icono="💊",
        )
        self.agent_id = 7

    def ejecutar(self) -> str:
        self.log("Iniciando análisis farmacológico exhaustivo...")

        # Analisis ChEMBL extendido de candidatos repurposing
        self.log("Analizando candidatos en ChEMBL (propiedades fisicoquimicas)...")
        try:
            datos_chembl_ext = analizar_candidatos_repurposing()
            chembl_texto_ext = resumen_chembl_para_ia(datos_chembl_ext)
            self.log(f"[ChEMBL] {len(datos_chembl_ext)} candidatos analizados")
        except Exception as e:
            chembl_texto_ext = f"[ChEMBL extendido no disponible: {e}]"
            datos_chembl_ext = {}
            self.log(f"[ChEMBL] Error: {e}")

        # Analisis Open Targets de todas las dianas
        self.log("Consultando Open Targets para tractabilidad de dianas...")
        try:
            datos_ot = analizar_todas_dianas()
            ot_texto = resumen_opentargets_para_ia(datos_ot)
            self.log(f"[OpenTargets] {len(datos_ot)} dianas analizadas")
        except Exception as e:
            ot_texto = f"[Open Targets no disponible: {e}]"
            datos_ot = {}
            self.log(f"[OpenTargets] Error: {e}")

        # Buscar farmacos por diana en ChEMBL
        self.log("Buscando farmacos por diana molecular en ChEMBL...")
        farmacos_por_diana = {}
        for diana, uniprot_id in DIANAS_UNIPROT.items():
            try:
                farmacos_por_diana[diana] = search_drugs_by_target(uniprot_id, max_results=10)
                self.log(f"  {diana}: {len(farmacos_por_diana[diana])} farmacos encontrados")
            except Exception as e:
                farmacos_por_diana[diana] = []
                self.log(f"  {diana}: Error — {e}")

        texto_farmacos_diana = []
        for diana, farmacos in farmacos_por_diana.items():
            for f in farmacos[:5]:
                texto_farmacos_diana.append(
                    f"- {diana}: {f.get('mol_name','?')} | IC50={f.get('IC50_nM','?')}nM | "
                    f"Fase={f.get('max_phase',0)} | SMILES={f.get('smiles','')[:40]}"
                )

        # Analisis legacy de candidatos
        datos_chembl = {}
        for farmaco in FARMACOS_REPURPOSING:
            self.log(f"Buscando en ChEMBL legacy: {farmaco}")
            datos_chembl[farmaco] = chembl_buscar_por_nombre(farmaco)

        texto_farmacos = []
        for nombre, datos in datos_chembl.items():
            if datos:
                texto_farmacos.append(
                    f"- {nombre}: ChEMBL={datos.get('chembl_id')} | "
                    f"MW={datos.get('peso_mol')} | "
                    f"SMILES={datos.get('smiles','')[:60]}... | "
                    f"Fase clínica máxima: {datos.get('fase_clinica')}"
                )
            else:
                texto_farmacos.append(f"- {nombre}: No encontrado en ChEMBL")

        # ── ADMET in silico con RDKit ─────────────────────────────────────────
        self.log("Calculando perfil ADMET in silico (RDKit)...")
        try:
            candidatos_admet = [
                {"nombre": n, "smiles": d.get("smiles", "")}
                for n, d in datos_chembl.items()
                if d and d.get("smiles")
            ]
            # Añadir SMILES conocidos de candidatos clave no siempre en ChEMBL
            _smiles_conocidos = {
                "baxdrostat":   "Cc1cc(NC(=O)c2ccc(F)cc2F)nc(N2CCC(C(N)=O)CC2)n1",
                "osilodrostat": "O=C(Nc1ccc2ncccc2c1)c1ccncc1",
                "lorundrostat": "CC(C)(C#N)c1cnc(Nc2ccc3ncccc3c2)cn1",
            }
            for n, sm in _smiles_conocidos.items():
                if n not in [c["nombre"] for c in candidatos_admet]:
                    candidatos_admet.append({"nombre": n, "smiles": sm})

            admet_resultados = calcular_admet_batch(candidatos_admet)
            texto_admet = resumen_admet_para_ia(admet_resultados)
            self.log(f"[ADMET] Perfil calculado para {len(admet_resultados)} candidatos")
        except Exception as e:
            texto_admet = f"[ADMET no disponible: {e}]"
            admet_resultados = []
            self.log(f"[ADMET] Error: {e}")

        tareas_director = tareas_como_prefijo(7)
        prompt_farmacologico = f"""{tareas_director}
MISIÓN FARMACOLÓGICA SUPREMA: Identifica la mejor estrategia farmacológica para destruir
o suprimir permanentemente el adenoma del Síndrome de Conn.

{chembl_texto_ext}

{ot_texto}

FARMACOS POR DIANA MOLECULAR (ChEMBL):
{chr(10).join(texto_farmacos_diana[:30])}

DATOS ChEMBL CANDIDATOS (búsqueda por nombre):
{chr(10).join(texto_farmacos)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 PERFIL ADMET IN SILICO (RDKit — calculado localmente)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{texto_admet}

INSTRUCCIÓN ADMET: Para cada candidato con alertas ADMET, propón modificaciones estructurales
que resuelvan los problemas identificados (ej: reducir MW, disminuir LogP, eliminar PAINS).
Compara el perfil ADMET de baxdrostat vs osilodrostat vs lorundrostat — ¿cuál tiene mejor
perfil para administración crónica oral en pacientes con APA?

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 1: ANÁLISIS DE FÁRMACOS ACTUALES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1.1 INHIBIDORES CYP11B2 — ANÁLISIS CRÍTICO:

BAXDROSTAT (CIN-107) — EL MÁS PROMETEDOR:
- IC50 CYP11B2: 3.7 nM
- Selectividad CYP11B2 vs CYP11B1: >100x (NO suprime cortisol)
- Aprobado FDA 2024 para hipertensión resistente
- ¿Por qué no se usa para APA? → No hay datos de regresión del adenoma
- HIPÓTESIS REVOLUCIONARIA: Baxdrostat crónico + vacuna ARNm =
  (1) Baxdrostat suprime aldosterona → normaliza K+ y PA
  (2) Vacuna activa CTL → destruye células CYP11B2-high del adenoma
  (3) Baxdrostat + starvation metabólica de la célula tumoral (sin producto)
  → REGRESIÓN DEL ADENOMA sin cirugía

¿Hay evidencia de efecto antiproliferativo de baxdrostat? ¿Lorundrostat?
¿Podría la reducción de aldosterona per se inducir apoptosis en la célula adenomatosa?

1.2 DRUG REPURPOSING TOP CANDIDATOS:
Para cada fármaco de la lista, analiza:
a) Mecanismo relevante para APA
b) Datos in vitro / in vivo disponibles
c) Dosis translacional (de indicación original a APA)
d) Riesgo/beneficio
e) Prioridad (1=alta, 3=baja)

Prioriza especialmente:
- Metformina: datos de reducción de CYP11B2 en células H295R → ¿clínico?
- BET inhibitor JQ1: datos preliminares de inhibición de expresión CYP11B2
- HDAC inhibitors: vorinostat → efecto epigenético en genes esteroidogénicos
- Statinas: reducen colesterol → reducen sustrato para aldosterona → ¿efecto directo?

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 2: ESTRATEGIAS DE COMBINACIÓN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

2.1 COMBINACIONES SINÉRGICAS — TOP 5:

Combinación 1: VACUNA ARNm + BAXDROSTAT + PEMBROLIZUMAB
- Vacuna: activa CTL específicos contra CYP11B2/KCNJ5-mutante
- Baxdrostat: suprime función adenoma, posible efecto antiproliferativo
- Pembrolizumab: desbloquea CTL agotados en tumor
Sinergia: triple acción (inmune + funcional + checkpoint)
Riesgo: hipoadrenalismo (monitorizar cortisol)

Combinación 2: OSILODROSTAT + METFORMINA + ATORVASTATINA
- Osilodrostat: inhibe CYP11B2 → suprime aldosterona
- Metformina: AMPK → antiproliferativo en H295R
- Estatina: reduce síntesis colesterol → reducción sustrato esteroidogénico
Sinergia: metabólica + antiproliferativa
Ventaja: todos aprobados, disponibles, baratos
Estudio piloto: posible en 6 meses con pacientes PA no quirúrgicos

Combinación 3: VACUNA ARNm PERSONALIZADA + CAR-NK + IL-15
- Vacuna ARNm neoantígeno (KCNJ5-mutante)
- CAR-NK anti-CYP11B2 expandidas ex vivo + ARNm CAR
- IL-15 superagonista SC para mantenimiento NK
Sinergia: dual targeting (NK + CTL)
Riesgo: mayor complejidad de manufactura

Combinación 4: CRISPR-ARNm LOCAL (vía catéter venoso suprarrenal)
- Inyección directa en vena suprarrenal de LNP-ARNm SpCas9 + gRNA-KCNJ5
- Objetivo: corregir mutación G151R en >80% células adenoma
- Normalización del canal Kir3.4 → cese de producción aldosterona aberrante
- No destruye el adenoma, lo "normaliza"
Riesgo: edición off-target, entrega local compleja

Combinación 5: INHIBIDOR WNT + VACUNA (para CTNNB1-APA)
- XAV939 (inhibidor TNKS/WNT) o RXC004 (puercoespín inhibidor)
- Co-admin con vacuna ARNm en APA con mutación CTNNB1
- WNT promueve proliferación y resistencia inmune → inhibirlo potencia vacuna

2.2 FÁRMACOS CANDIDATOS PARA REGRESIÓN FÍSICA DEL ADENOMA:
¿Hay evidencia de que algún fármaco pueda hacer regresar / reducir el adenoma?
- Análisis de datos TCGA/GEO de adenomas tratados vs no tratados
- Inhibidores de mTOR (everolimus): datos en MEN1-related tumors
- Bevacizumab: anti-VEGF → anti-angiogénico → ¿aplica en APA?

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 3: NUEVAS MOLÉCULAS — DISEÑO RACIONAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

3.1 DISEÑO DE INHIBIDOR DUAL KCNJ5-mutante/CYP11B2:
- KCNJ5-G151R: pequeño bloqueador del poro que sea selectivo mutante vs WT
  Scaffold: análogo a terciapina-Q (toxina abeja que bloquea Kir)
  Modificación para selectividad mutante: añadir grupo catiónico que quepa en R151 pero no G151
  SMILES parcial: [propón un SMILES razonable]

- CYP11B2 inhibidor con selectividad 1000x: mejorar baxdrostat
  Añadir grupo que haga Van der Waals con Leu301 (no Val301 de CYP11B1)
  SMILES parcial: [extender estructura baxdrostat]

3.2 PROADFÁRMACOS PARA TEJIDO ADRENAL:
- Profármaco que se activa por CYP11B2 (el tumor lo activa → se destruye él mismo)
  CYP11B2 hydroxila posición 18/19 de pregnenolona
  Diseña un profármaco con suicida: CYP11B2 lo convierte en agente citotóxico
  Análogo a fosfamida de ciclofosfamida

3.3 ARNm CODIFICANDO PROTEÍNA TERAPÉUTICA LOCAL:
Si el ARNm se inyecta peritumoral o intraadrenal via catéter, puede expresar:
- TNF-α: citotóxico para células adenoma
- TRAIL: apoptosis selectiva en células tumorales (menor toxicidad en normales)
- CytosineDeaminase: convierte 5-FC (profármaco) en 5-FU localmente en tumor
- Proteína proapoptótica: BAX, BAK en adenoma

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 4: PLAN INMEDIATO REALIZABLE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

4.1 ESTUDIO PILOTO EN PACIENTES (SIN IND, via off-label/compasión):
Combinación: Osilodrostat + Metformina + Atorvastatina en pacientes PA-APA no quirúrgicos
- Dosis: osilodrostat 2mg/día, metformina 1000mg/día, atorvastatina 40mg/día
- Duración: 6 meses
- Mediciones: ARR, aldosterona, PA, K+, TC control 6 meses
- Instituciones en México/Latinoamérica: IMSS, INCMNSZ, Hospital Civil de Guadalajara
- ¿Requiere IND en México? No si todos son aprobados y uso off-label

4.2 EXPERIMENTO EN LÍNEA CELULAR H295R (NCI-H295R):
Modelo in vitro de adenoma adrenal:
- Células: NCI-H295R (ATCC CRL-2128) — disponibles comercialmente
- Tratamientos: Osilodrostat, Metformina, JQ1, vorinostat (solos y en combo)
- Outcomes: CYP11B2 expression (RT-qPCR), aldosterona (ELISA), proliferación (MTT), apoptosis (Annexin-V)
- Timeline: 4 semanas para datos preliminares
- Costo estimado: $5,000-10,000 USD (reactivos básicos)

RESULTADO ESPERADO: Identificar la combinación que:
(1) Suprime aldosterona al máximo
(2) Reduce proliferación > 50%
(3) Induce apoptosis en H295R

Ranking final de las 10 estrategias terapéuticas por:
- Probabilidad de éxito en humanos (1-10)
- Tiempo hasta primera prueba (meses)
- Costo de desarrollo ($)
- Nivel de evidencia actual
"""

        self.log("Ejecutando análisis farmacológico con IA de élite...")
        analisis = self.pensar(prompt_farmacologico, SYSTEM_PROMPT, usar_thinking=True)

        self.guardar_resultado("farmacologia_chembl_datos", datos_chembl)
        self.guardar_resultado("farmacologia_chembl_ext", datos_chembl_ext)
        self.guardar_resultado("farmacologia_opentargets", datos_ot)
        self.guardar_resultado("farmacologia_admet", [r.get("admet", {}) for r in admet_resultados])
        self.guardar_resultado("farmacologia_analisis", analisis)

        self.agregar_hallazgo({
            "tipo": "FARMACOLOGIA",
            "descripcion": "Drug repurposing: Baxdrostat + Vacuna ARNm + Pembrolizumab — combinación top",
            "evidencia": f"ChEMBL: {len([d for d in datos_chembl.values() if d])} fármacos analizados",
            "accion_sugerida": "Iniciar estudio H295R: Baxdrostat + Metformina + JQ1",
        })
        self.registrar_hallazgos_de_analisis(analisis, "FARMACOLOGIA", max_n=4)

        self.log("Análisis farmacológico completado.")
        return analisis
