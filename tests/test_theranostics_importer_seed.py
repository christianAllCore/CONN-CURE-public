from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.theranostics.report import run_literature_seed_analysis  # noqa: E402
from branches.theranostics.atlas_importer import (  # noqa: E402
    numeric_to_level, import_targets,
)
from branches.theranostics.target_discovery import load_targets  # noqa: E402
from branches.theranostics.safety import evaluate_target_safety  # noqa: E402

SEED = ROOT / "branches" / "theranostics" / "examples" / "literature_seed_targets.csv"


def _by(a):
    return {r["gene"]: r for r in a["candidate_rows"]}


def test_seed_runs_and_has_no_false_green():
    a = run_literature_seed_analysis()
    assert a["portfolio"]["generated"] == 12
    # Sin seguridad verificada, NADA debe quedar GREEN ni primario.
    assert a["portfolio"]["primary"] == 0
    assert all(r["safety_color"] != "GREEN" for r in a["candidate_rows"])


def test_seed_known_risks_are_red():
    by = _by(run_literature_seed_analysis())
    assert by["ATP1A1"]["safety_color"] == "RED"      # ubicuo
    assert by["CYP11B2"]["safety_color"] == "RED"     # CYP11B1/cortisol
    assert by["CYP11B2"]["surface_accessible"] is False  # intracelular (mito)
    assert by["CACNA1D"]["safety_color"] == "RED"     # corazon/SNC (seed)


def test_seed_cxcr4_blocked_on_verification():
    t = _by(run_literature_seed_analysis())["CXCR4"]
    assert t["safety_color"] == "AMBER"
    assert ("verificada" in t["main_blocker"].lower()
            or "hpa" in t["main_blocker"].lower())


def test_numeric_to_level():
    assert numeric_to_level(0.2) == "none"
    assert numeric_to_level(5) == "low"
    assert numeric_to_level(30) == "medium"
    assert numeric_to_level(120) == "high"
    assert numeric_to_level("NA") == "unknown"


def test_importer_fills_safety_and_can_clear_window(tmp_path):
    expr = tmp_path / "gtex_like.tsv"
    expr.write_text(
        "Gene\tAdrenal Gland\tHeart - Left Ventricle\tKidney - Cortex\tLiver\tBrain - Cortex\n"
        "CXCR4\t2\t1\t1\t0\t1\n"
        "ATP1A1\t80\t90\t75\t60\t85\n",
        encoding="utf-8",
    )
    out = tmp_path / "imported_targets.csv"
    rep = import_targets(SEED, expr, out, gene_col="Gene")
    assert rep["genes_matched"] >= 2

    rows = {r["gene"]: r for r in load_targets(out)}
    assert rows["CXCR4"]["normal_adrenal_known"] is True
    assert rows["CXCR4"]["normal_adrenal_level"] == 1   # 2 nTPM -> low
    assert rows["ATP1A1"]["normal_adrenal_level"] == 3  # 80 -> high

    # Tras importar, la ventana de CXCR4 ya está verificada (no "no verificada").
    _, results = evaluate_target_safety(rows["CXCR4"])
    naw = next(r for r in results if r.gate_name == "normal_adrenal_window")
    assert "no verificada" not in naw.reason.lower()
