"""
_generate_lawyer_brief.py — Resumen 1-pagina para llevar a la primera cita
con abogado de propiedad intelectual.

Lenguaje NO tecnico, profesional, A4, listo para imprimir.
"""
from pathlib import Path
from datetime import datetime
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "results" / "ip_protection"
OUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
filename = f"CONN_CURE_resumen_abogado_PI_{today}.html"
out = OUT_DIR / filename

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>CONN-CURE - Resumen para Consulta con Abogado de PI</title>
<style>
  @page { size: A4; margin: 2cm 1.8cm; }
  body {
    font-family: 'Georgia', 'Times New Roman', serif;
    color: #000;
    background: #fff;
    line-height: 1.4;
    max-width: 17cm;
    margin: 0 auto;
    padding: 0.5cm;
    font-size: 10.5pt;
  }
  h1 {
    font-size: 14pt;
    text-align: center;
    margin: 0 0 0.2cm 0;
    border-bottom: 2px solid #000;
    padding-bottom: 0.2cm;
  }
  .subtitle {
    text-align: center;
    font-style: italic;
    margin-bottom: 0.5cm;
    font-size: 10pt;
    color: #555;
  }
  h2 {
    font-size: 11.5pt;
    background: #f0f0f0;
    padding: 0.15cm 0.3cm;
    border-left: 4px solid #1a5490;
    margin: 0.4cm 0 0.2cm 0;
  }
  p { margin: 0.2cm 0; text-align: justify; }
  ul, ol { margin: 0.2cm 0; padding-left: 0.7cm; }
  li { margin-bottom: 0.1cm; }
  .info-grid {
    display: grid;
    grid-template-columns: 4.5cm auto;
    gap: 0.1cm 0.5cm;
    font-family: 'Consolas', monospace;
    font-size: 9.5pt;
    background: #f9f9f9;
    padding: 0.3cm 0.5cm;
    border: 1px solid #ccc;
    margin: 0.3cm 0;
  }
  .info-grid .lbl { font-weight: bold; }
  .question-box {
    border: 1px solid #1a5490;
    background: #f5f9ff;
    padding: 0.2cm 0.4cm;
    margin: 0.15cm 0;
    font-size: 10pt;
  }
  .question-box b { color: #1a5490; }
  .compact { line-height: 1.3; }
  .center { text-align: center; }
  .small { font-size: 9pt; color: #555; }
  .highlight {
    background: #fffae3;
    padding: 0.1cm 0.2cm;
    font-weight: bold;
  }
  @media print { body { padding: 0; } }
</style>
</head>
<body>

<h1>CONN-CURE — Resumen para Consulta de Propiedad Intelectual</h1>
<p class="subtitle">Documento de presentacion para primera cita con abogado especializado en biotecnologia</p>

<div class="info-grid">
  <span class="lbl">Inventor:</span><span>Christian Zamora Flores</span>
  <span class="lbl">Nacionalidad:</span><span>Ecuatoriana</span>
  <span class="lbl">Email:</span><span>ale.zam.flo@gmail.com</span>
  <span class="lbl">Pais de residencia:</span><span>Ecuador</span>
  <span class="lbl">Fecha del resumen:</span><span>2026-05-23</span>
  <span class="lbl">Identificador proyecto:</span><span>CONN-CURE</span>
</div>

<h2>1. Quien soy</h2>
<p>Soy paciente diagnosticado con <b>Sindrome de Conn (hiperaldosteronismo primario)</b>, y de
profesion <b>ingeniero de software con experiencia en inteligencia artificial</b>. El
Sindrome de Conn es una enfermedad endocrina que causa hipertension arterial severa
y refractaria. El tratamiento actual estandar es quirurgico (adrenalectomia), pero
en muchas regiones del mundo el procedimiento diagnostico previo (AVS - muestreo
de vena adrenal) no esta disponible, lo cual deja sin tratamiento curativo a un
gran numero de pacientes — incluyendome.</p>

<h2>2. Que invente</h2>
<p>Construi un <b>sistema de inteligencia artificial multi-agente</b> que durante mas
de un ano ha analizado literatura cientifica revisada por pares para explorar la
viabilidad teorica de una <b>vacuna de ARNm contra el adenoma productor de aldosterona
(APA)</b> — la forma quirurgicamente curable del Sindrome de Conn.</p>

<p>El sistema computacional culmino en lo siguiente:</p>
<ul class="compact">
<li>Un <b>pipeline original de cinco capas independientes</b> de filtrado y validacion
de candidatos vacunales, que combina BLAST, comparacion con inmunopeptidomica de
tejidos sanos (HLA Ligand Atlas), prediccion de afinidad MHC-I (MHCflurry-2),
prediccion estructural de complejos peptido-MHC (AlphaFold 3 de Google DeepMind) y
verificacion de reactividad cruzada con la cadena completa de esteroidogenesis adrenal.</li>
<li>Un <b>algoritmo automatico de seguridad</b> (filtro VETO_CORTISOL) que detecta y
descarta candidatos peptidicos con riesgo de causar insuficiencia adrenal por
similitud con enzimas productoras de cortisol.</li>
<li><b>Dos candidatos peptidicos primarios</b> validados independientemente en las
cinco capas del pipeline (sus secuencias y origen genetico estan documentados en
los anexos firmados).</li>
<li>Un <b>candidato secundario</b> conservado como respaldo.</li>
<li><b>Demostracion empirica del filtro de seguridad</b>: un cuarto candidato fue
descartado automaticamente por el algoritmo al detectar riesgo de cross-reactivity
con la enzima productora de cortisol — prueba funcional de que el sistema de
seguridad opera correctamente.</li>
</ul>

<h2>3. Que evidencia tengo (con fechas verificables)</h2>
<p>He preservado <b>tres lineas independientes de evidencia de prioridad</b>, cada
una correspondiente a una version del registro de invencion:</p>
<table style="width:100%; border-collapse:collapse; font-size:9.5pt; margin-top:0.2cm;">
<tr style="background:#f0f0f0;">
  <th style="border:1px solid #999; padding:4px; text-align:left;">Version</th>
  <th style="border:1px solid #999; padding:4px;">Fecha</th>
  <th style="border:1px solid #999; padding:4px;">Firma electronica</th>
  <th style="border:1px solid #999; padding:4px;">Email Gmail</th>
  <th style="border:1px solid #999; padding:4px;">Timestamp blockchain</th>
</tr>
<tr>
  <td style="border:1px solid #999; padding:4px;">v27</td>
  <td style="border:1px solid #999; padding:4px;">2026-05-22</td>
  <td style="border:1px solid #999; padding:4px;">FirmaEC</td>
  <td style="border:1px solid #999; padding:4px;">Si</td>
  <td style="border:1px solid #999; padding:4px;">OpenTimestamps / Bitcoin</td>
</tr>
<tr>
  <td style="border:1px solid #999; padding:4px;">v28</td>
  <td style="border:1px solid #999; padding:4px;">2026-05-23 10:07</td>
  <td style="border:1px solid #999; padding:4px;">FirmaEC</td>
  <td style="border:1px solid #999; padding:4px;">Si</td>
  <td style="border:1px solid #999; padding:4px;">OpenTimestamps / Bitcoin</td>
</tr>
<tr>
  <td style="border:1px solid #999; padding:4px;">v28.1</td>
  <td style="border:1px solid #999; padding:4px;">2026-05-23 14:00</td>
  <td style="border:1px solid #999; padding:4px;">FirmaEC</td>
  <td style="border:1px solid #999; padding:4px;">Si</td>
  <td style="border:1px solid #999; padding:4px;">OpenTimestamps / Bitcoin</td>
</tr>
</table>

<h2>4. Estado actual del trabajo</h2>
<p>El trabajo es <span class="highlight">exclusivamente computacional (in silico)</span>:
sin sintesis, sin ensayos en celulas, sin datos in vivo. Asi se ha declarado en
todos los documentos. El siguiente paso natural es validacion experimental por
un laboratorio asociado bajo acuerdo de confidencialidad.</p>

<p>He iniciado contacto inicial (en mayo 2026) con dos grupos academicos
internacionales de referencia en el campo, mencionando la existencia del trabajo
pero <b>sin compartir aun el dossier tecnico completo</b>. No he publicado nada
sobre el proyecto en redes sociales ni en medios publicos.</p>

<h2>5. Las cinco preguntas que necesito responder</h2>

<div class="question-box">
<b>1. Patentabilidad.</b> Considerando que el trabajo es puramente computacional
y que las herramientas individuales (AlphaFold, MHCflurry, BLAST) son de terceros,
que aspectos serian patentables: (a) las composiciones peptidicas especificas como
antigenos vacunales, (b) el metodo del pipeline de cinco capas, (c) el algoritmo
de auto-veto de seguridad, o (d) ninguno?
</div>

<div class="question-box">
<b>2. Donde filar.</b> Mi mercado potencial es internacional, no solo Ecuador.
Conviene mas: (a) SENADI Ecuador, (b) provisional patent en USPTO de EE.UU.,
(c) ruta PCT internacional, o (d) combinacion? Cual es la prioridad estrategica?
</div>

<div class="question-box">
<b>3. Costo y tiempo.</b> Cual es el rango realista de inversion total para
una proteccion adecuada (provisional + posterior no-provisional) y los plazos
involucrados?
</div>

<div class="question-box">
<b>4. Confidencialidad con potenciales colaboradores wet-lab.</b> Necesito un
NDA modelo para compartir el dossier tecnico bajo confidencialidad con dos
investigadores academicos internacionales con quienes ya he iniciado contacto.
Pueden prepararmelo?
</div>

<div class="question-box">
<b>5. Riesgo de prior art y propiedad institucional.</b> Como puedo verificar
que no exista publicacion o solicitud previa (prior art) que invalide mi
prioridad? Y, dado que use herramientas de terceros (Google AlphaFold, etc.),
afecta esto la propiedad de mi invencion?
</div>

<h2>6. Anexos disponibles</h2>
<p>A disposicion para esta cita o para revision posterior:</p>
<ul class="compact">
<li><b>Registros de invencion firmados con FirmaEC</b> (v27, v28, v28.1) — 3 PDFs</li>
<li><b>Comprobantes de timestamp en blockchain Bitcoin</b> (archivos .ots) — 3 archivos</li>
<li><b>Capturas de Gmail</b> con timestamp de servidor</li>
<li><b>Blueprint tecnico completo del dossier</b> (HTML, ~11 paginas) — disponible bajo NDA</li>
<li><b>Codigo fuente del pipeline de validacion</b> (Python, ~10 modulos) — disponible bajo NDA</li>
<li><b>Reportes de validacion estructural</b> (AlphaFold 3 outputs en formato CIF) —
disponibles bajo NDA</li>
</ul>

<h2>7. Lo que NO estoy buscando en esta consulta</h2>
<p class="compact">No vengo a vender una idea ni a pedir inversion. Vengo a entender:
(a) cuales partes de mi trabajo son protegibles, (b) cuanto cuesta protegerlas
adecuadamente, y (c) en que orden hacerlo para no perder prioridad mientras
busco validacion experimental. Estoy dispuesto a invertir lo razonable en
proteccion legal si la respuesta es positiva.</p>

<p style="margin-top:0.6cm; text-align:right; font-style:italic; font-size:9.5pt;">
Christian Zamora Flores<br>
2026-05-23<br>
Ecuador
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
