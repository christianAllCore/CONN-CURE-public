"""
Indice/cache de contenido ya procesado.
Evita mandar el mismo texto a la IA dos veces — ahorra dinero.
Se guarda en disco y persiste entre reinicios.
"""
import json
import hashlib
from pathlib import Path

CACHE_FILE = Path(__file__).parent.parent / "results" / "indice_procesado.json"


def _cargar() -> dict:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"articulos": {}, "genes": {}, "farmacos": {}, "moleculas": {}}


def _guardar(indice: dict):
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")


def hash_contenido(texto: str) -> str:
    return hashlib.md5(texto[:500].encode("utf-8", errors="ignore")).hexdigest()


def ya_procesado(categoria: str, clave: str) -> bool:
    """Devuelve True si este contenido ya fue procesado antes."""
    indice = _cargar()
    return clave in indice.get(categoria, {})


def marcar_procesado(categoria: str, clave: str, resumen: str = ""):
    """Marca este contenido como procesado."""
    indice = _cargar()
    if categoria not in indice:
        indice[categoria] = {}
    indice[categoria][clave] = {
        "procesado": True,
        "resumen": resumen[:200],
    }
    _guardar(indice)


def filtrar_nuevos(categoria: str, items: list, fn_clave) -> tuple[list, int]:
    """
    Filtra una lista dejando solo items NO procesados anteriormente.
    fn_clave: funcion que extrae la clave unica del item (ej: lambda a: a['pmid'])
    Devuelve (items_nuevos, n_saltados)
    """
    indice = _cargar()
    conocidos = indice.get(categoria, {})
    nuevos = []
    saltados = 0
    for item in items:
        clave = str(fn_clave(item))
        if clave and clave not in conocidos:
            nuevos.append(item)
        else:
            saltados += 1
    return nuevos, saltados


def stats() -> dict:
    indice = _cargar()
    return {cat: len(items) for cat, items in indice.items()}
