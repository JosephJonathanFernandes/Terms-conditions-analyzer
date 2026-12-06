"""History endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_optional_user
from app.models.user import User
from app.services import analysis_service

router = APIRouter()


@router.get("/history", tags=["history"])
async def history(current_user: Optional[User] = Depends(get_optional_user)):
    return analysis_service.list_history(
        owner_id=current_user.id if current_user else None
    )


@router.delete("/history/{analysis_id}", tags=["history"])
async def delete_history(
    analysis_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    ok = analysis_service.delete_analysis(
        analysis_id, owner_id=current_user.id if current_user else None
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return {"ok": True}
