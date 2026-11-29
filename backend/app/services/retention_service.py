"""Document retention sweep service.

Deletes documents and their associated analyses/clauses once they pass the
configured retention date (DOCUMENT_RETENTION_DAYS). Designed to be run as a
scheduled CLI command or cron job.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.database.base import SessionLocal
from app.models.document import Document
from app.models.analysis import Analysis

logger = logging.getLogger("clauseclear")


def _parse_utc(value) -> Optional[datetime]:
    """Parse a datetime value into a timezone-aware UTC datetime."""
    if value is None:
        return None
    if isinstance(value, str):
        # SQLAlchemy returns ISO strings for SQLite; normalize 'Z' and offsets.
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
    """Delete documents and analyses past their retention date.

    Args:
        db: Optional existing SQLAlchemy session. If None, a new one is created.
        retention_days: Override the configured retention days. If None, uses
            DOCUMENT_RETENTION_DAYS from settings.
        dry_run: If True, only reports what would be deleted without deleting.

    Returns:
        A dict with counts of documents and analyses deleted (or would-be
        deleted in dry-run mode).
    """
    from app.config import settings

    if retention_days is None:
        retention_days = settings.document_retention_days

    if retention_days <= 0:
        return {
            "documents_deleted": 0,
            "analyses_deleted": 0,
            "dry_run": dry_run,
            "message": "Retention is disabled (DOCUMENT_RETENTION_DAYS <= 0).",
        }

    cutoff = datetime.now(timezone.utc)

    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True

    try:
        # Find documents past retention.
        candidates = (
            db.query(Document)
            .filter(Document.retention_delete_at.isnot(None))
            .all()
        )

        docs_to_delete = []
        analyses_to_delete = []

        for doc in candidates:
            delete_at = _parse_utc(doc.retention_delete_at)
            if delete_at is None or delete_at <= cutoff:
                docs_to_delete.append(doc)
                # Count analyses that would cascade-delete with the document.
                if doc.analysis:
                    analyses_to_delete.append(doc.analysis)

        if dry_run:
            return {
                "documents_would_delete": len(docs_to_delete),
                "analyses_would_delete": len(analyses_to_delete),
                "dry_run": True,
                "cutoff_utc": cutoff.isoformat(),
                "documents": [
                    {
                        "id": d.id,
                        "filename": d.filename,
                        "retention_delete_at": d.retention_delete_at.isoformat()
                        if d.retention_delete_at
                        else None,
                    }
                    for d in docs_to_delete
                ],
            }

        documents_deleted = 0
        analyses_deleted = 0

        for doc in docs_to_delete:
            analyses_deleted += 1 if doc.analysis else 0
            db.delete(doc)
            documents_deleted += 1

        db.commit()

        logger.info(
            "Retention sweep complete: deleted %d document(s) and %d analysis(es) "
            "older than %s",
            documents_deleted,
            analyses_deleted,
            cutoff.isoformat(),
        )

        return {
            "documents_deleted": documents_deleted,
            "analyses_deleted": analyses_deleted,
            "dry_run": False,
            "cutoff_utc": cutoff.isoformat(),
        }
    finally:
        if own_session:
            db.close()
