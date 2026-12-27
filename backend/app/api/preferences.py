"""Saved report preference endpoints."""

from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.base import get_db
from app.models.user import User
from app.services import preference_service

router = APIRouter()


class ReportPreferencesRequest(BaseModel):
    default_format: Literal["pdf", "txt", "json"] = "pdf"
    rights_framework: Optional[Literal["gdpr", "ccpa", "lgpd", "pipeda"]] = None
    lens_priorities: list[
        Literal["privacy", "money", "disputes", "ownership", "exit"]
    ] = Field(min_length=1, max_length=5)


@router.get("/preferences/report", tags=["preferences"])
async def get_report_preferences(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the signed-in user's saved report defaults."""
    return preference_service.get_report_preferences(db, current_user.id)


@router.put("/preferences/report", tags=["preferences"])
async def update_report_preferences(
    payload: ReportPreferencesRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Save Decision Brief defaults for the signed-in user."""
    try:
        return preference_service.set_report_preferences(
            db,
            current_user.id,
            default_format=payload.default_format,
            rights_framework=payload.rights_framework,
            lens_priorities=list(payload.lens_priorities),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
