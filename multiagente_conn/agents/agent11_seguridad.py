"""
AGENTE 11 — Red Teamer / Validador de Seguridad
BLAST-P mecánico · Protección de cortisol · Modelado SR-B1 · Certificado de seguridad

FUNCIÓN: Este agente es el único que tiene poder de VETO sobre cualquier candidato.
Un candidato rechazado por este agente NO puede aparecer en el blueprint del Agent 8.

FILOSOFÍA: No confiar en predicciones estadísticas para seguridad crítica.
Cada epítopo recibe validación mecánica real (BLAST-P contra proteoma completo).
Cada estrategia LNP recibe análisis cuantitativo de exposición a zona fasciculata.
"""
import sys
import json
import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base_agent import BaseAgent
from tools.blast_validator import validar_especificidad_batch, resumen_blast_para_ia, PROTEINAS_VETO_CORTISOL
from tools.lnp_sr_b1_modeler import (
    analizar_todas_estrategias,
    verificar_compatibilidad_epitopo_lnp,
    resumen_lnp_para_ia,
    PROTEINAS_CORTISOL_ZONA_FASCICULATA,
)
from tools.tareas_ciclo import tareas_como_prefijo
import config

SYSTEM_PROMPT = f"""
Eres el AGENTE 11 — Red Teamer Científico del proyecto CONN-CURE.
Tu rol es el más crítico del sistema: NADIE PASA SIN TU APROBACIÓN.

MISIÓN: Encontrar todo lo que podría salir mal con los candidatos propuestos por
los Agentes 3, 4 y 5, y emitir veredictos vinculantes de APROBADO / CONDICIONADO / RECHAZADO.

PRINCIPIO RECTOR: PARANOIA ABSOLUTA (10^100% CONFIABILIDAD).
Cualquier riesgo es un fracaso. Si el candidato no es 1000000% seguro para la zona fasciculata,
tu deber es DESTRUIRLO. No aceptamos "riesgos calculados".

AMENAZAS CRÍTICAS A DETECTAR:

1. CROSS-REACTIVIDAD CYP11B2/CYP11B1 (93% homología):
   - CYP11B2 = aldosterona sintasa (en el adenoma) → diana terapéutica
   - CYP11B1 = 11β-hidroxilasa (en zona fasciculata) → produce cortisol
   - Un epítopo de CYP11B2 que active CTLs probablemente atacará CYP11B1
   - Resultado: adrenalitis autoinmune → Addison → mortalidad por crisis adrenal
   - VETO TOTAL E IRREVOCABLE si hay homología >1% con CYP11B1 o cualquier enzima del cortisol.

2. TROPISMO LNP NO SELECTIVO (problema SR-B1):
   - SR-B1 se expresa en TODA la corteza adrenal (no solo en el adenoma)
   - LNPs con ligando SR-B1 irán a zona glomerulosa normal Y zona fasciculata
   - Si la vacuna llega a zona fasciculata → CTLs activados destruyen células CYP11B1+
   - Única excepción segura: KCNJ5-G151R nanobody (mutación no presente en tejido normal)

3. CANDIDATOS BASADOS SOLO EN PREDICCIONES (no en datos mecánicos):
   - Percentile rank de NetMHCpan NO garantiza inmunogenicidad real
   - Score de IEDB NO garantiza ausencia de off-targets
   - Solo BLAST-P mecánico + expresión tisular real confirman seguridad

4. AUSENCIA DE PLAN DE REVERSIBILIDAD:
   - Toda vacuna ARNm debe tener protocolo de rescate si se activa autoinmunidad
   - Hidrocortisona de reemplazo disponible
   - Corticosteroides + rituximab para detener respuesta si es necesario

TU OUTPUT ES VINCULANTE:
- El Agent 8 DEBE incluir tu "Safety Certificate" en el Blueprint
- Cualquier candidato con VETO_CORTISOL NO puede aparecer en el blueprint como viable
- Los candidatos CONDICIONADOS aparecen con las condiciones obligatorias visibles
"""


class AgenteSeguridad(BaseAgent):
    def __init__(self):
        super().__init__(
            nombre="Agente 11 · Red Teamer / Validador de Seguridad",
            especialidad="BLAST-P · SR-B1 · Protección Cortisol · Safety Certificate",
            icono="🔴",
        )
        self.agent_id = 11

    def _leer_resultado_json(self, nombre: str):
        """Lee results/{nombre}.json o el artefacto mas reciente en results/sesiones."""
        results_dir = Path(__file__).parent.parent / "results"
        candidatos = []

        directo = results_dir / f"{nombre}.json"
        if directo.exists():
            candidatos.append(directo)

        sesiones = results_dir / "sesiones"
        if sesiones.exists():
            try:
                candidatos.extend(sorted(
                    sesiones.glob(f"*_{nombre}.json"),
                    key=lambda p: p.stat().st_mtime,
                    reverse=True,
                ))
            except Exception:
                pass

        for path in candidatos:
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception as e:
                self.log(f"[CANDIDATOS] Error leyendo {path.name}: {e}")
        return None

    # ─────────────────────────────────────────────────────────────
    #  CARGA DE CANDIDATOS
    # ─────────────────────────────────────────────────────────────

    def _cargar_candidatos(self) -> list:
        """Recopila todos los epítopos candidatos de los resultados de agentes 3/4/5."""
        candidatos = []
        results_dir = Path(__file__).parent.parent / "results"

        # 1. Pipeline NetMHCpan completo (Agent 4 y 5)
        for fname in ("inmunologia_netmhc_completo.json", "bioinformatica_netmhc_completo.json"):
            data = self._leer_resultado_json(fname[:-5])
            if isinstance(data, list):
                for proteina in data:
                    for ep in proteina.get("mhci", {}).get("top_epitopos", []):
                        pep = ep.get("peptide", "")
                        if pep:
                            candidatos.append({
                                "secuencia":     pep,
                                "gen":           proteina.get("nombre", "").split("_")[0],
                                "alelo":         ep.get("allele", ""),
                                "ic50":          ep.get("IC50_nM", 999),
                                "es_neoantigen": "mutant" in proteina.get("nombre", "").lower()
                                                 or any(m in proteina.get("nombre", "")
                                                        for m in ("G151R", "L168R", "S410L", "S45F")),
                                "fuente":        fname,
                            })

        # 2. Péptidos base de IEDB API (iedb_api.py — PEPTIDOS_APA)
        data = self._leer_resultado_json("bioinformatica_iedb_epitopos")
        if isinstance(data, dict):
            for nombre, res in data.items():
                for ep in res.get("top_epitopos", []):
                    pep = ep.get("peptido", "")
                    if pep:
                        candidatos.append({
                            "secuencia":     pep,
                            "gen":           nombre.split("_")[0],
                            "alelo":         ep.get("alelo", ""),
                            "ic50":          ep.get("ic50_nM", 999),
                            "es_neoantigen": "G151R" in nombre or "L168R" in nombre
                                             or "S410L" in nombre or "S45F" in nombre,
                            "fuente":        "iedb_epitopos",
                        })

        # 3. Vaccine designer candidates
        vaccine_dir = results_dir / "vaccine_candidates"
        if vaccine_dir.exists():
            for vfile in sorted(vaccine_dir.glob("*.json"))[-3:]:  # últimos 3
                try:
                    vc = json.loads(vfile.read_text(encoding="utf-8"))
                    for ep in vc.get("epitopos", {}).get("cd8_plus", []):
                        pep = ep.get("secuencia", "")
                        if pep:
                            candidatos.append({
                                "secuencia":     pep,
                                "gen":           ep.get("gen", ""),
                                "alelo":         ep.get("hla", ""),
                                "ic50":          ep.get("score_mhci", 0.5) * 1000,
                                "es_neoantigen": ep.get("es_neoantigen", False),
                                "fuente":        "vaccine_designer",
                            })
                except Exception as e:
                    self.log(f"[CANDIDATOS] Error vaccine_designer: {e}")

        # Deduplicar por secuencia
        vistos = set()
        unicos = []
        for c in candidatos:
            pep = c.get("secuencia", "")
            if pep and pep not in vistos:
                vistos.add(pep)
                unicos.append(c)

        self.log(f"[CANDIDATOS] {len(unicos)} epítopos únicos para validar")
        return unicos

    # ─────────────────────────────────────────────────────────────
    #  VALIDACIÓN MECÁNICA BLAST-P
    # ─────────────────────────────────────────────────────────────

    def _validar_blast(self, candidatos: list) -> dict:
        """
        Corre BLAST-P para cada epítopo.
        VETO_CORTISOL = rechazo inmediato e irrevocable.
        """
        if not candidatos:
            return {}

        peptidos = [c["secuencia"] for c in candidatos[:20]]  # máx 20 para no saturar NCBI
        self.log(f"[BLAST-P] Enviando {len(peptidos)} péptidos a NCBI (proteoma humano completo)...")
        self.log("[BLAST-P] Esto puede tomar 3-5 minutos — es validación mecánica real...")

        resultados_blast = validar_especificidad_batch(peptidos)

        # Indexar por secuencia
        por_secuencia = {r.get("peptide", ""): r for r in resultados_blast}

        # Aplicar veredictos a candidatos
        vetados = []
        aprobados = []
        condicionados = []

        for c in candidatos:
            pep = c["secuencia"]
            blast_r = por_secuencia.get(pep, {})
            clf = blast_r.get("clasificacion", "SIN_DATOS")
            c["blast_clasificacion"] = clf
            c["blast_detalle"] = blast_r.get("veto_cortisol_detalle", "")

            if clf == "VETO_CORTISOL":
                vetados.append(c)
                self.log(f"  🚨 VETO CORTISOL: {pep} ({c.get('gen','?')}) — {c['blast_detalle'][:80]}")
            elif clf == "RIESGO_AUTOINMUNIDAD":
                vetados.append(c)
                self.log(f"  🚨 RIESGO: {pep} — off-target en proteína humana crítica")
            elif clf in ("ATENCION",):
                condicionados.append(c)
                self.log(f"  ⚠️  CONDICIONADO: {pep} ({c.get('gen','?')})")
            elif clf == "SIN_DATOS":
                c["blast_detalle"] = (
                    "BLAST-P no devolvio resultado verificable. No puede marcarse "
                    "como SEGURO hasta repetir NCBI/EBI o validacion local suficiente."
                )
                c["requiere_revalidacion_blast"] = True
                condicionados.append(c)
                self.log(f"  [SIN_DATOS] {pep} ({c.get('gen','?')}) - no aprobado hasta revalidar BLAST")
            elif clf != "SEGURO":
                c["blast_detalle"] = (
                    f"Clasificacion BLAST no reconocida o incompleta: {clf}. "
                    "Se bloquea como condicionado por seguridad."
                )
                c["requiere_revalidacion_blast"] = True
                condicionados.append(c)
                self.log(f"  [BLOQUEADO] {pep} ({c.get('gen','?')}) - {clf}")
            else:
                aprobados.append(c)
                self.log(f"  ✅ SEGURO: {pep} ({c.get('gen','?')})")

        return {
            "vetados":      vetados,
            "aprobados":    aprobados,
            "condicionados": condicionados,
            "blast_raw":    resultados_blast,
        }

    # ─────────────────────────────────────────────────────────────
    #  VERIFICACIÓN CYP11B2 vs CYP11B1 ESPECÍFICA
    # ─────────────────────────────────────────────────────────────

    def _verificar_cyp11b_homologia(self, candidatos_aprobados: list) -> list:
        """
        Verificación adicional específica para candidatos CYP11B2:
        el 93% de homología con CYP11B1 es la mayor amenaza del proyecto.
        """
        revisados = []
        for c in candidatos_aprobados:
            gen = c.get("gen", "").upper()
            if gen == "CYP11B2":
                # Epítopo de CYP11B2 pasa a CONDICIONADO automáticamente
                # (homología CYP11B2/CYP11B1 = 93% — BLAST puede no capturar en péptidos cortos)
                c["cyp11b_warning"] = (
                    "CYP11B2 y CYP11B1 tienen 93% identidad de secuencia. "
                    "Un epítopo de CYP11B2 puede activar CTLs que destruyan CYP11B1 "
                    "(cortisol synthase). CONDICIONADO: solo usar si ratio CYP11B2/CYP11B1 "
                    "en biopsia del adenoma es >10x confirmado por IHC."
                )
                c["blast_clasificacion"] = "ATENCION_CYP11B"
                revisados.append(c)
            else:
                revisados.append(c)
        return revisados

    # ─────────────────────────────────────────────────────────────
    #  MÉTODO PRINCIPAL
    # ─────────────────────────────────────────────────────────────

    def ejecutar(self, contexto_inmunologia: str = "", contexto_bioinfo: str = "") -> str:
        self.log("═" * 60)
        self.log("AGENTE 11 — RED TEAMER activado. Modo: validación mecánica.")
        self.log("Ningún candidato pasa sin verificación BLAST-P real.")
        self.log("═" * 60)

        tareas_director = tareas_como_prefijo(11)

        # ── 1. Cargar candidatos ─────────────────────────────────────
        candidatos = self._cargar_candidatos()
        if not candidatos:
            self.log("[CANDIDATOS] Sin candidatos encontrados — esperando outputs de Agentes 3/4/5")
            texto_vacio = (
                "## AGENTE 11 — Red Teamer\n"
                "Sin candidatos de epítopos encontrados en esta ejecución.\n"
                "Los Agentes 3, 4 y 5 deben ejecutarse primero para generar candidatos.\n"
            )
            self.guardar_resultado("seguridad_certificado", texto_vacio)
            return texto_vacio

        # ── 2. BLAST-P mecánico ──────────────────────────────────────
        self.log("[BLAST-P] Iniciando validación mecánica contra proteoma humano completo...")
        blast_resultados = self._validar_blast(candidatos)
        texto_blast = resumen_blast_para_ia(blast_resultados.get("blast_raw", []))

        # ── 3. Verificación CYP11B2/CYP11B1 ─────────────────────────
        aprobados_revisados = self._verificar_cyp11b_homologia(
            blast_resultados.get("aprobados", [])
        )
        condicionados_revisados = list(blast_resultados.get("condicionados", []))
        aprobados_finales = []
        for c in aprobados_revisados:
            clf = c.get("blast_clasificacion", "")
            if clf == "SEGURO":
                aprobados_finales.append(c)
            else:
                c["requiere_condicion_seguridad"] = True
                condicionados_revisados.append(c)
        candidatos_con_revision = aprobados_finales + condicionados_revisados

        # ── 4. Modelado SR-B1 / LNP ─────────────────────────────────
        self.log("[SR-B1] Modelando tropismo LNP y exposición zona fasciculata...")
        estrategias_lnp = analizar_todas_estrategias()
        texto_lnp = resumen_lnp_para_ia(estrategias_lnp)

        # Compatibilidad epítopo + LNP para candidatos aprobados
        compatibilidades = []
        for c in candidatos_con_revision[:10]:
            for estrategia in ["SR-B1_solo", "KCNJ5_mutant_nanobody", "SR-B1_mas_antiCYP11B2_fragmento"]:
                comp = verificar_compatibilidad_epitopo_lnp(c, estrategia)
                compatibilidades.append(comp)

        # ── 5. Construir Safety Certificate ─────────────────────────
        n_vetados      = len(blast_resultados.get("vetados", []))
        n_aprobados    = len(aprobados_finales)
        n_condicionados= len(condicionados_revisados)
        n_total        = len(candidatos)

        vetados_por_cortisol = [
            c for c in blast_resultados.get("vetados", [])
            if c.get("blast_clasificacion") == "VETO_CORTISOL"
        ]
        vetados_off_target = [
            c for c in blast_resultados.get("vetados", [])
            if c.get("blast_clasificacion") != "VETO_CORTISOL"
        ]

        # ── 6. Análisis IA ───────────────────────────────────────────
        prompt_seguridad = f"""
{tareas_director}

╔══════════════════════════════════════════════════════════════╗
║  AGENTE 11 — RED TEAM REPORT — {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}
╚══════════════════════════════════════════════════════════════╝

RESULTADOS DE VALIDACIÓN MECÁNICA:
Total candidatos evaluados: {n_total}
  🚨 VETADOS (RECHAZO IRREVOCABLE): {n_vetados}
     ├─ Por riesgo cortisol (CYP11B1/vía esteroidogénica): {len(vetados_por_cortisol)}
     └─ Por off-targets humanos graves: {len(vetados_off_target)}
  ⚠️  CONDICIONADOS: {n_condicionados}
  ✅ APROBADOS (provisionalmente): {n_aprobados}

CANDIDATOS VETADOS POR RIESGO CORTISOL:
{chr(10).join(f"  🚨 {c['secuencia']} (gen={c.get('gen','?')}) — {c.get('blast_detalle','')[:100]}" for c in vetados_por_cortisol) or "  Ninguno"}

CANDIDATOS VETADOS POR OFF-TARGETS:
{chr(10).join(f"  🚨 {c['secuencia']} (gen={c.get('gen','?')}) — {c.get('blast_clasificacion','')}" for c in vetados_off_target) or "  Ninguno"}

CANDIDATOS APROBADOS/CONDICIONADOS:
{chr(10).join(f"  ✅ {c['secuencia']} (gen={c.get('gen','?')}, neo={c.get('es_neoantigen',False)}) — {c.get('blast_clasificacion','')}" for c in candidatos_con_revision[:10]) or "  Sin candidatos aprobados"}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ANÁLISIS BLAST-P vs PROTEOMA HUMANO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{texto_blast}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MODELO SR-B1 / TROPISMO LNP
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{texto_lnp}

COMPATIBILIDADES EPÍTOPO + ESTRATEGIA LNP:
{chr(10).join(f"  {c.get('epitopo','')} + {c.get('estrategia_lnp','')}: {c.get('veredicto_final','')} — {c.get('razon','')[:100]}" for c in compatibilidades[:12])}

CONTEXTO DE OTROS AGENTES:
{contexto_inmunologia[:2000] if contexto_inmunologia else "[Ver resultados previos]"}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ANÁLISIS RED TEAM REQUERIDO:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. DICTAMEN DE SEGURIDAD FORMAL:
   Para CADA candidato aprobado: ¿qué condiciones debe cumplir antes de síntesis?
   Para CADA candidato vetado: explica exactamente el mecanismo de daño potencial.

2. EL PROBLEMA CYP11B2/CYP11B1 (93% homología):
   - ¿Cuál es el riesgo REAL de un epítopo de CYP11B2 para el paciente?
   - ¿En qué condiciones (ratio de expresión, dosis, monitoreo) podría usarse con seguridad?
   - ¿Qué experimentos en H295R confirmarían selectividad antes de ir a humanos?

3. ESTRATEGIA LNP RECOMENDADA:
   Basado en el análisis SR-B1, ¿cuál es el mecanismo de delivery más seguro?
   ¿Qué datos adicionales necesitamos antes de ir a modelo animal?

4. PROTOCOLO DE REVERSIBILIDAD:
   Si la vacuna causa adrenalitis autoinmune en el paciente:
   - ¿Cómo se detecta temprano? (biomarcadores, timing)
   - ¿Cómo se detiene? (protocolo específico paso a paso)
   - ¿Con qué fármacos y en qué dosis se estabiliza al paciente?

5. SAFETY CERTIFICATE FINAL:
   Emite un certificado formal con:
   ✅ CANDIDATOS APROBADOS (con condiciones)
   ⚠️  CANDIDATOS CONDICIONADOS (con requisitos)
   🚨 CANDIDATOS RECHAZADOS (con razón irrevocable)

   Firma el certificado como Red Teamer indicando la fecha y los datos mecánicos usados.

6. PARA EL AGENTE 8:
   Lista de los 3 epítopos más seguros Y más efectivos que el Agent 8 PUEDE incluir
   en el Blueprint. Si no hay ninguno seguro, decirlo explícitamente.
"""

        self.log("Generando dictamen de seguridad con razonamiento extendido...")
        certificado_ia = self.pensar(prompt_seguridad, SYSTEM_PROMPT, usar_thinking=True)

        # ── 7. Construir output final ────────────────────────────────
        resultado = f"""
# SAFETY CERTIFICATE — CONN-CURE Red Team
*Emitido: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*Validación: BLAST-P mecánico + Modelo SR-B1 cuantitativo*

## RESUMEN EJECUTIVO DE SEGURIDAD

| Candidatos evaluados | Vetados (irrevocable) | Condicionados | Aprobados |
|---|---|---|---|
| {n_total} | {n_vetados} 🚨 | {n_condicionados} ⚠️ | {n_aprobados} ✅ |

**VETO POR CORTISOL**: {len(vetados_por_cortisol)} candidato(s) rechazados por riesgo de daño a zona fasciculata.
**CANDIDATOS QUE PASAN**: Solo los {n_aprobados} aprobados y {n_condicionados} condicionados (con requisitos) pueden aparecer en el Blueprint del Agent 8.

---

{texto_blast}

---

{texto_lnp}

---

## DICTAMEN COMPLETO DEL RED TEAMER

{certificado_ia}
"""

        self.guardar_resultado("seguridad_certificado", resultado)
        self.guardar_resultado("seguridad_candidatos_aprobados", aprobados_finales)
        self.guardar_resultado("seguridad_candidatos_condicionados", condicionados_revisados)
        self.guardar_resultado("seguridad_blast_raw", blast_resultados.get("blast_raw", []))
        self.guardar_resultado("seguridad_candidatos_vetados",
                               blast_resultados.get("vetados", []))
        self.guardar_resultado("seguridad_lnp_analisis", estrategias_lnp)

        # Hallazgo crítico
        if n_vetados > 0:
            self.agregar_hallazgo({
                "tipo":           "SEGURIDAD_CRITICA",
                "descripcion":    f"RED TEAM: {n_vetados} candidatos VETADOS por riesgo de cortisol/autoinmunidad",
                "evidencia":      f"BLAST-P mecánico vs proteoma humano completo | {len(vetados_por_cortisol)} vetos por CYP11B1",
                "accion_sugerida": "Agent 8 SOLO puede usar aprobados; condicionados requieren requisitos explicitos antes del blueprint",
            })
        self.agregar_hallazgo({
            "tipo":           "SEGURIDAD",
            "descripcion":    f"Safety Certificate emitido: {n_aprobados} aprobados, {n_condicionados} condicionados",
            "evidencia":      f"BLAST-P + SR-B1 model | Estrategia LNP recomendada: KCNJ5-nanobody o intratumoral",
            "accion_sugerida": "Validar aprobados y resolver condicionados con H295R/BLAST antes de sintesis",
        })

        self.log(f"[CERTIFICADO] Emitido: {n_aprobados} aprobados | {n_condicionados} condicionados | {n_vetados} vetados")
        self.log("═" * 60)
        return resultado
