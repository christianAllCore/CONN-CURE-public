"""
Sistema de queries dinámicas: Agent 8 genera queries focalizadas,
Agent 10 convierte hipótesis en queries, Agent 1 las ejecuta el ciclo siguiente.
La búsqueda se vuelve más inteligente con cada ciclo.
"""
import json
import re
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).parent.parent
QUERIES_FILE = ROOT / "results" / "queries_focalizadas.json"


# ─────────────────────────────────────────────────────────────
#  GUARDADO — usado por Agent 8 y Agent 10
# ─────────────────────────────────────────────────────────────

def guardar_queries_del_director(ciclo: int, texto_blueprint: str) -> list:
    """
    Extrae queries del blueprint del Agent 8 con regex flexible.
    Acepta:
      QUERY_PUBMED: "..." o QUERY_PUBMED: ...
      QUERY_PUBMED: '...'
      - "query en bullet"
      1. "query numerada"
      Texto libre que parezca query PubMed (tiene [tiab], AND, OR, comillas)
    """
    queries = []

    # — Patrón 1: QUERY_PUBMED: con comillas dobles, simples o sin comillas
    for pat in [
        r'QUERY_PUBMED:\s*"([^"\n]{15,})"',       # dobles
        r"QUERY_PUBMED:\s*'([^'\n]{15,})'",        # simples
        r'QUERY_PUBMED:\s*([^\n"\']{15,})',         # sin comillas
    ]:
        for m in re.finditer(pat, texto_blueprint, re.IGNORECASE):
            q = m.group(1).strip().rstrip(".")
            if q and len(q) > 15 and q not in [x["query"] for x in queries]:
                queries.append({"query": q, "fuente": "pubmed", "ciclo_origen": ciclo})

    # — Patrón 2: bullets con texto que parece query científica
    if len(queries) < 5:
        for m in re.finditer(r'^[\-\*•]\s+"?([^"\n]{20,})"?\s*$', texto_blueprint, re.MULTILINE):
            q = m.group(1).strip().strip('"').strip("'")
            if _parece_query_cientifica(q) and q not in [x["query"] for x in queries]:
                queries.append({"query": q, "fuente": "pubmed", "ciclo_origen": ciclo})

    # — Patrón 3: listas numeradas que parezcan queries
    if len(queries) < 5:
        for m in re.finditer(r'^\d+[\.\)]\s+"?([^"\n]{20,})"?\s*$', texto_blueprint, re.MULTILINE):
            q = m.group(1).strip().strip('"').strip("'")
            if _parece_query_cientifica(q) and q not in [x["query"] for x in queries]:
                queries.append({"query": q, "fuente": "pubmed", "ciclo_origen": ciclo})

    # — Patrón 4: líneas entre comillas dobles que parezcan queries
    if len(queries) < 3:
        for m in re.finditer(r'"([A-Z][^"]{20,}(?:AND|OR|\[tiab\]|\[MeSH\])[^"]{5,})"',
                             texto_blueprint):
            q = m.group(1).strip()
            if q not in [x["query"] for x in queries]:
                queries.append({"query": q, "fuente": "pubmed", "ciclo_origen": ciclo})

    # Deduplica y limita
    vistas = set()
    unicas = []
    for q in queries:
        k = q["query"].lower()[:60]
        if k not in vistas:
            vistas.add(k)
            unicas.append(q)

    if unicas:
        _merge_queries_file(ciclo, unicas)
        print(f"  [QUERIES] {len(unicas)} queries focalizadas guardadas para Ciclo {ciclo + 1}")
    else:
        print(f"  [QUERIES] No se encontraron queries en el blueprint del Director "
              f"(ciclo {ciclo}). Agent 1 usará QueryDiversifier.")

    return unicas


def guardar_queries_de_hipotesis(ciclo: int, hipotesis: list) -> list:
    """
    Agent 10 llama esto para convertir sus hipótesis emergentes en queries PubMed.
    Regla: cada hipótesis produce 1-2 queries específicas extraídas de su texto.
    """
    queries = []
    genes_clave = ["KCNJ5", "CYP11B2", "CACNA1D", "ATP1A1", "CTNNB1", "ATP2B3", "CLCN2"]

    for hip in hipotesis:
        if len(hip) < 30:
            continue
        # Extraer genes mencionados en la hipótesis
        genes_en_hip = [g for g in genes_clave if g.lower() in hip.lower()]
        # Query base: combinar genes encontrados + palabras clave de la hipótesis
        palabras = re.findall(r'\b[A-Za-z]{4,}\b', hip)
        terminos_bio = [p for p in palabras
                        if p.lower() not in _STOPWORDS_META][:4]

        if genes_en_hip:
            query = f"{genes_en_hip[0]} {' '.join(terminos_bio[:3])} aldosterone adenoma"
        else:
            query = f"{' '.join(terminos_bio[:4])} aldosterone producing adenoma"

        query = query[:120].strip()
        if len(query) > 25 and _es_query_biomedica_valida(query) and query not in [q["query"] for q in queries]:
            queries.append({
                "query": query,
                "fuente": "pubmed",
                "ciclo_origen": ciclo,
                "origen": "hipotesis_agent10",
            })

    if queries:
        _merge_queries_file(ciclo, queries)
        print(f"  [QUERIES-HIP] {len(queries)} queries de hipótesis Agent 10 guardadas")

    return queries


# ─────────────────────────────────────────────────────────────
#  CARGA — usado por Agent 1
# ─────────────────────────────────────────────────────────────

def cargar_queries_focalizadas() -> list:
    """Lee las queries focalizadas (de Agent 8 + Agent 10) para el ciclo actual."""
    if not QUERIES_FILE.exists():
        return []
    try:
        datos = json.loads(QUERIES_FILE.read_text(encoding="utf-8"))
        queries = datos.get("queries", [])
        queries = [q for q in queries if _es_query_biomedica_valida(q.get("query", ""))]
        # Ordenar: primero las del Director (mayor peso), luego las de hipótesis
        director = [q for q in queries if q.get("origen") != "hipotesis_agent10"]
        hipotesis = [q for q in queries if q.get("origen") == "hipotesis_agent10"]
        return director + hipotesis
    except Exception:
        return []


def limpiar_queries_antiguas(ciclo_actual: int):
    """Elimina queries de más de 2 ciclos de antigüedad."""
    if not QUERIES_FILE.exists():
        return
    try:
        datos = json.loads(QUERIES_FILE.read_text(encoding="utf-8"))
        queries = datos.get("queries", [])
        recientes = [q for q in queries
                     if ciclo_actual - q.get("ciclo_origen", 0) <= 2
                     and _es_query_biomedica_valida(q.get("query", ""))]
        datos["ciclo"] = ciclo_actual
        datos["timestamp"] = datetime.now().isoformat()
        datos["queries"] = recientes
        QUERIES_FILE.write_text(
            json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────
#  INTERNOS
# ─────────────────────────────────────────────────────────────

# ── Palabras meta que NO deben aparecer como términos de búsqueda ─────────────
# Son etiquetas de sección del análisis de IA (en español e inglés)
_STOPWORDS_META = {
    # Inglés
    "that", "this", "with", "then", "because", "when", "where", "have", "will",
    "would", "could", "should", "also", "their", "into", "from", "which", "these",
    "were", "been", "being", "does", "doing", "done", "each", "such", "than",
    "more", "most", "some", "both", "very", "just", "only", "even", "than",
    # Español genérico
    "para", "como", "este", "esta", "estos", "estas", "sobre", "entre", "entonces",
    "porque", "hipotesis", "siendo", "elaboraciones", "ciclos", "ciclo", "nueva",
    "nuevas", "nuevo", "nuevos", "emergentes", "testables", "alternativas",
    "ordenadas", "central", "director", "propuesta", "propuestas", "análisis",
    "analisis", "basado", "mediante", "todos", "todas", "cada", "parte", "fase",
    "nivel", "tipo", "forma", "debe", "seria", "requiere", "permite", "puede",
    "tiene", "existe", "presenta", "general", "especifica", "especifico",
    "importante", "principal", "mayor", "menor", "estudio", "estudios", "datos",
    "resultados", "diferentes", "efectos", "esos", "esas", "otras", "otros",
    "mismo", "misma", "hacia", "desde", "hasta", "según", "segun", "también",
    "tambien", "además", "ademas", "dentro", "través", "traves", "cuando",
    "donde", "como", "quien", "cuales", "cuanto", "cómo", "qué", "cuál",
    "agente", "agentes", "sistema", "proceso", "objetivo", "misión", "mision",
    "resumen", "síntesis", "sintesis", "análisis", "informe", "reporte",
    "hipótesis", "brecha", "brechas", "hallazgo", "hallazgos", "plan",
    "estrategia", "proponer", "propone", "evaluar", "identifica", "indica",
    "muestra", "sugiere", "confirma", "valida", "propuesta", "nuevo",
    # Palabras meta que se cuelan desde análisis de IA en español
    "sofisticadas", "sofisticado", "potencialmente", "falsa", "falsas",
    "alcanzar", "validadas", "validados", "computacionalmente", "probabilidad",
    "microambiente", "inmunosupresivo", "combinar", "combina", "mejorar",
    "mejorado", "optimizar", "optimizado", "implementar", "implementado",
    "necesaria", "necesario", "necesarias", "necesarios", "adicional",
    "adicionales", "detallado", "detallada", "específico", "especifica",
    "completo", "completa", "completos", "completas", "disponible", "disponibles",
    "siguiente", "siguientes", "anterior", "anteriores", "actual", "actuales",
    "posible", "posibles", "probable", "probables", "esperado", "esperada",
    "demostrar", "demuestra", "demostrado", "verificar", "verificado",
    "confirmar", "confirmado", "integrar", "integrado", "desarrollar",
    "desarrollado", "generar", "generado", "obtener", "obtenido",
}

# Palabras en MAYÚSCULAS que son etiquetas de sección (no términos biomédicos)
_CAPS_META = {
    "DIRECTOR", "NUEVA", "NUEVAS", "EMERGENTES", "TESTABLES", "CICLOS", "CICLO",
    "PROPUESTA", "ANALISIS", "HIPOTESIS", "BRECHAS", "GAPS", "ESTRATEGIA",
    "PLAN", "FASE", "NIVEL", "TIPO", "IMPORTANTE", "PRIORIDAD", "RESUMEN",
    "OBJETIVO", "MISION", "AGENTE", "AGENTES", "SISTEMA", "INFORME",
}

_QUERY_NOISE = {
    "crimen", "capital", "xxxiii", "ignorada", "ignorado", "peligrosamente",
    "correcta", "correcto", "documento", "enterrada", "enterrado", "recibe",
    "superficial", "prioridades", "subdesarrollada", "subdesarrollado",
    "reales", "sugieren", "robusta", "arquitectura",
}

_BIOMEDICAL_ANCHORS = {
    "aldosterone", "aldosteronism", "adenoma", "adrenal", "conn", "apa",
    "kcnj5", "cyp11b2", "cacna1d", "atp1a1", "ctnnb1", "atp2b3", "clcn2",
    "cyp11b1", "hla", "mhc", "ctl", "tcr", "lnp", "mrna", "rna", "sirna",
    "aso", "crispr", "neoantigen", "epitope", "immunotherapy", "vaccine",
    "baxdrostat", "osilodrostat", "mitotane", "pembrolizumab", "wnt",
    "beta-catenin", "ctnnb1-mutant", "sr-b1", "mc2r",
}

_GENERIC_SUFFIXES = (
    "aldosterone producing adenoma",
    "aldosterone-producing adenoma",
    "primary aldosteronism",
    "aldosterone adenoma",
)


def _normalizar_ascii(texto: str) -> str:
    repl = {
        "Ã¡": "a", "Ã©": "e", "Ã­": "i", "Ã³": "o", "Ãº": "u", "Ã±": "n",
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n",
        "Î²": "beta", "β": "beta",
    }
    out = texto.lower()
    for src, dst in repl.items():
        out = out.replace(src, dst)
    return out


def _tiene_ruido_de_prompt(query: str) -> bool:
    tokens = re.findall(r"[a-z0-9*:-]+", _normalizar_ascii(query))
    if any(t in _QUERY_NOISE for t in tokens):
        return True
    return any(re.fullmatch(r"x{2,}[ivxlcdm]*", t) for t in tokens)


def _prefijo_generico_sin_biomedicina(query: str) -> bool:
    t = _normalizar_ascii(query).strip()
    for suffix in _GENERIC_SUFFIXES:
        if t.endswith(suffix):
            prefijo = t[: -len(suffix)].strip()
            if not prefijo:
                return False
            tokens = re.findall(r"[a-z0-9*:-]+", prefijo)
            if not tokens:
                return False
            return not any(tok in _BIOMEDICAL_ANCHORS for tok in tokens)
    return False


def _es_query_biomedica_valida(query: str) -> bool:
    """
    Valida que una query generada de hipótesis sea un término biomédico real,
    no un fragmento de texto de análisis de IA.
    """
    if not query or len(query.strip()) < 20:
        return False
    if _tiene_ruido_de_prompt(query):
        return False
    if _prefijo_generico_sin_biomedicina(query):
        return False
    palabras = query.split()
    # Rechazar si la primera palabra es una etiqueta meta en mayúsculas
    if palabras and palabras[0].upper() in _CAPS_META:
        return False
    # Rechazar si más de 2 palabras están en mayúsculas (fragmento de sección)
    caps_count = sum(1 for w in palabras if w.isupper() and len(w) > 3 and w.upper() in _CAPS_META)
    if caps_count >= 2:
        return False
    # Requerir al menos una palabra biomédica real (gen, enfermedad o término técnico)
    return _parece_query_cientifica(query)


def _parece_query_cientifica(texto: str) -> bool:
    """Heurística: el texto parece una query de búsqueda biomédica."""
    indicadores = [
        "[tiab]", "[mesh]", "[tw]", "[pt]", "[mh]",
        " AND ", " OR ", " NOT ",
        "aldosterone", "apa", "conn", "kcnj5", "cyp11b2",
        "adenoma", "adrenal", "mrna", "vaccine", "epitope",
        "neoantigen", "immunotherapy", "primary aldosteronism",
        "mutation", "variant", "expression", "inhibitor", "receptor",
        "cacna1d", "atp1a1", "ctnnb1", "atp2b3", "clcn2", "cyp11b1",
        "baxdrostat", "osilodrostat", "spironolactone", "fludrocortisone",
    ]
    t = texto.lower()
    # Debe contener al menos un indicador biomédico
    if not any(ind.lower() in t for ind in indicadores):
        return False
    # No debe ser solo etiquetas meta
    palabras = texto.split()
    caps_meta_count = sum(1 for w in palabras if w.upper() in _CAPS_META)
    # Rechazar si >50% de palabras son meta-labels
    if caps_meta_count > len(palabras) * 0.4:
        return False
    return True


def _merge_queries_file(ciclo: int, nuevas: list):
    """Añade queries nuevas al archivo, evitando duplicados exactos."""
    if QUERIES_FILE.exists():
        try:
            datos = json.loads(QUERIES_FILE.read_text(encoding="utf-8"))
        except Exception:
            datos = {"ciclo": ciclo, "timestamp": datetime.now().isoformat(), "queries": []}
    else:
        datos = {"ciclo": ciclo, "timestamp": datetime.now().isoformat(), "queries": []}

    existentes = {q["query"].lower()[:60] for q in datos.get("queries", [])}
    for q in nuevas:
        if not _es_query_biomedica_valida(q.get("query", "")):
            continue
        k = q["query"].lower()[:60]
        if k not in existentes:
            datos["queries"].append(q)
            existentes.add(k)

    datos["timestamp"] = datetime.now().isoformat()
    QUERIES_FILE.parent.mkdir(parents=True, exist_ok=True)
    QUERIES_FILE.write_text(
        json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8"
    )
