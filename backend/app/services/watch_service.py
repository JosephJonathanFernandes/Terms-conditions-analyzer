"""Watch service: monitor terms URLs for changes and explain the diff."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Optional

from app.database.base import SessionLocal
from app.models.user import User
from app.models.watch import WatchedDocument, WatchEvent
from app.security.ssrf import validate_url
from app.services import analysis_service, extraction_service, ingestion_service


def create_watch(
    url: str,
    owner_id: int,
    label: Optional[str] = None,
    check_interval_days: int = 7,
) -> dict:
    """Create a watch and immediately capture the first snapshot."""
    valid, normalized, error = validate_url(url)
    if not valid:
        raise ValueError(error or "Invalid URL")
    url = normalized or url
    interval = max(1, min(int(check_interval_days or 7), 365))

    with SessionLocal() as db:
        existing = (
            db.query(WatchedDocument)
            .filter(
                WatchedDocument.owner_id == owner_id,
                WatchedDocument.url == url,
            )
            .first()
        )
        if existing:
            return serialize_watch(existing)

        count = (
            db.query(WatchedDocument)
            .filter(WatchedDocument.owner_id == owner_id)
            .count()
        )
        if count >= 25:
            raise ValueError("You can watch up to 25 URLs at a time.")

        watch = WatchedDocument(
            owner_id=owner_id,
            url=url,
            label=(label or "").strip() or None,
            check_interval_days=interval,
            is_active=True,
            last_status="pending",
        )
        db.add(watch)
        db.commit()
        db.refresh(watch)
        watch_id = watch.id

    result = check_watch(watch_id, owner_id)
    return result["watch"]


def list_watches(owner_id: int) -> list[dict]:
    with SessionLocal() as db:
        watches = (
            db.query(WatchedDocument)
            .filter(WatchedDocument.owner_id == owner_id)
            .order_by(WatchedDocument.created_at.desc())
            .all()
        )
        unread = _unread_counts(db, [watch.id for watch in watches])
        return [serialize_watch(watch, unread.get(watch.id, 0)) for watch in watches]


def get_watch(watch_id: int, owner_id: int) -> Optional[dict]:
    with SessionLocal() as db:
        watch = _owned_watch(db, watch_id, owner_id)
        if not watch:
            return None
        unread = _unread_counts(db, [watch.id])
        return serialize_watch(watch, unread.get(watch.id, 0))


def update_watch(
    watch_id: int,
    owner_id: int,
    *,
    label: Optional[str] = None,
    check_interval_days: Optional[int] = None,
    is_active: Optional[bool] = None,
) -> Optional[dict]:
    with SessionLocal() as db:
        watch = _owned_watch(db, watch_id, owner_id)
        if not watch:
            return None
        if label is not None:
            watch.label = label.strip() or None
        if check_interval_days is not None:
            watch.check_interval_days = max(1, min(int(check_interval_days), 365))
        if is_active is not None:
            watch.is_active = is_active
        db.commit()
        db.refresh(watch)
        unread = _unread_counts(db, [watch.id])
        return serialize_watch(watch, unread.get(watch.id, 0))


def delete_watch(watch_id: int, owner_id: int) -> bool:
    with SessionLocal() as db:
        watch = _owned_watch(db, watch_id, owner_id)
        if not watch:
            return False
        db.delete(watch)
        db.commit()
        return True


def list_events(watch_id: int, owner_id: int, limit: int = 50) -> list[dict]:
    with SessionLocal() as db:
        watch = _owned_watch(db, watch_id, owner_id)
        if not watch:
            raise ValueError("Watch not found")
        events = (
            db.query(WatchEvent)
            .filter(WatchEvent.watch_id == watch_id)
            .order_by(WatchEvent.created_at.desc())
            .limit(max(1, min(limit, 200)))
            .all()
        )
        return [serialize_event(event) for event in events]


def mark_events_seen(watch_id: int, owner_id: int) -> int:
    with SessionLocal() as db:
        watch = _owned_watch(db, watch_id, owner_id)
        if not watch:
            raise ValueError("Watch not found")
        updated = (
            db.query(WatchEvent)
            .filter(WatchEvent.watch_id == watch_id, WatchEvent.seen.is_(False))
            .update({WatchEvent.seen: True}, synchronize_session=False)
        )
        db.commit()
        return int(updated or 0)


def unread_count(owner_id: int) -> int:
    with SessionLocal() as db:
        return (
            db.query(WatchEvent)
            .join(WatchedDocument, WatchEvent.watch_id == WatchedDocument.id)
            .filter(
                WatchedDocument.owner_id == owner_id,
                WatchEvent.seen.is_(False),
                WatchEvent.change_type.in_(["changed", "first_check", "error"]),
            )
            .count()
        )


def get_notification_preference(owner_id: int) -> dict:
    """Return the signed-in user's watch email preference."""
    with SessionLocal() as db:
        user = db.query(User).filter(User.id == owner_id).first()
        if not user:
            raise ValueError("User not found")
        return {
            "enabled": bool(user.watch_email_notifications),
            "email": user.email,
        }


def set_notification_preference(owner_id: int, enabled: bool) -> dict:
    """Turn watch email digests on or off for one account."""
    with SessionLocal() as db:
        user = db.query(User).filter(User.id == owner_id).first()
        if not user:
            raise ValueError("User not found")
        user.watch_email_notifications = bool(enabled)
        db.commit()
        db.refresh(user)
        return {
            "enabled": bool(user.watch_email_notifications),
            "email": user.email,
        }


def check_watch(watch_id: int, owner_id: int) -> dict:
    """Fetch the URL, store a new snapshot when changed, and record an event."""
    with SessionLocal() as db:
        watch = _owned_watch(db, watch_id, owner_id)
        if not watch:
            raise ValueError("Watch not found")

        previous_analysis_id = watch.last_analysis_id
        watch.last_checked_at = datetime.utcnow()

        try:
            result = extraction_service.extract_url(watch.url)
            if not result.text or not result.text.strip():
                raise extraction_service.ExtractionError(
                    "No text could be extracted from this URL."
                )

            content_hash = ingestion_service.compute_content_hash(result.text)

            if watch.last_analysis_id and watch.last_content_hash == content_hash:
                watch.last_status = "unchanged"
                watch.last_error = None
                db.commit()
                db.refresh(watch)
                return {
                    "watch": serialize_watch(watch, _unread_for(db, watch.id)),
                    "event": None,
                    "changed": False,
                    "comparison": None,
                }

            ingested = ingestion_service.ingest_url_result(
                result, db, owner_id=owner_id
            )
            document_id = ingested.get("document_id")
            if not document_id:
                raise ValueError(ingested.get("message") or "No document was stored")

            analysis = analysis_service.run_analysis(
                document_id, owner_id=owner_id
            )
            new_analysis_id = analysis["id"]

            comparison = None
            if previous_analysis_id:
                try:
                    comparison = analysis_service.compare_analyses(
                        previous_analysis_id,
                        new_analysis_id,
                        owner_id=owner_id,
                    )
                except ValueError:
                    comparison = None

            change_type = "first_check" if not previous_analysis_id else "changed"
            summary = _summary_for(change_type, analysis, comparison)

            event = WatchEvent(
                watch_id=watch.id,
                document_id=document_id,
                analysis_id=new_analysis_id,
                previous_analysis_id=previous_analysis_id,
                change_type=change_type,
                summary=summary,
                diff_json=json.dumps(comparison) if comparison else None,
                seen=False,
            )
            db.add(event)

            watch.last_document_id = document_id
            watch.last_analysis_id = new_analysis_id
            watch.last_content_hash = content_hash
            watch.last_status = change_type
            watch.last_error = None
            if change_type == "changed":
                watch.last_change_at = datetime.utcnow()

            db.commit()
            db.refresh(event)
            db.refresh(watch)

            return {
                "watch": serialize_watch(watch, _unread_for(db, watch.id)),
                "event": serialize_event(event),
                "changed": change_type == "changed",
                "comparison": comparison,
            }

        except Exception as exc:
            watch.last_status = "error"
            watch.last_error = str(exc)[:1000]
            event = WatchEvent(
                watch_id=watch.id,
                change_type="error",
                summary=f"Check failed: {watch.last_error}",
                seen=False,
            )
            db.add(event)
            db.commit()
            db.refresh(watch)
            db.refresh(event)
            return {
                "watch": serialize_watch(watch, _unread_for(db, watch.id)),
                "event": serialize_event(event),
                "changed": False,
                "comparison": None,
            }


def check_all_watches(
    owner_id: Optional[int] = None,
    due_only: bool = True,
    limit: int = 50,
) -> list[dict]:
    """Check active watches. Used by the CLI sweep and the bulk endpoint."""
    with SessionLocal() as db:
        query = db.query(WatchedDocument).filter(WatchedDocument.is_active.is_(True))
        if owner_id is not None:
            query = query.filter(WatchedDocument.owner_id == owner_id)
        # Filter for due watches before applying the work limit, so a long
        # tail of not-yet-due watches cannot starve the ones that need a check.
        watches = query.order_by(WatchedDocument.last_checked_at.asc()).all()

        if due_only:
            now = datetime.utcnow()
            watches = [
                watch
                for watch in watches
                if watch.last_checked_at is None
                or watch.last_checked_at
                <= now - timedelta(days=max(1, watch.check_interval_days or 7))
            ]
        targets = [(watch.id, watch.owner_id) for watch in watches][: max(1, limit)]

    results = []
    for watch_id, watch_owner in targets:
        try:
            results.append(check_watch(watch_id, watch_owner))
        except Exception as exc:  # pragma: no cover - defensive
            results.append(
                {
                    "watch": {"id": watch_id},
                    "event": None,
                    "changed": False,
                    "comparison": None,
                    "error": str(exc),
                }
            )
    return results


def serialize_watch(watch: WatchedDocument, unread_events: int = 0) -> dict:
    return {
        "id": watch.id,
        "url": watch.url,
        "label": watch.label,
        "check_interval_days": watch.check_interval_days,
        "is_active": watch.is_active,
        "last_document_id": watch.last_document_id,
        "last_analysis_id": watch.last_analysis_id,
        "last_checked_at": watch.last_checked_at.isoformat() if watch.last_checked_at else None,
        "last_change_at": watch.last_change_at.isoformat() if watch.last_change_at else None,
        "last_status": watch.last_status,
        "last_error": watch.last_error,
        "unread_events": unread_events,
        "created_at": watch.created_at.isoformat() if watch.created_at else None,
    }


def serialize_event(event: WatchEvent) -> dict:
    diff = None
    if event.diff_json:
        try:
            diff = json.loads(event.diff_json)
        except (TypeError, ValueError):
            diff = None
    return {
        "id": event.id,
        "watch_id": event.watch_id,
        "document_id": event.document_id,
        "analysis_id": event.analysis_id,
        "previous_analysis_id": event.previous_analysis_id,
        "change_type": event.change_type,
        "summary": event.summary,
        "diff": diff,
        "seen": event.seen,
        "created_at": event.created_at.isoformat() if event.created_at else None,
    }


def _owned_watch(db, watch_id: int, owner_id: int) -> Optional[WatchedDocument]:
    return (
        db.query(WatchedDocument)
        .filter(WatchedDocument.id == watch_id, WatchedDocument.owner_id == owner_id)
        .first()
    )


def _unread_for(db, watch_id: int) -> int:
    return _unread_counts(db, [watch_id]).get(watch_id, 0)


def _unread_counts(db, watch_ids: list[int]) -> dict[int, int]:
    if not watch_ids:
        return {}
    rows = (
        db.query(WatchEvent.watch_id, WatchEvent.id)
        .filter(
            WatchEvent.watch_id.in_(watch_ids),
            WatchEvent.seen.is_(False),
            WatchEvent.change_type.in_(["changed", "first_check", "error"]),
        )
        .all()
    )
    counts: dict[int, int] = {}
    for watch_id, _event_id in rows:
        counts[watch_id] = counts.get(watch_id, 0) + 1
    return counts


def _summary_for(change_type: str, analysis: dict, comparison: Optional[dict]) -> str:
    clauses = analysis.get("clauses") or []
    distribution = analysis.get("risk_distribution") or {}
    high = distribution.get("HIGH", 0) + distribution.get("CRITICAL", 0)
    if change_type == "first_check":
        return (
            f"First snapshot captured: {len(clauses)} clauses detected, "
            f"{high} high or critical risk."
        )
    if comparison:
        return comparison.get("impact_summary") or (
            f"Change detected: {len(clauses)} clauses in the new version."
        )
    return f"Change detected: {len(clauses)} clauses in the new version."
