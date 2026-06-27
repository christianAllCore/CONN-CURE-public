from __future__ import annotations

import json
import os
import shutil
import stat
import zipfile
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS = PROJECT_ROOT / "docs"
RESULTS = PROJECT_ROOT / "v30_research" / "results"
PACKAGE_DIR = PROJECT_ROOT / "v30_research" / "outreach_package" / "CONN_CURE_V30_1_2_EXPERT_REVIEW_PACKAGE"
ZIP_PATH = PROJECT_ROOT / "v30_research" / "outreach_package" / "CONN_CURE_V30_1_2_EXPERT_REVIEW_PACKAGE.zip"

FILES_TO_INCLUDE = [
    ("docs/V30_1_1_NON_CONFIDENTIAL_EXPERT_BRIEF_EN.md", "01_BRIEF_NON_CONFIDENTIAL_EN.md"),
    ("docs/V30_1_1_NON_CONFIDENTIAL_EXPERT_BRIEF_ES.md", "02_BRIEF_NO_CONFIDENCIAL_ES.md"),
    ("docs/V30_1_1_EMAIL_TEMPLATE_EN.md", "03_EMAIL_TEMPLATE_EN.md"),
    ("docs/V30_1_1_EMAIL_TEMPLATE_ES.md", "04_EMAIL_TEMPLATE_ES.md"),
    ("docs/V30_EXPERT_REVIEW_PACKET.md", "05_INTERNAL_EXPERT_REVIEW_PACKET_FULL.md"),
    ("docs/V30_1_AGENT_EXECUTORS.md", "06_AGENT_EXECUTORS_README.md"),
    ("docs/V30_SAFETY_BOUNDARIES.md", "07_SAFETY_BOUNDARIES.md"),
]

README = """# CONN-CURE v30.1.2 - Expert Review Outreach Package

This package is non-confidential and review-only.

## Purpose

To request expert falsification/guidance on a small set of AMBER computational hypotheses related to primary aldosteronism / aldosterone-producing adenoma (APA).

## What this package is NOT

- Not a clinical recommendation.
- Not a treatment proposal.
- Not a lab-ready or synthesis-ready candidate list.
- Not evidence of safety or efficacy.
- Not a request for human use or self-experimentation.

## Suggested usage

1. Read `01_BRIEF_NON_CONFIDENTIAL_EN.md`.
2. Use `03_EMAIL_TEMPLATE_EN.md` as the first-contact email.
3. Share the full internal packet only if the expert asks for details.
4. Do not include passwords, private links, unpublished sequences, or confidential IP.

## Recommended first-contact positioning

Lead with peptide-HLA / tissue-evidence questions, not MC2R. MC2R is included only as a high-risk control case due to ACTH receptor biology.

## Desired expert answer

A short answer is enough:
- keep as AMBER,
- discard,
- needs tissue/protein evidence,
- needs immunopeptidomics/MS,
- biologically implausible,
- wrong modality,
- needs endocrine/pharmacology review.
"""


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")



def _on_rm_error(func, path, exc_info):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        raise


def _safe_prepare_package_dir() -> None:
    # Windows can lock this folder if Explorer/preview pane is open.
    # Keep the folder and overwrite expected files instead of aborting.
    if PACKAGE_DIR.exists():
        try:
            shutil.rmtree(PACKAGE_DIR, onerror=_on_rm_error)
        except PermissionError:
            pass
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)


def ensure_source_files() -> None:
    missing = []
    for src, _dst in FILES_TO_INCLUDE:
        if not (PROJECT_ROOT / src).exists():
            missing.append(src)
    if missing:
        raise RuntimeError(
            "Missing required files. Run v30.1 and v30.1.1 first. Missing: "
            + ", ".join(missing)
        )


def build_package() -> dict:
    ensure_source_files()

    _safe_prepare_package_dir()

    included = []
    for src, dst in FILES_TO_INCLUDE:
        src_path = PROJECT_ROOT / src
        dst_path = PACKAGE_DIR / dst
        shutil.copy2(src_path, dst_path)
        included.append(str(dst_path.relative_to(PROJECT_ROOT)))

    readme_path = PACKAGE_DIR / "README_PACKAGE.md"
    readme_path.write_text(README, encoding="utf-8")
    included.insert(0, str(readme_path.relative_to(PROJECT_ROOT)))

    manifest = {
        "generated_at": now(),
        "package": "CONN_CURE_V30_1_2_EXPERT_REVIEW_PACKAGE",
        "confidentiality": "non-confidential review-only package",
        "not_lab_ready": True,
        "not_clinical": True,
        "not_treatment_recommendation": True,
        "files": included,
    }
    manifest_path = PACKAGE_DIR / "MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    included.append(str(manifest_path.relative_to(PROJECT_ROOT)))

    try:
        if ZIP_PATH.exists():
            ZIP_PATH.unlink()
        zip_target = ZIP_PATH
    except PermissionError:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_target = ZIP_PATH.with_name(f"{ZIP_PATH.stem}_{stamp}{ZIP_PATH.suffix}")
    with zipfile.ZipFile(zip_target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in PACKAGE_DIR.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(PACKAGE_DIR.parent))

    summary_path = RESULTS / "v30_1_2_outreach_package_summary.json"
    RESULTS.mkdir(parents=True, exist_ok=True)
    summary = {
        **manifest,
        "folder": str(PACKAGE_DIR.relative_to(PROJECT_ROOT)),
        "zip": str(zip_target.relative_to(PROJECT_ROOT)),
    }
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> int:
    summary = build_package()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
