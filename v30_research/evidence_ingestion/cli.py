from __future__ import annotations

import argparse
import json

from .templates import create_templates
from .ingestor import ingest
from .candidate_expander import expand


def run_all() -> dict:
    templates = create_templates()
    evidence = ingest()
    expansion = expand()
    return {"templates": templates, "evidence": evidence, "expansion": expansion}


def main() -> int:
    parser = argparse.ArgumentParser(description="CONN-CURE v30.2 Evidence Ingestion / Candidate Expansion")
    parser.add_argument("--mode", default="all", choices=["templates", "ingest", "expand", "all"])
    args = parser.parse_args()

    if args.mode == "templates":
        result = create_templates()
    elif args.mode == "ingest":
        result = ingest()
    elif args.mode == "expand":
        result = expand()
    else:
        result = run_all()

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
