import uuid
from typing import Optional, List
from sqlalchemy import String, Float, Integer, Boolean, ForeignKey, DateTime, func, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class RewardProgram(Base):
    __tablename__ = "reward_programs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    card_version_id: Mapped[str] = mapped_column(String, ForeignKey("card_versions.id"), nullable=False, unique=True)
    program_name: Mapped[str] = mapped_column(String(100), nullable=False)
    currency_name: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g., "Reward Points", "NeuCoins", "Cashback"
    point_monetary_value_inr: Mapped[float] = mapped_column(Float, default=0.25)
    expiry_period_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    redemption_fee_inr: Mapped[float] = mapped_column(Float, default=0.0)

    card_version: Mapped["CardVersion"] = relationship("CardVersion", back_populates="reward_program")
    rules: Mapped[List["RewardRule"]] = relationship("RewardRule", back_populates="reward_program", cascade="all, delete-orphan")
    transfer_partners: Mapped[List["TransferPartner"]] = relationship("TransferPartner", back_populates="reward_program", cascade="all, delete-orphan")


class RewardRule(Base):
    __tablename__ = "reward_rules"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    reward_program_id: Mapped[str] = mapped_column(String, ForeignKey("reward_programs.id"), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(30), nullable=False)  # BASE, ACCELERATED, TIERED
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # DINING, TRAVEL, RENT, FUEL, UTILITIES, EDUCATION, SHOPPING, GENERAL
    multiplier: Mapped[float] = mapped_column(Float, default=1.0)
    point_rate_percent: Mapped[float] = mapped_column(Float, default=1.0)
    min_tx_amount: Mapped[float] = mapped_column(Float, default=0.0)
    max_tx_amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cap_points: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cap_period: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # MONTHLY, PER_TX, CALENDAR_YEAR
    channel: Mapped[str] = mapped_column(String(20), default="ALL")  # ONLINE, POS, INTERNATIONAL, ALL
    source_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("sources.id"), nullable=True)

    reward_program: Mapped["RewardProgram"] = relationship("RewardProgram", back_populates="rules")
    source: Mapped[Optional["Source"]] = relationship("Source")


class RewardExclusion(Base):
    __tablename__ = "reward_exclusions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    card_version_id: Mapped[str] = mapped_column(String, ForeignKey("card_versions.id"), nullable=False)
    mcc_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # e.g., "6513" for Rent, "5541" for Fuel
    category_name: Mapped[str] = mapped_column(String(50), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("sources.id"), nullable=True)

    card_version: Mapped["CardVersion"] = relationship("CardVersion", back_populates="reward_exclusions")
    source: Mapped[Optional["Source"]] = relationship("Source")
