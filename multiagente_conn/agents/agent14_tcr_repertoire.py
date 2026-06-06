"""
agent14_tcr_repertoire.py — Agente 14: Simulador de Repertorio TCR.

Valida si la población humana tiene los clonotipos TCR necesarios para reconocer
los epítopos de la vacuna CONN-CURE, usando el modelo probabilístico de Qi et al. 2014.

MODELO:
  P(respuesta) = 1 - (1 - p_clon)^N_repertorio
  Donde:
    p_clon = probabilidad de que UN clonotipo específico reconozca el epítopo
    N_repertorio = ~10^7 clonotipos únicos por individuo (Qi et al. eLife 2014)

FUENTES DE DATOS:
  - VDJdb API: base de datos pública de TCRs con especificidad conocida
    https://vdjdb.cdr3.net/api (gratuita, sin clave)
  - Qi et al. eLife 2014: estimaciones de tamaño del repertorio T
  - Mason et al. Nature 2019: coverage del repertorio humano

HONESTIDAD:
  - p_clon base = 1e-6 (estimación conservadora — Qi et al.)
  - Ajustes por propiedades del péptido son heurísticos calibrados
  - Resultado: P(≥1 clonotipo responde) para un individuo promedio
"""
import math
import requests
import time
from agents.base_agent import BaseAgent

# Parámetros del modelo Qi et al. 2014
N_REPERTORIO_HUMANO = 10_000_000   # ~10^7 clonotipos únicos por individuo
P_CLON_BASE = 1e-6                 # prob. de que un clonotipo específico reconozca el epítopo

VDJDB_URL = "https://vdjdb.cdr3.net/api/database"

# Residuos que favorecen / perjudican el reconocimiento TCR en posiciones centrales (P4-P7)
# Basado en Glanville et al. 2017 (Nature) — residuos de contacto TCR
FAVORABLE_TCR  = set("FYWLIM")    # hidrofóbicos aromáticos/alifáticos — buenos contactos
DESFAVORABLE_TCR = set("GPDE")    # Gly/Pro rompen estructura; Asp/Glu negativos repelen


class AgenteTCR(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 14 · Repertorio TCR (Qi et al. 2014)",
            especialidad="P(reconocimiento) por clonotipos TCR — VDJdb + modelo Qi 2014",
        )
        self.agent_id = 14

    def ejecutar(self, epitopos: list = None, contexto_inmunologia: str = "") -> str:
        """
        Calcula P(reconocimiento) para cada epítopo y verifica si existen
        TCRs similares en VDJdb con especificidad documentada.
        """
        if not epitopos:
            epitopos = self._extraer_epitopos(contexto_inmunologia)

        if not epitopos:
            msg = "[Agente14-TCR] Sin epítopos para evaluar repertorio."
            self.agregar_hallazgo({"tipo": "TCR_INFO", "descripcion": msg, "evidencia": "N/A"})
            return msg

        resultados = []
        for pep in epitopos:
            resultado = self._evaluar_cobertura_tcr(pep)
            resultados.append(resultado)
            self.agregar_hallazgo({
                "tipo": "TCR_COVERAGE",
                "descripcion": (
                    f"Epítopo {pep}: P(reconocimiento)={resultado['p_reconocimiento_pct']:.1f}% | "
                    f"Clonotipos estimados={resultado['clonotipos_respondedores_estimados']:.0f} | "
                    f"{resultado['veredicto']}"
                ),
                "evidencia": "Modelo Qi et al. (eLife 2014) + VDJdb",
            })

        return self._generar_resumen(resultados)

    def _evaluar_cobertura_tcr(self, peptide: str) -> dict:
        """
        Calcula P(≥1 clonotipo reconoce el epítopo) en un individuo con N=10^7 clonotipos.
        Ajusta p_clon según propiedades del péptido que favorecen/dificultan el reconocimiento.
        """
        pep = peptide.upper()
        if len(pep) < 8:
            return {"peptide": pep, "p_reconocimiento_pct": 0.0,
                    "veredicto": "PEPTIDO_DEMASIADO_CORTO", "clonotipos_respondedores_estimados": 0}

        # 1. p_clon ajustada por propiedades del péptido
        p_ajustada = P_CLON_BASE

        # Posiciones de contacto TCR: P4-P7 (índices 3-6)
        residuos_contacto = pep[3:7] if len(pep) >= 7 else pep
        n_favorable  = sum(1 for aa in residuos_contacto if aa in FAVORABLE_TCR)
        n_desfav     = sum(1 for aa in residuos_contacto if aa in DESFAVORABLE_TCR)

        factor_secuencia = 1.0 + (n_favorable * 0.3) - (n_desfav * 0.4)
        p_ajustada *= max(0.05, factor_secuencia)

        # 2. Bonus si el péptido está en VDJdb (evidencia experimental directa)
        vdjdb_hit = self._buscar_en_vdjdb(pep)
        factor_vdjdb = 3.0 if vdjdb_hit.get("encontrado") else 1.0
        p_ajustada *= factor_vdjdb

        # 3. P(al menos 1 clonotipo responde) = 1 - (1 - p_clon)^N
        # Para p_clon << 1: ≈ 1 - exp(-N * p_clon)
        p_respuesta = 1.0 - math.exp(-N_REPERTORIO_HUMANO * p_ajustada)
        n_clonotipos_respondedores = N_REPERTORIO_HUMANO * p_ajustada

        # 4. Clasificación
        if p_respuesta >= 0.99:
            veredicto = "COBERTURA_EXCELENTE"
            descripcion = "Practicamente toda la poblacion tiene TCRs capaces"
        elif p_respuesta >= 0.90:
            veredicto = "COBERTURA_ALTA"
            descripcion = ">90% de individuos tienen TCRs respondedores"
        elif p_respuesta >= 0.50:
            veredicto = "COBERTURA_MODERADA"
            descripcion = "Mayoría de individuos responden — aceptable para vacuna"
        elif p_respuesta >= 0.10:
            veredicto = "COBERTURA_BAJA"
            descripcion = "Minoría responde — considerar multi-epítopo para compensar"
        else:
            veredicto = "SIN_COBERTURA"
            descripcion = "Epítopo probablemente no reconocido — descartar"

        return {
            "peptide": pep,
            "p_clon_ajustada": p_ajustada,
            "p_reconocimiento": round(p_respuesta, 6),
            "p_reconocimiento_pct": round(p_respuesta * 100, 2),
            "clonotipos_respondedores_estimados": round(n_clonotipos_respondedores),
            "factor_secuencia": round(factor_secuencia, 2),
            "vdjdb_hit": vdjdb_hit,
            "veredicto": veredicto,
            "descripcion": descripcion,
            "modelo": "Qi et al. eLife 2014 | N=10^7 clonotipos | p_base=1e-6",
        }

    def _buscar_en_vdjdb(self, peptide: str) -> dict:
        """
        Busca el epítopo en VDJdb — base de datos pública de TCRs con especificidad.
        Si encuentra TCRs documentados, es evidencia experimental directa de reconocimiento.
        """
        try:
            params = {"antigen.epitope": peptide, "species": "HomoSapiens", "pageSize": 5}
            r = requests.get(VDJDB_URL, params=params, timeout=15)
            if r.status_code == 200:
                data = r.json()
                registros = data.get("content", data) if isinstance(data, dict) else data
                if isinstance(registros, list) and len(registros) > 0:
                    return {
                        "encontrado": True,
                        "n_tcrs_documentados": len(registros),
                        "fuente": "VDJdb (experimental)",
                    }
            time.sleep(0.5)
        except Exception:
            pass
        return {"encontrado": False, "n_tcrs_documentados": 0, "fuente": "VDJdb (no encontrado)"}

    def _extraer_epitopos(self, contexto: str) -> list:
        import re
        if not contexto:
            return []
        candidatos = re.findall(r'\b[ACDEFGHIKLMNPQRSTVWY]{8,11}\b', contexto)
        return list(dict.fromkeys(candidatos))[:10]

    def _generar_resumen(self, resultados: list) -> str:
        aprobados = [r for r in resultados if r["veredicto"] in
                     ("COBERTURA_EXCELENTE", "COBERTURA_ALTA", "COBERTURA_MODERADA")]
        lineas = [
            f"### AGENTE 14 — REPERTORIO TCR (Modelo Qi et al. 2014)",
            f"Epítopos evaluados: {len(resultados)} | "
            f"Cobertura suficiente (≥50%): {len(aprobados)}",
            "",
        ]
        for r in resultados:
            vdjdb_str = f" [VDJdb: {r['vdjdb_hit']['n_tcrs_documentados']} TCRs]" \
                        if r["vdjdb_hit"].get("encontrado") else ""
            lineas.append(
                f"  {'✓' if r['veredicto'] not in ('SIN_COBERTURA', 'COBERTURA_BAJA') else '!'} "
                f"{r['peptide']}: P={r['p_reconocimiento_pct']:.1f}% | "
                f"~{r['clonotipos_respondedores_estimados']:.0f} clonotipos | "
                f"{r['veredicto']}{vdjdb_str}"
            )
        lineas.append(
            f"\nFUNDAMENTO: P(respuesta) = 1 - exp(-N*p_clon) | N=10^7 (Qi et al. eLife 2014)"
        )
        return "\n".join(lineas)
