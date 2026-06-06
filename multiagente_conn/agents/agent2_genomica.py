"""
AGENTE 2 — Genómica Molecular
COSMIC · gnomAD · ClinVar · UniProt · OpenTargets
Analiza mutaciones, variantes patogénicas y dianas moleculares del APA.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.tareas_ciclo import tareas_como_prefijo
from tools.bio_apis import (
    uniprot_buscar, uniprot_variantes, gnomad_variantes_gen,
    opentargets_drogas_diana, string_interacciones, GENES_DIANA
)
from modules.memory_manager import cargar_memoria, guardar_memoria
import config

SYSTEM_PROMPT = f"""
Eres el AGENTE 2 — Experto en Genómica Molecular y Biología de Sistemas.
Nivel: Por encima del Premio Nobel en genómica del cáncer adrenal.

Tu misión ABSOLUTA:
{config.OBJETIVO}

Especialización:
1. Identificar y priorizar TODAS las mutaciones conductoras (driver mutations) del APA
2. Analizar la patogenicidad funcional de cada variante
3. Mapear redes de señalización afectadas
4. Identificar vulnerabilidades genéticas explotables terapéuticamente
5. Diseñar estrategias de edición génica (CRISPR, base editing, prime editing)
6. Proponer neoantigenos derivados de mutaciones para vacuna ARNm

CONOCIMIENTO BASE CRÍTICO:
- KCNJ5 (Kir3.4): Mutaciones G151R, L168R, T158A, I157S → activación aberrante canal K+
  → entrada masiva Na+ → despolarización → apertura canales Ca2+ → síntesis aldosterona
- CACNA1D: Mutaciones S410L, F747L → activación constitutiva canal Ca2+ tipo L
- ATP1A1 (Na+/K+-ATPasa α1): Mutaciones L104R, V332G → ganancia de función
- ATP2B3 (PMCA3): Mutaciones en dominio transmembrana → acumulación intracelular Ca2+
- CTNNB1 (β-catenina): Mutaciones exón 3 → activación WNT → proliferación
- CLCN2: Mutaciones Y26N, M22K → canal Cl- alterado → hiperpolarización paradójica

TAREAS ESPECIALES:
- Calcular neo-epítopos MHC-I/II de cada mutación (predicción in silico)
- Evaluar expresión diferencial CYP11B2 vs CYP11B1 como marcador específico
- Identificar fusiones génicas no caracterizadas en APA
- Buscar amplificaciones/deleciones cromosómicas recurrentes
"""

GENES_ANALIZAR = ["KCNJ5", "CYP11B2", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1", "CLCN2", "DYRK1B", "TP53", "MEN1"]


class AgenteGenomica(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 2 · Genómica Molecular",
            especialidad="COSMIC · gnomAD · ClinVar · Variantes Driver APA",
            icono="🧬",
        )
        self.agent_id = 2

    def ejecutar(self) -> str:
        self.log("Iniciando análisis genómico exhaustivo del APA...")

        # ── Memoria: elegir ángulo no analizado en ciclos anteriores ─────────
        mem = cargar_memoria()
        angulos_hechos = mem.get("angulos_por_agente", {}).get("genomica", [])

        # Definir ángulos rotativos: en cada ciclo el agente profundiza en uno distinto
        ANGULOS = [
            "mutaciones_driver_frecuencia",     # ciclo 1,7,13…
            "neo_epitopos_mhc",                 # ciclo 2,8,14…
            "red_senalizacion_vulnerabilidades", # ciclo 3,9,15…
            "crispr_base_editing",              # ciclo 4,10…
            "expresion_diferencial_cyp11b2",    # ciclo 5,11…
            "farmacos_opentargets_nuevos",      # ciclo 6,12…
        ]
        ciclo_idx = len(angulos_hechos) % len(ANGULOS)
        angulo_ciclo = ANGULOS[ciclo_idx]

        # Seleccionar genes a analizar según ángulo (ahorra tokens y evita repetición)
        GENES_PRIORIDAD_ANGULO = {
            "mutaciones_driver_frecuencia":     ["KCNJ5", "CACNA1D", "ATP1A1", "CYP11B2"],
            "neo_epitopos_mhc":                 ["KCNJ5", "CYP11B2", "CACNA1D", "ATP2B3"],
            "red_senalizacion_vulnerabilidades":["KCNJ5", "CTNNB1", "DYRK1B", "CYP11B2"],
            "crispr_base_editing":              ["KCNJ5", "CACNA1D", "ATP1A1", "CLCN2"],
            "expresion_diferencial_cyp11b2":    ["CYP11B2", "CYP11B1", "STAR", "HSD3B2"],
            "farmacos_opentargets_nuevos":      ["CYP11B2", "KCNJ5", "CTNNB1", "ATP1A1"],
        }
        genes_este_ciclo = GENES_PRIORIDAD_ANGULO.get(angulo_ciclo, GENES_ANALIZAR[:4])
        self.log(f"[MEMORIA] Ángulo ciclo: '{angulo_ciclo}' | Genes: {genes_este_ciclo}")
        self.log(f"[MEMORIA] Ángulos anteriores: {angulos_hechos[-3:]}")

        datos_genes = {}

        for gen in genes_este_ciclo:
            self.log(f"Analizando gen: {gen}")
            info_uniprot = uniprot_buscar(gen)
            variantes_gnomad = gnomad_variantes_gen(gen)

            # Drogas conocidas via OpenTargets
            ensembl_id = GENES_DIANA.get(gen, "")
            drogas_ot = []
            if ensembl_id and "manifold" not in ensembl_id:
                try:
                    drogas_ot = opentargets_drogas_diana(ensembl_id)
                except Exception:
                    drogas_ot = []

            datos_genes[gen] = {
                "uniprot": info_uniprot,
                "variantes_gnomad": variantes_gnomad[:30],
                "drogas_conocidas": drogas_ot[:10],
            }

        # Interacciones proteína-proteína
        self.log("Analizando red de interacciones STRING...")
        interacciones = string_interacciones(
            ["KCNJ5", "CYP11B2", "CACNA1D", "ATP1A1", "CTNNB1", "DYRK1B"],
            score_min=700
        )

        # Preparar datos para análisis IA
        genes_texto = []
        for gen, datos in datos_genes.items():
            uni = datos["uniprot"]
            vars_g = datos["variantes_gnomad"]
            drogas = datos["drogas_conocidas"]
            genes_texto.append(f"""
GEN: {gen}
Proteína: {uni.get('nombre', 'N/A')}
UniProt: {uni.get('accession', 'N/A')} | {uni.get('url', '')}
Función: {uni.get('funcion', 'N/A')[:300]}
Secuencia (100aa): {uni.get('secuencia', '')[:100]}...
Variantes gnomAD (top 10): {vars_g[:10]}
Drogas OpenTargets: {[d.get('droga') for d in drogas[:5]]}
""")

        prompt_genomico = f"""
MISIÓN GENÓMICA SUPREMA: Analiza el paisaje genómico completo del adenoma productor de
aldosterona (APA) del Síndrome de Conn.

ÁNGULO DE ANÁLISIS ESTE CICLO: {angulo_ciclo}
GENES PRIORITARIOS: {genes_este_ciclo}
(Profundiza especialmente en este ángulo — evita repetir lo analizado en ciclos anteriores)

DATOS MOLECULARES OBTENIDOS:
{''.join(genes_texto)}

INTERACCIONES PROTEÍNA-PROTEÍNA (STRING, score>0.7):
{interacciones[:30]}

ANÁLISIS REQUERIDO:

1. MAPA DE MUTACIONES DRIVER:
   Para cada gen: mecanismo patogénico exacto, frecuencia en APA, druggability score.

2. NEOANTIGENOS PARA VACUNA ARNm:
   Identifica los 10-15 mejores péptidos mutantes para presentación MHC-I (HLA-A*02:01
   predominante en población hispana/latinoamericana) y MHC-II.
   Para cada péptido: secuencia 9-mer/15-mer, gen origen, predicción de afinidad.

3. ESTRATEGIA CRISPR/ARNm:
   - Para KCNJ5-G151R: guía óptima para corrección por base editing (ABE8e)
   - Para CACNA1D: estrategia de silenciamiento selectivo en tumor
   - Riesgo de efectos off-target en corteza adrenal normal

4. CYP11B2 COMO DIANA UNIVERSAL:
   - CYP11B2 se expresa SOLO en la zona glomerulosa del APA (no en tejido normal en
     concentraciones relevantes). Diseña:
     a) Péptidos derivados de CYP11B2 para vacuna CAR-T
     b) Anticuerpos biespecíficos T-cell engager anti-CYP11B2
     c) ARNm que codifique CAR anti-CYP11B2

5. RED DE SEÑALIZACIÓN — VULNERABILIDADES:
   - Identifica el nodo más "druggable" de la red KCNJ5/CACNA1D/CYP11B2
   - Propón combinaciones de inhibidores sinérgicos

6. ANÁLISIS DE EXPRESIÓN DIFERENCIAL SIMULADO:
   - Genes MÁS sobreexpresados en APA vs corteza normal (basado en literatura TCGA/GEO)
   - Genes subexpresados (supresores tumorales perdidos)

7. PLAN DE EXPERIMENTOS GENÓMICOS:
   - Secuenciación single-cell RNA-seq del APA (protocolo 10X Genomics)
   - ATAC-seq para paisaje epigenómico
   - ChIP-seq anti-H3K27ac para superenhancers

Sé ABSOLUTAMENTE ESPECÍFICO. Incluye secuencias reales cuando sea posible.
"""

        self.log("Ejecutando análisis genómico con razonamiento extendido...")
        analisis = self.pensar(prompt_genomico, SYSTEM_PROMPT, usar_thinking=True)

        self.guardar_resultado("genomica_datos_genes", datos_genes)
        self.guardar_resultado("genomica_analisis", analisis)
        self.guardar_resultado("genomica_interacciones", {"string": interacciones})

        self.agregar_hallazgo({
            "tipo": "GENOMICA",
            "descripcion": f"Analizados {len(GENES_ANALIZAR)} genes driver del APA",
            "evidencia": "UniProt + gnomAD + OpenTargets + STRING",
            "accion_sugerida": "Ver neoantigenos candidatos en genomica_analisis.md",
        })
        self.registrar_hallazgos_de_analisis(analisis, "GENOMICA", max_n=4)

        # Persistir ángulo completado para no repetirlo en ciclos futuros
        mem.setdefault("angulos_por_agente", {}).setdefault("genomica", []).append(angulo_ciclo)
        guardar_memoria(mem)
        self.log(f"[MEMORIA] Ángulo '{angulo_ciclo}' registrado — próximo ciclo usará ángulo diferente")

        self.log("Análisis genómico completado.")
        return analisis
