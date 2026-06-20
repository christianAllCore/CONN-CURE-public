"""
validation3d_panel.py — Pestaña de validacion estructural 3D.

Lee los candidatos FUERTE/ELITE del ultimo validator MHCflurry
y ofrece 3 acciones por candidato:
  1. Generar FASTA p/AlphaFold Server
  2. Correr ESMFold automatico
  3. Abrir ColabFold

Costo: $0 en API local. Servicios externos pueden tener limites.
"""
import sys
import importlib
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

import gui.theme as theme
import gui.i18n as i18n


V3D_TEXT = {
    "es": {
        "source": "Fuente: {source}",
        "weak": "weak",
        "structure": "3D",
        "filetype_structure": "Estructura (PDB/CIF)",
        "filetype_all": "Todos",
        "af_generated": "[AF Server] Generados {n} jobs (un FASTA + un JSON por peptido)",
        "af_json": "[AF Server]     JSON: {name}  <- USAR ESTE (Upload JSON)",
        "af_fasta": "[AF Server]     FASTA: {name}  (backup)",
        "af_download": "[AF Server]     DESCARGAR ZIP/CIF EN: {path}",
        "af_instructions": "[AF Server] INSTRUCCIONES (un job por peptido):",
        "af_step_1": "[AF Server]   1. Login con cuenta Google en alphafoldserver.com",
        "af_step_2": "[AF Server]   2. Pulsa 'Clear' (limpia lo cargado)",
        "af_step_3": "[AF Server]   3. Pulsa 'Upload JSON' arriba a la derecha",
        "af_step_4": "[AF Server]   4. Selecciona el archivo .json del primer peptido",
        "af_step_5": "[AF Server]   5. Submit. Espera 5-15 min. Descarga el ZIP/CIF en su carpeta oficial",
        "af_step_6": "[AF Server]   6. Repite con cada peptido (un JSON cada uno)",
        "af_step_7": "[AF Server]   7. Vuelve aqui y pulsa 'Importar PDB/CIF' con cada .cif",
        "cf_opening": "[ColabFold] Abriendo notebook publico en Colab...",
        "cf_account": "[ColabFold] Necesitas cuenta Google. Es gratis.",
        "cf_support": "[ColabFold] Soporta AlphaFold-Multimer (pMHC complex).",
        "esm_start": "[ESMFold] Iniciando prediccion en HuggingFace API...",
        "esm_limit": "[ESMFold] LIMITACION: peptido aislado, no complejo pMHC",
        "esm_use": "[ESMFold] Sirve como sanity check rapido. Para complex usar AF Server.",
        "import_selected": "[Importer] {n} archivo(s) seleccionado(s).",
        "import_analyzing": "[Importer] Analizando {name}...",
        "import_unknown": "desconocido",
        "import_verdict": "[Importer]   Veredicto: {verdict}",
        "import_report": "[Importer]   Reporte: {name}",
        "import_done": "[Importer] Fin.",
        "esm_import_error": "[ESMFold] Error de import: {error}",
        "esm_processing": "[ESMFold] Procesando {seq}...",
        "esm_unknown": "desconocido",
        "esm_saved": "[ESMFold]   PDB guardado: {path}",
        "esm_done": "[ESMFold] Fin.",
    },
    "en": {
        "source": "Source: {source}",
        "weak": "weak",
        "structure": "3D",
        "filetype_structure": "Structure (PDB/CIF)",
        "filetype_all": "All files",
        "af_generated": "[AF Server] Generated {n} jobs (one FASTA + one JSON per peptide)",
        "af_json": "[AF Server]     JSON: {name}  <- USE THIS (Upload JSON)",
        "af_fasta": "[AF Server]     FASTA: {name}  (backup)",
        "af_download": "[AF Server]     DOWNLOAD ZIP/CIF TO: {path}",
        "af_instructions": "[AF Server] INSTRUCTIONS (one job per peptide):",
        "af_step_1": "[AF Server]   1. Sign in with a Google account at alphafoldserver.com",
        "af_step_2": "[AF Server]   2. Click 'Clear' to remove loaded content",
        "af_step_3": "[AF Server]   3. Click 'Upload JSON' at the top right",
        "af_step_4": "[AF Server]   4. Select the .json file for the first peptide",
        "af_step_5": "[AF Server]   5. Submit. Wait 5-15 min. Download the ZIP/CIF to its official folder",
        "af_step_6": "[AF Server]   6. Repeat for each peptide (one JSON each)",
        "af_step_7": "[AF Server]   7. Return here and click 'Import PDB/CIF' for each .cif",
        "cf_opening": "[ColabFold] Opening the public Colab notebook...",
        "cf_account": "[ColabFold] You need a Google account. It is free.",
        "cf_support": "[ColabFold] Supports AlphaFold-Multimer (pMHC complex).",
        "esm_start": "[ESMFold] Starting prediction via HuggingFace API...",
        "esm_limit": "[ESMFold] LIMITATION: isolated peptide, not pMHC complex",
        "esm_use": "[ESMFold] Useful as a quick sanity check. Use AF Server for complexes.",
        "import_selected": "[Importer] {n} file(s) selected.",
        "import_analyzing": "[Importer] Analyzing {name}...",
        "import_unknown": "unknown",
        "import_verdict": "[Importer]   Verdict: {verdict}",
        "import_report": "[Importer]   Report: {name}",
        "import_done": "[Importer] Done.",
        "esm_import_error": "[ESMFold] Import error: {error}",
        "esm_processing": "[ESMFold] Processing {seq}...",
        "esm_unknown": "unknown",
        "esm_saved": "[ESMFold]   PDB saved: {path}",
        "esm_done": "[ESMFold] Done.",
    },
}


def _txt(key: str, **kwargs) -> str:
    try:
        lang = "en" if i18n.is_english() else "es"
    except Exception:
        lang = "es"
    value = V3D_TEXT[lang].get(key, key)
    return value.format(**kwargs) if kwargs else value


class Validation3DPanel(ttk.Frame):
    def __init__(self, parent, project_dir: Path):
        super().__init__(parent)
        self.project_dir = project_dir
        if str(project_dir) not in sys.path:
            sys.path.insert(0, str(project_dir))

        self._candidatos = []
        self._fuente = None

        self._build_ui()
        self._cargar_candidatos()

    # ── UI ─────────────────────────────────────────────────────────────

    def _build_ui(self):
        t = theme.get()
        self.configure(padding=8)

        # Header
        hdr = tk.Frame(self, bg=t["BG_MAIN"])
        hdr.pack(fill="x", padx=4, pady=(4, 8))

        self._lbl_title = tk.Label(
            hdr, text=i18n.t("v3d_title"),
            font=("Arial", 12, "bold"), bg=t["BG_MAIN"], fg=t["FG_MAIN"]
        )
        self._lbl_title.pack(side="left")

        self._btn_refresh = tk.Button(
            hdr, text="🔄", command=self._cargar_candidatos,
            font=("Arial", 9), bg=t["BG_CTRL"], fg=t["FG_MUTED"],
            relief="flat", cursor="hand2", padx=6
        )
        self._btn_refresh.pack(side="right")

        self._lbl_fuente = tk.Label(
            hdr, text="", font=("Arial", 8), bg=t["BG_MAIN"], fg=t["FG_MUTED"]
        )
        self._lbl_fuente.pack(side="right", padx=8)

        # Info box
        info_box = tk.Frame(self, bg=t["BG_CTRL"], padx=10, pady=8)
        info_box.pack(fill="x", padx=4, pady=(0, 8))
        self._lbl_info = tk.Label(
            info_box, text=i18n.t("v3d_info"),
            font=("Arial", 8), bg=t["BG_CTRL"], fg=t["FG_MAIN"],
            justify="left", anchor="w", wraplength=900
        )
        self._lbl_info.pack(fill="x")

        # Tabla de candidatos
        cols_frame = tk.Frame(self, bg=t["BG_MAIN"])
        cols_frame.pack(fill="both", expand=True, padx=4, pady=(0, 8))

        self._tree = ttk.Treeview(
            cols_frame,
            columns=("seq", "gen", "ic50", "veredicto", "alelos"),
            show="headings", height=12, selectmode="extended"
        )
        self._tree.heading("seq",       text=i18n.t("v3d_col_seq"))
        self._tree.heading("gen",       text=i18n.t("v3d_col_gen"))
        self._tree.heading("ic50",      text=i18n.t("v3d_col_ic50"))
        self._tree.heading("veredicto", text=i18n.t("v3d_col_verd"))
        self._tree.heading("alelos",    text=i18n.t("v3d_col_alelos"))

        self._tree.column("seq",       width=120, anchor="w")
        self._tree.column("gen",       width=150, anchor="w")
        self._tree.column("ic50",      width=90,  anchor="center")
        self._tree.column("veredicto", width=90,  anchor="center")
        self._tree.column("alelos",    width=240, anchor="w")

        vsb = ttk.Scrollbar(cols_frame, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Botones de accion por seleccion
        btn_frame = tk.Frame(self, bg=t["BG_MAIN"])
        btn_frame.pack(fill="x", padx=4, pady=(0, 8))

        self._btn_af = tk.Button(
            btn_frame, text=i18n.t("v3d_btn_af"),
            command=self._accion_alphafold_server,
            font=("Arial", 9, "bold"), bg="#1565c0", fg="white",
            activebackground="#1976d2", activeforeground="white",
            relief="flat", cursor="hand2", padx=10, pady=6
        )
        self._btn_af.pack(side="left", padx=(0, 6))

        self._btn_cf = tk.Button(
            btn_frame, text=i18n.t("v3d_btn_cf"),
            command=self._accion_colabfold,
            font=("Arial", 9, "bold"), bg="#37474f", fg="white",
            activebackground="#455a64", activeforeground="white",
            relief="flat", cursor="hand2", padx=10, pady=6
        )
        self._btn_cf.pack(side="left", padx=(0, 6))

        self._btn_esm = tk.Button(
            btn_frame, text=i18n.t("v3d_btn_esm"),
            command=self._accion_esmfold,
            font=("Arial", 9, "bold"), bg="#2e7d32", fg="white",
            activebackground="#388e3c", activeforeground="white",
            relief="flat", cursor="hand2", padx=10, pady=6
        )
        self._btn_esm.pack(side="left", padx=(0, 6))

        # Separador visual
        ttk.Separator(btn_frame, orient="vertical").pack(side="left", fill="y", padx=8, pady=4)

        self._btn_import = tk.Button(
            btn_frame, text=i18n.t("v3d_btn_import"),
            command=self._accion_importar_pdb,
            font=("Arial", 9, "bold"), bg="#6a1b9a", fg="white",
            activebackground="#7b1fa2", activeforeground="white",
            relief="flat", cursor="hand2", padx=10, pady=6
        )
        self._btn_import.pack(side="left", padx=(0, 6))

        # Mantener acciones visibles aun cuando la tabla ocupa casi toda la pantalla.
        btn_frame.pack_forget()
        btn_frame.pack(fill="x", padx=4, pady=(0, 8), before=cols_frame)

        # Status / output
        self._lbl_status = tk.Label(
            self, text="", font=("Consolas", 8),
            bg=t["BG_MAIN"], fg=t["FG_MUTED"], anchor="w", justify="left"
        )
        self._lbl_status.pack(fill="x", padx=4, pady=(0, 4))

        # Output detallado
        out_frame = tk.Frame(self, bg=t["BG_MAIN"])
        out_frame.pack(fill="both", expand=False, padx=4, pady=(0, 4))
        self._txt_out = tk.Text(
            out_frame, font=("Consolas", 8), height=8,
            bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"],
            relief="flat", wrap="word", padx=8, pady=6
        )
        self._txt_out.pack(side="left", fill="both", expand=True)
        out_vsb = ttk.Scrollbar(out_frame, orient="vertical", command=self._txt_out.yview)
        self._txt_out.configure(yscrollcommand=out_vsb.set)
        out_vsb.pack(side="right", fill="y")

        # Tema/idioma
        theme.on_change(self._apply_theme)
        i18n.on_change(self._apply_lang)

    # ── Carga de datos ────────────────────────────────────────────────

    def _cargar_candidatos(self):
        self._tree.delete(*self._tree.get_children())
        try:
            import tools.structure_validator as structure_validator
            structure_validator = importlib.reload(structure_validator)
            cargar_top_candidatos = structure_validator.cargar_top_candidatos
            fuente_validator = structure_validator.fuente_validator
        except Exception as e:
            self._set_status(f"Error: {e}")
            return

        self._candidatos = cargar_top_candidatos(min_veredicto="FUERTE",
                                                 excluir_tier2_taa=True)
        self._fuente = fuente_validator()

        if self._fuente:
            self._lbl_fuente.config(text=_txt("source", source=self._fuente))
        else:
            self._lbl_fuente.config(text=i18n.t("v3d_no_source"))

        if not self._candidatos:
            self._set_status(i18n.t("v3d_no_candidates"))
            return

        for c in self._candidatos:
            alelos_str = ", ".join(c.get("alelos_strong", []))
            if c.get("alelos_weak"):
                alelos_str += f" | {_txt('weak')}: " + ", ".join(c["alelos_weak"][:3])
            if c.get("structure_allele"):
                alelos_str = f"{_txt('structure')}: {c['structure_allele']} | " + (alelos_str or "")
            ic50 = c.get("ic50_min_nM")
            ic50_txt = f"{ic50:.1f} nM" if isinstance(ic50, (int, float)) else "?"
            self._tree.insert("", "end", values=(
                c["secuencia"],
                f"{c.get('gen','?')} {c.get('mutacion','')}",
                ic50_txt,
                c.get("veredicto", "?"),
                alelos_str or "—"
            ))

        self._set_status(i18n.t("v3d_loaded").format(n=len(self._candidatos)))

    # ── Acciones ──────────────────────────────────────────────────────

    def _peptidos_seleccionados(self) -> list[dict]:
        sel = self._tree.selection()
        if not sel:
            # Si no hay seleccion, usar todos
            return self._candidatos
        out = []
        for iid in sel:
            seq = self._tree.item(iid, "values")[0]
            for c in self._candidatos:
                if c["secuencia"] == seq:
                    out.append(c)
                    break
        return out

    def _accion_alphafold_server(self):
        peps = self._peptidos_seleccionados()
        if not peps:
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("v3d_no_sel"))
            return

        try:
            from tools.structure_validator import (
                generar_inputs_para_lote, abrir_alphafold_server
            )
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), str(e))
            return

        # Un FASTA + un JSON por peptido (un job por peptido en AF Server)
        try:
            inputs = generar_inputs_para_lote(peps)
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), str(e))
            self._log(f"[AF Server] ERROR: {e}")
            return

        self._log(_txt("af_generated", n=len(inputs)))
        for inp in inputs:
            self._log(f"[AF Server]   {inp['peptide']} | {inp.get('allele', 'HLA?')}:")
            self._log(_txt("af_json", name=inp["json"].name))
            self._log(_txt("af_fasta", name=inp["fasta"].name))
            if inp.get("download_dir"):
                self._log(_txt("af_download", path=inp["download_dir"]))
        self._log("")
        self._log(_txt("af_instructions"))
        for key in ("af_step_1", "af_step_2", "af_step_3", "af_step_4", "af_step_5", "af_step_6", "af_step_7"):
            self._log(_txt(key))
        self._log("")

        abrir_alphafold_server()
        # Abrir la carpeta para que vea los archivos
        try:
            import os
            os.startfile(inputs[0].get("download_dir") or inputs[0]["json"].parent)
        except Exception:
            pass

    def _accion_colabfold(self):
        try:
            from tools.structure_validator import abrir_colabfold
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), str(e))
            return
        self._log(_txt("cf_opening"))
        self._log(_txt("cf_account"))
        self._log(_txt("cf_support"))
        self._log("")
        abrir_colabfold()

    def _accion_esmfold(self):
        peps = self._peptidos_seleccionados()
        if not peps:
            messagebox.showinfo(i18n.t("ui_info"), i18n.t("v3d_no_sel"))
            return

        self._log(_txt("esm_start"))
        self._log(_txt("esm_limit"))
        self._log(_txt("esm_use"))
        self._log("")

        # Correr en thread para no bloquear UI
        threading.Thread(target=self._esmfold_thread, args=(peps,), daemon=True).start()

    def _accion_importar_pdb(self):
        """Permite al usuario elegir un PDB/CIF descargado de AlphaFold Server."""
        from tkinter import filedialog
        try:
            from tools.pdb_importer import analizar_estructura, guardar_reporte
            from tools.structure_validator import directorio_descargas_alphafold
        except Exception as e:
            messagebox.showerror(i18n.t("ui_error"), str(e))
            return
        initialdir = None
        try:
            d = directorio_descargas_alphafold()
            if d.exists():
                initialdir = str(d)
        except Exception:
            initialdir = None

        paths = filedialog.askopenfilenames(
            title=i18n.t("v3d_import_title"),
            initialdir=initialdir,
            filetypes=[
                (_txt("filetype_structure"), "*.pdb;*.cif;*.mmcif"),
                ("PDB", "*.pdb"),
                ("CIF", "*.cif;*.mmcif"),
                (_txt("filetype_all"), "*.*"),
            ],
        )
        if not paths:
            return

        self._log(_txt("import_selected", n=len(paths)))
        for p in paths:
            p_obj = Path(p)
            self._log(_txt("import_analyzing", name=p_obj.name))
            try:
                analisis = analizar_estructura(p_obj)
            except Exception as e:
                self._log(f"[Importer]   ERROR: {e}")
                continue
            if not analisis.get("ok"):
                self._log(f"[Importer]   {analisis.get('error', _txt('import_unknown'))}")
                continue

            # Encontrar el peptido para etiquetar
            etiqueta = "?"
            for c, info in analisis.get("cadenas", {}).items():
                if info.get("tipo") == "PEPTIDO":
                    etiqueta = info.get("secuencia", "?")
                    break

            json_path, html_path = guardar_reporte(analisis, etiqueta=etiqueta)
            self._log(_txt("import_verdict", verdict=analisis.get("veredicto_estructural")))
            for d in analisis.get("diagnostico", []):
                self._log(f"[Importer]     • {d}")
            self._log(_txt("import_report", name=html_path.name))
            # Abrir el HTML
            try:
                import webbrowser
                webbrowser.open(str(html_path))
            except Exception:
                pass
        self._log(_txt("import_done"))

    def _esmfold_thread(self, peps: list[dict]):
        try:
            from tools.structure_validator import correr_esmfold_peptido
        except Exception as e:
            self._log(_txt("esm_import_error", error=e))
            return

        for p in peps:
            seq = p["secuencia"]
            self._log(_txt("esm_processing", seq=seq))
            r = correr_esmfold_peptido(seq, nombre=f"{p.get('gen','x')}_{seq}")
            if r.get("disponible") is False:
                self._log(f"[ESMFold]   ERROR: {r.get('error', _txt('esm_unknown'))}")
                continue
            plddt = r.get("plddt_promedio", "?")
            conf = r.get("confianza", "?")
            pdb_path = r.get("pdb_path", "")
            self._log(f"[ESMFold]   {seq}: pLDDT={plddt} confianza={conf}")
            if pdb_path:
                self._log(_txt("esm_saved", path=pdb_path))
        self._log(_txt("esm_done"))

    # ── Helpers UI ────────────────────────────────────────────────────

    def _log(self, msg: str):
        def _do():
            self._txt_out.insert("end", msg + "\n")
            self._txt_out.see("end")
        self.after(0, _do)

    def _set_status(self, msg: str):
        self._lbl_status.config(text=msg)

    # ── Tema / idioma ─────────────────────────────────────────────────

    def _apply_theme(self):
        t = theme.get()
        self.configure(style="TFrame")
        for w in [self._lbl_title, self._lbl_info, self._lbl_status, self._lbl_fuente]:
            try:
                w.configure(bg=t["BG_MAIN"] if w is not self._lbl_info else t["BG_CTRL"],
                            fg=t["FG_MAIN"])
            except Exception:
                pass
        try:
            self._txt_out.configure(bg=t["CONSOLE_BG"], fg=t["CONSOLE_FG"])
        except Exception:
            pass

    def _apply_lang(self):
        try:
            self._lbl_title.configure(text=i18n.t("v3d_title"))
            self._lbl_info.configure(text=i18n.t("v3d_info"))
            self._btn_af.configure(text=i18n.t("v3d_btn_af"))
            self._btn_cf.configure(text=i18n.t("v3d_btn_cf"))
            self._btn_esm.configure(text=i18n.t("v3d_btn_esm"))
            self._btn_import.configure(text=i18n.t("v3d_btn_import"))
            self._tree.heading("seq",       text=i18n.t("v3d_col_seq"))
            self._tree.heading("gen",       text=i18n.t("v3d_col_gen"))
            self._tree.heading("ic50",      text=i18n.t("v3d_col_ic50"))
            self._tree.heading("veredicto", text=i18n.t("v3d_col_verd"))
            self._tree.heading("alelos",    text=i18n.t("v3d_col_alelos"))
            if self._fuente:
                self._lbl_fuente.config(text=_txt("source", source=self._fuente))
            else:
                self._lbl_fuente.config(text=i18n.t("v3d_no_source"))
        except Exception:
            pass
