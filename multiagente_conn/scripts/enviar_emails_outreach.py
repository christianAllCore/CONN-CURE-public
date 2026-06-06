"""
enviar_emails_outreach.py — Proceso MANUAL para enviar emails a universidades.

EJECUTAR SOLO cuando:
  1. Tengas número de patente provisional (SENADI Ecuador o USPTO)
  2. Hayas revisado y aprobado cada email individualmente
  3. Estés listo para iniciar el proceso de outreach

USO:
  python scripts/enviar_emails_outreach.py             # Modo interactivo (recomendado)
  python scripts/enviar_emails_outreach.py --lista     # Solo muestra la lista de grupos
  python scripts/enviar_emails_outreach.py --nda-only  # Solo envía los NDAs (sin blueprint)
  python scripts/enviar_emails_outreach.py --tier 1    # Solo grupos Tier 1 (los más importantes)

FLUJO RECOMENDADO:
  Paso 1: python scripts/enviar_emails_outreach.py --lista   (revisar quién está en la lista)
  Paso 2: Ejecutar sin flags y responder las preguntas de confirmación una por una
"""

import sys
import os
import argparse
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
import datetime
import json

# Setup path
SCRIPT_DIR = Path(__file__).parent
ROOT       = SCRIPT_DIR.parent
sys.path.insert(0, str(ROOT))

import config
from tools.university_outreach import GRUPOS_INVESTIGACION, generar_email, generar_ndas_todos


# ─────────────────────────────────────────────────────────────────────────────
#  VERIFICACIONES DE SEGURIDAD PREVIAS AL ENVÍO
# ─────────────────────────────────────────────────────────────────────────────

def verificar_prereqs() -> tuple[bool, list[str]]:
    """
    Verifica que se cumplan todos los prerequisitos antes de enviar.
    Retorna (puede_continuar, lista_de_problemas).
    """
    problemas = []
    advertencias = []

    # 1. Verificar que OUTREACH_MODO_MANUAL está activo (este script lo maneja)
    if not getattr(config, "OUTREACH_MODO_MANUAL", True):
        advertencias.append(
            "OUTREACH_MODO_MANUAL=False en config.py. "
            "Este script lo ignora — siempre requiere confirmacion manual."
        )

    # 2. Verificar documento de invención
    ip_dir = ROOT / "results" / "ip_protection"
    docs_invencion = list(ip_dir.glob("INVENCION_DOCUMENTO_*.txt")) if ip_dir.exists() else []
    if not docs_invencion:
        problemas.append(
            "No se encontro INVENCION_DOCUMENTO_*.txt en results/ip_protection/. "
            "Ejecutar main.py al menos 1 ciclo para generar el documento de invencion."
        )

    # 3. Verificar emails generados
    emails_path = ROOT / "results" / "reportes" / "emails_outreach.md"
    if not emails_path.exists():
        problemas.append(
            "No se encontro emails_outreach.md. "
            "Ejecutar main.py con Agent 15 para generar los emails."
        )

    # 4. Verificar NDAs generados
    ndas_dir = ROOT / "results" / "ip_protection" / "NDAs"
    ndas = list(ndas_dir.glob("*.txt")) if ndas_dir.exists() else []
    if len(ndas) == 0:
        problemas.append(
            "No se encontraron NDAs en results/ip_protection/NDAs/. "
            "Ejecutar main.py con Agent 15 para generar los NDAs."
        )

    # 5. Verificar que EMAIL_PASSWORD está configurado
    if "PON_TU" in config.EMAIL_PASSWORD or not config.EMAIL_PASSWORD:
        problemas.append(
            "EMAIL_PASSWORD no configurado en config.py. "
            "Se necesita contraseña de aplicacion Gmail para enviar."
        )

    return len(problemas) == 0, problemas


def preguntar_numero_patente() -> str:
    """Pide al usuario el número de patente provisional."""
    print("\n" + "=" * 60)
    print("  VERIFICACION DE PATENTE PROVISIONAL")
    print("=" * 60)
    print()
    print("  IMPORTANTE: Los emails deben incluir 'Patent Pending'.")
    print("  Si no tienes numero de patente, los emails NO deben enviarse.")
    print()
    print("  Opciones:")
    print("  1. Tengo numero SENADI Ecuador: SP-XXXX-XXXX")
    print("  2. Tengo numero USPTO: App. No. XX/XXX,XXX")
    print("  3. No tengo numero (salir y tramitar primero)")
    print()

    while True:
        resp = input("  Elige opcion (1/2/3) o pega el numero de solicitud: ").strip()
        if resp == "3" or resp.lower() in ("salir", "exit", "no"):
            print()
            print("  [CORRECTO] Tramita la patente primero:")
            print("  -> SENADI Ecuador: senadi.gob.ec -> Patentes -> Solicitud de Patente (~$150-300 USD)")
            print("  -> USPTO: efs.uspto.gov -> Provisional Application (para cobertura EEUU)")
            print()
            return ""
        elif resp in ("1", "2"):
            num = input("  Pega el numero de solicitud: ").strip()
            if num:
                return num
        elif len(resp) > 5:
            return resp
        else:
            print("  Entrada no valida. Intenta de nuevo.")


# ─────────────────────────────────────────────────────────────────────────────
#  MODO LISTA (--lista)
# ─────────────────────────────────────────────────────────────────────────────

def mostrar_lista(tier: int = None):
    """Muestra la lista de grupos de investigación."""
    print("\n" + "=" * 70)
    print("  GRUPOS DE INVESTIGACION — CONN-CURE OUTREACH")
    print("=" * 70)

    grupos_a_mostrar = GRUPOS_INVESTIGACION
    if tier:
        grupos_a_mostrar = [g for g in GRUPOS_INVESTIGACION if g["tier"] == tier]

    for i, g in enumerate(grupos_a_mostrar, 1):
        estado_nda = ""
        nda_path = ROOT / "results" / "ip_protection" / "NDAs"
        # Buscar NDA para este grupo
        import re as _re
        nombre_corto = _re.sub(r'[^A-Za-z0-9_]', '_', g["nombre"].split(",")[0])[:25]
        ndas_match = list(nda_path.glob(f"NDA_{nombre_corto}*.txt")) if nda_path.exists() else []
        estado_nda = "[NDA listo]" if ndas_match else "[NDA pendiente]"

        print(f"\n  [{i}] Tier {g['tier']} | {g['nombre']}")
        print(f"       {g['institucion'][:60]}")
        print(f"       Email: {g['email']}")
        print(f"       P(respuesta): {g['probabilidad_respuesta']}")
        print(f"       {estado_nda}")

    print()
    print(f"  Total: {len(grupos_a_mostrar)} grupos")
    print("=" * 70)


# ─────────────────────────────────────────────────────────────────────────────
#  ENVÍO INDIVIDUAL CON CONFIRMACIÓN
# ─────────────────────────────────────────────────────────────────────────────

def enviar_email_smtp(para: str, asunto: str, cuerpo_html: str,
                      adjuntos: list[Path] = None) -> bool:
    """Envía un email vía SMTP Gmail."""
    try:
        msg = MIMEMultipart("mixed")
        msg["From"]    = config.EMAIL_REMITENTE
        msg["To"]      = para
        msg["Subject"] = asunto

        msg.attach(MIMEText(cuerpo_html, "html", "utf-8"))

        if adjuntos:
            for ruta in adjuntos:
                if ruta.exists():
                    with open(ruta, "rb") as f:
                        parte = MIMEBase("application", "octet-stream")
                        parte.set_payload(f.read())
                    encoders.encode_base64(parte)
                    parte.add_header(
                        "Content-Disposition",
                        f"attachment; filename={ruta.name}"
                    )
                    msg.attach(parte)

        with smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT) as server:
            server.starttls()
            server.login(config.EMAIL_REMITENTE, config.EMAIL_PASSWORD)
            server.sendmail(config.EMAIL_REMITENTE, para, msg.as_string())

        return True
    except Exception as e:
        print(f"  [ERROR SMTP] {e}")
        return False


def procesar_grupo_interactivo(grupo: dict, num_patente: str,
                                modo_solo_nda: bool = False,
                                idioma: str = "EN") -> dict:
    """
    Muestra el email para un grupo y pide confirmación antes de enviar.
    Retorna dict con resultado del envío.
    """
    nombre = grupo["nombre"].split(",")[0]
    print()
    print("─" * 60)
    print(f"  GRUPO: {grupo['nombre']}")
    print(f"  Institución: {grupo['institucion'][:55]}")
    print(f"  Email: {grupo['email']}")
    print(f"  Por qué contactar: {grupo['por_que_contactar'][:80]}...")
    print("─" * 60)

    # Buscar NDA para este grupo
    nda_dir = ROOT / "results" / "ip_protection" / "NDAs"
    import re
    nombre_safe = re.sub(r'[^A-Za-z0-9_]', '_', nombre)[:25]
    ndas_match = list(nda_dir.glob(f"NDA_{nombre_safe}*.txt")) if nda_dir.exists() else []
    ruta_nda = ndas_match[0] if ndas_match else None

    # Generar email con número de patente
    email_data = generar_email(grupo, idioma=idioma, adjuntar_blueprint=not modo_solo_nda)

    # Añadir número de patente al cuerpo si existe
    cuerpo = email_data["cuerpo"]
    if num_patente and "Patent Pending" not in cuerpo:
        cuerpo = cuerpo.replace(
            "CONN-CURE Project — Independent Researcher",
            f"CONN-CURE Project — Independent Researcher\nPatent Pending, App. No. {num_patente}"
        )
    if num_patente and "Patente en trámite" not in cuerpo:
        cuerpo = cuerpo.replace(
            "Proyecto CONN-CURE — Investigador Independiente",
            f"Proyecto CONN-CURE — Investigador Independiente\nPatente en trámite: {num_patente}"
        )

    print()
    print(f"  ASUNTO: {email_data['asunto'][:80]}...")
    print()
    print("  CUERPO (primeras 400 chars):")
    print("  " + cuerpo[:400].replace("\n", "\n  "))
    print()

    if ruta_nda:
        print(f"  ADJUNTO NDA: {ruta_nda.name}")
    else:
        print("  ADVERTENCIA: No se encontro NDA para este grupo. Continuarás sin NDA adjunto.")
    print()

    # Mostrar opciones
    print("  Opciones:")
    print("  [s] Enviar ahora")
    print("  [v] Ver email completo antes de enviar")
    print("  [e] Editar asunto")
    print("  [n] Saltar este grupo")
    print("  [q] Salir del proceso")
    print()

    while True:
        resp = input("  > ").strip().lower()

        if resp == "q":
            return {"enviado": False, "accion": "quit"}

        elif resp == "n":
            print(f"  [SALTADO] {nombre}")
            return {"enviado": False, "accion": "skip"}

        elif resp == "v":
            print()
            print("  CUERPO COMPLETO:")
            print("  " + cuerpo.replace("\n", "\n  "))
            print()
            continue

        elif resp == "e":
            nuevo_asunto = input("  Nuevo asunto: ").strip()
            if nuevo_asunto:
                email_data["asunto"] = nuevo_asunto
            continue

        elif resp == "s":
            print(f"  Enviando a {grupo['email']}...")
            adjuntos = [ruta_nda] if ruta_nda else []
            cuerpo_html = f"<pre style='font-family:Arial;font-size:13px'>{cuerpo}</pre>"

            ok = enviar_email_smtp(
                para=grupo["email"],
                asunto=email_data["asunto"],
                cuerpo_html=cuerpo_html,
                adjuntos=adjuntos,
            )

            if ok:
                print(f"  [OK] Enviado a {grupo['email']}")
                # Guardar log
                log_dir = ROOT / "results" / "outreach_log"
                log_dir.mkdir(parents=True, exist_ok=True)
                log_entry = {
                    "timestamp": datetime.datetime.now().isoformat(),
                    "grupo": grupo["nombre"],
                    "email": grupo["email"],
                    "asunto": email_data["asunto"],
                    "con_nda": bool(ruta_nda),
                    "num_patente": num_patente,
                }
                log_file = log_dir / f"outreach_{datetime.datetime.now().strftime('%Y%m%d')}.jsonl"
                with open(log_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
                return {"enviado": True, "accion": "sent"}
            else:
                print(f"  [FALLO] No se pudo enviar a {grupo['email']}")
                return {"enviado": False, "accion": "error"}

        else:
            print("  Opcion no valida. Usa s/v/e/n/q")


# ─────────────────────────────────────────────────────────────────────────────
#  MODO INTERACTIVO PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

def modo_interactivo(tier: int = None, solo_nda: bool = False, idioma: str = "EN"):
    """Proceso interactivo de envío email por email con confirmación."""

    print()
    print("=" * 70)
    print("  CONN-CURE — ENVIO DE EMAILS A UNIVERSIDADES (MODO MANUAL)")
    print("=" * 70)
    print()
    print("  Este proceso envia emails UNO POR UNO y pide confirmacion para cada uno.")
    print("  Puedes revisar, editar o saltar cualquier email.")
    print()

    # ── Verificar prerequisitos ─────────────────────────────────────────────
    puede, problemas = verificar_prereqs()
    if problemas:
        print("  PROBLEMAS ENCONTRADOS — Resolver antes de continuar:")
        for p in problemas:
            print(f"  -> {p}")
        if not puede:
            print()
            print("  ABORTANDO — Resolver los problemas primero.")
            return

    # ── Preguntar número de patente ────────────────────────────────────────
    print()
    num_patente = preguntar_numero_patente()
    if not num_patente:
        print("  ABORTANDO — Tramitar la patente provisional primero.")
        return

    print(f"\n  Numero de solicitud: {num_patente}")
    print(f"  Se incluira en todos los emails como 'Patent Pending, {num_patente}'")
    print()

    # ── Seleccionar grupos ─────────────────────────────────────────────────
    grupos = GRUPOS_INVESTIGACION
    if tier:
        grupos = [g for g in GRUPOS_INVESTIGACION if g["tier"] == tier]
    # Ordenar por tier y probabilidad
    grupos = sorted(grupos, key=lambda g: (g["tier"], g["nombre"]))

    print(f"  Grupos a procesar: {len(grupos)}")
    print(f"  Modo: {'Solo NDAs (sin blueprint)' if solo_nda else 'Email completo'}")
    print(f"  Idioma: {'Inglés' if idioma == 'EN' else 'Español'}")
    print()
    print("  Presiona ENTER para comenzar o Ctrl+C para cancelar...")
    input()

    # ── Generar NDAs si no existen ─────────────────────────────────────────
    nda_dir = ROOT / "results" / "ip_protection" / "NDAs"
    if not nda_dir.exists() or len(list(nda_dir.glob("*.txt"))) == 0:
        print("  Generando NDAs...")
        generar_ndas_todos(idioma=idioma)

    # ── Proceso grupo por grupo ────────────────────────────────────────────
    enviados  = []
    saltados  = []
    errores   = []

    for i, grupo in enumerate(grupos, 1):
        print(f"\n  [{i}/{len(grupos)}] Procesando: {grupo['nombre'].split(',')[0]}")
        resultado = procesar_grupo_interactivo(
            grupo, num_patente, modo_solo_nda=solo_nda, idioma=idioma
        )

        if resultado.get("accion") == "quit":
            print("\n  [INTERRUMPIDO] Proceso detenido por el usuario.")
            break
        elif resultado.get("enviado"):
            enviados.append(grupo["nombre"])
        elif resultado.get("accion") == "error":
            errores.append(grupo["nombre"])
        else:
            saltados.append(grupo["nombre"])

    # ── Resumen final ───────────────────────────────────────────────────────
    print()
    print("=" * 60)
    print("  RESUMEN DEL PROCESO DE OUTREACH")
    print("=" * 60)
    print(f"  Enviados exitosamente: {len(enviados)}")
    for e in enviados:
        print(f"    [OK] {e}")
    print(f"  Saltados: {len(saltados)}")
    print(f"  Errores: {len(errores)}")
    if enviados:
        print()
        print(f"  Log guardado en: results/outreach_log/")
        print()
        print("  PROXIMOS PASOS:")
        print("  1. Esperar respuesta (tipicamente 1-3 semanas para Tier 1)")
        print("  2. Si responden con interes: enviar NDA por separado para firma")
        print("  3. Solo tras firma NDA: compartir el blueprint HTML completo")
        print("  4. Proponer call de 20 minutos para presentar el proyecto")
    print("=" * 60)


# ─────────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="CONN-CURE — Envio manual de emails a universidades"
    )
    parser.add_argument("--lista",    action="store_true", help="Solo muestra la lista de grupos")
    parser.add_argument("--nda-only", action="store_true", help="Solo adjunta NDA, sin blueprint")
    parser.add_argument("--tier",     type=int, choices=[1, 2, 3],
                        help="Solo procesar grupos de un tier específico")
    parser.add_argument("--idioma",   choices=["EN", "ES"], default="EN",
                        help="Idioma de los emails (EN por defecto)")
    args = parser.parse_args()

    if args.lista:
        mostrar_lista(tier=args.tier)
    else:
        modo_interactivo(
            tier=args.tier,
            solo_nda=args.nda_only,
            idioma=args.idioma,
        )
