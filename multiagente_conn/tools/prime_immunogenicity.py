"""
prime_immunogenicity.py — PRIME 2.1 wrapper (neoantígeno-specific immunogenicity).

PRIME (Gfeller Lab, Lausanne) es el gold standard actual para predicción de
inmunogenicidad de neoantígenos. Entrenado con ELISpot reales de pacientes
oncológicos. Más específico que Calis 2013 para vacunas terapéuticas.

Pipeline: WSL -> PRIME -> MixMHCpred (dependencia) -> output parseado.

Referencia: Gfeller et al., Cell Systems 2023.
Costo: $0 (academic use libre).
"""
import json
import subprocess
import tempfile
import os
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"

PRIME_BIN = "/mnt/c/DATA_LEAD_EC/PA_GUI/multiagente_conn/apps/PRIME-2.1/PRIME"
MIXMHCPRED_BIN = "/mnt/c/DATA_LEAD_EC/PA_GUI/multiagente_conn/apps/MixMHCpred-3.0/MixMHCpred"


def predecir_inmunogenicidad_prime(peptidos: list[str], alleles: list[str]) -> dict:
    """
    Corre PRIME 2.1 sobre lista de peptidos contra un panel de alelos.

    alleles: lista en formato sin asterisco (ej. ['A0101','A2402','B0702','B3501'])

    Retorna: {ok, candidatos: [{peptide, best_allele, rank_pct, score, clase}, ...]}
    """
    if not peptidos:
        return {"ok": False, "error": "Sin peptidos"}

    # Escribir peptidos a archivo temporal
    with tempfile.NamedTemporaryFile(mode="w", suffix=".pep", delete=False,
                                     dir=os.environ.get("TEMP", "C:/Users/USUARIO/AppData/Local/Temp")) as f:
        for p in peptidos:
            f.write(p + "\n")
        in_path_win = f.name
    out_path_win = in_path_win + ".out"

    # Convertir a paths WSL
    in_wsl = in_path_win.replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")
    out_wsl = out_path_win.replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")

    cmd = [
        "wsl.exe", "-d", "Ubuntu", "--",
        PRIME_BIN, "-i", in_wsl, "-o", out_wsl,
        "-a", ",".join(alleles),
        "-mix", MIXMHCPRED_BIN,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=300, encoding="utf-8", errors="replace")
    except Exception as e:
        return {"ok": False, "error": f"WSL exec error: {e}"}

    # Leer output
    try:
        with open(out_path_win, encoding="utf-8") as f:
            raw = f.read()
    except Exception as e:
        return {"ok": False, "error": f"No se pudo leer output PRIME: {e}",
                "stderr": result.stderr[-300:] if result.stderr else ""}

    # Parsear tabla
    lines = [l for l in raw.split("\n") if l and not l.startswith("#")]
    if len(lines) < 2:
        return {"ok": False, "error": "Output PRIME vacio"}

    header = lines[0].split("\t")
    candidatos = []
    for line in lines[1:]:
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        row = dict(zip(header, parts))
        pep = row.get("Peptide", "").strip()
        try:
            best_rank = float(row.get("%Rank_bestAllele", "100"))
            best_score = float(row.get("Score_bestAllele", "0"))
            best_allele = row.get("BestAllele", "?")
        except ValueError:
            continue

        # Clasificacion PRIME (basada en %Rank)
        if best_rank <= 0.1:
            clase = "EXCEPCIONAL"
        elif best_rank <= 0.5:
            clase = "ALTA"
        elif best_rank <= 2.0:
            clase = "MODERADA"
        else:
            clase = "BAJA"

        candidatos.append({
            "peptide": pep,
            "best_allele": best_allele,
            "best_rank_pct": best_rank,
            "best_score": best_score,
            "clase_inmunogenicidad_prime": clase,
            "fuente": "PRIME_2.1_local_WSL",
        })

    # Cleanup
    try:
        os.unlink(in_path_win)
        os.unlink(out_path_win)
    except Exception:
        pass

    return {"ok": True, "candidatos": candidatos}


def cargar_candidatos_y_alelos() -> tuple[list[str], list[str]]:
    """Lee Tier 1 del ultimo NetMHCpan validator + alelos del panel LATAM."""
    files = sorted(SESIONES.glob("*_netmhcpan_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return [], []
    data = json.loads(files[0].read_text(encoding="utf-8"))
    peptidos = []
    alelos_set = set()
    for c in data.get("candidatos", []):
        gen = (c.get("gen_origen") or "").upper()
        if gen in ("CYP11B2", "CYP11B1", "STAR", "CYP11A1"):
            continue
        peptidos.append(c["peptide"])
        # Agregar todos los alelos donde hay binding STRONG/WEAK
        for allele, det in (c.get("netmhcpan_details") or {}).items():
            if det.get("binding_class") in ("STRONG", "WEAK"):
                alelos_set.add(allele.replace("HLA-", "").replace("*", "").replace(":", ""))
    return peptidos, sorted(alelos_set)


def main():
    print("=" * 60)
    print("CONN-CURE — PRIME 2.1 (Neoantígeno-specific immunogenicity)")
    print("=" * 60)
    print()

    peptidos, alelos = cargar_candidatos_y_alelos()
    if not peptidos:
        print("[PRIME] Sin candidatos. Corre NetMHCpan primero.")
        return
    if not alelos:
        # Fallback: panel LATAM completo
        alelos = ["A0101", "A2402", "A0201", "A0301", "A6801", "B0702", "B3501"]

    print(f"[PRIME] Candidatos: {peptidos}")
    print(f"[PRIME] Alelos:     {alelos}")
    print()
    print("[PRIME] Ejecutando via WSL...")

    r = predecir_inmunogenicidad_prime(peptidos, alelos)
    if not r.get("ok"):
        print(f"[PRIME] ERROR: {r.get('error')}")
        if r.get("stderr"):
            print(r["stderr"])
        return

    print()
    print("=" * 60)
    print("RESULTADOS PRIME 2.1")
    print("=" * 60)
    print(f"{'Peptido':<12} {'BestHLA':<10} {'%Rank':>8} {'Score':>8} {'Clase':<15}")
    for c in r["candidatos"]:
        print(f"{c['peptide']:<12} {c['best_allele']:<10} "
              f"{c['best_rank_pct']:>8.3f} {c['best_score']:>8.4f} "
              f"{c['clase_inmunogenicidad_prime']:<15}")

    print()
    print("Threshold PRIME (basado en %Rank):")
    print("  <= 0.1  EXCEPCIONAL  : top 0.1% de neoantigenos (publicacion-grade)")
    print("  <= 0.5  ALTA         : neoantigeno fuerte, similar a vacunas exitosas")
    print("  <= 2.0  MODERADA     : binding decente, immunogenicidad probable")
    print("  >  2.0  BAJA         : neoantigeno debil")

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_prime_immunogenicity.json"
    json_path.write_text(json.dumps({
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "alelos": alelos,
        "candidatos": r["candidatos"],
        "fuente": "PRIME_2.1_local_WSL",
        "referencia": "Gfeller et al., Cell Systems 2023",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[PRIME] JSON guardado: {json_path}")


if __name__ == "__main__":
    main()
