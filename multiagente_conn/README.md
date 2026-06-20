# CONN-CURE legacy multi-agent core

**English-first summary below.**

---

## Espanol

`multiagente_conn/` contiene el nucleo historico del pipeline multi-agente de
CONN-CURE. Esta carpeta se conserva por reproducibilidad y trazabilidad: genera,
filtra y registra hipotesis in-silico sobre APA usando literatura, datos publicos
GEO/ClinVar/UniProt/IEDB y herramientas bioinformaticas locales.

Estado actual:

- Carpeta protegida: no cambiar comportamiento por defecto sin una ruta opt-in.
- Salida esperada: hipotesis computacionales para revision experta.
- Limite obligatorio: no establece seguridad biologica ni evidencia experimental.
- Uso recomendado: ejecutar desde la GUI principal o desde `main.py` cuando se
  necesite reproducir un ciclo legacy.

### Como funciona

```text
Agentes IA especializados:
  Agente 1 - Literatura
  Agente 2 - Genomica
  Agente 3 - ARNm / payloads conceptuales
  Agente 4 - Inmunologia y epitopos
  Agente 5 - Bioinformatica
  Agente 6 - Ensayos / regulatorio
  Agente 7 - Farmacologia
  Agente 8 - Sintesis y roadmap
  Agente Genomico - Analisis de datasets publicos
```

### Instalacion local

```bash
pip install -r requirements.txt
python main.py
```

Configura claves solo mediante archivos locales o variables de entorno. No
commitear credenciales.

### Como contribuir

- Bioinformatica: revisar parsers, datasets y reproducibilidad.
- Inmunologia/MS: revisar si las hipotesis peptide-HLA tienen evidencia de
  presentacion natural.
- Patologia/adrenal: revisar ventanas APA vs adrenal normal y preguntas IHC.
- Desarrollo: agregar tests, logs y controles opt-in sin alterar defaults.

---

## English

`multiagente_conn/` is the historical multi-agent core of CONN-CURE. It is kept
for reproducibility and traceability: it generates, filters and records in-silico
APA hypotheses from literature, public GEO/ClinVar/UniProt/IEDB data and local
bioinformatics tools.

Current status:

- Protected folder: do not change default behavior without an opt-in path.
- Expected output: computational hypotheses for expert review.
- Mandatory limit: it does not establish biological safety or experimental
  evidence.
- Recommended use: run through the main GUI or `main.py` when reproducing a
  legacy cycle.

### How it works

```text
Specialized AI agents:
  Agent 1 - Literature
  Agent 2 - Genomics
  Agent 3 - mRNA / conceptual payloads
  Agent 4 - Immunology and epitopes
  Agent 5 - Bioinformatics
  Agent 6 - Trials / regulatory scan
  Agent 7 - Pharmacology
  Agent 8 - Synthesis and roadmap
  Genomic agent - Public dataset analysis
```

### Local run

```bash
pip install -r requirements.txt
python main.py
```

Configure keys only through local files or environment variables. Do not commit
credentials.

### Contributing

- Bioinformatics: review parsers, datasets and reproducibility.
- Immunology/MS: review whether peptide-HLA hypotheses have natural-presentation
  evidence.
- Pathology/adrenal biology: review APA vs normal-adrenal windows and IHC
  questions.
- Development: add tests, logs and opt-in controls without altering defaults.

## License

Apache-2.0 at the repository root.
