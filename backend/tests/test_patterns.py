"""Unit tests for cross-clause compounding risk patterns."""

from app.services.pattern_service import PATTERNS, build_compound_risks


def _clause(clause_id, category, risk="HIGH", text=None, confidence=0.9):
    return {
        "id": clause_id,
        "category": category,
        "risk_level": risk,
        "original_text": text or f"Sample {category} clause language.",
        "confidence": confidence,
    }


def test_arbitration_plus_liability_cap_triggers_no_effective_remedy():
    clauses = [
        _clause(1, "arbitration", "HIGH", "You agree to binding arbitration."),
        _clause(2, "liability_limitations", "HIGH", "Our liability is capped at $50."),
    ]
    risks = build_compound_risks(clauses)

    assert [risk["id"] for risk in risks] == ["no_effective_remedy"]
    risk = risks[0]
    assert risk["severity"] == "CRITICAL"
    assert risk["categories"] == ["arbitration", "liability_limitations"]
    assert [c["clause_id"] for c in risk["clauses"]] == [1, 2]
    assert "binding arbitration" in risk["clauses"][0]["quote"]
    assert risk["recommended_action"]


def test_unilateral_changes_plus_payment_terms_triggers_price_pattern():
    clauses = [
        _clause(3, "unilateral_modification_of_terms", "MEDIUM"),
        _clause(4, "payment_terms", "MEDIUM"),
    ]
    ids = [risk["id"] for risk in build_compound_risks(clauses)]

    assert "silent_price_changes" in ids


def test_sharing_plus_tracking_triggers_data_maximization():
    clauses = [
        _clause(5, "third_party_data_sharing", "HIGH"),
        _clause(6, "cookies_and_tracking", "MEDIUM"),
    ]
    risks = build_compound_risks(clauses)

    assert [risk["id"] for risk in risks] == ["data_maximization"]
    assert set(risks[0]["categories"]) == {
        "third_party_data_sharing",
        "cookies_and_tracking",
    }


def test_single_clause_does_not_trigger_compound_patterns():
    assert build_compound_risks([_clause(7, "arbitration", "HIGH")]) == []
    assert build_compound_risks([]) == []


def test_supported_patterns_are_unique_and_well_formed():
    ids = [pattern.id for pattern in PATTERNS]
    assert len(ids) == len(set(ids))
    for pattern in PATTERNS:
        assert pattern.severity in {"CRITICAL", "HIGH", "MEDIUM"}
        assert pattern.groups
        assert pattern.summary and pattern.why_it_matters and pattern.recommended_action


def test_results_are_sorted_by_severity_and_limit_applies():
    clauses = [
        # exit_friction (MEDIUM)
        _clause(10, "termination_without_notice", "MEDIUM"),
        _clause(11, "account_deletion", "MEDIUM"),
        # data_maximization (HIGH)
        _clause(12, "third_party_data_sharing", "HIGH"),
        _clause(13, "data_collection", "MEDIUM"),
        # no_effective_remedy (CRITICAL)
        _clause(14, "arbitration", "HIGH"),
        _clause(15, "liability_limitations", "HIGH"),
    ]
    risks = build_compound_risks(clauses)

    assert risks[0]["id"] == "no_effective_remedy"
    assert risks[0]["severity"] == "CRITICAL"
    assert risks[-1]["severity"] == "MEDIUM"
    assert len(build_compound_risks(clauses, limit=1)) == 1


def test_long_clause_quotes_are_clipped():
    clauses = [
        _clause(20, "arbitration", "HIGH", "arbitration " * 60),
        _clause(21, "liability_limitations", "HIGH"),
    ]
    risks = build_compound_risks(clauses)
    quote = risks[0]["clauses"][0]["quote"]

    assert len(quote) <= 200
    assert quote.endswith("…")
