"""
CONFIGURACIÓN CENTRAL — Sistema Multi-Agente Síndrome de Conn
Edita este archivo antes de ejecutar main.py
Las keys sensibles se leen de .env (ver .env.example)
"""
import os as _os_early
# Cargar .env si existe (python-dotenv opcional — funciona sin él)
try:
    from pathlib import Path as _Path
    from dotenv import load_dotenv as _load_dotenv
    _env_path = _Path(__file__).parent / ".env"
    if _env_path.exists():
        _load_dotenv(_env_path)
    else:
        print(f"  [AVISO] Archivo .env no encontrado en {_env_path}")
except ImportError:
    print("  [AVISO] Librería 'python-dotenv' no instalada. Instálala con: pip install python-dotenv")
    pass

# ============================================================
#  IDENTIDAD DEL INVENTOR (DINÁMICA)
# ============================================================
INVENTOR_NOMBRE   = "Christian Alejandro Zamora Flores"
INVENTOR_TITULOS  = "MSc. Software Engineering & Information Systems"
INVENTOR_EMAIL    = _os_early.getenv("EMAIL_REMITENTE", "ale.zam.flo@gmail.com")
INVENTOR_ID       = "7241182305"   # SENESCYT - MSc Software Engineering & Information Systems
INVENTOR_CEDULA   = "0703808212"   # Cedula nacional Ecuador (uso para tramites SENADI)
INVENTOR_PAIS     = "Ecuador"
INVENTOR_TELEFONO = _os_early.getenv("INVENTOR_TELEFONO", "")   # ej. "+593 99 999 9999"
INVENTOR_WHATSAPP = _os_early.getenv("INVENTOR_WHATSAPP", "")   # ej. "+593 99 999 9999"
INVENTOR_LINKEDIN = "https://www.linkedin.com/in/christian-alejandro-zamora-flores-aaa95b94/"
INVENTOR_ORCID    = "0009-0002-6481-4276"   # Registrado 2026-05-18 - https://orcid.org/0009-0002-6481-4276

# ============================================================
#  CLAVES DE API  (OBLIGATORIO)
# ============================================================
ANTHROPIC_API_KEY = _os_early.getenv(
    "ANTHROPIC_API_KEY",
    ""
)  # https://console.anthropic.com

# ============================================================
#  EMAIL  (reportes automáticos)
# ============================================================
# Puedes agregar cuantos destinatarios quieras — todos reciben el mismo reporte
EMAIL_DESTINATARIOS = [
    "ale.zam.flo@gmail.com",          # tu correo principal
    # "cientifico@universidad.edu",   # investigador colaborador (descomenta para activar)
    # "medico@hospital.com",          # medico de confianza
]
EMAIL_REMITENTE    = INVENTOR_EMAIL
EMAIL_PASSWORD     = _os_early.getenv("EMAIL_PASSWORD", "") 
                                                    # (Cuenta > Seguridad > Contraseñas de App)
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT   = 587

# ============================================================
#  APIS GRATUITAS (sin clave necesaria por defecto)
# ============================================================
NCBI_API_KEY   = _os_early.getenv("NCBI_API_KEY", "")
NCBI_EMAIL     = EMAIL_DESTINATARIOS[0] if EMAIL_DESTINATARIOS else EMAIL_REMITENTE
ENTREZ_BASE    = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
UNIPROT_BASE   = "https://rest.uniprot.org"
CLINTRIALS_BASE= "https://clinicaltrials.gov/api/v2"
OPENTARGETS_URL= "https://api.platform.opentargets.org/api/v4/graphql"
CHEMBL_BASE    = "https://www.ebi.ac.uk/chembl/api/data"
GNOMAD_URL     = "https://gnomad.broadinstitute.org/api"
ALPHAFOLD_BASE = "https://alphafold.ebi.ac.uk/api"

# ============================================================
#  MODELO DE IA
# ============================================================
CLAUDE_MODEL          = "claude-opus-4-7"          # primario (max potencia) — con fallback a sonnet
CLAUDE_MAX_TOKENS     = 16000
CLAUDE_THINKING_BUDGET= 10000                      # tokens de razonamiento extendido

# ============================================================
#  PRESUPUESTO Y MONITOREO DE CREDITOS  ← CONFIGURA ESTO
# ============================================================
# ── IMPORTANTE ────────────────────────────────────────────────────────────
# COMO FUNCIONA EL TRACKER DE PRESUPUESTO:
#   - El tracker local ESTIMA el gasto segun precios de lista de Anthropic.
#   - El saldo REAL solo se ve en: https://console.anthropic.com → Billing
#   - El tracker puede ser impreciso (±20-30%) segun el modelo que use.
#   - Estrategia: pon PRESUPUESTO_MAXIMO_USD = saldo_real * 1.5
#     → Si el tracker dice que gastas $X real, real probablemente es $X*0.7-1.3
#     → El sistema se detiene por tracker ANTES de agotar el saldo real
#     → Siempre queda margen para recargar y continuar
#
# ACTUALIZA ESTO AL RECARGAR CREDITOS:
#   1. Ve a console.anthropic.com y ve el saldo real
#   2. Pon PRESUPUESTO_MAXIMO_USD = saldo_real (el tracker tiene margen de error)
#   3. Resetea el contador: borrar results/gasto_acumulado.json y reiniciar
# ──────────────────────────────────────────────────────────────────────────
#
# ESTADO: Presupuesto agotado en Ciclo 4 (~$9.65 tracker).
# Para continuar: recarga creditos en console.anthropic.com,
# luego actualiza PRESUPUESTO_MAXIMO_USD al nuevo saldo y borra gasto_acumulado.json
#
PRESUPUESTO_MAXIMO_USD  = 50.0   # ← ACTUALIZAR al saldo real tras recargar
PRESUPUESTO_ALERTA_USD  = 35.0   # avisa cuando el tracker llegue aqui
PRESUPUESTO_PITIDO_USD  = 45.0   # pitidos cuando quede poco
# Costo real por ciclo completo (8 agentes con Opus 4.7 + thinking): ~$8-12 USD
_ALERTA_ENVIADA  = False         # interno, no editar
_PITIDO_ENVIADO  = False         # interno, no editar

# ============================================================
#  MODO OUTREACH — EMAILS A UNIVERSIDADES
# ============================================================
# TRUE  = modo seguro: los emails se PREPARAN pero NUNCA se envían solos.
#         Para enviarlos: python scripts/enviar_emails_outreach.py
#         (pide confirmación manual paso a paso)
# FALSE = modo auto: envía automáticamente (NO RECOMENDADO sin IP protection)
OUTREACH_MODO_MANUAL = True    # <- MANTENER EN True hasta tener patente provisional

# ============================================================
#  APIS OPCIONALES (no requeridas para ciclos básicos)
# ============================================================
# El sistema avisa por email cuándo cada una es necesaria.
# Rellenar la api_key cuando estés listo para activar esa capacidad.
APIS_OPCIONALES = {
    "nvidia_bionemo": {
        "descripcion": "DiffDock ML docking (R²=0.73) — más preciso que PSSM",
        "api_key": _os_early.getenv("NVIDIA_BIONEMO_KEY", ""),
        "nivel_confianza_min": 0,
        "ganancia_pct": 2,
        "costo_usd": 0,
    },
    "ncbi_key": {
        "descripcion": "PubMed rate limit aumentado (3 req/s -> 10 req/s)",
        "api_key": _os_early.getenv("NCBI_API_KEY", ""),
        "nivel_confianza_min": 0,
        "ganancia_pct": 0,
        "costo_usd": 0,
    },
    "google_colab_gpu": {
        "descripcion": "GPU para OpenMM 100ns real (72%->80% confianza)",
        "api_key": "",          # No API key — proceso manual en colab.google.com
        "nivel_confianza_min": 1,
        "ganancia_pct": 8,
        "costo_usd": 10,        # Google Colab Pro $10/mes
    },
    "aws_gpu": {
        "descripcion": "GPU dedicada AWS/Lambda Labs para MD real extendida",
        "api_key": "",          # AWS Access Key ID
        "secret_key": "",       # AWS Secret Access Key
        "nivel_confianza_min": 1,
        "ganancia_pct": 8,
        "costo_usd": 96,        # p3.2xlarge ~$46 o Lambda A10 ~$12
    },
    "openai_o3": {
        "descripcion": "OpenAI o3 para validación cruzada de estructura proteica",
        "api_key": "",          # platform.openai.com
        "nivel_confianza_min": 2,
        "ganancia_pct": 3,
        "costo_usd": 50,
    },
    "senadi_patente": {
        "descripcion": "Patente de Invencion SENADI Ecuador — ANTES de cualquier outreach",
        "api_key": "",          # No API — tramite en senadi.gob.ec (~$150-300 USD)
        "nivel_confianza_min": 0,
        "ganancia_pct": 0,
        "costo_usd": 200,       # ~$150-300 USD tarifa personas naturales
    },
    "kaggle_gpu": {
        "descripcion": "GPU T4/P100 Kaggle — 30h/semana GRATIS para OpenMM 100ns real",
        "api_key": _os_early.getenv("KAGGLE_API_TOKEN", ""),   # kaggle.com -> Settings -> Create New Token
        "username": _os_early.getenv("KAGGLE_USERNAME", ""),   # tu usuario de Kaggle
        "nivel_confianza_min": 1,
        "ganancia_pct": 8,      # mismo +8% que Colab Pro pero SIN COSTO
        "costo_usd": 0,         # GRATIS — 30 horas/semana
    },
    "huggingface_gpu": {
        "descripcion": "HuggingFace — ESMFold estructura proteica + ProtT5 embeddings",
        "api_key": _os_early.getenv("HF_TOKEN", ""),           # huggingface.co/settings/tokens
        "nivel_confianza_min": 0,
        "ganancia_pct": 2,      # +2%: estructura proteica más precisa para docking
        "costo_usd": 0,         # GRATIS con cuenta gratuita
    },
    "bindingdb": {
        "descripcion": "BindingDB — afinidades medidas experimentalmente (Ki, IC50 real)",
        "api_key": "INTEGRATED", 
        "nivel_confianza_min": 0,
        "ganancia_pct": 3,
        "costo_usd": 0,
    },
    "swissadme": {
        "descripcion": "SwissADME/DataWarrior — simulación profunda de toxicidad hepática y ADME",
        "api_key": "INTEGRATED",
        "nivel_confianza_min": 0,
        "ganancia_pct": 4,
        "costo_usd": 0,
    },
}

# ============================================================
#  PARÁMETROS DE EJECUCIÓN CONTINUA
# ============================================================
CICLO_HORAS           = 1                          # ACELERADO: Ciclo cada 1 hora para obtener Blueprint rápido
EMAIL_HORAS           = 8                          # cada cuántas horas manda reporte por email
MAX_ARTICULOS_PUBMED  = 200                        # por búsqueda
GUARDAR_RESULTADOS    = True

# ============================================================
#  OBJETIVO CIENTÍFICO CENTRAL
# ============================================================
# ── MULTI-AI CONFIGURATION ──────────────────────────────────────────────────
import os as _os

MULTI_AI_CONFIG = {
    "providers": {
        "claude": {
            "api_key": _os.getenv("ANTHROPIC_API_KEY", ""),
            "models": {
                "primary":   "claude-opus-4-7",           # Opus 4.7 (máxima potencia)
                "secondary": "claude-sonnet-4-6",          # Sonnet 4.6 (velocidad/costo)
                "fallback":  "claude-haiku-4-5-20251001",  # Haiku (mínimo costo)
            },
            "base_url": "https://api.anthropic.com",
            "priority": 1,
            "always_fallback": True,
        },
        "gemini": {
            "api_key": _os.getenv("GEMINI_API_KEY", ""),
            "models": {
                "primary": "gemini-2.5-pro",
                "fallback": "gemini-2.0-flash",
            },
            "base_url": "https://generativelanguage.googleapis.com",
            "priority": 2,
            "always_fallback": False,
            "free_tier_limit_per_day": 200_000,
        },
        "openai": {
            "api_key": _os.getenv("OPENAI_API_KEY", ""),
            "models": {
                "primary": "o3",
                "fallback": "gpt-4o",
            },
            "base_url": "https://api.openai.com/v1",
            "priority": 3,
            "always_fallback": False,
        },
        "deepseek": {
            # POLÍTICA DE USO SEGURO:
            # DeepSeek almacena datos en China (Ley de Inteligencia Nacional 2017).
            # USO PERMITIDO: solo como último recurso para Agente 1 (literatura pública PubMed).
            # NUNCA para síntesis interna, diseño de vacuna, epítopos ni análisis propietarios.
            # Claude tiene always_fallback=True → en la práctica DeepSeek solo se usa si
            # Gemini, Claude Y OpenAI fallan al mismo tiempo (caso extremadamente raro).
            "api_key": _os.getenv("DEEPSEEK_API_KEY", ""),
            "models": {
                "primary": "deepseek-chat",    # deepseek-r2 aún no disponible públicamente
                "fallback": "deepseek-chat",
            },
            "base_url": "https://api.deepseek.com/v1",
            "priority": 4,
            "always_fallback": False,
        },
    },
    # Proveedor primario por agente
    "agent_preferred_provider": {
        # GEMINI (tier gratuito): SOLO búsqueda de literatura pública.
        # Google puede usar inputs/outputs para entrenar sus modelos.
        # NO enviar diseños propietarios, candidatos de vacuna ni síntesis internas.
        1:  "gemini",   # Literatura — busca papers públicos (PubMed, bioRxiv) ✓ seguro
        # CLAUDE (Anthropic): todo lo propietario. Anthropic no entrena con datos de API.
        2:  "claude",   # Genómica — análisis de mutaciones propietario → Claude
        3:  "claude",   # ARNm — diseño de vacuna propietario → Claude
        4:  "claude",   # Inmunología — epítopos candidatos propietarios → Claude
        5:  "claude",   # Bioinformática — análisis AlphaFold/docking propietario → Claude
        6:  "claude",   # Clínico — estrategia regulatoria propietaria → Claude
        7:  "deepseek", # Farmacología — ChEMBL/OpenTargets públicos ✓ seguro (no PI propietaria)
        8:  "claude",   # Director — BLUEPRINT, síntesis crítica → Claude siempre
        9:  "claude",   # GEO Datasets — análisis de expresión propietario → Claude
        10: "claude",   # Evolución — estrategia interna propietaria → Claude
    },
    # DeepSeek al final del fallback: solo alcanzable si Gemini + Claude + OpenAI fallan.
    # Claude tiene always_fallback=True → protege todos los agentes 2-10.
    # DeepSeek solo podría procesar consultas del Agente 1 (literatura pública) en caso extremo.
    "fallback_order": ["claude", "gemini", "openai", "deepseek"],
    "availability_cache_minutes": 10,
    "routing_log_file": "results/routing_log.json",
}

OBJETIVO = """
╔══════════════════════════════════════════════════════════════════════════════╗
║           MISIÓN CONN-CURE — OBJETIVO CIENTÍFICO CENTRAL                   ║
╚══════════════════════════════════════════════════════════════════════════════╝

OBJETIVO SUPREMO:
  Encontrar una CURA para los adenomas productores de aldosterona (APA) del
  Síndrome de Conn / Hiperaldosteronismo Primario — que logre la REGRESIÓN o
  ELIMINACIÓN del adenoma, no solo el control de sus síntomas.

  La cura puede ser inmediata (el adenoma desaparece rápido) o por ciclo de
  tratamiento (el adenoma regresa progresivamente durante semanas/meses).
  Lo esencial es que AL TERMINAR EL TRATAMIENTO el adenoma no exista.

POR QUÉ NO ES SUFICIENTE EL TRATAMIENTO ACTUAL:
  - Baxdrostat / Espironolactona / Eplerenona → reducen aldosterona
    pero el adenoma PERSISTE. Al suspenderlos, el problema vuelve.
    Son tratamientos de control, NO curas.
  - La cirugía (adrenalectomía) es la ÚNICA cura actual, pero:
    → Requiere anestesia general y riesgos quirúrgicos
    → Exige hospitales terciarios especializados (no accesibles para todos)
    → Solo cura al 50-60% de pacientes (el 40% sigue hipertenso)
    → Imposible en APA bilateral (eliminar ambas adrenales = insuficiencia adrenal)
    → Muchos pacientes rechazan la cirugía o no son candidatos médicos
  - Por todo esto, existe una necesidad médica NO CUBIERTA para la mayoría
    de la población mundial con Síndrome de Conn.

SOLUCIONES A INVESTIGAR (en orden de prioridad):

  PRIORIDAD 1 — Vacuna terapéutica ARNm multi-epítopo:
    → Activa linfocitos T citotóxicos (CTL/CD8+) contra células del adenoma
    → Dianas: KCNJ5-G151R (neoantígeno), CYP11B2 (TAA), CACNA1D (mutante)
    → LNP con tropismo adrenal (MC2R/SR-B1 targeting)
    → Combinable con anti-PD1 (Pembrolizumab) para maximizar respuesta T-cell
    → Resultado esperado: eliminación inmunológica del adenoma en 3-6 meses

  PRIORIDAD 2 — Fármacos pro-apoptóticos del adenoma:
    → Compuestos que induzcan apoptosis selectiva en células CYP11B2+
    → Drug repurposing: metformina (anti-proliferativa), statinas, osilodrostat
    → Inhibidores DYRK1B, inhibidores WNT/β-catenina (CTNNB1-mutante APAs)
    → Resultado esperado: reducción progresiva del adenoma en 2-12 meses

  PRIORIDAD 3 — Terapia génica y edición molecular:
    → CRISPR via ARNm: corregir mutación KCNJ5 in situ → adenoma deja de crecer
    → Oligonucleótidos antisentido (ASO) contra CYP11B2 mRNA
    → CAR-T cells con receptor anti-CYP11B2 para destrucción selectiva

  PRIORIDAD 4 — Drug repurposing urgente (a corto plazo):
    → Compuestos aprobados por FDA/EMA con evidencia de regresión tumoral adrenal
    → Candidatos: sotorasib, adagrasib (si mutación RAS), everolimus (mTOR),
      mitotane (a dosis bajas), abiraterona (modula esteroidogénesis)

DEFINICIÓN DE ÉXITO (criterios de aprobación para pasar a wet-lab):
  1. El adenoma reduce su tamaño ≥50% en imagen (TC/RM) tras el tratamiento
  2. Aldosterona sérica normaliza sin fármaco supresor continuo
  3. Cortisol y función adrenal normal preservados (sin insuficiencia adrenal)
  4. Toxicidad sistémica aceptable (off-targets mínimos)
  5. Aplicable a pacientes sin acceso a cirugía especializada

DIANAS MOLECULARES PRIMARIAS:
  - CYP11B2 (aldosterona sintasa) — sobreexpresada en APA (100% de casos)
  - KCNJ5 mutante (G151R / L168R) — en ~40% de APAs
  - CACNA1D mutante — en ~10% de APAs
  - ATP1A1 / ATP2B3 — en ~5% de APAs
  - WNT/β-catenina (CTNNB1) — en APAs con fenotipo agresivo / unilateral

ROL DE BAXDROSTAT EN EL PROYECTO:
  Baxdrostat NO es la cura — es el agente PUENTE/ADYUVANTE:
  → Controla la hipertensión y aldosterona MIENTRAS la terapia curativa actúa
  → Reduce la carga tumoral funcional (menos aldosterona → menos daño orgánico)
  → Combinado con la vacuna: el paciente está protegido durante los 3-6 meses
     que tarda la respuesta inmune en eliminar el adenoma
  → Puede retirarse una vez confirmada la regresión del adenoma
"""
