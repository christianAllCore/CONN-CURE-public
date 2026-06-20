"""engine.py — Evidencia de literatura desde fuentes ABIERTAS (gratis, legal).

Fuentes (sin clave, sin paywall):
  - Europe PMC REST  (https://www.ebi.ac.uk/europepmc/webservices/rest/search)
  - OpenAlex         (https://api.openalex.org/works)

Por candidato registra hitCount + top referencias (título, año, id). NO interpreta,
NO valida, NO filtra por "calidad" (no suprime literatura válida). Opt-in online; sin
red degrada a OFFLINE-NEEDS-QUERY. Estado máximo: revisión por experto.
"""
from __future__ import annotations
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from branches.report_i18n import L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs"
REPORTS = HERE / "reports"
SUMMARY_JSON = REPORTS / "literature_evidence.json"

EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
OPENALEX = "https://api.openalex.org/works"
DISEASE_TERMS = ('("primary aldosteronism" OR "aldosterone-producing adenoma" OR '
                 '"Conn syndrome" OR "Conn\'s syndrome")')
TIMEOUT = 8

DISCLAIMER = dict(
    es=("Disponibilidad de literatura pública (gratis/legal: Europe PMC, OpenAlex). NO "
        "interpreta, NO valida, NO filtra ni suprime literatura válida. Estado máximo: "
        "revisión por experto."),
    en=("Public-literature availability (free/legal: Europe PMC, OpenAlex). Does NOT "
        "interpret, NOT validate, NOT filter or suppress valid literature. Maximum "
        "status: expert review."))


def _online_enabled(force: bool) -> bool:
    return bool(force or os.environ.get("CONN_CURE_ONLINE"))


def _get_json(url: str) -> dict | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "CONN-CURE/literature (open-science)"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def _europepmc(gene: str) -> dict | None:
    q = f'{gene} AND {DISEASE_TERMS}'
    url = f"{EUROPE_PMC}?{urllib.parse.urlencode({'query': q, 'format': 'json', 'pageSize': 5, 'resultType': 'lite'})}"
    data = _get_json(url)
    if not data:
        return None
    res = data.get("resultList", {}).get("result", [])
    refs = [{"id": r.get("id"), "source": r.get("source"), "year": r.get("pubYear"),
             "title": r.get("title")} for r in res[:5]]
    return {"hit_count": int(data.get("hitCount", 0)), "top": refs}


def _openalex(gene: str) -> dict | None:
    q = f'{gene} {DISEASE_TERMS}'
    url = f"{OPENALEX}?{urllib.parse.urlencode({'search': q, 'per-page': 3})}"
    data = _get_json(url)
    if not data:
        return None
    res = data.get("results", [])
    refs = [{"id": w.get("id"), "year": w.get("publication_year"),
             "title": w.get("display_name")} for w in res[:3]]
    return {"hit_count": int(data.get("meta", {}).get("count", 0)), "top": refs}


def query_gene(gene: str, online: bool = False) -> dict:
    """Evidencia de literatura para un gen. Offline -> estado OFFLINE-NEEDS-QUERY."""
    if not _online_enabled(online):
        return {"gene": gene, "status": "OFFLINE-NEEDS-QUERY",
                "europepmc": None, "openalex": None,
                "note": L("correr con --online o CONN_CURE_ONLINE=1 para consultar",
                          "run with --online or CONN_CURE_ONLINE=1 to query")}
    epmc = _europepmc(gene)
    oa = _openalex(gene)
    if epmc is None and oa is None:
        return {"gene": gene, "status": "QUERY-FAILED-OR-NO-NETWORK",
                "europepmc": None, "openalex": None}
    total = (epmc or {}).get("hit_count", 0) + (oa or {}).get("hit_count", 0)
    status = "HAS-LITERATURE" if total > 0 else "NO-PUBLIC-HITS"
    return {"gene": gene, "status": status, "total_hits": total,
            "europepmc": epmc, "openalex": oa}


def _candidate_genes() -> list[str]:
    try:
        from branches.apa_predictive_model.validate import validate_candidates
        return [c["gene"] for c in validate_candidates()["candidates"]]
    except Exception:
        return ["HTR4", "MC2R", "CYP11B2", "KCNJ5", "CACNA1D"]


def build_rows(online: bool = False) -> list[dict]:
    return [query_gene(g, online=online) for g in _candidate_genes()]


def build_summary(online: bool = False) -> dict:
    rows = build_rows(online=online)
    return {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "disclaimer": L(DISCLAIMER["es"], DISCLAIMER["en"]),
        "online": _online_enabled(online),
        "sources": ["Europe PMC", "OpenAlex"],
        "candidates": rows,
    }


def build_markdown(summary: dict) -> str:
    out = [L("# EVIDENCIA DE LITERATURA (fuentes abiertas)",
             "# LITERATURE EVIDENCE (open sources)"), "",
           f"> {summary['disclaimer']}", "",
           f"{L('Generado', 'Generated')}: {summary['generated']} · "
           f"{L('online', 'online')}={summary['online']} · "
           f"{L('fuentes', 'sources')}: {', '.join(summary['sources'])}", ""]
    if not summary["online"]:
        out.append(L("> OFFLINE: correr `python -m branches.literature_evidence --online` "
                     "para consultar Europe PMC + OpenAlex (gratis, sin clave).",
                     "> OFFLINE: run `python -m branches.literature_evidence --online` to "
                     "query Europe PMC + OpenAlex (free, no key)."))
        out.append("")
    out.append("| " + " | ".join([L("Candidato", "Candidate"), L("Estado", "Status"),
                                   L("Hits totales", "Total hits"),
                                   L("Referencias principales", "Top references")]) + " |")
    out.append("|---|---|---|---|")
    for r in summary["candidates"]:
        top = (r.get("europepmc") or {}).get("top", []) if r.get("europepmc") else []
        refs = "; ".join(f"{t.get('title','')[:60]} ({t.get('year','')})" for t in top[:3]) or "—"
        out.append(f"| {r['gene']} | {r['status']} | {r.get('total_hits','—')} | {refs} |")
    return "\n".join(out)


def write_reports(online: bool = False) -> dict:
    summary = build_summary(online=online)
    REPORTS.mkdir(parents=True, exist_ok=True)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "LITERATURE_EVIDENCE.md").write_text(build_markdown(summary), encoding="utf-8")
    return {"summary": str(SUMMARY_JSON), "rows": len(summary["candidates"]),
            "online": summary["online"]}


def main(argv: list[str] | None = None) -> int:
    import sys
    args = argv if argv is not None else sys.argv[1:]
    online = "--online" in args
    out = write_reports(online=online)
    print(f"[literature] resumen: {out['summary']} (online={out['online']}, {out['rows']} candidatos)")
    if not out["online"]:
        print("[literature] OFFLINE: usar --online o CONN_CURE_ONLINE=1 para consultar (gratis, legal).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
