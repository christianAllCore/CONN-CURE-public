"""
score_integrator.py — Integra evidencia de NetMHCpan + Categorizer al score history.

NO reemplaza al Director (Agente 8). Agrega una entrada nueva al
blueprint_score_history.json claramente marcada como "manual_integration"
con bonus conservador por concordancia de validacion.

Reglas conservadoras (estrictas):
  - Max bonus: +10 puntos
  - Solo candidatos Tier 1 (driver mutations) cuentan
  - Solo concordancia ALTA MHCflurry + NetMHCpan suma
  - NUNCA reduce penalty de seguridad
  - Score nuevo NUNCA puede superar 95 (deja espacio para wet-lab)
  - Si faltan datos, no hace nada
"""
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"
SCORE_HISTORY = RESULTS / "blueprint_score_history.json"

# Limites conservadores
MAX_BONUS = 10.0       # bonus total maximo
BONUS_TIER1_CONCORDANCE = 2.5  # por cada candidato Tier 1 con concordancia ALTA
BONUS_TIER1_AF3_GOOD = 1.5     # por cada Tier 1 con AlphaFold ENCAJE_BUENO
SCORE_CEILING = 95.0   # techo absoluto (deja espacio para wet-lab)


def _latest(pattern: str) -> Path | None:
    files = sorted(SESIONES.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def calcular_bonus() -> dict:
    """Calcula bonus integrando los JSONs disponibles. No falla si faltan."""
    bonus = 0.0
    detalles = []

    # 1. Categorizer: cuales son Tier 1
    cat_path = _latest("*_candidate_categorizer.json")
    tier1_peptides = set()
    if cat_path:
        data = _load_json(cat_path)
        for c in data.get("candidatos", []):
            if c.get("tier") == "TIER_1_DRIVER_NEOANTIGEN":
                tier1_peptides.add(c.get("peptide"))
        detalles.append(f"Categorizer: {len(tier1_peptides)} candidatos Tier 1 detectados ({cat_path.name})")
    else:
        detalles.append("Categorizer: sin reporte — sin bonus por Tier 1")
        return {"bonus": 0.0, "detalles": detalles, "tier1_peptides": []}

    # 2. NetMHCpan: concordancia con MHCflurry
    net_path = _latest("*_netmhcpan_validator.json")
    n_concordance_high = 0
    concordant_peptides = []
    if net_path:
        data = _load_json(net_path)
        for c in data.get("candidatos", []):
            pep = c.get("peptide")
            conc = c.get("concordancia_mhcflurry_netmhcpan", "")
            if pep in tier1_peptides and "ALTA" in conc:
                n_concordance_high += 1
                concordant_peptides.append(pep)
        bonus_concordance = n_concordance_high * BONUS_TIER1_CONCORDANCE
        bonus += bonus_concordance
        detalles.append(f"NetMHCpan: {n_concordance_high} Tier 1 con concordancia ALTA "
                        f"(+{bonus_concordance:.1f} pts) — peptidos: {concordant_peptides}")
    else:
        detalles.append("NetMHCpan: sin reporte — sin bonus por concordancia")

    # 3. AlphaFold 3 estructural (importados)
    structure_reports = sorted((RESULTS / "structure_reports").glob("*.json"),
                              key=lambda p: p.stat().st_mtime, reverse=True) if (RESULTS / "structure_reports").exists() else []
    n_af_good = 0
    af_good_peptides = []
    seen_peps = set()
    for sp in structure_reports:
        data = _load_json(sp)
        veredicto = data.get("veredicto_estructural", "")
        cadenas = data.get("cadenas", {})
        peptide_seq = None
        for c, info in cadenas.items():
            if info.get("tipo") == "PEPTIDO":
                peptide_seq = info.get("secuencia")
                break
        if peptide_seq and peptide_seq in tier1_peptides and peptide_seq not in seen_peps:
            seen_peps.add(peptide_seq)
            if veredicto == "ENCAJE_BUENO":
                n_af_good += 1
                af_good_peptides.append(peptide_seq)
    if n_af_good:
        bonus_af = n_af_good * BONUS_TIER1_AF3_GOOD
        bonus += bonus_af
        detalles.append(f"AlphaFold 3: {n_af_good} Tier 1 con ENCAJE_BUENO "
                        f"(+{bonus_af:.1f} pts) — peptidos: {af_good_peptides}")

    # Limitar bonus a MAX_BONUS
    bonus_clamped = min(bonus, MAX_BONUS)
    if bonus > MAX_BONUS:
        detalles.append(f"Bonus calculado {bonus:.1f} excede max {MAX_BONUS:.1f} — recortado a {MAX_BONUS:.1f}")
        bonus = bonus_clamped

    return {
        "bonus": round(bonus, 2),
        "detalles": detalles,
        "tier1_peptides": list(tier1_peptides),
        "n_concordance_high": n_concordance_high,
        "n_af_good": n_af_good,
        "concordant_peptides": concordant_peptides,
        "af_good_peptides": af_good_peptides,
    }


def integrar_score() -> dict:
    print("=" * 60)
    print("CONN-CURE — Score Integrator (conservativo, $0)")
    print("=" * 60)
    print()

    if not SCORE_HISTORY.exists():
        return {"ok": False, "error": "Sin blueprint_score_history.json"}

    try:
        history = json.loads(SCORE_HISTORY.read_text(encoding="utf-8"))
    except Exception as e:
        return {"ok": False, "error": str(e)}

    if not isinstance(history, list):
        history = [history]

    # Ultimo entry del Director
    last_director = None
    for entry in reversed(history):
        if isinstance(entry, dict) and entry.get("source", "") != "manual_integration_concordance":
            last_director = entry
            break
    if not last_director:
        return {"ok": False, "error": "Sin entrada del Director en score history"}

    score_director = last_director.get("score_total", 0)
    ciclo = last_director.get("ciclo", "?")
    print(f"[Integrator] Score Director (ciclo {ciclo}): {score_director}")

    # ── IDEMPOTENCIA: detectar si ya se integro con los mismos datos ──
    # Identificamos los archivos fuente que vamos a usar para el calculo
    net_path = _latest("*_netmhcpan_validator.json")
    cat_path = _latest("*_candidate_categorizer.json")
    current_signature = {
        "ciclo_base": ciclo,
        "score_base": score_director,
        "netmhcpan_source": net_path.name if net_path else None,
        "categorizer_source": cat_path.name if cat_path else None,
    }

    # Buscar si la ultima entrada manual_integration corresponde a la misma signature
    last_manual = None
    for entry in reversed(history):
        if isinstance(entry, dict) and entry.get("source") == "manual_integration_concordance":
            last_manual = entry
            break

    if last_manual:
        last_signature = last_manual.get("integration_signature", {})
        if last_signature == current_signature:
            print("[Integrator] Ya existe una integracion con la MISMA evidencia base.")
            print(f"[Integrator]   Score actual integrado: {last_manual.get('score_total')}")
            print(f"[Integrator]   Fuente NetMHCpan: {last_signature.get('netmhcpan_source')}")
            print(f"[Integrator]   Fuente Categorizer: {last_signature.get('categorizer_source')}")
            print("[Integrator] NO se agrega entrada duplicada (idempotencia).")
            return {
                "ok": True,
                "bonus_applied": False,
                "already_integrated": True,
                "score": last_manual.get("score_total"),
                "message": "Score ya integrado con esta evidencia. No se modifico el history.",
            }

    # Calcular bonus
    print("[Integrator] Calculando bonus por concordancia...")
    bonus_data = calcular_bonus()
    bonus = bonus_data["bonus"]
    for d in bonus_data["detalles"]:
        print(f"[Integrator]   {d}")

    new_score = min(score_director + bonus, SCORE_CEILING)
    if score_director + bonus > SCORE_CEILING:
        print(f"[Integrator] Score {score_director+bonus:.1f} excede techo {SCORE_CEILING} — recortado")

    print()
    print(f"[Integrator] Score Director:    {score_director:.1f}")
    print(f"[Integrator] Bonus integrado:   +{bonus:.1f}")
    print(f"[Integrator] Score final:       {new_score:.1f}")
    print()

    if bonus < 0.1:
        print("[Integrator] Bonus despreciable — NO se modifica score history.")
        return {"ok": True, "bonus_applied": False, "score": score_director}

    # Crear nueva entrada en score history
    new_entry = dict(last_director)  # copia
    new_entry["score_total"] = round(new_score, 2)
    new_entry["score_total_director_only"] = score_director
    new_entry["concordance_bonus"] = round(bonus, 2)
    new_entry["concordance_bonus_detalles"] = bonus_data["detalles"]
    new_entry["source"] = "manual_integration_concordance"
    new_entry["integration_timestamp"] = datetime.now().isoformat()
    new_entry["integration_signature"] = current_signature  # para idempotencia
    new_entry["readiness_gate"] = {
        **last_director.get("readiness_gate", {}),
        "notes": (last_director.get("readiness_gate", {}).get("notes") or []) + [
            f"Score actualizado por integracion manual NetMHCpan + Categorizer + AlphaFold (+{bonus:.1f} pts)",
            "Penalty de seguridad NO modificado",
        ],
    }

    history.append(new_entry)
    SCORE_HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Integrator] Score history actualizado: {SCORE_HISTORY.name}")
    print("[Integrator] La GUI mostrara el nuevo score al refrescar el dashboard.")

    return {
        "ok": True,
        "bonus_applied": True,
        "score_director": score_director,
        "bonus": round(bonus, 2),
        "new_score": round(new_score, 2),
        "bonus_data": bonus_data,
    }


def main():
    result = integrar_score()
    if not result.get("ok"):
        print(f"[Integrator] Error: {result.get('error')}")
        return
    if result.get("bonus_applied"):
        print()
        print(f"OK. Score: {result['score_director']:.1f} -> {result['new_score']:.1f} (+{result['bonus']:.1f})")
    print("[Integrator] Fin.")


if __name__ == "__main__":
    main()
