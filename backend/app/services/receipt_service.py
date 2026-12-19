"""Verifiable Terms Receipts.

A Terms Receipt is a small, portable JSON record of what ClauseClear saw in a
document at a point in time: the source, a SHA-256 hash of the extracted text,
the resulting grade, and an HMAC-SHA256 signature made with the server's
secret key.

It is intentionally not a blockchain or a notary. It lets anyone holding the
receipt check that (a) the record was issued by this ClauseClear instance and
(b) the key facts in the receipt have not been edited since. That is useful
when a company later changes its terms and you want to show what you reviewed.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timezone
from typing import Any, Optional

from app.config import settings

RECEIPT_VERSION = 1
SIGNATURE_ALGORITHM = "HMAC-SHA256"

SIGNED_FIELDS = (
    "receipt_version",
    "issued_at",
    "analysis_id",
    "document",
    "document_sha256",
    "clause_count",
    "grade",
    "score",
    "risk_distribution",
    "top_categories",
)

DOCUMENT_FIELDS = ("id", "filename", "source_type", "source_url", "uploaded_at")


def _canonical(payload: dict) -> bytes:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def _sign(payload: dict, secret: str) -> str:
    return hmac.new(
        secret.encode("utf-8"), _canonical(payload), hashlib.sha256
    ).hexdigest()


def document_hash(text: Optional[str]) -> str:
    """SHA-256 of the extracted document text as stored by ClauseClear."""
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def build_receipt(
    brief: dict,
    document_text: Optional[str],
    secret: Optional[str] = None,
) -> dict:
    """Build a signed receipt from a completed Decision Brief."""
    document = brief.get("document") or {}
    top_categories: list[str] = []
    for concern in brief.get("top_concerns") or []:
        category = concern.get("category")
        if category and category not in top_categories:
            top_categories.append(category)

    payload = {
        "receipt_version": RECEIPT_VERSION,
        "issued_at": datetime.now(timezone.utc).isoformat(),
        "analysis_id": brief.get("analysis_id"),
        "document": {
            key: document.get(key) for key in DOCUMENT_FIELDS if key in document
        },
        "document_sha256": document_hash(document_text),
        "clause_count": (brief.get("stats") or {}).get("total_clauses", 0),
        "grade": brief.get("grade"),
        "score": brief.get("score"),
        "risk_distribution": brief.get("risk_distribution") or {},
        "top_categories": top_categories,
    }
    signature = _sign(payload, secret or settings.secret_key)
    return {
        **payload,
        "signature": signature,
        "signature_algorithm": SIGNATURE_ALGORITHM,
    }


def verify_receipt(receipt: Any, secret: Optional[str] = None) -> dict:
    """Check a receipt's structure and signature.

    Always returns a result object; never raises for malformed input.
    """
    if not isinstance(receipt, dict):
        return {"valid": False, "reason": "Receipt must be a JSON object."}

    missing = [field for field in SIGNED_FIELDS if field not in receipt]
    if missing:
        return {
            "valid": False,
            "reason": f"Receipt is missing required fields: {', '.join(missing)}.",
        }

    if receipt.get("receipt_version") != RECEIPT_VERSION:
        return {
            "valid": False,
            "reason": f"Unsupported receipt version: {receipt.get('receipt_version')!r}.",
        }

    algorithm = receipt.get("signature_algorithm")
    if algorithm not in (None, SIGNATURE_ALGORITHM):
        return {
            "valid": False,
            "reason": f"Unsupported signature algorithm: {algorithm!r}.",
        }

    signature = receipt.get("signature")
    if not isinstance(signature, str) or not signature:
        return {"valid": False, "reason": "Receipt has no signature."}

    payload = {field: receipt[field] for field in SIGNED_FIELDS}
    expected = _sign(payload, secret or settings.secret_key)
    if not hmac.compare_digest(expected, signature):
        return {
            "valid": False,
            "reason": "Signature does not match. The receipt was edited or was issued by a different server.",
        }

    return {
        "valid": True,
        "reason": "Signature verified. This receipt was issued by this ClauseClear server and has not been edited.",
        "issued_at": receipt["issued_at"],
        "analysis_id": receipt["analysis_id"],
        "grade": receipt["grade"],
        "score": receipt["score"],
        "clause_count": receipt["clause_count"],
        "document_sha256": receipt["document_sha256"],
    }
