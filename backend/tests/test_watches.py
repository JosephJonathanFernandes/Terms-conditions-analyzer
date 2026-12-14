"""Watchlist tests: snapshots, change detection, events, and ownership."""

import uuid

import pytest

from app.services.extraction_service import ExtractionResult


def _register(client) -> dict:
    email = f"watch_{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    assert (
        client.post("/auth/register", json={"email": email, "password": password}).status_code
        == 201
    )
    token = client.post(
        "/auth/login", json={"email": email, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def stub_url(monkeypatch):
    """Patch URL validation and extraction so tests never touch the network."""
    state = {
        "text": (
            "We collect your personal data.\n\n"
            "You agree to binding arbitration.\n\n"
            "Our liability is limited to the amount you paid."
        ),
        "valid": True,
    }

    def fake_validate(url):
        if not state["valid"]:
            return False, url, "URL is not allowed."
        return True, url, None

    def fake_extract(url):
        return ExtractionResult(
            text=state["text"],
            source_type="url",
            source_url=url,
            filename=url,
        )

    import app.services.watch_service as watch_service_module

    monkeypatch.setattr(watch_service_module, "validate_url", fake_validate)
    monkeypatch.setattr(
        "app.services.extraction_service.extract_url", fake_extract
    )
    return state


def test_watch_requires_sign_in(client, clean_db):
    assert client.get("/api/watches").status_code == 401


def test_create_watch_captures_first_snapshot(client, clean_db, stub_url):
    headers = _register(client)

    res = client.post(
        "/api/watches",
        json={"url": "https://example.com/terms", "label": "Example", "check_interval_days": 7},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    watch = res.json()
    assert watch["url"] == "https://example.com/terms"
    assert watch["label"] == "Example"
    assert watch["last_status"] == "first_check"
    assert watch["last_analysis_id"]
    assert watch["last_checked_at"]

    listed = client.get("/api/watches", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    unread = client.get("/api/watches/unread-count", headers=headers)
    assert unread.json()["count"] == 1

    events = client.get(f"/api/watches/{watch['id']}/events", headers=headers)
    assert events.status_code == 200
    assert len(events.json()) == 1
    assert events.json()[0]["change_type"] == "first_check"
    assert events.json()[0]["diff"] is None


def test_unchanged_and_changed_checks(client, clean_db, stub_url):
    headers = _register(client)
    watch = client.post(
        "/api/watches",
        json={"url": "https://example.com/terms"},
        headers=headers,
    ).json()

    unchanged = client.post(f"/api/watches/{watch['id']}/check", headers=headers)
    assert unchanged.status_code == 200, unchanged.text
    assert unchanged.json()["changed"] is False
    assert unchanged.json()["watch"]["last_status"] == "unchanged"
    assert unchanged.json()["watch"]["unread_events"] == 1
    # Unchanged checks do not create noisy events.
    events = client.get(f"/api/watches/{watch['id']}/events", headers=headers).json()
    assert [event["change_type"] for event in events] == ["first_check"]

    stub_url["text"] = (
        "We collect your personal data.\n\n"
        "You agree to binding arbitration.\n\n"
        "Our liability is limited to the amount you paid in the last thirty days.\n\n"
        "We may share your personal data with advertising partners."
    )
    changed = client.post(f"/api/watches/{watch['id']}/check", headers=headers)
    assert changed.status_code == 200, changed.text
    payload = changed.json()
    assert payload["changed"] is True
    assert payload["watch"]["last_status"] == "changed"
    assert payload["watch"]["unread_events"] == 2
    assert payload["watch"]["last_analysis_id"] != watch["last_analysis_id"]
    assert payload["comparison"]["counts"]["total"] >= 1
    assert payload["comparison"]["counts"]["added"] >= 1

    events = client.get(f"/api/watches/{watch['id']}/events", headers=headers).json()
    assert {event["change_type"] for event in events} == {"first_check", "changed"}
    changed_event = next(event for event in events if event["change_type"] == "changed")
    assert changed_event["diff"]["counts"]["total"] >= 1

    unread = client.get("/api/watches/unread-count", headers=headers)
    assert unread.json()["count"] == 2

    seen = client.post(f"/api/watches/{watch['id']}/events/seen", headers=headers)
    assert seen.status_code == 200
    assert seen.json()["marked"] == 2
    assert client.get("/api/watches/unread-count", headers=headers).json()["count"] == 0


def test_invalid_url_is_rejected(client, clean_db, stub_url):
    headers = _register(client)
    stub_url["valid"] = False

    res = client.post(
        "/api/watches",
        json={"url": "https://example.com/terms"},
        headers=headers,
    )
    assert res.status_code == 400
    assert "not allowed" in res.json()["error"]["message"].lower()


def test_watch_update_and_delete(client, clean_db, stub_url):
    headers = _register(client)
    watch = client.post(
        "/api/watches",
        json={"url": "https://example.com/terms"},
        headers=headers,
    ).json()

    updated = client.patch(
        f"/api/watches/{watch['id']}",
        json={"label": "Renamed", "check_interval_days": 30, "is_active": False},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["label"] == "Renamed"
    assert updated.json()["check_interval_days"] == 30
    assert updated.json()["is_active"] is False

    assert client.delete(f"/api/watches/{watch['id']}", headers=headers).status_code == 200
    assert client.get("/api/watches", headers=headers).json() == []
    assert client.get(f"/api/watches/{watch['id']}", headers=headers).status_code == 404


def test_watches_are_owner_scoped(client, clean_db, stub_url):
    owner = _register(client)
    other = _register(client)
    watch = client.post(
        "/api/watches",
        json={"url": "https://example.com/terms"},
        headers=owner,
    ).json()

    assert client.get(f"/api/watches/{watch['id']}", headers=other).status_code == 404
    assert client.get("/api/watches", headers=other).json() == []
    assert client.post(f"/api/watches/{watch['id']}/check", headers=other).status_code == 404
    assert client.delete(f"/api/watches/{watch['id']}", headers=other).status_code == 404
