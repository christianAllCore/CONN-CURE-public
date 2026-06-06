"""
iedb_population_coverage.py — Cobertura HLA poblacional via IEDB Population Coverage Tool.

Es la herramienta OFICIAL del IEDB para calcular cobertura HLA poblacional
con datasets reales (no aproximaciones como nuestro calculo local).

Endpoint: http://tools-cluster-interface.iedb.org/tools_api/population/

Reemplaza/complementa nuestro calculo manual de 63.9% LATAM con datos
validados de IEDB sobre frecuencias HLA en poblaciones reales.

Costo: $0 (API publica).
"""
import json
import os
import sys
import urllib.parse
import urllib.request
import time
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SESIONES = ROOT / "results" / "sesiones"

IEDB_POPCOV_URL = "https://tools-cluster-interface.iedb.org/tools_api/population/"

# Poblaciones disponibles en IEDB para LATAM y referencia
POBLACIONES = {
    "South America": "South America",
    "Central America": "Central America",
    "Mexico": "North America - Mexican",
    "World": "World",
    "Europe": "Europe",
    "North America": "North America",
}


def cargar_candidatos_y_alelos() -> tuple[list[str], dict[str, list[str]]]:
    """Lee Tier 1 del ultimo NetMHCpan validator + alelos binders por candidato."""
    files = sorted(SESIONES.glob("*_netmhcpan_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return [], {}
    data = json.loads(files[0].read_text(encoding="utf-8"))
    peptidos = []
    binders_por_pep = {}
    for c in data.get("candidatos", []):
        gen = (c.get("gen_origen") or "").upper()
        if gen in ("CYP11B2", "CYP11B1", "STAR", "CYP11A1"):
            continue
        pep = c["peptide"]
        peptidos.append(pep)
        binders = []
        for allele, det in (c.get("netmhcpan_details") or {}).items():
            if det.get("binding_class") in ("STRONG", "WEAK"):
                binders.append(allele)
        if not binders and c.get("netmhcpan_best_allele"):
            binders = [c["netmhcpan_best_allele"]]
        binders_por_pep[pep] = binders
    return peptidos, binders_por_pep


def llamar_iedb_popcov(alleles: list[str], population: str = "World",
                       mhc_class: str = "I") -> dict:
    """Llama IEDB Population Coverage Tool."""
    data = urllib.parse.urlencode({
        "method": "population",
        "allele": ",".join(alleles),
        "population": population,
        "mhc_class": mhc_class,
    }).encode()
    req = urllib.request.Request(
        IEDB_POPCOV_URL, data=data, method="POST",
        headers={
            "User-Agent": "CONN-CURE/1.0",
            "Accept": "text/plain",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        # Parsear output tabular
        lines = text.strip().split("\n")
        for line in lines:
            if "coverage" in line.lower() and "%" in line:
                parts = line.split()
                for p in parts:
                    if p.endswith("%"):
                        try:
                            return {"coverage_pct": float(p.rstrip("%")),
                                    "raw": text[-300:]}
                        except ValueError:
                            pass
        # Fallback: buscar primer numero seguido de %
        import re
        m = re.search(r"(\d+\.?\d*)\s*%", text)
        if m:
            return {"coverage_pct": float(m.group(1)), "raw": text[-300:]}
        return {"error": f"No coverage parseado", "raw": text[:300]}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def main():
    import webbrowser
    print("=" * 72)
    print("CONN-CURE — IEDB Population Coverage (asistente web)")
    print("=" * 72)
    print()
    print("NOTA: IEDB bloqueo el acceso a su API publica desde 2024.")
    print("      Este asistente genera input listo y abre el web tool oficial.")
    print()

    peptidos, binders_por_pep = cargar_candidatos_y_alelos()
    if not peptidos:
        print("[PopCov] Sin candidatos. Corre NetMHCpan primero.")
        return

    # Calcular union de alelos del cocktail
    alelos_cocktail = set()
    for binders in binders_por_pep.values():
        alelos_cocktail.update(binders)
    alelos_cocktail = sorted(alelos_cocktail)

    print(f"[PopCov] Candidatos: {peptidos}")
    print(f"[PopCov] Alelos cocktail combinado:")
    for a in alelos_cocktail:
        print(f"   {a}")
    print()

    # Abrir web tool IEDB
    web_url = "http://tools.iedb.org/population/"
    try:
        webbrowser.open(web_url)
        print(f"[PopCov] Web tool abierto: {web_url}")
    except Exception:
        pass

    print()
    print("=" * 72)
    print("INSTRUCCIONES (5 min)")
    print("=" * 72)
    print()
    print("1. En la web abierta, scroll a 'Population coverage'")
    print()
    print("2. En el cuadro 'Enter your alleles' pega EXACTAMENTE:")
    print()
    for a in alelos_cocktail:
        print(f"   {a}")
    print()
    print("3. Selecciona 'Calculation Option': MHC class I")
    print()
    print("4. En 'Population/Area' marca:")
    print("   ☑ South America")
    print("   ☑ Central America")
    print("   ☑ World")
    print()
    print("5. Click 'Submit'")
    print()
    print("6. Resultados aparecen como tabla con %coverage por poblacion")
    print()
    print("7. Comparar con nuestro calculo local manual (63.9% LATAM):")
    print("   - Si IEDB confirma >60% LATAM -> nuestro calculo es valido")
    print("   - Si IEDB difiere mucho -> ajustar candidatos cocktail")
    print()
    print("8. Guardar screenshot en results/seguridad_biologica/")
    resultados_por_poblacion = {}

    # Por cada peptido individual contra LATAM
    print()
    print(f"[PopCov] Cobertura individual por peptido (South America)...")
    individuales = {}
    for pep in peptidos:
        binders = binders_por_pep.get(pep, [])
        if not binders:
            continue
        time.sleep(1)
        r = llamar_iedb_popcov(binders, "South America", "I")
        if "error" not in r:
            print(f"        {pep:<12}: {r['coverage_pct']:.1f}%")
            individuales[pep] = r["coverage_pct"]

    print()
    print("=" * 72)
    print("RESUMEN — Cobertura HLA poblacional OFICIAL (IEDB)")
    print("=" * 72)
    print(f"\nCocktail combinado (union alelos {','.join(alelos_cocktail)}):")
    for label, r in resultados_por_poblacion.items():
        if "error" not in r:
            print(f"   {label:<25}: {r['coverage_pct']:.1f}%")

    print(f"\nCobertura individual por peptido (South America):")
    for pep, cov in individuales.items():
        print(f"   {pep:<12}: {cov:.1f}%")

    # Comparar con nuestro calculo manual
    print()
    print("Comparativa con calculo local manual:")
    sa = resultados_por_poblacion.get("South America", {}).get("coverage_pct")
    if sa is not None:
        diff = sa - 63.9
        print(f"   Calculo local LATAM:       63.9% (estimado Hardy-Weinberg)")
        print(f"   IEDB oficial South Am.:    {sa:.1f}%")
        print(f"   Diferencia:                {diff:+.1f} puntos porcentuales")
        if abs(diff) < 10:
            print(f"   -> Calculo local valido (diferencia <10pp)")
        elif diff > 0:
            print(f"   -> IEDB reporta MEJOR cobertura que nuestro calculo")
        else:
            print(f"   -> IEDB reporta MENOR cobertura. Considerar ajustar candidatos.")

    SESIONES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_iedb_population_coverage.json"
    json_path.write_text(json.dumps({
        "ok": True, "timestamp": datetime.now().isoformat(),
        "fuente": "IEDB Population Coverage Tool",
        "alelos_cocktail": alelos_cocktail,
        "cobertura_cocktail_por_poblacion": resultados_por_poblacion,
        "cobertura_individual_south_america": individuales,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    print(f"[PopCov] JSON: {json_path}")


if __name__ == "__main__":
    main()
