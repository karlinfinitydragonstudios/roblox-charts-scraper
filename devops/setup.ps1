<#
.SYNOPSIS
    One-shot, idempotent setup for the Roblox charts scraper on a Windows server.

.DESCRIPTION
    Run from inside the cloned repo's devops\ directory in elevated PowerShell.
    Re-run any time after a `git pull` to refresh dependencies and the task.

    Steps:
      1. Verify Python is available
      2. Create .venv (or recreate with -Force)
      3. Install requirements
      4. Scaffold .env from .env.example if missing
      5. Validate required env vars exist (does not print values)
      6. Create logs\ directory
      7. Register/refresh the daily scheduled task via schtasks

.PARAMETER StartTime
    Time of day to run, in 24h "HH:mm" format, in SERVER LOCAL TIME.
    Default: "04:00".

.PARAMETER DayOfWeek
    Day of week to run on. Three-letter abbreviation accepted by schtasks:
    MON, TUE, WED, THU, FRI, SAT, SUN. Default: "MON".

.PARAMETER RunAsUser
    Account the scheduled task runs under. Default "SYSTEM" — runs unattended,
    no password needed, no profile-path surprises. Pass a user account if you
    have a specific reason; you'll be prompted for the password.

.PARAMETER TaskName
    Scheduled task name. Default "RobloxCharts".

.PARAMETER Force
    Recreate the venv from scratch (slow; use after Python upgrades).

.EXAMPLE
    cd C:\Scrapers\roblox-charts-scraper\devops
    .\setup.ps1

.EXAMPLE
    .\setup.ps1 -StartTime "12:00"

.EXAMPLE
    .\setup.ps1 -Force
#>

[CmdletBinding()]
param(
    [string]$StartTime = "04:00",
    [ValidateSet("MON","TUE","WED","THU","FRI","SAT","SUN")]
    [string]$DayOfWeek = "MON",
    [string]$RunAsUser = "SYSTEM",
    [string]$TaskName  = "RobloxCharts",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

function Write-Step { param($Message) Write-Host ""; Write-Host "==> $Message" -ForegroundColor Cyan }
function Write-OK   { param($Message) Write-Host "    [OK] $Message" -ForegroundColor Green }
function Write-Warn { param($Message) Write-Host "    [WARN] $Message" -ForegroundColor Yellow }

function Assert-Admin {
    $current = New-Object Security.Principal.WindowsPrincipal(
        [Security.Principal.WindowsIdentity]::GetCurrent()
    )
    if (-not $current.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "This script must be run from an elevated (Administrator) PowerShell session."
    }
}

Assert-Admin

$ProjectRoot  = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$VenvPath     = Join-Path $ProjectRoot ".venv"
$VenvPython   = Join-Path $VenvPath "Scripts\python.exe"
$LogDir       = Join-Path $ProjectRoot "logs"
$EnvFile      = Join-Path $ProjectRoot ".env"
$EnvExample   = Join-Path $ProjectRoot ".env.example"
$Requirements = Join-Path $ProjectRoot "requirements.txt"
$RunnerScript = Join-Path $PSScriptRoot "run-relentless.ps1"

Write-Host "Project root  : $ProjectRoot"
Write-Host "Runner script : $RunnerScript"
Write-Host "Task name     : $TaskName"
Write-Host "Schedule      : every 2 weeks on $DayOfWeek at $StartTime (server local time)"
Write-Host "Run as        : $RunAsUser"

# 1. Python
Write-Step "Checking Python"
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    throw "Python not found in PATH. Install Python 3.13+ from https://www.python.org/downloads/windows/ and re-run."
}
$pythonVersion = & python --version 2>&1
Write-OK "Found $pythonVersion"

# 2. Venv
Write-Step "Setting up venv at $VenvPath"
if ($Force -and (Test-Path $VenvPath)) {
    Write-Host "    -Force specified, removing existing venv..."
    Remove-Item -Recurse -Force $VenvPath
}
if (-not (Test-Path $VenvPath)) {
    & python -m venv $VenvPath
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
    Write-OK "Created venv"
} else {
    Write-OK "Venv already exists"
}

# 3. Dependencies
Write-Step "Installing dependencies"
& $VenvPython -m pip install --upgrade pip --quiet --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }
& $VenvPython -m pip install -r $Requirements --quiet --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { throw "pip install -r requirements.txt failed" }
Write-OK "Requirements installed"

# 4. .env scaffolding
Write-Step "Checking .env"
if (-not (Test-Path $EnvFile)) {
    if (Test-Path $EnvExample) {
        Copy-Item $EnvExample $EnvFile
        Write-Warn ".env created from .env.example. EDIT IT before the task fires."
    } else {
        Write-Warn ".env not found and no .env.example to copy. Create $EnvFile manually."
    }
} else {
    Write-OK ".env exists"
}

# 5. Validate required keys (presence only, not values)
Write-Step "Validating .env"
$required = @(
    "MONGODB_URI",
    "GRAPH_TENANT_ID",
    "GRAPH_CLIENT_ID",
    "GRAPH_CLIENT_SECRET",
    "GRAPH_SENDER_MAILBOX",
    "GRAPH_RECIPIENTS"
)
$envText = if (Test-Path $EnvFile) { Get-Content $EnvFile -Raw } else { "" }
$missing = @()
foreach ($k in $required) {
    if ($envText -notmatch "(?m)^\s*$k\s*=\s*\S") { $missing += $k }
}
if ($missing.Count -gt 0) {
    Write-Warn "Missing or empty in .env: $($missing -join ', ')"
    Write-Warn "Fill these in before the scheduled task runs, or it will fail."
} else {
    Write-OK "All required env vars present"
}

# 6. Logs directory
Write-Step "Creating logs directory"
if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir | Out-Null }
Write-OK $LogDir

# 7. Scheduled task
Write-Step "Registering scheduled task '$TaskName'"

$taskAction = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$RunnerScript`""

# Migrate: clean up the old daily-named task if it's still around.
# Use Get-ScheduledTask (cmdlet) instead of `schtasks /query` because
# native-command stderr trips $ErrorActionPreference='Stop' in PS 5.1.
if ($TaskName -ne "RobloxChartsDaily") {
    $legacy = Get-ScheduledTask -TaskName "RobloxChartsDaily" -ErrorAction SilentlyContinue
    if ($legacy) {
        schtasks /delete /tn "RobloxChartsDaily" /f | Out-Null
        Write-Host "    Removed legacy task 'RobloxChartsDaily'"
    }
}

# Delete existing instance of the target task (idempotent).
$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
    schtasks /delete /tn $TaskName /f | Out-Null
    Write-Host "    Removed existing task '$TaskName'"
}

if ($RunAsUser -eq "SYSTEM") {
    schtasks /create `
        /tn $TaskName `
        /tr $taskAction `
        /sc WEEKLY `
        /mo 2 `
        /d $DayOfWeek `
        /st $StartTime `
        /ru "SYSTEM" `
        /rl HIGHEST `
        /f | Out-Null
} else {
    $sec = Read-Host -AsSecureString "Password for $RunAsUser"
    $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    $plain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
    [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)

    schtasks /create `
        /tn $TaskName `
        /tr $taskAction `
        /sc WEEKLY `
        /mo 2 `
        /d $DayOfWeek `
        /st $StartTime `
        /ru $RunAsUser `
        /rp $plain `
        /rl HIGHEST `
        /f | Out-Null
}
if ($LASTEXITCODE -ne 0) { throw "schtasks /create failed (exit $LASTEXITCODE)" }
Write-OK "Task '$TaskName' registered: every 2 weeks on $DayOfWeek at $StartTime as $RunAsUser"

# 8. Summary
Write-Step "Summary"
$tz = [System.TimeZoneInfo]::Local
Write-Host "    Server timezone  : $($tz.DisplayName)"
$todayLocal = [DateTime]::Today.Add([TimeSpan]::Parse($StartTime))
$utc = $todayLocal.ToUniversalTime().ToString("HH:mm")
Write-Host "    Cadence          : every 2 weeks on $DayOfWeek"
Write-Host "    Fire time        : $StartTime local  =  $utc UTC"
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Verify .env has all required values:"
Write-Host "       notepad `"$EnvFile`""
Write-Host "  2. Test the runner manually before waiting for the cron:"
Write-Host "       & `"$RunnerScript`""
Write-Host "  3. Check logs at: $LogDir"
Write-Host ""
Write-Host "To re-run setup after a git pull:"
Write-Host "       cd `"$PSScriptRoot`"; .\setup.ps1"
Write-Host ""
Write-Host "Done." -ForegroundColor Green
