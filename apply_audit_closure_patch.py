# -*- coding: utf-8 -*-
"""
apply_audit_closure_patch.py

Parche local conservador para cerrar el punch-list GPT/Claude en PA_GUI.

USO:
    cd C:\DATA_LEAD_EC\PA_GUI
    python C:\RUTA\apply_audit_closure_patch.py

NO toca:
    - multiagente_conn/
    - scoring
    - datos confidenciales

Toca solo:
    - branches/theranostics/fetch_hpa.py
    - empaquetar.py
    - .gitignore
    - gui/discovery_map_panel.py
    - tests/test_ui_conservative_audit.py
"""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

ROOT = Path.cwd()


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def write(rel: str, text: str) -> None:
    p = ROOT / rel
    p.write_text(text, encoding="utf-8")


def backup(rel: str) -> None:
    p = ROOT / rel
    b = p.with_suffix(p.suffix + ".auditbak")
    if p.exists() and not b.exists():
        shutil.copy2(p, b)


def replace_exact(rel: str, old: str, new: str) -> bool:
    backup(rel)
    text = read(rel)
    if old not in text:
        print(f"[WARN] No se encontro bloque exacto en {rel}")
        return False
    write(rel, text.replace(old, new, 1))
    print(f"[OK] {rel}: reemplazo aplicado")
    return True


def patch_fetch_hpa() -> None:
    rel = "branches/theranostics/fetch_hpa.py"
    old = '\n'.join([
        '"""fetch_hpa.py — Human Protein Atlas -> import + report (opt-in).',
        '',
        'HPA aporta dos cosas que GTEx bulk no:',
        '  - LOCALIZACIÓN SUBCELULAR real (mejora el filtro surfaceome),',
        '  - niveles de PROTEÍNA (IHC) en tejido normal, ya en vocabulario',
        '    Not detected/Low/Medium/High (no hace falta umbral).',
        '',
        'Uso:',
        '    python -m branches.theranostics.fetch_hpa             # descarga si falta',
        '    python -m branches.theranostics.fetch_hpa --no-download',
        '',
        'Descarga `normal_tissue.tsv.zip` (~30MB) y `subcellular_location.tsv.zip`,',
        'se queda con los genes de la semilla, escribe `examples/real_targets.csv` y',
        'regenera la cartera. Ejecutar el script = consentimiento de red (opt-in).',
        '"""',
    ])
    new = '\n'.join([
        '"""fetch_hpa.py — Human Protein Atlas -> cross-check/import + report (opt-in).',
        '',
        'Uso principal actual:',
        '    python -m branches.theranostics.fetch_hpa',
        '',
        'A 2026-06, el flujo por defecto usa la API por gen de HPA como cross-check',
        'conservador:',
        '  - LOCALIZACIÓN SUBCELULAR (scml/scl; inmunofluorescencia/subcellular),',
        '  - RNA adrenal (rnatsm).',
        '',
        'IMPORTANTE:',
        '  - La API activa NO es IHC completa de abundancia proteica en tejido normal.',
        '  - IHC / proteína in situ siguen siendo evidencia faltante o revisión manual.',
        '  - "unknown" en HPA NO implica "no superficie"; solo "no caracterizado".',
        '',
        'Modo legacy:',
        '    python -m branches.theranostics.fetch_hpa --bulk',
        '',
        'El modo --bulk intenta descargas masivas históricas (`normal_tissue.tsv.zip`',
        'y `subcellular_location.tsv.zip`) para integrar a `examples/real_targets.csv`',
        'si HPA restaura esas URLs. Ejecutar el script = consentimiento de red (opt-in).',
        '"""',
    ])
    if not replace_exact(rel, old, new):
        text = read(rel)
        if "La API activa NO es IHC completa" in text:
            print("[OK] fetch_hpa.py ya estaba corregido")
        else:
            raise RuntimeError("No se pudo corregir docstring HPA; revisar manualmente")


def patch_gitignore() -> None:
    rel = ".gitignore"
    backup(rel)
    text = read(rel)
    marker = "# Imagenes pesadas de output (los cif/pdf/zip NO van a git)\n"
    block = (
        "# Artefactos auditables / outputs pesados generados localmente\n"
        "# No subir ZIPs ni adjuntos generados al repo normal; usar release/respaldo auditable.\n"
        "dist/\n"
        "*.zip\n"
        "*.sha256\n"
        "*.pdf\n"
        "*.cif\n\n"
    )
    if "dist/" not in text and marker in text:
        text = text.replace(marker, block + marker, 1)
    elif "dist/" not in text:
        text += "\n" + block

    text = text.replace(
        "# En la sección de Backups, cámbialo por esto para asegurar TODA la carpeta:\n"
        "# Backups (Bloqueo total para evitar subir duplicados de código pesados)\n",
        "# Backups (Bloqueo total para evitar subir duplicados de código pesados)\n",
    )
    text = text.replace(".tmp.driveupload/ \n", ".tmp.driveupload/\n")
    text = text.replace(".tmp.drivedownload/ \n", ".tmp.drivedownload/\n")
    text = text.replace("multiagente_conn/apps/ \n", "multiagente_conn/apps/\n")
    text = text.replace("desktop.ini \n", "desktop.ini\n")
    text = re.sub(r"(desktop\.ini\n){2,}", "desktop.ini\n", text)

    write(rel, text)
    print("[OK] .gitignore actualizado")


def patch_empaquetar() -> None:
    rel = "empaquetar.py"
    backup(rel)
    text = read(rel)

    if '".sha256"' not in text:
        text = text.replace(
            '    ".zip",\n    ".ots",\n}',
            '    ".zip",\n    ".sha256",\n    ".pdf",\n    ".cif",\n    ".ots",\n}',
        )

    old = '''def scan_sensitive_files() -> list[str]:
    """Escanea solo rutas NO excluidas para detectar secretos que no deberían existir."""
    sensitive = []
    for p in iter_files_safe(ROOT):
        try:
            if p.name in EXCLUDE_FILE_NAMES or p.suffix.lower() in {".key", ".pem"}:
                sensitive.append(rel_posix(p))
        except OSError as exc:
            print(f"[AVISO] Sin acceso durante scan; omitido: {p} ({exc})")
    return sensitive
'''
    new = '''def looks_sensitive_name(path: Path) -> bool:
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
    skip_dirs = {".git", "dist", "__pycache__", ".pytest_cache", ".claude", ".vscode", ".idea"}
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
'''
    if old in text:
        text = text.replace(old, new, 1)
    elif "def looks_sensitive_name(" in text:
        print("[OK] empaquetar.py: scan sensible ya existe")
    else:
        print("[WARN] No se encontro scan_sensitive_files original; revisar manualmente")

    text = text.replace(
        '        "multiagente_conn/apps",\n    ]',
        '        "multiagente_conn",\n        "multiagente_conn/apps",\n        "data/",\n        ".key",\n        ".pem",\n        ".sha256",\n    ]',
    )

    write(rel, text)
    print("[OK] empaquetar.py actualizado")


def patch_discovery_map_panel() -> None:
    rel = "gui/discovery_map_panel.py"
    backup(rel)
    text = read(rel)

    text = text.replace(
        '"subtitle": "APA THERANOSTIC DISCOVERY MAP",',
        '"subtitle": "APA MOLECULAR DISCOVERY MAP",',
    )

    helper = '''        def _external_script_missing_message(script: Path) -> str:
            return (
                "\\n[aviso] herramienta local no incluida en paquete auditable:\\n"
                f"  {script}\\n"
                "Este boton depende del repo hermano IP_REGISTROS en tu PC. "
                "El ZIP auditable conserva la GUI/docs/tests, pero no incluye esa herramienta local.\\n"
            )

'''
    if "def _external_script_missing_message(script: Path)" not in text:
        marker = '''        def append(text: str) -> None:
            out.configure(state="normal")
            out.insert("end", text)
            out.see("end")
            out.configure(state="disabled")

'''
        if marker not in text:
            raise RuntimeError("No se encontro marcador append() para insertar guard externo")
        text = text.replace(marker, marker + helper, 1)

    old = '''                if not script.exists():
                    append(f"\\n[error] no existe el script: {script}\\n")
                    return
'''
    new = '''                if not script.exists():
                    append(_external_script_missing_message(script))
                    return
'''
    if old in text:
        text = text.replace(old, new, 1)
    elif "_external_script_missing_message(script)" in text:
        print("[OK] discovery_map_panel.py: guard externo ya aplicado")
    else:
        raise RuntimeError("No se encontro bloque de script.exists() para reemplazar")

    write(rel, text)
    print("[OK] gui/discovery_map_panel.py actualizado")


def patch_tests() -> None:
    rel = "tests/test_ui_conservative_audit.py"
    backup(rel)
    text = read(rel)

    if "import empaquetar" not in text:
        text = text.replace(
            "from branches.theranostics.packages import build_text  # noqa: E402\n",
            "from branches.theranostics.packages import build_text  # noqa: E402\n"
            "import empaquetar  # noqa: E402\n",
            1,
        )

    extra = r'''

# --- #7 (GPT): cierre auditable HPA/packager/titulos/rutas externas ---
def test_fetch_hpa_docstring_does_not_claim_active_api_is_full_ihc():
    from branches.theranostics import fetch_hpa
    doc = (fetch_hpa.__doc__ or "").lower()
    assert "api activa no es ihc completa" in doc
    assert "evidencia faltante" in doc
    assert "unknown" in doc and "no implica" in doc


def test_packager_excludes_audit_artifacts_and_detects_sensitive_names():
    assert "dist" in empaquetar.EXCLUDE_DIR_NAMES
    assert ".zip" in empaquetar.EXCLUDE_SUFFIXES
    assert ".sha256" in empaquetar.EXCLUDE_SUFFIXES
    assert ".pdf" in empaquetar.EXCLUDE_SUFFIXES
    assert ".cif" in empaquetar.EXCLUDE_SUFFIXES
    assert empaquetar.looks_sensitive_name(Path(".env"))
    assert empaquetar.looks_sensitive_name(Path("x/API_KEY.txt"))
    assert empaquetar.looks_sensitive_name(Path("secret.pem"))


def test_visible_public_title_uses_molecular_not_theranostic():
    from gui import discovery_map_panel as dmp
    assert dmp.COPY["es"]["subtitle"] == "APA MOLECULAR DISCOVERY MAP"
    assert dmp.COPY["en"]["subtitle"] == "APA MOLECULAR DISCOVERY MAP"


def test_external_script_missing_message_is_safe_text():
    src = (ROOT / "gui" / "discovery_map_panel.py").read_text(encoding="utf-8")
    assert "herramienta local no incluida en paquete auditable" in src
    assert "[error] no existe el script" not in src
'''
    if "test_fetch_hpa_docstring_does_not_claim_active_api_is_full_ihc" not in text:
        text += extra

    write(rel, text)
    print("[OK] tests/test_ui_conservative_audit.py actualizado")


def main() -> int:
    required = [
        "branches/theranostics/fetch_hpa.py",
        "empaquetar.py",
        ".gitignore",
        "gui/discovery_map_panel.py",
        "tests/test_ui_conservative_audit.py",
    ]
    missing = [p for p in required if not (ROOT / p).exists()]
    if missing:
        print("[ERROR] Ejecuta este script desde la raiz de PA_GUI. Faltan:")
        for p in missing:
            print(f"  - {p}")
        return 2

    print("[CONN-CURE] Aplicando cierre auditable GPT/Claude...")
    patch_fetch_hpa()
    patch_gitignore()
    patch_empaquetar()
    patch_discovery_map_panel()
    patch_tests()

    print("\n[OK] Parche aplicado. Backups .auditbak creados si no existian.")
    print("\nEjecutar ahora:")
    print("  python -m py_compile branches/theranostics/fetch_hpa.py branches/theranostics/packages.py gui/discovery_map_panel.py gui/status_strip.py empaquetar.py")
    print("  python -m pytest tests -q")
    print("  python -c \"import sys; sys.path.insert(0,'.'); from gui.main_window import MainWindow; import tkinter as tk; r=tk.Tk(); r.geometry('1342x600'); w=MainWindow(r); r.update(); print('SMOKE_OK',len(w.notebook.tabs())); r.destroy()\"")
    print("  python empaquetar.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
