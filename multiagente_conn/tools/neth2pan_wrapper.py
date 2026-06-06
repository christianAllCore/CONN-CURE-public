"""
neth2pan_wrapper.py — NetH2pan 1.0 wrapper (binding a MHC raton H-2).

Predice si los peptidos candidatos bindan al MHC murino (H-2). Esto determina
si los modelos experimentales en raton (especialmente raton humanizado HLA-Ax
transgenico) seran interpretables o estaran contaminados por cross-binding al
H-2 nativo.

Alelos analizados (cepas mas usadas en research):
   C57BL/6 (cepa estandar)       : H-2-Kb, H-2-Db
   BALB/c  (cepa segunda mas usada): H-2-Kd, H-2-Dd

Umbrales NetH2pan:
   %Rank <= 0.5  : Strong Binder (SB) ⚠️ contaminacion grave
   %Rank <= 2.0  : Weak Binder (WB) - contaminacion moderada
   %Rank >  2.0  : No binder - experimento limpio

Referencia: DeVette et al., MHC clase I H-2 prediction, NetH2pan 1.0 DTU.
Costo: $0 (binario local en WSL).
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"

NETH2PAN = "/mnt/c/DATA_LEAD_EC/PA_GUI/multiagente_conn/apps/netH2pan-1.0a.Linux/netH2pan-1.0/netH2pan"

# Panel raton estandar
PANEL_H2 = [
    {"allele": "H-2-Kb", "cepa": "C57BL/6"},
    {"allele": "H-2-Db", "cepa": "C57BL/6"},
    {"allele": "H-2-Kd", "cepa": "BALB/c"},
    {"allele": "H-2-Dd", "cepa": "BALB/c"},
]


def predecir_h2_binding(peptide: str, allele: str) -> dict:
    """Llama NetH2pan via WSL. Retorna {rank, score, bind_level} o {error}."""
    # Escribir peptido a archivo temp
    with tempfile.NamedTemporaryFile(mode="w", suffix=".pep", delete=False,
                                     dir=os.environ.get("TEMP", "C:/Users/USUARIO/AppData/Local/Temp")) as f:
        f.write(peptide + "\n")
        in_win = f.name
    in_wsl = in_win.replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")

    # Usar script bash temporal con nombre UNICO por llamada (evita race conditions)
    # Modo binario con \n LF (no CRLF de Windows, bash falla con CRLF)
    with tempfile.NamedTemporaryFile(mode="wb", suffix=".sh", delete=False,
                                     dir=os.environ.get("TEMP", "C:/Users/USUARIO/AppData/Local/Temp")) as sf:
        script_content = f"#!/bin/bash\n{NETH2PAN} -p {in_wsl} -a {allele} -l {len(peptide)} 2>&1\n"
        sf.write(script_content.encode("utf-8"))
        script_path = Path(sf.name)
    script_wsl = str(script_path).replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")

    try:
        result = subprocess.run(
            ["wsl.exe", "-d", "Ubuntu", "--", "bash", script_wsl],
            capture_output=True, text=True, timeout=120,
            encoding="utf-8", errors="replace",
        )
        out = result.stdout + result.stderr
    except Exception as e:
        return {"error": f"WSL exec: {e}"}
    finally:
        try:
            os.unlink(in_win)
            os.unlink(script_path)
        except Exception:
            pass

    # Parsear lineas PEPLIST (solo la linea de datos, no la de resumen "Protein PEPLIST.")
    for line in out.split("\n"):
        if "PEPLIST" not in line or peptide not in line:
            continue
        if line.strip().startswith("Protein PEPLIST"):
            continue  # skip resumen
        parts = line.split()
        # Encontrar indice de "PEPLIST" y leer 2 valores numericos siguientes
        try:
            idx = parts.index("PEPLIST")
            score = float(parts[idx + 1])
            rank = float(parts[idx + 2])
        except (ValueError, IndexError):
            continue
        bind = "SB" if "<= SB" in line else ("WB" if "<= WB" in line else "NO")
        if rank <= 0.5:
            clase = "STRONG_BINDER"
        elif rank <= 2.0:
            clase = "WEAK_BINDER"
        else:
            clase = "NO_BINDER"
        return {
            "peptide": peptide, "allele": allele,
            "score": score, "rank_pct": rank,
            "bind_level": bind, "clase": clase,
        }
    return {"error": f"No PEPLIST data line found: {out[-200:]}"}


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


def main():
    print("=" * 64)
    print("CONN-CURE — NetH2pan 1.0 (binding a MHC raton H-2)")
    print("=" * 64)
    print()

    cand = cargar_candidatos()
    if not cand:
        print("[NetH2pan] Sin candidatos. Corre NetMHCpan primero.")
        return

    print(f"[NetH2pan] {len(cand)} candidatos x {len(PANEL_H2)} alelos = "
          f"{len(cand) * len(PANEL_H2)} predicciones")
    print()

    resultados = []
    for c in cand:
        pep = c["peptide"]
        gen = c["gen"]
        print(f"=== {pep} ({gen}) ===")
        peptide_results = {}
        max_rank_bind = None
        for h2 in PANEL_H2:
            allele = h2["allele"]; cepa = h2["cepa"]
            r = predecir_h2_binding(pep, allele)
            if "error" in r:
                print(f"  {allele:<10} ({cepa:<8}) ERROR: {r['error'][:80]}")
                peptide_results[allele] = {"error": r["error"]}
                continue
            print(f"  {allele:<10} ({cepa:<8}) %Rank={r['rank_pct']:>6.2f} "
                  f"score={r['score']:>6.3f} -> {r['clase']}")
            peptide_results[allele] = {**r, "cepa": cepa}
            if max_rank_bind is None or r['rank_pct'] < max_rank_bind:
                max_rank_bind = r['rank_pct']
        # Veredicto experimental
        n_sb = sum(1 for r in peptide_results.values() if r.get("clase") == "STRONG_BINDER")
        n_wb = sum(1 for r in peptide_results.values() if r.get("clase") == "WEAK_BINDER")
        n_no = sum(1 for r in peptide_results.values() if r.get("clase") == "NO_BINDER")
        if n_sb + n_wb + n_no == 0:
            veredicto = "DATOS_INSUFICIENTES - todas las predicciones fallaron"
        elif n_sb > 0:
            veredicto = "CONTAMINADO_GRAVE - cross-binding fuerte con H-2; usar SOLO cepa sin SB"
        elif n_wb > 0:
            veredicto = "CONTAMINADO_MODERADO - WB en algunas cepas, interpretacion con cautela"
        else:
            veredicto = "EXPERIMENTO_LIMPIO - sin cross-binding H-2 en ninguna cepa"
        print(f"  -> Veredicto experimental: {veredicto}")
        print()
        resultados.append({
            "peptide": pep, "gen": gen,
            "h2_panel_results": peptide_results,
            "n_strong_binders": n_sb, "n_weak_binders": n_wb, "n_no_binders": n_no,
            "veredicto_experimental": veredicto,
        })

    print("=" * 64)
    print("RESUMEN — Viabilidad experimento RATON")
    print("=" * 64)
    print(f"{'Peptido':<12} {'Veredicto'}")
    for r in resultados:
        print(f"{r['peptide']:<12} {r['veredicto_experimental']}")
    print()
    print("Recomendaciones operativas:")
    for r in resultados:
        if r['n_strong_binders'] > 0:
            cepas_evitar = sorted({
                d.get("cepa") for d in r["h2_panel_results"].values()
                if d.get("clase") == "STRONG_BINDER"
            })
            cepas_ok = sorted({
                d.get("cepa") for d in r["h2_panel_results"].values()
                if d.get("clase") == "NO_BINDER"
            } - set(cepas_evitar))
            print(f"  {r['peptide']:<12}: usar SOLO {cepas_ok}; EVITAR {cepas_evitar}")
        elif r['n_weak_binders'] > 0:
            print(f"  {r['peptide']:<12}: cualquier cepa con cautela (incluir control sin transgenico)")
        else:
            print(f"  {r['peptide']:<12}: cualquier cepa OK")

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_neth2pan_wrapper.json"
    json_path.write_text(json.dumps({
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "panel_h2": PANEL_H2,
        "candidatos": resultados,
        "fuente": "NetH2pan_1.0_local_WSL",
        "referencia": "DeVette et al., NetH2pan, DTU 2017",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[NetH2pan] JSON: {json_path}")


if __name__ == "__main__":
    main()
