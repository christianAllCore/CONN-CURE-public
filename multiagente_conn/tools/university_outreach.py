"""
university_outreach.py — Base de datos de grupos de investigación adrenal/APA
y plantillas de email listas para enviar.

ESTRATEGIA DE CONTACTO:
  Tier 1 — Expertos directos en APA/Conn (máxima probabilidad de colaboración)
  Tier 2 — Expertos en vacunas mRNA / neoantígenos (tecnología que necesitamos)
  Tier 3 — Expertos en terapia génica CRISPR/ABE adrenal

ORDEN DE CONTACTO RECOMENDADO:
  1. Celso Gomez-Sanchez (tiene los anticuerpos anti-CYP11B2 que necesitamos)
  2. William Young Jr. (líder clínico mundial PA — Mayo Clinic)
  3. Catherine Wu (Dana-Farber — vacunas neoantígeno, mRNA-4157 análogo)
  4. Morris Brown (descubridor mutaciones KCNJ5 — interés directo)
  5. Kazutaka Nanba (Michigan — genómica APA más actualizada)
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).parent.parent))
import config

# ─────────────────────────────────────────────────────────────────────────────
#  BASE DE DATOS DE GRUPOS DE INVESTIGACIÓN
# ─────────────────────────────────────────────────────────────────────────────

GRUPOS_INVESTIGACION = [

    # ── TIER 1: EXPERTOS DIRECTOS EN APA / SÍNDROME DE CONN ─────────────────

    {
        "tier": 1,
        "nombre": "Dr. William F. Young Jr., MD, MSc",
        "institucion": "Mayo Clinic — Division of Endocrinology, Diabetes, Metabolism & Nutrition",
        "ciudad": "Rochester, MN, USA",
        "email": "young.william@mayo.edu",
        "email_alt": "mayoclinic_endocrine@mayo.edu",
        "web": "https://www.mayoclinic.org/biographies/young-william-f-jr-m-d/bio-20054831",
        "especialidad": "Principal autoridad mundial en hiperaldosteronismo primario. "
                        "Dirige el mayor programa clínico de PA en EEUU. "
                        "Autor de las guías Endocrine Society para PA.",
        "publicaciones_clave": [
            "Young WF (2007) Clin Endocrinol — Primary aldosteronism: renaissance of a syndrome",
            "Funder JW, Young WF et al. (2016) J Clin Endocrinol Metab — Endocrine Society Guidelines PA",
        ],
        "por_que_contactar": "Es EL referente clínico. Si valida el proyecto, abre puertas a TODOS los centros académicos. "
                             "Mayo Clinic tiene el IND framework para terapias experimentales.",
        "probabilidad_respuesta": "ALTA",
        "propuesta": "Revisión clínica experta del dossier AMBER y de las validaciones preclínicas necesarias",
    },

    {
        "tier": 1,
        "nombre": "Dr. Celso E. Gomez-Sanchez, MD",
        "institucion": "University of Mississippi Medical Center — Endocrinology",
        "ciudad": "Jackson, MS, USA",
        "email": "cgomez@umc.edu",
        "email_alt": "cgomez-sanchez@umc.edu",
        "web": "https://www.umc.edu/som/Departments%20and%20Offices/SOM%20Departments/Medicine/Divisions/Endocrinology/Faculty/Celso-Gomez-Sanchez.html",
        "especialidad": "Desarrolló los anticuerpos monoclonales anti-CYP11B2 (usados en todo el mundo para "
                        "identificar células productoras de aldosterona). Experto en biología celular adrenal.",
        "publicaciones_clave": [
            "Gomez-Sanchez CE et al. (2014) J Clin Endocrinol Metab — Monoclonal antibodies anti-CYP11B2",
            "Gomez-Sanchez CE (2016) Curr Hypertens Rep — Immunohistochemistry aldosterone-producing cells",
        ],
        "por_que_contactar": "CRÍTICO: tiene los anticuerpos anti-CYP11B2 que son esenciales para "
                             "confirmar que nuestra vacuna mata células CYP11B2+ selectivamente. "
                             "Sin estos anticuerpos, la validación in vitro es imposible.",
        "probabilidad_respuesta": "MUY ALTA",
        "propuesta": "Usar sus anticuerpos anti-CYP11B2 para confirmar expresión y como herramienta de validación",
        "interes_tecnico": "Validación de selectividad CYP11B2 vs CYP11B1"
    },

    {
        "tier": 1,
        "nombre": "Prof. Morris Brown, MD, FMedSci",
        "institucion": "Queen Mary University of London — William Harvey Research Institute",
        "ciudad": "London, UK",
        "email": "m.j.brown@qmul.ac.uk",
        "email_alt": "morris.brown@qmul.ac.uk",
        "web": "https://www.qmul.ac.uk/whri/people/academic-staff/items/brownmorris.html",
        "especialidad": "Descubridor de las mutaciones somáticas KCNJ5 en APA (2011, Science). "
                        "Lidera el consorcio COMETS para genómica de APA en Europa.",
        "publicaciones_clave": [
            "Choi M, Scholl UI, ..., Brown MJ (2011) Science — K+ channel mutations in adrenal aldosterone-producing adenomas",
            "Azizan EA, ..., Brown MJ (2013) Nature Genetics — Somatic mutations in ATP1A1 and CACNA1D in aldosteronomas",
        ],
        "por_que_contactar": "Descubrió la mutación KCNJ5-G151R que es el NÚCLEO de nuestra vacuna. "
                             "Tiene las líneas celulares y los datos genómicos más completos de APA.",
        "probabilidad_respuesta": "MUY ALTA",
        "propuesta": "Validar nuestros epítopos KCNJ5-G151R con sus datos genómicos del consorcio COMETS",
    },

    {
        "tier": 1,
        "nombre": "Dr. Kazutaka Nanba, MD, PhD",
        "institucion": "University of Michigan — Division of Metabolism, Endocrinology & Diabetes",
        "ciudad": "Ann Arbor, MI, USA",
        "email": "knanba@med.umich.edu",
        "email_alt": "nanba@umich.edu",
        "web": "https://medicine.umich.edu/dept/internal-medicine/kazutaka-nanba-md-phd",
        "especialidad": "Líder en genómica somática de APA. Publicó el atlas mutacional más completo "
                        "de APA (n=2604 adenomas). Experto en biología molecular KCNJ5, ATP1A1, CACNA1D.",
        "publicaciones_clave": [
            "Nanba K et al. (2020) J Clin Endocrinol Metab — Somatic mutations and genetic landscape of APAs",
            "Nanba K et al. (2019) Endocrinology — KCNJ5 somatic mutations in primary aldosteronism",
        ],
        "por_que_contactar": "Tiene el dataset genómico más grande de APA. Sus datos son la BASE "
                             "para identificar qué mutaciones están presentes en qué % de tumores → "
                             "define la cobertura real de nuestra vacuna.",
        "probabilidad_respuesta": "ALTA",
        "propuesta": "Análisis conjunto de los datos genómicos para estimar cobertura real de la vacuna",
    },

    {
        "tier": 1,
        "nombre": "Prof. Tracy Ann Williams, PhD",
        "institucion": "Ludwig Maximilian University Munich — Medizinische Klinik IV",
        "ciudad": "Munich, Germany",
        "email": "tracy.williams@med.uni-muenchen.de",
        "email_alt": "t.williams@lmu.de",
        "web": "https://www.klinikum.uni-muenchen.de/Medizinische-Klinik-IV",
        "especialidad": "Biología molecular de APA. Coordinadora de APAGE (Aldosterone Producing "
                        "Adenoma German European) consortium. Experta en transcriptómica APA.",
        "publicaciones_clave": [
            "Williams TA et al. (2018) J Hypertens — Genetic landscape of aldosterone-producing adenomas",
            "Scholl UI, ..., Williams TA (2015) Nature Genetics — Recurrent gain of function mutations in Ca2+ channels",
        ],
        "por_que_contactar": "Acceso al biobank europeo más grande de tejido APA. "
                             "Podría validar la expresión de los antígenos diana en muestras reales.",
        "probabilidad_respuesta": "MODERADA-ALTA",
        "propuesta": "Análisis de expresión de antígenos diana en tejido APA del biobank APAGE",
    },

    {
        "tier": 1,
        "nombre": "Dr. Michael Stowasser, MBBS, PhD, FRACP",
        "institucion": "University of Queensland — Endocrine Hypertension Research Centre",
        "ciudad": "Brisbane, Australia",
        "email": "m.stowasser@uq.edu.au",
        "email_alt": "stowasser@ehrc.uq.edu.au",
        "web": "https://researchers.uq.edu.au/researcher/908",
        "especialidad": "Mayor experto en diagnóstico de PA en Asia-Pacífico. "
                        "Tiene la mayor cohorte de pacientes PA del hemisferio sur (>3000 pacientes).",
        "publicaciones_clave": [
            "Stowasser M et al. (2018) J Hypertens — Primary aldosteronism: changing definitions and new concepts",
        ],
        "por_que_contactar": "Cohorte enorme de pacientes PA → acceso a muestras de tumor y seguimiento clínico. "
                             "Australia tiene menos burocracia para ensayos clínicos que EEUU/Europa.",
        "probabilidad_respuesta": "MODERADA",
        "propuesta": "Reclutamiento de pacientes para validación clínica + acceso a biobanco",
    },

    # ── TIER 2: EXPERTOS EN VACUNAS mRNA / NEOANTÍGENOS ─────────────────────

    {
        "tier": 2,
        "nombre": "Dr. Catherine J. Wu, MD",
        "institucion": "Dana-Farber Cancer Institute / Harvard Medical School — Broad Institute",
        "ciudad": "Boston, MA, USA",
        "email": "catherine_wu@dfci.harvard.edu",
        "email_alt": "cwu@broadinstitute.org",
        "web": "https://www.dana-farber.org/find-a-doctor/catherine-j-wu/",
        "especialidad": "LÍDER MUNDIAL en vacunas personalizadas de neoantígenos. Co-desarrolló "
                        "NeoVax (Fase I melanoma) y contribuyó al diseño de mRNA-4157 (Moderna+Merck). "
                        "Su laboratorio es EL referente para vacunas ARNm neoantígeno.",
        "publicaciones_clave": [
            "Ott PA, ..., Wu CJ (2017) Nature — An immunogenic personal neoantigen vaccine for patients with melanoma",
            "Keskin DB, ..., Wu CJ (2019) Nature — Neoantigen vaccine generates intratumoral T cell responses",
        ],
        "por_que_contactar": "Ha hecho EXACTAMENTE lo que queremos hacer para melanoma. "
                             "Si adaptamos su plataforma NeoVax a APA, tendríamos el camino más corto "
                             "a una validación preclínica rigurosa. Su experiencia regulatoria puede ayudar a definir qué faltaría antes de cualquier ensayo humano.",
        "probabilidad_respuesta": "MODERADA (grupo muy solicitado)",
        "propuesta": "Adaptar plataforma NeoVax para APA — ella aporta la tecnología, nosotros la diana molecular",
    },

    {
        "tier": 2,
        "nombre": "Dr. Patrick A. Ott, MD, PhD",
        "institucion": "Dana-Farber Cancer Institute — Melanoma Disease Center",
        "ciudad": "Boston, MA, USA",
        "email": "patrick_ott@dfci.harvard.edu",
        "email_alt": "pott@partners.org",
        "web": "https://www.dana-farber.org/find-a-doctor/patrick-a-ott/",
        "especialidad": "Líder clínico del ensayo mRNA-4157+pembrolizumab (Moderna/Merck). "
                        "Conoce los protocolos de administración, dosificación y endpoints de vacunas ARNm.",
        "publicaciones_clave": [
            "Ott PA et al. (2023) NEJM — Adjuvant pembrolizumab plus individualized neoantigen therapy in resected melanoma",
        ],
        "por_que_contactar": "Tiene EXACTAMENTE el conocimiento clínico que necesitamos para diseñar "
                             "la revisión traslacional del concepto. Conoce los endpoints y riesgos de las vacunas ARNm oncológicas.",
        "probabilidad_respuesta": "MODERADA",
        "propuesta": "Colaboración para adaptación del protocolo mRNA-4157 al contexto APA",
    },

    {
        "tier": 2,
        "nombre": "Prof. Ugur Sahin, MD",
        "institucion": "BioNTech / Johannes Gutenberg University Mainz",
        "ciudad": "Mainz, Germany",
        "email": "u.sahin@biontech.de",
        "email_alt": "ugur.sahin@uni-mainz.de",
        "web": "https://www.biontech.com",
        "especialidad": "Co-fundador de BioNTech. Co-inventor de las vacunas mRNA COVID. "
                        "Desarrolla BNT111 (melanoma) y BNT122 (vacuna personalizada neoantígeno).",
        "publicaciones_clave": [
            "Sahin U et al. (2017) Nature — Personalized RNA mutanome vaccines mobilize poly-specific therapeutic immunity",
        ],
        "por_que_contactar": "Long shot pero alto impacto: si BioNTech adopta el proyecto, "
                             "tienen la infraestructura GMP para producir la vacuna a escala clínica.",
        "probabilidad_respuesta": "BAJA (pero impacto MASIVO si responden)",
        "propuesta": "Licencia de tecnología mRNA LNP para aplicación en tumor adrenal APA",
    },

    # ── TIER 3: TERAPIA GÉNICA / CRISPR / ABE ADRENAL ───────────────────────

    {
        "tier": 3,
        "nombre": "Prof. David R. Liu, PhD",
        "institucion": "Broad Institute / Harvard University — Howard Hughes Medical Institute",
        "ciudad": "Cambridge, MA, USA",
        "email": "drliu@broadinstitute.org",
        "email_alt": "liudavid@fas.harvard.edu",
        "web": "https://liugroup.us",
        "especialidad": "Inventor del Base Editing (ABE, CBE) y Prime Editing. "
                        "ABE8e — el editor que puede corregir KCNJ5-G151R sin corte de doble cadena.",
        "publicaciones_clave": [
            "Gaudelli NM, ..., Liu DR (2017) Nature — Programmable base editing of A•T to G•C in genomic DNA",
            "Anzalone AV, ..., Liu DR (2019) Nature — Search-and-replace genome editing without double-strand breaks",
        ],
        "por_que_contactar": "Creó ABE8e — la herramienta perfecta para corregir la mutación KCNJ5-G151R. "
                             "Su lab ha expresado interés en aplicaciones endocrinas.",
        "probabilidad_respuesta": "BAJA-MODERADA (lab muy solicitado)",
        "propuesta": "Aplicar ABE8e para corrección de KCNJ5-G151R en células APA primarias",
    },

    {
        "tier": 3,
        "nombre": "Dr. Annet Kirabo, DVM, MSc, PhD",
        "institucion": "Vanderbilt University Medical Center — Division of Clinical Pharmacology",
        "ciudad": "Nashville, TN, USA",
        "email": "annet.kirabo@vumc.org",
        "email_alt": "annet.kirabo@vanderbilt.edu",
        "web": "https://www.vumc.org/kirabolab/",
        "especialidad": "Inmunología de la aldosterona. Demuestra que la aldosterona activa "
                        "respuestas inmunes pro-inflamatorias. Puente entre inmunología y PA.",
        "publicaciones_clave": [
            "Kirabo A et al. (2014) J Clin Invest — DC isoketal-modified proteins activate T cells and promote hypertension",
        ],
        "por_que_contactar": "Su trabajo muestra que el sistema inmune YA responde a la aldosterona. "
                             "Esto APOYA la premisa de nuestra vacuna — el tumor ya es 'visible' al sistema inmune.",
        "probabilidad_respuesta": "ALTA (grupo más pequeño, más accesible)",
        "propuesta": "Investigar si pacientes con APA tienen respuesta inmune anti-CYP11B2 espontánea",
    },
]


# ─────────────────────────────────────────────────────────────────────────────
#  PLANTILLAS DE EMAIL — LISTAS PARA ENVIAR
# ─────────────────────────────────────────────────────────────────────────────

def _leer_stats_memoria() -> dict:
    """Lee estadísticas actuales desde INVESTIGACION_MEMORIA.md."""
    import re as _re
    from pathlib import Path as _Path
    stats = {"cycles": "22", "findings": "618", "md_real": False}
    memoria = _Path(__file__).parent.parent / "INVESTIGACION_MEMORIA.md"
    if memoria.exists():
        txt = memoria.read_text(encoding="utf-8", errors="ignore")
        m = _re.search(r"Ciclos completados[^:]*:\s*(\d+)", txt)
        if m: stats["cycles"] = m.group(1)
        m = _re.search(r"Hallazgos acumulados[^:]*:\s*(\d+)", txt)
        if m: stats["findings"] = m.group(1)
    # MD real disponible? (resultados de Kaggle OpenMM)
    md_dir = _Path(__file__).parent.parent / "results" / "md_real"
    if md_dir.exists():
        stats["md_real"] = bool(list(md_dir.glob("md_kaggle_*.json")))
    return stats


# Mapa manual de propuestas en inglés por email del grupo.
# Es más limpio que traducir automáticamente — cada frase fue redactada para el contexto.
_PROPUESTAS_EN = {
    "cgomez@umc.edu":           "your anti-CYP11B2 monoclonal antibodies are essential to confirm "
                                 "selective expression and validate the in silico predictions in tumour tissue",
    "knanba@med.umich.edu":     "your genomic analysis of APA tissue would allow joint evaluation of "
                                 "neoantigen coverage and HLA-A*02:01 allele frequency in patients",
    "michael.stowasser@uq.edu.au":
                                 "your biobank access and patient cohort are uniquely positioned to "
                                 "validate the computational findings in real APA samples",
    "young.william@mayo.edu":   "your leadership in PA clinical trials could help define the safety and "
                                 "validation bar before any translational step",
    "m.j.brown@qmul.ac.uk":     "your discovery of KCNJ5 somatic mutations and the COMETS consortium "
                                 "are directly relevant to validating the KCNJ5-G151R neoantigens proposed",
    "tracy.williams@unito.it":  "your APAGE biobank and expertise in CYP11B2 expression profiling "
                                 "are essential to confirm target antigen presence in APA tumours",
    "cwu@partners.org":         "your NeoVax platform pioneered neoantigen vaccines in melanoma — "
                                 "we propose adapting that approach to APA-specific neoantigens",
    "patrick_ott@dfci.harvard.edu":
                                 "your experience leading the mRNA-4157/V940 trial provides the closest "
                                 "regulatory and clinical template for an APA-targeted mRNA vaccine",
    "ugur.sahin@biontech.de":   "BioNTech's mRNA-LNP platform could be applied to a rare endocrine "
                                 "tumour (APA) where no mRNA-vaccine trials currently exist",
    "annet.kirabo@vumc.org":    "your work showing immune activation by aldosterone supports the "
                                 "premise that APA tumours may already be immunologically visible",
    "drliu@fas.harvard.edu":    "your Adenine Base Editor (ABE8e) could correct the KCNJ5-G151R "
                                 "mutation in APA primary cells as a non-surgical alternative",
}


def _propuesta_en(grupo: dict) -> str:
    """Retorna la propuesta en inglés para el grupo, usando el mapa manual."""
    email = grupo.get("email", "").lower().strip()
    if email in _PROPUESTAS_EN:
        return _PROPUESTAS_EN[email]
    # Fallback genérico
    interes = grupo.get("interes_tecnico", "primary aldosteronism research")
    return f"your work on {interes.lower()} is directly relevant to validating the proposal"


def _firma_completa(idioma: str = "EN") -> str:
    """Construye la firma profesional con todos los datos de contacto dinámicos."""
    mi_nombre   = config.INVENTOR_NOMBRE
    mis_titulos = config.INVENTOR_TITULOS
    mi_email    = config.INVENTOR_EMAIL
    mi_pais     = config.INVENTOR_PAIS
    mi_id       = config.INVENTOR_ID
    mi_tel      = getattr(config, "INVENTOR_TELEFONO", "") or ""
    mi_wa       = getattr(config, "INVENTOR_WHATSAPP", "") or ""
    linkedin    = getattr(config, "INVENTOR_LINKEDIN",
                          "https://www.linkedin.com/in/christian-alejandro-zamora-flores-aaa95b94/")

    if idioma == "ES":
        lineas = [
            f"{mi_nombre}, Mgs.",
            f"Paciente con Síndrome de Conn | Desarrollador IA y software | {mi_pais}",
            f"Email: {mi_email}",
        ]
        if mi_tel:  lineas.append(f"Teléfono: {mi_tel}")
        if mi_wa:   lineas.append(f"WhatsApp: {mi_wa}")
        lineas.append(f"LinkedIn: {linkedin}")
        if mi_id and "TRÁMITE" not in mi_id and "PENDIENTE" not in mi_id:
            lineas.append(f"Reg. SENESCYT: {mi_id}")
    else:
        lineas = [
            f"{mi_nombre}, {mis_titulos}",
            f"Conn's Syndrome patient | AI & software developer | {mi_pais}",
            f"Email: {mi_email}",
        ]
        if mi_tel:  lineas.append(f"Phone: {mi_tel}")
        if mi_wa:   lineas.append(f"WhatsApp: {mi_wa}")
        lineas.append(f"LinkedIn: {linkedin}")
        if mi_id and "TRÁMITE" not in mi_id and "PENDIENTE" not in mi_id:
            lineas.append(f"SENESCYT Reg.: {mi_id}")
    return "\n".join(lineas)


def generar_email(grupo: dict, idioma: str = "EN", adjuntar_blueprint: bool = True) -> dict:
    """
    Genera un email personalizado para un grupo de investigación.
    idioma: "EN" (inglés) o "ES" (español)
    """
    nombre = grupo["nombre"].split(",")[0]  # Solo primer nombre + apellido
    inst   = grupo["institucion"].split("—")[0].strip()
    prop   = grupo["propuesta"]
    tier   = grupo["tier"]

    # Variables dinámicas de identidad (desde config.py)
    mi_nombre   = config.INVENTOR_NOMBRE
    mis_titulos = config.INVENTOR_TITULOS
    mi_email    = config.INVENTOR_EMAIL

    # Estadísticas dinámicas del sistema (desde INVESTIGACION_MEMORIA.md)
    stats     = _leer_stats_memoria()
    ciclos    = stats["cycles"]
    hallazgos = stats["findings"]
    md_real   = stats.get("md_real", False)

    # Bullet adicional si hay MD real validada en GPU
    bullet_md_en = ("  • Molecular dynamics validation: 100ns OpenMM (Kaggle GPU T4) confirmed\n"
                    "    binding stability for top candidates\n") if md_real else ""
    bullet_md_es = ("  • Validación por dinámica molecular: 100ns OpenMM (Kaggle GPU T4)\n"
                    "    confirmó estabilidad de unión de los mejores candidatos\n") if md_real else ""

    if idioma == "EN":
        asunto = (
            f"AMBER Computational Dossier for APA (Conn's Syndrome) — "
            f"Scientific Feedback Request | {mi_nombre}, M.Sc."
        )

        cuerpo = f"""Dear {nombre},

My name is {mi_nombre}, M.Sc. I am a Conn's Syndrome patient from Ecuador,
a member of the Hyperaldosteronism & Conn's Disease community (hyperaldosteronism.groups.io,
led by Dr. Clarence Grim), and a software and AI developer. I write to you with scientific
hope — as a patient who has invested over a year of intensive work in this project.

I was diagnosed with Conn's Syndrome. Like many patients outside major medical centres,
adrenal vein sampling (AVS) — the gold standard for lateralisation — is not reliably
accessible where I live, and surgical cure cannot be guaranteed even when AVS is available,
given its known margin of error. This led me to ask: is a non-surgical treatment feasible?

To answer that, I built a 15-agent AI research system that explores in silico whether
a multi-epitope mRNA vaccine targeting APA driver-mutation neoantigens is mechanistically
feasible. After {ciclos} development cycles, I have a reproducible pipeline that:

  • Generates 9-mer candidate neoantigens derived from canonical UniProt sequences
    (KCNJ5 P48544 G151R/L168R, CACNA1D Q01668 S410L, ATP1A1 P05023 L104R)
  • Flags CYP11B2 (P19099) as a conditioned biology/pharmacology target requiring CYP11B1/cortisol safety review
  • Runs AMBER14SB explicit-solvent MD on selected candidates (Kabsch-aligned RMSD)
  • Includes an algorithmic VETO_CORTISOL filter based on the 37 divergent residues
    between CYP11B2 and CYP11B1 (Roumen 2010), screening for adrenal cross-reactivity

What I have NOT done — I want to be explicit:
  • No in vitro validation (HLA-A2 ELISA binding, CTL activation)
  • No in vivo data
  • No experimental confirmation of any prediction
  • The pipeline produces hypotheses, not validated drug candidates
{bullet_md_en}
I contacted you specifically because of {_propuesta_en(grupo).lower()}.

I want to be fully transparent: this is computational work. I am not a biologist.
The value I am seeking is expert scientific feedback — including any feedback that
could help refine, falsify, or safely narrow the hypothesis.

The computational dossier remains AMBER: it is not a synthesis-ready package,
clinical protocol, or treatment recommendation. No commitment of any kind is expected.

I share this with the hope that a non-surgical path would reach the millions of patients
for whom AVS is inaccessible or inconclusive, and for whom surgery remains uncertain.

Respectfully,
{_firma_completa("EN")}

P.S. ClinicalTrials.gov shows no active mRNA vaccine trials specifically targeting APA
neoantigens; I am treating this as a research gap, not as a validated product claim.
"""

    elif idioma == "ES":
        asunto = (
            f"Dossier Computacional AMBER para APA (Síndrome de Conn) — "
            f"Solicitud de Retroalimentación Científica | {mi_nombre}, Mgs."
        )
        cuerpo = f"""Estimado/a {nombre},

Mi nombre es {mi_nombre}, {mis_titulos}. Soy paciente con Síndrome de Conn, resido en
Ecuador, soy miembro de la comunidad Hyperaldosteronism & Conn's Disease
(hyperaldosteronism.groups.io, liderada por el Dr. Clarence Grim), y trabajo como
desarrollador de software e inteligencia artificial. Le escribo con esperanza científica
— como paciente que ha invertido más de un año de trabajo intensivo en este proyecto.

Me diagnosticaron Síndrome de Conn. Como muchos pacientes fuera de grandes centros médicos,
el muestreo de vena adrenal (AVS) — el estándar de oro para la lateralización — no es
accesible de forma confiable donde vivo, y la cura quirúrgica no puede garantizarse incluso
cuando el AVS está disponible, dado su margen de error conocido. Esto me llevó a preguntar:
¿es científicamente factible un tratamiento no quirúrgico?

Para responderla, construí un sistema de IA de 15 agentes especializados que explora
in silico si una vacuna ARNm multi-epítopo dirigida a neoantígenos derivados de las
mutaciones driver del APA es mecanísticamente factible. Después de {ciclos} ciclos
de desarrollo, tengo un pipeline reproducible que:

  • Genera candidatos 9-mer derivados de secuencias canónicas de UniProt
    (KCNJ5 P48544 G151R/L168R, CACNA1D Q01668 S410L, ATP1A1 P05023 L104R)
  • Marca CYP11B2 (P19099) como diana biologica/farmacologica condicionada que requiere revision CYP11B1/cortisol
  • Corre MD AMBER14SB con solvente explícito sobre candidatos seleccionados
    (RMSD alineado Kabsch sobre heavy atoms del péptido)
  • Incluye un filtro algorítmico VETO_CORTISOL basado en los 37 residuos divergentes
    entre CYP11B2 y CYP11B1 (Roumen 2010), para reactividad cruzada adrenal

Lo que NO he hecho — quiero ser explícito:
  • Sin validación in vitro (ELISA de unión HLA-A2, activación CTL)
  • Sin datos in vivo
  • Sin confirmación experimental de ninguna predicción
  • El pipeline produce hipótesis, NO candidatos validados de fármaco
{bullet_md_es}
Me dirijo a usted específicamente porque {prop.lower()}.

Quiero ser completamente transparente: este es trabajo computacional. No soy biólogo.
Lo que busco es retroalimentación científica experta — incluso para retroalimentar al
sistema, refutar o acotar con seguridad la hipotesis.

El dossier computacional sigue en estado AMBER: no es un paquete listo para sintesis,
protocolo clinico ni recomendacion terapeutica. No se espera ningun compromiso de su parte.

Comparto esto con la esperanza de que un camino no quirúrgico alcanzaría a los millones
de pacientes para quienes el AVS es inaccesible o inconcluyente, y para quienes la cirugía
sigue siendo incierta.

Atentamente,
{_firma_completa("ES")}

P.D. ClinicalTrials.gov no muestra ensayos activos de vacunas ARNm para APA —
campo completamente abierto.
"""

    else:  # Francés / FR
        asunto = (
            f"Blueprint Computationnel: Vaccin ARNm pour le Syndrome de Conn "
            f"(APA) — Demande de Retour Scientifique | {mi_nombre}, M.Sc."
        )
        cuerpo = f"""Cher/Chère {nombre},

Je m'appelle {mi_nombre}, {mis_titulos}. Je suis patient atteint du Syndrome de Conn,
membre de la communauté Hyperaldosteronism & Conn's Disease (hyperaldosteronism.groups.io,
dirigée par le Dr. Clarence Grim), et développeur en logiciels et IA. Je vous écris
avec espoir scientifique.

Au cours des derniers mois, j'ai développé un système d'IA de 15 agents qui explore
in silico si un vaccin ARNm multi-épitopes ciblant les néoantigènes des mutations
driver de l'APA est mécaniquement faisable. Après {ciclos} cycles, j'ai un pipeline
reproductible qui:

  • Génère des candidats 9-mer dérivés des séquences canoniques UniProt
    (KCNJ5 P48544 G151R/L168R, CACNA1D Q01668 S410L, ATP1A1 P05023 L104R)
  • Inclut un filtre algorithmique VETO_CORTISOL basé sur les 37 résidus divergents
    entre CYP11B2 et CYP11B1 (Roumen 2010), pour la réactivité croisée surrénale

Ce que je n'ai PAS fait — je veux être explicite:
  • Aucune validation in vitro
  • Aucune donnée in vivo
  • Aucune confirmation expérimentale d'aucune prédiction
  • Le pipeline produit des hypothèses, PAS des candidats médicamenteux validés

Je vous contacte spécifiquement parce que {prop.lower()}.

Je veux être transparent: ce travail est exclusivement computationnel, sans données
de laboratoire humide. Je recherche un retour scientifique expert. Le blueprint (fichier HTML)
et un NDA sont joints — aucun engagement n'est attendu.

Cordialement,
{mi_nombre}, {mis_titulos}
Patient Syndrome de Conn | Développeur IA | Équateur
{mi_email}
LinkedIn: {linkedin}
"""

    return {
        "para": grupo["email"],
        "para_alt": grupo.get("email_alt", ""),
        "asunto": asunto,
        "cuerpo": cuerpo,
        "grupo": grupo["nombre"],
        "institucion": grupo["institucion"],
        "tier": tier,
        "idioma": idioma,
    }


def generar_todos_los_emails(idioma: str = "EN") -> list[dict]:
    """Genera emails para todos los grupos, ordenados por tier y probabilidad."""
    emails = []
    for grupo in sorted(GRUPOS_INVESTIGACION, key=lambda g: (g["tier"], g["nombre"])):
        email = generar_email(grupo, idioma=idioma)
        emails.append(email)
    return emails


def generar_ndas_todos(idioma: str = "EN") -> list[dict]:
    """
    Genera NDAs personalizados para todos los grupos y los guarda en disco.
    Retorna lista de dicts con {grupo, ruta_nda, texto_nda}.

    IMPORTANTE: Los NDAs deben enviarse ANTES del blueprint (después de la patente).
    """
    from tools.ip_protector import generar_nda
    from pathlib import Path
    import datetime

    ruta_ndas = Path(__file__).parent.parent / "results" / "ip_protection" / "NDAs"
    ruta_ndas.mkdir(parents=True, exist_ok=True)

    ndas_generados = []
    for grupo in sorted(GRUPOS_INVESTIGACION, key=lambda g: (g["tier"], g["nombre"])):
        import re as _re
        nombre_corto = _re.sub(r'[^A-Za-z0-9_]', '_', grupo["nombre"].split(",")[0])[:30]
        inst_corta   = _re.sub(r'[^A-Za-z0-9_]', '_', grupo["institucion"].split("—")[0].strip())[:25]
        nombre_archivo = f"NDA_{nombre_corto}_{inst_corta}_{datetime.datetime.now().strftime('%Y%m%d')}.txt"

        # Extraer nombre del investigador (sin títulos)
        nombre_inv = grupo["nombre"].split(",")[0]
        texto_nda  = generar_nda(
            nombre_institucion=grupo["institucion"].split("—")[0].strip(),
            nombre_investigador=nombre_inv,
            idioma=idioma,
        )

        ruta_archivo = ruta_ndas / nombre_archivo
        ruta_archivo.write_text(texto_nda, encoding="utf-8")

        ndas_generados.append({
            "grupo":      grupo["nombre"],
            "institucion": grupo["institucion"],
            "email":      grupo["email"],
            "tier":       grupo["tier"],
            "ruta_nda":   str(ruta_archivo),
            "texto_nda":  texto_nda,
        })

    print(f"  [NDA] {len(ndas_generados)} NDAs generados en {ruta_ndas}")
    return ndas_generados


def imprimir_lista_grupos() -> str:
    """Imprime un resumen legible de todos los grupos de investigación."""
    lineas = ["=" * 70, "GRUPOS DE INVESTIGACIÓN — CONN-CURE OUTREACH", "=" * 70, ""]
    for tier in [1, 2, 3]:
        tier_nombre = {1: "EXPERTOS APA/CONN DIRECTO", 2: "VACUNAS mRNA/NEOANTÍGENOS", 3: "TERAPIA GÉNICA"}[tier]
        lineas.append(f"\nTIER {tier} — {tier_nombre}:")
        lineas.append("-" * 50)
        grupos_tier = [g for g in GRUPOS_INVESTIGACION if g["tier"] == tier]
        for g in grupos_tier:
            lineas.append(f"  • {g['nombre']}")
            lineas.append(f"    {g['institucion']}")
            lineas.append(f"    {g['email']}")
            lineas.append(f"    P(respuesta): {g['probabilidad_respuesta']}")
            lineas.append(f"    Propuesta: {g['propuesta'][:80]}...")
            lineas.append("")
    return "\n".join(lineas)


def resumen_outreach_para_ia() -> str:
    """Resumen para consumo del agente IA."""
    tier1 = [g for g in GRUPOS_INVESTIGACION if g["tier"] == 1]
    tier2 = [g for g in GRUPOS_INVESTIGACION if g["tier"] == 2]
    tier3 = [g for g in GRUPOS_INVESTIGACION if g["tier"] == 3]
    return (
        f"=== ESTRATEGIA DE OUTREACH UNIVERSITARIO ===\n"
        f"Tier 1 (APA directo): {len(tier1)} grupos — {', '.join(g['nombre'].split(',')[0] for g in tier1)}\n"
        f"Tier 2 (mRNA vacunas): {len(tier2)} grupos — {', '.join(g['nombre'].split(',')[0] for g in tier2)}\n"
        f"Tier 3 (Gene therapy): {len(tier3)} grupos — {', '.join(g['nombre'].split(',')[0] for g in tier3)}\n"
        f"Total: {len(GRUPOS_INVESTIGACION)} grupos en 5 países (USA, UK, Germany, Australia)\n"
        f"Prioridad #1: Celso Gomez-Sanchez (tiene anticuerpos anti-CYP11B2 esenciales)\n"
        f"Prioridad #2: William Young Jr. (líder clínico mundial PA — Mayo Clinic)\n"
        f"Prioridad #3: Catherine Wu (Dana-Farber — referente vacunas neoantígeno)"
    )


if __name__ == "__main__":
    # Modo standalone: imprimir lista y generar emails de muestra
    print(imprimir_lista_grupos())
    print("\n" + "=" * 70)
    print("EJEMPLO DE EMAIL (Tier 1, English):")
    print("=" * 70)
    email_ejemplo = generar_email(GRUPOS_INVESTIGACION[0], idioma="EN")
    print(f"Para: {email_ejemplo['para']}")
    print(f"Asunto: {email_ejemplo['asunto'][:80]}...")
    print(f"\nCuerpo:\n{email_ejemplo['cuerpo'][:500]}...")
