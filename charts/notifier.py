"""
Microsoft Graph email notifier for the scraper.

Best-effort: failures here log a warning but never crash the scraper.
Reads credentials from environment (loaded via python-dotenv).

Required env vars:
    GRAPH_TENANT_ID
    GRAPH_CLIENT_ID
    GRAPH_CLIENT_SECRET
    GRAPH_SENDER_MAILBOX     # mailbox emails are sent FROM
    GRAPH_RECIPIENTS         # comma-separated list

The Azure App Registration needs Mail.Send APPLICATION permission
(not delegated) with admin consent granted.
"""

import os
import socket
import traceback

import requests
from dotenv import load_dotenv

load_dotenv()

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
TOKEN_URL = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"


class NotifierConfigError(Exception):
    """Raised when required env vars are missing."""


def _required(key: str) -> str:
    val = (os.environ.get(key) or "").strip()
    if not val:
        raise NotifierConfigError(f"Missing env var: {key}")
    return val


def _get_token() -> str:
    tenant = _required("GRAPH_TENANT_ID")
    response = requests.post(
        TOKEN_URL.format(tenant=tenant),
        data={
            "client_id": _required("GRAPH_CLIENT_ID"),
            "client_secret": _required("GRAPH_CLIENT_SECRET"),
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def _send_email(subject: str, html_body: str) -> None:
    token = _get_token()
    sender = _required("GRAPH_SENDER_MAILBOX")
    recipients_raw = _required("GRAPH_RECIPIENTS")
    recipients = [
        {"emailAddress": {"address": addr.strip()}}
        for addr in recipients_raw.split(",")
        if addr.strip()
    ]
    if not recipients:
        raise NotifierConfigError("GRAPH_RECIPIENTS resolved to empty list")

    response = requests.post(
        f"{GRAPH_BASE}/users/{sender}/sendMail",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={
            "message": {
                "subject": subject,
                "body": {"contentType": "HTML", "content": html_body},
                "toRecipients": recipients,
            },
            "saveToSentItems": "false",
        },
        timeout=30,
    )
    response.raise_for_status()


def _safe_send(subject: str, body: str) -> None:
    """Send an email, swallowing all errors. Notifications are best-effort."""
    try:
        _send_email(subject, body)
        print(f"[notifier] Sent: {subject}")
    except Exception as exc:
        print(f"[notifier] FAILED to send '{subject}': {exc!r}")


def _hostname() -> str:
    try:
        return socket.gethostname()
    except Exception:
        return "unknown"


def notify_start(date: str) -> None:
    body = f"""
    <p>The Roblox charts scraper has <b>started</b> for date <b>{date}</b>.</p>
    <p>Server: {_hostname()}</p>
    """
    _safe_send(f"[Roblox Scraper] Started — {date}", body)


def notify_end(date: str, stats: dict) -> None:
    duration = int(stats.get("duration_seconds", 0) or 0)
    hours, remainder = divmod(duration, 3600)
    minutes = remainder // 60
    body = f"""
    <p>The Roblox charts scraper <b>completed</b> for date <b>{date}</b>.</p>
    <ul>
        <li>Charts scraped: {stats.get('charts_scraped', 0):,}</li>
        <li>Charts failed: {stats.get('charts_failed', 0):,}</li>
        <li>Unique games found: {stats.get('unique_games_found', 0):,}</li>
        <li>Games enriched: {stats.get('games_enriched', 0):,}</li>
        <li>Duration: {hours}h {minutes}m</li>
    </ul>
    <p>Server: {_hostname()}</p>
    """
    _safe_send(f"[Roblox Scraper] Completed — {date}", body)


def notify_error(date: str, error: BaseException) -> None:
    tb = "".join(traceback.format_exception(type(error), error, error.__traceback__))
    body = f"""
    <p>The Roblox charts scraper <b>crashed</b> for date <b>{date}</b>.</p>
    <pre style="background:#f4f4f4; padding:1em; overflow:auto; font-family:Consolas,monospace; font-size:12px;">{tb}</pre>
    <p>Server: {_hostname()}</p>
    """
    _safe_send(f"[Roblox Scraper] FAILED — {date}", body)
