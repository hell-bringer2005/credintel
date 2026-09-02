import uuid
from typing import Optional
from sqlalchemy import String, Float, Integer, Boolean, ForeignKey, DateTime, func, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class LoungeAccessRule(Base):
    __tablename__ = "lounge_access_rules"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    card_version_id: Mapped[str] = mapped_column(String, ForeignKey("card_versions.id"), nullable=False)
    lounge_type: Mapped[str] = mapped_column(String(30), nullable=False)  # AIRPORT_DOMESTIC, AIRPORT_INTL, RAILWAY
    free_visits_per_quarter: Mapped[int] = mapped_column(Integer, default=0)
    free_visits_per_year: Mapped[int] = mapped_column(Integer, default=0)
    guest_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    guest_charge_inr: Mapped[float] = mapped_column(Float, default=0.0)
    spend_condition_amount_inr: Mapped[float] = mapped_column(Float, default=0.0)
    spend_condition_period_days: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("sources.id"), nullable=True)

    card_version: Mapped["CardVersion"] = relationship("CardVersion", back_populates="lounge_access_rules")
    source: Mapped[Optional["Source"]] = relationship("Source")


class Milestone(Base):
    __tablename__ = "milestones"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    card_version_id: Mapped[str] = mapped_column(String, ForeignKey("card_versions.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    spend_threshold_inr: Mapped[float] = mapped_column(Float, nullable=False)
    time_period_days: Mapped[int] = mapped_column(Integer, default=365)  # 90 for quarter, 365 for year
    reward_points_bonus: Mapped[float] = mapped_column(Float, default=0.0)
    voucher_value_inr: Mapped[float] = mapped_column(Float, default=0.0)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    card_version: Mapped["CardVersion"] = relationship("CardVersion", back_populates="milestones")


class Offer(Base):
    __tablename__ = "offers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    card_id: Mapped[str] = mapped_column(String, ForeignKey("cards.id"), nullable=False)
    merchant_name: Mapped[str] = mapped_column(String(100), nullable=False)
    offer_type: Mapped[str] = mapped_column(String(30), nullable=False)  # INSTANT_DISCOUNT, CASHBACK, BONUS_POINTS
    min_spend_inr: Mapped[float] = mapped_column(Float, default=0.0)
    max_discount_inr: Mapped[float] = mapped_column(Float, default=0.0)
    discount_percent: Mapped[float] = mapped_column(Float, default=0.0)
    start_date: Mapped[Date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Date] = mapped_column(Date, nullable=False)
    terms_summary: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    card: Mapped["Card"] = relationship("Card")
