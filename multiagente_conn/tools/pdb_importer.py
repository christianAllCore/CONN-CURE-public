"""
pdb_importer.py — Importa PDB/CIF de AlphaFold/ColabFold y los analiza.

Cierra el loop de validacion 3D:
  AlphaFold Server -> PDB/CIF -> este importer -> dossier estructural

Funcionalidad:
  1. Parsea PDB clasico O CIF (mmCIF de AlphaFold 3)
  2. Identifica las cadenas (peptido, HLA, B2M) por longitud
  3. Calcula pLDDT promedio por cadena (de B-factor en PDB o columna lddt en CIF)
  4. Detecta residuos de interface (atomos a <5A entre peptido y HLA)
  5. Genera reporte JSON + texto humano

Sin dependencias externas. Costo $0.
"""
import json
import math
from pathlib import Path
from datetime import datetime
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
STRUCTURE_REPORTS = RESULTS / "structure_reports"

INTERFACE_DISTANCE_A = 5.0  # angstroms

# Tabla 3-letter -> 1-letter para residuos
AA_3TO1 = {
    "ALA":"A","ARG":"R","ASN":"N","ASP":"D","CYS":"C","GLU":"E","GLN":"Q",
    "GLY":"G","HIS":"H","ILE":"I","LEU":"L","LYS":"K","MET":"M","PHE":"F",
    "PRO":"P","SER":"S","THR":"T","TRP":"W","TYR":"Y","VAL":"V",
}


# ── Parsers ──────────────────────────────────────────────────────────

def _parse_pdb(text: str) -> list[dict]:
    """Parser manual de PDB clasico. Devuelve lista de atomos."""
    atoms = []
    for line in text.splitlines():
        if not line.startswith("ATOM"):
            continue
        try:
            atom_name = line[12:16].strip()
            res_name = line[17:20].strip()
            chain = line[21:22].strip()
            res_num = int(line[22:26].strip())
            x = float(line[30:38].strip())
            y = float(line[38:46].strip())
            z = float(line[46:54].strip())
            try:
                bfactor = float(line[60:66].strip())
            except ValueError:
                bfactor = 0.0
            atoms.append({
                "atom_name": atom_name, "res_name": res_name,
                "chain": chain, "res_num": res_num,
                "x": x, "y": y, "z": z, "bfactor": bfactor,
            })
        except Exception:
            continue
    return atoms


def _parse_cif(text: str) -> list[dict]:
    """Parser manual de mmCIF (AlphaFold 3 format). Lee solo _atom_site loop."""
    atoms = []
    lines = text.splitlines()

    # Encontrar el header del loop _atom_site
    i = 0
    col_map = {}
    in_loop = False
    while i < len(lines):
        line = lines[i].strip()
        if line == "loop_":
            # ver si el siguiente bloque empieza con _atom_site
            j = i + 1
            cols = []
            while j < len(lines) and lines[j].strip().startswith("_atom_site"):
                cols.append(lines[j].strip())
                j += 1
            if cols:
                # Mapear nombre de columna -> indice
                for idx, c in enumerate(cols):
                    col_map[c] = idx
                in_loop = True
                i = j
                break
            else:
                i = j
        else:
            i += 1

    if not in_loop:
        return atoms

    # Indices que nos interesan
    idx_group = col_map.get("_atom_site.group_PDB", -1)
    idx_atom = col_map.get("_atom_site.label_atom_id", -1)
    idx_comp = col_map.get("_atom_site.label_comp_id", -1)
    # asym_id en AF3 es label_asym_id (auth_asym_id existe tambien)
    idx_asym = col_map.get("_atom_site.label_asym_id",
              col_map.get("_atom_site.auth_asym_id", -1))
    idx_seq  = col_map.get("_atom_site.label_seq_id",
              col_map.get("_atom_site.auth_seq_id", -1))
    idx_x = col_map.get("_atom_site.Cartn_x", -1)
    idx_y = col_map.get("_atom_site.Cartn_y", -1)
    idx_z = col_map.get("_atom_site.Cartn_z", -1)
    idx_b = col_map.get("_atom_site.B_iso_or_equiv", -1)

    # Iterar las lineas de datos del loop hasta encontrar # o loop_ o vacio
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue
        if line.startswith("#") or line.startswith("loop_") or line.startswith("data_"):
            break
        # Split por espacios
        toks = line.split()
        if len(toks) < 6:
            i += 1
            continue
        # Solo atomos
        try:
            if idx_group >= 0 and toks[idx_group] not in ("ATOM", "HETATM"):
                i += 1
                continue
            atom_name = toks[idx_atom] if idx_atom >= 0 else "?"
            atom_name = atom_name.strip('"').strip("'")
            res_name = toks[idx_comp] if idx_comp >= 0 else "?"
            chain = toks[idx_asym] if idx_asym >= 0 else "A"
            try:
                res_num = int(toks[idx_seq]) if idx_seq >= 0 else 0
            except ValueError:
                res_num = 0
            x = float(toks[idx_x])
            y = float(toks[idx_y])
            z = float(toks[idx_z])
            try:
                bfactor = float(toks[idx_b]) if idx_b >= 0 else 0.0
            except ValueError:
                bfactor = 0.0
            atoms.append({
                "atom_name": atom_name, "res_name": res_name,
                "chain": chain, "res_num": res_num,
                "x": x, "y": y, "z": z, "bfactor": bfactor,
            })
        except Exception:
            pass
        i += 1
    return atoms


def parsear_archivo_estructura(path: Path) -> tuple[list[dict], str]:
    """Detecta formato y parsea. Devuelve (atoms, formato)."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    # Heuristica simple: CIF empieza con "data_"
    if text.lstrip().startswith("data_") or path.suffix.lower() in (".cif", ".mmcif"):
        return _parse_cif(text), "CIF"
    return _parse_pdb(text), "PDB"


# ── Analisis ─────────────────────────────────────────────────────────

def agrupar_por_cadena(atoms: list[dict]) -> dict:
    """Agrupa atomos por cadena. Devuelve {chain: {residues: [...], atoms: [...]}}."""
    cadenas = {}
    for a in atoms:
        c = a["chain"]
        if c not in cadenas:
            cadenas[c] = {"residues": {}, "atoms": []}
        cadenas[c]["atoms"].append(a)
        rkey = a["res_num"]
        if rkey not in cadenas[c]["residues"]:
            cadenas[c]["residues"][rkey] = {
                "res_name": a["res_name"],
                "atoms": [],
                "bfactor_sum": 0.0,
                "bfactor_n": 0,
            }
        cadenas[c]["residues"][rkey]["atoms"].append(a)
        cadenas[c]["residues"][rkey]["bfactor_sum"] += a["bfactor"]
        cadenas[c]["residues"][rkey]["bfactor_n"] += 1
    return cadenas


def calcular_metricas_cadena(cadena: dict) -> dict:
    """Calcula metricas de una cadena."""
    n_res = len(cadena["residues"])
    secuencia = ""
    pLDDT_total = 0.0
    pLDDT_n = 0
    for rnum in sorted(cadena["residues"].keys()):
        r = cadena["residues"][rnum]
        secuencia += AA_3TO1.get(r["res_name"].upper(), "X")
        if r["bfactor_n"] > 0:
            pLDDT_total += r["bfactor_sum"] / r["bfactor_n"]
            pLDDT_n += 1
    pLDDT_mean = pLDDT_total / pLDDT_n if pLDDT_n > 0 else 0.0
    return {
        "n_residues": n_res,
        "secuencia": secuencia,
        "pLDDT_promedio": round(pLDDT_mean, 2),
    }


def identificar_cadenas(cadenas: dict) -> dict:
    """Identifica cual cadena es peptido, HLA y B2M por longitud."""
    info = {}
    for c, data in cadenas.items():
        m = calcular_metricas_cadena(data)
        n = m["n_residues"]
        if 7 <= n <= 12:
            tipo = "PEPTIDO"
        elif 90 <= n <= 110:
            tipo = "B2M"
        elif 250 <= n <= 290:
            tipo = "HLA_ALPHA"
        else:
            tipo = "OTRO"
        info[c] = {**m, "tipo": tipo}
    return info


def calcular_interface(cadenas: dict, info_cadenas: dict, threshold: float = INTERFACE_DISTANCE_A) -> dict:
    """Para cada residuo del peptido, encuentra residuos HLA en contacto (<threshold A)."""
    # Identificar cadenas peptido y HLA
    peptido_chain = next((c for c, i in info_cadenas.items() if i["tipo"] == "PEPTIDO"), None)
    hla_chain = next((c for c, i in info_cadenas.items() if i["tipo"] == "HLA_ALPHA"), None)
    if not peptido_chain or not hla_chain:
        return {"disponible": False, "razon": "No se identificaron cadenas peptido + HLA"}

    pept_atoms = cadenas[peptido_chain]["atoms"]
    hla_atoms = cadenas[hla_chain]["atoms"]

    # Para cada residuo del peptido, ver si tiene atomos cerca de la HLA
    interface_residues = []
    pept_res_atoms = {}
    for a in pept_atoms:
        pept_res_atoms.setdefault(a["res_num"], []).append(a)

    hla_res_contacts = {}  # residuo HLA -> n contactos con peptido
    n2_threshold = threshold * threshold

    for rnum_p, atoms_p in pept_res_atoms.items():
        n_contactos = 0
        hla_residues_in_contact = set()
        for ap in atoms_p:
            for ah in hla_atoms:
                dx = ap["x"] - ah["x"]
                dy = ap["y"] - ah["y"]
                dz = ap["z"] - ah["z"]
                d2 = dx*dx + dy*dy + dz*dz
                if d2 < n2_threshold:
                    n_contactos += 1
                    hla_residues_in_contact.add(ah["res_num"])
                    hla_res_contacts[ah["res_num"]] = hla_res_contacts.get(ah["res_num"], 0) + 1
        if n_contactos > 0:
            # Nombre del residuo del peptido
            res_name_p = next(iter(atoms_p))["res_name"]
            interface_residues.append({
                "peptide_res_num": rnum_p,
                "peptide_res_aa": AA_3TO1.get(res_name_p.upper(), "X"),
                "n_atom_contacts": n_contactos,
                "n_hla_residues_in_contact": len(hla_residues_in_contact),
            })

    # Hot residues HLA: los que mas contactan
    hla_hot = sorted(hla_res_contacts.items(), key=lambda x: -x[1])[:10]

    n_pept_residues = info_cadenas[peptido_chain]["n_residues"]
    cobertura_interface = round(len(interface_residues) / n_pept_residues * 100, 1) if n_pept_residues else 0

    return {
        "disponible": True,
        "peptido_chain": peptido_chain,
        "hla_chain": hla_chain,
        "n_peptide_residues": n_pept_residues,
        "n_interface_residues": len(interface_residues),
        "cobertura_interface_pct": cobertura_interface,
        "interface_residues": interface_residues,
        "hla_hot_residues": [{"hla_res_num": r, "n_contactos": n} for r, n in hla_hot],
    }


def analizar_estructura(path: Path) -> dict:
    """Pipeline completo: parsear archivo + identificar cadenas + interface."""
    atoms, fmt = parsear_archivo_estructura(path)
    if not atoms:
        return {"ok": False, "error": f"No se pudieron extraer atomos del archivo ({fmt})"}

    cadenas = agrupar_por_cadena(atoms)
    info_cadenas = identificar_cadenas(cadenas)
    interface = calcular_interface(cadenas, info_cadenas)

    # Diagnostico de calidad
    diagnostico = []
    pLDDT_peptido = None
    for c, info in info_cadenas.items():
        if info["tipo"] == "PEPTIDO":
            pLDDT_peptido = info["pLDDT_promedio"]
            if info["pLDDT_promedio"] > 80:
                diagnostico.append(f"Peptido bien modelado (pLDDT={info['pLDDT_promedio']:.1f}, alto)")
            elif info["pLDDT_promedio"] > 60:
                diagnostico.append(f"Peptido moderadamente modelado (pLDDT={info['pLDDT_promedio']:.1f})")
            else:
                diagnostico.append(f"Peptido mal modelado (pLDDT={info['pLDDT_promedio']:.1f}, bajo)")

    if interface.get("disponible"):
        cob = interface["cobertura_interface_pct"]
        if cob >= 80:
            diagnostico.append(f"Interface fuerte: {cob}% de residuos peptido en contacto con HLA")
            veredicto = "ENCAJE_BUENO"
        elif cob >= 50:
            diagnostico.append(f"Interface moderada: {cob}% de residuos en contacto")
            veredicto = "ENCAJE_PARCIAL"
        else:
            diagnostico.append(f"Interface debil: solo {cob}% en contacto — el peptido no encaja bien")
            veredicto = "ENCAJE_DEBIL"
    else:
        veredicto = "SIN_INTERFACE"
        diagnostico.append("No se pudo calcular interface (faltan cadenas peptido + HLA)")

    return {
        "ok": True,
        "archivo": str(path),
        "formato": fmt,
        "n_atoms": len(atoms),
        "cadenas": info_cadenas,
        "interface": interface,
        "pLDDT_peptido": pLDDT_peptido,
        "veredicto_estructural": veredicto,
        "diagnostico": diagnostico,
        "timestamp": datetime.now().isoformat(),
    }


# ── Guardar reporte ──────────────────────────────────────────────────

def guardar_reporte(analisis: dict, etiqueta: str = "") -> tuple[Path, Path]:
    """Guarda JSON + HTML del analisis. Devuelve (json_path, html_path)."""
    STRUCTURE_REPORTS.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"structure_report_{etiqueta}_{ts}" if etiqueta else f"structure_report_{ts}"
    json_path = STRUCTURE_REPORTS / f"{base}.json"
    html_path = STRUCTURE_REPORTS / f"{base}.html"

    json_path.write_text(json.dumps(analisis, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(generar_html(analisis), encoding="utf-8")
    return json_path, html_path


def generar_html(a: dict) -> str:
    if not a.get("ok"):
        return f"<html><body><h1>Error</h1><p>{a.get('error','?')}</p></body></html>"

    cadenas = a.get("cadenas", {})
    iface = a.get("interface", {})

    html = [f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>CONN-CURE — Reporte Estructural</title>
<style>
body{{font-family:'Segoe UI',Arial,sans-serif;background:#0f1419;color:#d4e4f7;padding:24px;line-height:1.5;max-width:1100px;margin:0 auto}}
h1{{color:#64b5f6;border-bottom:2px solid #1565c0;padding-bottom:8px}}
h2{{color:#90caf9;margin-top:24px}}
.box{{background:#1a2332;border-left:4px solid #1565c0;padding:10px 14px;margin:10px 0}}
.ENCAJE_BUENO{{color:#66bb6a;font-weight:bold}}
.ENCAJE_PARCIAL{{color:#ffa726;font-weight:bold}}
.ENCAJE_DEBIL{{color:#ef5350;font-weight:bold}}
table{{border-collapse:collapse;width:100%;margin:12px 0;background:#1a2332;font-size:0.9em}}
th{{background:#1565c0;color:white;padding:6px;text-align:left}}
td{{border:1px solid #263544;padding:6px}}
code{{background:#263544;padding:2px 6px;border-radius:3px;color:#90caf9;font-family:Consolas,monospace}}
.muted{{color:#7a8a9a;font-size:0.9em}}
</style></head><body>"""]

    html.append("<h1>📐 CONN-CURE — Reporte Estructural pMHC</h1>")
    html.append(f"<p class='muted'>Archivo: <code>{a.get('archivo','?')}</code></p>")
    html.append(f"<p class='muted'>Formato: {a.get('formato','?')} · Átomos: {a.get('n_atoms',0)}</p>")

    veredicto = a.get("veredicto_estructural", "?")
    html.append(f"<div class='box'><h2 class='{veredicto}'>{veredicto}</h2>")
    for d in a.get("diagnostico", []):
        html.append(f"<p>• {d}</p>")
    html.append("</div>")

    html.append("<h2>Cadenas detectadas</h2>")
    html.append("<table><tr><th>Cadena</th><th>Tipo</th><th>Residuos</th><th>Secuencia</th><th>pLDDT promedio</th></tr>")
    for c, info in cadenas.items():
        seq = info.get("secuencia", "")
        if len(seq) > 80:
            seq = seq[:80] + "..."
        html.append(
            f"<tr><td>{c}</td><td>{info.get('tipo','?')}</td>"
            f"<td>{info.get('n_residues','?')}</td>"
            f"<td><code>{seq}</code></td>"
            f"<td>{info.get('pLDDT_promedio','?')}</td></tr>"
        )
    html.append("</table>")

    if iface.get("disponible"):
        html.append("<h2>Interface peptido ↔ HLA</h2>")
        html.append(f"<p>Residuos del peptido en contacto con HLA: <b>{iface['n_interface_residues']} / {iface['n_peptide_residues']}</b> ({iface['cobertura_interface_pct']}%)</p>")
        html.append("<table><tr><th>Pos péptido</th><th>AA</th><th>Contactos atómicos</th><th>Residuos HLA en contacto</th></tr>")
        for r in iface.get("interface_residues", []):
            html.append(
                f"<tr><td>{r['peptide_res_num']}</td>"
                f"<td><code>{r['peptide_res_aa']}</code></td>"
                f"<td>{r['n_atom_contacts']}</td>"
                f"<td>{r['n_hla_residues_in_contact']}</td></tr>"
            )
        html.append("</table>")

        if iface.get("hla_hot_residues"):
            html.append("<h3>Top residuos HLA en contacto</h3>")
            html.append("<table><tr><th>Residuo HLA</th><th>Contactos con peptido</th></tr>")
            for h in iface["hla_hot_residues"]:
                html.append(f"<tr><td>{h['hla_res_num']}</td><td>{h['n_contactos']}</td></tr>")
            html.append("</table>")

    html.append("<h2>ℹ️ Notas honestas</h2><div class='box'>")
    html.append("<p>pLDDT > 80 = alta confianza | 60-80 = moderada | < 60 = baja confianza estructural</p>")
    html.append("<p>Cobertura interface > 80% = el peptido encaja bien en el surco del MHC</p>")
    html.append("<p>Estos valores son predicciones de modelado — la validacion final requiere cristalografia/Cryo-EM o ensayo de binding experimental.</p>")
    html.append("</div></body></html>")
    return "\n".join(html)
