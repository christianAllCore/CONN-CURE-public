from pathlib import Path
import json
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
PORTFOLIO = ROOT / "candidate_factory" / "results" / "candidate_portfolio.json"
STATUS = ROOT / "dynamic_map" / "dynamic_status.json"

def main():
    if not PORTFOLIO.exists():
        print("Falta candidate_factory/results/candidate_portfolio.json")
        print("Ejecuta primero: python -m candidate_factory.portfolio_builder")
        return 1
    if not STATUS.exists():
        print("Falta dynamic_map/dynamic_status.json")
        print("Ejecuta primero: python -m dynamic_map.status_builder")
        return 1

    portfolio = json.loads(PORTFOLIO.read_text(encoding="utf-8"))
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    candidates = portfolio.get("candidates", [])
    counts = Counter(c.get("status", "") for c in candidates)

    mc2r_items = [
        c for c in candidates
        if str(c.get("gene", "")).strip().upper() == "MC2R"
    ]

    status["v29_candidate_factory"] = {
        "available": True,
        "version": "v29.3",
        "automatic_lab_ready": 0,
        "counts": dict(counts),
        "report": "docs/V29_CANDIDATE_FACTORY_REPORT.md",
        "portfolio": "candidate_factory/results/candidate_portfolio.json",
        "functional_risk_gate": {
            "MC2R": {
                "applied": bool(mc2r_items),
                "expected_status": "AMBER_HYPOTHESIS",
                "reason": "MC2R/ACTH adrenal steroidogenesis functional risk unresolved."
            }
        },
        "interpretation": (
            "Portfolio contains computational hypotheses only. "
            "GREEN_COMPUTATIONAL is not lab-ready. "
            "MC2R is downgraded to AMBER until functional endocrine risk is resolved."
        )
    }

    lab = status.setdefault("laboratory_ready_portfolio", {})
    lab["v29_candidate_factory"] = {
        "generated": len(candidates),
        "primary": 0,
        "reserve": counts.get("GREEN_COMPUTATIONAL", 0) + counts.get("AMBER_HYPOTHESIS", 0),
        "documented": len(candidates),
        "excluded": counts.get("RED", 0),
        "lab_ready": 0
    }

    status["most_critical_blocker"] = (
        "v29.3 portfolio generated; MC2R functional endocrine risk gate applied. "
        "Review RED/AMBER/GREEN_COMPUTATIONAL only. No automatic lab-ready candidate exists."
    )
    status["next_cycle_objective"] = (
        "Review docs/V29_CANDIDATE_FACTORY_REPORT.md and docs/V29_3_MC2R_FUNCTIONAL_RISK_GATE.md; "
        "refresh datasets if needed; then rerun python -m candidate_factory.portfolio_builder."
    )

    STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    print("OK: dynamic_status.json actualizado con bloque v29.3.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
