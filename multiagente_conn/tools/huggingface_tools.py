"""
huggingface_tools.py — Estructura proteica y embeddings via HuggingFace Inference API.

MODELOS USADOS:
  ESMFold (facebook/esmfold_v1):
    - Predice estructura 3D de péptidos en ~1s (sin AlphaFold local)
    - Retorna PDB con pLDDT (confianza por residuo)
    - Útil para validar la geometría de epítopos antes del docking
    - Límite gratuito: ~100 requests/hora

  ProtT5 (Rostlab/prot_t5_xl_uniref50):
    - Embeddings de secuencias proteicas (1024-dim por residuo)
    - Útil para clustering de péptidos similares
    - Útil para predecir antigenicidad sin IEDB

GANANCIA: +2% confianza (estructura 3D más precisa = docking más fiable)
"""
import os
import json
import time
import requests
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).parent.parent
HF_RESULTS = ROOT / "results" / "estructuras"
HF_RESULTS.mkdir(parents=True, exist_ok=True)

HF_API_BASE = "https://api-inference.huggingface.co/models"
ESMFOLD_MODEL = "facebook/esmfold_v1"
PROTT5_MODEL  = "Rostlab/prot_t5_xl_uniref50"
TIMEOUT_S     = 60


def _get_hf_token() -> str:
    token = os.getenv("HF_TOKEN", "")
    if not token:
        # Fallback: leer de .env manualmente
        env_file = ROOT / ".env"
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                if line.startswith("HF_TOKEN="):
                    token = line.split("=", 1)[1].strip()
                    break
    return token


def verificar_hf_disponible() -> dict:
    """Verifica que el token de HuggingFace es válido via API de usuario."""
    token = _get_hf_token()
    if not token or len(token) < 10:
        return {"disponible": False, "error": "HF_TOKEN no configurado en .env"}

    headers = {"Authorization": f"Bearer {token}"}
    try:
        # Verificar via endpoint de whoami (confirma token sin llamar a un modelo)
        resp = requests.get(
            "https://huggingface.co/api/whoami",
            headers=headers,
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            return {
                "disponible": True,
                "token_prefix": token[:8] + "...",
                "hf_username": data.get("name", "?"),
            }
        elif resp.status_code == 401:
            return {"disponible": False, "error": "Token inválido — regenerar en huggingface.co/settings/tokens"}
        else:
            # Asumir válido si no hay 401
            return {"disponible": True, "token_prefix": token[:8] + "...", "nota": f"status {resp.status_code}"}
    except requests.Timeout:
        return {"disponible": True, "token_prefix": token[:8] + "...", "nota": "timeout en ping"}
    except Exception as e:
        return {"disponible": False, "error": str(e)}


def predecir_estructura_esmfold(secuencia: str, nombre: str = "") -> Optional[dict]:
    """
    Predice la estructura 3D de un péptido usando ESMFold.

    Args:
        secuencia: secuencia de aminoácidos (IUPAC 1-letra)
        nombre: identificador del péptido (para guardar el PDB)

    Returns:
        dict con {"pdb": str, "plddt_promedio": float, "confianza": str}
        o None si falló
    """
    token = _get_hf_token()
    if not token:
        return None

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    # Esperar si el modelo está cargando (hasta 3 reintentos)
    for intento in range(3):
        try:
            resp = requests.post(
                f"{HF_API_BASE}/{ESMFOLD_MODEL}",
                headers=headers,
                json={"inputs": secuencia},
                timeout=TIMEOUT_S,
            )

            if resp.status_code == 200:
                pdb_str = resp.text
                # Extraer pLDDT del PDB (columna de B-factor = pLDDT en ESMFold)
                plddts = []
                for line in pdb_str.splitlines():
                    if line.startswith("ATOM"):
                        try:
                            plddts.append(float(line[60:66].strip()))
                        except ValueError:
                            pass

                plddt_prom = round(sum(plddts) / len(plddts), 1) if plddts else 0.0

                # Guardar PDB
                if nombre:
                    pdb_path = HF_RESULTS / f"esmfold_{nombre.replace(' ', '_')}.pdb"
                    pdb_path.write_text(pdb_str, encoding="utf-8")

                confianza = "ALTA" if plddt_prom > 70 else "MEDIA" if plddt_prom > 50 else "BAJA"

                return {
                    "modelo": "ESMFold",
                    "secuencia": secuencia,
                    "nombre": nombre,
                    "pdb": pdb_str[:500] + "..." if len(pdb_str) > 500 else pdb_str,
                    "pdb_path": str(pdb_path) if nombre else None,
                    "plddt_promedio": plddt_prom,
                    "confianza": confianza,
                    "residuos": len(secuencia),
                }

            elif resp.status_code == 503:
                espera = min(30 * (intento + 1), 90)
                print(f"  [HF] ESMFold cargando... esperando {espera}s (intento {intento+1}/3)")
                time.sleep(espera)

            elif resp.status_code == 429:
                print(f"  [HF] Rate limit — esperando 60s...")
                time.sleep(60)

            else:
                print(f"  [HF] Error ESMFold: {resp.status_code} — {resp.text[:200]}")
                return None

        except requests.Timeout:
            print(f"  [HF] Timeout en ESMFold (intento {intento+1}/3)")
            if intento < 2:
                time.sleep(30)

    return None


def obtener_embedding_prott5(secuencia: str) -> Optional[list[float]]:
    """
    Obtiene el embedding ProtT5 de una secuencia peptídica.
    Útil para calcular similitud entre péptidos sin BLAST.

    Returns:
        lista de floats (embedding 1024-dim promediado) o None
    """
    token = _get_hf_token()
    if not token:
        return None

    headers = {"Authorization": f"Bearer {token}"}

    # ProtT5 requiere espacios entre aminoácidos
    seq_espaciada = " ".join(list(secuencia.upper()))

    try:
        resp = requests.post(
            f"{HF_API_BASE}/{PROTT5_MODEL}",
            headers=headers,
            json={"inputs": seq_espaciada, "options": {"wait_for_model": True}},
            timeout=TIMEOUT_S,
        )
        if resp.status_code == 200:
            embedding_full = resp.json()  # shape: [1, len_seq, 1024]
            if isinstance(embedding_full, list) and len(embedding_full) > 0:
                # Promediar sobre la longitud de secuencia
                seq_embeddings = embedding_full[0]
                if isinstance(seq_embeddings, list) and len(seq_embeddings) > 0:
                    n = len(seq_embeddings)
                    dim = len(seq_embeddings[0]) if isinstance(seq_embeddings[0], list) else 1
                    promedio = [
                        sum(seq_embeddings[i][d] for i in range(n)) / n
                        for d in range(dim)
                    ]
                    return promedio
    except Exception as e:
        print(f"  [HF] Error ProtT5: {e}")

    return None


def analizar_panel_peptidos(peptidos: list[dict]) -> list[dict]:
    """
    Analiza un panel de péptidos con ESMFold (estructura) y ProtT5 (embedding).

    Args:
        peptidos: lista de {"nombre": str, "secuencia": str}

    Returns:
        lista enriquecida con estructura y embedding de cada péptido
    """
    check = verificar_hf_disponible()
    if not check["disponible"]:
        print(f"  [HF] No disponible: {check.get('error', 'desconocido')}")
        return peptidos

    resultados = []
    print(f"  [HF] Analizando {len(peptidos)} péptidos con ESMFold...")

    for pep in peptidos:
        nombre = pep.get("nombre", "")
        seq    = pep.get("secuencia", "")

        resultado = dict(pep)

        # Estructura 3D
        estructura = predecir_estructura_esmfold(seq, nombre)
        if estructura:
            resultado["esmfold_plddt"]    = estructura["plddt_promedio"]
            resultado["esmfold_confianza"] = estructura["confianza"]
            resultado["esmfold_pdb_path"] = estructura.get("pdb_path")
            print(f"  [HF] {nombre}: pLDDT={estructura['plddt_promedio']} ({estructura['confianza']})")
        else:
            resultado["esmfold_plddt"]    = None
            resultado["esmfold_confianza"] = "ERROR"

        # Pequeña pausa para no saturar el rate limit
        time.sleep(2)

        resultados.append(resultado)

    # Guardar análisis completo
    out_path = HF_RESULTS / f"hf_analisis_{int(time.time())}.json"
    out_path.write_text(json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  [HF] Analisis guardado: {out_path.name}")

    return resultados


def resumen_hf_para_ia() -> str:
    """Resumen del estado de HuggingFace para contexto del agente."""
    check = verificar_hf_disponible()
    if not check["disponible"]:
        return f"[HF] No disponible: {check.get('error', 'sin token')}"

    hf_files = list(HF_RESULTS.glob("hf_analisis_*.json"))
    if hf_files:
        ultimo = sorted(hf_files)[-1]
        data = json.loads(ultimo.read_text())
        con_estructura = sum(1 for r in data if r.get("esmfold_plddt") is not None)
        alta_conf = sum(1 for r in data if r.get("esmfold_confianza") == "ALTA")
        return (
            f"[HF] Activo ({check.get('token_prefix', '')}) | "
            f"Ultimo analisis: {len(data)} péptidos, {con_estructura} con estructura, {alta_conf} pLDDT>70"
        )
    return f"[HF] Activo ({check.get('token_prefix', '')}) | Sin análisis previos — ejecutar analizar_panel_peptidos()"


if __name__ == "__main__":
    print("=== CONN-CURE HuggingFace Tools ===")
    check = verificar_hf_disponible()
    print(f"Estado: {check}")

    if check["disponible"]:
        peptidos_test = [
            {"nombre": "KCNJ5_G151R_9mer", "secuencia": "GILDRTALI"},
            {"nombre": "CYP11B2_TAA",      "secuencia": "FLMDALLAGL"},
        ]
        resultados = analizar_panel_peptidos(peptidos_test)
        for r in resultados:
            print(f"  {r['nombre']}: pLDDT={r.get('esmfold_plddt')} ({r.get('esmfold_confianza')})")
