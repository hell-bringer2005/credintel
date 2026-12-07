"""Signed guest sessions isolate documents; authenticated callers may use a bearer token."""
import uuid
from datetime import datetime, timedelta, timezone
from fastapi import Request, Response, HTTPException
from jose import jwt, JWTError
from app.core.config import settings

COOKIE = "credintel_policy_session"
AUTH_COOKIE = "credintel_account_session"

def account_user_id(request: Request) -> str:
    authorization = request.headers.get("Authorization")
    token = request.cookies.get(AUTH_COOKIE)
    if authorization:
        try:
            scheme, token = authorization.split(" ", 1)
            if scheme.lower() != "bearer":
                raise ValueError()
        except ValueError:
            raise HTTPException(status_code=401, detail="Invalid access token.")
    if not token:
        raise HTTPException(status_code=401, detail="Login required.")
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("purpose") == "policy_guest":
            raise ValueError()
        return str(uuid.UUID(payload["user_id"]))
    except (JWTError, ValueError, KeyError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid or expired access token.")

def policy_owner(request: Request, response: Response) -> str:
    if request.headers.get("Authorization") or request.cookies.get(AUTH_COOKIE):
        return account_user_id(request)
    token = request.cookies.get(COOKIE)
    if token:
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            if payload.get("purpose") == "policy_guest":
                return str(uuid.UUID(payload["sub"]))
        except (JWTError, ValueError, KeyError, TypeError):
            pass
    owner = str(uuid.uuid4())
    token = jwt.encode({"sub": owner, "purpose": "policy_guest", "exp": datetime.now(timezone.utc) + timedelta(days=1)}, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    response.set_cookie(COOKIE, token, max_age=86400, httponly=True, samesite="strict", secure=settings.ENVIRONMENT == "production")
    return owner
