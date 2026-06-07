from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "multiagente_conn" / "main.py"
REPLACEMENTS = {
    "Objetivo: Cura para el Adenoma del Sindrome de Conn": "Objetivo: exploracion computacional de hipotesis para APA / Sindrome de Conn",
    "La cura existe — en proceso de aprobacion": "Hipotesis computacional avanzada — requiere validacion externa independiente",
    "Probando en pacientes — cerca de la cura": "Etapa clinica no alcanzada — requiere validacion externa independiente",
    "Blueprint validado fisicamente — Listo para negociar con Pharma": "Blueprint computacional — requiere revision experta y evidencia externa",
    "Tenemos candidatos reales — necesitamos laboratorio": "Hay hipotesis computacionales revisables — requieren evidencia externa",
    "Cura para el Adenoma del Sindrome de Conn": "Exploracion computacional de hipotesis para APA / Sindrome de Conn",
}

def main():
    if not MAIN.exists():
        print(f"No existe: {MAIN}")
        return 1
    text = MAIN.read_text(encoding="utf-8")
    original = text
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    if text == original:
        print("No se aplicaron reemplazos; tal vez ya estaba corregido.")
        return 0
    backup = MAIN.with_suffix(".py.v29_2_texts_backup")
    backup.write_text(original, encoding="utf-8")
    MAIN.write_text(text, encoding="utf-8")
    print(f"OK: textos conservadores aplicados. Backup: {backup}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
