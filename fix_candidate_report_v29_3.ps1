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

$files = @(
    "candidate_factory\report.py",
    "candidate_factory\portfolio_builder.py",
    "gui\candidate_factory_panel.py",
    "CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py"
)

foreach ($f in $files) {
    if (Test-Path $f) {
        Info "Actualizando etiquetas en $f"
        $t = Get-Content $f -Raw -Encoding UTF8
        $t = $t.Replace("v29.2", "v29.3")
        $t = $t.Replace("V29.2", "V29.3")
        $t = $t.Replace("Candidatos v29.2", "Candidatos v29.3")
        $t = $t.Replace("Ejecutar cartera v29.2", "Ejecutar cartera v29.3")
        $t = $t.Replace("CONN-CURE v29.2", "CONN-CURE v29.3")
        $t = $t.Replace("Candidate Factory v29.2", "Candidate Factory v29.3")
        [System.IO.File]::WriteAllText((Resolve-Path $f), $t, [System.Text.UTF8Encoding]::new($false))
    } else {
        Warn "No existe $f"
    }
}

Info "Validando sintaxis..."
python -m py_compile candidate_factory\report.py candidate_factory\portfolio_builder.py
if (Test-Path "gui\candidate_factory_panel.py") { python -m py_compile gui\candidate_factory_panel.py }
if (Test-Path "CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py") { python -m py_compile CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py }

Info "Regenerando reporte Candidate Factory..."
python -m candidate_factory.portfolio_builder

Info "Verificando que el reporte ya diga v29.3..."
$report = "docs\V29_CANDIDATE_FACTORY_REPORT.md"
if (!(Test-Path $report)) { Fail "No se genero $report" }

$head = Get-Content $report -TotalCount 5
$head | ForEach-Object { Write-Host $_ }

$r = Get-Content $report -Raw -Encoding UTF8
if ($r -match "v29\.2") {
    Warn "Todavia quedan textos v29.2. Listado:"
    Select-String -Path candidate_factory\*.py,gui\*.py,*.py,docs\*.md -Pattern "v29\.2" -SimpleMatch -ErrorAction SilentlyContinue
    Fail "No se cierra porque aun hay v29.2"
}

git diff --check

Info "Estado Git:"
git status --short

if ($NoCommit) {
    Warn "NoCommit activo. Cambios listos, commit omitido."
    exit 0
}

$changed = git status --short
if (-not $changed) {
    Ok "No hay cambios pendientes."
    exit 0
}

git add candidate_factory\report.py candidate_factory\portfolio_builder.py docs\V29_CANDIDATE_FACTORY_REPORT.md
if (Test-Path "candidate_factory\results\candidate_portfolio.md") { git add candidate_factory\results\candidate_portfolio.md }
if (Test-Path "candidate_factory\results\candidate_portfolio.json") { git add candidate_factory\results\candidate_portfolio.json }
if (Test-Path "gui\candidate_factory_panel.py") { git add gui\candidate_factory_panel.py }
if (Test-Path "CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py") { git add CONN_CURE_V29_CANDIDATE_FACTORY_GUI.py }

git commit -m "candidate-factory: update visible report version to v29.3"
Ok "Commit creado"

if (-not $NoPush) {
    git push
    Ok "Push completado"
} else {
    Warn "NoPush activo. Push omitido."
}

Ok "Listo. Cierra y abre la GUI. En Candidatos debe decir v29.3."
