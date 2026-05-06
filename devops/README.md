# DevOps — Windows Server Deployment

Self-contained, single-script deployment for the Roblox charts scraper.
Everything runs on the server itself — no SSH orchestration required.

## Why self-hosted

Major cloud providers (Render, Railway, Fly, AWS, GCP) share IP ranges that
target sites can — and do — blacklist wholesale. A scraper running from a
residential or owned-IP server is far less likely to get rate-limited or
blocked at the network layer.

## What ships

| File | Purpose |
| --- | --- |
| [`setup.ps1`](setup.ps1) | One-shot, idempotent setup. Run once on the server, re-run after `git pull`. |
| [`run-relentless.ps1`](run-relentless.ps1) | Wrapper Task Scheduler invokes daily. Logs to `logs\`. |
| [`01-setup-openssh.ps1`](01-setup-openssh.ps1) | Optional. Enable SSH for remote admin. |

The Python side that powers it:

| File | Purpose |
| --- | --- |
| [`charts/notifier.py`](../charts/notifier.py) | Microsoft Graph email sender. Best-effort — failures here never crash the scrape. |
| [`charts/scripts/run_daily_notified.py`](../charts/scripts/run_daily_notified.py) | Production entry point. Wraps `run_relentless` with start / end / error emails. |

## Prerequisites on the server

- **Python 3.13+** installed and on PATH
- **Git for Windows** installed
- **MongoDB Atlas connection string** (or any reachable Mongo) — local Mongo isn't an option from a hosted server
- **Microsoft Graph App Registration** with `Mail.Send` **application** permission (admin-consented), plus a real licensed mailbox to send from

## One-time setup

```powershell
# 1. Clone the repo
mkdir C:\Scrapers
cd C:\Scrapers
git clone https://github.com/karlinfinitydragonstudios/roblox-charts-scraper.git

# 2. Run setup (elevated PowerShell)
cd C:\Scrapers\roblox-charts-scraper\devops
.\setup.ps1

# 3. Fill in .env
notepad C:\Scrapers\roblox-charts-scraper\.env

# 4. Test manually (does NOT wait for the scheduled time)
& C:\Scrapers\roblox-charts-scraper\devops\run-relentless.ps1
```

You should receive a "Started" email immediately. Check
`C:\Scrapers\roblox-charts-scraper\logs\` for the run output.

## What `setup.ps1` does

Idempotent — safe to re-run any time.

1. Verifies Python is on PATH
2. Creates `.venv` (or recreates with `-Force`)
3. Installs `requirements.txt` into the venv
4. Copies `.env.example` to `.env` if missing (will not overwrite)
5. Validates required env vars are present (does not print values)
6. Creates `logs\` directory
7. Registers (or replaces) scheduled task `RobloxCharts` via `schtasks`
   - **Every 2 weeks on Monday at 04:00 server local time** (override below)
   - Runs as `SYSTEM` (no password needed, no profile path surprises)
   - Highest privileges
   - Action: invokes `run-relentless.ps1` via PowerShell
   - Migration: removes the legacy `RobloxChartsDaily` task if it exists from
     a prior install

Customizing:

```powershell
.\setup.ps1 -StartTime "12:00"            # Run at noon server local time
.\setup.ps1 -DayOfWeek "FRI"              # Run on Fridays instead of Mondays
.\setup.ps1 -RunAsUser "Administrator"    # Prompts for password
.\setup.ps1 -Force                        # Rebuild venv from scratch
.\setup.ps1 -TaskName "RobloxBiweekly"    # Different task name
```

## Required `.env` keys

```ini
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/

GRAPH_TENANT_ID=...
GRAPH_CLIENT_ID=...
GRAPH_CLIENT_SECRET=...
GRAPH_SENDER_MAILBOX=noreply@yourdomain.com
GRAPH_RECIPIENTS=ops@yourdomain.com,you@yourdomain.com
```

`setup.ps1` will warn (but not fail) if any of these are missing or empty.

## Notifications

You'll get three kinds of emails:

- **Started** — fires at the beginning of every run
- **Completed** — fires when the relentless loop reaches `is_done()` (or
  exhausts `max-iterations`). Includes stats: charts scraped, charts failed,
  unique games found, games enriched, total duration.
- **FAILED** — fires only on a *catastrophic* uncaught exception in the
  pipeline wrapper. Per-job failures (which `--relentless` retries silently)
  do **not** trigger emails.

If Graph credentials are missing or mail send fails, the notifier logs to
stdout/log file but does **not** crash the scraper.

## Logs

Each run writes to `logs\relentless_YYYYMMDD_HHMMSS.log` via
`Start-Transcript`. They accumulate forever — set up a rotation or
periodic cleanup if disk is a concern.

## Updating after a code change

```powershell
cd C:\Scrapers\roblox-charts-scraper
git pull
cd devops
.\setup.ps1   # refreshes deps + scheduled task
```

## Inspecting the scheduled task

```powershell
schtasks /query /tn RobloxCharts /v /fo LIST
schtasks /run /tn RobloxCharts      # fire it now
schtasks /delete /tn RobloxCharts /f # remove it
```

## Optional: SSH for remote admin

If you want to manage the server from your dev machine without RDP:

```powershell
.\01-setup-openssh.ps1 -User Administrator -PublicKey "<your-dev-pubkey>"
```

Not required for deployment — `setup.ps1` is self-contained.
