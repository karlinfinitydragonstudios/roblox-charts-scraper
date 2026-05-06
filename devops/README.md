# DevOps — Windows Server Deployment

End-to-end setup for running the Roblox charts scraper on a self-hosted
Windows server with Microsoft Graph email notifications.

## Why self-hosted

Major cloud providers (Render, Railway, Fly, AWS, GCP) share IP ranges that
target sites can — and do — blacklist wholesale. A scraper running from a
residential or owned-IP server is far less likely to get rate-limited or
blocked at the network layer.

## Step 1 — Set up OpenSSH on the server

This is the only step that requires hands-on-keyboard at the server console.
Everything after is driven from your dev machine over SSH.

### 1a. Generate an SSH keypair on your dev machine (if you don't already have one)

```powershell
ssh-keygen -t ed25519 -C "your-email@example.com"
```

Accept the default path. Then copy your public key to the clipboard:

```powershell
Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub | Set-Clipboard
```

### 1b. Run the OpenSSH setup script on the server

Copy [`01-setup-openssh.ps1`](01-setup-openssh.ps1) to the server (USB stick,
RDP shared clipboard, OneDrive — whatever's easiest) and run it from an
**elevated PowerShell** (right-click → Run as Administrator):

```powershell
# Option A — install your public key in one shot
.\01-setup-openssh.ps1 -User "Administrator" -PublicKey "ssh-ed25519 AAAA... your-email@example.com"

# Option B — configure the daemon now, install the key manually later
.\01-setup-openssh.ps1
```

The script will:
- Install the OpenSSH Server Windows capability
- Start sshd and set it to auto-start on boot
- Open Windows Firewall TCP port 22
- Set the default SSH shell to PowerShell
- Install your public key in the right location (different for admin vs
  non-admin users — this trips up most guides)
- Print the server's hostname and LAN IPs

### 1c. Test the connection from your dev machine

```powershell
ssh <user>@<server-ip>
```

You should land in a PowerShell prompt without being asked for a password.

### 1d. If the server is across the public internet

Either:
- Forward TCP 22 on your router to the server's LAN IP (and ideally restrict
  the source IP to your dev machine's WAN IP)
- Or use a zero-config VPN like Tailscale — no port forwarding, more secure

## Steps 2–4 — Coming next

Once SSH works, the remaining setup is automated from your dev machine:

- `02-bootstrap-server.ps1` — installs Python+Git, clones the repo, creates
  the venv, installs dependencies
- `03-install-scheduled-task.ps1` — registers the daily `schtasks` entry
- `run-relentless.ps1` — the wrapper Task Scheduler invokes (logs +
  notification hooks)
- `charts/notifier.py` + `charts/scripts/run_daily_notified.py` — Graph API
  email sender + the entry point that wires it up

These will be added in the next pass after you confirm SSH access works and
hand over the Microsoft Graph credentials.
