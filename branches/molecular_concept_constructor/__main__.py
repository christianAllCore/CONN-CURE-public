"""CLI: python -m branches.molecular_concept_constructor."""
from __future__ import annotations

import json
import sys

from .engine import write_reports


def main(argv: list[str]) -> int:
    out = write_reports()
    if "--json" in argv:
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    print("[molecular-constructor] abstract concept reports generated")
    print(f"[molecular-constructor] summary: {out['summary']}")
    print(f"[molecular-constructor] markdown: {out['markdown']}")
    print(f"[molecular-constructor] html: {out['html']}")
    print("[molecular-constructor] no structures, sequences, dose or synthesis were emitted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

