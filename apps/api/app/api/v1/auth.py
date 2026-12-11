"""
Authentication API
JWT-based auth with register, login, and token refresh.
"""

from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timedelta, timezone
import jwt
from jwt import PyJWTError as JWTError
import bcrypt
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User, UserCard, AuthSession
from app.models.card import Card, CardVersion
from app.core.policy_session import AUTH_COOKIE, account_user_id
from app.services.policy_rag import policy_rag
import re

router = APIRouter()

# Security config
SECRET_KEY = settings.JWT_SECRET_KEY
ALGORITHM = settings.JWT_ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > 72:
        raise HTTPException(status_code=422, detail="Password must be at most 72 UTF-8 bytes.")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("ascii"))
    except (ValueError, TypeError):
        return False


class UserRegister(BaseModel):
    email: str = Field(..., min_length=3, max_length=254, json_schema_extra={"example": "user@example.com"})
    password: str = Field(..., min_length=10, max_length=72, json_schema_extra={"example": "securepassword123"})
    full_name: str = Field(..., min_length=1, max_length=100, json_schema_extra={"example": "John Doe"})
    monthly_income_inr: Optional[float] = Field(None, json_schema_extra={"example": 100000})


class UserLogin(BaseModel):
    email: str = Field(..., min_length=3, max_length=254, json_schema_extra={"example": "user@example.com"})
    password: str = Field(..., min_length=1, max_length=72, json_schema_extra={"example": "securepassword123"})


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES


def create_access_token(user: User, db: Session):
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    session = AuthSession(user_id=user.id, expires_at=expire.replace(tzinfo=None))
    db.add(session)
    db.flush()
    token = jwt.encode({"sub": user.id, "user_id": user.id, "jti": session.id, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)
    db.commit()
    return token


@router.post("/register", summary="Register new user")
def register(req: UserRegister, response: Response, db: Session = Depends(get_db)):
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", req.email.strip()) or req.email.strip().lower().endswith("@guest.invalid"):
        raise HTTPException(status_code=422, detail="Use a valid email address.")
    # Check if user exists
    existing = db.query(User).filter(User.email == req.email.strip().lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=req.email.strip().lower(),
        password_hash=hash_password(req.password),
        full_name=req.full_name,
        monthly_income_inr=req.monthly_income_inr,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Account already exists.")
    db.refresh(user)
    
    # Generate token
    token = create_access_token(user, db)
    response.set_cookie(AUTH_COOKIE, token, httponly=True, secure=settings.ENVIRONMENT == "production", samesite="strict", max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    return {"access_token": token, "token_type": "bearer", "user_id": user.id}


@router.post("/login", summary="Login and get JWT token")
def login(req: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email.strip().lower()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token(user, db)
    response.set_cookie(AUTH_COOKIE, token, httponly=True, secure=settings.ENVIRONMENT == "production", samesite="strict", max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    return {"access_token": token, "token_type": "bearer", "user_id": user.id}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(AUTH_COOKIE)
    authorization = request.headers.get("Authorization", "")
    if authorization.lower().startswith("bearer "):
        token = authorization[7:]
    if token:
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"], options={"require": ["exp", "sub", "jti"]})
            session = db.get(AuthSession, payload.get("jti")) if payload.get("jti") else None
            if session and session.user_id == payload.get("user_id"):
                db.delete(session)
                db.commit()
        except JWTError:
            pass
    response.delete_cookie(AUTH_COOKIE, secure=settings.ENVIRONMENT == "production", httponly=True, samesite="strict")
    return {"status": "signed_out"}


@router.get("/me")
def me(user_id: str = Depends(account_user_id), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user or user.email.endswith("@guest.invalid"):
        raise HTTPException(status_code=401, detail="Account not found.")
    return {"id": user.id, "email": user.email, "full_name": user.full_name}


class WalletRequest(BaseModel):
    card_slugs: List[str] = Field(max_length=50)


@router.get("/wallet")
def wallet(user_id: str = Depends(account_user_id), db: Session = Depends(get_db)):
    me(user_id, db)
    rows = db.query(UserCard).filter_by(user_id=user_id).all()
    return {"card_slugs": sorted({r.card_version.card.slug for r in rows if r.card_version and r.card_version.card})}


@router.put("/wallet")
def save_wallet(req: WalletRequest, user_id: str = Depends(account_user_id), db: Session = Depends(get_db)):
    me(user_id, db)
    slugs = set(req.card_slugs)
    cards = db.query(Card).filter(Card.slug.in_(slugs)).all() if slugs else []
    versions = [next((v for v in c.versions if v.is_current), None) for c in cards]
    if len(cards) != len(slugs) or any(v is None for v in versions):
        raise HTTPException(status_code=422, detail="One or more cards are unavailable.")
    db.query(UserCard).filter_by(user_id=user_id).delete(synchronize_session=False)
    for v in versions:
        db.add(UserCard(user_id=user_id, card_version_id=v.id))
    db.commit()
    return {"card_slugs": sorted(slugs)}


class DeleteAccountRequest(BaseModel):
    password: str = Field(min_length=1, max_length=72)

@router.delete("/me")
def delete_account(req: DeleteAccountRequest, response: Response, user_id: str = Depends(account_user_id), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    for doc in user.uploaded_documents:
        policy_rag.delete_document(str(doc.id))
    db.delete(user)
    db.commit()
    response.delete_cookie(AUTH_COOKIE, secure=settings.ENVIRONMENT == "production", httponly=True, samesite="strict")
    return {"deleted": True}
