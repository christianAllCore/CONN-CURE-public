"""
structure_validator.py — Validacion estructural 3D de complejos pMHC.

Tres modos disponibles para validar candidatos:

1. ALPHAFOLD_SERVER (Google) — MEJOR CALIDAD
   - AlphaFold 3 actual
   - Genera FASTA p/copiar a alphafoldserver.com
   - 20 jobs/dia gratis con cuenta Google
   - Manual pero state-of-the-art

2. ESMFOLD (Meta vía HuggingFace) — RAPIDO
   - Solo predice el peptido aislado (no el complejo)
   - Automatico via HF API
   - Limitacion: 9-mer suelto no tiene estructura biologica
   - Util como sanity check

3. COLABFOLD (gratis, en navegador) — BALANCE
   - AlphaFold-Multimer en Colab
   - Soporta pMHC complex
   - Gratis pero requiere correr el notebook

Costo: $0 (excepto API limits de servicios externos).
"""
import json
import shutil
import webbrowser
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
FASTA_DIR = RESULTS / "structure_fastas"
OFFICIAL_AF_DOWNLOAD_ROOT = Path(
    r"C:\DATA_LEAD_EC\IP_REGISTROS\02_CONFIDENCIAL_TRADE_SECRET\DATOS_TECNICOS_FOLD"
)

# ── Secuencias de referencia (UniProt) ─────────────────────────────────

# HLA-A*02:01 extracellular domain (alpha1+alpha2+alpha3), 275 aa
# Source: UniProt P04439 (HLA-A), mature chain
HLA_A0201_EXTRA = (
    "GSHSMRYFFTSVSRPGRGEPRFIAVGYVDDTQFVRFDSDAASQRMEPRAPWIEQEGPEYWDGETRKVKAHSQT"
    "HRVDLGTLRGYYNQSEAGSHTVQRMYGCDVGSDWRFLRGYHQYAYDGKDYIALKEDLRSWTAADMAAQTTKHK"
    "WEAAHVAEQLRAYLEGTCVEWLRRYLENGKETLQRTDAPKTHMTHHAVSDHEATLRCWALSFYPAEITLTWQR"
    "DGEDQTQDTELVETRPAGDGTFQKWAAVVVPSGQEQRYTCHVQHEGLPKPLTLRWE"
)

# HLA-A*01:01 extracellular domain (alpha1+alpha2+alpha3), ~275 aa
# Source: UniProt P30443 (HLA-A*01:01:01:01 reference allele) - IMGT/HLA Database
# Diferencias clave vs A*02:01: positions 9, 62-63, 76-77, 95-99, 152, 163-167, 248
# Anchor preferences: P3 = D/E (acidico), P-omega = Y (Tyr) preferido
HLA_A0101_EXTRA = (
    "GSHSMRYFFTSVSRPGRGEPRFIAVGYVDDTQFVRFDSDAASQRMEPRAPWIEQEGPEYWDQETRNVKAQSQ"
    "TDRVDLGTLRGYYNQSEDGSHTIQRMYGCDVGSDGRFLRGYHQYAYDGKDYIALKEDLRSWTAADMAAQTTK"
    "HKWEAAHVAEQQRAYLEGTCVEWLRRYLENGKETLQRTDAPKTHMTHHAVSDHEATLRCWALSFYPAEITLT"
    "WQRDGEDQTQDTELVETRPAGDGTFQKWAAVVVPSGEEQRYTCHVQHEGLPKPLTLRWE"
)

# HLA-A*03:01 extracellular domain (alpha1+alpha2+alpha3), 275 aa.
# Source: UniProt P04439 canonical sequence shown for A*03:01.
HLA_A0301_EXTRA = (
    "GSHSMRYFFTSVSRPGRGEPRFIAVGYVDDTQFVRFDSDAASQRMEPRAPWIEQEGPEYWDQETRNVKAQSQT"
    "DRVDLGTLRGYYNQSEAGSHTIQIMYGCDVGSDGRFLRGYRQDAYDGKDYIALNEDLRSWTAADMAAQITKR"
    "KWEAAHEAEQLRAYLDGTCVEWLRRYLENGKETLQRTDPPKTHMTHHPISDHEATLRCWALGFYPAEITLTW"
    "QRDGEDQTQDTELVETRPAGDGTFQKWAAVVVPSGEEQRYTCHVQHEGLPKPLTLRWE"
)

# HLA-A*24:02 extracellular domain (alpha1+alpha2+alpha3), 275 aa.
# Source: UniProt M1LMH3, HLA-A*24:02:01:01 variant.
HLA_A2402_EXTRA = (
    "GSHSMRYFSTSVSRPGRGEPRFIAVGYVDDTQFVRFDSDAASQRMEPRAPWIEQEGPEYWDEETGKVKAHSQT"
    "DRENLRIALRYYNQSEASSHTLQMMFGCDVGSDGRFLRGYHQYAYDGKDYIALKEDLRSWTAADMAAQITKR"
    "KWEAAHVAEQQRAYLEGTCVDGLRRYLENGKETLQRTDPPKTHMTHHPISDHEATLRCWALGFYPAEITLTW"
    "QRDGEDQTQDTELVETRPAGDGTFQKWAAVVVPSGEEQRYTCHVQHEGLPKPLTLRWE"
)

# Beta-2-microglobulin (B2M), mature chain — UniProt P61769, 99 aa
B2M_MATURE = (
    "MIQRTPKIQVYSRHPAENGKSNFLNCYVSGFHPSDIEVDLLKNGERIEKVEHSDLSFSKDWSFYLLYYTEFTP"
    "TEKDEYACRVNHVTLSQPKIVKWDRDM"
)

# Diccionario de HLA disponibles — solo A*02:01 por ahora
# Mas alelos se pueden agregar en el futuro
HLA_SEQUENCES = {
    "HLA-A*02:01": HLA_A0201_EXTRA,
    "HLA-A*01:01": HLA_A0101_EXTRA,
    "HLA-A*03:01": HLA_A0301_EXTRA,
    "HLA-A*24:02": HLA_A2402_EXTRA,
}

URL_ALPHAFOLD_SERVER = "https://alphafoldserver.com"
URL_COLABFOLD = "https://colab.research.google.com/github/sokrypton/ColabFold/blob/main/AlphaFold2.ipynb"


# ── Helpers ──────────────────────────────────────────────────────────

def _last_validator_json() -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_mhcflurry_validator.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _last_latam_top_json() -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_latam_top_validation.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _last_prelab_gate_json() -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_prelab_gate_validation.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _last_prelab_package_json() -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_prelab_expansion_package.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _last_survival_json() -> Path | None:
    if not SESIONES.exists():
        return None
    files = sorted(SESIONES.glob("*_wetlab_survival_optimizer.json"),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _latam_promising_candidates() -> list[dict]:
    """Carga candidatos LATAM prometedores para validacion 3D."""
    f = _last_latam_top_json()
    if not f:
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return []

    promising = {
        r.get("peptide")
        for r in (data.get("summary") or {}).get("rows", [])
        if r.get("overall") == "CANDIDATO_LATAM_PROMETEDOR"
    }
    out = []
    for c in data.get("candidates", []):
        pep = c.get("peptide")
        if pep not in promising:
            continue
        hits = c.get("missing_hits") or []
        strong = [h.get("allele") for h in hits
                  if h.get("binding_class") == "STRONG" and h.get("allele")]
        weak = [h.get("allele") for h in hits
                if h.get("binding_class") == "WEAK" and h.get("allele")]
        out.append({
            "secuencia": pep,
            "gen": c.get("gene"),
            "mutacion": c.get("mutation", ""),
            "ic50_min_nM": c.get("reference_ic50_nM"),
            "veredicto": "LATAM_OK",
            "alelos_strong": strong,
            "alelos_weak": weak,
            "structure_allele": c.get("reference_allele") or (
                strong[0] if strong else (weak[0] if weak else "HLA-A*02:01")
            ),
            "fuente_3d": "latam_top_validation",
        })
    return out


def _prelab_promoted_candidates() -> list[dict]:
    """Carga candidatos READY consolidados para cerrar loop 3D."""
    out_by_peptide: dict[str, dict] = {}

    def add_candidate(c: dict, source: str):
        pep = str(c.get("peptide") or c.get("secuencia") or "").strip().upper()
        if not pep:
            return
        allele = (
            c.get("reference_allele")
            or c.get("best_allele")
            or c.get("hla")
            or (c.get("all_binder_alleles") or ["HLA-A*02:01"])[0]
            or "HLA-A*02:01"
        )
        raw_binders = c.get("all_binder_alleles") or c.get("binder_alleles") or []
        if isinstance(raw_binders, str):
            binders = [x.strip() for x in raw_binders.split(";") if x.strip()]
        else:
            binders = [a for a in raw_binders if isinstance(a, str) and a.strip()]
        if allele and allele not in binders:
            binders.insert(0, allele)
        out_by_peptide[pep] = {
            "secuencia": pep,
            "gen": c.get("gene") or c.get("gen"),
            "mutacion": c.get("mutation") or c.get("mutacion") or "",
            "ic50_min_nM": c.get("reference_ic50_nM") or c.get("ic50_min_nM"),
            "veredicto": "PRELAB_READY",
            "alelos_strong": binders[:1] or ([allele] if allele else []),
            "alelos_weak": binders[1:],
            "structure_allele": allele,
            "fuente_3d": source,
        }

    # Fuente principal: paquete pre-lab consolidado, que ya acumula gates historicos.
    package_path = _last_prelab_package_json()
    if package_path:
        try:
            package = json.loads(package_path.read_text(encoding="utf-8"))
            for section in ("top20_experimental_screening", "top50_reserve"):
                for c in package.get(section) or []:
                    if c.get("safety_gate") == "READY_PRELAB_NATIVE":
                        add_candidate(c, "prelab_expansion_package")
        except Exception:
            pass

    # Respaldo: historial completo de gates, no solo el ultimo.
    gate_files = sorted(
        SESIONES.glob("*_prelab_gate_validation.json"),
        key=lambda p: p.stat().st_mtime,
    ) if SESIONES.exists() else []
    for gate_path in gate_files:
        try:
            data = json.loads(gate_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for item in data.get("results", []):
            if item.get("gate_result") == "PROMOTE_READY_PRELAB_NATIVE":
                add_candidate(item.get("candidate") or {}, "prelab_gate_history")

    # Respaldo adicional: ultimo survival optimizer.
    survival_path = _last_survival_json()
    if survival_path:
        try:
            survival = json.loads(survival_path.read_text(encoding="utf-8"))
            for c in survival.get("ready_now") or []:
                if c.get("safety_gate") == "READY_PRELAB_NATIVE":
                    add_candidate(c, "wetlab_survival_optimizer")
        except Exception:
            pass

    return list(out_by_peptide.values())


def cargar_top_candidatos(min_veredicto: str = "FUERTE",
                          excluir_tier2_taa: bool = True,
                          incluir_latam: bool = True,
                          incluir_prelab_promovidos: bool = True) -> list[dict]:
    """
    Carga candidatos validados con MHCflurry.
    Por defecto: FUERTE y mejor, EXCLUYENDO Tier 2 (CYP11B2 wildtype TAA).
    """
    f = _last_validator_json()
    if not f:
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return []

    cand = data.get("candidatos_validados", [])
    orden = {"ELITE": 0, "FUERTE": 1, "MODERADO": 2, "DEBIL": 3, "NO_BINDER": 4}
    umbral = orden.get(min_veredicto, 1)
    filtered = [c for c in cand if orden.get(c.get("veredicto", "NO_BINDER"), 4) <= umbral]

    if excluir_tier2_taa:
        # Tier 2 = TAA wildtype con expresion en tejido normal -> riesgo auto-target
        TIER2_GENES_WT = {"CYP11B2", "CYP11B1", "STAR", "CYP11A1", "HSD3B2", "CYP17A1", "CYP21A2"}
        original_count = len(filtered)
        filtered = [
            c for c in filtered
            if not (
                (c.get("gen") or "").strip().upper() in TIER2_GENES_WT
                and (c.get("mutacion") or "").strip().upper() in
                    ("TAA_OVEREXPRESSION", "OVEREXPRESSION", "WILDTYPE", "WT", "")
            )
        ]
        n_excluded = original_count - len(filtered)
        if n_excluded > 0:
            print(f"[StructureValidator] Filtrados {n_excluded} candidato(s) Tier 2 (TAA wildtype)")
    if incluir_latam:
        seen = {c.get("secuencia") for c in filtered}
        for c in _latam_promising_candidates():
            if c.get("secuencia") not in seen:
                filtered.append(c)
                seen.add(c.get("secuencia"))
    if incluir_prelab_promovidos:
        seen = {c.get("secuencia") for c in filtered}
        for c in _prelab_promoted_candidates():
            if c.get("secuencia") not in seen:
                filtered.append(c)
                seen.add(c.get("secuencia"))
    return filtered


def fuente_validator() -> str | None:
    f = _last_validator_json()
    latam = _last_latam_top_json()
    prelab = _last_prelab_gate_json()
    package = _last_prelab_package_json()
    survival = _last_survival_json()
    parts = [p.name for p in (f, latam, prelab, package, survival) if p]
    if len(parts) > 1:
        return " + ".join(parts)
    if latam:
        return latam.name
    if prelab:
        return prelab.name
    return f.name if f else None


# ── Generacion FASTA pMHC ────────────────────────────────────────────

def generar_fasta_pmhc(peptide: str, allele: str = "HLA-A*02:01") -> tuple[Path, str]:
    """
    Genera FASTA listo para AlphaFold Server.
    Devuelve (path, contenido_string).
    """
    if allele not in HLA_SEQUENCES:
        raise ValueError(
            f"HLA no soportado para 3D: {allele}. "
            "Agrega la secuencia HLA antes de generar AlphaFold."
        )
    hla_seq = HLA_SEQUENCES[allele]
    FASTA_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_pep = peptide.replace("*", "").replace(":", "").replace("/", "")
    fname = FASTA_DIR / f"pMHC_{safe_pep}_{ts}.fasta"

    content = (
        f">peptide_{peptide}\n"
        f"{peptide}\n"
        f">HLA_{allele.replace('*','').replace(':','')}_extracellular\n"
        f"{hla_seq}\n"
        f">B2M_human\n"
        f"{B2M_MATURE}\n"
    )
    fname.write_text(content, encoding="utf-8")
    return fname, content


def generar_alphafold_json(peptide: str, allele: str = "HLA-A*02:01") -> Path:
    """
    Genera JSON en formato AlphaFold Server (dialect=alphafoldserver).
    Listo para 'Upload JSON' directamente.
    """
    FASTA_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_pep = peptide.replace("*", "").replace(":", "").replace("/", "")
    fname = FASTA_DIR / f"pMHC_{safe_pep}_{ts}_alphafoldserver.json"
    if allele not in HLA_SEQUENCES:
        raise ValueError(
            f"HLA no soportado para 3D: {allele}. "
            "Agrega la secuencia HLA antes de generar AlphaFold."
        )
    hla_seq = HLA_SEQUENCES[allele]
    payload = [{
        "name": f"pMHC_{peptide}",
        "modelSeeds": [],
        "sequences": [
            {"proteinChain": {"sequence": peptide,  "count": 1}},
            {"proteinChain": {"sequence": hla_seq,  "count": 1}},
            {"proteinChain": {"sequence": B2M_MATURE, "count": 1}},
        ],
        "dialect": "alphafoldserver",
        "version": 1,
    }]
    fname.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return fname


def directorio_descargas_alphafold() -> Path:
    """Directorio oficial para descargas CIF/ZIP de AlphaFold Server."""
    return OFFICIAL_AF_DOWNLOAD_ROOT


def _safe_name(text: str) -> str:
    keep = []
    for ch in str(text):
        keep.append(ch if ch.isalnum() or ch in ("-", "_") else "_")
    return "".join(keep).strip("_") or "UNKNOWN"


def preparar_carpeta_descarga_af(peptide: str, allele: str, ts: str | None = None) -> Path | None:
    """
    Crea carpeta oficial para guardar el ZIP/CIF descargado de AlphaFold.
    Si el directorio confidencial no esta disponible, no rompe el flujo.
    """
    ts = ts or datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = OFFICIAL_AF_DOWNLOAD_ROOT / f"{ts}_pMHC_{_safe_name(peptide)}_{_safe_name(allele)}"
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except Exception:
        return None
    return folder


def generar_inputs_para_lote(peptides: list[str | dict], allele: str = "HLA-A*02:01") -> list[dict]:
    """
    Genera UN job por peptido (1 FASTA + 1 JSON cada uno).
    AlphaFold Server modela un complejo por job, no varios peptidos juntos.
    Devuelve lista de {peptide, fasta, json}.
    """
    out = []
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    for item in peptides:
        if isinstance(item, dict):
            pep = item.get("secuencia") or item.get("peptide")
            item_allele = item.get("structure_allele") or item.get("best_allele") or allele
        else:
            pep = item
            item_allele = allele
        fasta_path, _ = generar_fasta_pmhc(pep, item_allele)
        json_path = generar_alphafold_json(pep, item_allele)
        download_dir = preparar_carpeta_descarga_af(pep, item_allele, ts)
        if download_dir:
            for src in (json_path, fasta_path):
                try:
                    shutil.copy2(src, download_dir / src.name)
                except Exception:
                    pass
            readme = (
                "CONN-CURE AlphaFold Server job\n"
                f"Peptide: {pep}\n"
                f"HLA: {item_allele}\n\n"
                "1. Upload the *_alphafoldserver.json file to AlphaFold Server.\n"
                "2. Download the resulting ZIP/CIF into this same folder.\n"
                "3. In CONN-CURE, use Importar PDB/CIF and select model_0.cif.\n"
            )
            try:
                (download_dir / "README_DESCARGA_ALPHAFOLD.txt").write_text(readme, encoding="utf-8")
            except Exception:
                pass
        out.append({
            "peptide": pep,
            "allele": item_allele,
            "fasta": fasta_path,
            "json": json_path,
            "download_dir": download_dir,
        })
    return out


# ── Acciones que abren navegador ─────────────────────────────────────

def abrir_alphafold_server() -> bool:
    """Abre alphafoldserver.com en el navegador."""
    try:
        webbrowser.open(URL_ALPHAFOLD_SERVER)
        return True
    except Exception:
        return False


def abrir_colabfold() -> bool:
    """Abre ColabFold notebook en Colab."""
    try:
        webbrowser.open(URL_COLABFOLD)
        return True
    except Exception:
        return False


# ── ESMFold automatico (vía HuggingFace) ─────────────────────────────

def correr_esmfold_peptido(peptide: str, nombre: str = "") -> dict:
    """
    Predice estructura del peptido aislado via ESMFold (HuggingFace API).
    Limitacion: peptidos cortos no tienen estructura biologica real.
    """
    try:
        from tools.huggingface_tools import predecir_estructura_esmfold
    except ImportError:
        return {"disponible": False, "error": "huggingface_tools no disponible"}

    try:
        return predecir_estructura_esmfold(peptide, nombre or peptide) or {
            "disponible": False, "error": "Sin resultado de ESMFold"
        }
    except Exception as e:
        return {"disponible": False, "error": str(e)}
