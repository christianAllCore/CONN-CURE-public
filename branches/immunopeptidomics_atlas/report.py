"""Report generation for the immunopeptidomics atlas branch."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .atlas_parser import load_atlas_ligands, load_candidates, write_csv
from .differential_signature import analyze_signature
from .score_engine import LANGUAGE_DISCLAIMER

HERE = Path(__file__).resolve().parent
EXAMPLES_DIR = HERE / "examples"
REPORTS_DIR = HERE / "reports"
SUMMARY_PATH = REPORTS_DIR / "signature_summary.json"


def run_example_analysis() -> dict[str, Any]:
    candidates = load_candidates(EXAMPLES_DIR / "synthetic_candidates.csv")
    atlas = load_atlas_ligands(EXAMPLES_DIR / "synthetic_atlas_ligands.csv")
    return analyze_signature(candidates, atlas)


def write_reports(analysis: dict[str, Any],
                  out_dir: str | Path = REPORTS_DIR) -> dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = {
        **analysis,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": LANGUAGE_DISCLAIMER,
    }
    json_path = out / "signature_summary.json"
    csv_path = out / "candidate_signature_table.csv"
    html_path = out / "atlas_match_report.html"
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                         encoding="utf-8")
    write_csv(csv_path, analysis.get("candidate_rows", []))
    html_path.write_text(_html_report(summary), encoding="utf-8")
    return {
        "json": str(json_path),
        "csv": str(csv_path),
        "html": str(html_path),
    }


def _html_report(summary: dict[str, Any]) -> str:
    rows = summary.get("candidate_rows", [])
    tr = []
    for row in rows:
        tr.append(
            "<tr>"
            f"<td>{row.get('candidate_id','')}</td>"
            f"<td>{row.get('hla_allele','')}</td>"
            f"<td>{row.get('source_gene','')}</td>"
            f"<td>{row.get('APA_DIFFERENTIAL_LIGANDOME_SIGNATURE_SCORE','')}</td>"
            f"<td>{row.get('safety_color','')}</td>"
            f"<td>{row.get('classification','')}</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>APA Differential Immunopeptidome Signature</title></head>
<body>
<h1>APA Differential Immunopeptidome Signature</h1>
<p>{LANGUAGE_DISCLAIMER}</p>
<p>Main data gap: {summary.get('main_data_gap','')}</p>
<table border="1" cellpadding="4" cellspacing="0">
<thead><tr><th>Candidate</th><th>HLA</th><th>Source gene</th><th>Score</th><th>Safety</th><th>Status</th></tr></thead>
<tbody>{''.join(tr)}</tbody>
</table>
</body></html>"""


def build_branch_status(summary_path: str | Path = SUMMARY_PATH) -> dict[str, Any]:
    p = Path(summary_path)
    if not p.exists():
        return {
            "status": "NOT_STARTED",
            "readiness_score": 0.0,
            "candidate_counts": {"generated": 0, "primary": 0, "reserve": 0,
                                 "documented": 0, "excluded": 0},
            "safety": {"green": 0, "amber": 0, "red": 0, "black": 0},
            "best_candidate": "",
            "main_blocker": "Atlas no cargado; la rama esta lista para correr.",
            "next_action": "Corre el analisis (boton 'Ejecutar pasos'), luego importa atlas publicos.",
            "evidence_completeness": 10.0,
            "validation_requirement": "APA immunopeptidomics evidence required.",
        }
    data = json.loads(p.read_text(encoding="utf-8"))
    rows = data.get("candidate_rows", [])
    counts = {"generated": len(rows), "primary": 0, "reserve": 0,
              "documented": len(rows), "excluded": 0}
    safety = {"green": 0, "amber": 0, "red": 0, "black": 0}
    for row in rows:
        color = str(row.get("safety_color", "GRAY")).lower()
        if color in safety:
            safety[color] += 1
        score = float(row.get("APA_DIFFERENTIAL_LIGANDOME_SIGNATURE_SCORE", 0) or 0)
        if score >= 75 and color == "green":
            counts["primary"] += 1
        elif color in {"red", "black"}:
            counts["excluded"] += 1
        else:
            counts["reserve"] += 1
    best = max(rows, key=lambda r: float(r.get("APA_DIFFERENTIAL_LIGANDOME_SIGNATURE_SCORE", 0) or 0),
               default={})
    best_score = float(best.get("APA_DIFFERENTIAL_LIGANDOME_SIGNATURE_SCORE", 0) or 0)
    return {
        "status": "DATA_AVAILABLE" if rows else "NOT_STARTED",
        "readiness_score": best_score,
        "candidate_counts": counts,
        "safety": safety,
        "best_candidate": best.get("candidate_id", ""),
        "main_blocker": data.get("main_data_gap") or "Requiere evidencia de inmunopeptidomica especifica de APA.",
        "next_action": data.get("next_action", ""),
        "last_change": data.get("generated_at", ""),
        "evidence_completeness": 35.0 if rows else 10.0,
        "validation_requirement": "Natural presentation in APA tissue requires immunopeptidomics evidence.",
    }


if __name__ == "__main__":
    paths = write_reports(run_example_analysis())
    print(json.dumps(paths, indent=2))
