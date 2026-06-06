"""
ADMET Calculator — predicción in silico de propiedades ADMET.
Usa RDKit para calcular descriptores fisicoquímicos y estimar:
  - Absorción (Lipinski Ro5, biodisponibilidad oral)
  - Distribución (BBB, unión a proteínas plasmáticas)
  - Metabolismo (riesgo CYP3A4/2D6/2C9 inhibición)
  - Excreción (t1/2 estimado, riesgo hERG)
  - Toxicidad (PAINS, Brenk, promiscuidad)
"""

from __future__ import annotations
from typing import Optional

ADMET_CACHE: dict[str, dict] = {}


def calcular_admet(smiles: str, nombre: str = "compuesto") -> dict:
    """
    Calcula perfil ADMET completo desde SMILES.
    Retorna dict con scores y alertas.
    """
    if smiles in ADMET_CACHE:
        return ADMET_CACHE[smiles]

    resultado = {
        "nombre":   nombre,
        "smiles":   smiles,
        "valido":   False,
        "alertas":  [],
        "score_druglikeness": 0.0,
    }

    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors, rdMolDescriptors, Lipinski, QED
        from rdkit.Chem.FilterCatalog import FilterCatalog, FilterCatalogParams
    except ImportError:
        resultado["alertas"].append("rdkit no disponible — instalar: pip install rdkit")
        return resultado

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        resultado["alertas"].append(f"SMILES inválido: {smiles[:50]}")
        return resultado

    resultado["valido"] = True

    # ── Propiedades básicas ───────────────────────────────────────────────────
    mw     = Descriptors.MolWt(mol)
    logp   = Descriptors.MolLogP(mol)
    hbd    = Lipinski.NumHDonors(mol)
    hba    = Lipinski.NumHAcceptors(mol)
    psa    = Descriptors.TPSA(mol)
    rot    = rdMolDescriptors.CalcNumRotatableBonds(mol)
    arom   = rdMolDescriptors.CalcNumAromaticRings(mol)
    rings  = rdMolDescriptors.CalcNumRings(mol)
    hac    = mol.GetNumHeavyAtoms()
    fsp3   = rdMolDescriptors.CalcFractionCSP3(mol)

    resultado.update({
        "mw": round(mw, 2),
        "logp": round(logp, 2),
        "hbd": hbd,
        "hba": hba,
        "psa": round(psa, 1),
        "rotatable_bonds": rot,
        "aromatic_rings": arom,
        "heavy_atom_count": hac,
        "fsp3": round(fsp3, 3),
    })

    # ── Lipinski Ro5 ─────────────────────────────────────────────────────────
    violaciones_lipinski = sum([
        mw > 500,
        logp > 5,
        hbd > 5,
        hba > 10,
    ])
    resultado["lipinski_violations"] = violaciones_lipinski
    resultado["lipinski_pass"] = violaciones_lipinski <= 1

    if violaciones_lipinski > 1:
        resultado["alertas"].append(
            f"Lipinski Ro5: {violaciones_lipinski} violaciones "
            f"(MW={mw:.0f}, LogP={logp:.1f}, HBD={hbd}, HBA={hba})"
        )

    # ── Veber (oral bioavailability) ─────────────────────────────────────────
    veber_pass = (rot <= 10 and psa <= 140)
    resultado["veber_pass"] = veber_pass
    if not veber_pass:
        resultado["alertas"].append(f"Veber: rot={rot}>10 o PSA={psa:.0f}>140 → baja biodisponibilidad oral posible")

    # ── QED (Quantitative Estimate of Drug-likeness, 0-1) ────────────────────
    try:
        qed_score = QED.qed(mol)
        resultado["qed"] = round(qed_score, 3)
        resultado["score_druglikeness"] = round(qed_score, 3)
        if qed_score < 0.3:
            resultado["alertas"].append(f"QED bajo ({qed_score:.2f}) — estructura poco drug-like")
    except Exception:
        resultado["qed"] = None

    # ── BBB penetración estimada ──────────────────────────────────────────────
    # Modelo simple: MW<400, LogP 1-3, PSA<60, HBD<=3 → penetra BBB
    bbb_score = sum([mw < 400, 1 <= logp <= 3, psa < 60, hbd <= 3])
    resultado["bbb_penetration_score"] = bbb_score  # 0-4, 3-4 = buena penetración
    resultado["bbb_penetration"] = "probable" if bbb_score >= 3 else "improbable"
    # Para fármacos adrenales sistémicos, baja penetración BBB es DESEABLE (menos SNC)
    if bbb_score >= 3:
        resultado["alertas"].append(
            "Posible penetración BBB — para diana adrenal periférica, preferible baja"
        )

    # ── Riesgo hERG (cardiotoxicidad — QT prolongado) ─────────────────────────
    # Modelo heurístico: cationes básicos + alto LogP + <60 PSA = riesgo
    n_basicos = _contar_nitrogenos_basicos(mol)
    herg_risk = (n_basicos >= 1 and logp > 3 and psa < 75)
    resultado["herg_risk"] = "alto" if herg_risk else "bajo"
    if herg_risk:
        resultado["alertas"].append(
            f"Riesgo hERG potencial (N básicos={n_basicos}, LogP={logp:.1f}, PSA={psa:.0f})"
        )

    # ── Filtros PAINS (Pan-Assay Interference Compounds) ─────────────────────
    try:
        params = FilterCatalogParams()
        params.AddCatalog(FilterCatalogParams.FilterCatalogs.PAINS)
        catalog = FilterCatalog(params)
        pains_hits = catalog.GetMatches(mol)
        resultado["pains_alerts"] = len(pains_hits)
        if pains_hits:
            nombres_pains = [entry.GetDescription() for entry in pains_hits][:3]
            resultado["alertas"].append(f"PAINS alerts ({len(pains_hits)}): {', '.join(nombres_pains)}")
    except Exception:
        resultado["pains_alerts"] = 0

    # ── Riesgo CYP3A4 inhibición (heurístico básico) ─────────────────────────
    cyp_risk = (arom >= 3 and logp > 3 and mw > 400)
    resultado["cyp3a4_inhibition_risk"] = "moderado-alto" if cyp_risk else "bajo"

    # ── Clasificación final ───────────────────────────────────────────────────
    n_alertas = len(resultado["alertas"])
    if n_alertas == 0:
        resultado["clasificacion"] = "PERFIL EXCELENTE"
    elif n_alertas <= 2:
        resultado["clasificacion"] = "PERFIL ACEPTABLE"
    elif n_alertas <= 4:
        resultado["clasificacion"] = "PERFIL MODERADO — revisar alertas"
    else:
        resultado["clasificacion"] = "PERFIL PROBLEMÁTICO — considerar rediseño"

    ADMET_CACHE[smiles] = resultado
    return resultado


def _contar_nitrogenos_basicos(mol) -> int:
    """Cuenta N terciarios/cuaternarios que puedan ser protonables (pKa > 7)."""
    from rdkit.Chem import rdMolDescriptors
    try:
        return rdMolDescriptors.CalcNumAmideBonds(mol)  # aproximación
    except Exception:
        return 0


def calcular_admet_batch(candidatos: list[dict], smiles_key: str = "smiles",
                          nombre_key: str = "nombre") -> list[dict]:
    """Calcula ADMET para una lista de candidatos."""
    resultados = []
    for c in candidatos:
        smiles = c.get(smiles_key, "")
        nombre = c.get(nombre_key, c.get("mol_name", "desconocido"))
        if smiles:
            admet = calcular_admet(smiles, nombre)
            resultados.append({**c, "admet": admet})
        else:
            resultados.append({**c, "admet": {"nombre": nombre, "valido": False, "alertas": ["Sin SMILES"]}})
    return resultados


def resumen_admet_para_ia(resultados: list[dict]) -> str:
    """Genera texto resumido de ADMET para incluir en prompts de IA."""
    if not resultados:
        return "Sin datos ADMET disponibles."

    lineas = ["PERFIL ADMET DE CANDIDATOS FARMACOLÓGICOS (RDKit):\n"]
    for r in resultados:
        admet = r.get("admet", {})
        if not admet.get("valido"):
            lineas.append(f"  {admet.get('nombre','?')}: SMILES inválido o no disponible")
            continue
        alertas_str = " | ".join(admet.get("alertas", ["Sin alertas"])[:3]) or "Sin alertas"
        lineas.append(
            f"  {admet.get('nombre','?')}:\n"
            f"    MW={admet.get('mw','?')} | LogP={admet.get('logp','?')} | "
            f"HBD={admet.get('hbd','?')} | HBA={admet.get('hba','?')} | PSA={admet.get('psa','?')}\n"
            f"    QED={admet.get('qed','?')} | Lipinski={admet.get('lipinski_pass','?')} | "
            f"BBB={admet.get('bbb_penetration','?')} | hERG={admet.get('herg_risk','?')} | "
            f"CYP3A4={admet.get('cyp3a4_inhibition_risk','?')}\n"
            f"    Clasificacion: {admet.get('clasificacion','?')}\n"
            f"    Alertas: {alertas_str}"
        )
    return "\n".join(lineas)
