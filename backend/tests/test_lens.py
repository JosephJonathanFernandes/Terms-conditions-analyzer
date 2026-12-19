"""Personal priority lens unit and API tests."""

import uuid

from app.services.lens_service import (
    PRIORITY_ORDER,
    build_lens,
    normalize_priorities,
)

BRIEF_TEXT = """
We collect personal information including your name, email address, and device data.
We share your personal data with third-party advertising partners and data brokers.
Your subscription will renew automatically unless you cancel before the renewal date.
You may opt out of binding arbitration within 30 days of accepting these terms.
Our liability is limited to the amount you paid in the last twelve months.
We may change these terms at any time without notice.
"""


def _clause(clause_id, category, risk="HIGH", text=None, confidence=0.9):
    return {
        "id": clause_id,
        "category": category,
        "risk_level": risk,
        "original_text": text or f"Sample {category} clause.",
        "confidence": confidence,
    }


def _register(client):
    email = f"lens_{uuid.uuid4().hex[:8]}@example.com"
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


def test_normalize_priorities_defaults_dedupes_and_validates():
    assert normalize_priorities(None) == list(PRIORITY_ORDER)
    assert normalize_priorities(["PrIvAcY", "privacy", "money"]) == ["privacy", "money"]
    assert normalize_priorities(["", "  "]) == list(PRIORITY_ORDER)

    try:
        normalize_priorities(["privacy", "astrology"])
    except ValueError as exc:
        assert "astrology" in str(exc)
    else:  # pragma: no cover - assertion message
        raise AssertionError("Unknown priority should raise ValueError")


def test_lens_scores_each_priority_from_matching_clauses():
    clauses = [
        _clause(1, "third_party_data_sharing", "HIGH", "We share your data with brokers."),
        _clause(2, "payment_terms", "LOW", "The monthly fee is $9."),
        _clause(3, "arbitration", "HIGH", "You agree to binding arbitration."),
        _clause(4, "liability_limitations", "HIGH", "Our liability is capped."),
    ]
    lens = build_lens({"analysis_id": 7}, clauses, ["privacy", "money", "disputes", "ownership"])

    assert lens["analysis_id"] == 7
    assert lens["selected"] == ["privacy", "money", "disputes", "ownership"]
    by_id = {item["id"]: item for item in lens["priorities"]}

    # HIGH(10) * 1.1 weight = 11 -> 89.
    assert by_id["privacy"]["score"] == 89
    assert by_id["privacy"]["grade"] == "A"
    assert by_id["privacy"]["clause_count"] == 1
    assert by_id["privacy"]["top_clause"]["clause_id"] == 1
    assert by_id["privacy"]["top_clause"]["quote"] == "We share your data with brokers."

    # LOW(1) payment clause only -> 99.
    assert by_id["money"]["score"] == 99
    assert by_id["money"]["top_clause"]["clause_id"] == 2

    # Arbitration + liability both high: 11 + 11 = 22 -> 78.
    assert by_id["disputes"]["score"] == 78
    assert by_id["disputes"]["status"] == "watch"

    # No matching clauses -> clear 100.
    assert by_id["ownership"]["score"] == 100
    assert by_id["ownership"]["status"] == "clear"
    assert by_id["ownership"]["top_clause"] is None
    assert by_id["ownership"]["clause_count"] == 0


def test_lens_overall_is_average_and_picks_weakest():
    clauses = [
        _clause(1, "third_party_data_sharing", "CRITICAL"),  # privacy -> 100 - 18*1.1 = 80
        _clause(2, "arbitration", "CRITICAL"),  # disputes -> 100 - 18*1.15 = 79
    ]
    lens = build_lens({"analysis_id": 1}, clauses, ["privacy", "disputes"])

    assert lens["overall"]["score"] == int(
        round((lens["priorities"][0]["score"] + lens["priorities"][1]["score"]) / 2)
    )
    assert lens["weakest"] == "disputes"
    assert lens["strongest"] == "privacy"
    assert "Disputes & liability" in lens["headline"]
    assert lens["priorities"][0]["status"] in {"clear", "watch", "concern"}
    assert lens["disclaimer"]


def test_priority_concern_status_when_score_is_low():
    clauses = [
        _clause(1, "arbitration", "CRITICAL"),
        _clause(2, "liability_limitations", "CRITICAL"),
        _clause(3, "indemnification", "CRITICAL"),
        _clause(4, "dispute_resolution", "CRITICAL"),
    ]
    lens = build_lens({"analysis_id": 1}, clauses, ["disputes"])
    dispute = lens["priorities"][0]

    assert dispute["score"] < 55
    assert dispute["status"] == "concern"
    assert dispute["status_label"] == "Concern"
    assert lens["overall"]["grade"] == "E"


def test_lens_api_returns_selected_priorities_and_scopes_owner(client, clean_db):
    headers = _register(client)
    analysis = _analyze(client, headers=headers)

    res = client.get(
        f"/api/analysis/{analysis['id']}/lens?priorities=privacy,money", headers=headers
    )
    assert res.status_code == 200, res.text
    lens = res.json()
    assert lens["selected"] == ["privacy", "money"]
    assert [item["id"] for item in lens["priorities"]] == ["privacy", "money"]
    assert 0 <= lens["overall"]["score"] <= 100
    assert lens["overall"]["grade"] in {"A", "B", "C", "D", "E"}
    assert lens["headline"]

    # Defaults to every priority when omitted.
    default = client.get(f"/api/analysis/{analysis['id']}/lens", headers=headers)
    assert default.status_code == 200
    assert default.json()["selected"] == list(PRIORITY_ORDER)

    assert (
        client.get(
            f"/api/analysis/{analysis['id']}/lens?priorities=privacy", headers=headers
        ).status_code
        == 200
    )

    invalid = client.get(
        f"/api/analysis/{analysis['id']}/lens?priorities=privacy,unknown", headers=headers
    )
    assert invalid.status_code == 422

    # Anonymous access is allowed only for anonymously ingested documents.
    assert (
        client.get(f"/api/analysis/{analysis['id']}/lens?priorities=privacy").status_code
        == 404
    )
