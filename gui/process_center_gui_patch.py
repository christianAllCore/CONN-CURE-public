from __future__ import annotations

import gui.i18n as i18n

_PATCHED = False


def apply_process_center_gui_patch(MainWindow) -> None:
    global _PATCHED
    if _PATCHED:
        return
    _PATCHED = True
    try:
        from gui.process_center_panel import ProcessCenterPanel
    except Exception:
        return
    original_build_ui = MainWindow._build_ui

    def patched_build_ui(self):
        original_build_ui(self)
        try:
            self.process_center_panel = ProcessCenterPanel(self.notebook)
            idx = 3 if self.notebook.index("end") >= 3 else self.notebook.index("end")
            self.notebook.insert(idx, self.process_center_panel, text="🧭 " + i18n.t("nav_processes"))
        except Exception:
            pass

    def select_process_center(self):
        try:
            self.notebook.select(self.process_center_panel)
        except Exception:
            pass

    MainWindow._build_ui = patched_build_ui
    MainWindow._select_process_center = select_process_center
