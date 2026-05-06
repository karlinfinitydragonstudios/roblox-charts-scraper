<#
.SYNOPSIS
    Wrapper invoked by Task Scheduler for the daily relentless run.

.DESCRIPTION
    Resolves the project root, activates the venv's python, runs the notified
    pipeline, captures all output to a dated log file under logs\. Exit code
    mirrors the Python process so Task Scheduler reports failure correctly.

    Safe to run manually for testing — does not require any arguments.
#>

$ErrorActionPreference = "Continue"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$VenvPython  = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$LogDir      = Join-Path $ProjectRoot "logs"
$LogFile     = Join-Path $LogDir ("relentless_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".log")

if (-not (Test-Path $VenvPython)) {
    throw "Venv python not found at $VenvPython. Run setup.ps1 first."
}

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

Set-Location $ProjectRoot

Start-Transcript -Path $LogFile -Append | Out-Null
$exitCode = 1
try {
    Write-Host "=== Relentless run started: $(Get-Date -Format 'o') ==="
    Write-Host "Project root: $ProjectRoot"
    Write-Host "Python      : $VenvPython"
    Write-Host ""

    & $VenvPython -m charts.scripts.run_daily_notified --relentless --max-iterations 0
    $exitCode = $LASTEXITCODE

    Write-Host ""
    Write-Host "=== Relentless run ended: $(Get-Date -Format 'o') (exit $exitCode) ==="
}
catch {
    Write-Host "=== Wrapper caught exception: $_ ==="
    $exitCode = 1
}
finally {
    Stop-Transcript | Out-Null
}

exit $exitCode
