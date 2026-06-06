"""
nettcr_wrapper.py — NetTCR-2.2 wrapper (DTU, Jensen 2023) corriendo LOCAL via WSL.

Predice si TCRs publicos validados experimentalmente reconocen nuestros peptidos.
Si alguno de los TCRs publicos da score > 0.5, es EVIDENCIA de que existen
receptores en la poblacion humana capaces de reconocer ese epitopo.

Modelo: nettcr_2_2_pan (TFLite, CPU, ~5 seg por peptido).
Costo: $0 (academic). Tiempo: ~30-60 seg total.

Referencia: Jensen et al., 2023.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"

NETTCR_REPO = "/mnt/c/DATA_LEAD_EC/PA_GUI/multiagente_conn/apps/NetTCR-2.2"
NETTCR_SCRIPT = f"{NETTCR_REPO}/src/make_webserver_prediction.py"

# Panel de TCRs publicos representativos (validados experimentalmente en literatura)
PANEL_TCR_PUBLICOS = [
    ("DMF5_MART1_A0201",       "DSAIYN", "IQSSQRE", "CAVNFGGGKLIF",   "MNHEY", "SVGAGI", "CASSLSFGTEAFF"),
    ("1G4_NYESO1_A0201",       "DSAIYN", "IQSSQRE", "CAVRPGGAGPFFVVF","SGHDT", "FQNNGV", "CASSYVGNTGELFF"),
    ("TIL_NYESO1_A2402",       "VSGNPY", "YITGDNLV","CAVMDSSYKLIF",   "SNHLY", "FYNNEI", "CASSPLAGGYEQYF"),
    ("8F4_CMV_pp65_A0201",     "TSINN",  "IRSNERE", "CIVRVDSGGYNKLIF","MNHEY", "SVGAGI", "CASSPVTGGIYGYTF"),
    ("KRAS_G12D_A1101",        "VSGNPY", "YITGDNLV","CAVRDRRGSNYKLIF","SGHTA", "FQGTGA", "CASSYSGTGNTIYF"),
]


def cargar_candidatos() -> list[dict]:
    files = sorted(SESIONES.glob("*_netmhcpan_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return []
    data = json.loads(files[0].read_text(encoding="utf-8"))
    out = []
    for c in data.get("candidatos", []):
        gen = (c.get("gen_origen") or "").upper()
        if gen in ("CYP11B2", "CYP11B1", "STAR", "CYP11A1"):
            continue
        out.append({"peptide": c["peptide"], "gen": c.get("gen_origen", "?")})
    return out


def predecir_tcr_panel(peptidos: list[dict]) -> list[dict]:
    """Para cada par peptido x TCR, llamar NetTCR via WSL."""
    # Generar CSV (sin header, 7 cols)
    with tempfile.NamedTemporaryFile(mode="wb", suffix=".csv", delete=False,
                                     dir=os.environ.get("TEMP", "C:/Users/USUARIO/AppData/Local/Temp")) as f:
        rows = []
        for c in peptidos:
            for tcr in PANEL_TCR_PUBLICOS:
                row = f"{c['peptide']},{tcr[1]},{tcr[2]},{tcr[3]},{tcr[4]},{tcr[5]},{tcr[6]}"
                rows.append(row)
        f.write(("\n".join(rows) + "\n").encode("utf-8"))
        csv_win = f.name
    csv_wsl = csv_win.replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")

    # Crear output dir
    out_dir_win = Path(tempfile.mkdtemp(prefix="nettcr_out_"))
    out_dir_wsl = str(out_dir_win).replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")

    # Script bash para correr (LF endings)
    script_path = Path(tempfile.gettempdir()) / "_nettcr_run.sh"
    script_content = (
        f"#!/bin/bash\n"
        f"cd {NETTCR_REPO}/src\n"
        f"python3 make_webserver_prediction.py -d {NETTCR_REPO} -i {csv_wsl} -o {out_dir_wsl} 2>&1\n"
    )
    with open(script_path, "wb") as sf:
        sf.write(script_content.encode("utf-8"))
    script_wsl = str(script_path).replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")

    try:
        result = subprocess.run(
            ["wsl.exe", "-d", "Ubuntu", "--", "bash", script_wsl],
            capture_output=True, text=True, timeout=600,
            encoding="utf-8", errors="replace",
        )
    except Exception as e:
        return [{"error": f"WSL exec: {e}"}]
    finally:
        for p in (csv_win, str(script_path)):
            try: os.unlink(p)
            except Exception: pass

    # Leer output CSV
    out_csv = out_dir_win / "nettcr_predictions.csv"
    if not out_csv.exists():
        return [{"error": "Sin output CSV", "stdout": result.stdout[-300:]}]

    # Parsear con pandas
    try:
        import pandas as pd
        df = pd.read_csv(out_csv)
    except Exception as e:
        return [{"error": f"Parse CSV: {e}"}]

    # Cleanup
    try:
        import shutil
        shutil.rmtree(out_dir_win)
    except Exception:
        pass

    # Map TCR signatures back to names
    tcr_lookup = {(t[3], t[6]): t[0] for t in PANEL_TCR_PUBLICOS}

    resultados = []
    for _, row in df.iterrows():
        key = (row["A3"], row["B3"])
        tcr_name = tcr_lookup.get(key, "TCR?")
        score = float(row["prediction"])
        if score >= 0.5:
            clase = "ALTO"
        elif score >= 0.3:
            clase = "MARGINAL"
        else:
            clase = "BAJO"
        resultados.append({
            "peptide": row["peptide"],
            "tcr": tcr_name,
            "score": round(score, 4),
            "clase": clase,
        })
    return resultados


def main():
    print("=" * 72)
    print("CONN-CURE — NetTCR-2.2 local (DTU, Jensen 2023)")
    print("=" * 72)
    print()
    print("Prediccion de reconocimiento TCR por panel de TCRs publicos validados.")
    print()

    cand = cargar_candidatos()
    if not cand:
        print("[NetTCR] Sin candidatos. Corre NetMHCpan primero.")
        return

    print(f"[NetTCR] {len(cand)} candidatos x {len(PANEL_TCR_PUBLICOS)} TCRs = "
          f"{len(cand) * len(PANEL_TCR_PUBLICOS)} predicciones")
    print()
    print("TCRs en panel:")
    for t in PANEL_TCR_PUBLICOS:
        print(f"   - {t[0]}")
    print()
    print("[NetTCR] Ejecutando via WSL + TF Lite (CPU, ~30 seg)...")
    print()

    resultados = predecir_tcr_panel(cand)
    if resultados and "error" in resultados[0]:
        print(f"[NetTCR] ERROR: {resultados[0]['error']}")
        if resultados[0].get("stdout"):
            print(resultados[0]["stdout"])
        return

    print("=" * 72)
    print("RESULTADOS NetTCR-2.2")
    print("=" * 72)
    print(f"{'Peptido':<12} {'TCR':<30} {'Score':>8} {'Clase':<10}")
    for r in resultados:
        print(f"{r['peptide']:<12} {r['tcr']:<30} {r['score']:>8.4f} {r['clase']:<10}")

    print()
    print("Threshold operativo:")
    print("   > 0.5  ALTO       : binding TCR-peptido probable (evidencia clara)")
    print("   > 0.3  MARGINAL   : binding posible (requiere validacion)")
    print("   < 0.3  BAJO       : binding improbable")
    print()
    print("Resumen por peptido:")
    peptides = sorted({r["peptide"] for r in resultados})
    for pep in peptides:
        scores = [r for r in resultados if r["peptide"] == pep]
        max_score = max(s["score"] for s in scores)
        best_tcr = max(scores, key=lambda s: s["score"])["tcr"]
        n_alto = sum(1 for s in scores if s["clase"] == "ALTO")
        n_marg = sum(1 for s in scores if s["clase"] == "MARGINAL")
        print(f"   {pep:<12} max_score={max_score:.3f} (vs {best_tcr}) | "
              f"{n_alto} ALTO + {n_marg} MARGINAL de {len(scores)}")

    print()
    print("Interpretacion:")
    print("   Si ALGUN TCR publico da score > 0.5 con un peptido, hay evidencia")
    print("   de que existen TCRs en la poblacion humana capaces de reconocerlo")
    print("   (alta probabilidad de inmunidad real al inducir con vacuna).")
    print()
    print("LIMITACION: el panel de 5 TCRs es representativo, no exhaustivo.")
    print("Un score BAJO con estos 5 no implica ausencia de TCRs reactivos en")
    print("la poblacion - solo que esos especificos no lo reconocerian.")

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_nettcr_wrapper.json"
    json_path.write_text(json.dumps({
        "ok": True, "timestamp": datetime.now().isoformat(),
        "panel_tcr": [{"name": t[0]} for t in PANEL_TCR_PUBLICOS],
        "predicciones": resultados,
        "fuente": "NetTCR_2.2_local_WSL",
        "referencia": "Jensen et al., 2023",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[NetTCR] JSON: {json_path}")


if __name__ == "__main__":
    main()
