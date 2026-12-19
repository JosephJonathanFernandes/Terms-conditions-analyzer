"""Personal priority lens for the Decision Brief.

The overall grade treats every clause equally. Real people do not: a
freelancer may care most about content ownership, while a subscriber cares
about renewal and cancellation. The lens re-weights the same deterministic
clause evidence around a small set of priorities.

Nothing here changes the document itself. It is an explainable second view:
each priority gets its own score, grade, and strongest supporting clause.
"""

from __future__ import annotations

from typing import Iterable, List, Optional

from app.services.brief_service import (
    CATEGORY_META,
    CATEGORY_WEIGHT,
    SEVERITY,
    SEVERITY_RANK,
    grade_for_score,
)

PRIORITY_GROUPS: dict[str, dict] = {
    "privacy": {
        "label": "Privacy & data",
        "description": "What is collected, who receives it, and how long it is kept.",
        "categories": (
            "data_collection",
            "personal_information_usage",
            "third_party_data_sharing",
            "cookies_and_tracking",
            "data_retention",
            "account_deletion",
            "user_rights",
        ),
    },
    "money": {
        "label": "Money & renewal",
        "description": "Prices, billing, automatic renewal, cancellation, and refunds.",
        "categories": (
            "payment_terms",
            "automatic_subscription_renewal",
            "cancellation_and_refunds",
        ),
    },
    "disputes": {
        "label": "Disputes & liability",
        "description": "Arbitration, class actions, liability caps, and indemnity.",
        "categories": (
            "arbitration",
            "dispute_resolution",
            "jurisdiction",
            "liability_limitations",
            "indemnification",
        ),
    },
    "ownership": {
        "label": "Content & ownership",
        "description": "Who owns what you upload and what licence you grant.",
        "categories": (
            "content_ownership",
            "license_granted_to_platform",
            "intellectual_property_rights",
        ),
    },
    "exit": {
        "label": "Exit & changes",
        "description": "Suspension, termination, deletion, and changes to the terms.",
        "categories": (
            "termination_without_notice",
            "account_suspension",
            "unilateral_modification_of_terms",
            "account_deletion",
        ),
    },
}

PRIORITY_ORDER = tuple(PRIORITY_GROUPS)

STATUS_LABELS = {
    "clear": "Clear",
    "watch": "Watch",
    "concern": "Concern",
}

DISCLAIMER = (
    "The priority lens re-weights the clauses ClauseClear detected. It does not "
    "change the document or replace the overall grade, and it is not legal advice."
)


def normalize_priorities(priorities: Optional[Iterable[str]]) -> List[str]:
    """Validate and de-duplicate priority ids, preserving caller order.

    An empty selection means "use every priority".
    """
    if not priorities:
        return list(PRIORITY_ORDER)

    normalized: List[str] = []
    for raw in priorities:
        value = (raw or "").strip().lower()
        if not value:
            continue
        if value not in PRIORITY_GROUPS:
            raise ValueError(f"Unknown priority: {value}")
        if value not in normalized:
            normalized.append(value)
    return normalized or list(PRIORITY_ORDER)


def _status_for(score: int, clause_count: int) -> str:
    if clause_count == 0 or score >= 85:
        return "clear"
    if score >= 70:
        return "watch"
    return "concern"


def _clip(text: str, limit: int = 220) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _priority_result(priority: str, clauses: List[dict]) -> dict:
    group = PRIORITY_GROUPS[priority]
    categories = set(group["categories"])
    matched = [c for c in clauses if c.get("category") in categories]

    # Count each category once, at its highest detected risk, so repeated
    # sentences in one section do not dominate the score.
    highest: dict[str, dict] = {}
    for clause in matched:
        category = clause.get("category", "")
        current = highest.get(category)
        if current is None or SEVERITY_RANK.get(
            clause.get("risk_level", "LOW"), 0
        ) > SEVERITY_RANK.get(current.get("risk_level", "LOW"), 0):
            highest[category] = clause

    penalty = sum(
        SEVERITY.get(clause.get("risk_level", "LOW"), 1)
        * CATEGORY_WEIGHT.get(category, 1.0)
        for category, clause in highest.items()
    )
    score = int(max(0, min(100, round(100 - penalty))))
    grade, verdict = grade_for_score(score)

    ranked = sorted(
        matched,
        key=lambda c: (
            SEVERITY_RANK.get(c.get("risk_level", "LOW"), 0),
            c.get("confidence") or 0,
        ),
        reverse=True,
    )
    top = ranked[0] if ranked else None
    top_clause = None
    if top:
        top_clause = {
            "clause_id": top.get("id"),
            "category": top.get("category"),
            "label": CATEGORY_META.get(top.get("category", ""), {}).get(
                "label", str(top.get("category", "")).replace("_", " ").title()
            ),
            "risk_level": top.get("risk_level"),
            "quote": _clip(top.get("original_text", "")),
        }

    return {
        "id": priority,
        "label": group["label"],
        "description": group["description"],
        "score": score,
        "grade": grade,
        "verdict": verdict,
        "status": _status_for(score, len(matched)),
        "status_label": STATUS_LABELS[_status_for(score, len(matched))],
        "clause_count": len(matched),
        "categories_found": sorted(highest),
        "top_clause": top_clause,
    }


def build_lens(
    brief: dict,
    clauses: List[dict],
    priorities: Optional[Iterable[str]] = None,
) -> dict:
    """Build a personalized view of the brief for the selected priorities."""
    selected = normalize_priorities(priorities)
    items = [_priority_result(priority, clauses) for priority in selected]

    overall_score = int(round(sum(item["score"] for item in items) / len(items)))
    grade, verdict = grade_for_score(overall_score)
    weakest = min(items, key=lambda item: item["score"])
    strongest = max(items, key=lambda item: item["score"])

    if all(item["status"] == "clear" for item in items):
        headline = "No major concerns in the priorities you selected."
    elif weakest["score"] < 70:
        headline = (
            f"{weakest['label']} is your weakest area at "
            f"{weakest['score']}/100."
        )
    else:
        headline = (
            f"Nothing urgent, but {weakest['label']} is worth a closer look "
            f"at {weakest['score']}/100."
        )

    return {
        "analysis_id": brief.get("analysis_id"),
        "selected": selected,
        "priorities": items,
        "overall": {
            "score": overall_score,
            "grade": grade,
            "verdict": verdict,
        },
        "weakest": weakest["id"],
        "strongest": strongest["id"],
        "headline": headline,
        "summary": (
            "A second view of the same clause evidence, weighted toward what "
            "you chose. The document's overall grade is unchanged."
        ),
        "disclaimer": DISCLAIMER,
    }
