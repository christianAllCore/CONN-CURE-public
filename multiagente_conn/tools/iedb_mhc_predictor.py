"""
Predictor MHC-I/II batch via IEDB API — version extendida.
Predice epitopos para multiples secuencias x multiples alelos HLA en una sola llamada.
"""
import requests
import time
import json
import pandas as pd
from pathlib import Path

CACHE_DIR = Path(__file__).parent.parent / "results" / "iedb_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

IEDB_MHCI_URL  = "https://tools.iedb.org/tools_api/mhci/"
IEDB_MHCII_URL = "https://tools.iedb.org/tools_api/mhcii/"

# Panel ampliado — 50 alelos frecuentes en poblacion mundial + latinoamerica
ALELOS_PANEL_COMPLETO = [
    # HLA-A supertipos
    "HLA-A*01:01", "HLA-A*02:01", "HLA-A*02:03", "HLA-A*02:06",
    "HLA-A*03:01", "HLA-A*11:01", "HLA-A*23:01", "HLA-A*24:02",
    "HLA-A*26:01", "HLA-A*29:02", "HLA-A*30:01", "HLA-A*30:02",
    "HLA-A*31:01", "HLA-A*32:01", "HLA-A*33:01", "HLA-A*68:01",
    "HLA-A*68:02",
    # HLA-B supertipos
    "HLA-B*07:02", "HLA-B*08:01", "HLA-B*15:01", "HLA-B*35:01",
    "HLA-B*39:01", "HLA-B*40:01", "HLA-B*44:02", "HLA-B*44:03",
    "HLA-B*51:01", "HLA-B*53:01", "HLA-B*57:01", "HLA-B*58:01",
    # HLA-C
    "HLA-C*07:01", "HLA-C*07:02",
]

ALELOS_LATINOAMERICA = [
    "HLA-A*02:01", "HLA-A*24:02", "HLA-A*68:01", "HLA-A*01:01",
    "HLA-B*35:01", "HLA-B*39:01", "HLA-B*15:01", "HLA-B*44:03",
    "HLA-C*07:01",
]


def _safe_filename(s: str) -> str:
    return s.replace("*", "x").replace(":", "").replace("/", "_").replace("\\", "_")


def mutate_sequence(seq: str, position: int, new_aa: str) -> str:
    """Introduce mutacion puntual en secuencia proteica (1-based position)."""
    idx = position - 1
    if idx < 0 or idx >= len(seq):
        return seq
    return seq[:idx] + new_aa + seq[idx+1:]


def predict_epitopes(protein_sequence: str, hla_alleles: list = None,
                     peptide_lengths: list = None, nombre: str = "proteina") -> pd.DataFrame:
    """
    Predice epitopos MHC-I para una secuencia proteica.
    Retorna DataFrame con columnas: peptide, allele, IC50_nM, percentile_rank, length, start_position.
    """
    if hla_alleles is None:
        hla_alleles = ALELOS_LATINOAMERICA
    if peptide_lengths is None:
        peptide_lengths = [9, 10]

    alleles_str = ",".join(hla_alleles)
    lengths_str = ",".join(str(l) for l in peptide_lengths)
    cache_key = f"v2_{_safe_filename(nombre)}_{_safe_filename(alleles_str[:40])}_{lengths_str}"
    cache_file = CACHE_DIR / f"{cache_key}.json"

    if cache_file.exists():
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
            return pd.DataFrame(data)
        except Exception:
            pass

    rows = []
    try:
        payload = {
            "method":        "recommended",
            "sequence_text": protein_sequence,
            "allele":        alleles_str,
            "length":        lengths_str,
        }
        r = requests.post(IEDB_MHCI_URL, data=payload, timeout=120, allow_redirects=False)
        if r.status_code in (301, 302, 307, 308):
            loc = r.headers.get("Location", IEDB_MHCI_URL)
            r = requests.post(loc, data=payload, timeout=120, allow_redirects=False)
        if r.status_code == 200:
            for linea in r.text.strip().split("\n")[1:]:
                partes = linea.split("\t")
                if len(partes) >= 8:
                    try:
                        ic50 = float(partes[7])
                        rows.append({
                            "allele":           partes[0],
                            "start_position":   int(partes[1]),
                            "length":           int(partes[3]) if len(partes) > 3 else 9,
                            "peptide":          partes[5],
                            "IC50_nM":          ic50,
                            "percentile_rank":  float(partes[8]) if len(partes) > 8 else None,
                            "is_binder":        ic50 < 500,
                            "is_strong_binder": ic50 < 50,
                        })
                    except (ValueError, IndexError):
                        pass
        else:
            print(f"  [IEDB] HTTP {r.status_code} para {nombre}")
    except Exception as e:
        print(f"  [IEDB] Error: {e}")

    cache_file.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(1.5)
    return pd.DataFrame(rows) if rows else pd.DataFrame()


def filter_high_affinity(df: pd.DataFrame, ic50_threshold: float = 500) -> pd.DataFrame:
    """Filtra epitopos con IC50 por debajo del umbral (candidatos prometedores)."""
    if df.empty:
        return df
    return df[df["IC50_nM"] <= ic50_threshold].sort_values("IC50_nM").reset_index(drop=True)


def predict_batch(sequencias_dict: dict, alelos: list = None) -> dict:
    """
    Predice epitopos para multiples secuencias.
    sequencias_dict = {"nombre_proteina": "SECUENCIA..."}
    Retorna dict con DataFrames por proteina.
    """
    if alelos is None:
        alelos = ALELOS_LATINOAMERICA
    resultados = {}
    for nombre, seq in sequencias_dict.items():
        print(f"  [IEDB batch] Prediciendo {nombre} ({len(seq)} aa, {len(alelos)} alelos)...")
        df = predict_epitopes(seq, hla_alleles=alelos, nombre=nombre)
        resultados[nombre] = df
        time.sleep(1)
    return resultados


def resumen_batch_para_ia(resultados: dict) -> str:
    """Formatea resultados batch para contexto de IA."""
    lines = ["### PREDICCION MHC-I BATCH (IEDB NetMHCpan-4.1)"]
    lines.append("IC50 < 50 nM = epitopo FUERTE | < 500 nM = binder moderado\n")
    for nombre, df in resultados.items():
        if df.empty:
            lines.append(f"**{nombre}**: Sin datos o error")
            continue
        fuertes = df[df["IC50_nM"] < 50] if not df.empty else pd.DataFrame()
        moderados = df[df["IC50_nM"] < 500] if not df.empty else pd.DataFrame()
        lines.append(f"**{nombre}**: {len(fuertes)} epitopos fuertes, {len(moderados)} moderados")
        if not fuertes.empty:
            top = fuertes.head(3)
            for _, row in top.iterrows():
                lines.append(f"  → {row.get('peptide','')} | {row.get('allele','')} | "
                             f"IC50={row.get('IC50_nM',0):.1f}nM")
    return "\n".join(lines)

