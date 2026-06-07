from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "multiagente_conn" / "main.py"

def main():
    if not MAIN.exists():
        print(f"No existe: {MAIN}")
        return 1
    text = MAIN.read_text(encoding="utf-8")
    original = text
    replacements = {
        '"ctx": {k: v[:3000] for k, v in ctx.items()},': '"ctx": {k: v[:30000] for k, v in ctx.items()},',
        "{conocimiento_previo[-4000:]}": "{conocimiento_previo[-30000:]}",
        "res[:8000] if res else": "res[:30000] if res else",
        "resultado[:8000] if resultado else": "resultado[:30000] if resultado else",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    if text == original:
        print("No se aplicaron cambios de memoria; revisar manualmente main.py.")
        return 0
    backup = MAIN.with_suffix(".py.v29_2_memory_backup")
    backup.write_text(original, encoding="utf-8")
    MAIN.write_text(text, encoding="utf-8")
    print(f"OK: limites de memoria/contexto ampliados de forma conservadora. Backup: {backup}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
