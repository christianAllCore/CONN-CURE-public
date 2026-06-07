from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = [
    "candidate_factory/__init__.py",
    "candidate_factory/portfolio_builder.py",
    "candidate_factory/surface_target_factory.py",
    "candidate_factory/theranostic_factory.py",
    "candidate_factory/peptide_hla_factory.py",
    "candidate_factory/evidence_memory.py",
    "data_registry/datasets.json",
    "gui/candidate_factory_panel.py",
    "CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py",
    "run_v29_2_all.bat",
]

def main():
    missing = [rel for rel in REQUIRED if not (ROOT / rel).exists()]
    if missing:
        print("Faltan archivos:")
        for m in missing:
            print(f"  - {m}")
        return 1
    print("OK: archivos v29.2 instalados.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
