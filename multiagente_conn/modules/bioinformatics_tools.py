"""
bioinformatics_tools.py — Integración con APIs bioinformáticas gratuitas.

Qué hace: NetMHCpan (IEDB), AlphaFold, OpenTargets, UniProt — para predicción
          de epítopos, estructuras 3D y validación de dianas terapéuticas.
Qué necesita: requests, acceso a internet
Qué produce: scores de afinidad MHC, estructuras PDB, validación de targets.
"""

import requests
import json
import time
import datetime
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
import config

HEADERS = {
    "User-Agent": f"ConnCureBot/1.0 ({config.NCBI_EMAIL})",
    "Content-Type": "application/json",
    "Accept": "application/json",
}

CACHE_DIR = Path(__file__).parent.parent / "results" / "biotools_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Alelos HLA más comunes en población global
HLA_ALELOS_COMUNES = [
    "HLA-A*02:01",   # 40-50% caucásicos
    "HLA-A*01:01",   # 15% caucásicos
    "HLA-B*07:02",   # 15% caucásicos
    "HLA-A*24:02",   # frecuente asiáticos
    "HLA-A*03:01",   # 15% caucásicos
]

# ─────────────────────────────────────────────────────────────────────────────
#  Mutaciones driver del APA — definidas por posición + cambio aa
#  Las secuencias se DERIVAN dinámicamente de UniProt (no se hardcoded)
#  para garantizar que cualquier péptido downstream coincida con la proteína real.
#  Corrección 2026-05-18: KCNJ5 es P48544 (NO P48549 que era KCNJ3).
# ─────────────────────────────────────────────────────────────────────────────
MUTACIONES_APA = {
    "KCNJ5_G151R": {
        "uniprot":   "P48544",
        "gen":       "KCNJ5",
        "pos":       151,
        "aa_wt":     "G",
        "aa_mut":    "R",
        "descripcion": "Canal K+ Kir3.4 — G151R en filtro de selectividad (~40% APA)",
    },
    "KCNJ5_L168R": {
        "uniprot":   "P48544",
        "gen":       "KCNJ5",
        "pos":       168,
        "aa_wt":     "L",
        "aa_mut":    "R",
        "descripcion": "Canal K+ Kir3.4 — L168R alternativa (~5% APA)",
    },
    "CACNA1D_S410L": {
        "uniprot":   "Q01668",
        "gen":       "CACNA1D",
        "pos":       410,
        "aa_wt":     "S",
        "aa_mut":    "L",
        "descripcion": "Canal Ca2+ tipo L Cav1.3 — ganancia de función (~10% APA)",
    },
    "ATP1A1_L104R": {
        "uniprot":   "P05023",
        "gen":       "ATP1A1",
        "pos":       104,
        "aa_wt":     "L",
        "aa_mut":    "R",
        "descripcion": "Na+/K+ ATPasa alfa-1 (~7% APA)",
    },
}

# CYP11B2 NO es un neoantigeno (no tiene mutación somática) — es un TAA sobreexpresado
TAAS_APA = {
    "CYP11B2": {
        "uniprot":   "P19099",
        "gen":       "CYP11B2",
        "descripcion": "Aldosterona sintasa — sobreexpresada en >90% APA (TAA, no neoantigeno)",
    },
}


def _fetch_uniprot_sequence(accession: str, _cache: dict = {}) -> str:
    """
    Descarga la secuencia FASTA canónica de UniProt y la cachea en disco.
    Retorna solo los aminoácidos (sin header, una sola línea).
    """
    if accession in _cache:
        return _cache[accession]

    cache_file = CACHE_DIR / f"uniprot_{accession}.seq"
    if cache_file.exists():
        seq = cache_file.read_text(encoding="utf-8").strip()
        _cache[accession] = seq
        return seq

    url = f"https://rest.uniprot.org/uniprotkb/{accession}.fasta"
    try:
        r = requests.get(url, timeout=30, headers=HEADERS)
        r.raise_for_status()
        seq = "".join(r.text.split("\n")[1:]).strip()
        if seq:
            cache_file.write_text(seq, encoding="utf-8")
            _cache[accession] = seq
        return seq
    except Exception as e:
        print(f"  [UniProt] Error descargando {accession}: {e}")
        return ""


def extraer_9mers_neoantigen(uniprot_acc: str, pos_mutacion: int,
                              aa_wt: str, aa_mut: str,
                              k: int = 9) -> dict:
    """
    Extrae todos los k-mers (default 9-mers) que CONTIENEN la posición mutada,
    derivados de la proteína REAL de UniProt.

    Retorna:
        {
          "uniprot": str, "pos": int, "aa_wt": str, "aa_mut": str,
          "wt":  [{"peptido": str, "pos_start": int, "pos_mut_in_pep": int}, ...],
          "mut": [{"peptido": str, "pos_start": int, "pos_mut_in_pep": int}, ...],
          "verificado": bool   # True si pos_mutacion contiene aa_wt en UniProt
        }
    Si la proteína no se puede descargar o aa_wt no coincide → verificado=False.
    """
    proteina = _fetch_uniprot_sequence(uniprot_acc)
    if not proteina:
        return {"uniprot": uniprot_acc, "verificado": False, "error": "no se pudo descargar"}

    # Verificación: el residuo en pos_mutacion debe ser aa_wt
    idx = pos_mutacion - 1   # 1-indexed → 0-indexed
    if idx < 0 or idx >= len(proteina):
        return {"uniprot": uniprot_acc, "verificado": False,
                "error": f"posicion {pos_mutacion} fuera de rango (len={len(proteina)})"}
    if proteina[idx] != aa_wt:
        return {"uniprot": uniprot_acc, "verificado": False,
                "error": f"pos {pos_mutacion} es '{proteina[idx]}' en UniProt, no '{aa_wt}'"}

    # Generar el mutante
    proteina_mut = proteina[:idx] + aa_mut + proteina[idx + 1:]

    # Extraer todos los k-mers que contienen la posición mutada
    peps_wt = []
    peps_mut = []
    for offset in range(k):
        start = idx - (k - 1) + offset
        end = start + k
        if start < 0 or end > len(proteina):
            continue
        peps_wt.append({
            "peptido":         proteina[start:end],
            "pos_start":       start + 1,        # 1-indexed
            "pos_mut_in_pep":  (k - 1) - offset + 1,
        })
        peps_mut.append({
            "peptido":         proteina_mut[start:end],
            "pos_start":       start + 1,
            "pos_mut_in_pep":  (k - 1) - offset + 1,
        })

    return {
        "uniprot": uniprot_acc, "pos": pos_mutacion,
        "aa_wt": aa_wt, "aa_mut": aa_mut,
        "wt": peps_wt, "mut": peps_mut,
        "verificado": True,
        "proteina_len": len(proteina),
    }


def extraer_kmers_proteoma(uniprot_acc: str, k: int = 9, step: int = 1) -> list:
    """
    Genera todos los k-mers (default 9-mers) de una proteína completa.
    Útil para TAA como CYP11B2 que no tiene mutación específica.
    Retorna lista de dicts {"peptido", "pos_start"} en orden de posición.
    """
    proteina = _fetch_uniprot_sequence(uniprot_acc)
    if not proteina:
        return []

    out = []
    for i in range(0, len(proteina) - k + 1, step):
        pep = proteina[i:i + k]
        out.append({"peptido": pep, "pos_start": i + 1})
    return out


def validar_peptido_en_proteina(peptido: str, uniprot_acc: str,
                                 permitir_mutante: bool = True,
                                 mutacion: tuple = None) -> dict:
    """
    Asserción de seguridad: confirma que un péptido existe en la proteína declarada.

    Retorna {"ok": bool, "razon": str, "pos_en_proteina": int o None}.

    Si permitir_mutante=True y se pasa mutacion=(pos, aa_wt, aa_mut),
    también valida contra la versión mutada de la proteína.

    Esto debe llamarse antes de pasar un péptido a Kaggle/wet-lab para
    evitar el bug de péptidos sintéticos que no derivan de la proteína real.
    """
    proteina = _fetch_uniprot_sequence(uniprot_acc)
    if not proteina:
        return {"ok": False, "razon": f"no se pudo descargar {uniprot_acc}",
                "pos_en_proteina": None}

    # Buscar en WT
    if peptido in proteina:
        return {"ok": True, "razon": "match exacto en WT",
                "pos_en_proteina": proteina.index(peptido) + 1}

    # Si se permite mutante, buscar en proteina_mut
    if permitir_mutante and mutacion is not None:
        pos, aa_wt, aa_mut = mutacion
        idx = pos - 1
        if 0 <= idx < len(proteina) and proteina[idx] == aa_wt:
            proteina_mut = proteina[:idx] + aa_mut + proteina[idx + 1:]
            if peptido in proteina_mut:
                pos_pep = proteina_mut.index(peptido) + 1
                # ¿abarca la mutación?
                pep_end = pos_pep + len(peptido) - 1
                cubre_mutacion = (pos_pep <= pos <= pep_end)
                return {"ok": True,
                        "razon": "match en MUT (neoantígeno)" if cubre_mutacion else "match en MUT pero NO cubre la mutación",
                        "pos_en_proteina": pos_pep,
                        "cubre_mutacion": cubre_mutacion}

    return {"ok": False, "razon": f"péptido NO existe en {uniprot_acc}",
            "pos_en_proteina": None}


# ─────────────────────────────────────────────────────────────────────────────
#  Compatibilidad hacia atrás: SECUENCIAS_MUTADAS sigue exponiéndose pero
#  ahora se rellena dinámicamente desde UniProt en lugar de hardcoded.
# ─────────────────────────────────────────────────────────────────────────────
def _construir_secuencias_mutadas():
    """Construye SECUENCIAS_MUTADAS a partir de proteínas REALES de UniProt."""
    out = {}
    for clave, info in MUTACIONES_APA.items():
        data = extraer_9mers_neoantigen(
            info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
        )
        if not data.get("verificado"):
            print(f"  [SECUENCIAS] AVISO {clave}: no verificado — {data.get('error','?')}")
            continue
        # Para compatibilidad, exponemos la ventana de 25 aa centrada en la mutación
        idx = info["pos"] - 1
        proteina = _fetch_uniprot_sequence(info["uniprot"])
        ventana_wt = proteina[max(0, idx - 12): idx + 13]
        proteina_mut = proteina[:idx] + info["aa_mut"] + proteina[idx + 1:]
        ventana_mut = proteina_mut[max(0, idx - 12): idx + 13]
        out[clave] = {
            "wt":         ventana_wt,
            "mut":        ventana_mut,
            "gen":        info["gen"],
            "uniprot":    info["uniprot"],
            "pos":        info["pos"],
            "aa_wt":      info["aa_wt"],
            "aa_mut":     info["aa_mut"],
            "neoantigeno_9mers_mut": [p["peptido"] for p in data["mut"]],
            "neoantigeno_9mers_wt":  [p["peptido"] for p in data["wt"]],
            "descripcion": info["descripcion"],
            "fuente":      "uniprot_real_2026",
        }
    # CYP11B2 como TAA (no mutación) — todos los 9-mers de la proteína
    cyp11b2_kmers = extraer_kmers_proteoma("P19099", k=9)
    if cyp11b2_kmers:
        out["CYP11B2_TAA"] = {
            "gen":         "CYP11B2",
            "uniprot":     "P19099",
            "descripcion": "Aldosterona sintasa — sobreexpresada en >90% APA (TAA)",
            "kmers":       [p["peptido"] for p in cyp11b2_kmers],
            "fuente":      "uniprot_real_2026",
        }
    return out


# Lazy load: se construye al primer acceso, no en import
_SECUENCIAS_CACHE = None
def __getattr__(name):
    """Carga lazy de SECUENCIAS_MUTADAS para evitar I/O en import."""
    global _SECUENCIAS_CACHE
    if name == "SECUENCIAS_MUTADAS":
        if _SECUENCIAS_CACHE is None:
            _SECUENCIAS_CACHE = _construir_secuencias_mutadas()
        return _SECUENCIAS_CACHE
    raise AttributeError(f"module has no attribute {name!r}")


# ─────────────────────────────────────────────────────────────
#  IEDB — Predicción de epítopos MHC clase I y II
# ─────────────────────────────────────────────────────────────

def predecir_epitopos_mhci(secuencia: str, alelos: list = None,
                            longitudes: list = None) -> dict:
    """
    Usa IEDB REST API para predecir presentación MHC clase I.
    Scores < 0.5 percentil_rank = fuerte unión (buen candidato).
    """
    if alelos is None:
        alelos = HLA_ALELOS_COMUNES[:3]
    if longitudes is None:
        longitudes = [9, 10]   # 9-mers y 10-mers son los más comunes para MHCI

    url = "https://tools.iedb.org/tools_api/mhci/"
    resultados = []

    for alelo in alelos:
        for longitud in longitudes:
            try:
                payload = {
                    "method":    "ann",   # NetMHCpan
                    "sequence_text": secuencia,
                    "allele":    alelo,
                    "length":    str(longitud),
                }
                r = requests.post(url, data=payload,
                                  headers={"User-Agent": f"ConnCureBot/1.0 ({config.NCBI_EMAIL})"},
                                  timeout=60)
                if r.status_code == 200:
                    # El API devuelve texto tabulado
                    lineas = r.text.strip().split("\n")
                    for linea in lineas[1:]:   # saltar cabecera
                        partes = linea.split("\t")
                        if len(partes) >= 6:
                            try:
                                score = float(partes[5])   # percentil rank
                                if score <= 2.0:            # umbral: top 2% unidores
                                    resultados.append({
                                        "alelo":           alelo,
                                        "longitud":        longitud,
                                        "peptido":         partes[2] if len(partes) > 2 else "",
                                        "inicio":          int(partes[1]) if partes[1].isdigit() else 0,
                                        "score_ic50":      float(partes[4]) if len(partes) > 4 else 999,
                                        "percentil_rank":  score,
                                        "es_fuerte":       score <= 0.5,
                                    })
                            except (ValueError, IndexError):
                                pass
                time.sleep(1)   # respetar rate limit IEDB
            except Exception as e:
                resultados.append({"alelo": alelo, "error": str(e)})

    return {
        "secuencia_input": secuencia[:50] + "..." if len(secuencia) > 50 else secuencia,
        "n_epitopos_encontrados": len(resultados),
        "epitopos_fuertes": [e for e in resultados if e.get("es_fuerte")],
        "todos_epitopos":   sorted(resultados, key=lambda x: x.get("percentil_rank", 999))[:20],
        "timestamp": datetime.datetime.now().isoformat(),
    }


def predecir_epitopos_bcell(secuencia: str) -> dict:
    """Predice epítopos de células B (anticuerpos) con IEDB."""
    url = "https://tools.iedb.org/tools_api/bcell/"
    try:
        payload = {
            "method":        "Bepipred-2.0",
            "sequence_text": secuencia,
        }
        r = requests.post(url, data=payload,
                          headers={"User-Agent": f"ConnCureBot/1.0 ({config.NCBI_EMAIL})"},
                          timeout=60)
        if r.status_code == 200:
            lineas = r.text.strip().split("\n")
            epitopos = []
            for linea in lineas[1:]:
                partes = linea.split("\t")
                if len(partes) >= 3:
                    try:
                        score = float(partes[2])
                        if score >= 0.5:   # umbral Bepipred-2.0
                            epitopos.append({
                                "posicion":  int(partes[0]) if partes[0].isdigit() else 0,
                                "aminoacido": partes[1],
                                "score":     score,
                                "es_epitopo": score >= 0.5,
                            })
                    except (ValueError, IndexError):
                        pass
            return {"epitopos_bcell": epitopos, "n_total": len(epitopos)}
    except Exception as e:
        return {"error": str(e)}
    return {}


# ─────────────────────────────────────────────────────────────
#  AlphaFold — Estructuras proteicas
# ─────────────────────────────────────────────────────────────

def descargar_estructura_alphafold(uniprot_id: str, formato: str = "pdb") -> dict:
    """
    Descarga la estructura predicha por AlphaFold para una proteína.
    formato: 'pdb' o 'cif'
    """
    cache_file = CACHE_DIR / f"alphafold_{uniprot_id}.{formato}"
    if cache_file.exists():
        return {
            "uniprot":   uniprot_id,
            "cached":    True,
            "ruta_local": str(cache_file),
            "formato":   formato,
        }

    try:
        # Verificar que existe la predicción
        url_info = f"{config.ALPHAFOLD_BASE}/prediction/{uniprot_id}"
        r = requests.get(url_info, headers=HEADERS, timeout=30)
        if r.status_code != 200:
            return {"uniprot": uniprot_id, "error": f"HTTP {r.status_code}"}

        data = r.json()
        if not data:
            return {"uniprot": uniprot_id, "error": "Sin datos"}

        pred = data[0] if isinstance(data, list) else data
        url_struct = pred.get(f"{formato}Url") or pred.get("pdbUrl")
        if not url_struct:
            return {"uniprot": uniprot_id, "error": "URL de estructura no disponible"}

        r2 = requests.get(url_struct, timeout=60)
        if r2.status_code == 200:
            cache_file.write_bytes(r2.content)
            return {
                "uniprot":     uniprot_id,
                "cached":      False,
                "ruta_local":  str(cache_file),
                "formato":     formato,
                "n_bytes":     len(r2.content),
                "gene":        pred.get("gene", ""),
                "organism":    pred.get("organism", ""),
                "score_confianza": pred.get("confidenceAvgLocalScore", 0),
            }
    except Exception as e:
        return {"uniprot": uniprot_id, "error": str(e)}
    return {"uniprot": uniprot_id, "error": "Fallo desconocido"}


# ─────────────────────────────────────────────────────────────
#  OpenTargets — Validación de dianas terapéuticas
# ─────────────────────────────────────────────────────────────

ENSEMBL_IDS = {
    "KCNJ5":  "ENSG00000165660",
    "CYP11B2":"ENSG00000173292",
    "CACNA1D":"ENSG00000157542",
    "ATP1A1": "ENSG00000163399",
    "CTNNB1": "ENSG00000168036",
}

def consultar_opentargets(gen: str) -> dict:
    """Consulta OpenTargets para un gen: tractabilidad y enfermedades asociadas."""
    ensembl_id = ENSEMBL_IDS.get(gen)
    if not ensembl_id:
        return {"gen": gen, "error": "Ensembl ID desconocido"}

    query = """
    query($id: String!) {
      target(ensemblId: $id) {
        id approvedName
        associatedDiseases {
          rows { disease { name } score }
        }
        tractability { label modality value }
      }
    }
    """
    try:
        r = requests.post(
            config.OPENTARGETS_URL,
            json={"query": query, "variables": {"id": ensembl_id}},
            headers=HEADERS, timeout=30
        )
        if r.status_code != 200:
            return {"gen": gen, "error": f"HTTP {r.status_code}"}

        data = r.json().get("data", {}).get("target", {})
        enfermedades = [
            {"nombre": row["disease"]["name"], "score": row["score"]}
            for row in (data.get("associatedDiseases") or {}).get("rows", [])[:10]
        ]
        tractabilidad = [
            t for t in (data.get("tractability") or [])
            if t.get("value") is True
        ]
        return {
            "gen":           gen,
            "ensembl":       ensembl_id,
            "nombre_aprobado": data.get("approvedName", ""),
            "enfermedades_asociadas": enfermedades,
            "tractabilidad": tractabilidad,
            "es_drogable":   len(tractabilidad) > 0,
        }
    except Exception as e:
        return {"gen": gen, "error": str(e)}


# ─────────────────────────────────────────────────────────────
#  PIPELINE COMPLETO — Evaluar todos los candidatos APA
# ─────────────────────────────────────────────────────────────

def evaluar_candidatos_vacuna(guardar: bool = True) -> dict:
    """
    Ejecuta el pipeline completo: epítopos + estructuras + validación OpenTargets.
    Retorna dict con todos los resultados.
    """
    resultados = {
        "timestamp": datetime.datetime.now().isoformat(),
        "epitopos_mhci": {},
        "estructuras_alphafold": {},
        "validacion_opentargets": {},
    }

    # 1. Predicción de epítopos para cada mutación
    for mut_id, info in SECUENCIAS_MUTADAS.items():
        print(f"  [BIOTOOLS] Prediciendo epítopos para {mut_id}...")
        ep = predecir_epitopos_mhci(info["mut"])
        resultados["epitopos_mhci"][mut_id] = {
            **ep,
            "gen": info["gen"],
            "descripcion": info["descripcion"],
        }
        time.sleep(2)

    # 2. Estructuras AlphaFold para proteínas clave
    for gen, info in [("KCNJ5", SECUENCIAS_MUTADAS["KCNJ5_G151R"]),
                      ("CYP11B2", SECUENCIAS_MUTADAS["CYP11B2_TAA"])]:
        print(f"  [BIOTOOLS] Descargando estructura AlphaFold {gen}...")
        struct = descargar_estructura_alphafold(info["uniprot"])
        resultados["estructuras_alphafold"][gen] = struct
        time.sleep(1)

    # 3. Validación OpenTargets
    for gen in ["KCNJ5", "CYP11B2", "CACNA1D", "CTNNB1"]:
        print(f"  [BIOTOOLS] Consultando OpenTargets: {gen}...")
        ot = consultar_opentargets(gen)
        resultados["validacion_opentargets"][gen] = ot
        time.sleep(1)

    if guardar:
        out_dir = Path(__file__).parent.parent / "results" / "genomics"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / "biotools_evaluation.json"
        out_file.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  [BIOTOOLS] Resultados guardados en {out_file}")

    return resultados


# ─────────────────────────────────────────────────────────────
#  UTILIDADES
# ─────────────────────────────────────────────────────────────

def peptidos_9mer(secuencia: str) -> list[str]:
    """Genera todos los 9-mers posibles de una secuencia."""
    return [secuencia[i:i+9] for i in range(len(secuencia) - 8)]


def calcular_cobertura_poblacional(epitopos: list[dict]) -> float:
    """
    Estima la cobertura poblacional basada en los alelos HLA presentes.
    Simplificado: usa frecuencias de alelos en población general.
    """
    freq_alelos = {
        "HLA-A*02:01": 0.45,
        "HLA-A*01:01": 0.15,
        "HLA-B*07:02": 0.15,
        "HLA-A*24:02": 0.12,
        "HLA-A*03:01": 0.14,
    }
    alelos_cubiertos = set(e["alelo"] for e in epitopos if e.get("es_fuerte"))
    cobertura = 1.0
    for alelo in alelos_cubiertos:
        freq = freq_alelos.get(alelo, 0.05)
        cobertura *= (1 - freq)   # P(no cubierto por alelo)
    return round(1 - cobertura, 3)   # P(cubierto por al menos 1 alelo)
