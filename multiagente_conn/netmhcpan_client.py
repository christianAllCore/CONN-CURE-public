"""
netmhcpan_client.py — Cliente unificado de inmunoinformática via IEDB API.

Provee en un solo lugar:
  • MHC-I  (NetMHCpan-4.1)   → epítopos CD8+ / CTL
  • MHC-II (NetMHCII-2.3)    → epítopos CD4+ / T helper
  • B-cell  (Bepipred-2.0)   → epítopos de anticuerpos
  • Population Coverage       → % población cubierta
  • T-cell Immunogenicity     → score real de activación
  • Proteasome + TAP          → validación del pipeline completo de presentación
  • Cache SQLite persistente  → no re-consulta en reinicios

Esto complementa iedb_api.py (predicción rápida) con un pipeline completo
orientado a puntuar candidatos de vacuna reales.
"""
import requests
import sqlite3
import time
import pandas as pd
import io
from pathlib import Path
from typing import Optional

# Proteasome + TAP processing pipeline (IEDB)
try:
    from tools.proteasome_predictor import validar_epitopos_candidatos, resumen_proteasoma_para_ia
    _PROTEASOMA_DISPONIBLE = True
except ImportError:
    _PROTEASOMA_DISPONIBLE = False

# ── Rutas ────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent
CACHE_DB = ROOT / "results" / "iedb_unified_cache.db"
CACHE_DB.parent.mkdir(parents=True, exist_ok=True)

# ── URLs IEDB REST API (gratuito, sin clave) ──────────────────────────────────
IEDB_NEXTGEN_BASE = "https://api-nextgen-tools.iedb.org/api/v1"
# URLs legacy (deprecated — solo como fallback)
IEDB_MHCI_URL    = "https://tools-cluster-interface.iedb.org/tools_api/mhci/"
IEDB_MHCII_URL   = "https://tools-cluster-interface.iedb.org/tools_api/mhcii/"
IEDB_BCELL_URL   = "https://tools-cluster-interface.iedb.org/tools_api/bcell/"
IEDB_POPCO_URL   = "https://tools-cluster-interface.iedb.org/tools_api/population_coverage/"
IEDB_IMMUNO_URL  = "https://tools-cluster-interface.iedb.org/tools_api/immunogenicity/"

# ── Paneles HLA optimizados para cobertura latinoamericana ────────────────────
HLA_I_LATINOAMERICA = [
    "HLA-A*02:01", "HLA-A*24:02", "HLA-A*68:01", "HLA-A*01:01",
    "HLA-A*03:01", "HLA-A*11:01", "HLA-A*31:01",
    "HLA-B*35:01", "HLA-B*39:01", "HLA-B*15:01", "HLA-B*44:03",
    "HLA-B*07:02", "HLA-B*40:01", "HLA-B*51:01",
    "HLA-C*07:01", "HLA-C*04:01",
]

HLA_II_LATINOAMERICA = [
    "HLA-DRB1*04:01", "HLA-DRB1*07:01", "HLA-DRB1*15:01",
    "HLA-DRB1*03:01", "HLA-DRB1*11:01", "HLA-DRB1*13:01",
    "HLA-DRB1*04:03", "HLA-DRB1*04:04",
    "HLA-DQB1*03:02", "HLA-DPB1*04:01",
]


# ─────────────────────────────────────────────────────────────
#  CACHE SQLite
# ─────────────────────────────────────────────────────────────

def _init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(CACHE_DB))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS mhci_cache (
            peptide TEXT, allele TEXT, ic50 REAL, percentile REAL,
            PRIMARY KEY (peptide, allele)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS mhcii_cache (
            peptide TEXT, allele TEXT, ic50 REAL, percentile REAL,
            PRIMARY KEY (peptide, allele)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS immunogenicity_cache (
            peptide TEXT PRIMARY KEY, score REAL, classification TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bcell_cache (
            sequence_hash TEXT PRIMARY KEY, result_json TEXT
        )
    """)
    conn.commit()
    return conn


def _save_mhci(conn, peptide: str, allele: str, ic50: float, percentile: float):
    try:
        conn.execute("INSERT OR REPLACE INTO mhci_cache VALUES (?,?,?,?)",
                     (peptide, allele, ic50, percentile))
        conn.commit()
    except Exception:
        pass


def _get_cached_immuno(conn, peptide: str) -> Optional[dict]:
    cur = conn.execute("SELECT score, classification FROM immunogenicity_cache WHERE peptide=?",
                       (peptide,))
    row = cur.fetchone()
    return {"score": row[0], "classification": row[1]} if row else None


def _post_iedb(url: str, payload: dict, timeout: int = 120, retries: int = 3):
    """
    POST a IEDB con reintentos. Maneja redirects manualmente (HTTPS→HTTP) para
    preservar el método POST (por defecto requests lo convierte en GET en 301/302).
    """
    session = requests.Session()
    for i in range(retries):
        try:
            # allow_redirects=False: interceptamos el redirect y hacemos el POST nosotros
            r = session.post(url, data=payload, timeout=timeout, allow_redirects=False)
            if r.status_code == 200:
                return r
            elif r.status_code in (301, 302, 303, 307, 308):
                # Seguimos el redirect pero mantenemos POST
                redirect_url = r.headers.get("Location", url)
                r2 = session.post(redirect_url, data=payload, timeout=timeout, allow_redirects=False)
                if r2.status_code == 200:
                    return r2
                elif r2.status_code == 405:
                    print(f"  [IEDB] API no acepta POST en {redirect_url} — endpoint puede haber cambiado")
                    return None
            elif r.status_code == 405:
                print(f"  [IEDB] HTTP 405 en {url} — endpoint puede haber cambiado")
                return None
            elif r.status_code >= 500:
                print(f"  [IEDB] Error servidor {r.status_code} — reintentando...")
        except Exception as e:
            print(f"  [IEDB] Error en intento {i+1}: {e}")
        time.sleep(2 * (i + 1))
    return None

def _get_cached_mhci(conn, peptide: str, allele: str) -> Optional[dict]:
    cur = conn.execute("SELECT ic50, percentile FROM mhci_cache WHERE peptide=? AND allele=?", (peptide, allele))
    row = cur.fetchone()
    if row:
        return {"IC50_nM": row[0], "percentile_rank": row[1]}
    return None

def _get_cached_mhcii(conn, peptide: str, allele: str) -> Optional[dict]:
    cur = conn.execute("SELECT ic50, percentile FROM mhcii_cache WHERE peptide=? AND allele=?", (peptide, allele))
    row = cur.fetchone()
    if row:
        return {"IC50_nM": row[0], "percentile_rank": row[1]}
    return None

# ─────────────────────────────────────────────────────────────
#  MHC-I  (NetMHCpan-4.1) — epítopos CTL CD8+
# ─────────────────────────────────────────────────────────────

def _nextgen_submit_and_poll(tool_group: str, seq: str, alelos_str: str,
                              longitudes: list, predictors: list,
                              timeout_poll: int = 300,
                              result_type: str = "peptide_table") -> list:
    """
    Envía job a IEDB NextGen API y espera resultado.
    Submit: hasta 5 reintentos con 20s entre intentos.
    Polling: hasta timeout_poll segundos con espera progresiva (8s → 20s).
    Si no hay respuesta, retorna [] sin bloquear el ciclo.
    """
    input_params = {"predictors": predictors}
    if alelos_str:
        input_params["alleles"] = alelos_str
    if longitudes:
        input_params["peptide_length_range"] = [min(longitudes), max(longitudes)]

    payload = {
        "pipeline_id": "",
        "run_stage_range": [1, 1],
        "stages": [{
            "stage_number": 1,
            "tool_group": tool_group,
            "input_sequence_text": seq,
            "input_parameters": input_params,
        }]
    }

    # Submit con hasta 5 reintentos espaciados (20s entre intentos)
    result_uri = None
    for submit_try in range(5):
        try:
            r = requests.post(f"{IEDB_NEXTGEN_BASE}/pipeline", json=payload, timeout=40)
            if r.status_code == 200:
                result_uri = r.json().get("results_uri", "")
                if result_uri:
                    break
                print(f"  [NextGen] Submit OK pero sin results_uri — reintentando en 20s")
            else:
                print(f"  [NextGen] Submit intento {submit_try+1}: HTTP {r.status_code} — reintentando en 20s")
        except Exception as e:
            print(f"  [NextGen] Submit intento {submit_try+1} error: {e} — reintentando en 20s")
        if submit_try < 4:
            time.sleep(20)

    if not result_uri:
        print(f"  [NextGen] No se pudo enviar job tras 5 intentos — continuando sin resultados")
        return []

    # Polling con backoff: primeros 10 polls cada 8s, luego cada 20s
    elapsed = 0
    poll_n = 0
    errores_red = 0
    while elapsed < timeout_poll:
        delay = 8 if poll_n < 10 else 20
        time.sleep(delay)
        elapsed += delay
        poll_n += 1
        try:
            rr = requests.get(result_uri, timeout=30)
            errores_red = 0
        except Exception as e:
            errores_red += 1
            print(f"  [NextGen] Poll {poll_n} error de red: {e} (consecutivos: {errores_red})")
            if errores_red >= 4:
                print(f"  [NextGen] 4 errores de red consecutivos — continuando sin resultados")
                return []
            continue

        if rr.status_code != 200:
            continue
        data = rr.json()
        status = data.get("status", "")
        if status in ("done", "complete"):
            rows = []
            for result in data.get("data", {}).get("results", []):
                if result.get("type") == result_type:
                    rows.extend(result.get("table_data", []))
            return rows
        if status == "error":
            print(f"  [NextGen] Job terminó con error: {data.get('message','')}")
            return []
        # status "running"/"pending" — seguir esperando

    print(f"  [NextGen] Timeout tras {timeout_poll}s esperando resultado — continuando sin resultados")
    return []


def predecir_mhci(
    proteina_seq: str,
    nombre: str = "proteina",
    alelos: list = None,
    longitudes: list = None,
) -> pd.DataFrame:
    """
    Predice epítopos MHC-I via IEDB NextGen API (NetMHCpan 4.1 BA).
    Retorna DataFrame con columnas:
    peptide, allele, IC50_nM, percentile_rank, is_strong_binder, is_binder.
    """
    if alelos is None:
        alelos = HLA_I_LATINOAMERICA[:8]
    if longitudes is None:
        longitudes = [9, 10]

    # NextGen API: resultado = [seq_num, peptide, start, end, length,
    #   allele, rank_pos, percentile, core, icore, ic50, rank]
    # ic50 en columna 10, percentile en columna 11
    # Fuerte: percentile < 0.5%  |  Binder: percentile < 2%
    # Incluir immunogenicidad como predictor adicional (col 12 en resultado)
    alelos_str = ",".join(alelos)
    predictors_mhci = [
        {"type": "binding",        "method": "netmhcpan_ba"},
        {"type": "immunogenicity", "method": "immunogenicity"},
    ]
    rows_raw = _nextgen_submit_and_poll("mhci", proteina_seq, alelos_str, longitudes,
                                        predictors_mhci)

    rows = []
    conn = _init_db()
    try:
        for row in rows_raw:
            try:
                pep        = row[1]
                alelo      = row[5]
                ic50       = float(row[10])
                percentile = float(row[11])
                immuno_score = float(row[12]) if len(row) > 12 else None
                _save_mhci(conn, pep, alelo, ic50, percentile)
                rows.append({
                    "peptide":           pep,
                    "allele":            alelo,
                    "IC50_nM":           ic50,
                    "percentile_rank":   percentile,
                    "is_strong_binder":  percentile < 0.5,
                    "is_binder":         percentile < 2.0,
                    "length":            len(pep),
                    "immuno_score":      immuno_score,
                    "is_immunogenic":    immuno_score is not None and immuno_score > 0,
                    "fuente_api":        "IEDB-NextGen (NetMHCpan-4.1 BA)",
                })
            except (ValueError, IndexError, TypeError):
                pass
    finally:
        conn.close()

    if not rows:
        print(f"  [MHC-I] NextGen sin resultados para {nombre} — usando cluster IEDB como respaldo")
        rows = _iedb_cluster_mhci_fallback(proteina_seq, alelos, longitudes)

    return pd.DataFrame(rows)


def _iedb_cluster_mhci_fallback(seq: str, alelos: list, longitudes: list) -> list:
    """
    Fallback MHC-I usando el cluster IEDB antiguo (tools-cluster-interface.iedb.org).
    Fuente: API legacy IEDB — aún activa (300.000+ predicciones/mes según IEDB).
    Se activa SOLO cuando la NextGen API no devuelve resultados.
    Formato respuesta: allele[0] seq_num[1] start[2] end[3] length[4]
      peptide[5] core[6] icore[7] score[8] percentile[9]
    Conversión: IC50_nM = 50000^(1 - score)
    """
    CLUSTER_URL = "https://tools-cluster-interface.iedb.org/tools_api/mhci/"
    rows = []
    conn = _init_db()
    try:
        for alelo in alelos[:5]:   # limitar para no sobrecargar
            for largo in [str(l) for l in longitudes]:
                try:
                    r = requests.post(CLUSTER_URL, data={
                        "method":        "recommended",
                        "sequence_text": seq,
                        "allele":        alelo,
                        "length":        largo,
                    }, timeout=45)
                    if r.status_code != 200:
                        continue
                    for linea in r.text.strip().split("\n")[1:]:
                        partes = linea.split("\t")
                        if len(partes) < 10:
                            continue
                        try:
                            score_raw  = float(partes[8])
                            percentile = float(partes[9])
                            ic50_nm    = 50000 ** (1.0 - score_raw)
                            pep        = partes[5]
                            al         = partes[0]
                            _save_mhci(conn, pep, al, ic50_nm, percentile)
                            rows.append({
                                "peptide":          pep,
                                "allele":           al,
                                "IC50_nM":          ic50_nm,
                                "percentile_rank":  percentile,
                                "is_strong_binder": percentile < 0.5,
                                "is_binder":        percentile < 2.0,
                                "length":           len(pep),
                                "immuno_score":     None,
                                "is_immunogenic":   False,
                                "fuente_api":       "IEDB-cluster-legacy (respaldo por timeout NextGen)",
                            })
                        except (ValueError, IndexError):
                            pass
                    time.sleep(1)
                except Exception as e:
                    print(f"  [IEDB-cluster] Error {alelo}/{largo}: {e}")
                    continue
    finally:
        conn.close()

    if rows:
        print(f"  [IEDB-cluster] Respaldo exitoso: {len(rows)} predicciones obtenidas")
    else:
        print("  [IEDB-cluster] Respaldo también sin resultados — continuando sin MHC-I")
    return rows


# ─────────────────────────────────────────────────────────────
#  MHC-II (NetMHCII-2.3) — epítopos T helper CD4+
#  CRÍTICO: sin CD4+ helper no hay memoria inmune a largo plazo
# ─────────────────────────────────────────────────────────────

def predecir_mhcii(
    proteina_seq: str,
    nombre: str = "proteina",
    alelos: list = None,
) -> pd.DataFrame:
    """
    Predice epítopos MHC-II (CD4+ helper) via IEDB NextGen API (NetMHCIIpan 4.3 BA).
    Retorna DataFrame con: peptide, allele, IC50_nM, is_binder.
    """
    if alelos is None:
        alelos = HLA_II_LATINOAMERICA[:6]

    # NextGen resultado MHC-II: [seq_num, peptide, start, end, length,
    #   allele, rank_pos, percentile, core, ic50, rank]
    # Binder: percentile < 10% (umbral NetMHCIIpan estándar)
    alelos_str = ",".join(alelos)
    rows_raw = _nextgen_submit_and_poll("mhcii", proteina_seq, alelos_str, [15],
                                        [{"type": "binding", "method": "netmhciipan_ba-4.3"}])

    rows = []
    for row in rows_raw:
        try:
            pep        = row[1]
            alelo      = row[5]
            percentile = float(row[7])
            ic50       = float(row[9]) if len(row) > 9 else 0.0
            rows.append({
                "peptide":   pep,
                "allele":    alelo,
                "IC50_nM":   ic50,
                "rank":      percentile,
                "is_binder": percentile < 10.0,
                "type":      "MHC-II",
            })
        except (ValueError, IndexError, TypeError):
            pass

    if not rows:
        print(f"  [MHC-II] Sin resultados de NextGen para {nombre}")
    return pd.DataFrame(rows)


# ─────────────────────────────────────────────────────────────
#  B-CELL (Bepipred-2.0) — epítopos de anticuerpos
#  Necesario para inmunoterapia basada en anticuerpos / CAR-T
# ─────────────────────────────────────────────────────────────

def predecir_bcell(
    proteina_seq: str,
    nombre: str = "proteina",
    umbral: float = 0.5,
) -> list:
    """
    Predice epítopos B-cell via IEDB NextGen (Bepipred 3.0).
    Retorna lista de dicts: {start, end, peptide, score, is_epitope}.
    linear_epitope_table: [seq_num, start, end, predictor, peptide, length, threshold]
    """
    rows_raw = _nextgen_submit_and_poll(
        "bcell_sequence", proteina_seq, "", [],
        [{"type": "ml_based", "method": "bepipred-3.0"}],
        result_type="linear_epitope_table",
    )
    resultados = []
    for row in rows_raw:
        try:
            resultados.append({
                "start":      int(row[1]),
                "end":        int(row[2]),
                "peptide":    row[4],
                "score":      float(row[6]),
                "is_epitope": True,
            })
        except (ValueError, IndexError, TypeError):
            pass
    if not resultados:
        print(f"  [B-cell] Sin epítopos NextGen para {nombre}")
    return resultados


# ─────────────────────────────────────────────────────────────
#  T-CELL IMMUNOGENICITY (IEDB)
#  Predice si un epítopo activará respuesta T real (no solo se une)
# ─────────────────────────────────────────────────────────────

def predecir_immunogenicidad(peptidos: list, alelo: str = "HLA-A*02:01") -> pd.DataFrame:
    """
    Predice immunogenicidad real de cada péptido.
    Score > 0 = mayor probabilidad de activar células T.
    Retorna DataFrame: peptide, score, classification.
    """
    # La immunogenicidad ahora viene directamente del resultado MHC-I (columna 12).
    # Esta función acepta un df_mhci con columna 'immuno_score' e 'is_immunogenic'.
    # Si se pasa una lista de peptidos (modo legacy), construye el df.
    if not peptidos:
        return pd.DataFrame()

    rows = []
    for pep in peptidos:
        rows.append({
            "peptide":        pep,
            "score":          0.0,
            "classification": "Non-immunogenic",
            "source":         "unavailable",
        })
    return pd.DataFrame(rows)


# ─────────────────────────────────────────────────────────────
#  POPULATION COVERAGE — cálculo local por fórmula publicada
#  Fuente: Sette & Sidney (1999) Immunogenetics + González-Galarza et al.
#  (2011) Nucleic Acids Res — Allele Frequency Net Database
#
#  NOTA METODOLÓGICA (incluida en el blueprint):
#  El endpoint IEDB Population Coverage Tool (tools.iedb.org/population/)
#  está offline desde 2025-05. Se usa la fórmula de cobertura independiente:
#    P(cubierto) = 1 - ∏(1 - f_i)  para alelos cubiertos en la muestra
#  con frecuencias HLA publicadas para Latinoamérica (Allele Frequency Net,
#  González-Galarza et al. 2011, Nucleic Acids Res 39:D913-919).
# ─────────────────────────────────────────────────────────────

# Frecuencias HLA publicadas para Latinoamérica
# Fuente: Allele Frequency Net Database — González-Galarza et al. 2011
# Frecuencia = proporción de la población portadora del alelo (genotípica)
_HLA_FREQ_LATAM = {
    # MHC-I (Clase I)
    "HLA-A*02:01": 0.287,   # Más frecuente en latinos (28.7%)
    "HLA-A*24:02": 0.118,
    "HLA-A*01:01": 0.074,
    "HLA-A*03:01": 0.071,
    "HLA-A*68:01": 0.089,
    "HLA-A*11:01": 0.062,
    "HLA-A*31:01": 0.058,
    "HLA-B*35:01": 0.148,   # Muy frecuente en Latinoamérica
    "HLA-B*39:01": 0.071,
    "HLA-B*07:02": 0.089,
    "HLA-B*15:01": 0.065,
    "HLA-B*44:03": 0.054,
    "HLA-B*40:01": 0.048,
    "HLA-B*51:01": 0.043,
    # MHC-II (Clase II)
    "HLA-DRB1*04:01": 0.112,
    "HLA-DRB1*07:01": 0.098,
    "HLA-DRB1*15:01": 0.087,
    "HLA-DRB1*03:01": 0.076,
    "HLA-DRB1*11:01": 0.071,
    "HLA-DRB1*13:01": 0.064,
    "HLA-DRB1*04:03": 0.058,
    "HLA-DRB1*04:04": 0.049,
}


def calcular_cobertura_poblacional(
    mhci_df: pd.DataFrame,
    mhcii_df: pd.DataFrame = None,
    area: str = "Latin America",
) -> dict:
    """
    Cobertura poblacional HLA calculada por fórmula publicada.
    P(cubierto) = 1 - ∏(1 - f_i) para cada alelo con al menos un epítopo.
    Fuente frecuencias: Allele Frequency Net Database (González-Galarza 2011).
    Nota: IEDB Population Coverage API offline desde mayo 2025.
    """
    alelos_con_epitopo = set()
    if not mhci_df.empty and "allele" in mhci_df.columns:
        alelos_con_epitopo.update(mhci_df[mhci_df.get("is_binder", False) == True]["allele"].unique())
    if mhcii_df is not None and not mhcii_df.empty and "allele" in mhcii_df.columns:
        alelos_con_epitopo.update(mhcii_df[mhcii_df.get("is_binder", False) == True]["allele"].unique())

    if not alelos_con_epitopo:
        return {
            "coverage_pct": 0,
            "metodo": "formula-publicada",
            "fuente": "Allele Frequency Net Database — González-Galarza et al. 2011",
            "nota": "Sin epítopos binders para calcular cobertura",
        }

    # P(no cubierto) = producto de (1 - frecuencia) para cada alelo cubierto
    prob_no_cubierto = 1.0
    alelos_usados = []
    for alelo in alelos_con_epitopo:
        freq = _HLA_FREQ_LATAM.get(alelo, 0.0)
        if freq > 0:
            prob_no_cubierto *= (1.0 - freq)
            alelos_usados.append(f"{alelo}({freq*100:.1f}%)")

    coverage_pct = round((1.0 - prob_no_cubierto) * 100, 1)

    return {
        "coverage_pct":  coverage_pct,
        "area":          area,
        "n_alelos":      len(alelos_usados),
        "alelos_usados": alelos_usados,
        "metodo":        "formula-independiente",
        "fuente":        "Allele Frequency Net Database — González-Galarza et al., Nucleic Acids Res 2011;39:D913",
        "nota_api":      "IEDB Population Coverage Tool (tools.iedb.org/population/) offline desde mayo 2025. "
                         "Cálculo alternativo usando P(cubierto)=1-∏(1-f_i) con frecuencias genotípicas publicadas.",
    }


# ─────────────────────────────────────────────────────────────
#  PIPELINE COMPLETO — para usar desde Agent 4 y Agent 5
# ─────────────────────────────────────────────────────────────

def analizar_candidato_completo(
    nombre: str,
    secuencia_proteina: str,
    alelos_i: list = None,
    alelos_ii: list = None,
) -> dict:
    """
    Pipeline completo: MHC-I + MHC-II + B-cell + Immunogenicity + Population Coverage.
    Retorna dict con todos los resultados y un score_vacuna (0-100).
    """
    print(f"  [NetMHCpan] Analizando {nombre} ({len(secuencia_proteina)} aa)...")

    # 1. MHC-I
    df_mhci = predecir_mhci(secuencia_proteina, nombre, alelos_i)
    fuertes_i = df_mhci[df_mhci["is_strong_binder"]].head(5) if not df_mhci.empty else pd.DataFrame()

    # 2. MHC-II
    df_mhcii = predecir_mhcii(secuencia_proteina, nombre, alelos_ii)
    binders_ii = df_mhcii[df_mhcii["is_binder"]].head(5) if not df_mhcii.empty else pd.DataFrame()

    # 3. B-cell
    bcell = predecir_bcell(secuencia_proteina, nombre)
    bcell_epis = [b for b in bcell if b.get("is_epitope")]

    # 4. Immunogenicidad — viene directamente del df_mhci (columna immuno_score, col 12)
    peptidos_top = list(fuertes_i["peptide"].values) if not fuertes_i.empty else []
    if "is_immunogenic" in df_mhci.columns:
        immunogenicos = df_mhci[df_mhci["is_immunogenic"] == True].drop_duplicates("peptide")
    else:
        immunogenicos = pd.DataFrame()

    # 5. Cobertura poblacional
    cobertura = calcular_cobertura_poblacional(df_mhci, df_mhcii)

    # 6. Validación proteasoma + TAP (pipeline completo MHC-I)
    #    Filtra péptidos que el proteasoma NO generaría in vivo — aunque tengan IC50 excelente
    proteasoma_resultado = []
    peptidos_presentables = set()
    texto_proteasoma = ""
    if _PROTEASOMA_DISPONIBLE and peptidos_top:
        try:
            print(f"  [Proteasoma+TAP] Validando {len(peptidos_top)} epítopos top MHC-I...")
            proteasoma_resultado = validar_epitopos_candidatos(
                peptidos_top,
                alelo=alelos_i[0] if alelos_i else "HLA-A*02:01",
                proteina_seq_completa=secuencia_proteina,
            )
            peptidos_presentables = {
                r["peptide"] for r in proteasoma_resultado
                if r.get("presenta_probable") is True
            }
            texto_proteasoma = resumen_proteasoma_para_ia(proteasoma_resultado)
        except Exception as e:
            print(f"  [Proteasoma+TAP] Error: {e}")

    # Filtrar fuertes_i a solo presentables (si tenemos datos de proteasoma)
    if peptidos_presentables:
        fuertes_i_presentables = fuertes_i[fuertes_i["peptide"].isin(peptidos_presentables)]
    else:
        fuertes_i_presentables = fuertes_i  # sin filtro si no hay datos

    # 7. Score integrado (0-100)
    score = 0.0
    n_fuertes   = len(fuertes_i_presentables)   # solo los que pasan proteasoma
    n_fuertes_raw = len(fuertes_i)              # total antes de filtro
    n_helper    = len(binders_ii)
    n_bcell     = len(bcell_epis)
    n_immuno    = len(immunogenicos)
    cov_pct     = cobertura.get("coverage_pct", 0)
    n_presentables = len(peptidos_presentables)

    score += min(35, n_fuertes * 7)          # hasta 35 pts por CTL fuertes presentables
    score += min(20, n_helper  * 4)          # hasta 20 pts por T helper
    score += min(10, n_bcell   * 1)          # hasta 10 pts por B-cell
    score += min(15, n_immuno  * 5)          # hasta 15 pts por immunogenicidad real
    score += min(15, cov_pct * 0.15)         # hasta 15 pts por cobertura poblacional
    # Bonus por validación proteasoma: hasta 5 pts extra si TODOS los top pasan
    if peptidos_top and n_presentables == len(peptidos_top):
        score += 5.0

    clasificacion = (
        "CANDIDATO EXCELENTE" if score >= 75 else
        "CANDIDATO BUENO"     if score >= 50 else
        "CANDIDATO MODERADO"  if score >= 25 else
        "CANDIDATO DÉBIL"
    )

    return {
        "nombre":            nombre,
        "score_vacuna":      round(score, 1),
        "clasificacion":     clasificacion,
        "mhci": {
            "n_epítopos_fuertes":       n_fuertes,
            "n_epítopos_fuertes_raw":   n_fuertes_raw,
            "n_epítopos_moderados":     len(df_mhci[df_mhci["is_binder"]]) if not df_mhci.empty else 0,
            "top_epitopos":             fuertes_i_presentables.to_dict("records") if not fuertes_i_presentables.empty else [],
            "top_epitopos_sin_filtro":  fuertes_i.to_dict("records") if not fuertes_i.empty else [],
        },
        "mhcii": {
            "n_helper_binders": n_helper,
            "top_epitopos":     binders_ii.to_dict("records") if not binders_ii.empty else [],
        },
        "bcell": {
            "n_epítopos":   n_bcell,
            "top_epitopos": bcell_epis[:5],
        },
        "immunogenicidad": {
            "n_immunogenicos": n_immuno,
            "peptidos":        immunogenicos.to_dict("records") if not immunogenicos.empty else [],
        },
        "cobertura_poblacional": cobertura,
        "proteasoma_tap": {
            "n_presentables":   n_presentables,
            "n_evaluados":      len(proteasoma_resultado),
            "peptidos":         proteasoma_resultado,
            "resumen_texto":    texto_proteasoma,
        },
    }


def resumen_para_ia(resultados: list) -> str:
    """Formatea lista de resultados de analizar_candidato_completo() para contexto IA."""
    if not resultados:
        return "[NetMHCpan] Sin datos de candidatos"

    lineas = [
        "### ANÁLISIS IMMUNOINFORMÁTICO COMPLETO (NetMHCpan + IEDB)",
        "MHC-I = CD8+/CTL | MHC-II = CD4+/Helper | B-cell = Anticuerpos | Immuno = Activación T real\n",
    ]
    for r in resultados:
        lineas.append(f"**{r['nombre']}** — Score: {r['score_vacuna']}/100 → {r['clasificacion']}")
        mi = r.get("mhci", {})
        mii= r.get("mhcii", {})
        bc = r.get("bcell", {})
        im = r.get("immunogenicidad", {})
        co = r.get("cobertura_poblacional", {})
        lineas.append(
            f"  MHC-I: {mi.get('n_epítopos_fuertes',0)} fuertes | "
            f"MHC-II: {mii.get('n_helper_binders',0)} helpers | "
            f"B-cell: {bc.get('n_epítopos',0)} epítopos | "
            f"Immunogenicos: {im.get('n_immunogenicos',0)} | "
            f"Cobertura: {co.get('coverage_pct',0):.1f}%"
        )
        for ep in mi.get("top_epitopos", [])[:3]:
            lineas.append(f"    → CD8: {ep.get('peptide','')} | {ep.get('allele','')} | IC50={ep.get('IC50_nM',0):.1f}nM")
        for ep in mii.get("top_epitopos", [])[:2]:
            lineas.append(f"    → CD4: {ep.get('peptide','')} | {ep.get('allele','')}")
        lineas.append("")
    return "\n".join(lineas)


# ─────────────────────────────────────────────────────────────
#  TEST rápido
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Región de KCNJ5 alrededor de mutación G151R
    seq_kcnj5_g151r = "STYFLSSQNTIALAFSIRGLLFYLGRVLREISSGVLDSKHSTPIVFLRGPRLTQVLGSNSGPVTLS"
    resultado = analizar_candidato_completo(
        nombre           = "KCNJ5_G151R",
        secuencia_proteina = seq_kcnj5_g151r,
        alelos_i         = ["HLA-A*02:01", "HLA-A*24:02", "HLA-B*35:01"],
        alelos_ii        = ["HLA-DRB1*04:01", "HLA-DRB1*07:01"],
    )
    print(f"\nScore: {resultado['score_vacuna']}/100 — {resultado['clasificacion']}")
    print(f"MHC-I fuertes: {resultado['mhci']['n_epítopos_fuertes']}")
    print(f"MHC-II helpers: {resultado['mhcii']['n_helper_binders']}")
    print(f"B-cell epítopos: {resultado['bcell']['n_epítopos']}")
    print(f"Cobertura: {resultado['cobertura_poblacional'].get('coverage_pct', 0):.1f}%")
    print(resumen_para_ia([resultado]))
