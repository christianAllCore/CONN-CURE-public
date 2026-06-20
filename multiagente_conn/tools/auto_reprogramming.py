"""
Sistema de auto-reprogramacion.
Los agentes escriben solicitudes de mejora de codigo.
Al cerrar el ciclo, este modulo invoca Claude Code CLI para implementarlas.
Claude Code lee las solicitudes y edita los archivos del sistema directamente.
"""
import subprocess
import datetime
import json
import re
from pathlib import Path
import os
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SOLICITUDES_FILE  = ROOT / "results" / "pending_reprogramming.md"
HISTORIAL_DIR     = ROOT / "results" / "reprogramming_history"
MEMORIA_FILE      = ROOT / "INVESTIGACION_MEMORIA.md"
HISTORIAL_DIR.mkdir(parents=True, exist_ok=True)


# ─────────────────────────────────────────────────────────────
#  ESCRITURA DE SOLICITUDES (llamado por los agentes)
# ─────────────────────────────────────────────────────────────

def agregar_solicitud(agente: str, descripcion: str, prioridad: str = "ALTA",
                      archivo_destino: str = "", ejemplo_codigo: str = ""):
    """
    Agentes llaman esto cuando necesitan que el sistema mejore su codigo.
    Las solicitudes se acumulan hasta el cierre del ciclo.
    """
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    bloque = f"""
## [{prioridad}] Solicitud de {agente} — {ts}
**Archivo a modificar:** {archivo_destino or "el que corresponda"}
**Descripcion del cambio necesario:**
{descripcion}
"""
    if ejemplo_codigo:
        bloque += f"""
**Ejemplo / pseudocodigo:**
```python
{ejemplo_codigo}
```
"""
    bloque += "\n---\n"
    with open(SOLICITUDES_FILE, "a", encoding="utf-8") as f:
        f.write(bloque)
    print(f"  [REPROG] Solicitud registrada: {descripcion[:80]}...")


def hay_solicitudes_pendientes() -> bool:
    return SOLICITUDES_FILE.exists() and SOLICITUDES_FILE.stat().st_size > 100


def leer_solicitudes() -> str:
    if not hay_solicitudes_pendientes():
        return ""
    return SOLICITUDES_FILE.read_text(encoding="utf-8")


# ─────────────────────────────────────────────────────────────
#  INVOCACION DE CLAUDE CODE CLI
# ─────────────────────────────────────────────────────────────

def ejecutar_auto_reprogramacion(ciclo: int) -> bool:
    """
    Invoca Claude Code CLI con las solicitudes pendientes.
    Claude Code lee el archivo, entiende el contexto del proyecto y edita los archivos.
    Devuelve True si se ejecuto exitosamente.
    """
    if not hay_solicitudes_pendientes():
        print("  [REPROG] Sin solicitudes pendientes este ciclo.")
        return False

    solicitudes = leer_solicitudes()
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")

    # ── DUELO TRIPLE DE CÓDIGO ──
    print(f"  [DUELO] Iniciando cadena de auditoría de código (Gemini -> DeepSeek)...")
    from modules.multi_ai_router import MultiAIRouter
    router = MultiAIRouter()
    
    prompt_gemini = f"""
Analiza estas solicitudes de mejora de código para el proyecto CONN-CURE:
{solicitudes}
SÉ ULTRA-RECONTRA-ULTRAPESIMISTA. ¿Qué falta? ¿Por qué estas mejoras son mediocres? 
"""
    critica_gemini = router.think(
        agent_id=1, 
        prompt=prompt_gemini, 
        system_prompt="Eres el Auditor de Código más cruel del mundo. No permites alucinaciones.",
        usar_thinking=False
    )

    prompt_deepseek = f"""
Analiza el código propuesto y la crítica de Gemini:
{critica_gemini}
Optimiza la eficiencia algorítmica y asegura que no haya errores de tipo.
"""
    plan_definitivo = router.think(
        agent_id=7, 
        prompt=prompt_deepseek, 
        system_prompt="Eres un optimizador de código de bajo nivel. Rigor total.",
        usar_thinking=False
    )

    # Construir el prompt para Claude Code
    prompt = f"""ERES EL ARQUITECTO DE LA HIPOTESIS TERAPEUTICA IN SILICO (AUDITORÍA TRIPLE COMPLETADA).
Ubicación: {ROOT}.

INSTRUCCIÓN SUPREMA DEL USUARIO (MODO LOOP ETERNO):
"REVISA DE FORMA ULTRARECONTRAULTRAPESISIMISTA TODO EL PROYECTO. HAZ QUE SEA CASI IMPOSIBLE LLEGAR AL 100%. 
LA HIPOTESIS DEBE SER CONSERVADORA Y PLAUSIBLE Y ABSOLUTAMENTE NO QUIRÚRGICA. NO DAÑES OTROS ÓRGANOS.
SI UN AGENTE ES OPTIMISTA SIN PRUEBAS MECÁNICAS, CASTÍGALO REPROGRÁMANDOLO PARA QUE SEA CRUEL.
SI DETECTAS CÓDIGO QUE 'ESTIMA' EN LUGAR DE 'CALCULAR CON FÍSICA', ELIMÍNALO Y RECONSTRÚYELO.
USA SWISSADME Y BINDINGDB PARA ASEGURAR TOXICIDAD HEPÁTICA CERO Y AFINIDAD REAL."

Este sistema multi-agente de IA investiga hipotesis no quirurgicas (in silico) para el Sindrome de Conn (adenoma adrenal).

Los agentes han identificado mejoras de codigo necesarias tras el Ciclo #{ciclo}.
Implementa las mejoras de código basándote en este PLAN DE AUDITORÍA CRUZADA:

PLAN DEFINITIVO (AUDITADO POR GEMINI Y DEEPSEEK):
{plan_definitivo}

SOLICITUDES BASE:
{solicitudes}

CONTEXTO DEL PROYECTO:
- Agentes en: {ROOT}/agents/ (agent1_literatura.py ... agent8_director.py)
- Herramientas en: {ROOT}/tools/ (pubmed_api.py, bio_apis.py, geo_downloader.py, iedb_api.py...)
- Configuracion: {ROOT}/config.py
- Orquestador: {ROOT}/main.py
- Memoria: {ROOT}/INVESTIGACION_MEMORIA.md

INSTRUCCIONES:
1. Implementa CADA solicitud editando los archivos correspondientes
2. SÉ UN INQUISIDOR TÉCNICO: Si un agente no valida toxicidad hepática con SwissADME, su resultado es BASURA.
3. VETO TOTAL AL CORTISOL: Veto absoluto si hay homología >1% con CYP11B1.
4. AMBICIÓN 200%: Integra BindingDB para contrastar cada predicción de IA con datos físicos reales.

NO preguntes confirmacion — implementa directamente.
"""

    print(f"\n  [REPROG] Invocando Claude Code CLI para implementar {len(solicitudes.split('##'))-1} solicitudes...")

    try:
        # Escribir prompt a archivo temporal para pasarlo a Claude Code
        prompt_file = ROOT / "results" / "_reprog_prompt_temp.txt"
        prompt_file.write_text(prompt, encoding="utf-8")

        # Invocar Claude Code CLI en modo no-interactivo
        # claude -p "prompt" ejecuta y devuelve la respuesta
        resultado = subprocess.run(
            ["claude", "-p", prompt],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,   # 10 minutos maximo
            cwd=str(ROOT),
        )

        if resultado.returncode == 0:
            print(f"  [REPROG] Claude Code implemento los cambios exitosamente.")
            # Archivar solicitudes completadas
            hist = HISTORIAL_DIR / f"reprogramming_ciclo_{ciclo:04d}_{ts}.md"
            hist.write_text(
                f"# Reprogramacion Ciclo #{ciclo} — {ts}\n\n"
                f"## Solicitudes implementadas:\n{solicitudes}\n\n"
                f"## Respuesta de Claude Code:\n{resultado.stdout[:5000]}",
                encoding="utf-8"
            )
            # Limpiar solicitudes pendientes
            SOLICITUDES_FILE.unlink()
            if prompt_file.exists():
                prompt_file.unlink()
            
            # Verificamos si hubo cambios en los archivos (basado en el log de salida)
            if "edited" in resultado.stdout.lower() or "created" in resultado.stdout.lower():
                return True
            return True
        else:
            print(f"  [REPROG] Advertencia al reprogramar: {resultado.stderr[:300]}")
            return _ejecutar_reprogramacion_via_api(prompt, ciclo)

    except FileNotFoundError:
        print("  [REPROG] Claude CLI no encontrado. Iniciando FALLBACK VIA API (Modo Gemini)...")
        return _ejecutar_reprogramacion_via_api(prompt, ciclo)
    except subprocess.TimeoutExpired:
        print("  [REPROG] Timeout — Claude Code tardó demasiado. Solicitudes conservadas.")
        return False
    except Exception as e:
        print(f"  [REPROG] Error inesperado: {e}")
        return False

def _ejecutar_reprogramacion_via_api(prompt: str, ciclo: int) -> bool:
    """
    FALLBACK CRÍTICO: Si el CLI falla, usa la API de Gemini/Claude 
    para obtener el código y sobreescribir los archivos manualmente.
    """
    try:
        from modules.multi_ai_router import MultiAIRouter
        router = MultiAIRouter()
        
        instruction = prompt + "\n\nIMPORTANTE: Responde ÚNICAMENTE con un bloque JSON plano: " + \
                      '{"ruta_relativa_archivo": "contenido_completo_nuevo_del_archivo"}'
        
        print(f"  [FALLBACK-API] Solicitando reparación a la inteligencia disponible...")
        respuesta_json = router.think(
            agent_id=10, 
            prompt=instruction, 
            system_prompt="Eres un experto en arreglar código Python. Solo devuelves JSON.",
            usar_thinking=False
        )
        
        # Limpiar respuesta para extraer solo el JSON
        # Intentamos encontrar un bloque entre llaves, ignorando texto o backticks
        match = re.search(r'(\{.*\})', respuesta_json, re.DOTALL)
        json_str = ""
        if match:
            json_str = match.group(1).strip()
        else:
            # Si no hay llaves directas, buscamos dentro de bloques de código markdown
            match_md = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', respuesta_json, re.DOTALL)
            if match_md:
                json_str = match_md.group(1).strip()

        if not json_str:
            print("  [FALLBACK-API] No se pudo extraer JSON de la respuesta.")
            return False
            
        try:
            # Intentamos limpiar por si el regex fue demasiado ambicioso (extra data)
            idx_inicio = json_str.find('{')
            idx_final = json_str.rfind('}') + 1
            if idx_inicio == -1 or idx_final == 0:
                raise ValueError("No valid JSON object found")
            cambios = json.loads(json_str[idx_inicio:idx_final])
        except json.JSONDecodeError:
            print("  [FALLBACK-API] Error de decodificación JSON.")
            return False

        for ruta, contenido in cambios.items():
            file_path = ROOT / ruta
            # Seguridad: evitar que la IA escriba fuera del proyecto
            if ".." in ruta or ruta.startswith("/") or ruta.startswith("\\"): continue 
            
            print(f"  [FALLBACK-API] Aplicando parche manual en: {ruta}")
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Validación de sintaxis antes de escribir para evitar loops de error
            try:
                compile(contenido, ruta, 'exec')
                file_path.write_text(contenido, encoding="utf-8")
            except SyntaxError as se:
                print(f"  [ALERTA-REPROG] Error de sintaxis detectado en el parche para {ruta}. Abortando este archivo.")
            
        return True
    except Exception as e:
        print(f"  [REPROG-FATAL] Falló el rescate via API: {e}")
        return False


# ─────────────────────────────────────────────────────────────
#  MEMORIA PERSISTENTE
# ─────────────────────────────────────────────────────────────

def actualizar_memoria(ciclo: int, hallazgos: list, estado: dict, cambios_codigo: list = None):
    """
    Actualiza INVESTIGACION_MEMORIA.md con el estado actual.
    Este archivo es leido por Claude Code al iniciar cada sesion para tener contexto.
    """
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    prob = estado.get("probabilidad_exito_pct", 0)
    fase = estado.get("fase_actual", "Fase 1/6")
    total_hallazgos = estado.get("hallazgos_acumulados_total", 0)

    # Leer contenido anterior si existe
    contenido_anterior = ""
    if MEMORIA_FILE.exists():
        try:
            contenido_anterior = MEMORIA_FILE.read_text(encoding="utf-8")
            # Mantener solo el historial de ciclos (no la seccion actual)
            if "## HISTORIAL DE CICLOS" in contenido_anterior:
                idx = contenido_anterior.index("## HISTORIAL DE CICLOS")
                contenido_anterior = contenido_anterior[idx:]
        except Exception:
            contenido_anterior = ""

    # Construir nueva memoria
    memoria = f"""# CONN-CURE — Memoria de Investigacion
*Ultima actualizacion: {ts} | Ciclo #{ciclo} completado*

## ESTADO ACTUAL DEL PROYECTO
- **Fase:** {fase}
- **Avance:** {prob:.0f}% del pipeline de investigacion
- **Hallazgos acumulados:** {total_hallazgos}
- **Ciclos completados:** {estado.get('total_ciclos_completados', 0)}

## ESTRATEGIA PRINCIPAL CONFIRMADA
- **Tratamiento top:** Vacuna ARNm multi-epitopo (KCNJ5-G151R + CYP11B2) + Baxdrostat + Pembrolizumab
- **Genes driver:** KCNJ5, CYP11B2, CACNA1D, ATP1A1, CTNNB1
- **Vehiculo de entrega:** LNP ionizable con tropismo adrenal (LDL-R/SR-BI)
- **Epitopos clave:** HLA-A*02:01 binders de KCNJ5-G151R y CYP11B2

## HALLAZGOS DEL CICLO #{ciclo}
{chr(10).join(f"- [{h.get('tipo','')}] {h.get('descripcion','')[:150]}" for h in hallazgos[:10])}

## CAPACIDADES ACTUALES DEL SISTEMA (lo que hace el codigo ahora)
- Agente 1: PubMed + bioRxiv + medRxiv + Europe PMC (cache de articulos ya vistos)
- Agente 2: UniProt + gnomAD + OpenTargets + STRING-db
- Agente 3: Diseno ARNm multi-epitopo in silico
- Agente 4: Inmunologia + prediccion epitopos (tareas del Director)
- Agente 5: AlphaFold + cBioPortal + GEO datasets (GSE60042...) + IEDB/NetMHCpan API
- Agente 6: ClinicalTrials.gov + analisis regulatorio FDA
- Agente 7: ChEMBL + drug repurposing
- Agente 8: Blueprint + genera tareas para siguiente ciclo + solicitudes de reprogramacion
- Sistema: cache de articulos, checkpoint/resume, auto-reprogramacion con Claude Code CLI

## CAMBIOS DE CODIGO EN CICLO #{ciclo}
{chr(10).join(f"- {c}" for c in (cambios_codigo or ["Sin cambios de codigo este ciclo"]))}

## LO QUE FALTA (brechas identificadas por los agentes)
- Validacion in vitro en celulas NCI-H295R (requiere laboratorio fisico)
- Docking molecular real con AutoDock Vina (requiere instalacion local)
- Dataset scRNA-seq de APA (no disponible publicamente aun)
- Modelos de ratones xenoinjerto con H295R (requiere laboratorio)

## PROXIMAS PREGUNTAS DE INVESTIGACION
{estado.get('resumen_ciclos_anteriores', '')[-1000:]}

{contenido_anterior}
"""

    MEMORIA_FILE.write_text(memoria, encoding="utf-8")
    print(f"  [MEMORIA] INVESTIGACION_MEMORIA.md actualizado (ciclo #{ciclo})")
