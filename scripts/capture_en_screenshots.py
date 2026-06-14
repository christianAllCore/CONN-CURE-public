"""capture_en_screenshots.py — Captura la GUI en INGLES para el manual.

Replica el arranque de CONN_CURE_GUI.py (mismos parches), fuerza i18n=EN, y guarda
PNGs de cada pantalla en docs/guide_en/img/. Uso: python scripts/capture_en_screenshots.py
Abre la ventana brevemente (necesario para la captura real con Pillow ImageGrab).
"""
from __future__ import annotations
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
IMG = ROOT / "docs" / "guide_en" / "img"
IMG.mkdir(parents=True, exist_ok=True)

import tkinter as tk
from PIL import ImageGrab

import gui.i18n as i18n
i18n._current = i18n.EN   # forzar INGLES antes de construir

# Mismos parches que CONN_CURE_GUI.py (orden importa)
try:
    from gui.brief_no_confidencial import apply_runtime_patch
    apply_runtime_patch()
except Exception as e:
    print("warn brief:", e)
try:
    from gui.candidate_factory_gui_patch import apply_candidate_factory_gui_patch
    apply_candidate_factory_gui_patch()
except Exception as e:
    print("warn cf:", e)
from gui.main_window import MainWindow
for name, mod, fn in [
    ("process_center", "gui.process_center_gui_patch", "apply_process_center_gui_patch"),
    ("reeng", "gui.interface_reengineering_patch", "apply_interface_reengineering"),
]:
    try:
        m = __import__(mod, fromlist=[fn]); getattr(m, fn)(MainWindow)
    except Exception as e:
        print("warn", name, e)
try:
    from gui.v35_candidate_factory_panel_patch import apply_v35_candidate_factory_panel_patch
    apply_v35_candidate_factory_panel_patch()
except Exception as e:
    print("warn v35:", e)
try:
    from gui.v34_3_explicit_navigation_help_registry import apply_v34_3_explicit_navigation_help_registry
    apply_v34_3_explicit_navigation_help_registry(MainWindow)
except Exception as e:
    print("warn v34_3:", e)


def main() -> int:
    root = tk.Tk()
    root.geometry("1380x740+15+15")
    app = MainWindow(root)
    try:
        app._apply_lang()   # asegura EN en toda la chrome
    except Exception:
        pass
    root.deiconify(); root.lift()
    try:
        root.attributes("-topmost", True)
    except Exception:
        pass
    root.update_idletasks(); root.update(); time.sleep(0.8)

    saved = []

    def shot(name: str) -> None:
        root.update_idletasks(); root.update(); time.sleep(0.6); root.update()
        x, y = root.winfo_rootx(), root.winfo_rooty()
        w, h = root.winfo_width(), root.winfo_height()
        img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
        p = IMG / f"{name}.png"
        img.save(p)
        saved.append(name)
        print("saved", p.name, img.size)

    def sel(attr: str, name: str) -> None:
        obj = getattr(app, attr, None)
        if obj is None:
            print("skip (no attr):", attr); return
        try:
            app.notebook.select(obj)
            shot(name)
        except Exception as e:
            print("skip", attr, e)

    # 1) Mapa (vista por defecto)
    try:
        dm = app.discovery_map_panel
        app.notebook.select(dm)
        dm.view = "overview"; dm._draw()
        shot("01_map_overview")
        # 2) Pantalla de ruta (Co-expression) — Centro de Procesos de la ruta
        try:
            dm._open_route("coexpression_hypothesis"); shot("02_route_coexpression")
        except Exception as e:
            print("route shot fail:", e)
        try:
            dm.view = "overview"; dm._draw()
        except Exception:
            pass
    except Exception as e:
        print("map fail:", e)

    # 3..n) paneles directos
    sel("stages_panel", "03_home_stages")
    sel("candidate_factory_panel", "04_candidates")
    sel("research_roles_panel", "05_roles")
    sel("process_center_panel", "06_process_center")
    sel("v30_research_panel", "07_v30_research")

    print("TOTAL screenshots:", len(saved), "->", saved)
    root.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
