"""Authentication service: user registration, login, password hashing, JWT tokens."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User, UserRole


# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = settings.secret_key
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days
OAUTH_STATE_EXPIRE_MINUTES = 10


def normalize_email(email: str) -> str:
    """Normalize an email address for storage and lookup."""
    return email.strip().lower()


def _bcrypt_password(password: str) -> str:
    """Clamp a password to bcrypt's 72-byte input limit without splitting UTF-8."""
    encoded = password.encode("utf-8")
    if len(encoded) <= 72:
        return password
    return encoded[:72].decode("utf-8", errors="ignore")


def verify_password(plain_password: str, hashed_password: Optional[str]) -> bool:
    if not hashed_password:
        return False
    try:
        return pwd_context.verify(_bcrypt_password(plain_password), hashed_password)
    except (ValueError, TypeError):
        return False


def get_password_hash(password: str) -> str:
    return pwd_context.hash(_bcrypt_password(password))


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_oauth_state(provider: str) -> str:
    """Create a short-lived signed state value to protect the OAuth flow (CSRF)."""
    return create_access_token(
        {"sub": "oauth_state", "provider": provider},
        expires_delta=timedelta(minutes=OAUTH_STATE_EXPIRE_MINUTES),
    )


def verify_oauth_state(state: Optional[str], provider: str) -> bool:
    """Validate a state token produced by :func:`create_oauth_state`."""
    if not state:
        return False
    try:
        payload = jwt.decode(state, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return False
    return payload.get("sub") == "oauth_state" and payload.get("provider") == provider


def create_user(
    db: Session,
    email: str,
    password: str,
    username: Optional[str] = None,
    role: str = UserRole.user.value,
) -> User:
    """Create a new user with a hashed password."""
    user = User(
        email=normalize_email(email),
        username=username,
        hashed_password=get_password_hash(password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """Authenticate a user by email and password. Returns the user if valid."""
    user = db.query(User).filter(User.email == normalize_email(email)).first()
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == normalize_email(email)).first()


def get_user_by_oauth(db: Session, provider: str, oauth_id: str) -> Optional[User]:
    return (
        db.query(User)
        .filter(User.oauth_provider == provider, User.oauth_id == oauth_id)
        .first()
    )


def create_or_update_oauth_user(
    db: Session,
    provider: str,
    oauth_id: str,
    email: str,
    username: Optional[str] = None,
) -> User:
    """Create a new OAuth user or update an existing one."""
    user = get_user_by_oauth(db, provider, oauth_id)
    if user:
        user.email = normalize_email(email)
        if username:
            user.username = username
        db.commit()
        db.refresh(user)
        return user

    # Link an existing password account with the same email.
    existing = get_user_by_email(db, email)
    if existing:
        existing.oauth_provider = provider
        existing.oauth_id = oauth_id
        db.commit()
        db.refresh(existing)
        return existing

    user = User(
        email=normalize_email(email),
        username=username,
        oauth_provider=provider,
        oauth_id=oauth_id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_or_create_user(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def is_admin(user: User) -> bool:
    return user.role == UserRole.admin.value or user.is_superuser


# OAuth provider configurations
OAUTH_PROVIDERS = {
    "google": {
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "userinfo_url": "https://www.googleapis.com/oauth2/v2/userinfo",
        "scope": "openid email profile",
    },
    "github": {
        "client_id": settings.github_client_id,
        "client_secret": settings.github_client_secret,
        "authorize_url": "https://github.com/login/oauth/authorize",
        "token_url": "https://github.com/login/oauth/access_token",
        "userinfo_url": "https://api.github.com/user",
        "scope": "user:email",
    },
}
