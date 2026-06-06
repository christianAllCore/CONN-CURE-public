"""
CONN-CURE — Balance Scraper de Anthropic Console
Lee el saldo real de créditos desde console.anthropic.com SIN consumir tokens.

Primera vez: abre browser visible → tú haces login manualmente → guarda cookies.
Siguientes:  headless invisible, lee saldo en ~8s, cierra.

Requiere: pip install playwright && python -m playwright install chromium

Uso:
    python tools/balance_scraper.py                    # diagnóstico manual
    from tools.balance_scraper import leer_saldo_anthropic
    saldo = leer_saldo_anthropic()    # retorna float o None
"""
import json
import time
import sys
import re
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
COOKIES_FILE   = ROOT / "results" / ".anthropic_session.json"
BALANCE_CACHE  = ROOT / "results" / "anthropic_balance.json"

_CONSOLE_URL   = "https://console.anthropic.com"
_BILLING_URL   = "https://console.anthropic.com/settings/billing"


# ── Detectar si Playwright está instalado ─────────────────────────────────────

def _playwright_disponible() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def _instrucciones_instalacion():
    print("\n  Para activar el balance scraper instala Playwright:")
    print("  pip install playwright")
    print("  python -m playwright install chromium")
    print("  (descarga ~150MB de Chromium — solo una vez)\n")


# ── Leer saldo desde el HTML de la página ─────────────────────────────────────

def _extraer_saldo(page) -> Optional[float]:
    """
    Extrae el saldo de créditos de la página de billing de Anthropic.
    Intenta varias estrategias por si cambia el HTML.
    """
    # Estrategia 1: texto del sidebar "Créditos X,XX USD" o "Credits X.XX USD"
    try:
        # Buscar el elemento con el saldo en la barra lateral
        for selector in [
            "text=/Créditos/",
            "text=/Credits/",
            "[data-testid='credit-balance']",
            ".credit-balance",
        ]:
            try:
                el = page.locator(selector).first
                if el.count() > 0:
                    txt = el.text_content(timeout=2000) or ""
                    nums = re.findall(r"[\d]+[,.][\d]+", txt.replace(",", "."))
                    if nums:
                        return float(nums[0])
            except Exception:
                continue
    except Exception:
        pass

    # Estrategia 2: buscar el patrón numérico en todo el texto del body
    try:
        body_text = page.locator("body").text_content(timeout=5000) or ""
        # Buscar patrones como "9,67 USD" o "9.67 USD" o "$9.67"
        patrones = [
            r"([\d]+[,\.][\d]{2})\s*US\$",
            r"([\d]+[,\.][\d]{2})\s*USD",
            r"\$([\d]+[,\.][\d]{2})",
            r"Cr[eé]ditos\s+([\d]+[,\.][\d]+)",
            r"Credits\s+([\d]+[,\.][\d]+)",
        ]
        for patron in patrones:
            matches = re.findall(patron, body_text)
            if matches:
                valor = matches[0].replace(",", ".")
                saldo = float(valor)
                if 0.0 < saldo < 10000:  # rango razonable de saldo
                    return saldo
    except Exception:
        pass

    return None


# ── Sesión y cookies ──────────────────────────────────────────────────────────

def _guardar_cookies(context):
    COOKIES_FILE.parent.mkdir(parents=True, exist_ok=True)
    cookies = context.cookies()
    COOKIES_FILE.write_text(json.dumps(cookies, ensure_ascii=False, indent=2), encoding="utf-8")


def _cargar_cookies(context) -> bool:
    if not COOKIES_FILE.exists():
        return False
    try:
        cookies = json.loads(COOKIES_FILE.read_text(encoding="utf-8"))
        context.add_cookies(cookies)
        return True
    except Exception:
        return False


def _sesion_expirada(page) -> bool:
    """Verifica si la sesión expiró leyendo la URL actual."""
    try:
        url = page.url
        return "login" in url or "signin" in url or "auth" in url
    except Exception:
        return True


# ── Función principal ─────────────────────────────────────────────────────────

def leer_saldo_anthropic(forzar_login: bool = False, verbose: bool = True) -> Optional[float]:
    """
    Lee el saldo real de créditos de console.anthropic.com.

    Retorna: float (ej: 9.67) o None si falla.

    Primera vez (sin cookies guardadas): abre browser visible para login manual.
    Siguientes: headless invisible, ~8 segundos.
    """
    if not _playwright_disponible():
        if verbose:
            print("  [Balance] Playwright no instalado.")
            _instrucciones_instalacion()
        return None

    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

    tiene_cookies = COOKIES_FILE.exists() and not forzar_login
    headless      = tiene_cookies  # visible solo si necesita login

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=headless,
            args=["--no-sandbox", "--disable-gpu"] if headless else [],
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )

        if tiene_cookies:
            _cargar_cookies(context)

        page = context.new_page()

        try:
            if verbose and not headless:
                print("\n  [Balance] Abriendo browser para login manual...")
                print("  [Balance] Inicia sesión en console.anthropic.com y espera...")

            page.goto(_BILLING_URL, timeout=30_000)
            page.wait_for_load_state("networkidle", timeout=20_000)

            # Verificar si se redirigió a login
            if _sesion_expirada(page):
                if headless:
                    # Sesión expirada — reabrir en modo visible para nuevo login
                    if verbose:
                        print("  [Balance] Sesión expirada. Abriendo browser para nuevo login...")
                    browser.close()
                    return leer_saldo_anthropic(forzar_login=True, verbose=verbose)
                else:
                    # Modo visible — esperar hasta que el usuario complete el login
                    if verbose:
                        print("  [Balance] Esperando que completes el login (máx. 3 min)...")
                    for _ in range(36):  # 36 × 5s = 3 min
                        time.sleep(5)
                        if not _sesion_expirada(page):
                            break
                    else:
                        if verbose:
                            print("  [Balance] Timeout esperando login.")
                        browser.close()
                        return None

                    # Login completado — navegar a billing
                    page.goto(_BILLING_URL, timeout=30_000)
                    page.wait_for_load_state("networkidle", timeout=20_000)

            # Guardar/actualizar cookies para la próxima vez
            _guardar_cookies(context)

            # Esperar a que cargue el saldo (puede tardar un momento)
            time.sleep(2)

            saldo = _extraer_saldo(page)

            if saldo is not None:
                _guardar_balance_cache(saldo)
                if verbose:
                    print(f"  [Balance] Saldo Anthropic: ${saldo:.2f} USD")
            else:
                if verbose:
                    print("  [Balance] No se pudo leer el saldo en la página.")
                    print("  [Balance] Consulta manualmente: console.anthropic.com/settings/billing")

            browser.close()
            return saldo

        except PWTimeout:
            if verbose:
                print("  [Balance] Timeout — la página tardó demasiado.")
            browser.close()
            return None
        except Exception as e:
            if verbose:
                print(f"  [Balance] Error: {str(e)[:120]}")
            try:
                browser.close()
            except Exception:
                pass
            return None


def _guardar_balance_cache(saldo: float):
    """Guarda el saldo leído con timestamp para el dashboard."""
    import datetime
    BALANCE_CACHE.parent.mkdir(parents=True, exist_ok=True)
    datos = {
        "saldo_usd":      saldo,
        "leido_en":       datetime.datetime.now().isoformat(),
        "fuente":         "console.anthropic.com (scraper)",
        "nota":           "Saldo real — no estimación. Se actualiza al llamar leer_saldo_anthropic()",
    }
    BALANCE_CACHE.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def leer_saldo_cache() -> Optional[dict]:
    """
    Lee el último saldo guardado sin abrir el browser.
    Retorna None si no hay cache o si tiene más de 1 hora.
    """
    if not BALANCE_CACHE.exists():
        return None
    try:
        import datetime
        datos = json.loads(BALANCE_CACHE.read_text(encoding="utf-8"))
        leido = datetime.datetime.fromisoformat(datos["leido_en"])
        edad  = (datetime.datetime.now() - leido).total_seconds()
        if edad > 3600:  # más de 1 hora → desactualizado
            datos["desactualizado"] = True
        return datos
    except Exception:
        return None


def borrar_sesion():
    """Borra las cookies guardadas — fuerza nuevo login la próxima vez."""
    if COOKIES_FILE.exists():
        COOKIES_FILE.unlink()
        print("  [Balance] Sesión borrada. El próximo scrape pedirá login.")


# ── Ejecución directa ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Leer saldo de créditos Anthropic")
    parser.add_argument("--nuevo-login", action="store_true",
                        help="Forzar nuevo login (borrar sesión guardada)")
    parser.add_argument("--borrar-sesion", action="store_true",
                        help="Solo borrar cookies guardadas")
    args = parser.parse_args()

    if args.borrar_sesion:
        borrar_sesion()
        sys.exit(0)

    if not _playwright_disponible():
        print("\n  Playwright no está instalado.")
        _instrucciones_instalacion()
        sys.exit(1)

    print("=" * 50)
    print("  CONN-CURE · Balance Scraper Anthropic")
    print("=" * 50)

    saldo = leer_saldo_anthropic(forzar_login=args.nuevo_login, verbose=True)

    if saldo is not None:
        print(f"\n  Saldo real: ${saldo:.2f} USD")
        print(f"  Guardado en: {BALANCE_CACHE}")
        print(f"\n  Para actualizar config.py:")
        print(f"    PRESUPUESTO_MAXIMO_USD = {saldo:.2f}")
    else:
        print("\n  No se pudo obtener el saldo.")
        print("  Verifica manualmente: console.anthropic.com/settings/billing")
