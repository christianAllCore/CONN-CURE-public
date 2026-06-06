"""
Sistema de tareas entre ciclos.
El Agente 8 (Director) deja tareas especificas que los agentes del siguiente ciclo ejecutan.
Persiste en disco — sobrevive reinicios.
"""
import json
from pathlib import Path

TAREAS_FILE = Path(__file__).parent.parent / "results" / "tareas_siguiente_ciclo.json"

ESTRUCTURA_VACIA = {
    "generado_en_ciclo": 0,
    "por_agente": {
        "1": [],  # Literatura
        "2": [],  # Genomica
        "3": [],  # ARNm
        "4": [],  # Inmunologia
        "5": [],  # Bioinformatica
        "6": [],  # Clinico
        "7": [],  # Farmacologia
        "todos": [],  # Aplica a todos
    }
}


def cargar_tareas() -> dict:
    if TAREAS_FILE.exists():
        try:
            return json.loads(TAREAS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return ESTRUCTURA_VACIA.copy()


def guardar_tareas(tareas: dict):
    TAREAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TAREAS_FILE.write_text(json.dumps(tareas, ensure_ascii=False, indent=2), encoding="utf-8")


def obtener_tareas_agente(num_agente: int) -> list[str]:
    """Devuelve las tareas pendientes para un agente especifico."""
    tareas = cargar_tareas()
    especificas = tareas.get("por_agente", {}).get(str(num_agente), [])
    globales    = tareas.get("por_agente", {}).get("todos", [])
    return especificas + globales


def limpiar_tareas():
    """Borra las tareas al completar el ciclo (el Director generara nuevas)."""
    if TAREAS_FILE.exists():
        TAREAS_FILE.unlink()


def tareas_como_prefijo(num_agente: int) -> str:
    """
    Devuelve un texto de prefijo para incluir en el prompt del agente,
    indicando las tareas especificas que el Director pidio este ciclo.
    """
    tareas = obtener_tareas_agente(num_agente)
    if not tareas:
        return ""
    lineas = ["\n=== TAREAS ESPECIFICAS DEL DIRECTOR CIENTIFICO (EJECUTAR ESTE CICLO) ==="]
    for i, t in enumerate(tareas, 1):
        lineas.append(f"{i}. {t}")
    lineas.append("=== ESTAS TAREAS SON PRIORITARIAS — REPORTA RESULTADO DE CADA UNA ===\n")
    return "\n".join(lineas)


def guardar_tareas_del_director(ciclo: int, texto_blueprint: str):
    """
    Extrae tareas del blueprint del Director y las guarda estructuradas.
    El Director las genera en formato especial que parseamos aqui.
    """
    tareas = ESTRUCTURA_VACIA.copy()
    tareas["generado_en_ciclo"] = ciclo

    # Si el Director incluyó bloques TAREA_AGENTE_X en su blueprint, los parseamos
    import re
    patron = r"TAREA_AGENTE_(\d+|TODOS):\s*(.+?)(?=TAREA_AGENTE_|\Z)"
    matches = re.findall(patron, texto_blueprint, re.DOTALL | re.IGNORECASE)

    if matches:
        for agente_id, contenido in matches:
            clave = agente_id.upper() if agente_id.upper() == "TODOS" else agente_id
            items = [l.strip().lstrip("-•□▪").strip()
                     for l in contenido.strip().split("\n")
                     if l.strip() and not l.strip().startswith("#")]
            items = [i for i in items if len(i) > 10][:5]
            if clave in tareas["por_agente"]:
                tareas["por_agente"][clave].extend(items)
    else:
        # Si no hay formato especial, extraer acciones de la seccion de hoja de ruta
        lineas = texto_blueprint.split("\n")
        accion_actual = []
        en_seccion = False
        for linea in lineas:
            if "ACCION INMEDIATA" in linea.upper() or "SEMANA 1" in linea.upper():
                en_seccion = True
            elif "MES 1" in linea.upper() or "FASE PRECLÍNICA" in linea.upper():
                en_seccion = False
            if en_seccion and linea.strip().startswith("□"):
                accion_actual.append(linea.strip().lstrip("□ "))

        # Distribuir primeras acciones a agentes relevantes
        mapa = {"GEO": "5", "IEDB": "4", "NetMHCpan": "4", "docking": "5",
                "ARNm": "3", "farmaco": "7", "clinico": "6", "ensayo": "6"}
        for accion in accion_actual[:15]:
            asignado = "todos"
            for clave, agente in mapa.items():
                if clave.lower() in accion.lower():
                    asignado = agente
                    break
            tareas["por_agente"][asignado].append(accion)

    guardar_tareas(tareas)
    total = sum(len(v) for v in tareas["por_agente"].values())
    print(f"  [TAREAS] {total} tareas guardadas para el ciclo {ciclo+1}")
    return tareas
