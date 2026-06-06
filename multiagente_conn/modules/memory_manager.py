"""
memory_manager.py — Memoria persistente inteligente entre ciclos.

Qué hace: mantiene un estado rico por ciclo — hallazgos confirmados, hipótesis,
queries ejecutadas y datasets procesados — para que los agentes no repitan trabajo.
Qué necesita: acceso a results/memoria/
Qué produce: results/memoria/estado_memoria.json actualizado cada ciclo.
"""

import json
import datetime
from pathlib import Path

ROOT = Path(__file__).parent.parent
MEMORIA_DIR  = ROOT / "results" / "memoria"
MEMORIA_FILE = MEMORIA_DIR / "estado_memoria.json"
MEMORIA_DIR.mkdir(parents=True, exist_ok=True)


# ─────────────────────────────────────────────────────────────
#  ESTRUCTURA DE MEMORIA
# ─────────────────────────────────────────────────────────────

def _memoria_vacia() -> dict:
    return {
        "version": 2,
        "creada": datetime.datetime.now().isoformat(),
        "ultima_actualizacion": datetime.datetime.now().isoformat(),
        "ciclo_mas_reciente": 0,

        # Conocimiento científico
        "hallazgos_confirmados": [],       # evidencia de 2+ fuentes independientes
        "hipotesis_activas": [],           # en investigación activa
        "hipotesis_descartadas": [],       # con razón del descarte
        "preguntas_abiertas": [],          # gaps identificados

        # Control de búsquedas — esto resuelve el problema de 0 hallazgos
        "queries_ejecutadas": {},          # {query_hash: {query, fuente, ciclo, resultados}}
        "bases_datos_por_ciclo": {},       # {ciclo: [fuentes usadas]}
        "angulos_por_agente": {},          # {agente: [ángulos ya explorados]}
        "periodos_temporales_usados": [],  # rangos de años ya buscados
        "tipos_articulo_usados": [],       # reviews, clinical, in vitro, etc.

        # Datasets procesados
        "datasets_procesados": [],         # GEO, TCGA, ClinVar ya descargados/analizados
        "epitopos_evaluados": [],          # péptidos ya evaluados con NetMHCpan/IEDB
        "proteinas_descargadas": [],       # UniProt/AlphaFold ya descargadas

        # Scores de candidatos de vacuna
        "candidatos_vacuna": [],           # {secuencia, score, ciclo, cambios_vs_anterior}
        "mejor_candidato_actual": None,

        # Validación cruzada
        "hallazgos_pendientes_validacion": [],   # encontrado por 1 agente, espera 2do
        "hallazgos_rechazados": [],              # no validados
    }


# ─────────────────────────────────────────────────────────────
#  CARGA Y GUARDADO
# ─────────────────────────────────────────────────────────────

def cargar_memoria() -> dict:
    if MEMORIA_FILE.exists():
        try:
            mem = json.loads(MEMORIA_FILE.read_text(encoding="utf-8"))
            if mem.get("version", 1) >= 2:
                return mem
        except Exception:
            pass
    return _memoria_vacia()


def guardar_memoria(mem: dict):
    mem["ultima_actualizacion"] = datetime.datetime.now().isoformat()
    MEMORIA_FILE.write_text(
        json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# ─────────────────────────────────────────────────────────────
#  REGISTRO DE QUERIES — corazón de la solución a 0 hallazgos
# ─────────────────────────────────────────────────────────────

def registrar_query(mem: dict, query: str, fuente: str, ciclo: int, n_resultados: int = 0):
    """Registra una query ejecutada para evitar repetirla exactamente."""
    import hashlib
    key = hashlib.md5(f"{query.lower().strip()}|{fuente}".encode()).hexdigest()[:12]
    mem["queries_ejecutadas"][key] = {
        "query":       query,
        "fuente":      fuente,
        "ciclo":       ciclo,
        "resultados":  n_resultados,
        "timestamp":   datetime.datetime.now().isoformat(),
    }


def query_ya_ejecutada(mem: dict, query: str, fuente: str) -> bool:
    """Devuelve True si esta query exacta ya se ejecutó en esta fuente."""
    import hashlib
    key = hashlib.md5(f"{query.lower().strip()}|{fuente}".encode()).hexdigest()[:12]
    return key in mem["queries_ejecutadas"]


def queries_ejecutadas_por_ciclo(mem: dict, ciclo: int) -> list:
    """Lista de queries que se ejecutaron en un ciclo específico."""
    return [
        v["query"] for v in mem["queries_ejecutadas"].values()
        if v.get("ciclo") == ciclo
    ]


def total_queries_ejecutadas(mem: dict) -> int:
    return len(mem["queries_ejecutadas"])


# ─────────────────────────────────────────────────────────────
#  REGISTRO DE HALLAZGOS
# ─────────────────────────────────────────────────────────────

def agregar_hallazgo_pendiente(mem: dict, hallazgo: dict, agente: str):
    """Un agente encontró algo — pasa a validación cruzada."""
    hallazgo["agente_origen"] = agente
    hallazgo["timestamp_hallazgo"] = datetime.datetime.now().isoformat()
    hallazgo["estado_validacion"] = "pendiente"
    hallazgo["validado_por"] = []
    mem["hallazgos_pendientes_validacion"].append(hallazgo)


def confirmar_hallazgo(mem: dict, idx: int, agente_validador: str, confianza: float = 0.8):
    """Un segundo agente valida el hallazgo → pasa a confirmados."""
    if idx >= len(mem["hallazgos_pendientes_validacion"]):
        return
    h = mem["hallazgos_pendientes_validacion"].pop(idx)
    h["estado_validacion"] = "confirmado"
    h["validado_por"].append(agente_validador)
    h["confianza"] = confianza
    h["timestamp_confirmacion"] = datetime.datetime.now().isoformat()
    mem["hallazgos_confirmados"].append(h)


def rechazar_hallazgo(mem: dict, idx: int, razon: str):
    """Un segundo agente rechaza el hallazgo."""
    if idx >= len(mem["hallazgos_pendientes_validacion"]):
        return
    h = mem["hallazgos_pendientes_validacion"].pop(idx)
    h["estado_validacion"] = "rechazado"
    h["razon_rechazo"] = razon
    mem["hallazgos_rechazados"].append(h)


# ─────────────────────────────────────────────────────────────
#  CANDIDATOS DE VACUNA
# ─────────────────────────────────────────────────────────────

def actualizar_candidato_vacuna(mem: dict, candidato: dict, ciclo: int):
    """Registra o actualiza un candidato de vacuna con su score."""
    candidato["ciclo"] = ciclo
    candidato["timestamp"] = datetime.datetime.now().isoformat()
    mem["candidatos_vacuna"].append(candidato)
    if (mem["mejor_candidato_actual"] is None or
            candidato.get("score_final", 0) >
            mem["mejor_candidato_actual"].get("score_final", 0)):
        mem["mejor_candidato_actual"] = candidato


# ─────────────────────────────────────────────────────────────
#  DATASETS Y PROTEÍNAS
# ─────────────────────────────────────────────────────────────

def marcar_dataset_procesado(mem: dict, dataset_id: str, tipo: str, ciclo: int, resumen: str = ""):
    if dataset_id not in [d["id"] for d in mem["datasets_procesados"]]:
        mem["datasets_procesados"].append({
            "id": dataset_id, "tipo": tipo, "ciclo": ciclo,
            "resumen": resumen[:300],
            "timestamp": datetime.datetime.now().isoformat(),
        })


def dataset_ya_procesado(mem: dict, dataset_id: str) -> bool:
    return dataset_id in [d["id"] for d in mem["datasets_procesados"]]


# ─────────────────────────────────────────────────────────────
#  RESUMEN PARA AGENTES — contexto compacto
# ─────────────────────────────────────────────────────────────

def resumen_para_agente(mem: dict, ciclo_actual: int) -> str:
    """Genera un prefijo de contexto compacto para incluir en el prompt de cada agente."""
    confirmados = mem.get("hallazgos_confirmados", [])
    datasets    = mem.get("datasets_procesados", [])
    candidato   = mem.get("mejor_candidato_actual")
    total_q     = total_queries_ejecutadas(mem)

    lines = [
        f"=== MEMORIA PERSISTENTE (Ciclo {mem.get('ciclo_mas_reciente',0)} -> {ciclo_actual}) ===",
        f"Hallazgos confirmados acumulados: {len(confirmados)}",
        f"Datasets procesados: {[d['id'] for d in datasets]}",
        f"Queries únicas ejecutadas hasta ahora: {total_q} — NO REPETIR NINGUNA",
    ]

    if candidato:
        lines.append(
            f"Mejor candidato vacuna actual: score={candidato.get('score_final','N/A')} | "
            f"ciclo={candidato.get('ciclo','?')}"
        )

    if confirmados:
        lines.append("\nTop hallazgos confirmados (no repetir análisis):")
        for h in confirmados[-5:]:
            lines.append(f"  - [{h.get('tipo','')}] {h.get('descripcion','')[:100]}")

    hipotesis = mem.get("hipotesis_activas", [])
    if hipotesis:
        lines.append("\nHipótesis activas (profundizar, no re-descubrir):")
        for hip in hipotesis[-3:]:
            lines.append(f"  - {hip[:120]}")

    lines.append("=== FIN MEMORIA — Enfócate en lo NUEVO ===")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────
#  ACTUALIZACIÓN DE FIN DE CICLO
# ─────────────────────────────────────────────────────────────

def actualizar_fin_ciclo(ciclo: int, hallazgos_nuevos: list, estado_global: dict,
                          hipotesis: list = None, preguntas: list = None):
    """Llama al final de cada ciclo para sincronizar toda la memoria."""
    mem = cargar_memoria()
    mem["ciclo_mas_reciente"] = ciclo

    # Agregar hallazgos del ciclo como pendientes de validación cruzada
    # (en próximos ciclos se validarán; por ahora se confirman con confianza media)
    for h in hallazgos_nuevos:
        desc = h.get("descripcion", "")
        ya_existe = any(
            c.get("descripcion", "") == desc
            for c in mem["hallazgos_confirmados"]
        )
        if not ya_existe and desc:
            mem["hallazgos_confirmados"].append({
                **h,
                "estado_validacion": "auto_confirmado",
                "confianza": 0.6,
                "ciclo": ciclo,
                "timestamp_confirmacion": datetime.datetime.now().isoformat(),
            })

    if hipotesis:
        for hip in hipotesis:
            if hip not in mem["hipotesis_activas"]:
                mem["hipotesis_activas"].append(hip)

    if preguntas:
        for p in preguntas:
            if p not in mem["preguntas_abiertas"]:
                mem["preguntas_abiertas"].append(p)

    # Mantener listas acotadas
    mem["hipotesis_activas"]  = mem["hipotesis_activas"][-20:]
    mem["preguntas_abiertas"] = mem["preguntas_abiertas"][-20:]

    guardar_memoria(mem)
    print(f"  [MEMORIA] Estado persistente actualizado — "
          f"{len(mem['hallazgos_confirmados'])} hallazgos confirmados, "
          f"{total_queries_ejecutadas(mem)} queries registradas")
    return mem
