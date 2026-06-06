"""
_generate_v28_5_1_record.py — v28.5.1: suavizado de lenguaje segun
peer-review GPT vol 3.

Cambios vs v28.5:
  - "AlphaFold ENCAJE_BUENO" -> "Soporte estructural preliminar compatible"
  - "Riesgo serio de Addison" -> "Riesgo teorico de auto-target adrenal"
  - "HLA Ligand Atlas NO encontrado en tejidos sanos" -> "No encontrado en el
    dataset HLA Ligand Atlas analizado (no prueba ausencia universal)"
  - Tabla explicita: Score 66.2 (Director) vs Score 74.2 (integrado), claramente etiquetados
  - Score Integrator declarado idempotente
"""
from pathlib import Path
from datetime import datetime
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "results" / "ip_protection"
OUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
hora = datetime.now().strftime("%H%M")
filename = f"CONN_CURE_v28_5_1_invention_record_{today}_{hora}.html"
out = OUT_DIR / filename

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>CONN-CURE v28.5.1 - Registro de Invencion 2026-05-23</title>
<style>
  @page { size: A4; margin: 2.5cm 2cm; }
  body { font-family: 'Georgia', 'Times New Roman', serif; color: #000; background: #fff; line-height: 1.55; max-width: 18cm; margin: 0 auto; padding: 1cm; }
  h1 { font-size: 17pt; text-align: center; margin-bottom: 0.2cm; border-bottom: 2px solid #000; padding-bottom: 0.3cm; }
  h2 { font-size: 13pt; border-bottom: 1px solid #555; padding-bottom: 0.2cm; margin-top: 0.7cm; }
  .header-box { border: 2px solid #000; padding: 0.5cm 0.8cm; margin-bottom: 0.5cm; background: #f5f5f5; }
  .header-box p { margin: 0.15cm 0; font-family: 'Consolas', monospace; font-size: 10pt; }
  .header-box .label { display: inline-block; width: 4.5cm; font-weight: bold; }
  .score-banner { background: #e8f5e9; border: 2px solid #2e7d32; padding: 0.5cm 0.8cm; margin: 0.5cm 0; font-size: 11pt; }
  .score-banner h3 { color: #2e7d32; margin: 0 0 0.2cm 0; }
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
  .changed { background: #fff3e0; padding: 1px 4px; border: 1px dashed #f57c00; }
  @media print { body { padding: 0; } }
</style>
</head>
<body>

<h1>REGISTRO DE INVENCION - v28.5.1<br>
<span style="font-size:11pt; font-weight:normal;">Suavizado de lenguaje segun peer-review final + Score Integrator idempotente - 2026-05-23</span>
</h1>

<div class="header-box">
  <p><span class="label">Proyecto:</span> CONN-CURE - Multi-Agent AI Research System</p>
  <p><span class="label">Version del dossier:</span> v28.5.1 (correcciones de lenguaje)</p>
  <p><span class="label">Fecha de registro:</span> 2026-05-23</p>
  <p><span class="label">Inventor:</span> Christian Zamora Flores</p>
  <p><span class="label">Email:</span> ale.zam.flo@gmail.com</p>
  <p><span class="label">Identificador unico:</span> CONN-CURE-v28-5-1-20260523</p>
  <p><span class="label">Registros previos:</span> v27, v28, v28.1, v28.2, v28.3, v28.4, v28.5 (todos firmados FirmaEC + timestamp Bitcoin)</p>
</div>

<h2>1. Que cambio respecto a v28.5 (cambios de lenguaje)</h2>

<table>
<thead><tr><th>Frase en v28.5 (a corregir)</th><th>Frase corregida en v28.5.1</th></tr></thead>
<tbody>
<tr>
  <td>"AlphaFold ENCAJE_BUENO" (presentado como validacion)</td>
  <td><span class="changed">"Soporte estructural preliminar compatible (ipTM 0.75 zona gris), pendiente de revision experimental"</span></td>
</tr>
<tr>
  <td>"Riesgo serio de Addison" (sobre MILEPWVAY)</td>
  <td><span class="changed">"Riesgo teorico de auto-target adrenal por similitud con proteinas esteroidogenicas normales (CYP11B1)"</span></td>
</tr>
<tr>
  <td>"HLA Ligand Atlas NO encontrado en tejidos sanos"</td>
  <td><span class="changed">"No encontrado en el dataset HLA Ligand Atlas analizado; esto no prueba ausencia universal en tejido sano"</span></td>
</tr>
</tbody>
</table>

<h2>2. Score: composicion transparente</h2>

<div class="score-banner">
<h3>Dos numeros, dos significados:</h3>
<table>
<thead><tr><th>Score</th><th>Significado</th><th>Como se obtiene</th></tr></thead>
<tbody>
<tr>
  <td><b>66.2 / 100</b></td>
  <td>Score base del Director (Agente 8)</td>
  <td>Calculado por Agente 8 durante el ciclo 27, con todas las penalizaciones de seguridad activas (penalty 33 por candidatos condicionados y vetados)</td>
</tr>
<tr>
  <td><b>74.2 / 100</b></td>
  <td>Score integrado tras añadir evidencia in silico adicional</td>
  <td>66.2 + 8.0 bonus por: (a) 2 candidatos Tier 1 con concordancia ALTA MHCflurry-2 + NetMHCpan 4.1; (b) 2 candidatos Tier 1 con soporte estructural AlphaFold 3. Penalty de seguridad NO modificado.</td>
</tr>
</tbody>
</table>
</div>

<p><b>Ambos numeros son validos y se conservan en el blueprint_score_history.json</b>:
el 66.2 marcado como entrada del Director; el 74.2 marcado explicitamente como
<code>"source": "manual_integration_concordance"</code>.</p>

<h2>3. Score Integrator: idempotencia garantizada</h2>

<p>El modulo <code>tools/score_integrator.py</code> incluye verificacion de idempotencia:
si se ejecuta multiples veces con la misma evidencia base (mismo JSON de NetMHCpan +
mismo JSON de Categorizer + mismo score Director), <b>NO agrega entradas duplicadas
al score history</b>. En su lugar reporta "ya integrado" y devuelve el score actual.</p>

<p>Esto previene corrupcion del historial por uso repetido del boton en la GUI.</p>

<h2>4. Resultados NetMHCpan 4.1 — verificacion final</h2>

<p>NetMHCpan 4.1 BA es uno de los metodos recomendados por IEDB para prediccion
de afinidad MHC-I. Threshold estandar para clasificacion: percentile_rank &lt; 0.5%
para strong binder; &lt; 2.0% para weak binder.</p>

<table>
<thead><tr><th>Peptido</th><th>Origen / Tier</th><th>NetMHCpan 4.1 — mejor alelo</th><th>Concordancia MHCflurry-2</th></tr></thead>
<tbody>
<tr style="background:#e8f5e9;">
  <td><code>SIETETTIRY</code></td>
  <td>KCNJ5 G151R — Tier 1 primario</td>
  <td>HLA-A*01:01: percentile rank 0.28% (strong binder)</td>
  <td class="concord-alta">ALTA</td>
</tr>
<tr style="background:#e8f5e9;">
  <td><code>NYILLNVLL</code></td>
  <td>CACNA1D F747L — Tier 1 primario</td>
  <td>HLA-A*24:02: percentile rank 0.23% (strong binder)</td>
  <td class="concord-alta">ALTA</td>
</tr>
<tr style="background:#fff8e7;">
  <td><code>CPEGIILRL</code></td>
  <td>KCNJ5 L168R — Tier 1 backup</td>
  <td>HLA-B*35:01: percentile rank 0.81% (weak binder)</td>
  <td class="concord-media">MEDIA</td>
</tr>
<tr style="background:#fff5f5;">
  <td><code>MILEPWVAY</code></td>
  <td>CYP11B2 wildtype — Tier 2 (excluido)</td>
  <td>HLA-B*35:01: percentile rank 0.03% (strong binder)</td>
  <td>ALTA pero excluido por riesgo teorico adrenal</td>
</tr>
</tbody>
</table>

<h2>5. Estado consolidado de candidatos primarios al 2026-05-23 (lenguaje sobrio)</h2>

<div class="tier1">
<p><b>SIETETTIRY (KCNJ5 G151R) — Tier 1 primario</b></p>
<ul>
<li>MHCflurry-2: prediccion strong binder en HLA-A*01:01 (IC50 47.5 nM)</li>
<li>NetMHCpan 4.1: prediccion strong binder en HLA-A*01:01 (percentile rank 0.28%)</li>
<li>AlphaFold 3: soporte estructural preliminar compatible (pLDDT 77.0/77.2 en replicacion, ipTM 0.75 zona gris); requiere revision experimental adicional</li>
<li>Verificacion contra cadena de esteroidogenesis adrenal: maxima identidad 40% (en CYP11A1, HSD3B2, CYP17A1, CYP21A2) — sin riesgo predicho por este metodo</li>
<li>HLA Ligand Atlas: no encontrado en el dataset analizado (esto no prueba ausencia universal en tejido sano)</li>
</ul>
</div>

<div class="tier1">
<p><b>NYILLNVLL (CACNA1D F747L) — Tier 1 primario</b></p>
<ul>
<li>MHCflurry-2: prediccion strong binder en HLA-A*24:02 (IC50 49.3 nM)</li>
<li>NetMHCpan 4.1: prediccion strong binder en HLA-A*24:02 (percentile rank 0.23%)</li>
<li>AlphaFold 3: soporte estructural preliminar compatible (pLDDT peptido 85.5, cobertura interfaz 100%, patron canonico anclas P2(Y)/P9(L))</li>
<li>Verificacion contra cadena de esteroidogenesis adrenal: maxima identidad 44.4% — sin riesgo predicho por este metodo</li>
<li>HLA Ligand Atlas: no encontrado en el dataset analizado (esto no prueba ausencia universal en tejido sano)</li>
</ul>
</div>

<h2>6. Sobre MILEPWVAY (CYP11B2): contexto sobrio</h2>

<p>El peptido MILEPWVAY presenta prediccion de strong binding a HLA-B*35:01 por
ambos predictores (MHCflurry-2: IC50 48.8 nM; NetMHCpan 4.1: percentile rank 0.03%).
Sin embargo, se mantiene en Tier 2 (excluido del set primario) por las siguientes
razones de seguridad:</p>
<ul>
<li>CYP11B2 es la aldosterona synthase, expresada tambien en celulas normales
productoras de aldosterona en zona glomerulosa adrenal sana.</li>
<li>88.9% de identidad de secuencia con CYP11B1 (cortisol synthase). El peptido
off-target MSLEPWVAY de CYP11B1 tambien presenta prediccion de strong binding al
mismo alelo HLA-B*35:01 (NetMHCpan 4.1: percentile rank 0.03%; MHCflurry-2: IC50
33.2 nM).</li>
<li>Esto representa un <b>riesgo teorico de auto-target adrenal</b> por similitud
con proteinas esteroidogenicas normales (cortisol y aldosterona).</li>
<li>HLA-B*35:01 presenta ~15% de frecuencia alelica en poblaciones latinoamericanas.</li>
</ul>

<p>El filtro de auto-veto interno aplica un threshold conservador de 88% de identidad
contra CYP11B1 como precaucion. Este threshold no es una regla universal de
inmunopeptidomica; es un criterio interno definido por el inventor para reducir
riesgo.</p>

<h2>7. Limitaciones cientificas explicitas</h2>

<ul>
<li>Esto es validacion in silico concordante. No constituye validacion clinica.</li>
<li>MHCflurry-2 y NetMHCpan 4.1 predicen afinidad y presentacion MHC-I. No prueban
inmunogenicidad, ni activacion de celulas T, ni respuesta clinica.</li>
<li>AlphaFold 3 modela el complejo pMHC con plausibilidad estructural. No demuestra
estabilidad termodinamica ni reconocimiento por TCR.</li>
<li>HLA Ligand Atlas reporta ligandos identificados por espectrometria de masas en
tejidos benignos. La ausencia en este dataset NO equivale a ausencia en tejido
sano.</li>
<li>La categorizacion Tier 1 vs Tier 2 reduce riesgo predicho de auto-target adrenal,
pero no garantiza seguridad clinica final.</li>
<li>El siguiente paso critico es <b>validacion experimental</b>. Ensayos sugeridos:
HLA stabilization assay, IFN-gamma ELISpot, tetramer staining con celulas T
humanas, e idealmente analisis de presentacion inmunopeptidomica especifica
del tejido tumoral.</li>
</ul>

<h2>8. Frase final del estado del proyecto (canonica)</h2>

<div class="declaration" style="font-style:normal; background:#e3f2fd; border-color:#1565c0;">
<p style="font-size:11pt;">
El pipeline identifica <b>dos candidatos Tier 1</b> derivados de mutaciones driver
de adenoma productor de aldosterona, <b>SIETETTIRY (KCNJ5 G151R)</b> y
<b>NYILLNVLL (CACNA1D F747L)</b>, con prediccion de binding MHC-I fuerte
concordante entre MHCflurry-2 y NetMHCpan 4.1. El score integrado sube
honestamente a <b>74.2/100</b> sin eliminar penalizaciones de seguridad
(el score base del Director permanece en 66.2/100). El proyecto sigue en
fase in silico exploratoria y requiere validacion experimental.
</p>
</div>

<h2>9. Declaracion final de autoria</h2>

<div class="declaration">
<p>Confirmo que soy el autor original e inventor unico del sistema CONN-CURE en
su estado documentado en esta version v28.5.1. Esta version corrige el lenguaje
de v28.5 segun feedback de peer-review (LLM independiente) para suavizar
afirmaciones que excedian el nivel de evidencia disponible. Adicionalmente
documenta la implementacion de idempotencia en el modulo Score Integrator.</p>

<p>El proyecto se conserva en estado AMBER computacional, sin validacion
experimental in vitro ni in vivo, y se distribuye exclusivamente bajo acuerdo
de confidencialidad.</p>

<p>El proceso iterativo de refinamiento del trabajo durante el dia 2026-05-23
genero las versiones v28, v28.1, v28.2, v28.3, v28.4, v28.5 y la presente
v28.5.1 (junto con la version v27 del dia anterior 2026-05-22). Las versiones
previas v27 a v28 se conservan como registros firmados con FirmaEC y
timestamped en blockchain Bitcoin (OpenTimestamps); <b>la presente v28.5.1
sera firmada y timestamped como cierre final del dia</b>. Las versiones
intermedias (v28.1 a v28.5) son drafts iterativos del proceso y pueden o no
estar firmadas — quedan en disco como evidencia de la cadena de refinamiento.
Se documentaron tres rondas de peer-review externo (LLM independiente)
integradas en el dossier.</p>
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
Identificador unico: CONN-CURE-v28-5-1-20260523 - Para timestamping en blockchain via OpenTimestamps.<br>
<b>Esta version v28.5.1 es la version cientificamente mas precisa y sobria del dossier al 2026-05-23.</b>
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
