import uuid
from typing import Optional
from sqlalchemy import String, Float, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class TransferPartner(Base):
    __tablename__ = "transfer_partners"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    reward_program_id: Mapped[str] = mapped_column(String, ForeignKey("reward_programs.id"), nullable=False)
    partner_name: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., "Singapore Airlines KrisFlyer", "Accor Live Limitless"
    partner_type: Mapped[str] = mapped_column(String(20), nullable=False)  # AIRLINE, HOTEL
    ratio_source: Mapped[float] = mapped_column(Float, default=1.0)  # e.g., 5 points
    ratio_dest: Mapped[float] = mapped_column(Float, default=4.0)  # e.g., 4 miles
    min_transfer_points: Mapped[int] = mapped_column(Integer, default=1000)
    step_transfer_points: Mapped[int] = mapped_column(Integer, default=100)
    fee_per_transfer_inr: Mapped[float] = mapped_column(Float, default=0.0)
    source_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("sources.id"), nullable=True)

    reward_program: Mapped["RewardProgram"] = relationship("RewardProgram", back_populates="transfer_partners")
    source: Mapped[Optional["Source"]] = relationship("Source")
