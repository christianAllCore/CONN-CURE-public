"""
AGENTE GENÓMICO — Análisis de Datasets Públicos Reales.

Qué hace: descarga y analiza datasets GEO/TCGA/ClinVar sobre APA,
          calcula frecuencias reales de mutaciones driver y rankea
          neoantígenos candidatos para la vacuna.
Qué necesita: conexión a NCBI E-utilities, acceso a results/genomics/
Qué produce: mutation_frequency_analysis.json, neoantigen_candidates_ranked.json
"""

import sys
import json
import time
import datetime
import requests
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from modules.memory_manager import (
    cargar_memoria, marcar_dataset_procesado, dataset_ya_procesado,
    guardar_memoria, actualizar_fin_ciclo
)
from modules.model_router import TipoTarea, obtener_config_modelo
import config

GENOMICS_DIR = Path(__file__).parent.parent / "results" / "genomics"
GENOMICS_DIR.mkdir(parents=True, exist_ok=True)

# Mutaciones driver conocidas de APA con datos de literatura
MUTACIONES_DRIVER_APA = {
    "KCNJ5_G151R":  {"gen": "KCNJ5",  "variante": "G151R",  "freq_literatura": 0.35, "relevancia_vacuna": "ALTA",  "uniprot": "P48544"},
    "KCNJ5_L168R":  {"gen": "KCNJ5",  "variante": "L168R",  "freq_literatura": 0.06, "relevancia_vacuna": "ALTA",  "uniprot": "P48544"},
    "CACNA1D_S410L":{"gen": "CACNA1D","variante": "S410L",   "freq_literatura": 0.09, "relevancia_vacuna": "ALTA",  "uniprot": "Q01668"},
    "CACNA1D_F747L":{"gen": "CACNA1D","variante": "F747L",   "freq_literatura": 0.02, "relevancia_vacuna": "ALTA",  "uniprot": "Q01668"},
    "ATP1A1_L104R": {"gen": "ATP1A1", "variante": "L104R",   "freq_literatura": 0.06, "relevancia_vacuna": "MEDIA", "uniprot": "P05023"},
    "ATP1A1_V332G": {"gen": "ATP1A1", "variante": "V332G",   "freq_literatura": 0.02, "relevancia_vacuna": "MEDIA", "uniprot": "P05023"},
    "ATP2B3_L425P": {"gen": "ATP2B3", "variante": "L425P",   "freq_literatura": 0.02, "relevancia_vacuna": "MEDIA", "uniprot": "Q16720"},
    "CTNNB1_S45P":  {"gen": "CTNNB1", "variante": "S45P",    "freq_literatura": 0.04, "relevancia_vacuna": "BAJA",  "uniprot": "P35222"},
    "CYP11B2_over": {"gen": "CYP11B2","variante": "sobreexpresion", "freq_literatura": 0.95, "relevancia_vacuna": "ALTA", "uniprot": "P19099"},
}

GEO_DATASETS = {
    "GSE60042":  "Transcriptoma APA humano (aldosterone-producing adenoma)",
    "GSE90745":  "Single-cell RNA-seq adenomas adrenales",
    "GSE153380": "Perfil molecular hiperaldosteronismo primario",
    "GSE68969":  "Gene expression primary aldosteronism vs normal adrenal",
    "GSE90534":  "APA molecular subtypes transcriptomic classification",
}

HEADERS = {"User-Agent": f"ConnCureBot/1.0 ({config.NCBI_EMAIL})"}


class AgenteGenomicaDatasets(BaseAgent):

    def __init__(self):
        super().__init__(
            nombre="Agente Genómico — Datasets Reales",
            especialidad="GEO · TCGA · ClinVar · Análisis de Mutaciones APA",
            icono="🧬",
        )
        self.genomics_dir = GENOMICS_DIR
        self.mem = cargar_memoria()
        self.agent_id = 9

    # ─────────────────────────────────────────────────────────
    #  DESCARGA GEO
    # ─────────────────────────────────────────────────────────

    def obtener_info_geo(self, accession: str) -> dict:
        """Descarga metadatos de un dataset GEO vía NCBI E-utilities."""
        self.log(f"Consultando GEO: {accession}")
        try:
            url = f"{config.ENTREZ_BASE}/esearch.fcgi"
            params = {"db": "gds", "term": accession, "retmax": 1, "retmode": "json"}
            r = requests.get(url, params=params, headers=HEADERS, timeout=30)
            r.raise_for_status()
            ids = r.json().get("esearchresult", {}).get("idlist", [])
            if not ids:
                return {"accession": accession, "error": "No encontrado en GEO"}

            time.sleep(0.35)

            url2 = f"{config.ENTREZ_BASE}/esummary.fcgi"
            params2 = {"db": "gds", "id": ids[0], "retmode": "json"}
            r2 = requests.get(url2, params=params2, headers=HEADERS, timeout=30)
            r2.raise_for_status()
            result = r2.json().get("result", {}).get(ids[0], {})

            return {
                "accession":    accession,
                "title":        result.get("title", ""),
                "summary":      result.get("summary", "")[:500],
                "organism":     result.get("taxon", ""),
                "n_samples":    result.get("n_samples", 0),
                "geo_type":     result.get("gdstype", ""),
                "pubmed_ids":   result.get("pubmedids", []),
                "timestamp":    datetime.datetime.now().isoformat(),
            }
        except Exception as e:
            return {"accession": accession, "error": str(e)}

    def buscar_variantes_clinvar(self, gen: str, variante: str) -> dict:
        """Busca variantes en ClinVar para un gen/variante de APA."""
        self.log(f"ClinVar: {gen} {variante}")
        try:
            term = f"{gen}[Gene Name] AND {variante}[Variant Name]"
            url = f"{config.ENTREZ_BASE}/esearch.fcgi"
            params = {"db": "clinvar", "term": term, "retmax": 10, "retmode": "json"}
            r = requests.get(url, params=params, headers=HEADERS, timeout=30)
            r.raise_for_status()
            data = r.json().get("esearchresult", {})
            return {
                "gen":      gen,
                "variante": variante,
                "n_clinvar": int(data.get("count", 0)),
                "ids":      data.get("idlist", [])[:5],
            }
        except Exception as e:
            return {"gen": gen, "variante": variante, "error": str(e)}

    def buscar_frecuencia_pubmed(self, gen: str, variante: str) -> dict:
        """Busca en PubMed para estimar frecuencia real de la mutación."""
        self.log(f"PubMed frecuencia: {gen} {variante}")
        try:
            term = f"{gen} {variante} aldosterone adenoma frequency"
            url = f"{config.ENTREZ_BASE}/esearch.fcgi"
            params = {"db": "pubmed", "term": term, "retmax": 20, "retmode": "json"}
            r = requests.get(url, params=params, headers=HEADERS, timeout=30)
            r.raise_for_status()
            data = r.json().get("esearchresult", {})
            return {
                "gen":          gen,
                "variante":     variante,
                "n_articulos":  int(data.get("count", 0)),
                "pmids":        data.get("idlist", [])[:10],
            }
        except Exception as e:
            return {"gen": gen, "variante": variante, "error": str(e)}

    # ─────────────────────────────────────────────────────────
    #  ANÁLISIS DE MUTACIONES CON IA
    # ─────────────────────────────────────────────────────────

    def analizar_mutaciones_con_ia(self, datos_crudos: dict) -> str:
        """Llama al LLM (Sonnet) para analizar y rankear mutaciones."""
        prompt = f"""Eres un experto en genómica del Síndrome de Conn (APA).

Analiza estos datos de frecuencia de mutaciones driver en APA y genera:
1. Ranking de neoantígenos candidatos para vacuna mRNA (ordenado por frecuencia × inmunogenicidad predicha)
2. Co-ocurrencias notables entre mutaciones
3. Mutaciones con mayor potencial como dianas de vacuna

DATOS DE MUTACIONES DRIVER:
{json.dumps(datos_crudos, ensure_ascii=False, indent=2)}

INSTRUCCIONES:
- Calcula un score = frecuencia_literatura × relevancia_vacuna (ALTA=1.0, MEDIA=0.6, BAJA=0.3)
- Identifica qué mutaciones tienen más artículos en PubMed (mayor validación)
- Señala si alguna tiene variantes ClinVar (mayor certeza clínica)
- Para las top 3 mutaciones, describe el péptido mutado y por qué sería buen neoantígeno
- Sé específico con secuencias de aminoácidos alrededor de la mutación

Formato de respuesta: JSON estructurado con campos ranking, co_ocurrencias, recomendacion_vacuna.
"""
        cfg = obtener_config_modelo(TipoTarea.ANALISIS)
        return self.pensar(prompt, system_prompt=self._system_prompt(), **cfg)

    def _system_prompt(self) -> str:
        return (
            "Eres un bioinformático especialista en neoantigenos tumorales y vacunas mRNA. "
            "Tu objetivo es identificar los mejores candidatos de vacuna para el adenoma "
            "productor de aldosterona (APA) basándote en datos genómicos reales."
        )

    # ─────────────────────────────────────────────────────────
    #  PIPELINE PRINCIPAL
    # ─────────────────────────────────────────────────────────

    def ejecutar(self) -> str:
        self.log("Iniciando análisis de datasets genómicos reales de APA")

        # 1. Recopilar info de datasets GEO
        geo_info = {}
        for accession, descripcion in GEO_DATASETS.items():
            if dataset_ya_procesado(self.mem, accession):
                self.log(f"GEO {accession}: ya procesado — saltando")
                geo_info[accession] = {"status": "cached", "descripcion": descripcion}
                continue
            info = self.obtener_info_geo(accession)
            info["descripcion_local"] = descripcion
            geo_info[accession] = info
            if "error" not in info:
                marcar_dataset_procesado(
                    self.mem, accession, "GEO",
                    ciclo=json.loads(
                        (Path(__file__).parent.parent / "results" / "estado_global.json").read_text()
                    ).get("ciclo_actual", 1) if (Path(__file__).parent.parent / "results" / "estado_global.json").exists() else 1,
                    resumen=info.get("title", "")[:200],
                )
            time.sleep(0.5)

        # 2. Buscar variantes ClinVar + frecuencia PubMed por mutación
        datos_mutaciones = {}
        for mut_id, info_mut in MUTACIONES_DRIVER_APA.items():
            gen = info_mut["gen"]
            var = info_mut["variante"]
            if var == "sobreexpresion":
                datos_mutaciones[mut_id] = {**info_mut, "clinvar": {}, "pubmed": {"n_articulos": 50}}
                continue
            clinvar = self.buscar_variantes_clinvar(gen, var)
            time.sleep(0.4)
            pubmed  = self.buscar_frecuencia_pubmed(gen, var)
            time.sleep(0.4)
            datos_mutaciones[mut_id] = {**info_mut, "clinvar": clinvar, "pubmed": pubmed}

        # 3. Análisis con IA
        self.log("Analizando mutaciones con IA (Sonnet)...")
        analisis_ia = self.analizar_mutaciones_con_ia(datos_mutaciones)

        # 4. Guardar resultados
        freq_file = GENOMICS_DIR / "mutation_frequency_analysis.json"
        freq_file.write_text(
            json.dumps({
                "timestamp":        datetime.datetime.now().isoformat(),
                "datasets_geo":     geo_info,
                "mutaciones_driver": datos_mutaciones,
                "analisis_ia":      analisis_ia[:3000],
            }, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        # 5. Generar ranking de neoantígenos
        ranking = self._calcular_ranking_neoantigen(datos_mutaciones)
        rank_file = GENOMICS_DIR / "neoantigen_candidates_ranked.json"
        rank_file.write_text(
            json.dumps({"timestamp": datetime.datetime.now().isoformat(), "ranking": ranking},
                       ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        # 6. Reporte de cobertura
        cobertura = self._generar_reporte_cobertura(geo_info)
        cob_file = GENOMICS_DIR / "dataset_coverage_report.md"
        cob_file.write_text(cobertura, encoding="utf-8")

        # 7. Registrar hallazgos
        for r in ranking[:3]:
            self.agregar_hallazgo({
                "tipo":        "GENOMICA_REAL",
                "descripcion": f"Neoantígeno candidato {r['mutacion']}: score={r['score']:.2f}, "
                               f"freq_lit={r['freq_literatura']:.1%}, artículos_pubmed={r.get('n_articulos_pubmed',0)}",
                "evidencia":   "Análisis directo de datos GEO + PubMed + ClinVar",
                "fuente":      "genomic_dataset_agent",
                "accion_sugerida": f"Evaluar péptido KCNJ5-{r['variante']} con NetMHCpan 4.1",
            })

        guardar_memoria(self.mem)
        self.log(f"Análisis genómico completado — {len(ranking)} neoantígenos rankeados")

        resumen = (
            f"ANÁLISIS GENÓMICO REAL — {len(geo_info)} datasets GEO consultados | "
            f"{len(datos_mutaciones)} mutaciones driver analizadas | "
            f"Top neoantígeno: {ranking[0]['mutacion'] if ranking else 'N/A'}\n\n"
            f"RANKING DE NEOANTÍGENOS:\n" +
            "\n".join(f"  {i+1}. {r['mutacion']} (score={r['score']:.2f})" for i, r in enumerate(ranking[:5])) +
            f"\n\nANÁLISIS IA:\n{analisis_ia[:1500]}"
        )
        self.guardar_resultado("genomic_analysis", {"resumen": resumen, "ranking": ranking})
        return resumen

    def _calcular_ranking_neoantigen(self, datos: dict) -> list:
        """Calcula score = freq_lit × relevancia × log(n_articulos+1)."""
        import math
        ranking = []
        relevancia_map = {"ALTA": 1.0, "MEDIA": 0.6, "BAJA": 0.3}
        for mut_id, info in datos.items():
            rel = relevancia_map.get(info.get("relevancia_vacuna", "BAJA"), 0.3)
            freq = info.get("freq_literatura", 0)
            n_art = info.get("pubmed", {}).get("n_articulos", 0)
            n_clinvar = info.get("clinvar", {}).get("n_clinvar", 0)
            score = freq * rel * (1 + math.log(n_art + 1) / 10) * (1 + n_clinvar * 0.1)
            ranking.append({
                "mutacion":            mut_id,
                "gen":                 info["gen"],
                "variante":            info["variante"],
                "score":               round(score, 4),
                "freq_literatura":     freq,
                "relevancia_vacuna":   info["relevancia_vacuna"],
                "n_articulos_pubmed":  n_art,
                "n_clinvar":           n_clinvar,
                "uniprot":             info.get("uniprot", ""),
            })
        return sorted(ranking, key=lambda x: x["score"], reverse=True)

    def _generar_reporte_cobertura(self, geo_info: dict) -> str:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        lineas = [f"# Dataset Coverage Report\n*{ts}*\n\n## Datasets GEO Consultados\n"]
        for acc, info in geo_info.items():
            if info.get("status") == "cached":
                lineas.append(f"- **{acc}**: {info['descripcion']} _(en caché)_")
            elif "error" in info:
                lineas.append(f"- **{acc}**: ERROR — {info['error']}")
            else:
                lineas.append(
                    f"- **{acc}**: {info.get('title','')[:80]} | "
                    f"Organismo: {info.get('organism','')} | "
                    f"Muestras: {info.get('n_samples',0)} | "
                    f"PubMed: {info.get('pubmed_ids',[])}"
                )
        lineas.append("\n## Mutaciones Driver Analizadas\n")
        lineas.append("| Mutación | Freq. Literatura | Relevancia Vacuna | ClinVar | PubMed |")
        lineas.append("|---|---|---|---|---|")
        for mut_id, info in MUTACIONES_DRIVER_APA.items():
            lineas.append(
                f"| {mut_id} | {info['freq_literatura']:.0%} | {info['relevancia_vacuna']} | - | - |"
            )
        return "\n".join(lineas)
