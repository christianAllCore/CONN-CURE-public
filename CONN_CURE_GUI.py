"""
CONN_CURE_GUI.py — Punto de entrada del Control Center visual.

Uso:
  python CONN_CURE_GUI.py
  (o doble clic en INICIAR_GUI.bat)

Este archivo es el ÚNICO que debes ejecutar. No modifica nada en
multiagente_conn/ — solo lo lanza como subprocess y muestra su output.

Nota 2026-06-06:
  El título "FLUJO APA v2", su guía "GUIA VISUAL" y el mensaje inferior
  "Selecciona un icono..." se eliminaron directamente en el origen
  (gui/discovery_map_panel.py). El parche en runtime ui_cleanup.py quedó
  obsoleto y fue retirado.
"""
import sys
import os
import tkinter as tk


# ── Verificar dependencias mínimas ────────────────────────────────────────────
def _verificar_deps():
    faltantes = []
    try:
        import tkinter  # noqa
    except ImportError:
        print("ERROR: tkinter no está instalado. Instala Python con tkinter.")
        sys.exit(1)

    # Opcionales — solo avisan, no detienen
    opcionales = {"pystray": "pip install pystray", "PIL": "pip install pillow"}
    for mod, cmd in opcionales.items():
        try:
            __import__(mod)
        except ImportError:
            faltantes.append(f"  {mod}: {cmd}")

    if faltantes:
        print("AVISO: Dependencias opcionales no instaladas (funciona sin ellas):")
        for f in faltantes:
            print(f)
        print()


_verificar_deps()


# ── Añadir la carpeta raíz al path ────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


# ── Lanzar ventana ────────────────────────────────────────────────────────────
from gui.main_window import MainWindow


def _activar_limpieza_visual(root: tk.Tk):
    """
    Activa limpieza visual si existe ui_cleanup.py.

    Si el archivo no existe o falla, la GUI seguirá funcionando normalmente.
    """
    try:
        from ui_cleanup import apply_visual_cleanup
        apply_visual_cleanup(root, interval_ms=700, max_seconds=None, debug=False)
        print("[GUI] Limpieza visual activada: header/guía/footer del mapa ocultos.")
    except Exception as exc:
        # No romper la GUI por una mejora visual.
        print(f"[GUI] Aviso: no se pudo activar limpieza visual: {exc}")


def main():
    root = tk.Tk()

    # Icono de la ventana (si existe)
    icon_path = os.path.join(ROOT, "gui", "assets", "icon.ico")
    if os.path.exists(icon_path):
        try:
            root.iconbitmap(icon_path)
        except Exception:
            pass

    app = MainWindow(root)

    # Ocultar elementos marcados en rojo en el mapa visual.
    _activar_limpieza_visual(root)

    # Centrar ventana
    root.update_idletasks()
    w = root.winfo_width()
    h = root.winfo_height()
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"{w}x{h}+{x}+{y}")

    root.mainloop()


if __name__ == "__main__":
    main()
