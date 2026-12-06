"""Comparison endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_optional_user
from app.models.user import User
from app.services import analysis_service

router = APIRouter()


class CompareRequest(BaseModel):
    analysis_id_a: int
    analysis_id_b: int


@router.post("/compare", tags=["comparison"])
async def compare(
    payload: CompareRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        return analysis_service.compare_analyses(
            payload.analysis_id_a,
            payload.analysis_id_b,
            owner_id=current_user.id if current_user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=f"Comparison failed: {exc}")
