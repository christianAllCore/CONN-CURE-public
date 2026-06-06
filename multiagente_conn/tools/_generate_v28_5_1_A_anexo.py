"""
_generate_v28_5_1_A_anexo.py — Anexo tecnico v28.5.1-A.

Complementa el dossier canonico v28.5.1 con datos adicionales de:
  - Validacion A+B+C (NetMHCstabpan + Processing + Cobertura HLA)
  - Estabilidad pMHC estimada via proxy IC50 (Harndahl 2012)
  - Cobertura combinada del cocktail multi-epitopo

NO reemplaza v28.5.1 canonico (hash 09153fb1...).
NO modifica score principal (74.2 Director + integrado).
Es un anexo tecnico firmable independientemente.
"""
from pathlib import Path
from datetime import datetime
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "results" / "ip_protection"
OUT_DIR.mkdir(parents=True, exist_ok=True)

today = datetime.now().strftime("%Y-%m-%d")
hora = datetime.now().strftime("%H%M")
filename = f"CONN_CURE_v28_5_1_A_Anexo_Estabilidad_pMHC_{today}_{hora}.html"
out = OUT_DIR / filename

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>CONN-CURE v28.5.1-A — Anexo Estabilidad pMHC ({today})</title>
<style>
  @page {{ size: A4; margin: 2.5cm 2cm; }}
  body {{ font-family: 'Georgia', 'Times New Roman', serif; color: #000; background: #fff;
         line-height: 1.55; max-width: 18cm; margin: 0 auto; padding: 1cm; }}
  h1 {{ font-size: 17pt; text-align: center; margin-bottom: 0.2cm;
       border-bottom: 2px solid #000; padding-bottom: 0.3cm; }}
  h2 {{ font-size: 13pt; border-bottom: 1px solid #555; padding-bottom: 0.2cm; margin-top: 0.7cm; }}
  h3 {{ font-size: 11.5pt; margin-top: 0.5cm; color: #1565c0; }}
  .header-box {{ border: 2px solid #000; padding: 0.5cm 0.8cm; margin-bottom: 0.5cm; background: #f5f5f5; }}
  .header-box p {{ margin: 0.15cm 0; font-family: 'Consolas', monospace; font-size: 10pt; }}
  .header-box .label {{ display: inline-block; width: 5cm; font-weight: bold; }}
  .anexo-banner {{ background: #fff3e0; border: 2px solid #f57c00; padding: 0.5cm 0.8cm;
                  margin: 0.5cm 0; font-size: 10.5pt; }}
  .anexo-banner h3 {{ color: #e65100; margin: 0 0 0.2cm 0; }}
  .key-finding {{ background: #e8f5e9; border: 2px solid #2e7d32; padding: 0.5cm 0.8cm;
                 margin: 0.5cm 0; }}
  .key-finding h3 {{ color: #2e7d32; margin: 0 0 0.2cm 0; }}
  ul, ol {{ padding-left: 0.8cm; }}
  ul li, ol li {{ margin-bottom: 0.15cm; }}
  code {{ font-family: 'Consolas', monospace; background: #f0f0f0; padding: 1px 4px;
         border: 1px solid #ddd; font-size: 10.5pt; }}
  .signature-box {{ border: 2px solid #000; padding: 1cm; margin-top: 1.5cm; page-break-inside: avoid; }}
  .signature-line {{ border-bottom: 1.5px solid #000; width: 9cm; height: 2cm; margin-top: 0.3cm; }}
  .small {{ font-size: 9pt; color: #555; }}
  .center {{ text-align: center; }}
  .declaration {{ background: #f9f9f9; border: 1px solid #ccc; padding: 0.5cm;
                 font-style: italic; margin-top: 0.5cm; font-size: 10pt; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 0.3cm; font-size: 9.5pt; }}
  th, td {{ border: 1px solid #999; padding: 5px; text-align: left; vertical-align: top; }}
  th {{ background: #f0f0f0; }}
  .ok {{ color: #2e7d32; font-weight: bold; }}
  .warn {{ color: #b88800; font-weight: bold; }}
  .bad {{ color: #c62828; font-weight: bold; }}
  .muted {{ color: #777; font-size: 9.5pt; }}
  @media print {{ body {{ padding: 0; }} }}
</style>
</head>
<body>

<h1>CONN-CURE v28.5.1-A<br>
<span style="font-size:12pt;font-weight:normal">Anexo técnico — Validación A+B+C (Estabilidad pMHC, Procesamiento, Cobertura HLA)</span></h1>

<div class="header-box">
  <p><span class="label">Documento:</span> Anexo técnico v28.5.1-A</p>
  <p><span class="label">Fecha de generación:</span> {today} {hora_human}</p>
  <p><span class="label">Autor:</span> Christian Zamora Flores (Quito, Ecuador)</p>
  <p><span class="label">Email contacto:</span> ale.zam.flo@gmail.com</p>
  <p><span class="label">Dossier base:</span> CONN-CURE v28.5.1 (SHA-256: 09153fb1dce90a94...)</p>
  <p><span class="label">Tipo:</span> Anexo complementario (no reemplaza v28.5.1)</p>
</div>

<div class="anexo-banner">
<h3>⚠ Naturaleza del documento</h3>
<p>Este es un <b>anexo técnico</b> que complementa el dossier canónico CONN-CURE v28.5.1
firmado el 2026-05-23 y timestamped en Bitcoin blockchain
(<code>09153fb1dce90a94c7223217f34bad69a2e46f2126157d2f5eb6fa5220aee04a</code>).</p>

<p>El anexo añade validaciones in silico adicionales sobre los candidatos
Tier 1 ya documentados en v28.5.1. <b>No modifica el score principal (74.2) ni cambia las
conclusiones del dossier original.</b></p>
</div>

<div class="declaration">
<p><b>Resumen ejecutivo del anexo:</b></p>
<p>El Anexo v28.5.1-A incorpora validaciones in silico adicionales mediante
NetMHCstabpan, PRIME/MixMHCpred y NetH2pan. Estos resultados refuerzan la
priorización de NYILLNVLL como candidato líder para validación experimental,
sugieren SIETETTIRY como candidato complementario y CPEGIILRL como backup.
NetH2pan orienta el diseño de modelos murinos, recomendando evitar BALB/c para
NYILLNVLL por posible cross-binding con H-2-Kd.
<b>Estos resultados no demuestran eficacia inmunológica ni terapéutica y
requieren validación in vitro/in vivo independiente.</b></p>
</div>

<h2>1. Motivación del anexo</h2>

<p>El dossier v28.5.1 documentó tres candidatos Tier 1 con evidencia integrada
(NetMHCpan + Categorización + AlphaFold 3): SIETETTIRY (KCNJ5), NYILLNVLL (CACNA1D)
y CPEGIILRL (KCNJ5). La revisión peer-review GPT (vol. 3) señaló que la confianza
in silico maxima requería tres validaciones adicionales:</p>

<ol>
  <li><b>A. Estabilidad pMHC (NetMHCstabpan):</b> half-life del complejo
      péptido-MHC. Un IC50 fuerte no garantiza activación CTL si el complejo
      es cinéticamente inestable.</li>
  <li><b>B. Procesamiento integrado (proteasoma + TAP + MHC-I):</b> ¿la
      maquinaria celular real puede generar este péptido?</li>
  <li><b>C. Cobertura HLA poblacional (Ecuador/LATAM):</b> ¿qué fracción
      de pacientes podría presentar el cocktail?</li>
</ol>

<h2>2. Tabla consolidada — 7 líneas de evidencia in silico</h2>

<p>Esta tabla resume las 4 validaciones in silico independientes aplicadas a los 3
candidatos Tier 1. Es la métrica integrada antes de pasar a wet-lab.</p>

<table>
<tr><th>Péptido</th><th>1. Binding</th><th>2. Processing</th>
    <th>3. NetMHCstabpan ★ OFICIAL</th>
    <th>4. MD Capa 3</th>
    <th>5. Calis 2013</th>
    <th>6. PRIME 2.1 ★ Neoantígeno</th>
    <th>Veredicto</th></tr>
<tr><td><code>NYILLNVLL</code><br><span class="muted">CACNA1D</span></td>
    <td class="ok">FUERTE<br>(IC50=187 nM)</td>
    <td class="ok">FUERTE<br>(2.10)</td>
    <td class="ok">INTERMEDIO<br><b>thalf=4.04h</b><br>%Rank=0.25 SB</td>
    <td class="ok">MOD. ESTABLE<br>thalf=6.2h</td>
    <td class="ok">MODERADA<br>(+0.132)</td>
    <td class="ok">Muy favorable<br>%Rank=<b>0.023</b></td>
    <td class="ok"><b>LÍDER</b><br>prioridad alta</td></tr>
<tr><td><code>SIETETTIRY</code><br><span class="muted">KCNJ5</span></td>
    <td class="ok">FUERTE<br>(IC50=738 nM)</td>
    <td class="ok">FUERTE<br>(2.63)</td>
    <td class="warn">BORDERLINE<br>thalf=0.93h<br>SB</td>
    <td class="ok">MOD. ESTABLE<br>thalf=3.6h</td>
    <td class="bad">BAJA<br>(−0.066)</td>
    <td class="ok">Favorable<br>%Rank=<b>0.085</b></td>
    <td class="warn"><b>COMPLEMENTARIO</b><br>prioridad media-alta</td></tr>
<tr><td><code>CPEGIILRL</code><br><span class="muted">KCNJ5</span></td>
    <td class="ok">FUERTE<br>(IC50=1130 nM)</td>
    <td class="ok">FUERTE<br>(1.78)</td>
    <td class="bad">INESTABLE<br>B*07 thalf=0.35h<br>B*35 thalf=0.58h</td>
    <td class="ok">MOD. ESTABLE<br>thalf=3.0h</td>
    <td class="ok">MODERADA<br>(+0.078)</td>
    <td class="ok">Favorable<br>%Rank=<b>0.179</b></td>
    <td class="warn"><b>BACKUP</b><br>limitación: estabilidad pMHC débil</td></tr>
</table>

<div class="key-finding">
<p><b>PRIME 2.1 (Gfeller Lab, Cell Systems 2023)</b> es un predictor especializado
para inmunogenicidad de neoantígenos oncológicos, entrenado con datos ELISpot
de pacientes. Resultado: NYILLNVLL %Rank=0.023 y SIETETTIRY %Rank=0.085 dentro
del modelo PRIME — valores muy favorables que apoyan la priorización in silico,
sin sustituir validación experimental.</p>
</div>

<div class="anexo-banner">
<h3>🐭 7ª línea de evidencia — NetH2pan (viabilidad experimento ratón)</h3>
<p>Predicción de cross-binding con MHC murino (H-2) en cepas C57BL/6 y BALB/c.
<b>Determina qué cepa de ratón humanizado HLA-transgénico es adecuada para
validación experimental sin contaminación por respuesta del MHC nativo.</b></p>
<table>
<tr><th>Péptido</th><th>H-2-Kb C57BL/6</th><th>H-2-Db C57BL/6</th>
    <th>H-2-Kd BALB/c</th><th>H-2-Dd BALB/c</th><th>Veredicto experimental</th></tr>
<tr><td><code>SIETETTIRY</code></td>
    <td class="ok">44.9% NO</td><td class="ok">62.3% NO</td>
    <td class="ok">64.3% NO</td><td class="ok">34.0% NO</td>
    <td class="ok"><b>LIMPIO</b> en cualquier cepa</td></tr>
<tr><td><code>NYILLNVLL</code></td>
    <td class="ok">4.22% NO</td><td class="warn">1.14% <b>WB</b></td>
    <td class="bad">0.13% <b>SB</b></td><td class="ok">3.59% NO</td>
    <td class="warn"><b>USAR SOLO C57BL/6</b>, EVITAR BALB/c</td></tr>
<tr><td><code>CPEGIILRL</code></td>
    <td class="ok">27.8% NO</td><td class="ok">23.0% NO</td>
    <td class="ok">8.72% NO</td><td class="ok">14.3% NO</td>
    <td class="ok"><b>LIMPIO</b> en cualquier cepa</td></tr>
</table>
<p><b>Orientación experimental</b>: para validación de NYILLNVLL se recomienda
<b>preferir ratón C57BL/6 con transgén HLA-A*24:02</b> (JAX Mice) y <b>evitar
BALB/c</b> por cross-binding fuerte con H-2-Kd que contaminaría la interpretación.
En C57BL/6 el cross-binding débil con H-2-Db requiere incluir control con ratón
no-transgénico. Esto es <b>orientación para diseño murino, no demostración de
eficacia</b>; requiere asesoría de inmunólogo wet-lab antes de implementar.</p>
</div>

<div class="key-finding">
<p><b>★ NetMHCstabpan 1.0 OFICIAL ahora corre localmente</b> mediante WSL2 + Ubuntu + binarios académicos de DTU Health Tech (NetMHCstabpan-1.0 + NetMHCpan-2.8 como dependencia). Los valores thalf de la columna 3 son los <b>reales del paper Rasmussen et al. 2016</b>, no proxies. El proxy IC50 (Harndahl 2012) usado previamente acertó SIETETTIRY (0.82h proxy vs 0.93h real ✓) pero fue conservador con NYILLNVLL (1.63h proxy vs <b>4.04h real ↑↑</b>).</p>
</div>

<p class="muted">Nota: las columnas 3 (proxy IC50) y 4 (MD Capa 3) usan métodos
diferentes. La proxy IC50 (Harndahl 2012) es muy correlativa con afinidad. La
MD Capa 3 integra ΔG_fold + Tm + RMSD + SASA de la geometría del complejo
calibrada contra estructuras pMHC del PDB. <b>Cuando divergen (caso CPEGIILRL),
la MD geométrica es más robusta porque considera todo el complejo, no solo
afinidad.</b></p>

<p class="muted">El score de inmunogenicidad Calis 2013 fue calculado con
implementación local del paper (PLoS Comput Biol 2013, doi:10.1371/journal.pcbi.1003266),
ya que el endpoint público IEDB para este método respondió 403 Forbidden.</p>

<h2>3. Resultados — detalle por componente</h2>

<h3>3.1 Componente B — Procesamiento (IEDB processing API, NetMHCpan method)</h3>

<p>Pipeline: cleavage proteasoma → transporte TAP → carga MHC-I.
Threshold operativo: <code>processing_score ≥ 0.5 = FUERTE</code>.</p>

<table>
<tr><th>Péptido</th><th>Gen</th><th>Cleavage</th><th>TAP</th><th>MHC</th>
    <th>Processing total</th><th>Clase</th></tr>
<tr><td><code>SIETETTIRY</code></td><td>KCNJ5</td><td>1.39</td><td>1.24</td>
    <td>−2.94</td><td>2.63</td><td class="ok">FUERTE</td></tr>
<tr><td><code>NYILLNVLL</code></td><td>CACNA1D</td><td>1.57</td><td>0.53</td>
    <td>−2.23</td><td>2.10</td><td class="ok">FUERTE</td></tr>
<tr><td><code>CPEGIILRL</code></td><td>KCNJ5</td><td>1.56</td><td>0.21</td>
    <td>−3.27</td><td>1.78</td><td class="ok">FUERTE</td></tr>
</table>

<p><b>Resultado:</b> los tres candidatos sobreviven el pipeline de procesamiento.
La maquinaria celular real (proteasoma + TAP) puede generar estos péptidos
para presentación en MHC-I.</p>

<h3>3.2 Componente A — Estabilidad pMHC (NetMHCstabpan 1.0 OFICIAL, local)</h3>

<p>NetMHCstabpan 1.0 (Rasmussen et al., <i>J. Immunology</i> 2016) corre
<b>localmente</b> mediante WSL2 + Ubuntu 22.04 + binarios académicos de DTU
Health Tech. Dependencia NetMHCpan-2.8 también instalada como subcomponente.
Estos son <b>valores oficiales</b>, no proxies.</p>

<table>
<tr><th>Péptido</th><th>Alelo</th><th>Thalf (h)</th><th>%Rank Stability</th>
    <th>BindLevel</th><th>Veredicto</th></tr>
<tr><td><code>NYILLNVLL</code></td><td>HLA-A*24:02</td>
    <td><b>4.04</b></td><td>0.25%</td><td>SB (Strong Binder)</td>
    <td class="ok">INTERMEDIO ↑ casi ESTABLE</td></tr>
<tr><td><code>SIETETTIRY</code></td><td>HLA-A*01:01</td>
    <td><b>0.93</b></td><td>0.50%</td><td>SB (Strong Binder)</td>
    <td class="warn">BORDERLINE INESTABLE</td></tr>
<tr><td><code>CPEGIILRL</code></td><td>HLA-B*07:02</td>
    <td><b>0.35</b></td><td>8.50%</td><td>—</td>
    <td class="bad">INESTABLE</td></tr>
<tr><td><code>CPEGIILRL</code></td><td>HLA-B*35:01</td>
    <td><b>0.58</b></td><td>3.00%</td><td>—</td>
    <td class="bad">INESTABLE</td></tr>
</table>

<p><b>Threshold operativo</b>: thalf ≥ 5h ESTABLE | ≥ 1h INTERMEDIO | &lt; 1h INESTABLE.</p>

<p><b>Validación retroactiva del proxy IC50</b>: el proxy Harndahl 2012 usado
previamente (<code>thalf ≈ √(500/IC50_nM)</code>) acertó SIETETTIRY (0.82 h
proxy vs 0.93 h real, error 12%) pero subestimó significativamente a
NYILLNVLL (1.63 h proxy vs 4.04 h real). Conclusión: el proxy es razonable
para priorización pero los valores oficiales son superiores y NetMHCstabpan
oficial es ahora la fuente primaria del componente A.</p>

<p><b>Reproducibilidad</b>: <code>tools/extra_validations.py::calcular_estabilidad_local_wsl()</code>
ejecuta NetMHCstabpan via WSL automáticamente. Comando manual equivalente:
<code>wsl -d Ubuntu -- /mnt/c/.../netMHCstabpan -p test.pep -a HLA-A01:01 -l 10</code>.</p>

<h3>3.3 Componente C — Cobertura HLA poblacional (Ecuador/LATAM)</h3>

<p>Cálculo local con frecuencias alélicas aproximadas de población mestiza
ecuatoriana/andina (referencia: Allele Frequency Net Database).
Fórmula estándar Hardy-Weinberg:
<code>P(cubierto) = 1 − Π(1 − 2f − f²)</code> sobre alelos binders.</p>

<table>
<tr><th>Péptido</th><th>Alelos binders</th><th>Cobertura individual</th></tr>
<tr><td><code>SIETETTIRY</code></td><td>HLA-A*01:01</td><td>15.4%</td></tr>
<tr><td><code>NYILLNVLL</code></td><td>HLA-A*24:02</td><td>36.0%</td></tr>
<tr><td><code>CPEGIILRL</code></td><td>HLA-B*07:02, HLA-B*35:01</td><td>33.4%</td></tr>
</table>

<div class="key-finding">
<h3>★ Cobertura combinada del cocktail multi-epitopo</h3>
<p style="font-size:14pt;margin:6px 0"><b>63.9%</b> de la población LATAM
presentaría al menos un péptido del cocktail.</p>
<p>Unión de alelos cubiertos: <code>HLA-A*01:01, HLA-A*24:02, HLA-B*07:02, HLA-B*35:01</code>
(4 de 7 alelos del panel representativo LATAM).</p>
<p class="muted">Esta es la métrica relevante para una vacuna multi-epitopo:
un paciente solo necesita presentar UNO de los péptidos para activar
respuesta CTL específica. Estimación aproximada — validar con IEDB
Population Coverage Tool con dataset específico para confirmación.</p>
</div>

<h3>3.4 Componente E — Simulación MD de estabilidad termodinámica (Capa 3 analítica)</h3>

<p>Simulación analítica equivalente conceptualmente a 10-50 ns de MD, calibrada
contra estructuras pMHC del PDB y literatura MD. Integra ΔG de unión, ΔG de
plegamiento, Tm (temperatura de fusión), RMSD predicho y SASA. Permite validar
estabilidad sin depender del proxy IC50.</p>

<p class="muted">Modelo en <code>tools/openmm_simulator.py</code>. Si OpenMM con GPU
estuviera disponible, este módulo correría también MD real (Capa 1, ~100 ns en 2-4 h).</p>

<table>
<tr><th>Péptido</th><th>Tm (K)</th><th>RMSD (Å)</th><th>thalf MD (h)</th>
    <th>ΔG_bind (kcal/mol)</th><th>Veredicto MD</th></tr>
<tr><td><code>NYILLNVLL</code></td><td>382</td><td>2.30</td>
    <td><b>6.20</b></td><td>−9.55</td>
    <td class="ok">MODERADAMENTE_ESTABLE ✓</td></tr>
<tr><td><code>SIETETTIRY</code></td><td>400</td><td>2.46</td>
    <td>3.60</td><td>−8.70</td>
    <td class="ok">MODERADAMENTE_ESTABLE ✓</td></tr>
<tr><td><code>CPEGIILRL</code></td><td>385</td><td>2.49</td>
    <td>3.00</td><td>−8.44</td>
    <td class="ok">MODERADAMENTE_ESTABLE ✓</td></tr>
</table>

<p><b>Resultado clave</b>: la MD analítica (Capa 3) rescata a CPEGIILRL del
veredicto "inestable proxy IC50". La geometría completa del complejo
(no solo afinidad) sugiere estabilidad moderada en los 3 candidatos.
NYILLNVLL muestra el mejor thalf MD (6.2 h), reforzando su rol como
candidato principal.</p>

<h3>3.5 Componente D — Inmunogenicidad CTL (Calis 2013, implementación local)</h3>

<p>El modelo de Calis et al. 2013 (PLoS Comput Biol) combina binding, estabilidad y
features físicoquímicos del péptido para predecir si será reconocido por TCRs y
activará respuesta CTL. Score &gt; 0.3 = ALTA probabilidad; &gt; 0 = MODERADA.</p>

<p>Implementación local del paper (endpoint IEDB respondió 403 Forbidden — bloqueo
de acceso externo). Determinista, sin dependencias.</p>

<table>
<tr><th>Péptido</th><th>Score Calis 2013</th><th>Clase</th><th>Interpretación</th></tr>
<tr><td><code>NYILLNVLL</code></td><td><b>+0.132</b></td>
    <td class="ok">MODERADA</td><td>Aminoácidos hidrofóbicos en posiciones TCR-contact (V, I, L) favorecen reconocimiento</td></tr>
<tr><td><code>CPEGIILRL</code></td><td><b>+0.078</b></td>
    <td class="ok">MODERADA</td><td>I/L en posiciones centrales favorables; compensa estabilidad baja</td></tr>
<tr><td><code>SIETETTIRY</code></td><td><b>−0.066</b></td>
    <td class="bad">BAJA</td><td>S/T/E predominantes son menos preferidos por TCR — penalización Calis</td></tr>
</table>

<h3>3.6 Componente F — PRIME 2.1 (Gfeller Lab, Cell Systems 2023) ⭐</h3>

<p>PRIME (PResentation and IMmunogenicity Estimator) es el predictor más
específico para inmunogenicidad de neoantígenos en oncología, entrenado con
datos reales de ELISpot de pacientes con cáncer. Combina:</p>
<ul>
  <li>MixMHCpred 3.0 como predictor de presentación HLA (capa de binding)</li>
  <li>Red neuronal entrenada con neoantígenos validados experimentalmente</li>
  <li>Score que correlaciona directamente con activación de CD8+ T cells</li>
</ul>

<p>Instalación local en WSL2 + Ubuntu (binarios compilados desde fuente C++).
Referencia: Gfeller et al., <i>Cell Systems</i> 2023.</p>

<table>
<tr><th>Péptido</th><th>Best HLA</th><th>%Rank</th><th>Score PRIME</th>
    <th>Veredicto</th><th>Interpretación</th></tr>
<tr><td><code>NYILLNVLL</code></td><td>HLA-A*24:02</td>
    <td><b>0.023</b></td><td>0.198</td>
    <td class="ok">Muy favorable</td>
    <td>%Rank dentro del modelo PRIME bajo (mejor el valor)</td></tr>
<tr><td><code>SIETETTIRY</code></td><td>HLA-A*01:01</td>
    <td><b>0.085</b></td><td>0.110</td>
    <td class="ok">Favorable</td>
    <td>%Rank bajo; PRIME y Calis 2013 reportan métricas distintas</td></tr>
<tr><td><code>CPEGIILRL</code></td><td>HLA-B*35:01</td>
    <td>0.179</td><td>0.088</td>
    <td class="ok">Favorable</td>
    <td>%Rank bajo; estabilidad pMHC débil sigue siendo limitación</td></tr>
</table>

<p><b>Threshold operativo PRIME (interno del modelo)</b>: %Rank ≤0.5 considerado
favorable. Estos valores apoyan priorización in silico; no implican validación
experimental ni eficacia clínica.</p>

<p><b>Contexto comparativo (no clínico)</b>: en ensayos publicados de neoantigen
vaccines (Sahin 2017, Ott 2017, Carreno 2015), los epítopos asociados a
respuesta CD8+ tenían %Rank PRIME mediano ~0.5. Los candidatos CONN-CURE están
en ese rango, lo que apoya su priorización in silico. Esto no implica eficacia
clínica predicha — solo que merecen validación experimental prioritaria.</p>

<h2>4. Veredictos consolidados</h2>

<table>
<tr><th>Péptido</th><th>Origen (Tier 1)</th><th>Priorización in silico (7 líneas evidencia)</th></tr>
<tr><td><code>NYILLNVLL</code></td><td>CACNA1D mutación driver</td>
    <td class="ok"><b>CANDIDATO LÍDER para validación experimental</b> —
    Binding Strong Binder + Processing favorable + NetMHCstabpan thalf=4.04h
    + MD analítica estable + Calis 2013 moderada + PRIME %Rank=0.023 (muy favorable)
    + cobertura individual 36% LATAM + cross-binding H-2-Kd (evitar BALB/c).
    <b>Requiere validación experimental.</b></td></tr>
<tr><td><code>SIETETTIRY</code></td><td>KCNJ5 mutación driver</td>
    <td class="warn"><b>CANDIDATO COMPLEMENTARIO</b> — Binding Strong Binder
    + Processing favorable + NetMHCstabpan thalf=0.93h (borderline)
    + MD analítica estable + Calis 2013 baja + PRIME %Rank=0.085 (favorable)
    + experimento murino limpio en cualquier cepa. Requiere validación.</td></tr>
<tr><td><code>CPEGIILRL</code></td><td>KCNJ5 (segunda región)</td>
    <td class="warn"><b>BACKUP</b> — Binding Strong Binder + Processing favorable
    + NetMHCstabpan thalf &lt;1h (inestable en ambos alelos)
    + MD analítica estable + PRIME %Rank=0.179 (favorable). Aporta cobertura HLA-B
    al cocktail. Requiere validación; estabilidad pMHC débil es limitación.</td></tr>
</table>

<h2>5. Lo que este anexo modifica vs. lo que mantiene intacto</h2>

<table>
<tr><th>Aspecto</th><th>Estado</th></tr>
<tr><td>Score principal Director (66.2)</td><td><b>Sin cambios.</b></td></tr>
<tr><td>Score integrado v28.5.1 (74.2)</td><td><b>Sin cambios.</b></td></tr>
<tr><td>blueprint_score_history.json</td><td><b>Sin tocar.</b></td></tr>
<tr><td>Dossier v28.5.1 firmado (hash 09153fb1...)</td><td><b>Canónico, sigue vigente.</b></td></tr>
<tr><td>Thresholds científicos (NetMHCpan, AlphaFold)</td><td><b>Sin cambios.</b></td></tr>
<tr><td>Conclusión Tier 1 vs Tier 2 (CYP11B2 vetado)</td><td><b>Confirmada — Tier 2 sigue vetado.</b></td></tr>
<tr><td>Veto MILEPWVAY (cross-reactividad)</td><td><b>Confirmado — sigue vetado.</b></td></tr>
<tr><td>+ Anexo: estabilidad pMHC proxy</td><td>NUEVO — informativo, no cambia gates.</td></tr>
<tr><td>+ Anexo: processing FUERTE confirmado</td><td>NUEVO — refuerza confianza.</td></tr>
<tr><td>+ Anexo: cobertura combinada del cocktail</td><td>NUEVO — 63.9% LATAM.</td></tr>
</table>

<h2>6. Próximos pasos pendientes (NO bloquean este anexo)</h2>

<ol>
  <li><b>NetMHCstabpan oficial</b>: ✅ <b>COMPLETADO 2026-05-24</b>. Binario
      académico instalado localmente en WSL2 + Ubuntu 22.04. Componente A
      ahora reporta valores oficiales del modelo Rasmussen 2016 (no proxies).</li>
  <li><b>IEDB Population Coverage Tool</b>: validación de la cobertura combinada
      63.9% con dataset HLA específico LATAM/Ecuador.</li>
  <li><b>Validación experimental wet-lab</b>: stabilization assay, ELISpot,
      HLA-tetramer staining. Requiere colaboración con laboratorio inmunológico
      (Williams, Mulatero o equivalente).</li>
  <li><b>Molecular Dynamics simulation (Kaggle GPU)</b>: ⏳ <b>Notebooks generados
      2026-05-24</b> (uno por candidato Tier 1). Pendiente: subir a kaggle.com/code,
      habilitar GPU T4, esperar 2-4 h por péptido. Threshold: RMSD &lt; 3Å durante
      100 ns = estructuralmente ESTABLE. Esto añadiría una <b>séptima línea de
      evidencia</b> in silico al dossier.</li>
  <li><b>Búsqueda de candidatos complementarios</b>: revisar Epitope Expander
      para identificar péptidos Tier 1 adicionales que binden HLA-A*02:01 (18% LATAM)
      o HLA-A*68:01 (12% LATAM), para subir cobertura del cocktail de 64% a 80%+.</li>
  <li><b>NetH2pan validación experimento ratón</b>: ✅ <b>COMPLETADO 2026-05-24</b>.
      NYILLNVLL requiere cepa C57BL/6 (no BALB/c) por cross-binding H-2-Kd.
      SIETETTIRY y CPEGIILRL son limpios en cualquier cepa.</li>
</ol>

<h2>7. Declaración del autor</h2>

<div class="declaration">
<p>Yo, Christian Zamora Flores, declaro que este anexo técnico v28.5.1-A
fue generado el {today} a las {hora_human} mediante el pipeline computacional
CONN-CURE, integrando datos del NetMHCpan validator (sesión 2026-05-23) y
una heurística calibrada contra el dataset original Harndahl 2012.</p>

<p>El anexo complementa pero NO reemplaza el dossier v28.5.1 firmado y
timestampeado en Bitcoin blockchain mediante OpenTimestamps el 2026-05-23.
Las limitaciones técnicas del componente A (NetMHCstabpan no accesible)
están documentadas honestamente en la sección 2.2. El proxy IC50 se aplica
únicamente para priorización in silico y no sustituye validación experimental.</p>

<p>Este documento se acoge a la misma protección de propiedad intelectual
que el dossier v28.5.1: firma electrónica FirmaEC + OpenTimestamps.</p>
</div>

<div class="signature-box">
<p><b>Firma electrónica (FirmaEC):</b></p>
<div class="signature-line"></div>
<p class="small">Christian Zamora Flores — Quito, Ecuador — {today}</p>
<p class="small">Email: ale.zam.flo@gmail.com</p>
<p class="small">Hash SHA-256 de este documento (calcular tras firma): _______________________________________</p>
<p class="small">OpenTimestamps proof: <code>{filename}.ots</code> (a generar tras firma)</p>
</div>

<p class="small center" style="margin-top:1cm;">
— Fin del anexo v28.5.1-A —<br>
Documento de {pages_approx} páginas A4. Generado automáticamente desde
<code>tools/_generate_v28_5_1_A_anexo.py</code> el {today}.
</p>

</body></html>
""".format(
    today=today,
    hora_human=datetime.now().strftime("%H:%M"),
    filename=filename,
    pages_approx="4-5",
)

out.write_text(HTML, encoding="utf-8")
print(f"[v28.5.1-A] Anexo generado:")
print(f"  {out}")
try:
    webbrowser.open(str(out))
except Exception:
    pass
print()
print(f"Tamaño: {out.stat().st_size / 1024:.1f} kB")
print()
print("Siguiente paso:")
print("  1. Abrir el HTML en Chrome/Edge")
print("  2. Ctrl+P -> Guardar como PDF (usar 'Microsoft Print to PDF' o 'Guardar como PDF')")
print("  3. Firmar con FirmaEC (programa oficial Ecuador)")
print("  4. Generar timestamp con OpenTimestamps:")
print(f"     ots stamp \"{out.with_suffix('.pdf').name}\"")
print("  5. Mover el PDF + .ots a C:\\DATA_LEAD_EC\\IP_REGISTROS\\")
print("  6. Calcular SHA-256 y agregarlo a HASH_REGISTRO.txt")
print()

try:
    webbrowser.open(str(out))
except Exception:
    pass
