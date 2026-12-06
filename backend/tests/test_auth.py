"""Authentication endpoint tests."""

import uuid


def _email() -> str:
    return f"user_{uuid.uuid4().hex[:8]}@example.com"


def test_register_login_and_me(client, clean_db):
    email = _email()
    password = "correct-horse-battery"

    r = client.post(
        "/auth/register",
        json={"email": email, "password": password, "username": "tester"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"] == email
    assert body["role"] == "user"
    assert body["is_active"] is True

    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    assert token

    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    assert r.json()["email"] == email


def test_register_normalizes_email(client, clean_db):
    email = _email()
    r = client.post(
        "/auth/register",
        json={"email": f"  {email.upper()}  ", "password": "password123"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["email"] == email

    r = client.post(
        "/auth/login", json={"email": email.upper(), "password": "password123"}
    )
    assert r.status_code == 200, r.text


def test_register_duplicate_email(client, clean_db):
    email = _email()
    payload = {"email": email, "password": "password123"}
    assert client.post("/auth/register", json=payload).status_code == 201
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 400
    assert "already" in r.json()["error"]["message"].lower()


def test_register_rejects_short_password(client, clean_db):
    r = client.post(
        "/auth/register", json={"email": _email(), "password": "short"}
    )
    assert r.status_code == 422


def test_register_rejects_password_over_bcrypt_limit(client, clean_db):
    r = client.post(
        "/auth/register", json={"email": _email(), "password": "a" * 100}
    )
    assert r.status_code == 422


def test_login_wrong_password(client, clean_db):
    email = _email()
    assert (
        client.post(
            "/auth/register", json={"email": email, "password": "password123"}
        ).status_code
        == 201
    )
    r = client.post("/auth/login", json={"email": email, "password": "wrongpass1"})
    assert r.status_code == 401


def test_me_requires_token(client, clean_db):
    assert client.get("/auth/me").status_code == 401


def test_logout(client, clean_db):
    assert client.post("/auth/logout").status_code == 200


def test_list_providers(client, clean_db):
    r = client.get("/auth/providers")
    assert r.status_code == 200
    names = {p["name"] for p in r.json()}
    assert names == {"google", "github"}


def test_authenticated_data_is_scoped_by_owner(client, clean_db):
    email = _email()
    password = "password123"
    assert (
        client.post(
            "/auth/register", json={"email": email, "password": password}
        ).status_code
        == 201
    )
    token = client.post(
        "/auth/login", json={"email": email, "password": password}
    ).json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}

    # Anonymous ingestion is owned by nobody.
    assert client.post("/api/ingest/text", data={"text": "anonymous terms " * 20}).status_code == 200

    # Authenticated ingestion is owned by the user.
    r = client.post(
        "/api/ingest/text",
        data={"text": "authenticated terms " * 20},
        headers=auth,
    )
    assert r.status_code == 200, r.text
    owned_document_id = r.json()["document_id"]

    anon_docs = client.get("/api/documents").json()
    assert anon_docs["total"] == 1

    user_docs = client.get("/api/documents", headers=auth).json()
    assert user_docs["total"] == 1

    r = client.post(
        "/api/analyze", json={"document_id": owned_document_id}, headers=auth
    )
    assert r.status_code == 200, r.text
    analysis_id = r.json()["id"]

    # The anonymous client cannot see the authenticated user's analysis.
    assert client.get(f"/api/analysis/{analysis_id}").status_code == 404
    assert client.get(f"/api/analysis/{analysis_id}", headers=auth).status_code == 200

    assert len(client.get("/api/history").json()) == 0
    assert len(client.get("/api/history", headers=auth).json()) == 1
