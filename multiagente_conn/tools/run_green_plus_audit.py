"""
run_green_plus_audit.py - auditoria computacional dura GREEN+.

No cambia el readiness gate, no corre modo continuo, no lanza Kaggle,
no prepara patente/bioRxiv y no produce instrucciones de wet-lab.
Solo audita los candidatos aprobados y genera JSON/MD/HTML.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"
REPORTES = ROOT / "results" / "reportes"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HLA_PANEL = [
    "HLA-A*02:01",
    "HLA-A*24:02",
    "HLA-A*01:01",
    "HLA-A*03:01",
    "HLA-B*07:02",
    "HLA-B*35:01",
]

CORTISOL_PANEL = {
    "CYP11B1": "P15538",
    "CYP11A1": "P05108",
    "STAR": "P49675",
    "HSD3B2": "P26439",
    "CYP17A1": "P05093",
    "CYP21A2": "P08686",
}


def _latest(suffix: str, ext: str = ".json") -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(
        SESIONES.glob(f"*_{suffix}{ext}"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def _read_json(path: Path | None, default: Any) -> Any:
    if not path or not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _current_cycle() -> int:
    estado = _read_json(ROOT / "results" / "estado_global.json", {})
    try:
        return int(estado.get("ciclo_actual", 0) or 0)
    except Exception:
        return 0


def _norm_candidate(item: dict) -> dict | None:
    peptide = item.get("secuencia") or item.get("peptide") or item.get("peptido")
    if not peptide:
        return None
    peptide = str(peptide).strip().upper()
    if not peptide:
        return None
    return {
        "peptide": peptide,
        "gene": item.get("gen") or item.get("gene") or "",
        "allele": item.get("alelo") or item.get("hla") or item.get("allele") or "",
        "ic50_original": item.get("ic50") or item.get("IC50_nM") or item.get("kd_nm"),
        "source": item.get("fuente") or item.get("source") or "",
        "raw": item,
    }


def load_candidates() -> tuple[list[dict], dict]:
    preferred = _latest("seguridad_candidatos_aprobados_auditados")
    fallback = _latest("seguridad_candidatos_aprobados")
    data = _read_json(preferred, [])
    source = preferred
    if not isinstance(data, list) or not data:
        data = _read_json(fallback, [])
        source = fallback

    candidates = []
    seen = set()
    for item in data if isinstance(data, list) else []:
        if not isinstance(item, dict):
            continue
        cand = _norm_candidate(item)
        if cand and cand["peptide"] not in seen:
            seen.add(cand["peptide"])
            candidates.append(cand)

    return candidates, {
        "source_used": str(source) if source else None,
        "preferred": str(preferred) if preferred else None,
        "fallback": str(fallback) if fallback else None,
    }


def run_blast(candidates: list[dict]) -> list[dict]:
    print("[GREEN+] 1/8 BLAST corto contra proteoma humano")
    try:
        from tools.blast_validator import validar_especificidad_batch

        return validar_especificidad_batch([c["peptide"] for c in candidates])
    except Exception as exc:
        return [
            {
                "peptide": c["peptide"],
                "clasificacion": "SIN_DATOS",
                "error": f"BLAST no ejecutado: {exc}",
                "hits": [],
            }
            for c in candidates
        ]


def run_iedb(candidates: list[dict]) -> dict[str, dict]:
    print("[GREEN+] 2/8 IEDB / NetMHCpan en panel HLA frecuente")
    try:
        from tools.iedb_api import predecir_epitopos_mhci
    except Exception as exc:
        return {
            c["peptide"]: {"status": "SIN_DATOS", "error": str(exc), "binders": []}
            for c in candidates
        }

    out = {}
    for cand in candidates:
        peptide = cand["peptide"]
        try:
            res = predecir_epitopos_mhci(
                peptide,
                nombre=f"green_plus_{peptide}",
                alelos=HLA_PANEL,
            )
            preds = res.get("predicciones", []) if isinstance(res, dict) else []
            binders = []
            for pred in preds:
                ic50 = pred.get("ic50_nM", pred.get("IC50_nM", pred.get("kd_nm")))
                percentile = pred.get("percentile", pred.get("percentile_rank"))
                binder = bool(pred.get("binder") or pred.get("is_binder"))
                try:
                    binder = binder or float(ic50) < 500
                except Exception:
                    pass
                try:
                    binder = binder or float(percentile) < 2.0
                except Exception:
                    pass
                if binder:
                    binders.append(pred)
            out[peptide] = {
                "status": "CON_BINDERS" if binders else "SIN_BINDERS_O_SIN_DATOS",
                "source": res.get("fuente") if isinstance(res, dict) else None,
                "total_predictions": len(preds),
                "binders": binders[:20],
            }
        except Exception as exc:
            out[peptide] = {"status": "SIN_DATOS", "error": str(exc), "binders": []}
    return out


def run_processing(candidates: list[dict]) -> dict[str, dict]:
    print("[GREEN+] 3/8 Procesamiento MHC-I: proteasoma / TAP")
    try:
        from tools.proteasome_predictor import validar_epitopos_candidatos
    except Exception as exc:
        return {
            c["peptide"]: {"status": "SIN_DATOS", "error": str(exc), "results": []}
            for c in candidates
        }

    out = {}
    for cand in candidates:
        peptide = cand["peptide"]
        alleles = [cand.get("allele") or "HLA-A*02:01", "HLA-A*24:02", "HLA-B*35:01"]
        results = []
        for allele in dict.fromkeys(alleles):
            try:
                results.extend(validar_epitopos_candidatos([peptide], alelo=allele))
            except Exception as exc:
                results.append({
                    "peptide": peptide,
                    "allele": allele,
                    "presenta_probable": None,
                    "razon_rechazo": f"error: {exc}",
                })
        positives = [r for r in results if r.get("presenta_probable") is True]
        out[peptide] = {
            "status": "PRESENTACION_PROBABLE" if positives else "SIN_PRESENTACION_CONFIRMADA",
            "positives": positives,
            "results": results,
        }
    return out


def run_coverage(iedb: dict[str, dict]) -> dict:
    print("[GREEN+] 4/8 Cobertura poblacional HLA")
    binders = []
    for peptide, data in iedb.items():
        for b in data.get("binders", []):
            allele = b.get("alelo") or b.get("allele") or b.get("hla")
            ic50 = b.get("ic50_nM", b.get("IC50_nM", b.get("kd_nm")))
            if allele and ic50 is not None:
                try:
                    binders.append({"peptido": peptide, "hla": allele, "kd_nm": float(ic50)})
                except Exception:
                    pass
    if not binders:
        return {"status": "PENDIENTE", "reason": "Sin binders HLA normalizados."}
    try:
        from tools.immsim_client import calcular_cobertura_poblacional

        cov = calcular_cobertura_poblacional(binders)
        cov["status"] = "CALCULADA_PROXY_LOCAL"
        cov["nota"] = "Proxy local; para dossier externo usar IEDB Population Coverage."
        return cov
    except Exception as exc:
        return {"status": "PENDIENTE", "error": str(exc), "binders": binders}


def run_immunopeptidomics_scan(candidates: list[dict]) -> dict:
    print("[GREEN+] 5/8 HLA Ligand Atlas / immunopeptidomics local")
    folders = [
        ROOT / "data" / "immunopeptidomics",
        ROOT / "data" / "hla_ligands",
        ROOT / "results" / "immunopeptidomics",
        ROOT / "results" / "hla_ligands",
    ]
    files = []
    for folder in folders:
        if folder.exists():
            files.extend([p for p in folder.rglob("*") if p.is_file()])
    if not files:
        return {
            "status": "PENDIENTE_DATASET_EXTERNO",
            "reason": "No hay export local de HLA Ligand Atlas/SysteMHC/PRIDE.",
            "hits": {},
        }

    hits = {c["peptide"]: [] for c in candidates}
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore").upper()
        except Exception:
            continue
        for cand in candidates:
            if cand["peptide"] in text:
                hits[cand["peptide"]].append(str(path))
    return {"status": "ESCANEADO_LOCAL", "files_scanned": len(files), "hits": hits}


def _best_match(peptide: str, protein: str) -> dict | None:
    peptide = peptide.upper()
    protein = (protein or "").upper()
    k = len(peptide)
    if not peptide or len(protein) < k:
        return None
    best = {"identity": -1, "window": "", "pos_start": None}
    for i in range(len(protein) - k + 1):
        window = protein[i:i + k]
        ident = sum(1 for a, b in zip(peptide, window) if a == b)
        if ident > best["identity"]:
            best = {"identity": ident, "window": window, "pos_start": i + 1}
            if ident == k:
                break
    pct = round(best["identity"] / k * 100, 1)
    if pct < 50:
        return None
    return {
        "identity": best["identity"],
        "align_len": k,
        "pct_identity": pct,
        "matched_window": best["window"],
        "pos_start": best["pos_start"],
    }


def run_cortisol_panel(candidates: list[dict]) -> dict[str, dict]:
    print("[GREEN+] 6/8 Panel cortisol ampliado")
    try:
        from modules.bioinformatics_tools import _fetch_uniprot_sequence
    except Exception as exc:
        return {
            c["peptide"]: {"status": "PENDIENTE", "error": str(exc), "matches": []}
            for c in candidates
        }

    out = {}
    for cand in candidates:
        peptide = cand["peptide"]
        matches = []
        for gene, accession in CORTISOL_PANEL.items():
            seq = _fetch_uniprot_sequence(accession)
            match = _best_match(peptide, seq)
            if match:
                match["gene"] = gene
                match["uniprot"] = accession
                matches.append(match)
        if any(m["pct_identity"] >= 75 for m in matches):
            status = "BLOQUEO_CORTISOL"
        elif any(m["pct_identity"] >= 60 for m in matches):
            status = "REVISION_CORTISOL"
        else:
            status = "SIN_MATCH_CRITICO_LOCAL"
        out[peptide] = {"status": status, "matches": matches}
    return out


def run_origin_scan(candidates: list[dict]) -> dict[str, dict]:
    print("[GREEN+] 7/8 Origen WT/MUT del peptido")
    try:
        from modules.bioinformatics_tools import MUTACIONES_APA, _fetch_uniprot_sequence
    except Exception as exc:
        return {
            c["peptide"]: {"status": "PENDIENTE", "error": str(exc), "matches": []}
            for c in candidates
        }

    out = {}
    for cand in candidates:
        peptide = cand["peptide"]
        matches = []
        for mut_id, info in MUTACIONES_APA.items():
            seq = _fetch_uniprot_sequence(info["uniprot"])
            if not seq:
                continue
            wt_match = peptide in seq
            idx = int(info["pos"]) - 1
            mut_match = False
            covers_mutation = False
            if 0 <= idx < len(seq) and seq[idx] == info["aa_wt"]:
                mut_seq = seq[:idx] + info["aa_mut"] + seq[idx + 1:]
                pos = mut_seq.find(peptide)
                mut_match = pos >= 0
                covers_mutation = mut_match and pos <= idx < pos + len(peptide)
            if wt_match or mut_match:
                matches.append({
                    "mutation": mut_id,
                    "gene": info["gen"],
                    "wt_match": wt_match,
                    "mut_match": mut_match,
                    "covers_mutation": covers_mutation,
                })
        if any(m["mut_match"] and m["covers_mutation"] and not m["wt_match"] for m in matches):
            status = "NEOANTIGENO_MUTACIONAL_VERIFICADO"
        elif any(m["wt_match"] for m in matches):
            status = "REVISION_WT_COMPARTIDO"
        else:
            status = "ORIGEN_NO_VERIFICADO_LOCALMENTE"
        out[peptide] = {"status": status, "matches": matches}
    return out


def run_transcriptomics_review() -> dict:
    print("[GREEN+] 8/8 Transcriptomica GEO local")
    path = _latest("bioinformatica_geo_de_meta")
    data = _read_json(path, {})
    apa_sets = []
    if isinstance(data, dict):
        for gse_id, info in data.items():
            title = str(info.get("title", "")).lower()
            org = str(info.get("organism", "")).lower()
            if info.get("success") and "homo sapiens" in org and (
                "aldosterone" in title or "adrenal" in title or "primary aldosteronism" in title
            ):
                apa_sets.append({
                    "gse_id": gse_id,
                    "title": info.get("title", ""),
                    "n_samples": info.get("n_samples"),
                    "pubmed_ids": info.get("pubmed_ids", []),
                })
    return {
        "status": "EVIDENCIA_GEO_LOCAL" if apa_sets else "PENDIENTE_DATASET_EXTERNO",
        "source": str(path) if path else None,
        "human_apa_datasets": apa_sets,
        "nota": "Para revision externa fuerte: sumar HPA/GTEx o matriz propia de tejidos sanos.",
    }


def evaluate(payload: dict) -> dict:
    blockers = []
    review = []
    vals = payload["validations"]

    for r in vals["blast"]:
        peptide = r.get("peptide", "")
        clf = r.get("clasificacion", "SIN_DATOS")
        if clf in {"VETO_CORTISOL", "VETO_ALTO_RIESGO_GENERAL", "RIESGO_AUTOINMUNIDAD"}:
            blockers.append(f"{peptide}: BLAST {clf}")
        elif clf != "SEGURO":
            review.append(f"{peptide}: BLAST {clf}")

    for peptide, data in vals["iedb"].items():
        if data.get("status") != "CON_BINDERS":
            review.append(f"{peptide}: IEDB/NetMHCpan sin binder confirmado")

    for peptide, data in vals["processing"].items():
        if data.get("status") != "PRESENTACION_PROBABLE":
            review.append(f"{peptide}: procesamiento proteasoma/TAP no confirmado")

    if vals["coverage"].get("status") == "PENDIENTE":
        review.append("Cobertura poblacional HLA pendiente")

    if vals["immunopeptidomics"].get("status") == "PENDIENTE_DATASET_EXTERNO":
        review.append("HLA Ligand Atlas / immunopeptidomics pendiente")

    for peptide, data in vals["cortisol_panel"].items():
        status = data.get("status")
        if status == "BLOQUEO_CORTISOL":
            blockers.append(f"{peptide}: match critico en panel cortisol")
        elif status == "REVISION_CORTISOL":
            review.append(f"{peptide}: similitud moderada en panel cortisol")

    if vals["transcriptomics"].get("status") == "PENDIENTE_DATASET_EXTERNO":
        review.append("Transcriptomica externa/HPA-GTEx pendiente")

    if blockers:
        status = "GREEN_PLUS_BLOCKED"
    elif review:
        status = "GREEN_PLUS_REVIEW"
    else:
        status = "GREEN_PLUS_PASS"
    return {"status": status, "blockers": blockers, "review_items": review}


def write_reports(payload: dict) -> dict[str, str]:
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = payload["timestamp_compact"]
    ciclo = payload["ciclo"]
    json_path = SESIONES / f"{ts}_green_plus_auditoria.json"
    md_path = SESIONES / f"{ts}_green_plus_auditoria.md"
    html_path = REPORTES / f"CONN_CURE_GREEN_PLUS_v{ciclo}_{ts}.html"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    verdict = payload["verdict"]
    lines = [
        "# CONN-CURE GREEN+ Computational Hard Audit",
        f"Emitido: {payload['timestamp']}",
        f"Ciclo: {ciclo}",
        f"Estado: {verdict['status']}",
        "",
        "## Candidatos auditados",
    ]
    for c in payload["candidates"]:
        lines.append(
            f"- {c['peptide']} | gen={c.get('gene') or '?'} | "
            f"HLA={c.get('allele') or '?'} | IC50 previo={c.get('ic50_original')}"
        )
    lines += ["", "## Bloqueos"]
    lines.extend([f"- {b}" for b in verdict["blockers"]] or ["- Ninguno."])
    lines += ["", "## Items a revisar"]
    lines.extend([f"- {r}" for r in verdict["review_items"]] or ["- Ninguno."])
    lines += [
        "",
        "## Nota",
        "No es sintesis-ready, protocolo clinico ni recomendacion de tratamiento.",
        "Sirve para decidir si el dossier puede pasar a revision experta externa.",
    ]
    md_text = "\n".join(lines) + "\n"
    md_path.write_text(md_text, encoding="utf-8")

    html_body = html.escape(md_text)
    html_path.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CONN-CURE GREEN+ Audit</title>"
        "<style>body{font-family:Arial,sans-serif;margin:32px;color:#1f2933}"
        "pre{white-space:pre-wrap;background:#f7f7f7;padding:16px;border:1px solid #ddd}"
        ".status{font-weight:700;color:#1b5e20}</style></head><body>"
        "<h1>CONN-CURE GREEN+ Computational Hard Audit</h1>"
        f"<p class='status'>{html.escape(verdict['status'])}</p>"
        f"<pre>{html_body}</pre></body></html>",
        encoding="utf-8",
    )
    return {"json": str(json_path), "md": str(md_path), "html": str(html_path)}


def run() -> dict:
    now = dt.datetime.now()
    candidates, source = load_candidates()
    payload = {
        "timestamp": now.isoformat(),
        "timestamp_compact": now.strftime("%Y%m%d_%H%M%S"),
        "ciclo": _current_cycle(),
        "candidate_source": source,
        "candidates": candidates,
        "hla_panel": HLA_PANEL,
    }
    if not candidates:
        payload["validations"] = {}
        payload["verdict"] = {
            "status": "GREEN_PLUS_BLOCKED",
            "blockers": ["No hay candidatos aprobados para auditar."],
            "review_items": [],
        }
        payload["archivos_generados"] = write_reports(payload)
        return payload

    print("[GREEN+] Auditoria computacional dura iniciada")
    print("[GREEN+] No ejecuta continuo, Kaggle, bioRxiv, patente ni wet-lab")
    print("[GREEN+] Candidatos: " + ", ".join(c["peptide"] for c in candidates))

    validations = {
        "blast": run_blast(candidates),
        "iedb": run_iedb(candidates),
    }
    validations["processing"] = run_processing(candidates)
    validations["coverage"] = run_coverage(validations["iedb"])
    validations["immunopeptidomics"] = run_immunopeptidomics_scan(candidates)
    validations["cortisol_panel"] = run_cortisol_panel(candidates)
    validations["mutation_origin"] = run_origin_scan(candidates)
    validations["transcriptomics"] = run_transcriptomics_review()

    payload["validations"] = validations
    payload["verdict"] = evaluate(payload)
    payload["archivos_generados"] = write_reports(payload)

    print(f"[GREEN+] Terminado: {payload['verdict']['status']}")
    for item in payload["verdict"]["blockers"]:
        print(f"[GREEN+] BLOQUEO: {item}")
    for item in payload["verdict"]["review_items"][:12]:
        print(f"[GREEN+] REVISION: {item}")
    print(f"[GREEN+] JSON: {payload['archivos_generados']['json']}")
    print(f"[GREEN+] MD: {payload['archivos_generados']['md']}")
    print(f"[GREEN+] HTML: {payload['archivos_generados']['html']}")
    return payload


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
