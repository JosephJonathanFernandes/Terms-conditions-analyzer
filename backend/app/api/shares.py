"""Read-only share link endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.deps import get_current_user
from app.config import settings
from app.models.user import User
from app.services import badge_service, share_service

router = APIRouter()


class CreateShareRequest(BaseModel):
    expires_in_days: int = Field(default=30, ge=1, le=365)


class ShareResponse(BaseModel):
    id: int
    analysis_id: int
    token: str
    created_at: Optional[str] = None
    expires_at: Optional[str] = None
    revoked_at: Optional[str] = None
    view_count: int = 0
    last_viewed_at: Optional[str] = None
    url: Optional[str] = None


def _with_url(share: dict) -> dict:
    return {
        **share,
        "url": f"{settings.frontend_url.rstrip('/')}/share/{share['token']}",
    }


@router.post("/analysis/{analysis_id}/share", tags=["sharing"])
async def create_share(
    analysis_id: int,
    payload: CreateShareRequest,
    current_user: User = Depends(get_current_user),
):
    """Create a revocable read-only link. Requires sign-in."""
    try:
        share = share_service.create_share(
            analysis_id,
            owner_id=current_user.id,
            expires_in_days=payload.expires_in_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _with_url(share)


@router.get("/analysis/{analysis_id}/shares", tags=["sharing"])
async def list_shares(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
):
    try:
        shares = share_service.list_shares(analysis_id, owner_id=current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return [_with_url(share) for share in shares]


@router.delete("/shares/{token}", tags=["sharing"])
async def revoke_share(
    token: str,
    current_user: User = Depends(get_current_user),
):
    if not share_service.revoke_share(token, owner_id=current_user.id):
        raise HTTPException(status_code=404, detail="Share link not found")
    return {"ok": True}


@router.get("/shared/{token}", tags=["sharing"])
async def get_shared_report(token: str):
    """Public, read-only report. No account required."""
    report = share_service.get_shared_report(token)
    if not report:
        raise HTTPException(status_code=404, detail="This shared report is unavailable or has expired")
    return report


@router.get("/shared/{token}/badge.svg", tags=["sharing"])
async def get_shared_badge(token: str):
    """Embeddable SVG grade badge. Does not count as a report view."""
    badge = share_service.get_shared_badge(token)
    if not badge:
        raise HTTPException(status_code=404, detail="This shared report is unavailable or has expired")
    brief = badge["brief"]
    svg = badge_service.render_grade_badge(
        brief.get("grade", "?"),
        brief.get("score", 0),
        brief.get("verdict"),
    )
    return Response(
        content=svg,
        media_type="image/svg+xml; charset=utf-8",
        headers={"Cache-Control": "no-store"},
    )
