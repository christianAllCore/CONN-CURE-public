"""
netmhcpan_validator.py — Validacion MHC-I con NetMHCpan 4.1 via API publica del IEDB.

Esta es la herramienta recomendada oficialmente por IEDB para binding/presentacion MHC-I.
Sirve como cross-validacion del resultado de MHCflurry-2.

Costo: $0 (API publica gratuita del IEDB).
Tiempo: ~5-15s por peptido x alelo.

Pipeline:
  1. Lee candidatos del ultimo MHCflurry validator
  2. Para cada peptido, llama a IEDB con method=netmhcpan_ba (binding affinity)
  3. Genera reporte side-by-side: MHCflurry vs NetMHCpan
  4. Identifica candidatos donde ambos predictores coinciden (mayor confianza)

Documentacion API IEDB:
  https://nextgen-tools.iedb.org/docs/api
"""
import json
import urllib.request
import urllib.parse
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

IEDB_URL = "https://tools-cluster-interface.iedb.org/tools_api/mhci/"

HLA_PANEL = [
    "HLA-A*02:01",
    "HLA-A*24:02",
    "HLA-A*01:01",
    "HLA-A*03:01",
    "HLA-A*68:01",
    "HLA-B*07:02",
    "HLA-B*35:01",
]

# Thresholds NetMHCpan EL (percentile rank)
PRANK_STRONG = 0.5    # <= 0.5% = strong binder
PRANK_WEAK = 2.0      # <= 2.0% = weak binder


def _last_validator_json() -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_mhcflurry_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def cargar_candidatos() -> tuple[list[dict], Path | None]:
    f = _last_validator_json()
    if not f:
        return [], None
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        return data.get("candidatos_validados", []), f
    except Exception:
        return [], f


def llamar_iedb(peptide: str, allele: str, max_retries: int = 2) -> dict:
    """
    Llama API IEDB con NetMHCpan_ba. Devuelve dict con resultados o error.
    Reintenta hasta max_retries veces si falla.
    """
    data = urllib.parse.urlencode({
        "method": "netmhcpan_ba",
        "sequence_text": peptide,
        "allele": allele,
        "length": str(len(peptide)),
    }).encode()

    for intento in range(max_retries + 1):
        try:
            req = urllib.request.Request(IEDB_URL, data=data, method="POST")
            with urllib.request.urlopen(req, timeout=45) as resp:
                text = resp.read().decode("utf-8", errors="replace")
            # Parsear: header en linea 0, datos en linea 1+
            lines = text.strip().split("\n")
            if len(lines) < 2:
                return {"error": f"Sin datos: {text[:200]}"}
            header = lines[0].split("\t")
            values = lines[1].split("\t")
            row = dict(zip(header, values))
            return {
                "peptide": peptide,
                "allele": allele,
                "ic50_nM": float(row.get("ic50", 0)) if row.get("ic50") else None,
                "percentile_rank": float(row.get("percentile_rank", 100)) if row.get("percentile_rank") else None,
                "core": row.get("core", ""),
            }
        except Exception as e:
            if intento < max_retries:
                time.sleep(2)
                continue
            return {"error": str(e)}
    return {"error": "max_retries"}


def clasificar_netmhcpan(prank: float, ic50: float) -> str:
    """Clasificacion segun percentile rank (estandar IEDB)."""
    if prank is None:
        return "NO_DATA"
    if prank <= PRANK_STRONG:
        return "STRONG"
    if prank <= PRANK_WEAK:
        return "WEAK"
    return "NO_BINDER"


def validar_todos() -> dict:
    print("=" * 60)
    print("CONN-CURE — NetMHCpan 4.1 Validator (IEDB API)")
    print("=" * 60)
    print()

    candidatos, fuente = cargar_candidatos()
    if not candidatos:
        return {"ok": False, "error": "Sin candidatos. Corre VALIDAR MHC primero."}

    # Solo FUERTE+ del MHCflurry
    orden = {"ELITE": 0, "FUERTE": 1, "MODERADO": 2}
    candidatos = [c for c in candidatos if c.get("veredicto") in orden]
    if not candidatos:
        return {"ok": False, "error": "Sin candidatos FUERTE+ en MHCflurry."}

    print(f"[NetMHCpan] Validando {len(candidatos)} candidatos x {len(HLA_PANEL)} alelos")
    print(f"[NetMHCpan] = {len(candidatos)*len(HLA_PANEL)} llamadas API. Esperado: ~5-15s/llamada.")
    print(f"[NetMHCpan] Tiempo estimado total: {len(candidatos)*len(HLA_PANEL)*10/60:.1f} min")
    print()

    resultados = []
    for c in candidatos:
        pep = c["secuencia"]
        gen = c.get("gen", "?")
        mhcflurry_ic50_min = c.get("ic50_min_nM")

        print(f"[NetMHCpan] === {pep} ({gen}) ===")
        netmhcpan_results = {}
        for allele in HLA_PANEL:
            print(f"[NetMHCpan]   {allele}...", end=" ", flush=True)
            r = llamar_iedb(pep, allele)
            if "error" in r:
                print(f"ERROR: {r['error']}")
                netmhcpan_results[allele] = {"error": r["error"]}
            else:
                clase = clasificar_netmhcpan(r.get("percentile_rank"), r.get("ic50_nM"))
                netmhcpan_results[allele] = {
                    "ic50_nM": r["ic50_nM"],
                    "percentile_rank": r["percentile_rank"],
                    "binding_class": clase,
                }
                print(f"IC50={r['ic50_nM']:.1f}nM rank={r['percentile_rank']:.2f}% [{clase}]")
            time.sleep(0.3)  # No saturar API

        # Mejor binding NetMHCpan
        valid = [(a, r) for a, r in netmhcpan_results.items() if "error" not in r]
        if valid:
            best_prank = min(r["percentile_rank"] for _, r in valid if r["percentile_rank"] is not None)
            best_ic50 = min(r["ic50_nM"] for _, r in valid if r["ic50_nM"] is not None)
            n_strong = sum(1 for _, r in valid if r["binding_class"] == "STRONG")
            n_weak = sum(1 for _, r in valid if r["binding_class"] == "WEAK")
            best_allele = min(valid, key=lambda x: x[1]["percentile_rank"] if x[1]["percentile_rank"] is not None else 100)[0]
        else:
            best_prank, best_ic50, n_strong, n_weak, best_allele = None, None, 0, 0, None

        # Concordancia con MHCflurry
        if best_prank is not None and best_prank <= PRANK_STRONG and mhcflurry_ic50_min and mhcflurry_ic50_min < 50:
            concordancia = "ALTA — ambos predictores: strong binder"
        elif (best_prank is not None and best_prank <= PRANK_WEAK) and mhcflurry_ic50_min and mhcflurry_ic50_min < 500:
            concordancia = "MEDIA — ambos predictores: al menos weak binder"
        elif best_prank is not None and best_prank > PRANK_WEAK and mhcflurry_ic50_min and mhcflurry_ic50_min < 500:
            concordancia = "DISCREPANCIA — MHCflurry dice binder, NetMHCpan no"
        elif n_strong == 0 and n_weak == 0:
            concordancia = "BAJA — NetMHCpan no detecta binding"
        else:
            concordancia = "PARCIAL"

        print(f"[NetMHCpan]   Best: {best_allele} percentile={best_prank}% IC50={best_ic50}nM | Concordancia: {concordancia}")
        print()

        resultados.append({
            "peptide": pep,
            "gen_origen": gen,
            "mutacion": c.get("mutacion", ""),
            "mhcflurry_ic50_min": mhcflurry_ic50_min,
            "mhcflurry_veredicto": c.get("veredicto"),
            "netmhcpan_best_percentile_rank": best_prank,
            "netmhcpan_best_ic50": best_ic50,
            "netmhcpan_best_allele": best_allele,
            "netmhcpan_n_strong": n_strong,
            "netmhcpan_n_weak": n_weak,
            "netmhcpan_details": netmhcpan_results,
            "concordancia_mhcflurry_netmhcpan": concordancia,
        })

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "validator_source": str(fuente) if fuente else None,
        "n_candidatos": len(resultados),
        "candidatos": resultados,
    }


def generar_html(data: dict) -> str:
    if not data.get("ok"):
        return f"<html><body><h1>Error</h1><p>{data.get('error','?')}</p></body></html>"

    cand = data.get("candidatos", [])

    html = ["""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - NetMHCpan 4.1 cross-validation</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1300px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:24px}
table{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332;font-size:0.9em}
th{background:#1565c0;color:white;padding:6px;text-align:left}
td{border:1px solid #263544;padding:6px;vertical-align:top}
.STRONG{color:#66bb6a;font-weight:bold}
.WEAK{color:#ffa726}
.NO_BINDER{color:#7a8a9a}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}
code{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}
.muted{color:#7a8a9a;font-size:0.9em}
.alta{color:#66bb6a;font-weight:bold}
.media{color:#ffa726;font-weight:bold}
.discrepancia{color:#ef5350;font-weight:bold}
.baja{color:#7a8a9a}
</style></head><body>"""]

    html.append("<h1>NetMHCpan 4.1 (IEDB) — Cross-validacion MHC-I</h1>")
    html.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>")

    html.append("<div class='box'>")
    html.append("<p><b>Por que este modulo</b>: NetMHCpan 4.1 es la herramienta recomendada por IEDB para predicción MHC-I.")
    html.append(" Comparar sus resultados con MHCflurry-2 es clave para confiar en la prediccion: si ambos predictores")
    html.append(" coinciden, la confianza es mucho mayor.</p>")
    html.append("<p><b>Thresholds NetMHCpan EL</b>: percentile_rank ≤0.5% = STRONG; ≤2.0% = WEAK; >2.0% = NO_BINDER.</p>")
    html.append("</div>")

    html.append("<h2>Resumen comparativo (MHCflurry-2 vs NetMHCpan 4.1)</h2>")
    html.append("<table><tr><th>Peptido</th><th>Gen / Mut</th><th>MHCflurry IC50 min</th><th>NetMHCpan best %rank</th><th>NetMHCpan best IC50</th><th>NetMHCpan alelo</th><th>Concordancia</th></tr>")
    for r in cand:
        conc = r.get("concordancia_mhcflurry_netmhcpan", "?")
        conc_cls = "alta" if "ALTA" in conc else ("media" if "MEDIA" in conc else ("discrepancia" if "DISCREPANCIA" in conc else "baja"))
        prank = r.get("netmhcpan_best_percentile_rank")
        prank_str = f"{prank:.2f}%" if prank is not None else "N/A"
        ic50 = r.get("netmhcpan_best_ic50")
        ic50_str = f"{ic50:.1f} nM" if ic50 is not None else "N/A"
        html.append(
            f"<tr><td><code>{r['peptide']}</code></td>"
            f"<td>{r.get('gen_origen','?')} {r.get('mutacion','')}</td>"
            f"<td>{r.get('mhcflurry_ic50_min','?'):.1f} nM</td>"
            f"<td><b>{prank_str}</b></td>"
            f"<td>{ic50_str}</td>"
            f"<td>{r.get('netmhcpan_best_allele','-')}</td>"
            f"<td class='{conc_cls}'>{conc}</td></tr>"
        )
    html.append("</table>")

    # Detalle por candidato
    for r in cand:
        html.append(f"<h2>{r['peptide']} ({r.get('gen_origen','?')}) — detalle por alelo</h2>")
        html.append("<table><tr><th>Alelo</th><th>IC50 NetMHCpan</th><th>Percentile rank</th><th>Clasificacion</th></tr>")
        for allele, det in (r.get("netmhcpan_details") or {}).items():
            if "error" in det:
                html.append(f"<tr><td>{allele}</td><td colspan='3' class='muted'>Error: {det['error']}</td></tr>")
            else:
                cls = det.get("binding_class", "?")
                html.append(
                    f"<tr><td>{allele}</td>"
                    f"<td>{det.get('ic50_nM','?'):.1f} nM</td>"
                    f"<td>{det.get('percentile_rank','?'):.2f}%</td>"
                    f"<td class='{cls}'>{cls}</td></tr>"
                )
        html.append("</table>")

    html.append("<h2>Notas honestas</h2><div class='box'>")
    html.append("<p>NetMHCpan 4.1 BA (binding affinity) reporta IC50 en nM. NetMHCpan 4.1 EL (elution) usa percentile_rank, recomendado por IEDB como mejor metrica para presentacion in vivo.</p>")
    html.append("<p>Cuando MHCflurry-2 y NetMHCpan-4.1 coinciden en strong binding, la confianza aumenta significativamente. Discrepancias requieren revision manual.</p>")
    html.append("<p>Este modulo es validacion in silico — la validacion real requiere ensayos experimentales (stabilization assay, ELISpot, tetramer staining).</p>")
    html.append("</div></body></html>")
    return "\n".join(html)


def main():
    import webbrowser
    data = validar_todos()
    if not data.get("ok"):
        print(f"[NetMHCpan] Error: {data.get('error')}")
        return

    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_netmhcpan_validator.json"
    html_path = REPORTES / f"CONN_CURE_NetMHCpan_{ts}.html"

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(generar_html(data), encoding="utf-8")

    print()
    print(f"[NetMHCpan] JSON: {json_path}")
    print(f"[NetMHCpan] HTML: {html_path}")

    print()
    print("RESUMEN:")
    for r in data["candidatos"]:
        print(f"  {r['peptide']:<12} {r.get('concordancia_mhcflurry_netmhcpan','?')}")

    try:
        webbrowser.open(str(html_path))
    except Exception:
        pass


if __name__ == "__main__":
    main()
