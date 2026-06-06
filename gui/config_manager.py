"""
config_manager.py — Lee y escribe la configuración del proyecto.

Estrategia:
  • API keys / passwords  → .env  (nunca en código)
  • Parámetros numéricos  → parcha config.py con regex (solo valores escalares)
  • Lista de emails       → parcha config.py
  • Copia de respaldo     → config.py.bak antes de cada escritura

La GUI NUNCA modifica los archivos de agentes ni módulos —
solo .env y los valores escalares de config.py.
"""
import re
import shutil
from pathlib import Path
from typing import Any


class ConfigManager:
    def __init__(self, project_dir: Path):
        self.project_dir = project_dir
        self.env_file    = project_dir / ".env"
        self.config_file = project_dir / "config.py"

    # ── .env ─────────────────────────────────────────────────────────────────

    def leer_env(self) -> dict:
        """Lee .env y retorna dict {KEY: value}."""
        vals = {}
        if not self.env_file.exists():
            return vals
        for linea in self.env_file.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            if "=" in linea:
                k, _, v = linea.partition("=")
                vals[k.strip()] = v.strip().strip('"').strip("'")
        return vals

    def escribir_env(self, cambios: dict):
        """Escribe/actualiza pares KEY=value en .env."""
        if self.env_file.exists():
            contenido = self.env_file.read_text(encoding="utf-8")
        else:
            contenido = ""
        lineas = contenido.splitlines()
        for key, val in cambios.items():
            patron  = re.compile(rf"^{re.escape(key)}\s*=.*$", re.MULTILINE)
            nueva   = f'{key}={val}'
            if patron.search(contenido):
                contenido = patron.sub(nueva, contenido)
            else:
                contenido += f"\n{nueva}"
        self.env_file.write_text(contenido, encoding="utf-8")

    # ── config.py — lectura de valores escalares ──────────────────────────────

    def leer_config(self) -> dict:
        """Extrae los parámetros editables de config.py."""
        texto = self.config_file.read_text(encoding="utf-8")
        vals = {}

        # Escalares numéricos y strings simples
        patrones = {
            "CICLO_HORAS":            r"^CICLO_HORAS\s*=\s*(\S+)",
            "EMAIL_HORAS":            r"^EMAIL_HORAS\s*=\s*(\S+)",
            "MAX_ARTICULOS_PUBMED":   r"^MAX_ARTICULOS_PUBMED\s*=\s*(\S+)",
            "PRESUPUESTO_MAXIMO_USD": r"^PRESUPUESTO_MAXIMO_USD\s*=\s*(\S+)",
            "PRESUPUESTO_ALERTA_USD": r"^PRESUPUESTO_ALERTA_USD\s*=\s*(\S+)",
            "PRESUPUESTO_PITIDO_USD": r"^PRESUPUESTO_PITIDO_USD\s*=\s*(\S+)",
            "CLAUDE_MODEL":           r'^CLAUDE_MODEL\s*=\s*"([^"]+)"',
            "CLAUDE_MAX_TOKENS":      r"^CLAUDE_MAX_TOKENS\s*=\s*(\S+)",
            "CLAUDE_THINKING_BUDGET": r"^CLAUDE_THINKING_BUDGET\s*=\s*(\S+)",
            "OUTREACH_MODO_MANUAL":   r"^OUTREACH_MODO_MANUAL\s*=\s*(\S+)",
            "SMTP_SERVER":            r'^SMTP_SERVER\s*=\s*"([^"]+)"',
            "SMTP_PORT":              r"^SMTP_PORT\s*=\s*(\S+)",
        }
        for key, patron in patrones.items():
            m = re.search(patron, texto, re.MULTILINE)
            if m:
                vals[key] = m.group(1).strip()

        # EMAIL_DESTINATARIOS — extrae la lista
        m = re.search(r"EMAIL_DESTINATARIOS\s*=\s*\[([^\]]*)\]", texto, re.DOTALL)
        if m:
            emails = re.findall(r'"([^"]+)"', m.group(1))
            vals["EMAIL_DESTINATARIOS"] = emails

        return vals

    def escribir_config(self, cambios: dict):
        """Parchea config.py con los nuevos valores. Hace backup antes."""
        # Backup
        shutil.copy2(self.config_file, str(self.config_file) + ".bak")
        texto = self.config_file.read_text(encoding="utf-8")

        escalares_str = {"CLAUDE_MODEL", "SMTP_SERVER"}  # van entre comillas dobles
        escalares_bool = {"OUTREACH_MODO_MANUAL", "GUARDAR_RESULTADOS"}

        for key, val in cambios.items():
            if key == "EMAIL_DESTINATARIOS":
                # Reconstruir la lista
                if isinstance(val, list):
                    items = "\n    " + ",\n    ".join(f'"{e}"' for e in val) + "\n"
                    nuevo = f"EMAIL_DESTINATARIOS = [{items}]"
                    texto = re.sub(
                        r"EMAIL_DESTINATARIOS\s*=\s*\[[^\]]*\]",
                        nuevo, texto, flags=re.DOTALL
                    )
            elif key in escalares_str:
                texto = re.sub(
                    rf'^({re.escape(key)}\s*=\s*)"[^"]*"',
                    rf'\g<1>"{val}"',
                    texto, flags=re.MULTILINE
                )
            elif key in escalares_bool:
                texto = re.sub(
                    rf'^({re.escape(key)}\s*=\s*)\S+',
                    rf'\g<1>{val}',
                    texto, flags=re.MULTILINE
                )
            else:
                texto = re.sub(
                    rf'^({re.escape(key)}\s*=\s*)\S+',
                    rf'\g<1>{val}',
                    texto, flags=re.MULTILINE
                )

        self.config_file.write_text(texto, encoding="utf-8")

    # ── Estado / resultados (solo lectura) ───────────────────────────────────

    def leer_estado_global(self) -> dict:
        import json, glob as _glob
        p = self.project_dir / "results" / "estado_global.json"
        estado = {}
        if p.exists():
            try:
                estado = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                pass

        # Inyectar hallazgos desde sesiones/estado_ciclo_NNNN.json
        # Acumula los más recientes hasta llenar 8 hallazgos para mostrar
        if "hallazgos_ultimo_ciclo" not in estado or not estado["hallazgos_ultimo_ciclo"]:
            sesiones = self.project_dir / "results" / "sesiones"
            ciclo_files = sorted(sesiones.glob("estado_ciclo_*.json"), reverse=True)
            acumulados = []
            for cf in ciclo_files:
                if len(acumulados) >= 8:
                    break
                try:
                    d = json.loads(cf.read_text(encoding="utf-8"))
                    hallazgos = d.get("hallazgos", [])
                    acumulados.extend(hallazgos)
                except Exception:
                    continue
            if acumulados:
                estado["hallazgos_ultimo_ciclo"] = acumulados[:8]

        return estado

    def leer_score_history(self) -> list:
        import json
        p = self.project_dir / "results" / "blueprint_score_history.json"
        if p.exists():
            try:
                historial = json.loads(p.read_text(encoding="utf-8"))
                ultimo = self.ultimo_ciclo_completado()
                if ultimo:
                    historial = [
                        h for h in historial
                        if int(h.get("ciclo", 0) or 0) <= ultimo
                    ]
                return historial
            except Exception:
                pass
        return []

    def ultimo_ciclo_completado(self) -> int:
        import re
        sesiones = self.project_dir / "results" / "sesiones"
        ciclos = []
        if sesiones.exists():
            for p in sesiones.glob("estado_ciclo_*.json"):
                m = re.search(r"estado_ciclo_(\d+)\.json$", p.name)
                if m:
                    ciclos.append(int(m.group(1)))
        return max(ciclos) if ciclos else 0

    def leer_estrategias(self) -> list:
        import json
        p = self.project_dir / "results" / "estrategias_registro.json"
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                pass
        return []

    def leer_gasto(self) -> dict:
        import json
        p = self.project_dir / "results" / "gasto_acumulado.json"
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def resetear_gasto(self):
        """Borra gasto_acumulado.json (para usar al recargar créditos)."""
        p = self.project_dir / "results" / "gasto_acumulado.json"
        if p.exists():
            p.unlink()
