import tkinter as tk
from gui.candidate_factory_panel import CandidateFactoryPanel

def main():
    root = tk.Tk()
    root.title("CONN-CURE v29.3 — Candidate Factory")
    root.geometry("1000x700")
    CandidateFactoryPanel(root).pack(fill="both", expand=True)
    root.mainloop()

if __name__ == "__main__":
    main()
