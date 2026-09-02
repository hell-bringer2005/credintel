import uuid
from typing import Optional, List
from datetime import date
from sqlalchemy import String, Float, Integer, Boolean, ForeignKey, DateTime, Date, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_type: Mapped[str] = mapped_column(String(30), nullable=False)  # OFFICIAL_DOCUMENT, BANK_WEBSITE, REGULATORY_FILING, USER_UPLOAD
    verification_status: Mapped[str] = mapped_column(String(20), default="UNVERIFIED")  # UNVERIFIED, AI_EXTRACTED, HUMAN_VERIFIED
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0)
    effective_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    documents: Mapped[List["SourceDocument"]] = relationship("SourceDocument", back_populates="source", cascade="all, delete-orphan")


class SourceDocument(Base):
    __tablename__ = "source_documents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id: Mapped[str] = mapped_column(String, ForeignKey("sources.id"), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)  # SHA256 checksum
    mime_type: Mapped[str] = mapped_column(String(50), default="application/pdf")
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(30), nullable=False)  # MITC, REWARD_POLICY, TERMS, FEE_SCHEDULE
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    extracted_text: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    source: Mapped["Source"] = relationship("Source", back_populates="documents")


class PolicyChangeEvent(Base):
    __tablename__ = "policy_change_events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    card_id: Mapped[str] = mapped_column(String, ForeignKey("cards.id"), nullable=False)
    from_version_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("card_versions.id"), nullable=True)
    to_version_id: Mapped[str] = mapped_column(String, ForeignKey("card_versions.id"), nullable=False)
    change_type: Mapped[str] = mapped_column(String(50), nullable=False)  # FEE_INCREASE, REWARD_REDUCTION, CAP_ADDED, LOUNGE_RESTRICTION
    attribute_name: Mapped[str] = mapped_column(String(100), nullable=False)
    value_before: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    value_after: Mapped[str] = mapped_column(String(255), nullable=False)
    impact_level: Mapped[str] = mapped_column(String(20), default="MEDIUM")  # HIGH, MEDIUM, LOW
    change_summary: Mapped[str] = mapped_column(String(500), nullable=False)
    detected_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    verified_by_admin: Mapped[bool] = mapped_column(Boolean, default=False)
