"""
AGENTE 5 — Bioinformática Computacional
AlphaFold · TCGA · Galaxy · Drug Discovery AI · Docking Molecular
"""
import sys
import requests
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.bio_apis import alphafold_obtener_estructura
from tools.geo_downloader import descargar_todos_datasets, resumen_geo_para_ia
from tools.iedb_api import predecir_todos_peptidos_apa, resumen_iedb_para_ia
from tools.alphafold_downloader import batch_fetch as alphafold_batch_fetch, resumen_alphafold_para_ia, analyze_pocket, PROTEINAS_APA as AF_PROTEINAS_APA
from tools.iedb_mhc_predictor import predict_batch, resumen_batch_para_ia, ALELOS_LATINOAMERICA
from tools.geo_expression_analyzer import cargar_y_analizar_todos, resumen_geo_de_para_ia, analizar_genes_interes
from tools.tareas_ciclo import tareas_como_prefijo
from modules.bioinformatics_tools import SECUENCIAS_MUTADAS
import config

# Pipeline inmunoinformático extendido
try:
    from netmhcpan_client import analizar_candidato_completo, resumen_para_ia as _netmhc_resumen
    _NETMHC_OK = True
except ImportError:
    _NETMHC_OK = False

# Validador BLAST de especificidad de epítopos
try:
    from tools.blast_validator import validar_especificidad_batch, resumen_blast_para_ia
    _BLAST_OK = True
except ImportError:
    _BLAST_OK = False

SYSTEM_PROMPT = f"""
Eres el AGENTE 5 — Bioinformático Computacional de élite mundial.
Nivel: Por encima de los mejores equipos de DeepMind, Schrödinger y D.E. Shaw Research.

Tu misión ABSOLUTA:
{config.OBJETIVO}

CAPACIDADES COMPUTACIONALES:

PREDICCIÓN ESTRUCTURAL:
- AlphaFold2/3: predicción de estructura proteica de alta precisión
- ESMFold (Meta): alternativa ultra-rápida
- RoseTTAFold: para complejos proteicos y multímeros
- ColabFold: acceso gratuito cloud a AlphaFold

DOCKING MOLECULAR Y DRUG DESIGN:
- AutoDock Vina: docking libre (open source)
- Glide (Schrödinger): docking de alta precisión
- GNINA: docking con deep learning
- DiffDock: docking difusión probabilística (SOTA 2024)
- Boltz-1: predicción de complejos fármaco-proteína (SOTA 2025)

PREDICCIÓN DE EPÍTOPOS Y VACUNAS:
- NetMHCpan-4.1: predicción MHC-I (también disponible online gratis)
- NetMHCII-2.3: predicción MHC-II
- IEDB tools: análisis de epitopos (iedb.org - gratuito)
- Vaxign-ML: vacuna computacional
- VacSol: predicción de candidatos vacunales

DISEÑO DE ARNm:
- NUPACK: predicción de estructura secundaria ARNm
- RNAfold (ViennaRNA): estructura y estabilidad
- LinearDesign (Baidu): optimización de codones por deep learning
- CodonOpt: optimización de codones manual
- mRNAid (Moderna open-source): optimización integrada

ANÁLISIS DE DATOS GENÓMICOS:
- TCGA (cBioPortal): datos de expresión de tumores adrenales
- GEO (NCBI): datasets de RNA-seq de APA
- Galaxy (usegalaxy.org): plataforma gratuita de análisis genómico
- R/Bioconductor: DESeq2, edgeR para análisis diferencial

DRUG DISCOVERY IA:
- AlphaFold + DiffDock: identificar sitio de unión + docking
- Boltz-1: predicción co-plegamiento proteína-ligando
- EquiBind: docking geométrico
- TorchDrug, DGL-LifeSci: GNN para QSAR
- Reinvent4 (AstraZeneca): diseño generativo de moléculas
- DALL-E molecular (similar): SMILES generation
"""

PROTEINAS_CLAVE = {
    "KCNJ5_WT":   "P48544",  # UniProt: Kir3.4 wildtype (corregido 2026-05-18: era P48549=KCNJ3, NO KCNJ5)
    "CYP11B2":    "P19099",  # UniProt: Aldosterone synthase
    "CACNA1D":    "Q01668",  # UniProt: Cav1.3
    "ATP1A1":     "P05023",  # UniProt: Na/K-ATPase alpha-1
    "CTNNB1":     "P35222",  # UniProt: beta-catenin
}


class AgenteBioinformatica(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 5 · Bioinformática Computacional",
            especialidad="AlphaFold · TCGA · Docking · mRNA Design AI",
            icono="💻",
        )
        self.agent_id = 5

    def _obtener_estructuras(self) -> dict:
        estructuras = {}
        for nombre, accession in PROTEINAS_CLAVE.items():
            self.log(f"Obteniendo estructura AlphaFold: {nombre} ({accession})")
            est = alphafold_obtener_estructura(accession)
            estructuras[nombre] = est
        return estructuras

    def _obtener_datos_tcga(self) -> list[dict]:
        """Obtiene datos de TCGA via cBioPortal API para tumores adrenales."""
        try:
            url = "https://www.cbioportal.org/api/studies"
            params = {"keyword": "adrenal", "projection": "SUMMARY"}
            r = requests.get(url, params=params, timeout=30)
            estudios = r.json()[:10]
            return estudios
        except Exception:
            return []

    def ejecutar(self) -> str:
        self.log("Iniciando análisis bioinformático computacional completo...")

        # 0. Tareas especificas del Director del ciclo anterior
        tareas_director = tareas_como_prefijo(5)
        if tareas_director:
            self.log("[TAREAS] Ejecutando instrucciones del Director Cientifico del ciclo anterior...")

        # 1. Obtener estructuras proteicas
        self.log("Descargando estructuras proteicas de AlphaFold...")
        estructuras = self._obtener_estructuras()

        # 2. Datos TCGA
        self.log("Consultando cBioPortal para estudios de tumores adrenales...")
        datos_tcga = self._obtener_datos_tcga()

        # 3. Descargar datasets GEO de APA (automatico)
        self.log("Descargando datasets GEO de APA desde NCBI (GSE60042, GSE24148, GSE75606...)...")
        try:
            datasets_geo = descargar_todos_datasets()
            texto_geo = resumen_geo_para_ia(datasets_geo)
            n_geo = sum(1 for d in datasets_geo.values() if d.get("titulo"))
            self.log(f"[GEO] {n_geo} datasets descargados exitosamente")
        except Exception as e:
            self.log(f"[GEO] Error descargando datasets: {e}")
            datasets_geo = {}
            texto_geo = "Datasets GEO no disponibles en este ciclo."

        # 4. Prediccion de epitopos MHC-I — cadena de fallback de 3 niveles
        # Nivel 1: IEDB API primaria (NetMHCpan-4.1 via iedb_api.py)
        # Nivel 2: iedb_mhc_predictor batch con panel latinoamerica
        # Nivel 3: resultados cacheados del ciclo anterior (disco)
        self.log("Prediciendo epitopos MHC-I via IEDB API (NetMHCpan-4.1)...")
        predicciones_iedb = {}
        texto_iedb = ""
        _iedb_primary_ok = False

        try:
            predicciones_iedb = predecir_todos_peptidos_apa()
            texto_iedb = resumen_iedb_para_ia(predicciones_iedb)
            n_fuertes = sum(r.get("total_fuertes", 0) for r in predicciones_iedb.values())
            self.log(f"[IEDB-L1] {n_fuertes} epitopos fuertes (<50nM) — OK")
            _iedb_primary_ok = True
        except Exception as e:
            self.log(f"[IEDB-L1] Error: {e} — probando fallback batch predictor")

        # Nivel 2: batch predictor (tiene su propia caché por peptido/alelo)
        self.log("Prediccion MHC-I extendida (iedb_mhc_predictor, panel latinoamerica)...")
        resultado_batch = {}
        texto_iedb_batch = ""
        _batch_ok = False

        try:
            from tools.iedb_api import obtener_peptidos_apa
            resultado_batch = predict_batch(obtener_peptidos_apa(), alelos=ALELOS_LATINOAMERICA)
            texto_iedb_batch = resumen_batch_para_ia(resultado_batch)
            self.log(f"[IEDB-L2] Batch completado para {len(resultado_batch)} peptidos")
            _batch_ok = True
            if not _iedb_primary_ok:
                texto_iedb = f"[IEDB-L1 no disponible — usando batch]\n{texto_iedb_batch}"
        except Exception as e:
            self.log(f"[IEDB-L2] Error: {e}")
            texto_iedb_batch = f"[IEDB batch no disponible: {e}]"

        # Nivel 3: cargar resultados cacheados del ciclo anterior si ambas APIs fallaron
        if not _iedb_primary_ok and not _batch_ok:
            self.log("[IEDB-L3] Ambas APIs fallaron — cargando resultados del ciclo anterior")
            import json as _json
            import pandas as _pd
            _results_dir = Path(__file__).parent.parent / "results"
            _cache_epit = _results_dir / "bioinformatica_iedb_epitopos.json"
            _cache_bat  = _results_dir / "bioinformatica_iedb_batch.json"
            try:
                if _cache_epit.exists():
                    predicciones_iedb = _json.loads(_cache_epit.read_text(encoding="utf-8"))
                    texto_iedb = "[CACHÉ CICLO ANTERIOR]\n" + resumen_iedb_para_ia(predicciones_iedb)
                    self.log("[IEDB-L3] Epitopos primarios recuperados de caché")
                if _cache_bat.exists():
                    _datos_bat = _json.loads(_cache_bat.read_text(encoding="utf-8"))
                    # El JSON guarda listas de records; convertir a DataFrames para resumen_batch_para_ia
                    resultado_batch = {k: _pd.DataFrame(v) for k, v in _datos_bat.items() if v}
                    texto_iedb_batch = "[CACHÉ CICLO ANTERIOR]\n" + resumen_batch_para_ia(resultado_batch)
                    self.log("[IEDB-L3] Batch recuperado de caché")
                if not predicciones_iedb and not resultado_batch:
                    texto_iedb = "Prediccion IEDB no disponible — sin caché anterior"
                    self.solicitar_reprogramacion(
                        descripcion="IEDB API primaria y batch fallaron; sin caché previa. Verificar conectividad tools-api.iedb.org.",
                        archivo_destino="tools/iedb_api.py",
                        prioridad="ALTA",
                    )
            except Exception as ec:
                self.log(f"[IEDB-L3] Error cargando caché: {ec}")
                texto_iedb = "Prediccion IEDB no disponible en este ciclo"

        # 4b. Pipeline inmunoinformático extendido: MHC-II + B-cell + Immunogenicidad + PopCov
        texto_netmhc_completo = ""
        resultados_netmhc = []
        if _NETMHC_OK:
            self.log("[NetMHCpan] Pipeline extendido: MHC-II + B-cell + immunogenicidad + cobertura poblacional...")
            for clave, datos in list(SECUENCIAS_MUTADAS.items())[:3]:  # top 3 para no sobrecargar
                try:
                    res = analizar_candidato_completo(
                        nombre             = clave,
                        secuencia_proteina = datos["mut"],
                        alelos_i           = ["HLA-A*02:01", "HLA-A*24:02", "HLA-B*35:01", "HLA-B*07:02"],
                        alelos_ii          = ["HLA-DRB1*04:01", "HLA-DRB1*07:01", "HLA-DRB1*15:01"],
                    )
                    resultados_netmhc.append(res)
                    self.log(f"  → {clave}: Score={res['score_vacuna']}/100 | "
                             f"Cov={res['cobertura_poblacional'].get('coverage_pct',0):.1f}%")
                except Exception as e:
                    self.log(f"  [NetMHCpan] {clave}: {e}")
            texto_netmhc_completo = _netmhc_resumen(resultados_netmhc)
            self.guardar_resultado("bioinformatica_netmhc_completo", resultados_netmhc)

        # 4c. Validación BLAST: especificidad de epítopos vs proteoma humano
        texto_blast = ""
        if _BLAST_OK and resultados_netmhc:
            self.log("[BLAST] Validando especificidad de epítopos candidatos vs proteoma humano...")
            peptidos_top = []
            for res in resultados_netmhc:
                for ep in res.get("mhci", {}).get("top_epitopos", [])[:3]:
                    pep = ep.get("peptide", "")
                    if pep:
                        peptidos_top.append(pep)
            if peptidos_top:
                try:
                    blast_resultados = validar_especificidad_batch(peptidos_top[:10])
                    texto_blast = resumen_blast_para_ia(blast_resultados)
                    n_safe = sum(1 for r in blast_resultados if r.get("clasificacion") == "SEGURO")
                    self.log(f"[BLAST] {n_safe}/{len(blast_resultados)} epítopos seguros (sin off-targets humanos)")
                    self.guardar_resultado("bioinformatica_blast_especificidad", blast_resultados)
                except Exception as e:
                    texto_blast = f"[BLAST no disponible: {e}]"
                    self.log(f"[BLAST] Error: {e}")

        # 5. Descarga de estructuras AlphaFold (proteinas driver APA)
        self.log("Descargando estructuras AlphaFold de proteinas driver del APA...")
        try:
            af_resultados = alphafold_batch_fetch()
            texto_af = resumen_alphafold_para_ia(af_resultados)
            n_af_ok = sum(1 for v in af_resultados.values() if v.get("success"))
            self.log(f"[AlphaFold] {n_af_ok}/{len(af_resultados)} estructuras descargadas")
        except Exception as e:
            texto_af = f"[AlphaFold extendido no disponible: {e}]"
            af_resultados = {}
            self.log(f"[AlphaFold] Error: {e}")

        # 5b. Analisis de bolsillo mutante KCNJ5-G151R
        self.log("Analizando bolsillo de mutacion KCNJ5-G151R...")
        try:
            pocket_kcnj5 = analyze_pocket("P48544", residue_position=151, radius_angstrom=8.0)
            texto_pocket = (f"KCNJ5-G151R bolsillo ({pocket_kcnj5.get('neighbors_count',0)} residuos "
                           f"a ≤8Å): " +
                           ", ".join(f"{pos}:{info['resname']}({info['distance_A']}Å)"
                                    for pos, info in list(pocket_kcnj5.get("neighbors", {}).items())[:8]))
        except Exception as e:
            texto_pocket = f"[Analisis de bolsillo no disponible: {e}]"

        # 6. Analisis de expresion diferencial GEO
        self.log("Cargando metadata de datasets GEO para expresion diferencial...")
        try:
            geo_de_meta = cargar_y_analizar_todos()
            texto_geo_de = resumen_geo_de_para_ia(geo_de_meta)
            self.log(f"[GEO-DE] Metadata cargada para {len(geo_de_meta)} datasets")
        except Exception as e:
            texto_geo_de = f"[GEO expresion diferencial no disponible: {e}]"
            self.log(f"[GEO-DE] Error: {e}")

        # Formatear datos de estructuras
        texto_estructuras = []
        for nombre, est in estructuras.items():
            if est:
                conf = est.get('confianza_media', 0)
                conf_str = f"{conf:.1f}" if isinstance(conf, (int, float)) else "N/A"
                texto_estructuras.append(
                    f"- {nombre}: UniProt={est.get('uniprot_acc', 'N/A')} | "
                    f"PDB disponible: {bool(est.get('pdb_url'))} | "
                    f"Confianza media: {conf_str} | "
                    f"URL: {est.get('pdb_url', 'N/A')}"
                )
            else:
                texto_estructuras.append(f"- {nombre}: No disponible en AlphaFold DB")

        texto_tcga = "\n".join([
            f"- Estudio: {e.get('studyId', '')} | {e.get('name', '')} | N={e.get('allSampleCount', 0)}"
            for e in datos_tcga
        ])

        prompt_bioinfo = f"""
MISIÓN BIOINFORMÁTICA: Realiza el análisis computacional más completo para
proponer hipótesis terapéuticas in silico (no quirúrgicas) para el Síndrome de Conn.

{tareas_director}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 INMUNOINFORMÁTICA COMPLETA (DATOS REALES)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{texto_netmhc_completo if texto_netmhc_completo else "[NetMHCpan extendido no disponible este ciclo]"}

VALIDACIÓN BLAST (especificidad epítopos vs proteoma humano):
{texto_blast if texto_blast else "[BLAST no ejecutado este ciclo]"}

ESTRUCTURAS PROTEICAS DISPONIBLES (AlphaFold DB — descargadas automáticamente):
{texto_af}

ANÁLISIS BOLSILLO MUTANTE KCNJ5-G151R:
{texto_pocket}

ESTRUCTURAS LEGACY (AlphaFold API básica):
{chr(10).join(texto_estructuras)}

DATOS TCGA/cBioPortal:
{texto_tcga if texto_tcga else 'cBioPortal: ACC (Adrenocortical Carcinoma)'}

DATASETS GEO DE APA — DESCARGADOS AUTOMATICAMENTE:
{texto_geo}

ANÁLISIS EXPRESIÓN DIFERENCIAL GEO (metadata):
{texto_geo_de}

PREDICCION DE EPITOPOS MHC-I PANEL LATINOAMERICA (iedb_mhc_predictor):
{texto_iedb_batch}

PREDICCION DE EPITOPOS MHC-I BÁSICA (NetMHCpan via IEDB API):
{texto_iedb}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 1: ANÁLISIS ESTRUCTURAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1.1 KCNJ5 WILDTYPE vs MUTANTE G151R:
- Describe el sitio del poro del canal Kir3.4 (loop selectivo de K+)
- Posición G151 en la estructura: está en TM2 (helix transmembrana 2) en el cuello del poro
- Cómo G151R cambia la selectividad iónica (K+ → Na+)
- Sitio de unión óptimo para un inhibidor selectivo del mutante:
  Propón las coordenadas aproximadas del bolsillo de unión (basado en homología con ROMK/Kir2.1)
  Identifica residuos del bolsillo: ¿cuáles son diferentes en KCNJ5-G151R vs WT?

1.2 CYP11B2 — DISEÑO DE INHIBIDOR SELECTIVO:
- CYP11B2 (aldosterona sintasa) vs CYP11B1 (cortisol sintasa): 93% homología
- Diferencia clave: residuo Leu301 (CYP11B2) vs Val301 (CYP11B1) + Thr318 vs Ala318
- Propón un inhibidor que explote estas diferencias:
  Scaffold base: fadrozol, osilodrostat
  Modificaciones para selectividad CYP11B2 sobre CYP11B1 (ratio >100:1)
  SMILES del compuesto propuesto

1.3 DOCKING VIRTUAL — PROTOCOLO:
Para los compuestos candidatos, describe el protocolo de docking:
- Software: AutoDock Vina (gratuito) o DiffDock (open-source)
- Preparación proteína: eliminar agua, añadir H, Gasteiger charges
- Grid box: centrado en sitio activo CYP11B2 (hemo + residuos clave)
- Parámetros: exhaustiveness=32, num_modes=20, energy_range=5
- Análisis: score de energía libre de unión (ΔG en kcal/mol), RMSD, interacciones H-bond

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 2: ANÁLISIS DE DATOS GENÓMICOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

2.1 ANÁLISIS DE EXPRESIÓN DIFERENCIAL APA vs CORTEZA NORMAL:
Basado en datos públicos GEO (GSE60042, GSE24148, GSE75606):
Genes significativamente sobreexpresados en APA (log2FC > 2, FDR < 0.05):
- Lista los 20 genes más sobreexpresados con su función
- Identifica: ¿cuáles son dianas farmacológicas? ¿cuáles son neoantigenos?
- Genes downregulados: supresores tumorales perdidos

2.2 ANÁLISIS DE SUPERVIVENCIA (aunque APA es benigno):
- Predictor de resolución de hipertensión post-adrenalectomía
- Genes asociados con respuesta a espironolactona
- Biomarcadores de adenoma vs hiperplasia adrenal bilateral

2.3 SINGLE-CELL RNA-seq VIRTUAL:
Simula cómo sería el landscape celular del APA por scRNA-seq:
- Cluster 1: células productoras de aldosterona CYP11B2-high (adenoma core)
- Cluster 2: células limítrofes de zona glomerulosa normal
- Cluster 3: células estromales (fibroblastos, endoteliales)
- Cluster 4: infiltrado inmune (escaso en APA)
- Genes marcadores de cada cluster
- Posibles subpoblaciones vulnerables al tratamiento

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 3: OPTIMIZACIÓN ARNm COMPUTACIONAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

3.1 ANÁLISIS DE ESTRUCTURA SECUNDARIA ARNm:
Para la secuencia multi-epítopo del Agente 3:
- Predicción RNAfold/NUPACK de la estructura secundaria
- ΔG de plegamiento del 5'UTR (debe ser > -30 kcal/mol para buena traducción)
- Eliminación de estructuras de hairpin en Kozak que impidan ribosoma
- Estructura 3'UTR: formación de stem-loops para estabilidad

3.2 OPTIMIZACIÓN DE CODONES (LinearDesign-inspired):
- Algoritmo: para cada aminoácido, seleccionar codón humano más frecuente
  Y simultáneamente maximizar la estabilidad del ARNm (estructura local)
- Evitar: codones raros en humanos (tRNA matching)
- Contenido GC objetivo: 52-55%
- Eliminar: dinucleótidos CpG (activan TLR9 → inmunogenicidad indeseada del ARNm)
- Eliminar: motivos AU-rich en 3'UTR (AUUUA repeats → inestabilidad)

3.3 PREDICCIÓN DE INMUNOGENICIDAD DEL ARNm:
- TLR3 (dsRNA), TLR7/8 (ssRNA con UUU) → activados por ARNm no modificado
- m1Ψ (N1-methylpseudouridine): elimina señal TLR7/8 → tolerable
- HPLC purificación: elimina dsRNA contaminante → reduce TLR3
- Predice immunogenicity score antes/después de m1Ψ sustitución

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 MÓDULO 4: DRUG DISCOVERY AI
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

4.1 GENERACIÓN DE MOLÉCULAS CANDIDATAS:
Usando principios de diseño generativo, propón 5 moléculas nuevas para:
Diana 1: KCNJ5-G151R (inhibidor selectivo del canal mutante)
Diana 2: CYP11B2 (inhibidor de aldosterona sintasa)
Diana 3: WNT/β-catenina en APA (inhibidor CTNNB1-Tcf)

Para cada molécula:
- SMILES canónico
- Propiedades Lipinski (MW, LogP, HBD, HBA)
- Mecanismo de acción predicho
- Selectividad predicha sobre targets similares

4.2 DRUG REPURPOSING COMPUTACIONAL:
Analiza los siguientes fármacos aprobados para nuevas aplicaciones en APA:
- Metformina: inhibidor AMPK → activa? ¿inhibe aldosterona? Datos existentes.
- Simvastatina: reduce colesterol → reduce sustrato para aldosterona
- Osilodrostat: aprobado para Cushing → cross-reactividad CYP11B2
- Abiraterona: inhibe CYP17A1 y CYP11B → repurposing para APA?
- Fadrozol: inhibidor CYP11B2, retirado por baja selectividad → reformular
- Mifepristona: antagonista progesterona/glucocorticoide → efecto en APA?
- Verapamilo/Amlodipino: bloqueador Ca2+ → inhibe señal CACNA1D en APA?

4.3 PIPELINE COMPLETO BIOINFORMÁTICO:
Describe el pipeline completo desde datos hasta candidato clínico:
Paso 1: WES del adenoma → variantes somáticas
Paso 2: NetMHCpan → epítopos MHC-I
Paso 3: NUPACK/LinearDesign → secuencia ARNm optimizada
Paso 4: AlphaFold → estructura neoepítopo
Paso 5: Rosetta → docking péptido-MHC
Paso 6: ImmunoSim → simulación respuesta inmune in silico
Paso 7: RLoptimizer → optimización dosis LNP
Paso 8: Predicción de toxicidad (pkCSM, admetSAR)

HERRAMIENTAS GRATUITAS Y PLATAFORMAS:
Lista todas las herramientas gratuitas y sus URLs para ejecutar este pipeline:
- Google Colab notebooks disponibles
- Galaxy (usegalaxy.org) workflows
- IEDB (iedb.org) análisis de epítopos
- CoLabFold (colabfold.mmseqs.com) para AlphaFold
- DiffDock online
- OpenFold, ESMFold (Meta API)
"""

        self.log("Ejecutando análisis bioinformático con IA nivel superior...")
        analisis = self.pensar(prompt_bioinfo, SYSTEM_PROMPT, usar_thinking=True)

        self.guardar_resultado("bioinformatica_estructuras", estructuras)
        self.guardar_resultado("bioinformatica_analisis", analisis)
        self.guardar_resultado("bioinformatica_tcga", {"estudios": datos_tcga})
        self.guardar_resultado("bioinformatica_geo", datasets_geo)
        self.guardar_resultado("bioinformatica_iedb_epitopos", predicciones_iedb)
        self.guardar_resultado("bioinformatica_alphafold_ext", af_resultados)
        import pandas as _pd_save
        self.guardar_resultado("bioinformatica_iedb_batch", {
            k: (df.to_dict("records") if isinstance(df, _pd_save.DataFrame) and not df.empty
                else (df if isinstance(df, list) else []))
            for k, df in resultado_batch.items()
        })
        self.guardar_resultado("bioinformatica_geo_de_meta", geo_de_meta)

        n_af_ok = sum(1 for v in af_resultados.values() if v.get("success"))
        self.agregar_hallazgo({
            "tipo": "BIOINFORMATICA",
            "descripcion": f"AlphaFold: {n_af_ok} estructuras | IEDB batch: {len(resultado_batch)} peptidos | GEO-DE: {len(geo_de_meta)} datasets",
            "evidencia": texto_pocket[:200],
            "accion_sugerida": "Docking AutoDock Vina con bolsillo KCNJ5-G151R identificado",
        })
        self.registrar_hallazgos_de_analisis(analisis, "BIOINFORMATICA", max_n=4)

        self.log("Análisis bioinformático completado.")
        return analisis
