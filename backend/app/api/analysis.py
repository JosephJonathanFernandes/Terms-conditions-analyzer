"""Analysis endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_optional_user
from app.models.user import User
from app.services import analysis_service

router = APIRouter()


class AnalyzeRequest(BaseModel):
    document_id: int
    explanation_level: str = Field(default="standard", pattern="^(simple|standard|detailed)$")


@router.post("/analyze", tags=["analysis"])
async def analyze(
    payload: AnalyzeRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    try:
        return analysis_service.run_analysis(
            payload.document_id,
            payload.explanation_level,
            owner_id=current_user.id if current_user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")


@router.get("/analysis/{analysis_id}", tags=["analysis"])
async def get_analysis(
    analysis_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    result = analysis_service.get_analysis(
        analysis_id, owner_id=current_user.id if current_user else None
    )
    if not result:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return result
