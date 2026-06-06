"""
epitope_expander.py — Genera y rankea candidatos peptidicos expandidos.

Costo $0. Solo computo local. Sin API.

Pipeline:
  1. Carga secuencias proteinicas de los driver genes (UniProt cache local)
  2. Aplica mutaciones conocidas (G151R, L168R, S410L, L104R, etc)
  3. Genera todos los 8/9/10/11-mer que contengan el residuo mutado
  4. Cross-referencia con HLA Ligand Atlas (peptidos presentados en sanos)
  5. Heuristica de anchor residues para panel HLA latinoamericano
  6. Rankea y exporta JSON + HTML

Limitaciones honestas (declaradas):
  - El score MHC es HEURISTICO (anchor residues) — no reemplaza MHCflurry/NetMHCpan
  - Sirve para EXPANDIR el pool de candidatos, no para validar uno final
  - Los candidatos top deben pasar por Agente 4/5 (MHCflurry real) en el siguiente ciclo

Ejecutable: python -m tools.epitope_expander
"""
import json
import csv
from pathlib import Path
from datetime import datetime

# ── Rutas ─────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SECUENCIAS_CACHE = RESULTS / "biotools_cache"
IMMUNOPEP_DIR = RESULTS / "immunopeptidomics"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

# ── Driver mutations conocidas en APA ─────────────────────────────────

_DRIVER_MUTATIONS_BASELINE = [
    # (gen, uniprot, posicion (1-indexed), residuo_WT, residuo_mut)
    ("KCNJ5",   "P48544", 151, "G", "R"),  # G151R — mas comun, ~40% APA
    ("KCNJ5",   "P48544", 168, "L", "R"),  # L168R
    ("CACNA1D", "Q01668", 410, "S", "L"),  # S410L
    ("CACNA1D", "Q01668", 747, "F", "L"),  # F747L
    ("ATP1A1",  "P05023", 104, "L", "R"),  # L104R
    ("ATP1A1",  "P05023", 332, "V", "G"),  # V332G
]


def _load_driver_mutations() -> list[tuple]:
    """Determina que set de mutaciones usar:
    - Si la variable de entorno CONN_CURE_EXPANDED_SET=1 esta presente Y
      existe el JSON inputs_expanded/driver_mutations_expanded_v1.json,
      carga el set expandido (filtrando 'unverified' y 'deletion').
    - En cualquier otro caso retorna el set baseline (6 mutaciones).

    Esto es retro-compatible: comportamiento por defecto NO cambia.
    """
    import os
    if os.environ.get("CONN_CURE_EXPANDED_SET", "") != "1":
        return list(_DRIVER_MUTATIONS_BASELINE)

    json_path = (Path(__file__).resolve().parent.parent
                 / "inputs_expanded"
                 / "driver_mutations_expanded_v1.json")
    if not json_path.exists():
        print(f"[EXPANDER] CONN_CURE_EXPANDED_SET=1 pero no existe el JSON:")
        print(f"           {json_path}")
        print(f"[EXPANDER] Cayendo al set baseline.")
        return list(_DRIVER_MUTATIONS_BASELINE)

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[EXPANDER] Error leyendo {json_path.name}: {e}")
        print(f"[EXPANDER] Cayendo al set baseline.")
        return list(_DRIVER_MUTATIONS_BASELINE)

    # Filtros: excluir mutaciones unverified y deletions
    ok_status = {
        "baseline_existing",
        "expansion_new",
        "expansion_new_gene",
    }
    tuplas = []
    for m in data.get("driver_mutations", []):
        if m.get("status") in ok_status:
            try:
                tuplas.append((
                    m["gen"],
                    m["uniprot"],
                    int(m["position"]),
                    m["wt"],
                    m["mut"],
                ))
            except (KeyError, ValueError):
                continue

    if not tuplas:
        print(f"[EXPANDER] JSON expandido vacio despues de filtrar.")
        print(f"[EXPANDER] Cayendo al set baseline.")
        return list(_DRIVER_MUTATIONS_BASELINE)

    print(f"[EXPANDER] *** MODO EXPANDIDO ACTIVO ***")
    print(f"[EXPANDER] Cargadas {len(tuplas)} mutaciones del JSON externo")
    return tuplas


DRIVER_MUTATIONS = _load_driver_mutations()

# CYP11B2 es sobreexpresion (no hay mutacion puntual) — tratado aparte como TAA
CYP11B2_TAA = ("CYP11B2", "P19099")  # se generan epitopos del WT, etiquetados TAA

PEPTIDE_LENGTHS = (8, 9, 10, 11)

# ── Panel HLA con anchor residues conocidos ──────────────────────────
# Referencia: SYFPEITHI / NetMHCpan benchmarks
# Cada entrada: {alelo: {posicion: residuos_anchor_preferidos}}
# Los anchor residues son los que mas contribuyen al binding

HLA_PANEL = {
    "HLA-A*02:01": {
        "frecuencia_global": 0.28,    # ~28% poblacion global
        "frecuencia_latam":  0.20,    # menos en LATAM que en Europa
        "anchor": {
            2: set("LMIVAT"),
            -1: set("VLIMA"),
        },
    },
    "HLA-A*24:02": {
        "frecuencia_global": 0.18,
        "frecuencia_latam":  0.22,    # comun en LATAM/Asia
        "anchor": {
            2: set("YFW"),
            -1: set("LFIM"),
        },
    },
    "HLA-A*01:01": {
        "frecuencia_global": 0.16,
        "frecuencia_latam":  0.14,
        "anchor": {
            3: set("DE"),
            -1: set("Y"),
        },
    },
    "HLA-A*03:01": {
        "frecuencia_global": 0.15,
        "frecuencia_latam":  0.10,
        "anchor": {
            2: set("LMVI"),
            -1: set("KRY"),
        },
    },
    "HLA-A*68:01": {
        "frecuencia_global": 0.05,
        "frecuencia_latam":  0.12,    # MAS comun en LATAM (Andinos)
        "anchor": {
            2: set("TVAI"),
            -1: set("KR"),
        },
    },
    "HLA-B*07:02": {
        "frecuencia_global": 0.13,
        "frecuencia_latam":  0.08,
        "anchor": {
            2: set("P"),
            -1: set("LFY"),
        },
    },
    "HLA-B*35:01": {
        "frecuencia_global": 0.06,
        "frecuencia_latam":  0.15,    # comun LATAM
        "anchor": {
            2: set("P"),
            -1: set("YLFM"),
        },
    },
}


# ── I/O helpers ──────────────────────────────────────────────────────

def cargar_secuencia_uniprot(uniprot_id: str) -> str:
    """Lee la secuencia de un archivo cache .seq y la devuelve como string."""
    f = SECUENCIAS_CACHE / f"uniprot_{uniprot_id}.seq"
    if not f.exists():
        raise FileNotFoundError(f"Cache no encontrado: {f}")
    seq = f.read_text(encoding="utf-8", errors="ignore").strip()
    # Limpiar todo lo que no sea aminoacido (por si vino con header FASTA)
    aa = "ACDEFGHIKLMNPQRSTVWY"
    return "".join(c for c in seq if c.upper() in aa).upper()


def aplicar_mutacion(seq: str, posicion: int, wt: str, mut: str) -> tuple[str, bool]:
    """Aplica la mutacion en posicion 1-indexed. Devuelve (seq_mut, ok)."""
    i = posicion - 1
    if i < 0 or i >= len(seq):
        return seq, False
    if seq[i].upper() != wt.upper():
        # El WT no coincide — puede ser isoforma distinta. Devolvemos seq sin cambios.
        return seq, False
    return seq[:i] + mut.upper() + seq[i+1:], True


# ── Generacion de peptidos ───────────────────────────────────────────

def generar_peptidos_que_contienen_posicion(seq_mut: str, posicion_mut: int,
                                            lengths=PEPTIDE_LENGTHS) -> list[dict]:
    """
    Genera TODOS los peptidos de longitudes dadas que contengan la posicion_mut.
    Devuelve lista de dicts con metadata.
    """
    i_mut = posicion_mut - 1
    out = []
    for k in lengths:
        # Las ventanas que contienen i_mut empiezan en [i_mut-k+1, i_mut]
        start_min = max(0, i_mut - k + 1)
        start_max = min(len(seq_mut) - k, i_mut)
        for start in range(start_min, start_max + 1):
            pep = seq_mut[start:start + k]
            pos_within = i_mut - start + 1  # 1-indexed dentro del peptido
            out.append({
                "secuencia": pep,
                "length": k,
                "start_in_protein": start + 1,
                "end_in_protein":   start + k,
                "mut_position_in_peptide": pos_within,
            })
    return out


def generar_peptidos_taa_cyp11b2(seq: str, lengths=PEPTIDE_LENGTHS,
                                  max_por_length=50) -> list[dict]:
    """
    Para CYP11B2 (sin mutacion puntual) — muestrea peptidos del WT como TAA.
    Limita a max_por_length para no explotar.
    """
    out = []
    for k in lengths:
        # Tomar el primer max_por_length deslizando ventana
        for start in range(0, min(len(seq) - k + 1, max_por_length * 5), 5):
            pep = seq[start:start + k]
            out.append({
                "secuencia": pep,
                "length": k,
                "start_in_protein": start + 1,
                "end_in_protein":   start + k,
                "mut_position_in_peptide": None,  # TAA, no hay mutacion
            })
    return out


# ── Cross-reference HLA Ligand Atlas ────────────────────────────────

_atlas_cache = {"loaded": False, "peptides": {}}

def cargar_hla_ligand_atlas() -> dict:
    """
    Carga el TSV de HLA Ligand Atlas en memoria.
    Devuelve {peptide_seq: {hla_class, tissues, alleles_short}}
    """
    if _atlas_cache["loaded"]:
        return _atlas_cache["peptides"]

    f = IMMUNOPEP_DIR / "HLA_aggregated.tsv"
    if not f.exists():
        # Fallback: peptides simple
        f = IMMUNOPEP_DIR / "HLA_peptides.tsv"

    peptides = {}
    if not f.exists():
        _atlas_cache["loaded"] = True
        return peptides

    try:
        with f.open("r", encoding="utf-8", errors="ignore", newline="") as fh:
            reader = csv.DictReader(fh, delimiter="\t")
            for row in reader:
                seq = (row.get("peptide_sequence") or "").strip().upper()
                if not seq:
                    continue
                peptides[seq] = {
                    "hla_class": row.get("hla_class", ""),
                    "tissues": (row.get("tissues") or "")[:200],
                    "n_alleles": (row.get("donor_alleles") or "").count(","),
                }
    except Exception as e:
        print(f"[ATLAS] Warning al leer {f.name}: {e}")

    _atlas_cache["loaded"] = True
    _atlas_cache["peptides"] = peptides
    return peptides


def buscar_atlas(peptide: str, atlas: dict) -> dict:
    """
    Busca un peptido en el atlas.
    Devuelve {match_type, info} donde match_type es: 'EXACT', 'SUBSTRING_OF', 'CONTAINS', 'NONE'
    """
    pep = peptide.upper().strip()
    if pep in atlas:
        return {"match_type": "EXACT", "info": atlas[pep]}

    # SUBSTRING_OF: nuestro peptido es subcadena de algun presentado mas largo
    # (solo verificar contra peptidos de tamaño cercano para no eternizarse)
    for k in (len(pep)+1, len(pep)+2, len(pep)+3, len(pep)+4, len(pep)+5):
        for atlas_pep, info in atlas.items():
            if len(atlas_pep) == k and pep in atlas_pep:
                return {"match_type": "SUBSTRING_OF", "match_atlas_pep": atlas_pep, "info": info}

    return {"match_type": "NONE", "info": None}


# ── Heuristica de anchor para HLA ────────────────────────────────────

def score_anchor_para_alelo(peptide: str, anchor: dict) -> int:
    """
    Devuelve cuantos anchors del alelo cumple el peptido (0, 1 o 2).
    anchor: dict {pos: set_residuos} donde pos puede ser 2, 3, -1, -2...
    """
    score = 0
    L = len(peptide)
    for pos, allowed in anchor.items():
        if pos > 0:
            i = pos - 1
        else:
            i = L + pos
        if 0 <= i < L and peptide[i] in allowed:
            score += 1
    return score


def evaluar_peptido_hla_panel(peptide: str) -> dict:
    """
    Para cada alelo del panel, calcula anchor_score.
    Devuelve {alelo: score} y un score global ponderado por frecuencia LATAM.
    """
    detalles = {}
    score_global = 0.0
    total_freq = 0.0
    for alelo, info in HLA_PANEL.items():
        # Solo evaluar si el peptido es del largo apropiado (8-11 para MHC-I)
        if len(peptide) < 8 or len(peptide) > 11:
            continue
        s = score_anchor_para_alelo(peptide, info["anchor"])
        detalles[alelo] = s
        # Ponderar por frecuencia LATAM
        freq = info["frecuencia_latam"]
        score_global += s * freq
        total_freq += freq

    score_normalizado = (score_global / total_freq) if total_freq > 0 else 0
    n_alelos_compatibles = sum(1 for s in detalles.values() if s >= 1)

    return {
        "anchor_por_alelo": detalles,
        "anchor_score_ponderado": round(score_normalizado, 3),
        "n_alelos_compatibles": n_alelos_compatibles,
    }


# ── Master pipeline ───────────────────────────────────────────────────

def expandir_candidatos() -> dict:
    """Pipeline completo. Devuelve dict con todos los resultados."""
    print("[EXPANDER] Iniciando expansion de candidatos peptidicos...")
    print(f"[EXPANDER] Driver mutations: {len(DRIVER_MUTATIONS)}")
    print(f"[EXPANDER] Longitudes a explorar: {PEPTIDE_LENGTHS}")
    print(f"[EXPANDER] Panel HLA: {len(HLA_PANEL)} alelos")

    todos_candidatos = []

    # 1. Driver mutations puntuales
    for gen, uniprot, pos, wt, mut in DRIVER_MUTATIONS:
        try:
            seq = cargar_secuencia_uniprot(uniprot)
        except FileNotFoundError:
            print(f"[EXPANDER]   {gen} ({uniprot}): secuencia no en cache — saltando")
            continue

        seq_mut, ok = aplicar_mutacion(seq, pos, wt, mut)
        if not ok:
            print(f"[EXPANDER]   {gen} {wt}{pos}{mut}: WT en cache no coincide — saltando")
            continue

        peptidos = generar_peptidos_que_contienen_posicion(seq_mut, pos)
        print(f"[EXPANDER]   {gen} {wt}{pos}{mut}: {len(peptidos)} peptidos generados")

        for p in peptidos:
            p["gen"] = gen
            p["uniprot"] = uniprot
            p["mutacion"] = f"{wt}{pos}{mut}"
            p["fuente"] = "DRIVER_MUTATION"
            todos_candidatos.append(p)

    # 2. CYP11B2 como TAA
    try:
        seq_cyp = cargar_secuencia_uniprot(CYP11B2_TAA[1])
        peptidos_taa = generar_peptidos_taa_cyp11b2(seq_cyp)
        print(f"[EXPANDER]   {CYP11B2_TAA[0]} TAA (sobreexpresion): {len(peptidos_taa)} peptidos generados")
        for p in peptidos_taa:
            p["gen"] = CYP11B2_TAA[0]
            p["uniprot"] = CYP11B2_TAA[1]
            p["mutacion"] = "TAA_overexpression"
            p["fuente"] = "TAA_OVEREXPRESSION"
            todos_candidatos.append(p)
    except Exception as e:
        print(f"[EXPANDER]   CYP11B2 TAA: error — {e}")

    print(f"[EXPANDER] Total bruto: {len(todos_candidatos)} candidatos generados")

    # 3. Cargar HLA Ligand Atlas
    print("[EXPANDER] Cargando HLA Ligand Atlas (puede tardar ~5-10s)...")
    atlas = cargar_hla_ligand_atlas()
    print(f"[EXPANDER] HLA Ligand Atlas: {len(atlas)} peptidos en memoria")

    # 4. Evaluar cada candidato
    print("[EXPANDER] Evaluando candidatos contra atlas + HLA panel...")
    for p in todos_candidatos:
        seq = p["secuencia"]
        # Cross-reference atlas
        atlas_match = buscar_atlas(seq, atlas)
        p["atlas_match_type"] = atlas_match["match_type"]
        if atlas_match["match_type"] == "EXACT" and atlas_match["info"]:
            info = atlas_match["info"]
            p["atlas_hla_class"] = info.get("hla_class", "")
            p["atlas_tissues"]   = info.get("tissues", "")
            p["atlas_n_alleles"] = info.get("n_alleles", 0)
        # Anchor score
        eval_hla = evaluar_peptido_hla_panel(seq)
        p["anchor_score_ponderado"] = eval_hla["anchor_score_ponderado"]
        p["n_alelos_compatibles"]   = eval_hla["n_alelos_compatibles"]
        p["anchor_por_alelo"]       = eval_hla["anchor_por_alelo"]

    # 5. Aplicar reglas de exclusion / penalizacion
    print("[EXPANDER] Aplicando reglas de seguridad...")
    for p in todos_candidatos:
        razones = []
        # Si esta en HLA Ligand Atlas como EXACT → presentado en tejido sano
        if p.get("atlas_match_type") == "EXACT":
            tissues = (p.get("atlas_tissues") or "").lower()
            # Si esta presente en tejido adrenal o nucleos importantes → BLOQUEAR
            criticos = ["adrenal", "kidney", "liver", "heart", "lung", "brain"]
            if any(c in tissues for c in criticos):
                razones.append("ATLAS_EXACT_HEALTHY_TISSUE — presentado en tejido sano critico")
                p["audit_status"] = "BLOQUEADO_ATLAS"
            else:
                razones.append("ATLAS_EXACT — presentado en otros tejidos sanos")
                p["audit_status"] = "ATENCION_ATLAS"
        elif p.get("atlas_match_type") == "SUBSTRING_OF":
            razones.append("ATLAS_SUBSTRING — subcadena de peptido sano presentado")
            p["audit_status"] = "ATENCION_ATLAS"
        else:
            # No match con atlas → bueno (es tumor-specifico potencial)
            p["audit_status"] = "NOVEDOSO"

        # Anchor cero en todos los alelos = peptido improbable de bindear
        if p["n_alelos_compatibles"] == 0:
            razones.append("SIN_ANCHOR — no cumple anchor en ningun alelo del panel")
            if p.get("audit_status") == "NOVEDOSO":
                p["audit_status"] = "DEBIL_ANCHOR"
        p["razones"] = razones

    # 6. Score final combinado
    for p in todos_candidatos:
        # Bonus por novedad (no presentado en sanos)
        novedad = 2.0 if p["audit_status"] == "NOVEDOSO" else (1.0 if p["audit_status"] == "ATENCION_ATLAS" else 0.0)
        # Bonus por presencia en multiples alelos
        cobertura = p["n_alelos_compatibles"] * 0.5
        # Bonus por anchor score
        anchor = p["anchor_score_ponderado"]
        # Penalty por estar bloqueado
        penalty = -5.0 if p["audit_status"] == "BLOQUEADO_ATLAS" else 0.0

        p["score_final"] = round(novedad + cobertura + anchor + penalty, 3)

    # 7. Rankear
    todos_candidatos.sort(key=lambda x: -x["score_final"])

    # Estadisticas
    n_novedosos    = sum(1 for p in todos_candidatos if p["audit_status"] == "NOVEDOSO")
    n_atencion     = sum(1 for p in todos_candidatos if p["audit_status"] == "ATENCION_ATLAS")
    n_bloqueados   = sum(1 for p in todos_candidatos if p["audit_status"] == "BLOQUEADO_ATLAS")
    n_debil_anchor = sum(1 for p in todos_candidatos if p["audit_status"] == "DEBIL_ANCHOR")

    print()
    print(f"[EXPANDER] RESULTADOS:")
    print(f"  Total candidatos: {len(todos_candidatos)}")
    print(f"  NOVEDOSOS (no en atlas, anchor OK): {n_novedosos}")
    print(f"  ATENCION_ATLAS (parcial match sanos): {n_atencion}")
    print(f"  BLOQUEADOS (atlas en tejido critico): {n_bloqueados}")
    print(f"  DEBIL_ANCHOR (sin anchor en panel):   {n_debil_anchor}")

    return {
        "timestamp": datetime.now().isoformat(),
        "total_candidatos": len(todos_candidatos),
        "stats": {
            "novedosos": n_novedosos,
            "atencion_atlas": n_atencion,
            "bloqueados": n_bloqueados,
            "debil_anchor": n_debil_anchor,
        },
        "candidatos_rankeados": todos_candidatos,
    }


# ── Exportacion ─────────────────────────────────────────────────────

def guardar_resultados(data: dict) -> tuple[Path, Path]:
    """Guarda JSON y HTML. Devuelve (json_path, html_path)."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)

    json_path = SESIONES / f"{ts}_epitope_expander.json"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    html_path = REPORTES / f"CONN_CURE_EpitopeExpander_{ts}.html"
    html_path.write_text(generar_html(data), encoding="utf-8")

    return json_path, html_path


def generar_html(data: dict) -> str:
    cand = data.get("candidatos_rankeados", [])
    stats = data.get("stats", {})

    top_novedosos = [p for p in cand if p["audit_status"] == "NOVEDOSO"][:25]
    todos_top = cand[:50]

    html = []
    html.append("""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE — Epitope Expander</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1200px;margin:0 auto}
h1{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}
h2{color:#90caf9;margin-top:24px}
table{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332;font-size:0.9em}
th{background:#1565c0;color:white;padding:6px;text-align:left}
td{border:1px solid #263544;padding:6px}
.NOVEDOSO{color:#66bb6a;font-weight:bold}
.ATENCION_ATLAS{color:#ffa726;font-weight:bold}
.BLOQUEADO_ATLAS{color:#ef5350;font-weight:bold}
.DEBIL_ANCHOR{color:#7a8a9a}
.muted{color:#7a8a9a;font-size:0.9em}
.box{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}
code{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}
</style></head><body>""")
    html.append("<h1>🔬 CONN-CURE — Epitope Expander v1</h1>")
    html.append(f"<p class='muted'>Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')} — solo computo local, costo $0</p>")

    html.append("<div class='box'>")
    html.append(f"<p><b>Total candidatos generados:</b> {data.get('total_candidatos', 0)}</p>")
    html.append(f"<p><span class='NOVEDOSO'>NOVEDOSOS</span> (no presentados en tejidos sanos + anchor OK): <b>{stats.get('novedosos',0)}</b></p>")
    html.append(f"<p><span class='ATENCION_ATLAS'>ATENCION_ATLAS</span> (partial match en sanos): <b>{stats.get('atencion_atlas',0)}</b></p>")
    html.append(f"<p><span class='BLOQUEADO_ATLAS'>BLOQUEADOS</span> (atlas en tejido critico — adrenal/kidney/heart/liver/brain): <b>{stats.get('bloqueados',0)}</b></p>")
    html.append(f"<p><span class='DEBIL_ANCHOR'>DEBIL_ANCHOR</span> (sin anchor residues): <b>{stats.get('debil_anchor',0)}</b></p>")
    html.append("</div>")

    html.append("<h2>⭐ Top 25 NOVEDOSOS (candidatos prioritarios)</h2>")
    html.append("<p class='muted'>Peptidos NO presentados en tejidos sanos (HLA Ligand Atlas) + anchor residues compatibles. Estos son los que mereceria correr en MHCflurry/NetMHCpan real.</p>")
    if not top_novedosos:
        html.append("<p class='muted'>No se encontraron novedosos. Revisar reglas de filtrado.</p>")
    else:
        html.append("<table><tr><th>#</th><th>Peptido</th><th>Gen</th><th>Mutacion</th><th>Len</th><th>Anchor</th><th>Alelos compat</th><th>Score final</th><th>Razones</th></tr>")
        for i, p in enumerate(top_novedosos, 1):
            razones = " | ".join(p.get("razones", [])) or "—"
            html.append(
                f"<tr><td>{i}</td>"
                f"<td><code>{p['secuencia']}</code></td>"
                f"<td>{p.get('gen','?')}</td>"
                f"<td>{p.get('mutacion','?')}</td>"
                f"<td>{p['length']}</td>"
                f"<td>{p.get('anchor_score_ponderado','?')}</td>"
                f"<td>{p.get('n_alelos_compatibles','?')}/{len(HLA_PANEL)}</td>"
                f"<td><b>{p.get('score_final','?')}</b></td>"
                f"<td class='muted'>{razones[:80]}</td></tr>"
            )
        html.append("</table>")

    html.append("<h2>📊 Top 50 globales (todos los status)</h2>")
    html.append("<table><tr><th>#</th><th>Peptido</th><th>Gen / Mut</th><th>Status</th><th>Atlas</th><th>Anchor</th><th>Score</th></tr>")
    for i, p in enumerate(todos_top, 1):
        st = p["audit_status"]
        atlas_info = p.get("atlas_match_type", "NONE")
        if atlas_info == "EXACT" and p.get("atlas_tissues"):
            atlas_info = f"EXACT: {p['atlas_tissues'][:40]}..."
        html.append(
            f"<tr><td>{i}</td>"
            f"<td><code>{p['secuencia']}</code></td>"
            f"<td>{p.get('gen','?')} {p.get('mutacion','')}</td>"
            f"<td class='{st}'>{st}</td>"
            f"<td class='muted'>{atlas_info[:50]}</td>"
            f"<td>{p.get('anchor_score_ponderado','?')}</td>"
            f"<td><b>{p.get('score_final','?')}</b></td></tr>"
        )
    html.append("</table>")

    html.append("<h2>ℹ️ Notas honestas</h2><div class='box'>")
    html.append("<p>Este expander usa <b>heuristica de anchor residues</b> (Falk 1991, Trolle 2016) — no reemplaza MHCflurry/NetMHCpan, pero permite filtrar el espacio de busqueda antes de gastar tiempo en evaluacion estricta.</p>")
    html.append("<p>Los candidatos top NOVEDOSOS deben pasar por <b>Agente 4/5 con MHC predictor real</b> en el siguiente ciclo para confirmar binding.</p>")
    html.append("<p>El HLA Ligand Atlas (Marcu et al. 2021) contiene peptidos detectados experimentalmente en tejidos sanos — peptidos presentes ahi NO son tumor-especificos.</p>")
    html.append("</div>")

    html.append("</body></html>")
    return "\n".join(html)


# ── Main standalone ──────────────────────────────────────────────────

def main():
    import webbrowser
    print("=" * 60)
    print("CONN-CURE — Epitope Expander v1")
    print("=" * 60)
    print()

    data = expandir_candidatos()
    print()
    print("[EXPANDER] Guardando resultados...")
    json_path, html_path = guardar_resultados(data)
    print(f"[EXPANDER] JSON: {json_path}")
    print(f"[EXPANDER] HTML: {html_path}")

    # Top 5 quick preview
    print()
    print("TOP 5 candidatos NOVEDOSOS (no en atlas sanos + anchor OK):")
    novedosos = [p for p in data["candidatos_rankeados"] if p["audit_status"] == "NOVEDOSO"]
    for i, p in enumerate(novedosos[:5], 1):
        print(f"  {i}. {p['secuencia']:<12} [{p['gen']} {p['mutacion']:<8}] "
              f"score={p['score_final']:.2f}  alelos={p['n_alelos_compatibles']}/{len(HLA_PANEL)}")

    try:
        webbrowser.open(str(html_path))
        print()
        print("[EXPANDER] Abriendo HTML en navegador...")
    except Exception as e:
        print(f"[EXPANDER] No se pudo abrir navegador: {e}")
    print("[EXPANDER] Fin.")


if __name__ == "__main__":
    main()
