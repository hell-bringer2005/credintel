import uuid
from typing import Optional, List
from sqlalchemy import String, Float, Integer, Boolean, ForeignKey, DateTime, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    monthly_income_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    employment_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    sessions: Mapped[List["AuthSession"]] = relationship("AuthSession", back_populates="user", cascade="all, delete-orphan")
    cards: Mapped[List["UserCard"]] = relationship("UserCard", back_populates="user", cascade="all, delete-orphan")
    uploaded_documents: Mapped[List["UserUploadedDocument"]] = relationship("UserUploadedDocument", back_populates="user", cascade="all, delete-orphan")


class UserCard(Base):
    __tablename__ = "user_cards"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False)
    card_version_id: Mapped[str] = mapped_column(String, ForeignKey("card_versions.id"), nullable=False)
    custom_nickname: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    billing_cycle_day: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="cards")
    card_version: Mapped["CardVersion"] = relationship("CardVersion")


class UserUploadedDocument(Base):
    __tablename__ = "user_uploaded_documents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(50), default="application/pdf")
    status: Mapped[str] = mapped_column(String(20), default="PROCESSING")  # PROCESSING, COMPLETED, FAILED
    uploaded_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="uploaded_documents")
    findings: Mapped[List["FinePrintFinding"]] = relationship("FinePrintFinding", back_populates="document", cascade="all, delete-orphan")


class FinePrintFinding(Base):
    __tablename__ = "fine_print_findings"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id: Mapped[str] = mapped_column(String, ForeignKey("user_uploaded_documents.id"), nullable=False)
    finding_category: Mapped[str] = mapped_column(String(50), nullable=False)  # FEE, REWARD_CAP, EXCLUSION, PENALTY, LOUNGE_CONDITION
    severity: Mapped[str] = mapped_column(String(20), default="IMPORTANT")  # CRITICAL, IMPORTANT, EASY_TO_MISS, INFO
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    explanation: Mapped[str] = mapped_column(String, nullable=False)
    amount_or_rate: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    section_title: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    excerpt_text: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    document: Mapped["UserUploadedDocument"] = relationship("UserUploadedDocument", back_populates="findings")


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False, index=True)
    expires_at: Mapped[DateTime] = mapped_column(DateTime, nullable=False, index=True)
    user: Mapped["User"] = relationship("User", back_populates="sessions")
