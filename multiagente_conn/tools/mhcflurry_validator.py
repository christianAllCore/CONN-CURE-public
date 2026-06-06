"""
mhcflurry_validator.py — Validador MHCflurry real sobre candidatos del Expander.

Costo $0. Corre MHCflurry 2.x LOCALMENTE. Sin API.

Pipeline:
  1. Lee el JSON mas reciente del epitope_expander (top 50 candidatos NOVEDOSOS)
  2. Para cada peptido, predice afinidad MHC-I contra panel HLA latinoamericano
  3. Clasifica binding: STRONG (<50nM), WEAK (<500nM), NON_BINDER_MARGINAL (<5000), NON_BINDER
  4. Identifica peptidos con al menos un STRONG binder en el panel
  5. Genera reporte JSON + HTML rankeado por binding real

Output: top 10-20 candidatos validados con binding real, listos para AlphaFold 3D.

Ejecutable: python -m tools.mhcflurry_validator
"""
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

# Panel HLA latinoamericano (debe coincidir con epitope_expander.py)
HLA_PANEL_ALLELES = [
    "HLA-A*02:01",  # universal — 28% global
    "HLA-A*24:02",  # LATAM/Asia — 22% LATAM
    "HLA-A*01:01",
    "HLA-A*03:01",
    "HLA-A*68:01",  # Andinos
    "HLA-B*07:02",
    "HLA-B*35:01",  # LATAM comun
]

# Thresholds estandar inmunologia clinica
IC50_STRONG = 50.0
IC50_WEAK = 500.0
IC50_MARGINAL = 5000.0

# Numero de top candidatos del expander a validar (mas = mas tiempo)
TOP_N_DEFAULT = 50


def _last_expander_json() -> Path | None:
    """Encuentra el ultimo JSON del epitope_expander."""
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_epitope_expander.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _clasificar_ic50(ic50: float) -> str:
    if ic50 < IC50_STRONG:
        return "STRONG"
    if ic50 < IC50_WEAK:
        return "WEAK"
    if ic50 < IC50_MARGINAL:
        return "NON_BINDER_MARGINAL"
    return "NON_BINDER"


def cargar_candidatos_top(top_n: int = TOP_N_DEFAULT,
                          solo_novedosos: bool = True) -> tuple[list[dict], Path | None]:
    """Carga los top_n candidatos NOVEDOSOS del expander mas reciente."""
    f = _last_expander_json()
    if not f:
        print("[VALIDATOR] No se encontro JSON del expander. Corre primero 'Expandir Candidatos'.")
        return [], None
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[VALIDATOR] Error leyendo {f}: {e}")
        return [], f

    cand = data.get("candidatos_rankeados", [])
    if solo_novedosos:
        cand = [c for c in cand if c.get("audit_status") == "NOVEDOSO"]
    # Solo longitudes que MHCflurry acepta bien (8-11 mer para MHC-I)
    cand = [c for c in cand if 8 <= len(c["secuencia"]) <= 11]
    return cand[:top_n], f


def predecir_mhcflurry(peptidos: list[str], alleles: list[str]) -> dict:
    """
    Corre MHCflurry sobre todos los pares (peptido, alelo).
    Devuelve dict {peptido: {alelo: {ic50, percentile_rank, binding_class}}}
    """
    try:
        from mhcflurry import Class1AffinityPredictor
    except ImportError as e:
        print(f"[VALIDATOR] ERROR: MHCflurry no esta instalado: {e}")
        print("[VALIDATOR]   pip install mhcflurry && mhcflurry-downloads fetch")
        return {}

    print(f"[VALIDATOR] Cargando modelos MHCflurry (puede tardar 10-20s)...")
    predictor = Class1AffinityPredictor.load()
    print(f"[VALIDATOR] Modelos cargados.")

    print(f"[VALIDATOR] Prediciendo {len(peptidos)} peptidos x {len(alleles)} alelos = {len(peptidos)*len(alleles)} predicciones...")

    out = {}
    # MHCflurry permite batch — mucho mas rapido
    for allele in alleles:
        try:
            df = predictor.predict_to_dataframe(peptides=peptidos, allele=allele)
        except Exception as e:
            print(f"[VALIDATOR]   {allele}: error — {e}")
            continue
        for _, row in df.iterrows():
            pep = row["peptide"]
            ic50 = float(row.get("prediction", row.get("affinity", 0)))
            prank = float(row.get("prediction_percentile", row.get("percentile_rank", 100)))
            if pep not in out:
                out[pep] = {}
            out[pep][allele] = {
                "ic50_nM": round(ic50, 2),
                "percentile_rank": round(prank, 3),
                "binding_class": _clasificar_ic50(ic50),
            }
    return out


def consolidar_resultados(candidatos: list[dict], predicciones: dict) -> list[dict]:
    """Combina candidatos del expander con predicciones MHCflurry y rankea."""
    consolidados = []
    for c in candidatos:
        pep = c["secuencia"]
        preds = predicciones.get(pep, {})
        if not preds:
            continue

        # Estadisticas por peptido
        n_strong = sum(1 for p in preds.values() if p["binding_class"] == "STRONG")
        n_weak = sum(1 for p in preds.values() if p["binding_class"] == "WEAK")
        n_any_binder = n_strong + n_weak
        ic50_min = min(p["ic50_nM"] for p in preds.values()) if preds else 99999
        alelos_strong = [a for a, p in preds.items() if p["binding_class"] == "STRONG"]
        alelos_weak = [a for a, p in preds.items() if p["binding_class"] == "WEAK"]

        # Score combinado MHCflurry-validado
        # Bonus por strong binders, penalty por nada
        mhc_score = n_strong * 3.0 + n_weak * 1.0
        if n_strong == 0 and n_weak == 0:
            mhc_score = 0.0

        # Veredicto final
        if n_strong >= 2:
            veredicto = "ELITE"
        elif n_strong == 1:
            veredicto = "FUERTE"
        elif n_weak >= 2:
            veredicto = "MODERADO"
        elif n_weak == 1:
            veredicto = "DEBIL"
        else:
            veredicto = "NO_BINDER"

        consolidados.append({
            "secuencia": pep,
            "length": len(pep),
            "gen": c.get("gen"),
            "mutacion": c.get("mutacion"),
            "fuente": c.get("fuente"),
            "expander_score": c.get("score_final"),
            "expander_anchor_score": c.get("anchor_score_ponderado"),
            "ic50_min_nM": ic50_min,
            "n_strong_binders": n_strong,
            "n_weak_binders": n_weak,
            "alelos_strong": alelos_strong,
            "alelos_weak": alelos_weak,
            "mhc_score": round(mhc_score, 2),
            "veredicto": veredicto,
            "predicciones_completas": preds,
        })

    # Rankear por veredicto -> mhc_score -> ic50_min
    orden_veredicto = {"ELITE": 0, "FUERTE": 1, "MODERADO": 2, "DEBIL": 3, "NO_BINDER": 4}
    consolidados.sort(key=lambda x: (orden_veredicto.get(x["veredicto"], 99),
                                     -x["mhc_score"],
                                     x["ic50_min_nM"]))
    return consolidados


def generar_html(consolidados: list[dict], expander_source: Path | None) -> str:
    elite = [c for c in consolidados if c["veredicto"] == "ELITE"]
    fuerte = [c for c in consolidados if c["veredicto"] == "FUERTE"]
    moderado = [c for c in consolidados if c["veredicto"] == "MODERADO"]

    html = ["""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE — MHCflurry Validator</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1300px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:24px}
table{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332;font-size:0.88em}
th{background:#1565c0;color:white;padding:6px;text-align:left}
td{border:1px solid #263544;padding:6px;vertical-align:top}
.ELITE{color:#66bb6a;font-weight:bold}
.FUERTE{color:#9ccc65;font-weight:bold}
.MODERADO{color:#ffa726;font-weight:bold}
.DEBIL{color:#ff7043}
.NO_BINDER{color:#7a8a9a}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}
code{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}
.muted{color:#7a8a9a;font-size:0.9em}
.big{font-size:1.3em;font-weight:bold}
</style></head><body>"""]
    html.append("<h1>✅ CONN-CURE — MHCflurry Validator</h1>")
    html.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')} — MHCflurry 2.x local, costo $0</p>")
    if expander_source:
        html.append(f"<p class='muted'>Input: {expander_source.name}</p>")

    html.append("<div class='box'>")
    html.append(f"<p><b>Candidatos evaluados:</b> {len(consolidados)}</p>")
    html.append(f"<p><span class='ELITE'>ELITE</span> (≥2 strong binders <50nM): <b>{len(elite)}</b></p>")
    html.append(f"<p><span class='FUERTE'>FUERTE</span> (1 strong binder): <b>{len(fuerte)}</b></p>")
    html.append(f"<p><span class='MODERADO'>MODERADO</span> (≥2 weak binders <500nM): <b>{len(moderado)}</b></p>")
    html.append("</div>")

    if elite or fuerte:
        html.append("<h2>⭐ Candidatos ELITE + FUERTE (validados con binding MHC real)</h2>")
        html.append("<p class='muted'>Estos son los que merecen pasar a validacion estructural 3D (AlphaFold). El IC50 esta en nM — menor es mejor.</p>")
        html.append("<table><tr><th>#</th><th>Peptido</th><th>Gen / Mut</th><th>IC50 min</th><th>Strong alleles</th><th>Weak alleles</th><th>MHC score</th><th>Veredicto</th></tr>")
        for i, c in enumerate(elite + fuerte, 1):
            strong_str = ", ".join(c["alelos_strong"])
            weak_str = ", ".join(c["alelos_weak"][:3])
            if len(c["alelos_weak"]) > 3:
                weak_str += "..."
            html.append(
                f"<tr><td>{i}</td>"
                f"<td><code>{c['secuencia']}</code></td>"
                f"<td>{c.get('gen','?')} {c.get('mutacion','?')}</td>"
                f"<td><b>{c['ic50_min_nM']:.1f} nM</b></td>"
                f"<td class='ELITE'>{strong_str or '-'}</td>"
                f"<td>{weak_str or '-'}</td>"
                f"<td>{c['mhc_score']}</td>"
                f"<td class='{c['veredicto']}'>{c['veredicto']}</td></tr>"
            )
        html.append("</table>")
    else:
        html.append("<h2>⚠ Sin candidatos ELITE/FUERTE</h2>")
        html.append("<p>Ningun peptido del top 50 del expander pasa los thresholds estrictos de MHCflurry. Esto es informacion HONESTA — indica que el dossier sigue AMBER y requiere mas iteraciones.</p>")

    # Tabla completa
    html.append("<h2>📊 Resultados completos (todos los candidatos)</h2>")
    html.append("<table><tr><th>#</th><th>Peptido</th><th>Gen</th><th>IC50 min</th><th>Strong</th><th>Weak</th><th>Veredicto</th></tr>")
    for i, c in enumerate(consolidados, 1):
        html.append(
            f"<tr><td>{i}</td>"
            f"<td><code>{c['secuencia']}</code></td>"
            f"<td>{c.get('gen','?')}</td>"
            f"<td>{c['ic50_min_nM']:.1f}</td>"
            f"<td>{c['n_strong_binders']}</td>"
            f"<td>{c['n_weak_binders']}</td>"
            f"<td class='{c['veredicto']}'>{c['veredicto']}</td></tr>"
        )
    html.append("</table>")

    html.append("<h2>ℹ️ Notas honestas</h2><div class='box'>")
    html.append("<p>MHCflurry-2.x es el predictor MHC-I mas usado actualmente (Anthony et al. 2018, validado en IEDB benchmarks).</p>")
    html.append("<p>Thresholds: IC50 &lt; 50 nM = strong binder (alto probabilidad de presentacion). 50-500 nM = weak. &gt; 500 nM = no binder.</p>")
    html.append("<p>NO confunde con afinidad real medida en wet-lab — el predictor tiene ~80% AUC vs experimental. Falsos positivos y negativos existen.</p>")
    html.append("<p>Los candidatos ELITE merecen el siguiente paso: <b>AlphaFold 3 sobre el complejo pMHC</b> para confirmar la geometria de binding.</p>")
    html.append("</div>")

    html.append("</body></html>")
    return "\n".join(html)


def main():
    import webbrowser
    print("=" * 60)
    print("CONN-CURE — MHCflurry Validator")
    print("=" * 60)
    print()

    candidatos, fuente = cargar_candidatos_top(top_n=TOP_N_DEFAULT, solo_novedosos=True)
    if not candidatos:
        print("[VALIDATOR] Sin candidatos para validar. Sale.")
        return

    print(f"[VALIDATOR] Cargados {len(candidatos)} candidatos NOVEDOSOS del expander")
    print(f"[VALIDATOR] Fuente: {fuente.name if fuente else '?'}")
    print()

    peptidos = sorted(set(c["secuencia"] for c in candidatos))
    print(f"[VALIDATOR] Peptidos unicos: {len(peptidos)}")
    print(f"[VALIDATOR] Panel HLA: {len(HLA_PANEL_ALLELES)} alelos")
    print()

    predicciones = predecir_mhcflurry(peptidos, HLA_PANEL_ALLELES)
    if not predicciones:
        print("[VALIDATOR] Sin predicciones — sale.")
        return

    print()
    consolidados = consolidar_resultados(candidatos, predicciones)
    print(f"[VALIDATOR] {len(consolidados)} candidatos consolidados")

    # Stats
    n_elite = sum(1 for c in consolidados if c["veredicto"] == "ELITE")
    n_fuerte = sum(1 for c in consolidados if c["veredicto"] == "FUERTE")
    n_moderado = sum(1 for c in consolidados if c["veredicto"] == "MODERADO")
    print()
    print(f"[VALIDATOR] RESULTADOS:")
    print(f"  ELITE     (>=2 strong binders): {n_elite}")
    print(f"  FUERTE    (1 strong binder):    {n_fuerte}")
    print(f"  MODERADO  (>=2 weak binders):   {n_moderado}")
    print()

    # Guardar
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_out = SESIONES / f"{ts}_mhcflurry_validator.json"
    html_out = REPORTES / f"CONN_CURE_MHCflurryValidator_{ts}.html"
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)

    json_out.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "expander_source": str(fuente) if fuente else None,
        "stats": {"elite": n_elite, "fuerte": n_fuerte, "moderado": n_moderado, "total": len(consolidados)},
        "candidatos_validados": consolidados,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    html_out.write_text(generar_html(consolidados, fuente), encoding="utf-8")

    print(f"[VALIDATOR] JSON: {json_out}")
    print(f"[VALIDATOR] HTML: {html_out}")

    # Top 5 quick preview
    print()
    print("TOP 5 candidatos validados (mejor binding MHC):")
    for i, c in enumerate(consolidados[:5], 1):
        print(f"  {i}. {c['secuencia']:<12} [{c.get('gen','?')} {c.get('mutacion','?'):<10}] "
              f"IC50_min={c['ic50_min_nM']:.1f}nM  strong={c['n_strong_binders']}  weak={c['n_weak_binders']}  -> {c['veredicto']}")

    try:
        webbrowser.open(str(html_out))
        print()
        print("[VALIDATOR] Abriendo HTML en navegador...")
    except Exception:
        pass
    print("[VALIDATOR] Fin.")


if __name__ == "__main__":
    main()
