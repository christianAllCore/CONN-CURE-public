from __future__ import annotations

import tkinter as tk

from gui.v30_research_panel import V30ResearchPanel


def main():
    root = tk.Tk()
    root.title("CONN-CURE v30 - Research Agent Groups")
    root.geometry("1120x760")
    panel = V30ResearchPanel(root)
    panel.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
