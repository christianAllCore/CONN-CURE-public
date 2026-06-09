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

Nota 2026-06-07:
  Se activa una reingeniería visual conservadora desde
  gui/interface_reengineering_patch.py. Mantiene el mapa, elimina navegación
  por índices fijos y expone Candidatos v29.2.

Nota 2026-06-07b:
  Se activa gui/responsive_sidebar_patch.py para auto-colapsar el sidebar en
  paneles densos como Outreach/Candidatos/Expertos y evitar vistas aplastadas.

Nota 2026-06-07c:
  Se activa gui/candidate_factory_gui_patch.py para registrar Candidate Factory
  v1 en el mapa, sus pasos ejecutables y textos de decisión.

Nota 2026-06-08:
  Se activa gui/v34_contextual_help_patch.py. Agrega ayuda contextual bilingüe,
  tooltips y Help Center visual. Es solo presentación: no cambia gates,
  scoring, motores científicos ni criterios LAB_READY.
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
# Parche de presentacion conservadora: no cambia gates ni toca multiagente_conn/
try:
    from gui.brief_no_confidencial import apply_runtime_patch
    apply_runtime_patch()
except Exception as exc:
    print(f"AVISO: no se pudo activar brief no confidencial: {exc}")

# Candidate Factory v1 en el mapa/centro de procesos: solo GUI, no gates/scoring.
try:
    from gui.candidate_factory_gui_patch import apply_candidate_factory_gui_patch
    apply_candidate_factory_gui_patch()
except Exception as exc:
    print(f"AVISO: no se pudo activar Candidate Factory GUI: {exc}")

from gui.main_window import MainWindow

try:
    from gui.process_center_gui_patch import apply_process_center_gui_patch
    apply_process_center_gui_patch(MainWindow)
except Exception as exc:
    print(f"AVISO: no se pudo activar Centro de Procesos: {exc}")

# Reingeniería visual conservadora: navegación robusta, candidatos visibles,
# mapa preservado, sin tocar motor científico ni multiagente_conn/.
try:
    from gui.interface_reengineering_patch import apply_interface_reengineering
    apply_interface_reengineering(MainWindow)
except Exception as exc:
    print(f"AVISO: no se pudo activar reingeniería visual: {exc}")

# Ajuste responsivo adicional: auto-colapsa sidebar y mejora Outreach.
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] try:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3]     from gui.responsive_sidebar_patch import apply_responsive_sidebar_patch
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3]     apply_responsive_sidebar_patch(MainWindow)
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] except Exception as exc:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3]     print(f"AVISO: no se pudo activar sidebar responsivo: {exc}")
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] 
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # V34: ayuda contextual bilingüe + tooltips + Help Center visual.
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # Solo capa de UX: no cambia motores, gates, scoring ni LAB_READY.
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_1_5] try:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     from gui.v34_contextual_help_patch import apply_v34_contextual_help_patch
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     apply_v34_contextual_help_patch(MainWindow)
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5] except Exception as exc:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     print(f"AVISO: no se pudo activar ayuda contextual V34: {exc}")
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] 
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] 
# [DISABLED_BY_V35_1] # V34.1.2: ayuda específica por ventana, modal bilingüe autoritativo y paso a paso.
# [DISABLED_BY_V35_1] # Solo UX/documentación: no cambia motores, gates, scoring, Candidate Factory ni LAB_READY.
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_1_5] try:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     from gui.v34_1_2_authoritative_screen_help import apply_v34_1_2_authoritative_screen_help
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     apply_v34_1_2_authoritative_screen_help(MainWindow)
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5] except Exception as exc:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     print(f"AVISO: no se pudo activar ayuda autoritativa V34.1.2: {exc}")
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] 
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] 
# [DISABLED_BY_V35_1] 
# V34.1.3: limpia botones de ayuda duplicados y deja uno por header real.
# Solo UX/documentación: no cambia motores, gates, scoring, Candidate Factory ni LAB_READY.
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_1_5] try:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     from gui.v34_1_3_single_help_button_cleanup import apply_v34_1_3_single_help_button_cleanup
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     apply_v34_1_3_single_help_button_cleanup(MainWindow)
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5] except Exception as exc:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] # [DISABLED_BY_V34_1_5]     print(f"AVISO: no se pudo activar limpieza de ayuda V34.1.3: {exc}")
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] 
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] 
# [DISABLED_BY_V35_1] 
# V34.1.5: ayuda contextual real de pantalla actual.
# Solo UX/documentación: no cambia motores, gates, scoring, Candidate Factory ni LAB_READY.
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] try:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2]     from gui.v34_1_5_true_context_help import apply_v34_1_5_true_context_help
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2]     apply_v34_1_5_true_context_help(MainWindow)
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] except Exception as exc:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2]     print(f"AVISO: no se pudo activar ayuda contextual real V34.1.5: {exc}")
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] # [DISABLED_BY_V34_2] 
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] 
# [DISABLED_BY_V35_1] 
# V34.2: ayuda contextual exacta por screen_key explícito.
# Solo UX/documentación: no cambia motores, gates, scoring, Candidate Factory ni LAB_READY.
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] try:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3]     from gui.v34_2_explicit_context_help import apply_v34_2_explicit_context_help
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3]     apply_v34_2_explicit_context_help(MainWindow)
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] except Exception as exc:
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3]     print(f"AVISO: no se pudo activar ayuda contextual explícita V34.2: {exc}")
# [DISABLED_BY_V35_1] # [DISABLED_BY_V34_3] 
# [DISABLED_BY_V35_1] 

# V34.3: ayuda contextual exacta por navegación explícita/screen_key.
# Solo UX/documentación: no cambia motores, gates, scoring, Candidate Factory ni LAB_READY.
try:
    from gui.v34_3_explicit_navigation_help_registry import apply_v34_3_explicit_navigation_help_registry
    apply_v34_3_explicit_navigation_help_registry(MainWindow)
except Exception as exc:
    print(f"AVISO: no se pudo activar ayuda contextual explícita V34.3: {exc}")



# V35.1: Candidate Factory GUI canónica + V34.3 ayuda explícita + auditoría.
# Solo UX/orquestación/auditoría: no cambia motores, gates, scoring ni LAB_READY.
try:
    from gui.v35_candidate_factory_panel_patch import apply_v35_candidate_factory_panel_patch
    apply_v35_candidate_factory_panel_patch()
except Exception as exc:
    print(f"AVISO: no se pudo activar Candidate Factory GUI V35.1: {exc}")

try:
    from gui.v34_3_explicit_navigation_help_registry import apply_v34_3_explicit_navigation_help_registry
    apply_v34_3_explicit_navigation_help_registry(MainWindow)
except Exception as exc:
    print(f"AVISO: no se pudo activar ayuda contextual explícita V34.3/V35.1: {exc}")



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
