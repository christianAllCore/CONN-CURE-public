"""
Interfaz con IEDB (Immune Epitope Database) — gratuito, sin clave.
Predice epitopos MHC-I y MHC-II usando NetMHCpan via API REST de IEDB.
Esto reemplaza hacer el proceso manualmente en iedb.org
"""
import requests
import time
import json
from pathlib import Path

CACHE_DIR = Path(__file__).parent.parent / "results" / "iedb_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

IEDB_MHCI_URL  = "https://tools.iedb.org/tools_api/mhci/"
IEDB_MHCII_URL = "https://tools.iedb.org/tools_api/mhcii/"

# Alelos HLA mas comunes en poblacion latinoamericana y mundial
ALELOS_MHCI_COMUNES = [
    "HLA-A*02:01",   # mas frecuente en caucasicos y latinos
    "HLA-A*24:02",   # frecuente en asiaticos y latinos
    "HLA-A*01:01",
    "HLA-B*07:02",
    "HLA-B*35:01",   # frecuente en latinoamerica
]

# ─────────────────────────────────────────────────────────────────────────────
#  PEPTIDOS_APA — derivados DINÁMICAMENTE de UniProt real.
#  Corrección 2026-05-19: la versión anterior tenía secuencias INVENTADAS
#  (KTVIGYRVI, NTISNRFLTL, FLVLNRKVYI, etc.) que NO existían en las proteínas
#  reales. Ahora se generan a partir de UniProt P48544 (KCNJ5), P19099 (CYP11B2),
#  Q01668 (CACNA1D), P05023 (ATP1A1), P35222 (CTNNB1).
# ─────────────────────────────────────────────────────────────────────────────

def _generar_peptidos_apa_dinamicos() -> dict:
    """Genera el diccionario de péptidos APA a partir de proteínas reales."""
    try:
        import sys
        from pathlib import Path
        proj_root = Path(__file__).parent.parent
        if str(proj_root) not in sys.path:
            sys.path.insert(0, str(proj_root))
        from modules.bioinformatics_tools import (
            MUTACIONES_APA, extraer_9mers_neoantigen, extraer_kmers_proteoma,
        )
    except ImportError:
        return {}

    out = {}
    # Neoantígenos centrados en cada mutación
    for mut_id, info in MUTACIONES_APA.items():
        data = extraer_9mers_neoantigen(
            info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
        )
        if data.get("verificado"):
            central = next((p for p in data["mut"] if p["pos_mut_in_pep"] == 5), None)
            if central:
                key = f"{info['gen']}_{info['aa_wt']}{info['pos']}{info['aa_mut']}_9mer"
                out[key] = central["peptido"]

    # CYP11B2 TAA — top 2 con anclajes HLA-A*02:01
    cyp = extraer_kmers_proteoma("P19099", k=9)
    cyp_a02 = [p["peptido"] for p in cyp
               if p["peptido"][1] in "LIVM" and p["peptido"][-1] in "LIV"]
    for i, p in enumerate(cyp_a02[:2]):
        out[f"CYP11B2_TAA_{i+1:02d}"] = p
    return out


_PEPTIDOS_CACHE = None
def obtener_peptidos_apa() -> dict:
    """Devuelve los peptidos APA generados dinamicamente desde UniProt."""
    global _PEPTIDOS_CACHE
    if _PEPTIDOS_CACHE is None:
        _PEPTIDOS_CACHE = _generar_peptidos_apa_dinamicos()
    return _PEPTIDOS_CACHE


def __getattr__(name):
    if name == "PEPTIDOS_APA":
        return obtener_peptidos_apa()
    raise AttributeError(f"module has no attribute {name!r}")


def predecir_epitopos_mhci(secuencia: str, nombre: str = "peptido", alelos: list = None) -> dict:
    """
    Predice epitopos MHC-I usando NetMHCpan via IEDB API.
    Devuelve lista de peptidos con score IC50 (nM) — <50nM = fuerte unión.
    """
    if alelos is None:
        alelos = ALELOS_MHCI_COMUNES[:3]   # top 3 para no sobrecargar

    # Sanear nombre: Windows no permite * : / \ en rutas
    def _safe(s): return s.replace("*","x").replace(":","").replace("/","_").replace("\\","_")
    cache_key = f"mhci_{_safe(nombre)}_{'_'.join(_safe(a) for a in alelos[:2])}"
    cache_file = CACHE_DIR / f"{cache_key}.json"
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    resultado = {"nombre": nombre, "secuencia": secuencia, "predicciones": [], "top_epitopos": []}

    # Intentar primero con MHCflurry 2.x (local, sin API, sin HTTP 405)
    try:
        from mhcflurry import Class1AffinityPredictor
        predictor = Class1AffinityPredictor.load()

        # Generar todos los 9-mers y 10-mers de la secuencia
        peptidos = []
        for largo in (9, 10):
            for i in range(len(secuencia) - largo + 1):
                pep = secuencia[i:i+largo]
                if len(pep) == largo:
                    peptidos.append(pep)

        alelos_mhcflurry = [a for a in alelos
                            if a.startswith("HLA-A") or a.startswith("HLA-B")]
        if not alelos_mhcflurry:
            alelos_mhcflurry = ["HLA-A*02:01", "HLA-A*24:02", "HLA-B*35:01"]

        predicciones_mhcf = []
        for alelo in alelos_mhcflurry:
            try:
                preds = predictor.predict(peptides=peptidos, allele=alelo)
                for pep, ic50 in zip(peptidos, preds):
                    ic50_nm = float(ic50)
                    predicciones_mhcf.append({
                        "alelo":   alelo,
                        "inicio":  0,
                        "peptido": pep,
                        "ic50_nM": ic50_nm,
                        "binder":  ic50_nm < 500,
                        "fuerte":  ic50_nm < 50,
                    })
            except Exception:
                continue

        if predicciones_mhcf:
            predicciones_mhcf.sort(key=lambda x: x["ic50_nM"])
            resultado["predicciones"]    = predicciones_mhcf[:50]
            resultado["top_epitopos"]    = [p for p in predicciones_mhcf if p["fuerte"]][:10]
            resultado["total_fuertes"]   = len([p for p in predicciones_mhcf if p["fuerte"]])
            resultado["total_moderados"] = len([p for p in predicciones_mhcf if p["binder"]])
            resultado["fuente"]          = "MHCflurry-2.x-local"
            cache_file.write_text(
                json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
            return resultado
    except ImportError:
        pass  # MHCflurry no instalado — continuar con IEDB API
    except Exception as e:
        resultado["warning_mhcflurry"] = str(e)

    # Fallback: IEDB cluster (el frontend tools.iedb.org puede estar caído)
    # Nuevo formato de respuesta: allele[0] seq_num[1] start[2] end[3] length[4]
    #   peptide[5] core[6] icore[7] score[8] percentile_rank[9]
    # Conversión score→IC50: IC50_nM = 50000^(1-score)  (fórmula NetMHCpan estándar)
    # Binder: percentile < 2%  |  Fuerte: percentile < 0.5%
    IEDB_CLUSTER = "https://tools-cluster-interface.iedb.org/tools_api/mhci/"
    try:
        predicciones = []
        for alelo in alelos:
            for largo in ("9", "10"):
                try:
                    payload = {
                        "method":        "recommended",
                        "sequence_text": secuencia,
                        "allele":        alelo,
                        "length":        largo,
                    }
                    r = requests.post(IEDB_CLUSTER, data=payload, timeout=45)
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
                            predicciones.append({
                                "alelo":      partes[0],
                                "inicio":     int(partes[2]),
                                "peptido":    partes[5],
                                "percentile": percentile,
                                "ic50_nM":    ic50_nm,
                                "binder":     percentile < 2.0,
                                "fuerte":     percentile < 0.5,
                            })
                        except (ValueError, IndexError):
                            pass
                    time.sleep(0.5)
                except Exception:
                    continue

        if predicciones:
            predicciones.sort(key=lambda x: x.get("percentile", 99))
            resultado["predicciones"]    = predicciones[:50]
            resultado["top_epitopos"]    = [p for p in predicciones if p.get("fuerte")][:10]
            resultado["total_fuertes"]   = len([p for p in predicciones if p.get("fuerte")])
            resultado["total_moderados"] = len([p for p in predicciones if p.get("binder")])
            resultado["fuente"]          = "IEDB-cluster"
        else:
            resultado["error"] = "IEDB cluster sin resultados"
    except Exception as e:
        resultado["error"] = str(e)

    # Solo cachear si hay resultados reales (no cachear fallos)
    if resultado.get("total_fuertes", 0) > 0 or resultado.get("predicciones"):
        cache_file.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(1)
    return resultado


def predecir_todos_peptidos_apa() -> dict:
    """Predice epitopos MHC-I para todos los peptidos candidatos del APA."""
    resultados = {}
    for nombre, secuencia in obtener_peptidos_apa().items():
        print(f"  [IEDB] Prediciendo epitopos MHC-I para {nombre}...")
        res = predecir_epitopos_mhci(secuencia, nombre=nombre)
        resultados[nombre] = res
        time.sleep(1.5)
    return resultados


def resumen_iedb_para_ia(resultados: dict) -> str:
    """Formatea predicciones IEDB para contexto de la IA."""
    lineas = ["### PREDICCION EPITOPOS MHC-I (NetMHCpan via IEDB API)"]
    lineas.append("IC50 < 50 nM = epitopo FUERTE (candidato vacuna) | IC50 < 500 nM = moderado\n")
    for nombre, res in resultados.items():
        if res.get("error"):
            lineas.append(f"- {nombre}: ERROR — {res['error']}")
            continue
        fuertes = res.get("total_fuertes", 0)
        moderados = res.get("total_moderados", 0)
        lineas.append(f"**{nombre}** ({res.get('secuencia','')}):")
        lineas.append(f"  Epitopos fuertes (<50nM): {fuertes} | Moderados (<500nM): {moderados}")
        for ep in res.get("top_epitopos", [])[:3]:
            lineas.append(f"  → {ep['peptido']} | {ep['alelo']} | IC50={ep['ic50_nM']:.1f}nM ({'FUERTE' if ep['fuerte'] else 'moderado'})")
    return "\n".join(lineas)
