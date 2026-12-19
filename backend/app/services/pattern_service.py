"""Cross-clause "compounding risk" pattern detection.

A single clause can look manageable in isolation. Two or three clauses read
together can create a much bigger problem — for example, mandatory
arbitration combined with a liability cap and a class-action waiver can leave
a consumer with no practical way to recover a charge.

This module encodes those combinations as deterministic rules over the
detected clause categories. Every hit cites the clauses that triggered it so
the output stays explainable and reproducible. No LLM is used.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional

SEVERITY_RANK = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}

CATEGORY_LABELS = {
    "data_collection": "Data collection",
    "personal_information_usage": "Use of personal information",
    "third_party_data_sharing": "Third-party data sharing",
    "cookies_and_tracking": "Cookies and tracking",
    "data_retention": "Data retention",
    "account_deletion": "Account deletion",
    "user_rights": "Your rights",
    "payment_terms": "Payment terms",
    "automatic_subscription_renewal": "Automatic renewal",
    "cancellation_and_refunds": "Cancellation and refunds",
    "intellectual_property_rights": "Intellectual property",
    "content_ownership": "Content ownership",
    "license_granted_to_platform": "License you grant",
    "account_suspension": "Account suspension",
    "termination_without_notice": "Termination",
    "liability_limitations": "Liability limits",
    "indemnification": "Indemnification",
    "arbitration": "Arbitration",
    "jurisdiction": "Governing law",
    "dispute_resolution": "Dispute resolution",
    "unilateral_modification_of_terms": "Changing the terms",
}


@dataclass(frozen=True)
class CompoundPattern:
    """A rule that fires when every category group has at least one match."""

    id: str
    title: str
    severity: str
    groups: tuple[tuple[str, ...], ...]
    summary: str
    why_it_matters: str
    recommended_action: str


PATTERNS: tuple[CompoundPattern, ...] = (
    CompoundPattern(
        id="no_effective_remedy",
        title="No practical path to challenge a charge",
        severity="CRITICAL",
        groups=(("arbitration", "dispute_resolution"), ("liability_limitations",)),
        summary=(
            "Dispute terms steer claims away from court while a liability cap "
            "limits what you could recover."
        ),
        why_it_matters=(
            "Each clause looks narrow on its own. Together they can leave you "
            "without a realistic way to recover money if something goes wrong."
        ),
        recommended_action=(
            "Check the arbitration opt-out window now and decide whether the "
            "remaining recourse is acceptable before you pay."
        ),
    ),
    CompoundPattern(
        id="consent_by_continued_use",
        title="Terms can change while you keep using the service",
        severity="HIGH",
        groups=(
            ("unilateral_modification_of_terms",),
            ("account_suspension", "termination_without_notice"),
        ),
        summary=(
            "The company can rewrite the agreement and can suspend or terminate "
            "accounts if you object."
        ),
        why_it_matters=(
            "A right to change terms is much stronger when the company also "
            "controls continued access, because objecting may mean losing the service."
        ),
        recommended_action=(
            "Save a dated copy of the current terms and check how much notice "
            "you get before changes take effect."
        ),
    ),
    CompoundPattern(
        id="subscription_lock_in",
        title="Renewal and payment terms can lock you in",
        severity="HIGH",
        groups=(
            ("automatic_subscription_renewal",),
            ("cancellation_and_refunds", "payment_terms"),
        ),
        summary=(
            "Automatic renewal combines with payment or cancellation terms that "
            "may make leaving costly."
        ),
        why_it_matters=(
            "Forgetting a single deadline can trigger another charge, and a narrow "
            "cancellation or refund window can make that charge hard to undo."
        ),
        recommended_action=(
            "Find the cancellation deadline, set a reminder before renewal, and "
            "check whether unused time is refundable."
        ),
    ),
    CompoundPattern(
        id="silent_price_changes",
        title="Prices or billing terms can change while you stay subscribed",
        severity="HIGH",
        groups=(
            ("unilateral_modification_of_terms",),
            ("payment_terms", "automatic_subscription_renewal"),
        ),
        summary=(
            "The company can modify the agreement while payment or renewal terms "
            "keep charging you."
        ),
        why_it_matters=(
            "A general right to change the terms can reach pricing and billing "
            "rules unless the document promises notice or a chance to cancel."
        ),
        recommended_action=(
            "Note the notice period for changes and the deadline to cancel before "
            "the next charge."
        ),
    ),
    CompoundPattern(
        id="data_maximization",
        title="Your data can be collected and passed to third parties",
        severity="HIGH",
        groups=(
            ("third_party_data_sharing",),
            (
                "data_collection",
                "personal_information_usage",
                "cookies_and_tracking",
            ),
        ),
        summary=(
            "Collection, use, or tracking terms combine with third-party sharing."
        ),
        why_it_matters=(
            "Information gathered across the service can reach partners or data "
            "brokers. Each extra source or recipient broadens who holds your data."
        ),
        recommended_action=(
            "Check whether you can limit sharing or opt out, and send a "
            "do-not-sell request if the policy offers one."
        ),
    ),
    CompoundPattern(
        id="content_hostage",
        title="Broad rights to your content with unclear control",
        severity="HIGH",
        groups=(
            ("license_granted_to_platform",),
            ("content_ownership", "termination_without_notice"),
        ),
        summary=(
            "You grant the platform rights to your content while ownership or "
            "termination terms leave its fate unclear."
        ),
        why_it_matters=(
            "A broad content license can outlast your account if deletion and "
            "termination terms do not clearly end it."
        ),
        recommended_action=(
            "Check whether the license ends when you delete your content and "
            "whether you can export it first."
        ),
    ),
    CompoundPattern(
        id="exit_friction",
        title="Leaving may be harder than joining",
        severity="MEDIUM",
        groups=(
            ("termination_without_notice", "account_suspension"),
            ("account_deletion", "data_retention"),
        ),
        summary=(
            "The company can end access quickly while deletion or retention terms "
            "may keep your data."
        ),
        why_it_matters=(
            "Asymmetric exit terms can leave you locked out before you can "
            "recover data or move to another service."
        ),
        recommended_action=(
            "Export the data you need now, save the deletion steps, and note the "
            "retention period."
        ),
    ),
)


def _group_hit(present: set[str], group: Iterable[str]) -> Optional[str]:
    for category in group:
        if category in present:
            return category
    return None


def _clause_quote(clause: dict, limit: int = 200) -> str:
    text = " ".join((clause.get("original_text") or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def build_compound_risks(clauses: List[dict], limit: int = 5) -> List[dict]:
    """Return compounding risks whose required clause groups are all present.

    Results are ordered by severity and then by pattern definition order.
    Each result cites up to four supporting clauses so the user can verify
    why the combination fired.
    """
    present = {c.get("category") for c in clauses if c.get("category")}
    results: List[dict] = []

    for order, pattern in enumerate(PATTERNS):
        matched: List[str] = []
        for group in pattern.groups:
            hit = _group_hit(present, group)
            if not hit:
                break
            matched.append(hit)
        else:
            matched_set = set(matched)
            supporting = [
                clause
                for clause in clauses
                if clause.get("category") in matched_set
            ]
            supporting.sort(
                key=lambda c: (
                    SEVERITY_RANK.get(c.get("risk_level", "LOW"), 0),
                    c.get("confidence") or 0,
                ),
                reverse=True,
            )
            results.append(
                {
                    "_order": order,
                    "id": pattern.id,
                    "title": pattern.title,
                    "severity": pattern.severity,
                    "summary": pattern.summary,
                    "why_it_matters": pattern.why_it_matters,
                    "recommended_action": pattern.recommended_action,
                    "categories": matched,
                    "clauses": [
                        {
                            "clause_id": clause.get("id"),
                            "category": clause.get("category"),
                            "label": CATEGORY_LABELS.get(
                                clause.get("category", ""),
                                str(clause.get("category", "")).replace("_", " ").title(),
                            ),
                            "risk_level": clause.get("risk_level"),
                            "quote": _clause_quote(clause),
                        }
                        for clause in supporting[:4]
                    ],
                }
            )

    results.sort(
        key=lambda item: (
            -SEVERITY_RANK.get(item["severity"], 0),
            item["_order"],
        )
    )
    for item in results:
        item.pop("_order", None)
    return results[:limit]
