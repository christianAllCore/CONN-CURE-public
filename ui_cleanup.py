"""
ui_cleanup.py — Limpieza visual conservadora para CONN-CURE GUI.

Objetivo:
  Ocultar/eliminar elementos informativos del mapa visual marcados por el usuario:
    1) Título superior izquierdo: "FLUJO APA v2" + subtítulos.
    2) Guía superior derecha: "GUIA VISUAL..." + cajas de ayuda.
    3) Mensaje inferior: "Selecciona un icono...".

Uso:
  Este archivo debe ir junto a CONN_CURE_GUI.py:
      C:\DATA_LEAD_EC\PA_GUI\ui_cleanup.py

  CONN_CURE_GUI.py llama:
      from ui_cleanup import apply_visual_cleanup
      apply_visual_cleanup(root)

Notas:
  - No modifica datos del proyecto.
  - No cambia rutas, scores, candidatos ni resultados.
  - Solo borra objetos gráficos de Canvas si detecta textos específicos.
  - Si no encuentra esos textos, no hace nada.
"""
from __future__ import annotations

import time
import tkinter as tk
from typing import Iterable, List, Optional, Sequence, Tuple

BBox = Tuple[int, int, int, int]

# Textos ancla que aparecen en los elementos que se desean quitar.
TEXT_PATTERNS = (
    "FLUJO APA",
    "Prediccion ->",
    "Predicción ->",
    "Solo señal in silico",
    "Solo senal in silico",
    "GUIA VISUAL",
    "GUÍA VISUAL",
    "usa el mapa sin saber",
    "Lee el flujo",
    "Pasa el mouse",
    "Click en ruta",
    "Boton recomendado",
    "Botón recomendado",
    "Selecciona un icono",
)

HEADER_PATTERNS = (
    "FLUJO APA",
    "Prediccion ->",
    "Predicción ->",
    "Solo señal in silico",
    "Solo senal in silico",
)

GUIDE_PATTERNS = (
    "GUIA VISUAL",
    "GUÍA VISUAL",
    "usa el mapa sin saber",
    "Lee el flujo",
    "Pasa el mouse",
    "Click en ruta",
    "Boton recomendado",
    "Botón recomendado",
)

FOOTER_PATTERNS = (
    "Selecciona un icono",
)


def _contains_any(text: str, patterns: Sequence[str]) -> bool:
    t = (text or "").lower()
    return any(p.lower() in t for p in patterns)


def _walk_widgets(widget: tk.Misc) -> Iterable[tk.Misc]:
    """Recorre recursivamente todos los widgets hijos."""
    yield widget
    try:
        children = widget.winfo_children()
    except Exception:
        return
    for child in children:
        yield from _walk_widgets(child)


def _bbox_intersects(a: BBox, b: BBox) -> bool:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    return not (ax2 < bx1 or bx2 < ax1 or ay2 < by1 or by2 < ay1)


def _expand_bbox(b: BBox, dx: int = 12, dy: int = 8) -> BBox:
    x1, y1, x2, y2 = b
    return (x1 - dx, y1 - dy, x2 + dx, y2 + dy)


def _safe_canvas_text(canvas: tk.Canvas, item: int) -> str:
    try:
        if canvas.type(item) == "text":
            return str(canvas.itemcget(item, "text") or "")
    except Exception:
        pass
    return ""


def _safe_bbox(canvas: tk.Canvas, item: int) -> Optional[BBox]:
    try:
        b = canvas.bbox(item)
        if not b or len(b) != 4:
            return None
        return (int(b[0]), int(b[1]), int(b[2]), int(b[3]))
    except Exception:
        return None


def _delete_region(canvas: tk.Canvas, region: BBox) -> int:
    """Elimina todos los items del canvas que intersectan una región."""
    deleted = 0
    try:
        items = list(canvas.find_all())
    except Exception:
        return 0

    for item in items:
        b = _safe_bbox(canvas, item)
        if not b:
            continue
        if _bbox_intersects(b, region):
            try:
                canvas.delete(item)
                deleted += 1
            except Exception:
                pass
    return deleted


def _cleanup_canvas(canvas: tk.Canvas, debug: bool = False) -> int:
    """
    Borra regiones del mapa si detecta textos ancla.

    Regiones conservadoras:
      - Header superior izquierdo: y <= 105, x <= 540.
      - Guía superior derecha: y <= 118, x desde ~55% del ancho.
      - Mensaje inferior: banda inferior donde aparezca el texto.
    """
    deleted = 0

    try:
        canvas.update_idletasks()
        w = max(int(canvas.winfo_width()), 1)
        h = max(int(canvas.winfo_height()), 1)
        items = list(canvas.find_all())
    except Exception:
        return 0

    header_found = False
    guide_found = False
    footer_regions: List[BBox] = []
    exact_text_regions: List[BBox] = []

    for item in items:
        txt = _safe_canvas_text(canvas, item)
        if not txt:
            continue
        b = _safe_bbox(canvas, item)
        if not b:
            continue

        if _contains_any(txt, TEXT_PATTERNS):
            exact_text_regions.append(_expand_bbox(b, 25, 14))

        if _contains_any(txt, HEADER_PATTERNS):
            header_found = True

        if _contains_any(txt, GUIDE_PATTERNS):
            guide_found = True

        if _contains_any(txt, FOOTER_PATTERNS):
            # Borra solo una franja alrededor del mensaje inferior.
            x1, y1, x2, y2 = b
            footer_regions.append((max(0, x1 - 160), max(0, y1 - 35),
                                   min(w, x2 + 160), min(h, y2 + 35)))

    # Borra textos individuales detectados.
    for region in exact_text_regions:
        deleted += _delete_region(canvas, region)

    # Borra bloque superior izquierdo, sin tocar los nodos/círculos de ruta.
    if header_found:
        # Ajustado para no bajar hasta los círculos numerados de la ruta.
        deleted += _delete_region(canvas, (0, 0, min(w, 560), 105))

    # Borra guía superior derecha, sin tocar los nodos de etapa 3/4/5.
    if guide_found:
        start_x = max(560, int(w * 0.43))
        deleted += _delete_region(canvas, (start_x, 0, w, 120))

    # Borra mensaje inferior.
    for region in footer_regions:
        deleted += _delete_region(canvas, region)

    if debug and deleted:
        print(f"[ui_cleanup] Canvas limpiado: {deleted} items eliminados")
    return deleted


def apply_visual_cleanup(
    root: tk.Misc,
    interval_ms: int = 700,
    max_seconds: Optional[int] = None,
    debug: bool = False,
) -> None:
    """
    Activa limpieza periódica de elementos visuales.

    Parámetros:
      root: ventana raíz Tk.
      interval_ms: cada cuánto revisar Canvas.
      max_seconds: None = permanente. Si quieres que corra solo al inicio, pon 20.
      debug: imprime mensajes si borra elementos.
    """
    start = time.time()

    def _tick() -> None:
        try:
            for widget in _walk_widgets(root):
                if isinstance(widget, tk.Canvas):
                    _cleanup_canvas(widget, debug=debug)
        except Exception as exc:
            if debug:
                print(f"[ui_cleanup] Aviso: {exc}")

        if max_seconds is None or (time.time() - start) < max_seconds:
            try:
                root.after(interval_ms, _tick)
            except Exception:
                pass

    try:
        root.after(250, _tick)
    except Exception:
        pass
