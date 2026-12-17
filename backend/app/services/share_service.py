"""Share link service: create, list, revoke, and resolve read-only reports."""

from __future__ import annotations

import json
import secrets
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.database.base import SessionLocal
from app.models.analysis import Analysis
from app.models.share import AnalysisShare
from app.services import analysis_service


def _owned_analysis(db: Session, analysis_id: int, owner_id: int) -> Optional[Analysis]:
    return (
        db.query(Analysis)
        .filter(Analysis.id == analysis_id, Analysis.owner_id == owner_id)
        .first()
    )


def create_share(
    analysis_id: int,
    owner_id: int,
    expires_in_days: int = 30,
) -> dict:
    """Create a revocable read-only link for an analysis owned by ``owner_id``."""
    with SessionLocal() as db:
        analysis = _owned_analysis(db, analysis_id, owner_id)
        if not analysis:
            raise ValueError("Analysis not found")

        token = secrets.token_urlsafe(32)
        expires_at = None
        if expires_in_days and expires_in_days > 0:
            expires_at = datetime.utcnow() + timedelta(days=min(expires_in_days, 365))

        share = AnalysisShare(
            analysis_id=analysis_id,
            created_by=owner_id,
            token=token,
            expires_at=expires_at,
        )
        db.add(share)
        db.commit()
        db.refresh(share)
        return _serialize_share(share)


def list_shares(analysis_id: int, owner_id: int) -> list[dict]:
    with SessionLocal() as db:
        analysis = _owned_analysis(db, analysis_id, owner_id)
        if not analysis:
            raise ValueError("Analysis not found")
        shares = (
            db.query(AnalysisShare)
            .filter(AnalysisShare.analysis_id == analysis_id)
            .order_by(AnalysisShare.created_at.desc())
            .all()
        )
        return [_serialize_share(share) for share in shares]


def revoke_share(token: str, owner_id: int) -> bool:
    with SessionLocal() as db:
        share = (
            db.query(AnalysisShare)
            .filter(
                AnalysisShare.token == token,
                AnalysisShare.created_by == owner_id,
            )
            .first()
        )
        if not share:
            return False
        if share.revoked_at is None:
            share.revoked_at = datetime.utcnow()
            db.commit()
        return True


def _resolve_share(db: Session, token: str) -> Optional[AnalysisShare]:
    """Return a live share or None for missing, revoked, and expired links.

    Expired and revoked links are treated as not found so the API does not
    reveal whether a link ever existed.
    """
    share = db.query(AnalysisShare).filter(AnalysisShare.token == token).first()
    if not share or share.revoked_at is not None:
        return None
    if share.expires_at is not None and share.expires_at < datetime.utcnow():
        return None
    return share


def get_shared_report(token: str, count_view: bool = True) -> Optional[dict]:
    """Resolve a public share token to a read-only report."""
    with SessionLocal() as db:
        share = _resolve_share(db, token)
        if not share:
            return None

        if count_view:
            share.view_count = (share.view_count or 0) + 1
            share.last_viewed_at = datetime.utcnow()
            db.commit()
            db.refresh(share)

        analysis = analysis_service.get_analysis(
            share.analysis_id, owner_id=share.created_by
        )
        if not analysis:
            return None
        try:
            brief = analysis_service.get_brief(
                share.analysis_id, owner_id=share.created_by
            )
        except ValueError:
            return None

        return {
            "share": _serialize_share(share),
            "analysis": analysis,
            "brief": brief,
        }


def get_shared_badge(token: str) -> Optional[dict]:
    """Return the brief behind a live share without counting a page view."""
    report = get_shared_report(token, count_view=False)
    if not report:
        return None
    return {"brief": report["brief"], "share": report["share"]}


def _serialize_share(share: AnalysisShare) -> dict:
    return {
        "id": share.id,
        "analysis_id": share.analysis_id,
        "token": share.token,
        "created_at": share.created_at.isoformat() if share.created_at else None,
        "expires_at": share.expires_at.isoformat() if share.expires_at else None,
        "revoked_at": share.revoked_at.isoformat() if share.revoked_at else None,
        "view_count": share.view_count or 0,
        "last_viewed_at": share.last_viewed_at.isoformat() if share.last_viewed_at else None,
    }
