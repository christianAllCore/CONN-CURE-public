"""fetch_second_dataset.py — Dataset Scout ONLINE para 2do dataset APA.

Consulta NCBI GEO EN VIVO (eutils) para descubrir datasets de expresion APA
(aldosterone-producing adenoma) independientes de GSE64957. ONLINE = no se
desactualiza (refleja GEO actual). Escribe una lista de candidatos.

NOTA HONESTA: descubrir datasets es online; convertir UNO en log2FC por gen
(para activar la consistencia cross-dataset) requiere procesar esa serie
especifica (mapeo de sondas por plataforma). El scout deja la lista; el
procesamiento del elegido es el paso siguiente.

Uso:  python -m branches.apa_predictive_model.fetch_second_dataset
"""
from __future__ import annotations
import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
OUT = EXAMPLES / "second_dataset_candidates.csv"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
PRIMARY = "GSE64957"  # dataset primario (no cuenta como 2do independiente)
DEFAULT_QUERY = ("aldosterone-producing adenoma expression profiling by array "
                 "OR aldosterone producing adenoma RNA-seq")


def _get(url: str, timeout: int = 25) -> bytes:
    req = Request(url, headers={"User-Agent": "conn-cure-scout/1.0"})
    with urlopen(req, timeout=timeout) as r:
        return r.read()


def scout(query: str = DEFAULT_QUERY, retmax: int = 10) -> list[dict]:
    es = json.loads(_get(f"{EUTILS}/esearch.fcgi?" + urlencode(
        {"db": "gds", "term": query, "retmax": retmax, "retmode": "json"})))
    ids = es.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []
    summ = json.loads(_get(f"{EUTILS}/esummary.fcgi?" + urlencode(
        {"db": "gds", "id": ",".join(ids), "retmode": "json"})))
    result = summ.get("result", {})
    out = []
    for uid in result.get("uids", []):
        rec = result.get(uid, {})
        acc = str(rec.get("accession", ""))
        if acc.upper() == PRIMARY:
            continue
        if not acc.upper().startswith("GSE"):
            continue
        out.append({
            "gse": acc,
            "title": str(rec.get("title", "")).strip()[:160],
            "n_samples": rec.get("n_samples", ""),
            "platform": str(rec.get("gpl", "")).strip(),
            "taxon": str(rec.get("taxon", "")).strip(),
            "summary": str(rec.get("summary", "")).strip()[:200],
        })
    return out


def write_candidates(rows: list[dict], out: Path = OUT) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["gse", "title", "n_samples", "platform", "taxon", "summary"]
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return out


def main(argv: list[str]) -> int:
    query = " ".join(argv) if argv else DEFAULT_QUERY
    print(f"[scout] consultando GEO en vivo: {query!r}")
    try:
        rows = scout(query)
    except Exception as exc:  # noqa: BLE001 - red puede fallar
        print(f"[scout] sin conexion / error: {exc}")
        return 1
    if not rows:
        print("[scout] sin candidatos (ajusta la query).")
        return 0
    p = write_candidates(rows)
    print(f"[scout] {len(rows)} candidatos (excluye {PRIMARY}) -> {p}")
    for r in rows:
        print(f"  {r['gse']:12} n={r['n_samples']:>3} {r['taxon'][:18]:18} {r['title'][:70]}")
    print("[scout] Siguiente: elegir uno, procesarlo a log2FC por gen y llenar "
          "second_apa_dataset.csv para activar la consistencia cross-dataset.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
