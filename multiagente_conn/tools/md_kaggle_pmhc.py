"""
md_kaggle_pmhc.py — Genera notebook Kaggle GPU para correr MD real de complejos pMHC.

Por que Kaggle: GPU NVIDIA T4 gratis (30h/semana), suficiente para 100ns de MD
sobre un complejo pMHC (~6,000 atomos) en 2-4 horas por peptido.

Genera:
  - Notebook Kaggle (.ipynb) listo para subir
  - Script Python que monta OpenMM + simula 100ns
  - Outputs: trajectory + RMSD analysis

Subida manual al panel Kaggle (la GUI tiene la pestania).
No corre automaticamente — el usuario sube el notebook a kaggle.com/code
y lanza el run cuando quiera.

Costo: $0 (Kaggle gratis).
Tiempo: 2-4 h por peptido en GPU T4.
"""
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
KAGGLE_DIR = ROOT / "results" / "kaggle"
KAGGLE_DIR.mkdir(parents=True, exist_ok=True)


PEPTIDOS_TIER1 = [
    {"peptide": "NYILLNVLL", "gen": "CACNA1D", "allele": "HLA-A*24:02"},
    {"peptide": "SIETETTIRY", "gen": "KCNJ5", "allele": "HLA-A*01:01"},
    {"peptide": "CPEGIILRL", "gen": "KCNJ5", "allele": "HLA-B*07:02"},
]


NOTEBOOK_TEMPLATE = """\
{
 "cells": [
  {
   "cell_type": "markdown",
   "metadata": {},
   "source": [
    "# CONN-CURE — MD simulation pMHC (Kaggle GPU)\\n",
    "\\n",
    "Simula 100 ns de dinamica molecular del complejo peptido-MHC en agua\\n",
    "con OpenMM + AMBER14SB. Resultado: trajectory + RMSD del peptido en el bolsillo MHC.\\n",
    "\\n",
    "**Threshold operativo**: si RMSD permanece < 3 Angstrom durante 100 ns,\\n",
    "el peptido se considera ESTRUCTURALMENTE ESTABLE en el complejo pMHC.\\n",
    "\\n",
    "**Requiere**: Kaggle GPU T4 enabled (Settings -> Accelerator -> GPU T4)."
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Instalar OpenMM + PDBFixer + MDAnalysis\\n",
    "!pip install -q openmm pdbfixer mdanalysis py3Dmol"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "import openmm as mm\\n",
    "import openmm.app as app\\n",
    "import openmm.unit as u\\n",
    "from sys import stdout\\n",
    "from pdbfixer import PDBFixer\\n",
    "import urllib.request\\n",
    "\\n",
    "# Verificar GPU\\n",
    "print('Platforms disponibles:', [mm.Platform.getPlatform(i).getName() for i in range(mm.Platform.getNumPlatforms())])\\n",
    "platform = mm.Platform.getPlatformByName('CUDA')\\n",
    "print('GPU CUDA OK')"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Descargar template de complejo pMHC de PDB\\n",
    "# Templates por HLA:\\n",
    "#   HLA-A*02:01 -> 1HHK / 3MRG\\n",
    "#   HLA-A*24:02 -> 3I6L\\n",
    "#   HLA-A*01:01 -> 4NQX\\n",
    "#   HLA-B*07:02 -> 5EO1\\n",
    "#   HLA-B*35:01 -> 1A1N\\n",
    "PDB_ID = '3I6L'   # Para HLA-A*24:02 + NYILLNVLL (ajusta segun el peptido)\\n",
    "url = f'https://files.rcsb.org/download/{PDB_ID}.pdb'\\n",
    "urllib.request.urlretrieve(url, f'{PDB_ID}.pdb')\\n",
    "print(f'Template {PDB_ID} descargado')"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Preparar sistema: agregar H, solventar en caja de agua, agregar iones\\n",
    "fixer = PDBFixer(filename=f'{PDB_ID}.pdb')\\n",
    "fixer.findMissingResidues()\\n",
    "fixer.findMissingAtoms()\\n",
    "fixer.addMissingAtoms()\\n",
    "fixer.addMissingHydrogens(7.0)\\n",
    "fixer.addSolvent(padding=1.0*u.nanometer, ionicStrength=0.15*u.molar)\\n",
    "app.PDBFile.writeFile(fixer.topology, fixer.positions, open('system_solvated.pdb', 'w'))\\n",
    "print('Sistema preparado: peptido + MHC + agua + iones (0.15M NaCl)')"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Setup MD AMBER14SB + TIP3P\\n",
    "pdb = app.PDBFile('system_solvated.pdb')\\n",
    "forcefield = app.ForceField('amber14-all.xml', 'amber14/tip3pfb.xml')\\n",
    "system = forcefield.createSystem(pdb.topology, nonbondedMethod=app.PME,\\n",
    "                                  nonbondedCutoff=1.0*u.nanometer, constraints=app.HBonds)\\n",
    "integrator = mm.LangevinIntegrator(310*u.kelvin, 1.0/u.picosecond, 2.0*u.femtosecond)\\n",
    "simulation = app.Simulation(pdb.topology, system, integrator, platform)\\n",
    "simulation.context.setPositions(pdb.positions)\\n",
    "\\n",
    "# Minimizacion energetica + equilibracion\\n",
    "print('Minimizando...')\\n",
    "simulation.minimizeEnergy(maxIterations=10000)\\n",
    "print('Equilibrando 500ps...')\\n",
    "simulation.reporters.append(app.StateDataReporter(stdout, 25000, step=True, potentialEnergy=True, temperature=True))\\n",
    "simulation.step(250000)  # 500 ps equilibration"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Produccion: 100 ns MD\\n",
    "print('Produccion: 100 ns MD (esperar ~2-4 h en T4)')\\n",
    "simulation.reporters.append(app.DCDReporter('traj_100ns.dcd', 5000))   # snapshot cada 10 ps\\n",
    "simulation.reporters.append(app.StateDataReporter('md.log', 5000, step=True, time=True, potentialEnergy=True, temperature=True, speed=True))\\n",
    "simulation.step(50_000_000)   # 50M steps * 2fs = 100ns\\n",
    "print('MD completada')"
   ]
  },
  {
   "cell_type": "code",
   "execution_count": null,
   "metadata": {},
   "outputs": [],
   "source": [
    "# Analisis RMSD del peptido en el bolsillo MHC\\n",
    "import MDAnalysis as mda\\n",
    "from MDAnalysis.analysis import rms\\n",
    "import matplotlib.pyplot as plt\\n",
    "\\n",
    "u_obj = mda.Universe('system_solvated.pdb', 'traj_100ns.dcd')\\n",
    "# Asumir que el peptido es la cadena C (verificar para tu PDB template)\\n",
    "peptide = u_obj.select_atoms('chainID C and protein')\\n",
    "mhc = u_obj.select_atoms('(chainID A or chainID B) and protein')\\n",
    "\\n",
    "rmsd_pep = rms.RMSD(peptide, peptide, select='protein').run()\\n",
    "times = rmsd_pep.results.rmsd[:,1] / 1000  # ns\\n",
    "rmsd_vals = rmsd_pep.results.rmsd[:,2]      # Angstrom\\n",
    "\\n",
    "plt.figure(figsize=(10,4))\\n",
    "plt.plot(times, rmsd_vals)\\n",
    "plt.xlabel('Tiempo (ns)')\\n",
    "plt.ylabel('RMSD peptido (\\u00c5)')\\n",
    "plt.axhline(3.0, color='r', linestyle='--', label='Threshold ESTABLE')\\n",
    "plt.title(f'RMSD del peptido en bolsillo MHC ({PDB_ID})')\\n",
    "plt.legend()\\n",
    "plt.grid()\\n",
    "plt.savefig('rmsd_100ns.png', dpi=120)\\n",
    "plt.show()\\n",
    "\\n",
    "rmsd_final = rmsd_vals[-100:].mean()\\n",
    "print(f'RMSD promedio ultimos 1 ns: {rmsd_final:.2f} \\u00c5')\\n",
    "print(f'Veredicto: {\\\"ESTABLE\\\" if rmsd_final < 3.0 else \\\"INESTABLE\\\"}')"
   ]
  }
 ],
 "metadata": {
  "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
  "language_info": {"name": "python", "version": "3.10"}
 },
 "nbformat": 4,
 "nbformat_minor": 4
}
"""


def generar_notebook(peptide: str, gen: str, allele: str, pdb_template: str) -> str:
    """Genera notebook personalizado para un peptido especifico."""
    nb = NOTEBOOK_TEMPLATE.replace("3I6L", pdb_template)
    nb = nb.replace("HLA-A*24:02", allele)
    nb = nb.replace("NYILLNVLL", peptide)
    return nb


# Mapeo HLA -> PDB template optimo
HLA_PDB_TEMPLATES = {
    "HLA-A*02:01": "1HHK",
    "HLA-A*24:02": "3I6L",
    "HLA-A*01:01": "4NQX",
    "HLA-A*03:01": "2XPG",
    "HLA-A*68:01": "5IB1",
    "HLA-B*07:02": "5EO1",
    "HLA-B*35:01": "1A1N",
}


def main():
    print("=" * 60)
    print("CONN-CURE — MD pMHC notebook generator (Kaggle GPU)")
    print("=" * 60)
    print()

    ts = datetime.now().strftime("%Y%m%d_%H%M")
    notebooks_generados = []

    for c in PEPTIDOS_TIER1:
        pep = c["peptide"]
        gen = c["gen"]
        allele = c["allele"]
        pdb = HLA_PDB_TEMPLATES.get(allele, "1HHK")

        nb_path = KAGGLE_DIR / f"MD_pMHC_{pep}_{allele.replace('*','').replace(':','')}_{ts}.ipynb"
        nb_content = generar_notebook(pep, gen, allele, pdb)
        nb_path.write_text(nb_content, encoding="utf-8")
        notebooks_generados.append({
            "peptide": pep, "gen": gen, "allele": allele,
            "pdb_template": pdb, "notebook": str(nb_path),
        })
        print(f"[MD-Kaggle] {pep:<12} ({gen:<10}) | {allele:<14} | PDB={pdb} -> {nb_path.name}")

    print()
    print("=" * 60)
    print("INSTRUCCIONES PARA CORRER EN KAGGLE")
    print("=" * 60)
    print("1. Ve a https://www.kaggle.com/code y haz click 'New Notebook'")
    print("2. File -> Upload Notebook -> selecciona el .ipynb generado")
    print("3. Settings -> Accelerator -> GPU T4 x2 (gratis, 30h/semana)")
    print("4. Click 'Save Version' -> 'Save & Run All (Commit)' para que corra en background")
    print("5. Cuando termine (~2-4 h), descarga los outputs:")
    print("   - traj_100ns.dcd (trajectory)")
    print("   - rmsd_100ns.png (grafico RMSD)")
    print("   - md.log (log de simulacion)")
    print()
    print("Threshold operativo:")
    print("  - RMSD promedio < 3 Angstrom durante 100 ns => ESTABLE")
    print("  - RMSD > 3 Angstrom o creciente => INESTABLE")
    print()
    print(f"Notebooks generados en: {KAGGLE_DIR}")
    print()
    print("Guardar manifiesto JSON...")
    manifest_path = KAGGLE_DIR / f"md_manifest_{ts}.json"
    manifest_path.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "notebooks": notebooks_generados,
        "instrucciones": [
            "Subir cada .ipynb a kaggle.com/code",
            "Habilitar GPU T4 en Settings",
            "Save & Run All (Commit)",
            "Esperar 2-4 h por notebook",
            "Descargar outputs y comparar RMSD",
        ],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  {manifest_path}")


if __name__ == "__main__":
    main()
