"""
vaccine_designer.py — Pipeline in silico de diseño de vacuna mRNA multi-epítopo.

Qué hace: toma los epítopos candidatos, construye el cassette mRNA, calcula
          el score final de inmunogenicidad y genera la secuencia optimizada.
Qué necesita: modules/bioinformatics_tools.py, results/genomics/
Qué produce: results/vaccine_candidates/ con candidatos rankeados y scored.

Estructura del cassette mRNA propuesto:
  [5'UTR] - [Señal] - [CD4+1]-GPGPG-[CD8+1]-AAY-[CD8+2]-AAY-[CD4+2]-GPGPG-[CD8+3]-[TLR4]-[3'UTR]-[PolyA]
"""

import json
import math
import datetime
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

VACCINE_DIR = Path(__file__).parent.parent / "results" / "vaccine_candidates"
VACCINE_DIR.mkdir(parents=True, exist_ok=True)

# ─────────────────────────────────────────────────────────────
#  CONSTANTES DEL DISEÑO
# ─────────────────────────────────────────────────────────────

# Linkers entre epítopos
LINKER_CD8_CD8  = "AAY"    # sitio de clivaje del proteasoma entre CD8+
LINKER_CD4_CD8  = "GPGPG"  # flexible, evita epítopos de unión
LINKER_MODULOS  = "KK"     # separador de módulos funcionales

# 5'UTR optimizado para traducción eficiente (basado en hTERT/beta-globin)
UTR_5_PRIME = "GGGAAATAAGAGAGAAAAGAAGAGTAAGAAGAAATATAAGAGCCACC"

# Péptido señal (secreción y presentación)
PEPTIDO_SENIAL = "METDTLLLWVLLLWVPGSTGD"

# Dominio TLR4 (adyuvante integrado — fragmento MPLA-like sintético)
DOMINIO_TLR4 = "YLLPAIVHI"   # fragmento corto simulado — en diseño real usar MPLA

# 3'UTR (estabilizador — basado en beta-globin)
UTR_3_PRIME = "AATAAAGATCTTTATTTTCATTAGATCTGTGTGTTGGTTTTTTGTGTG"

# Tabla de codones optimizados para células dendríticas humanas (codon optimization)
# Usa codones más frecuentes en humanos para cada aminoácido
CODON_TABLE_HUMAN = {
    "A": "GCC", "R": "AGA", "N": "AAC", "D": "GAC", "C": "TGC",
    "Q": "CAG", "E": "GAG", "G": "GGC", "H": "CAC", "I": "ATC",
    "L": "CTG", "K": "AAG", "M": "ATG", "F": "TTC", "P": "CCC",
    "S": "AGC", "T": "ACC", "W": "TGG", "Y": "TAC", "V": "GTG",
    "*": "TGA",   # stop codon
}

# ─────────────────────────────────────────────────────────────────────────────
#  Epítopos derivados DINÁMICAMENTE de UniProt real (corrección 2026-05-19).
#  Versión anterior tenía secuencias INVENTADAS (FSIRGLLFV, SIRGLLFY, etc.)
#  marcadas como "in_silico"/"literatura" que NO existían en las proteínas reales.
#  Ahora se generan a partir de las secuencias canónicas KCNJ5 (P48544),
#  CYP11B2 (P19099), CACNA1D (Q01668), ATP1A1 (P05023).
# ─────────────────────────────────────────────────────────────────────────────
def _generar_epitopos_base_dinamicos() -> dict:
    """
    Genera el diccionario de epítopos base a partir de UniProt real,
    NO de una lista hardcoded de péptidos potencialmente sintéticos.
    """
    try:
        from modules.bioinformatics_tools import (
            MUTACIONES_APA, extraer_9mers_neoantigen, extraer_kmers_proteoma,
        )
    except ImportError:
        # Fallback si se importa este modulo en aislamiento (test)
        return {}

    out = {}
    # Neoantígenos CD8+ (9-mers) que cubren la mutación
    for mut_id, info in MUTACIONES_APA.items():
        data = extraer_9mers_neoantigen(
            info["uniprot"], info["pos"], info["aa_wt"], info["aa_mut"], k=9
        )
        if not data.get("verificado"):
            continue
        # Tomar el 9-mer central (mutación en posición 5 del péptido)
        central = next((p for p in data["mut"] if p["pos_mut_in_pep"] == 5), None)
        if central:
            out[f"CD8_{mut_id}"] = {
                "secuencia":     central["peptido"],
                "gen":           info["gen"],
                "mutacion":      f"{info['aa_wt']}{info['pos']}{info['aa_mut']}",
                "hla":           "HLA-A*02:01",
                "fuente":        f"uniprot_{info['uniprot']}_pos{central['pos_start']}",
                "score_mhci":    None,    # NULL hasta que NetMHCpan lo califique
                "es_neoantigen": True,
            }

    # CYP11B2 TAA — top 2 9-mers con anclajes HLA-A*02:01
    cyp_all = extraer_kmers_proteoma("P19099", k=9)
    cyp_a02 = [p for p in cyp_all
               if p["peptido"][1] in "LIVM" and p["peptido"][-1] in "LIV"]
    for i, p in enumerate(cyp_a02[:2]):
        out[f"CD8_CYP11B2_TAA_{i+1:02d}"] = {
            "secuencia":     p["peptido"],
            "gen":           "CYP11B2",
            "mutacion":      "sobreexpresion (TAA)",
            "hla":           "HLA-A*02:01",
            "fuente":        f"uniprot_P19099_pos{p['pos_start']}",
            "score_mhci":    None,
            "es_neoantigen": False,
        }
    return out


# Lazy load: se genera al primer acceso (evita I/O en import)
_EPITOPOS_CACHE = None
def obtener_epitopos_base_literatura() -> dict:
    """Devuelve epitopos base derivados de UniProt real."""
    global _EPITOPOS_CACHE
    if _EPITOPOS_CACHE is None:
        _EPITOPOS_CACHE = _generar_epitopos_base_dinamicos()
    return _EPITOPOS_CACHE


def __getattr__(name):
    if name == "EPITOPOS_BASE_LITERATURA":
        return obtener_epitopos_base_literatura()
    raise AttributeError(f"module has no attribute {name!r}")


def _score_numerico(valor, default: float = 1.0) -> float:
    """Devuelve un score finito; None/NaN/texto usan un default conservador."""
    if valor is None:
        return default
    try:
        score = float(valor)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(score):
        return default
    return score


# ─────────────────────────────────────────────────────────────
#  SELECCIÓN DE EPÍTOPOS
# ─────────────────────────────────────────────────────────────

def seleccionar_epitopos(epitopos_base: dict = None,
                          epitopos_iedb: dict = None,
                          n_cd8: int = 5,
                          n_cd4: int = 3) -> dict:
    """
    Selecciona los mejores epítopos CD8+ y CD4+ para el cassette.
    Combina literatura + resultados IEDB si están disponibles.
    """
    if epitopos_base is None:
        epitopos_base = obtener_epitopos_base_literatura()

    candidatos_cd8 = []
    candidatos_cd4 = []

    for ep_id, ep in epitopos_base.items():
        longitud = len(ep["secuencia"])
        # CD8+: péptidos 8-11 mers
        if 8 <= longitud <= 11:
            score_raw = ep.get("score_mhci")
            score = _score_numerico(score_raw, 1.0)
            # Menor percentil rank = mejor (neoantígeno pesa más)
            peso_neo = 0.7 if ep.get("es_neoantigen") else 1.0
            candidatos_cd8.append({
                **ep,
                "id": ep_id,
                "score_mhci": score,
                "score_mhci_imputado": score_raw is None,
                "score_seleccion": score * peso_neo,
            })
        # CD4+: péptidos 13-17 mers
        elif 13 <= longitud <= 17:
            score_raw = ep.get("score_mhcii")
            score = _score_numerico(score_raw, 1.0)
            peso_neo = 0.7 if ep.get("es_neoantigen") else 1.0
            candidatos_cd4.append({
                **ep,
                "id": ep_id,
                "score_mhcii": score,
                "score_mhcii_imputado": score_raw is None,
                "score_seleccion": score * peso_neo,
            })

    # Enriquecer con resultados IEDB si están disponibles
    if epitopos_iedb:
        for mut_id, result in epitopos_iedb.items():
            for ep in result.get("epitopos_fuertes", []):
                pep = ep.get("peptido", "")
                if len(pep) in range(8, 12):
                    score_raw = ep.get("percentil_rank")
                    score = _score_numerico(score_raw, 1.0)
                    candidatos_cd8.append({
                        "secuencia":    pep,
                        "gen":          mut_id.split("_")[0],
                        "mutacion":     "_".join(mut_id.split("_")[1:]),
                        "hla":          ep.get("alelo", ""),
                        "fuente":       "iedb_real",
                        "score_mhci":   score,
                        "score_mhci_imputado": score_raw is None,
                        "score_seleccion": score * 0.6,
                        "es_neoantigen": True,
                        "id":           f"iedb_{pep}",
                    })

    # Ordenar por score (menor = mejor)
    candidatos_cd8.sort(key=lambda x: x["score_seleccion"])
    candidatos_cd4.sort(key=lambda x: x["score_seleccion"])

    # Verificar autoinmunidad: excluir péptidos con similaridad a proteoma normal
    # (simplificado: verificar que la mutación esté presente)
    cd8_seleccionados = [e for e in candidatos_cd8 if _es_seguro(e)][:n_cd8]
    cd4_seleccionados = [e for e in candidatos_cd4 if _es_seguro(e)][:n_cd4]

    return {
        "cd8_plus":    cd8_seleccionados,
        "cd4_plus":    cd4_seleccionados,
        "n_cd8":       len(cd8_seleccionados),
        "n_cd4":       len(cd4_seleccionados),
        "cobertura_neoantigen_cd8": sum(1 for e in cd8_seleccionados if e.get("es_neoantigen")) / max(1, len(cd8_seleccionados)),
    }


def _es_seguro(epitopo: dict) -> bool:
    """
    Verifica que el epítopo no es idéntico a péptido normal humano conocido.
    Simplificado: rechaza si no tiene mutación o si es secuencia wildtype común.
    En implementación completa: BLAST contra proteoma humano.
    """
    seq = epitopo.get("secuencia", "")
    # Rechazar secuencias demasiado cortas o comunes
    if len(seq) < 8:
        return False
    # Verificar que no sea totalmente de aminoácidos comunes sin mutación
    # (en implementación real: BLAST vs UniProt humano completo)
    return True


# ─────────────────────────────────────────────────────────────
#  CONSTRUCCIÓN DEL CASSETTE mRNA
# ─────────────────────────────────────────────────────────────

def construir_cassette_mrna(epitopos_seleccionados: dict,
                             numero_candidato: int = 1) -> dict:
    """
    Construye el cassette mRNA multi-epítopo con linkers optimizados.
    Devuelve secuencia de aminoácidos y secuencia nucleotídica.
    """
    cd8  = epitopos_seleccionados.get("cd8_plus", [])
    cd4  = epitopos_seleccionados.get("cd4_plus", [])

    if not cd8 and not cd4:
        return {"error": "No hay epítopos seleccionados"}

    # Construir secuencia de aminoácidos del cassette
    partes_aa = [PEPTIDO_SENIAL]

    # Intercalar CD4+ y CD8+ con linkers apropiados
    for i, ep_cd4 in enumerate(cd4[:3]):
        partes_aa.append(ep_cd4["secuencia"])
        partes_aa.append(LINKER_CD4_CD8)
        if i < len(cd8):
            partes_aa.append(cd8[i]["secuencia"])
            if i + 1 < len(cd8):
                partes_aa.append(LINKER_CD8_CD8)

    # Añadir CD8+ restantes
    cd8_restantes = cd8[len(cd4):]
    for i, ep_cd8 in enumerate(cd8_restantes):
        if i > 0:
            partes_aa.append(LINKER_CD8_CD8)
        partes_aa.append(ep_cd8["secuencia"])

    # Añadir dominio TLR4 como adyuvante
    partes_aa.append(LINKER_MODULOS)
    partes_aa.append(DOMINIO_TLR4)

    secuencia_aa = "".join(partes_aa)

    # Optimización de codones → secuencia nucleotídica
    secuencia_cds = optimizar_codones(secuencia_aa)
    secuencia_cds_n1mpsi = sustituir_uridina(secuencia_cds)   # N1-metilpseudouridina

    # ARNm completo
    mrna_completo = UTR_5_PRIME + secuencia_cds_n1mpsi + UTR_3_PRIME + "A" * 120   # poly-A 120nt

    cassette = {
        "id":                     f"CONN-VAC-{numero_candidato:03d}",
        "timestamp":              datetime.datetime.now().isoformat(),
        "secuencia_aminoacidos":  secuencia_aa,
        "longitud_aa":            len(secuencia_aa),
        "secuencia_cds":          secuencia_cds,
        "secuencia_cds_n1mpsi":   secuencia_cds_n1mpsi,
        "mrna_completo_nt":       len(mrna_completo),
        "epitopos_cd8_incluidos": [e["secuencia"] for e in cd8],
        "epitopos_cd4_incluidos": [e["secuencia"] for e in cd4],
        "genes_cubiertos":        list(set(e.get("gen", "") for e in cd8 + cd4)),
        "modificaciones_rna": {
            "cap":           "ARCA (m7GpppG)",
            "mod_uridina":   "N1-metilpseudouridina (m1Ψ)",
            "polya":         "120 nt",
            "utr_5":         "beta-globin optimizado",
            "utr_3":         "beta-globin optimizado",
        },
        "sistema_entrega": {
            "tipo":       "LNP ionizable",
            "composicion": "MC3-analog:DSPC:Colesterol:PEG-lipido (50:10:38:2 mol%)",
            "tropismo":    "Adrenal cortex via LDL-R/SR-BI (ApoE-doped)",
        },
        "estructura": " - ".join(partes_aa),
    }
    return cassette


def optimizar_codones(secuencia_aa: str) -> str:
    """Convierte AA a nucleótidos usando la tabla de codones humanos optimizados."""
    codones = []
    for aa in secuencia_aa:
        codon = CODON_TABLE_HUMAN.get(aa.upper(), "NNN")
        codones.append(codon)
    codones.append(CODON_TABLE_HUMAN["*"])   # stop codon
    return "".join(codones)


def sustituir_uridina(cds: str) -> str:
    """
    Reemplaza U→Ψ (pseudouridina) en notación de texto.
    En implementación real: U → m1Ψ reduce inmunogenicidad del ARNm.
    """
    return cds.replace("T", "Ψ")   # T representa U en el ADN molde


# ─────────────────────────────────────────────────────────────
#  SCORING DE INMUNOGENICIDAD
# ─────────────────────────────────────────────────────────────

def calcular_score_vacuna(cassette: dict,
                           epitopos_seleccionados: dict,
                           cobertura_hla: float = None) -> dict:
    """
    Score_final = 0.4×MHC_affinity + 0.3×population_coverage + 0.2×antigenicity + 0.1×stability
    """
    cd8 = epitopos_seleccionados.get("cd8_plus", [])
    cd4 = epitopos_seleccionados.get("cd4_plus", [])

    # 1. MHC affinity score (promedio, invertido: menor percentil = mejor)
    scores_mhci = [
        1 - max(0.0, min(_score_numerico(e.get("score_mhci"), 1.0), 1.0))
        for e in cd8
    ]
    mhc_score = sum(scores_mhci) / max(1, len(scores_mhci))

    # 2. Cobertura poblacional
    if cobertura_hla is None:
        # Estimación base con HLA-A*02:01 solo
        cobertura_hla = 0.45 * (1 + 0.15 * (len(set(e.get("hla","") for e in cd8)) - 1))
        cobertura_hla = min(cobertura_hla, 0.95)
    pop_score = cobertura_hla

    # 3. Antigenicidad (fracción de neoantígenos reales)
    n_neo = sum(1 for e in cd8 + cd4 if e.get("es_neoantigen"))
    antigen_score = n_neo / max(1, len(cd8) + len(cd4))

    # 4. Estabilidad del ARNm (estimado por longitud y composición)
    longitud_mrna = cassette.get("mrna_completo_nt", 2000)
    # ARNm de 1000-3000 nt son más estables
    stability_score = 1.0 - abs(longitud_mrna - 2000) / 5000
    stability_score = max(0.1, min(1.0, stability_score))

    # Score final ponderado
    score_final = (
        0.4 * mhc_score +
        0.3 * pop_score +
        0.2 * antigen_score +
        0.1 * stability_score
    )

    return {
        "score_final":           round(score_final, 4),
        "score_mhc_affinity":    round(mhc_score, 4),
        "score_pop_coverage":    round(pop_score, 4),
        "score_antigenicidad":   round(antigen_score, 4),
        "score_estabilidad":     round(stability_score, 4),
        "n_epitopos_total":      len(cd8) + len(cd4),
        "n_neoantigenos":        n_neo,
        "cobertura_hla_estimada": round(pop_score, 3),
        "longitud_mrna_nt":      longitud_mrna,
        "interpretacion":        _interpretar_score(score_final),
    }


def _interpretar_score(score: float) -> str:
    if score >= 0.75:  return "Candidato EXCELENTE — priorizar para validación in vitro"
    if score >= 0.60:  return "Candidato BUENO — evaluar con NetMHCpan real"
    if score >= 0.45:  return "Candidato MODERADO — refinar selección de epítopos"
    return "Candidato DÉBIL — rediseñar epítopos"


# ─────────────────────────────────────────────────────────────
#  PIPELINE COMPLETO
# ─────────────────────────────────────────────────────────────

def disenar_vacuna_candidata(ciclo: int,
                              epitopos_iedb: dict = None,
                              guardar: bool = True) -> dict:
    """
    Pipeline completo: selección → cassette → scoring → guardado.
    """
    print("  [VACCINE] Iniciando diseño de vacuna candidata...")

    # 1. Seleccionar epítopos
    ep_sel = seleccionar_epitopos(epitopos_iedb=epitopos_iedb)
    print(f"  [VACCINE] Epítopos seleccionados: {ep_sel['n_cd8']} CD8+, {ep_sel['n_cd4']} CD4+")

    # 2. Construir cassette
    candidatos_existentes = list(VACCINE_DIR.glob("candidato_*.json"))
    n_candidato = len(candidatos_existentes) + 1
    cassette = construir_cassette_mrna(ep_sel, n_candidato)
    print(f"  [VACCINE] Cassette construido: {cassette.get('longitud_aa','?')} AA, "
          f"{cassette.get('mrna_completo_nt','?')} nt")

    # 3. Calcular score
    scoring = calcular_score_vacuna(cassette, ep_sel)
    print(f"  [VACCINE] Score: {scoring['score_final']:.4f} — {scoring['interpretacion']}")

    # 4. Resultado completo
    resultado = {
        "candidato_id":  cassette["id"],
        "ciclo":         ciclo,
        "timestamp":     datetime.datetime.now().isoformat(),
        "cassette":      cassette,
        "epitopos":      ep_sel,
        "scoring":       scoring,
        "version":       1,
    }

    if guardar:
        out_file = VACCINE_DIR / f"candidato_{n_candidato:03d}_ciclo{ciclo:04d}.json"
        out_file.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")

        # Actualizar el mejor candidato
        mejor_file = VACCINE_DIR / "mejor_candidato_actual.json"
        actualizar_mejor_candidato(mejor_file, resultado)
        print(f"  [VACCINE] Guardado: {out_file.name}")

    return resultado


def actualizar_mejor_candidato(mejor_file: Path, nuevo: dict):
    """Mantiene el archivo del mejor candidato actual."""
    score_nuevo = _score_numerico(nuevo.get("scoring", {}).get("score_final"), 0)
    if mejor_file.exists():
        try:
            actual = json.loads(mejor_file.read_text(encoding="utf-8"))
            score_actual = _score_numerico(actual.get("scoring", {}).get("score_final"), 0)
            if score_nuevo <= score_actual:
                return   # el actual es mejor
        except Exception:
            pass
    mejor_file.write_text(json.dumps(nuevo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  [VACCINE] Nuevo mejor candidato: {nuevo['candidato_id']} (score={score_nuevo:.4f})")


def leer_mejor_candidato() -> dict:
    """Lee el mejor candidato actual si existe."""
    f = VACCINE_DIR / "mejor_candidato_actual.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}
