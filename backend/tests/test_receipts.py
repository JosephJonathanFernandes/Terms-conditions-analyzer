"""Terms Receipt signing, verification, and API tests."""

import hashlib
import json
import uuid

from app.services.receipt_service import (
    RECEIPT_VERSION,
    SIGNATURE_ALGORITHM,
    build_receipt,
    document_hash,
    verify_receipt,
)

BRIEF_TEXT = """
We collect personal information such as your name, email address, and device data.
We may share your personal data with third-party advertising partners.
You agree to binding arbitration for all disputes.
We retain your personal data for 24 months.
"""

BRIEF = {
    "analysis_id": 42,
    "document": {
        "id": 4,
        "filename": "example-terms.txt",
        "source_type": "url",
        "source_url": "https://example.com/terms",
        "uploaded_at": "2026-12-01T00:00:00Z",
    },
    "grade": "C",
    "score": 61,
    "risk_distribution": {"LOW": 1, "MEDIUM": 0, "HIGH": 1, "CRITICAL": 0},
    "top_concerns": [
        {"category": "arbitration"},
        {"category": "data_collection"},
    ],
    "stats": {"total_clauses": 4},
}


def _register(client):
    email = f"receipt_{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    assert client.post("/auth/register", json={"email": email, "password": password}).status_code == 201
    token = client.post("/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _analyze(client, headers=None, text=BRIEF_TEXT):
    ingest = client.post("/api/ingest/text", data={"text": text}, headers=headers)
    assert ingest.status_code == 200, ingest.text
    analysis = client.post(
        "/api/analyze", json={"document_id": ingest.json()["document_id"]}, headers=headers
    )
    assert analysis.status_code == 200, analysis.text
    return analysis.json()


def test_receipt_is_signed_and_verifies():
    receipt = build_receipt(BRIEF, "the exact terms text", secret="test-secret")

    assert receipt["receipt_version"] == RECEIPT_VERSION
    assert receipt["signature_algorithm"] == SIGNATURE_ALGORITHM
    assert receipt["document_sha256"] == hashlib.sha256(b"the exact terms text").hexdigest()
    assert receipt["clause_count"] == 4
    assert receipt["grade"] == "C"
    assert receipt["score"] == 61
    assert receipt["top_categories"] == ["arbitration", "data_collection"]
    assert receipt["document"]["source_url"] == "https://example.com/terms"
    assert len(receipt["signature"]) == 64

    result = verify_receipt(receipt, secret="test-secret")
    assert result["valid"] is True
    assert result["analysis_id"] == 42
    assert result["grade"] == "C"
    assert result["clause_count"] == 4
    assert result["document_sha256"] == receipt["document_sha256"]


def test_receipt_detects_tampering_and_wrong_secret():
    receipt = build_receipt(BRIEF, "the exact terms text", secret="test-secret")

    for field, value in (
        ("grade", "A"),
        ("score", 99),
        ("clause_count", 0),
        ("document_sha256", "0" * 64),
        ("document", {**receipt["document"], "filename": "other.txt"}),
        ("issued_at", "2000-01-01T00:00:00+00:00"),
    ):
        result = verify_receipt({**receipt, field: value}, secret="test-secret")
        assert result["valid"] is False, field
        assert "Signature does not match" in result["reason"]

    wrong = verify_receipt(receipt, secret="different-secret")
    assert wrong["valid"] is False
    assert "Signature does not match" in wrong["reason"]

    assert verify_receipt(receipt, secret="test-secret")["valid"] is True


def test_receipt_rejects_malformed_inputs():
    receipt = build_receipt(BRIEF, "text", secret="s")

    assert verify_receipt("not-a-dict", secret="s")["valid"] is False
    assert verify_receipt({}, secret="s")["valid"] is False
    assert verify_receipt({**receipt, "receipt_version": 999}, secret="s")["valid"] is False
    assert verify_receipt({**receipt, "signature_algorithm": "MD5"}, secret="s")["valid"] is False
    assert verify_receipt({**receipt, "signature": ""}, secret="s")["valid"] is False
    missing = {key: value for key, value in receipt.items() if key != "grade"}
    assert verify_receipt(missing, secret="s")["valid"] is False


def test_receipt_without_optional_fields_still_signs():
    minimal = {"analysis_id": 1, "grade": "A", "score": 100, "stats": {}, "document": {}}
    receipt = build_receipt(minimal, None, secret="s")

    assert receipt["document_sha256"] == document_hash("")
    assert receipt["clause_count"] == 0
    assert receipt["top_categories"] == []
    assert verify_receipt(receipt, secret="s")["valid"] is True


def test_receipt_api_issue_download_and_public_verify(client, clean_db):
    headers = _register(client)
    analysis = _analyze(client, headers=headers)
    url = f"/api/analysis/{analysis['id']}/receipt"

    res = client.get(url, headers=headers)
    assert res.status_code == 200, res.text
    receipt = res.json()
    assert receipt["analysis_id"] == analysis["id"]
    assert receipt["document"]["filename"]
    assert receipt["signature"]
    assert receipt["document_sha256"]

    # Public verification works with no account.
    verified = client.post("/api/receipts/verify", json={"receipt": receipt})
    assert verified.status_code == 200, verified.text
    assert verified.json()["valid"] is True

    # Tampered receipts fail verification but still return 200 with a reason.
    tampered = {**receipt, "grade": "A"}
    failed = client.post("/api/receipts/verify", json={"receipt": tampered})
    assert failed.status_code == 200
    assert failed.json()["valid"] is False

    invalid = client.post("/api/receipts/verify", json={"receipt": {}})
    assert invalid.status_code == 200
    assert invalid.json()["valid"] is False

    assert client.post("/api/receipts/verify", json={}).status_code == 422

    download = client.get(f"{url}?download=true", headers=headers)
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]
    assert "clauseclear-receipt-" in download.headers["content-disposition"]
    parsed = json.loads(download.content)
    assert parsed["signature"]
    assert parsed["receipt_version"] == receipt["receipt_version"]
    assert (
        client.post("/api/receipts/verify", json={"receipt": parsed}).json()["valid"]
        is True
    )

    assert client.get(url).status_code == 404


def test_receipt_api_owner_scoping(client, clean_db):
    owner = _register(client)
    other = _register(client)
    analysis = _analyze(client, headers=owner)

    assert client.get(f"/api/analysis/{analysis['id']}/receipt").status_code == 404
    assert (
        client.get(
            f"/api/analysis/{analysis['id']}/receipt", headers=other
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/analysis/{analysis['id']}/receipt", headers=owner
        ).status_code
        == 200
    )
