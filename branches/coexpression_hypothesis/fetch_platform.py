"""fetch_platform.py — Descarga (opt-in) la anotacion COMPLETA de GPL10739 y
construye el mapa probe->gen para TODO el array (no solo los 12 genes-semilla).

Esto habilita el barrido de co-expresion GENOME-WIDE: medir que genes co-varian con
el eje CYP11B2 a traves de TODO el transcriptoma del dataset, no solo la semilla.

Descarga OPT-IN (offline por defecto, regla del proyecto). Cachea el resultado en
data/GPL10739_full_probe_to_gene.json. Si no hay red, imprime la URL y sale sin
romper. NO valida para laboratorio (sigue siendo correlacion).
"""
from __future__ import annotations
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
FULL_MAP = DATA / "GPL10739_full_probe_to_gene.json"

# Anotacion completa de la plataforma en formato SOFT (tabla de probes).
PLATFORM_URL = ("https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi"
                "?acc=GPL10739&targ=self&form=text&view=full")


def available() -> bool:
    return FULL_MAP.exists()


def _extract_symbol(gene_assignment: str) -> str:
    """gene_assignment de HuGene ST: 'NM_xxx // SYMBOL // descripcion // ...'.
    Devuelve el primer SYMBOL plausible en MAYUSCULAS, o '' si no hay."""
    ga = (gene_assignment or "").strip()
    if not ga or ga in ("---", "NA"):
        return ""
    # puede haber varias asignaciones separadas por ' /// '; tomar la 1a con symbol
    for block in ga.split("///"):
        parts = [p.strip() for p in block.split("//")]
        if len(parts) >= 2 and parts[1]:
            sym = parts[1].upper()
            # filtrar entradas que no parecen simbolo de gen
            if sym and all(ch.isalnum() or ch in "-." for ch in sym):
                return sym
    return ""


def _parse_soft(text_iter) -> dict[str, str]:
    """Parsea el bloque platform_table_begin..end. Devuelve probe_id -> SYMBOL."""
    probe_to_gene: dict[str, str] = {}
    in_table = False
    header: list[str] = []
    id_idx = ga_idx = -1
    for raw in text_iter:
        line = raw.rstrip("\n")
        if not in_table:
            if line.startswith("!platform_table_begin"):
                in_table = True
            continue
        if line.startswith("!platform_table_end"):
            break
        cells = line.split("\t")
        if not header:
            header = [h.strip() for h in cells]
            low = [h.lower() for h in header]
            id_idx = low.index("id") if "id" in low else 0
            for cand in ("gene_assignment", "gene assignment", "gene_symbol",
                         "gene symbol", "symbol"):
                if cand in low:
                    ga_idx = low.index(cand)
                    break
            continue
        if id_idx >= len(cells) or ga_idx < 0 or ga_idx >= len(cells):
            continue
        probe = cells[id_idx].strip()
        sym = _extract_symbol(cells[ga_idx])
        if probe and sym:
            probe_to_gene[probe] = sym
    return probe_to_gene


def fetch(timeout: int = 120) -> dict:
    """Descarga + parsea + cachea. Devuelve {ok, n_probes, n_genes, path} o {ok:False}."""
    DATA.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(PLATFORM_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            text = r.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": f"sin red / fallo de descarga: {exc}",
                "url": PLATFORM_URL}
    probe_to_gene = _parse_soft(iter(text.splitlines()))
    if not probe_to_gene:
        return {"ok": False, "reason": "no se pudo parsear la tabla de la plataforma",
                "url": PLATFORM_URL}
    # gen -> [probes] (formato compatible con el data_loader)
    gene_to_probes: dict[str, list[str]] = {}
    for probe, gene in probe_to_gene.items():
        gene_to_probes.setdefault(gene, []).append(probe)
    FULL_MAP.write_text(json.dumps(gene_to_probes, ensure_ascii=False),
                        encoding="utf-8")
    return {"ok": True, "n_probes": len(probe_to_gene),
            "n_genes": len(gene_to_probes), "path": str(FULL_MAP)}


def main(argv: list[str]) -> int:
    print("[platform] descargando anotacion completa de GPL10739 (opt-in)...")
    res = fetch()
    if not res.get("ok"):
        print(f"[platform] FALLO: {res.get('reason')}")
        print(f"[platform] URL para descarga manual: {res.get('url')}")
        return 1
    print(f"[platform] OK: {res['n_probes']} probes -> {res['n_genes']} genes")
    print(f"[platform] cache: {res['path']}")
    print("[platform] Ahora corre: python -m branches.coexpression_hypothesis --genome-wide")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
