"""
upload_md_kaggle.py — Sube automaticamente los notebooks MD pMHC a Kaggle GPU.

Usa el SDK de Kaggle para crear kernels privados con GPU T4 habilitada.
Despues de subir, el run arranca automaticamente en background (2-4 h).
El usuario puede ver el progreso en https://kaggle.com/code

Requisitos (.env):
  KAGGLE_USERNAME=tu_user
  KAGGLE_API_TOKEN=tu_token   (o KAGGLE_KEY)

Costo: $0 (Kaggle GPU T4 gratis, 30 h/semana).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from datetime import datetime

# Encoding fix Windows
os.environ.setdefault("PYTHONUTF8", "1")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent.parent
KAGGLE_DIR = ROOT / "results" / "kaggle"


def _get_creds() -> tuple[str, str]:
    """Lee credenciales Kaggle del .env."""
    user = (os.getenv("KAGGLE_USERNAME") or "").strip()
    token = (os.getenv("KAGGLE_KEY")
             or os.getenv("KAGGLE_API_TOKEN")
             or os.getenv("KAGGLE_TOKEN") or "").strip()
    return user, token


def _setup_kaggle_json(user: str, token: str) -> Path:
    """Crea ~/.kaggle/kaggle.json si no existe. Si existe con contenido valido, RESPETAR."""
    home = Path.home()
    kaggle_dir = home / ".kaggle"
    kaggle_dir.mkdir(exist_ok=True)
    kaggle_json = kaggle_dir / "kaggle.json"
    # Si ya hay un kaggle.json valido (descargado manualmente), no sobrescribir
    if kaggle_json.exists() and kaggle_json.stat().st_size > 10:
        try:
            existing = json.loads(kaggle_json.read_text(encoding="utf-8"))
            if existing.get("username") and existing.get("key"):
                return kaggle_json
        except Exception:
            pass
    kaggle_json.write_text(
        json.dumps({"username": user, "key": token}),
        encoding="utf-8",
    )
    try:
        os.chmod(kaggle_json, 0o600)
    except Exception:
        pass
    return kaggle_json


def _ensure_kaggle_sdk() -> bool:
    try:
        import kaggle  # noqa
        return True
    except ImportError:
        print("[Kaggle] Instalando SDK 'kaggle'...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kaggle"], check=False)
        try:
            import kaggle  # noqa
            return True
        except ImportError:
            return False


def _slug_y_title(peptide: str, allele: str) -> tuple[str, str]:
    """Genera slug Y title que se mapean entre si en Kaggle.
    Kaggle deriva el slug del title (lowercase, spaces -> guiones, sin caracteres especiales).
    Si pedimos un slug que NO coincide con el slug derivado del title, Kaggle crea el kernel
    con OTRO slug y se rompe todo.
    Solucion: title sin caracteres especiales que cuando se sluggify de el slug que queremos.
    """
    # Limpiar allele: HLA-A*24:02 -> "A 24 02"
    a = allele.replace("HLA-", "").replace("*", " ").replace(":", " ")
    title = f"CONN-CURE MD pMHC {peptide} HLA {a}"
    # Slug derivado: lowercase, spaces -> guion, caracteres especiales removidos
    slug = title.lower()
    for ch in (" ", "_", ".", ",", "/", "\\"):
        slug = slug.replace(ch, "-")
    # Compactar guiones multiples
    while "--" in slug:
        slug = slug.replace("--", "-")
    slug = slug.strip("-")
    return slug, title


def _slug(peptide: str, allele: str) -> str:
    """Compatibilidad: solo retorna el slug."""
    return _slug_y_title(peptide, allele)[0]


def subir_notebook(notebook_path: Path, user: str, peptide: str, allele: str,
                   gen: str) -> dict:
    """Sube un notebook al Kaggle, crea kernel privado con GPU."""
    slug, title = _slug_y_title(peptide, allele)

    # Carpeta temporal con kernel-metadata.json + notebook
    workdir = Path(tempfile.mkdtemp(prefix=f"kaggle_md_{peptide}_"))
    try:
        # Copiar notebook con nombre fijo
        nb_dest = workdir / "kernel.ipynb"
        shutil.copy2(notebook_path, nb_dest)

        # Metadata Kaggle
        metadata = {
            "id": f"{user}/{slug}",
            "title": title,
            "code_file": "kernel.ipynb",
            "language": "python",
            "kernel_type": "notebook",
            "is_private": "true",
            "enable_gpu": "true",
            "enable_internet": "true",
        }
        (workdir / "kernel-metadata.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8")

        # Push
        cmd = ["kaggle", "kernels", "push", "-p", str(workdir)]
        result = subprocess.run(cmd, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=300)
        combined_out = result.stdout + result.stderr
        # Detectar errores especificos aunque returncode sea 0
        if "Maximum batch GPU session count" in combined_out:
            return {
                "ok": False, "peptide": peptide,
                "error": "Kaggle limite 2 sesiones GPU simultaneas alcanzado. "
                         "Espera ~2-4h hasta que un kernel libere su slot.",
                "razon": "gpu_quota",
            }
        if "Kernel push error" in combined_out:
            return {
                "ok": False, "peptide": peptide,
                "error": f"Push error: {combined_out[-200:]}",
            }
        if result.returncode != 0:
            return {
                "ok": False, "peptide": peptide,
                "error": f"kaggle push fallo: {result.stderr[-300:] or result.stdout[-300:]}",
            }
        url = f"https://www.kaggle.com/code/{user}/{slug}"
        return {
            "ok": True, "peptide": peptide, "allele": allele, "gen": gen,
            "slug": slug, "url": url,
            "stdout": result.stdout[-200:],
        }
    finally:
        try:
            shutil.rmtree(workdir)
        except Exception:
            pass


def main():
    print("=" * 64)
    print("CONN-CURE — Upload MD notebooks a Kaggle GPU")
    print("=" * 64)
    print()

    user, token = _get_creds()
    if not user or not token:
        print("[Kaggle] ERROR: credenciales KAGGLE_USERNAME / KAGGLE_API_TOKEN")
        print("         no encontradas en .env. Configura primero.")
        return

    print(f"[Kaggle] Usuario: {user}")

    if not _ensure_kaggle_sdk():
        print("[Kaggle] ERROR: no se pudo instalar SDK 'kaggle'.")
        return

    _setup_kaggle_json(user, token)
    print(f"[Kaggle] Credenciales OK en ~/.kaggle/kaggle.json")

    # Cargar manifest mas reciente
    manifests = sorted(KAGGLE_DIR.glob("md_manifest_*.json"),
                       key=lambda p: p.stat().st_mtime, reverse=True)
    if not manifests:
        print("[Kaggle] ERROR: sin manifest. Corre primero 'MD Kaggle generar notebooks'.")
        return
    manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
    notebooks = manifest.get("notebooks", [])
    if not notebooks:
        print("[Kaggle] ERROR: manifest sin notebooks.")
        return

    print(f"[Kaggle] {len(notebooks)} notebooks para subir:")
    for nb in notebooks:
        print(f"   - {nb['peptide']:<12} {nb['allele']:<14} -> {Path(nb['notebook']).name}")
    print()

    resultados = []
    for nb in notebooks:
        nb_path = Path(nb["notebook"])
        if not nb_path.exists():
            print(f"[Kaggle] {nb['peptide']}: archivo no encontrado, skip")
            continue
        print(f"[Kaggle] === Subiendo {nb['peptide']} ({nb['allele']}) ===")
        r = subir_notebook(nb_path, user, nb["peptide"], nb["allele"], nb["gen"])
        if r["ok"]:
            print(f"[Kaggle]   OK -> {r['url']}")
        else:
            print(f"[Kaggle]   FALLO: {r['error']}")
        resultados.append(r)
        print()

    # Reportar
    print("=" * 64)
    print("RESUMEN UPLOAD KAGGLE")
    print("=" * 64)
    exitos = [r for r in resultados if r.get("ok")]
    fallos = [r for r in resultados if not r.get("ok")]
    print(f"  Subidos OK: {len(exitos)}")
    print(f"  Fallos:     {len(fallos)}")
    print()
    if exitos:
        print("Tus kernels en Kaggle (privados, GPU habilitada):")
        for r in exitos:
            print(f"   {r['peptide']:<12} -> {r['url']}")
        print()
        print("Los runs arrancan automaticamente. Tiempo esperado: 2-4 h cada uno.")
        print("Cuando termine, descarga los outputs (rmsd_100ns.png, md.log) desde la web.")
    if fallos:
        print("Fallos:")
        for r in fallos:
            print(f"   {r['peptide']}: {r.get('error','?')[:120]}")

    # Guardar log
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = KAGGLE_DIR / f"upload_log_{ts}.json"
    log_path.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "usuario_kaggle": user,
        "resultados": resultados,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[Kaggle] Log: {log_path}")


if __name__ == "__main__":
    main()
