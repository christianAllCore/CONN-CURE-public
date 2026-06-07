from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "gui" / "main_window.py"
IMPORT_LINE = "from gui.candidate_factory_panel import CandidateFactoryPanel\n"
ANCHOR_IMPORT = "from gui.discovery_map_panel import DiscoveryMapPanel\n"
TAB_SNIPPET = """
        # === v29.2: Candidate Factory / Evidence Portfolio ===
        try:
            self.candidate_factory_panel = CandidateFactoryPanel(self.notebook)
            self.notebook.add(self.candidate_factory_panel, text="🧪 Candidatos v29.2")
        except Exception:
            pass

"""
ANCHOR_TAB = '        self.notebook.add(self.stages_panel, text=i18n.t("tab_stages"))\n'

def main():
    if not MAIN.exists():
        print(f"No existe: {MAIN}")
        return 1
    text = MAIN.read_text(encoding="utf-8")
    original = text
    if "CandidateFactoryPanel" not in text:
        text = text.replace(ANCHOR_IMPORT, ANCHOR_IMPORT + IMPORT_LINE)
    if "Candidatos v29.2" not in text:
        text = text.replace(ANCHOR_TAB, ANCHOR_TAB + TAB_SNIPPET)
    if text == original:
        print("No se aplicaron cambios; GUI ya estaba parcheada o anchors no encontrados.")
        return 0
    backup = MAIN.with_suffix(".py.v29_2_gui_backup")
    backup.write_text(original, encoding="utf-8")
    MAIN.write_text(text, encoding="utf-8")
    print(f"OK: GUI parcheada con panel v29.2. Backup: {backup}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
