from .data_registry import write_dataset_status

def main():
    status = write_dataset_status()
    print("=" * 72)
    print("CONN-CURE v29.2 Dataset Registry Status")
    print("=" * 72)
    for d in status.get("datasets", []):
        local = "OK" if d.get("local_exists") else "MISSING"
        derived = "OK" if d.get("derived_exists") else ("-" if not d.get("derived_path") else "MISSING")
        print(f"{d.get('id')}: local={local} derived={derived} | {d.get('fetch_command')}")
    print()
    print("automatic_lab_ready=0")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
