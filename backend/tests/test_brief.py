"""Decision Brief and rights-letter API tests."""

import uuid

BRIEF_TEXT = """
We collect personal information such as your name, email address, and device data.

We may share your personal data with third-party advertising partners and data brokers.

Your subscription will renew automatically unless you cancel at least 14 days before the renewal date.

You may opt out of binding arbitration within 30 days of accepting these terms.

We retain your personal data for 24 months after your account is closed.

You have the right to access, correct, and delete your personal information.

This policy is intended to comply with the GDPR and the California Consumer Privacy Act (CCPA).

We may change these terms at any time without notice.

Our liability is limited to the amount you paid in the last twelve months.

You can delete your account from the account settings page.
"""


def _register(client):
    email = f"brief_{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    assert client.post("/auth/register", json={"email": email, "password": password}).status_code == 201
    token = client.post("/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _analyze(client, headers=None, text=BRIEF_TEXT):
    ingest = client.post("/api/ingest/text", data={"text": text}, headers=headers)
    assert ingest.status_code == 200, ingest.text
    doc_id = ingest.json()["document_id"]
    analysis = client.post("/api/analyze", json={"document_id": doc_id}, headers=headers)
    assert analysis.status_code == 200, analysis.text
    return doc_id, analysis.json()


def test_brief_contains_actionable_sections(client, clean_db):
    _, analysis = _analyze(client)
    res = client.get(f"/api/analysis/{analysis['id']}/brief")
    assert res.status_code == 200, res.text
    brief = res.json()

    assert 0 <= brief["score"] <= 100
    assert brief["grade"] in {"A", "B", "C", "D", "E"}
    assert brief["top_concerns"]
    assert brief["actions"]
    assert brief["questions_to_ask"]
    assert brief["stats"]["total_clauses"] >= 5

    labels = {deadline["label"] for deadline in brief["deadlines"]}
    assert "Arbitration opt-out window" in labels
    assert "Renewal notice deadline" in labels
    assert "Data retention period" in labels

    frameworks = set(brief["rights"]["frameworks"])
    assert "gdpr" in frameworks
    assert "ccpa" in frameworks
    assert any("delete" in item["right"].lower() for item in brief["rights"]["items"])

    risk_ids = {risk["id"] for risk in brief["compound_risks"]}
    assert "no_effective_remedy" in risk_ids
    assert "data_maximization" in risk_ids
    for risk in brief["compound_risks"]:
        assert risk["clauses"] and risk["recommended_action"]


def test_brief_is_owner_scoped(client, clean_db):
    headers = _register(client)
    _, analysis = _analyze(client, headers=headers)

    assert client.get(f"/api/analysis/{analysis['id']}/brief").status_code == 404
    assert client.get(f"/api/analysis/{analysis['id']}/brief", headers=headers).status_code == 200


def test_rights_letter_gdpr_and_ccpa(client, clean_db):
    headers = _register(client)
    _, analysis = _analyze(client, headers=headers)
    url = f"/api/analysis/{analysis['id']}/rights-letter"

    gdpr = client.get(f"{url}?framework=gdpr&name=Ada&email=ada@example.com", headers=headers)
    assert gdpr.status_code == 200, gdpr.text
    gdpr_body = gdpr.json()
    assert "GDPR" in gdpr_body["subject"]
    assert "Article 15" in gdpr_body["body"]
    assert "Ada" in gdpr_body["body"]
    assert "one month" in gdpr_body["body"]

    ccpa = client.get(f"{url}?framework=ccpa", headers=headers)
    assert ccpa.status_code == 200, ccpa.text
    assert "45 days" in ccpa.json()["body"]
    assert "California" in ccpa.json()["body"]

    download = client.get(f"{url}?framework=gdpr&download=true", headers=headers)
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]
    assert "GDPR" in download.text

    bad = client.get(f"{url}?framework=other", headers=headers)
    assert bad.status_code == 422


def test_rights_letter_lgpd_and_pipeda(client, clean_db):
    headers = _register(client)
    _, analysis = _analyze(client, headers=headers)
    url = f"/api/analysis/{analysis['id']}/rights-letter"

    lgpd = client.get(f"{url}?framework=lgpd&name=Ada&email=ada@example.com", headers=headers)
    assert lgpd.status_code == 200, lgpd.text
    lgpd_body = lgpd.json()
    assert lgpd_body["framework"] == "lgpd"
    assert "LGPD" in lgpd_body["subject"]
    assert "Article 18" in lgpd_body["body"]
    assert "15 days" in lgpd_body["body"]
    assert "ANPD" in lgpd_body["body"]
    assert lgpd_body["filename"] == f"clauseclear-lgpd-request-{analysis['id']}.txt"

    pipeda = client.get(f"{url}?framework=pipeda&name=Ada", headers=headers)
    assert pipeda.status_code == 200, pipeda.text
    pipeda_body = pipeda.json()
    assert pipeda_body["framework"] == "pipeda"
    assert "PIPEDA" in pipeda_body["subject"]
    assert "Principle 4.9" in pipeda_body["body"]
    assert "30 days" in pipeda_body["body"]
    assert "Privacy Commissioner of Canada" in pipeda_body["body"]
    assert pipeda_body["filename"] == f"clauseclear-pipeda-request-{analysis['id']}.txt"


def test_brief_detects_lgpd_and_pipeda_frameworks(client, clean_db):
    text = """
We collect personal information such as your name and email address.

This policy is intended to comply with Brazil's LGPD and Canada's PIPEDA.
"""
    _, analysis = _analyze(client, text=text)
    res = client.get(f"/api/analysis/{analysis['id']}/brief")
    assert res.status_code == 200, res.text
    rights = res.json()["rights"]
    assert {"lgpd", "pipeda"}.issubset(set(rights["frameworks"]))

    rights_text = " ".join(item["right"] for item in rights["items"])
    assert "Revoke consent" in rights_text
    assert "Withdraw consent" in rights_text


def test_brief_contact_negotiation_letter_and_calendar(client, clean_db):
    headers = _register(client)
    text = BRIEF_TEXT + (
        "\nFor privacy requests, email privacy@example.com or legal@example.com."
        "\nRegistered address: 123 Main Street, Springfield, IL 62704."
    )
    _, analysis = _analyze(client, headers=headers, text=text)

    brief = client.get(f"/api/analysis/{analysis['id']}/brief", headers=headers).json()
    assert brief["contact"]["emails"][0] == "privacy@example.com"
    assert "123 Main Street" in brief["contact"]["address"]

    letter = client.get(
        f"/api/analysis/{analysis['id']}/negotiation-letter?name=Ada&email=ada@example.com",
        headers=headers,
    )
    assert letter.status_code == 200, letter.text
    payload = letter.json()
    assert payload["framework"] == "negotiation"
    assert "Requested changes" in payload["subject"]
    assert "mandatory arbitration" in payload["body"].lower()
    assert "Ada" in payload["body"]
    assert "privacy@example.com" in payload["body"]

    download = client.get(
        f"/api/analysis/{analysis['id']}/negotiation-letter?download=true",
        headers=headers,
    )
    assert download.status_code == 200
    assert "attachment" in download.headers["content-disposition"]

    calendar = client.get(
        f"/api/analysis/{analysis['id']}/deadlines.ics", headers=headers
    )
    assert calendar.status_code == 200, calendar.text
    assert calendar.headers["content-type"].startswith("text/calendar")
    assert "attachment" in calendar.headers["content-disposition"]
    assert "BEGIN:VCALENDAR" in calendar.text
    assert "BEGIN:VEVENT" in calendar.text
    assert "DTSTART;VALUE=DATE:" in calendar.text
    assert "Arbitration opt-out window" in calendar.text
    assert "END:VCALENDAR" in calendar.text


def test_report_exports_include_brief(client, clean_db):
    headers = _register(client)
    _, analysis = _analyze(client, headers=headers)

    txt = client.get(f"/api/report/{analysis['id']}/txt", headers=headers)
    assert txt.status_code == 200
    assert "Decision Brief" in txt.text
    assert "Action plan" in txt.text
    assert "Evidence table" in txt.text

    payload = client.get(f"/api/report/{analysis['id']}/json", headers=headers)
    assert payload.status_code == 200
    assert payload.json()["brief"]["grade"]

    pdf = client.get(f"/api/report/{analysis['id']}/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")


def test_clause_and_document_analysis_endpoints(client, clean_db):
    doc_id, analysis = _analyze(client)
    clause_id = analysis["clauses"][0]["id"]

    clause = client.get(f"/api/clauses/{clause_id}")
    assert clause.status_code == 200
    assert clause.json()["analysis_id"] == analysis["id"]
    assert "related_clauses" in clause.json()

    by_document = client.get(f"/api/documents/{doc_id}/analysis")
    assert by_document.status_code == 200
    assert by_document.json()["id"] == analysis["id"]

    assert client.get("/api/clauses/99999").status_code == 404
