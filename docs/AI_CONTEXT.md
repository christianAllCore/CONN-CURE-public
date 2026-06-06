# AI_CONTEXT.md — Resumen estable del proyecto CONN-CURE

> Este archivo cambia poco. Es la "arquitectura permanente" del sistema.
> Para "dónde te quedaste", ver `AI_CURRENT_TASK.md`.
> Para "qué se hizo ayer/anteayer", ver `AI_HANDOFF.md`.

---

## Objetivo del sistema

Identificar candidatos péptido-HLA en aldosterone-producing adenoma
(APA), usando un pipeline computacional multi-agente sobre mutaciones
somáticas conductoras (driver mutations) reportadas en literatura.

**Naturaleza del proyecto**: hypothesis-generating in silico framework,
NO terapéutico. Output destinado a outreach científico para validación
experimental por terceros (immunopeptidomics labs).

---

## Arquitectura general

```
┌─────────────────────────────────────────────────────────────┐
│  ETAPA 0 — Setup (configuración del pipeline)               │
├─────────────────────────────────────────────────────────────┤
│  ETAPA 1 — Descubrimiento computacional                     │
│    Input: 22 mutaciones APA (KCNJ5, CACNA1D, ATP1A1, ATP2B3)│
│    ↓                                                         │
│    Generación 9-mer → ~660 péptidos candidatos              │
│    ↓                                                         │
│    Cascada de 14 herramientas:                              │
│      Binding (MHCflurry + NetMHCpan)                        │
│      Procesamiento (NetCHOP, TAP)                           │
│      Seguridad (BLAST, CYP11B1, panel steroidogénico)       │
│      Evidencia previa (IEDB, HLA Ligand Atlas)              │
│      Cobertura (LATAM frequencies)                          │
│      Categorización (Tier 1/2/3, subtype)                   │
│      Estructural (AlphaFold pMHC)                           │
│    ↓                                                         │
│    Composite Score → Cocktail final 4 péptidos              │
├─────────────────────────────────────────────────────────────┤
│  ETAPA 2 — Análisis y priorización                          │
│    Atlas Molecular (visualización)                          │
│    Validación 3D (AlphaFold reports)                        │
│    Risk Calibration:                                         │
│      Dim 1 — IEDB ligand cross-check                        │
│      Dim 2 — Stability proxy (IC50 + anchors + hidrofób.)   │
│      Dim 3 — Immunogenicity (Calis 2013)                    │
│      Dim 4 — Anchor position scoring                        │
│      → Presentation Score (0-50) + Immunogenicity (0-50)    │
│      → Composite Wet-lab Feasibility (0-100)                │
├─────────────────────────────────────────────────────────────┤
│  ETAPA 3 — Outreach científico                              │
│    Expert Feedback Tracker (JSON-based)                     │
│    Biological Models Matrix                                  │
│    Experimental Roadmap                                      │
│    Emails listos para envío (templates A/B segmentados)     │
├─────────────────────────────────────────────────────────────┤
│  ETAPA 4 — Trazabilidad IP                                  │
│    OpenTimestamps blockchain (Notario GUI + CLI)            │
│    Notarización física (PTO-2042 / SENADI / USPTO)          │
└─────────────────────────────────────────────────────────────┘
```

---

## Stack técnico real

| Capa | Tecnología | Notas |
|---|---|---|
| Lenguaje | Python 3.10 | Windows |
| GUI | Tkinter | `gui/` |
| Imagen | Pillow 9.5 | para Tour visual + diagramas |
| PDFs | reportlab | para briefs/abstracts |
| Pipeline core | multi-agente custom Python | `multiagente_conn/` — NO TOCAR |
| Predictores | MHCflurry 2.x, NetMHCpan 4.1 | Cross-validation obligatoria |
| Estructural | AlphaFold Server (web) | Outputs `.cif` archivados |
| Cross-check | IEDB REST `query-api.iedb.org` | Sin auth, rate-limit cortesía |
| Timestamps | opentimestamps-client + wrapper SSL | Wrapper en `_TOOLS/ots_manager/ots_wrap.py` |

---

## Estado actual del pipeline (cocktail v2)

| # | Peptide | Gen-Mut | HLA | Composite | Categoría |
|---|---|---|---|---|---|
| 🥇 | FLAMAVDNL | CACNA1D-I750M | A\*02:01 | 67.6 | MEDIUM-HIGH |
| 🥈 | GVLSGEFLK | CACNA1D-S410L | A\*03:01 | 64.4 | MEDIUM-HIGH |
| 🥉 | RWIGAILCF | ATP1A1-L104R | A\*24:02 | 55.4 | MEDIUM-HIGH |
| ... | (5 más) | ... | ... | ... | MEDIUM |

LATAM coverage estimada del cocktail oficial: **~62%**.
Score global del proyecto (StatusStrip): **97.5/100**.

---

## Estructura del repo (PA_GUI/)

```
PA_GUI/
├── AGENTS.md                ← Reglas universales para cualquier IA
├── CLAUDE.md                ← Reglas extra para Claude (importa AGENTS)
├── INICIAR_GUI.bat          ← Lanzar GUI
├── CONN_CURE_GUI.py         ← Entrypoint
├── docs/
│   ├── AI_CONTEXT.md        ← Este archivo (estable)
│   ├── AI_CURRENT_TASK.md   ← Dónde te quedaste (volátil)
│   ├── AI_HANDOFF.md        ← Bitácora entre sesiones
│   └── AI_DECISIONS.md      ← Decisiones operativas cristalizadas
├── gui/                     ← MODIFICABLE
│   ├── main_window.py       ← Notebook + 7 etapas
│   ├── stages_panel.py      ← Dashboard de flujo
│   ├── etapa_wrapper.py     ← Contenedor de etapa (header + info + sub-nb)
│   ├── breadcrumb_bar.py    ← "Estás en: …"
│   ├── status_strip.py      ← Score · Ciclo · Tendencia · Fase
│   ├── risk_calibration_panel.py
│   ├── timestamps_panel.py
│   ├── experts_panel.py     ← Tracker + Models + Roadmap
│   ├── discovery_explainer_panel.py  ← Tour visual + ASCII + prompt
│   ├── molecular_atlas_panel.py
│   ├── outreach_panel.py
│   ├── i18n.py              ← ES/EN (TODO string user-visible)
│   └── ...
├── assets/
│   └── diagrams/            ← pipeline_diagram.png (Tour visual)
└── multiagente_conn/        ← NO TOCAR — pipeline core
    ├── tools/
    ├── results/
    │   ├── estado_global.json   ← StatusStrip lee de aquí
    │   ├── reportes/
    │   └── ...
    └── inputs_expanded/
```

---

## Estructura del repo hermano (IP_REGISTROS/)

```
IP_REGISTROS/
├── README_PROYECTO_ESTADO.md
├── 01_IP_LEGAL/                ← Inmutable (registros firmados)
├── 02_CONFIDENCIAL_TRADE_SECRET/
│   └── DATOS_TECNICOS_FOLD/    ← CIFs AlphaFold + tabla candidate-level
├── 04_OUTREACH_CIENTIFICO/
│   ├── _GENERIC_ATTACHMENTS/   ← BRIEF + ABSTRACT genéricos
│   ├── _LISTOS_PARA_ENVIAR/    ← 10 emails .txt
│   ├── _TRACKER/
│   │   └── expert_feedback.json
│   ├── PURCELL/
│   └── GOMEZ_SANCHEZ/
└── _TOOLS/
    ├── ots_manager/            ← OpenTimestamps CLI + wrapper SSL
    └── risk_calibration/       ← Módulos dim 1-4 + composite + anchor opt
```

---

## Reglas que ya están cristalizadas

Detalles completos en `AI_DECISIONS.md`. Resumen rápido:

1. **NO TOCAR multiagente_conn/**. Solo opt-in via env vars.
2. **Outreach referrals**: solo nombrar al referrer directo (Grim → Gomez-Sanchez).
   Otros expertos consultados: anónimos.
3. **Tono email**: incertidumbre ("I am uncertain whether..."), NUNCA preguntas directas.
4. **Anchor optimization**: solo columna comparativa, NUNCA reemplaza al nativo.
5. **Presentation vs Immunogenicity**: rutas separadas en composite.
6. **Risk framing**: "fallar menos tontamente", NO "no fallar". Tasa objetivo 30-50%, NO 100%.
7. **No mandar STRUCTURAL_ANNEX en primer contacto** — solo en segunda interacción si piden detalle.
8. **Cuando un experto adrenal escéptico responde** (Gomez-Sanchez 2026-06-04):
   agradecer + reconocer + cerrar, NO defender.
