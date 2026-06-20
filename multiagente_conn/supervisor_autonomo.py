"""
supervisor_autonomo.py — El "Cerebro Eterno" de CONN-CURE.
Mantiene el sistema en un loop infinito de auto-ejecución y auto-reprogramación.

USO: python supervisor_autonomo.py
"""
import subprocess
import sys
import time
import os
from pathlib import Path

# =============================================================================
# INYECCIÓN DE RUTA ABSOLUTA (Anti-ModuleNotFoundError)
# =============================================================================
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

# Forzar PYTHONPATH para que los subprocesos vean las carpetas locales
os.environ["PYTHONPATH"] = ROOT_DIR + os.pathsep + os.environ.get("PYTHONPATH", "")


def intentar_autocuracion(error_msg):
    """Llama al protocolo de emergencia para reparar el código vía API."""
    print("\n[HOSPITAL DIGITAL] Detectado fallo crítico. Iniciando autocuración via API...")
    
    from tools.auto_reprogramming import _ejecutar_reprogramacion_via_api
    
    prompt_reparacion = f"""
ERROR DE EJECUCIÓN DETECTADO:
{error_msg}

INSTRUCCIÓN:
Analiza el error anterior y devuelve el archivo corregido.
"""
    # Intentamos la curación usando la API de Gemini que ya está configurada en el router
    return _ejecutar_reprogramacion_via_api(prompt_reparacion, 0)

def preguntar_modo_inicio() -> bool:
    """
    Pregunta si iniciar nuevo ciclo o retomar checkpoint.
    Espera 10 segundos — si no hay respuesta, retoma (default).
    Retorna True si debe arrancar con --nuevo.
    """
    import msvcrt, time, json, os
    checkpoint = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "checkpoint_sesion.json")
    estado_f   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "estado_global.json")

    # Si no hay checkpoint ni estado, siempre nuevo
    if not os.path.exists(checkpoint) and not os.path.exists(estado_f):
        print("[SUPERVISOR] Sin sesion previa — iniciando ciclo nuevo.")
        return True

    # Mostrar estado actual
    try:
        est = json.loads(open(estado_f, encoding="utf-8").read())
        ciclo   = est.get("ciclo_actual", 1)
        prob    = est.get("probabilidad_exito_pct", 0)
        fase    = est.get("fase_actual", "")
        print(f"\n  Estado guardado: Ciclo #{ciclo} | Avance: {prob:.0f}% | {fase}")
    except Exception:
        pass

    try:
        cp = json.loads(open(checkpoint, encoding="utf-8").read())
        hechos = list(cp.get("completados", {}).keys())
        print(f"  Checkpoint: agentes ya completados este ciclo: {hechos}")
    except Exception:
        pass

    print()
    print("  ┌─────────────────────────────────────────────┐")
    print("  │  [N] Ciclo NUEVO — borrar checkpoint        │")
    print("  │  [C] CONTINUAR desde checkpoint (default)   │")
    print("  └─────────────────────────────────────────────┘")
    print("  Tienes 10 segundos. Sin respuesta → CONTINUAR.")
    print()

    inicio = time.time()
    teclas = ""
    while time.time() - inicio < 10:
        if msvcrt.kbhit():
            c = msvcrt.getwch().lower()
            if c in ('\r', '\n'):
                break
            teclas += c
            print(f"  > {teclas}", end="\r")
            if c in ('n', 'c'):
                break
        time.sleep(0.05)

    print()
    if 'n' in teclas:
        print("  [SUPERVISOR] Modo: CICLO NUEVO (--nuevo)")
        return True
    else:
        print("  [SUPERVISOR] Modo: RETOMAR checkpoint (--continuo)")
        return False


def main():
    es_nuevo = preguntar_modo_inicio()
    reintentos = 0
    while True:
        print(f"\n[SUPERVISOR] Lanzando instancia de CONN-CURE (Intento {reintentos + 1})...")

        args = ["main.py", "--continuo"]
        if es_nuevo and reintentos == 0:
            args.append("--nuevo")
        es_nuevo = False  # solo el primer arranque puede ser nuevo

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"   # fuerza salida inmediata sin buffer
        proceso = subprocess.Popen(
            [sys.executable, "-u"] + args,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace",
            cwd=os.path.dirname(os.path.abspath(__file__)),
            env=env,
        )
        # Streaming en tiempo real — cada linea aparece al instante
        for linea in proceso.stdout:
            print(linea, end="", flush=True)
        stderr_out = proceso.stderr.read()
        proceso.wait()

        class resultado:
            returncode = proceso.returncode
            stderr = stderr_out

        if resultado.returncode == 88:
            print("\n[SUPERVISOR] Reinicio solicitado por auto-reprogramación.")
            reintentos = 0
            print("[SUPERVISOR] Cargando nuevo código y evolucionando...")
            time.sleep(2) # Breve pausa para asegurar que los archivos se guardaron
            continue
        
        elif resultado.returncode == 0:
            print("\n[SUPERVISOR] El sistema ha llegado al 100% del pipeline in silico o se ha detenido normalmente.")
            break
        
        else:
            print(f"\n[ALERTA] CRASH DETECTADO.")
            if intentar_autocuracion(resultado.stderr):
                print("[SUPERVISOR] Autocuración exitosa. Reiniciando...")
                reintentos = 0
                time.sleep(2)
            else:
                print("[SUPERVISOR] No se pudo auto-reparar. Esperando intervención o reintento...")
                time.sleep(60)
                reintentos += 1

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[SUPERVISOR] Detenido manualmente por el usuario.")
        sys.exit(0)