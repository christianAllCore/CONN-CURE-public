"""
proteasome_predictor.py — Predicción de procesamiento antígeno en la vía MHC-I.

POR QUÉ ES CRÍTICO:
  Un epítopo puede tener IC50 excelente en NetMHCpan (se une bien al HLA)
  pero nunca activar CTLs porque el proteasoma de la célula nunca lo genera.

  La vía de presentación MHC-I tiene 3 pasos en secuencia:
    1. PROTEASOMA  — corta la proteína en péptidos (estándar e inmunoproteasoma)
    2. TAP          — transporta los péptidos al RE (TAP1/TAP2 selectividad de secuencia)
    3. MHC-I        — carga el péptido y lo presenta en superficie

  Un péptido debe PASAR LOS 3 PASOS para ser presentado.
  IEDB tiene API gratuita que predice los 3 simultáneamente.

  EndPoint: https://tools.iedb.org/tools_api/processing/
  Retorna: cleavage_score + tap_score + mhc_score → processing_score combinado

INTEGRACIÓN EN PIPELINE:
  netmhcpan_client.analizar_candidato_completo() llama a este módulo.
  Un epítopo con processing_score < 0 es descartado como candidato vacuna
  aunque tenga IC50 < 50nM — porque el sistema inmune real nunca lo verá.
"""
import requests
import time
import json
import sqlite3
from pathlib import Path
from typing import Optional
import pandas as pd

CACHE_DIR = Path(__file__).parent.parent / "results" / "proteasome_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DB = CACHE_DIR / "processing_cache.db"

IEDB_PROCESSING_URL = "https://tools.iedb.org/tools_api/processing/"

# Umbrales de corte (basados en literatura IEDB)
UMBRAL_CLEAVAGE = 0.5    # score de clivaje proteasoma ≥ 0.5 = corte esperado
UMBRAL_TAP      = 0.0    # score TAP ≥ 0 = transporte esperado (escala log)
UMBRAL_TOTAL    = 0.0    # processing score total ≥ 0 = presentación probable


def _init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(CACHE_DB))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS processing_cache (
            peptide  TEXT,
            allele   TEXT,
            cleavage REAL,
            tap      REAL,
            mhc      REAL,
            total    REAL,
            PRIMARY KEY (peptide, allele)
        )
    """)
    conn.commit()
    return conn


def _get_cached(conn, peptide: str, allele: str) -> Optional[dict]:
    cur = conn.execute(
        "SELECT cleavage, tap, mhc, total FROM processing_cache WHERE peptide=? AND allele=?",
        (peptide, allele)
    )
    row = cur.fetchone()
    if row:
        return {"cleavage_score": row[0], "tap_score": row[1],
                "mhc_score": row[2], "processing_score": row[3]}
    return None


def _save_cache(conn, peptide: str, allele: str, datos: dict):
    try:
        conn.execute(
            "INSERT OR REPLACE INTO processing_cache VALUES (?,?,?,?,?,?)",
            (peptide, allele,
             datos.get("cleavage_score", 0), datos.get("tap_score", 0),
             datos.get("mhc_score", 0),      datos.get("processing_score", 0))
        )
        conn.commit()
    except Exception:
        pass


def predecir_procesamiento(
    proteina_seq: str,
    alelo: str = "HLA-A*02:01",
    metodo: str = "netmhcpan",
    longitud: int = 9,
) -> pd.DataFrame:
    """
    Predice el procesamiento completo (proteasoma → TAP → MHC-I) para todos los
    péptidos de longitud `longitud` dentro de `proteina_seq`.

    Retorna DataFrame con columnas:
      peptide, allele, cleavage_score, tap_score, mhc_score, processing_score,
      presenta_probable (bool), razon_rechazo
    """
    conn = _init_db()
    rows = []

    payload = {
        "method":        metodo,
        "sequence_text": proteina_seq,
        "allele":        alelo,
        "length":        str(longitud),
    }

    try:
        r = requests.post(IEDB_PROCESSING_URL, data=payload, timeout=120)
        if r.status_code == 200:
            for linea in r.text.strip().split("\n")[1:]:
                partes = linea.split("\t")
                if len(partes) < 8:
                    continue
                try:
                    pep      = partes[5]
                    cleavage = float(partes[6]) if len(partes) > 6 else 0.0
                    tap      = float(partes[7]) if len(partes) > 7 else 0.0
                    mhc      = float(partes[8]) if len(partes) > 8 else 0.0
                    total    = float(partes[9]) if len(partes) > 9 else 0.0

                    _save_cache(conn, pep, alelo, {
                        "cleavage_score":    cleavage,
                        "tap_score":         tap,
                        "mhc_score":         mhc,
                        "processing_score":  total,
                    })

                    # Determinar si es presentable y por qué falla si no
                    razon_rechazo = ""
                    if cleavage < UMBRAL_CLEAVAGE:
                        razon_rechazo = f"proteasoma_insuficiente(score={cleavage:.2f}<{UMBRAL_CLEAVAGE})"
                    elif tap < UMBRAL_TAP:
                        razon_rechazo = f"TAP_transporte_bajo(score={tap:.2f}<{UMBRAL_TAP})"
                    elif total < UMBRAL_TOTAL:
                        razon_rechazo = f"procesamiento_total_bajo(score={total:.2f}<{UMBRAL_TOTAL})"

                    rows.append({
                        "peptide":           pep,
                        "allele":            alelo,
                        "cleavage_score":    cleavage,
                        "tap_score":         tap,
                        "mhc_score":         mhc,
                        "processing_score":  total,
                        "presenta_probable": (total >= UMBRAL_TOTAL and
                                              cleavage >= UMBRAL_CLEAVAGE and
                                              tap >= UMBRAL_TAP),
                        "razon_rechazo":     razon_rechazo,
                    })
                except (ValueError, IndexError):
                    pass
        else:
            print(f"  [Proteasoma] HTTP {r.status_code}")
        time.sleep(1.5)
    except Exception as e:
        print(f"  [Proteasoma] Error: {e}")
    finally:
        conn.close()

    return pd.DataFrame(rows) if rows else pd.DataFrame()


def validar_epitopos_candidatos(
    peptidos: list,
    alelo: str = "HLA-A*02:01",
    proteina_seq_completa: str = "",
) -> list:
    """
    Valida una lista de péptidos concretos contra el pipeline de procesamiento.
    Si se provee la secuencia completa de la proteína, el contexto de clivaje
    del proteasoma es más preciso.

    Retorna lista de dicts enriquecidos con datos de procesamiento.
    """
    conn = _init_db()
    resultados = []

    for pep in peptidos:
        # Verificar caché primero
        cached = _get_cached(conn, pep, alelo)
        if cached:
            cached["peptide"] = pep
            cached["allele"]  = alelo
            cached["fuente"]  = "cache"
            cached["presenta_probable"] = cached["processing_score"] >= UMBRAL_TOTAL
            resultados.append(cached)
            continue

        # Si tenemos la secuencia completa, usar contexto
        seq_para_query = proteina_seq_completa if proteina_seq_completa else pep

        payload = {
            "method":        "netmhcpan",
            "sequence_text": seq_para_query,
            "allele":        alelo,
            "length":        str(len(pep)),
        }
        try:
            r = requests.post(IEDB_PROCESSING_URL, data=payload, timeout=60)
            if r.status_code == 200:
                for linea in r.text.strip().split("\n")[1:]:
                    partes = linea.split("\t")
                    if len(partes) >= 8 and len(partes) > 5 and partes[5].strip() == pep:
                        try:
                            cleavage = float(partes[6]) if len(partes) > 6 else 0.0
                            tap      = float(partes[7]) if len(partes) > 7 else 0.0
                            mhc      = float(partes[8]) if len(partes) > 8 else 0.0
                            total    = float(partes[9]) if len(partes) > 9 else 0.0

                            datos = {
                                "peptide":           pep,
                                "allele":            alelo,
                                "cleavage_score":    cleavage,
                                "tap_score":         tap,
                                "mhc_score":         mhc,
                                "processing_score":  total,
                                "presenta_probable": (total >= UMBRAL_TOTAL and
                                                      cleavage >= UMBRAL_CLEAVAGE),
                                "razon_rechazo":     "" if total >= UMBRAL_TOTAL else
                                                     f"total={total:.2f}",
                                "fuente":            "api",
                            }
                            _save_cache(conn, pep, alelo, datos)
                            resultados.append(datos)
                            break
                        except (ValueError, IndexError):
                            pass
            time.sleep(1.0)
        except Exception as e:
            print(f"  [Proteasoma] Error para {pep}: {e}")
            resultados.append({
                "peptide": pep, "allele": alelo,
                "processing_score": 0.0, "presenta_probable": None,
                "razon_rechazo": f"API_error: {e}", "fuente": "error",
            })

    conn.close()
    return resultados


def resumen_proteasoma_para_ia(resultados: list) -> str:
    """Formatea resultados para contexto de IA."""
    if not resultados:
        return "[Proteasoma] Sin datos de procesamiento"

    lineas = [
        "### VALIDACIÓN PIPELINE PROCESAMIENTO ANTÍGENO (Proteasoma → TAP → MHC-I)",
        "Un péptido DEBE pasar los 3 pasos para activar CTLs en la célula real.\n",
    ]

    presentables = [r for r in resultados if r.get("presenta_probable") is True]
    no_presentables = [r for r in resultados if r.get("presenta_probable") is False]
    sin_datos = [r for r in resultados if r.get("presenta_probable") is None]

    lineas.append(f"✅ PRESENTABLES: {len(presentables)} | ❌ NO PRESENTABLES: {len(no_presentables)} | ❓ Sin datos: {len(sin_datos)}\n")

    for r in presentables[:5]:
        lineas.append(f"✅ {r['peptide']} | {r.get('allele','')} | "
                      f"clivaje={r.get('cleavage_score',0):.2f} | "
                      f"TAP={r.get('tap_score',0):.2f} | "
                      f"total={r.get('processing_score',0):.2f}")

    if no_presentables:
        lineas.append("\n❌ PÉPTIDOS DESCARTADOS (no presentables por el sistema real):")
        for r in no_presentables[:5]:
            lineas.append(f"  ✗ {r['peptide']} — {r.get('razon_rechazo','')}")

    lineas.append(
        "\nIMPACTO: Solo los ✅ PRESENTABLES deben incluirse en el cassette ARNm final."
    )
    return "\n".join(lineas)


if __name__ == "__main__":
    # Test con péptidos candidatos APA
    peptidos_test = ["FSIRGLLFV", "KTVIGYRVI", "ALMTPVTTL"]
    print("Validando pipeline proteasoma → TAP → MHC-I...")
    resultados = validar_epitopos_candidatos(peptidos_test, alelo="HLA-A*02:01")
    print(resumen_proteasoma_para_ia(resultados))

