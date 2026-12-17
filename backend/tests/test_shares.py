"""Share link tests: creation, public read, expiry, revocation, ownership."""

import uuid
from datetime import datetime, timedelta


def _register(client) -> dict:
    email = f"share_{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    assert (
        client.post("/auth/register", json={"email": email, "password": password}).status_code
        == 201
    )
    token = client.post(
        "/auth/login", json={"email": email, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _analysis(client, headers: dict) -> dict:
    ingest = client.post(
        "/api/ingest/text",
        data={
            "text": (
                "We collect your personal data.\n\n"
                "We may share your personal data with third-party partners.\n\n"
                "You agree to binding arbitration."
            )
        },
        headers=headers,
    )
    assert ingest.status_code == 200, ingest.text
    analysis = client.post(
        "/api/analyze", json={"document_id": ingest.json()["document_id"]}, headers=headers
    )
    assert analysis.status_code == 200, analysis.text
    return analysis.json()


def test_share_requires_sign_in(client, clean_db):
    headers = _register(client)
    analysis = _analysis(client, headers)

    res = client.post(f"/api/analysis/{analysis['id']}/share", json={"expires_in_days": 30})
    assert res.status_code == 401


def test_share_create_list_read_and_revoke(client, clean_db):
    headers = _register(client)
    analysis = _analysis(client, headers)

    created = client.post(
        f"/api/analysis/{analysis['id']}/share",
        json={"expires_in_days": 30},
        headers=headers,
    )
    assert created.status_code == 200, created.text
    share = created.json()
    assert share["token"]
    assert share["url"].endswith(f"/share/{share['token']}")
    assert share["view_count"] == 0

    listed = client.get(f"/api/analysis/{analysis['id']}/shares", headers=headers)
    assert listed.status_code == 200
    assert [item["token"] for item in listed.json()] == [share["token"]]

    public = client.get(f"/api/shared/{share['token']}")
    assert public.status_code == 200, public.text
    payload = public.json()
    assert payload["analysis"]["id"] == analysis["id"]
    assert payload["brief"]["grade"]
    assert payload["share"]["view_count"] == 1

    again = client.get(f"/api/shared/{share['token']}")
    assert again.json()["share"]["view_count"] == 2

    revoked = client.delete(f"/api/shares/{share['token']}", headers=headers)
    assert revoked.status_code == 200
    assert client.get(f"/api/shared/{share['token']}").status_code == 404


def test_share_badge_svg_does_not_count_as_a_view(client, clean_db):
    headers = _register(client)
    analysis = _analysis(client, headers)
    share = client.post(
        f"/api/analysis/{analysis['id']}/share",
        json={"expires_in_days": 30},
        headers=headers,
    ).json()

    badge = client.get(f"/api/shared/{share['token']}/badge.svg")
    assert badge.status_code == 200, badge.text
    assert badge.headers["content-type"].startswith("image/svg+xml")
    assert "<svg" in badge.text
    assert "CLAUSECLEAR" in badge.text
    assert "Grade" in badge.text
    assert "100" in badge.text

    # Loading the badge is not a report view.
    report = client.get(f"/api/shared/{share['token']}")
    assert report.json()["share"]["view_count"] == 1

    assert (
        client.delete(f"/api/shares/{share['token']}", headers=headers).status_code
        == 200
    )
    assert client.get(f"/api/shared/{share['token']}/badge.svg").status_code == 404


def test_share_is_owner_scoped(client, clean_db):
    owner = _register(client)
    other = _register(client)
    analysis = _analysis(client, owner)

    assert (
        client.post(
            f"/api/analysis/{analysis['id']}/share",
            json={"expires_in_days": 30},
            headers=other,
        ).status_code
        == 404
    )

    share = client.post(
        f"/api/analysis/{analysis['id']}/share",
        json={"expires_in_days": 30},
        headers=owner,
    ).json()

    # A different signed-in user cannot revoke the link.
    assert client.delete(f"/api/shares/{share['token']}", headers=other).status_code == 404
    assert client.get(f"/api/shared/{share['token']}").status_code == 200


def test_expired_share_is_not_found(client, clean_db):
    headers = _register(client)
    analysis = _analysis(client, headers)
    share = client.post(
        f"/api/analysis/{analysis['id']}/share",
        json={"expires_in_days": 1},
        headers=headers,
    ).json()

    from app.database.base import SessionLocal
    from app.models.share import AnalysisShare

    db = SessionLocal()
    try:
        row = db.query(AnalysisShare).filter(AnalysisShare.token == share["token"]).first()
        row.expires_at = datetime.utcnow() - timedelta(minutes=1)
        db.commit()
    finally:
        db.close()

    assert client.get(f"/api/shared/{share['token']}").status_code == 404


def test_unknown_share_token_is_not_found(client, clean_db):
    assert client.get("/api/shared/not-a-real-token").status_code == 404
