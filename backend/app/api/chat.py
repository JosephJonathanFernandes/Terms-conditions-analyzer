"""Chat / Q&A endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_optional_user
from app.models.user import User
from app.services import analysis_service

router = APIRouter()


class ChatRequest(BaseModel):
    analysis_id: int
    question: str


@router.post("/chat", tags=["chat"])
async def chat(
    payload: ChatRequest,
    current_user: Optional[User] = Depends(get_optional_user),
):
    if not payload.question or not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question is required")
    try:
        return analysis_service.chat(
            payload.analysis_id,
            payload.question,
            owner_id=current_user.id if current_user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}")
