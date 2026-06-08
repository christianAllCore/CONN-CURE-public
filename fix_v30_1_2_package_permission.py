# fix_v30_1_2_package_permission.py
# Corrige PermissionError WinError 5 al regenerar el paquete outreach v30.1.2.
# Ejecutar desde C:\DATA_LEAD_EC\PA_GUI:
#   python fix_v30_1_2_package_permission.py

from __future__ import annotations

from pathlib import Path

ROOT = Path.cwd()
builder = ROOT / "v30_research" / "outreach_package" / "builder.py"

if not (ROOT / ".git").exists():
    raise SystemExit("[FAIL] Ejecuta esto desde la raiz del repo: C:\\DATA_LEAD_EC\\PA_GUI")

if not builder.exists():
    raise SystemExit("[FAIL] No existe v30_research/outreach_package/builder.py")

text = builder.read_text(encoding="utf-8")

if "import os" not in text:
    text = text.replace("import json\n", "import json\nimport os\n")
if "import stat" not in text:
    text = text.replace("import shutil\n", "import shutil\nimport stat\n")

helper = """
def _on_rm_error(func, path, exc_info):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        raise


def _safe_prepare_package_dir() -> None:
    # Windows can lock this folder if Explorer/preview pane is open.
    # Keep the folder and overwrite expected files instead of aborting.
    if PACKAGE_DIR.exists():
        try:
            shutil.rmtree(PACKAGE_DIR, onerror=_on_rm_error)
        except PermissionError:
            pass
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)
"""

if "def _safe_prepare_package_dir()" not in text:
    marker = "def ensure_source_files() -> None:\n"
    if marker not in text:
        raise SystemExit("[FAIL] No encontre ensure_source_files() para insertar helper")
    text = text.replace(marker, helper + "\n\n" + marker)

old = """    if PACKAGE_DIR.exists():
        shutil.rmtree(PACKAGE_DIR)
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)
"""
new = """    _safe_prepare_package_dir()
"""
if old in text:
    text = text.replace(old, new)

old_zip = """    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
"""
new_zip = """    try:
        if ZIP_PATH.exists():
            ZIP_PATH.unlink()
        zip_target = ZIP_PATH
    except PermissionError:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_target = ZIP_PATH.with_name(f"{ZIP_PATH.stem}_{stamp}{ZIP_PATH.suffix}")
    with zipfile.ZipFile(zip_target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
"""
if old_zip in text:
    text = text.replace(old_zip, new_zip)

text = text.replace(
    '"zip": str(ZIP_PATH.relative_to(PROJECT_ROOT)),',
    '"zip": str(zip_target.relative_to(PROJECT_ROOT)),'
)

builder.write_text(text, encoding="utf-8")
print("[OK] builder.py parcheado para evitar PermissionError WinError 5.")

import subprocess
subprocess.run(["python", "-m", "py_compile", "v30_research/outreach_package/builder.py", "v30_research/outreach_package_cli.py"], check=True)
subprocess.run(["python", "-m", "v30_research.outreach_package_cli"], check=True)
subprocess.run(["git", "diff", "--check"], check=True)

print("[OK] Paquete outreach regenerado.")
print("Siguiente:")
print('  python finalize_v30_1_2_gui_integration.py')
print('  git status --short')
print('  git add .')
print('  git commit -m "v30.1.2: integrate outreach package into GUI"')
print('  git push')
