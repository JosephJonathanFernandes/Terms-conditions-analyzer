"""Document retention sweep service.

Deletes documents and their associated analyses/clauses once they pass the
configured retention date. Designed to be run as a scheduled CLI command or
cron job.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.database.base import SessionLocal
from app.models.document import Document


def _parse_utc(value) -> Optional[datetime]:
    """Parse a datetime value into a timezone-aware UTC datetime."""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(value)
    else:
        dt = value
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def run_retention_sweep(
    db: Optional[Session] = None,
    retention_days: Optional[int] = None,
    dry_run: bool = False,
) -> dict:
    """Delete documents whose ``retention_delete_at`` has passed.

    ``retention_delete_at`` is an absolute UTC timestamp written at ingestion
    time (upload time + configured retention window), so the sweep compares it
    directly against "now" rather than recomputing a window.

    Args:
        db: Existing SQLAlchemy session. If None, a new one is created.
        retention_days: Override configured retention days. A value <= 0
            disables the sweep. If None, uses DOCUMENT_RETENTION_DAYS.
        dry_run: If True, only reports what would be deleted without deleting.

    Returns:
        Dict with document_count, analysis_count, clause_count, dry_run flag,
        cutoff_utc timestamp, and optionally document details.
    """
    from app.config import settings

    if retention_days is None:
        retention_days = settings.document_retention_days

    if retention_days <= 0:
        return {
            "document_count": 0,
            "analysis_count": 0,
            "clause_count": 0,
            "dry_run": dry_run,
            "message": "Retention is disabled (DOCUMENT_RETENTION_DAYS <= 0).",
        }

    now = datetime.now(timezone.utc)

    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True

    try:
        candidates = (
            db.query(Document)
            .filter(Document.retention_delete_at.isnot(None))
            .all()
        )

        expired = []
        analysis_count = 0
        clause_count = 0

        for doc in candidates:
            delete_at = _parse_utc(doc.retention_delete_at)
            if delete_at is None or delete_at > now:
                continue
            expired.append(doc)
            if doc.analysis is not None:
                analysis_count += 1
                clause_count += len(doc.analysis.clauses)

        if dry_run:
            return {
                "document_count": len(expired),
                "analysis_count": analysis_count,
                "clause_count": clause_count,
                "dry_run": True,
                "cutoff_utc": now.isoformat(),
                "documents": [
                    {
                        "id": d.id,
                        "filename": d.filename,
                        "retention_delete_at": d.retention_delete_at.isoformat()
                        if d.retention_delete_at
                        else None,
                    }
                    for d in expired
                ],
            }

        for doc in expired:
            db.delete(doc)

        db.commit()

        return {
            "document_count": len(expired),
            "analysis_count": analysis_count,
            "clause_count": clause_count,
            "dry_run": False,
            "cutoff_utc": now.isoformat(),
        }
    finally:
        if own_session:
            db.close()
