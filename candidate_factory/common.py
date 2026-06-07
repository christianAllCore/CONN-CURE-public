from pathlib import Path
import csv
import json
from .config import CFG

PROJECT_ROOT = Path(__file__).resolve().parent.parent

LEVEL_RANK = {"": -1, "unknown": -1, "none": 0, "low": 1, "medium": 2, "high": 3}
SURFACE_KEYWORDS = ("cell membrane", "plasma membrane", "cell surface", "extracellular", "secreted", "membrane")
INTRACELLULAR_KEYWORDS = ("mitochond", "nucleus", "nuclear", "cytoplasm", "cytosol", "endoplasmic", "reticulum", "golgi", "lysosom", "endosom", "peroxisom", "ribosom")

def read_csv(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]

def write_csv(path: Path, rows, columns):
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(rows)
    with path.open("w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        wr.writeheader()
        for r in rows:
            wr.writerow({c: r.get(c, "") for c in columns})

def read_json(path: Path, default=None):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def level(value):
    return LEVEL_RANK.get(str(value or "").strip().lower(), -1)

def surface_status(subcellular_location: str):
    loc = str(subcellular_location or "").strip().lower()
    if not loc:
        return "DATA_GAP"
    if any(k in loc for k in INTRACELLULAR_KEYWORDS):
        return "NO_SURFACE"
    if any(k in loc for k in SURFACE_KEYWORDS):
        return "SURFACE"
    return "UNKNOWN"

def healthy_risk(row):
    fields = ["heart_expression", "kidney_expression", "liver_expression", "cns_expression"]
    vals = [level(row.get(f, "")) for f in fields]
    if any(v >= 3 for v in vals):
        return "HIGH"
    if any(v == -1 for v in vals):
        return "UNKNOWN"
    if any(v >= 2 for v in vals):
        return "MEDIUM"
    return "LOW"

def window_status(value):
    try:
        f = float(str(value).strip())
    except Exception:
        return "DATA_GAP"
    if f >= CFG.apa_window_strong_log2:
        return "STRONG_WINDOW"
    if f >= CFG.apa_window_moderate_log2:
        return "MODERATE_WINDOW"
    if f > 0:
        return "WEAK_WINDOW"
    return "NO_WINDOW"

def safe_float(value, default=0.0):
    try:
        return float(str(value).strip())
    except Exception:
        return default

def short_text(value, n=None):
    n = n or CFG.max_report_cell_chars
    s = str(value or "").replace("|", "/").replace("\n", " ").strip()
    return s if len(s) <= n else s[: n - 3] + "..."
