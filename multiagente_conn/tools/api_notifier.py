"""
api_notifier.py — Monitorea qué APIs opcionales se necesitan y cuándo.

El sistema avisa por email exactamente cuando una API o recurso es necesario,
en qué nivel de confianza activa beneficio real, cuánto cuesta, y cómo configurarla.

DISEÑO:
  - Cada API tiene un umbral de "se_necesita_en_nivel" (0-4)
  - El notificador compara el nivel actual con el umbral
  - Genera alertas ordenadas por urgencia en el email de reporte
  - NO envía nada solo — todo es informativo para el usuario
"""
import json
from pathlib import Path
from typing import Optional
import config

ROOT = Path(__file__).parent.parent

# ─────────────────────────────────────────────────────────────────────────────
#  DEFINICIÓN MAESTRA DE APIS OPCIONALES
#  (fuente de verdad — sincronizado con config.APIS_OPCIONALES)
# ─────────────────────────────────────────────────────────────────────────────

APIS_META = {
    "nvidia_bionemo": {
        "nombre": "NVIDIA BioNeMo / DiffDock",
        "descripcion": "Docking molecular ML (DiffDock 2024) — más preciso que PSSM analítico",
        "nivel_activacion": 0,         # disponible desde ya (gratis)
        "ganancia_confianza_pct": 2,   # +2% sobre docking actual
        "costo_usd": 0,
        "costo_descripcion": "GRATIS — requiere registro",
        "urgencia": "MEDIA",
        "instrucciones": (
            "1. Ir a build.nvidia.com/mit/diffdock\n"
            "2. Registrar cuenta NVIDIA Developer (gratis)\n"
            "3. Generar API key en 'API Keys' section\n"
            "4. Pegar en config.py: APIS_OPCIONALES['nvidia_bionemo']['api_key'] = 'nvapi-...'"
        ),
        "beneficio": "Docking R²=0.73 vs 0.71 actual — candidatos elite más fiables",
        "tiempo_activacion": "15 minutos",
    },
    "ncbi_key": {
        "nombre": "NCBI/PubMed API Key",
        "descripcion": "Aumenta rate limit de PubMed de 3 req/s a 10 req/s — más artículos por ciclo",
        "nivel_activacion": 0,
        "ganancia_confianza_pct": 0,
        "costo_usd": 0,
        "costo_descripcion": "GRATIS — requiere registro en NCBI",
        "urgencia": "BAJA",
        "instrucciones": (
            "1. Ir a ncbi.nlm.nih.gov/account\n"
            "2. Crear cuenta NCBI gratuita\n"
            "3. API key: account settings -> API Key Management\n"
            "4. Pegar en config.py: NCBI_API_KEY = 'tu_key_aqui'"
        ),
        "beneficio": "Agente 1 procesa 3x más artículos por ciclo sin errores de rate limit",
        "tiempo_activacion": "10 minutos",
    },
    "google_colab_gpu": {
        "nombre": "Google Colab Pro (GPU)",
        "descripcion": "GPU T4/A100 para dinámica molecular OpenMM real (50-100 ns de simulación)",
        "nivel_activacion": 1,         # necesario para pasar de 72% a 80%
        "ganancia_confianza_pct": 8,   # +8% — salta de MD analítica a MD real
        "costo_usd": 10,
        "costo_descripcion": "$10/mes Google Colab Pro",
        "urgencia": "ALTA",
        "instrucciones": (
            "1. Ir a colab.research.google.com\n"
            "2. Conectar cuenta Google -> Menú -> Colab Pro -> $9.99/mes\n"
            "3. Crear notebook nuevo\n"
            "4. Runtime -> Change Runtime Type -> GPU (T4 o A100)\n"
            "5. Copiar el protocolo de tools/openmm_simulator.py\n"
            "6. !pip install openmm\n"
            "7. Ejecutar ejecutar_minimizacion_openmm() con los péptidos elite\n"
            "NO se necesita config.py — es un proceso externo manual"
        ),
        "beneficio": "Sube confianza MD: 65% (analítico) -> 80% (real 100ns). Tm y RMSD validados.",
        "tiempo_activacion": "3 días de simulación",
    },
    "aws_gpu": {
        "nombre": "AWS p3.2xlarge / Lambda Labs A10 GPU",
        "descripcion": "GPU dedicada para OpenMM 100ns + AlphaFold3 local si se requiere",
        "nivel_activacion": 1,
        "ganancia_confianza_pct": 8,
        "costo_usd": 96,
        "costo_descripcion": "AWS: $3.06/hr x 15hr = $46 | Lambda Labs: $0.60/hr x 20hr = $12",
        "urgencia": "MEDIA",
        "instrucciones": (
            "OPCIÓN BARATA — Lambda Labs (recomendado):\n"
            "1. Ir a lambdalabs.com -> Create Account\n"
            "2. Launch Instance -> A10 ($0.60/hr)\n"
            "3. SSH: ssh ubuntu@IP\n"
            "4. pip install openmm\n"
            "5. Correr protocolo de openmm_simulator.py\n"
            "6. Terminar instancia cuando termine (para no cobrar)\n\n"
            "OPCIÓN AWS (más documentación):\n"
            "1. console.aws.amazon.com -> EC2 -> Launch Instance\n"
            "2. Deep Learning AMI -> p3.2xlarge\n"
            "3. OpenMM pre-instalado en la AMI\n"
            "Para configurar en el sistema: APIS_OPCIONALES['aws_gpu']['api_key'] = 'AKID...'"
        ),
        "beneficio": "Misma ganancia que Colab Pro pero más rápido y controlable. 100ns en 8-12h.",
        "tiempo_activacion": "1-2 días de simulación",
    },
    "vdjdb_api": {
        "nombre": "VDJdb API (TCR repertoire)",
        "descripcion": "Base de datos de TCR específicos de epítopos validados — ya integrado gratis",
        "nivel_activacion": 0,
        "ganancia_confianza_pct": 1,
        "costo_usd": 0,
        "costo_descripcion": "GRATIS — sin registro",
        "urgencia": "BAJA",
        "instrucciones": (
            "Ya integrado en Agent 14 (TCR Repertoire).\n"
            "URL: vdjdb.cdr3.net/api/database\n"
            "No requiere configuración adicional."
        ),
        "beneficio": "Valida si los epítopos candidatos tienen TCRs conocidos en la base de datos",
        "tiempo_activacion": "Ya activo",
    },
    "openai_o3": {
        "nombre": "OpenAI o3",
        "descripcion": "Análisis estructural adicional de proteínas para validación cruzada",
        "nivel_activacion": 2,         # necesario para pasar de 80% a 83%
        "ganancia_confianza_pct": 3,
        "costo_usd": 50,
        "costo_descripcion": "~$50/ciclo si se usa para análisis extendido",
        "urgencia": "BAJA",
        "instrucciones": (
            "1. Ir a platform.openai.com -> API Keys\n"
            "2. Pegar en config.py: MULTI_AI_CONFIG['providers']['openai']['api_key'] = 'sk-...'\n"
            "NOTA: No es necesario en los primeros 2 niveles de confianza."
        ),
        "beneficio": "Validación cruzada de predicciones de estructura con modelo independiente",
        "tiempo_activacion": "Inmediato",
    },
    "kaggle_gpu": {
        "nombre": "Kaggle GPU (T4/P100) — 30h/semana GRATIS",
        "descripcion": "GPU gratuita para OpenMM 100ns real — mejor opcion para subir de 72% a 80%",
        "nivel_activacion": 1,         # necesario para pasar de 72% a 80%
        "ganancia_confianza_pct": 8,   # +8% igual que Colab Pro pero SIN COSTO
        "costo_usd": 0,
        "costo_descripcion": "GRATIS — 30 horas/semana con cuenta Kaggle",
        "urgencia": "ALTA",
        "instrucciones": (
            "1. Ir a kaggle.com -> Settings -> API -> Create New Token\n"
            "2. Abrir el archivo kaggle.json descargado (NO necesitas moverlo a ninguna parte)\n"
            "3. Copiar 'username' y 'key' al archivo .env del proyecto:\n"
            "      KAGGLE_USERNAME=tu_usuario\n"
            "      KAGGLE_KEY=tu_token_de_32_caracteres\n"
            "4. pip install kaggle\n"
            "5. Ejecutar: python tools/kaggle_gpu_runner.py\n"
            "6. El runner gestiona la simulacion y descarga resultados a results/md_real/\n"
            "Horas disponibles: 30h/semana (suficiente para 3-4 runs de 100ns)"
        ),
        "beneficio": "MD real 100ns GRATIS: confianza MD 65% -> 80%. Misma ganancia que Colab Pro pero $0.",
        "tiempo_activacion": "3-5 dias de simulacion (30h GPU T4)",
    },
    "huggingface_gpu": {
        "nombre": "HuggingFace — ESMFold + ProtT5 (GRATIS)",
        "descripcion": "Estructura proteica ESMFold y embeddings ProtT5 para validar epítopos",
        "nivel_activacion": 0,         # disponible desde ya (mejora docking inmediatamente)
        "ganancia_confianza_pct": 2,   # +2% sobre docking actual (mejor estructura objetivo)
        "costo_usd": 0,
        "costo_descripcion": "GRATIS — Inference API con cuenta HuggingFace",
        "urgencia": "MEDIA",
        "instrucciones": (
            "1. Ir a huggingface.co -> Settings -> Access Tokens -> New Token\n"
            "2. Tipo: 'write' (para usar modelos con API)\n"
            "3. Pegar HF_TOKEN en .env (NO en config.py)\n"
            "4. pip install huggingface_hub\n"
            "Modelos utiles para CONN-CURE:\n"
            "   ESMFold: facebook/esmfold_v1 — estructura 3D de epítopos candidatos\n"
            "   ProtT5: Rostlab/prot_t5_xl_uniref50 — embeddings de secuencias peptídicas\n"
            "   ProGen2: hugohrban/progen2-small — generación de variantes de epítopos"
        ),
        "beneficio": "Estructura 3D de epítopos sin AlphaFold local. Valida geometría antes de docking.",
        "tiempo_activacion": "Inmediato — API online",
    },
    "bindingdb": {
        "nombre": "BindingDB — Afinidades experimentales Ki/IC50",
        "descripcion": "Base de datos de afinidades medidas experimentalmente para candidatos farmacologicos",
        "nivel_activacion": 0,
        "ganancia_confianza_pct": 3,
        "costo_usd": 0,
        "costo_descripcion": "GRATIS — integrado sin registro",
        "urgencia": "MEDIA",
        "instrucciones": (
            "Ya integrado via bio_apis.py y chembl_drug_search.py.\n"
            "URL: bindingdb.org/bind/index.jsp\n"
            "Aporta Ki/IC50 reales para Baxdrostat y candidatos de triple terapia.\n"
            "No requiere API key — acceso publico REST."
        ),
        "beneficio": "+3% confianza: valida predicciones de docking con afinidades medidas en lab.",
        "tiempo_activacion": "Inmediato — ya integrado",
    },
    "swissadme": {
        "nombre": "SwissADME — Toxicidad ADME y propiedades farmacologicas",
        "descripcion": "Simulacion profunda de ADME, toxicidad hepatica, BBB, bioavailability oral",
        "nivel_activacion": 0,
        "ganancia_confianza_pct": 4,
        "costo_usd": 0,
        "costo_descripcion": "GRATIS — integrado sin registro",
        "urgencia": "MEDIA",
        "instrucciones": (
            "Acceso via tools/admet_calculator.py (ya implementado).\n"
            "URL directo: swissadme.ch\n"
            "Calcular para Baxdrostat (IC50=3.7nM): Lipinski, Veber, PAINS, toxicidad.\n"
            "No requiere API key — servicio REST gratuito."
        ),
        "beneficio": "+4% confianza: perfil ADME completo de la triple terapia (vacuna+Baxdrostat+anti-PD1).",
        "tiempo_activacion": "Inmediato — ya integrado",
    },
    "senadi_patente": {
        "nombre": "SENADI Ecuador — Patente de Invencion",
        "descripcion": "Proteccion IP antes de contactar cualquier universidad o empresa",
        "nivel_activacion": 0,         # NECESARIO ANTES DE CUALQUIER OUTREACH
        "ganancia_confianza_pct": 0,
        "costo_usd": 150,              # ~$150-300 USD en SENADI Ecuador
        "costo_descripcion": "~$150-300 USD en senadi.gob.ec (personas naturales)",
        "urgencia": "CRITICA",
        "instrucciones": (
            "ANTES DE ENVIAR CUALQUIER EMAIL A UNIVERSIDADES:\n"
            "1. Ir a senadi.gob.ec -> Patentes -> Solicitud de Patente de Invencion\n"
            "2. Crear cuenta gratuita en el sistema en linea\n"
            "3. Adjuntar el documento INVENCION_DOCUMENTO_*.txt (ya generado)\n"
            "4. Pagar ~$150-300 USD (tarifa personas naturales)\n"
            "5. Recibes numero de solicitud en 5-15 dias habiles: EC XXXX-XXXX\n"
            "6. Ese numero va en los emails: 'Patent Pending, SENADI EC XXXX-XXXX'\n\n"
            "EXTENSION INTERNACIONAL: Desde SENADI -> PCT/WIPO (150 paises, ~$1,500-3,000 USD)\n"
            "Asistencia gratuita: info@senadi.gob.ec | (02) 294-1000"
        ),
        "beneficio": "PROTECCION LEGAL — sin esto, cualquier disclosure puede invalidar la patente",
        "tiempo_activacion": "5-15 dias habiles para numero de solicitud",
    },
}


# ─────────────────────────────────────────────────────────────────────────────
#  VERIFICACIÓN DE ESTADO ACTUAL DE APIs
# ─────────────────────────────────────────────────────────────────────────────

def verificar_apis_configuradas() -> dict:
    """
    Verifica qué APIs opcionales están configuradas en config.py.
    Retorna dict con estado de cada API.
    """
    apis_opcional = getattr(config, "APIS_OPCIONALES", {})
    estado = {}

    for nombre, meta in APIS_META.items():
        key = apis_opcional.get(nombre, {}).get("api_key", "")
        configurada = bool(key and "PON_TU" not in key and len(key) > 5)

        # Casos especiales
        configurada_override = None

        if nombre == "vdjdb_api":
            configurada_override = True                              # siempre disponible
        elif nombre in ("bindingdb", "swissadme"):
            configurada_override = True                              # integrados, sin key
        elif nombre == "google_colab_gpu":
            # Activo si hay resultados de MD real O si kaggle_gpu ya está configurado
            # (Kaggle ofrece el mismo +8% gratis — no hace falta Colab también)
            kaggle_key = apis_opcional.get("kaggle_gpu", {}).get("api_key", "")
            kaggle_activo = bool(kaggle_key and "REVOCA" not in kaggle_key and len(kaggle_key) > 10)
            md_real = ROOT / "results" / "reportes"
            md_ok = any(md_real.glob("*openmm*")) if md_real.exists() else False
            configurada_override = md_ok or kaggle_activo
        elif nombre == "senadi_patente":
            ip_dir = ROOT / "results" / "ip_protection"
            configurada_override = any(ip_dir.glob("INVENCION_DOCUMENTO_*.txt")) if ip_dir.exists() else False

        if configurada_override is not None:
            estado[nombre] = {
                **meta,
                "configurada": configurada_override,
                "key_presente": False,
            }
        else:
            estado[nombre] = {
                **meta,
                "configurada": configurada,
                "key_presente": configurada,
            }

    return estado


def obtener_alertas_por_nivel(nivel_actual: int = 0) -> list[dict]:
    """
    Retorna las APIs que se necesitan para el nivel actual o el siguiente.
    Ordenadas por urgencia: CRITICA > ALTA > MEDIA > BAJA.
    """
    estado = verificar_apis_configuradas()
    alertas = []

    ORDEN_URGENCIA = {"CRITICA": 0, "ALTA": 1, "MEDIA": 2, "BAJA": 3}

    for nombre, info in estado.items():
        nivel_req = info.get("nivel_activacion", 99)
        # Mostrar si: ya debería estar activa (nivel_req <= nivel_actual + 1)
        if nivel_req <= nivel_actual + 1 and not info.get("configurada", False):
            alertas.append({
                "nombre": nombre,
                "nombre_display": info["nombre"],
                "urgencia": info["urgencia"],
                "costo": info["costo_descripcion"],
                "ganancia": info["ganancia_confianza_pct"],
                "beneficio": info["beneficio"],
                "instrucciones": info["instrucciones"],
                "tiempo": info["tiempo_activacion"],
            })

    alertas.sort(key=lambda x: ORDEN_URGENCIA.get(x["urgencia"], 99))
    return alertas


def obtener_apis_activas() -> list[str]:
    """Retorna los nombres de APIs ya configuradas."""
    estado = verificar_apis_configuradas()
    return [nombre for nombre, info in estado.items() if info.get("configurada", False)]


# ─────────────────────────────────────────────────────────────────────────────
#  GENERADOR DE SECCIÓN HTML PARA EMAIL
# ─────────────────────────────────────────────────────────────────────────────

def generar_seccion_html_apis(nivel_actual: int, confianza_pct: float, ciclo: int) -> str:
    """
    Genera una sección HTML lista para insertar en el email de reporte.
    Muestra:
      - Estado de protección IP (CRITICA si no está)
      - APIs pendientes ordenadas por urgencia
      - APIs ya activas (confirmación positiva)
      - Próximo paso más barato y más impactante
    """
    alertas = obtener_alertas_por_nivel(nivel_actual)
    activas = obtener_apis_activas()

    COLOR_URGENCIA = {
        "CRITICA": "#b71c1c",
        "ALTA":    "#e65100",
        "MEDIA":   "#1565c0",
        "BAJA":    "#2e7d32",
    }
    BG_URGENCIA = {
        "CRITICA": "#ffebee",
        "ALTA":    "#fff3e0",
        "MEDIA":   "#e3f2fd",
        "BAJA":    "#e8f5e9",
    }

    # ── Bloque de alerta crítica (IP protection) ──────────────────────────
    ip_alerta = ""
    ip_configurada = "senadi_patente" not in [a["nombre"] for a in alertas]
    if not ip_configurada:
        ip_alerta = """
<div style="background:#b71c1c;color:white;padding:14px;border-radius:6px;margin-bottom:16px;font-size:13px">
<strong>&#x26A0; ACCION CRITICA ANTES DE CONTINUAR:</strong><br>
Obtener Patente de Invencion SENADI Ecuador (~$150-300 USD en senadi.gob.ec) ANTES de enviar emails a universidades.<br>
El documento INVENCION_DOCUMENTO_*.txt ya fue generado en <code>results/ip_protection/</code>.<br>
Sin patente: cualquier disclosure puede invalidar tus derechos. <strong>Costo de no hacerlo: perder todo.</strong>
</div>"""

    # ── Tabla de alertas de APIs pendientes ─────────────────────────────
    filas_alertas = ""
    for a in alertas:
        if a["nombre"] == "senadi_patente":
            continue  # ya mostrado arriba como alerta critica
        color  = COLOR_URGENCIA.get(a["urgencia"], "#333")
        bg     = BG_URGENCIA.get(a["urgencia"], "#fff")
        ganancia_str = f"+{a['ganancia']}% confianza" if a["ganancia"] > 0 else "Protección legal"
        instrucciones_short = a["instrucciones"][:200].replace("\n", "<br>")
        filas_alertas += f"""
<tr style="background:{bg}">
  <td style="padding:8px;font-weight:bold;color:{color};white-space:nowrap">{a['urgencia']}</td>
  <td style="padding:8px;font-weight:bold">{a['nombre_display']}</td>
  <td style="padding:8px">{a['costo']}</td>
  <td style="padding:8px;color:#1b5e20;font-weight:bold">{ganancia_str}</td>
  <td style="padding:8px;font-size:11px">{a['beneficio'][:100]}</td>
  <td style="padding:8px;font-size:10px;color:#555">{a['tiempo']}</td>
</tr>"""

    tabla_alertas = ""
    if filas_alertas:
        tabla_alertas = f"""
<h3 style="color:#1a237e;font-size:14px;margin-top:16px">APIs y recursos pendientes (ordenados por urgencia):</h3>
<table style="border-collapse:collapse;width:100%;font-size:12px">
<tr style="background:#283593;color:white">
  <th style="padding:6px">Urgencia</th>
  <th style="padding:6px">Recurso</th>
  <th style="padding:6px">Costo</th>
  <th style="padding:6px">Ganancia</th>
  <th style="padding:6px">Beneficio</th>
  <th style="padding:6px">Tiempo</th>
</tr>
{filas_alertas}
</table>"""

    # ── APIs ya activas ───────────────────────────────────────────────────
    activas_display = APIS_META.get
    filas_activas = ""
    for nombre in activas:
        meta = APIS_META.get(nombre, {})
        filas_activas += (
            f'<span style="background:#e8f5e9;border:1px solid #4caf50;'
            f'border-radius:12px;padding:3px 10px;margin:3px;display:inline-block;'
            f'font-size:11px;color:#2e7d32">'
            f'&#x2714; {meta.get("nombre", nombre)}</span>'
        )

    activas_html = ""
    if activas:
        activas_html = f"""
<div style="margin-top:12px">
<strong style="font-size:12px;color:#2e7d32">APIs/recursos ya activos:</strong><br>
{filas_activas}
</div>"""

    # ── Próximo paso más barato/impactante ──────────────────────────────
    proximo_html = ""
    if alertas:
        # Filtrar por ganancia > 0 y encontrar el más barato
        con_ganancia = [a for a in alertas if a["ganancia"] > 0]
        if con_ganancia:
            # Ordenar por costo (costo_usd más bajo con mayor ganancia)
            estado = verificar_apis_configuradas()
            baratos_impacto = sorted(
                con_ganancia,
                key=lambda a: (
                    APIS_META.get(a["nombre"], {}).get("costo_usd", 999),
                    -a["ganancia"]
                )
            )
            mejor = baratos_impacto[0]
            proximo_html = f"""
<div style="background:#fff9c4;border:2px solid #f9a825;border-radius:6px;padding:12px;margin-top:12px;font-size:12px">
<strong>&#x1F3AF; PROXIMO PASO MAS BARATO CON MAYOR IMPACTO:</strong><br>
<strong>{mejor['nombre_display']}</strong> &mdash; {mejor['costo']} &mdash; ganancia: +{mejor['ganancia']}% confianza<br>
<em>{mejor['beneficio']}</em><br>
Tiempo para activar: {mejor['tiempo']}
</div>"""

    # ── Sección de outreach (recordatorio de orden correcto) ─────────────
    outreach_modo = getattr(config, "OUTREACH_MODO_MANUAL", True)
    emails_dir = ROOT / "results" / "reportes" / "emails_outreach.md"
    ndas_dir   = ROOT / "results" / "ip_protection" / "NDAs"
    n_emails = len(list((ROOT / "results" / "reportes").glob("emails_*.md"))) if (ROOT / "results" / "reportes").exists() else 0
    n_ndas   = len(list(ndas_dir.glob("*.txt"))) if ndas_dir.exists() else 0

    outreach_html = f"""
<div style="background:#f3e5f5;border-left:4px solid #7b1fa2;padding:12px;margin-top:12px;font-size:12px">
<strong>&#x1F4E7; EMAILS DE OUTREACH A UNIVERSIDADES:</strong>
{'<span style="color:#2e7d32">MODO MANUAL ACTIVO</span> — Los emails NO se envian automaticamente.' if outreach_modo else '<span style="color:#c62828">MODO AUTO — cuidado</span>'}
<br>
{n_emails} archivo(s) de emails listos | {n_ndas} NDAs generados<br>
Ubicacion: <code>results/reportes/emails_outreach.md</code> | NDAs: <code>results/ip_protection/NDAs/</code><br>
<strong>Para enviar: ejecutar <code>python scripts/enviar_emails_outreach.py</code> (requiere confirmacion manual)</strong><br>
<em>Orden obligatorio: 1) Patente SENADI Ecuador -> 2) Enviar NDA al investigador -> 3) Esperar firma -> 4) Enviar blueprint</em>
</div>"""

    return f"""
<div style="background:#e8eaf6;border-left:6px solid #3949ab;padding:18px 20px;margin:20px 0;border-radius:4px">
<h2 style="color:#1a237e;margin-top:0;font-size:16px">
  &#x1F4CA; SECCION 5 — APIs, Recursos y Proximos Pasos (Ciclo #{ciclo})
</h2>
<p style="font-size:13px;color:#333">
<strong>Nivel de confianza computacional: {confianza_pct:.0f}%</strong> |
Nivel de hoja de ruta: {nivel_actual}/4 |
Objetivo Pre-IND FDA: 85%+ (alcanzable con GPU cloud + ELISPOT colaborador)
</p>

{ip_alerta}
{tabla_alertas}
{activas_html}
{proximo_html}
{outreach_html}
</div>"""


# ─────────────────────────────────────────────────────────────────────────────
#  FUNCIONES DE CONSOLA
# ─────────────────────────────────────────────────────────────────────────────

def imprimir_estado_apis():
    """Imprime el estado de todas las APIs en consola."""
    estado = verificar_apis_configuradas()
    print("\n" + "=" * 60)
    print("  ESTADO DE APIS Y RECURSOS OPCIONALES")
    print("=" * 60)
    for nombre, info in estado.items():
        estado_str = "[ACTIVA]   " if info.get("configurada") else "[PENDIENTE]"
        print(f"  {estado_str} {info['nombre']}")
        print(f"              Urgencia: {info['urgencia']} | Costo: {info['costo_descripcion']}")
        if info.get("ganancia_confianza_pct", 0) > 0:
            print(f"              Ganancia: +{info['ganancia_confianza_pct']}% confianza")
        print()
    print("=" * 60)


def resumen_apis_para_ia() -> str:
    """Resumen compacto para incluir en contexto de agentes."""
    alertas = obtener_alertas_por_nivel(nivel_actual=0)
    activas = obtener_apis_activas()
    criticas = [a for a in alertas if a["urgencia"] == "CRITICA"]
    altas    = [a for a in alertas if a["urgencia"] == "ALTA"]

    lineas = ["=== ESTADO APIS Y RECURSOS OPCIONALES ==="]
    if activas:
        lineas.append(f"Activas: {', '.join(activas)}")
    if criticas:
        lineas.append(f"CRITICA (hacer YA): {', '.join(a['nombre_display'] for a in criticas)}")
    if altas:
        lineas.append(f"ALTA prioridad: {', '.join(a['nombre_display'] for a in altas)}")
    lineas.append(f"Outreach modo: {'MANUAL (seguro)' if getattr(config, 'OUTREACH_MODO_MANUAL', True) else 'AUTO'}")
    return "\n".join(lineas)


GUIA_REGISTRO_APIS = """
================================================================================
 GUIA DE REGISTRO DE APIS — CONN-CURE (GRATUITAS PRIMERO)
================================================================================

========================================
 APIS GRATUITAS — HACER AHORA (0 USD)
========================================

── 1. ORCID (identificador científico permanente) ──────────────────────────────
   URL: orcid.org/register
   Tiempo: 5 minutos
   Pasos:
     1. Ir a orcid.org/register
     2. Rellenar: nombre, email (ale.zam.flo@gmail.com), contraseña
     3. Verificar email
     4. Anotar tu ORCID: 0000-XXXX-XXXX-XXXX
   Usar en: bioRxiv preprint, Google Scholar, ResearchGate, papers
   NO se configura en config.py — es tu identidad personal científica.

── 2. NCBI/PubMed API Key (más artículos por ciclo) ────────────────────────────
   URL: ncbi.nlm.nih.gov/account
   Tiempo: 10 minutos
   Pasos:
     1. Ir a ncbi.nlm.nih.gov/account -> "Register for an NCBI account"
     2. Usar email ale.zam.flo@gmail.com
     3. Verificar email
     4. Ir a: ncbi.nlm.nih.gov/account/settings -> "API Key Management"
     5. Click "Create an API Key"
     6. Copiar la key (formato: xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx)
   Configurar en config.py:
     NCBI_API_KEY = "tu_key_aqui"
   Beneficio: rate limit 3 req/s -> 10 req/s. Agente 1 obtiene 3x más artículos.

── 3. NVIDIA BioNeMo / DiffDock (docking ML más preciso) ───────────────────────
   URL: build.nvidia.com/mit/diffdock
   Tiempo: 15 minutos
   Pasos:
     1. Ir a build.nvidia.com
     2. Click "Sign In" -> "Create NVIDIA Developer Account" (gratis)
     3. Usar email ale.zam.flo@gmail.com
     4. Verificar email + completar perfil
     5. Ir a: build.nvidia.com/settings/api-keys
     6. Click "Generate Personal Key"
     7. Nombre: "CONN-CURE DiffDock"
     8. Copiar key (formato: nvapi-XXXXXXXXXXXXXXXXXXXXXXXX)
   Configurar en config.py:
     APIS_OPCIONALES['nvidia_bionemo']['api_key'] = 'nvapi-...'
   Beneficio: DiffDock R²=0.73 vs PSSM R²=0.71. Candidatos elite más fiables.
   Límite gratuito: 200 requests/día (suficiente para múltiples ciclos).

── 4. VDJdb (ya activo — sin registro necesario) ────────────────────────────────
   URL: vdjdb.cdr3.net
   Estado: YA INTEGRADO en Agent 14 (TCR Repertoire)
   No requiere API key ni registro.
   Beneficio: valida si los epítopos candidatos tienen TCRs conocidos.

── 5. SENADI Ecuador — Registro de Derechos de Autor (gratis) ───────────────────
   URL: senadi.gob.ec -> Derechos de Autor -> Registro de Obras
   Tiempo: 30-60 minutos + 5-15 dias habiles para certificado
   Contacto: info@senadi.gob.ec | (02) 294-1000
   Pasos:
     1. Ir a senadi.gob.ec -> Derechos de Autor -> Registro de Obras
     2. Crear cuenta gratuita
     3. Tipo de obra: "Obra literaria" (codigo fuente) + "Cientifica"
     4. Datos del autor: Alejandro Zamora Flores, ale.zam.flo@gmail.com, Ecuador
     5. Titulo: "Sistema Multi-Agente CONN-CURE para Diseno de Vacuna ARNm contra
        Sindrome de Conn — Protocolo Zamora"
     6. Adjuntar: el archivo ZIP del codigo fuente + Blueprint HTML
     7. Costo: GRATIS para personas naturales (obra cientifica sin fin de lucro)
     8. Recibes certificado digital con folio de registro
   Resultado: eres legalmente el unico autor registrado de la obra en Ecuador.
   Cobertura internacional: Convenio de Berna (179 paises) — automatica al registrar en Ecuador.
   NO reemplaza la patente — registra la obra, no el invento.

========================================
 APIS DE PAGO — ACTIVAR CUANDO SEA NECESARIO
========================================

── 6. Google Colab Pro (GPU para MD real) ───────────────────────────────────────
   URL: colab.research.google.com
   Costo: $9.99/mes USD
   Cuándo activar: cuando quieras subir de 72% a 80% de confianza
   Pasos:
     1. Ir a colab.research.google.com con tu cuenta Google
     2. Menú -> "Upgrade to Colab Pro"
     3. Pagar $9.99/mes con tarjeta
     4. Crear notebook nuevo
     5. Runtime -> Change Runtime Type -> GPU (T4 o A100)
     6. !pip install openmm
     7. Copiar el protocolo de tools/openmm_simulator.py
     8. Correr los péptidos elite del ciclo actual
   Sistema avisa cuando esto sea el siguiente paso urgente.

── 7. AWS p3.2xlarge / Lambda Labs A10 GPU ──────────────────────────────────────
   Lambda Labs (más barato — recomendado):
   URL: lambdalabs.com
   Costo: $0.60/hr (A10 GPU) — ~$12 para 100ns de MD
   Pasos:
     1. lambdalabs.com -> Create Account
     2. Añadir tarjeta de crédito
     3. Launch Instance -> A10 ($0.60/hr)
     4. Descargar SSH key
     5. SSH al servidor: ssh ubuntu@IP_ASIGNADA
     6. pip install openmm && python openmm_simulator.py
     7. APAGAR instancia cuando termine (cobra por hora)
   Cuándo activar: cuando Colab Pro no sea suficiente para 200ns+.

── 8. SENADI Ecuador — Patente de Invencion (no es API — es tramite CRITICO) ─────
   URL: senadi.gob.ec -> Patentes -> Solicitud de Patente de Invencion
   Costo: ~$150-300 USD para personas naturales en Ecuador
   Cuándo: ANTES de enviar cualquier email a universidades
   Asistencia gratuita: info@senadi.gob.ec | (02) 294-1000
   Pasos:
     1. Ir a senadi.gob.ec -> Patentes -> Solicitud de Patente de Invencion
     2. Crear cuenta gratuita en el sistema en linea
     3. Llenar formulario: datos del inventor, titulo, descripcion
     4. Adjuntar: INVENCION_DOCUMENTO_*.txt (ya generado en results/ip_protection/)
     5. Pagar ~$150-300 USD en linea o en ventanilla
     6. Recibes numero de solicitud en 5-15 dias habiles: EC XXXX-XXXX
     7. Ese numero va en los emails: "Patente en tramite, SENADI EC XXXX-XXXX"
   Extension a 150 paises: desde SENADI solicitar PCT/WIPO (~$1,500-3,000 USD)
   Este paso es el MAS IMPORTANTE antes de cualquier divulgacion.

================================================================================
 RESUMEN — ORDEN OPTIMO DE REGISTRO (desde Ecuador)
================================================================================

  HOY (30 min, $0):
    [1] orcid.org/register — identidad cientifica permanente
    [2] ncbi.nlm.nih.gov/account -> API key -> config.py NCBI_API_KEY
    [3] build.nvidia.com -> API key -> config.py APIS_OPCIONALES nvidia_bionemo

  ESTA SEMANA ($0):
    [4] senadi.gob.ec -> Derechos de Autor -> Registro de Obras (gratis)
        Proteccion automatica en 179 paises via Convenio de Berna

  ESTA SEMANA (~$150-300 USD):
    [5] senadi.gob.ec -> Patentes -> Solicitud de Patente de Invencion
        Adjuntar INVENCION_DOCUMENTO_*.txt ya generado
        Contacto asistencia: info@senadi.gob.ec

  CUANDO TENGAS NUMERO DE SOLICITUD SENADI:
    [6] biorxiv.org -> preprint con tu nombre (gratis)
    [7] Enviar emails con NDA: python scripts/enviar_emails_outreach.py
        (el sistema te pide el numero de solicitud antes de enviar)

  CUANDO QUIERAS SUBIR CONFIANZA A 80%:
    [8] colab.research.google.com -> Pro ($9.99/mes) -> MD real OpenMM
================================================================================
"""


def imprimir_guia_registro():
    """Imprime la guía de registro de APIs en consola."""
    print(GUIA_REGISTRO_APIS)


def guardar_guia_registro() -> Path:
    """Guarda la guía de registro de APIs en disco."""
    ruta = ROOT / "results" / "ip_protection" / "GUIA_REGISTRO_APIS.txt"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(GUIA_REGISTRO_APIS, encoding="utf-8")
    print(f"  [APIS] Guia de registro guardada: {ruta.name}")
    return ruta


if __name__ == "__main__":
    imprimir_estado_apis()
    print(resumen_apis_para_ia())
    print()
    imprimir_guia_registro()
