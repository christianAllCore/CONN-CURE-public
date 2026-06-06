"""
preparar_zip_senadi.py — Genera ZIP limpio del codigo CONN-CURE para SENADI.

EXCLUYE automaticamente:
   - Secuencias especificas (carpeta results/)
   - API keys (.env)
   - Binarios externos DTU (apps/ con NetMHCpan, NetMHCstabpan, etc.)
   - Dossiers firmados (IP_REGISTROS/)
   - Caches y temp files

INCLUYE:
   - Codigo Python del framework
   - Estructura de directorios
   - README.md, requirements.txt
   - Scripts del pipeline (sin datos especificos)
"""
import os
import sys
import zipfile
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path("c:/DATA_LEAD_EC/PA_GUI")
OUTPUT = Path("c:/DATA_LEAD_EC/IP_REGISTROS/CONN-CURE-software-SENADI.zip")
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

# Carpetas/archivos a EXCLUIR totalmente (no se incluyen en el ZIP)
EXCLUDE_PATHS = {
    "results",           # Outputs con peptidos especificos
    "apps",              # Binarios externos DTU (no son nuestros)
    "IP_REGISTROS",      # Dossiers firmados (separado)
    "borradores_email",  # Drafts de emails
    "tmp",               # Temporales
    "logs",              # Logs
    "data",              # Datasets
    "outputs",           # Outputs
    "checkpoints",       # Modelos entrenados (no son nuestros)
    "__pycache__",       # Python cache
    ".git",              # Git internal
    ".idea",             # IDE
    ".vscode",           # IDE
    ".claude",           # Claude internal
    "node_modules",      # Node cache
    "venv",              # Virtual env
    "env",               # Virtual env alternativo
    ".env",              # API keys
    "kaggle.json",       # Tokens
    "access_token",      # Tokens
}

# Patterns de archivos a excluir
EXCLUDE_EXTENSIONS = {
    ".pyc",       # Python compilado
    ".log",       # Logs
    ".tmp",       # Temp
    ".ots",       # OpenTimestamps
    ".jsonl",     # Logs Claude
    ".db",        # SQLite
    ".sqlite",    # SQLite
    ".cache",     # Cache
}

# Patrones de nombre a excluir (SOLO los criticos: peptidos especificos + tokens)
EXCLUDE_NAME_PATTERNS = [
    "nyillnvll",     # Peptido especifico
    "sietettiry",    # Peptido especifico
    "cpegiilrl",     # Peptido especifico
    "milepwvay",     # Peptido vetado pero igual fuera
    ".env",          # API keys
    "_secret",       # Anything with _secret
    "_private",      # Anything with _private
    "kaggle.json",   # Kaggle token
    "access_token",  # Tokens
]


def should_exclude(path: Path) -> bool:
    """True si el archivo/carpeta debe excluirse."""
    parts = path.parts
    name = path.name.lower()

    # Excluir si algun directorio padre esta en EXCLUDE_PATHS
    for part in parts:
        if part in EXCLUDE_PATHS:
            return True

    # Excluir por extension
    if path.suffix.lower() in EXCLUDE_EXTENSIONS:
        return True

    # Excluir por nombre/patron
    for pattern in EXCLUDE_NAME_PATTERNS:
        if pattern.lower() in name:
            return True

    return False


def main():
    print("=" * 64)
    print("Generando ZIP limpio para SENADI Ecuador")
    print("=" * 64)
    print()

    incluidos = 0
    excluidos = 0
    total_size = 0
    seen_arcnames = set()  # Para evitar duplicados

    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        # Walk manual para poder skip directorios excluidos completos (evita symlinks rotos)
        def _on_error(e): pass  # Ignorar errores de walk (symlinks rotos en apps/)
        for dirpath, dirnames, filenames in os.walk(str(ROOT), followlinks=False, onerror=_on_error):
            # Skip directorios excluidos (modifica dirnames in-place)
            dirnames[:] = [d for d in dirnames if d not in EXCLUDE_PATHS]

            for fn in filenames:
                fpath = Path(dirpath) / fn
                try:
                    if not fpath.is_file():
                        continue
                except (OSError, PermissionError):
                    excluidos += 1
                    continue

                # Path relativo desde ROOT
                rel = fpath.relative_to(ROOT)

                if should_exclude(rel):
                    excluidos += 1
                    continue

            try:
                size = fpath.stat().st_size
                # Excluir archivos gigantes (>50 MB, probable que sean datos)
                if size > 50 * 1024 * 1024:
                    print(f"[SKIP big] {rel} ({size/1024/1024:.1f} MB)")
                    excluidos += 1
                    continue

                # Agregar al ZIP con path relativo limpio (evitar duplicados)
                arcname = f"CONN-CURE/{rel.as_posix()}"
                if arcname in seen_arcnames:
                    excluidos += 1
                    continue
                seen_arcnames.add(arcname)
                zf.write(fpath, arcname)
                incluidos += 1
                total_size += size
            except (PermissionError, OSError) as e:
                print(f"[ERR] {rel}: {e}")
                excluidos += 1

    final_size = OUTPUT.stat().st_size
    print()
    print(f"Archivos incluidos: {incluidos}")
    print(f"Archivos excluidos: {excluidos}")
    print(f"Tamaño original:    {total_size / 1024 / 1024:.1f} MB")
    print(f"Tamaño ZIP:         {final_size / 1024 / 1024:.1f} MB")
    print()
    print(f"ZIP generado: {OUTPUT}")
    print()
    print("VERIFICACION RAPIDA — primeros 30 archivos del ZIP:")
    with zipfile.ZipFile(OUTPUT, "r") as zf:
        for name in zf.namelist()[:30]:
            print(f"   {name}")
    if incluidos > 30:
        print(f"   ... y {incluidos - 30} archivos mas")
    print()
    print("OK. Subi este ZIP a SENADI como 'Codigo fuente del programa'.")


if __name__ == "__main__":
    main()
