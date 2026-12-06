"""FastAPI dependencies."""

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database.base import get_db
from app.models.user import User
from app.services import auth_service

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def _user_from_token(db: Session, token: str) -> Optional[User]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return auth_service.get_or_create_user(db, int(user_id))
    except (JWTError, ValueError, TypeError):
        return None


def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)
) -> User:
    """Get the current authenticated user from a JWT bearer token."""
    user = _user_from_token(db, token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_optional_user(
    db: Session = Depends(get_db),
    token: Optional[str] = Depends(oauth2_scheme_optional),
) -> Optional[User]:
    """Return the current user if a valid token is supplied, otherwise None.

    Used by endpoints that support both anonymous and authenticated usage.
    """
    if not token:
        return None
    return _user_from_token(db, token)


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Get current user and ensure they are active."""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


def get_current_admin_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """Get current user and ensure they are an admin."""
    if not auth_service.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return current_user


__all__ = [
    "get_db",
    "get_current_user",
    "get_optional_user",
    "get_current_active_user",
    "get_current_admin_user",
    "oauth2_scheme",
]
