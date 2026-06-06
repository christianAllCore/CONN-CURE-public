"""
runner.py — Gestiona el subprocess de main.py.

El GUI es completamente externo al proyecto multiagente_conn.
La lógica (incluyendo auto-reprogramación) corre en un proceso hijo separado.
El GUI solo lee stdout y llama subprocess — nunca toca los archivos del proyecto.
"""
import subprocess
import sys
import threading
import queue
import os
from pathlib import Path
from datetime import datetime


class ConnCureRunner:
    """
    Lanza y gestiona main.py como subprocess.
    Modos:
      - continuo:    python -u main.py --continuo   (corre ciclos indefinidamente)
      - un_ciclo:    python -u main.py --continuo --pausar-despues-ciclo
                     (un ciclo completo, post-ciclo y pausa)
      - nuevo_ciclo: python -u main.py --nuevo       (nuevo ciclo desde cero)
    """

    def __init__(self, project_dir: Path, on_output=None, on_status_change=None):
        self.project_dir = project_dir          # multiagente_conn/
        self.on_output = on_output              # callback(line: str)
        self.on_status_change = on_status_change  # callback(status: str)
        self.process = None
        self._output_queue = queue.Queue()
        self._reader_thread = None
        self.status = "detenido"
        self._start_time = None

    # ── Control ──────────────────────────────────────────────────────────────

    def start(self, modo="continuo", nuevo=False):
        """Inicia el proceso. modo: 'continuo' o 'un_ciclo'."""
        if self.is_running():
            return

        args = [sys.executable, "-u", "main.py"]
        if modo == "continuo":
            args.append("--continuo")
        elif modo == "un_ciclo":
            args.extend(["--continuo", "--pausar-despues-ciclo"])
        if nuevo:
            args.append("--nuevo")

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"

        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(self.project_dir),
                env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] No se pudo iniciar main.py: {e}")
            return

        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(
            target=self._read_loop, daemon=True
        )
        self._reader_thread.start()

    def stop(self):
        """Detiene el proceso (guarda checkpoint automáticamente — main.py lo hace al salir)."""
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self._set_status("detenido")

    def run_agente(self, num_agente: int):
        """Corre solo un agente específico: python -u main.py --agente N."""
        if self.is_running():
            self._emit_output(f"[AVISO] El proceso ya está corriendo. Detén primero.")
            return
        args = [sys.executable, "-u", "main.py", "--agente", str(num_agente)]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_next_gate(self):
        """Corre la ruta unica segura: cierra AMBER si bloquea; si no, audit + agentes + score."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "tools/run_next_gate.py"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env.setdefault("CONN_CURE_AUTO_REPROGRAM", "0")
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_resolve_amber(self):
        """Revalida SIRGLLFY y excluye ALMTPVTTL del core sin correr continuo/Kaggle."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "tools/resolve_amber_gate.py"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env.setdefault("CONN_CURE_AUTO_REPROGRAM", "0")
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_documento_generator(self, modulo: str):
        """Ejecuta cualquier generador de documento dinamicamente.
        modulo: nombre del modulo bajo tools/ (ej '_generate_v28_5_1_A_anexo')"""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", f"tools.{modulo}"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_neth2pan(self):
        """NetH2pan 1.0 (DTU) — binding a MHC raton H-2 (viabilidad experimento raton). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.neth2pan_wrapper"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_prime(self):
        """PRIME 2.1 (Gfeller Lab) — inmunogenicidad neoantigeno-specific via WSL. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.prime_immunogenicity"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_kaggle_status(self):
        """Consulta estado de los runs MD en Kaggle (running/complete/error). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.kaggle_status"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_asistente_maestro_dashboard(self):
        """Asistente Maestro: dashboard de estado (solo informa). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.asistente_maestro"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_asistente_maestro_critical(self):
        """Asistente Maestro: ejecuta solo CRITICAS faltantes. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.asistente_maestro", "--run-critical"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_asistente_maestro_pending(self):
        """Asistente Maestro: ejecuta TODAS las pendientes en cadena. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.asistente_maestro", "--run-pending"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_blast_human(self):
        """BLAST contra proteoma humano (filtro de seguridad #1 antes de wet-lab). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.blast_human_proteome"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_iedb_popcov(self):
        """IEDB Population Coverage Tool oficial (cobertura HLA con datos reales). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.iedb_population_coverage"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_seguridad_biologica(self):
        """Asistente 4 webs (VaxiJen + AllerCatPro + ToxinPred + AlphaFold). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.seguridad_biologica_asistente"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_iedb_lookup(self):
        """Busca evidencia experimental existente de los peptidos en IEDB. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.iedb_lookup"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_nettcr_assistant(self):
        """NetTCR-2.2 LOCAL via WSL (no requiere web). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.nettcr_wrapper"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_asistente_kaggle(self):
        """Asistente manual: abre carpeta + navegador + guia paso a paso. $0, no usa token."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.asistente_subida_kaggle"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_md_kaggle_upload(self):
        """Sube los notebooks MD a Kaggle GPU (arranca runs automaticamente). $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.upload_md_kaggle"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_md_kaggle_gen(self):
        """Genera notebooks Kaggle GPU para MD 100ns de complejos pMHC. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.md_kaggle_pmhc"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_md_estabilidad(self):
        """MD analitica (Capa 3) - estabilidad termodinamica pMHC. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.md_estabilidad_pmhc"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_immunogenicity(self):
        """Calis 2013 (implementacion local) — predice inmunogenicidad CTL. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.iedb_immunogenicity"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_extra_validations(self):
        """Triple validacion adicional A+B+C: estabilidad + procesamiento + cobertura HLA. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.extra_validations"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_score_integrator(self):
        """Integra evidencia NetMHCpan/Categorizer/AF3 al score history. $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.score_integrator"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_netmhcpan_validator(self):
        """Valida candidatos con NetMHCpan 4.1 via API publica IEDB — sin gasto."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.netmhcpan_validator"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_categorizer(self):
        """Categoriza candidatos Tier 1 (driver) vs Tier 2 (TAA) — sin gasto."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.candidate_categorizer"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}"); return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_steroidogenesis_safety(self):
        """Verifica cross-reactivity contra toda la cadena de esteroidogenesis adrenal."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.steroidogenesis_safety"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_cyp11b1_check(self):
        """Verifica cross-reactivity de candidatos contra CYP11B1 — sin API, costo $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.cyp11b1_checker"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_mhcflurry_validator(self):
        """Corre MHCflurry localmente sobre los candidatos del expander — sin API, costo $0."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.mhcflurry_validator"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_epitope_expander(self):
        """Corre el epitope expander local — sin API, costo $0. Abre HTML en navegador."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.epitope_expander"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_historical_analysis(self):
        """Corre el analisis historico local — sin API, costo $0. Abre HTML en navegador."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "-m", "tools.historical_analyzer"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def run_green_plus_audit(self):
        """Corre auditoria GREEN+ sin avanzar a continuo/Kaggle/outreach."""
        if self.is_running():
            self._emit_output("[AVISO] El proceso ya esta corriendo. Deten primero.")
            return
        args = [sys.executable, "-u", "tools/run_green_plus_audit.py"]
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env.setdefault("CONN_CURE_AUTO_REPROGRAM", "0")
        try:
            self.process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=str(self.project_dir), env=env,
            )
        except Exception as e:
            self._emit_output(f"[ERROR] {e}")
            return
        self._start_time = datetime.now()
        self._set_status("corriendo")
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def get_uptime(self) -> str:
        if not self._start_time or not self.is_running():
            return "—"
        delta = datetime.now() - self._start_time
        h, rem = divmod(int(delta.total_seconds()), 3600)
        m, s = divmod(rem, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    # ── Output queue ─────────────────────────────────────────────────────────

    def poll_output(self) -> list:
        """Retorna todas las líneas nuevas desde la última llamada."""
        lines = []
        while True:
            try:
                lines.append(self._output_queue.get_nowait())
            except queue.Empty:
                break
        return lines

    # ── Internals ─────────────────────────────────────────────────────────────

    def _read_loop(self):
        try:
            for line in self.process.stdout:
                line = line.rstrip("\n\r")
                self._output_queue.put(line)
                if self.on_output:
                    self.on_output(line)
        except Exception:
            pass
        self.process.wait()
        self._set_status("detenido")

    def _set_status(self, status: str):
        self.status = status
        if self.on_status_change:
            self.on_status_change(status)

    def _emit_output(self, line: str):
        self._output_queue.put(line)
        if self.on_output:
            self.on_output(line)
