"""Comparison engine tests: matching by category and text similarity."""

from app.services.comparison_service import compare


def _clause(
    clause_id: int,
    analysis_id: int,
    category: str,
    text: str,
    risk: str = "MEDIUM",
) -> dict:
    return {
        "id": clause_id,
        "analysis_id": analysis_id,
        "category": category,
        "original_text": text,
        "risk_level": risk,
    }


def _analysis(analysis_id: int, clauses: list[dict]) -> dict:
    return {"id": analysis_id, "clauses": clauses}


def test_identical_documents_with_different_ids_have_no_changes():
    a = _analysis(
        1,
        [
            _clause(10, 1, "data_collection", "We collect your personal data."),
            _clause(11, 1, "arbitration", "You agree to binding arbitration."),
        ],
    )
    b = _analysis(
        2,
        [
            _clause(20, 2, "data_collection", "We collect your personal data."),
            _clause(21, 2, "arbitration", "You agree to binding arbitration."),
        ],
    )

    result = compare(a, b)

    assert result["counts"] == {"added": 0, "removed": 0, "modified": 0, "total": 0}
    assert result["impact_summary"].startswith("No significant clause differences")


def test_rewritten_clause_is_modified_and_reports_risk_delta():
    a = _analysis(
        1,
        [
            _clause(
                10,
                1,
                "liability_limitations",
                "Our liability is limited to the amount you paid in the last twelve months.",
                "MEDIUM",
            )
        ],
    )
    b = _analysis(
        2,
        [
            _clause(
                20,
                2,
                "liability_limitations",
                "Our liability is limited to the amount you paid in the last thirty days.",
                "HIGH",
            )
        ],
    )

    result = compare(a, b)

    assert result["counts"]["modified"] == 1
    assert result["counts"]["added"] == 0
    assert result["counts"]["removed"] == 0
    item = result["modified"][0]
    assert item["change_type"] == "modified"
    assert item["risk_level_a"] == "MEDIUM"
    assert item["risk_level_b"] == "HIGH"
    assert item["risk_delta"] == 1
    assert item["similarity"] >= 0.55
    assert "liability" in item["text_a"].lower()


def test_added_and_removed_clauses_are_detected_across_analyses():
    a = _analysis(
        1,
        [
            _clause(10, 1, "data_collection", "We collect your personal data."),
            _clause(11, 1, "cookies_and_tracking", "We use cookies to track you."),
        ],
    )
    b = _analysis(
        2,
        [
            _clause(20, 2, "data_collection", "We collect your personal data."),
            _clause(21, 2, "arbitration", "You agree to binding arbitration."),
        ],
    )

    result = compare(a, b)

    assert [item["category"] for item in result["added"]] == ["arbitration"]
    assert [item["category"] for item in result["removed"]] == ["cookies_and_tracking"]
    assert result["counts"]["added"] == 1
    assert result["counts"]["removed"] == 1
    assert "1 new clause(s) added" in result["impact_summary"]


def test_risk_changes_count_escalations():
    a = _analysis(
        1,
        [
            _clause(10, 1, "third_party_data_sharing", "We share your data with partners.", "MEDIUM"),
            _clause(11, 1, "liability_limitations", "We are not liable for any damages.", "HIGH"),
        ],
    )
    b = _analysis(
        2,
        [
            _clause(20, 2, "third_party_data_sharing", "We share your data with partners and brokers.", "CRITICAL"),
            _clause(21, 2, "liability_limitations", "We are not liable for indirect or consequential damages.", "HIGH"),
        ],
    )

    result = compare(a, b)

    assert result["risk_changes"]["escalated"] == 1
    assert result["risk_changes"]["reduced"] == 0
    assert result["risk_changes"]["unchanged"] == 1


def test_compare_endpoint_uses_content_not_clause_ids(client, clean_db):
    first = client.post(
        "/api/ingest/text",
        data={
            "text": (
                "We collect your personal data.\n\n"
                "We use cookies to track your activity across websites.\n\n"
                "You agree to binding arbitration for any dispute."
            )
        },
    )
    assert first.status_code == 200, first.text
    analysis_a = client.post(
        "/api/analyze", json={"document_id": first.json()["document_id"]}
    ).json()

    second = client.post(
        "/api/ingest/text",
        data={
            "text": (
                "We collect your personal data.\n\n"
                "You agree to binding arbitration for any dispute.\n\n"
                "We may share your personal data with advertising partners."
            )
        },
    )
    assert second.status_code == 200, second.text
    analysis_b = client.post(
        "/api/analyze", json={"document_id": second.json()["document_id"]}
    ).json()

    res = client.post(
        "/api/compare",
        json={"analysis_id_a": analysis_a["id"], "analysis_id_b": analysis_b["id"]},
    )
    assert res.status_code == 200, res.text
    result = res.json()

    # The data-collection and arbitration clauses exist in both documents, so
    # they must not be reported as added or removed merely because their
    # database ids differ.
    touched = {item["category"] for item in result["added"] + result["removed"]}
    assert "data_collection" not in touched
    assert "arbitration" not in touched
    assert "third_party_data_sharing" in touched
    assert "cookies_and_tracking" in touched
    assert result["counts"]["total"] >= 2
