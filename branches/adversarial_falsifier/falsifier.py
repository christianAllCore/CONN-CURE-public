"""falsifier.py — Pruebas de refutación por candidato.

Reusa `branches.apa_predictive_model.validate.validate_candidates`, que ya calcula
por gen: especificidad APA, penalización adrenal normal, off-target whole-body,
evidencia de superficie y consistencia cross-dataset. Aquí NO se recalcula ciencia:
se REENCUADRA como un set de pruebas de falsación con veredicto.

Cada prueba devuelve uno de: 'triggered' (la mata), 'weakens' (la debilita),
'passed' (no la mata), 'unknown' (sin datos). El veredicto agrega:
  LIKELY-FALSE        — alguna prueba dura disparada
  WEAKENED            — sólo debilitadores
  SURVIVES-SCRUTINY   — ninguna prueba la mata ni la debilita de forma dura
NUNCA lab-ready: sobrevivir al escrutinio ≠ validado en laboratorio.
"""
from __future__ import annotations
from typing import Optional


# --- definición declarativa de las pruebas de refutación -------------------
# Cada prueba: (id, descripción, qué evidencia la resolvería)
FALSIFICATION_TESTS = [
    ("ubiquity_normal_adrenal",
     "¿Se expresa también ALTO en adrenal normal? (sin ventana de contraste)",
     "Contraste real APA vs adrenal normal por IHC/PET o proteína in-situ por zona."),
    ("vital_organ_offtarget",
     "¿Se expresa ALTO en órgano vital (corazón/riñón/hígado/CNS)? (riesgo off-target)",
     "Mapa de expresión whole-body confirmado (GTEx/HPA proteína)."),
    ("not_surface_accessible",
     "¿Es INTRACELULAR? (inaccesible a modalidades de superficie)",
     "IHC/proteómica de superficie en tejido APA."),
    ("not_apa_specific",
     "¿BAJA en APA respecto a adrenal normal? (dirección equivocada)",
     "2do dataset APA-vs-normal independiente que confirme la dirección."),
    ("single_dataset_fragility",
     "¿La señal depende de UN solo dataset? (posible artefacto)",
     "Réplica en un 2do dataset APA independiente."),
    ("surface_unconfirmed",
     "¿La superficie es sólo ANOTADA (no confirmada por HPA)?",
     "Confirmación de membrana plasmática por HPA/IHC."),
]


def _load_validated(model: Optional[dict] = None) -> list[dict]:
    from branches.apa_predictive_model.validate import validate_candidates
    return validate_candidates(model=model).get("candidates", [])


def _eval_tests(c: dict) -> list[dict]:
    na = c.get("normal_adrenal_penalty")
    offt = c.get("whole_body_offtarget_penalty")
    surface = c.get("surface_evidence")
    apa_spec = c.get("apa_specificity")
    consistency = c.get("cross_dataset_consistency")

    # 'single_dataset_fragility': si NO hay 2do dataset (not_available/weak) la
    # limitacion es del dataset ENTERO y afecta a TODOS por igual -> es un caveat
    # GLOBAL, no un golpe por candidato (si no, aplana el ranking y nadie sobrevive).
    # Solo una DISCORDANCIA real entre datasets (discordant) refuta a un candidato
    # concreto. 'caveat' se muestra pero NO cambia el veredicto.
    results = {
        "ubiquity_normal_adrenal":
            "triggered" if na == "high" else ("weakens" if na == "medium" else "passed"),
        "vital_organ_offtarget":
            "triggered" if offt == "high" else ("weakens" if offt == "medium" else "passed"),
        "not_surface_accessible":
            "triggered" if surface == "no" else "passed",
        "not_apa_specific":
            "triggered" if apa_spec == "negative" else "passed",
        "single_dataset_fragility":
            ("triggered" if consistency == "discordant"
             else "caveat" if consistency in ("not_available", "weak")
             else "passed"),
        "surface_unconfirmed":
            "weakens" if surface in ("annotated", "unknown") else "passed",
    }
    out = []
    for tid, desc, resolves in FALSIFICATION_TESTS:
        out.append({
            "test_id": tid,
            "description": desc,
            "result": results.get(tid, "unknown"),
            "resolved_by": resolves,
        })
    return out


def _verdict(tests: list[dict]) -> str:
    # 'caveat' (limitacion global, p.ej. sin 2do dataset) NO cambia el veredicto.
    states = [t["result"] for t in tests]
    if any(s == "triggered" for s in states):
        return "LIKELY-FALSE"
    if any(s == "weakens" for s in states):
        return "WEAKENED"
    return "SURVIVES-SCRUTINY"


def falsify(model: Optional[dict] = None) -> dict:
    """Devuelve {available, candidates} con el set de pruebas + veredicto por gen."""
    cands = _load_validated(model=model)
    if not cands:
        return {"available": False,
                "reason": "Sin candidatos validados (real_targets.csv / modelo APA).",
                "candidates": []}
    rows = []
    global_caveats: set[str] = set()
    for c in cands:
        tests = _eval_tests(c)
        verdict = _verdict(tests)
        killed_by = [t["test_id"] for t in tests if t["result"] == "triggered"]
        weakened_by = [t["test_id"] for t in tests if t["result"] == "weakens"]
        caveats = [t["test_id"] for t in tests if t["result"] == "caveat"]
        for t in tests:
            if t["result"] == "caveat":
                global_caveats.add(t["resolved_by"])
        # Pendiente para resolver: pruebas no superadas + caveats globales.
        outstanding = sorted({t["resolved_by"] for t in tests
                              if t["result"] in ("triggered", "weakens", "caveat", "unknown")})
        rows.append({
            "gene": c.get("gene"),
            "falsification_verdict": verdict,
            "killed_by": killed_by,
            "weakened_by": weakened_by,
            "global_caveats": caveats,
            "surface_evidence": c.get("surface_evidence"),
            "apa_specificity": c.get("apa_specificity"),
            "cross_dataset_consistency": c.get("cross_dataset_consistency"),
            "tests": tests,
            "evidence_to_settle": outstanding,
            "lab_ready": False,
            "note": ("Sobrevivir al escrutinio computacional NO es validación de "
                     "laboratorio; sólo significa que aún no fue refutada in silico."),
        })
    order = {"SURVIVES-SCRUTINY": 0, "WEAKENED": 1, "LIKELY-FALSE": 2}
    rows.sort(key=lambda r: (order.get(r["falsification_verdict"], 9), r["gene"]))
    return {"available": True, "candidates": rows,
            "global_caveats": sorted(global_caveats)}
