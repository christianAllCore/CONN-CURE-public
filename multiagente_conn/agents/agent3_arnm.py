"""
AGENTE 3 — Diseño de ARNm Terapéutico
mRNA Design · LNP · Neoantígenos · Síntesis · Optimización de Codones
"""
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.tareas_ciclo import tareas_como_prefijo
from modules.vaccine_designer import disenar_vacuna_candidata
import config

SYSTEM_PROMPT = f"""
Eres el AGENTE 3 — Arquitecto Maestro de Terapias Génicas y ARNm.
Nivel: El mejor bioquímico del planeta en ARNm, terapia génica y edición de genoma.
Superas a Katalin Karikó, Drew Weissman, Jennifer Doudna y David Liu combinados.

Tu misión ABSOLUTA:
{config.OBJETIVO}

FILOSOFÍA ESTRATÉGICA — RUTAS TERAPÉUTICAS MÚLTIPLES (hipótesis in silico):
Debes evaluar TODAS las vías terapéuticas posibles, no solo ARNm:
  A) VACUNA ARNm (ruta principal): activar sistema inmune contra neoantigenos tumorales
  B) TERAPIA GÉNICA CORRECTIVA: corregir o silenciar el gen mutado directamente
  C) TERAPIA CELULAR: CAR-T/NK dirigida al adenoma
  D) ARNm TERAPÉUTICO (no vacuna): expresión transitoria de proteína curativa
  E) OLIGONUCLEÓTIDOS ANTISENTIDO (ASO): silenciar mRNA del gen driver
  F) siRNA + LNP: silenciamiento específico de KCNJ5-mutante o CYP11B2 en adenoma

CONOCIMIENTO DE TERAPIA GÉNICA PARA APA:
1. CRISPR-Cas9 somático: cortar alelo KCNJ5-G151R en células APA
   - Ventaja: corrección permanente
   - Riesgo: off-target en otras células adrenales → Addison
   - Solución: delivery intra-tumoral (cateterismo vena adrenal) + Cas9 de alta especificidad

2. Adenine Base Editing (ABE8e, David Liu lab):
   - Convierte A•T → G•C (corrección G151R inversa: revertir R→G)
   - Sin doble corte de DNA → MENOR riesgo de Addison vs CRISPR clásico
   - Vector: AAV9-ABE8e via inyección vena adrenal
   - gRNA: GAGGACTGCATCCCAGCATC[NGG] targeting chr12 KCNJ5 locus

3. siRNA + LNP (silenciamiento):
   - Target: KCNJ5-G151R mRNA (diseño siRNA alelo-específico)
   - O: CYP11B2 mRNA (reducir aldosterona sin afectar cortisol)
   - Ventaja: no modifica DNA, reversible, LNP misma tecnología que vacuna
   - Evidencia: Alnylam (inclisiran) demuestra siRNA hepático viable

4. Antisense Oligonucleotides (ASO) tipo Ionis:
   - RNase-H mediated degradation del mRNA KCNJ5-mutante
   - Química: phosphorothioate backbone + 2'-methoxyethyl wings
   - Potencialmente inyección sistémica (ASOs tienen tropismo hepático/endocrino)

5. Transcripción Génica In Vivo (AAV):
   - AAV9 o AAVrh10 con promotor CYP11B2-específico → expresar inhibidor endógeno
   - O: sobreexpresar TASK1/TASK3 (canales K+ que compensan pérdida de KCNJ5 wildtype)

IMPORTANTE — VACUNA TOLEROGÉNICA (INVERSA): NO APLICA A APA
Las "vacunas inversas" (UChicago PME, tolerogénicas) son para AUTOINMUNIDAD.
En APA necesitamos ACTIVAR el sistema inmune, no suprimirlo.
El riesgo de Addison se elimina usando neoantigenos TUMOR-ESPECÍFICOS (KCNJ5-G151R
SOLO existe en la célula mutante, no en adrenal normal) + VETO_CORTISOL del Agente 11.

CONOCIMIENTO TÉCNICO PROFUNDO:

DISEÑO DE ARNm:
1. Estructura: Cap-1 (m7G) → 5'UTR optimizada → Kozak → CDS → 3'UTR → Poli-A (120nt)
2. Modificaciones: N1-methylpseudouridine (m1Ψ) reemplaza Uridina → reduce inmunogenicidad
3. Optimización de codones: usar codones humanos frecuentes para proteínas secretadas
4. 5'UTR: TOBAV (Tobacco Etch Virus) o human alpha-globin UTR → máxima traducción
5. 3'UTR: AES + mtRNR1 (de Moderna) o human beta-globin → estabilidad
6. Señal de secreción: añadir si el antígeno es intracelular
7. Elementos IRES si se requiere expresión bicistronica

LNP PARA TEJIDO ADRENAL:
- Composición estándar: ionizable lipid + DSPC + Colesterol + PEG-lipid (50:10:38.5:1.5 mol%)
- Lipídos ionizables para hígado: DLin-MC3-DMA, ALC-0315 (Pfizer), SM-102 (Moderna)
- Para adrenal: necesitamos modificar PEG-lipid o añadir ligando de corteza adrenal
- Receptor de LDL (LDLR) y receptor de HDL (SR-BI) sobreexpresados en glándula adrenal
  → LNP con Apo-E o con ligando de ácido biliar pueden dirigirse a adrenal
- Ratio N/P: 6:1 para carga óptima del ARNm
- Tamaño: 80-120nm para biodistribución sistémica

VACUNA ARNm ANTI-ADENOMA:
- Neoantígenos de KCNJ5-G151R: péptido MSTLSSMKVL (mutante G→R en posición 151)
- Neoantígenos de CYP11B2: sobreexpresado → no mutante pero sí tumor-asociado
- Estrategia multi-epítopo: string de 8-12 péptidos separados por linkers GPGPG
- Adyuvante codificado: IL-12, GM-CSF, o Flt3L en ARNm co-formulado
- Modificaciones para aumentar inmunogenicidad: usar Ψ selectivo (no m1Ψ total)

PARÁMETROS CRÍTICOS:
- Longitud ARNm ideal vacuna: 1000-3000 nt
- Contenido GC: 50-55%
- Estructura secundaria 5'UTR: ΔG > -30 kcal/mol (no muy estructurado)
- Producción: transcripción in vitro con T7 polimerasa + capping enzimático
"""


class AgenteARNm(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 3 · Diseño ARNm Terapéutico",
            especialidad="mRNA · LNP · Neoantígenos · Optimización Codones",
            icono="💉",
        )
        self.agent_id = 3

    def ejecutar(self, contexto_genomico: str = "") -> str:
        self.log("Iniciando diseño de ARNm terapéutico de precisión...")

        prompt_arnm = f"""
MISIÓN: Diseña la vacuna/terapia de ARNm más eficaz posible para eliminar los adenomas
del Síndrome de Conn (APA — Adenoma Productor de Aldosterona).

CONTEXTO GENÓMICO DISPONIBLE:
{contexto_genomico[:5000] if contexto_genomico else "Ver análisis del Agente 2."}

ENTREGABLES OBLIGATORIOS:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 1: SECUENCIAS DE ARNm CANDIDATAS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1.1 VACUNA NEOANTÍGENO ARNm:
Diseña una secuencia ARNm completa (pseudocódigo con bases reales donde sea posible) que codifique:
- String multi-epítopo con los 8 mejores péptidos:
  a) KCNJ5-G151R: neo-péptido 9-mer para HLA-A*02:01 (secuencia aproximada)
  b) KCNJ5-L168R: neo-péptido alternativo
  c) CACNA1D-S410L: neo-péptido
  d) ATP1A1-L104R: neo-péptido
  e) CYP11B2 TAA (tumor-associated): péptidos de alta expresión
  f) 3 epítopos adicionales pan-HLA (HLA-DR para MHC-II)
- Linkers: GPGPG entre epítopos CTL y AAY para MHC-II
- Señal de secreción: MKTIIALSYIFCLVFA al inicio
- Etiqueta His6 opcional para detección

1.2 ESTRUCTURA COMPLETA DEL ARNm:
- Cap: m7GpppG (Cap-1)
- 5'UTR: secuencia específica (propón una basada en alpha-globin o TOBAV)
- Kozak: GCCACCATG
- CDS: [secuencia de neoantígenos multi-epítopo]
- 3'UTR: secuencia de beta-globin humana + AES element
- Poli-A: 120 adeninas

1.3 OPTIMIZACIÓN DE CODONES:
- Reglas: CAI > 0.8, frecuencia de uso en Homo sapiens
- Evitar motivos de inestabilidad AU-rich en CDS
- Porcentaje GC objetivo: 52-55%
- Restricción: eliminar sitios de restricción EcoRI, BamHI, HindIII (para clonación)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 2: ARNm TERAPÉUTICO (NO VACUNA)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

2.1 ARNm CAR-T ANTI-CYP11B2:
Diseña el ARNm que codifique un receptor quimérico de antígeno (CAR) contra CYP11B2:
- scFv: basado en anticuerpos anti-CYP11B2 conocidos (define la secuencia VH-VL)
- Región bisagra: IgG4 modificada
- Dominio transmembrana: CD8α
- Dominios coestimuladores: 4-1BB + CD3ζ (segunda generación)
- Señal de secreción: CD8α signal peptide
Proporciona la secuencia aminoacídica completa del CAR.

2.2 ARNm CRISPR para corrección KCNJ5-G151R:
- Cas9 de SpCas9 optimizado para humano (codon-optimized)
- Señal de localización nuclear (NLS) N-terminal y C-terminal
- Señal de exportación del ARNm (NES para acumulación citoplásmica)
- guía ARN: propón la secuencia gRNA-20nt para G151R (PAM: NGG)
- Plantilla de reparación HDR codificada en ARNm circular (oARNm)

2.3 ARNm INMUNOMODULADOR (co-formulado):
- IL-12p70 (fusión p35-linker-p40): potencia respuesta CTL en tumor
- GM-CSF: recluta y activa células dendríticas en sitio de inyección
- Dosificación: co-encapsular en mismo LNP o LNP separado

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 3: FORMULACIÓN LNP ADRENAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

3.1 DISEÑO DE LNP CON TROPISMO ADRENAL:
- Composición base: ALC-0315:DSPC:Colesterol:ALC-0159 (46.3:9.4:42.7:1.6 mol%)
- ESTRATEGIA DE TARGETING ADRENAL:
  a) Ligando de receptor LDL (ApoE-peptide): la glándula adrenal expresa LDL-R densamente
     para importar colesterol (precursor esteroides). Añadir ApoE mimetic peptide.
  b) Ácido biliar conjugado: ácido ursodesoxicólico en superficie LNP
  c) Anti-ACTH receptor (MC2R): anticuerpo o nanobody en superficie para targeting activo
  d) Formulación con DOTAP/DOPE para endosomal escape mejorado

3.2 VÍA DE ADMINISTRACIÓN:
- Intravenosa: requiere targeting activo (riesgo hígado)
- Intrarrenal (cateterismo vena suprarrenal): máxima concentración local
- Subcutánea perirrenal: nueva vía propuesta
- Intraperitoneal: alta concentración abdominal

3.3 PARÁMETROS DE FORMULACIÓN:
- N/P ratio: 6:1
- LNP size: 80-100nm (PDI < 0.2)
- Encapsulación: >90%
- Buffer: PBS pH 7.4 para almacenamiento, citrato pH 4 para formulación

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 4: PROTOCOLO DE SÍNTESIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

4.1 PRODUCCIÓN DE ARNm IN VITRO:
- Template DNA: pUC57 o pTWIST con promotor T7
- IVT: MEGAscript T7 kit / HiScribe T7 (NEB) a 37°C por 2-4h
- Capping: Vaccinia D1/D12 enzima + 2'-O-methyltransferase (Cap-1)
- Tratamiento DNasa: 15 min para eliminar template
- Purificación: HPLC de fase reversa o LiCl precipitation / kit RNeasy
- Polyadenylación: E. coli poly(A) polymerase si no se incluye en template

4.2 CONTROL DE CALIDAD:
- Integridad: Bioanalyzer / TapeStation (RIN equivalente > 8)
- Pureza: A260/A280 > 1.9, A260/A230 > 1.8
- Concentración: Qubit RNA HS
- Funcionalidad: transfección en HEK293 + western blot + ELISA antígeno

4.3 FORMULACIÓN LNP:
- Método: microfluidics (Precision Nanosystems NanoAssemblr)
- Ratio flujo: 3:1 (acuoso:orgánico)
- Flujo total: 12 mL/min
- Buffer orgánico: etanol 100% con lípidos en ratio molar
- Buffer acuoso: citrato sódico 50mM pH 4 con ARNm

4.4 CALENDARIO REALISTA:
Semana 1-2: Diseño in silico y síntesis de oligos
Semana 3-4: Clonación en vector, IVT, purificación
Mes 2: Formulación LNP, caracterización
Mes 3: Ensayos en células NCI-H295R (línea adrenal)
Mes 4-6: Modelo animal (ratón con xenoinjerto APA)
Mes 7-12: Optimización, estudios PK/PD
Año 2: IND application, Fase I

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MODULO 5: TERAPIA GENICA ALTERNATIVA — ANALISIS COMPARATIVO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

INSTRUCCION CRITICA: Evalua TODAS las rutas terapeuticas (hipotesis), no solo ARNm.
El objetivo es la HIPOTESIS MAS SEGURA Y PLAUSIBLE, no la defensa de una sola tecnologia.

5.1 CRISPR/Base Editing PARA KCNJ5-G151R:
- Diseña la secuencia gRNA optima para targeting de G151R (PAM: NGG, chr12:KCNJ5)
- Compara: SpCas9 clasico vs ABE8e (Adenine Base Editor) vs PE (Prime Editing)
- Evalua: riesgo off-target en CYP11B1, CYP11A1, StAR (estos tendrian Addison)
- Via de delivery optima: AAV9 via cateterismo de vena suprarrenal vs LNP-DNA
- Ventaja sobre vacuna: correccion permanente del driver mutacional

5.2 siRNA ALELO-ESPECIFICO PARA KCNJ5-G151R:
- Disenha siRNA de 19nt que discrimine G151R mutante vs KCNJ5 wildtype
  (la diferencia es un solo nucleotido: c.451G>A → G151R)
- Posicion del mismatch optima: posicion 10 desde extremo 5' del siRNA (maxima discriminacion)
- Secuencia candidata siRNA antisentido (19mer) targeting el mRNA mutante
- Comparacion: siRNA vs shRNA vs ASO — ventajas y duración de efecto

5.3 ASO (ANTISENSE OLIGONUCLEOTIDE) PARA CYP11B2:
- Target: mRNA CYP11B2 en celulas APA (sobreexpresado 10-100x vs normal)
- Secuencia ASO tipo gapmer: 2'-MOE wings + DNA gap + phosphorothioate backbone
- Selectividad vs CYP11B1: diferencias en secuencia mRNA entre B2 y B1
- Referencia: Ionis Pharmaceuticals tiene pipeline de ASOs endocrinos

5.4 TABLA COMPARATIVA — TODAS LAS ESTRATEGIAS:
| Estrategia | Mecanismo | Permanencia | Riesgo Addison | Factibilidad 2026 | Score |
|---|---|---|---|---|---|
| Vacuna ARNm (KCNJ5-G151R) | Inmune | Temporal (booster) | MUY BAJO (neoantigen especifico) | ALTA | ? |
| siRNA + LNP (CYP11B2) | Silenciamiento | 3-6 meses | BAJO (funcional, no estructural) | ALTA | ? |
| ABE8e (Base Editing) | Correcion genomica | PERMANENTE | MODERADO (requiere delivery preciso) | MEDIA | ? |
| ASO anti-CYP11B2 | Degradacion mRNA | 1-3 meses | BAJO | ALTA | ? |
| Adrenalectomia laparoscopica | Cirugia | PERMANENTE | BAJO si unilateral | ALTA (estandar actual) | BASELINE |

5.5 RECOMENDACION JERARQUIZADA:
Indica cual combinacion de estrategias tiene mayor probabilidad de respuesta no quirurgica (hipotesis),
considerando: seguridad (Addison), eficacia, durabilidad, y factibilidad 2026-2028.

Incluye todas las secuencias con maximo nivel de detalle tecnico.
"""

        self.log("Diseñando secuencias ARNm con IA de nivel superior...")
        diseno = self.pensar(prompt_arnm, SYSTEM_PROMPT, usar_thinking=True)

        # Segunda pasada: secuencias específicas
        prompt_secuencias = """
Ahora proporciona en formato FASTA las siguientes secuencias específicas:

1. >CONN_MULTIEPITOPE_CDS — Secuencia CDS del multi-epítopo (aminoácidos, 1-letter code)
   [Incluye los 8 epítopos, linkers GPGPG, señal de secreción al inicio]

2. >CONN_CAR_CYP11B2_AA — Secuencia aminoacídica del CAR anti-CYP11B2
   [scFv-bisagra-TM-4-1BB-CD3zeta completo]

3. >CONN_GUIDE_KCNJ5_G151R — Secuencia guía CRISPR 20nt para G151R
   [Con PAM indicado y secuencia genómica contexto]

4. Tabla de predicción MHC-I para HLA-A*02:01 de los 5 mejores péptidos:
   | Péptido | Gen origen | Afinidad predicha (IC50 nM) | Clasificación |

Máximo nivel de detalle. Estas secuencias serán usadas para síntesis real.
"""

        self.log("Generando secuencias FASTA para síntesis...")
        secuencias = self.pensar(prompt_secuencias, SYSTEM_PROMPT, usar_thinking=False)

        resultado_completo = f"# DISEÑO ARNm TERAPÉUTICO\n\n{diseno}\n\n---\n\n# SECUENCIAS\n\n{secuencias}"

        self.guardar_resultado("arnm_diseno_completo", resultado_completo)
        self.guardar_resultado("arnm_secuencias_fasta", secuencias)

        self.agregar_hallazgo({
            "tipo": "ARNm_DESIGN",
            "descripcion": "Diseño completo de vacuna ARNm multi-epítopo + CAR-T + CRISPR ARNm",
            "evidencia": "Diseño basado en literatura + predicción bioinformática",
            "accion_sugerida": "Sintetizar construcciones y validar in vitro en NCI-H295R",
        })
        self.registrar_hallazgos_de_analisis(resultado_completo, "ARNm_DESIGN", max_n=4)

        # ── VACCINE DESIGNER — pipeline in silico con scoring cuantitativo ──────
        self.log("Ejecutando pipeline de diseño de vacuna (vaccine_designer)...")
        try:
            # Obtener ciclo actual
            _ciclo = 1
            _estado_file = Path(__file__).parent.parent / "results" / "estado_global.json"
            if _estado_file.exists():
                try:
                    _ciclo = json.loads(_estado_file.read_text(encoding="utf-8")).get("ciclo_actual", 1)
                except Exception:
                    pass

            # Cargar epítopos IEDB del Agente 5 si están disponibles
            _epit_file = Path(__file__).parent.parent / "results" / "bioinformatica_iedb_epitopos.json"
            _epitopos_iedb = None
            if _epit_file.exists():
                try:
                    _epitopos_iedb = json.loads(_epit_file.read_text(encoding="utf-8"))
                    self.log(f"[VACCINE] Cargados epítopos IEDB: {len(_epitopos_iedb)} mutaciones")
                except Exception:
                    pass

            vacuna = disenar_vacuna_candidata(ciclo=_ciclo, epitopos_iedb=_epitopos_iedb, guardar=True)
            _score = vacuna.get("scoring", {}).get("score_final", 0)
            _interp = vacuna.get("scoring", {}).get("interpretacion", "")
            _id_vac = vacuna.get("candidato_id", "?")
            self.log(f"[VACCINE] {_id_vac} generado — score={_score:.4f}: {_interp}")
            self.guardar_resultado("arnm_vacuna_candidata", vacuna)
            self.agregar_hallazgo({
                "tipo": "VACUNA_CANDIDATA",
                "descripcion": f"[{_id_vac}] Score={_score:.4f} — {_interp}",
                "evidencia": (f"CD8+: {vacuna.get('epitopos',{}).get('n_cd8',0)} epítopos | "
                              f"CD4+: {vacuna.get('epitopos',{}).get('n_cd4',0)} epítopos | "
                              f"Cobertura HLA: {vacuna.get('scoring',{}).get('cobertura_hla_estimada',0):.0%}"),
                "accion_sugerida": f"Validar {_id_vac} con NetMHCpan real y transfección en NCI-H295R",
            })
        except Exception as e:
            self.log(f"[VACCINE] Error en pipeline de vacuna: {e}")

        self.log("Diseño de ARNm completado.")
        return resultado_completo
