"""
Monitor de preprints bioRxiv / medRxiv — gratuito, sin clave.
Detecta publicaciones nuevas antes de que lleguen a PubMed (3-12 meses antes).
"""
import requests
import time
import json
from datetime import datetime, timedelta
from pathlib import Path

CACHE_DIR = Path(__file__).parent.parent / "results" / "biorxiv_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

BIORXIV_API = "https://api.biorxiv.org/details/biorxiv"
MEDRXIV_API = "https://api.biorxiv.org/details/medrxiv"

KEYWORDS_APA = [
    "aldosterone-producing adenoma",
    "primary aldosteronism",
    "primary hyperaldosteronism",
    "KCNJ5 mutation",
    "KCNJ5 adenoma",
    "CYP11B2 inhibitor",
    "CYP11B2 adenoma",
    "adrenal mRNA vaccine",
    "neoantigen vaccine endocrine",
    "aldosteronoma",
    "CACNA1D adrenal",
    "ATP1A1 adrenal",
    "adrenalectomy alternative",
    "baxdrostat",
    "lorundrostat",
    "aldosterone synthase inhibitor",
]

KEYWORD_WEIGHTS = {
    "aldosterone-producing adenoma": 5,
    "primary aldosteronism": 3,
    "KCNJ5 mutation": 4,
    "CYP11B2 inhibitor": 4,
    "baxdrostat": 5,
    "lorundrostat": 5,
    "adrenal mRNA vaccine": 5,
    "neoantigen vaccine endocrine": 4,
    "primary hyperaldosteronism": 3,
    "CACNA1D adrenal": 3,
    "ATP1A1 adrenal": 3,
    "aldosterone synthase inhibitor": 4,
}


def _relevance_score(title: str, abstract: str) -> int:
    text = (title + " " + abstract).lower()
    score = 0
    for kw, weight in KEYWORD_WEIGHTS.items():
        if kw.lower() in text:
            score += weight
    for kw in KEYWORDS_APA:
        if kw.lower() in text and kw not in KEYWORD_WEIGHTS:
            score += 1
    return score


def search_preprints(server: str = "biorxiv", days_back: int = 30) -> list:
    """Busca preprints recientes en bioRxiv o medRxiv."""
    end_date = datetime.today()
    start_date = end_date - timedelta(days=days_back)
    date_range = f"{start_date.strftime('%Y-%m-%d')}/{end_date.strftime('%Y-%m-%d')}"

    cache_key = f"{server}_{date_range.replace('/','_')}"
    cache_file = CACHE_DIR / f"{cache_key}.json"
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached.get("timestamp"):
                age_h = (datetime.now() - datetime.fromisoformat(cached["timestamp"])).total_seconds() / 3600
                if age_h < 12:
                    return cached.get("results", [])
        except Exception:
            pass

    base_url = BIORXIV_API if server == "biorxiv" else MEDRXIV_API
    results = []
    cursor = 0
    max_pages = 5

    for _ in range(max_pages):
        try:
            url = f"{base_url}/{date_range}/{cursor}"
            r = requests.get(url, timeout=30)
            if r.status_code != 200:
                break
            data = r.json()
            collection = data.get("collection", [])
            if not collection:
                break
            for item in collection:
                title = item.get("title", "")
                abstract = item.get("abstract", "")
                score = _relevance_score(title, abstract)
                if score > 0:
                    results.append({
                        "doi":    item.get("doi", ""),
                        "title":  title,
                        "authors": item.get("authors", ""),
                        "date":   item.get("date", ""),
                        "abstract": abstract[:500],
                        "relevance_score": score,
                        "server": server,
                        "url": f"https://www.{server}.org/content/{item.get('doi','')}"
                    })
            cursor += len(collection)
            if len(collection) < 100:
                break
            time.sleep(0.5)
        except Exception as e:
            print(f"  [bioRxiv] Error en cursor {cursor}: {e}")
            break

    results.sort(key=lambda x: x["relevance_score"], reverse=True)
    cache_file.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "results": results
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


def buscar_todos_preprints(days_back: int = 30) -> dict:
    """Busca en bioRxiv y medRxiv y combina resultados."""
    print(f"  [Preprints] Buscando en bioRxiv (ultimos {days_back} dias)...")
    bio = search_preprints("biorxiv", days_back)
    time.sleep(1)
    print(f"  [Preprints] Buscando en medRxiv (ultimos {days_back} dias)...")
    med = search_preprints("medrxiv", days_back)

    combinados = bio + med
    combinados.sort(key=lambda x: x["relevance_score"], reverse=True)
    seen = set()
    unicos = []
    for p in combinados:
        doi = p.get("doi", "")
        if doi and doi not in seen:
            seen.add(doi)
            unicos.append(p)

    return {
        "total_biorxiv": len(bio),
        "total_medrxiv": len(med),
        "total_relevantes": len(unicos),
        "preprints": unicos[:30],
    }


def resumen_preprints_para_ia(datos: dict) -> str:
    """Formatea preprints para contexto de la IA."""
    lines = [f"### PREPRINTS NUEVOS (bioRxiv + medRxiv, ultimos 30 dias)"]
    lines.append(f"Total relevantes: {datos['total_relevantes']} "
                 f"(bioRxiv={datos['total_biorxiv']}, medRxiv={datos['total_medrxiv']})\n")
    for p in datos.get("preprints", [])[:15]:
        lines.append(f"**[Score:{p['relevance_score']}] {p['title']}**")
        lines.append(f"  Fecha: {p['date']} | DOI: {p['doi']}")
        if p.get("abstract"):
            lines.append(f"  Resumen: {p['abstract'][:200]}...")
        lines.append("")
    return "\n".join(lines)


def generate_weekly_digest() -> str:
    """Genera digest semanal en markdown."""
    datos = buscar_todos_preprints(days_back=7)
    lines = [f"# Digest Semanal — Preprints APA/Conn ({datetime.today().strftime('%Y-%m-%d')})\n"]
    lines.append(f"**{datos['total_relevantes']} preprints relevantes** encontrados esta semana.\n")
    for p in datos.get("preprints", []):
        lines.append(f"## [{p['relevance_score']}★] {p['title']}")
        lines.append(f"- **Fecha:** {p['date']}")
        lines.append(f"- **Autores:** {p['authors'][:100]}")
        lines.append(f"- **URL:** {p['url']}")
        lines.append(f"- **Resumen:** {p['abstract'][:300]}...")
        lines.append("")
    return "\n".join(lines)
