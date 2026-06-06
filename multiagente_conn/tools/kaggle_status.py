"""
kaggle_status.py — Consulta estado de los kernels MD en Kaggle.

Llama al API Kaggle para mostrar el status actual de cada kernel subido:
   - queued     -> esperando GPU
   - running    -> simulando
   - complete   -> terminado, descargar outputs
   - error      -> revisar logs

Tambien estima tiempo restante y descarga outputs cuando esten listos.

Costo: $0 (Kaggle API gratis).
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime

os.environ.setdefault("PYTHONUTF8", "1")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent.parent
KAGGLE_DIR = ROOT / "results" / "kaggle"
OUTPUTS_DIR = ROOT / "results" / "md_real"
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)


def _get_user() -> str:
    return (os.getenv("KAGGLE_USERNAME") or "").strip()


def _setup_creds():
    """Si ~/.kaggle/kaggle.json ya existe (descargado manualmente), NO tocar.
    Solo crear desde .env si no hay archivo previo (primera vez)."""
    home = Path.home()
    kdir = home / ".kaggle"
    kdir.mkdir(exist_ok=True)
    kaggle_json = kdir / "kaggle.json"

    # Si ya existe y tiene contenido valido, respetarlo (puede ser legacy descargado)
    if kaggle_json.exists() and kaggle_json.stat().st_size > 10:
        try:
            existing = json.loads(kaggle_json.read_text(encoding="utf-8"))
            if existing.get("username") and existing.get("key"):
                return True
        except Exception:
            pass

    # Si no existe, crearlo desde .env
    user = _get_user()
    token = (os.getenv("KAGGLE_KEY") or os.getenv("KAGGLE_API_TOKEN") or "").strip()
    if not user or not token:
        return False
    kaggle_json.write_text(json.dumps({"username": user, "key": token}),
                           encoding="utf-8")
    try:
        os.chmod(kaggle_json, 0o600)
    except Exception:
        pass
    return True


def _ultimo_upload_log() -> dict | None:
    files = sorted(KAGGLE_DIR.glob("upload_log_*.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return None
    return json.loads(files[0].read_text(encoding="utf-8"))


def kernel_status(slug_completo: str) -> dict:
    """Llama 'kaggle kernels status <user/slug>'. Retorna {status, raw}."""
    cmd = ["kaggle", "kernels", "status", slug_completo]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=30, encoding="utf-8", errors="replace")
        out = r.stdout + r.stderr
        # Detectar 404 (kernel no creado, no es error real)
        if "404" in out and "not found" in out.lower():
            return {"status": "no_creado", "raw": out.strip()}
        # Detectar 401/403 (token sin permisos)
        if "401" in out or "403" in out or "unauthorized" in out.lower() or "forbidden" in out.lower():
            return {"status": "sin_permisos", "raw": out.strip()}
        # Kaggle CLI output: '<slug> has status "running"'
        for tag in ["complete", "running", "queued", "queueing",
                    "cancelrequested", "cancelacknowledged", "error"]:
            if tag in out.lower():
                return {"status": tag, "raw": out.strip()}
        return {"status": "unknown", "raw": out.strip()}
    except Exception as e:
        return {"status": "error", "error": str(e)}


def kernel_pull_output(slug_completo: str, dest: Path) -> dict:
    """Descarga outputs del kernel a carpeta destino."""
    dest.mkdir(parents=True, exist_ok=True)
    cmd = ["kaggle", "kernels", "output", slug_completo, "-p", str(dest)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=300, encoding="utf-8", errors="replace")
        files_descargados = list(dest.iterdir())
        return {
            "ok": r.returncode == 0,
            "n_files": len(files_descargados),
            "files": [f.name for f in files_descargados[:10]],
            "stderr": r.stderr[-200:] if r.stderr else "",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _abrir_web_kaggle(user: str, kernels: list[dict]):
    """Fallback: abre las URLs de los kernels en el navegador."""
    import webbrowser
    # Abrir el dashboard general primero
    webbrowser.open(f"https://www.kaggle.com/{user}/code")
    for k in kernels:
        try:
            webbrowser.open(k.get("url", ""))
        except Exception:
            pass


def main():
    print("=" * 64)
    print("CONN-CURE — Estado de runs MD en Kaggle GPU")
    print("=" * 64)
    print()

    if not _setup_creds():
        print("[Kaggle] ERROR: credenciales no encontradas en .env")
        return
    user = _get_user()
    print(f"[Kaggle] Usuario: {user}")

    log = _ultimo_upload_log()
    if not log:
        print("[Kaggle] No hay logs de upload. Sube notebooks primero.")
        return

    exitos = [r for r in log.get("resultados", []) if r.get("ok")]
    if not exitos:
        print("[Kaggle] Sin kernels subidos exitosamente.")
        return

    print(f"[Kaggle] Consultando {len(exitos)} kernels...")
    print()

    estados = {"complete": 0, "running": 0, "queued": 0, "error": 0,
               "queueing": 0, "unknown": 0}
    descargados = []
    unauthorized_count = 0

    print(f"{'Peptido':<12} {'Estado':<15} URL")
    print("-" * 70)
    for r in exitos:
        slug_completo = f"{user}/{r['slug']}"
        st = kernel_status(slug_completo)
        status_tag = st["status"].lower()
        # Detectar 401/403 (token KGAT_ sin scope para queries)
        combined_lower = (st.get("raw", "") + st.get("error", "")).lower()
        if any(t in combined_lower for t in ("401", "403", "unauthorized", "forbidden")):
            unauthorized_count += 1
        estados[status_tag] = estados.get(status_tag, 0) + 1
        # Iconos
        if "complete" in status_tag:
            icon = "✅"
        elif "running" in status_tag:
            icon = "🔄"
        elif "queue" in status_tag:
            icon = "⏳"
        elif "no_creado" in status_tag:
            icon = "⏸️"
        elif "sin_permisos" in status_tag:
            icon = "🔒"
        elif "error" in status_tag:
            icon = "❌"
        else:
            icon = "❓"
        print(f"{r['peptide']:<12} {icon} {status_tag:<12} {r['url']}")

        # Si esta complete, intentar descargar outputs
        if status_tag == "complete":
            dest = OUTPUTS_DIR / r["peptide"]
            if not (dest / "rmsd_100ns.png").exists():
                print(f"               ↓ Descargando outputs a {dest}...")
                pull = kernel_pull_output(slug_completo, dest)
                if pull.get("ok"):
                    print(f"               ↓ {pull['n_files']} archivos: "
                          f"{', '.join(pull['files'][:5])}")
                    descargados.append({"peptide": r["peptide"], "dest": str(dest)})
                else:
                    print(f"               ↓ Pull fallo: {pull.get('error', pull.get('stderr',''))[:100]}")
            else:
                print(f"               ↓ Outputs ya en {dest}")

    print()
    print("=" * 64)
    print("RESUMEN")
    print("=" * 64)
    for k, v in estados.items():
        if v > 0:
            print(f"   {k:<12}: {v}")
    print()
    if estados.get("running", 0) + estados.get("queued", 0) + estados.get("queueing", 0) > 0:
        print("Aun hay runs en progreso. Vuelve a consultar en ~30 min.")
        print(f"O abre la web directamente: https://www.kaggle.com/{user}/code")
    if estados.get("no_creado", 0) > 0:
        print()
        print("⏸️  ALGUNOS KERNELS NO ESTAN CREADOS TODAVIA")
        print("    Razon comun: Kaggle gratis tiene limite de 2 sesiones GPU simultaneas.")
        print("    Cuando un kernel COMPLETO se libere, vuelve a apretar 'Subir notebooks'")
        print("    y los faltantes se subiran.")
    if descargados:
        print()
        print(f"Outputs descargados a results/md_real/:")
        for d in descargados:
            print(f"   - {d['peptide']:<12} -> {d['dest']}")
    if estados.get("complete", 0) == len(exitos):
        print()
        print("TODOS los runs terminaron. Listo para analizar RMSD.")

    # Si todos dieron 401/403, el token KGAT_ no sirve para queries.
    # Abrir directamente la web Kaggle como fallback.
    if unauthorized_count >= len(exitos):
        print()
        print("=" * 64)
        print("INFO: API de status de Kaggle no acepta tokens KGAT_ (bug conocido).")
        print("=" * 64)
        print()
        print("PASO 1: Verifica que esten LOGUEADO en Kaggle en tu navegador:")
        print(f"   https://www.kaggle.com (login como '{user}')")
        print()
        print("PASO 2: Una vez logueado, abre el dashboard de tus kernels:")
        print(f"   https://www.kaggle.com/code")
        print()
        print("Abriendo URLs en navegador...")
        _abrir_web_kaggle(user, exitos)
        print()
        print("En cada kernel veras:")
        print("   - Status badge: Running / Successful / Failed")
        print("   - Tiempo transcurrido")
        print("   - Tab 'Output' con archivos generados (rmsd_100ns.png cuando termine)")

    # Guardar snapshot
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    snapshot = KAGGLE_DIR / f"status_snapshot_{ts}.json"
    snapshot.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "estados_count": estados,
        "descargados": descargados,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[Kaggle] Snapshot: {snapshot}")


if __name__ == "__main__":
    main()
