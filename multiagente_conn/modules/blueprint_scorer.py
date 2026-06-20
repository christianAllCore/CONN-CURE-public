"""
blueprint_scorer.py — Score global de progreso del pipeline in silico del Síndrome de Conn.

Lee todos los outputs de los agentes y produce:
  • Un score 0-100 que evoluciona con cada ciclo (Cure Confidence Score)
  • Un desglose por dimensión para saber qué falta
  • Una lista de los 3 próximos pasos más impactantes

Dimensiones del score (100 pts total):
  Literatura     (10): cobertura de mecanismos moleculares conocidos
  Genómica       (15): mutaciones driver identificadas + variantes raras
  Vacuna ARNm    (20): cassette mRNA diseñado + secuencias optimizadas
  Inmunología    (25): epítopos validados + cobertura HLA + MHC-II + B-cell
  Bioinformática (15): estructuras 3D + docking + expresión diferencial
  Farmacología   (10): candidatos ADMET + drug repurposing
  Clínica        (5):  protocolo de ensayo + ruta regulatoria

La puntuación máxima IN SILICO es ~90/100.
Los últimos 10 puntos solo se ganan con validación experimental húmeda (wet-lab).
"""
import json
import datetime
from pathlib import Path
from typing import Optional

ROOT        = Path(__file__).parent.parent
RESULTS_DIR = ROOT / "results"
SCORE_FILE  = RESULTS_DIR / "blueprint_score_history.json"

# Los agentes guardan con TIMESTAMP_nombre.json en sesiones/.
# Este mapa permite buscar por nombre alternativo cuando no existe el archivo directo.
_NAME_MAP = {
    "literatura_analisis":           "literatura_articulos",
    "genomica_analisis":             "genomica_datos_genes",
    "arnm_analisis":                 "arnm_diseno_completo",   # Agent 3 guarda como arnm_diseno_completo
    "bioinformatica_analisis":       "bioinformatica_estructuras",
    "inmunologia_netmhc_completo":   "bioinformatica_iedb_batch",
    "bioinformatica_netmhc_completo":"bioinformatica_iedb_batch",
    "farmacologia_analisis":         "farmacologia_chembl_datos",
    "farmacologia_admet":            "farmacologia_chembl_ext",
    "clinico_analisis":              "clinico_ensayos_encontrados",
}


# ─────────────────────────────────────────────────────────────
#  LECTORES DE RESULTADOS
# ─────────────────────────────────────────────────────────────

def _buscar_en_sesiones(sufijo: str) -> Optional[dict]:
    """Busca en results/sesiones/ el archivo más reciente que termine en _{sufijo}.json o .md."""
    sesiones = RESULTS_DIR / "sesiones"
    if not sesiones.exists():
        return None
    # Buscar JSON primero, luego MD (Agent 3 guarda análisis como .md)
    for ext in (".json", ".md"):
        candidatos = sorted(
            sesiones.glob(f"*_{sufijo}{ext}"),
            key=lambda p: p.name,
            reverse=True
        )
        for p in candidatos:
            try:
                if ext == ".json":
                    return json.loads(p.read_text(encoding="utf-8"))
                else:
                    return {"texto": p.read_text(encoding="utf-8")}
            except Exception:
                continue
    return None


def _leer_json(nombre: str) -> Optional[dict]:
    """Lee el archivo JSON más reciente para el nombre dado.

    Orden de búsqueda:
      1. results/{nombre}.json  (ruta directa)
      2. results/sesiones/*_{nombre}.json  (archivos con timestamp)
      3. results/sesiones/*_{alias}.json   (nombre alternativo vía _NAME_MAP)
    """
    # 1. Ruta directa
    for ext in (".json", ".md", ".txt"):
        p = RESULTS_DIR / f"{nombre}{ext}"
        if p.exists():
            try:
                if ext == ".json":
                    return json.loads(p.read_text(encoding="utf-8"))
                else:
                    return {"texto": p.read_text(encoding="utf-8")}
            except Exception:
                pass

    # 2. Sesiones con el mismo nombre
    d = _buscar_en_sesiones(nombre)
    if d is not None:
        return d

    # 3. Sesiones con nombre alternativo
    alias = _NAME_MAP.get(nombre)
    if alias:
        d = _buscar_en_sesiones(alias)
        if d is not None:
            return d

    return None


def _leer_ultimo_json_glob(pattern: str, base_dir: Path = RESULTS_DIR):
    """Lee el JSON mas reciente que coincida con un patron dentro de results/."""
    try:
        candidatos = sorted(
            base_dir.glob(pattern),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    except Exception:
        return None

    for p in candidatos:
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
    return None


def _longitud_texto(d: Optional[dict]) -> int:
    """Cuántos caracteres de análisis hay en el dict (proxy de profundidad)."""
    if not d:
        return 0
    if isinstance(d, dict):
        return sum(len(str(v)) for v in d.values())
    return len(str(d))


# ─────────────────────────────────────────────────────────────
#  SCORING POR DIMENSIÓN
# ─────────────────────────────────────────────────────────────

def _score_literatura() -> tuple[float, str]:
    """Máx 10 pts."""
    # Intenta leer análisis IA y lista de artículos (pueden ser el mismo archivo)
    analisis  = _leer_json("literatura_analisis")
    articulos = _leer_json("literatura_articulos")
    # El archivo literatura_articulos.json también actúa como fuente principal
    if articulos is None:
        articulos = analisis
    score = 0.0
    notas = []

    n_articulos = 0
    if articulos and isinstance(articulos, dict):
        n_articulos = articulos.get("total_unicos", articulos.get("total_encontrados", 0))
        # Si no hay campo de total, contar lista de artículos directamente
        if n_articulos == 0 and "articulos" in articulos:
            n_articulos = len(articulos["articulos"])

    if n_articulos > 0:
        score += min(5, n_articulos / 40)   # hasta 5 pts por volumen
        notas.append(f"{n_articulos} artículos únicos analizados")

    if analisis and _longitud_texto(analisis) > 2000:
        score += 3.0
        notas.append("Análisis profundo completado")
    elif analisis:
        score += 1.5

    # Buscar palabras clave en el texto combinado de artículos
    texto_busqueda = str(articulos).lower() if articulos else ""
    if analisis:
        texto_busqueda += " " + str(analisis).lower()

    if "vacuna" in texto_busqueda and ("arnm" in texto_busqueda or "mrna" in texto_busqueda):
        score += 1.0
        notas.append("Literatura de vacuna ARNm cubierta")
    if "neoantígeno" in texto_busqueda or "neoantigen" in texto_busqueda:
        score += 1.0
        notas.append("Neoantigenos identificados en literatura")

    return min(10.0, score), " | ".join(notas) if notas else "Sin datos"


def _score_genomica() -> tuple[float, str]:
    """Máx 15 pts."""
    analisis = _leer_json("genomica_analisis")
    # Intentar también con interacciones para más contexto
    interacciones = _leer_json("genomica_interacciones")
    score = 0.0
    notas = []

    if not analisis and not interacciones:
        return 0.0, "Sin datos de genómica"

    texto = (str(analisis) + " " + str(interacciones or "")).lower()
    mutaciones = ["kcnj5", "cacna1d", "atp1a1", "ctnnb1", "clcn2", "atp2b3"]
    encontradas = [m for m in mutaciones if m in texto]
    score += min(6, len(encontradas) * 1.5)
    if encontradas:
        notas.append(f"Mutaciones: {', '.join(encontradas[:4]).upper()}")

    if "g151r" in texto or "l168r" in texto:
        score += 2.0
        notas.append("Variantes KCNJ5 específicas identificadas")
    if "expresión diferencial" in texto or "differential expression" in texto:
        score += 2.0
        notas.append("Expresión diferencial analizada")
    if "secuencia" in texto and ("mutante" in texto or "neoantigen" in texto):
        score += 2.0
        notas.append("Secuencias mutantes extraídas")
    if "ángulo" in texto or "angulo" in texto:
        score += 1.0
        notas.append("Análisis multi-ángulo activo")
    if "genotipo" in texto and "fenotipo" in texto:
        score += 2.0
        notas.append("Relación genotipo-fenotipo establecida")

    return min(15.0, score), " | ".join(notas)


def _score_vacuna() -> tuple[float, str]:
    """Máx 20 pts."""
    score = 0.0
    notas = []

    # Análisis ARNm del Agente 3
    analisis_arnm = _leer_json("arnm_analisis")
    if analisis_arnm:
        texto = str(analisis_arnm).lower()
        if "utr" in texto or "5'utr" in texto:
            score += 2.0; notas.append("UTRs diseñados")
        if "pseudouridina" in texto or "m1ψ" in texto or "n1-methyl" in texto:
            score += 2.0; notas.append("Modificación m1Ψ incluida")
        if "lnp" in texto or "nanopartícula" in texto or "lipid nanoparticle" in texto:
            score += 2.0; notas.append("Formulación LNP definida")
        if "linker" in texto or "cassette" in texto:
            score += 1.0; notas.append("Cassette multi-epítopo")
        if _longitud_texto(analisis_arnm) > 3000:
            score += 2.0; notas.append("Diseño ARNm detallado")

    # Vaccine designer output
    vaccine_dir = ROOT / "results" / "vaccine_candidates"
    if vaccine_dir.exists():
        candidates = list(vaccine_dir.glob("*.json"))
        if candidates:
            score += 3.0
            try:
                last = json.loads(candidates[-1].read_text(encoding="utf-8"))
                final_score = last.get("scoring", {}).get("score_final", 0)
                # score_final se guarda en escala 0-1 (ej: 0.54 = 54%)
                final_pct = final_score * 100 if final_score <= 1.0 else final_score
                score += min(6, final_pct / 15)
                notas.append(f"Candidato diseñado (score={final_pct:.0f}%)")
            except Exception:
                notas.append(f"{len(candidates)} candidatos generados")
        else:
            notas.append("Sin candidatos aún")
    else:
        notas.append("Vaccine designer sin resultados")

    return min(20.0, score), " | ".join(notas) if notas else "Sin datos de vacuna"


def _score_inmunologia() -> tuple[float, str]:
    """Máx 25 pts — la dimensión más importante."""
    score = 0.0
    notas = []

    # Análisis inmunológico base (Agente 4)
    analisis_inm = _leer_json("inmunologia_analisis")
    if analisis_inm and _longitud_texto(analisis_inm) > 2000:
        score += 3.0
        notas.append("Estrategia inmune diseñada")

    # Crédito por péptidos identificados aunque la API de predicción falle
    epitopos_raw = _leer_json("bioinformatica_iedb_epitopos")
    if epitopos_raw and isinstance(epitopos_raw, dict):
        n_peptidos = sum(1 for v in epitopos_raw.values()
                         if isinstance(v, dict) and v.get("secuencia"))
        if n_peptidos > 0:
            score += min(4.0, n_peptidos * 0.7)
            notas.append(f"{n_peptidos} péptidos diseñados (predicción IEDB pendiente)")

    # Pipeline NetMHCpan completo (Agente 4 o 5)
    netmhc = _leer_json("inmunologia_netmhc_completo")
    if not netmhc:
        netmhc = _leer_json("bioinformatica_netmhc_completo")

    if netmhc and isinstance(netmhc, list) and len(netmhc) > 0:
        scores_vacuna = [r.get("score_vacuna", 0) for r in netmhc if isinstance(r, dict)]
        mejor_score = max(scores_vacuna) if scores_vacuna else 0

        # Epítopos MHC-I fuertes
        total_fuertes = sum(r.get("mhci", {}).get("n_epítopos_fuertes", 0)
                            for r in netmhc if isinstance(r, dict))
        score += min(5, total_fuertes * 0.5)
        if total_fuertes > 0:
            notas.append(f"{total_fuertes} epítopos MHC-I fuertes (<50nM)")

        # Epítopos MHC-II (CD4+)
        total_helpers = sum(r.get("mhcii", {}).get("n_helper_binders", 0)
                            for r in netmhc if isinstance(r, dict))
        score += min(4, total_helpers * 0.5)
        if total_helpers > 0:
            notas.append(f"{total_helpers} helpers MHC-II para memoria")

        # B-cell
        total_bcell = sum(r.get("bcell", {}).get("n_epítopos", 0)
                          for r in netmhc if isinstance(r, dict))
        score += min(2, total_bcell * 0.2)

        # Immunogenicidad real
        total_immuno = sum(r.get("immunogenicidad", {}).get("n_immunogenicos", 0)
                           for r in netmhc if isinstance(r, dict))
        score += min(4, total_immuno * 1.0)
        if total_immuno > 0:
            notas.append(f"{total_immuno} epítopos immunogénicos confirmados")

        # Cobertura poblacional
        coberturas = [r.get("cobertura_poblacional", {}).get("coverage_pct", 0)
                      for r in netmhc if isinstance(r, dict)]
        max_cov = max(coberturas) if coberturas else 0
        score += min(4, max_cov / 25)
        if max_cov > 0:
            notas.append(f"Cobertura HLA: {max_cov:.1f}%")

        if mejor_score > 0:
            score += min(3, mejor_score / 30)
    else:
        notas.append("NetMHCpan extendido no ejecutado aún")

    # Validación BLAST
    blast = _leer_json("bioinformatica_blast_especificidad")
    if not blast:
        blast = _leer_ultimo_json_glob("agent11_blast*.json")
    if blast and isinstance(blast, list):
        seguros  = sum(1 for r in blast if r.get("clasificacion") == "SEGURO")
        riesgos  = sum(1 for r in blast if r.get("clasificacion") == "RIESGO_AUTOINMUNIDAD")
        total    = len(blast)
        if total > 0:
            pct_seguro = seguros / total
            score += min(4, pct_seguro * 4)
            notas.append(f"BLAST: {seguros}/{total} epítopos seguros")
            if riesgos > 0:
                notas.append(f"⚠️ {riesgos} con riesgo autoinmunidad")

    return min(25.0, score), " | ".join(notas) if notas else "Sin datos inmunológicos"


def _score_bioinformatica() -> tuple[float, str]:
    """Máx 15 pts."""
    score = 0.0
    notas = []

    # AlphaFold
    af = _leer_json("bioinformatica_alphafold_ext")
    if af and isinstance(af, dict):
        n_ok = sum(1 for v in af.values() if isinstance(v, dict) and v.get("success"))
        score += min(4, n_ok * 0.7)
        if n_ok > 0:
            notas.append(f"AlphaFold: {n_ok} estructuras")

    # GEO datasets
    geo = _leer_json("bioinformatica_geo")
    if geo and isinstance(geo, dict) and any(v.get("titulo") for v in geo.values() if isinstance(v, dict)):
        score += 2.0
        notas.append("GEO datasets APA descargados")

    # Análisis bioinformático IA
    analisis_bio = _leer_json("bioinformatica_analisis")
    if analisis_bio and _longitud_texto(analisis_bio) > 3000:
        score += 3.0
        texto = str(analisis_bio).lower()
        if "docking" in texto or "autodock" in texto or "diffdock" in texto:
            score += 2.0; notas.append("Protocolo docking definido")
        if "smiles" in texto:
            score += 1.0; notas.append("Moléculas SMILES propuestas")
        if "rnafold" in texto or "nupack" in texto or "estructura secundaria" in texto:
            score += 1.0; notas.append("Estructura ARNm calculada")
        notas.append("Análisis bioinformático completo")

    # GEO expresión diferencial
    geo_de = _leer_json("bioinformatica_geo_de_meta")
    if geo_de and isinstance(geo_de, dict) and len(geo_de) > 0:
        score += 2.0
        notas.append(f"Expresión diferencial: {len(geo_de)} datasets")

    return min(15.0, score), " | ".join(notas) if notas else "Sin datos bioinformáticos"


def _score_farmacologia() -> tuple[float, str]:
    """Máx 10 pts."""
    score = 0.0
    notas = []

    analisis_farm = _leer_json("farmacologia_analisis")
    admet = _leer_json("farmacologia_admet")
    admet_peptidos = _leer_ultimo_json_glob("admet/admet_peptidos_reales_*.json")

    if analisis_farm and _longitud_texto(analisis_farm) > 500:
        score += 3.0
        texto = str(analisis_farm).lower()
        if "baxdrostat" in texto or "osilodrostat" in texto:
            score += 1.0; notas.append("Inhibidores CYP11B2 analizados")
        if "repurposing" in texto or "reposicionamiento" in texto:
            score += 1.0; notas.append("Drug repurposing evaluado")
        if "ic50" in texto or "ki" in texto:
            score += 1.0; notas.append("Afinidad farmacológica calculada")
        # Crédito por datos de fase clínica en ChEMBL
        if isinstance(analisis_farm, dict):
            n_clinicos = sum(1 for v in analisis_farm.values()
                             if isinstance(v, dict) and v.get("fase_clinica"))
            if n_clinicos > 0:
                score += min(1.0, n_clinicos * 0.2)
                notas.append(f"ChEMBL: {n_clinicos} compuestos con datos clínicos")
        notas.append("Análisis farmacológico completado")

    if admet and isinstance(admet, dict):
        n_candidatos = len([k for k, v in admet.items()
                            if isinstance(v, dict) and (v.get("classification") or v.get("smiles"))])
        score += min(3, n_candidatos * 0.3)
        if n_candidatos > 0:
            notas.append(f"ADMET: {n_candidatos} candidatos evaluados")

    if admet_peptidos and isinstance(admet_peptidos, dict):
        resumen = admet_peptidos.get("resumen", {})
        resultados = admet_peptidos.get("resultados", [])
        total = int(resumen.get("total") or len(resultados) or 0)
        validos = int(resumen.get("validos") or sum(1 for r in resultados if r.get("valido")))

        if total > 0:
            score += min(1.0, validos / total)
            notas.append(f"ADMET peptidos reales: {validos}/{total} estructuras RDKit validas")

        if validos > 0:
            validos_rs = [r for r in resultados if r.get("valido")]
            herg_bajo = sum(1 for r in validos_rs if str(r.get("herg_risk", "")).lower() == "bajo")
            pains_limpio = sum(1 for r in validos_rs if int(r.get("pains_alerts", 0) or 0) == 0)
            bbb_baja = sum(1 for r in validos_rs
                           if str(r.get("bbb_penetration", "")).lower() == "improbable")

            score += 0.7 * (herg_bajo / validos)
            score += 0.7 * (pains_limpio / validos)
            score += 0.4 * (bbb_baja / validos)
            notas.append(f"hERG bajo {herg_bajo}/{validos}, PAINS limpio {pains_limpio}/{validos}")

            if bbb_baja == validos:
                notas.append("BBB baja deseable para diana periferica/adrenal")

            lipinski_ok = int(resumen.get("pasan_lipinski") or sum(
                1 for r in validos_rs if r.get("lipinski_pass") or r.get("lipinski_ok")
            ))
            if lipinski_ok == 0:
                notas.append("Lipinski oral falla como esperado en 9-mers; requiere delivery LNP/no oral")
            else:
                score += min(0.5, lipinski_ok / validos)
                notas.append(f"Lipinski oral: {lipinski_ok}/{validos}")

    return min(10.0, score), " | ".join(notas) if notas else "Sin datos farmacológicos"

def _score_clinica() -> tuple[float, str]:
    """Máx 5 pts."""
    score = 0.0
    notas = []

    analisis_clin = _leer_json("clinico_analisis")
    if analisis_clin and _longitud_texto(analisis_clin) > 2000:
        texto = str(analisis_clin).lower()
        score += 1.5
        if "fase i" in texto or "phase i" in texto or "ensayo clínico" in texto:
            score += 1.0; notas.append("Protocolo Fase I definido")
        if "orphan drug" in texto or "medicamento huérfano" in texto:
            score += 1.0; notas.append("Ruta Orphan Drug identificada")
        if "fda" in texto or "ema" in texto:
            score += 0.5; notas.append("Estrategia regulatoria")
        if "biomarcador" in texto or "biomarker" in texto:
            score += 1.0; notas.append("Biomarcadores de respuesta definidos")
        notas.append("Estrategia clínica diseñada")

    return min(5.0, score), " | ".join(notas) if notas else "Sin datos clínicos"


# ─────────────────────────────────────────────────────────────
#  SCORE GLOBAL
# ─────────────────────────────────────────────────────────────

def _score_seguridad() -> tuple[float, str]:
    """
    Máx 10 pts (bono sobre 100) — dimensión de validación mecánica.
    Este score NO reemplaza ninguna dimensión; es un bono que sube cuando
    el Red Teamer ha validado candidatos con datos reales.
    """
    score = 0.0
    notas = []

    certificado = _leer_json("seguridad_certificado")
    auditoria   = _leer_json("seguridad_auditoria")
    aprobados_auditados = _leer_json("seguridad_candidatos_aprobados_auditados")
    aprobados   = aprobados_auditados or _leer_json("seguridad_candidatos_aprobados")
    condicionados = (_leer_json("seguridad_candidatos_condicionados_auditados")
                     or _leer_json("seguridad_candidatos_condicionados"))
    vetados     = _leer_json("seguridad_candidatos_vetados")
    lnp_analisis= _leer_json("seguridad_lnp_analisis")
    blast_agent11 = _leer_json("seguridad_blast_raw")

    # El Agente 11 guarda el certificado como .md — detectarlo también
    if not certificado:
        sesiones = RESULTS_DIR / "sesiones"
        if sesiones.exists():
            md_files = sorted(sesiones.glob("*_seguridad_certificado.md"),
                              key=lambda p: p.name, reverse=True)
            if md_files:
                try:
                    contenido = md_files[0].read_text(encoding="utf-8")
                    certificado = {"ejecutado": True, "contenido": contenido}
                except Exception:
                    pass

    if certificado:
        texto = str(certificado).lower()
        score += 2.0
        notas.append("Red Teamer ejecutado")
        if "blast" in texto and ("aprobado" in texto or "seguro" in texto):
            score += 2.0; notas.append("BLAST-P completado")
        if "veto_cortisol" in texto or "veto cortisol" in texto:
            score += 1.0; notas.append("Check CYP11B1 ejecutado")

    aprobados_lista = aprobados if isinstance(aprobados, list) else []
    condicionados_lista = condicionados if isinstance(condicionados, list) else []
    n_aprobados = sum(1 for c in aprobados_lista
                      if c.get("estado_auditado", "APROBADO") == "APROBADO"
                      and c.get("blast_clasificacion", "SEGURO") == "SEGURO")
    n_condicionados = len(condicionados_lista)
    n_sin_datos_legacy = sum(1 for c in aprobados_lista
                             if c.get("blast_clasificacion") == "SIN_DATOS"
                             or c.get("estado_auditado") == "CONDICIONADO")
    n_vetados   = len(vetados)   if isinstance(vetados, list)   else 0

    if n_aprobados > 0:
        score += min(3, n_aprobados * 0.5)
        notas.append(f"{n_aprobados} candidatos con certificado SEGURO estricto")
    if n_condicionados > 0:
        notas.append(f"{n_condicionados} candidatos condicionados")
    if n_sin_datos_legacy > 0:
        notas.append(f"{n_sin_datos_legacy} candidato(s) SIN_DATOS bloqueados por auditoria")
    if n_vetados > 0:
        score += 1.0
        notas.append(f"{n_vetados} rechazados correctamente (filtro activo)")
    if lnp_analisis and isinstance(lnp_analisis, dict):
        score += 1.0; notas.append("Modelo SR-B1 / LNP calculado")

    if blast_agent11 and isinstance(blast_agent11, list):
        total = len(blast_agent11)
        seguros = sum(1 for r in blast_agent11 if r.get("clasificacion") == "SEGURO")
        vetos_cortisol = sum(1 for r in blast_agent11 if r.get("clasificacion") == "VETO_CORTISOL")
        errores = sum(1 for r in blast_agent11
                      if r.get("error") or r.get("clasificacion") == "SIN_DATOS")

        if total > 0:
            score += 2.0
            score += min(2.0, 2.0 * seguros / total)
            notas.append(f"BLAST Agent 11: {seguros}/{total} SEGURO")
            if vetos_cortisol == 0 and errores == 0:
                score += 1.0
                notas.append("Sin VETO_CORTISOL en BLAST")
            elif vetos_cortisol > 0:
                notas.append(f"{vetos_cortisol} VETO_CORTISOL")
            if errores > 0:
                notas.append(f"{errores} BLAST con error/pendiente")

    if auditoria and isinstance(auditoria, dict):
        resumen = auditoria.get("resumen", {})
        inc = int(resumen.get("inconsistencias", 0) or 0)
        if inc:
            notas.append(f"Auditoria seguridad: {inc} inconsistencia(s) detectadas")
        else:
            score += 0.5
            notas.append("Auditoria seguridad sin inconsistencias")

    return min(10.0, score), " | ".join(notas) if notas else "Sin validación mecánica aún"


def _penalizacion_gate_cientifico() -> tuple[float, dict]:
    """
    Penaliza el score final cuando hay gates que impiden tratar el paquete como
    listo para paper/sintesis. No borra la evidencia acumulada; separa progreso
    in silico de readiness cientifica.
    """
    auditoria = _leer_json("seguridad_auditoria")
    penalty = 0.0
    notes = []
    status = "GREEN"

    if not isinstance(auditoria, dict):
        return 8.0, {
            "status": "AMBER",
            "penalty": 8.0,
            "notes": ["Sin auditoria de seguridad consolidada"],
        }

    resumen = auditoria.get("resumen", {}) if isinstance(auditoria.get("resumen"), dict) else {}
    inconsistencias = int(resumen.get("inconsistencias", 0) or 0)
    condicionados = int(resumen.get("condicionados", 0) or 0)
    vetados = int(resumen.get("vetados", 0) or 0)

    lista_cond = auditoria.get("condicionados", [])
    if not isinstance(lista_cond, list):
        lista_cond = []
    sin_datos = sum(
        1 for c in lista_cond
        if c.get("blast_clasificacion") == "SIN_DATOS"
        or c.get("clasificacion") == "SIN_DATOS"
    )

    if inconsistencias:
        penalty += min(10.0, inconsistencias * 4.0)
        notes.append(f"{inconsistencias} inconsistencia(s) en auditoria de seguridad")
    if condicionados:
        penalty += min(8.0, condicionados * 3.0)
        notes.append(f"{condicionados} candidato(s) condicionados")
    if sin_datos:
        penalty += min(5.0, sin_datos * 3.0)
        notes.append(f"{sin_datos} candidato(s) SIN_DATOS")
    if vetados:
        penalty += min(25.0, vetados * 12.0)
        notes.append(f"{vetados} candidato(s) vetados")

    if vetados:
        status = "RED"
    elif penalty:
        status = "AMBER"

    return penalty, {
        "status": status,
        "penalty": round(penalty, 1),
        "notes": notes or ["Sin gates criticos detectados"],
    }


def calcular_score_global(ciclo: int = 1) -> dict:
    """
    Calcula el Cure Confidence Score actual y lo guarda en historial.
    Retorna dict completo con score por dimensión y score total.
    """
    lit_s,  lit_n  = _score_literatura()
    gen_s,  gen_n  = _score_genomica()
    vac_s,  vac_n  = _score_vacuna()
    inm_s,  inm_n  = _score_inmunologia()
    bio_s,  bio_n  = _score_bioinformatica()
    far_s,  far_n  = _score_farmacologia()
    cli_s,  cli_n  = _score_clinica()
    seg_s,  seg_n  = _score_seguridad()

    total_raw = lit_s + gen_s + vac_s + inm_s + bio_s + far_s + cli_s + seg_s
    gate_penalty, gate = _penalizacion_gate_cientifico()
    total = max(0.0, total_raw - gate_penalty)
    
    # WET-LAB SUCCESS PROBABILITY (Fidelidad pre-experimental estimada en Lab Físico H295R)
    # Calculada por la convergencia de Inmuno, Bioinfo y Seguridad Mecánica. 
    # El máximo teórico in silico es 85% (el 15% restante es biología emergente).
    score_convergencia = (inm_s/25 + bio_s/15 + vac_s/20 + seg_s/10) / 4
    prob_lab = round(score_convergencia * 85, 1)
    
    # Penalización severa por falta de validación mecánica real
    if seg_s < 5:
        prob_lab *= 0.4  # Si el Red Teamer no ha destrozado los candidatos, no hay confianza real.
    if gate_penalty:
        prob_lab = round(max(5.0, prob_lab - gate_penalty * 1.5), 1)

    gaps = _identificar_gaps(
        lit_s, gen_s, vac_s, inm_s, bio_s, far_s, cli_s, seg_s
    )
    if gate_penalty:
        gaps.insert(0, {
            "dimension": "Gate seguridad/IEDB",
            "puntos_faltantes": round(gate_penalty, 1),
            "accion": "Resolver condicionados/SIN_DATOS antes de otro ciclo general o outreach",
        })
        gaps = gaps[:3]

    resultado = {
        "ciclo":     ciclo,
        "timestamp": datetime.datetime.now().isoformat(),
        "score_total": round(total, 1),
        "score_total_raw": round(total_raw, 1),
        "gate_penalty": round(gate_penalty, 1),
        "readiness_gate": gate,
        "score_maximo_insilico": 100,  # ahora incluye bono de seguridad (10 pts extra)
        "prob_exito_wet_lab": prob_lab,
        "dimensiones": {
            "literatura":        {"score": round(lit_s, 1), "max": 10, "notas": lit_n},
            "genomica":          {"score": round(gen_s, 1), "max": 15, "notas": gen_n},
            "vacuna_arnm":       {"score": round(vac_s, 1), "max": 20, "notas": vac_n},
            "inmunologia":       {"score": round(inm_s, 1), "max": 25, "notas": inm_n},
            "bioinformatica":    {"score": round(bio_s, 1), "max": 15, "notas": bio_n},
            "farmacologia":      {"score": round(far_s, 1), "max": 10, "notas": far_n},
            "clinica":           {"score": round(cli_s, 1), "max":  5, "notas": cli_n},
            "seguridad_mecanica":{"score": round(seg_s, 1), "max": 10, "notas": seg_n},
        },
        "gaps_principales": gaps,
    }

    # Guardar en historial
    _guardar_historial(resultado)

    return resultado


def _identificar_gaps(lit, gen, vac, inm, bio, far, cli, seg=0) -> list:
    """Identifica los 3 gaps más grandes (mayor diferencia score/max)."""
    dims = [
        ("Inmunología", inm, 25, "Ejecutar NetMHCpan pipeline + validar BLAST + ampliar panel HLA-II"),
        ("Vacuna ARNm", vac, 20, "Completar cassette mRNA con modificaciones m1Ψ + LNP adrenal-tropic"),
        ("Genómica",    gen, 15, "Secuenciar WES de adenoma + variantes raras por scRNA-seq"),
        ("Bioinformática", bio, 15, "Docking AutoDock Vina + scRNA-seq virtual + LinearDesign ARNm"),
        ("Seguridad Mec.", seg, 10, "Ejecutar Agent 11 Red Teamer: BLAST-P completo + SR-B1 model"),
        ("Literatura",  lit, 10, "Ampliar búsqueda a preprints + estudios fase II immunoterapia adrenal"),
        ("Farmacología",far, 10, "ADMET extendido + síntesis análogos baxdrostat"),
        ("Clínica",     cli,  5, "Protocolo Fase I + IND application + Orphan Drug designation FDA"),
    ]
    gaps = [(name, max_v - actual, accion) for name, actual, max_v, accion in dims]
    gaps.sort(key=lambda x: x[1], reverse=True)
    return [{"dimension": g[0], "puntos_faltantes": round(g[1], 1), "accion": g[2]}
            for g in gaps[:3]]


def _guardar_historial(resultado: dict):
    """Añade el resultado al historial de scores por ciclo.

    IMPORTANTE: preserva entradas con source == "manual_integration_concordance"
    (creadas por tools/score_integrator.py). El Director (esta funcion) solo
    reemplaza entradas SUYAS del mismo ciclo, NO toca integraciones manuales.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    historial = []
    if SCORE_FILE.exists():
        try:
            historial = json.loads(SCORE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    # Reemplazar entradas DEL DIRECTOR del mismo ciclo, pero PRESERVAR
    # entradas manual_integration_concordance (vienen del Score Integrator).
    historial = [
        h for h in historial
        if not (
            h.get("ciclo") == resultado["ciclo"]
            and h.get("source", "(director)") != "manual_integration_concordance"
        )
    ]
    historial.append(resultado)
    # Orden estable: primero por ciclo, luego director antes que integraciones
    historial.sort(key=lambda h: (
        h.get("ciclo", 0),
        1 if h.get("source") == "manual_integration_concordance" else 0,
    ))
    SCORE_FILE.write_text(json.dumps(historial, ensure_ascii=False, indent=2), encoding="utf-8")


# ─────────────────────────────────────────────────────────────
#  REPORTE PARA IA
# ─────────────────────────────────────────────────────────────

def reporte_para_ia(ciclo: int = 1) -> str:
    """Genera texto legible del score para incluir en el prompt del Agent 8."""
    r = calcular_score_global(ciclo)
    total = r["score_total"]
    max_is = r["score_maximo_insilico"]

    barra = "█" * int(total / 5) + "░" * (20 - int(total / 5))
    pct_vs_max = total / max_is * 100

    lineas = [
        "╔══════════════════════════════════════════════════════════════╗",
        f"║  CURE CONFIDENCE SCORE — Ciclo {ciclo:<4}                         ║",
        f"║  [{barra}] {total:.1f}/100 ({pct_vs_max:.0f}% del máximo in silico)  ║",
        "╚══════════════════════════════════════════════════════════════╝",
        "",
        "DESGLOSE POR DIMENSIÓN:",
    ]

    for nombre, datos in r["dimensiones"].items():
        s    = datos["score"]
        m    = datos["max"]
        barra_d = "█" * int(s / m * 10) + "░" * (10 - int(s / m * 10))
        lineas.append(f"  {nombre:<15} [{barra_d}] {s:.1f}/{m}  — {datos['notas'][:60]}")

    lineas += [
        "",
        "GAPS PRIORITARIOS (próximos ciclos):",
    ]
    for gap in r["gaps_principales"]:
        lineas.append(f"  ⚡ {gap['dimension']} ({gap['puntos_faltantes']:.1f} pts): {gap['accion']}")

    lineas += [
        "",
        "NOTA: Score máximo in silico = 100/100 (incluye bono de seguridad mecánica).",
        "Llegar al 100% in silico requiere validación Red Teamer completa.",
        "La validacion REAL en paciente requiere además (fuera del software):",
        "  • Síntesis + transfección en células NCI-H295R: validación wet-lab",
        "  • Modelo xenoinjerto en ratón NSG adrenal: validación preclínica",
        "  • Farmacocinética LNP en tejido adrenal: validación PK/PD",
    ]

    return "\n".join(lineas)


if __name__ == "__main__":
    print(reporte_para_ia(ciclo=1))
