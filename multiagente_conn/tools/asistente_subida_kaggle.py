"""
asistente_subida_kaggle.py — Asistente para subida MANUAL de notebooks MD a Kaggle.

Por que manual: los tokens Kaggle KGAT_ tienen vida corta y el CLI falla con 401
en queries y a veces en uploads. La subida web (drag & drop) NO usa token —
autentica con cookies de sesion del navegador y siempre funciona.

Este asistente:
   1. Lista los notebooks MD pendientes de subir
   2. Abre la carpeta de notebooks en Explorador
   3. Abre kaggle.com/code/new en el navegador (1 pestania por peptido)
   4. Imprime las instrucciones paso a paso en consola

Costo: $0 (web Kaggle gratis).
"""
import json
import os
import subprocess
import sys
import webbrowser
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
KAGGLE_DIR = ROOT / "results" / "kaggle"


def main():
    print("=" * 72)
    print("CONN-CURE — Asistente de subida MANUAL de notebooks MD a Kaggle GPU")
    print("=" * 72)
    print()
    print("PORQUE MANUAL: los tokens Kaggle KGAT_ tienen vida corta y bugs.")
    print("La subida web (drag & drop) NO usa token y siempre funciona.")
    print()

    # Cargar manifest mas reciente
    manifests = sorted(KAGGLE_DIR.glob("md_manifest_*.json"),
                       key=lambda p: p.stat().st_mtime, reverse=True)
    if not manifests:
        print("[Asistente] No hay notebooks. Genera primero con 'MD Kaggle (generar)'.")
        return

    manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
    notebooks = manifest.get("notebooks", [])
    if not notebooks:
        print("[Asistente] Manifest vacio.")
        return

    print(f"[Asistente] {len(notebooks)} notebooks listos para subir:")
    for i, nb in enumerate(notebooks, 1):
        print(f"   {i}. {nb['peptide']:<12} ({nb['allele']:<14}) -> {Path(nb['notebook']).name}")
    print()

    # Abrir carpeta
    print("[Asistente] Abriendo carpeta con los 3 .ipynb en Explorador...")
    try:
        os.startfile(str(KAGGLE_DIR))
    except Exception as e:
        try:
            subprocess.Popen(["explorer.exe", str(KAGGLE_DIR)])
        except Exception:
            print(f"   ERROR abriendo carpeta: {e}")
            print(f"   Ruta manual: {KAGGLE_DIR}")

    # Abrir 1 pestania de New Notebook por peptido (con 1 seg entre ellas)
    print("[Asistente] Abriendo 3 pestanias de 'New Notebook' en Kaggle...")
    import time
    for i, nb in enumerate(notebooks, 1):
        # URL del Create New Notebook
        webbrowser.open("https://www.kaggle.com/code")
        time.sleep(0.7)
    print()

    # Instrucciones paso a paso
    print("=" * 72)
    print("INSTRUCCIONES PASO A PASO (replicar para cada notebook)")
    print("=" * 72)
    print()
    print("Para CADA uno de los 3 notebooks (5 min total):")
    print()
    print("  1. En la pestania de Kaggle (kaggle.com/code) click boton '+ Create'")
    print("     (arriba izquierda) -> 'New Notebook'")
    print()
    print("  2. En el editor del notebook, menu superior: File -> Import Notebook")
    print()
    print("  3. Arrastra el .ipynb desde Explorador (que esta abierto) al cuadro")
    print("     de drop, o click 'Browse' y selecciona el archivo")
    print()
    print("  4. Panel derecho 'Notebook Settings' (icono engrane):")
    print("       Accelerator -> 'GPU T4 x2'")
    print("       Internet    -> ON")
    print("       Persistence -> Files only (default)")
    print()
    print("  5. Boton 'Save Version' arriba derecha (azul) ->")
    print("     'Save & Run All (Commit)' -> Save")
    print("     Status cambia a 'Running' en pocos segundos.")
    print()
    print("  6. Cerra la pestania. Sigue corriendo en background (~2-4 h).")
    print()
    print("Notebooks a subir (en este orden recomendado):")
    for i, nb in enumerate(notebooks, 1):
        nb_name = Path(nb['notebook']).name
        print(f"   {i}. {nb_name}")
        print(f"      titulo sugerido: 'CONN-CURE MD pMHC {nb['peptide']} {nb['allele']}'")
        print()

    print("Cuando los 3 esten Running:")
    print("   - Cierra el navegador. Volvera en 2-4 h con status 'Successful'.")
    print("   - Para verificar: usa el boton 'Estado runs MD Kaggle' en la GUI.")
    print()
    print("=" * 72)
    print("Listo. El navegador y la carpeta deberian estar abiertos.")
    print("=" * 72)


if __name__ == "__main__":
    main()
