"""
empaquetar.py — Genera un ZIP auditable y limpio de CONN-CURE PA GUI.

Uso:
    python empaquetar.py

Salida:
    dist/CONN_CURE_PA_GUI_AUDIT_YYYY-MM-DD.zip

Objetivo:
    Crear un paquete revisable SIN secretos, SIN caches, SIN .env,
    SIN __pycache__, SIN .pytest_cache, SIN .claude y SIN datos privados.

Este script NO sube nada a internet. Solo crea un ZIP local.

Versión corregida:
    - No recorre carpetas excluidas como multiagente_conn/apps/.
    - Tolera OSError/WinError 1920 en rutas inaccesibles.
    - Evita fallar por symlinks, enlaces raros o archivos protegidos.
"""
from __future__ import annotations

import os
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
ZIP_NAME = f"CONN_CURE_PA_GUI_AUDIT_{date.today().isoformat()}.zip"

EXCLUDE_DIR_NAMES = {
    ".git",
    ".pytest_cache",
    "__pycache__",
    ".claude",
    ".vscode",
    ".idea",
    "backups",
    "private_data",
    "patient_data",
    "raw_clinical_data",
    ".tmp.driveupload",
    ".tmp.drivedownload",
    "dist",
    # core protegido: tiene la narrativa del pipeline ("cura"); NO va al paquete
    # de auditoria conservador. Se mantiene local. (Audit = GUI/branches/docs/tests.)
    "multiagente_conn",
    # caches descargados (GTEx/HPA), pesados y reproducibles
    "data",
}

EXCLUDE_FILE_NAMES = {
    ".env",
    ".env.local",
    ".env.example",
    "api_keys.json",
    "access_token",
    "kaggle.json",
    "desktop.ini",
    "Thumbs.db",
    ".DS_Store",
}

EXCLUDE_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".log",
    ".tmp",
    ".bak",
    ".swp",
    ".swo",
    ".key",
    ".pem",
    ".zip",
    ".sha256",
    ".pdf",
    ".cif",
    ".ots",
}

# Carpetas completas que no deben entrar al ZIP auditable.
EXCLUDE_PREFIXES = (
    "multiagente_conn/results/",
    "multiagente_conn/dashboard/cache/",
    "multiagente_conn/apps/",
    "reports/html/",
    "reports/pdf/",
    "reports/json/",
    "reports/csv/",
    "branches/immunopeptidomics_atlas/reports/",
)

REQUIRED_PATHS = [
    "CONN_CURE_GUI.py",
    "docs/MANIFEST_THERANOSTICS.md",
    "docs/NO_LAB_READY_CANDIDATES_REPORT.md",
    "branches/theranostics",
    "branches/peptide_hla",
    "dynamic_map",
    "tests",
]


def rel_posix(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def is_excluded_path(path: Path) -> bool:
    """True si la ruta no debe procesarse ni incluirse."""
    try:
        rel = rel_posix(path)
        parts = path.relative_to(ROOT).parts
    except Exception:
        return True

    if any(part in EXCLUDE_DIR_NAMES for part in parts):
        return True

    if any(rel == prefix.rstrip("/") or rel.startswith(prefix) for prefix in EXCLUDE_PREFIXES):
        return True

    if path.name in EXCLUDE_FILE_NAMES:
        return True

    if path.suffix.lower() in EXCLUDE_SUFFIXES:
        return True

    return False


def iter_files_safe(root: Path):
    """
    Recorre archivos evitando carpetas excluidas y tolerando errores de acceso.
    No usa Path.rglob("*") porque en Windows puede fallar con rutas inaccesibles.
    """
    for current_root, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        current = Path(current_root)

        # Podar carpetas excluidas antes de entrar.
        kept_dirs = []
        for d in dirnames:
            dpath = current / d
            if is_excluded_path(dpath):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for filename in filenames:
            p = current / filename
            if is_excluded_path(p):
                continue
            try:
                if p.is_file():
                    yield p
            except OSError as exc:
                print(f"[AVISO] Sin acceso; omitido: {p} ({exc})")
            except Exception as exc:
                print(f"[AVISO] Ruta problemática; omitida: {p} ({exc})")


def check_required_paths() -> list[str]:
    missing = []
    for rel in REQUIRED_PATHS:
        if not (ROOT / rel).exists():
            missing.append(rel)
    return missing


def looks_sensitive_name(path: Path) -> bool:
    """Detecta nombres sensibles ANTES de aplicar exclusiones de empaquetado."""
    name = path.name.lower()
    rel = path.as_posix().lower()
    return (
        name in {n.lower() for n in EXCLUDE_FILE_NAMES}
        or path.suffix.lower() in {".key", ".pem"}
        or ".env" in name
        or "secret" in rel
        or "token" in rel
        or "credential" in rel
        or "api_key" in rel
        or "apikey" in rel
    )


def iter_all_files_for_sensitive_scan(root: Path):
    """Escaneo crudo: no entra en .git/dist/cache, pero sí detecta .env/key/pem."""
    skip_dirs = {
    ".git", "dist", "__pycache__", ".pytest_cache", ".claude", ".vscode", ".idea",
    "multiagente_conn", "data", "backups", ".tmp.driveupload", ".tmp.drivedownload",
}
    for current_root, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        current = Path(current_root)
        for filename in filenames:
            p = current / filename
            try:
                if p.is_file():
                    yield p
            except OSError as exc:
                print(f"[AVISO] Sin acceso durante scan sensible; omitido: {p} ({exc})")


def scan_sensitive_files() -> list[str]:
    """Avisa si existen archivos sensibles locales, aunque luego sean excluidos del ZIP."""
    sensitive = []
    for p in iter_all_files_for_sensitive_scan(ROOT):
        try:
            if looks_sensitive_name(p):
                sensitive.append(rel_posix(p))
        except OSError as exc:
            print(f"[AVISO] Sin acceso durante scan; omitido: {p} ({exc})")
    return sensitive


def build_zip() -> Path:
    DIST.mkdir(exist_ok=True)
    zip_path = DIST / ZIP_NAME

    included = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in iter_files_safe(ROOT):
            rel = rel_posix(p)
            try:
                zf.write(p, rel)
                included += 1
            except OSError as exc:
                print(f"[AVISO] No se pudo incluir; omitido: {rel} ({exc})")

    print(f"[OK] ZIP creado: {zip_path}")
    print(f"[OK] Archivos incluidos: {included}")
    return zip_path


def verify_zip(zip_path: Path) -> int:
    forbidden_fragments = [
        ".env",
        "__pycache__",
        ".pytest_cache",
        ".claude",
        "private_data",
        "patient_data",
        "raw_clinical_data",
        "multiagente_conn",
        "multiagente_conn/apps",
        "data/",
        ".key",
        ".pem",
        ".sha256",
    ]

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        bad = [n for n in names if any(frag in n for frag in forbidden_fragments)]

    if bad:
        print("[ERROR] El ZIP contiene archivos prohibidos:")
        for b in bad[:50]:
            print(f"  - {b}")
        if len(bad) > 50:
            print(f"  ... y {len(bad) - 50} más")
        return 3

    print("[OK] Verificación de exclusiones superada.")
    return 0


def main() -> int:
    print("CONN-CURE audit packager")
    print(f"ROOT: {ROOT}")

    missing = check_required_paths()
    if missing:
        print("[ERROR] Faltan rutas obligatorias:")
        for m in missing:
            print(f"  - {m}")
        return 2

    sensitive = scan_sensitive_files()
    if sensitive:
        print("[AVISO] Existen archivos sensibles/locales en la carpeta. NO se incluirán:")
        for s in sensitive:
            print(f"  - {s}")

    zip_path = build_zip()
    result = verify_zip(zip_path)
    if result != 0:
        return result

    print("Siguiente paso sugerido:")
    print("  1) Revisar el ZIP en dist/")
    print("  2) No subir dist/*.zip al repo normal; usarlo como release o respaldo auditable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
