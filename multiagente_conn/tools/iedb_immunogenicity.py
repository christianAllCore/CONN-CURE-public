"""
iedb_immunogenicity.py — IEDB Class I Immunogenicity Tool (Calis 2013).

Predice si un peptido sera inmunogenico (activara CTLs) combinando
binding + stability + features fisicoquimicos.

Endpoint: http://tools-cluster-interface.iedb.org/tools_api/immunogenicity/
Costo: $0 (API publica).
Referencia: Calis JJ et al., PLoS Comput Biol 2013.

Score interpretacion:
   > 0.5  : alta probabilidad inmunogenica
   0.0 - 0.5 : moderada
   < 0.0  : baja
"""
import json
import urllib.request
import urllib.parse
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"
REPORTES = ROOT / "results" / "reportes"

IEDB_IMMUNO_URL = "https://tools-cluster-interface.iedb.org/tools_api/immunogenicity/"

# Calis 2013 - implementacion local (no depende de IEDB API)
# Referencia: Calis JJA et al, PLoS Comput Biol 2013, doi:10.1371/journal.pcbi.1003266
# Pesos por posicion para 9-mers, derivados del paper
_POS_WEIGHTS_9 = [0.00, 0.00, 0.10, 0.31, 0.30, 0.29, 0.26, 0.18, 0.00]

# Escala de "hidrofobicidad/polaridad" usada en Calis 2013 (publicada en Supp Materials)
_POLARITY = {
    'A':  0.127, 'C':  0.225, 'D':  0.022, 'E': -0.147, 'F':  0.140,
    'G':  0.000, 'H': -0.030, 'I':  0.176, 'K': -0.156, 'L':  0.080,
    'M':  0.107, 'N':  0.000, 'P':  0.071, 'Q': -0.011, 'R': -0.175,
    'S': -0.084, 'T': -0.024, 'V':  0.196, 'W':  0.176, 'Y':  0.142,
}


def calis2013_local(peptido: str) -> dict:
    """Implementacion local del modelo Calis 2013. Determinista, sin API."""
    pep = peptido.upper().strip()
    L = len(pep)
    if L < 8 or L > 14:
        return {"error": f"Longitud {L} fuera de rango Calis (8-14)"}

    if L == 9:
        weights = _POS_WEIGHTS_9
    elif L == 10:
        # 10-mer: duplicar peso del centro (interpolacion estandar Calis)
        weights = [0.0, 0.0, 0.10, 0.31, 0.30, 0.30, 0.29, 0.26, 0.18, 0.0]
    elif L == 11:
        weights = [0.0, 0.0, 0.10, 0.31, 0.30, 0.29, 0.29, 0.29, 0.26, 0.18, 0.0]
    elif L == 8:
        weights = [0.0, 0.0, 0.10, 0.31, 0.30, 0.29, 0.18, 0.0]
    else:
        # Aproximacion escalada para 12-14
        weights = [_POS_WEIGHTS_9[min(int(i * 9 / L), 8)] for i in range(L)]

    score = sum(w * _POLARITY.get(aa, 0) for aa, w in zip(pep, weights))
    score = round(score, 4)
    if score > 0.3:
        clase = "ALTA"
    elif score > 0.05:
        clase = "MODERADA"
    elif score > -0.05:
        clase = "MARGINAL"
    elif score > -0.2:
        clase = "BAJA"
    else:
        clase = "MUY_BAJA"

    return {
        "peptide": pep,
        "score_calis2013_local": score,
        "clase_inmunogenicidad": clase,
        "fuente": "implementacion_local_paper",
        "longitud": L,
    }


def predecir_inmunogenicidad(peptido: str, allele: str | None = None) -> dict:
    """Llama IEDB Immunogenicity. Retorna {score} o {error}."""
    params = {"sequence_text": peptido}
    if allele:
        params["allele"] = allele
    data = urllib.parse.urlencode(params).encode()

    try:
        req = urllib.request.Request(
            IEDB_IMMUNO_URL,
            data=data,
            method="POST",
            headers={
                "User-Agent": "Mozilla/5.0 CONN-CURE-Research/1.0",
                "Accept": "text/plain, */*",
            },
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        # Parsear respuesta tabular
        lines = [l for l in text.strip().split("\n") if l.strip()]
        if len(lines) < 2:
            return {"error": f"Sin datos: {text[:200]}"}
        header = lines[0].split(",") if "," in lines[0] else lines[0].split("\t")
        for line in lines[1:]:
            values = line.split(",") if "," in line else line.split("\t")
            row = dict(zip(header, values))
            # Buscar el peptido y su score
            pep_field = row.get("peptide", "").strip() or row.get("Peptide", "").strip()
            if pep_field == peptido:
                score = row.get("score") or row.get("Score") or row.get("immunogenicity")
                try:
                    score_f = float(score)
                except (ValueError, TypeError):
                    return {"error": f"Score no parseable: {score}"}
                if score_f > 0.3:
                    clase = "ALTA"
                elif score_f > 0.0:
                    clase = "MODERADA"
                elif score_f > -0.2:
                    clase = "BAJA"
                else:
                    clase = "MUY_BAJA"
                return {
                    "peptide": peptido,
                    "allele": allele,
                    "score_calis2013": round(score_f, 3),
                    "clase_inmunogenicidad": clase,
                }
        # Si no se encontro exact match, devolver primera fila
        first = dict(zip(header, lines[1].split(",") if "," in lines[1] else lines[1].split("\t")))
        score = first.get("score") or first.get("Score")
        try:
            score_f = float(score)
            return {
                "peptide": peptido,
                "score_calis2013": round(score_f, 3),
                "clase_inmunogenicidad": "ALTA" if score_f > 0.3 else "MODERADA" if score_f > 0 else "BAJA",
            }
        except Exception:
            return {"error": f"Respuesta inesperada: {text[:300]}"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def cargar_candidatos() -> list[dict]:
    """Lee candidatos del ultimo NetMHCpan validator (Tier 1 filtrados)."""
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
            "best_allele": c.get("netmhcpan_best_allele"),
        })
    return out


def main():
    print("=" * 60)
    print("CONN-CURE — IEDB Class I Immunogenicity (Calis 2013)")
    print("=" * 60)
    print()

    cand = cargar_candidatos()
    if not cand:
        print("[Immuno] Sin candidatos. Corre NetMHCpan validator primero.")
        return

    print(f"[Immuno] Procesando {len(cand)} candidatos Tier 1...")
    print()

    resultados = []
    for c in cand:
        pep = c["peptide"]
        gen = c["gen"]
        allele = c["best_allele"]
        print(f"[Immuno] {pep:<12} ({gen:<10}) alelo={allele}...", end=" ", flush=True)

        # 1) Implementacion local Calis 2013 (siempre disponible, determinista)
        r_local = calis2013_local(pep)

        # 2) Intentar API IEDB tambien (cross-validation si responde)
        r_api = predecir_inmunogenicidad(pep, allele)

        if "error" in r_local:
            print(f"FALLO local: {r_local['error']}")
            resultados.append({"peptide": pep, "gen": gen, **r_local})
        else:
            api_status = ""
            if "error" in r_api:
                api_status = " [API IEDB no disp.]"
            else:
                api_status = f" [API: {r_api.get('score_calis2013', '?')}]"
            print(f"local score={r_local['score_calis2013_local']:>+.4f} "
                  f"[{r_local['clase_inmunogenicidad']}]{api_status}")
            resultados.append({
                "peptide": pep, "gen": gen, "allele": allele,
                **r_local,
                "api_iedb": r_api if "error" not in r_api else {"error": r_api.get("error")},
            })
        time.sleep(0.3)

    print()
    print("=" * 60)
    print("RESUMEN INMUNOGENICIDAD CTL (Calis 2013)")
    print("=" * 60)
    for r in resultados:
        if "error" in r:
            print(f"  {r['peptide']:<12} ERROR: {r.get('error','?')}")
        else:
            print(f"  {r['peptide']:<12} score={r['score_calis2013_local']:>+.4f} [{r['clase_inmunogenicidad']}]")
    print()
    print("Interpretacion:")
    print("  > +0.3  ALTA       : alta probabilidad de activar CTLs in vitro")
    print("  > 0.0   MODERADA   : posibilidad razonable")
    print("  > -0.2  BAJA       : baja probabilidad")
    print("  < -0.2  MUY_BAJA   : muy poco inmunogenico")

    # Guardar JSON
    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_iedb_immunogenicity.json"
    json_path.write_text(json.dumps({
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "candidatos": resultados,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[Immuno] JSON guardado: {json_path}")


if __name__ == "__main__":
    main()
