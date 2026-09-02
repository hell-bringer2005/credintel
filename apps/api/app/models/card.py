import uuid
from typing import Optional, List
from datetime import date
from sqlalchemy import String, Boolean, Float, Date, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Card(Base):
    __tablename__ = "cards"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    bank_id: Mapped[str] = mapped_column(String, ForeignKey("banks.id"), nullable=False)
    network_id: Mapped[str] = mapped_column(String, ForeignKey("card_networks.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    tier: Mapped[str] = mapped_column(String(50), nullable=False)  # ULTRA_PREMIUM, PREMIUM, MID_TIER, ENTRY, CO_BRANDED
    target_segment: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())

    bank: Mapped["Bank"] = relationship("Bank", back_populates="cards")
    network: Mapped["CardNetwork"] = relationship("CardNetwork", back_populates="cards")
    versions: Mapped[List["CardVersion"]] = relationship("CardVersion", back_populates="card", cascade="all, delete-orphan")


class CardVersion(Base):
    __tablename__ = "card_versions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    card_id: Mapped[str] = mapped_column(String, ForeignKey("cards.id"), nullable=False)
    version_name: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g., "v2024.1", "v2025.1"
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)

    joining_fee: Mapped[float] = mapped_column(Float, default=0.0)
    annual_fee: Mapped[float] = mapped_column(Float, default=0.0)
    renewal_fee: Mapped[float] = mapped_column(Float, default=0.0)
    fee_waiver_spend_threshold: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    forex_markup_percent: Mapped[float] = mapped_column(Float, default=3.5)
    apr_percent: Mapped[float] = mapped_column(Float, default=42.0)

    card: Mapped["Card"] = relationship("Card", back_populates="versions")
    reward_program: Mapped[Optional["RewardProgram"]] = relationship("RewardProgram", back_populates="card_version", uselist=False, cascade="all, delete-orphan")
    reward_exclusions: Mapped[List["RewardExclusion"]] = relationship("RewardExclusion", back_populates="card_version", cascade="all, delete-orphan")
    lounge_access_rules: Mapped[List["LoungeAccessRule"]] = relationship("LoungeAccessRule", back_populates="card_version", cascade="all, delete-orphan")
    milestones: Mapped[List["Milestone"]] = relationship("Milestone", back_populates="card_version", cascade="all, delete-orphan")
