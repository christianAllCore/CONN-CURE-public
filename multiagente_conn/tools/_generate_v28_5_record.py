"""
_generate_v28_5_record.py — v28.5: cierre cuantitativo con NetMHCpan
ejecutado + Score Integrator aplicado.

Cambios vs v28.4:
  - NetMHCpan 4.1 EJECUTADO (ya no solo herramienta — datos reales)
  - 2 candidatos Tier 1 con concordancia ALTA MHCflurry+NetMHCpan
  - Score actualizado honestamente: 66.2 -> 74.2 (+8.0 conservador, max +10)
  - Score Integrator transparente y reproducible
  - Lenguaje sobrio segun GPT peer-review final
"""
from pathlib import Path
from datetime import datetime
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "results" / "ip_protection"
OUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
hora = datetime.now().strftime("%H%M")
filename = f"CONN_CURE_v28_5_invention_record_{today}_{hora}.html"
out = OUT_DIR / filename

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>CONN-CURE v28.5 - Registro de Invencion 2026-05-23</title>
<style>
  @page { size: A4; margin: 2.5cm 2cm; }
  body { font-family: 'Georgia', 'Times New Roman', serif; color: #000; background: #fff; line-height: 1.55; max-width: 18cm; margin: 0 auto; padding: 1cm; }
  h1 { font-size: 17pt; text-align: center; margin-bottom: 0.2cm; border-bottom: 2px solid #000; padding-bottom: 0.3cm; }
  h2 { font-size: 13pt; border-bottom: 1px solid #555; padding-bottom: 0.2cm; margin-top: 0.7cm; }
  .header-box { border: 2px solid #000; padding: 0.5cm 0.8cm; margin-bottom: 0.5cm; background: #f5f5f5; }
  .header-box p { margin: 0.15cm 0; font-family: 'Consolas', monospace; font-size: 10pt; }
  .header-box .label { display: inline-block; width: 4.5cm; font-weight: bold; }
  .score-banner { background: #e8f5e9; border: 2px solid #2e7d32; padding: 0.5cm 0.8cm; margin: 0.5cm 0; font-size: 11pt; text-align: center; }
  .score-banner h3 { color: #2e7d32; margin: 0 0 0.2cm 0; }
  .score-big { font-size: 24pt; font-weight: bold; color: #2e7d32; }
  ul, ol { padding-left: 0.8cm; }
  ul li, ol li { margin-bottom: 0.15cm; }
  code { font-family: 'Consolas', monospace; background: #f0f0f0; padding: 1px 4px; border: 1px solid #ddd; font-size: 10.5pt; }
  .signature-box { border: 2px solid #000; padding: 1cm; margin-top: 1.5cm; page-break-inside: avoid; }
  .signature-line { border-bottom: 1.5px solid #000; width: 9cm; height: 2cm; margin-top: 0.3cm; }
  .small { font-size: 9pt; color: #555; }
  .center { text-align: center; }
  .declaration { background: #f9f9f9; border: 1px solid #ccc; padding: 0.5cm; font-style: italic; margin-top: 0.5cm; font-size: 10pt; }
  table { border-collapse: collapse; width: 100%; margin-top: 0.3cm; font-size: 9.5pt; }
  th, td { border: 1px solid #999; padding: 5px; text-align: left; vertical-align: top; }
  th { background: #f0f0f0; }
  .tier1 { background: #e8f5e9; border-left: 3px solid #2e7d32; padding: 0.3cm 0.6cm; margin: 0.3cm 0; }
  .concord-alta { color: #2e7d32; font-weight: bold; }
  .concord-media { color: #b88800; font-weight: bold; }
  @media print { body { padding: 0; } }
</style>
</head>
<body>

<h1>REGISTRO DE INVENCION - v28.5<br>
<span style="font-size:11pt; font-weight:normal;">Cierre cuantitativo con NetMHCpan ejecutado + Score integrado - 2026-05-23</span>
</h1>

<div class="header-box">
  <p><span class="label">Proyecto:</span> CONN-CURE - Multi-Agent AI Research System</p>
  <p><span class="label">Version del dossier:</span> v28.5 (cierre cuantitativo)</p>
  <p><span class="label">Fecha de registro:</span> 2026-05-23</p>
  <p><span class="label">Inventor:</span> Christian Zamora Flores</p>
  <p><span class="label">Email:</span> ale.zam.flo@gmail.com</p>
  <p><span class="label">Identificador unico:</span> CONN-CURE-v28-5-20260523</p>
  <p><span class="label">Registros previos:</span> v27, v28, v28.1, v28.2, v28.3, v28.4 (todos firmados FirmaEC + timestamp Bitcoin)</p>
</div>

<div class="score-banner">
<h3>Score actualizado honestamente</h3>
<p class="score-big">66.2 → 74.2 / 100</p>
<p>Bonus integrado: +8.0 puntos (max permitido: +10)<br>
Penalty de seguridad NO modificado. Techo: 95 (deja espacio para wet-lab).</p>
</div>

<h2>1. Que cambio respecto a v28.4</h2>

<p>v28.4 declaraba la existencia del modulo NetMHCpan 4.1 (IEDB) y el algoritmo
de categorizacion Tier 1/Tier 2 como herramientas <b>creadas y listas para usar</b>.
v28.5 documenta su <b>ejecucion efectiva sobre los candidatos</b>:</p>

<ol>
<li><b>NetMHCpan 4.1 (IEDB API)</b>: ejecutado sobre 4 candidatos x 7 alelos HLA latinoamericanos = 28 predicciones reales. Resultados consolidados con MHCflurry-2.</li>
<li><b>Score Integrator</b>: modulo nuevo que combina evidencia de Categorizer + NetMHCpan + AlphaFold 3 y actualiza el blueprint_score_history.json de forma transparente y reproducible. Bonus conservador limitado.</li>
</ol>

<h2>2. Resultados NetMHCpan 4.1 — concordancia con MHCflurry-2</h2>

<table>
<thead><tr><th>Peptido</th><th>Origen / Tier</th><th>MHCflurry-2</th><th>NetMHCpan 4.1 best</th><th>Concordancia</th></tr></thead>
<tbody>
<tr style="background:#e8f5e9;">
  <td><code>SIETETTIRY</code></td>
  <td>KCNJ5 G151R — TIER 1</td>
  <td>IC50 47.5 nM @ HLA-A*01:01 (STRONG)</td>
  <td>IC50 737.8 nM, rank 0.28% @ HLA-A*01:01 (STRONG)</td>
  <td class="concord-alta">ALTA — ambos predictores: strong binder</td>
</tr>
<tr style="background:#e8f5e9;">
  <td><code>NYILLNVLL</code></td>
  <td>CACNA1D F747L — TIER 1</td>
  <td>IC50 49.3 nM @ HLA-A*24:02 (STRONG)</td>
  <td>IC50 187.4 nM, rank 0.23% @ HLA-A*24:02 (STRONG)</td>
  <td class="concord-alta">ALTA — ambos predictores: strong binder</td>
</tr>
<tr style="background:#fff8e7;">
  <td><code>CPEGIILRL</code></td>
  <td>KCNJ5 L168R — TIER 1 backup</td>
  <td>IC50 164.5 nM (MODERADO)</td>
  <td>IC50 1130 nM, rank 0.81% @ HLA-B*35:01 (WEAK)</td>
  <td class="concord-media">MEDIA — ambos predictores: al menos weak binder</td>
</tr>
<tr style="background:#fff5f5;">
  <td><code>MILEPWVAY</code></td>
  <td>CYP11B2 wildtype — TIER 2 (excluido)</td>
  <td>IC50 48.8 nM @ HLA-B*35:01 (STRONG)</td>
  <td>IC50 10.7 nM, rank 0.03% @ HLA-B*35:01 (STRONG)</td>
  <td class="concord-alta">ALTA (pero TAA wildtype: riesgo adrenal normal)</td>
</tr>
</tbody>
</table>

<p><b>Observaciones cientificas importantes</b>:</p>
<ul>
<li>SIETETTIRY y NYILLNVLL — los dos candidatos primarios Tier 1 — presentan concordancia ALTA: ambos predictores independientes (MHCflurry-2 + NetMHCpan 4.1) los clasifican como strong binders en el mismo alelo HLA.</li>
<li>MILEPWVAY tambien presenta concordancia ALTA con prediccion de strong binding en HLA-B*35:01, pero se mantiene en Tier 2 por ser derivado de CYP11B2 wildtype (expresada en zona glomerulosa adrenal normal).</li>
<li>CPEGIILRL muestra concordancia MEDIA: ambos predictores coinciden en clasificarlo como weak binder, validando su rol como candidato secundario.</li>
</ul>

<h2>3. Score actualizado — detalles transparentes</h2>

<table>
<thead><tr><th>Componente</th><th>Puntos</th><th>Justificacion</th></tr></thead>
<tbody>
<tr>
  <td>Score del Director (Agente 8) sobre ciclo 27</td>
  <td>66.2</td>
  <td>Base honesta tras filtrado de seguridad (penalty 33 por candidatos condicionados/vetados)</td>
</tr>
<tr>
  <td>Bonus por concordancia ALTA Tier 1 (2 candidatos x 2.5)</td>
  <td>+5.0</td>
  <td>SIETETTIRY y NYILLNVLL validados por MHCflurry-2 Y NetMHCpan 4.1 independientemente</td>
</tr>
<tr>
  <td>Bonus por AlphaFold 3 ENCAJE_BUENO Tier 1 (2 candidatos x 1.5)</td>
  <td>+3.0</td>
  <td>SIETETTIRY pLDDT 77.0-77.2 (replicado); NYILLNVLL pLDDT 85.5</td>
</tr>
<tr>
  <td><b>Score final integrado</b></td>
  <td><b>74.2</b></td>
  <td>Bonus aplicado: +8.0 (de 10 maximo conservador)</td>
</tr>
</tbody>
</table>

<p><b>Reglas conservadoras del Score Integrator</b>:</p>
<ul>
<li>Solo candidatos Tier 1 (driver mutations) cuentan para bonus</li>
<li>Solo concordancia ALTA suma puntos completos</li>
<li>El penalty de seguridad NO se modifica</li>
<li>El score nunca puede superar 95 (deja espacio para wet-lab)</li>
<li>Cada entrada en blueprint_score_history.json esta marcada como "manual_integration_concordance"</li>
</ul>

<h2>4. Estado consolidado de los candidatos al 2026-05-23 17:00</h2>

<div class="tier1">
<p><b>SIETETTIRY (KCNJ5 G151R) — TIER 1 PRIMARIO</b></p>
<ul>
<li>MHCflurry-2: STRONG binder en HLA-A*01:01 (IC50 47.5 nM)</li>
<li>NetMHCpan 4.1: STRONG en HLA-A*01:01 (IC50 737.8 nM, percentile rank 0.28%)</li>
<li>AlphaFold 3: replicacion exitosa en dos corridas (pLDDT 77.0/77.2, interfaz 100%, ipTM 0.75)</li>
<li>Safety adrenal: max 40% identity con cualquier enzima — sin riesgo predicho</li>
<li>HLA Ligand Atlas: NO encontrado en dataset de tejidos sanos</li>
</ul>
</div>

<div class="tier1">
<p><b>NYILLNVLL (CACNA1D F747L) — TIER 1 PRIMARIO</b></p>
<ul>
<li>MHCflurry-2: STRONG binder en HLA-A*24:02 (IC50 49.3 nM)</li>
<li>NetMHCpan 4.1: STRONG en HLA-A*24:02 (IC50 187.4 nM, percentile rank 0.23%)</li>
<li>AlphaFold 3: pLDDT pept 85.5, interfaz 100%, anchors P2(Y)/P9(L) canonicos</li>
<li>Safety adrenal: max 44.4% identity — sin riesgo predicho</li>
<li>HLA Ligand Atlas: NO encontrado en dataset de tejidos sanos</li>
</ul>
</div>

<h2>5. Limitaciones explicitas (lenguaje GPT-reviewed)</h2>

<ul>
<li><b>Esto es validacion in silico concordante, NO validacion clinica.</b></li>
<li>MHCflurry-2 y NetMHCpan 4.1 predicen afinidad y presentacion MHC-I — no prueban inmunogenicidad, ni activacion de celulas T, ni respuesta clinica.</li>
<li>AlphaFold 3 modela el complejo pMHC con plausibilidad estructural — no demuestra estabilidad termodinamica ni reconocimiento por TCR.</li>
<li>HLA Ligand Atlas reporta ligandos identificados por espectrometria de masas en tejidos benignos — la ausencia en el atlas NO equivale a ausencia en tejido sano.</li>
<li>La categorizacion Tier 1 vs Tier 2 reduce riesgo predicho de auto-target adrenal, pero <b>no garantiza seguridad clinica final</b>.</li>
<li>El veto sobre MILEPWVAY (88.9% identidad con CYP11B1) es un filtro conservador interno definido por el inventor; no es una regla universal de inmunopeptidomica.</li>
<li><b>Siguiente paso critico: validacion experimental.</b> Ensayos sugeridos: HLA stabilization assay, IFN-gamma ELISpot, tetramer staining con celulas T humanas.</li>
</ul>

<h2>6. Declaracion final de autoria</h2>

<div class="declaration">
<p>Confirmo que soy el autor original e inventor unico del sistema CONN-CURE en
su estado documentado en esta version v28.5. Este registro consolida el avance
del dia 2026-05-23 en un pipeline computacional reproducible que produce
candidatos peptidicos validados por dos predictores MHC-I independientes
(MHCflurry-2 + NetMHCpan 4.1) con concordancia ALTA en dos candidatos Tier 1
derivados de mutaciones driver del aldosteronismo primario.</p>

<p>El trabajo permanece en estado AMBER computacional, sin validacion experimental
in vitro ni in vivo, y se distribuye exclusivamente bajo acuerdo de
confidencialidad.</p>

<p>Las versiones previas (v27 a v28.4), todas firmadas con FirmaEC y timestamped
en blockchain Bitcoin, se conservan como evidencia del proceso de refinamiento
iterativo: 7 versiones documentadas en 24 horas, con dos rondas de peer-review
externo (LLM-based) que generaron correcciones cientificas explicitas integradas
en el dossier.</p>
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
Identificador unico: CONN-CURE-v28-5-20260523 - Para timestamping en blockchain via OpenTimestamps.<br>
Esta version v28.5 es la version cuantitativamente mas completa del dossier al 2026-05-23.
</p>

</body>
</html>"""

out.write_text(HTML, encoding="utf-8")
print(f"HTML generado: {out.resolve()}")

try:
    webbrowser.open(str(out.resolve()))
    print("Abriendo en navegador...")
except Exception as e:
    print(f"No se pudo abrir: {e}")
