Set-StrictMode -Version 2.0

function New-ParentDirectoryForPath {
    param(
        [Parameter(Mandatory = $true)][string]$Path
    )

    $parent = Split-Path -Parent ([System.IO.Path]::GetFullPath($Path))
    if ($parent -and !(Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
}

function Write-SafeLogLine {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true, ValueFromPipeline = $true)][AllowNull()][AllowEmptyString()]$Value,
        [int]$MaxRetries = 8,
        [int]$RetryDelayMilliseconds = 125
    )

    process {
        $fullPath = [System.IO.Path]::GetFullPath($Path)
        New-ParentDirectoryForPath -Path $fullPath

        $text = ""
        if ($null -ne $Value) {
            $text = [string]$Value
        }

        $lastError = $null
        $encoding = New-Object System.Text.UTF8Encoding($false)

        for ($attempt = 1; $attempt -le $MaxRetries; $attempt++) {
            $stream = $null
            $writer = $null
            try {
                $stream = [System.IO.File]::Open(
                    $fullPath,
                    [System.IO.FileMode]::Append,
                    [System.IO.FileAccess]::Write,
                    [System.IO.FileShare]::ReadWrite
                )
                $writer = New-Object System.IO.StreamWriter -ArgumentList @($stream, $encoding)
                $writer.WriteLine($text)
                $writer.Flush()
                return $true
            }
            catch {
                $lastError = $_
                if ($writer) {
                    try { $writer.Dispose() } catch {}
                }
                elseif ($stream) {
                    try { $stream.Dispose() } catch {}
                }

                if ($attempt -lt $MaxRetries) {
                    Start-Sleep -Milliseconds ($RetryDelayMilliseconds * $attempt)
                }
            }
            finally {
                if ($writer) {
                    try { $writer.Dispose() } catch {}
                }
                elseif ($stream) {
                    try { $stream.Dispose() } catch {}
                }
            }
        }

        $message = "unknown error"
        if ($lastError -and $lastError.Exception) {
            $message = $lastError.Exception.Message
        }
        Write-Warning ("Safe log append failed after {0} attempts for {1}: {2}" -f $MaxRetries, $fullPath, $message)
        return $false
    }
}

function Set-SafeTextFile {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][AllowNull()][AllowEmptyString()][string]$Value
    )

    $fullPath = [System.IO.Path]::GetFullPath($Path)
    New-ParentDirectoryForPath -Path $fullPath
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($fullPath, [string]$Value, $encoding)
}

function Invoke-SafeNativeLines {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [string[]]$Arguments = @()
    )

    $oldPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"

    try {
        $output = & $FilePath @Arguments 2>&1
        $code = $LASTEXITCODE
    }
    catch {
        $output = @($_.Exception.Message)
        $code = 125
    }
    finally {
        $ErrorActionPreference = $oldPreference
    }

    $lines = @()
    foreach ($item in @($output)) {
        if ($null -ne $item) {
            $lines += [string]$item
        }
    }

    return [PSCustomObject]@{
        ExitCode = [int]$code
        Lines = $lines
    }
}

function ConvertTo-NativeArgumentString {
    param(
        [AllowNull()][string[]]$Arguments
    )

    $quoted = @()
    foreach ($arg in @($Arguments)) {
        if ($null -eq $arg) {
            $quoted += '""'
            continue
        }

        $s = [string]$arg
        if ($s.Length -eq 0) {
            $quoted += '""'
            continue
        }

        if ($s -notmatch '[\s"]') {
            $quoted += $s
            continue
        }

        $escaped = $s -replace '(\\*)"', '$1$1\"'
        $escaped = $escaped -replace '(\\+)$', '$1$1'
        $quoted += '"' + $escaped + '"'
    }

    return ($quoted -join " ")
}

function Set-IdempotentMarkdownBlock {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][ValidatePattern('^[A-Za-z0-9_.:-]+$')][string]$MarkerId,
        [Parameter(Mandatory = $true)][string]$Content
    )

    $fullPath = [System.IO.Path]::GetFullPath($Path)
    New-ParentDirectoryForPath -Path $fullPath

    $encoding = New-Object System.Text.UTF8Encoding($false)
    $text = ""
    if (Test-Path -LiteralPath $fullPath) {
        $text = [System.IO.File]::ReadAllText($fullPath, $encoding)
    }

    $begin = "<!-- BEGIN $MarkerId -->"
    $end = "<!-- END $MarkerId -->"
    $body = ([string]$Content).Trim()
    $block = $begin + [Environment]::NewLine + $body + [Environment]::NewLine + $end

    $pattern = "(?s)<!-- BEGIN " + [System.Text.RegularExpressions.Regex]::Escape($MarkerId) +
        " -->.*?<!-- END " + [System.Text.RegularExpressions.Regex]::Escape($MarkerId) + " -->"
    $regex = New-Object System.Text.RegularExpressions.Regex -ArgumentList $pattern
    $replaced = $false

    if ($regex.IsMatch($text)) {
        $evaluator = [System.Text.RegularExpressions.MatchEvaluator]{ param($match) $block }
        $newText = $regex.Replace($text, $evaluator, 1)
        $replaced = $true
    }
    else {
        $separator = ""
        if ($text.Trim().Length -gt 0) {
            if ($text.EndsWith("`n")) {
                $separator = [Environment]::NewLine
            }
            else {
                $separator = [Environment]::NewLine + [Environment]::NewLine
            }
        }
        $newText = $text + $separator + $block + [Environment]::NewLine
    }

    if ($newText -ne $text) {
        [System.IO.File]::WriteAllText($fullPath, $newText, $encoding)
    }

    return [PSCustomObject]@{
        Path = $fullPath
        MarkerId = $MarkerId
        Replaced = $replaced
        Changed = ($newText -ne $text)
    }
}

function Get-GeminiAutopilotPromptTemplate {
    param(
        [Parameter(Mandatory = $true)][string]$RepoRoot
    )

    $templatePath = Join-Path $RepoRoot "docs\prompts\gemini_autopilot_advisory.md"
    if (Test-Path -LiteralPath $templatePath) {
        return [System.IO.File]::ReadAllText(
            [System.IO.Path]::GetFullPath($templatePath),
            (New-Object System.Text.UTF8Encoding($false))
        )
    }

    return @"
# CONN-CURE Gemini Autopilot Advisory Prompt

You are Gemini in CONN-CURE autopilot advisory mode (review-only).

IMPORTANT LIMITS
- You are a secondary reviewer, not an active coding agent.
- You may be running through a free-tier or limited Gemini surface. Treat your output as useful but fallible.
- Do not ask the user follow-up questions.
- Do not require human interaction.
- Produce a standalone report that Codex or Claude can review later.
- Do not edit files, run commands, change repository state, request credentials, or access private folders.

INPUT CONTEXT
- Repository root: {{REPO_ROOT}}
- Evidence file: {{EVIDENCE_PATH}}
- Marker id: {{MARKER_ID}}
- Generated at: {{STAMP}}
- Previous advisory context: {{PREVIOUS_REPORT_HINT}}

TASK
Produce one advisory report with: status snapshot, consistency check, useful proposals, delta from previous advisory, risks, and handoff table.

End with: "Advisory only. Codex/Claude must filter before action."
"@
}

function New-GeminiReviewProposal {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][string]$RepoRoot,
        [string]$EvidencePath,
        [string]$MarkerId = "GEMINI_REVIEW_ONLY"
    )

    $fullRepoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
    $reportsDir = Join-Path $fullRepoRoot "RUN_REPORTS"
    New-Item -ItemType Directory -Force -Path $reportsDir | Out-Null

    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $promptPath = Join-Path $reportsDir ("gemini_review_only_prompt_" + $stamp + ".md")
    $reportPath = Join-Path $reportsDir ("gemini_review_only_report_" + $stamp + ".md")
    $previousReport = Get-ChildItem -LiteralPath $reportsDir -Filter "gemini_review_only_report_*.md" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    $previousHint = "No prior advisory provided."
    if ($previousReport) {
        $previousHint = $previousReport.FullName
    }

    if ([string]::IsNullOrWhiteSpace($EvidencePath)) {
        $EvidencePath = Join-Path $fullRepoRoot "RUN_EVIDENCE.md"
    }
    $fullEvidencePath = [System.IO.Path]::GetFullPath($EvidencePath)

    $prompt = Get-GeminiAutopilotPromptTemplate -RepoRoot $fullRepoRoot
    $prompt = $prompt.Replace("{{REPO_ROOT}}", $fullRepoRoot)
    $prompt = $prompt.Replace("{{EVIDENCE_PATH}}", $fullEvidencePath)
    $prompt = $prompt.Replace("{{MARKER_ID}}", $MarkerId)
    $prompt = $prompt.Replace("{{STAMP}}", (Get-Date -Format o))
    $prompt = $prompt.Replace("{{PREVIOUS_REPORT_HINT}}", $previousHint)

    $report = @"
# Gemini review-only advisory packet
Generated: $(Get-Date -Format o)
Mode: review-only, non-editing, no-human-interaction prompt prepared
Gemini surface: not invoked by this script unless an external Gemini executor is wired separately.
Free-tier warning: if this prompt is sent to a free/limited Gemini surface, treat output as fallible and advisory.
Previous advisory context: $previousHint

## Prepared prompt
- Prompt path: $promptPath
- Marker id: $MarkerId
- Evidence path: $fullEvidencePath

## Seed advisory checklist
- Review the latest frontier evidence block and verify that the truth ladder and blockers remain explicit.
- Inspect the latest autopilot log and the most recent cycle summary for gaps in provenance or reproducibility.
- Read the latest candidate or evidence files to check whether the next hypothesis is framed as compute-only and not lab-ready.
- Compare this packet with the previous advisory context and mark ideas as NEW, REPEATED, REFINED, DEFERRED or DISCARD.

## Guardrails
- No code edits were made.
- No repository files were rewritten.
- This proposal is advisory only.
- Codex/Claude must filter before action.
"@

    Set-SafeTextFile -Path $promptPath -Value $prompt | Out-Null
    Set-SafeTextFile -Path $reportPath -Value $report | Out-Null

    $evidenceBlock = @"
## Gemini review-only proposal
- Proposal prompt: $(Resolve-Path -LiteralPath $promptPath)
- Proposal report: $(Resolve-Path -LiteralPath $reportPath)
- Mode: non-editing, advisory only
- Prompt source: docs/prompts/gemini_autopilot_advisory.md
- Gemini external call: not invoked by runner
- Free-tier warning: output from Gemini must be filtered by Codex/Claude
- Previous advisory: $previousHint
- Marker: $MarkerId
"@

    [void](Set-IdempotentMarkdownBlock -Path $fullEvidencePath -MarkerId $MarkerId -Content $evidenceBlock)

    return [PSCustomObject]@{
        Created = $true
        PromptPath = $promptPath
        ReportPath = $reportPath
        MarkerId = $MarkerId
        EvidencePath = $fullEvidencePath
        PromptTemplatePath = (Join-Path $fullRepoRoot "docs\prompts\gemini_autopilot_advisory.md")
        PreviousAdvisory = $previousHint
    }
}

function Test-ConnCureDirtyTreeAllowed {
    param(
        [AllowNull()][string[]]$StatusLines,
        [bool]$AllowDirty
    )

    $dirty = @($StatusLines | Where-Object { $_ -and $_.Trim() }).Count -gt 0
    if (!$dirty) {
        return $true
    }
    return [bool]$AllowDirty
}

function New-ConnCureAutopilotLock {
    param(
        [Parameter(Mandatory = $true)][string]$Path
    )

    $fullPath = [System.IO.Path]::GetFullPath($Path)
    New-ParentDirectoryForPath -Path $fullPath

    if (Test-Path -LiteralPath $fullPath) {
        $raw = ""
        try { $raw = Get-Content -Raw -LiteralPath $fullPath -ErrorAction Stop } catch {}

        $pidFromFile = $null
        if ($raw) {
            try {
                $parsed = $raw | ConvertFrom-Json
                $pidFromFile = [int]$parsed.pid
            } catch {}
        }

        $alive = $false
        if ($pidFromFile) {
            try {
                Get-Process -Id $pidFromFile -ErrorAction Stop | Out-Null
                $alive = $true
            } catch {
                $alive = $false
            }
        }

        if ($alive) {
            throw "Autopilot lock is active at $fullPath (pid=$pidFromFile). Stop that process before starting another loop."
        }

        for ($attempt = 1; $attempt -le 3; $attempt++) {
            try {
                Remove-Item -LiteralPath $fullPath -Force
                break
            }
            catch {
                if ($attempt -lt 3) {
                    Start-Sleep -Milliseconds 250
                }
                else {
                    throw ("Could not clear stale autopilot lock at {0}: {1}" -f $fullPath, $_.Exception.Message)
                }
            }
        }
    }

    $stream = [System.IO.File]::Open(
        $fullPath,
        [System.IO.FileMode]::CreateNew,
        [System.IO.FileAccess]::ReadWrite,
        [System.IO.FileShare]::None
    )

    $payload = [PSCustomObject]@{
        pid = $PID
        started_at = (Get-Date).ToString("s")
        host = $env:COMPUTERNAME
    } | ConvertTo-Json -Compress

    $bytes = [System.Text.Encoding]::UTF8.GetBytes($payload)
    $stream.Write($bytes, 0, $bytes.Length)
    $stream.Flush()

    return [PSCustomObject]@{
        Path = $fullPath
        Stream = $stream
    }
}

function Remove-ConnCureAutopilotLock {
    param(
        [AllowNull()]$Lock
    )

    if ($null -eq $Lock) {
        return
    }

    try {
        if ($Lock.Stream) {
            $Lock.Stream.Dispose()
        }
    } catch {}

    try {
        if ($Lock.Path -and (Test-Path -LiteralPath $Lock.Path)) {
            Remove-Item -LiteralPath $Lock.Path -Force
        }
    } catch {
        Write-Warning ("Could not remove autopilot lock {0}: {1}" -f $Lock.Path, $_.Exception.Message)
    }
}
