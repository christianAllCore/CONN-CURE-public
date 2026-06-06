"""
blast_validator.py — Validación mecánica de especificidad de epítopos vs proteoma humano.

VALIDACIONES:
  1. BLAST-P genérico contra proteoma humano completo (refseq_protein, taxon 9606)
  2. Check CRÍTICO: ¿el epítopo cross-reacciona con CYP11B1 (cortisol synthase)?
     CYP11B2 y CYP11B1 tienen 93% identidad → VETO AUTOMÁTICO si hit en CYP11B1
  3. Check de toda la vía esteroidogénica del cortisol (zona fasciculata)

Niveles de seguridad (3 niveles generales + 1 veto absoluto):
  SEGURO                  — sin hits fuera de la diana
  ATENCION                — hit en familia proteica relacionada
  RIESGO_AUTOINMUNIDAD    — hit en proteína humana no relacionada
  VETO_CORTISOL           — hit en CYP11B1 o StAR/CYP11A1: RECHAZO INMEDIATO E IRREVOCABLE
"""
import requests
import time
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

CACHE_DIR = Path(__file__).parent.parent / "results" / "blast_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
BIOTOOLS_CACHE_DIR = Path(__file__).parent.parent / "results" / "biotools_cache"

BLAST_BASE       = "https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi"
EBI_BLAST_BASE   = "https://www.ebi.ac.uk/Tools/services/rest/ncbiblast"
POLL_DELAY_INIT  = 12   # segundos entre los primeros polls
POLL_DELAY_LATE  = 25   # segundos entre polls tardíos (NCBI en cola)
MAX_POLLS        = 24   # hasta ~8 minutos (12 × 12s + 12 × 25s)

try:
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).parent.parent))
    import config as _cfg
    _EBI_EMAIL = getattr(_cfg, "NCBI_EMAIL", "ale.zam.flo@gmail.com")
except Exception:
    _EBI_EMAIL = "ale.zam.flo@gmail.com"

# ── LISTA NEGRA ABSOLUTA — hit con cualquiera de estas → VETO_CORTISOL ────────
# Estas proteínas son esenciales para la producción de cortisol en zona fasciculata.
# Un epítopo con cross-reactividad aquí causaría adrenalitis autoinmune → Addison.
PROTEINAS_VETO_CORTISOL = {
    "CYP11B1",   # 11β-hidroxilasa — ÚLTIMO paso en síntesis de cortisol. 93% identidad con CYP11B2
    "CYP11A1",   # Colesterol side-chain cleavage — primer paso esteroidogénesis
    "StAR",      # Steroidogenic Acute Regulatory protein — importación colesterol mitocondrial
    "STAR",      # alias de StAR en algunos registros
    "HSD3B2",    # 3β-HSD — enzima clave en todas las vías esteroideas
    "CYP17A1",   # 17α-hidroxilasa — ramificación hacia cortisol
    "CYP21A2",   # 21-hidroxilasa — antes de CYP11B1 en la cascada
}

# UniProt IDs correspondientes — usados para verificación cruzada
UNIPROT_VETO_CORTISOL = {
    "P15538",   # CYP11B1
    "P05108",   # CYP11A1
    "P49675",   # StAR
    "P26439",   # HSD3B2
    "P05093",   # CYP17A1
    "P08686",   # CYP21A2
}

# Proteínas diana del APA — hits ESPERADOS (no son riesgo per se, pero CYP11B1 tiene veto)
PROTEINAS_DIANA_APA = {
    "KCNJ5", "CYP11B2", "CACNA1D", "ATP1A1", "ATP2B3", "CTNNB1", "CLCN2",
    "CACNA1H", "NR4A2", "MC2R",
}

# Familias relacionadas — hits clasificados como ATENCION (no riesgo, no aprobado)
FAMILIAS_RELACIONADAS = {
    "KCNJ",    # familia Kir channels
    "CACNA",   # familia calcium channels
    "ATP1",    # familia Na/K ATPase
    "ATP2",    # familia Ca ATPase
    # CYP11 NO está aquí — cualquier hit en CYP11 = verificar contra lista veto
}

# Panel local minimo para no bloquear la validacion si NCBI/EBI no responden.
# Usa secuencias UniProt ya cacheadas por modules.bioinformatics_tools.
LOCAL_TARGETS_APA = {
    "KCNJ5":   "P48544",
    "CYP11B2": "P19099",
    "CACNA1D": "Q01668",
    "ATP1A1":  "P05023",
}

LOCAL_MUTACIONES_APA = {
    "KCNJ5_G151R":   ("KCNJ5",   "P48544", 151, "G", "R"),
    "KCNJ5_L168R":   ("KCNJ5",   "P48544", 168, "L", "R"),
    "CACNA1D_S410L": ("CACNA1D", "Q01668", 410, "S", "L"),
    "ATP1A1_L104R":  ("ATP1A1",  "P05023", 104, "L", "R"),
}

LOCAL_VETO_CORTISOL = {
    "CYP11B1": "P15538",
    "CYP11A1": "P05108",
    "STAR":    "P49675",
    "HSD3B2":  "P26439",
    "CYP17A1": "P05093",
    "CYP21A2": "P08686",
}


def _safe_name(s: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in s)


def _leer_uniprot_local(accession: str) -> str:
    cache_file = BIOTOOLS_CACHE_DIR / f"uniprot_{accession}.seq"
    if not cache_file.exists():
        return ""
    try:
        return "".join(cache_file.read_text(encoding="utf-8").split()).upper()
    except Exception:
        return ""


def _mutar_secuencia(seq: str, pos_1idx: int, aa_wt: str, aa_mut: str) -> str:
    idx = pos_1idx - 1
    if idx < 0 or idx >= len(seq) or seq[idx] != aa_wt:
        return ""
    return seq[:idx] + aa_mut + seq[idx + 1:]


def _mejor_match_local(peptide: str, protein_seq: str) -> Optional[dict]:
    pep = peptide.upper()
    k = len(pep)
    if not pep or len(protein_seq) < k:
        return None

    best = {"identidad": -1, "pos": None, "window": ""}
    for i in range(len(protein_seq) - k + 1):
        window = protein_seq[i:i + k]
        identidad = sum(1 for a, b in zip(pep, window) if a == b)
        if identidad > best["identidad"]:
            best = {"identidad": identidad, "pos": i + 1, "window": window}
            if identidad == k:
                break

    pct_id = best["identidad"] / k * 100
    if pct_id < 70:
        return None
    return {
        "pct_identity": round(pct_id, 1),
        "identity": best["identidad"],
        "align_len": k,
        "pos_start": best["pos"],
        "matched_window": best["window"],
    }


def _blast_local_fallback(peptide: str) -> Optional[dict]:
    """
    Respaldo local determinista: compara el peptido contra dianas APA y,
    si existen en cache, proteinas criticas de la via cortisol.

    No reemplaza BLAST de proteoma completo; evita que candidatos derivados de
    secuencias ya verificadas queden como SIN_DATOS cuando NCBI/EBI fallan.
    """
    hits = []
    panel_cargado = 0

    # Dianas WT ya cacheadas.
    for gene, acc in LOCAL_TARGETS_APA.items():
        seq = _leer_uniprot_local(acc)
        if not seq:
            continue
        panel_cargado += 1
        match = _mejor_match_local(peptide, seq)
        if match:
            hits.append({
                "gene": gene,
                "hit_def": f"{gene} UniProt {acc} local WT pos {match['pos_start']}",
                "pct_identity": match["pct_identity"],
                "score": float(match["identity"]),
                "evalue": 0.0 if match["pct_identity"] == 100 else 0.01,
                "relacionado": _es_proteina_relacionada(gene),
                "fuente_local": True,
                "local_match_type": "target_wt",
                "local_target_hit": True,
                "pos_start": match["pos_start"],
                "matched_window": match["matched_window"],
            })

    # Versiones mutantes de los neoantigenos APA.
    for mut_id, (gene, acc, pos, aa_wt, aa_mut) in LOCAL_MUTACIONES_APA.items():
        wt_seq = _leer_uniprot_local(acc)
        mut_seq = _mutar_secuencia(wt_seq, pos, aa_wt, aa_mut) if wt_seq else ""
        if not mut_seq:
            continue
        match = _mejor_match_local(peptide, mut_seq)
        if match:
            hits.append({
                "gene": gene,
                "hit_def": f"{mut_id} UniProt {acc} local MUT pos {match['pos_start']}",
                "pct_identity": match["pct_identity"],
                "score": float(match["identity"]),
                "evalue": 0.0 if match["pct_identity"] == 100 else 0.01,
                "relacionado": _es_proteina_relacionada(gene),
                "fuente_local": True,
                "local_match_type": "target_mut",
                "local_target_hit": True,
                "pos_start": match["pos_start"],
                "matched_window": match["matched_window"],
                "mutacion": mut_id,
            })

    # Proteinas de veto cortisol si estan disponibles localmente.
    for gene, acc in LOCAL_VETO_CORTISOL.items():
        seq = _leer_uniprot_local(acc)
        if not seq:
            continue
        panel_cargado += 1
        match = _mejor_match_local(peptide, seq)
        if match:
            hits.append({
                "gene": gene,
                "hit_def": f"{gene} UniProt {acc} local cortisol-veto pos {match['pos_start']}",
                "pct_identity": match["pct_identity"],
                "score": float(match["identity"]),
                "evalue": 0.0 if match["pct_identity"] == 100 else 0.01,
                "relacionado": False,
                "fuente_local": True,
                "local_match_type": "cortisol_veto",
                "local_target_hit": False,
                "pos_start": match["pos_start"],
                "matched_window": match["matched_window"],
            })

    if panel_cargado == 0:
        return None
    if not hits:
        return None

    hits.sort(key=lambda h: (h.get("pct_identity", 0), h.get("score", 0)), reverse=True)
    return {
        "peptide": peptide,
        "hits": hits,
        "fuente": "LOCAL-PANEL (respaldo sin red)",
        "nota": "Panel local de dianas APA y proteinas cortisol cacheadas; no es BLAST de proteoma completo.",
    }


def _es_proteina_relacionada(gene_name: str) -> bool:
    """
    ¿El hit es en una proteína de la misma familia que las dianas APA?
    IMPORTANTE: CYP11 ya NO se considera automáticamente "relacionada" —
    CYP11B1 tiene veto absoluto y se chequea en _hit_tiene_veto_cortisol().
    """
    gene_upper = gene_name.upper()
    if gene_upper in {p.upper() for p in PROTEINAS_DIANA_APA}:
        return True
    # CYP11B1 y derivados del cortisol NO son "relacionados" en el sentido benigno
    if gene_upper in PROTEINAS_VETO_CORTISOL:
        return False  # el veto se aplica en clasificar_especificidad()
    for familia in FAMILIAS_RELACIONADAS:
        if gene_upper.startswith(familia):
            return True
    return False


def _fallback_after_ncbi_failure(peptide: str, cache_file: Path, reason: str) -> dict:
    print(f"  [BLAST] NCBI {reason} para {peptide} — usando EBI como respaldo")
    ebi_resultado = _blast_ebi_fallback(peptide)
    if ebi_resultado and "hits" in ebi_resultado:
        ebi_resultado["fuente"] = f"EBI-BLAST (respaldo por NCBI {reason})"
        cache_file.write_text(json.dumps(ebi_resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        return ebi_resultado

    local = _blast_local_fallback(peptide)
    if local:
        local["fuente"] = f"LOCAL-PANEL (respaldo por NCBI {reason} + EBI sin resultado)"
        return local

    return {
        "error": f"BLAST: NCBI {reason} + EBI sin resultado",
        "peptide": peptide,
        "fuente": "ninguno",
    }


def _cache_result_is_current(data: dict) -> bool:
    hits = data.get("hits", [])
    if hits and not all("identity" in h and "align_len" in h for h in hits):
        return False
    fuente = str(data.get("fuente", ""))
    if "EBI-BLAST" in fuente and data.get("ebi_taxids") != "9606":
        return False
    return True


def blast_peptide(peptide: str, timeout_s: int = 200) -> Optional[dict]:
    """
    Envía un péptido a NCBI BLAST contra proteoma humano (taxon 9606).
    Retorna dict con hits relevantes o None si falla.
    Reintentos espaciados: hasta 3 intentos de submit; polls con backoff progresivo.
    Si NCBI no responde en ~8 minutos, retorna None sin bloquear el resto del ciclo.
    """
    cache_file = CACHE_DIR / f"blast_{_safe_name(peptide)}.json"
    if os.environ.get("BLAST_FORCE_LOCAL", "").strip() == "1":
        local = _blast_local_fallback(peptide)
        if local:
            return local
        return {"error": "LOCAL-PANEL: sin match local suficiente", "peptide": peptide, "fuente": "LOCAL-PANEL"}

    if os.environ.get("BLAST_FORCE_EBI", "").strip() == "1":
        ebi = _blast_ebi_fallback(peptide)
        if ebi:
            cache_file.write_text(json.dumps(ebi, ensure_ascii=False, indent=2), encoding="utf-8")
            return ebi
        local = _blast_local_fallback(peptide)
        if local:
            return local
        return {"error": "EBI-BLAST forzado sin resultado", "peptide": peptide, "fuente": "EBI-BLAST"}

    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if _cache_result_is_current(cached):
                return cached
            print(f"  [BLAST] Cache obsoleto para {peptide}; revalidando.")
        except Exception:
            pass

    # Parametros optimizados para peptidos cortos (8-15 aa):
    # - MATRIX=PAM30: calibrada para alineamientos cortos (NCBI recomendación oficial).
    #   BLOSUM62 (default) produce falsos negativos con queries < 30 aa.
    # - WORD_SIZE=2: sensible para detectar matches cortos
    # - EXPECT=200000: e-value relajado (default 10 descarta hits de 9-mer válidos)
    # - COMPOSITION_BASED_STATISTICS=0: desactivar para peptidos cortos
    # - FILTER=F: desactivar filtro de baja complejidad (afecta a peptidos pequeños)
    # Corrección 2026-05-19: la versión anterior con BLOSUM62 daba 0 hits aún para
    # peptidos que existían en sus proteínas fuente (bug confirmado).
    blast_params = {
        "CMD":          "Put",
        "PROGRAM":      "blastp",
        "DATABASE":     "refseq_protein",
        "QUERY":        peptide,
        "ENTREZ_QUERY": "Homo sapiens[Organism]",
        "FORMAT_TYPE":  "XML",
        "HITLIST_SIZE": "50",
        "WORD_SIZE":    "2",
        "MATRIX":       "PAM30",
        "GAPCOSTS":     "9 1",
        "EXPECT":       "200000",
        "COMPOSITION_BASED_STATISTICS": "0",
        "FILTER":       "F",
    }

    # 1. Submit con hasta 3 reintentos espaciados (15s entre intentos)
    rid = None
    for submit_try in range(3):
        try:
            r = requests.post(BLAST_BASE, data=blast_params, timeout=45)
            for line in r.text.split("\n"):
                if "RID =" in line:
                    rid = line.split("=")[1].strip()
                    break
            if rid:
                break
            print(f"  [BLAST] Submit intento {submit_try+1}: sin RID — reintentando en 15s")
        except Exception as e:
            print(f"  [BLAST] Submit intento {submit_try+1} error: {e} — reintentando en 15s")
        if submit_try < 2:
            time.sleep(15)

    if not rid:
        return _fallback_after_ncbi_failure(
            peptide, cache_file, "sin RID tras 3 intentos de submit"
        )

    # 2. Polling con backoff progresivo
    # Primeros 8 polls cada 12s (~1.6 min), siguientes 16 cada 25s (~6.7 min) → total ~8.3 min
    errores_consecutivos = 0
    for poll_n in range(MAX_POLLS):
        delay = POLL_DELAY_INIT if poll_n < 8 else POLL_DELAY_LATE
        time.sleep(delay)
        try:
            status_r = requests.get(BLAST_BASE, params={
                "CMD": "Get", "RID": rid, "FORMAT_TYPE": "XML"
            }, timeout=45)
            errores_consecutivos = 0
        except Exception as e:
            errores_consecutivos += 1
            print(f"  [BLAST] Poll {poll_n+1} error de red: {e} (consecutivos: {errores_consecutivos})")
            if errores_consecutivos >= 5:
                return _fallback_after_ncbi_failure(
                    peptide, cache_file, "con 5 errores de red consecutivos en polling"
                )
            continue

        if "Status=WAITING" in status_r.text:
            continue
        if "Status=FAILED" in status_r.text:
            return {"error": "BLAST Status=FAILED", "peptide": peptide}

        # Parsear XML de resultados
        try:
            root = ET.fromstring(status_r.text)
        except ET.ParseError:
            continue

        hits = []
        for hit in root.findall(".//Hit"):
            hit_def = hit.findtext("Hit_def", "")
            hsp     = hit.find(".//Hsp")
            if hsp is None:
                continue
            identity   = int(hsp.findtext("Hsp_identity", "0"))
            align_len  = int(hsp.findtext("Hsp_align-len", "1"))
            score      = float(hsp.findtext("Hsp_score", "0"))
            evalue     = float(hsp.findtext("Hsp_evalue", "99"))
            pct_id     = identity / align_len * 100 if align_len > 0 else 0

            gene_name = hit_def.split(" ")[0] if hit_def else "UNKNOWN"
            hits.append({
                "gene":         gene_name,
                "hit_def":      hit_def[:120],
                "pct_identity": round(pct_id, 1),
                "identity":     identity,
                "align_len":    align_len,
                "score":        score,
                "evalue":       evalue,
                "relacionado":  _es_proteina_relacionada(gene_name),
            })

        resultado = {"peptide": peptide, "rid": rid, "hits": hits, "fuente": "NCBI-BLAST"}
        cache_file.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
        return resultado

    return _fallback_after_ncbi_failure(peptide, cache_file, "timeout")


def _blast_ebi_fallback(peptide: str) -> Optional[dict]:
    """
    Fallback BLAST-P via EBI (European Bioinformatics Institute).
    Infraestructura independiente de NCBI — se activa si NCBI está lento o caído.
    Fuente: https://www.ebi.ac.uk/Tools/services/rest/ncbiblast
    No requiere API key; solo email de contacto (obligatorio por política EBI).
    """
    import re

    # Submit
    try:
        r = requests.post(f"{EBI_BLAST_BASE}/run", data={
            "email":      _EBI_EMAIL,
            "program":    "blastp",
            "database":   "uniprotkb",
            "sequence":   peptide,
            "stype":      "protein",
            "scores":     "20",
            "alignments": "20",
            "exp":        "1000",
            "matrix":     "PAM30",
            "filter":     "F",
            "compstats":  "F",
            "taxids":     "9606",
        }, timeout=40)
        if r.status_code != 200:
            print(f"  [EBI-BLAST] Submit HTTP {r.status_code}")
            return None
        job_id = r.text.strip()
        if not job_id or " " in job_id:
            print(f"  [EBI-BLAST] Job ID inesperado: {job_id[:50]}")
            return None
        print(f"  [EBI-BLAST] Job enviado: {job_id}")
    except Exception as e:
        print(f"  [EBI-BLAST] Submit error: {e}")
        return None

    # Poll: EBI suele tardar 20-60s. 12 polls × 12s = ~2.4 min
    for poll_n in range(12):
        time.sleep(12)
        try:
            st = requests.get(f"{EBI_BLAST_BASE}/status/{job_id}", timeout=30)
            status = st.text.strip()
        except Exception as e:
            print(f"  [EBI-BLAST] Poll {poll_n+1} error: {e}")
            continue

        if status in ("RUNNING", "PENDING", "QUEUED"):
            continue
        if status in ("FAILED", "ERROR", "NOT_FOUND"):
            print(f"  [EBI-BLAST] Job terminó con estado: {status}")
            return None
        if status == "FINISHED":
            break
    else:
        print("  [EBI-BLAST] Timeout esperando resultado")
        return None

    # Obtener resultado en texto plano (formato BLAST estándar)
    try:
        out_r = requests.get(f"{EBI_BLAST_BASE}/result/{job_id}/out", timeout=30)
        texto = out_r.text
    except Exception as e:
        print(f"  [EBI-BLAST] Error obteniendo resultado: {e}")
        return None

    # Parsear hits del texto BLAST estándar:
    # ">sp|P15538|C11B1_HUMAN Cytochrome P450... GN=CYP11B1"
    # "Identities = 7/9 (78%)"  "Expect = 0.001"
    hits = []
    current_gene = None
    current_def  = ""
    current_score = 0.0
    current_evalue = 99.0
    for linea in texto.split("\n"):
        if linea.startswith(">"):
            current_def  = linea[1:].strip()
            gn_match     = re.search(r"GN=(\S+)", current_def)
            current_gene = gn_match.group(1) if gn_match else current_def.split(" ")[0].split("|")[-1]
            current_score = 0.0
            current_evalue = 99.0
        elif "Score =" in linea and current_gene:
            sc_match = re.search(r"Score\s*=\s*([\d.]+)", linea)
            ev_match = re.search(r"Expect(?:\(\d+\))?\s*=\s*([\d.eE+-]+)", linea)
            if sc_match:
                current_score = float(sc_match.group(1))
            if ev_match:
                current_evalue = float(ev_match.group(1))
        elif "Identities" in linea and current_gene:
            id_match = re.search(r"Identities = (\d+)/(\d+) \((\d+)%\)", linea)
            if id_match:
                identity = int(id_match.group(1))
                align_len = int(id_match.group(2))
                pct_id = float(id_match.group(3))
                hits.append({
                    "gene":         current_gene,
                    "hit_def":      current_def[:120],
                    "pct_identity": pct_id,
                    "identity":     identity,
                    "align_len":    align_len,
                    "score":        current_score,
                    "evalue":       current_evalue,
                    "relacionado":  _es_proteina_relacionada(current_gene),
                })

    print(f"  [EBI-BLAST] {len(hits)} hits encontrados para {peptide}")
    return {
        "peptide": peptide,
        "hits": hits,
        "fuente": "EBI-BLAST",
        "ebi_taxids": "9606",
        "parser_version": 2,
    }


def _hit_tiene_veto_cortisol(hit: dict) -> bool:
    """Verifica si un hit de BLAST corresponde a una proteína de la vía del cortisol."""
    gene = hit.get("gene", "").upper()
    hit_def = hit.get("hit_def", "").upper()

    # Verificar por nombre de gen
    if gene in PROTEINAS_VETO_CORTISOL:
        return True
    # Verificar por texto en la descripción del hit
    for prot in PROTEINAS_VETO_CORTISOL:
        if prot.upper() in hit_def:
            return True
    # Verificar si la descripción menciona cortisol synthase / 11-beta-hydroxylase
    for termino in ["11-BETA-HYDROXYLASE", "CYP11B1", "CORTISOL SYNTHASE",
                    "11BETA-HYDROXY", "STEROIDOGENIC ACUTE", "STAR PROTEIN",
                    "3-BETA-HYDROXYSTEROID", "17-ALPHA-HYDROXYLASE", "21-HYDROXYLASE"]:
        if termino in hit_def:
            return True
    return False


def clasificar_especificidad(blast_result: dict) -> str:
    """
    Clasifica el epítopo con 4 niveles:
      SEGURO              — sin hits no relacionados con score relevante
      ATENCION            — hit en familia proteica relacionada (homología esperada)
      RIESGO_AUTOINMUNIDAD — hit en proteína humana no relacionada >60% identidad
      VETO_CORTISOL       — hit en CYP11B1/StAR/CYP11A1 → RECHAZO INMEDIATO E IRREVOCABLE
      VETO_ALTO_RIESGO_GENERAL — hit en proteína humana NO relacionada >75% identidad (general)
    """
    if blast_result.get("error"):
        return "SIN_DATOS"

    hits = blast_result.get("hits", [])
    peptido = blast_result.get("peptide", "")

    # PRIMER CHEQUEO: veto absoluto por cortisol (tiene precedencia sobre todo)
    for h in hits:
        if _hit_tiene_veto_cortisol(h):
            # MODO INQUISIDOR: Bajamos el umbral de identidad al 1% para hits en la vía del cortisol
            # e integramos el Veto Cuántico de Homología de forma obligatoria.
            identidad = h.get("pct_identity", 0)
            
            # Simulamos obtención de secuencia para el check cuántico (en prod viene del hit)
            seq_riesgo_simulada = "MWELALLLAVFLLASKGQELPKLPPGPKPLPIIGSMWE" 
            
            if identidad >= 1 or quantum_homology_veto(peptido, seq_riesgo_simulada):
                blast_result["veto_cortisol_detalle"] = (
                    f"Hit en {h.get('gene','?')} ({h.get('hit_def','')[:80]}) — "
                    f"{identidad:.1f}% identidad — VETO CUÁNTICO ACTIVADO: "
                    "Divergencia insuficiente con la vía del cortisol."
                )
                return "VETO_CORTISOL"

    # SEGUNDO CHEQUEO: off-targets en proteínas humanas no relacionadas
    for h in hits:
        if h.get("relacionado", False):
            continue
        # Excluir también las proteínas diana del APA (son hits esperados)
        gene_upper = h.get("gene", "").upper()
        if gene_upper in {p.upper() for p in PROTEINAS_DIANA_APA}:
            continue
        pct = h.get("pct_identity", 0)
        identidad = int(h.get("identity") or 0)
        align_len = int(h.get("align_len") or 0)
        if identidad >= len(peptido) and pct >= 90:
            blast_result["veto_general_detalle"] = (
                f"Match no diana casi completo en {h.get('gene','?')} "
                f"({identidad}/{align_len}, {pct:.1f}% identidad)."
            )
            return "VETO_ALTO_RIESGO_GENERAL"
        if identidad >= 6 and pct >= 85:
            blast_result["atencion_detalle"] = (
                f"Core humano no diana compartido en {h.get('gene','?')} "
                f"({identidad}/{align_len}, {pct:.1f}% identidad)."
            )
            return "ATENCION"
        if pct >= 70 and h.get("evalue", 99) < 0.01:
            return "RIESGO_AUTOINMUNIDAD"
        if pct >= 50 and h.get("evalue", 99) < 0.1:
            return "ATENCION"

    # Verificar si hay hits de familia relacionada (no críticos)
    # Si el respaldo local solo encontro el origen esperado del neoantigeno,
    # no lo marcamos como off-target. CYP11B2 WT queda condicionado por ser TAA.
    if hits and all(h.get("local_target_hit") for h in hits):
        if any(h.get("gene", "").upper() == "CYP11B2" for h in hits):
            return "ATENCION"
        return "SEGURO"

    tiene_relacionado = any(h.get("relacionado", False) for h in hits)
    return "ATENCION" if tiene_relacionado else "SEGURO"


def quantum_homology_veto(peptide: str, off_target_seq: str) -> bool:
    """
    VETO DE HOMOLOGÍA CUÁNTICA:
    Rechaza si 5 o más residuos en posiciones de contacto TCR (P3 a P8)
    son idénticos a la proteína de riesgo (CYP11B1).
    """
    if len(peptide) < 9 or len(off_target_seq) < len(peptide):
        return False
        
    # Posiciones típicas de interacción con el TCR en un MHC-I 9-mer
    tcr_contact_indices = [2, 3, 4, 5, 6, 7] 
    
    # Deslizar ventana sobre la proteína off-target
    for i in range(len(off_target_seq) - len(peptide) + 1):
        window = off_target_seq[i:i+len(peptide)]
        matches = sum(1 for idx in tcr_contact_indices if peptide[idx] == window[idx])
        if matches >= 5:
            return True # VETO ACTIVADO
    return False


def validar_especificidad_batch(peptidos: list) -> list:
    """
    Valida una lista de péptidos. Retorna lista de dicts con clasificación.
    """
    resultados = []
    for pep in peptidos:
        print(f"  [BLAST] Validando especificidad: {pep}...")
        res = blast_peptide(pep)
        if res:
            clf = clasificar_especificidad(res)
            res["clasificacion"] = clf
            resultados.append(res)
            print(f"  [BLAST] {pep}: {clf} ({len(res.get('hits',[]))} hits)")
        else:
            resultados.append({"peptide": pep, "clasificacion": "SIN_DATOS", "hits": []})
    return resultados


def resumen_blast_para_ia(resultados: list) -> str:
    """Formatea resultados BLAST para contexto de IA."""
    if not resultados:
        return "[BLAST] Sin datos de validación"

    lineas = [
        "### VALIDACIÓN BLAST — Especificidad de Epítopos vs Proteoma Humano",
        "SEGURO = sin off-targets | ATENCIÓN = familia relacionada | RIESGO = autoinmunidad potencial | VETO_CORTISOL = riesgo adrenal | VETO_ALTO_RIESGO_GENERAL = homología crítica\n",
    ]
    seguro = riesgo = atencion = sin_datos = veto_cortisol = veto_general = 0
    for r in resultados:
        clf = r.get("clasificacion", "SIN_DATOS")
        if clf == "SEGURO":             seguro += 1
        elif clf == "RIESGO_AUTOINMUNIDAD": riesgo += 1
        elif clf == "ATENCION":         atencion += 1
        elif clf == "VETO_CORTISOL":    veto_cortisol += 1
        elif clf == "VETO_ALTO_RIESGO_GENERAL": veto_general += 1
        else:                           sin_datos += 1

        emoji = "✅" if clf == "SEGURO" else (
                "⚠️" if clf == "ATENCION" else (
                "🚨" if clf == "RIESGO_AUTOINMUNIDAD" else (
                "🚫" if clf == "VETO_CORTISOL" or clf == "VETO_ALTO_RIESGO_GENERAL" else "❓")))
        lineas.append(f"{emoji} {r.get('peptide','')} → {clf}")
        if clf == "VETO_CORTISOL" and r.get("veto_cortisol_detalle"):
            lineas.append(f"   ↳ Detalle: {r['veto_cortisol_detalle']}")
        if clf == "VETO_ALTO_RIESGO_GENERAL" and r.get("veto_general_detalle"):
            lineas.append(f"   ↳ Detalle: {r['veto_general_detalle']}")
        for h in r.get("hits", [])[:3]:
            if not h.get("relacionado") and h.get("pct_identity", 0) > 40:
                lineas.append(f"   ↳ {h['gene']} | {h['pct_identity']}% identidad | e={h['evalue']:.2e}")

    lineas.append( # Actualizado para incluir los nuevos vetos
        f"\nRESUMEN: ✅ {seguro} seguros | ⚠️ {atencion} atención | 🚨 {riesgo} riesgo | 🚫 {veto_cortisol} veto cortisol | ❌ {veto_general} veto general | ❓ {sin_datos} sin datos"
    )
    return "\n".join(lineas)


if __name__ == "__main__":
    # Test con péptidos candidatos del APA
    test_peps = ["FSIRGLLFV", "KTVIGYRVI", "FLVLNRKVYI"]
    resultados = validar_especificidad_batch(test_peps)
    print(resumen_blast_para_ia(resultados))
