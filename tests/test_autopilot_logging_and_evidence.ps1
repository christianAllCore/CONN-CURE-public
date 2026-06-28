$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Utils = Join-Path $Root "scripts\conn_cure_autopilot_utils.ps1"
. $Utils

$TempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("conn_cure_autopilot_tests_" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $TempRoot | Out-Null

function Assert-True {
    param(
        [Parameter(Mandatory = $true)][bool]$Condition,
        [Parameter(Mandatory = $true)][string]$Message
    )
    if (!$Condition) {
        throw "ASSERTION FAILED: $Message"
    }
}

function Count-Literal {
    param(
        [Parameter(Mandatory = $true)][string]$Text,
        [Parameter(Mandatory = $true)][string]$Needle
    )
    return ([regex]::Matches($Text, [regex]::Escape($Needle))).Count
}

try {
    Write-Host "[1/8] logging supports concurrent readers"
    $log = Join-Path $TempRoot "cycle.jsonl"
    Set-SafeTextFile -Path $log -Value ""
    $reader = [System.IO.File]::Open(
        $log,
        [System.IO.FileMode]::Open,
        [System.IO.FileAccess]::Read,
        [System.IO.FileShare]::ReadWrite
    )
    try {
        $ok = Write-SafeLogLine -Path $log -Value '{"type":"thread.started"}'
        Assert-True $ok "Write-SafeLogLine should write while another handle is reading"
    }
    finally {
        $reader.Dispose()
    }
    $jsonLine = (Get-Content -LiteralPath $log | Where-Object { $_.Trim() } | Select-Object -First 1)
    $parsed = $jsonLine | ConvertFrom-Json
    Assert-True ($parsed.type -eq "thread.started") "log line should remain valid JSONL"

    Write-Host "[2/8] logging does not throw on an exclusive temporary lock"
    $lockedLog = Join-Path $TempRoot "locked.jsonl"
    Set-SafeTextFile -Path $lockedLog -Value ""
    $exclusive = [System.IO.File]::Open(
        $lockedLog,
        [System.IO.FileMode]::Open,
        [System.IO.FileAccess]::ReadWrite,
        [System.IO.FileShare]::None
    )
    try {
        $okLocked = Write-SafeLogLine -Path $lockedLog -Value '{"type":"blocked"}' -MaxRetries 2 -RetryDelayMilliseconds 10
        Assert-True (!$okLocked) "exclusive lock should return false instead of throwing"
    }
    finally {
        $exclusive.Dispose()
    }
    $okAfter = Write-SafeLogLine -Path $lockedLog -Value '{"type":"after-unlock"}'
    Assert-True $okAfter "log write should recover after lock release"

    Write-Host "[3/8] markdown evidence blocks are idempotent"
    $md = Join-Path $TempRoot "RUN_EVIDENCE.md"
    $content1 = @"
# Frontier discovery cycle 2 - Campaign A: Non-invasive variables discovery

Cycle A counts:
- Generated: 198

## Top promoted computational hypotheses
old detail
"@
    [void](Set-IdempotentMarkdownBlock -Path $md -MarkerId "FRONTIER_CYCLE_20260627_140900_A" -Content $content1)
    [void](Set-IdempotentMarkdownBlock -Path $md -MarkerId "FRONTIER_CYCLE_20260627_140900_A" -Content $content1)
    $content2 = $content1.Replace("old detail", "updated detail")
    [void](Set-IdempotentMarkdownBlock -Path $md -MarkerId "FRONTIER_CYCLE_20260627_140900_A" -Content $content2)
    $mdText = Get-Content -Raw -LiteralPath $md
    Assert-True ((Count-Literal $mdText "<!-- BEGIN FRONTIER_CYCLE_20260627_140900_A -->") -eq 1) "begin marker should appear once"
    Assert-True ((Count-Literal $mdText "Cycle A counts:") -eq 1) "Cycle A counts should appear once"
    Assert-True ($mdText.Contains("updated detail")) "existing block should be replaced"
    Assert-True (!$mdText.Contains("old detail")) "old block content should be removed"

    Write-Host "[4/8] native stderr warnings do not stop git snapshots"
    $native = Invoke-SafeNativeLines -FilePath $env:COMSPEC -Arguments @("/d", "/c", "echo warning: LF will be replaced by CRLF 1>&2 & echo ok & exit /b 0")
    Assert-True ($native.ExitCode -eq 0) "native command with stderr warning and exit 0 should be captured as success"
    Assert-True (($native.Lines -join "`n").Contains("warning: LF will be replaced by CRLF")) "stderr warning should be preserved as text"
    Assert-True (($native.Lines -join "`n").Contains("ok")) "stdout should be preserved as text"
    $argString = ConvertTo-NativeArgumentString -Arguments @("-NoProfile", "-File", "C:\Path With Spaces\shim.ps1", "hello world")
    Assert-True ($argString.Contains('"C:\Path With Spaces\shim.ps1"')) "argument quoting should support paths with spaces"
    Assert-True ($argString.Contains('"hello world"')) "argument quoting should support values with spaces"

    Write-Host "[5/8] safe-mode dirty tree policy, dry run, and git preflight"
    Assert-True (!(Test-ConnCureDirtyTreeAllowed -StatusLines @(" M RUN_EVIDENCE.md") -AllowDirty $false)) "dirty tree should require explicit opt-in"
    Assert-True (Test-ConnCureDirtyTreeAllowed -StatusLines @(" M RUN_EVIDENCE.md") -AllowDirty $true) "dirty tree should be allowed with explicit opt-in"
    Assert-True (Test-ConnCureDirtyTreeAllowed -StatusLines @() -AllowDirty $false) "clean tree should be allowed"

    $runner = Join-Path $Root "run_conn_cure_dual_ai_forever.ps1"
    $lockFile = Join-Path $Root "RUN_REPORTS\dual_ai_autopilot.lock"
    if (Test-Path -LiteralPath $runner) {
        if (Test-Path -LiteralPath $lockFile) {
            Remove-Item -LiteralPath $lockFile -Force -ErrorAction SilentlyContinue
        }
        $psExe = (Get-Process -Id $PID).Path
        $args = @("-NoProfile")
        if ((Split-Path -Leaf $psExe) -ieq "powershell.exe") {
            $args += @("-ExecutionPolicy", "Bypass")
        }
        $args += @("-File", $runner, "-DryRun", "-MaxCycles", "1", "-AllowDirty", "-NoSleep")
        & $psExe @args
        Assert-True ($LASTEXITCODE -eq 0) "runner dry run with -MaxCycles 1 should exit 0"

        $preflightArgs = @("-NoProfile")
        if ((Split-Path -Leaf $psExe) -ieq "powershell.exe") {
            $preflightArgs += @("-ExecutionPolicy", "Bypass")
        }
        $preflightArgs += @("-File", $runner, "-Preflight", "-AllowDirty", "-NoSleep")
        & $psExe @preflightArgs
        Assert-True ($LASTEXITCODE -eq 0) "runner preflight should complete git snapshot despite stderr warnings"
    }

    Write-Host "[6/8] current RUN_EVIDENCE.md has one frontier cycle A block"
    $runEvidence = Get-Content -Raw -LiteralPath (Join-Path $Root "RUN_EVIDENCE.md")
    Assert-True ((Count-Literal $runEvidence "# Frontier discovery cycle 2 - Campaign A: Non-invasive variables discovery") -eq 1) "frontier cycle heading should appear once"
    $pattern = "(?s)<!-- BEGIN FRONTIER_CYCLE_20260627_140900_A -->(.*?)<!-- END FRONTIER_CYCLE_20260627_140900_A -->"
    $match = [regex]::Match($runEvidence, $pattern)
    Assert-True $match.Success "frontier cycle A marker block should exist"
    $block = $match.Groups[1].Value
    Assert-True ((Count-Literal $block "Cycle A counts:") -eq 1) "Cycle A counts should appear once inside block"
    Assert-True ((Count-Literal $block "## Top promoted computational hypotheses") -eq 1) "Top hypotheses heading should appear once inside block"
    Assert-True ((Count-Literal $block "Novelty rationale:") -eq 1) "Novelty rationale should appear once inside block"
    Assert-True ((Count-Literal $block "Blockers:") -eq 1) "Blockers should appear once inside block"
    Assert-True ((Count-Literal $block "## Verification") -eq 1) "Verification heading should appear once inside block"
    Assert-True ($block.Contains("LEVEL_0_SYNTHETIC_SMOKE")) "truth ladder warning should remain LEVEL_0_SYNTHETIC_SMOKE"

    Write-Host "[7/8] Gemini review-only mode writes non-editing proposals"
    $geminiDir = Join-Path $TempRoot "review_only"
    New-Item -ItemType Directory -Force -Path $geminiDir | Out-Null
    $geminiEvidence = Join-Path $geminiDir "RUN_EVIDENCE.md"
    Set-SafeTextFile -Path $geminiEvidence -Value "# Review log" 
    $reviewResult = New-GeminiReviewProposal -RepoRoot $geminiDir -EvidencePath $geminiEvidence -MarkerId "GEMINI_REVIEW_ONLY_TEST"
    Assert-True ($reviewResult.Created) "Gemini review proposal should be created"
    Assert-True ((Test-Path -LiteralPath $reviewResult.PromptPath)) "Gemini review prompt file should exist"
    Assert-True ((Test-Path -LiteralPath $reviewResult.ReportPath)) "Gemini review report file should exist"
    $promptText = Get-Content -Raw -LiteralPath $reviewResult.PromptPath
    Assert-True ($promptText.Contains("review-only")) "prompt should describe review-only mode"
    Assert-True ($promptText.Contains("free-tier or limited Gemini surface")) "prompt should warn about free-tier limits"
    Assert-True ($promptText.Contains("Do not ask the user follow-up questions")) "prompt should forbid human interaction"
    Assert-True ($promptText.Contains("Do not edit files")) "prompt should forbid repository edits"
    $evidenceText = Get-Content -Raw -LiteralPath $geminiEvidence
    Assert-True ($evidenceText.Contains("GEMINI_REVIEW_ONLY_TEST")) "evidence marker should be written"
    Assert-True ($evidenceText.Contains("docs/prompts/gemini_autopilot_advisory.md")) "evidence should cite the fixed prompt source"

    Write-Host "[8/8] runner defaults to advisory fallback only when both engines are unavailable"
    if (Test-Path -LiteralPath $runner) {
        $fallbackRepo = Join-Path $TempRoot "fallback_repo"
        New-Item -ItemType Directory -Force -Path $fallbackRepo | Out-Null
        Set-SafeTextFile -Path (Join-Path $fallbackRepo "RUN_TASK_FRONTIER_ONE_LINE.txt") -Value "Synthetic fallback test task."

        $oldPath = $env:PATH
        $oldAppData = $env:APPDATA
        $oldLocalAppData = $env:LOCALAPPDATA
        $fakePath = Join-Path $TempRoot "no_engines_path"
        $fakeAppData = Join-Path $TempRoot "no_engines_appdata"
        $fakeLocalAppData = Join-Path $TempRoot "no_engines_localappdata"
        New-Item -ItemType Directory -Force -Path $fakePath, $fakeAppData, $fakeLocalAppData | Out-Null
        try {
            $env:PATH = $fakePath
            $env:APPDATA = $fakeAppData
            $env:LOCALAPPDATA = $fakeLocalAppData

            $fallbackArgs = @("-NoProfile")
            if ((Split-Path -Leaf $psExe) -ieq "powershell.exe") {
                $fallbackArgs += @("-ExecutionPolicy", "Bypass")
            }
            $fallbackArgs += @("-File", $runner, "-Repo", $fallbackRepo, "-MaxCycles", "1", "-AllowDirty", "-NoSleep")
            & $psExe @fallbackArgs
            Assert-True ($LASTEXITCODE -eq 0) "runner should default to Gemini advisory fallback when both engines are unavailable"
            $fallbackEvidence = Get-Content -Raw -LiteralPath (Join-Path $fallbackRepo "RUN_EVIDENCE.md")
            Assert-True ($fallbackEvidence.Contains("GEMINI_REVIEW_ONLY_1")) "default fallback should write an advisory evidence block"

            $optOutRepo = Join-Path $TempRoot "fallback_opt_out_repo"
            New-Item -ItemType Directory -Force -Path $optOutRepo | Out-Null
            Set-SafeTextFile -Path (Join-Path $optOutRepo "RUN_TASK_FRONTIER_ONE_LINE.txt") -Value "Synthetic opt-out fallback test task."
            $optOutArgs = @("-NoProfile")
            if ((Split-Path -Leaf $psExe) -ieq "powershell.exe") {
                $optOutArgs += @("-ExecutionPolicy", "Bypass")
            }
            $optOutArgs += @("-File", $runner, "-Repo", $optOutRepo, "-MaxCycles", "1", "-MaxConsecutiveFailures", "1", "-AllowDirty", "-NoSleep", "-NoGeminiReviewFallback")
            & $psExe @optOutArgs
            Assert-True ($LASTEXITCODE -eq 1) "runner should report no-engine failure when advisory fallback is explicitly disabled"
            Assert-True (!(Test-Path -LiteralPath (Join-Path $optOutRepo "RUN_EVIDENCE.md"))) "opt-out should not write Gemini advisory evidence"
        }
        finally {
            $env:PATH = $oldPath
            $env:APPDATA = $oldAppData
            $env:LOCALAPPDATA = $oldLocalAppData
        }
    }

    Write-Host "PASS: autopilot logging, evidence idempotence, safe mode, and documentation checks"
    exit 0
}
catch {
    Write-Error $_.Exception.Message
    exit 1
}
finally {
    $tmpBase = [System.IO.Path]::GetTempPath()
    $resolved = [System.IO.Path]::GetFullPath($TempRoot)
    if ($resolved.StartsWith($tmpBase, [System.StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $resolved)) {
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
