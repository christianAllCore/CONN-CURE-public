# CONN-CURE — Sistema Multi-Agente para la Cura del Síndrome de Conn

**[English version below]**

---

## 🇪🇸 Español

### ¿Qué es este proyecto?

CONN-CURE es un sistema de investigación científica autónoma basado en 8 agentes de inteligencia artificial que trabajan en paralelo para diseñar una cura para el **Adenoma Productor de Aldosterona (APA)** — la causa más común del Síndrome de Conn (hiperaldosteronismo primario).

El sistema analiza literatura científica, datasets genómicos públicos y bases de datos bioinformáticas para diseñar una **vacuna mRNA terapéutica** capaz de eliminar el tumor sin cirugía.

### Estado actual

- **Fase:** 2/6 — Hipótesis sólidas identificadas
- **Hallazgos acumulados:** 35+
- **Estrategia principal:** Vacuna ARNm multi-epítopo (KCNJ5-G151R + CYP11B2) + Baxdrostat + Pembrolizumab
- **Ciclos completados:** 7+

### ¿Cómo funciona?

```
8 Agentes IA especializados:
  Agente 1 — Literatura (PubMed, bioRxiv, Europe PMC)
  Agente 2 — Genómica (UniProt, OpenTargets, gnomAD)
  Agente 3 — Diseño ARNm in silico
  Agente 4 — Inmunología y predicción de epítopos
  Agente 5 — Bioinformática (AlphaFold, GEO datasets, IEDB)
  Agente 6 — Ensayos clínicos (ClinicalTrials.gov)
  Agente 7 — Farmacología y drug repurposing (ChEMBL)
  Agente 8 — Director de investigación y síntesis
  
  + Agente Genómico — Análisis de datasets GEO reales (NUEVO)
```

### Datos genómicos utilizados

| Dataset | Descripción | Estado |
|---|---|---|
| GEO GSE60042 | Transcriptoma APA humano | Consultado |
| GEO GSE90745 | Single-cell RNA-seq adrenal | Consultado |
| GEO GSE153380 | Perfil molecular hiperaldosteronismo | Consultado |
| TCGA-ACC | Atlas genómico tumores adrenales | Integrado |
| ClinVar | Variantes KCNJ5, CACNA1D, ATP1A1 | Integrado |

### Cómo instalar y ejecutar

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/conn-cure.git
cd conn-cure/multiagente_conn

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar API key
# Edita config.py → ANTHROPIC_API_KEY = "tu-clave-aqui"

# 4. Ejecutar un ciclo
python main.py

# 5. Modo continuo (corre cada 4 horas indefinidamente)
python main.py --continuo
```

### Cómo contribuir

1. **Científicos/médicos:** Revisa [SCIENCE.md](SCIENCE.md) para las hipótesis actuales y preguntas abiertas
2. **Desarrolladores:** Puedes mejorar cualquier agente en `agents/` o añadir nuevas fuentes en `tools/`
3. **Investigadores con acceso a laboratorio:** Necesitamos validación in vitro en línea celular NCI-H295R
4. **Cualquier persona:** Reporta datasets relevantes de GEO, abre issues con sugerencias

### Licencia

MIT License — Ciencia abierta. Comparte, usa, mejora.

### Contacto

Proyecto iniciado por: Alejandro Zamudio  
Email: ale.zam.flo@gmail.com

---

## 🇺🇸 English

### What is this project?

CONN-CURE is an autonomous scientific research system built on 8 specialized AI agents working together to design a cure for **Aldosterone-Producing Adenoma (APA)** — the most common cause of Conn's Syndrome (primary aldosteronism / primary hyperaldosteronism).

The system analyzes scientific literature, public genomic datasets, and bioinformatics databases to design a **therapeutic mRNA vaccine** capable of eliminating the tumor without surgery.

### Current status

- **Phase:** 2/6 — Solid hypotheses identified
- **Accumulated findings:** 35+
- **Primary strategy:** Multi-epitope mRNA vaccine (KCNJ5-G151R + CYP11B2) + Baxdrostat + Pembrolizumab
- **Completed cycles:** 7+

### The science in one paragraph

Approximately 40% of aldosterone-producing adenomas carry a somatic KCNJ5 G151R mutation that disrupts the potassium channel selectivity filter, causing uncontrolled aldosterone hypersecretion. This mutation creates a tumor-specific neoantigen that, when presented to the immune system via an mRNA vaccine using the same technology as COVID-19 vaccines, could train cytotoxic T cells (CTLs) to eliminate the tumor cells. Combined with Baxdrostat (a selective CYP11B2 inhibitor) and Pembrolizumab (anti-PD-1 immunotherapy), this triple approach could offer a surgery-free cure for Conn's Syndrome.

### How to run

```bash
pip install -r requirements.txt
# Edit config.py → set ANTHROPIC_API_KEY
python main.py --continuo
```

### How to contribute

| Your background | How you can help |
|---|---|
| Molecular biologist | Validate epitopes in NCI-H295R cell line |
| Bioinformatician | Improve genomic dataset analysis, add new data sources |
| Clinician | Review scientific hypotheses in SCIENCE.md, flag clinical errors |
| Developer | Improve agents, add APIs, fix bugs |
| Anyone | Share relevant GEO datasets, open issues with suggestions |

### Why this matters

Primary aldosteronism affects **5-10% of hypertensive patients** (over 100 million people globally). Current treatment is surgery (adrenalectomy) or lifelong medication. No vaccine or immunotherapy has been tested for this indication. This project explores whether AI-accelerated drug discovery can bridge the gap from computational hypothesis to clinical candidate.

### License

MIT License — Open science for everyone.

### Dashboard

Open [dashboard/index.html](dashboard/index.html) in your browser to see real-time research progress without needing a server.

---

## 📁 Repository Structure

```
multiagente_conn/
├── agents/              # 8 specialized AI research agents + genomic agent
├── modules/             # Core modules: memory, query diversifier, vaccine designer
├── tools/               # API integrations: PubMed, GEO, IEDB, AlphaFold, ChEMBL
├── results/
│   ├── sesiones/        # Per-cycle state JSON files
│   ├── genomics/        # Real genomic analysis results
│   ├── vaccine_candidates/ # mRNA vaccine design candidates with scores
│   ├── memoria/         # Persistent memory across cycles
│   └── exports/         # BibTeX, methods section, CSV exports
├── dashboard/           # Static HTML dashboard (no server needed)
├── docs/                # Scientific rationale and roadmap
├── SCIENCE.md           # Current hypotheses for collaborators
├── AUDITORIA.md         # Full system audit (pre-modification snapshot)
└── config.py            # API keys and system configuration
```
