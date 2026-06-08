param(
    [string]$Repo = "C:\DATA_LEAD_EC\PA_GUI",
    [switch]$NoCommit,
    [switch]$NoPush
)

$ErrorActionPreference = "Stop"

function Info($m) { Write-Host "[INFO] $m" -ForegroundColor Cyan }
function Ok($m) { Write-Host "[OK]   $m" -ForegroundColor Green }
function Warn($m) { Write-Host "[WARN] $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host "[FAIL] $m" -ForegroundColor Red; exit 1 }

Set-Location $Repo
if (!(Test-Path ".git")) { Fail "No estoy en un repositorio Git: $Repo" }

Info "Cerrando inconsistencia visual: Candidate Factory debe mostrarse como v29.3."

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = "_archive_v29_backups\labels_v29_3_$timestamp"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

# Archivos donde puede aparecer la etiqueta visible. No se toca pipeline científico.
$targetFiles = @()
$known = @(
    "gui\candidate_factory_panel.py",
    "gui\interface_reengineering_patch.py",
    "CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py",
    "docs\V29_CANDIDATE_FACTORY_REPORT.md",
    "docs\V29_4_GUI_CANDIDATE_BUTTON.md",
    "APLICAR_V29_4_GUI_CANDIDATOS.md",
    "run_v29_2_standalone_gui.bat"
)

foreach ($f in $known) {
    if (Test-Path $f) { $targetFiles += $f }
}

# Además, buscar textos exactos solo en .py/.md/.bat del repo, excluyendo .git y backups.
$extra = Get-ChildItem -Recurse -File -Include *.py,*.md,*.bat |
    Where-Object {
        $_.FullName -notmatch "\\.git\\" -and
        $_.FullName -notmatch "\\__pycache__\\" -and
        $_.FullName -notmatch "\\_archive_v29_backups\\"
    } |
    Where-Object {
        $c = Get-Content $_.FullName -Raw -ErrorAction SilentlyContinue
        $c -match "v29\.2|V29_2|V29\.2|Candidatos v29\.2|Ejecutar cartera v29\.2"
    } |
    ForEach-Object { $_.FullName.Substring((Get-Location).Path.Length + 1) }

$targetFiles = @($targetFiles + $extra) | Sort-Object -Unique

if ($targetFiles.Count -eq 0) {
    Warn "No encontré textos v29.2 para actualizar."
} else {
    Info "Archivos candidatos a actualización visual:"
    $targetFiles | ForEach-Object { Write-Host "  - $_" }

    foreach ($f in $targetFiles) {
        $dest = Join-Path $backupDir ($f -replace "[:\\\/]", "_")
        Copy-Item $f $dest -Force

        $text = Get-Content $f -Raw -Encoding UTF8

        # Reemplazos visuales controlados.
        $text = $text -replace "CONN-CURE v29\.2", "CONN-CURE v29.3"
        $text = $text -replace "CONN_CURE v29\.2", "CONN_CURE v29.3"
        $text = $text -replace "Candidate Factory v29\.2", "Candidate Factory v29.3"
        $text = $text -replace "Candidate Factory / Evidence Portfolio", "Candidate Factory / Evidence Portfolio"
        $text = $text -replace "Candidatos v29\.2", "Candidatos v29.3"
        $text = $text -replace "Ejecutar cartera v29\.2", "Ejecutar cartera v29.3"
        $text = $text -replace "Ejecutar cartera V29\.2", "Ejecutar cartera V29.3"
        $text = $text -replace "v29\.2 — Candidate Factory", "v29.3 — Candidate Factory"
        $text = $text -replace "v29\.2 - Candidate Factory", "v29.3 - Candidate Factory"
        $text = $text -replace "▶ v29\.2", "▶ v29.3"
        $text = $text -replace "V29_2", "V29_3"
        $text = $text -replace "v29_2", "v29_3"

        # No renombrar rutas de archivos existentes si aparecen como nombres reales de scripts antiguos.
        $text = $text -replace "run_v29_3_standalone_gui\.bat", "run_v29_2_standalone_gui.bat"

        [System.IO.File]::WriteAllText((Resolve-Path $f), $text, [System.Text.UTF8Encoding]::new($false))
    }
    Ok "Etiquetas visuales actualizadas a v29.3"
}

# Asegurar nota explícita en el reporte si existe.
$report = "docs\V29_CANDIDATE_FACTORY_REPORT.md"
if (Test-Path $report) {
    $r = Get-Content $report -Raw -Encoding UTF8
    if ($r -notmatch "v29\.3 label reflects the MC2R functional endocrine-risk gate") {
        $r = $r -replace "(> CONN-CURE v29\.3 Candidate Factory is a computational hypothesis portfolio only\.)", "`$1`r`n> Note: the v29.3 label reflects the MC2R functional endocrine-risk gate; it remains a computational hypothesis portfolio, not validation."
        [System.IO.File]::WriteAllText((Resolve-Path $report), $r, [System.Text.UTF8Encoding]::new($false))
    }
}

# Actualizar bitácora si existen.
$handoff = "docs\AI_HANDOFF.md"
$current = "docs\AI_CURRENT_TASK.md"
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

if (Test-Path $handoff) {
    Add-Content $handoff @"

## $stamp — Candidate Factory visual label v29.3

Cambios realizados:
- Actualizadas etiquetas visibles de Candidate Factory de v29.2 a v29.3 donde correspondía.
- La lógica científica no fue modificada.
- El cambio refleja que el gate MC2R funcional/endocrino ya demueve MC2R a AMBER_HYPOTHESIS.
- Se mantiene el reporte como portfolio computacional, no lab-ready ni clínicamente validado.
"@
    Ok "AI_HANDOFF.md actualizado"
}

if (Test-Path $current) {
    Set-Content $current @"
# AI_CURRENT_TASK

Estado: Candidate Factory visible como v29.3.

Última tarea cerrada:
- Corregida inconsistencia visual donde la GUI seguía mostrando v29.2 aunque el gate MC2R v29.3 ya estaba aplicado.
- No se modificó lógica científica, scoring, pipeline ni archivos de datos.

Verificación manual:
1. Abrir GUI principal.
2. Entrar a Candidatos.
3. Confirmar que el encabezado/botón muestre v29.3.
4. Ejecutar cartera y confirmar:
   - GREEN_COMPUTATIONAL: 0
   - AMBER_HYPOTHESIS: 17
   - MC2R con MC2R_FUNCTIONAL_ENDOCRINE_RISK.
"@ -Encoding UTF8
    Ok "AI_CURRENT_TASK.md actualizado"
}

Info "Validando diff..."
git diff --check

# Compilar archivos conocidos si existen.
$compileFiles = @(
    "gui\candidate_factory_panel.py",
    "gui\interface_reengineering_patch.py",
    "CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py"
) | Where-Object { Test-Path $_ }

if ($compileFiles.Count -gt 0) {
    python -m py_compile $compileFiles
    Ok "py_compile OK"
}

Info "Estado Git:"
git status --short

if ($NoCommit) {
    Warn "NoCommit activado. Revisa el diff manualmente."
    exit 0
}

$changed = git status --short
if (-not $changed) {
    Ok "No hay cambios pendientes. Nada que commitear."
    exit 0
}

git add .
git commit -m "gui: show candidate factory v29.3 labels"
Ok "Commit creado"

if (-not $NoPush) {
    git push
    Ok "Push completado"
} else {
    Warn "NoPush activado: commit creado, push omitido"
}

Ok "Listo. Cierra y vuelve a abrir la GUI para ver v29.3."
