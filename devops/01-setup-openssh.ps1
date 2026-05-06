<#
.SYNOPSIS
    Installs and configures OpenSSH Server on Windows for the scraper deployment.

.DESCRIPTION
    Run this ONCE on the Windows server, as Administrator. It will:
      - Install the OpenSSH Server Windows capability (if missing)
      - Start the sshd service and set it to auto-start on boot
      - Open Windows Firewall TCP port 22
      - Set the default SSH shell to PowerShell (so remote sessions feel native)
      - Optionally install a public key into the correct authorized_keys file
        for the specified user. On Windows the key location differs depending
        on whether the user is an Administrator — this script handles both.
      - Print connection details (hostname + LAN IP) when finished.

.PARAMETER User
    The Windows local username that will own the SSH session. Defaults to the
    current user. Must already exist on the machine.

.PARAMETER PublicKey
    The OpenSSH public key string (one line, starts with "ssh-rsa", "ssh-ed25519",
    etc.) to install for that user. If omitted, the script still configures the
    server but you'll need to drop the key in manually afterwards.

.EXAMPLE
    # On the server, in an elevated PowerShell:
    .\01-setup-openssh.ps1 -User "Administrator" -PublicKey "ssh-ed25519 AAAA... user@dev"

.EXAMPLE
    # Configure the daemon without installing a key (do it manually later):
    .\01-setup-openssh.ps1
#>

[CmdletBinding()]
param(
    [string]$User = $env:USERNAME,
    [string]$PublicKey = ""
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Assert-Admin {
    $current = New-Object Security.Principal.WindowsPrincipal(
        [Security.Principal.WindowsIdentity]::GetCurrent()
    )
    if (-not $current.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw "This script must be run from an elevated (Administrator) PowerShell session."
    }
}

Assert-Admin

Write-Step "Checking OpenSSH Server capability"
$capability = Get-WindowsCapability -Online | Where-Object Name -like "OpenSSH.Server*"
if ($capability.State -ne "Installed") {
    Write-Host "Installing OpenSSH.Server..."
    Add-WindowsCapability -Online -Name $capability.Name | Out-Null
    Write-Host "OpenSSH.Server installed."
} else {
    Write-Host "OpenSSH.Server already installed."
}

Write-Step "Starting and enabling sshd service"
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic
Write-Host "sshd is running and set to start on boot."

Write-Step "Configuring Windows Firewall (TCP 22 inbound)"
$rule = Get-NetFirewallRule -Name "OpenSSH-Server-In-TCP" -ErrorAction SilentlyContinue
if (-not $rule) {
    New-NetFirewallRule -Name "OpenSSH-Server-In-TCP" `
        -DisplayName "OpenSSH Server (sshd)" `
        -Enabled True `
        -Direction Inbound `
        -Protocol TCP `
        -Action Allow `
        -LocalPort 22 | Out-Null
    Write-Host "Firewall rule created."
} else {
    Set-NetFirewallRule -Name "OpenSSH-Server-In-TCP" -Enabled True
    Write-Host "Firewall rule already present (re-enabled)."
}

Write-Step "Setting default SSH shell to PowerShell"
$psPath = "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
New-ItemProperty -Path "HKLM:\SOFTWARE\OpenSSH" `
    -Name DefaultShell `
    -Value $psPath `
    -PropertyType String `
    -Force | Out-Null
Write-Host "Default shell -> $psPath"

if ($PublicKey -ne "") {
    Write-Step "Installing public key for user '$User'"

    # Verify the user exists.
    $userObj = Get-LocalUser -Name $User -ErrorAction SilentlyContinue
    if (-not $userObj) {
        throw "Local user '$User' not found. Create the account first or pass -User <name>."
    }

    # On Windows, admins use a single shared file; non-admins use ~/.ssh/authorized_keys.
    $isAdmin = (Get-LocalGroupMember -Group "Administrators" -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -like "*\$User" }) -ne $null

    if ($isAdmin) {
        $keyPath = "C:\ProgramData\ssh\administrators_authorized_keys"
        Write-Host "User '$User' is in Administrators -> $keyPath"
    } else {
        $userProfile = (Get-CimInstance Win32_UserProfile |
                        Where-Object { $_.LocalPath -like "*\$User" }).LocalPath
        if (-not $userProfile) {
            throw "Could not locate profile directory for '$User'. Have they signed in at least once?"
        }
        $sshDir = Join-Path $userProfile ".ssh"
        if (-not (Test-Path $sshDir)) {
            New-Item -ItemType Directory -Path $sshDir | Out-Null
        }
        $keyPath = Join-Path $sshDir "authorized_keys"
        Write-Host "User '$User' is non-admin -> $keyPath"
    }

    # Append the key if it isn't already present (idempotent).
    $existing = if (Test-Path $keyPath) { Get-Content $keyPath -Raw } else { "" }
    if ($existing -notmatch [Regex]::Escape($PublicKey.Trim())) {
        Add-Content -Path $keyPath -Value $PublicKey.Trim()
        Write-Host "Key appended."
    } else {
        Write-Host "Key already present, skipping."
    }

    # Permissions matter — wrong ACLs cause silent auth failure.
    if ($isAdmin) {
        # administrators_authorized_keys must be readable only by Administrators + SYSTEM.
        icacls $keyPath /inheritance:r | Out-Null
        icacls $keyPath /grant "Administrators:F" "SYSTEM:F" | Out-Null
    } else {
        # ~/.ssh/authorized_keys must be owned by the user and not world-readable.
        icacls $keyPath /inheritance:r | Out-Null
        icacls $keyPath /grant "${User}:F" "SYSTEM:F" "Administrators:F" | Out-Null
    }
    Write-Host "Permissions tightened on $keyPath"
}

Write-Step "Restarting sshd to apply changes"
Restart-Service sshd
Write-Host "sshd restarted."

Write-Step "Connection details"
$hostname = $env:COMPUTERNAME
$ips = (Get-NetIPAddress -AddressFamily IPv4 -PrefixOrigin Dhcp,Manual |
        Where-Object { $_.IPAddress -notlike "169.254.*" -and $_.IPAddress -ne "127.0.0.1" } |
        Select-Object -ExpandProperty IPAddress) -join ", "
Write-Host "Hostname : $hostname"
Write-Host "LAN IPs  : $ips"
Write-Host ""
Write-Host "To connect from your dev machine:"
Write-Host "  ssh $User@<one-of-the-IPs-above>"
Write-Host ""
Write-Host "If you need to reach the server across the public internet, you'll"
Write-Host "need to forward TCP 22 on your router OR use a VPN/Tailscale tunnel."
Write-Host ""
Write-Host "Done." -ForegroundColor Green
