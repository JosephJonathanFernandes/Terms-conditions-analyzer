"""Deterministic Decision Brief generator.

Turns a completed analysis into a one-page, evidence-linked action plan:
a transparent safety score, the clauses that matter most, concrete next
steps, deadlines, money terms, and the data rights that may apply.

Every field is derived from rules over the document and its detected clauses.
No LLM is required, so the brief is reproducible, explainable, and safe to
share.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.services.pattern_service import build_compound_risks

CATEGORY_META: Dict[str, Dict[str, str]] = {
    "data_collection": {
        "label": "Data collection",
        "why": "It defines what personal information the service gathers about you.",
        "action": "Check the list of data collected and decide whether you are comfortable providing it.",
        "short": "Review what data is collected",
    },
    "personal_information_usage": {
        "label": "Use of personal information",
        "why": "Your data may be used for marketing, profiling, or purposes beyond the core service.",
        "action": "Look for an opt-out from marketing or non-essential uses.",
        "short": "Limit non-essential use of your data",
    },
    "third_party_data_sharing": {
        "label": "Third-party data sharing",
        "why": "Your information may be disclosed to partners, vendors, or data brokers.",
        "action": "Check who receives your data and submit an opt-out or do-not-sell request if available.",
        "short": "Opt out of data sharing where possible",
    },
    "cookies_and_tracking": {
        "label": "Cookies and tracking",
        "why": "Cookies and pixels can follow your activity across sites.",
        "action": "Open the cookie settings and reject non-essential tracking.",
        "short": "Adjust cookie and tracking settings",
    },
    "data_retention": {
        "label": "Data retention",
        "why": "It controls how long the company keeps your information.",
        "action": "Note the retention period and whether deletion is available on request.",
        "short": "Note how long your data is kept",
    },
    "account_deletion": {
        "label": "Account deletion",
        "why": "It explains how to remove your account and data.",
        "action": "Save the deletion instructions before you need them.",
        "short": "Save the account deletion steps",
    },
    "user_rights": {
        "label": "Your rights",
        "why": "It describes access, correction, deletion, and objection rights.",
        "action": "Keep the contact method for exercising these rights.",
        "short": "Note how to exercise your rights",
    },
    "payment_terms": {
        "label": "Payment terms",
        "why": "It sets prices, billing dates, and financial obligations.",
        "action": "Note the amount, billing cycle, and any late-payment consequences.",
        "short": "Note charges and billing dates",
    },
    "automatic_subscription_renewal": {
        "label": "Automatic renewal",
        "why": "The subscription can renew and charge you unless you cancel in time.",
        "action": "Set a calendar reminder before the renewal or cancellation deadline.",
        "short": "Set a cancellation reminder",
    },
    "cancellation_and_refunds": {
        "label": "Cancellation and refunds",
        "why": "It determines whether you can cancel and get money back.",
        "action": "Check the cancellation method and the refund window before paying.",
        "short": "Check the cancellation and refund window",
    },
    "intellectual_property_rights": {
        "label": "Intellectual property",
        "why": "It defines ownership and permitted use of the service and its content.",
        "action": "Review any restrictions on copying, scraping, or commercial use.",
        "short": "Review intellectual-property restrictions",
    },
    "content_ownership": {
        "label": "Content ownership",
        "why": "It clarifies who owns the content you upload.",
        "action": "Confirm that you keep ownership of your own content.",
        "short": "Check who owns your content",
    },
    "license_granted_to_platform": {
        "label": "License you grant",
        "why": "You may be giving the platform broad rights to use, host, or reproduce your content.",
        "action": "Review the scope, duration, and purpose of the license you grant.",
        "short": "Review the license you grant",
    },
    "account_suspension": {
        "label": "Account suspension",
        "why": "The service can suspend your account under stated conditions.",
        "action": "Check what triggers suspension and whether you can appeal.",
        "short": "Understand suspension triggers",
    },
    "termination_without_notice": {
        "label": "Termination",
        "why": "The company may close your account with little or no warning.",
        "action": "Note whether notice is promised and whether you can export your data first.",
        "short": "Note termination and notice rights",
    },
    "liability_limitations": {
        "label": "Liability limits",
        "why": "It limits what the company must pay if something goes wrong.",
        "action": "Understand the cap on the company's liability and any exceptions.",
        "short": "Understand your limited recourse",
    },
    "indemnification": {
        "label": "Indemnification",
        "why": "You may have to cover the company's losses or legal costs.",
        "action": "Review exactly which claims you must indemnify and any exceptions.",
        "short": "Note your indemnity obligation",
    },
    "arbitration": {
        "label": "Arbitration",
        "why": "Disputes may be decided by a private arbitrator instead of a court.",
        "action": "Check for an opt-out window and send a written opt-out if you want to preserve court rights.",
        "short": "Check the arbitration opt-out window",
    },
    "jurisdiction": {
        "label": "Governing law",
        "why": "It determines which laws and courts apply to the agreement.",
        "action": "Note the governing law and venue, especially if you live elsewhere.",
        "short": "Note the governing law and venue",
    },
    "dispute_resolution": {
        "label": "Dispute resolution",
        "why": "It can limit class actions, jury trials, or where you can bring a claim.",
        "action": "Review any class-action waiver and the steps required to dispute a charge.",
        "short": "Review the dispute process",
    },
    "unilateral_modification_of_terms": {
        "label": "Changing the terms",
        "why": "The company may change the agreement without your explicit consent.",
        "action": "Save a dated copy and re-check the terms before relying on them.",
        "short": "Watch for future term changes",
    },
}

SEVERITY = {"CRITICAL": 18, "HIGH": 10, "MEDIUM": 4, "LOW": 1}
SEVERITY_RANK = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
CATEGORY_WEIGHT = {
    "indemnification": 1.2,
    "arbitration": 1.15,
    "liability_limitations": 1.1,
    "third_party_data_sharing": 1.1,
    "license_granted_to_platform": 1.05,
    "unilateral_modification_of_terms": 1.05,
}
POSITIVE_CREDIT = {
    "user_rights": 3,
    "account_deletion": 2,
    "cancellation_and_refunds": 2,
    "data_retention": 1,
    "jurisdiction": 1,
}

POSITIVE_MESSAGES = {
    "user_rights": "The document describes ways to access, correct, or object to the use of your data.",
    "account_deletion": "There is a stated process for deleting or closing your account.",
    "cancellation_and_refunds": "Cancellation and refund terms are disclosed, so you can check them before paying.",
    "data_retention": "A retention period is disclosed, which makes the data practice more transparent.",
    "jurisdiction": "Governing law and venue are stated, so you know which rules apply.",
}

DEADLINE_KEYWORDS = [
    (("opt out", "opt-out", "arbitration"), "Arbitration opt-out window"),
    (("renew", "renewal", "auto-renew"), "Renewal notice deadline"),
    (("cancel", "cancellation"), "Cancellation notice deadline"),
    (("refund", "return", "money-back"), "Refund or return window"),
    (("delete", "deletion", "erasure", "remove your data"), "Data deletion window"),
    (("retain", "retention", "keep", "storage period"), "Data retention period"),
    (("trial", "free trial"), "Free trial period"),
    (("notice", "notify", "change", "modify"), "Notice period for changes"),
    (("respond", "response", "reply"), "Response window"),
    (("terminate", "termination"), "Termination notice period"),
]

RIGHTS_KEYWORDS = {
    "gdpr": ("gdpr", "general data protection regulation", "data subject", "eea", "european economic area"),
    "ccpa": ("ccpa", "cpra", "california consumer privacy", "california resident", "do not sell"),
    "lgpd": ("lgpd", "lei geral de proteção de dados", "brazil"),
    "pipeda": ("pipeda", "personal information protection and electronic documents act", "canada"),
}

DISCLAIMER = (
    "ClauseClear provides informational explanations only. This brief is not legal "
    "advice. Consult a qualified attorney for legal interpretation of these terms."
)

# Plain-language changes a consumer can reasonably ask a company to make.
# Each ask is tied to a deterministic clause category, so the letter is
# reproducible and cites the exact language that triggered it.
NEGOTIATION_ASKS = {
    "arbitration": "Remove mandatory arbitration, or add a clear opt-out that preserves my right to go to court.",
    "dispute_resolution": "Remove any class-action or jury-trial waiver and state a simple dispute process.",
    "jurisdiction": "Apply the mandatory consumer protections of my home country and let me bring claims locally.",
    "liability_limitations": "Do not disclaim liability for fraud, wilful misconduct, gross negligence, or rights I cannot waive by law.",
    "indemnification": "Limit any indemnity to losses caused by my own breach and exclude the company's own negligence.",
    "unilateral_modification_of_terms": "Give at least 30 days' notice of material changes and let me terminate without penalty.",
    "termination_without_notice": "Provide notice and a reasonable opportunity to export my data before termination.",
    "account_suspension": "State clear grounds and a review or appeal process before suspending my account.",
    "content_ownership": "Confirm that I retain ownership of my content and that deletion ends your rights to it.",
    "license_granted_to_platform": "Limit the content licence to what is needed to operate the service, and end it when I delete my content.",
    "third_party_data_sharing": "Do not sell or share my personal information for advertising, and require my opt-in consent.",
    "data_collection": "Collect only the data needed to provide the service and list each category explicitly.",
    "personal_information_usage": "Offer an opt-out from marketing, profiling, and other non-essential uses.",
    "cookies_and_tracking": "Reject non-essential cookies by default and honour Global Privacy Control signals.",
    "data_retention": "State a concrete retention period for each data category and delete data when it is no longer needed.",
    "account_deletion": "Make account and data deletion available in the product, not only by email.",
    "user_rights": "Accept rights requests through a clear, monitored privacy contact and confirm receipt.",
    "payment_terms": "Disclose the total price, billing date, and any price increase before charging.",
    "automatic_subscription_renewal": "Send a renewal reminder before charging and allow cancellation in the same way I signed up.",
    "cancellation_and_refunds": "Provide a clear cancellation path and a refund for unused time where required by law.",
    "intellectual_property_rights": "Respect my existing intellectual property and do not claim ownership of my content.",
}


def build_brief(
    analysis: dict,
    document: dict,
    full_text: Optional[str] = None,
) -> dict:
    """Build a deterministic action-oriented brief for a completed analysis."""
    clauses = list(analysis.get("clauses") or [])
    text = full_text or document.get("extracted_text") or ""

    score, grade, verdict, headline = _score(clauses)
    distribution = _distribution(clauses)
    concerns = _top_concerns(clauses)
    deadlines = _extract_deadlines(clauses, text)
    actions = _build_actions(clauses, deadlines)
    money_terms = _extract_money_terms(clauses)
    rights = _rights_summary(clauses, text)
    questions = _questions(clauses)
    positives = _positives(clauses)
    document_date = _document_date(text)
    contact = _contact_summary(text, document.get("source_url"))
    compound_risks = build_compound_risks(clauses)

    return {
        "analysis_id": analysis.get("id"),
        "document": {
            "id": document.get("id"),
            "filename": document.get("filename"),
            "source_type": document.get("source_type"),
            "source_url": document.get("source_url"),
            "uploaded_at": document.get("uploaded_at"),
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "score": score,
        "grade": grade,
        "verdict": verdict,
        "headline": headline,
        "risk_distribution": distribution,
        "document_date": document_date,
        "top_concerns": concerns,
        "actions": actions,
        "deadlines": deadlines,
        "money_terms": money_terms,
        "rights": rights,
        "questions_to_ask": questions,
        "positives": positives,
        "contact": contact,
        "compound_risks": compound_risks,
        "stats": {
            "total_clauses": len(clauses),
            "high_or_critical": distribution.get("HIGH", 0) + distribution.get("CRITICAL", 0),
            "categories_detected": len({c.get("category") for c in clauses if c.get("category")}),
            "categories_available": len(CATEGORY_META),
        },
        "disclaimer": DISCLAIMER,
    }


def grade_for_score(score: int) -> tuple[str, str]:
    """Map a 0-100 score to a letter grade and plain-language verdict."""
    if score >= 85:
        return "A", "Broadly balanced terms"
    if score >= 70:
        return "B", "Mostly standard with a few points to check"
    if score >= 55:
        return "C", "Review the key clauses before accepting"
    if score >= 40:
        return "D", "Significant concerns — proceed carefully"
    return "E", "High-risk terms — strong caution advised"


def _score(clauses: List[dict]) -> tuple[int, str, str, str]:
    score = 100.0
    for clause in clauses:
        level = clause.get("risk_level", "LOW")
        category = clause.get("category", "")
        score -= SEVERITY.get(level, 1) * CATEGORY_WEIGHT.get(category, 1.0)

    seen = {c.get("category") for c in clauses}
    for category, credit in POSITIVE_CREDIT.items():
        if category in seen:
            score += credit

    score_int = int(max(0, min(100, round(score))))
    grade, verdict = grade_for_score(score_int)

    high = sum(1 for c in clauses if c.get("risk_level") in ("HIGH", "CRITICAL"))
    if high:
        headline = (
            f"{high} high-risk clause{'s' if high != 1 else ''} need attention. "
            f"{verdict}."
        )
    elif clauses:
        headline = f"No high-risk clauses detected. {verdict}."
    else:
        headline = "No recognizable legal clauses were detected in this document."

    return score_int, grade, verdict, headline


def _distribution(clauses: List[dict]) -> Dict[str, int]:
    dist = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    for clause in clauses:
        level = clause.get("risk_level", "LOW")
        dist[level] = dist.get(level, 0) + 1
    return dist


def _top_concerns(clauses: List[dict], limit: int = 5) -> List[dict]:
    ranked = sorted(
        clauses,
        key=lambda c: (
            SEVERITY_RANK.get(c.get("risk_level", "LOW"), 0),
            CATEGORY_WEIGHT.get(c.get("category", ""), 1.0),
            c.get("confidence") or 0,
        ),
        reverse=True,
    )
    concerns: List[dict] = []
    for clause in ranked:
        category = clause.get("category", "")
        meta = CATEGORY_META.get(category, {})
        concerns.append(
            {
                "clause_id": clause.get("id"),
                "category": category,
                "label": meta.get("label", category.replace("_", " ").title()),
                "risk_level": clause.get("risk_level"),
                "quote": _clip(clause.get("original_text", ""), 360),
                "plain_english": _clip(clause.get("simplified_text", ""), 360),
                "why_it_matters": meta.get("why", "Review this clause for its practical effect."),
                "recommended_action": meta.get("action", "Review the clause and consider asking the company to clarify it."),
                "source_location": clause.get("source_location"),
                "confidence": clause.get("confidence"),
            }
        )
        if len(concerns) >= limit:
            break
    return concerns


def _build_actions(clauses: List[dict], deadlines: List[dict]) -> List[dict]:
    grouped: Dict[str, List[dict]] = {}
    for clause in clauses:
        grouped.setdefault(clause.get("category", ""), []).append(clause)

    priority_for = {"CRITICAL": "now", "HIGH": "now", "MEDIUM": "soon", "LOW": "good_to_know"}
    actions: List[dict] = [
        {
            "id": "keep-copy",
            "priority": "soon",
            "title": "Keep a dated copy of these terms",
            "detail": "Save the document or share link so you can prove which version you accepted if it changes later.",
            "clause_ids": [],
            "deadline": None,
        }
    ]

    for category, group in grouped.items():
        meta = CATEGORY_META.get(category)
        if not meta:
            continue
        level = max(group, key=lambda c: SEVERITY_RANK.get(c.get("risk_level", "LOW"), 0))
        risk = level.get("risk_level", "LOW")
        matching_deadline = next(
            (d for d in deadlines if d.get("category") == category),
            None,
        )
        actions.append(
            {
                "id": f"action-{category}",
                "priority": priority_for.get(risk, "soon"),
                "title": meta.get("short", meta.get("label", category)),
                "detail": meta.get("action", ""),
                "clause_ids": [c.get("id") for c in group],
                "deadline": matching_deadline,
            }
        )

    order = {"now": 0, "soon": 1, "good_to_know": 2}
    actions.sort(key=lambda a: order.get(a.get("priority"), 3))
    return actions


_UNIT_DAYS = {
    "day": 1,
    "days": 1,
    "business day": 1,
    "business days": 1,
    "calendar day": 1,
    "calendar days": 1,
    "week": 7,
    "weeks": 7,
    "month": 30,
    "months": 30,
    "year": 365,
    "years": 365,
}

_DURATION_RE = re.compile(
    r"(?P<num>\d{1,4})\s*(?P<unit>calendar\s+days?|business\s+days?|days?|weeks?|months?|years?)",
    re.IGNORECASE,
)


def _extract_deadlines(clauses: List[dict], full_text: str) -> List[dict]:
    deadlines: List[dict] = []
    seen: set[tuple[str, str]] = set()

    for clause in clauses:
        text = clause.get("original_text") or ""
        lower = text.lower()
        for match in _DURATION_RE.finditer(text):
            start, end = match.span()
            context = lower[max(0, start - 110): min(len(lower), end + 110)]
            label = _deadline_label(context)
            if not label:
                continue
            raw = match.group(0)
            key = (label, raw.lower())
            if key in seen:
                continue
            seen.add(key)
            unit = " ".join(match.group("unit").lower().split())
            days = int(match.group("num")) * _UNIT_DAYS.get(unit, 1)
            if days > 3650:
                continue
            deadlines.append(
                {
                    "label": label,
                    "value": raw,
                    "days": days,
                    "context": _clip(text[max(0, start - 90): min(len(text), end + 90)].strip(), 260),
                    "clause_id": clause.get("id"),
                    "category": clause.get("category"),
                    "confidence": 0.8 if label != "Stated period" else 0.55,
                }
            )

    if not deadlines and full_text:
        for match in _DURATION_RE.finditer(full_text):
            start, end = match.span()
            context = full_text.lower()[max(0, start - 110): min(len(full_text), end + 110)]
            label = _deadline_label(context)
            if not label:
                continue
            raw = match.group(0)
            key = (label, raw.lower())
            if key in seen:
                continue
            seen.add(key)
            unit = " ".join(match.group("unit").lower().split())
            deadlines.append(
                {
                    "label": label,
                    "value": raw,
                    "days": int(match.group("num")) * _UNIT_DAYS.get(unit, 1),
                    "context": _clip(full_text[max(0, start - 90): min(len(full_text), end + 90)].strip(), 260),
                    "clause_id": None,
                    "category": None,
                    "confidence": 0.5,
                }
            )

    deadlines.sort(key=lambda d: (d.get("days") or 0))
    return deadlines[:12]


def _deadline_label(context: str) -> Optional[str]:
    for keywords, label in DEADLINE_KEYWORDS:
        if any(keyword in context for keyword in keywords):
            return label
    return None


_MONEY_RE = re.compile(
    r"(?:(?:USD|EUR|GBP|INR|CAD|AUD)\s?)?(?:[$€£₹]\s?\d[\d,]*(?:\.\d{2})?|\b\d+(?:\.\d+)?\s?%)",
    re.IGNORECASE,
)
_MONEY_CONTEXT = (
    "fee",
    "charge",
    "price",
    "cost",
    "payment",
    "subscription",
    "penalty",
    "late",
    "interest",
    "refund",
    "cancellation",
    "billing",
)


def _extract_money_terms(clauses: List[dict]) -> List[dict]:
    terms: List[dict] = []
    seen: set[str] = set()
    for clause in clauses:
        text = clause.get("original_text") or ""
        lower = text.lower()
        for match in _MONEY_RE.finditer(text):
            start, end = match.span()
            context = lower[max(0, start - 100): min(len(lower), end + 100)]
            if not any(keyword in context for keyword in _MONEY_CONTEXT):
                continue
            value = match.group(0).strip()
            if value.lower() in seen:
                continue
            seen.add(value.lower())
            terms.append(
                {
                    "value": value,
                    "context": _clip(text[max(0, start - 100): min(len(text), end + 100)].strip(), 280),
                    "clause_id": clause.get("id"),
                    "category": clause.get("category"),
                }
            )
    return terms[:12]


def _rights_summary(clauses: List[dict], full_text: str) -> dict:
    text = f"{full_text} " + " ".join(c.get("original_text", "") for c in clauses)
    lower = text.lower()

    frameworks = []
    for name, keywords in RIGHTS_KEYWORDS.items():
        if any(keyword in lower for keyword in keywords):
            frameworks.append(name)

    categories = {c.get("category") for c in clauses}
    items: List[dict] = []

    if "user_rights" in categories or "data_collection" in categories:
        items.append({"right": "Access a copy of your personal data", "basis": "Document references access rights", "clause_category": "user_rights"})
    if "user_rights" in categories:
        items.append({"right": "Correct inaccurate personal data", "basis": "Document references correction rights", "clause_category": "user_rights"})
    if "account_deletion" in categories:
        items.append({"right": "Delete your account or personal data", "basis": "Document describes deletion", "clause_category": "account_deletion"})
    if "personal_information_usage" in categories:
        items.append({"right": "Object to or restrict certain processing", "basis": "Document describes uses you may object to", "clause_category": "personal_information_usage"})
    if "third_party_data_sharing" in categories:
        items.append({"right": "Opt out of sale or sharing with third parties", "basis": "Document describes third-party sharing", "clause_category": "third_party_data_sharing"})
    if "ccpa" in frameworks:
        items.append({"right": "Non-discrimination for exercising privacy rights", "basis": "CCPA/CPRA applies", "clause_category": None})
    if "gdpr" in frameworks:
        items.append({"right": "Data portability", "basis": "GDPR applies", "clause_category": None})
    if "lgpd" in frameworks:
        items.append({"right": "Request portability to another provider", "basis": "LGPD Article 18 applies", "clause_category": None})
        items.append({"right": "Revoke consent and request deletion of consent-based data", "basis": "LGPD Article 18 applies", "clause_category": None})
        items.append({"right": "Learn which public and private entities received your data", "basis": "LGPD Article 18 applies", "clause_category": None})
    if "pipeda" in frameworks:
        items.append({"right": "Access your personal information and ask how it was used or disclosed", "basis": "PIPEDA Principle 4.9 applies", "clause_category": None})
        items.append({"right": "Withdraw consent, subject to legal or contractual restrictions", "basis": "PIPEDA Principle 4.3.8 applies", "clause_category": None})
        items.append({"right": "Have an unresolved correction challenge recorded", "basis": "PIPEDA Principle 4.9.6 applies", "clause_category": None})

    notes = (
        "These are rights described in the document or commonly available under the "
        "detected privacy framework. Eligibility depends on your location and the "
        "company's obligations."
    )
    return {"frameworks": frameworks, "items": items, "notes": notes}


_QUESTION_MAP = {
    "third_party_data_sharing": [
        "Which third parties receive my data, and what do they do with it?",
        "Can I opt out of data sharing or sale?",
    ],
    "automatic_subscription_renewal": [
        "When exactly will my subscription renew and at what price?",
        "What is the deadline and method for cancelling before renewal?",
    ],
    "arbitration": [
        "Can I opt out of arbitration, and what is the opt-out deadline?",
        "Who pays the arbitrator's fees if a dispute arises?",
    ],
    "liability_limitations": [
        "What is the maximum amount the company would owe if it caused harm?",
    ],
    "indemnification": [
        "Which claims would I have to cover, and are legal fees included?",
    ],
    "unilateral_modification_of_terms": [
        "Will you notify me before changing these terms, and how?",
    ],
    "content_ownership": [
        "Do I keep ownership of the content I upload?",
    ],
    "license_granted_to_platform": [
        "What can you do with the content I upload, and for how long?",
    ],
    "data_retention": [
        "How long will you keep my data after I close my account?",
    ],
    "account_deletion": [
        "How do I delete my account, and what data is retained afterwards?",
    ],
    "cancellation_and_refunds": [
        "Can I get a refund, and what is the cancellation window?",
    ],
}


def _questions(clauses: List[dict]) -> List[str]:
    categories = {c.get("category") for c in clauses}
    questions: List[str] = []
    for category, items in _QUESTION_MAP.items():
        if category in categories:
            questions.extend(items)
    questions = list(dict.fromkeys(questions))
    if not questions:
        questions = [
            "Which clauses create the biggest obligation for me?",
            "Can I cancel or delete my account without penalty?",
        ]
    return questions[:8]


def _positives(clauses: List[dict]) -> List[str]:
    categories = {c.get("category") for c in clauses}
    return [message for category, message in POSITIVE_MESSAGES.items() if category in categories]


_DATE_RE = re.compile(
    r"(?:effective|last\s+updated|last\s+revised|updated|revised)\s*(?:on|as\s+of|:)?\s*"
    r"([A-Z][a-z]{2,9}\s+\d{1,2},\s+\d{4}|\d{1,2}/\d{1,2}/\d{4})",
    re.IGNORECASE,
)


def _document_date(text: str) -> Optional[dict]:
    if not text:
        return None
    match = _DATE_RE.search(text[:8000])
    if not match:
        return None
    return {"label": "Document date", "value": match.group(1)}


def _clip(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


_EMAIL_RE = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE,
)
_ADDRESS_RE = re.compile(
    r"(?:registered|postal|mailing|business|corporate)\s+address\s*[:\-]\s*([^\n]{10,240})",
    re.IGNORECASE,
)


def _contact_summary(text: str, source_url: Optional[str]) -> dict:
    """Extract public contact details so letters can actually be sent."""
    emails: List[str] = []
    seen: set[str] = set()
    for match in _EMAIL_RE.finditer(text or ""):
        value = match.group(0).strip().rstrip(".,;:")
        lowered = value.lower()
        if lowered in seen or lowered.endswith((".png", ".jpg", ".svg")):
            continue
        seen.add(lowered)
        emails.append(value)

    priority = ("privacy", "dpo", "legal", "dataprotection", "support", "contact")
    emails.sort(
        key=lambda value: next(
            (index for index, prefix in enumerate(priority) if value.lower().startswith(prefix)),
            len(priority),
        )
    )

    address_match = _ADDRESS_RE.search(text or "")
    address = address_match.group(1).strip(" .,") if address_match else None

    company = _company_from_url(source_url)
    if company:
        company = company.split(".")[0].replace("-", " ").title()
    return {
        "company": company,
        "website": source_url,
        "emails": emails[:5],
        "address": _clip(address, 240) if address else None,
    }


def build_rights_letter(
    brief: dict,
    framework: str,
    name: Optional[str] = None,
    email: Optional[str] = None,
    company: Optional[str] = None,
) -> dict:
    """Generate a ready-to-send GDPR, CCPA/CPRA, LGPD, or PIPEDA rights request letter."""
    framework = (framework or "gdpr").lower()
    if framework not in ("gdpr", "ccpa", "lgpd", "pipeda"):
        raise ValueError("Unsupported framework. Choose gdpr, ccpa, lgpd, or pipeda.")

    document = brief.get("document") or {}
    contact = brief.get("contact") or {}
    subject_company = (
        company
        or contact.get("company")
        or _company_from_url(document.get("source_url"))
        or "[Company name]"
    )
    privacy_email = next(iter(contact.get("emails") or []), None)
    requester = name or "[Your full name]"
    requester_email = email or "[Your email address]"
    doc_name = document.get("filename") or "the terms of service"
    source_url = document.get("source_url")
    detected = ", ".join(
        f"{c.get('label')} ({c.get('risk_level')})" for c in (brief.get("top_concerns") or [])[:3]
    )

    if framework == "gdpr":
        subject = f"GDPR data subject request — access, correction, and erasure ({doc_name})"
        to_line = f"{subject_company} — Privacy Team / Data Protection Officer"
        if privacy_email:
            to_line = f"{to_line} ({privacy_email})"
        body = f"""To: {to_line}

From: {requester} <{requester_email}>
Date: {datetime.now(timezone.utc).date().isoformat()}
Subject: {subject}

I am writing to exercise my rights under the EU General Data Protection Regulation (GDPR), including Article 15 (access), Article 16 (rectification), Article 17 (erasure), Article 18 (restriction), Article 20 (portability), and Article 21 (objection).

I have reviewed {doc_name}{f' at {source_url}' if source_url else ''}. The analysis identified clauses concerning: {detected or 'personal data handling'}.

Please provide:
1. Confirmation of whether you process personal data about me, and a copy of that data.
2. The purposes of processing, categories of data, recipients, and retention periods.
3. The source of the data, if it was not collected directly from me.
4. Correction of any inaccurate personal data.
5. Erasure of my personal data where a GDPR ground applies.
6. Confirmation of any profiling or automated decision-making, and meaningful information about the logic involved.

If you rely on consent, I withdraw any consent to non-essential processing and marketing. If you rely on legitimate interests, please provide the balancing assessment.

Please respond within one month of receiving this request, as required by Article 12(3). If you need an extension, please tell me within that period and explain why.

If you cannot fulfil part of this request, please explain the legal basis for refusal and how I can complain to a supervisory authority.

Sincerely,
{requester}
"""
    elif framework == "ccpa":
        subject = f"CCPA/CPRA privacy request — know, delete, and opt out ({doc_name})"
        to_line = f"{subject_company} — Privacy Team"
        if privacy_email:
            to_line = f"{to_line} ({privacy_email})"
        body = f"""To: {to_line}

From: {requester} <{requester_email}>
Date: {datetime.now(timezone.utc).date().isoformat()}
Subject: {subject}

I am a California resident writing to exercise my rights under the California Consumer Privacy Act (CCPA), as amended by the CPRA.

I have reviewed {doc_name}{f' at {source_url}' if source_url else ''}. The analysis identified clauses concerning: {detected or 'personal information handling'}.

Please provide, covering the 12-month period before this request:
1. The categories of personal information you collected about me.
2. The categories of sources from which the information was collected.
3. The business or commercial purposes for collecting, selling, or sharing it.
4. The categories of third parties to whom you disclosed it.
5. The specific pieces of personal information you hold about me.
6. The categories of personal information you sold or shared, and the categories of recipients.

I also request:
- Deletion of my personal information, subject to applicable exceptions.
- Correction of inaccurate personal information.
- Opt-out of the sale or sharing of my personal information.
- Limits on the use of sensitive personal information, where applicable.

Please do not discriminate against me for exercising these rights. You may verify my identity, but please use the least intrusive method available.

Please respond within 45 days as required by the CCPA, or notify me if an extension is permitted.

Sincerely,
{requester}
"""
    elif framework == "lgpd":
        subject = f"LGPD data subject request — confirmation, access, correction, and deletion ({doc_name})"
        to_line = f"{subject_company} — Privacy Team / Data Protection Officer (Encarregado)"
        if privacy_email:
            to_line = f"{to_line} ({privacy_email})"
        body = f"""To: {to_line}

From: {requester} <{requester_email}>
Date: {datetime.now(timezone.utc).date().isoformat()}
Subject: {subject}

I am writing to exercise my rights as a data subject under Brazil's Lei Geral de Proteção de Dados Pessoais (LGPD), Law No. 13.709/2018, including Article 18.

I have reviewed {doc_name}{f' at {source_url}' if source_url else ''}. The analysis identified clauses concerning: {detected or 'personal data handling'}.

Please provide:
1. Confirmation of whether you process my personal data.
2. Access to the personal data you hold about me.
3. Correction of incomplete, inaccurate, or outdated data.
4. Anonymization, blocking, or deletion of unnecessary, excessive, or non-compliant data.
5. Information about the public and private entities with which you have shared my data.
6. Information about my ability to refuse consent and the consequences of doing so.
7. Portability of my data to another service provider, upon my express request and subject to trade and industrial secrets.
8. Deletion of personal data processed on the basis of my consent, subject to the retention exceptions in Article 16.

I revoke any consent I previously gave to non-essential processing and marketing. Please also confirm the identity and contact details of your data protection officer (encarregado).

Please provide confirmation and access within 15 days of receiving this request, as required by Article 19. Please tell me the expected timeline for the remaining requests. If you cannot fulfil part of this request, please explain the legal basis for refusal and how I can complain to the Autoridade Nacional de Proteção de Dados (ANPD).

Sincerely,
{requester}
"""
    else:
        subject = f"PIPEDA access and correction request ({doc_name})"
        to_line = f"{subject_company} — Privacy Officer"
        if privacy_email:
            to_line = f"{to_line} ({privacy_email})"
        body = f"""To: {to_line}

From: {requester} <{requester_email}>
Date: {datetime.now(timezone.utc).date().isoformat()}
Subject: {subject}

I am writing to exercise my rights under Canada's Personal Information Protection and Electronic Documents Act (PIPEDA), including the individual access right in Principle 4.9 of Schedule 1 and the time limits in section 8.

I have reviewed {doc_name}{f' at {source_url}' if source_url else ''}. The analysis identified clauses concerning: {detected or 'personal information handling'}.

Please provide:
1. A copy of the personal information you hold about me, and an explanation of how it has been used and disclosed, including the categories of recipients.
2. The source of the information, if it was not collected directly from me.
3. Correction or amendment of any inaccurate or incomplete personal information, and notice of the correction to third parties who received it where appropriate.
4. Confirmation of whether my consent can be withdrawn, and the effect of withdrawal.
5. Your privacy officer's contact details and your organization's process for privacy complaints.

Please respond within 30 days of receiving this request, as required by subsection 8(3). If you extend the time limit, please send me notice within 30 days as required by subsection 8(4), explaining the new time limit, the reasons, and my right to complain to the Commissioner about the extension. If you charge a fee, please provide an estimate before processing the request.

If you refuse any part of this request, please explain the reasons in writing and how I can complain to the Office of the Privacy Commissioner of Canada.

Sincerely,
{requester}
"""

    filename = f"clauseclear-{framework}-request-{brief.get('analysis_id')}.txt"
    return {
        "framework": framework,
        "subject": subject,
        "body": body.strip() + "\n",
        "filename": filename,
        "disclaimer": DISCLAIMER,
    }


def build_negotiation_letter(
    brief: dict,
    name: Optional[str] = None,
    email: Optional[str] = None,
    company: Optional[str] = None,
) -> dict:
    """Generate a consumer request to change the most problematic clauses.

    Unlike a statutory rights request, this is a negotiation letter: it cites
    specific language and asks for concrete edits. It is deterministic and
    only uses clauses already present in the brief.
    """
    document = brief.get("document") or {}
    contact = brief.get("contact") or {}
    subject_company = (
        company
        or contact.get("company")
        or _company_from_url(document.get("source_url"))
        or "[Company name]"
    )
    requester = name or "[Your full name]"
    requester_email = email or "[Your email address]"
    doc_name = document.get("filename") or "the terms of service"
    source_url = document.get("source_url")
    concerns = list(brief.get("top_concerns") or [])

    asks: List[str] = []
    seen: set[str] = set()
    for concern in concerns:
        ask = NEGOTIATION_ASKS.get(concern.get("category") or "")
        if ask and ask not in seen:
            seen.add(ask)
            asks.append(ask)
    if not asks:
        asks.append(
            "Bring the agreement in line with plain-language consumer standards, "
            "including clear notice of changes, a workable cancellation path, and "
            "limits on data sharing."
        )

    request_lines = "\n".join(f"{index}. {ask}" for index, ask in enumerate(asks[:6], start=1))
    evidence = "\n".join(
        f'- {concern.get("label")} ({concern.get("risk_level")}): '
        f'"{_clip(concern.get("quote") or "", 220)}"'
        for concern in concerns[:3]
        if concern.get("quote")
    )
    evidence_block = (
        f"\nThe following clauses prompted this request:\n{evidence}\n" if evidence else ""
    )
    privacy_email = next(iter(contact.get("emails") or []), None)
    to_line = f"{subject_company} — Legal / Privacy Team"
    if privacy_email:
        to_line = f"{to_line} ({privacy_email})"

    subject = f"Requested changes to {doc_name}"
    body = f"""To: {to_line}

From: {requester} <{requester_email}>
Date: {datetime.now(timezone.utc).date().isoformat()}
Subject: {subject}

I am a user of {subject_company} and I have reviewed {doc_name}{f' at {source_url}' if source_url else ''}. I am asking you to make the following changes to the agreement:
{evidence_block}
{request_lines}

If you cannot make these changes for all users, please confirm which ones you can offer me individually, and how I can accept them. If a change requires my consent, please send the revised text before it takes effect.

I would appreciate a written response within 30 days. If you need more time, please tell me when I can expect an answer.

Sincerely,
{requester}
"""
    return {
        "framework": "negotiation",
        "subject": subject,
        "body": body.strip() + "\n",
        "filename": f"clauseclear-negotiation-request-{brief.get('analysis_id')}.txt",
        "disclaimer": DISCLAIMER,
    }


def _ics_escape(value: str) -> str:
    return (
        (value or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def build_deadlines_ics(brief: dict, analysis_url: Optional[str] = None) -> str:
    """Render deadlines as an RFC 5545 all-day calendar.

    Dates are relative to the day the calendar is generated, because the source
    clauses describe periods (for example, "30 days") rather than fixed dates.
    """
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    document = brief.get("document") or {}
    filename = document.get("filename") or "Document"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ClauseClear//Deadlines//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_ics_escape('ClauseClear deadlines — ' + filename)}",
    ]

    for index, deadline in enumerate(brief.get("deadlines") or []):
        days = deadline.get("days")
        if not isinstance(days, int) or days < 0:
            continue
        due = (now + timedelta(days=days)).date()
        next_day = due + timedelta(days=1)
        label = deadline.get("label") or "Deadline"
        summary = _ics_escape(f"ClauseClear: {label}")
        description_parts = [
            deadline.get("value") or "",
            deadline.get("context") or "",
            f"Grade {brief.get('grade')} ({brief.get('score')}/100).",
            DISCLAIMER,
        ]
        if analysis_url:
            description_parts.append(analysis_url)
        description = _ics_escape("\n\n".join(part for part in description_parts if part))
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:clauseclear-{brief.get('analysis_id')}-{index}-{due.strftime('%Y%m%d')}@clauseclear.local",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{due.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{next_day.strftime('%Y%m%d')}",
                f"SUMMARY:{summary}",
                f"DESCRIPTION:{description}",
                "TRANSP:TRANSPARENT",
                "STATUS:CONFIRMED",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                "DESCRIPTION:ClauseClear deadline reminder",
                "TRIGGER:-P1D",
                "END:VALARM",
            ]
        )
        if days > 7:
            lines.extend(
                [
                    "BEGIN:VALARM",
                    "ACTION:DISPLAY",
                    "DESCRIPTION:ClauseClear deadline in one week",
                    "TRIGGER:-P7D",
                    "END:VALARM",
                ]
            )
        lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _company_from_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    from urllib.parse import urlparse

    host = urlparse(url).hostname or ""
    if host.startswith("www."):
        host = host[4:]
    return host or None


def build_brief_markdown(brief: dict) -> str:
    """Render the brief as portable Markdown for export or sharing."""
    lines: List[str] = []
    document = brief.get("document") or {}
    lines.append(f"# ClauseClear Decision Brief — {document.get('filename', 'Document')}")
    lines.append("")
    lines.append(f"**Grade: {brief.get('grade')} ({brief.get('score')}/100)** — {brief.get('verdict')}")
    lines.append("")
    lines.append(brief.get("headline", ""))
    lines.append("")

    if brief.get("top_concerns"):
        lines.append("## Top concerns")
        for concern in brief["top_concerns"]:
            lines.append(f"### {concern.get('label')} — {concern.get('risk_level')}")
            lines.append(f"> {concern.get('quote')}")
            lines.append("")
            lines.append(concern.get("why_it_matters", ""))
            lines.append("")
            lines.append(f"**What to do:** {concern.get('recommended_action', '')}")
            lines.append("")

    if brief.get("actions"):
        lines.append("## Action plan")
        for action in brief["actions"]:
            deadline = action.get("deadline")
            suffix = f" (deadline: {deadline.get('label')} — {deadline.get('value')})" if deadline else ""
            lines.append(f"- **[{action.get('priority', '').upper()}] {action.get('title')}** — {action.get('detail')}{suffix}")
        lines.append("")

    if brief.get("deadlines"):
        lines.append("## Dates and deadlines")
        for deadline in brief["deadlines"]:
            lines.append(f"- **{deadline.get('label')}:** {deadline.get('value')} — {deadline.get('context')}")
        lines.append("")

    if brief.get("money_terms"):
        lines.append("## Money terms")
        for term in brief["money_terms"]:
            lines.append(f"- **{term.get('value')}** — {term.get('context')}")
        lines.append("")

    if brief.get("questions_to_ask"):
        lines.append("## Questions to ask the company")
        for question in brief["questions_to_ask"]:
            lines.append(f"- {question}")
        lines.append("")

    if brief.get("rights", {}).get("items"):
        lines.append("## Your data rights")
        for item in brief["rights"]["items"]:
            lines.append(f"- **{item.get('right')}** — {item.get('basis')}")
        lines.append("")

    if brief.get("positives"):
        lines.append("## What looks reasonable")
        for positive in brief["positives"]:
            lines.append(f"- {positive}")
        lines.append("")

    lines.append("---")
    lines.append(brief.get("disclaimer", DISCLAIMER))
    lines.append("")
    return "\n".join(lines)
