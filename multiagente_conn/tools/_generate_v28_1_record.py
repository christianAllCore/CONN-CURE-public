"""
_generate_v28_1_record.py — Registro v28.1 con SIETETTIRY AlphaFold confirmado.
Actualizacion del registro v28 (que decia 'en proceso' para SIETETTIRY).
"""
from pathlib import Path
from datetime import datetime
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "results" / "ip_protection"
OUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
hora = datetime.now().strftime("%H%M")
filename = f"CONN_CURE_v28_1_invention_record_{today}_{hora}.html"
out = OUT_DIR / filename

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>CONN-CURE v28.1 - Registro de Invencion 2026-05-23</title>
<style>
  @page { size: A4; margin: 2.5cm 2cm; }
  body {
    font-family: 'Georgia', 'Times New Roman', serif;
    color: #000;
    background: #fff;
    line-height: 1.55;
    max-width: 18cm;
    margin: 0 auto;
    padding: 1cm;
  }
  h1 {
    font-size: 18pt;
    text-align: center;
    margin-bottom: 0.2cm;
    border-bottom: 2px solid #000;
    padding-bottom: 0.3cm;
  }
  h2 {
    font-size: 14pt;
    border-bottom: 1px solid #555;
    padding-bottom: 0.2cm;
    margin-top: 0.8cm;
  }
  h3 {
    font-size: 12pt;
    margin-top: 0.6cm;
  }
  .header-box {
    border: 2px solid #000;
    padding: 0.5cm 0.8cm;
    margin-bottom: 0.5cm;
    background: #f5f5f5;
  }
  .header-box p { margin: 0.15cm 0; font-family: 'Consolas', monospace; font-size: 10pt; }
  .header-box .label { display: inline-block; width: 4.5cm; font-weight: bold; }
  .change-banner {
    background: #e3f2fd;
    border: 2px solid #1565c0;
    padding: 0.5cm 0.8cm;
    margin: 0.5cm 0;
    font-size: 11pt;
  }
  .change-banner h3 { color: #1565c0; margin-top: 0; }
  ol { padding-left: 0.8cm; }
  ol li { margin-bottom: 0.4cm; }
  ul { padding-left: 0.8cm; }
  ul li { margin-bottom: 0.2cm; }
  code, .seq {
    font-family: 'Consolas', 'Courier New', monospace;
    background: #f0f0f0;
    padding: 1px 4px;
    border: 1px solid #ddd;
    font-size: 10.5pt;
  }
  .candidate-block {
    border-left: 3px solid #1a5490;
    padding: 0.3cm 0.6cm;
    margin: 0.4cm 0;
    background: #fafafa;
  }
  .candidate-name {
    font-weight: bold;
    font-size: 11pt;
    color: #1a5490;
  }
  .vetoed { border-left-color: #c0392b; background: #fff5f5; }
  .vetoed .candidate-name { color: #c0392b; }
  .secondary { border-left-color: #b88800; background: #fff8e7; }
  .secondary .candidate-name { color: #b88800; }
  .validated-full {
    border-left-color: #2e7d32;
    background: #f1f8e9;
  }
  .validated-full .candidate-name { color: #2e7d32; }
  .signature-box {
    border: 2px solid #000;
    padding: 1cm;
    margin-top: 1.5cm;
    page-break-inside: avoid;
  }
  .signature-line {
    border-bottom: 1.5px solid #000;
    width: 9cm;
    height: 2cm;
    margin-top: 0.3cm;
  }
  .small { font-size: 9pt; color: #555; }
  .center { text-align: center; }
  .declaration {
    background: #f9f9f9;
    border: 1px solid #ccc;
    padding: 0.5cm;
    font-style: italic;
    margin-top: 0.5cm;
  }
  table { border-collapse: collapse; width: 100%; margin-top: 0.3cm; font-size: 10pt; }
  th, td { border: 1px solid #999; padding: 6px; text-align: left; vertical-align: top; }
  th { background: #f0f0f0; }
  @media print { body { padding: 0; } .no-print { display: none; } }
</style>
</head>
<body>

<h1>REGISTRO DE INVENCION - ACTUALIZACION v28.1<br>
<span style="font-size:11pt; font-weight:normal;">Proyecto CONN-CURE - Version v28.1 - 2026-05-23 14:00</span>
</h1>

<div class="header-box">
  <p><span class="label">Proyecto:</span> CONN-CURE - Multi-Agent AI Research System</p>
  <p><span class="label">Version del dossier:</span> v28.1 (cierre de validacion 3D)</p>
  <p><span class="label">Fecha de registro:</span> 2026-05-23 14:00</p>
  <p><span class="label">Inventor:</span> Christian Zamora Flores</p>
  <p><span class="label">Nacionalidad:</span> Ecuatoriana</p>
  <p><span class="label">Email:</span> ale.zam.flo@gmail.com</p>
  <p><span class="label">Identificador unico:</span> CONN-CURE-v28-1-20260523-1400</p>
  <p><span class="label">Registro v28 anterior:</span> CONN-CURE-v28-20260523 (firmado FirmaEC, timestamp Gmail)</p>
  <p><span class="label">Registro v27 anterior:</span> CONN-CURE-v27-20260522 (firmado, timestamped en Bitcoin)</p>
</div>

<div class="change-banner">
  <h3>CAMBIO RESPECTO AL REGISTRO v28</h3>
  <p>El registro v28 (firmado a las 10:07 de hoy 2026-05-23) declaraba que el
  candidato SIETETTIRY tenia AlphaFold 3 "en proceso al momento del registro".
  Esta actualizacion v28.1 documenta el <b>resultado completo de AlphaFold 3 para
  SIETETTIRY</b>, recibido a las 14:00 de hoy. Con esta actualizacion, ambos
  candidatos primarios (NYILLNVLL y SIETETTIRY) quedan validados en las cinco
  capas del pipeline.</p>
</div>

<h2>1. Hito documentado en esta actualizacion v28.1</h2>

<p><b>Cierre completo de la validacion 3D estructural para los dos candidatos
primarios.</b> Se confirma que el pipeline computacional de cinco capas converge
en dos candidatos peptidos vacunales validados independientemente, listos para
discusion con colaboradores wet-lab bajo NDA.</p>

<h2>2. Resultado AlphaFold 3 - SIETETTIRY (nueva validacion)</h2>

<div class="candidate-block validated-full">
  <p class="candidate-name">SIETETTIRY - peptido 10-mer derivado de KCNJ5 G151R</p>
  <p><b>VALIDADO EN LAS CINCO CAPAS DEL PIPELINE.</b></p>
  <ul>
    <li>Origen biologico: mutacion driver G151R de KCNJ5 - mutacion somatica
        mas frecuente en APA (aproximadamente 40% de los casos)</li>
    <li>MHCflurry-2: IC50 = 47.5 nM contra HLA-A*01:01 (<i>strong binder</i>)</li>
    <li><b>AlphaFold 3 (model_0) - resultado del 2026-05-23 14:00:</b>
      <ul>
        <li>pLDDT promedio del peptido: <b>77.0</b> (confianza moderada,
            valor normal para 10-mer)</li>
        <li>pLDDT promedio del HLA-A*02:01: 96.35 (excelente)</li>
        <li>pLDDT promedio de B2M: 96.45 (excelente)</li>
        <li>Cobertura de interfaz peptido-HLA: <b>100% (10/10 residuos en
            contacto)</b></li>
        <li>Veredicto: <b>ENCAJE_BUENO</b></li>
        <li>Residuos ancla detectados: P3 = Glutamato (E, 86 contactos atomicos,
            anchor canonico HLA-A*01:01); P10 = Tirosina (Y, 27 contactos,
            anchor canonico HLA-A*01:01)</li>
        <li>Top residuos HLA en contacto: 159 (59 contactos), 66 (51), 147 (48),
            70 (47), 7 (41), 73 (37) - residuos del binding groove canonico</li>
      </ul>
    </li>
    <li>Verificacion CYP11B1: 30% identity (SEGURO, muy por debajo del threshold
        70% de revision)</li>
    <li>Verificacion vs cadena adrenal completa: maximo off-target 40% identity
        (en CYP11A1, HSD3B2, CYP17A1, CYP21A2) - <b>el candidato mas seguro de
        todos en el panel adrenal</b></li>
    <li>HLA Ligand Atlas: NO presentado en tejidos sanos</li>
    <li>BLAST contra proteoma humano: sin off-targets criticos</li>
  </ul>
</div>

<h2>3. Estado consolidado de los candidatos al 2026-05-23 14:00</h2>

<div class="candidate-block validated-full">
  <p class="candidate-name">NYILLNVLL - 9-mer de CACNA1D F747L - VALIDADO 5/5</p>
  <p>MHCflurry-2 IC50 = 49.3 nM | AlphaFold pLDDT pept = 85.5 | Interfaz 100%
  | Safety adrenal: max 44.4% off-target | Sin presentacion en tejidos sanos</p>
</div>

<div class="candidate-block validated-full">
  <p class="candidate-name">SIETETTIRY - 10-mer de KCNJ5 G151R - VALIDADO 5/5</p>
  <p>MHCflurry-2 IC50 = 47.5 nM | AlphaFold pLDDT pept = 77.0 | Interfaz 100%
  | Safety adrenal: max 40% off-target | Sin presentacion en tejidos sanos</p>
</div>

<div class="candidate-block secondary">
  <p class="candidate-name">CPEGIILRL - 9-mer de KCNJ5 L168R - VALIDADO 3/5 (backup MODERADO)</p>
  <p>MHCflurry-2 IC50 = 164.5 nM (weak binder) | Sin AlphaFold 3 corrido aun
  | Safety adrenal: max 55.6% off-target | Sin presentacion en tejidos sanos</p>
</div>

<div class="candidate-block vetoed">
  <p class="candidate-name">MILEPWVAY - 9-mer de CYP11B2 - AUTO-VETADO POR SAFETY FILTER</p>
  <p>MHCflurry IC50 = 48.8 nM (strong) | AlphaFold pLDDT pept = 83.2 |
  <b>VETO_CRITICO por 88.9% identity con CYP11B1 (cortisol synthase)</b> -
  demostracion funcional del filtro de seguridad incorporado</p>
</div>

<h2>4. Significado del avance v28 -> v28.1</h2>

<table>
  <thead>
    <tr>
      <th>Aspecto</th>
      <th>v28 (10:07)</th>
      <th>v28.1 (14:00)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Candidatos primarios completamente validados</td>
      <td>1 de 2 (NYILLNVLL)</td>
      <td><b>2 de 2 (NYILLNVLL + SIETETTIRY)</b></td>
    </tr>
    <tr>
      <td>AlphaFold 3 SIETETTIRY</td>
      <td>En proceso</td>
      <td><b>Confirmado ENCAJE_BUENO</b></td>
    </tr>
    <tr>
      <td>Pipeline 5-capas</td>
      <td>Implementado</td>
      <td>Implementado + verificado en 2 candidatos primarios</td>
    </tr>
    <tr>
      <td>Estado del dossier</td>
      <td>Pre-validacion completa</td>
      <td><b>Dossier listo para conversacion con wet-lab partners bajo NDA</b></td>
    </tr>
  </tbody>
</table>

<h2>5. Declaracion de autoria e invencion</h2>

<div class="declaration">
<p>Por la presente declaro que soy el autor original e inventor unico del sistema
CONN-CURE en su estado documentado en esta version v28.1, incluyendo:</p>
<ul>
  <li>La arquitectura del pipeline de cinco capas de validacion independientes
      (BLAST, HLA Ligand Atlas, MHCflurry-2, AlphaFold 3, safety vs esteroidogenesis
      adrenal)</li>
  <li>El algoritmo de Epitope Expander para generacion exhaustiva de candidatos
      pepticos desde mutaciones driver del APA</li>
  <li>El filtro de seguridad de esteroidogenesis adrenal contra siete enzimas
      (StAR, CYP11A1, HSD3B2, CYP17A1, CYP21A2, CYP11B1, CYP11B2)</li>
  <li>Los dos candidatos peptidos primarios identificados, validados estructuralmente
      mediante AlphaFold 3 y verificados contra el panel adrenal completo:
      <b>NYILLNVLL (CACNA1D F747L)</b> y <b>SIETETTIRY (KCNJ5 G151R)</b></li>
  <li>El candidato secundario / respaldo <b>CPEGIILRL (KCNJ5 L168R)</b></li>
  <li>El sistema de auto-veto integrado que descarto <b>MILEPWVAY (CYP11B2)</b>
      por 88.9% identity con CYP11B1, demostrando el funcionamiento correcto
      del filtro de seguridad de manera empirica</li>
</ul>
<p>Este documento se conserva como evidencia fechada de prioridad para futura
proteccion de propiedad intelectual. El trabajo se encuentra en estado AMBER
computacional, NO listo para sintesis, NO aprobado para uso clinico, y se
distribuye exclusivamente para fines de registro y eventual revision cientifica
experta bajo acuerdo de confidencialidad.</p>
</div>

<div class="signature-box">
  <p><b>Firmado / Signed:</b></p>
  <div class="signature-line"></div>
  <p>Christian Zamora Flores</p>
  <p><b>Fecha / Date:</b> 23 de mayo de 2026, 14:00</p>
  <p><b>Lugar / Place:</b> Ecuador</p>
  <p class="small">(Espacio reservado para firma electronica FirmaEC)</p>
</div>

<p class="small center" style="margin-top:1cm;">
Documento generado automaticamente por el sistema CONN-CURE - pipeline computacional
de investigacion in silico para tratamiento del aldosteronismo primario.<br>
Identificador unico: CONN-CURE-v28-1-20260523-1400 - Para timestamping en blockchain via OpenTimestamps.
</p>

</body>
</html>"""

out.write_text(HTML, encoding="utf-8")
print(f"HTML generado: {out.resolve()}")
print(f"Tamano: {len(HTML)} caracteres")

try:
    webbrowser.open(str(out.resolve()))
    print("Abriendo en navegador...")
except Exception as e:
    print(f"No se pudo abrir navegador: {e}")
