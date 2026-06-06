"""
seguridad_biologica_asistente.py — Asistente guiado paso-a-paso para 4 webs.

NO automatiza 100% (las 4 webs bloquean POST directo / scraping). Pero:
   - Genera FASTA
   - COPIA las secuencias al portapapeles (Windows clip)
   - Abre UNA web a la vez con URL directa al formulario
   - Pausa hasta que digas ENTER para pasar a la siguiente
   - Te dice EXACTAMENTE donde hacer click y que pegar

Modo: python -m tools.seguridad_biologica_asistente
Modo silencioso (solo genera FASTA, sin pausas): --batch
"""
import json
import os
import subprocess
import sys
import webbrowser
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"
OUTPUT_DIR = ROOT / "results" / "seguridad_biologica"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


WEBS = [
    {
        "nombre": "1. VaxiJen v2.0 (antigenicidad)",
        "url": "https://www.ddg-pharmfac.net/vaxijen/VaxiJen/VaxiJen.html",
        "formato": "fasta",
        "tiempo_min": 2,
        "pasos": [
            "Las secuencias YA se copiaron al portapapeles (formato FASTA).",
            "Click en el cuadro grande 'Submission'.",
            "Pulsa Ctrl+V para pegar.",
            "En 'Target organism' elige: TUMOUR",
            "Threshold: 0.5 (dejarlo asi)",
            "Click 'Submit'",
            "Guarda screenshot del resultado en la carpeta seguridad_biologica",
            "Interpretacion: score > 0.5 = antigenico (bueno)",
        ],
    },
    {
        "nombre": "2. AllerCatPro 2.0 (alergenicidad)",
        "url": "https://allercatpro.bii.a-star.edu.sg/",
        "formato": "fasta",
        "tiempo_min": 3,
        "pasos": [
            "Las secuencias YA se copiaron al portapapeles (formato FASTA).",
            "Click en el cuadro de texto 'Sequence Input'.",
            "Pulsa Ctrl+V para pegar.",
            "Click 'Submit'",
            "Espera 1-2 min hasta ver tabla de resultados.",
            "Guarda screenshot",
            "Interpretacion:",
            "  'No evidence for allergenicity' = bueno",
            "  'Strong/Weak evidence' = revisar candidato",
        ],
    },
    {
        "nombre": "3. ToxinPred 3.0 (toxicidad)",
        "url": "https://webs.iiitd.edu.in/raghava/toxinpred3/protein.php",
        "formato": "simple",
        "tiempo_min": 2,
        "pasos": [
            "Las secuencias YA se copiaron al portapapeles (una por linea).",
            "Click en el cuadro de texto 'Submit Peptide(s)'.",
            "Pulsa Ctrl+V para pegar.",
            "Models: deja 'Hybrid' (mejor)",
            "Threshold: 0.5 (default)",
            "Click 'Submit'",
            "Guarda screenshot",
            "Interpretacion: Non-Toxin = bueno",
        ],
    },
    {
        "nombre": "4. AlphaFold Server (complejo TCR-pMHC)",
        "url": "https://alphafoldserver.com/",
        "formato": "alphafold_instrucciones",
        "tiempo_min": 8,
        "pasos": [
            "ESTE ES MAS COMPLEJO. Requiere login Google.",
            "Click 'Create new fold'.",
            "Agrega 3 cadenas (una por candidato hace por separado):",
            "",
            "  Cadena A: HLA-A*24:02 heavy chain",
            "    UniProt P30501 (seq se carga desde UniProt automatico).",
            "  Cadena B: Beta-2-microglobulin",
            "    UniProt P61769.",
            "  Cadena C: el peptido (NYILLNVLL primero, despues los otros).",
            "",
            "Click 'Continue'. Job tarda ~30 min.",
            "Descarga CIF, guarda en results/seguridad_biologica/",
            "Hacer un fold por cada candidato Tier 1.",
        ],
    },
]


def copiar_al_clipboard(texto: str) -> bool:
    """Copia texto al portapapeles via Windows clip.exe."""
    try:
        p = subprocess.Popen(["clip"], stdin=subprocess.PIPE, shell=False)
        p.communicate(input=texto.encode("utf-16le"))
        return p.returncode == 0
    except Exception as e:
        print(f"   WARN clipboard: {e}")
        return False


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
        out.append({
            "peptide": c["peptide"],
            "gen": c.get("gen_origen", "?"),
            "best_allele": c.get("netmhcpan_best_allele", ""),
        })
    return out


def generar_fasta_str(candidatos: list[dict]) -> str:
    lines = []
    for c in candidatos:
        lines.append(f">{c['peptide']}_{c['gen']}")
        lines.append(c["peptide"])
    return "\n".join(lines) + "\n"


def generar_simple_str(candidatos: list[dict]) -> str:
    return "\n".join(c["peptide"] for c in candidatos) + "\n"


def guardar_archivos(candidatos: list[dict]) -> tuple[Path, Path]:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fasta_path = OUTPUT_DIR / f"candidatos_{ts}.fasta"
    simple_path = OUTPUT_DIR / f"candidatos_simple_{ts}.txt"
    fasta_path.write_text(generar_fasta_str(candidatos), encoding="utf-8")
    simple_path.write_text(generar_simple_str(candidatos), encoding="utf-8")
    return fasta_path, simple_path


def pausa(msg: str = "Presiona ENTER cuando hayas terminado en esta web (o 's' para saltar)..."):
    try:
        r = input(f"\n>>> {msg}\n>>> ").strip().lower()
        return r != "s"
    except (EOFError, KeyboardInterrupt):
        return False


def asistente_paso_a_paso(candidatos: list[dict], batch: bool = False):
    fasta_str = generar_fasta_str(candidatos)
    simple_str = generar_simple_str(candidatos)
    fasta_path, simple_path = guardar_archivos(candidatos)

    # Abrir la carpeta para guardar screenshots
    try:
        os.startfile(str(OUTPUT_DIR))
    except Exception:
        pass

    print()
    print("=" * 72)
    print(f"Candidatos Tier 1 ({len(candidatos)} peptidos):")
    for c in candidatos:
        print(f"   {c['peptide']:<12}  gen: {c['gen']:<10}  HLA: {c['best_allele']}")
    print()
    print(f"Archivos guardados en: {OUTPUT_DIR}")
    print(f"   FASTA:  {fasta_path.name}")
    print(f"   SIMPLE: {simple_path.name}")
    print("=" * 72)

    if batch:
        print("[batch] Solo archivos generados. No abro webs.")
        return

    print()
    print("Cada web se abrira de una en una.")
    print("Las secuencias se COPIAN AL PORTAPAPELES automaticamente.")
    print("Solo tienes que hacer Ctrl+V donde te indique.")
    print()
    print("Si quieres saltar una web, escribe 's' cuando lo pregunte.")
    input("Presiona ENTER cuando estes listo para empezar...")

    for i, web in enumerate(WEBS, 1):
        print()
        print("=" * 72)
        print(f"  PASO {i} de {len(WEBS)} — {web['nombre']}")
        print(f"  Tiempo estimado: {web['tiempo_min']} min")
        print("=" * 72)

        # Copiar el formato apropiado al clipboard
        if web["formato"] == "fasta":
            if copiar_al_clipboard(fasta_str):
                print("   [OK] FASTA copiado al portapapeles.")
            else:
                print("   [!] No se pudo copiar. Pega manual desde:")
                print(f"       {fasta_path}")
        elif web["formato"] == "simple":
            if copiar_al_clipboard(simple_str):
                print("   [OK] Secuencias simples copiadas al portapapeles.")
            else:
                print("   [!] No se pudo copiar. Pega manual desde:")
                print(f"       {simple_path}")

        # Abrir la web
        try:
            webbrowser.open(web["url"])
            print(f"   [OK] Web abierta: {web['url']}")
        except Exception as e:
            print(f"   [!] No se pudo abrir. Abre manual: {web['url']}")
            print(f"       Error: {e}")

        # Pasos
        print()
        print("   PASOS A SEGUIR:")
        for j, paso in enumerate(web["pasos"], 1):
            if paso.strip() == "":
                print()
            else:
                print(f"      {j}. {paso}")

        # Pausa
        if not pausa("Cuando termines aqui, ENTER para siguiente web (o 's' para saltar)..."):
            print(f"   [skip] Saltando {web['nombre']}")

    print()
    print("=" * 72)
    print("FIN del asistente.")
    print("Recuerda guardar los screenshots en:")
    print(f"   {OUTPUT_DIR}")
    print("=" * 72)

    # Guardar manifest
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    manifest_path = OUTPUT_DIR / f"manifest_{ts}.json"
    manifest_path.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "candidatos": candidatos,
        "archivos": {"fasta": str(fasta_path), "simple": str(simple_path)},
        "webs_ofrecidas": [w["nombre"] for w in WEBS],
        "nota": ("Asistente guiado. No genera JSON de resultados — el usuario "
                 "debe guardar screenshots en results/seguridad_biologica/"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nManifest: {manifest_path}")


def main():
    batch = "--batch" in sys.argv
    print("=" * 72)
    print("CONN-CURE — Asistente Seguridad Biologica (4 webs guiadas)")
    print("=" * 72)

    cand = cargar_candidatos()
    if not cand:
        print("[!] Sin candidatos. Corre NetMHCpan primero.")
        return

    asistente_paso_a_paso(cand, batch=batch)


if __name__ == "__main__":
    main()
