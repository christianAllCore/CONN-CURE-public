"""dimension5_adrenal.py — DIMENSION 5: proteina in-situ adrenal (Gomez-Sanchez).

Por que existe: GTEx/GSE64957 son RNA en BULK (toda la glandula triturada). La
zona glomerulosa (donde se produce aldosterona) es ~15% de la corteza, asi que un
gen glomerulo-especifico se DILUYE y aparece "bajo" en bulk -> falsos ganadores.
La Dimension 5 aporta PROTEINA in-situ por zona (IHC) + fraccion CYP11B2+, que es
el fondo adrenal REAL. Cuando se importa, el motor usa `glomerulosa_protein` como
fondo (normal_adrenal_level_effective) en vez del RNA bulk.

Estado: ESQUELETO listo. Los datos reales deben venir de Gomez-Sanchez / biobanco
adrenal. Sin esos datos el motor sigue usando bulk (y lo marca como tal).

Uso:
  python -m branches.theranostics.dimension5_adrenal --template   # crea plantilla
  python -m branches.theranostics.dimension5_adrenal mi_dim5.csv  # importa + regenera
"""
from __future__ import annotations
import csv
import sys
from pathlib import Path

from .atlas_importer import TARGET_COLUMNS
from .report import analyze, write_reports

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
SEED_TARGETS = EXAMPLES / "literature_seed_targets.csv"
SEED_LIGANDS = EXAMPLES / "literature_seed_ligands.csv"
REAL_TARGETS = EXAMPLES / "real_targets.csv"
TEMPLATE = EXAMPLES / "dimension5_template.csv"

DIM5_COLUMNS = ["gene", "glomerulosa_protein", "fasciculata_protein",
                "apa_protein", "cyp11b2_pos_fraction", "apa_subtype",
                "peptide_ms_observed", "hla_typing", "source"]

# Que aportaria el dato de Gomez-Sanchez / biobanco (documentacion, no afirmacion).
GOMEZ_SANCHEZ_SCHEMA = {
    "glomerulosa_protein": "Nivel proteico in-situ (IHC) del blanco en zona glomerulosa normal.",
    "fasciculata_protein": "Idem en zona fasciculata (productora de cortisol).",
    "apa_protein": "Nivel proteico en el adenoma (APA / CYP11B2+).",
    "cyp11b2_pos_fraction": "Fraccion de celulas CYP11B2+ en la muestra (0-1).",
    "apa_subtype": "Subtipo/mutacion (KCNJ5, CACNA1D, ATP1A1, ATP2B3...) si se conoce.",
    "peptide_ms_observed": "Para peptide-HLA: si el peptido se observo por MS (yes/no).",
    "hla_typing": "Tipado HLA de la muestra si aplica (clase I).",
    "note": ("Rompe la dilucion del RNA bulk. Un gen glomerulo-especifico con "
             "proteina alta en glomerulosa NO tiene ventana segura aunque el bulk "
             "diga 'low'. Hasta tener estos datos, el fondo es RNA bulk."),
}


def write_template(path: str | Path = TEMPLATE) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DIM5_COLUMNS)
        w.writerow(["CYP11B2", "high", "low", "high", "0.8", "", "no", "",
                    "EJEMPLO - reemplazar con dato real Gomez-Sanchez/biobanco"])
        w.writerow(["MC2R", "high", "high", "high", "", "", "no", "",
                    "EJEMPLO - ACTH-R alto en toda la corteza (sin ventana)"])
        w.writerow(["CACNA1D", "high", "low", "high", "", "CACNA1D", "no", "",
                    "EJEMPLO - glomerulo-especifico: bulk lo diluye"])
    return p


def load_dimension5(csv_path: str | Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with Path(csv_path).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            gene = str(row.get("gene", "") or "").strip().upper()
            if gene:
                out[gene] = {k: (row.get(k, "") or "").strip() for k in DIM5_COLUMNS}
    return out


def apply_dimension5(dim5_csv: str | Path,
                     base_csv: str | Path | None = None,
                     out_csv: str | Path = REAL_TARGETS) -> dict:
    base = Path(base_csv) if base_csv else (REAL_TARGETS if REAL_TARGETS.exists() else SEED_TARGETS)
    with base.open(encoding="utf-8", newline="") as f:
        rows = [dict(r) for r in csv.DictReader(f)]
    dim5 = load_dimension5(dim5_csv)
    updated = 0
    for row in rows:
        g = str(row.get("gene", "")).strip().upper()
        d = dim5.get(g)
        if d and (d.get("glomerulosa_protein") or d.get("cyp11b2_pos_fraction")):
            row["glomerulosa_protein"] = d.get("glomerulosa_protein", "")
            row["cyp11b2_pos_fraction"] = d.get("cyp11b2_pos_fraction", "")
            row["in_situ_available"] = "yes"
            updated += 1
    out = Path(out_csv)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({c: row.get(c, "") for c in TARGET_COLUMNS})
    return {"out_csv": str(out), "base": str(base), "rows_updated": updated}


def main(argv: list[str]) -> int:
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    if argv[0] == "--template":
        p = write_template()
        print(f"[dim5] plantilla creada: {p}")
        print("[dim5] llenala con datos in-situ (Gomez-Sanchez) y corre: "
              "python -m branches.theranostics.dimension5_adrenal <ese.csv>")
        return 0
    rep = apply_dimension5(argv[0])
    print(f"[dim5] {rep['rows_updated']} blancos con proteina in-situ "
          f"(base: {Path(rep['base']).name}). El fondo adrenal ahora usa proteina, "
          "no RNA bulk.")
    paths = write_reports(analyze(REAL_TARGETS, SEED_LIGANDS))
    print(f"[dim5] cartera regenerada:\n  {paths['csv']}")
    print("[dim5] OK. En la GUI: 'Actualizar mapa'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
