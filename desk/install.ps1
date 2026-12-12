# openai-tradingagents installer for Windows PowerShell 5.1 and PowerShell 7.
# Like pipx: every tool gets its own environment, because their dependencies clash
# (ai-hedge-fund pins langchain-core<0.4, Vibe-Trading needs langchain-core>=1.0).
#   .venv          openai-tradingagents + openai-agents
#   .tools\vibe    vibe-trading-ai (current release)
#   .tools\aihf    aihf 2.7.2 (optional: -WithHedgeFund)
#   .tools\ta      @tauric/tradingagents 1.0.2 (npm, needs Node.js)
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\install.ps1
#   powershell -ExecutionPolicy Bypass -File .\install.ps1 -WithHedgeFund
#   powershell -ExecutionPolicy Bypass -File .\install.ps1 -DryRun        (print every command, run nothing)
param([switch]$DryRun, [switch]$WithHedgeFund)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Step([string]$text) { Write-Host ""; Write-Host $text -ForegroundColor Cyan }

function Invoke-Cmd([string]$exe, [string[]]$arguments) {
    Write-Host ("  > " + $exe + " " + ($arguments -join " "))
    if ($DryRun) { return }
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed (exit $LASTEXITCODE): $exe $($arguments -join ' ')" }
}

function Invoke-Optional([string]$what, [scriptblock]$block) {
    try { & $block } catch { Write-Host "  $what failed: $($_.Exception.Message)" -ForegroundColor Yellow; Write-Host "  Continuing without it." -ForegroundColor Yellow }
}

function Find-Python {
    # py launcher first (3.12, 3.11, 3.13), then python on PATH. Returns the full path of python.exe.
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($v in @("3.12", "3.11", "3.13")) {
            $exe = & py "-$v" "-c" "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe) { return ([string]$exe).Trim() }
        }
    }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) {
        $ok = & $cmd.Source "-c" "import sys; print(int((3,11) <= sys.version_info[:2] < (3,14)))" 2>$null
        if ($ok -eq "1") { return $cmd.Source }
    }
    throw "Python 3.11, 3.12 or 3.13 not found. Install it from python.org and run this script again."
}

function New-Venv([string]$dir) {
    $py = Join-Path $PSScriptRoot "$dir\Scripts\python.exe"
    if (Test-Path $py) { Write-Host "  $dir already exists" } else { Invoke-Cmd $python @("-m", "venv", $dir) }
    return $py
}

Step "[1/6] Finding Python 3.11-3.13"
$python = Find-Python
Write-Host "  using $python"

Step "[2/6] .venv: openai-tradingagents + openai-agents"
$venvPy = New-Venv ".venv"
Invoke-Cmd $venvPy @("-m", "pip", "install", "--upgrade", "pip")
Invoke-Cmd $venvPy @("-m", "pip", "install", "-e", ".")

Step "[3/6] .tools\vibe: Vibe-Trading, current release (a few minutes)"
$vibePy = New-Venv ".tools\vibe"
Invoke-Cmd $vibePy @("-m", "pip", "install", "--upgrade", "pip")
Invoke-Cmd $vibePy @("-m", "pip", "install", "-U", "vibe-trading-ai")
# Windows: antivirus or company proxies often re-sign HTTPS. pip-system-certs makes this venv trust the Windows
# certificate store (verification stays on), so Vibe-Trading's ChatGPT login and data calls do not fail.
Invoke-Cmd $vibePy @("-m", "pip", "install", "pip-system-certs")

Step "[4/6] .tools\aihf: ai-hedge-fund 2.7.2 (optional)"
if ($WithHedgeFund) {
    Invoke-Optional "ai-hedge-fund install" {
        $aihfPy = New-Venv ".tools\aihf"
        Invoke-Cmd $aihfPy @("-m", "pip", "install", "aihf==2.7.2")
        Invoke-Cmd $aihfPy @("tools\patch_aihf_models.py")
    }
} else {
    Write-Host "  skipped (needs a paid data key). Add it later: .\install.ps1 -WithHedgeFund"
}

Step "[5/6] .tools\ta: TradingAgents 1.0.2 (npm)"
$npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npm) { $npm = Get-Command npm -ErrorAction SilentlyContinue }
if ($npm) {
    Invoke-Optional "TradingAgents install" { Invoke-Cmd $npm.Source @("install", "--prefix", ".tools\ta", "@tauric/tradingagents@1.0.2") }
} else {
    Write-Host "  Node.js not found. Get Node.js 20 or newer from nodejs.org, then run this installer again."
}

Step "[6/6] Settings file"
if (Test-Path .env) { Write-Host "  .env already exists (your keys stay)" } elseif ($DryRun) { Write-Host "  > copy .env.example .env" } else { Copy-Item .env.example .env; Write-Host "  created .env" }

Step "Done. Next steps:"
Write-Host "  1. Pick one way to reach the models:"
Write-Host "     a) put OPENAI_API_KEY in .env (needed for GPT-6.3 Astra), or"
Write-Host "     b) run  codex login  to use a ChatGPT plan through the Codex CLI."
Write-Host "     Optional, without an API key: .\.tools\vibe\Scripts\vibe-trading.exe provider login openai-codex"
Write-Host "  2. Check:  .\.venv\Scripts\openai-tradingagents.exe doctor"
Write-Host "  3. Try:    .\.venv\Scripts\openai-tradingagents.exe AAPL --dry-run"
