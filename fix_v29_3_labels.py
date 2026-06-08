from pathlib import Path

root = Path(".")
skip_dirs = {".git", "__pycache__", "_archive_v29_backups", ".venv", "venv", "env"}
exts = {".py", ".md", ".bat", ".cmd", ".txt"}

changed = []

for p in root.rglob("*"):
    if not p.is_file():
        continue

    parts = set(p.parts)
    if parts & skip_dirs:
        continue

    if p.suffix.lower() not in exts:
        continue

    try:
        text = p.read_text(encoding="utf-8-sig")
        encoding = "utf-8"
    except UnicodeDecodeError:
        try:
            text = p.read_text(encoding="cp1252")
            encoding = "utf-8"
        except UnicodeDecodeError:
            continue

    new = text
    new = new.replace("v29.2", "v29.3")
    new = new.replace("V29.2", "V29.3")
    new = new.replace("CONN-CURE v29.2", "CONN-CURE v29.3")
    new = new.replace("Candidate Factory v29.2", "Candidate Factory v29.3")
    new = new.replace("Candidatos v29.2", "Candidatos v29.3")
    new = new.replace("Ejecutar cartera v29.2", "Ejecutar cartera v29.3")

    if new != text:
        p.write_text(new, encoding=encoding)
        changed.append(str(p))

print("Archivos actualizados:")
for f in changed:
    print(" -", f)
