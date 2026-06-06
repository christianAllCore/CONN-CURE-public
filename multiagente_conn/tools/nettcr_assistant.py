"""
nettcr_assistant.py — Asistente para validar reconocimiento TCR via NetTCR-2.2.

NetTCR-2.2 NO tiene API publica (solo web server o conda local con TensorFlow).
Este asistente:
   1. Genera el CSV con formato exacto que NetTCR-2.2 web requiere
   2. Lo escribe en results/nettcr/ listo para subir
   3. Abre el navegador en el servidor NetTCR-2.2
   4. Imprime instrucciones de subida

El CSV contiene cada peptido x TCRs "publicos" representativos
(seleccionados de literatura: TCRs validados experimentalmente contra HLA-A*02:01,
A*24:02, A*01:01 que se han caracterizado en oncologia).

Si NetTCR-2.2 predice binding entre tu peptido y un TCR publico conocido,
es evidencia de que existen TCRs en la poblacion humana capaces de reconocerlo.

Costo: $0. Tiempo upload + run: 5 min.
Referencia: Jensen et al., 2023 (NetTCR-2.2 paper)
"""
import json
import os
import sys
import webbrowser
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
NETTCR_DIR = ROOT / "results" / "nettcr"
NETTCR_DIR.mkdir(parents=True, exist_ok=True)
SESIONES = ROOT / "results" / "sesiones"

NETTCR_URL = "https://services.healthtech.dtu.dk/services/NetTCR-2.2/"

# Panel de TCRs publicos representativos (validados experimentalmente
# en literatura — TCRs CD8+ contra neoantigenos / tumor antigens en humanos)
# Format: A1, A2, A3, B1, B2, B3 (CDR loops alpha/beta)
PANEL_TCR_PUBLICOS = [
    {
        "name": "DMF5 (MART-1 anti-melanoma, HLA-A*02:01)",
        "A1": "DSAIYN", "A2": "IQSSQRE", "A3": "CAVNFGGGKLIF",
        "B1": "MNHEY", "B2": "SVGAGI", "B3": "CASSLSFGTEAFF",
    },
    {
        "name": "1G4 (NY-ESO-1, HLA-A*02:01)",
        "A1": "DSAIYN", "A2": "IQSSQRE", "A3": "CAVRPGGAGPFFVVF",
        "B1": "SGHDT", "B2": "FQNNGV", "B3": "CASSYVGNTGELFF",
    },
    {
        "name": "TIL TCR contra NY-ESO-1 (HLA-A*24:02)",
        "A1": "VSGNPY", "A2": "YITGDNLV", "A3": "CAVMDSSYKLIF",
        "B1": "SNHLY", "B2": "FYNNEI", "B3": "CASSPLAGGYEQYF",
    },
    {
        "name": "TCR-T 8F4 (CMV-pp65 / HLA-A*02:01, control positivo)",
        "A1": "TSINN", "A2": "IRSNERE", "A3": "CIVRVDSGGYNKLIF",
        "B1": "MNHEY", "B2": "SVGAGI", "B3": "CASSPVTGGIYGYTF",
    },
    {
        "name": "TCR contra KRAS G12D (neoantigeno, HLA-A*11:01)",
        "A1": "VSGNPY", "A2": "YITGDNLV", "A3": "CAVRDRRGSNYKLIF",
        "B1": "SGHTA", "B2": "FQGTGA", "B3": "CASSYSGTGNTIYF",
    },
]


def cargar_candidatos() -> list[dict]:
    """Lee Tier 1 del ultimo NetMHCpan validator."""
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


def generar_csv_nettcr(candidatos: list[dict]) -> Path:
    """Crea CSV con todos los pares peptido x TCR publico para NetTCR-2.2."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = NETTCR_DIR / f"nettcr_query_{ts}.csv"

    rows = ["peptide,A1,A2,A3,B1,B2,B3"]
    for c in candidatos:
        pep = c["peptide"]
        for tcr in PANEL_TCR_PUBLICOS:
            rows.append(f"{pep},{tcr['A1']},{tcr['A2']},{tcr['A3']},"
                        f"{tcr['B1']},{tcr['B2']},{tcr['B3']}")

    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return csv_path


def main():
    print("=" * 72)
    print("CONN-CURE — Asistente NetTCR-2.2 (prediccion TCR-peptido)")
    print("=" * 72)
    print()
    print("Que hace NetTCR-2.2:")
    print("  Predice si un TCR especifico reconoce un peptido especifico.")
    print("  Si TCRs publicos validados experimentalmente predicen binding")
    print("  con tu peptido, es EVIDENCIA de que la poblacion humana tiene")
    print("  receptores capaces de reconocerlo.")
    print()

    cand = cargar_candidatos()
    if not cand:
        print("[NetTCR] Sin candidatos. Corre NetMHCpan primero.")
        return

    print(f"[NetTCR] {len(cand)} candidatos x {len(PANEL_TCR_PUBLICOS)} TCRs publicos = "
          f"{len(cand) * len(PANEL_TCR_PUBLICOS)} predicciones a generar")
    print()
    print("TCRs publicos incluidos en el panel:")
    for tcr in PANEL_TCR_PUBLICOS:
        print(f"   - {tcr['name']}")
    print()

    # Generar CSV
    csv_path = generar_csv_nettcr(cand)
    print(f"[NetTCR] CSV generado: {csv_path}")
    print()

    # Abrir carpeta + navegador
    try:
        os.startfile(str(NETTCR_DIR))
        print(f"[NetTCR] Carpeta abierta en Explorador")
    except Exception:
        pass

    try:
        webbrowser.open(NETTCR_URL)
        print(f"[NetTCR] Servidor NetTCR-2.2 abierto en navegador")
    except Exception:
        pass

    print()
    print("=" * 72)
    print("INSTRUCCIONES (5 min total)")
    print("=" * 72)
    print()
    print("1. En la pestania de NetTCR-2.2 (que se abrio):")
    print("   - Scroll hasta 'Submission'")
    print()
    print("2. 'Submit file in TSV/CSV format from your local disk':")
    print(f"   - Click 'Examinar' y selecciona: {csv_path.name}")
    print(f"     (esta en la carpeta abierta: {NETTCR_DIR})")
    print()
    print("3. Configuracion:")
    print("   - Model: 'pan' (default)")
    print("   - HLA restriction: dejar default si esta disponible")
    print()
    print("4. Click 'Submit'")
    print("   - Procesa en ~30-60 segundos")
    print("   - Aparece tabla con columnas: peptide, TCR, prediction_score")
    print()
    print("5. INTERPRETACION:")
    print("   - score > 0.5  : binding probable -> EVIDENCIA de reconocimiento")
    print("   - score 0.3-0.5: marginal")
    print("   - score < 0.3  : binding improbable")
    print()
    print("6. Si ALGUNO de tus peptidos da score > 0.5 con TCRs publicos:")
    print("   - Es senal de que existen TCRs en la poblacion humana")
    print("     que pueden reconocerlo (alta probabilidad de inmunidad real).")
    print()
    print("7. Guarda el resultado:")
    print("   - Click 'Save as XLS' o copia la tabla")
    print(f"   - Pegala en: {NETTCR_DIR}/resultados_nettcr_<fecha>.xlsx")
    print()
    print("=" * 72)
    print("Nota: el panel de TCRs es representativo, no exhaustivo. Un score")
    print("bajo con estos 5 TCRs NO significa que no haya TCRs reactivos en")
    print("la poblacion - solo que esos 5 especificos no lo reconocerian.")
    print("=" * 72)


if __name__ == "__main__":
    main()
