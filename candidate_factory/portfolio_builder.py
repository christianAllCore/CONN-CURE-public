from collections import Counter
from .common import PROJECT_ROOT, write_csv, write_json
from .schema import CANDIDATE_COLUMNS
from .data_registry import write_dataset_status
from .evidence_memory import init_memory, register_artifact
from .surface_target_factory import build_surface_candidates
from .theranostic_factory import build_theranostic_candidates
from .peptide_hla_factory import build_peptide_hla_candidates
from .safety_falsification_gate import falsify
from .report import build_markdown, DISCLAIMER

RESULTS = PROJECT_ROOT / "candidate_factory" / "results"
CSV_PATH = RESULTS / "candidate_registry.csv"
JSON_PATH = RESULTS / "candidate_portfolio.json"
MD_PATH = RESULTS / "candidate_portfolio.md"
DOC_REPORT = PROJECT_ROOT / "docs" / "V29_CANDIDATE_FACTORY_REPORT.md"

def build_portfolio():
    all_candidates = []
    all_candidates.extend(build_surface_candidates())
    all_candidates.extend(build_theranostic_candidates())
    all_candidates.extend(build_peptide_hla_candidates())
    return falsify(all_candidates)

def write_outputs(candidates):
    RESULTS.mkdir(parents=True, exist_ok=True)
    init_memory()
    dataset_status = write_dataset_status()
    rows = [c.normalize().to_row() for c in candidates]
    write_csv(CSV_PATH, rows, CANDIDATE_COLUMNS)
    counts = Counter(r["status"] for r in rows)
    by_modality = Counter(r["modality"] for r in rows)

    payload = {
        "schema_version": "v29.2",
        "disclaimer": DISCLAIMER,
        "automatic_lab_ready": 0,
        "counts": dict(counts),
        "by_modality": dict(by_modality),
        "dataset_status_path": "data_registry/dataset_status.json",
        "outputs": {
            "csv": str(CSV_PATH.relative_to(PROJECT_ROOT)),
            "json": str(JSON_PATH.relative_to(PROJECT_ROOT)),
            "markdown": str(MD_PATH.relative_to(PROJECT_ROOT)),
            "report": str(DOC_REPORT.relative_to(PROJECT_ROOT)),
        },
        "candidates": rows,
        "dataset_status": dataset_status,
    }

    write_json(JSON_PATH, payload)
    md = build_markdown(candidates)
    MD_PATH.write_text(md, encoding="utf-8")
    DOC_REPORT.parent.mkdir(parents=True, exist_ok=True)
    DOC_REPORT.write_text(md, encoding="utf-8")

    register_artifact(str(CSV_PATH.relative_to(PROJECT_ROOT)), "candidate_registry", "v29.2 consolidated CSV")
    register_artifact(str(JSON_PATH.relative_to(PROJECT_ROOT)), "candidate_portfolio", "v29.2 consolidated JSON")
    register_artifact(str(DOC_REPORT.relative_to(PROJECT_ROOT)), "report", "v29.2 markdown report")
    return payload

def main():
    candidates = build_portfolio()
    payload = write_outputs(candidates)
    print("=" * 72)
    print("CONN-CURE v29.2 Candidate Factory / Evidence Portfolio")
    print("=" * 72)
    print(payload["disclaimer"])
    print()
    print(f"Total consolidated: {len(payload['candidates'])}")
    print(f"Counts: {payload['counts']}")
    print(f"By modality: {payload['by_modality']}")
    print()
    print("Outputs:")
    for k, v in payload["outputs"].items():
        print(f"  {k}: {v}")
    print()
    print("Automatic LAB_READY: 0")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
