"""
Sistema de reportes automáticos por email para el proyecto CONN-CURE.
Envía reportes periódicos a ale.zam.flo@gmail.com
"""
import smtplib
import ssl
import datetime
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
import config


def _lista_destinatarios() -> list[str]:
    """Devuelve siempre una lista de destinatarios, sea cual sea el formato en config."""
    dest = getattr(config, "EMAIL_DESTINATARIOS", None) or getattr(config, "EMAIL_DESTINATARIO", None)
    if isinstance(dest, str):
        return [dest]
    return list(dest) if dest else []


def enviar_email(asunto: str, cuerpo_html: str, archivos_adjuntos: list[Path] = None) -> bool:
    """Envía email con reporte del sistema CONN-CURE a todos los destinatarios configurados."""
    destinatarios = _lista_destinatarios()
    if not destinatarios:
        print("[✗] Sin destinatarios configurados en config.EMAIL_DESTINATARIOS")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = asunto
        msg["From"]    = config.EMAIL_REMITENTE
        msg["To"]      = ", ".join(destinatarios)   # visible en el encabezado del correo

        # Versión HTML
        html_completo = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; }}
  h1 {{ color: #1a237e; border-bottom: 3px solid #1a237e; }}
  h2 {{ color: #283593; }}
  h3 {{ color: #3949ab; }}
  .hallazgo {{ background: #e8eaf6; padding: 10px; margin: 5px 0; border-radius: 5px; }}
  .urgente {{ background: #ffebee; border-left: 5px solid #f44336; padding: 10px; }}
  .importante {{ background: #e8f5e9; border-left: 5px solid #4caf50; padding: 10px; }}
  .accion {{ background: #fff3e0; border-left: 5px solid #ff9800; padding: 10px; }}
  .footer {{ color: #666; font-size: 12px; border-top: 1px solid #ccc; margin-top: 20px; }}
  code {{ background: #f5f5f5; padding: 2px 5px; border-radius: 3px; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
  th {{ background: #3949ab; color: white; }}
</style>
</head>
<body>
<h1>CONN-CURE &mdash; Reporte del Sistema Multi-Agente</h1>
<p><strong>Fecha:</strong> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
<p><strong>Objetivo:</strong> Priorizar hipotesis in silico sobre APA para revision experta</p>
<hr>
{cuerpo_html}
<div class="footer">
<p>Sistema CONN-CURE Multi-Agent Research Platform v1.0<br>
Enviado a: {", ".join(destinatarios)}<br>
Este es un proyecto de investigacion cientifica computacional.</p>
</div>
</body>
</html>
"""
        msg.attach(MIMEText(html_completo, "html"))

        # Adjuntos
        if archivos_adjuntos:
            for ruta in archivos_adjuntos[:5]:
                if ruta.exists() and ruta.stat().st_size < 5_000_000:
                    with open(ruta, "rb") as f:
                        parte = MIMEBase("application", "octet-stream")
                        parte.set_payload(f.read())
                    encoders.encode_base64(parte)
                    parte.add_header("Content-Disposition", f"attachment; filename={ruta.name}")
                    msg.attach(parte)

        context = ssl.create_default_context()
        with smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT) as server:
            server.ehlo()
            server.starttls(context=context)
            server.login(config.EMAIL_REMITENTE, config.EMAIL_PASSWORD)
            # sendmail acepta lista — entrega una copia a cada destinatario
            server.sendmail(config.EMAIL_REMITENTE, destinatarios, msg.as_string())

        print(f"[OK] Email enviado a {len(destinatarios)} destinatario(s): {', '.join(destinatarios)}")
        return True

    except Exception as e:
        print(f"[ERROR] Enviando email: {e}")
        print("     Verifica EMAIL_REMITENTE, EMAIL_PASSWORD (App Password Gmail)")
        return False


def generar_html_reporte(
    ciclo: int,
    hallazgos_todos: list[dict],
    resumen_agentes: dict,
    proxima_ejecucion: str,
) -> str:
    """Genera HTML del reporte periódico."""

    # Sección de hallazgos
    html_hallazgos = ""
    for h in hallazgos_todos[-30:]:  # últimos 30
        tipo = h.get("tipo", "HALLAZGO")
        color_class = "importante" if tipo in ["ARNm_DESIGN", "BLUEPRINT"] else "hallazgo"
        html_hallazgos += f"""
<div class="{color_class}">
<strong>[{tipo}]</strong> {h.get('agente','')} — {h.get('descripcion','')}<br>
<em>Evidencia: {h.get('evidencia','')}</em><br>
<strong>Acción sugerida: {h.get('accion_sugerida','')}</strong>
</div>
"""

    # Sección resúmenes por agente
    html_agentes = ""
    for nombre_agente, resumen in resumen_agentes.items():
        html_agentes += f"""
<h3>{nombre_agente}</h3>
<p>{resumen[:800]}...</p>
"""

    html = f"""
<h2>📊 Ciclo #{ciclo} — Resumen Ejecutivo</h2>
<p>Total de hallazgos acumulados: <strong>{len(hallazgos_todos)}</strong></p>
<p>Próxima ejecución automática: <strong>{proxima_ejecucion}</strong></p>

<h2>🔑 Hallazgos Más Importantes</h2>
{html_hallazgos}

<h2>📋 Estado de los Agentes</h2>
{html_agentes}

<div class="accion">
<h3>⚡ ACCIÓN INMEDIATA RECOMENDADA</h3>
<p>Basado en el análisis del ciclo #{ciclo}, el equipo de agentes recomienda:</p>
<ol>
  <li>Descargar dataset GEO GSE60042 (RNA-seq de APA) y ejecutar análisis diferencial en Galaxy</li>
  <li>Acceder a IEDB.org y ejecutar predicción NetMHCpan con péptidos de KCNJ5-G151R</li>
  <li>Descargar AutoDock Vina + PyMOL y preparar docking de baxdrostat vs CYP11B2 (AlphaFold)</li>
  <li>Contactar laboratorio con celulas NCI-H295R para revisar que evidencia externa seria necesaria</li>
  <li>Revisar artículos identificados como TOP PRIORITY en los resultados adjuntos</li>
</ol>
</div>

<h2>🗺️ Hoja de Ruta — Estado Actual</h2>
<table>
<tr><th>Fase</th><th>Estado</th><th>Acción</th></tr>
<tr><td>Analisis computacional</td><td>🟡 En progreso</td><td>Completar pipeline GEO - NetMHCpan - rutas ARNm conceptuales</td></tr>
<tr><td>Diseno ARNm conceptual</td><td>🟡 Hipotesis</td><td>Revisar estructura secundaria con NUPACK si la ruta lo requiere</td></tr>
<tr><td>Evidencia externa in vitro</td><td>🔴 Pendiente</td><td>Requiere colaborador, controles y pregunta falsable</td></tr>
<tr><td>Evidencia externa in vivo</td><td>🔴 Pendiente</td><td>No avanzar sin evidencia previa suficiente</td></tr>
<tr><td>Ruta regulatoria</td><td>🔴 No aplica aun</td><td>Solo revisar despues de evidencia externa robusta</td></tr>
</table>
"""
    return html


def enviar_reporte_inicial() -> bool:
    """Envía el primer email cuando el sistema arranca."""
    asunto = "🔬 CONN-CURE iniciado - hipotesis APA in silico"
    html = """
<div class="importante">
<h2>✅ El Sistema Multi-Agente CONN-CURE ha sido activado</h2>
<p>8 agentes de inteligencia artificial especializados estan trabajando en paralelo para
priorizar hipotesis APA in silico y documentar que evidencia externa falta.</p>
</div>

<h2>🤖 Agentes Activos</h2>
<ul>
  <li>📚 Agente 1 — Literatura Científica (PubMed, bioRxiv, Europe PMC)</li>
  <li>🧬 Agente 2 — Genómica Molecular (KCNJ5, CYP11B2, CACNA1D, ATP1A1)</li>
  <li>💉 Agente 3 — Diseño ARNm conceptual (secuencias, LNP, neoantigenos)</li>
  <li>🛡️ Agente 4 — Inmunología y Respuesta Inmune (CTL, NK, epítopos)</li>
  <li>💻 Agente 5 — Bioinformática Computacional (AlphaFold, docking, TCGA)</li>
  <li>📋 Agente 6 — Revision clinica/regulatoria como contexto</li>
  <li>💊 Agente 7 — Farmacología y Drug Repurposing (baxdrostat, combinaciones)</li>
  <li>🏆 Agente 8 — Director Científico (síntesis y blueprint definitivo)</li>
</ul>

<h2>🎯 Objetivo Central</h2>
<p>Generar <strong>hipotesis ARNm / peptido-HLA</strong> y rutas de evidencia externa
para revision experta, sin asumir seguridad ni uso directo.</p>

<h2>⏰ Próximo Reporte</h2>
<p>Recibirás un reporte detallado cada 8 horas con los hallazgos más importantes.</p>
"""
    return enviar_email(asunto, html)
