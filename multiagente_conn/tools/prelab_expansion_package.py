"""
prelab_expansion_package.py - Construye un paquete anti-fallo para wet-lab.

Objetivo:
  - No depender de 4 peptidos finales.
  - Separar candidatos NATURALES de analogos SINTETICOS.
  - Priorizar un Top 20 experimental, una reserva Top 50 y un archivo Top 100.
  - Detectar conflictos de metadata entre fuentes antes de usar un candidato.

No llama APIs, no usa creditos y no modifica el dossier principal.

Ejecutable:
    python -m tools.prelab_expansion_package --open
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SESIONES = RESULTS / "sesiones"
REPORTES = RESULTS / "reportes"

DATA_LEAD = ROOT.parents[1] if len(ROOT.parents) > 1 else ROOT.parent
RISK_RESULTS = (
    DATA_LEAD
    / "IP_REGISTROS"
    / "_TOOLS"
    / "risk_calibration"
    / "results"
)

EXCLUDED_STEROIDOGENIC_GENES = {"CYP11B2", "CYP11B1", "STAR", "CYP11A1"}
DRIVER_GENES = {"CACNA1D", "KCNJ5", "ATP1A1", "ATP2B3", "CTNNB1", "CLCN2"}
SAFE_BLAST = {"OPTIMO", "BAJO_RIESGO"}
REVIEW_BLAST = {"RIESGO_MEDIO", "ATENCION"}
BAD_BLAST = {
    "RIESGO_ALTO_AUTOINMUNIDAD",
    "VETO_ALTO_RIESGO_GENERAL",
    "VETO_BLAST_HUMANO",
}
SAFE_STEROID = {"SEGURO_PANEL_COMPLETO", "SEGURO"}
BAD_STEROID = {"VETO_CRITICO"}
SAFE_AUDIT = {"NOVEDOSO"}
REVIEW_AUDIT = {"ATENCION_ATLAS", "DEBIL_ANCHOR"}
BAD_AUDIT = {"BLOQUEADO_ATLAS"}

HLA_FREQ_LATAM = {
    "HLA-A*02:01": 0.18,
    "HLA-A*24:02": 0.20,
    "HLA-A*01:01": 0.08,
    "HLA-A*03:01": 0.06,
    "HLA-A*68:01": 0.12,
    "HLA-B*07:02": 0.04,
    "HLA-B*35:01": 0.15,
}

HLA_ANCHORS = {
    "HLA-A*02:01": {2: "LMIVAT", -1: "VLIMA"},
    "HLA-A*24:02": {2: "YFW", -1: "LFIM"},
    "HLA-A*01:01": {3: "DE", -1: "Y"},
    "HLA-A*03:01": {2: "LMVI", -1: "KRY"},
    "HLA-A*68:01": {2: "TVAI", -1: "KR"},
    "HLA-B*07:02": {2: "P", -1: "LFY"},
    "HLA-B*35:01": {2: "P", -1: "YLFM"},
}


def latest_json(pattern: str, directory: Path = SESIONES) -> tuple[dict | None, Path | None]:
    files = sorted(
        directory.glob(pattern),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not files:
        return None, None
    try:
        return json.loads(files[0].read_text(encoding="utf-8")), files[0]
    except Exception as exc:
        print(f"[PRELAB] Error leyendo {files[0].name}: {exc}")
        return None, files[0]


def latest_file(pattern: str, directory: Path) -> Path | None:
    files = sorted(
        directory.glob(pattern),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return files[0] if files else None


def to_float(value: Any, default: float = 0.0) -> float:
    if value in (None, "", "None"):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(str(value).replace(",", "."))
        except (TypeError, ValueError):
            return default


def pep_key(value: Any) -> str:
    return str(value or "").strip().upper()


def str_clean(value: Any) -> str:
    return str(value or "").strip()


def mutation_family(gene: str, mutation: str) -> str:
    gene = str_clean(gene).upper() or "?"
    mutation = str_clean(mutation) or "?"
    return f"{gene}-{mutation}"


@dataclass
class Candidate:
    peptide: str
    gene: str = "?"
    mutation: str = "?"
    uniprot: str = ""
    length: int = 0
    start_in_protein: int | None = None
    end_in_protein: int | None = None
    mut_position_in_peptide: int | None = None
    source_kind: str = ""
    candidate_class: str = "NATURAL_PRESENTATION_CANDIDATE"

    sources: set[str] = field(default_factory=set)
    observations: list[dict] = field(default_factory=list)
    metadata_conflict: bool = False
    metadata_values: dict[str, set[str]] = field(default_factory=dict)

    audit_status: str = ""
    expander_score: float = 0.0
    anchor_score: float = 0.0
    n_anchor_alleles: int = 0

    mhc_verdict: str = ""
    ic50_min_nM: float | None = None
    binder_alleles: set[str] = field(default_factory=set)
    strong_alleles: set[str] = field(default_factory=set)
    weak_alleles: set[str] = field(default_factory=set)
    best_allele: str = ""

    blast_verdict: str = ""
    steroid_verdict: str = ""
    abc_score: float | None = None
    abc_verdict: str = ""
    tier: str = ""
    risk_category: str = ""
    latam_score: float = 0.0
    latam_delta_pct: float = 0.0
    latam_overall: str = ""
    composite_wetlab_score: float | None = None
    prelab_gate_result: str = ""

    safety_gate: str = "PENDING"
    package_role: str = ""
    prelab_score: float = 0.0
    next_required_gate: str = ""
    notes: list[str] = field(default_factory=list)

    def add_observation(self, source: str, row: dict) -> None:
        self.sources.add(source)
        obs = {
            "source": source,
            "gene": str_clean(row.get("gen") or row.get("gene") or row.get("gen_origen")),
            "mutation": str_clean(row.get("mutacion") or row.get("mutation")),
        }
        self.observations.append(obs)

        gene = obs["gene"].upper()
        mutation = obs["mutation"]
        if gene:
            self.metadata_values.setdefault("gene", set()).add(gene)
            if self.gene in {"", "?"}:
                self.gene = gene
        if mutation:
            self.metadata_values.setdefault("mutation", set()).add(mutation)
            if self.mutation in {"", "?"}:
                self.mutation = mutation

        for key, attr in [
            ("uniprot", "uniprot"),
            ("length", "length"),
            ("start_in_protein", "start_in_protein"),
            ("end_in_protein", "end_in_protein"),
            ("mut_position_in_peptide", "mut_position_in_peptide"),
            ("fuente", "source_kind"),
        ]:
            val = row.get(key)
            if val in (None, "", "None"):
                continue
            if attr == "length":
                self.length = int(to_float(val, self.length or len(self.peptide)))
            elif attr in {"start_in_protein", "end_in_protein", "mut_position_in_peptide"}:
                try:
                    setattr(self, attr, int(to_float(val)))
                except Exception:
                    pass
            elif not getattr(self, attr):
                setattr(self, attr, str_clean(val))

    def finalize_metadata(self) -> None:
        genes = {v for v in self.metadata_values.get("gene", set()) if v}
        muts = {v for v in self.metadata_values.get("mutation", set()) if v}
        self.metadata_conflict = len(genes) > 1 or len(muts) > 1
        if genes and self.gene in {"", "?"}:
            self.gene = sorted(genes)[0]
        if muts and self.mutation in {"", "?"}:
            self.mutation = sorted(muts)[0]
        if not self.length:
            self.length = len(self.peptide)

        if self.gene.upper() in EXCLUDED_STEROIDOGENIC_GENES or self.source_kind == "TAA_OVEREXPRESSION":
            self.candidate_class = "EXCLUDED_STEROIDOGENIC_OR_TAA"
        else:
            self.candidate_class = "NATURAL_PRESENTATION_CANDIDATE"

    def to_row(self) -> dict:
        return {
            "peptide": self.peptide,
            "gene": self.gene,
            "mutation": self.mutation,
            "family": mutation_family(self.gene, self.mutation),
            "length": self.length,
            "class": self.candidate_class,
            "best_allele": self.best_allele,
            "binder_alleles": ";".join(sorted(self.binder_alleles)),
            "ic50_min_nM": self.ic50_min_nM if self.ic50_min_nM is not None else "",
            "mhc_verdict": self.mhc_verdict,
            "audit_status": self.audit_status,
            "blast": self.blast_verdict,
            "steroid": self.steroid_verdict,
            "abc_score": self.abc_score if self.abc_score is not None else "",
            "prelab_gate_result": self.prelab_gate_result,
            "latam_overall": self.latam_overall,
            "composite_wetlab": self.composite_wetlab_score if self.composite_wetlab_score is not None else "",
            "safety_gate": self.safety_gate,
            "package_role": self.package_role,
            "send_to_lab_allowed": "YES" if self.safety_gate == "READY_PRELAB_NATIVE" else "NO",
            "prelab_score": round(self.prelab_score, 2),
            "next_required_gate": self.next_required_gate,
            "metadata_conflict": self.metadata_conflict,
            "sources": ";".join(sorted(self.sources)),
            "notes": " | ".join(self.notes),
        }


def get_candidate(pool: dict[str, Candidate], peptide: Any) -> Candidate | None:
    key = pep_key(peptide)
    if not key:
        return None
    if key not in pool:
        pool[key] = Candidate(peptide=key)
    return pool[key]


def binder_hits_from_predictions(preds: dict) -> tuple[set[str], set[str], set[str], str, float | None]:
    binders: set[str] = set()
    strong: set[str] = set()
    weak: set[str] = set()
    best_allele = ""
    best_ic50: float | None = None
    for allele, pred in (preds or {}).items():
        if not isinstance(pred, dict):
            continue
        klass = str_clean(pred.get("binding_class")).upper()
        ic50 = to_float(pred.get("ic50_nM"), 999999.0)
        if best_ic50 is None or ic50 < best_ic50:
            best_ic50 = ic50
            best_allele = allele
        if klass in {"STRONG", "FUERTE"}:
            binders.add(allele)
            strong.add(allele)
        elif klass in {"WEAK", "DEBIL", "MODERADO"}:
            binders.add(allele)
            weak.add(allele)
    return binders, strong, weak, best_allele, best_ic50


def load_pool() -> tuple[dict[str, Candidate], dict[str, str]]:
    pool: dict[str, Candidate] = {}
    sources: dict[str, str] = {}

    expander, path = latest_json("*_epitope_expander.json")
    if path:
        sources["epitope_expander"] = str(path)
    for row in (expander or {}).get("candidatos_rankeados", []):
        cand = get_candidate(pool, row.get("secuencia"))
        if not cand:
            continue
        cand.add_observation("epitope_expander", row)
        cand.audit_status = str_clean(row.get("audit_status")).upper()
        cand.expander_score = max(cand.expander_score, to_float(row.get("score_final")))
        cand.anchor_score = max(cand.anchor_score, to_float(row.get("anchor_score_ponderado")))
        cand.n_anchor_alleles = max(cand.n_anchor_alleles, int(to_float(row.get("n_alelos_compatibles"))))

    mhc, path = latest_json("*_mhcflurry_validator.json")
    if path:
        sources["mhcflurry_validator"] = str(path)
    for row in (mhc or {}).get("candidatos_validados", []):
        cand = get_candidate(pool, row.get("secuencia"))
        if not cand:
            continue
        cand.add_observation("mhcflurry_validator", row)
        cand.mhc_verdict = str_clean(row.get("veredicto")).upper()
        cand.ic50_min_nM = to_float(row.get("ic50_min_nM"), cand.ic50_min_nM or 0.0)
        cand.expander_score = max(cand.expander_score, to_float(row.get("expander_score")))
        binders, strong, weak, best_allele, best_ic50 = binder_hits_from_predictions(
            row.get("predicciones_completas") or {}
        )
        cand.binder_alleles.update(binders)
        cand.strong_alleles.update(strong)
        cand.weak_alleles.update(weak)
        if best_allele and (not cand.best_allele or (best_ic50 or 999999) <= (cand.ic50_min_nM or 999999)):
            cand.best_allele = best_allele

    extra, path = latest_json("*_extra_validations_CORREGIDA.json")
    if not extra:
        extra, path = latest_json("*_extra_validations*.json")
    if path:
        sources["extra_validations"] = str(path)
    for row in (extra or {}).get("candidatos", []):
        cand = get_candidate(pool, row.get("peptide"))
        if not cand:
            continue
        cand.add_observation("extra_validations", row)
        cand.best_allele = cand.best_allele or str_clean(row.get("allele_referencia"))
        cand.ic50_min_nM = cand.ic50_min_nM or to_float(row.get("ic50_best_nM"), 0.0)
        score = row.get("score_abc") or {}
        cand.abc_score = max(cand.abc_score or 0.0, to_float(score.get("score_total_ABC")))
        cand.abc_verdict = str_clean(score.get("veredicto")).upper() or cand.abc_verdict

    blast, path = latest_json("*_blast_human_proteome.json")
    if path:
        sources["blast_human"] = str(path)
    for row in (blast or {}).get("candidatos", []):
        cand = get_candidate(pool, row.get("peptide"))
        if not cand:
            continue
        cand.add_observation("blast_human", row)
        cand.blast_verdict = str_clean(row.get("veredicto_seguridad")).upper()

    steroid, path = latest_json("*_steroidogenesis_safety.json")
    if path:
        sources["steroidogenesis"] = str(path)
    for row in (steroid or {}).get("candidatos", []):
        cand = get_candidate(pool, row.get("peptide"))
        if not cand:
            continue
        cand.add_observation("steroidogenesis", row)
        cand.steroid_verdict = str_clean(row.get("veredicto_global")).upper()

    categorizer, path = latest_json("*_candidate_categorizer.json")
    if path:
        sources["candidate_categorizer"] = str(path)
    for row in (categorizer or {}).get("candidatos", []):
        cand = get_candidate(pool, row.get("peptide"))
        if not cand:
            continue
        cand.add_observation("candidate_categorizer", row)
        cand.tier = str_clean(row.get("tier")) or cand.tier
        cand.risk_category = str_clean(row.get("riesgo_autoinmunidad")).upper() or cand.risk_category

    latam, path = latest_json("*_latam_coverage_optimizer.json")
    if path:
        sources["latam_coverage_optimizer"] = str(path)
    for row in (latam or {}).get("proposals", []):
        cand = get_candidate(pool, row.get("peptide"))
        if not cand:
            continue
        cand.add_observation("latam_coverage_optimizer", row)
        cand.latam_score = max(cand.latam_score, to_float(row.get("latam_optimizer_score")))
        cand.latam_delta_pct = max(cand.latam_delta_pct, to_float(row.get("local_delta_pct")))
        for allele in row.get("all_binder_alleles") or []:
            if allele:
                cand.binder_alleles.add(allele)

    latam_top, path = latest_json("*_latam_top_validation.json")
    if path:
        sources["latam_top_validation"] = str(path)
    for row in (latam_top or {}).get("candidates", []):
        cand = get_candidate(pool, row.get("peptide"))
        if not cand:
            continue
        cand.add_observation("latam_top_validation", row)
        cand.best_allele = cand.best_allele or str_clean(row.get("reference_allele"))
        cand.ic50_min_nM = cand.ic50_min_nM or to_float(row.get("reference_ic50_nM"), 0.0)
        cand.latam_score = max(cand.latam_score, to_float(row.get("optimizer_score")))
        for allele in row.get("all_binder_alleles") or []:
            if allele:
                cand.binder_alleles.add(allele)
    for row in ((latam_top or {}).get("summary") or {}).get("rows", []):
        cand = get_candidate(pool, row.get("peptide"))
        if not cand:
            continue
        cand.latam_overall = str_clean(row.get("overall")).upper()
        cand.blast_verdict = str_clean(row.get("blast")).upper() or cand.blast_verdict
        cand.steroid_verdict = str_clean(row.get("steroidogenesis")).upper() or cand.steroid_verdict
        cand.abc_score = max(cand.abc_score or 0.0, to_float(row.get("abc_score")))
        cand.abc_verdict = str_clean(row.get("abc_verdict")).upper() or cand.abc_verdict

    gate_files = sorted(
        SESIONES.glob("*_prelab_gate_validation.json"),
        key=lambda p: p.stat().st_mtime,
    ) if SESIONES.exists() else []
    if gate_files:
        sources["prelab_gate_validation"] = " + ".join(p.name for p in gate_files[-5:])
    # Acumula historial: si una tanda posterior no incluye un peptido ya promovido,
    # no debe borrar su gate anterior. Si el mismo peptido reaparece, gana lo ultimo.
    for path in gate_files:
        try:
            prelab_gate = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for item in (prelab_gate or {}).get("results", []):
            cand_info = item.get("candidate") or {}
            cand = get_candidate(pool, cand_info.get("peptide"))
            if not cand:
                continue
            cand.add_observation("prelab_gate_validation", cand_info)

            blast = item.get("blast") or {}
            if not blast.get("skipped"):
                blast_v = str_clean(blast.get("veredicto_seguridad")).upper()
                if blast_v:
                    cand.blast_verdict = blast_v

            steroid = item.get("steroidogenesis") or {}
            steroid_v = str_clean(steroid.get("veredicto_global")).upper()
            if steroid_v:
                cand.steroid_verdict = steroid_v

            abc = item.get("abc") or {}
            score = abc.get("score_abc") or {}
            abc_total = to_float(score.get("score_total_ABC"), None)
            if abc_total is not None:
                cand.abc_score = max(cand.abc_score or 0.0, abc_total)
            abc_v = str_clean(score.get("veredicto")).upper()
            if abc_v:
                cand.abc_verdict = abc_v
            gate_result = str_clean(item.get("gate_result")).upper()
            if gate_result:
                cand.prelab_gate_result = gate_result

    comp_path = latest_file("composite_wetlab_*.csv", RISK_RESULTS) if RISK_RESULTS.exists() else None
    if comp_path:
        sources["risk_calibration_composite"] = str(comp_path)
        try:
            with comp_path.open("r", encoding="utf-8", newline="") as fh:
                for row in csv.DictReader(fh):
                    cand = get_candidate(pool, row.get("peptide"))
                    if not cand:
                        continue
                    cand.add_observation("risk_calibration_composite", row)
                    cand.composite_wetlab_score = max(
                        cand.composite_wetlab_score or 0.0,
                        to_float(row.get("composite_wetlab_score")),
                    )
        except Exception as exc:
            print(f"[PRELAB] No se pudo leer risk composite: {exc}")

    for cand in pool.values():
        cand.finalize_metadata()
    return pool, sources


def classify_and_score(cand: Candidate) -> None:
    notes: list[str] = []

    if cand.metadata_conflict:
        cand.safety_gate = "REVIEW_METADATA_CONFLICT"
        notes.append("Conflicto gen/mutacion entre fuentes; revisar antes de lab.")
    elif cand.candidate_class != "NATURAL_PRESENTATION_CANDIDATE":
        cand.safety_gate = "EXCLUDE_STEROIDOGENIC_OR_TAA"
        notes.append("No usar en panel natural; rama TAA/esteroidogenica excluida.")
    elif cand.audit_status in BAD_AUDIT:
        cand.safety_gate = "EXCLUDE_ATLAS_HEALTHY_TISSUE"
    elif cand.prelab_gate_result.startswith("EXCLUDE"):
        cand.safety_gate = cand.prelab_gate_result
        notes.append("Gate pre-lab previo excluyo este candidato.")
    elif cand.steroid_verdict in BAD_STEROID:
        cand.safety_gate = "EXCLUDE_ADRENAL_SAFETY"
    elif cand.blast_verdict in BAD_BLAST:
        cand.safety_gate = "EXCLUDE_BLAST_OFFTARGET"
    elif cand.steroid_verdict and cand.steroid_verdict not in SAFE_STEROID:
        cand.safety_gate = "REVIEW_STEROID_PANEL"
    elif cand.prelab_gate_result in {"REVIEW_ABC_OR_PROCESSING", "NEEDS_MHC_REFERENCE", "REVIEW_BLAST"}:
        cand.safety_gate = cand.prelab_gate_result
        notes.append("Gate pre-lab previo no promovio; no revalidar en la siguiente tanda.")
    elif cand.blast_verdict in REVIEW_BLAST:
        cand.safety_gate = "REVIEW_BLAST"
    elif cand.blast_verdict in SAFE_BLAST and cand.steroid_verdict in SAFE_STEROID:
        if cand.abc_score is not None and cand.abc_score >= 55:
            cand.safety_gate = "READY_PRELAB_NATIVE"
        else:
            cand.safety_gate = "READY_SAFETY_NEEDS_ABC"
    elif cand.audit_status in SAFE_AUDIT and cand.gene.upper() in DRIVER_GENES:
        cand.safety_gate = "NEEDS_BLAST_STEROID_ABC"
    elif cand.audit_status in REVIEW_AUDIT:
        cand.safety_gate = "REVIEW_ATLAS_OR_ANCHOR"
    else:
        cand.safety_gate = "NEEDS_BASELINE_VALIDATION"

    score = 0.0
    if cand.gene.upper() in DRIVER_GENES:
        score += 10.0
    if cand.audit_status in SAFE_AUDIT:
        score += 12.0
    elif cand.audit_status in REVIEW_AUDIT:
        score += 3.0

    if cand.ic50_min_nM is not None:
        ic50 = cand.ic50_min_nM
        if ic50 <= 50:
            score += 30.0
        elif ic50 <= 150:
            score += 22.0
        elif ic50 <= 500:
            score += 12.0
        elif ic50 <= 1000:
            score += 5.0
    if cand.mhc_verdict in {"FUERTE", "ELITE"}:
        score += 10.0
    elif cand.mhc_verdict in {"MODERADO"}:
        score += 5.0

    score += min(12.0, len(cand.binder_alleles) * 2.0)
    score += min(8.0, cand.n_anchor_alleles * 1.0)
    score += min(8.0, cand.latam_delta_pct * 0.6)
    if cand.abc_score is not None:
        score += min(18.0, cand.abc_score * 0.30)
    if cand.composite_wetlab_score is not None:
        score += min(18.0, cand.composite_wetlab_score * 0.25)
    score += min(10.0, cand.expander_score * 1.2)

    if cand.blast_verdict in SAFE_BLAST:
        score += 12.0
    elif cand.blast_verdict in REVIEW_BLAST:
        score -= 5.0
    elif cand.blast_verdict in BAD_BLAST:
        score -= 80.0

    if cand.steroid_verdict in SAFE_STEROID:
        score += 12.0
    elif cand.steroid_verdict in BAD_STEROID:
        score -= 100.0

    if cand.metadata_conflict:
        score -= 80.0
    if cand.candidate_class != "NATURAL_PRESENTATION_CANDIDATE":
        score -= 100.0

    if cand.safety_gate.startswith("EXCLUDE"):
        cand.package_role = "EXCLUDED"
    elif cand.safety_gate == "READY_PRELAB_NATIVE":
        cand.package_role = "TOP20_READY"
    elif cand.safety_gate in {"READY_SAFETY_NEEDS_ABC", "NEEDS_BLAST_STEROID_ABC"}:
        cand.package_role = "RESERVE_PENDING_GATE"
    elif cand.safety_gate.startswith("REVIEW"):
        cand.package_role = "REVIEW_ONLY"
    else:
        cand.package_role = "ARCHIVE_PENDING"

    if cand.safety_gate == "READY_PRELAB_NATIVE":
        cand.next_required_gate = "Puede entrar a shortlist; antes de lab confirmar IEDB oficial y 3D si falta."
    elif cand.safety_gate == "READY_SAFETY_NEEDS_ABC":
        cand.next_required_gate = "NO enviar todavia: correr/confirmar A+B+C antes de panel experimental."
    elif cand.safety_gate == "NEEDS_BLAST_STEROID_ABC":
        cand.next_required_gate = "NO enviar todavia: correr BLAST humano + panel esteroidogenico + A+B+C."
    elif cand.safety_gate == "REVIEW_ABC_OR_PROCESSING":
        cand.next_required_gate = "No revalidar igual: A+B+C marginal; requiere nuevo modelo/procesamiento o descartar."
    elif cand.safety_gate == "NEEDS_MHC_REFERENCE":
        cand.next_required_gate = "No revalidar igual: falta HLA/IC50 de referencia; generar referencia MHC primero."
    elif cand.safety_gate == "REVIEW_METADATA_CONFLICT":
        cand.next_required_gate = "NO enviar: resolver gen/mutacion canonica desde expander antes de usar."
    elif cand.safety_gate.startswith("EXCLUDE"):
        cand.next_required_gate = "No usar salvo revision experta."
    else:
        cand.next_required_gate = "Revision manual de seguridad/metadata."

    cand.prelab_score = round(score, 2)
    cand.notes.extend(notes)


def ranked_candidates(pool: dict[str, Candidate]) -> list[Candidate]:
    for cand in pool.values():
        classify_and_score(cand)
    return sorted(
        pool.values(),
        key=lambda c: (
            c.package_role == "EXCLUDED",
            c.safety_gate.startswith("REVIEW"),
            -c.prelab_score,
            c.ic50_min_nM if c.ic50_min_nM is not None else 999999.0,
            c.peptide,
        ),
    )


def pick_diverse_panel(candidates: list[Candidate], size: int) -> list[Candidate]:
    allowed_roles = {"TOP20_READY", "RESERVE_PENDING_GATE", "ARCHIVE_PENDING"}
    out: list[Candidate] = []
    per_gene: dict[str, int] = {}
    per_family: dict[str, int] = {}

    def can_add(c: Candidate, relaxed: bool = False) -> bool:
        if c.package_role not in allowed_roles:
            return False
        if c.metadata_conflict or c.safety_gate.startswith("EXCLUDE"):
            return False
        if c.candidate_class != "NATURAL_PRESENTATION_CANDIDATE":
            return False
        fam = mutation_family(c.gene, c.mutation)
        gene_limit = 8 if relaxed else 6
        fam_limit = 5 if relaxed else 3
        if per_gene.get(c.gene, 0) >= gene_limit:
            return False
        if per_family.get(fam, 0) >= fam_limit:
            return False
        return True

    for relaxed in (False, True):
        for cand in candidates:
            if len(out) >= size:
                break
            if cand in out:
                continue
            if not can_add(cand, relaxed=relaxed):
                continue
            out.append(cand)
            per_gene[cand.gene] = per_gene.get(cand.gene, 0) + 1
            fam = mutation_family(cand.gene, cand.mutation)
            per_family[fam] = per_family.get(fam, 0) + 1
        if len(out) >= size:
            break
    return out


def select_reserve(candidates: list[Candidate], selected: list[Candidate], size: int) -> list[Candidate]:
    selected_peps = {c.peptide for c in selected}
    out = []
    for cand in candidates:
        if cand.peptide in selected_peps:
            continue
        if cand.package_role == "EXCLUDED":
            continue
        if cand.candidate_class != "NATURAL_PRESENTATION_CANDIDATE":
            continue
        if cand.metadata_conflict:
            continue
        out.append(cand)
        if len(out) >= size:
            break
    return out


def rescue_families(candidates: list[Candidate], leads: list[Candidate], max_per_family: int) -> dict[str, list[Candidate]]:
    by_family: dict[str, list[Candidate]] = {}
    for cand in candidates:
        fam = mutation_family(cand.gene, cand.mutation)
        by_family.setdefault(fam, []).append(cand)

    out: dict[str, list[Candidate]] = {}
    for lead in leads:
        fam = mutation_family(lead.gene, lead.mutation)
        family_rows = [
            c for c in by_family.get(fam, [])
            if c.candidate_class == "NATURAL_PRESENTATION_CANDIDATE"
            and not c.metadata_conflict
            and not c.safety_gate.startswith("EXCLUDE")
        ]
        family_rows.sort(key=lambda c: (
            abs((c.length or len(c.peptide)) - 9),
            -c.prelab_score,
            c.peptide,
        ))
        out[fam] = family_rows[:max_per_family]
    return out


def preferred_anchor_residue(allele: str, pos: int) -> str | None:
    options = HLA_ANCHORS.get(allele, {}).get(pos)
    if not options:
        return None
    # Deterministic and conservative: first residue in local motif string.
    return options[0]


def generate_synthetic_analogs(leads: list[Candidate], max_per_parent: int = 3) -> list[dict]:
    analogs: list[dict] = []
    for cand in leads:
        allele = cand.best_allele or (sorted(cand.binder_alleles)[0] if cand.binder_alleles else "")
        if allele not in HLA_ANCHORS:
            continue
        changes: list[tuple[int, str, str]] = []
        L = len(cand.peptide)
        for pos, allowed in HLA_ANCHORS[allele].items():
            idx = pos - 1 if pos > 0 else L + pos
            if idx < 0 or idx >= L:
                continue
            one_based = idx + 1
            if cand.mut_position_in_peptide and one_based == cand.mut_position_in_peptide:
                continue
            current = cand.peptide[idx]
            if current in allowed:
                continue
            target = preferred_anchor_residue(allele, pos)
            if target and target != current:
                changes.append((idx, current, target))

        made = 0
        for idx, current, target in changes:
            seq = cand.peptide[:idx] + target + cand.peptide[idx + 1:]
            analogs.append({
                "parent_peptide": cand.peptide,
                "analog_peptide": seq,
                "gene": cand.gene,
                "mutation": cand.mutation,
                "allele": allele,
                "changed_position": idx + 1,
                "change": f"{current}{idx + 1}{target}",
                "class": "SYNTHETIC_OPTIMIZED_ANALOG",
                "use_limit": "NO usar para demostrar presentacion natural; rama separada.",
            })
            made += 1
            if made >= max_per_parent:
                break
        if changes and made < max_per_parent and len(changes) >= 2:
            seq_list = list(cand.peptide)
            change_labels = []
            for idx, current, target in changes[:2]:
                seq_list[idx] = target
                change_labels.append(f"{current}{idx + 1}{target}")
            analogs.append({
                "parent_peptide": cand.peptide,
                "analog_peptide": "".join(seq_list),
                "gene": cand.gene,
                "mutation": cand.mutation,
                "allele": allele,
                "changed_position": "combined",
                "change": "+".join(change_labels),
                "class": "SYNTHETIC_OPTIMIZED_ANALOG",
                "use_limit": "NO usar para demostrar presentacion natural; rama separada.",
            })
    return analogs


def panel_stats(rows: list[Candidate]) -> dict:
    by_gene: dict[str, int] = {}
    by_hla: dict[str, int] = {}
    by_gate: dict[str, int] = {}
    for c in rows:
        by_gene[c.gene] = by_gene.get(c.gene, 0) + 1
        by_gate[c.safety_gate] = by_gate.get(c.safety_gate, 0) + 1
        for allele in c.binder_alleles or ({c.best_allele} if c.best_allele else set()):
            by_hla[allele] = by_hla.get(allele, 0) + 1
    return {
        "by_gene": dict(sorted(by_gene.items())),
        "by_hla": dict(sorted(by_hla.items())),
        "by_gate": dict(sorted(by_gate.items())),
    }


def build_package(panel_size: int, reserve_size: int, archive_size: int, rescue_size: int,
                  include_synthetic: bool) -> dict:
    pool, sources = load_pool()
    ranked = ranked_candidates(pool)
    top20 = pick_diverse_panel(ranked, panel_size)
    reserve = select_reserve(ranked, top20, reserve_size)
    archive = [
        c for c in ranked
        if c.candidate_class == "NATURAL_PRESENTATION_CANDIDATE"
        and not c.safety_gate.startswith("EXCLUDE")
    ][:archive_size]
    ready_leads = [c for c in top20 if c.safety_gate == "READY_PRELAB_NATIVE"]
    if not ready_leads:
        ready_leads = top20[:4]
    rescue = rescue_families(ranked, ready_leads[:5], rescue_size)
    synthetic = generate_synthetic_analogs(ready_leads[:5]) if include_synthetic else []
    excluded = [c for c in ranked if c.package_role == "EXCLUDED"][:50]
    review = [c for c in ranked if c.safety_gate.startswith("REVIEW")][:50]

    return {
        "ok": True,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "purpose": "Pre-lab attrition package: ampliar candidatos sin bajar el gate de seguridad.",
        "rules": {
            "natural_label": "NATURAL_PRESENTATION_CANDIDATE",
            "synthetic_label": "SYNTHETIC_OPTIMIZED_ANALOG",
            "do_not_mix": True,
            "not_clinical_validation": True,
        },
        "sources": sources,
        "counts": {
            "pool_total": len(pool),
            "ranked_natural_nonexcluded": len(archive),
            "top_panel": len(top20),
            "reserve": len(reserve),
            "archive": len(archive),
            "review": len(review),
            "excluded": len(excluded),
            "synthetic_analogs": len(synthetic),
        },
        "stats": {
            "top_panel": panel_stats(top20),
            "reserve": panel_stats(reserve),
        },
        "top20_experimental_screening": [c.to_row() for c in top20],
        "top50_reserve": [c.to_row() for c in reserve],
        "top100_computational_archive": [c.to_row() for c in archive],
        "rescue_families": {
            fam: [c.to_row() for c in rows]
            for fam, rows in rescue.items()
        },
        "synthetic_optimized_analogs": synthetic,
        "review_required": [c.to_row() for c in review],
        "excluded_by_safety": [c.to_row() for c in excluded],
        "next_action": (
            "Usar TOP20_READY como shortlist; los RESERVE_PENDING_GATE requieren "
            "BLAST/esteroidogenico/A+B+C antes de enviarse a laboratorio."
        ),
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def render_table(rows: list[dict], limit: int = 30) -> str:
    esc = html.escape
    if not rows:
        return "<p class='muted'>Sin filas.</p>"
    body = []
    for idx, row in enumerate(rows[:limit], 1):
        body.append(
            "<tr>"
            f"<td>{idx}</td>"
            f"<td><code>{esc(str(row.get('peptide', '')))}</code></td>"
            f"<td>{esc(str(row.get('gene', '')))}</td>"
            f"<td>{esc(str(row.get('mutation', '')))}</td>"
            f"<td>{esc(str(row.get('best_allele', '')))}</td>"
            f"<td>{esc(str(row.get('ic50_min_nM', '')))}</td>"
            f"<td>{esc(str(row.get('abc_score', '')))}</td>"
            f"<td>{esc(str(row.get('safety_gate', '')))}</td>"
            f"<td>{esc(str(row.get('send_to_lab_allowed', '')))}</td>"
            f"<td>{esc(str(row.get('prelab_score', '')))}</td>"
            f"<td>{esc(str(row.get('next_required_gate', '')))}</td>"
            "</tr>"
        )
    return (
        "<table><tr><th>#</th><th>Peptido</th><th>Gen</th><th>Mutacion</th>"
        "<th>HLA</th><th>IC50</th><th>A+B+C</th><th>Gate</th>"
        "<th>Enviar lab</th><th>Score</th><th>Siguiente gate</th></tr>"
        + "".join(body)
        + "</table>"
    )


def render_html(data: dict) -> str:
    esc = html.escape
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    counts = data["counts"]
    top_rows = data["top20_experimental_screening"]
    reserve_rows = data["top50_reserve"]
    review_rows = data["review_required"]
    excluded_rows = data["excluded_by_safety"]

    rescue_blocks = []
    for fam, rows in data["rescue_families"].items():
        rescue_blocks.append(f"<h3>{esc(fam)}</h3>")
        rescue_blocks.append(render_table(rows, limit=20))

    synth = data["synthetic_optimized_analogs"]
    synth_rows = []
    for idx, row in enumerate(synth[:30], 1):
        synth_rows.append(
            "<tr>"
            f"<td>{idx}</td>"
            f"<td><code>{esc(row['parent_peptide'])}</code></td>"
            f"<td><code>{esc(row['analog_peptide'])}</code></td>"
            f"<td>{esc(row['allele'])}</td>"
            f"<td>{esc(str(row['change']))}</td>"
            f"<td>{esc(row['use_limit'])}</td>"
            "</tr>"
        )
    synth_table = (
        "<p class='muted'>Rama sintetica no generada en esta corrida.</p>"
        if not synth_rows else
        "<table><tr><th>#</th><th>Parent</th><th>Analogo</th><th>HLA</th>"
        "<th>Cambio</th><th>Uso permitido</th></tr>"
        + "".join(synth_rows) + "</table>"
    )

    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE - Pre-Lab Expansion Package</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#172033;background:#f8fafc}}
h1{{font-size:24px;color:#12245a;margin-bottom:4px}}
h2{{font-size:18px;color:#12245a;margin-top:26px}}
h3{{font-size:15px;color:#1f2a70;margin-top:18px}}
.box{{background:white;border-left:4px solid #1d4ed8;padding:12px 14px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.08)}}
.warn{{border-left-color:#f97316;background:#fff7ed}}
.ok{{border-left-color:#16a34a;background:#f0fdf4}}
.muted{{color:#667085;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:12px;background:white;margin-top:8px}}
th{{background:#1f2a70;color:white;text-align:left;padding:7px}}
td{{border:1px solid #d8dee9;padding:7px;vertical-align:top}}
code{{font-family:Consolas,monospace;background:#eef2ff;padding:2px 4px;border-radius:3px}}
</style></head><body>
<h1>CONN-CURE - Pre-Lab Expansion Package</h1>
<p class="muted">Generado: {esc(generated)}. Computacional interno; no es validacion clinica.</p>

<div class="box ok">
<p><b>Objetivo:</b> ampliar la banca de candidatos sin bajar el gate de seguridad.</p>
<p><b>Regla:</b> NATURAL_PRESENTATION_CANDIDATE y SYNTHETIC_OPTIMIZED_ANALOG quedan separados.</p>
</div>

<div class="box warn">
<p><b>Uso correcto:</b> solo los candidatos READY_PRELAB_NATIVE pueden entrar a shortlist.
Los candidatos RESERVE/PENDING requieren BLAST humano, panel esteroidogenico, A+B+C,
IEDB coverage oficial y/o 3D antes de enviarse como panel experimental.</p>
</div>

<div class="box">
<p><b>Pool total:</b> {counts['pool_total']} |
<b>Top panel:</b> {counts['top_panel']} |
<b>Reserva:</b> {counts['reserve']} |
<b>Archivo:</b> {counts['archive']} |
<b>Revision:</b> {counts['review']} |
<b>Excluidos:</b> {counts['excluded']} |
<b>Sinteticos:</b> {counts['synthetic_analogs']}</p>
</div>

<h2>Top 20 experimental screening panel</h2>
{render_table(top_rows, limit=50)}

<h2>Top 50 reserve panel</h2>
{render_table(reserve_rows, limit=50)}

<h2>Rescue families por lead/subtipo</h2>
{''.join(rescue_blocks) if rescue_blocks else "<p class='muted'>Sin familias de rescate.</p>"}

<h2>Rama sintetica separada</h2>
{synth_table}

<h2>Revision requerida</h2>
{render_table(review_rows, limit=50)}

<h2>Excluidos por seguridad</h2>
{render_table(excluded_rows, limit=50)}
</body></html>"""


def save_outputs(data: dict) -> tuple[Path, Path, dict[str, Path]]:
    SESIONES.mkdir(parents=True, exist_ok=True)
    REPORTES.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = SESIONES / f"{ts}_prelab_expansion_package.json"
    html_path = REPORTES / f"CONN_CURE_PreLab_Expansion_Package_{ts}.html"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(render_html(data), encoding="utf-8")

    csv_paths = {
        "top20": REPORTES / f"CONN_CURE_PreLab_Top20_{ts}.csv",
        "reserve": REPORTES / f"CONN_CURE_PreLab_Reserve50_{ts}.csv",
        "archive": REPORTES / f"CONN_CURE_PreLab_Archive100_{ts}.csv",
        "review": REPORTES / f"CONN_CURE_PreLab_Review_{ts}.csv",
        "excluded": REPORTES / f"CONN_CURE_PreLab_Excluded_{ts}.csv",
        "synthetic": REPORTES / f"CONN_CURE_PreLab_Synthetic_Separate_{ts}.csv",
    }
    write_csv(csv_paths["top20"], data["top20_experimental_screening"])
    write_csv(csv_paths["reserve"], data["top50_reserve"])
    write_csv(csv_paths["archive"], data["top100_computational_archive"])
    write_csv(csv_paths["review"], data["review_required"])
    write_csv(csv_paths["excluded"], data["excluded_by_safety"])
    write_csv(csv_paths["synthetic"], data["synthetic_optimized_analogs"])
    return json_path, html_path, csv_paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel-size", type=int, default=20)
    parser.add_argument("--reserve-size", type=int, default=50)
    parser.add_argument("--archive-size", type=int, default=100)
    parser.add_argument("--rescue-size", type=int, default=20)
    parser.add_argument("--include-synthetic", action="store_true")
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args(argv)

    print("=" * 72)
    print("CONN-CURE - Pre-Lab Expansion Package")
    print("=" * 72)
    data = build_package(
        panel_size=args.panel_size,
        reserve_size=args.reserve_size,
        archive_size=args.archive_size,
        rescue_size=args.rescue_size,
        include_synthetic=args.include_synthetic,
    )
    json_path, html_path, csv_paths = save_outputs(data)
    counts = data["counts"]
    print(f"[PRELAB] Pool total: {counts['pool_total']}")
    print(f"[PRELAB] Top panel: {counts['top_panel']} | Reserve: {counts['reserve']} | Archive: {counts['archive']}")
    print(f"[PRELAB] Review: {counts['review']} | Excluded: {counts['excluded']} | Synthetic: {counts['synthetic_analogs']}")
    print(f"[PRELAB] JSON: {json_path}")
    print(f"[PRELAB] HTML: {html_path}")
    for name, path in csv_paths.items():
        print(f"[PRELAB] CSV {name}: {path}")
    print("[PRELAB] Top panel:")
    for i, row in enumerate(data["top20_experimental_screening"][:10], 1):
        print(
            f"  {i}. {row['peptide']} ({row['gene']} {row['mutation']}) "
            f"{row['safety_gate']} score={row['prelab_score']}"
        )

    if args.open:
        try:
            if sys.platform == "win32":
                os.startfile(str(html_path))  # type: ignore[attr-defined]
            else:
                import webbrowser
                webbrowser.open(html_path.resolve().as_uri())
        except Exception as exc:
            print(f"[PRELAB] No se pudo abrir HTML: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
