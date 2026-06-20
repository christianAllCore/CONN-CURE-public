"""diagnostic_stratification — Estratificacion de subtipo de APA SIN AVS/PET.

Objetivo (accesible para LATAM): proponer senales DIAGNOSTICAS de bajo costo
(huella esteroidea por LC-MS/MS en sangre/orina) que sugieran el SUBTIPO de adenoma
productor de aldosterona, donde el AVS (muestreo de vena adrenal) y el PET con
metomidato NO estan disponibles.

Capa de hipotesis/literatura: NO diagnostica, NO reemplaza genotipado ni AVS, NO valida.
Mapea asociaciones publicadas (mutacion/subtipo -> huella esteroidea -> accesibilidad)
y marca que se necesita para validarla barato. Estado maximo: revision por experto.
"""
from .engine import build_rows, build_summary, write_reports, SUBTYPE_SIGNATURES

__all__ = ["build_rows", "build_summary", "write_reports", "SUBTYPE_SIGNATURES"]
