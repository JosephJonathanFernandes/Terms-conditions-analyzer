"""Watch email preference and digest tests."""

import uuid

from app.config import settings
from app.services import email_service


def _register(client) -> tuple[dict, str]:
    email = f"digest_{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    assert (
        client.post("/auth/register", json={"email": email, "password": password}).status_code
        == 201
    )
    token = client.post(
        "/auth/login", json={"email": email, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, email


def test_notification_preferences_api(client, clean_db):
    headers, email = _register(client)

    current = client.get("/api/watches/notifications", headers=headers)
    assert current.status_code == 200
    assert current.json() == {"enabled": False, "email": email}

    enabled = client.patch(
        "/api/watches/notifications", json={"enabled": True}, headers=headers
    )
    assert enabled.status_code == 200
    assert enabled.json()["enabled"] is True

    assert (
        client.get("/api/watches/notifications", headers=headers).json()["enabled"]
        is True
    )
    assert client.get("/api/watches/notifications").status_code == 401


def test_build_watch_digest_contains_links_and_escapes_html():
    items = [
        {
            "label": "Example <Terms>",
            "url": "https://example.com/terms?x=1&y=2",
            "change_type": "changed",
            "summary": "Arbitration clause added.",
            "analysis_id": 12,
            "previous_analysis_id": 11,
        },
        {
            "label": "Other",
            "url": "https://other.example/privacy",
            "change_type": "error",
            "summary": "Check failed.",
            "analysis_id": None,
            "previous_analysis_id": None,
        },
    ]
    subject, text, html_body = email_service.build_watch_digest(items)

    assert "2 watched policies" in subject
    assert "Example <Terms>" in text
    assert "https://example.com/terms?x=1&y=2" in text
    assert "/results/12" in text
    assert "/compare?a=11&b=12" in text
    assert "Example &lt;Terms&gt;" in html_body
    assert "Check failed." in html_body


def test_send_watch_digests_only_to_opted_in_users(client, clean_db, monkeypatch):
    from app.database.base import SessionLocal
    from app.models.user import User
    from app.models.watch import WatchedDocument

    db = SessionLocal()
    try:
        opted_in = User(
            email=f"optin_{uuid.uuid4().hex[:8]}@example.com",
            watch_email_notifications=True,
        )
        opted_out = User(
            email=f"optout_{uuid.uuid4().hex[:8]}@example.com",
            watch_email_notifications=False,
        )
        db.add_all([opted_in, opted_out])
        db.commit()
        db.refresh(opted_in)
        db.refresh(opted_out)

        first = WatchedDocument(
            owner_id=opted_in.id,
            url="https://optin.example/terms",
            label="Opted in",
            last_status="changed",
        )
        second = WatchedDocument(
            owner_id=opted_out.id,
            url="https://optout.example/terms",
            label="Opted out",
            last_status="changed",
        )
        db.add_all([first, second])
        db.commit()
        db.refresh(first)
        db.refresh(second)
        first_id, second_id = first.id, second.id
        opted_in_email = opted_in.email
    finally:
        db.close()

    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "smtp_from", "ClauseClear <no-reply@example.com>")

    sent = []
    monkeypatch.setattr(
        email_service,
        "send_email",
        lambda to, subject, text, html=None: sent.append((to, subject, text)) or True,
    )

    results = [
        {
            "watch": {"id": first_id, "url": "https://optin.example/terms", "label": "Opted in"},
            "event": {
                "change_type": "changed",
                "summary": "Terms updated.",
                "analysis_id": 4,
                "previous_analysis_id": 3,
            },
            "changed": True,
        },
        {
            "watch": {"id": second_id, "url": "https://optout.example/terms", "label": "Opted out"},
            "event": {
                "change_type": "changed",
                "summary": "Terms updated.",
                "analysis_id": 5,
                "previous_analysis_id": 4,
            },
            "changed": True,
        },
        {
            "watch": {"id": first_id, "url": "https://optin.example/terms", "label": "Opted in"},
            "event": {"change_type": "first_check", "summary": "Baseline saved."},
            "changed": False,
        },
    ]

    count = email_service.send_watch_digests(results)
    assert count == 1
    assert len(sent) == 1
    to, subject, text = sent[0]
    assert to == opted_in_email
    assert "1 watched policy" in subject
    assert "Opted in" in text
    assert "Opted out" not in text
