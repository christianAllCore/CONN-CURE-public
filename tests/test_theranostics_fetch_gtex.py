from __future__ import annotations

import gzip
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from branches.theranostics.fetch_gtex import parse_gct, gct_to_matrix  # noqa: E402
from branches.theranostics.atlas_importer import import_targets  # noqa: E402
from branches.theranostics.target_discovery import load_targets  # noqa: E402

SEED = ROOT / "branches" / "theranostics" / "examples" / "literature_seed_targets.csv"

FAKE_GCT = (
    "#1.2\n"
    "3\t6\n"
    "Name\tDescription\tAdrenal Gland\tHeart - Left Ventricle\t"
    "Heart - Atrial Appendage\tKidney - Cortex\tLiver\tBrain - Cortex\n"
    "ENSG1\tCXCR4\t2\t1\t1\t1\t0\t1\n"
    "ENSG2\tATP1A1\t80\t30\t90\t75\t60\t85\n"
    "ENSG3\tFOO\t5\t5\t5\t5\t5\t5\n"
)


def test_parse_gct_filters_and_reads_tissues():
    tissues, rows = parse_gct(FAKE_GCT.splitlines(), genes={"CXCR4", "ATP1A1"})
    assert tissues[0] == "Adrenal Gland"
    syms = {s for s, _ in rows}
    assert syms == {"CXCR4", "ATP1A1"}   # FOO filtrado


def test_gct_to_matrix_handles_gzip(tmp_path):
    gz = tmp_path / "fake.gct.gz"
    with gzip.open(gz, "wt", encoding="utf-8") as f:
        f.write(FAKE_GCT)
    out, n = gct_to_matrix(gz, tmp_path / "m.tsv", genes={"CXCR4", "ATP1A1"})
    assert n == 2
    assert Path(out).exists()


def test_end_to_end_import_clears_and_flags(tmp_path):
    # fake .gct -> matrix -> import sobre la semilla -> niveles correctos
    gct = tmp_path / "g.gct"
    gct.write_text(FAKE_GCT, encoding="utf-8")
    matrix, _ = gct_to_matrix(gct, tmp_path / "m.tsv",
                              genes={"CXCR4", "ATP1A1"})
    out = tmp_path / "real_targets.csv"
    import_targets(SEED, matrix, out, gene_col="Gene")
    rows = {r["gene"]: r for r in load_targets(out)}
    # CXCR4: adrenal 2->low (conocido); órganos bajos -> ventana verificable
    assert rows["CXCR4"]["normal_adrenal_known"] is True
    assert rows["CXCR4"]["normal_adrenal_level"] == 1
    # ATP1A1: heart = max(30,90)=high (peor subregión) -> off-target conocido alto
    assert rows["ATP1A1"]["critical_organ_known"] is True
    assert rows["ATP1A1"]["critical_organ_max"] == 3
