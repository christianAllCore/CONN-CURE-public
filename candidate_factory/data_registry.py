from .common import PROJECT_ROOT, read_json, write_json

REGISTRY_PATH = PROJECT_ROOT / "data_registry" / "datasets.json"
STATUS_PATH = PROJECT_ROOT / "data_registry" / "dataset_status.json"

def load_registry():
    return read_json(REGISTRY_PATH, default={"datasets": []})

def build_dataset_status():
    registry = load_registry()
    datasets = []
    for d in registry.get("datasets", []):
        local = d.get("local_path", "")
        derived = d.get("derived_path", "")
        local_path = PROJECT_ROOT / local if local else None
        derived_path = PROJECT_ROOT / derived if derived else None
        datasets.append({
            "id": d.get("id", ""),
            "label": d.get("label", ""),
            "source": d.get("source", ""),
            "type": d.get("type", ""),
            "update_mode": d.get("update_mode", ""),
            "fetch_command": d.get("fetch_command", ""),
            "local_path": local,
            "local_exists": bool(local_path and local_path.exists()),
            "derived_path": derived,
            "derived_exists": bool(derived_path and derived_path.exists()),
            "validation_role": d.get("validation_role", ""),
            "limitations": d.get("limitations", ""),
        })
    return {
        "schema_version": registry.get("schema_version", "v29.2"),
        "project": registry.get("project", "CONN-CURE"),
        "automatic_lab_ready": 0,
        "datasets": datasets,
    }

def write_dataset_status():
    status = build_dataset_status()
    write_json(STATUS_PATH, status)
    return status
