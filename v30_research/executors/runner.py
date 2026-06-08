from __future__ import annotations

import argparse
import json

from .common import RESULTS_DIR, now, write_json
from . import t01_atlas_surface_matrix
from . import t02_peptide_hla_expansion
from . import t03_surface_theranostic
from . import t04_mc2r_review
from . import t05_synthetic_binder_prereq
from . import t06_expert_packet


TASKS = {
    "T01": t01_atlas_surface_matrix.run,
    "T02": t02_peptide_hla_expansion.run,
    "T03": t03_surface_theranostic.run,
    "T04": t04_mc2r_review.run,
    "T05": t05_synthetic_binder_prereq.run,
    "T06": t06_expert_packet.run,
}


def run_task(task: str) -> dict:
    task = task.upper().replace("V30-", "")
    if task not in TASKS:
        raise ValueError(f"Unknown V30 executor task: {task}")
    return TASKS[task]()


def run_all() -> dict:
    results = []
    for task in ["T01", "T02", "T03", "T04", "T05", "T06"]:
        results.append(run_task(task))
    summary = {"generated_at": now(), "version": "v30.1", "executed": results}
    write_json(RESULTS_DIR / "v30_1_executor_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="CONN-CURE v30.1 Agent Executors")
    parser.add_argument("--task", default="all", help="T01, T02, T03, T04, T05, T06, or all")
    args = parser.parse_args()

    if args.task.lower() == "all":
        result = run_all()
    else:
        result = run_task(args.task)

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
