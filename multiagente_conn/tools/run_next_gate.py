"""
run_next_gate.py - One-click safe next step for CONN-CURE.

This is the only operator-facing "next" route:
  - If the current readiness gate is AMBER/RED/unknown, close AMBER first.
  - Only when the gate is GREEN, run the normal gate sequence:
    1. Local safety audit of the current state
    2. Agent 5 bioinformatics/IEDB pass
    3. Agent 11 safety revalidation against refreshed candidates
    4. Final local safety audit
    5. Score recalculation

It intentionally does not run full continuous mode, Kaggle, bioRxiv/patent, or
wet-lab/synthesis output.
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ESTADO = ROOT / "results" / "estado_global.json"
SCORE_HISTORY = ROOT / "results" / "blueprint_score_history.json"


def _current_cycle() -> int:
    try:
        data = json.loads(ESTADO.read_text(encoding="utf-8"))
        return int(data.get("ciclo_actual") or 25)
    except Exception:
        return 25


def _latest_readiness_gate() -> dict:
    try:
        data = json.loads(SCORE_HISTORY.read_text(encoding="utf-8"))
    except Exception:
        return {
            "status": "AMBER",
            "penalty": None,
            "notes": ["Sin score/readiness_gate consolidado"],
        }

    if isinstance(data, list):
        score = next((item for item in reversed(data) if isinstance(item, dict)), {})
    elif isinstance(data, dict):
        score = data
    else:
        score = {}

    gate = score.get("readiness_gate") if isinstance(score, dict) else None
    if not isinstance(gate, dict):
        return {
            "status": "AMBER",
            "penalty": score.get("gate_penalty") if isinstance(score, dict) else None,
            "notes": ["Score sin readiness_gate estructurado"],
        }
    return gate


def _gate_blocks_next_step(gate: dict) -> bool:
    status = str(gate.get("status") or "").upper()
    try:
        penalty = float(gate.get("penalty") or 0)
    except (TypeError, ValueError):
        penalty = 0
    return status != "GREEN" or penalty > 0


def _print_gate_summary(prefix: str, gate: dict) -> None:
    status = gate.get("status", "UNKNOWN")
    penalty = gate.get("penalty")
    print(f"{prefix} Gate actual={status} penalty={penalty}")
    notes = gate.get("notes", [])
    if isinstance(notes, str):
        notes = [notes]
    for note in notes or []:
        print(f"{prefix} - {note}")


def _resolve_amber_first(ciclo: int, gate: dict) -> int:
    _print_gate_summary("[NEXT]", gate)
    print()
    print("[NEXT] Gate bloqueante detectado.")
    print("[NEXT] Ruta unica: SIGUIENTE SEGURO -> cierre AMBER.")
    print("[NEXT] No se avanza a continuo, Kaggle, bioRxiv, patente ni wet-lab.")
    print()

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.resolve_amber_gate import resolve_amber

    result = resolve_amber(ciclo)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    resolved_gate = result.get("score", {}).get("gate", {})
    status = resolved_gate.get("status", "UNKNOWN") if isinstance(resolved_gate, dict) else "UNKNOWN"
    print(f"[NEXT] Cierre AMBER terminado. Gate={status}")
    if status != "GREEN":
        print("[NEXT] Gate aun no GREEN: mantener bloqueados bioRxiv/patente/wet-lab.")
    return 0


def _terminate_process(proc: subprocess.Popen, label: str) -> None:
    print(f"\n[NEXT] {label}: cerrando proceso que no devolvio control.")
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=8)


def _run(
    args: list[str],
    label: str,
    *,
    completion_marker: str | None = None,
    marker_grace_seconds: int = 20,
    timeout_seconds: int | None = None,
    continue_on_timeout: bool = False,
) -> None:
    print()
    print("=" * 72)
    print(label)
    print("=" * 72)
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env.setdefault("CONN_CURE_AUTO_REPROGRAM", "0")
    proc = subprocess.Popen(
        args,
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    assert proc.stdout is not None
    output_queue: queue.Queue[str | None] = queue.Queue()

    def _read_output() -> None:
        try:
            for line in proc.stdout:
                output_queue.put(line)
        finally:
            output_queue.put(None)

    threading.Thread(target=_read_output, daemon=True).start()

    start = time.monotonic()
    marker_seen_at = None
    reader_done = False
    while True:
        try:
            line = output_queue.get(timeout=0.2)
        except queue.Empty:
            line = ""

        if line is None:
            reader_done = True
        elif line:
            print(line, end="", flush=True)
            if completion_marker and completion_marker in line:
                marker_seen_at = time.monotonic()

        if reader_done and proc.poll() is not None:
            break

        if marker_seen_at and proc.poll() is None:
            if time.monotonic() - marker_seen_at >= marker_grace_seconds:
                print(
                    "\n[NEXT] El agente ya marco CICLO COMPLETADO, "
                    "pero el proceso no salio. Se continua con el gate."
                )
                _terminate_process(proc, label)
                return

        if timeout_seconds and time.monotonic() - start >= timeout_seconds:
            _terminate_process(proc, label)
            if continue_on_timeout:
                print(
                    f"[NEXT] AVISO: {label} excedio el tiempo limite. "
                    "Se continua con auditoria local conservadora."
                )
                return
            raise TimeoutError(f"{label} excedio {timeout_seconds} segundos")

    return_code = proc.wait()
    if return_code != 0:
        raise subprocess.CalledProcessError(return_code, args)


def main() -> int:
    ciclo = _current_cycle()
    print(f"[NEXT] Ejecutando gate seguro para ciclo {ciclo}.")
    print("[NEXT] No se ejecuta modo continuo. No se ejecuta Kaggle.")

    gate = _latest_readiness_gate()
    if _gate_blocks_next_step(gate):
        return _resolve_amber_first(ciclo, gate)

    _run(
        [sys.executable, "tools/safety_auditor.py", "--ciclo", str(ciclo)],
        "1/5 - Auditoria local inicial de seguridad",
        timeout_seconds=120,
    )
    _run(
        [sys.executable, "-u", "main.py", "--agente", "5", "--ciclo", str(ciclo), "--nuevo"],
        "2/5 - Agente 5: Bioinformatica / IEDB",
        completion_marker=f"CICLO #{ciclo} COMPLETADO",
        timeout_seconds=1800,
    )
    _run(
        [sys.executable, "-u", "main.py", "--agente", "11", "--ciclo", str(ciclo), "--nuevo"],
        "3/5 - Agente 11: Seguridad / VETO_CORTISOL",
        completion_marker=f"CICLO #{ciclo} COMPLETADO",
        timeout_seconds=720,
        continue_on_timeout=True,
    )
    _run(
        [sys.executable, "tools/safety_auditor.py", "--ciclo", str(ciclo)],
        "4/5 - Auditoria local final de seguridad",
        timeout_seconds=120,
    )

    print()
    print("=" * 72)
    print("5/5 - Recalculando score")
    print("=" * 72)
    sys.path.insert(0, str(ROOT))
    from modules.blueprint_scorer import calcular_score_global

    score = calcular_score_global(ciclo)
    resumen = {
        "ciclo": score.get("ciclo"),
        "score": score.get("score_total"),
        "raw": score.get("score_total_raw"),
        "gate": score.get("readiness_gate"),
        "wet_lab": score.get("prob_exito_wet_lab"),
    }
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    print()
    final_gate = resumen.get("gate") if isinstance(resumen.get("gate"), dict) else {}
    final_status = str(final_gate.get("status") or "UNKNOWN").upper()
    if final_status == "GREEN":
        print("[NEXT] Terminado. Gate=GREEN: ruta segura confirmada.")
        print("[NEXT] Para validacion mas dura, usar AUDITORIA GREEN+ antes de outreach/patente.")
    else:
        print(
            "[NEXT] Terminado. Gate no GREEN: mantener bloqueados continuo, "
            "Kaggle, bioRxiv, patente y wet-lab."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
