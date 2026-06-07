from datetime import datetime
from .common import PROJECT_ROOT, read_json, write_json

MEMORY_DIR = PROJECT_ROOT / "evidence_memory"
MANIFEST = MEMORY_DIR / "manifest.json"

def init_memory():
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    for sub in ["full_outputs", "summaries_short", "summaries_long", "evidence_tables", "citations", "candidate_registry"]:
        (MEMORY_DIR / sub).mkdir(parents=True, exist_ok=True)
    manifest = read_json(MANIFEST, default={"entries": []})
    manifest["last_init"] = datetime.now().isoformat(timespec="seconds")
    manifest["purpose"] = "Store full evidence references and summaries without destructive prompt truncation. This is not a biological validation database."
    write_json(MANIFEST, manifest)
    return manifest

def register_artifact(path: str, kind: str, note: str = ""):
    manifest = read_json(MANIFEST, default={"entries": []})
    manifest.setdefault("entries", []).append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "path": path,
        "kind": kind,
        "note": note,
    })
    write_json(MANIFEST, manifest)

def main():
    manifest = init_memory()
    print(f"OK: evidence_memory initialized at {MEMORY_DIR}")
    print(f"Entries: {len(manifest.get('entries', []))}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
