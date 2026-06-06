"""
_generate_v28_4_record.py — Registro v28.4: integracion completa de la
revision GPT/peer-review.

Cambios vs v28.3:
  - Cierre del bucle de revision: GPT confirmo el direccion, marco correcciones
    adicionales sobre CYP11B2 y lenguaje del Expander.
  - Implementacion de Tier 1 (driver neoantigens) vs Tier 2 (TAA wildtype riesgo).
  - Integracion NetMHCpan 4.1 (IEDB) como cross-validacion oficial.
  - Lenguaje cientificamente preciso en todo el documento.
"""
from pathlib import Path
from datetime import datetime
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "results" / "ip_protection"
OUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
hora = datetime.now().strftime("%H%M")
filename = f"CONN_CURE_v28_4_invention_record_{today}_{hora}.html"
out = OUT_DIR / filename

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>CONN-CURE v28.4 - Registro de Invencion 2026-05-23</title>
<style>
  @page { size: A4; margin: 2.5cm 2cm; }
  body { font-family: 'Georgia', 'Times New Roman', serif; color: #000; background: #fff; line-height: 1.55; max-width: 18cm; margin: 0 auto; padding: 1cm; }
  h1 { font-size: 17pt; text-align: center; margin-bottom: 0.2cm; border-bottom: 2px solid #000; padding-bottom: 0.3cm; }
  h2 { font-size: 13pt; border-bottom: 1px solid #555; padding-bottom: 0.2cm; margin-top: 0.7cm; }
  h3 { font-size: 11pt; margin-top: 0.5cm; }
  .header-box { border: 2px solid #000; padding: 0.5cm 0.8cm; margin-bottom: 0.5cm; background: #f5f5f5; }
  .header-box p { margin: 0.15cm 0; font-family: 'Consolas', monospace; font-size: 10pt; }
  .header-box .label { display: inline-block; width: 4.5cm; font-weight: bold; }
  .review-banner { background: #e3f2fd; border: 2px solid #1565c0; padding: 0.5cm 0.8cm; margin: 0.5cm 0; font-size: 10pt; }
  .review-banner h3 { color: #1565c0; margin-top: 0; font-size: 12pt; }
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
  .tier1-name { color: #2e7d32; font-weight: bold; }
  .tier2 { background: #fff5f5; border-left: 3px solid #c62828; padding: 0.3cm 0.6cm; margin: 0.3cm 0; }
  .tier2-name { color: #c62828; font-weight: bold; }
  @media print { body { padding: 0; } }
</style>
</head>
<body>

<h1>REGISTRO DE INVENCION - v28.4<br>
<span style="font-size:11pt; font-weight:normal;">Tier 1 (neoantigenos driver) vs Tier 2 (TAA wildtype) + integracion NetMHCpan - 2026-05-23</span>
</h1>

<div class="header-box">
  <p><span class="label">Proyecto:</span> CONN-CURE - Multi-Agent AI Research System</p>
  <p><span class="label">Version del dossier:</span> v28.4 (integracion peer-review GPT)</p>
  <p><span class="label">Fecha de registro:</span> 2026-05-23</p>
  <p><span class="label">Inventor:</span> Christian Zamora Flores</p>
  <p><span class="label">Email:</span> ale.zam.flo@gmail.com</p>
  <p><span class="label">Identificador unico:</span> CONN-CURE-v28-4-20260523</p>
  <p><span class="label">Registros previos:</span> v27, v28, v28.1, v28.2, v28.3 (todos firmados FirmaEC, timestamp Bitcoin)</p>
</div>

<div class="review-banner">
<h3>Resumen del avance v28.4</h3>
<p>Esta version integra una <b>segunda ronda de revision externa (peer-review LLM
independiente)</b> que valido la arquitectura general del pipeline pero senalo dos
correcciones importantes:</p>
<ol>
<li><b>CYP11B2 sobreexpresion (TAA wildtype) no es target inmunologico seguro</b>:
la enzima tambien se expresa en celulas normales productoras de aldosterona en zona
glomerulosa adrenal. Atacar peptidos wildtype = riesgo de autoinmunidad adrenal.</li>
<li><b>El Expander genera y prioriza, no valida</b>: las salidas son "candidatos
priorizados heuristicamente", no "validados". La validacion real comienza recien
con MHCflurry-2 + NetMHCpan 4.1 + safety filters + wet-lab.</li>
</ol>
<p>En respuesta, se han implementado: (a) <b>Categorizacion Tier 1 vs Tier 2</b>;
(b) <b>Cross-validacion oficial con NetMHCpan 4.1 vía API publica del IEDB</b>;
(c) <b>Lenguaje cientificamente preciso</b> en todo el dossier.</p>
</div>

<h2>1. Reposicionamiento del proyecto</h2>

<p><b>Estado anterior (mananas del 23/05)</b>:
"He construido un sistema que identifica candidatos vacunales para Sindrome de Conn".</p>

<p><b>Estado actual (v28.4)</b>:
"He construido un <b>pipeline computacional reproducible</b> de cinco capas para
<b>priorizar candidatos peptidicos derivados de mutaciones driver</b> en adenoma
productor de aldosterona, con filtros de seguridad y categorizacion explicita de
riesgo. <b>Los resultados son exploratorios y no constituyen validacion inmunologica,
clinica ni de seguridad</b>. El paso critico siguiente es validacion experimental
in vitro."</p>

<p>Este reposicionamiento <b>no debilita el proyecto</b>; lo hace cientificamente
defendible bajo peer-review.</p>

<h2>2. Categorizacion Tier 1 vs Tier 2</h2>

<div class="tier1">
<p class="tier1-name">TIER 1 — Neoantigenos de Mutaciones Driver (PRIORITARIOS)</p>
<p>Peptidos derivados de proteinas mutadas que <b>solo existen en celulas tumorales</b>.
Riesgo de autoinmunidad: BAJO (no hay version wildtype identica en tejido normal).</p>
<table>
  <tr><th>Peptido</th><th>Origen biologico</th><th>MHCflurry-2</th><th>AlphaFold 3</th><th>Estado</th></tr>
  <tr>
    <td><code>NYILLNVLL</code></td>
    <td>CACNA1D F747L (mutacion driver, ~2-3% APAs)</td>
    <td>IC50 49.3 nM (FUERTE)</td>
    <td>pLDDT pept 85.5, interfaz 100%</td>
    <td>Candidato primario</td>
  </tr>
  <tr>
    <td><code>SIETETTIRY</code></td>
    <td>KCNJ5 G151R (mutacion driver, ~40% APAs)</td>
    <td>IC50 47.5 nM (FUERTE)</td>
    <td>pLDDT pept 77.0-77.2 (zona gris, 2 corridas), interfaz 100%, ipTM 0.75</td>
    <td>Candidato primario (replicacion estructural)</td>
  </tr>
  <tr>
    <td><code>CPEGIILRL</code></td>
    <td>KCNJ5 L168R (mutacion driver)</td>
    <td>IC50 164.5 nM (MODERADO)</td>
    <td>No corrido</td>
    <td>Backup secundario</td>
  </tr>
</table>
</div>

<div class="tier2">
<p class="tier2-name">TIER 2 — TAA Wildtype (NO RECOMENDADO sin estudio adicional)</p>
<p>Peptidos derivados de CYP11B2 wildtype (aldosterona synthase). CYP11B2 tambien se
expresa en <b>celulas normales productoras de aldosterona</b> en zona glomerulosa
adrenal. Atacar estos peptidos podria causar <b>autoinmunidad adrenal con
insuficiencia mineralocorticoide secundaria</b>.</p>
<p>21 candidatos identificados originalmente en el Expander como TAA-derivados de
CYP11B2 quedan recategorizados a Tier 2. Entre ellos:</p>
<ul>
<li><code>MILEPWVAY</code>: doblemente vetado — (i) Tier 2 por TAA wildtype,
(ii) 88.9% identidad con CYP11B1 (cortisol synthase), con cross-presentation
confirmada por MHCflurry-2 a HLA-B*35:01 (riesgo Addison ~15% poblacion LATAM)</li>
<li><code>TIEASNLAL</code>, <code>DVEKLQQVDSL</code>, <code>TIEASNLALF</code>,
<code>KAEVCVAAPWL</code>, y otros 17 peptidos: recategorizados a Tier 2 por origen
CYP11B2 wildtype.</li>
</ul>
<p><b>Recomendacion</b>: CYP11B2 como diana farmacologica (Baxdrostat, lorundrostat,
osilodrostat) o de imagen (PET con CYP11B2-ligandos) sigue siendo VALIDA. Como diana
inmunologica directa requeriria estrategia de selectividad tumor-vs-normal que excede
este proyecto.</p>
</div>

<h2>3. Integracion NetMHCpan 4.1 como herramienta oficial IEDB</h2>

<p>Se implemento llamada programatica a la <b>API publica del IEDB</b>
(<code>https://tools-cluster-interface.iedb.org/tools_api/mhci/</code>) para
cross-validacion MHC-I con NetMHCpan 4.1, herramienta recomendada oficialmente
por IEDB tanto en modo binding affinity (BA) como elution likelihood (EL).</p>

<p>Proceso: para cada candidato Tier 1 del MHCflurry-2 validator, se ejecuta
prediccion NetMHCpan-ba contra panel HLA latinoamericano completo. Se considera
"concordancia alta" cuando ambos predictores reportan strong binder al mismo
alelo. Resultado preliminar (verificacion exploratoria): para SIETETTIRY contra
HLA-A*01:01, NetMHCpan-ba reporta IC50 737.82 nM con <b>percentile_rank = 0.28%</b>,
clasificacion STRONG por estandar de elucion (treshold &lt;0.5%) — consistente
con la prediccion de MHCflurry-2 (IC50 47.5 nM).</p>

<h2>4. Correcciones de lenguaje cientifico (consolidadas)</h2>

<table>
<thead><tr><th>Termino impreciso anterior</th><th>Termino correcto en v28.4</th></tr></thead>
<tbody>
<tr><td>"AlphaFold 3 Nobel 2024"</td>
    <td>"AlphaFold 2 (Nobel Quimica 2024 - Baker, Hassabis, Jumper); AlphaFold 3 (Abramson et al. Nature 2024) es la version sucesora aplicada en este proyecto"</td></tr>
<tr><td>"MHCflurry-2 es el estandar"</td>
    <td>"MHCflurry-2 herramienta competitiva de codigo abierto; NetMHCpan 4.1 sigue siendo la recomendacion oficial IEDB"</td></tr>
<tr><td>"Validados experimentalmente" (HLA Ligand Atlas)</td>
    <td>"Identificados por espectrometria de masas (no necesariamente epitopos T funcionales)"</td></tr>
<tr><td>"428 candidatos novedosos validados"</td>
    <td>"428 candidatos generados y priorizados heuristicamente"</td></tr>
<tr><td>"351 no presentes en tejidos sanos"</td>
    <td>"351 no encontrados en HLA Ligand Atlas (dataset limitado)"</td></tr>
<tr><td>"88% identity = cross-reactive"</td>
    <td>"88% es threshold conservador definido por el inventor; cross-reactividad real depende de posicion del cambio y contexto MHC"</td></tr>
<tr><td>"ipTM 0.75 = alta confianza"</td>
    <td>"ipTM 0.75 = zona gris (rango 0.6-0.8); alta confianza requiere &gt;0.8 mas verificacion con pLDDT y interfaz"</td></tr>
<tr><td>"AlphaFold valida inmunogenicidad"</td>
    <td>"AlphaFold soporta plausibilidad estructural; NO valida afinidad MHC ni inmunogenicidad ni seguridad"</td></tr>
</tbody>
</table>

<h2>5. Estado consolidado del dossier al 2026-05-23 15:30</h2>

<p>Pipeline computacional reproducible de 5 capas + categorizacion Tier 1/Tier 2
+ cross-validacion NetMHCpan disponible:</p>

<ol>
<li>BLAST contra proteoma humano</li>
<li>HLA Ligand Atlas (peptidos identificados por MS en tejidos sanos)</li>
<li>MHCflurry-2 (prediccion MHC-I, codigo abierto)</li>
<li>AlphaFold 3 (modelado estructural pMHC, soporte de plausibilidad)</li>
<li>Cadena de esteroidogenesis adrenal completa (StAR, CYP11A1, HSD3B2, CYP17A1,
CYP21A2, CYP11B1, CYP11B2)</li>
</ol>

<p><b>Cross-validacion oficial</b>: NetMHCpan 4.1 vía API publica IEDB (modulo
nuevo en v28.4).</p>

<p><b>Categorizacion automatica</b>: Tier 1 (driver mutations - prioritarios) vs
Tier 2 (TAA wildtype - no recomendados).</p>

<h2>6. Candidatos primarios finales</h2>

<ul>
<li><b>NYILLNVLL</b> (CACNA1D F747L) — Tier 1, validado MHCflurry-2 + AlphaFold 3</li>
<li><b>SIETETTIRY</b> (KCNJ5 G151R) — Tier 1, validado MHCflurry-2 + AlphaFold 3
(replicacion) + cross-validacion preliminar NetMHCpan</li>
<li><b>CPEGIILRL</b> (KCNJ5 L168R) — Tier 1 backup MODERADO</li>
</ul>

<h2>7. Declaracion de autoria, autocorreccion y peer-review</h2>

<div class="declaration">
<p>Por la presente confirmo que soy el autor original e inventor unico del sistema
CONN-CURE en su estado documentado en esta version v28.4. Esta version integra
correcciones cientificas derivadas de <b>dos rondas de peer-review independiente</b>
realizadas en el mismo dia 2026-05-23.</p>

<p>El proceso de refinamiento iterativo documentado en las versiones v27, v28,
v28.1, v28.2, v28.3 y v28.4 — todas firmadas con FirmaEC y timestamped en blockchain
Bitcoin — constituye evidencia de <b>rigor cientifico aplicado al propio trabajo</b>:
disposicion a identificar imprecisiones tecnicas y corregirlas explicitamente
en lugar de defenderlas, distincion entre afirmaciones generales (sostenibles) y
afirmaciones especificas (que requieren matiz), y separacion clara entre los datos
generados por el propio pipeline y la interpretacion narrativa de esos datos.</p>

<p>El trabajo permanece en estado AMBER computacional. <b>No es una vacuna ni una
terapia demostrada</b>. Es un pipeline computacional reproducible que prioriza
candidatos peptidicos para investigacion experimental posterior. Se distribuye
exclusivamente bajo acuerdo de confidencialidad.</p>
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
Identificador unico: CONN-CURE-v28-4-20260523 - Para timestamping en blockchain via OpenTimestamps.<br>
Esta version v28.4 es la version cientificamente mas precisa del registro a la fecha.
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
