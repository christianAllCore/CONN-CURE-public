"""CLI: python -m branches.aggressive_hypothesis_search."""
from __future__ import annotations

import json
import sys

from .planner import write_reports


def main(argv: list[str]) -> int:
    out = write_reports()
    if "--json" in argv:
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    print("[aggressive-search] opt-in hypothesis search report generated")
    print(f"[aggressive-search] summary: {out['summary']}")
    print(f"[aggressive-search] markdown: {out['markdown']}")
    print(f"[aggressive-search] html: {out['html']}")
    print("[aggressive-search] no gates, scores, or lab-ready flags were changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
