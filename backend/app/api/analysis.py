"""Analysis endpoints."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, Field

from app.api.deps import get_optional_user
from app.config import settings
from app.models.user import User
from app.services import analysis_service, receipt_service

router = APIRouter()


class AnalyzeRequest(BaseModel):
    document_id: int
    explanation_level: str = Field(default="standard", pattern="^(simple|standard|detailed)$")


class VerifyReceiptRequest(BaseModel):
    receipt: dict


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


@router.get("/documents/{document_id}/analysis", tags=["analysis"])
async def get_document_analysis(
    document_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Return the newest analysis for a document (used by the upload flow)."""
    result = analysis_service.latest_analysis_for_document(
        document_id, owner_id=current_user.id if current_user else None
    )
    if not result:
        raise HTTPException(status_code=404, detail="No analysis found for this document")
    return result


@router.get("/clauses/{clause_id}", tags=["analysis"])
async def get_clause(
    clause_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Return one clause with related clauses from the same analysis."""
    result = analysis_service.get_clause(
        clause_id, owner_id=current_user.id if current_user else None
    )
    if not result:
        raise HTTPException(status_code=404, detail="Clause not found")
    return result


@router.get("/analysis/{analysis_id}/brief", tags=["analysis"])
async def get_brief(
    analysis_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Return the deterministic Decision Brief for an analysis."""
    try:
        return analysis_service.get_brief(
            analysis_id, owner_id=current_user.id if current_user else None
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/analysis/{analysis_id}/rights-letter", tags=["analysis"])
async def get_rights_letter(
    analysis_id: int,
    framework: str = Query("gdpr", pattern="^(gdpr|ccpa|lgpd|pipeda)$"),
    name: Optional[str] = Query(None, max_length=200),
    email: Optional[str] = Query(None, max_length=320),
    company: Optional[str] = Query(None, max_length=200),
    download: bool = Query(False),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Generate a ready-to-send GDPR, CCPA/CPRA, LGPD, or PIPEDA data rights request."""
    try:
        letter = analysis_service.get_rights_letter(
            analysis_id,
            framework=framework,
            owner_id=current_user.id if current_user else None,
            name=name,
            email=email,
            company=company,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    if download:
        return PlainTextResponse(
            letter["body"],
            media_type="text/plain",
            headers={
                "Content-Disposition": f'attachment; filename="{letter["filename"]}"'
            },
        )
    return letter


@router.get("/analysis/{analysis_id}/negotiation-letter", tags=["analysis"])
async def get_negotiation_letter(
    analysis_id: int,
    name: Optional[str] = Query(None, max_length=200),
    email: Optional[str] = Query(None, max_length=320),
    company: Optional[str] = Query(None, max_length=200),
    download: bool = Query(False),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Generate a letter asking the company to change its riskiest clauses."""
    try:
        letter = analysis_service.get_negotiation_letter(
            analysis_id,
            owner_id=current_user.id if current_user else None,
            name=name,
            email=email,
            company=company,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    if download:
        return PlainTextResponse(
            letter["body"],
            media_type="text/plain",
            headers={
                "Content-Disposition": f'attachment; filename="{letter["filename"]}"'
            },
        )
    return letter


@router.get("/analysis/{analysis_id}/deadlines.ics", tags=["analysis"])
async def get_deadlines_ics(
    analysis_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Download detected deadlines as a calendar file."""
    try:
        ics = analysis_service.get_deadlines_ics(
            analysis_id,
            owner_id=current_user.id if current_user else None,
            analysis_url=f"{settings.frontend_url.rstrip('/')}/results/{analysis_id}",
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return PlainTextResponse(
        ics,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="clauseclear-deadlines-{analysis_id}.ics"'
        },
    )


@router.get("/analysis/{analysis_id}/lens", tags=["analysis"])
async def get_lens(
    analysis_id: int,
    priorities: Optional[str] = Query(None, max_length=200),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Return the Decision Brief re-weighted around the selected priorities."""
    selected = [part.strip() for part in (priorities or "").split(",") if part.strip()]
    try:
        return analysis_service.get_lens(
            analysis_id,
            priorities=selected or None,
            owner_id=current_user.id if current_user else None,
        )
    except ValueError as exc:
        message = str(exc)
        status_code = 422 if message.startswith("Unknown priority") else 404
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/analysis/{analysis_id}/receipt", tags=["analysis"])
async def get_receipt(
    analysis_id: int,
    download: bool = Query(False),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Issue a signed Terms Receipt recording what was analyzed."""
    try:
        receipt = analysis_service.get_receipt(
            analysis_id,
            owner_id=current_user.id if current_user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    if download:
        return Response(
            content=json.dumps(receipt, indent=2, sort_keys=True),
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="clauseclear-receipt-{analysis_id}.json"'
            },
        )
    return receipt


@router.post("/receipts/verify", tags=["analysis"])
async def verify_receipt(payload: VerifyReceiptRequest):
    """Verify a Terms Receipt's signature. No account required."""
    return receipt_service.verify_receipt(
        payload.receipt, secret=settings.secret_key
    )
