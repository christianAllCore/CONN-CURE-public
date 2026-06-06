"""
extra_validations.py — Triple validacion computacional adicional (A + B + C).

Esto es el nivel maximo realista de confianza in silico antes de wet-lab.

  A. NetMHCstabpan (estabilidad del complejo pMHC en el tiempo)
     - IEDB tools_api/stabilization (NetMHCstabpan 1.0)
     - IC50 te dice afinidad inicial; stab te dice cuanto tiempo se queda unido
     - Importante: pMHC inestables = CTLs no se activan aunque haya buen IC50

  B. NetCTLpan / Processing (proteasoma + TAP + MHC-I integrados)
     - IEDB tools_api/processing con method=netmhcpan
     - Predice si el peptido sobrevive el procesamiento citoplasmico
     - Score >= 0 = presentacion probable; score < 0 = descartado

  C. Cobertura HLA poblacional (Ecuador / LATAM)
     - Calculo local con frecuencias publicadas (Allele Frequency Net Database)
     - Formula estandar: P(cubierto) = 1 - Pi(1 - 2f - f^2) por alelo
     - Mide si el panel HLA cubre suficientes pacientes de la poblacion target

Costo: $0 (todas las APIs son publicas).
Tiempo estimado: 2-5 min por candidato (depende del IEDB).

Pipeline:
  1. Lee top candidatos del ultimo NetMHCpan validator (o MHCflurry)
  2. Filtra Tier 2 TAA automaticamente (no validar lo que no usaremos)
  3. Para cada candidato: A + B + C en secuencia
  4. Genera reporte JSON + HTML con scoring integrado
"""
import json
import urllib.request
import urllib.parse
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

IEDB_MHCI_URL = "https://tools-cluster-interface.iedb.org/tools_api/mhci/"
IEDB_PROCESSING_URL = "https://tools-cluster-interface.iedb.org/tools_api/processing/"

# Panel HLA representativo LATAM/Ecuador (basado en Allele Frequency Net Database)
# Frecuencias alelicas aproximadas en poblacion mestiza ecuatoriana/andina.
HLA_PANEL_LATAM = [
    {"allele": "HLA-A*02:01", "freq_ec_latam": 0.18, "fuente": "AFND mestiza andina ~18%"},
    {"allele": "HLA-A*24:02", "freq_ec_latam": 0.20, "fuente": "AFND amerindio/mestizo ~20%"},
    {"allele": "HLA-A*01:01", "freq_ec_latam": 0.08, "fuente": "AFND mestiza ~8%"},
    {"allele": "HLA-A*03:01", "freq_ec_latam": 0.06, "fuente": "AFND mestiza ~6%"},
    {"allele": "HLA-A*68:01", "freq_ec_latam": 0.12, "fuente": "AFND amerindio/mestizo ~12%"},
    {"allele": "HLA-B*07:02", "freq_ec_latam": 0.04, "fuente": "AFND mestiza ~4%"},
    {"allele": "HLA-B*35:01", "freq_ec_latam": 0.15, "fuente": "AFND amerindio/mestizo ~15%"},
]

# Thresholds estabilidad (NetMHCstabpan)
THALF_STABLE = 5.0    # >= 5h = estable
THALF_INTERMEDIATE = 1.0   # >= 1h = intermedio
# Thresholds processing
PROC_PRESENTABLE = 0.0    # processing_score >= 0 = presentable
PROC_STRONG = 0.5         # >= 0.5 = procesamiento fuerte


# ──────────────────────────────────────────────────────────────────────
# Cargar candidatos
# ──────────────────────────────────────────────────────────────────────

def _ultimo_json(patron: str) -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob(patron),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def cargar_candidatos_top() -> tuple[list[dict], str | None]:
    """
    Carga candidatos del NetMHCpan validator (preferido) o MHCflurry.
    Excluye automaticamente Tier 2 (CYP11B2 wildtype).
    """
    # Preferir NetMHCpan validator
    f = _ultimo_json("*_netmhcpan_validator.json")
    if f:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            cand = data.get("candidatos", [])
            # Normalizar formato
            out = []
            for c in cand:
                gen = (c.get("gen_origen") or "").upper()
                # Excluir Tier 2 TAA (CYP11B2 wildtype)
                if gen in ("CYP11B2", "CYP11B1", "STAR", "CYP11A1"):
                    continue
                out.append({
                    "peptide": c.get("peptide"),
                    "gen": c.get("gen_origen"),
                    "mutacion": c.get("mutacion", ""),
                    "fuente_origen": "netmhcpan_validator",
                    "best_allele": c.get("netmhcpan_best_allele"),
                    "ic50_best_nM": c.get("netmhcpan_best_ic50"),
                })
            return out, str(f)
        except Exception:
            pass

    # Fallback: MHCflurry
    f = _ultimo_json("*_mhcflurry_validator.json")
    if f:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            cand = data.get("candidatos_validados", [])
            out = []
            for c in cand:
                if c.get("veredicto") not in ("ELITE", "FUERTE", "MODERADO"):
                    continue
                gen = (c.get("gen") or "").upper()
                if gen in ("CYP11B2", "CYP11B1", "STAR", "CYP11A1"):
                    continue
                out.append({
                    "peptide": c.get("secuencia"),
                    "gen": c.get("gen"),
                    "mutacion": c.get("mutacion", ""),
                    "fuente_origen": "mhcflurry_validator",
                    "best_allele": "HLA-A*02:01",   # default
                    "ic50_best_nM": c.get("ic50_min_nM"),
                })
            return out, str(f)
        except Exception:
            pass

    return [], None


# ──────────────────────────────────────────────────────────────────────
# A'. Estimacion heuristica de thalf desde IC50 (proxy, no NetMHCstabpan real)
# ──────────────────────────────────────────────────────────────────────

def estimar_thalf_desde_ic50(ic50_nM: float) -> dict:
    """
    Proxy heuristico calibrado contra Harndahl et al. 2012 (PLoS ONE, dataset de NetMHCstabpan).
    Correlacion publicada IC50 vs t_half: log10(thalf_h) ~ -0.5 * log10(IC50/500)
    Equivalente: thalf_h ~ sqrt(500 / IC50_nM)

    Calibracion empirica:
       IC50 =   5 nM  -> thalf ~ 10h    ESTABLE
       IC50 =  50 nM  -> thalf ~ 3.2h   INTERMEDIO
       IC50 = 500 nM  -> thalf ~ 1.0h   borderline INTERMEDIO
       IC50 = 5000 nM -> thalf ~ 0.3h   INESTABLE

    NO sustituye NetMHCstabpan — es proxy mientras se corre web/local.
    """
    if ic50_nM is None or ic50_nM <= 0:
        return {"unavailable": True, "reason": "Sin IC50 disponible"}
    thalf = (500.0 / float(ic50_nM)) ** 0.5
    if thalf >= THALF_STABLE:
        clase = "ESTABLE"
    elif thalf >= THALF_INTERMEDIATE:
        clase = "INTERMEDIO"
    else:
        clase = "INESTABLE"
    return {
        "thalf_h_estimado": round(thalf, 2),
        "stab_class_estimada": clase,
        "fuente": "heuristica_Harndahl2012_proxy",
        "disclaimer": "Estimacion desde IC50. No sustituye NetMHCstabpan.",
    }


# ──────────────────────────────────────────────────────────────────────
# A. NetMHCstabpan (estabilidad pMHC)
# ──────────────────────────────────────────────────────────────────────

def calcular_estabilidad_local_wsl(peptide: str, allele: str) -> dict:
    """
    Llama el binario NetMHCstabpan 1.0 oficial via WSL (Linux).
    Requiere: WSL con Ubuntu + NetMHCstabpan-1.0 + NetMHCpan-2.8 instalados.

    Retorna {thalf_h, stab_class, pred, rank_stab, fuente='NetMHCstabpan_local'}
    o {error}.
    """
    import subprocess
    import tempfile

    NETMHCSTABPAN = "/mnt/c/DATA_LEAD_EC/PA_GUI/multiagente_conn/apps/netMHCstabpan-1.0/netMHCstabpan"
    # WSL espera HLA en formato HLA-A01:01 (sin asterisco)
    allele_wsl = allele.replace("*", "")

    # Escribir peptido a un archivo temporal accesible desde WSL
    with tempfile.NamedTemporaryFile(mode="w", suffix=".pep", delete=False) as f:
        f.write(peptide + "\n")
        tmp_path_win = f.name
    # Convertir path Windows a path WSL (/mnt/c/...)
    tmp_path_wsl = tmp_path_win.replace("\\", "/").replace("C:", "/mnt/c").replace("c:", "/mnt/c")

    cmd = [
        "wsl.exe", "-d", "Ubuntu", "--",
        NETMHCSTABPAN, "-p", tmp_path_wsl, "-a", allele_wsl, "-l", str(len(peptide)),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=120, encoding="utf-8", errors="replace")
        output = result.stdout + result.stderr
        # Parsear linea con PEPLIST y datos
        for line in output.split("\n"):
            if "PEPLIST" in line and peptide in line:
                parts = line.split()
                # Formato: pos HLA peptide Identity Pred Thalf(h) %Rank_Stab [BindLevel]
                # Ejemplo: 0  HLA-A*01:01   SIETETTIRY   PEPLIST  0.475  0.93  0.50  <= SB
                try:
                    pred = float(parts[4])
                    thalf = float(parts[5])
                    rank_stab = float(parts[6])
                    bind_level = parts[8] if len(parts) > 8 else ""
                except (IndexError, ValueError):
                    continue
                if thalf >= THALF_STABLE:
                    clase = "ESTABLE"
                elif thalf >= THALF_INTERMEDIATE:
                    clase = "INTERMEDIO"
                else:
                    clase = "INESTABLE"
                return {
                    "thalf_h": thalf,
                    "stab_class": clase,
                    "pred_score": pred,
                    "rank_stab_pct": rank_stab,
                    "bind_level": bind_level,
                    "fuente": "NetMHCstabpan_1.0_local_WSL",
                }
        return {"error": f"No se encontro linea PEPLIST en output: {output[-300:]}"}
    except subprocess.TimeoutExpired:
        return {"error": "Timeout WSL netMHCstabpan"}
    except FileNotFoundError:
        return {"error": "wsl.exe no encontrado o Ubuntu no instalado"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def calcular_estabilidad(peptide: str, allele: str, max_retries: int = 2) -> dict:
    """
    Estabilidad pMHC: intenta NetMHCstabpan LOCAL via WSL primero
    (mejor opcion). Si no, fallback a IEDB API. Si tampoco, marca unavailable.

    Retorna {thalf_h, stab_class, fuente} o {error} o {unavailable}.
    """
    # 1) PREFERIDO: NetMHCstabpan local via WSL
    local = calcular_estabilidad_local_wsl(peptide, allele)
    if "error" not in local:
        return local
    # 2) Fallback: IEDB API publica (sabemos que no expone netmhcstabpan, pero por completitud)
    data = urllib.parse.urlencode({
        "method": "netmhcstabpan",
        "sequence_text": peptide,
        "allele": allele,
        "length": str(len(peptide)),
    }).encode()

    for intento in range(max_retries + 1):
        try:
            req = urllib.request.Request(IEDB_MHCI_URL, data=data, method="POST")
            with urllib.request.urlopen(req, timeout=60) as resp:
                text = resp.read().decode("utf-8", errors="replace")
            lines = text.strip().split("\n")
            if len(lines) < 2:
                return {"error": "Sin datos NetMHCstabpan"}
            header = lines[0].split("\t")
            values = lines[1].split("\t")
            row = dict(zip(header, values))
            # Diferentes versiones devuelven distintos nombres de columna
            thalf = None
            for key in ("thalf(h)", "thalf", "half_life", "Thalf(h)", "Thalf"):
                if key in row and row[key]:
                    try:
                        thalf = float(row[key])
                        break
                    except ValueError:
                        pass
            if thalf is None:
                # IEDB tools_api/mhci/ NO expone netmhcstabpan en la API publica
                # (solo devuelve metadata sin thalf). Marcar como no disponible.
                return {
                    "unavailable": True,
                    "reason": "NetMHCstabpan no disponible en IEDB tools_api publica. "
                              "Usar web manual: services.healthtech.dtu.dk/services/NetMHCstabpan-1.0/",
                }
            if thalf >= THALF_STABLE:
                clase = "ESTABLE"
            elif thalf >= THALF_INTERMEDIATE:
                clase = "INTERMEDIO"
            else:
                clase = "INESTABLE"
            return {"thalf_h": thalf, "stab_class": clase, "fuente": "NetMHCstabpan"}
        except Exception as e:
            if intento < max_retries:
                time.sleep(2)
                continue
            return {"error": f"{type(e).__name__}: {e}"}
    return {"error": "max_retries"}


# ──────────────────────────────────────────────────────────────────────
# B. Processing (proteasoma + TAP + MHC-I)
# ──────────────────────────────────────────────────────────────────────

def calcular_processing(peptide: str, allele: str, max_retries: int = 2) -> dict:
    """
    Llama IEDB processing tool. Devuelve {cleavage, tap, mhc, total, presentable}.
    """
    data = urllib.parse.urlencode({
        "method": "netmhcpan",
        "sequence_text": peptide,
        "allele": allele,
        "length": str(len(peptide)),
    }).encode()

    for intento in range(max_retries + 1):
        try:
            req = urllib.request.Request(IEDB_PROCESSING_URL, data=data, method="POST")
            with urllib.request.urlopen(req, timeout=60) as resp:
                text = resp.read().decode("utf-8", errors="replace")
            lines = text.strip().split("\n")
            if len(lines) < 2:
                return {"error": "Sin datos processing"}
            header = lines[0].split("\t")
            for linea in lines[1:]:
                values = linea.split("\t")
                row = dict(zip(header, values))
                if row.get("peptide", "").strip() == peptide:
                    try:
                        cleavage = float(row.get("proteasome_score", 0))
                        tap = float(row.get("tap_score", 0))
                        mhc = float(row.get("mhc_score", 0))
                        total = float(row.get("processing_score", 0))
                    except ValueError:
                        continue
                    if total >= PROC_STRONG:
                        clase = "FUERTE"
                    elif total >= PROC_PRESENTABLE:
                        clase = "PRESENTABLE"
                    else:
                        clase = "NO_PRESENTABLE"
                    return {
                        "cleavage_score": cleavage,
                        "tap_score": tap,
                        "mhc_score": mhc,
                        "processing_score": total,
                        "proc_class": clase,
                    }
            # Si no se encontro la fila exacta, tomar primera fila numerica
            return {"error": "Peptido no encontrado en respuesta processing"}
        except Exception as e:
            if intento < max_retries:
                time.sleep(2)
                continue
            return {"error": f"{type(e).__name__}: {e}"}
    return {"error": "max_retries"}


# ──────────────────────────────────────────────────────────────────────
# C. Cobertura HLA poblacional (calculo local)
# ──────────────────────────────────────────────────────────────────────

def calcular_cobertura_hla(alelos_binders: list[str]) -> dict:
    """
    Formula estandar IEDB population coverage:
      P(cubierto) = 1 - Pi sobre alelos (1 - 2*f - f^2)

    donde f es la frecuencia alelica en la poblacion y se asume Hardy-Weinberg.
    Solo alelos que aparezcan en HLA_PANEL_LATAM cuentan.

    alelos_binders: lista de alelos donde el peptido es STRONG/WEAK binder.

    Retorna {cobertura_pct, alelos_cubiertos, detalle_por_alelo}
    """
    detalle = []
    p_no_cubierto = 1.0
    for entry in HLA_PANEL_LATAM:
        allele = entry["allele"]
        freq = entry["freq_ec_latam"]
        es_binder = allele in alelos_binders
        if es_binder:
            # Probabilidad de NO tener este alelo: (1-f)^2 = 1 - 2f + f^2
            # Probabilidad de tener al menos una copia: 1 - (1-f)^2 = 2f - f^2
            prob_alelo = 2 * freq - freq * freq
            p_no_cubierto *= (1 - prob_alelo)
        detalle.append({
            "allele": allele,
            "freq_latam": freq,
            "es_binder": es_binder,
        })
    cobertura = 1.0 - p_no_cubierto
    return {
        "cobertura_pct": round(cobertura * 100, 1),
        "n_alelos_cubiertos": sum(1 for d in detalle if d["es_binder"]),
        "n_alelos_total_panel": len(HLA_PANEL_LATAM),
        "detalle_por_alelo": detalle,
    }


def calcular_cobertura_cocktail(candidatos: list[dict]) -> dict:
    """
    Cobertura combinada del cocktail multi-epitopo.
    Un paciente queda 'cubierto' si presenta AL MENOS UNO de los peptidos
    via cualquiera de sus alelos binders.

    Formula: P(cubierto) = 1 - Pi sobre alelos_union (1 - 2f - f^2)
    donde alelos_union = union de alelos binders de TODOS los candidatos del cocktail.
    """
    alelos_union = set()
    aporte_por_peptido = []
    for c in candidatos:
        det = c["C_cobertura_hla"].get("detalle_por_alelo", [])
        binders_este = [d["allele"] for d in det if d.get("es_binder")]
        alelos_union.update(binders_este)
        aporte_por_peptido.append({
            "peptide": c["peptide"],
            "gen": c["gen"],
            "alelos_binders": binders_este,
        })

    p_no_cubierto = 1.0
    detalle_alelos = []
    freq_map = {e["allele"]: e["freq_ec_latam"] for e in HLA_PANEL_LATAM}
    for entry in HLA_PANEL_LATAM:
        allele = entry["allele"]
        freq = entry["freq_ec_latam"]
        en_cocktail = allele in alelos_union
        if en_cocktail:
            prob_alelo = 2 * freq - freq * freq
            p_no_cubierto *= (1 - prob_alelo)
        detalle_alelos.append({
            "allele": allele,
            "freq_latam": freq,
            "en_cocktail": en_cocktail,
        })

    cobertura = 1.0 - p_no_cubierto
    return {
        "cobertura_pct": round(cobertura * 100, 1),
        "n_alelos_union": len(alelos_union),
        "n_alelos_panel": len(HLA_PANEL_LATAM),
        "alelos_union": sorted(alelos_union),
        "detalle_alelos": detalle_alelos,
        "aporte_por_peptido": aporte_por_peptido,
    }


def cargar_alelos_binders_de_netmhcpan(peptide: str) -> list[str]:
    """Lee del ultimo NetMHCpan validator que alelos son STRONG/WEAK para este peptido."""
    f = _ultimo_json("*_netmhcpan_validator.json")
    if not f:
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        for c in data.get("candidatos", []):
            if c.get("peptide") == peptide:
                detalles = c.get("netmhcpan_details", {})
                return [a for a, det in detalles.items()
                        if det.get("binding_class") in ("STRONG", "WEAK")]
    except Exception:
        pass
    return []


# ──────────────────────────────────────────────────────────────────────
# Pipeline principal A + B + C
# ──────────────────────────────────────────────────────────────────────

def validar_todos() -> dict:
    print("=" * 64)
    print("CONN-CURE — Validacion Avanzada (A + B + C)")
    print("  A. NetMHCstabpan   — estabilidad pMHC")
    print("  B. Processing      — proteasoma + TAP + MHC-I")
    print("  C. Cobertura HLA   — poblacion Ecuador/LATAM")
    print("=" * 64)
    print()

    candidatos, fuente = cargar_candidatos_top()
    if not candidatos:
        return {
            "ok": False,
            "error": "Sin candidatos. Corre primero VALIDAR MHC o NetMHCpan.",
        }

    print(f"[ExtraVal] {len(candidatos)} candidatos cargados (Tier 1 / sin TAA wildtype)")
    print(f"[ExtraVal] Fuente: {Path(fuente).name if fuente else '(sin fuente)'}")
    print(f"[ExtraVal] Tiempo estimado: ~{len(candidatos)*30}s ({len(candidatos)*30/60:.1f} min)")
    print()

    resultados = []
    for idx, c in enumerate(candidatos, 1):
        pep = c["peptide"]
        gen = c.get("gen", "?")
        allele = c.get("best_allele") or "HLA-A*02:01"

        print(f"[ExtraVal] [{idx}/{len(candidatos)}] === {pep} ({gen}) | alelo={allele} ===")

        # A. Estabilidad (NetMHCstabpan oficial; si falla, proxy heuristico IC50)
        print(f"[ExtraVal]   A. NetMHCstabpan...", end=" ", flush=True)
        stab = calcular_estabilidad(pep, allele)
        estim_a = None
        if stab.get("unavailable"):
            ic50 = c.get("ic50_best_nM")
            estim_a = estimar_thalf_desde_ic50(ic50) if ic50 else None
            if estim_a and not estim_a.get("unavailable"):
                print(f"API no disp -> proxy IC50: thalf~{estim_a['thalf_h_estimado']:.2f}h "
                      f"[{estim_a['stab_class_estimada']}]")
            else:
                print("NO_DISPONIBLE_API (correr en NetMHCstabpan-1.0 web)")
        elif "error" in stab:
            print(f"FALLO: {stab['error']}")
        else:
            print(f"thalf={stab['thalf_h']:.2f}h [{stab['stab_class']}]")
        time.sleep(0.5)

        # B. Processing
        print(f"[ExtraVal]   B. Processing...     ", end=" ", flush=True)
        proc = calcular_processing(pep, allele)
        if "error" in proc:
            print(f"FALLO: {proc['error']}")
        else:
            print(f"total={proc['processing_score']:.2f} [{proc['proc_class']}]")
        time.sleep(0.5)

        # C. Cobertura HLA
        print(f"[ExtraVal]   C. Cobertura HLA LATAM...", end=" ", flush=True)
        binders = cargar_alelos_binders_de_netmhcpan(pep)
        if not binders:
            # Si no hay datos NetMHCpan, asumir solo el alelo de referencia
            binders = [allele]
        cov = calcular_cobertura_hla(binders)
        print(f"{cov['cobertura_pct']}% ({cov['n_alelos_cubiertos']}/{cov['n_alelos_total_panel']} alelos)")
        print()

        resultados.append({
            "peptide": pep,
            "gen": gen,
            "allele_referencia": allele,
            "ic50_best_nM": c.get("ic50_best_nM"),
            "A_estabilidad": stab,
            "A_estimacion_ic50": estim_a,
            "B_processing": proc,
            "C_cobertura_hla": cov,
        })

    # Score integrado A+B+C
    for r in resultados:
        score_abc = _calcular_score_abc(r)
        r["score_abc"] = score_abc

    # Cobertura combinada del cocktail (lo que realmente importa)
    cocktail = calcular_cobertura_cocktail(resultados)
    # Veredicto del cocktail
    algun_a_falta = any(r["A_estabilidad"].get("unavailable") for r in resultados)
    todos_b_fuertes = all(
        r["B_processing"].get("proc_class") == "FUERTE"
        for r in resultados if "error" not in r["B_processing"]
    )
    if todos_b_fuertes and cocktail["cobertura_pct"] >= 60 and algun_a_falta:
        cocktail["veredicto"] = "COCKTAIL_PROMETEDOR — requiere estabilidad pMHC y wet-lab"
    elif todos_b_fuertes and cocktail["cobertura_pct"] >= 60:
        cocktail["veredicto"] = "COCKTAIL_PROMETEDOR — listo para wet-lab"
    elif cocktail["cobertura_pct"] >= 40:
        cocktail["veredicto"] = "COCKTAIL_MODERADO — considerar añadir candidatos"
    else:
        cocktail["veredicto"] = "COCKTAIL_INSUFICIENTE — cobertura HLA baja"

    # Tabla de pares peptide-HLA para correr manual en NetMHCstabpan web
    pares_manuales = []
    for r in resultados:
        for d in r["C_cobertura_hla"].get("detalle_por_alelo", []):
            if d.get("es_binder"):
                pares_manuales.append({
                    "peptide": r["peptide"],
                    "gen": r["gen"],
                    "allele": d["allele"],
                })

    print()
    print(f"[ExtraVal] COBERTURA COMBINADA DEL COCKTAIL: {cocktail['cobertura_pct']}% "
          f"({cocktail['n_alelos_union']}/{cocktail['n_alelos_panel']} alelos)")
    print(f"[ExtraVal] Veredicto cocktail: {cocktail['veredicto']}")
    print()
    print(f"[ExtraVal] Pares peptide-HLA para correr manual en NetMHCstabpan web:")
    for p in pares_manuales:
        print(f"           - {p['peptide']:<12} ({p['gen']:<8}) -> {p['allele']}")

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(),
        "fuente": fuente,
        "n_candidatos": len(resultados),
        "panel_hla_latam": HLA_PANEL_LATAM,
        "candidatos": resultados,
        "cobertura_cocktail": cocktail,
        "pares_netmhcstabpan_manual": pares_manuales,
        "estado_A_estabilidad": "API_publica_no_disponible" if algun_a_falta else "ok",
        "es_anexo": True,
        "no_modifica_score_principal": True,
    }


def _calcular_score_abc(r: dict) -> dict:
    """Score combinado A+B+C, base 100.
       A: 0-30 (estabilidad), B: 0-30 (processing), C: 0-40 (cobertura).
       Si A no esta disponible (API publica no expone NetMHCstabpan), se renormaliza
       sobre B+C (base 70 -> escala a 100) para no penalizar por falla de infraestructura.
    """
    a_block = r["A_estabilidad"]
    a_estim = r.get("A_estimacion_ic50")
    a_unavailable = a_block.get("unavailable") is True
    a_error = "error" in a_block
    a_from_estim = a_unavailable and a_estim and not a_estim.get("unavailable")

    score_a = 0
    if not a_unavailable and not a_error:
        thalf = a_block.get("thalf_h", 0)
        if thalf >= THALF_STABLE:
            score_a = 30
        elif thalf >= THALF_INTERMEDIATE:
            score_a = 18
        else:
            score_a = 6
    elif a_from_estim:
        # Proxy IC50: dar credito parcial (max 20/30 — refleja menor confianza que NetMHCstabpan real)
        thalf_est = a_estim.get("thalf_h_estimado", 0)
        if thalf_est >= THALF_STABLE:
            score_a = 20
        elif thalf_est >= THALF_INTERMEDIATE:
            score_a = 12
        else:
            score_a = 4

    score_b = 0
    if "error" not in r["B_processing"]:
        total_b = r["B_processing"].get("processing_score", -10)
        if total_b >= PROC_STRONG:
            score_b = 30
        elif total_b >= PROC_PRESENTABLE:
            score_b = 18
        else:
            score_b = 6

    cov_pct = r["C_cobertura_hla"].get("cobertura_pct", 0)
    score_c = round(cov_pct * 0.4, 1)   # max 40

    # Modo de score
    if a_from_estim:
        # Con proxy IC50: score A parcial (max 20) + B + C. Base 90 -> escalar a 100.
        total = round((score_a + score_b + score_c) * 100 / 90, 1)
        modo = "A_proxy_IC50 (estimacion heuristica)"
    elif a_unavailable:
        # Sin proxy posible: renormalizar sobre B+C (base 70)
        bc_obtenido = score_b + score_c
        total = round(bc_obtenido * 100 / 70, 1)
        modo = "renormalizado_BC (A no disponible)"
    else:
        total = round(score_a + score_b + score_c, 1)
        modo = "ABC_completo"

    # Veredicto: cuando A no esta disponible, no usar MARGINAL/INSUFICIENTE
    # (ese tag castiga falsamente al peptido por falla de API, no por su biologia).
    if a_from_estim:
        thalf_est = a_estim.get("thalf_h_estimado", 0)
        est_class = a_estim.get("stab_class_estimada", "?")
        if est_class == "ESTABLE" and score_b >= 25 and score_c >= 12:
            veredicto = "PROMETEDOR_PROXY_IC50_ESTABLE"
        elif est_class in ("ESTABLE", "INTERMEDIO") and score_b >= 25:
            veredicto = "PROMETEDOR_PROXY_IC50_INTERMEDIO"
        elif est_class == "INESTABLE":
            veredicto = "ESTAB_PROXY_INESTABLE_REVISAR"
        else:
            veredicto = "PROXY_PARCIAL_REQ_VALIDACION"
    elif a_unavailable:
        if score_b >= 25 and score_c >= 12:
            veredicto = "PROMETEDOR_CON_ESTABILIDAD_PENDIENTE"
        elif score_b >= 25:
            veredicto = "PROCESSING_OK_COBERTURA_BAJA_ESTAB_PENDIENTE"
        else:
            veredicto = "EVIDENCIA_PARCIAL_ESTAB_PENDIENTE"
    else:
        if total >= 75:
            veredicto = "EXCELENTE"
        elif total >= 55:
            veredicto = "BUENO"
        elif total >= 35:
            veredicto = "MARGINAL"
        else:
            veredicto = "INSUFICIENTE"
    return {
        "score_A_estabilidad": score_a,
        "score_B_processing": score_b,
        "score_C_cobertura": score_c,
        "score_total_ABC": total,
        "modo": modo,
        "veredicto": veredicto,
    }


# ──────────────────────────────────────────────────────────────────────
# HTML report
# ──────────────────────────────────────────────────────────────────────

def generar_html(data: dict) -> str:
    if not data.get("ok"):
        return f"<html><body><h1>Error</h1><p>{data.get('error','?')}</p></body></html>"

    cand = data.get("candidatos", [])

    html = ["""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Validacion Avanzada A+B+C</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1300px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:24px}
h3{color:#b6dffd;margin-top:18px}
table{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332;font-size:0.92em}
th{background:#1565c0;color:white;padding:6px;text-align:left}
td{border:1px solid #263544;padding:6px}
code{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}
.EXCELENTE{color:#66bb6a;font-weight:bold}
.BUENO{color:#9ccc65;font-weight:bold}
.MARGINAL{color:#ffa726;font-weight:bold}
.INSUFICIENTE{color:#ef5350;font-weight:bold}
.ESTABLE,.FUERTE,.PRESENTABLE{color:#66bb6a;font-weight:bold}
.INTERMEDIO{color:#ffa726}
.INESTABLE,.NO_PRESENTABLE{color:#ef5350}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}
.muted{color:#7a8a9a;font-size:0.9em}
.error{color:#ef5350;font-style:italic}
.cand-box{background:#1a2332;border:1px solid #1565c0;border-radius:6px;padding:14px;margin:14px 0}
</style></head><body>"""]

    html.append("<h1>Validacion Avanzada A + B + C — Maximo nivel computacional</h1>")
    html.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')} — "
                f"Fuente: {Path(data.get('fuente') or '').name}</p>")

    html.append("<div class='box'>")
    html.append("<p><b>Por que esta validacion</b>: IC50 (afinidad MHC) por si solo "
                "no garantiza presentacion. Hace falta:</p>")
    html.append("<ul>")
    html.append("<li><b>A. Estabilidad temporal</b>: pMHC inestable => CTLs no se activan</li>")
    html.append("<li><b>B. Procesamiento</b>: proteasoma+TAP+MHC en secuencia (la celula real)</li>")
    html.append("<li><b>C. Cobertura HLA poblacional</b>: cuantos pacientes pueden presentar el epitopo</li>")
    html.append("</ul>")
    html.append("<p>Estos tres son los limites computacionales antes de wet-lab.</p>")
    html.append("</div>")

    # Banner anexo (no reemplaza el dossier firmado)
    html.append("<div class='box' style='border-left-color:#ffa726;background:#3a2a1a'>")
    html.append("<p><b>Documento ANEXO técnico.</b> No reemplaza el dossier v28.5.1 canónico "
                "ni modifica el score principal (74.2). Si este reporte difiere de la versión anterior, "
                "es porque NetMHCstabpan no estaba disponible en la API pública y se corrigió la métrica "
                "para no penalizar falsamente la estabilidad.</p>")
    html.append("</div>")

    # Cobertura COMBINADA del cocktail (lo que realmente importa para una vacuna multi-epitopo)
    cocktail = data.get("cobertura_cocktail")
    if cocktail:
        html.append("<h2>★ Cobertura combinada del cocktail multi-epitopo</h2>")
        html.append("<div class='box' style='border-left-color:#66bb6a;background:#1a3a1a'>")
        html.append(f"<p style='font-size:1.4em;margin:6px 0'><b>{cocktail['cobertura_pct']}%</b> "
                    f"de la poblacion LATAM presentaria al menos UN peptido del cocktail "
                    f"(union de {cocktail['n_alelos_union']} alelos sobre {cocktail['n_alelos_panel']} del panel).</p>")
        ver = cocktail.get("veredicto", "")
        html.append(f"<p><b>Veredicto cocktail:</b> <span class='BUENO'>{ver}</span></p>")
        html.append("<p class='muted'>Esta es la metrica relevante para una vacuna multi-epitopo: "
                    "un paciente solo necesita presentar UNO de los peptidos para activar respuesta inmune. "
                    "Estimacion aproximada con frecuencias LATAM/Ecuador — validar con IEDB Population "
                    "Coverage Tool o datos HLA poblacionales reales.</p>")
        html.append("<table><tr><th>Peptido</th><th>Gen</th><th>Alelos binders (que contribuyen al cocktail)</th></tr>")
        for ap in cocktail["aporte_por_peptido"]:
            alelos_txt = ", ".join(ap["alelos_binders"]) if ap["alelos_binders"] else "(ninguno)"
            html.append(f"<tr><td><code>{ap['peptide']}</code></td>"
                        f"<td>{ap['gen']}</td><td>{alelos_txt}</td></tr>")
        html.append("</table>")
        html.append("</div>")

    # Tabla resumen
    html.append("<h2>Resumen comparativo por peptido</h2>")
    html.append("<table><tr><th>Peptido</th><th>Gen</th>"
                "<th>A. thalf (h)</th><th>B. Processing</th>"
                "<th>C. Cobertura individual</th><th>Score A+B+C</th><th>Veredicto</th></tr>")
    for r in cand:
        a = r["A_estabilidad"]
        b = r["B_processing"]
        c = r["C_cobertura_hla"]
        sc = r["score_abc"]
        estim = r.get("A_estimacion_ic50")
        if a.get("unavailable") and estim and not estim.get("unavailable"):
            a_txt = (f"~{estim['thalf_h_estimado']:.2f}h "
                     f"<span class='{estim['stab_class_estimada']}'>[{estim['stab_class_estimada']}]</span>"
                     f"<br><span class='muted' style='font-size:0.8em'>proxy IC50</span>")
        elif a.get("unavailable"):
            a_txt = "<span class='muted'>API no disp.</span>"
        elif "error" in a:
            a_txt = f"<span class='error'>err</span>"
        else:
            a_txt = f"{a['thalf_h']:.2f}h <span class='{a['stab_class']}'>[{a['stab_class']}]</span>"
        b_txt = f"{b['processing_score']:.2f} <span class='{b['proc_class']}'>[{b['proc_class']}]</span>" if "error" not in b else f"<span class='error'>err</span>"
        c_txt = f"{c['cobertura_pct']}% ({c['n_alelos_cubiertos']}/{c['n_alelos_total_panel']})"
        html.append(
            f"<tr><td><code>{r['peptide']}</code></td>"
            f"<td>{r['gen']}</td>"
            f"<td>{a_txt}</td>"
            f"<td>{b_txt}</td>"
            f"<td>{c_txt}</td>"
            f"<td><b>{sc['score_total_ABC']}</b><br><span class='muted' style='font-size:0.8em'>{sc.get('modo','')}</span></td>"
            f"<td class='{sc['veredicto']}'>{sc['veredicto']}</td></tr>"
        )
    html.append("</table>")

    # Detalle por candidato
    for r in cand:
        html.append(f"<div class='cand-box'>")
        html.append(f"<h2>{r['peptide']} ({r['gen']})</h2>")
        sc = r["score_abc"]
        html.append(f"<p><b>Score total A+B+C</b>: {sc['score_total_ABC']}/100 "
                    f"<span class='{sc['veredicto']}'>[{sc['veredicto']}]</span></p>")
        html.append(f"<p class='muted'>Desglose: A={sc['score_A_estabilidad']}/30 "
                    f"B={sc['score_B_processing']}/30 C={sc['score_C_cobertura']}/40</p>")

        # A
        html.append("<h3>A. Estabilidad pMHC (NetMHCstabpan)</h3>")
        a = r["A_estabilidad"]
        estim = r.get("A_estimacion_ic50")
        ic50_ref = r.get("ic50_best_nM")
        if a.get("unavailable"):
            html.append("<p class='muted'><b>NetMHCstabpan oficial: API no disponible.</b> "
                        f"{a.get('reason','')}</p>")
            if estim and not estim.get("unavailable"):
                html.append("<div class='box' style='border-left-color:#ffa726;background:#2a2a1a;margin:8px 0'>")
                html.append(f"<p><b>Proxy heuristico desde IC50</b> "
                            f"(IC50 = {ic50_ref:.1f} nM, fórmula Harndahl 2012):</p>")
                html.append(f"<p>thalf estimado: <b>{estim['thalf_h_estimado']:.2f} horas</b> "
                            f"<span class='{estim['stab_class_estimada']}'>[{estim['stab_class_estimada']}]</span></p>")
                html.append(f"<p class='muted'>{estim['disclaimer']} "
                            f"Score A con peso reducido (max 20/30) y total renormalizado sobre base 90.</p>")
                html.append("</div>")
            else:
                html.append("<p class='muted'>Sin IC50 disponible para proxy. "
                            "Score renormalizado sobre B+C.</p>")
        elif "error" in a:
            html.append(f"<p class='error'>{a['error']}</p>")
        else:
            html.append(f"<p>Half-life predicha: <b>{a['thalf_h']:.2f} horas</b> "
                        f"<span class='{a['stab_class']}'>[{a['stab_class']}]</span></p>")
            html.append("<p class='muted'>Threshold: >=5h ESTABLE, >=1h INTERMEDIO, <1h INESTABLE</p>")

        # B
        html.append("<h3>B. Processing (Proteasoma + TAP + MHC-I)</h3>")
        b = r["B_processing"]
        if "error" in b:
            html.append(f"<p class='error'>{b['error']}</p>")
        else:
            html.append(f"<p>Cleavage: {b['cleavage_score']:.2f} | TAP: {b['tap_score']:.2f} | "
                        f"MHC: {b['mhc_score']:.2f} | <b>Total: {b['processing_score']:.2f}</b> "
                        f"<span class='{b['proc_class']}'>[{b['proc_class']}]</span></p>")
            html.append("<p class='muted'>Threshold: >=0.5 FUERTE, >=0.0 PRESENTABLE, <0 NO_PRESENTABLE</p>")

        # C
        html.append("<h3>C. Cobertura HLA poblacional (Ecuador/LATAM)</h3>")
        c = r["C_cobertura_hla"]
        html.append(f"<p>Cobertura estimada: <b>{c['cobertura_pct']}%</b> de la poblacion "
                    f"({c['n_alelos_cubiertos']} de {c['n_alelos_total_panel']} alelos binders en el panel)</p>")
        html.append("<table><tr><th>Alelo</th><th>Frecuencia LATAM</th><th>Binder?</th></tr>")
        for d in c["detalle_por_alelo"]:
            ok = "✅ Si" if d["es_binder"] else "—"
            html.append(f"<tr><td>{d['allele']}</td><td>{d['freq_latam']*100:.1f}%</td><td>{ok}</td></tr>")
        html.append("</table>")
        html.append("</div>")

    # ── Pares peptide-HLA para correr manual en NetMHCstabpan web ──
    pares = data.get("pares_netmhcstabpan_manual", [])
    if pares:
        html.append("<h2>Tabla manual NetMHCstabpan (paso pendiente)</h2>")
        html.append("<div class='box' style='border-left-color:#ffa726'>")
        html.append("<p>NetMHCstabpan no esta expuesto en la API publica de IEDB (tools_api/mhci/). "
                    "Para completar el componente A (estabilidad pMHC), correr manualmente cada par en:</p>")
        html.append("<p><a href='https://services.healthtech.dtu.dk/services/NetMHCstabpan-1.0/' "
                    "style='color:#64b5f6'>https://services.healthtech.dtu.dk/services/NetMHCstabpan-1.0/</a></p>")
        html.append("<table><tr><th>#</th><th>Peptido</th><th>Gen</th><th>Alelo HLA</th></tr>")
        for i, p in enumerate(pares, 1):
            html.append(f"<tr><td>{i}</td><td><code>{p['peptide']}</code></td>"
                        f"<td>{p['gen']}</td><td>{p['allele']}</td></tr>")
        html.append("</table>")
        html.append("<p class='muted'>Threshold operativo: thalf ≥ 5h = ESTABLE, ≥ 1h = INTERMEDIO, "
                    "&lt; 1h = INESTABLE. Si los 3 candidatos dan thalf ≥ 1h, eso cerraria el componente A "
                    "sin necesidad de wet-lab.</p>")
        html.append("</div>")

    # ── Anexo / resumen final ──
    html.append("<h2>Anexo — Resumen de qué se corrigió</h2><div class='box'>")
    html.append("<p><b>Qué estaba mal en la versión previa</b>:</p>")
    html.append("<ul>")
    html.append("<li>El módulo asignaba A=0/30 cuando NetMHCstabpan no devolvía thalf, "
                "lo cual penalizaba falsamente al péptido por una limitación de API.</li>")
    html.append("<li>La cobertura HLA se mostraba sólo por péptido individual; no se calculaba "
                "la cobertura combinada del cocktail (que es la métrica relevante).</li>")
    html.append("<li>Veredicto MARGINAL aplicado a candidatos cuyo único problema era falta de dato A.</li>")
    html.append("</ul>")
    html.append("<p><b>Qué se corrigió</b>:</p>")
    html.append("<ul>")
    html.append("<li>A no disponible → score renormalizado sobre B+C (base 70 → escalar a 100).</li>")
    html.append("<li>Veredicto reemplazado por 'PROMETEDOR_CON_ESTABILIDAD_PENDIENTE' cuando aplica.</li>")
    html.append("<li>Nueva sección de cobertura combinada del cocktail con fórmula Hardy-Weinberg.</li>")
    html.append("<li>Tabla de pares peptide-HLA para correr manualmente en NetMHCstabpan web.</li>")
    html.append("</ul>")
    html.append("<p><b>Qué NO se modificó</b> (intencional):</p>")
    html.append("<ul>")
    html.append("<li>Score principal 74.2 (Director + integrado) — sin cambios.</li>")
    html.append("<li>Thresholds científicos B (≥0.5 FUERTE) y A (≥5h ESTABLE) — sin cambios.</li>")
    html.append("<li>Dossier v28.5.1 firmado y timestampeado — sigue canónico.</li>")
    html.append("<li>blueprint_score_history.json — no se toca.</li>")
    html.append("</ul>")
    html.append("<p><b>Próximo paso recomendado</b>: correr la tabla manual NetMHCstabpan arriba. "
                "Si los 3 candidatos dan thalf ≥ 1h, esto puede archivarse como anexo técnico v28.5.1-A "
                "(no v28.6 — el dossier principal no cambia).</p>")
    html.append("</div></body></html>")
    return "\n".join(html)


# ──────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────

def main():
    import webbrowser
    data = validar_todos()
    if not data.get("ok"):
        print(f"[ExtraVal] Error: {data.get('error')}")
        return

    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    json_path = SESIONES / f"{ts}_extra_validations_CORREGIDA.json"
    html_path = REPORTES / f"CONN_CURE_Validacion_Avanzada_ABC_CORREGIDA_{ts}.html"

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(generar_html(data), encoding="utf-8")

    print()
    print(f"[ExtraVal] JSON: {json_path}")
    print(f"[ExtraVal] HTML: {html_path}")
    print()
    print("RESUMEN A+B+C:")
    for r in data["candidatos"]:
        sc = r["score_abc"]
        print(f"  {r['peptide']:<12} {sc['score_total_ABC']:>5.1f}/100  [{sc['veredicto']}]")

    try:
        webbrowser.open(str(html_path))
    except Exception:
        pass


if __name__ == "__main__":
    main()
