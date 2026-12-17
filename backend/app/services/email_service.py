"""Optional SMTP delivery for watch-change digests.

Notifications are opt-in per account. When SMTP is not configured the sweep
still records events in the app; email delivery is simply skipped, so the
default installation stays offline and dependency-free.
"""

from __future__ import annotations

import html
import logging
import smtplib
from email.message import EmailMessage
from typing import Iterable, Optional

from app.config import settings
from app.database.base import SessionLocal
from app.models.user import User
from app.models.watch import WatchedDocument

logger = logging.getLogger("clauseclear.email")

EMAIL_EVENTS = ("changed", "error")


def is_configured() -> bool:
    """Return True when enough SMTP settings exist to attempt delivery."""
    return bool(settings.smtp_host and settings.smtp_from)


def send_email(
    to: str,
    subject: str,
    body_text: str,
    body_html: Optional[str] = None,
) -> bool:
    """Send one message. Returns False when email is not configured."""
    if not is_configured():
        return False

    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body_text)
    if body_html:
        message.add_alternative(body_html, subtype="html")

    _deliver(message)
    return True


def _deliver(message: EmailMessage) -> None:
    """Open an SMTP connection and send the message.

    Kept as a separate function so tests can replace it without opening a
    socket.
    """
    timeout = max(1, settings.smtp_timeout_seconds)
    if settings.smtp_use_ssl:
        client = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=timeout
        )
    else:
        client = smtplib.SMTP(
            settings.smtp_host, settings.smtp_port, timeout=timeout
        )

    with client:
        client.ehlo()
        if settings.smtp_use_tls and not settings.smtp_use_ssl:
            client.starttls()
            client.ehlo()
        if settings.smtp_username:
            client.login(settings.smtp_username, settings.smtp_password or "")
        client.send_message(message)


def _digest_items(results: Iterable[dict]) -> list[dict]:
    items = []
    for result in results:
        event = result.get("event") or {}
        change_type = event.get("change_type")
        if change_type not in EMAIL_EVENTS:
            continue
        watch = result.get("watch") or {}
        items.append(
            {
                "watch_id": watch.get("id"),
                "label": watch.get("label") or watch.get("url") or "Watched policy",
                "url": watch.get("url"),
                "change_type": change_type,
                "summary": event.get("summary") or "The watched page changed.",
                "analysis_id": event.get("analysis_id"),
                "previous_analysis_id": event.get("previous_analysis_id"),
            }
        )
    return items


def send_watch_digests(results: Iterable[dict]) -> int:
    """Send one digest per opted-in owner. Returns the number sent."""
    if not is_configured():
        logger.info("SMTP is not configured; skipping watch email digests.")
        return 0

    items = _digest_items(results)
    if not items:
        return 0

    watch_ids = [item["watch_id"] for item in items if item["watch_id"]]
    if not watch_ids:
        return 0

    with SessionLocal() as db:
        rows = (
            db.query(WatchedDocument, User)
            .join(User, User.id == WatchedDocument.owner_id)
            .filter(
                WatchedDocument.id.in_(watch_ids),
                User.watch_email_notifications.is_(True),
                User.is_active.is_(True),
            )
            .all()
        )
        recipients = {
            watch.id: user.email
            for watch, user in rows
            if user.email
        }

    grouped: dict[str, list[dict]] = {}
    for item in items:
        email = recipients.get(item["watch_id"])
        if email:
            grouped.setdefault(email, []).append(item)

    sent = 0
    for email, owner_items in grouped.items():
        subject, text, html_body = build_watch_digest(owner_items)
        try:
            send_email(email, subject, text, html_body)
            sent += 1
        except Exception as exc:  # noqa: BLE001 - one failure must not stop the sweep
            logger.warning("Could not send watch digest to %s: %s", email, exc)
    return sent


def build_watch_digest(items: list[dict]) -> tuple[str, str, str]:
    """Build the subject, plain-text body, and HTML body for one owner."""
    count = len(items)
    subject = (
        "ClauseClear: 1 watched policy changed"
        if count == 1
        else f"ClauseClear: {count} watched policies need attention"
    )

    text_lines = [
        "Hi,",
        "",
        "ClauseClear checked the terms pages you watch and found updates:",
        "",
    ]
    html_items = []
    for index, item in enumerate(items, start=1):
        label = item.get("label") or "Watched policy"
        url = item.get("url") or ""
        summary = item.get("summary") or ""
        analysis_id = item.get("analysis_id")
        previous_id = item.get("previous_analysis_id")
        report_url = (
            f"{settings.frontend_url.rstrip('/')}/results/{analysis_id}"
            if analysis_id
            else None
        )
        text_lines.extend(
            [
                f"{index}. {label} — {item.get('change_type')}",
                f"   {url}",
                f"   {summary}",
            ]
        )
        if report_url:
            text_lines.append(f"   Report: {report_url}")
        if analysis_id and previous_id:
            text_lines.append(
                "   Compare: "
                f"{settings.frontend_url.rstrip('/')}/compare?a={previous_id}&b={analysis_id}"
            )
        text_lines.append("")

        html_items.append(
            "<li style=\"margin:0 0 16px\">"
            f"<strong>{html.escape(label)}</strong> "
            f"<span style=\"color:#64748b\">({html.escape(str(item.get('change_type')))})</span>"
            f"<br><a href=\"{html.escape(url)}\" style=\"color:#2563eb\">{html.escape(url)}</a>"
            f"<p style=\"margin:6px 0;color:#334155\">{html.escape(summary)}</p>"
            + (
                f"<a href=\"{html.escape(report_url)}\" style=\"color:#2563eb\">Open report</a>"
                if report_url
                else ""
            )
            + "</li>"
        )

    watchlist_url = f"{settings.frontend_url.rstrip('/')}/watchlist"
    text_lines.extend(
        [
            f"Review all watches: {watchlist_url}",
            "",
            "You are receiving this because you enabled email alerts in ClauseClear.",
            "Turn them off at any time from the Watchlist page.",
            "",
            "ClauseClear provides informational explanations only, not legal advice.",
        ]
    )
    text = "\n".join(text_lines)

    html_body = f"""<!doctype html>
<html>
  <body style="margin:0;padding:24px;background:#f8fafc;font-family:Inter,Segoe UI,Arial,sans-serif;color:#0f172a">
    <div style="max-width:620px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;padding:24px">
      <p style="margin:0 0 4px;font-size:11px;font-weight:700;letter-spacing:1.6px;color:#64748b">CLAUSECLEAR</p>
      <h1 style="margin:0 0 8px;font-size:20px">Watched terms changed</h1>
      <p style="margin:0 0 18px;color:#475569">ClauseClear found updates in {count} watched {"page" if count == 1 else "pages"}.</p>
      <ul style="padding-left:20px;margin:0">{''.join(html_items)}</ul>
      <p style="margin:20px 0 0"><a href="{html.escape(watchlist_url)}" style="display:inline-block;background:#2563eb;color:#fff;text-decoration:none;padding:10px 16px;border-radius:8px;font-weight:600">Review your watchlist</a></p>
      <p style="margin:20px 0 0;font-size:12px;color:#64748b">You are receiving this because you enabled email alerts in ClauseClear. Turn them off at any time from the Watchlist page.</p>
      <p style="margin:8px 0 0;font-size:11px;color:#94a3b8">Informational explanations only — not legal advice.</p>
    </div>
  </body>
</html>"""
    return subject, text, html_body
