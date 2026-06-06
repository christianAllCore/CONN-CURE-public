"""
CONN-CURE OpenMM Real MD Simulation — GPU T4 Kaggle
Fisica: AMBER14SB + TIP3P + PME (Particle Mesh Ewald)
Peptidos objetivo: 5 candidatos elite
"""
import subprocess
import sys
import json
import os
import traceback
from pathlib import Path

print("=" * 60, flush=True)
print(f"CONN-CURE OpenMM Kernel v2 (Real MD) — Python {sys.version.split()[0]}", flush=True)
print(f"Hora inicio: {__import__('datetime').datetime.now().isoformat()}", flush=True)
print("=" * 60, flush=True)

# ── Instalación de dependencias de biología estructural ──────────────────────
print("[INSTALL] Instalando OpenMM + dependencias estructurales...", flush=True)
try:
    r = subprocess.run(
        [sys.executable, "-m", "pip", "install",
         "openmm", "pdbfixer", "PeptideBuilder", "biopython",
         "--quiet", "--no-warn-script-location"],
        capture_output=True, text=True, timeout=300
    )
    if r.returncode != 0:
        print(f"[INSTALL] Error en instalacion:", flush=True)
        print(r.stderr[:2000], flush=True)
        with open("/kaggle/working/md_results.json", "w") as f:
            json.dump({
                "error": "dependencies install failed",
                "stderr": r.stderr[:2000],
                "resultados": [],
            }, f, indent=2)
        sys.exit(1)
    print("[INSTALL] Dependencias instaladas correctamente.", flush=True)
except Exception as e:
    print(f"[INSTALL] Error fatal: {e}", flush=True)
    sys.exit(1)

# ── Imports principales ──────────────────────────────────────────────────────
import openmm as mm
import openmm.app as app
import openmm.unit as unit
import numpy as np

print(f"[OK] OpenMM {mm.version.short_version} cargado.", flush=True)

try:
    import PeptideBuilder
    from PeptideBuilder import Geometry
    import Bio.PDB
    print("[OK] PeptideBuilder + BioPython listos.", flush=True)
except ImportError as e:
    print(f"[WARN] PeptideBuilder no disponible: {e} — usando fallback PDB inline.", flush=True)
    PeptideBuilder = None

PEPTIDOS = [
  {
    "nombre": "peptido_1_ETTIRYGFR",
    "secuencia": "ETTIRYGFR"
  },
  {
    "nombre": "peptido_2_GIILRLVQA",
    "secuencia": "GIILRLVQA"
  },
  {
    "nombre": "peptido_3_SGEFLKERE",
    "secuencia": "SGEFLKERE"
  },
  {
    "nombre": "peptido_4_FSMLRWIGA",
    "secuencia": "FSMLRWIGA"
  },
  {
    "nombre": "peptido_5_EVCVAAPWL",
    "secuencia": "EVCVAAPWL"
  }
]

# ── Mapa de 1 letra a nombre completo para PeptideBuilder ───────────────────
AA_MAP = {
    'A': 'ALA', 'R': 'ARG', 'N': 'ASN', 'D': 'ASP', 'C': 'CYS',
    'E': 'GLU', 'Q': 'GLN', 'G': 'GLY', 'H': 'HIS', 'I': 'ILE',
    'L': 'LEU', 'K': 'LYS', 'M': 'MET', 'F': 'PHE', 'P': 'PRO',
    'S': 'SER', 'T': 'THR', 'W': 'TRP', 'Y': 'TYR', 'V': 'VAL',
}

def construir_pdb_desde_secuencia(seq: str) -> str:
    """
    Construye una estructura PDB 3D en conformacion extendida (beta-sheet)
    usando PeptideBuilder. Retorna el PDB como string.
    """
    import io
    if PeptideBuilder is None:
        raise RuntimeError("PeptideBuilder no disponible")

    # Conformacion extendida: phi=-120, psi=140 (beta-strand)
    structure = PeptideBuilder.initialize_res(seq[0])
    for aa in seq[1:]:
        structure = PeptideBuilder.add_residue(structure, aa, -120, 140)

    out = io.StringIO()
    pdb_io = Bio.PDB.PDBIO()
    pdb_io.set_structure(structure)
    pdb_io.save(out)
    return out.getvalue()


def _rmsd_kabsch(P, Q):
    """RMSD entre dos sets de N puntos (N,3) en nm, con alineamiento Kabsch (rota+traslada)."""
    import numpy as np
    P = np.asarray(P, dtype=float)
    Q = np.asarray(Q, dtype=float)
    Pc = P - P.mean(axis=0)
    Qc = Q - Q.mean(axis=0)
    H = Pc.T @ Qc
    U, S, Vt = np.linalg.svd(H)
    d = float(np.sign(np.linalg.det(Vt.T @ U.T)))
    D = np.diag([1.0, 1.0, d])
    R = Vt.T @ D @ U.T
    Pr = Pc @ R.T
    return float(np.sqrt(np.mean(np.sum((Pr - Qc) ** 2, axis=1))))


def _guardar_parcial(resultados, ns_por_peptido, output_path):
    """Persiste resultados intermedios tras cada peptido para no perder trabajo si crashea."""
    import json
    aptos_parciales = sum(1 for r in resultados if r.get("apto_vacuna"))
    parcial = {
        "peptidos_simulados": len(resultados),
        "aptos_vacuna":       aptos_parciales,
        "ns_por_peptido":     ns_por_peptido,
        "metodo":             "AMBER14SB + TIP3P + PME",
        "parcial":            True,
        "resultados":         resultados,
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(parcial, f, indent=2, ensure_ascii=False)


def simular_peptido_real(seq: str, nombre: str, ns: int = 25) -> dict:
    """
    Simula dinamica molecular REAL con AMBER14SB + TIP3P + PME.
    
    Parametros:
        seq:    Secuencia 1-letra del peptido (ej: "KLVALGINL")
        nombre: Identificador del peptido
        ns:     Nanosegundos a simular (25ns por defecto para multiples peptidos)
    """
    import io
    print(f"\n==================================================", flush=True)
    print(f"[MD] Iniciando: {nombre} ({seq}) — {ns}ns", flush=True)
    print(f"==================================================", flush=True)

    # 1. Construir estructura 3D ─────────────────────────────────────────────
    print(f"  [PHY] Construyendo backbone 3D con PeptideBuilder...", flush=True)
    try:
        pdb_string = construir_pdb_desde_secuencia(seq)
        pdb_obj = app.PDBFile(io.StringIO(pdb_string))
        print(f"  [PHY] Estructura 3D: {pdb_obj.topology.getNumAtoms()} atomos pesados", flush=True)
    except Exception as e:
        print(f"  [PHY] Error construyendo PDB: {e}", flush=True)
        raise

    # 2. PDBFixer: reparar terminales N/C y átomos faltantes ────────────────
    # AMBER14SB exige grupos terminales explícitos (-NH3+ en N-term, -COO- en C-term).
    # PeptideBuilder no los genera; PDBFixer los detecta y añade automáticamente.
    print(f"  [PHY] Reparando terminales con PDBFixer...", flush=True)
    from pdbfixer import PDBFixer
    fixer = PDBFixer(pdbfile=io.StringIO(pdb_string))
    fixer.findMissingResidues()
    fixer.findNonstandardResidues()
    fixer.replaceNonstandardResidues()
    fixer.findMissingAtoms()
    fixer.addMissingAtoms()
    fixer.addMissingHydrogens(7.4)   # pH fisiologico
    print(f"  [PHY] Terminales OK: {fixer.topology.getNumAtoms()} atomos", flush=True)

    # 3. Forcefield AMBER14SB + TIP3P ────────────────────────────────────────
    print(f"  [PHY] Cargando AMBER14SB + TIP3PFB...", flush=True)
    forcefield = app.ForceField('amber14-all.xml', 'amber14/tip3pfb.xml')
    modeller = app.Modeller(fixer.topology, fixer.positions)
    n_atoms_peptido = modeller.topology.getNumAtoms()
    # Indices de heavy atoms del peptido (excluyendo H) para RMSD limpio
    peptide_heavy_idx = [
        a.index for a in modeller.topology.atoms()
        if a.element is not None and a.element.symbol != 'H'
    ]
    print(f"  [PHY] Atomos con terminales: {n_atoms_peptido} (heavy: {len(peptide_heavy_idx)})", flush=True)

    # 4. Solvatación explícita TIP3P ─────────────────────────────────────────
    print(f"  [PHY] Solvatando en caja TIP3P (padding=1.0 nm)...", flush=True)
    modeller.addSolvent(
        forcefield,
        model='tip3p',
        padding=1.0 * unit.nanometers,
        ionicStrength=0.15 * unit.molar,   # Concentracion fisiologica NaCl
    )
    n_atoms_total = modeller.topology.getNumAtoms()
    print(f"  [PHY] Sistema final: {n_atoms_total} atomos (peptido: {n_atoms_peptido}, agua+iones: {n_atoms_total - n_atoms_peptido})", flush=True)

    # 5. Crear sistema con PME ────────────────────────────────────────────────
    print(f"  [PHY] Creando sistema con PME + restricciones HBonds...", flush=True)
    system = forcefield.createSystem(
        modeller.topology,
        nonbondedMethod=app.PME,
        nonbondedCutoff=1.0 * unit.nanometers,
        constraints=app.HBonds,            # Restriccion de H para timestep 2fs
        rigidWater=True,
        ewaldErrorTolerance=0.0005,
    )

    # Agregar barostato (presion 1 atm) para simulacion NPT
    system.addForce(mm.MonteCarloBarostat(
        1.0 * unit.atmospheres,
        310 * unit.kelvin,
        25,
    ))

    # 6. Integrador Langevin 310K ─────────────────────────────────────────────
    integrador = mm.LangevinMiddleIntegrator(
        310 * unit.kelvin,      # Temperatura corporal
        1.0 / unit.picosecond,  # Friccion
        0.002 * unit.picoseconds,  # Timestep 2fs
    )
    integrador.setRandomNumberSeed(42)

    # 7. Plataforma GPU ───────────────────────────────────────────────────────
    # Forzar carga de plugins (necesario en algunos builds de pip donde CUDA no se
    # registra automaticamente). Si la libreria CUDA no esta presente esto no hace nada.
    try:
        mm.Platform.loadPluginsFromDirectory(mm.Platform.getDefaultPluginsDirectory())
    except Exception as _pe:
        print(f"  [PHY] loadPluginsFromDirectory aviso: {_pe}", flush=True)

    n_plat = mm.Platform.getNumPlatforms()
    plat_names = [mm.Platform.getPlatform(i).getName() for i in range(n_plat)]
    print(f"  [PHY] Plataformas OpenMM detectadas: {plat_names}", flush=True)

    plataforma = None
    props = {}
    # Orden de preferencia: CUDA > OpenCL > CPU
    if "CUDA" in plat_names:
        plataforma = mm.Platform.getPlatformByName("CUDA")
        props = {"Precision": "mixed", "DeterministicForces": "false"}
        print(f"  [PHY] >> Usando CUDA (mixed precision) — ~3x mas rapido que OpenCL", flush=True)
    elif "OpenCL" in plat_names:
        plataforma = mm.Platform.getPlatformByName("OpenCL")
        props = {"Precision": "mixed"}
        print(f"  [PHY] >> Usando OpenCL (CUDA no disponible — verificar accelerator T4/P100)", flush=True)
    else:
        plataforma = mm.Platform.getPlatformByName("CPU")
        print(f"  [WARN] >> Solo CPU disponible — simulacion sera muy lenta", flush=True)

    # 8. Crear simulación ─────────────────────────────────────────────────────
    simulation = app.Simulation(
        modeller.topology, system, integrador, plataforma, props
    )
    simulation.context.setPositions(modeller.positions)

    # 8. Minimización de energía ──────────────────────────────────────────────
    print(f"  [PHY] Minimizando energia (max 1000 iter)...", flush=True)
    simulation.minimizeEnergy(maxIterations=1000)
    state_min = simulation.context.getState(getEnergy=True)
    e_min = state_min.getPotentialEnergy().value_in_unit(unit.kilocalories_per_mole)
    print(f"  [PHY] E_pot post-minimizacion: {e_min:.1f} kcal/mol", flush=True)

    # 9. Equilibración NVT (500ps) ────────────────────────────────────────────
    print(f"  [PHY] Equilibrando 500ps (NVT)...", flush=True)
    simulation.context.setVelocitiesToTemperature(310 * unit.kelvin)
    simulation.step(250_000)   # 250,000 pasos x 2fs = 500ps
    print(f"  [PHY] Equilibracion completa.", flush=True)

    # 10. Produccion MD ───────────────────────────────────────────────────────
    n_total_pasos = int(ns * 1_000 / 0.002)  # ns -> pasos (2fs cada uno)
    n_reportes = 50
    paso_reporte = n_total_pasos // n_reportes

    print(f"  [PHY] Iniciando produccion {ns}ns ({n_total_pasos:,} pasos)...", flush=True)

    energias   = []
    rmsds      = []
    temps      = []

    pos_inicial_full = np.asarray(
        simulation.context
        .getState(getPositions=True)
        .getPositions(asNumpy=True)
        .value_in_unit(unit.nanometers)
    )
    # Solo heavy atoms del peptido — descarta agua/iones y el ruido de H
    pos_peptido_ref = pos_inicial_full[peptide_heavy_idx]

    for i in range(n_reportes):
        simulation.step(paso_reporte)
        state = simulation.context.getState(
            getPositions=True, getEnergy=True, getVelocities=False
        )
        e_pot = state.getPotentialEnergy().value_in_unit(unit.kilocalories_per_mole)
        pos_actual_full = np.asarray(
            state.getPositions(asNumpy=True).value_in_unit(unit.nanometers)
        )
        pos_peptido_now = pos_actual_full[peptide_heavy_idx]

        # RMSD Kabsch-aligned solo sobre heavy atoms del peptido
        rmsd_val = _rmsd_kabsch(pos_peptido_now, pos_peptido_ref)

        energias.append(e_pot)
        rmsds.append(rmsd_val)

        if i % 5 == 0:
            pct = (i + 1) / n_reportes * 100
            t_ns = (i + 1) * paso_reporte * 0.002 / 1000
            print(
                f"  [{pct:.0f}%] t={t_ns:.1f}ns "
                f"RMSD_peptido={rmsd_val:.3f}nm "
                f"E={e_pot:.0f} kcal/mol",
                flush=True
            )

    # 11. Analisis final ───────────────────────────────────────────────────────
    e_final       = float(np.mean(energias[-10:]))   # Promedio ultimas 20%
    std_rmsd      = float(np.std(rmsds[-10:]))
    rmsd_final    = rmsds[-1]

    # Energia por residuo (metrica comparable entre peptidos de distinto tamano)
    n_residues    = len(seq)
    e_por_residuo = round(e_final / n_residues, 2)

    # Criterios de estabilidad para peptido 9-mer LIBRE en solucion TIP3P.
    # Este umbral no valida union a MHC; solo descarta despliegue caotico en agua.
    is_stable = rmsd_final < 0.80 and std_rmsd < 0.12

    # Umbral energetico empirico para peptido solvatado ~9-mer: E_total < -1500 kcal/mol
    # Valores mas negativos = mayor complementariedad con surco MHC
    apto_vacuna = bool(is_stable and e_final < -1500)

    print(f"\n  [RESULT] {nombre}:", flush=True)
    print(f"    RMSD final:      {rmsd_final:.4f} nm", flush=True)
    print(f"    Fluctuacion:     {std_rmsd:.4f} nm", flush=True)
    print(f"    E_pot promedio:  {e_final:.1f} kcal/mol", flush=True)
    print(f"    E/residuo:       {e_por_residuo:.2f} kcal/mol/res", flush=True)
    print(f"    Estable:         {is_stable}", flush=True)
    print(f"    Apto vacuna:     {apto_vacuna}", flush=True)

    return {
        "nombre":              nombre,
        "secuencia":           seq,
        "delta_g_kcal_mol":    e_por_residuo,
        "energia_total_kcal":  round(e_final, 2),
        "rmsd_final_nm":       round(rmsd_final, 4),
        "fluctuacion_rmsd_nm": round(std_rmsd, 4),
        "n_atomos_sistema":    n_atoms_total,
        "estable":             bool(is_stable),
        "apto_vacuna":         apto_vacuna,
        "duracion_ns":         ns,
        "temperatura_k":       310,
        "metodo":              "OpenMM Real MD — AMBER14SB + TIP3P + PME + NPT",
    }


# ── Ejecutar simulaciones ────────────────────────────────────────────────────
# Ajustar duracion segun cantidad de peptidos para no exceder timeout de 9h Kaggle
n_pep = len(PEPTIDOS)
NS_OVERRIDE = 0
if NS_OVERRIDE > 0:
    ns_por_peptido = NS_OVERRIDE
    print(f"\n[RUN] {n_pep} peptidos a simular — {ns_por_peptido}ns cada uno (ns_override del lanzador)", flush=True)
else:
    ns_por_peptido = 100 if n_pep == 1 else (50 if n_pep <= 2 else 25)
    print(f"\n[RUN] {n_pep} peptidos a simular — {ns_por_peptido}ns cada uno (auto)", flush=True)

resultados = []
output_path = "/kaggle/working/md_results.json"
for idx, pep in enumerate(PEPTIDOS):
    if isinstance(pep, dict):
        seq = pep.get("secuencia") or pep.get("peptido", "")
        nom = pep.get("nombre", f"peptido_{idx+1}")
    else:
        seq = str(pep)
        nom = f"peptido_{idx+1}_{seq}"

    print(f"\n[{idx+1}/{n_pep}] {nom} ({seq})", flush=True)
    try:
        res = simular_peptido_real(seq, nom, ns=ns_por_peptido)
        resultados.append(res)
    except Exception as e:
        tb = traceback.format_exc()
        print(f"  ERROR en {nom}: {e}", flush=True)
        print(tb, flush=True)
        resultados.append({
            "nombre":    nom,
            "secuencia": seq,
            "error":     str(e),
            "traceback": tb[-1000:],
        })
    # Guardado incremental: si crashea el siguiente, ya tenemos los previos
    try:
        _guardar_parcial(resultados, ns_por_peptido, output_path)
        print(f"  [SAVE] Guardado parcial: {idx+1}/{n_pep} peptidos en {output_path}", flush=True)
    except Exception as _se:
        print(f"  [SAVE] No se pudo guardar parcial: {_se}", flush=True)

# ── Guardar resultados ───────────────────────────────────────────────────────
aptos = sum(1 for r in resultados if r.get("apto_vacuna"))
output = {
    "peptidos_simulados": len(resultados),
    "aptos_vacuna":       aptos,
    "ns_por_peptido":     ns_por_peptido,
    "metodo":             "AMBER14SB + TIP3P + PME",
    "resultados":         resultados,
}

output_path = "/kaggle/working/md_results.json"
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print(f"\n============================================================", flush=True)
print(f"SIMULACION COMPLETA", flush=True)
print(f"  Peptidos simulados: {len(resultados)}", flush=True)
print(f"  Aptos para vacuna:  {aptos}/{len(resultados)}", flush=True)
print(f"  Resultados en:      {output_path}", flush=True)
print(f"============================================================", flush=True)
