"""
candidate_categorizer.py — Categoriza candidatos en Tier 1 (neoantigenos driver)
vs Tier 2 (TAA wildtype con riesgo adrenal).

Implementa la correccion clave senalada por revision GPT/peer:
  - Mutaciones driver (KCNJ5 G151R/L168R, CACNA1D F747L/S410L, ATP1A1 L104R/V332G):
    proteinas mutadas que SOLO existen en celulas tumorales -> Tier 1 (seguro)
  - CYP11B2 sobreexpresion (TAA wildtype): tambien presente en celulas normales
    productoras de aldosterona en zona glomerulosa -> Tier 2 (RIESGO autoinmunidad)

Costo: $0. Solo lectura local.
"""
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

# Genes driver: sus mutaciones son tumor-especificas
DRIVER_GENES = {
    "KCNJ5":   "Mutaciones G151R y L168R — solo presentes en tumor APA",
    "CACNA1D": "Mutaciones F747L, S410L — solo presentes en tumor APA",
    "ATP1A1":  "Mutaciones L104R, V332G — solo presentes en tumor APA",
    "ATP2B3":  "Deleciones L425_V426 — solo presentes en tumor APA",
    "CTNNB1":  "Mutaciones exon 3 — solo presentes en tumor APA",
}

# Genes TAA wildtype: tambien expresados en tejido normal
TAA_GENES_WITH_NORMAL_EXPRESSION = {
    "CYP11B2": ("Aldosterona synthase. Expresada NORMALMENTE en zona glomerulosa adrenal. "
                "Atacar peptido wildtype = riesgo de destruccion celular normal productora de aldosterona. "
                "RECOMENDACION: usar solo como diana FARMACOLOGICA (Baxdrostat) o de IMAGEN, NO inmunologica."),
    "CYP11B1": ("Cortisol synthase. NUNCA atacar — riesgo Addison."),
    "StAR":    ("Steroidogenic Acute Regulatory Protein. Esencial para toda steroidogenesis."),
    "CYP11A1": ("Side-chain cleavage. Esencial para toda steroidogenesis."),
}


def categorizar_origen(gen: str, mutacion: str) -> dict:
    """Devuelve {tier, justificacion, recomendacion}."""
    gen_clean = (gen or "").strip().upper()
    mut_clean = (mutacion or "").strip()

    # Caso 1: gen driver con mutacion conocida (tumor-especifico)
    if gen_clean in DRIVER_GENES:
        # Verificar que tenga una mutacion real (no overexpression)
        if mut_clean and mut_clean.upper() not in ("TAA_OVEREXPRESSION", "OVEREXPRESSION", "WILDTYPE", "WT", ""):
            return {
                "tier": "TIER_1_DRIVER_NEOANTIGEN",
                "categoria": "Neoantigeno de mutacion driver",
                "justificacion": f"Derivado de {gen_clean} {mut_clean} — proteina mutada solo presente en celulas tumorales APA",
                "recomendacion": "PRIORITARIO. Continuar validacion experimental.",
                "riesgo_autoinmunidad": "BAJO (proteina mutada no existe en tejido normal)",
            }

    # Caso 2: TAA wildtype con expresion normal
    if gen_clean in TAA_GENES_WITH_NORMAL_EXPRESSION:
        return {
            "tier": "TIER_2_TAA_WILDTYPE_HIGH_RISK",
            "categoria": "TAA wildtype con expresion en tejido normal",
            "justificacion": TAA_GENES_WITH_NORMAL_EXPRESSION[gen_clean],
            "recomendacion": "NO RECOMENDADO como candidato vacunal. Considerar como diana farmacologica o de imagen.",
            "riesgo_autoinmunidad": "ALTO (proteina expresada en celulas normales adrenales)",
        }

    # Caso 3: desconocido
    return {
        "tier": "TIER_X_UNKNOWN",
        "categoria": "Origen no clasificado automaticamente",
        "justificacion": f"Gen '{gen_clean}' no reconocido. Mutacion: '{mut_clean}'.",
        "recomendacion": "Revisar manualmente origen biologico.",
        "riesgo_autoinmunidad": "DESCONOCIDO",
    }


def _last_mhcflurry_json() -> Path | None:
    files = sorted(SESIONES.glob("*_mhcflurry_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _last_expander_json() -> Path | None:
    files = sorted(SESIONES.glob("*_epitope_expander.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def categorizar_todos() -> dict:
    print("=" * 60)
    print("CONN-CURE — Categorizador Driver vs TAA")
    print("=" * 60)
    print()

    # Cargar del MHCflurry validator (candidatos top)
    f = _last_mhcflurry_json()
    if not f:
        return {"ok": False, "error": "Sin candidatos MHCflurry. Corre VALIDAR MHC primero."}

    data = json.loads(f.read_text(encoding="utf-8"))
    cand = data.get("candidatos_validados", [])

    print(f"[Categorizer] Procesando {len(cand)} candidatos del MHCflurry validator")
    print(f"[Categorizer] Fuente: {f.name}")
    print()

    categorizados = []
    for c in cand:
        cat = categorizar_origen(c.get("gen", ""), c.get("mutacion", ""))
        categorizados.append({
            "peptide": c["secuencia"],
            "gen": c.get("gen"),
            "mutacion": c.get("mutacion"),
            "mhcflurry_veredicto": c.get("veredicto"),
            "mhcflurry_ic50_min": c.get("ic50_min_nM"),
            **cat,
        })

    # Stats
    tier1 = [c for c in categorizados if c["tier"] == "TIER_1_DRIVER_NEOANTIGEN"]
    tier2 = [c for c in categorizados if c["tier"] == "TIER_2_TAA_WILDTYPE_HIGH_RISK"]
    tierX = [c for c in categorizados if c["tier"] == "TIER_X_UNKNOWN"]

    print("RESULTADOS:")
    print(f"  TIER 1 (neoantigenos driver — PRIORITARIOS): {len(tier1)}")
    for c in tier1:
        print(f"    {c['peptide']:<12} [{c.get('gen','?')} {c.get('mutacion','?')}]  MHCflurry: {c.get('mhcflurry_veredicto','?')}")
    print(f"\n  TIER 2 (TAA wildtype — NO RECOMENDADO): {len(tier2)}")
    for c in tier2:
        print(f"    {c['peptide']:<12} [{c.get('gen','?')}]  MHCflurry: {c.get('mhcflurry_veredicto','?')}")
    if tierX:
        print(f"\n  TIER X (desconocido — revisar): {len(tierX)}")
        for c in tierX:
            print(f"    {c['peptide']:<12} [{c.get('gen','?')}]")

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "source": str(f),
        "stats": {
            "tier_1_driver": len(tier1),
            "tier_2_taa": len(tier2),
            "tier_x_unknown": len(tierX),
            "total": len(categorizados),
        },
        "candidatos": categorizados,
    }


def generar_html(data: dict) -> str:
    if not data.get("ok"):
        return f"<html><body><h1>Error</h1><p>{data.get('error','?')}</p></body></html>"

    cand = data.get("candidatos", [])
    tier1 = [c for c in cand if c["tier"] == "TIER_1_DRIVER_NEOANTIGEN"]
    tier2 = [c for c in cand if c["tier"] == "TIER_2_TAA_WILDTYPE_HIGH_RISK"]

    html = ["""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Categorizacion Tier 1 vs Tier 2</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1300px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:24px}
.tier1-box{background:#1a3a1a;border-left:4px solid #66bb6a;padding:14px;margin:12px 0}
.tier2-box{background:#3a1a1a;border-left:4px solid #ef5350;padding:14px;margin:12px 0}
.tier1-name{color:#66bb6a;font-weight:bold;font-size:1.1em}
.tier2-name{color:#ef5350;font-weight:bold;font-size:1.1em}
table{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332;font-size:0.92em}
th{background:#1565c0;color:white;padding:6px;text-align:left}
td{border:1px solid #263544;padding:6px}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}
code{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}
.muted{color:#7a8a9a;font-size:0.9em}
</style></head><body>"""]

    html.append("<h1>Categorizacion de Candidatos — Tier 1 (Driver) vs Tier 2 (TAA)</h1>")
    html.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>")

    html.append("<div class='box'>")
    html.append("<p><b>Por que esta categorizacion importa</b>: las mutaciones driver (KCNJ5 G151R/L168R, CACNA1D F747L, ATP1A1 L104R, etc.) producen proteinas mutadas que SOLO existen en celulas tumorales — son neoantigenos verdaderos, seguros de targeting.</p>")
    html.append("<p>En cambio, CYP11B2 sobreexpresada (TAA) es la enzima de aldosterona — tambien expresada en zona glomerulosa adrenal NORMAL. Atacar peptidos wildtype de CYP11B2 = riesgo de destruir celulas normales productoras de aldosterona.</p>")
    html.append(f"<p><b>Resultado</b>: {len(tier1)} candidatos en Tier 1 (prioritarios), {len(tier2)} en Tier 2 (no recomendados).</p>")
    html.append("</div>")

    html.append("<h2>TIER 1 — Neoantigenos de Mutaciones Driver (PRIORITARIOS)</h2>")
    if not tier1:
        html.append("<p class='muted'>Sin candidatos Tier 1.</p>")
    else:
        for c in tier1:
            html.append(f"<div class='tier1-box'>")
            html.append(f"<p class='tier1-name'>{c['peptide']} ({c.get('gen','?')} {c.get('mutacion','?')})</p>")
            html.append(f"<p><b>MHCflurry-2:</b> IC50 minima = {c.get('mhcflurry_ic50_min','?'):.1f} nM ({c.get('mhcflurry_veredicto','?')})</p>")
            html.append(f"<p><b>Justificacion:</b> {c['justificacion']}</p>")
            html.append(f"<p><b>Recomendacion:</b> {c['recomendacion']}</p>")
            html.append(f"<p><b>Riesgo autoinmunidad:</b> {c['riesgo_autoinmunidad']}</p>")
            html.append("</div>")

    html.append("<h2>TIER 2 — TAA Wildtype (NO RECOMENDADO sin estudio adicional)</h2>")
    if not tier2:
        html.append("<p class='muted'>Sin candidatos Tier 2.</p>")
    else:
        for c in tier2:
            html.append(f"<div class='tier2-box'>")
            html.append(f"<p class='tier2-name'>{c['peptide']} ({c.get('gen','?')})</p>")
            html.append(f"<p><b>MHCflurry-2:</b> IC50 minima = {c.get('mhcflurry_ic50_min','?'):.1f} nM ({c.get('mhcflurry_veredicto','?')})</p>")
            html.append(f"<p><b>Por que es Tier 2:</b> {c['justificacion']}</p>")
            html.append(f"<p><b>Recomendacion:</b> {c['recomendacion']}</p>")
            html.append(f"<p><b>Riesgo autoinmunidad:</b> {c['riesgo_autoinmunidad']}</p>")
            html.append("</div>")

    html.append("<h2>Notas honestas</h2><div class='box'>")
    html.append("<p>Esta categorizacion no determina seguridad clinica final — solo elimina candidatos con riesgo obvio de auto-target.</p>")
    html.append("<p>Tier 1 (neoantigenos driver) requiere igualmente: validacion MHC con NetMHCpan, ensayos in vitro, expresion tumoral confirmada.</p>")
    html.append("<p>Tier 2 (TAA wildtype) podria reconsiderarse si existe estrategia de selectividad probada (e.g. peptidos exclusivamente sobreexpresados en tumor por proteomica diferencial). Eso seria otro proyecto.</p>")
    html.append("</div></body></html>")
    return "\n".join(html)


def main():
    import webbrowser
    data = categorizar_todos()
    if not data.get("ok"):
        return

    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_candidate_categorizer.json"
    html_path = REPORTES / f"CONN_CURE_Categorizer_{ts}.html"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(generar_html(data), encoding="utf-8")
    print()
    print(f"[Categorizer] JSON: {json_path}")
    print(f"[Categorizer] HTML: {html_path}")
    try:
        webbrowser.open(str(html_path))
    except Exception:
        pass


if __name__ == "__main__":
    main()
