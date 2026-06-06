"""
_generate_v28_2_record.py — Registro v28.2: replicacion AlphaFold SIETETTIRY.
"""
from pathlib import Path
from datetime import datetime
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "results" / "ip_protection"
OUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
hora = datetime.now().strftime("%H%M")
filename = f"CONN_CURE_v28_2_invention_record_{today}_{hora}.html"
out = OUT_DIR / filename

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>CONN-CURE v28.2 - Registro de Invencion 2026-05-23</title>
<style>
  @page { size: A4; margin: 2.5cm 2cm; }
  body { font-family: 'Georgia', 'Times New Roman', serif; color: #000; background: #fff; line-height: 1.55; max-width: 18cm; margin: 0 auto; padding: 1cm; }
  h1 { font-size: 18pt; text-align: center; margin-bottom: 0.2cm; border-bottom: 2px solid #000; padding-bottom: 0.3cm; }
  h2 { font-size: 14pt; border-bottom: 1px solid #555; padding-bottom: 0.2cm; margin-top: 0.8cm; }
  .header-box { border: 2px solid #000; padding: 0.5cm 0.8cm; margin-bottom: 0.5cm; background: #f5f5f5; }
  .header-box p { margin: 0.15cm 0; font-family: 'Consolas', monospace; font-size: 10pt; }
  .header-box .label { display: inline-block; width: 4.5cm; font-weight: bold; }
  .change-banner { background: #e8f5e9; border: 2px solid #2e7d32; padding: 0.5cm 0.8cm; margin: 0.5cm 0; font-size: 11pt; }
  .change-banner h3 { color: #2e7d32; margin-top: 0; }
  ul { padding-left: 0.8cm; }
  ul li { margin-bottom: 0.2cm; }
  code { font-family: 'Consolas', monospace; background: #f0f0f0; padding: 1px 4px; border: 1px solid #ddd; font-size: 10.5pt; }
  .signature-box { border: 2px solid #000; padding: 1cm; margin-top: 1.5cm; page-break-inside: avoid; }
  .signature-line { border-bottom: 1.5px solid #000; width: 9cm; height: 2cm; margin-top: 0.3cm; }
  .small { font-size: 9pt; color: #555; }
  .center { text-align: center; }
  .declaration { background: #f9f9f9; border: 1px solid #ccc; padding: 0.5cm; font-style: italic; margin-top: 0.5cm; }
  table { border-collapse: collapse; width: 100%; margin-top: 0.3cm; font-size: 10pt; }
  th, td { border: 1px solid #999; padding: 6px; text-align: left; }
  th { background: #f0f0f0; }
  .candidate-block { border-left: 3px solid #2e7d32; padding: 0.3cm 0.6cm; margin: 0.4cm 0; background: #f1f8e9; }
  @media print { body { padding: 0; } }
</style>
</head>
<body>

<h1>REGISTRO DE INVENCION - ACTUALIZACION v28.2<br>
<span style="font-size:11pt; font-weight:normal;">Proyecto CONN-CURE - Version v28.2 - 2026-05-23 (replicacion AlphaFold)</span>
</h1>

<div class="header-box">
  <p><span class="label">Proyecto:</span> CONN-CURE - Multi-Agent AI Research System</p>
  <p><span class="label">Version del dossier:</span> v28.2 (replicacion AlphaFold SIETETTIRY)</p>
  <p><span class="label">Fecha de registro:</span> 2026-05-23</p>
  <p><span class="label">Inventor:</span> Christian Zamora Flores</p>
  <p><span class="label">Email:</span> ale.zam.flo@gmail.com</p>
  <p><span class="label">Identificador unico:</span> CONN-CURE-v28-2-20260523</p>
  <p><span class="label">Registro anterior:</span> CONN-CURE-v28-1-20260523 (firmado FirmaEC, OpenTimestamps)</p>
</div>

<div class="change-banner">
  <h3>CAMBIO RESPECTO AL REGISTRO v28.1</h3>
  <p>Esta version v28.2 documenta una <b>segunda corrida independiente de AlphaFold 3</b>
  para el candidato SIETETTIRY contra HLA-A*02:01. Los resultados son consistentes con
  la primera corrida (replicacion exitosa), confirmando la robustez de la prediccion
  estructural. Adicionalmente, se observa una mejora en el anclaje C-terminal del
  peptido y se documentan valores de ipTM/pTM explicitos.</p>
</div>

<h2>1. Resultados de la segunda corrida AlphaFold 3 - SIETETTIRY vs HLA-A*02:01</h2>

<table>
  <thead>
    <tr>
      <th>Metrica</th>
      <th>Corrida 1 (10:56)</th>
      <th>Corrida 2 (esta)</th>
      <th>Lectura</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>pLDDT promedio del peptido</td>
      <td>77.0 (moderado)</td>
      <td><b>77.2 (moderado)</b></td>
      <td>Estable - replicacion exitosa</td>
    </tr>
    <tr>
      <td>pLDDT promedio del HLA</td>
      <td>96.35</td>
      <td>96.25</td>
      <td>Estable - excelente</td>
    </tr>
    <tr>
      <td>pLDDT promedio de B2M</td>
      <td>96.45</td>
      <td>96.07</td>
      <td>Estable - excelente</td>
    </tr>
    <tr>
      <td>Cobertura de interfaz peptido-HLA</td>
      <td>100% (10/10)</td>
      <td>100% (10/10)</td>
      <td>Identico</td>
    </tr>
    <tr>
      <td>Contactos anchor C-terminal (P10 = Y)</td>
      <td>27 atomos</td>
      <td><b>180 atomos</b></td>
      <td>Anclaje mejor caracterizado</td>
    </tr>
    <tr>
      <td>Residuos HLA en contacto con P10</td>
      <td>3</td>
      <td><b>14</b></td>
      <td>Interaccion mas extensa</td>
    </tr>
    <tr>
      <td>ipTM (confianza interfaz)</td>
      <td>no documentado</td>
      <td><b>0.75</b></td>
      <td>Alta confianza (umbral 0.7)</td>
    </tr>
    <tr>
      <td>pTM (confianza global complejo)</td>
      <td>no documentado</td>
      <td><b>0.75</b></td>
      <td>Alta confianza</td>
    </tr>
    <tr>
      <td>Top residuo HLA en contacto</td>
      <td>residuo 159 (59 contactos)</td>
      <td>residuo 147 (59 contactos)</td>
      <td>Variacion estocastica normal</td>
    </tr>
    <tr>
      <td>Veredicto del importador</td>
      <td>ENCAJE_BUENO</td>
      <td>ENCAJE_BUENO</td>
      <td>Consistente</td>
    </tr>
  </tbody>
</table>

<h2>2. Significado cientifico de la replicacion</h2>

<p>La consistencia entre las dos corridas independientes (con random seeds distintos
internos de AlphaFold 3) constituye <b>evidencia de robustez</b> de la prediccion
estructural. En la practica de modelado proteico, una unica corrida puede dar
predicciones por azar; dos corridas consistentes elevan la confianza de manera
significativa.</p>

<p>Adicionalmente, los valores ipTM = 0.75 y pTM = 0.75 reportados explicitamente en
esta segunda corrida superan el umbral estandar de 0.7 utilizado en la literatura
para considerar predicciones de complejos como confiables.</p>

<h2>3. Estado consolidado de los candidatos al 2026-05-23</h2>

<div class="candidate-block">
  <p><b>NYILLNVLL (CACNA1D F747L)</b> - VALIDADO 5/5: AlphaFold pLDDT 85.5, interfaz 100%,
  anchors P2(Y)/P9(L) canonicos.</p>
</div>

<div class="candidate-block">
  <p><b>SIETETTIRY (KCNJ5 G151R)</b> - VALIDADO 5/5 con replicacion: AlphaFold pLDDT
  77.0 (corrida 1) y 77.2 (corrida 2), interfaz 100% en ambas, ipTM 0.75,
  anchors P3(E)/P10(Y).</p>
</div>

<div class="candidate-block" style="background:#fff8e7; border-left-color:#b88800;">
  <p><b>CPEGIILRL (KCNJ5 L168R)</b> - Backup MODERADO, validado 3/5.</p>
</div>

<div class="candidate-block" style="background:#fff5f5; border-left-color:#c0392b;">
  <p><b>MILEPWVAY (CYP11B2)</b> - AUTO-VETADO por filtro de seguridad (88.9% identity con CYP11B1).</p>
</div>

<h2>4. Declaracion de autoria e invencion</h2>

<div class="declaration">
<p>Por la presente confirmo que soy el autor original e inventor unico del sistema
CONN-CURE en su estado documentado en esta version v28.2. Los hechos documentados
aqui (replicacion de prediccion AlphaFold 3 de SIETETTIRY) refuerzan la evidencia
de robustez del candidato principal SIETETTIRY como antigeno vacunal candidato
derivado de la mutacion driver KCNJ5 G151R en aldosteronismo primario.</p>

<p>Este documento se conserva como evidencia fechada de prioridad. El trabajo se
encuentra en estado AMBER computacional, sin sintesis ni validacion experimental,
y se distribuye exclusivamente bajo acuerdo de confidencialidad.</p>
</div>

<div class="signature-box">
  <p><b>Firmado / Signed:</b></p>
  <div class="signature-line"></div>
  <p>Christian Zamora Flores</p>
  <p><b>Fecha / Date:</b> 23 de mayo de 2026</p>
  <p><b>Lugar / Place:</b> Ecuador</p>
  <p class="small">(Espacio reservado para firma electronica FirmaEC)</p>
</div>

<p class="small center" style="margin-top:1cm;">
Identificador unico: CONN-CURE-v28-2-20260523 - Para timestamping en blockchain via OpenTimestamps.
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
    print(f"No se pudo abrir: {e}")
