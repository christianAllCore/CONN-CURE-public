# MANIFEST — Rama Teranóstica + datos reales (auditable)

> Inventario de módulos ejecutables, comandos, entradas/salidas, red y fuente.
> Todo es in silico, hypothesis-generating. GREEN = pasó filtros computacionales,
> NO lab-ready ni validado. No se toca `multiagente_conn/` ni secretos.

## Comandos (interfaces re-ejecutables)
| Comando | Función | Entrada | Salida | Red | Fuente |
|---|---|---|---|---|---|
| `python -m branches.theranostics.fetch_gtex` | Seguridad tejido sano (whole-body) | GTEx GCT (cache `data/`) | `examples/real_targets.csv` | sí (opt-in) | GTEx v8 |
| `python -m branches.theranostics.fetch_uniprot` | Localización subcelular (surfaceome) | genes de la base | `real_targets.csv` (subcelular) | sí | UniProt REST |
| `python -m branches.theranostics.geo_apa` | APA vs ZG/ZF + diferencial | GSE64957 + GPL10739 (cache) | `real_targets.csv` (apa/normal/fold) + `apa_geo_GSE64957.csv` | sí | GEO GSE64957 |
| `python -m branches.theranostics.import_apa <csv>` | Cargar otro dataset APA | CSV usuario / `--geo GSE` | `real_targets.csv` (apa) | `--geo` sí | GEO/propio |
| `python -m branches.theranostics.tune [...]` | Umbrales/estrictez safety | flags | `config.json` | no | — |
| `python -m branches.theranostics.report` | Regenerar cartera | `real_targets.csv` + ligandos | `reports/*.json/.csv/.html` | no | local |
| `IP_REGISTROS/_TOOLS/risk_calibration/composite_scorer.py` | Composite peptide-HLA | CSVs dim 1-4 (results/) | composite_wetlab CSV | no | local |
| `python -m dynamic_map.status_builder` | Reconstruir mapa | reports de ramas | `dynamic_status.json` | no | local |

## Módulos del motor (branches/theranostics/)
- `data_sources.py` — manifiesto de atlas/herramientas/APIs (metadata, sin descarga).
- `target_discovery.py` — surfaceome (excluye membranas intracelulares) + niveles + flags.
- `ligand_finder.py` — ligando + modalidad + radio-marcaje + `evidence_class`.
- `safety.py` — gates: ventana DIFERENCIAL (APA vs max(ZG,ZF)) / cortisol / vital / superficie.
- `scorer.py` — sub-scores + modalidad (imaging/delivery/silencing/ablation) + readiness.
- `report.py` — orquesta + reportes + `build_branch_status` + "Qué falta" dinámico (ES).
- `atlas_importer.py` — HPA/GTEx export → columnas del motor; `ENDPOINTS`; `fetch(opt-in)`.
- `fetch_gtex.py` / `fetch_uniprot.py` / `geo_apa.py` / `import_apa.py` — ingestores de datos reales.
- `tune.py` / `config.py` / `config.json` — config tunable (default ESTRICTO: medium vital/adrenal → RED).
- `examples/` — sintéticos + semilla literatura + `apa_geo_GSE64957.csv` (real, con provenance).

## Peptide-HLA (rama base, NO en este motor)
Los pasos computacionales son el PIPELINE BASE (MHCflurry, NetMHCpan, NetCHOP/TAP,
BLAST, IEDB, AlphaFold pMHC) en `multiagente_conn/` (PROTEGIDO) + Risk Calibration.
Se corren con 'INICIAR CONTINUO'. `branches/peptide_hla/presentation_gate.py` aplica
la política: GREEN solo con MS directa; predictores → AMBER (feedback Arie Admon).

## Estado honesto (datos reales GTEx+UniProt+GSE64957)
0 candidatos PRIMARY. MC2R = mejor hipótesis de IMAGEN (no lab-ready). CACNA1D RED
(sin ventana vs ZG/ZF). CYP11B2 firma fuerte pero intracelular + cortisol → silencing.
CXCR4 comparador diagnóstico. GIPR/HTR4/LHCGR subtype-specific. Peptide-HLA AMBER
hasta inmunopeptidómica MS. El valor del sistema HOY es descartar falsos positivos.

## Verificación
`pytest tests -q` (37 OK) · `compileall -q branches dynamic_map gui tests` · smoke `OK 8`.
