"""readiness.py — Ficha de preparación pre-wet-lab por candidato.

Consume el veredicto adversarial (branches.adversarial_falsifier) que a su vez
reusa las señales por-gen del modelo APA. Para cada candidato construye:
  - evidence_present:   qué evidencia COMPUTACIONAL ya existe.
  - evidence_missing:   qué evidencia EXTERNA falta (catálogo cerrado).
  - cheapest_first_question: la PREGUNTA experimental más barata (NO protocolo).
  - suggested_reviewer: la clase de experto/ensayo que correspondería.
  - readiness_index:    0-100 de COMPLETITUD COMPUTACIONAL (no lab-readiness).
  - verdict:            NOT-TRIAGED | WEAK-DEFER | NEEDS-EXTERNAL-EVIDENCE.

REGLA DURA: nunca 'READY' ni lab-ready. Define la pregunta, no el experimento.
"""
from __future__ import annotations
from typing import Optional

# Catálogo CERRADO de evidencia externa (no se inventan pasos de laboratorio).
EXTERNAL_EVIDENCE = {
    "surface_ihc": "IHC / proteómica de superficie en tejido APA (¿está en la membrana?)",
    "normal_adrenal_contrast": "Contraste real vs adrenal normal (¿hay ventana?)",
    "second_dataset": "2do dataset APA-vs-normal independiente (¿se replica?)",
    "ms_immunopeptidomics": "Inmunopeptidómica por MS en APA con HLA tipado (¿se presenta?)",
    "hla_typing": "Tipado HLA del tejido/paciente (para la vía péptido-HLA)",
}

# Pregunta experimental más barata por situación (PREGUNTA, no protocolo).
FIRST_QUESTION = {
    "surface": "¿La proteína es detectable en la SUPERFICIE celular del tejido APA?",
    "contrast": "¿Hay CONTRASTE de expresión APA vs adrenal normal en la misma muestra?",
    "replication": "¿La señal se REPLICA en un 2do dataset APA independiente?",
    "presentation": "¿El péptido se PRESENTA de forma natural (MS) en APA con HLA tipado?",
}

REVIEWER = {
    "surface": "Patología / inmunohistoquímica adrenal",
    "contrast": "Patología adrenal con muestras zona-específicas (ZG/ZF vs APA)",
    "replication": "Bioinformática / curador de datasets GEO-APA",
    "presentation": "Inmunopeptidómica por espectrometría de masas",
}


def _falsify():
    from branches.adversarial_falsifier.falsifier import falsify
    return falsify()


def _coexpression_scores() -> dict[str, float]:
    """Carga el score de ligadura al eje (evidencia A FAVOR) por gen desde el
    reporte cacheado del agente de co-expresion. Defensivo: si falta, {}."""
    try:
        import json
        from branches.coexpression_hypothesis.report import SUMMARY as COEXPR_SUMMARY
        if not COEXPR_SUMMARY.exists():
            return {}
        data = json.loads(COEXPR_SUMMARY.read_text(encoding="utf-8"))
        out = {}
        for c in data.get("candidates", []):
            g = str(c.get("gene", "")).strip().upper()
            if g:
                out[g] = float(c.get("axis_linkage_score") or 0.0)
        return out
    except Exception:
        return {}


# Debilitadores BLANDOS = brechas de CONFIRMACION resolubles (no evidencia en
# contra). Una superficie "anotada, no confirmada por HPA" se cierra con una IHC;
# no es lo mismo que un riesgo real (off-target / ubicuidad media). Por eso un lead
# debilitado SOLO por esto no debe caer del primer nivel.
_SOFT_WEAKENERS = {"surface_unconfirmed"}

# Multiplicador por especificidad APA (del modelo / diferencial).
_SPEC_WEIGHT = {"high": 1.0, "medium": 0.85, "low": 0.6, "negative": 0.2, "": 0.7}


def _verdict_weight(verdict: str, weakened_by: list[str]) -> float:
    """Peso de la refutacion. WEAKENED se desdobla: si solo hay brechas BLANDAS
    (resolubles) el peso es alto (cerca de superviviente); si hay un debilitador de
    RIESGO el peso baja mas."""
    if verdict == "SURVIVES-SCRUTINY":
        return 1.0
    if verdict == "LIKELY-FALSE":
        return 0.25            # refutada por prueba dura (no se descarta del todo)
    if verdict == "WEAKENED":
        only_soft = bool(weakened_by) and set(weakened_by).issubset(_SOFT_WEAKENERS)
        return 0.9 if only_soft else 0.7
    return 0.5


def _lead_priority(axis_score: float, verdict: str, surface: str,
                   apa_spec: str, weakened_by: Optional[list[str]] = None
                   ) -> tuple[float, str, str]:
    """Combina evidencia A FAVOR (co-expresion con el eje) con la supervivencia a la
    refutacion -> prioridad 0-100 para REVISION EXPERTA. NO es probabilidad de exito
    ni lab-readiness: es donde conviene gastar primero el experimento mas barato.
    """
    weakened_by = weakened_by or []
    vw = _verdict_weight(verdict, weakened_by)
    base = max(0.0, min(100.0, axis_score)) * vw
    base *= _SPEC_WEIGHT.get((apa_spec or "").lower(), 0.7)
    if (surface or "").lower() == "confirmed":
        base = min(100.0, base + 8.0)   # bonus pequeño por superficie confirmada
    score = round(max(0.0, min(100.0, base)), 1)

    if verdict == "LIKELY-FALSE" or score < 20:
        tier = "DEFER"
    elif score >= 40:
        tier = "LEAD-FOR-REVIEW"
    else:
        tier = "WATCH"
    why = (f"axis={axis_score:.0f} × refut[{verdict}={vw:.2f}] × "
           f"spec[{apa_spec or 'n/a'}] -> {score}. "
           "Prioridad para REVISION (no probabilidad de exito).")
    return score, tier, why


def _missing_for(c: dict) -> list[str]:
    """Deriva la evidencia externa faltante desde el veredicto adversarial."""
    missing: list[str] = []
    surface = (c.get("surface_evidence") or "").lower()
    consistency = (c.get("cross_dataset_consistency") or "").lower()
    killed = set(c.get("killed_by", []))
    weak = set(c.get("weakened_by", []))

    if surface != "confirmed":
        missing.append("surface_ihc")
    if "ubiquity_normal_adrenal" in killed or "ubiquity_normal_adrenal" in weak:
        missing.append("normal_adrenal_contrast")
    if consistency in ("not_available", "weak", "discordant"):
        missing.append("second_dataset")
    # La vía péptido-HLA siempre necesita demostrar presentación natural.
    missing.append("ms_immunopeptidomics")
    missing.append("hla_typing")
    # de-dup preservando orden
    seen, out = set(), []
    for m in missing:
        if m not in seen:
            seen.add(m)
            out.append(m)
    return out


def _first_question(c: dict, missing: list[str]) -> tuple[str, str, str]:
    """Elige la pregunta MÁS BARATA primero (orden de costo creciente)."""
    surface = (c.get("surface_evidence") or "").lower()
    if "second_dataset" in missing:
        # lo más barato: replicar en datos ya públicos
        return ("replication", FIRST_QUESTION["replication"], REVIEWER["replication"])
    if "normal_adrenal_contrast" in missing:
        return ("contrast", FIRST_QUESTION["contrast"], REVIEWER["contrast"])
    if surface != "confirmed":
        return ("surface", FIRST_QUESTION["surface"], REVIEWER["surface"])
    return ("presentation", FIRST_QUESTION["presentation"], REVIEWER["presentation"])


def triage(result: Optional[dict] = None) -> dict:
    """Devuelve {available, candidates} con fichas de preparación pre-wet-lab."""
    fal = result or _falsify()
    cands = fal.get("candidates", [])
    if not cands:
        return {"available": False,
                "reason": fal.get("reason", "Sin candidatos para triage."),
                "candidates": []}
    axis_scores = _coexpression_scores()
    rows = []
    for c in cands:
        verdict_in = c.get("falsification_verdict")
        gene_u = str(c.get("gene", "")).strip().upper()
        axis = axis_scores.get(gene_u, 0.0)
        lead_score, lead_tier, lead_why = _lead_priority(
            axis, verdict_in, c.get("surface_evidence", ""), c.get("apa_specificity", ""),
            c.get("weakened_by", []))
        # Evidencia computacional presente (lo que ya se midió).
        present = ["modelo APA-vs-normal (coef/dirección)",
                   "co-expresión con eje CYP11B2 (correlación)",
                   "pruebas de refutación adversariales aplicadas"]
        if (c.get("surface_evidence") or "").lower() == "confirmed":
            present.append("superficie CONFIRMADA (HPA)")
        missing_keys = _missing_for(c)
        missing = [EXTERNAL_EVIDENCE[k] for k in missing_keys]
        # readiness = completitud computacional (no lab). Parte de 100 y resta por
        # cada pieza de evidencia EXTERNA faltante (tope conceptual, nunca "ready").
        readiness = max(0.0, 100.0 - 18.0 * len(missing_keys))
        qkind, question, reviewer = _first_question(c, missing_keys)

        if verdict_in == "LIKELY-FALSE":
            verdict = "WEAK-DEFER"
            note = ("Refutada in silico: NO priorizar para wet-lab todavía; resolver "
                    "primero la prueba que la mata (ver evidence_missing).")
        else:
            verdict = "NEEDS-EXTERNAL-EVIDENCE"
            note = ("No refutada in silico, pero NO lab-ready: requiere la evidencia "
                    "externa listada antes de cualquier experimento caro.")

        rows.append({
            "gene": c.get("gene"),
            "incoming_verdict": verdict_in,
            "readiness_verdict": verdict,
            "lead_priority_score": lead_score,
            "lead_priority_tier": lead_tier,
            "lead_priority_why": lead_why,
            "axis_linkage_score": axis,
            "readiness_index": round(readiness, 1),
            "lab_ready": False,
            "evidence_present": present,
            "evidence_missing": missing,
            "evidence_missing_keys": missing_keys,
            "cheapest_first_question": question,
            "first_question_kind": qkind,
            "suggested_reviewer": reviewer,
            "note": note,
        })
    # Orden por PRIORIDAD para revision (lead score), no por veredicto solo.
    tier_order = {"LEAD-FOR-REVIEW": 0, "WATCH": 1, "DEFER": 2}
    rows.sort(key=lambda r: (tier_order.get(r["lead_priority_tier"], 9),
                             -r["lead_priority_score"], r["gene"]))
    return {"available": True, "candidates": rows,
            "external_evidence_catalog": EXTERNAL_EVIDENCE,
            "global_caveats": fal.get("global_caveats", [])}
