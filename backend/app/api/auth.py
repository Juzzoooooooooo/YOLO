"""Authentication endpoints — single admin account."""
from __future__ import annotations

import os
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# ---------------------------------------------------------------------------
# JWT secret — auto-generated on first run, persisted in .secret file
# ---------------------------------------------------------------------------
_SECRET_FILE = Path(__file__).parent.parent.parent / ".jwt_secret"

def _get_secret() -> str:
    env_secret = os.environ.get("JWT_SECRET_KEY", "")
    if env_secret and env_secret != "tcs-boac-secret-change-in-production":
        return env_secret
    if _SECRET_FILE.exists():
        return _SECRET_FILE.read_text().strip()
    import secrets as _s
    secret = _s.token_hex(32)
    _SECRET_FILE.write_text(secret)
    return secret

SECRET_KEY = _get_secret()
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 8

# ---------------------------------------------------------------------------
# Simple in-memory rate limiter — max 10 login attempts per IP per 5 minutes
# ---------------------------------------------------------------------------
_login_attempts: dict[str, list[float]] = defaultdict(list)
_RATE_WINDOW = 300   # seconds
_RATE_MAX    = 10    # attempts

def _check_rate_limit(ip: str) -> None:
    now = time.time()
    attempts = [t for t in _login_attempts[ip] if now - t < _RATE_WINDOW]
    _login_attempts[ip] = attempts
    if len(attempts) >= _RATE_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Try again in 5 minutes.",
        )
    _login_attempts[ip].append(now)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _hash_password(password: str) -> str:
    import hashlib, secrets as _s
    salt = _s.token_hex(16)
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}${hashed}"


def _verify_password(password: str, hashed: str) -> bool:
    import hashlib
    try:
        salt, stored = hashed.split("$", 1)
        return hashlib.sha256(f"{salt}{password}".encode()).hexdigest() == stored
    except Exception:
        return False


def _create_token(username: str, must_change_password: bool = False) -> str:
    try:
        from jose import jwt
    except ImportError:
        import base64, json
        expire = time.time() + TOKEN_EXPIRE_HOURS * 3600
        payload = {"sub": username, "exp": expire, "mcp": must_change_password}
        return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()

    expire = datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS)
    return jwt.encode(
        {"sub": username, "exp": expire, "mcp": must_change_password},
        SECRET_KEY, algorithm=ALGORITHM,
    )


def _decode_token(token: str) -> Optional[dict]:
    try:
        from jose import jwt
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception:
        pass
    try:
        import base64, json
        payload = json.loads(base64.urlsafe_b64decode(token.encode()))
        if payload.get("exp", 0) > time.time():
            return payload
    except Exception:
        pass
    return None


def get_db():
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    payload = _decode_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"username": payload["sub"], "must_change_password": payload.get("mcp", False)}


def ensure_admin_exists():
    """Create the default admin account if none exists."""
    from app.core.database import SessionLocal
    from app.models.admin_user import AdminUser
    db = SessionLocal()
    try:
        if db.query(AdminUser).count() == 0:
            default_password = os.environ.get("ADMIN_PASSWORD", "admin123")
            user = AdminUser(
                username="admin",
                hashed_password=_hash_password(default_password),
                must_change_password=True,  # Force change on first login
            )
            db.add(user)
            db.commit()
            import logging
            logging.getLogger(__name__).info(
                "Default admin account created — please change the password on first login."
            )
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    must_change_password: bool = False
    expires_in: int = TOKEN_EXPIRE_HOURS * 3600


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else "unknown"
    _check_rate_limit(ip)

    from app.models.admin_user import AdminUser
    user = db.query(AdminUser).filter_by(username=form.username, is_active=True).first()
    if not user or not _verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user.last_login = datetime.now(timezone.utc)
    db.commit()

    return TokenResponse(
        access_token=_create_token(user.username, user.must_change_password),
        username=user.username,
        must_change_password=user.must_change_password,
    )


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.post("/change-password")
def change_password(
    body: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.admin_user import AdminUser

    user = db.query(AdminUser).filter_by(username=current_user["username"]).first()
    if not user or not _verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters")

    if body.current_password == body.new_password:
        raise HTTPException(status_code=400, detail="New password must be different from current password")

    user.hashed_password = _hash_password(body.new_password)
    user.must_change_password = False
    db.commit()

    return {
        "success": True,
        "message": "Password updated",
        "access_token": _create_token(user.username, False),
    }


@router.post("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    return {"success": True, "message": "Logged out"}
