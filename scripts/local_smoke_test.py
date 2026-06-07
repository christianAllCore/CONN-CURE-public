"""
Smoke test local de la GUI.

Uso:
    python scripts/local_smoke_test.py

No ejecuta agentes largos. Solo verifica que MainWindow pueda inicializarse.
"""
from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gui.main_window import MainWindow  # noqa: E402


def main() -> int:
    root = tk.Tk()
    root.geometry("1342x600")
    root.withdraw()

    app = MainWindow(root)
    root.update()

    tabs = len(app.notebook.tabs()) if hasattr(app, "notebook") else -1
    print(f"SMOKE_OK tabs={tabs}")

    root.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
