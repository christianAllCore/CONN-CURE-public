"""neoantigen_catalog — Catalogo de neoantigenos para las mutaciones driver de APA.

Extiende la ruta peptide-HLA a TODAS las mutaciones recurrentes (no solo las 4 ya
presentes). Cataloga las mutaciones documentadas por gen, marca cuales ya tiene el
proyecto y cuales faltan, y ofrece un generador de ventanas peptidicas que opera sobre
secuencia de proteina REAL (UniProt) — NO inventa secuencias.

Estado de cada neoantigeno: PREDICHO -> AMBER hasta MS de presentacion (igual que
peptide_hla). NO valida, NO lab_ready.
"""
from .engine import (build_catalog, build_summary, write_reports,
                     mutant_windows, RECURRENT_DRIVERS)

__all__ = ["build_catalog", "build_summary", "write_reports", "mutant_windows",
           "RECURRENT_DRIVERS"]
