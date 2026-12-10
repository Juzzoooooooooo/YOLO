"""Authentication endpoints — single admin account."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "tcs-boac-secret-change-in-production")
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 8


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _hash_password(password: str) -> str:
    import hashlib, secrets as _s
    # Simple SHA-256 with a stored salt (bcrypt would be better in production
    # but avoids adding a C dependency to the Raspberry Pi install).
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


def _create_token(username: str) -> str:
    try:
        from jose import jwt
    except ImportError:
        # Fallback: simple base64 token (not for production)
        import base64, json, time
        payload = {"sub": username, "exp": time.time() + TOKEN_EXPIRE_HOURS * 3600}
        return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()

    expire = datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


def _decode_token(token: str) -> Optional[str]:
    try:
        from jose import jwt, JWTError
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except Exception:
        pass

    # Fallback for base64 tokens
    try:
        import base64, json, time
        payload = json.loads(base64.urlsafe_b64decode(token.encode()))
        if payload.get("exp", 0) > time.time():
            return payload.get("sub")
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


def get_current_user(token: str = Depends(oauth2_scheme)):
    username = _decode_token(token)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username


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
            )
            db.add(user)
            db.commit()
            import logging
            logging.getLogger(__name__).info(
                "Default admin account created (username: admin)"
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
    expires_in: int = TOKEN_EXPIRE_HOURS * 3600


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@router.post("/login", response_model=TokenResponse)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    from app.models.admin_user import AdminUser
    from sqlalchemy.sql import func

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
        access_token=_create_token(user.username),
        username=user.username,
    )


@router.get("/me")
def me(current_user: str = Depends(get_current_user)):
    return {"username": current_user}


@router.post("/change-password")
def change_password(
    body: ChangePasswordRequest,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.admin_user import AdminUser

    user = db.query(AdminUser).filter_by(username=current_user).first()
    if not user or not _verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters")

    user.hashed_password = _hash_password(body.new_password)
    db.commit()
    return {"success": True, "message": "Password updated"}


@router.post("/logout")
def logout(current_user: str = Depends(get_current_user)):
    # JWT is stateless — client just discards the token
    return {"success": True, "message": "Logged out"}
