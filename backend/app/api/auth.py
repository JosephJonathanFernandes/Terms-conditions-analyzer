"""Authentication API endpoints: register, login, logout, OAuth providers."""

from typing import Optional
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.config import settings
from app.database.base import get_db
from app.models.user import User
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    username: Optional[str] = Field(default=None, min_length=2, max_length=100)

    @field_validator("password")
    @classmethod
    def password_within_bcrypt_limit(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return value


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    username: Optional[str] = None
    is_active: bool
    role: str
    oauth_provider: Optional[str] = None

    model_config = {"from_attributes": True}


def _get_provider(provider: str) -> dict:
    """Resolve an OAuth provider config or raise a 404."""
    config = auth_service.OAUTH_PROVIDERS.get(provider)
    if config is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unsupported OAuth provider: {provider}",
        )
    if not config["client_id"] or not config["client_secret"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"OAuth provider {provider} is not configured",
        )
    return config


def _callback_url(provider: str) -> str:
    return f"{settings.base_url.rstrip('/')}/auth/oauth/{provider}/callback"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    """Register a new user with email and password."""
    if auth_service.get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if payload.username and db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    try:
        user = auth_service.create_user(
            db,
            email=payload.email,
            password=payload.password,
            username=payload.username,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email or username already registered")
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticate a user and return a JWT access token."""
    user = auth_service.authenticate_user(db, payload.email, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    access_token = auth_service.create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
def logout():
    """Logout the user (JWT tokens are stateless; the client discards its token)."""
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_active_user)):
    """Return the currently authenticated user."""
    return current_user


@router.get("/providers")
def list_oauth_providers():
    """List OAuth providers and whether they are configured."""
    return [
        {
            "name": name,
            "configured": bool(config["client_id"] and config["client_secret"]),
        }
        for name, config in auth_service.OAUTH_PROVIDERS.items()
    ]


@router.get("/oauth/{provider}")
def oauth_authorize(provider: str):
    """Start the OAuth authorization-code flow."""
    config = _get_provider(provider)
    state = auth_service.create_oauth_state(provider)
    params = {
        "client_id": config["client_id"],
        "redirect_uri": _callback_url(provider),
        "scope": config["scope"],
        "state": state,
        "response_type": "code",
    }
    return RedirectResponse(url=f"{config['authorize_url']}?{urlencode(params)}")


@router.get("/oauth/{provider}/callback")
async def oauth_callback(
    provider: str,
    code: str = Query(...),
    state: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Handle the OAuth provider callback and issue an application JWT."""
    config = _get_provider(provider)
    if not auth_service.verify_oauth_state(state, provider):
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state")

    headers = {"Accept": "application/json"}
    async with httpx.AsyncClient(timeout=20) as client:
        token_response = await client.post(
            config["token_url"],
            data={
                "client_id": config["client_id"],
                "client_secret": config["client_secret"],
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": _callback_url(provider),
            },
            headers=headers,
        )
        if token_response.status_code != 200:
            raise HTTPException(status_code=400, detail="OAuth token exchange failed")
        provider_token = token_response.json().get("access_token")
        if not provider_token:
            raise HTTPException(status_code=400, detail="OAuth provider returned no access token")

        user_response = await client.get(
            config["userinfo_url"],
            headers={"Authorization": f"Bearer {provider_token}", "Accept": "application/json"},
        )
        if user_response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to fetch OAuth user info")
        user_info = user_response.json()

        if provider == "github":
            email = user_info.get("email")
            if not email:
                email_response = await client.get(
                    "https://api.github.com/user/emails",
                    headers={
                        "Authorization": f"Bearer {provider_token}",
                        "Accept": "application/json",
                    },
                )
                if email_response.status_code == 200:
                    emails = email_response.json()
                    primary = [e for e in emails if e.get("primary") and e.get("verified")]
                    fallback = [e for e in emails if e.get("verified")]
                    if primary:
                        email = primary[0]["email"]
                    elif fallback:
                        email = fallback[0]["email"]
            username = user_info.get("login")
            oauth_id = str(user_info.get("id"))
        else:  # google
            email = user_info.get("email")
            username = user_info.get("name")
            oauth_id = str(user_info.get("id"))

    if not email or not oauth_id:
        raise HTTPException(status_code=400, detail="Could not retrieve account details from OAuth provider")

    user = auth_service.create_or_update_oauth_user(
        db, provider=provider, oauth_id=oauth_id, email=email, username=username
    )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")

    access_token = auth_service.create_access_token(data={"sub": str(user.id)})
    redirect = f"{settings.frontend_url.rstrip('/')}/auth/callback?{urlencode({'token': access_token, 'provider': provider})}"
    return RedirectResponse(url=redirect)
