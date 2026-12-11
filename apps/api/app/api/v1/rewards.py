from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Dict, Optional
from app.db.session import get_db
from app.models.card import Card
from app.services.reward_math import estimate, NOTICE

router = APIRouter()


class RewardCalculationRequest(BaseModel):
    card_slug: str = Field(..., json_schema_extra={"example": "hdfc-infinia-metal"})
    monthly_spending: Dict[str, float] = Field(
        ...,
        json_schema_extra={
            "example": {
                "TRAVEL": 50000,
                "FOOD": 20000,
                "RENT": 30000,
                "GENERAL": 40000
            }
        }
    )


@router.post("/calculate", summary="Calculate Deterministic Rewards & Net Annual Value")
def calculate_rewards(req: RewardCalculationRequest = Body(...), db: Session = Depends(get_db)):
    card = db.query(Card).filter_by(slug=req.card_slug).first()
    if not card:
        raise HTTPException(status_code=404, detail=f"Card with slug '{req.card_slug}' not found.")

    current_version = next((v for v in card.versions if v.is_current), None)
    if not current_version or not current_version.reward_program:
        raise HTTPException(status_code=400, detail="Active card version or reward program missing.")

    rp = current_version.reward_program
    e = estimate(current_version, req.monthly_spending)
    return {
        "card_name": card.name,
        "card_slug": card.slug,
        "reward_currency": rp.currency_name,
        "monthly_spending_total_inr": e["annual_spend"] / 12,
        "annual_spending_total_inr": e["annual_spend"],
        "monthly_points_earned": round(e["monthly_points"], 2),
        "annual_points_earned": round(e["monthly_points"] * 12, 2),
        "annual_reward_monetary_value_inr": round(e["annual_reward"], 2),
        "annual_fee_inr": current_version.annual_fee,
        "fee_waived": False,
        "potential_fee_waiver": e["potential_waiver"],
        "effective_annual_fee_inr": e["effective_fee"],
        "net_annual_value_inr": round(e["net"], 2),
        "category_breakdown": e["breakdown"],
        "estimate_notice": NOTICE
    }
