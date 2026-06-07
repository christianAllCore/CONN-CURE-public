"""Registro metadata-only de fuentes y herramientas para la rama Teranóstica.

Esto NO descarga nada ni guarda credenciales. Solo documenta, de forma
programática, QUÉ se necesita para correr la rama con datos reales y para
qué sirve cada recurso. La rama funciona offline con CSV sintéticos/locales;
estas fuentes son opt-in cuando el usuario decida importar datos reales.

Naturaleza del proyecto: hypothesis-generating in silico. Nada aquí afirma
presentación/eficacia biológica ni genera protocolos/dosis accionables.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class DataSource:
    key: str
    name: str
    provides: str            # qué aporta a la rama
    used_for: str            # en qué paso del flujo
    access: str              # "public_web" | "rest_api" | "local_tool" | "manual_download"
    needs_key: bool          # si requiere API key (en .env, nunca en código)
    url: str


# --- Atlas de expresión: blanco APA vs tejido sano (descubrimiento + safety) ---
EXPRESSION_ATLASES: tuple[DataSource, ...] = (
    DataSource(
        "human_protein_atlas", "Human Protein Atlas (HPA)",
        "Expresión proteína/mRNA + localización subcelular en tejidos sanos.",
        "Surfaceome + safety vs tejido sano crítico.",
        "public_web", False, "https://www.proteinatlas.org/",
    ),
    DataSource(
        "gtex", "GTEx",
        "Expresión génica (RNA-seq) en tejidos humanos normales.",
        "Safety off-target (corazón, riñón, hígado, SNC, suprarrenal normal).",
        "public_web", False, "https://gtexportal.org/",
    ),
    DataSource(
        "expression_atlas", "EMBL-EBI Expression Atlas",
        "Expresión integrada RNA-seq/microarray por tejido y condición.",
        "Comparar enriquecimiento APA vs normal.",
        "rest_api", False, "https://www.ebi.ac.uk/gxa/",
    ),
    DataSource(
        "uniprot", "UniProt",
        "Localización subcelular, topología de membrana, anotación funcional.",
        "Filtro surfaceome (¿el blanco es de superficie/accesible?).",
        "rest_api", False, "https://www.uniprot.org/",
    ),
    DataSource(
        "cspa", "Cell Surface Protein Atlas",
        "Catálogo de proteínas de superficie validadas por MS.",
        "Confirmar accesibilidad extracelular del blanco.",
        "manual_download", False, "https://wlab.ethz.ch/cspa/",
    ),
)

# --- Ligandos / moléculas que se unen al blanco (la "llave") ---
LIGAND_SOURCES: tuple[DataSource, ...] = (
    DataSource(
        "bindingdb", "BindingDB",
        "Afinidades medidas blanco-ligando.",
        "Buscar ligandos conocidos del blanco.",
        "public_web", False, "https://www.bindingdb.org/",
    ),
    DataSource(
        "chembl", "ChEMBL",
        "Bioactividades y moléculas pequeñas anotadas.",
        "Ligandos conocidos / ligandability.",
        "rest_api", False, "https://www.ebi.ac.uk/chembl/",
    ),
    DataSource(
        "pubchem", "PubChem",
        "Propiedades químicas de compuestos.",
        "Caracterizar ligandos candidatos.",
        "rest_api", False, "https://pubchem.ncbi.nlm.nih.gov/",
    ),
    DataSource(
        "pdb", "RCSB PDB (ligandos)",
        "Estructuras complejo proteína-ligando resueltas.",
        "Plantillas estructurales de unión.",
        "rest_api", False, "https://www.rcsb.org/",
    ),
    DataSource(
        "guide_to_pharmacology", "IUPHAR/BPS Guide to Pharmacology",
        "Receptores y sus ligandos farmacológicos.",
        "Ligandos para receptores de superficie.",
        "public_web", False, "https://www.guidetopharmacology.org/",
    ),
)

# --- Herramientas estructurales (acoplamiento blanco-ligando/isótopo) ---
STRUCTURAL_TOOLS: tuple[DataSource, ...] = (
    DataSource(
        "alphafold3", "AlphaFold 3 / AlphaFold Server",
        "Predice complejos proteína + ligando no proteico / iones.",
        "Factibilidad estructural blanco-ligando (no reemplaza wet-lab).",
        "public_web", False, "https://alphafoldserver.com/",
    ),
    DataSource(
        "boltz", "Boltz-1 / Boltz-2",
        "Predicción de estructura/complejos open-source.",
        "Alternativa local a AlphaFold3 para complejos.",
        "local_tool", False, "https://github.com/jwohlwend/boltz",
    ),
    DataSource(
        "autodock_vina", "AutoDock Vina",
        "Docking molécula pequeña-proteína.",
        "Estimar pose/afinidad ligando-blanco.",
        "local_tool", False, "https://vina.scripps.edu/",
    ),
    DataSource(
        "diffdock", "DiffDock",
        "Docking por difusión (deep learning).",
        "Docking alternativo cuando no hay bolsillo claro.",
        "local_tool", False, "https://github.com/gcorso/DiffDock",
    ),
    DataSource(
        "rdkit", "RDKit",
        "Cheminformática (descriptores, fingerprints).",
        "Filtrado/propiedades de ligandos.",
        "local_tool", False, "https://www.rdkit.org/",
    ),
)

# --- APIs ya contempladas por el proyecto (claves SIEMPRE en .env) ---
PROJECT_APIS: tuple[DataSource, ...] = (
    DataSource(
        "ncbi", "NCBI E-utilities",
        "Minería de literatura/variantes/biología adrenal.",
        "Soporte a Agente 1 (literatura) y Agente 2 (genómica).",
        "rest_api", True, "https://www.ncbi.nlm.nih.gov/books/NBK25500/",
    ),
    DataSource(
        "anthropic", "Anthropic API",
        "Razonamiento de agentes (texto).",
        "Lógica de agentes (opcional).",
        "rest_api", True, "https://docs.anthropic.com/",
    ),
    DataSource(
        "openai", "OpenAI API",
        "Razonamiento de agentes (texto).",
        "Lógica de agentes (opcional).",
        "rest_api", True, "https://platform.openai.com/",
    ),
)

ALL_SOURCES = (EXPRESSION_ATLASES + LIGAND_SOURCES +
               STRUCTURAL_TOOLS + PROJECT_APIS)


def manifest() -> dict:
    """Devuelve el manifiesto de fuentes agrupado (para reportes/UX)."""
    return {
        "expression_atlases": [asdict(s) for s in EXPRESSION_ATLASES],
        "ligand_sources": [asdict(s) for s in LIGAND_SOURCES],
        "structural_tools": [asdict(s) for s in STRUCTURAL_TOOLS],
        "project_apis": [asdict(s) for s in PROJECT_APIS],
        "note": ("Metadata-only. La rama corre offline con CSV locales; "
                 "estas fuentes son opt-in para datos reales. Las API keys "
                 "viven en .env, nunca en el código."),
    }
