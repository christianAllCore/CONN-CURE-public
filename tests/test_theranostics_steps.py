from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.theranostics import tune  # noqa: E402
from branches.theranostics.config import DEFAULTS  # noqa: E402
from branches.theranostics.safety import (  # noqa: E402
    _vital_off_target_gate, _normal_adrenal_window_gate,
)
from branches.theranostics.fetch_hpa import (  # noqa: E402
    parse_hpa_normal, parse_hpa_subcellular, build_real_targets,
)
from branches.theranostics.import_apa import import_apa, load_apa_levels  # noqa: E402
from branches.theranostics.target_discovery import (  # noqa: E402
    load_targets, is_surface_accessible,
)
from branches._common.safety_gate_base import GateStatus  # noqa: E402


def test_differential_window_gate():
    cfg = {"diff_window_high": 1.0, "diff_window_red": 0.0}
    # contraste claro APA>>normal -> ventana plausible
    assert _normal_adrenal_window_gate({"apa_vs_normal_log2": 2.7}, cfg).status == GateStatus.GREEN
    # contraste modesto -> incierto
    assert _normal_adrenal_window_gate({"apa_vs_normal_log2": 0.3}, cfg).status == GateStatus.AMBER
    # igual o mayor en normal -> sin ventana
    assert _normal_adrenal_window_gate({"apa_vs_normal_log2": -0.1}, cfg).status == GateStatus.RED
    # sin diferencial -> cae a logica absoluta (unknown => AMBER)
    assert _normal_adrenal_window_gate({"normal_adrenal_known": False}, cfg).status == GateStatus.AMBER


def test_intracellular_membrane_is_not_surface():
    # "membrane" sola no basta: las membranas intracelulares NO son accesibles.
    assert is_surface_accessible("Cell membrane") is True
    assert is_surface_accessible("Membrane") is True
    assert is_surface_accessible("Mitochondrion inner membrane") is False
    assert is_surface_accessible("Endoplasmic reticulum membrane") is False
    assert is_surface_accessible("Golgi apparatus membrane") is False

SEED = ROOT / "branches" / "theranostics" / "examples" / "literature_seed_targets.csv"


# --- Paso 2: tune / config -------------------------------------------------
def test_tune_apply_args_pure():
    cfg = tune.apply_args(["--tpm", "1,5,25", "--strict-vital", "on"])
    assert cfg["tpm_thresholds"] == [1.0, 5.0, 25.0]
    assert cfg["vital_organ_medium_is_red"] is True
    assert tune.apply_args(["--reset"]) == dict(DEFAULTS)


def test_strict_mode_escalates_medium_to_red():
    t = {"critical_organ_max": 2, "critical_organ_known": True}
    assert _vital_off_target_gate(t, {"vital_organ_medium_is_red": False}).status == GateStatus.AMBER
    assert _vital_off_target_gate(t, {"vital_organ_medium_is_red": True}).status == GateStatus.RED
    a = {"normal_adrenal_level": 2, "normal_adrenal_known": True}
    assert _normal_adrenal_window_gate(a, {"normal_adrenal_medium_is_red": False}).status == GateStatus.AMBER
    assert _normal_adrenal_window_gate(a, {"normal_adrenal_medium_is_red": True}).status == GateStatus.RED


# --- Paso 1: fetch_hpa (offline, zips falsos) ------------------------------
def _make_zip(path: Path, inner_name: str, text: str) -> None:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(inner_name, text)


def test_fetch_hpa_parse_and_build(tmp_path):
    normal_zip = tmp_path / "normal.zip"
    _make_zip(normal_zip, "normal_tissue.tsv",
              "Gene\tGene name\tTissue\tCell type\tLevel\tReliability\n"
              "ENSG1\tCXCR4\tadrenal gland\tglandular cells\tLow\tApproved\n"
              "ENSG1\tCXCR4\theart muscle\tmyocytes\tNot detected\tApproved\n"
              "ENSG2\tATP1A1\tadrenal gland\tglandular cells\tHigh\tApproved\n"
              "ENSG2\tATP1A1\theart muscle\tmyocytes\tHigh\tApproved\n")
    sub_zip = tmp_path / "sub.zip"
    _make_zip(sub_zip, "subcellular_location.tsv",
              "Gene\tGene name\tReliability\tMain location\n"
              "ENSG1\tCXCR4\tApproved\tPlasma membrane\n"
              "ENSG2\tATP1A1\tApproved\tPlasma membrane\n")

    normal = parse_hpa_normal(normal_zip, {"CXCR4", "ATP1A1"})
    assert normal["CXCR4"]["normal_adrenal_expression"] == "low"
    assert normal["CXCR4"]["heart_expression"] == "none"
    assert normal["ATP1A1"]["normal_adrenal_expression"] == "high"

    subloc = parse_hpa_subcellular(sub_zip, {"CXCR4", "ATP1A1"})
    assert subloc["CXCR4"] == "Plasma membrane"

    out = tmp_path / "real_targets.csv"
    build_real_targets(SEED, normal, subloc, out)
    rows = {r["gene"]: r for r in load_targets(out)}
    assert rows["CXCR4"]["normal_adrenal_known"] is True
    assert rows["CXCR4"]["normal_adrenal_level"] == 1     # low
    assert rows["CXCR4"]["surface_accessible"] is True    # Plasma membrane


# --- Paso 3: import_apa ----------------------------------------------------
def test_import_apa_updates_enrichment(tmp_path):
    apa = tmp_path / "apa.csv"
    apa.write_text("gene,apa_expression,apa_tpm\nCXCR4,high,\nGIPR,,80\n", encoding="utf-8")
    levels = load_apa_levels(apa)
    assert levels["CXCR4"] == "high"
    assert levels["GIPR"] == "high"   # 80 tpm -> high

    out = tmp_path / "real_targets.csv"
    rep = import_apa(apa, base_csv=SEED, out_csv=out)
    assert rep["rows_updated"] >= 2
    rows = {r["gene"]: r for r in load_targets(out)}
    assert rows["CXCR4"]["apa_level"] == 3   # high
