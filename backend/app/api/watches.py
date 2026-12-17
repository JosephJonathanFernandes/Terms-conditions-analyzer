"""Watchlist endpoints: monitor terms pages for changes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.deps import get_current_user
from app.models.user import User
from app.services import watch_service

router = APIRouter()


class CreateWatchRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)
    label: Optional[str] = Field(default=None, max_length=255)
    check_interval_days: int = Field(default=7, ge=1, le=365)


class UpdateWatchRequest(BaseModel):
    label: Optional[str] = Field(default=None, max_length=255)
    check_interval_days: Optional[int] = Field(default=None, ge=1, le=365)
    is_active: Optional[bool] = None


class NotificationPreferenceRequest(BaseModel):
    enabled: bool


@router.post("/watches", tags=["watches"])
async def create_watch(
    payload: CreateWatchRequest,
    current_user: User = Depends(get_current_user),
):
    """Create a watch and capture the first snapshot immediately."""
    try:
        watch = watch_service.create_watch(
            payload.url,
            owner_id=current_user.id,
            label=payload.label,
            check_interval_days=payload.check_interval_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return watch


@router.get("/watches", tags=["watches"])
async def list_watches(current_user: User = Depends(get_current_user)):
    return watch_service.list_watches(current_user.id)


@router.get("/watches/unread-count", tags=["watches"])
async def unread_count(current_user: User = Depends(get_current_user)):
    return {"count": watch_service.unread_count(current_user.id)}


@router.get("/watches/notifications", tags=["watches"])
async def get_notifications(current_user: User = Depends(get_current_user)):
    """Return whether email digests are enabled for this account."""
    return watch_service.get_notification_preference(current_user.id)


@router.patch("/watches/notifications", tags=["watches"])
async def set_notifications(
    payload: NotificationPreferenceRequest,
    current_user: User = Depends(get_current_user),
):
    """Opt in or out of emailed watch-change digests."""
    return watch_service.set_notification_preference(
        current_user.id, payload.enabled
    )


@router.post("/watches/check-all", tags=["watches"])
async def check_all(
    due_only: bool = Query(True),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
):
    """Re-check the current user's watches that are due."""
    return watch_service.check_all_watches(
        owner_id=current_user.id, due_only=due_only, limit=limit
    )


@router.get("/watches/{watch_id}", tags=["watches"])
async def get_watch(
    watch_id: int,
    current_user: User = Depends(get_current_user),
):
    watch = watch_service.get_watch(watch_id, current_user.id)
    if not watch:
        raise HTTPException(status_code=404, detail="Watch not found")
    return watch


@router.patch("/watches/{watch_id}", tags=["watches"])
async def update_watch(
    watch_id: int,
    payload: UpdateWatchRequest,
    current_user: User = Depends(get_current_user),
):
    watch = watch_service.update_watch(
        watch_id,
        current_user.id,
        label=payload.label,
        check_interval_days=payload.check_interval_days,
        is_active=payload.is_active,
    )
    if not watch:
        raise HTTPException(status_code=404, detail="Watch not found")
    return watch


@router.delete("/watches/{watch_id}", tags=["watches"])
async def delete_watch(
    watch_id: int,
    current_user: User = Depends(get_current_user),
):
    if not watch_service.delete_watch(watch_id, current_user.id):
        raise HTTPException(status_code=404, detail="Watch not found")
    return {"ok": True}


@router.post("/watches/{watch_id}/check", tags=["watches"])
async def check_watch(
    watch_id: int,
    current_user: User = Depends(get_current_user),
):
    """Re-check one URL now. Returns the new snapshot and a clause diff."""
    try:
        return watch_service.check_watch(watch_id, current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/watches/{watch_id}/events", tags=["watches"])
async def list_events(
    watch_id: int,
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
):
    try:
        return watch_service.list_events(watch_id, current_user.id, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/watches/{watch_id}/events/seen", tags=["watches"])
async def mark_seen(
    watch_id: int,
    current_user: User = Depends(get_current_user),
):
    try:
        count = watch_service.mark_events_seen(watch_id, current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"ok": True, "marked": count}
