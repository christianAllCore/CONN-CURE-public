"""
strategic_evolver.py — Motor de auto-mejora exponencial entre ciclos.

Qué hace: al terminar cada ciclo, analiza QUÉ se encontró y QUÉ NO se encontró,
          genera nuevas estrategias de búsqueda, ajusta prioridades de agentes,
          y escribe un plan de acción para el siguiente ciclo.

Principio: cada ciclo el sistema debe ser MEJOR que el anterior.
  - Hallazgo nuevo  → profundizar en esa dirección (double-down)
  - Hallazgo vacío  → cambiar ángulo, nueva fuente, nueva pregunta
  - Hipótesis confirmada → siguiente nivel de profundidad
  - Hipótesis fallida → descartarla, explorar alternativas

Qué necesita: memory_manager, query_diversifier, resultados del ciclo
Qué produce:  results/estrategia/plan_ciclo_NNNN.json
              results/estrategia/evolucion_acumulada.json
"""

import json
import datetime
import re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from modules.memory_manager import cargar_memoria, guardar_memoria
from modules.query_diversifier import BANCOS_QUERIES

ESTRATEGIA_DIR = Path(__file__).parent.parent / "results" / "estrategia"
ESTRATEGIA_DIR.mkdir(parents=True, exist_ok=True)

EVOLUCION_FILE = ESTRATEGIA_DIR / "evolucion_acumulada.json"


# ─────────────────────────────────────────────────────────────
#  ANÁLISIS DE RESULTADOS DEL CICLO
# ─────────────────────────────────────────────────────────────

def analizar_ciclo(ciclo: int, hallazgos: list, resultado_director: str,
                   estado_global: dict) -> dict:
    """
    Analiza los resultados del ciclo para extraer señales de mejora.
    Devuelve un diagnóstico estructurado.
    """
    mem = cargar_memoria()

    n_hallazgos    = len(hallazgos)
    ciclos_total   = estado_global.get("total_ciclos_completados", 1)
    promedio_hist  = estado_global.get("hallazgos_acumulados_total", 0) / max(1, ciclos_total)
    rendimiento    = n_hallazgos / max(1, promedio_hist)   # < 1 = bajo rendimiento

    # Clasificar hallazgos por tipo
    por_tipo: dict[str, list] = {}
    por_agente: dict[str, int] = {}
    for h in hallazgos:
        t = h.get("tipo", "DESCONOCIDO")
        por_tipo.setdefault(t, []).append(h)
        a = h.get("agente", "desconocido")
        por_agente[a] = por_agente.get(a, 0) + 1

    # Identificar agentes con 0 hallazgos (problema)
    agentes_sin_hallazgos = [a for a in [
        "Agente 1 · Literatura Científica",
        "Agente 2 · Genómica",
        "Agente 3 · ARNm",
        "Agente 4 · Inmunología",
        "Agente 5 · Bioinformática",
        "Agente 6 · Clínico",
        "Agente 7 · Farmacología",
    ] if por_agente.get(a, 0) == 0]

    # Detectar temas dominantes en los hallazgos
    texto_hallazgos = " ".join(h.get("descripcion", "") for h in hallazgos).lower()
    temas_presentes = {
        "KCNJ5":       "KCNJ5" in texto_hallazgos or "kcnj5" in texto_hallazgos,
        "vacuna_mRNA": "arnm" in texto_hallazgos or "mrna" in texto_hallazgos or "vacuna" in texto_hallazgos,
        "epitopos":    "epitopo" in texto_hallazgos or "epítopo" in texto_hallazgos or "mhc" in texto_hallazgos,
        "LNP":         "lnp" in texto_hallazgos or "nanopartícula" in texto_hallazgos,
        "CYP11B2":     "cyp11b2" in texto_hallazgos,
        "inmunologia": "ctl" in texto_hallazgos or "pd-1" in texto_hallazgos or "pembrolizumab" in texto_hallazgos,
        "genomica":    "geo" in texto_hallazgos or "dataset" in texto_hallazgos or "mutación" in texto_hallazgos,
    }
    temas_ausentes = [t for t, presente in temas_presentes.items() if not presente]

    # Calcular velocidad de avance
    prob_actual = estado_global.get("probabilidad_exito_pct", 0)
    prob_anterior = prob_actual - (1.5 + n_hallazgos * 0.3)  # reversión de evaluar_progreso
    delta_prob = prob_actual - prob_anterior

    diagnostico = {
        "ciclo":                ciclo,
        "timestamp":            datetime.datetime.now().isoformat(),
        "n_hallazgos_ciclo":    n_hallazgos,
        "promedio_historico":   round(promedio_hist, 1),
        "rendimiento_relativo": round(rendimiento, 2),
        "estado_rendimiento":   "ALTO" if rendimiento >= 1.2 else "NORMAL" if rendimiento >= 0.7 else "BAJO",
        "por_tipo":             {k: len(v) for k, v in por_tipo.items()},
        "por_agente":           por_agente,
        "agentes_sin_hallazgos": agentes_sin_hallazgos,
        "temas_presentes":      [t for t, p in temas_presentes.items() if p],
        "temas_ausentes":       temas_ausentes,
        "delta_probabilidad":   round(delta_prob, 2),
        "queries_historicas":   len(mem.get("queries_ejecutadas", {})),
        "hallazgos_confirmados": len(mem.get("hallazgos_confirmados", [])),
    }

    return diagnostico


# ─────────────────────────────────────────────────────────────
#  GENERADOR DE ESTRATEGIA ADAPTATIVA
# ─────────────────────────────────────────────────────────────

def generar_estrategia_siguiente_ciclo(diagnostico: dict, resultado_director: str) -> dict:
    """
    Genera el plan de acción para el siguiente ciclo basándose en el diagnóstico.
    Esta es la lógica de auto-mejora exponencial.
    """
    ciclo_siguiente = diagnostico["ciclo"] + 1
    estrategia = {
        "ciclo_objetivo":    ciclo_siguiente,
        "timestamp":         datetime.datetime.now().isoformat(),
        "basado_en_ciclo":   diagnostico["ciclo"],
        "prioridades":       [],
        "queries_nuevas":    [],
        "agentes_reforzar":  [],
        "agentes_redirigir": [],
        "hipotesis_nuevas":  [],
        "ajustes_modelo":    {},
        "razonamiento":      [],
    }

    razones = estrategia["razonamiento"]

    # ── CASO 1: Rendimiento BAJO (pocas hallazgos) ────────────────────────────
    if diagnostico["rendimiento_relativo"] < 0.7:
        razones.append(f"Rendimiento bajo ({diagnostico['n_hallazgos_ciclo']} hallazgos vs promedio {diagnostico['promedio_historico']:.1f})")
        estrategia["prioridades"].append("DIVERSIFICAR_BÚSQUEDA")

        # Añadir queries completamente nuevas de categorías no usadas
        estrategia["queries_nuevas"].extend([
            {"query": "aldosteronoma spontaneous regression case report", "fuente": "europe_pmc", "prioridad": "ALTA"},
            {"query": "primary aldosteronism CRISPR gene therapy", "fuente": "biorxiv", "prioridad": "ALTA"},
            {"query": "adrenal cortex immune privilege tumor evasion mechanism", "fuente": "pubmed", "prioridad": "ALTA"},
            {"query": "APA microenvironment cytokine profile TIL", "fuente": "pubmed", "prioridad": "ALTA"},
        ])
        razones.append("Añadidas 4 queries de alta prioridad en ángulos no explorados")

    # ── CASO 2: Temas ausentes → profundizar en ellos ────────────────────────
    for tema in diagnostico.get("temas_ausentes", []):
        queries_por_tema = {
            "epitopos":    [
                {"query": "KCNJ5 G151R neoepitope CD8 T cell HLA-A*02:01 binding", "fuente": "pubmed"},
                {"query": "NetMHCpan prediction aldosterone tumor neoantigen", "fuente": "biorxiv"},
            ],
            "LNP":         [
                {"query": "lipid nanoparticle adrenal cortex tropism delivery mRNA", "fuente": "pubmed"},
                {"query": "ApoE-doped LNP organ targeting liver spleen adrenal", "fuente": "pubmed"},
            ],
            "inmunologia": [
                {"query": "PD-L1 adrenocortical adenoma tumor microenvironment checkpoint", "fuente": "pubmed"},
                {"query": "CTL cytotoxic T lymphocyte adrenal tumor killing", "fuente": "pubmed"},
            ],
            "vacuna_mRNA": [
                {"query": "mRNA vaccine solid tumor neoantigen clinical trial 2024", "fuente": "clinicaltrials"},
                {"query": "personalized mRNA vaccine tumor mutation burden response", "fuente": "europe_pmc"},
            ],
            "genomica":    [
                {"query": "GEO GSE60042 aldosterone producing adenoma reanalysis", "fuente": "pubmed"},
                {"query": "TCGA adrenocortical carcinoma KCNJ5 somatic mutation landscape", "fuente": "pubmed"},
            ],
        }
        if tema in queries_por_tema:
            estrategia["queries_nuevas"].extend(queries_por_tema[tema])
            razones.append(f"Tema '{tema}' ausente → añadidas queries específicas")
            estrategia["agentes_reforzar"].append({
                "tema": tema,
                "instruccion": f"Ciclo {ciclo_siguiente}: PRIORIZAR búsqueda en {tema.upper()} — ausente en ciclo anterior",
            })

    # ── CASO 3: Agentes sin hallazgos → redirigir ────────────────────────────
    for agente in diagnostico.get("agentes_sin_hallazgos", []):
        estrategia["agentes_redirigir"].append({
            "agente":      agente,
            "razon":       "0 hallazgos en ciclo anterior",
            "nuevo_angulo": _generar_nuevo_angulo_agente(agente, ciclo_siguiente),
        })
        razones.append(f"{agente}: sin hallazgos → redirigido a nuevo ángulo")

    # ── CASO 4: Rendimiento ALTO → acelerar en esa dirección ─────────────────
    if diagnostico["rendimiento_relativo"] >= 1.5:
        razones.append(f"Rendimiento excelente — acelerando en temas más productivos")
        estrategia["prioridades"].append("ACELERAR_TEMAS_PRODUCTIVOS")
        temas_ok = diagnostico.get("temas_presentes", [])
        for tema in temas_ok[:2]:
            estrategia["queries_nuevas"].append({
                "query": f"{tema} aldosterone adenoma 2024 2025 latest",
                "fuente": "pubmed",
                "prioridad": "ALTA",
            })

    # ── CASO 5: Generar hipótesis emergentes ─────────────────────────────────
    hipotesis = _generar_hipotesis_emergentes(diagnostico, resultado_director)
    estrategia["hipotesis_nuevas"] = hipotesis
    if hipotesis:
        razones.append(f"Generadas {len(hipotesis)} hipótesis emergentes para explorar")

    # ── CASO 6: Ajuste de modelo según rendimiento ───────────────────────────
    if diagnostico["rendimiento_relativo"] < 0.5:
        estrategia["ajustes_modelo"]["agente1_usar_sonnet"] = True
        razones.append("Rendimiento muy bajo → Agente 1 usará Sonnet en vez de Haiku para análisis más profundo")

    # Prioridades finales
    if not estrategia["prioridades"]:
        estrategia["prioridades"].append("CONTINUAR_PROFUNDIZANDO")

    return estrategia


def _generar_nuevo_angulo_agente(agente: str, ciclo: int) -> str:
    """Genera un ángulo de búsqueda nuevo para un agente que no encontró nada."""
    angulos = {
        "Agente 1 · Literatura Científica": [
            "Buscar revisiones sistemáticas 2023-2025 sobre inmunoterapia en tumores adrenales",
            "Buscar casos clínicos de regresión espontánea de APA",
            "Buscar preprints bioRxiv de los últimos 3 meses sobre KCNJ5",
        ],
        "Agente 2 · Genómica": [
            "Analizar co-ocurrencias de mutaciones KCNJ5+CTNNB1 en TCGA",
            "Buscar firmas de expresión génica en zona glomerulosa normal vs APA",
            "Explorar microARNs reguladores de CYP11B2",
        ],
        "Agente 3 · ARNm": [
            "Diseñar cassette alternativo con epítopos de ATP1A1",
            "Explorar ARNm auto-amplificante (saRNA) para mayor expresión",
            "Investigar LNP con targeting de receptores adrenales SR-BI",
        ],
        "Agente 4 · Inmunología": [
            "Buscar perfil de células NK en microambiente de APA",
            "Explorar inmunoedición en adenomas benignos vs carcinomas",
            "Investigar agotamiento de células T específicas para TAA adrenales",
        ],
        "Agente 5 · Bioinformática": [
            "Ejecutar predicción IEDB completa para péptidos CYP11B2",
            "Comparar estructuras AlphaFold KCNJ5 wildtype vs G151R",
            "Analizar red de interacciones proteicas CYP11B2-KCNJ5 en STRING",
        ],
        "Agente 6 · Clínico": [
            "Buscar ensayos clínicos de inmunoterapia en hiperaldosteronismo primario",
            "Revisar outcomes de adrenalectomía con seguimiento >5 años",
            "Explorar biomarcadores séricos predictivos de respuesta a tratamiento",
        ],
        "Agente 7 · Farmacología": [
            "Buscar inhibidores de KCNJ5 canal potasio con perfil de seguridad",
            "Explorar combinaciones Baxdrostat + agentes inmunomoduladores",
            "Investigar farmacocinética de LNP en tejido adrenal (datos PK)",
        ],
    }
    opciones = angulos.get(agente, ["Explorar nuevo ángulo de investigación"])
    idx = (ciclo - 1) % len(opciones)
    return opciones[idx]


def _generar_hipotesis_emergentes(diagnostico: dict, director_texto: str) -> list[str]:
    """Genera hipótesis emergentes basadas en gaps y hallazgos del ciclo."""
    hipotesis = []
    temas_ausentes = diagnostico.get("temas_ausentes", [])

    if "LNP" in temas_ausentes:
        hipotesis.append(
            "H-NUEVA: Exosomas derivados de células dendríticas podrían ser un vehículo "
            "de entrega alternativo a LNP con mayor tropismo adrenal nativo"
        )
    if "inmunologia" in temas_ausentes:
        hipotesis.append(
            "H-NUEVA: El microambiente de APA puede ser inmunosupresivo vía IL-10/TGF-β — "
            "combinar vacuna con antagonistas de estas citoquinas"
        )
    if diagnostico["n_hallazgos_ciclo"] == 0:
        hipotesis.append(
            "H-NUEVA: La búsqueda en literatura está saturada para este conjunto de queries — "
            "cambiar a análisis computacional directo de secuencias genómicas de GEO"
        )
    if "epitopos" in temas_ausentes:
        hipotesis.append(
            "H-NUEVA: Los epítopos KCNJ5-G151R pueden no ser suficientemente inmunogénicos solos — "
            "necesitamos adyuvante MPLA o poly-ICLC para activar respuesta innata"
        )

    # Extraer hipótesis del texto del director si contiene patrones específicos
    if director_texto:
        for linea in director_texto.split("\n"):
            if any(kw in linea.lower() for kw in ["hipótesis", "hypothesis", "propuesta", "podría", "podrian"]):
                if len(linea) > 30:
                    hipotesis.append(f"H-DIRECTOR: {linea.strip()[:200]}")

    return hipotesis[:5]   # máximo 5 hipótesis nuevas por ciclo


# ─────────────────────────────────────────────────────────────
#  ACTUALIZAR BANCO DE QUERIES CON NUEVAS ESTRATEGIAS
# ─────────────────────────────────────────────────────────────

def aplicar_estrategia_al_diversifier(estrategia: dict):
    """
    Inyecta las queries nuevas generadas por la estrategia en el
    banco dinámico para que QueryDiversifier las use en el próximo ciclo.
    """
    queries_nuevas = estrategia.get("queries_nuevas", [])
    if not queries_nuevas:
        return

    banco_file = Path(__file__).parent.parent / "results" / "queries_banco_dinamico.json"
    banco = []
    if banco_file.exists():
        try:
            banco = json.loads(banco_file.read_text(encoding="utf-8"))
        except Exception:
            banco = []

    ciclo = estrategia.get("ciclo_objetivo", 0)
    for q in queries_nuevas:
        entrada = {
            "query":     q["query"],
            "fuente":    q.get("fuente", "pubmed"),
            "prioridad": q.get("prioridad", "NORMAL"),
            "ciclo_generado": ciclo,
            "origen":    "strategic_evolver",
        }
        # No duplicar
        if not any(b["query"] == q["query"] for b in banco):
            banco.append(entrada)

    banco_file.write_text(json.dumps(banco, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  [EVOLUCION] {len(queries_nuevas)} queries estratégicas añadidas al banco dinámico")


# ─────────────────────────────────────────────────────────────
#  PERSISTENCIA DE EVOLUCIÓN ACUMULADA
# ─────────────────────────────────────────────────────────────

def guardar_evolucion(ciclo: int, diagnostico: dict, estrategia: dict):
    """Guarda el historial de evolución del sistema — el registro de auto-mejora."""
    evolucion = []
    if EVOLUCION_FILE.exists():
        try:
            evolucion = json.loads(EVOLUCION_FILE.read_text(encoding="utf-8"))
        except Exception:
            evolucion = []

    entrada = {
        "ciclo":       ciclo,
        "timestamp":   datetime.datetime.now().isoformat(),
        "diagnostico": diagnostico,
        "estrategia":  estrategia,
        "resumen":     _resumen_una_linea(diagnostico, estrategia),
    }
    evolucion.append(entrada)

    # Mantener solo los últimos 50 ciclos
    evolucion = evolucion[-50:]
    EVOLUCION_FILE.write_text(json.dumps(evolucion, ensure_ascii=False, indent=2), encoding="utf-8")

    # Plan del próximo ciclo
    plan_file = ESTRATEGIA_DIR / f"plan_ciclo_{ciclo+1:04d}.json"
    plan_file.write_text(json.dumps(estrategia, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  [EVOLUCION] Plan ciclo #{ciclo+1} guardado: {len(estrategia['queries_nuevas'])} queries, "
          f"{len(estrategia['hipotesis_nuevas'])} hipótesis")


def _resumen_una_linea(diagnostico: dict, estrategia: dict) -> str:
    return (
        f"Ciclo {diagnostico['ciclo']}: {diagnostico['n_hallazgos_ciclo']} hallazgos "
        f"({diagnostico['estado_rendimiento']}) | "
        f"{len(estrategia['queries_nuevas'])} queries nuevas | "
        f"{len(estrategia['hipotesis_nuevas'])} hipótesis generadas | "
        f"Prioridades: {', '.join(estrategia['prioridades'])}"
    )


def cargar_plan_ciclo(ciclo: int) -> dict:
    """Carga el plan estratégico generado para este ciclo."""
    plan_file = ESTRATEGIA_DIR / f"plan_ciclo_{ciclo:04d}.json"
    if plan_file.exists():
        try:
            return json.loads(plan_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def resumen_evolucion_para_agente(ciclo_actual: int) -> str:
    """Genera un prefijo con el plan estratégico del ciclo actual para incluir en prompts."""
    plan = cargar_plan_ciclo(ciclo_actual)
    if not plan:
        return ""

    lines = [
        f"=== PLAN ESTRATÉGICO CICLO {ciclo_actual} (generado por auto-mejora) ===",
        f"Prioridades: {', '.join(plan.get('prioridades', []))}",
    ]

    refuerzos = plan.get("agentes_reforzar", [])
    if refuerzos:
        lines.append("Refuerzos por tema:")
        for r in refuerzos[:3]:
            lines.append(f"  → {r.get('instruccion', '')[:100]}")

    hipotesis = plan.get("hipotesis_nuevas", [])
    if hipotesis:
        lines.append("Hipótesis nuevas a investigar:")
        for h in hipotesis[:3]:
            lines.append(f"  → {h[:120]}")

    razonamiento = plan.get("razonamiento", [])
    if razonamiento:
        lines.append(f"Por qué: {'; '.join(razonamiento[:2])}")

    lines.append("=== FIN PLAN — Ejecuta estas prioridades PRIMERO ===")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────
#  FUNCIÓN PRINCIPAL — llamar al final de cada ciclo
# ─────────────────────────────────────────────────────────────

def evolucionar_sistema(ciclo: int, hallazgos: list, resultado_director: str,
                         estado_global: dict) -> dict:
    """
    Punto de entrada principal. Analiza el ciclo, genera estrategia, aplica mejoras.
    Llamar al final de cada ciclo en main.py.
    """
    print(f"\n[EVOLUCIÓN] Analizando rendimiento del Ciclo #{ciclo}...")

    diagnostico = analizar_ciclo(ciclo, hallazgos, resultado_director, estado_global)
    print(f"  Rendimiento: {diagnostico['estado_rendimiento']} "
          f"({diagnostico['n_hallazgos_ciclo']} hallazgos, "
          f"promedio={diagnostico['promedio_historico']:.1f})")

    if diagnostico["agentes_sin_hallazgos"]:
        print(f"  Agentes sin hallazgos: {diagnostico['agentes_sin_hallazgos']}")

    if diagnostico["temas_ausentes"]:
        print(f"  Temas ausentes: {diagnostico['temas_ausentes']}")

    estrategia = generar_estrategia_siguiente_ciclo(diagnostico, resultado_director)
    print(f"  Estrategia ciclo #{ciclo+1}: {', '.join(estrategia['prioridades'])}")

    # Aplicar mejoras al banco de queries
    aplicar_estrategia_al_diversifier(estrategia)

    # Actualizar hipótesis en memoria persistente
    if estrategia["hipotesis_nuevas"]:
        mem = cargar_memoria()
        for hip in estrategia["hipotesis_nuevas"]:
            if hip not in mem["hipotesis_activas"]:
                mem["hipotesis_activas"].append(hip)
        mem["hipotesis_activas"] = mem["hipotesis_activas"][-30:]
        guardar_memoria(mem)

    # Guardar historial de evolución
    guardar_evolucion(ciclo, diagnostico, estrategia)

    return {"diagnostico": diagnostico, "estrategia": estrategia}
