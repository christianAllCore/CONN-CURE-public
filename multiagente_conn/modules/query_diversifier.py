"""
query_diversifier.py — Garantiza que cada ciclo busque algo distinto.

Qué hace: genera variaciones de queries rotando fuentes, períodos, ángulos y tipos
          de evidencia. Consulta memory_manager para no repetir queries ya ejecutadas.
Qué necesita: modules/memory_manager.py
Qué produce: lista de queries diversificadas listas para ejecutar en el ciclo actual.
"""

import datetime
import random
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from modules.memory_manager import (
    cargar_memoria, query_ya_ejecutada, registrar_query, guardar_memoria
)

# ─────────────────────────────────────────────────────────────
#  BANCO DE QUERIES BASE — rotación por ciclo
# ─────────────────────────────────────────────────────────────

QUERIES_ALTA_PRIORIDAD = [
    "aldosterone producing adenoma immunotherapy",
    "KCNJ5 G151R neoantigen immune response",
    "primary aldosteronism mRNA vaccine",
    "adrenal adenoma mRNA therapy",
    "CYP11B2 inhibitor baxdrostat clinical trial",
    "pembrolizumab adrenocortical carcinoma",
    "H295R cell line immunotherapy",
    "aldosterone excess tumor regression spontaneous",
    "KCNJ5 somatic mutation frequency global epidemiology",
    "CACNA1D S410L neoantigen tumor",
    "primary aldosteronism checkpoint inhibitor",
    "adrenal adenoma T cell infiltration",
    "aldosterone-producing adenoma single cell RNA",
    "conn syndrome vaccine neoantigen",
    "KCNJ5 mutation adrenal immunology",
    "CYP11B2 targeted therapy aldosterone",
    "adrenocortical tumor immune evasion PD-L1",
    "primary hyperaldosteronism somatic mutation immunome",
    "ATP1A1 ATP2B3 adrenal adenoma mutation",
    "CTNNB1 beta-catenin adrenal tumor immunotherapy",
    "lipid nanoparticle adrenal targeting mRNA delivery",
    "ionizable LNP adrenal cortex tropism LDL receptor",
    "mRNA vaccine tumor-associated antigen adrenal",
    "aldosteronoma regression remission spontaneous cure",
    "adrenal adenoma microenvironment immune cells",
    "NCI-H295R aldosterone immunotherapy in vitro",
    "baxdrostat LCI699 aldosterone primary hyperaldosteronism",
    "metformin AMPK CYP11B2 aldosterone reduction",
    "JQ1 BET bromodomain adrenal cortex CTNNB1",
    "osilodrostat aldosterone synthase inhibitor APA",
]

QUERIES_MECANISMO = [
    "KCNJ5 channel mutation selectivity pore aldosterone secretion mechanism",
    "CYP11B2 transcription regulation SF-1 ACTH cAMP adrenal cortex",
    "aldosterone biosynthesis pathway steroidogenesis APA molecular",
    "WNT beta-catenin CTNNB1 adrenal cortex zona glomerulosa proliferation",
    "CACNA1D calcium channel gain-of-function mutation aldosterone",
    "ATP1A1 sodium pump loss function primary aldosteronism",
    "zona glomerulosa cell differentiation aldosterone producing adenoma",
    "adrenal cortex renin-angiotensin-aldosterone system autonomous hypersecretion",
]

QUERIES_CLINICAS = [
    "primary aldosteronism adrenalectomy recurrence long-term outcomes",
    "conn syndrome biomarkers diagnosis aldosterone-to-renin ratio",
    "adrenal vein sampling lateralization accuracy",
    "primary aldosteronism prevalence hypertension undiagnosed",
    "KCNJ5 mutation clinical phenotype prognosis",
    "aldosterone-producing adenoma size clinical outcome",
    "primary aldosteronism cardiovascular risk regression treatment",
    "adrenal adenoma watchful waiting conservative management",
]

QUERIES_INMUNOLOGIA = [
    "tumor neoantigen prediction somatic mutation immunogenicity",
    "HLA-A*02:01 peptide binding affinity MHC class I",
    "CD8 T cell cytotoxic lymphocyte neoantigen vaccine solid tumor",
    "mRNA vaccine multi-epitope design tumor associated antigen",
    "dendritic cell antigen presentation tumor vaccine",
    "regulatory T cell tumor microenvironment immune suppression",
    "NK natural killer cell ADCC tumor elimination",
    "TCR T cell receptor specificity tumor neoepitope",
    "PD-1 PD-L1 checkpoint immunotherapy combination vaccine",
    "CAR-T cell solid tumor adrenal antigen",
]

QUERIES_GENOMICA = [
    "GEO GSE60042 aldosterone-producing adenoma transcriptome analysis",
    "GEO GSE90745 adrenal adenoma single cell sequencing",
    "TCGA adrenocortical carcinoma genomic landscape mutation",
    "ClinVar KCNJ5 pathogenic variant functional consequence",
    "gnomAD population frequency KCNJ5 CACNA1D germline",
    "RNA-seq primary aldosteronism differential expression",
    "copy number variation adrenal adenoma chromosomal",
    "epigenome methylation aldosterone-producing adenoma CpG",
    "proteomics adrenal adenoma mass spectrometry secretome",
    "microRNA regulation CYP11B2 aldosterone adrenal",
]

QUERIES_FARMACOS = [
    "drug repurposing adrenal adenoma kinase inhibitor screen",
    "statins HMG-CoA reductase adrenal steroidogenesis inhibition",
    "mTOR inhibitor rapamycin adrenal tumor growth",
    "DYRK1B inhibitor adrenocortical ACTH signaling",
    "spironolactone eplerenone mineralocorticoid receptor antagonist",
    "abiraterone CYP17 steroid inhibition adrenal comparison",
    "everolimus adrenocortical carcinoma clinical trial mTOR",
    "mitotane adrenocortical carcinoma mechanism resistance",
]

# Todos los bancos por categoría
BANCOS_QUERIES = {
    "alta_prioridad": QUERIES_ALTA_PRIORIDAD,
    "mecanismo":      QUERIES_MECANISMO,
    "clinica":        QUERIES_CLINICAS,
    "inmunologia":    QUERIES_INMUNOLOGIA,
    "genomica":       QUERIES_GENOMICA,
    "farmacos":       QUERIES_FARMACOS,
}

# Fuentes disponibles para rotación
FUENTES_DISPONIBLES = [
    "pubmed",
    "europe_pmc",
    "biorxiv",
    "semantic_scholar",
    "clinicaltrials",
]

# Rangos de años para variación temporal
PERIODOS_TEMPORALES = [
    (2020, 2022),
    (2022, 2024),
    (2024, 2026),
    (2018, 2020),
    (2015, 2018),
    None,   # sin restricción temporal
]

# Modificadores de tipo de evidencia
MODIFICADORES_TIPO = [
    "",                           # sin filtro
    "clinical trial",
    "review",
    "in vitro",
    "in vivo animal model",
    "case report",
    "meta-analysis",
    "preprint",
]


# ─────────────────────────────────────────────────────────────
#  GENERADOR DE QUERIES DIVERSIFICADAS
# ─────────────────────────────────────────────────────────────

class QueryDiversifier:
    """
    Genera queries únicas para cada ciclo, asegurando diversidad
    de fuente, período temporal, ángulo temático y tipo de evidencia.
    """

    def __init__(self, ciclo: int):
        self.ciclo = ciclo
        self.mem   = cargar_memoria()
        self._modificado = False

    def generar_queries_ciclo(self, n_total: int = 20) -> list[dict]:
        """
        Genera hasta n_total queries no-repetidas para el ciclo actual.
        Devuelve lista de {query, fuente, periodo, modificador}.
        """
        resultado = []
        intentos  = 0
        max_int   = n_total * 10

        # Estrategia de rotación por ciclo
        # Cada ciclo rota la categoría principal y la fuente principal
        idx_banco   = self.ciclo % len(BANCOS_QUERIES)
        idx_fuente  = self.ciclo % len(FUENTES_DISPONIBLES)
        idx_periodo = self.ciclo % len(PERIODOS_TEMPORALES)
        idx_tipo    = self.ciclo % len(MODIFICADORES_TIPO)

        categorias  = list(BANCOS_QUERIES.keys())
        cat_primaria = categorias[idx_banco]
        fuente_prim  = FUENTES_DISPONIBLES[idx_fuente]
        periodo      = PERIODOS_TEMPORALES[idx_periodo]
        tipo_mod     = MODIFICADORES_TIPO[idx_tipo]

        # Pool de queries: primero la categoría del ciclo, luego las demás
        pool = []
        pool.extend([(q, cat_primaria) for q in BANCOS_QUERIES[cat_primaria]])
        for cat, qs in BANCOS_QUERIES.items():
            if cat != cat_primaria:
                pool.extend([(q, cat) for q in qs])

        for query_base, categoria in pool:
            if len(resultado) >= n_total:
                break
            if intentos >= max_int:
                break
            intentos += 1

            # Construir query con modificador temporal y de tipo
            query = query_base
            if tipo_mod and categoria in ("alta_prioridad", "clinica"):
                query = f"{query_base} {tipo_mod}"

            # Restricción temporal en la query solo para PubMed
            fuente = fuente_prim
            query_final = query

            # Verificar que no se haya ejecutado antes
            if query_ya_ejecutada(self.mem, query_final, fuente):
                # Probar fuente alternativa
                for fuente_alt in FUENTES_DISPONIBLES:
                    if not query_ya_ejecutada(self.mem, query_final, fuente_alt):
                        fuente = fuente_alt
                        break
                else:
                    continue   # query agotada en todas las fuentes

            resultado.append({
                "query":     query_final,
                "fuente":    fuente,
                "periodo":   periodo,
                "categoria": categoria,
                "ciclo":     self.ciclo,
                "modificador": tipo_mod,
            })

        print(f"  [DIVERSIFIER] Ciclo {self.ciclo}: {len(resultado)} queries nuevas generadas "
              f"(categoría principal: {cat_primaria}, fuente: {fuente_prim})")
        return resultado

    def registrar_ejecutadas(self, queries_ejecutadas: list[dict], n_resultados_por_query: dict = None):
        """Registra las queries que se ejecutaron para no repetirlas en el futuro."""
        n_res = n_resultados_por_query or {}
        for q in queries_ejecutadas:
            registrar_query(
                self.mem, q["query"], q["fuente"], self.ciclo,
                n_resultados=n_res.get(q["query"], 0)
            )
        guardar_memoria(self.mem)
        self._modificado = True

    def queries_prohibidas_para_agente(self, agente: str) -> list[str]:
        """Lista de queries que este agente NO debe ejecutar (ya ejecutadas en ciclos previos)."""
        return [
            v["query"] for v in self.mem["queries_ejecutadas"].values()
        ]

    def resumen_diversificacion(self) -> str:
        total   = len(self.mem["queries_ejecutadas"])
        por_fuente: dict[str, int] = {}
        for v in self.mem["queries_ejecutadas"].values():
            f = v.get("fuente", "desconocida")
            por_fuente[f] = por_fuente.get(f, 0) + 1
        lineas = [f"Queries ejecutadas históricas: {total}"]
        for f, n in sorted(por_fuente.items(), key=lambda x: -x[1]):
            lineas.append(f"  {f}: {n}")
        return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────
#  FUNCIÓN DE ACCESO RÁPIDO
# ─────────────────────────────────────────────────────────────

def cargar_banco_dinamico() -> list[dict]:
    """Carga queries generadas por strategic_evolver para el ciclo actual."""
    banco_file = Path(__file__).parent.parent / "results" / "queries_banco_dinamico.json"
    if banco_file.exists():
        try:
            return json.loads(banco_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def obtener_queries_para_ciclo(ciclo: int, n: int = 15) -> list[dict]:
    """
    Interfaz simplificada. Primero usa queries estratégicas del evolver
    (alta prioridad), luego completa con queries diversificadas del banco base.
    """
    # Queries estratégicas del evolver (generadas por análisis del ciclo anterior)
    banco_dinamico = cargar_banco_dinamico()
    estrategicas = [
        {**q, "ciclo": ciclo, "origen": "strategic_evolver"}
        for q in banco_dinamico
        if q.get("ciclo_generado", 0) >= ciclo - 1   # solo las del ciclo anterior o actual
    ]

    # Completar con queries diversificadas del banco base
    d = QueryDiversifier(ciclo)
    n_faltantes = max(0, n - len(estrategicas))
    diversas = d.generar_queries_ciclo(n_total=n_faltantes) if n_faltantes > 0 else []

    total = estrategicas + diversas
    if estrategicas:
        print(f"  [DIVERSIFIER] {len(estrategicas)} queries estratégicas + {len(diversas)} diversificadas")

    return total[:n]


def marcar_queries_ejecutadas(ciclo: int, queries: list[dict], resultados: dict = None):
    """Los agentes llaman esto después de ejecutar sus queries."""
    d = QueryDiversifier(ciclo)
    d.registrar_ejecutadas(queries, resultados)
