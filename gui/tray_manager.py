"""
tray_manager.py — Gestiona el ícono en la bandeja del sistema (system tray).

Usa pystray si está instalado; si no, degrada graciosamente a solo botón minimizar.
El ícono muestra el estado: corriendo (verde), detenido (gris), error (rojo).
"""
import tkinter as tk
import threading
from typing import Callable

try:
    import pystray
    from PIL import Image, ImageDraw
    _PYSTRAY_OK = True
except ImportError:
    _PYSTRAY_OK = False


def _crear_icono_imagen(color: str = "#1976d2") -> "Image":
    """Crea un ícono circular de 64x64 px con el color dado."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Fondo circular
    draw.ellipse([2, 2, 62, 62], fill=color)
    # DNA helix simplificado (dos curvas)
    draw.arc([14, 8, 50, 56], start=0, end=180, fill="white", width=4)
    draw.arc([14, 8, 50, 56], start=180, end=360, fill="white", width=4)
    draw.ellipse([26, 20, 38, 32], fill="white")
    draw.ellipse([26, 34, 38, 46], fill="white")
    return img


class TrayManager:
    """
    Gestiona el system tray icon.
    Si pystray no está disponible, el método setup() es no-op y
    hide_to_tray() solo minimiza la ventana.
    """

    STATUS_COLORS = {
        "corriendo": "#2e7d32",
        "detenido":  "#757575",
        "error":     "#c62828",
    }

    def __init__(self, root: tk.Tk,
                 on_show: Callable = None,
                 on_quit: Callable = None):
        self.root    = root
        self.on_show = on_show
        self.on_quit = on_quit
        self._tray   = None
        self._status = "detenido"

    def setup(self):
        """Inicializa el tray icon. Llama una vez tras crear la ventana."""
        if not _PYSTRAY_OK:
            return

        menu = pystray.Menu(
            pystray.MenuItem("🧬 Mostrar CONN-CURE", self._on_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("❌ Salir", self._on_quit),
        )
        img = _crear_icono_imagen(self.STATUS_COLORS["detenido"])
        self._tray = pystray.Icon(
            "conn_cure",
            img,
            "CONN-CURE — Detenido",
            menu,
        )
        threading.Thread(target=self._tray.run, daemon=True).start()

    def actualizar_estado(self, status: str):
        """Actualiza el color e icono del tray según el estado del runner."""
        self._status = status
        if not _PYSTRAY_OK or not self._tray:
            return
        color = self.STATUS_COLORS.get(status, "#757575")
        title = f"CONN-CURE — {status.capitalize()}"
        try:
            self._tray.icon  = _crear_icono_imagen(color)
            self._tray.title = title
        except Exception:
            pass

    def hide_to_tray(self):
        """Oculta la ventana principal (va al tray o solo minimiza)."""
        self.root.withdraw()
        if not _PYSTRAY_OK:
            # Sin pystray: dejar solo minimizado (icono en taskbar)
            self.root.iconify()

    def show_from_tray(self):
        """Restaura la ventana principal."""
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def destroy(self):
        if self._tray:
            try:
                self._tray.stop()
            except Exception:
                pass

    # ── Callbacks del menú tray ───────────────────────────────────────────────

    def _on_show(self, icon=None, item=None):
        self.root.after(0, self.show_from_tray)
        if self.on_show:
            self.root.after(0, self.on_show)

    def _on_quit(self, icon=None, item=None):
        self.root.after(0, self._quit_safe)

    def _quit_safe(self):
        self.destroy()
        if self.on_quit:
            self.on_quit()
        else:
            self.root.quit()
            self.root.destroy()


def tray_disponible() -> bool:
    return _PYSTRAY_OK
