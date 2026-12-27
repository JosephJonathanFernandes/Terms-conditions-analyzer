"""Saved report preference API tests (Decision Brief defaults)."""

import uuid


def _register(client) -> dict:
    email = f"prefs_{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    assert (
        client.post("/auth/register", json={"email": email, "password": password}).status_code
        == 201
    )
    token = client.post(
        "/auth/login", json={"email": email, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _payload(**overrides) -> dict:
    payload = {
        "default_format": "pdf",
        "rights_framework": None,
        "lens_priorities": ["privacy", "money", "disputes", "ownership", "exit"],
    }
    payload.update(overrides)
    return payload


def test_report_preferences_require_sign_in(client, clean_db):
    assert client.get("/api/preferences/report").status_code == 401
    assert client.put("/api/preferences/report", json=_payload()).status_code == 401


def test_get_report_preferences_returns_defaults(client, clean_db):
    headers = _register(client)

    res = client.get("/api/preferences/report", headers=headers)
    assert res.status_code == 200
    assert res.json() == {
        "default_format": "pdf",
        "rights_framework": None,
        "lens_priorities": ["privacy", "money", "disputes", "ownership", "exit"],
        "updated_at": None,
    }


def test_put_report_preferences_persists_and_replaces(client, clean_db):
    headers = _register(client)

    saved = client.put(
        "/api/preferences/report",
        json=_payload(
            default_format="txt",
            rights_framework="lgpd",
            lens_priorities=["privacy", "money"],
        ),
        headers=headers,
    )
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["default_format"] == "txt"
    assert body["rights_framework"] == "lgpd"
    assert body["lens_priorities"] == ["privacy", "money"]
    assert body["updated_at"] is not None

    fetched = client.get("/api/preferences/report", headers=headers).json()
    assert fetched == body

    replaced = client.put(
        "/api/preferences/report",
        json=_payload(
            default_format="json",
            rights_framework=None,
            lens_priorities=["disputes"],
        ),
        headers=headers,
    )
    assert replaced.status_code == 200
    assert replaced.json()["default_format"] == "json"
    assert replaced.json()["rights_framework"] is None
    assert replaced.json()["lens_priorities"] == ["disputes"]


def test_put_report_preferences_normalizes_priority_selection(client, clean_db):
    headers = _register(client)

    res = client.put(
        "/api/preferences/report",
        json=_payload(lens_priorities=["exit", "privacy", "exit"]),
        headers=headers,
    )
    assert res.status_code == 200, res.text
    assert res.json()["lens_priorities"] == ["privacy", "exit"]


def test_put_report_preferences_rejects_invalid_values(client, clean_db):
    headers = _register(client)
    invalid_payloads = [
        _payload(default_format="docx"),
        _payload(rights_framework="hipaa"),
        _payload(lens_priorities=["security"]),
        _payload(lens_priorities=[]),
        {"default_format": "pdf", "rights_framework": None},
    ]
    for payload in invalid_payloads:
        res = client.put("/api/preferences/report", json=payload, headers=headers)
        assert res.status_code == 422, payload
    assert client.get("/api/preferences/report", headers=headers).json()["updated_at"] is None


def test_report_preferences_are_isolated_per_user(client, clean_db):
    first = _register(client)
    second = _register(client)

    assert (
        client.put(
            "/api/preferences/report",
            json=_payload(default_format="json", rights_framework="pipeda"),
            headers=first,
        ).status_code
        == 200
    )

    other = client.get("/api/preferences/report", headers=second).json()
    assert other["default_format"] == "pdf"
    assert other["rights_framework"] is None

    assert (
        client.put(
            "/api/preferences/report",
            json=_payload(default_format="txt", rights_framework="ccpa"),
            headers=second,
        ).status_code
        == 200
    )
    mine = client.get("/api/preferences/report", headers=first).json()
    assert mine["default_format"] == "json"
    assert mine["rights_framework"] == "pipeda"
