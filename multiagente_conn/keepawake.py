"""
Mantiene el computador despierto mientras CONN-CURE trabaja.
Usa la API de Windows para impedir suspension/hibernacion.
"""
import ctypes
import sys

ES_CONTINUOUS       = 0x80000000
ES_SYSTEM_REQUIRED  = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002   # mantiene pantalla encendida tambien

def activar():
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED   # sistema despierto, pantalla puede apagarse
        )

def desactivar():
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
