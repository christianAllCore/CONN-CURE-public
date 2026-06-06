"""
blast_human_proteome.py — BLAST candidatos contra proteoma humano (EBI).

ESTA ES LA HERRAMIENTA DE SEGURIDAD #1 antes de wet-lab.

Si NYILLNVLL/SIETETTIRY/CPEGIILRL hacen match con OTRA proteina humana
(no solo CYP11B1/CYP11B2 que ya filtramos), hay riesgo de AUTOINMUNIDAD
seria. Esa proteina humana normal seria atacada por los CTLs.

Backend: EBI BLAST REST API (https://www.ebi.ac.uk/Tools/services/rest/ncbiblast)
   - Database: uniprotkb_human (proteoma humano UniProtKB)
   - Algoritmo: blastp con matrix PAM30 (peptides cortos)
   - Output: JSON estructurado

Se migro desde NCBI BLAST porque NCBI rompio su API publica en 2026
(devuelve RID vacio, requiere JavaScript). EBI mantiene REST API estable.

Costo: $0. Tiempo: 30s - 3min por candidato.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"

EBI_BLAST_URL = "https://www.ebi.ac.uk/Tools/services/rest/ncbiblast"
EMAIL = os.environ.get("EBI_EMAIL", "ale.zam.flo@gmail.com")

GENES_TIER1_OK = {"KCNJ5", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1"}

# Mapa gen -> palabras clave en hit_desc para detectar self-match esperado
KEYWORDS_TARGET = {
    "KCNJ5": ["KCNJ5", "potassium inwardly", "potassium channel inwardly",
              "GIRK4", "KIR3.4"],
    "CACNA1D": ["CACNA1D", "calcium channel", "calcium voltage-gated",
                "L-type calcium", "Cav1.3"],
    "ATP1A1": ["ATP1A1", "sodium/potassium-transporting", "Na+/K+", "ATPase"],
    "ATP2B3": ["ATP2B3", "plasma membrane calcium", "PMCA"],
    "CTNNB1": ["CTNNB1", "catenin beta", "beta-catenin"],
}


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
        out.append({"peptide": c["peptide"], "gen": gen or "?"})
    return out


def ebi_submit(peptide: str) -> tuple[str | None, str | None]:
    """Envia job a EBI BLAST. Retorna (jobid, None) o (None, error)."""
    # Minimo de parametros: EBI ajusta wordsize/exp automaticamente segun
    # longitud de query. Especificarlos explicitamente con peptides cortos
    # vuelve la busqueda demasiado restrictiva (0 hits).
    params = {
        "email": EMAIL,
        "program": "blastp",
        "matrix": "PAM30",
        "database": "uniprotkb_human",
        "stype": "protein",
        "sequence": peptide,
        "alignments": "100",
        "scores": "100",
    }
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"{EBI_BLAST_URL}/run", data=data, method="POST",
                                 headers={"User-Agent": "CONN-CURE/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            jobid = resp.read().decode("utf-8").strip()
        if not jobid.startswith("ncbiblast-"):
            return None, f"jobid invalido: {jobid[:80]}"
        return jobid, None
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:200]
        return None, f"HTTP {e.code}: {body}"
    except Exception as e:
        return None, f"submit error: {e}"


def ebi_status(jobid: str) -> str:
    """Retorna 'RUNNING', 'FINISHED', 'FAILURE', 'ERROR', 'NOT_FOUND'."""
    req = urllib.request.Request(f"{EBI_BLAST_URL}/status/{jobid}",
                                 headers={"User-Agent": "CONN-CURE/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8").strip()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "NOT_FOUND"
        return "ERROR"
    except Exception:
        return "ERROR"


def ebi_result_json(jobid: str) -> dict | None:
    """Descarga resultados como JSON estructurado."""
    req = urllib.request.Request(f"{EBI_BLAST_URL}/result/{jobid}/json",
                                 headers={"User-Agent": "CONN-CURE/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception as e:
        print(f"        WARN: fallo al descargar JSON: {e}")
        return None


def hit_es_target(hit_desc: str, gen: str) -> bool:
    """True si el hit corresponde al gen driver objetivo (self-match esperado)."""
    desc_upper = (hit_desc or "").upper()
    kws = KEYWORDS_TARGET.get(gen.upper(), [gen.upper()])
    for kw in kws:
        if kw.upper() in desc_upper:
            return True
    return False


def parse_hits_json(data: dict, peptide: str, gen: str) -> list[dict]:
    """Extrae hits del JSON de EBI con clasificacion target/off-target."""
    hits = []
    for h in data.get("hits", []):
        hsps = h.get("hit_hsps") or []
        if not hsps:
            continue
        hsp = hsps[0]
        try:
            evalue = float(hsp.get("hsp_expect", 999))
        except (ValueError, TypeError):
            evalue = 999.0
        try:
            identity_pct = float(hsp.get("hsp_identity", 0))
        except (ValueError, TypeError):
            identity_pct = 0.0
        try:
            align_len = int(hsp.get("hsp_align_len", 0))
            n_ident_abs = int(round(identity_pct * align_len / 100.0))
        except (ValueError, TypeError):
            align_len = 0
            n_ident_abs = 0

        desc = h.get("hit_desc") or h.get("hit_def") or ""
        acc = h.get("hit_acc") or ""
        is_target = hit_es_target(desc, gen)
        hits.append({
            "acc": acc,
            "desc": desc[:120],
            "evalue": evalue,
            "identity_pct": identity_pct,
            "align_len": align_len,
            "n_identities": n_ident_abs,
            "is_target_gene": is_target,
        })
    return hits


def evaluar_seguridad(hits: list[dict], peptide: str) -> dict:
    """Clasifica seguridad basado en hits off-target."""
    n_total = len(hits)
    n_target = sum(1 for h in hits if h.get("is_target_gene"))
    n_off_target = n_total - n_target

    off_target_top = [
        {"acc": h["acc"], "desc": h["desc"],
         "evalue": h["evalue"], "identity_pct": h["identity_pct"]}
        for h in hits if not h.get("is_target_gene")
    ][:10]

    pep_len = len(peptide)
    matches_perfectos_off = sum(
        1 for h in hits
        if not h.get("is_target_gene")
        and h.get("identity_pct", 0) >= 80
        and h.get("n_identities", 0) >= pep_len - 1
    )

    if matches_perfectos_off > 0:
        veredicto = "RIESGO_ALTO_AUTOINMUNIDAD"
        recomendacion = ("ALERTA: el peptido tiene match >=80% con proteinas humanas "
                         "no relacionadas al gen driver objetivo. Riesgo serio de "
                         "respuesta CTL contra tejido normal. NO continuar a wet-lab "
                         "sin revisar manualmente cada off-target.")
    elif n_off_target > 5:
        veredicto = "RIESGO_MEDIO"
        recomendacion = ("Multiples hits parciales fuera del gen driver. Revisar "
                         "manualmente los matches con E-value mas bajo.")
    elif n_off_target > 0:
        veredicto = "BAJO_RIESGO"
        recomendacion = ("Algunos hits off-target pero con baja identidad o E-value "
                         "alto. Aceptable para wet-lab con monitoreo.")
    else:
        veredicto = "OPTIMO"
        recomendacion = ("Sin off-targets significativos. Peptido es esencialmente "
                         "unico al gen driver objetivo. Seguro para wet-lab.")

    return {
        "n_hits_total": n_total,
        "n_hits_target_gene": n_target,
        "n_hits_off_target": n_off_target,
        "matches_perfectos_off_target": matches_perfectos_off,
        "off_target_proteins_top10": off_target_top,
        "veredicto_seguridad": veredicto,
        "recomendacion": recomendacion,
    }


def main():
    print("=" * 72)
    print("CONN-CURE — BLAST proteoma humano (EBI uniprotkb_human)")
    print("Filtro de seguridad #1 antes de wet-lab")
    print("=" * 72)
    print()
    print("Que hace: busca si los peptidos hacen match con OTRA proteina humana")
    print("          ademas del gen driver objetivo. Si hay match >= 80%, hay")
    print("          riesgo serio de autoinmunidad y NO se debe continuar a")
    print("          wet-lab sin revisar manualmente.")
    print()
    print(f"Email EBI: {EMAIL}")
    print()

    cand = cargar_candidatos()
    if not cand:
        print("[BLAST] Sin candidatos. Corre NetMHCpan primero.")
        return

    print(f"[BLAST] {len(cand)} candidatos a evaluar")
    print(f"[BLAST] EBI BLAST REST API, sin token")
    print(f"[BLAST] Tiempo estimado: 30s - 3min por candidato")
    print()

    resultados = []
    for c in cand:
        pep = c["peptide"]
        gen = c["gen"]
        print(f"=== {pep} ({gen}) ===")

        print(f"  [1/3] Enviando job a EBI BLAST...", end=" ", flush=True)
        jobid, err = ebi_submit(pep)
        if not jobid:
            print(f"FALLO ({err})")
            resultados.append({"peptide": pep, "gen": gen, "error": str(err)})
            continue
        print(f"OK")
        print(f"        jobid={jobid}")

        print(f"  [2/3] Esperando resultados (polling cada 10s)...", flush=True)
        max_polls = 36  # 6 min max
        status = "RUNNING"
        for i in range(max_polls):
            time.sleep(10 if i > 0 else 3)
            status = ebi_status(jobid)
            print(f"        poll {i+1}/{max_polls}: status={status}")
            if status == "FINISHED":
                break
            if status in ("FAILURE", "ERROR", "NOT_FOUND"):
                break
        if status != "FINISHED":
            print(f"  Job no finalizo (status={status})")
            resultados.append({"peptide": pep, "gen": gen,
                               "error": f"status_final={status}"})
            continue

        print(f"  [3/3] Descargando y parseando resultados...", flush=True)
        data = ebi_result_json(jobid)
        if not data:
            print(f"  FALLO descarga JSON")
            resultados.append({"peptide": pep, "gen": gen,
                               "error": "json_download_fail"})
            continue

        hits = parse_hits_json(data, pep, gen)
        eval_safety = evaluar_seguridad(hits, pep)

        print(f"        Total hits: {eval_safety['n_hits_total']}")
        print(f"        Hits gen objetivo: {eval_safety['n_hits_target_gene']}")
        print(f"        Hits off-target: {eval_safety['n_hits_off_target']}")
        print(f"        Matches >=80% off-target: {eval_safety['matches_perfectos_off_target']}")
        print(f"        Veredicto: {eval_safety['veredicto_seguridad']}")
        if eval_safety["off_target_proteins_top10"]:
            print(f"        Top off-target:")
            for ot in eval_safety["off_target_proteins_top10"][:3]:
                print(f"          - {ot['acc']} ({ot['identity_pct']:.0f}% id, "
                      f"E={ot['evalue']:.1g}): {ot['desc'][:60]}")
        print()

        resultados.append({
            "peptide": pep, "gen": gen,
            "jobid_ebi": jobid,
            **eval_safety,
        })

    print("=" * 72)
    print("RESUMEN — Filtro de seguridad off-target")
    print("=" * 72)
    print(f"{'Peptido':<12} {'Veredicto':<32} {'Off-target perfectos':>20}")
    for r in resultados:
        if "error" in r:
            print(f"{r['peptide']:<12} ERROR: {r['error'][:50]}")
            continue
        print(f"{r['peptide']:<12} {r['veredicto_seguridad']:<32} "
              f"{r['matches_perfectos_off_target']:>20}")

    print()
    print("Interpretacion:")
    print("   OPTIMO              : Seguro para wet-lab")
    print("   BAJO_RIESGO         : Aceptable con monitoreo")
    print("   RIESGO_MEDIO        : Revisar manualmente off-targets")
    print("   RIESGO_ALTO         : NO continuar a wet-lab sin revision")

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_blast_human_proteome.json"
    json_path.write_text(json.dumps({
        "ok": True, "timestamp": datetime.now().isoformat(),
        "fuente": "EBI BLAST API (uniprotkb_human, blastp PAM30)",
        "email": EMAIL,
        "candidatos": resultados,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[BLAST] JSON: {json_path}")


if __name__ == "__main__":
    main()
