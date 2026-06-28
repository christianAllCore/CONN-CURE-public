"""Agente 16 — Datos Reales (PHASE 2, opt-in).

Capacidad NUEVA y ADITIVA para el pipeline legacy: trae DATOS REALES (no sintéticos) y los deja
como hallazgos verificables. Reutiliza los adaptadores reales del proyecto:
  - chembl_real_adapter: selectividad medida CYP11B2 (aldosterona) vs CYP11B1 (cortisol) desde ChEMBL.
  - geo_real_adapter: catálogo real de datasets públicos APA/adrenal desde NCBI GEO.

Es OPT-IN: el ciclo por defecto de main.py NO lo corre salvo que se active
`CONN_ENABLE_REAL_DATA_AGENT=1` (o se invoque `--agente 16`). Determinista, sin llamadas a LLM,
sin gasto de tokens. Si no hay red, degrada honestamente a REAL_INPUT_MISSING sin romper el ciclo.

HONESTIDAD (reglas duras): IC50/metadatos reales = `DATASET_SUPPORTED`, por encima de LEVEL_0
sintético, pero NO es seguridad, NO es eficacia, NO es presentación natural, NO es cura.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from agents.base_agent import BaseAgent

# PA_GUI root = multiagente_conn/agents/agent16_real_data.py -> parents[2]
_PA_GUI_ROOT = Path(__file__).resolve().parents[2]
if str(_PA_GUI_ROOT) not in sys.path:
    sys.path.insert(0, str(_PA_GUI_ROOT))

_REAL_OUT = _PA_GUI_ROOT / "research_workflows" / "reports" / "apa_discovery_factory" / "real_inputs"


class AgenteDatosReales(BaseAgent):
    """Trae datos reales (ChEMBL + GEO) y los registra como hallazgos DATASET_SUPPORTED."""

    def __init__(self):
        super().__init__(
            nombre="Agente 16 — Datos Reales (ChEMBL + GEO)",
            especialidad="Bioactividad medida CYP11B2/CYP11B1 · Datasets reales APA/adrenal",
            icono="🧪",
        )
        self.agent_id = 16

    def _run_chembl(self) -> dict:
        from branches.molecular_concept_constructor import chembl_real_adapter as chem
        return chem.run(_REAL_OUT, use_cache=False)

    def _run_geo(self) -> dict:
        from branches.molecular_concept_constructor import geo_real_adapter as geo
        return geo.run(_REAL_OUT, retmax=80)

    def ejecutar(self) -> str:
        partes: list[str] = ["# Agente 16 — Datos Reales (PHASE 2)\n"]

        # ---- ChEMBL: selectividad real CYP11B2 vs CYP11B1 ----
        try:
            self.log("ChEMBL: descargando IC50 reales CYP11B2/CYP11B1...")
            cm = self._run_chembl()
            counts = cm.get("counts", {})
            top = cm.get("top5_with_selectivity", [])
            partes.append(
                "## Selectividad molecular REAL (ChEMBL)\n"
                f"- moléculas con IC50 real CYP11B2: {counts.get('cyp11b2_molecules', '?')}\n"
                f"- con selectividad real (ambos targets): {counts.get('rows_with_counter_target', '?')}\n"
                f"- truth_level: {cm.get('truth_level', 'DATASET_SUPPORTED_REAL_CHEMBL')}\n"
            )
            for r in top[:3]:
                partes.append(
                    f"  · {r['candidate_id']}: CYP11B2 IC50={r['cyp11b2_ic50_nM_median']} nM, "
                    f"sel(B1/B2)={r['selectivity_b1_over_b2']}"
                )
                self.agregar_hallazgo({
                    "tipo": "molecula_selectividad_real",
                    "resumen": f"{r['candidate_id']} sel CYP11B1/CYP11B2={r['selectivity_b1_over_b2']}",
                    "fuente": "ChEMBL REST (IC50 medido)",
                    "truth_level": "DATASET_SUPPORTED_REAL_CHEMBL",
                    "advertencia": "in-vitro != seguridad/eficacia; compuesto conocido = benchmark, no descubrimiento",
                })
        except Exception as exc:  # noqa: BLE001 - degrade honestly, never break the cycle
            partes.append(f"## ChEMBL: REAL_INPUT_MISSING — {type(exc).__name__}: {exc}")

        # ---- GEO: catálogo real de datasets APA/adrenal ----
        try:
            self.log("GEO: buscando datasets reales APA/adrenal en NCBI...")
            gm = self._run_geo()
            gc = gm.get("counts", {})
            partes.append(
                "\n## Datasets REALES APA/adrenal (NCBI GEO)\n"
                f"- datasets catalogados: {gc.get('catalog_rows', '?')} "
                f"(con gen-driver: {gc.get('with_driver_gene', '?')})\n"
                f"- NCBI_API_KEY: {gm.get('ncbi_api_key', '?')} | truth_level: {gm.get('truth_level', '?')}\n"
            )
            for r in gm.get("top5", [])[:4]:
                partes.append(
                    f"  · {r['gse_accession']} (n={r['n_samples']}, genes={r['mutation_genes_found'] or '-'}): "
                    f"{r['title'][:80]}"
                )
                self.agregar_hallazgo({
                    "tipo": "dataset_real_apa",
                    "resumen": f"{r['gse_accession']} n={r['n_samples']} genes={r['mutation_genes_found']}",
                    "fuente": "NCBI GEO eutils (metadatos reales)",
                    "truth_level": "DATASET_CATALOG_REAL_GEO",
                    "advertencia": "metadato real, no matriz ni datos de paciente; siguiente paso: bajar matriz+labels",
                })
        except Exception as exc:  # noqa: BLE001
            partes.append(f"## GEO: REAL_INPUT_MISSING — {type(exc).__name__}: {exc}")

        partes.append(
            "\n## Límite honesto\nDatos reales = DATASET_SUPPORTED (sobre LEVEL_0 sintético), "
            "pero NO seguridad, NO eficacia, NO presentación natural, NO cura. Siguiente gate: "
            "bajar matriz real (ej. GSE48303 etiquetada por mutación) + validación wet-lab."
        )

        texto = "\n".join(partes)
        try:
            self.guardar_resultado("agente16_datos_reales.md", texto)
        except Exception:  # noqa: BLE001 - saving is best-effort
            pass
        return texto


if __name__ == "__main__":
    print(AgenteDatosReales().ejecutar())
