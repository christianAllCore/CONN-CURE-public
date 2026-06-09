"""dossier.py — Ficha de evidencia por candidato (evidence-debt ledger).

Por cada candidato declara: que evidencia EXISTE, que FALTA, que lo MATARIA, que
lo SUBIRIA, que experto deberia revisarlo y que archivo respalda la decision.
NO confidencial: sin secuencias, sin IC50, sin scores sensibles de outreach.
Lider: HTR4 (mejor hipotesis condicionada), MC2R (reserva), CYP11B2 (control).
"""
from __future__ import annotations
from pathlib import Path
from typing import Optional

from .validate import validate_candidates

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
OUT = REPORTS / "candidate_dossiers.md"

EXPERTS = ("Endocrinología adrenal (biología APA/ZG) + Nuclear medicine/radioquímica "
           "(viabilidad PET/teranóstica); para péptido-HLA: MS-inmunopeptidómica.")


def _ledger(c: dict) -> dict:
    spec, surf = c["apa_specificity"], c["surface_evidence"]
    offt, na = c["whole_body_offtarget_penalty"], c["normal_adrenal_penalty"]
    xdata = c["cross_dataset_consistency"]

    exists = [
        f"APA specificity = {spec} (coef modelo {c['model_coef']}, CV AUC ~0.90, "
        "leave-one-patient-out).",
        f"Superficie = {surf}; off-target cuerpo = {offt}; penal. adrenal normal = {na}.",
        f"Importancia en el modelo = {c['model_importance']}.",
    ]
    missing = [c["next_evidence_needed"]]
    kills = []
    if spec == "negative":
        kills.append("coeficiente NEGATIVO (baja en APA vs ZG/ZF) — ya descartado.")
    if offt == "high":
        kills.append("off-target ALTO en tejido crítico (corazón/CNS/riñón/hígado).")
    if surf == "no":
        kills.append("HPA/UniProt: INTRACELULAR — no accesible para radioligando de superficie.")
    kills.append("discordancia de dirección en un 2º dataset independiente.")
    kills.append("ausencia de presentación/proteína real en tejido APA (IHC/MS negativos).")
    raises = [
        "2º dataset APA independiente CONFIRMA la dirección (cross_dataset=confirmed).",
        "IHC/HPA confirma proteína en superficie de células APA.",
        "ligando/PET-tracer real, selectivo y radiomarcable (sin agonismo peligroso).",
    ]
    return {"exists": exists, "missing": missing, "kills": kills, "raises": raises}


def build_markdown(result: Optional[dict] = None) -> str:
    result = result or validate_candidates()
    cands = result["candidates"]
    order = {"EXPERT-REVIEW-READY": 0, "AMBER-HYPOTHESIS": 1,
             "GREEN-COMPUTATIONAL": 0, "RED": 2}
    cands = sorted(cands, key=lambda c: (order.get(c["final_status"], 3),
                                         -c["candidate_validation_score"]))
    L = ["# Fichas de candidatos — evidence-debt ledger", ""]
    L.append("> Señal in silico, hypothesis-generating. NO confidencial. NO valida "
             "para laboratorio. Cada candidato es una hipótesis priorizada para "
             "revisión experta, condicionada a evidencia externa.")
    L.append("")
    m = result.get("model", {})
    L.append(f"Modelo APA vs adrenal normal: {m.get('dataset')} · AUC CV "
             f"{m.get('cv_auc')} · pacientes {m.get('n_patients')}. Experto sugerido: "
             f"{EXPERTS}")
    L.append("")
    for c in cands:
        led = _ledger(c)
        L.append(f"## {c['gene']} — {c['final_status']} (score {c['candidate_validation_score']}/100)")
        L.append("**Evidencia que EXISTE (computacional):**")
        L += [f"- {x}" for x in led["exists"]]
        L.append("**Evidencia que FALTA:**")
        L += [f"- {x}" for x in led["missing"]]
        L.append("**Qué lo MATARÍA:**")
        L += [f"- {x}" for x in led["kills"]]
        L.append("**Qué lo SUBIRÍA:**")
        L += [f"- {x}" for x in led["raises"]]
        L.append(f"**Respaldo:** `branches/apa_predictive_model/reports/"
                 f"apa_model_candidate_validation.csv` · lab_ready=False.")
        L.append("")
    return "\n".join(L)


def write_dossiers(result: Optional[dict] = None) -> Path:
    REPORTS.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_markdown(result), encoding="utf-8")
    return OUT


def main() -> int:
    p = write_dossiers()
    print(f"[dossier] fichas por candidato -> {p}")
    print("[dossier] NO confidencial. Hipotesis para revision experta; nunca lab-ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
