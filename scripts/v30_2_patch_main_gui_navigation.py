from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "gui" / "main_window.py"

CANDIDATE_METHOD = '''
    def _select_candidate_factory(self):
        """Selecciona Candidate Factory desde la barra principal."""
        panel = getattr(self, "candidate_factory_panel", None)
        if panel is None:
            try:
                panel = CandidateFactoryPanel(self.notebook)
                self.candidate_factory_panel = panel
                self.notebook.add(panel, text="🧪 Candidatos v29.3")
            except Exception as exc:
                messagebox.showerror("Candidate Factory", f"No se pudo abrir Candidatos.\\n\\n{exc}")
                return
        for tab_id in self.notebook.tabs():
            if str(panel) == tab_id:
                self.notebook.select(tab_id)
                break
        try:
            if hasattr(panel, "load_report"):
                panel.load_report()
        except Exception:
            pass

'''

NEW_TOOLBAR_ITEMS = '''        items = [
            ("map", "\\U0001F5FA️", "Mapa", self._select_map),
            ("candidates", "🧪", "Candidatos", self._select_candidate_factory),
            ("v30", "🧭", "V30", self._select_v30_research),
            ("discovery", "🔬", "Descubrimiento", lambda: self._select_etapa("1", "subtab_dashboard")),
            ("analysis", "\\U0001F4CA", "Analisis", lambda: self._select_etapa("2", "subtab_atlas")),
            ("outreach", "\\U0001F4E7", "Outreach", lambda: self._select_etapa("3", "subtab_experts")),
            ("ip", "\\U0001F50F", "IP / Notario", lambda: self._select_etapa("4", "subtab_notario")),
            ("help", "❓", "Ayuda", self._select_help),
        ]
'''


def ensure_import(text: str) -> str:
    if "from gui.candidate_factory_panel import CandidateFactoryPanel" not in text:
        anchor = "from gui.discovery_map_panel import DiscoveryMapPanel\n"
        text = text.replace(anchor, anchor + "from gui.candidate_factory_panel import CandidateFactoryPanel\n")
    if "from gui.v30_research_panel import V30ResearchPanel" not in text:
        anchor = "from gui.candidate_factory_panel import CandidateFactoryPanel\n"
        text = text.replace(anchor, anchor + "from gui.v30_research_panel import V30ResearchPanel\n")
    return text


def ensure_candidate_method(text: str) -> str:
    if "def _select_candidate_factory" in text:
        return text
    anchor = "    def _select_v30_research(self):\n"
    pos = text.find(anchor)
    if pos < 0:
        raise RuntimeError("No se encontro def _select_v30_research para insertar Candidate Factory.")
    return text[:pos] + CANDIDATE_METHOD + text[pos:]


def replace_toolbar_items(text: str) -> str:
    fn_pos = text.find("    def _build_icon_toolbar")
    if fn_pos < 0:
        raise RuntimeError("No se encontro def _build_icon_toolbar.")
    start = text.find("        items = [", fn_pos)
    end = text.find("        for key, emoji, label, cmd in items:", start)
    if start < 0 or end < 0:
        raise RuntimeError("No se encontro el bloque items de la barra principal.")
    return text[:start] + NEW_TOOLBAR_ITEMS + text[end:]


def ensure_menu_entries(text: str) -> str:
    if "Candidatos v29.3" in text and "V30 Investigación" in text:
        return text
    anchor = '''        self._menu_navigation.add_command(
            label=i18n.t("tab_stages"),
            command=self._select_home,
        )
'''
    if anchor not in text:
        return text
    insert = anchor
    if "Candidatos v29.3" not in text:
        insert += '''        self._menu_navigation.add_command(
            label="🧪 Candidatos v29.3",
            command=self._select_candidate_factory,
        )
'''
    if "V30 Investigación" not in text:
        insert += '''        self._menu_navigation.add_command(
            label="🧭 V30 Investigación",
            command=self._select_v30_research,
        )
'''
    return text.replace(anchor, insert)


def main() -> int:
    if not MAIN.exists():
        print(f"ERROR: no existe {MAIN}")
        return 1
    original = MAIN.read_text(encoding="utf-8")
    text = original
    text = ensure_import(text)
    text = text.replace('text="🧪 Candidatos v29.2"', 'text="🧪 Candidatos v29.3"')
    text = ensure_candidate_method(text)
    text = replace_toolbar_items(text)
    text = ensure_menu_entries(text)

    if text == original:
        print("OK: main_window.py ya estaba actualizado.")
        return 0

    backup = MAIN.with_suffix(".py.v30_2_nav_backup")
    backup.write_text(original, encoding="utf-8")
    MAIN.write_text(text, encoding="utf-8")
    print("OK: GUI principal actualizada.")
    print("Backup:", backup)
    print("Ahora deben aparecer botones visibles: 🧪 Candidatos y 🧭 V30")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
