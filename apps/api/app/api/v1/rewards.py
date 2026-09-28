from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Dict, Optional
from app.db.session import get_db
from app.models.card import Card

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
    rules = {r.category: r for r in rp.rules}
    exclusions = {ex.category_name.upper() for ex in current_version.reward_exclusions}

    category_breakdown = {}
    total_monthly_points = 0.0
    total_monthly_spend = 0.0

    for cat, amount in req.monthly_spending.items():
        cat_upper = cat.upper()
        total_monthly_spend += amount

        if cat_upper in exclusions or (cat_upper == "RENT" and "RENT" in exclusions):
            category_breakdown[cat] = {
                "spend_inr": amount,
                "points_earned": 0.0,
                "monetary_value_inr": 0.0,
                "status": "EXCLUDED",
                "reason": "Category is in MCC exclusion list"
            }
            continue

        rule = rules.get(cat_upper) or rules.get("GENERAL")
        if not rule:
            rate = 1.0
        else:
            rate = rule.point_rate_percent

        # Points calculation (pure deterministic math)
        points = (amount * rate) / 100.0
        if rule and rule.cap_points:
            points = min(points, rule.cap_points)

        val_inr = points * rp.point_monetary_value_inr
        total_monthly_points += points
        category_breakdown[cat] = {
            "spend_inr": amount,
            "effective_rate_percent": round(rate, 2),
            "points_earned": round(points, 2),
            "monetary_value_inr": round(val_inr, 2),
            "status": "ELIGIBLE"
        }

    annual_spend = total_monthly_spend * 12
    annual_reward_value = (total_monthly_points * 12) * rp.point_monetary_value_inr
    annual_fee = current_version.annual_fee

    # Fee waiver logic
    fee_waived = False
    if current_version.fee_waiver_spend_threshold and annual_spend >= current_version.fee_waiver_spend_threshold:
        fee_waived = True
        effective_annual_fee = 0.0
    else:
        effective_annual_fee = annual_fee

    net_annual_value = annual_reward_value - effective_annual_fee

    return {
        "card_name": card.name,
        "card_slug": card.slug,
        "reward_currency": rp.currency_name,
        "monthly_spending_total_inr": total_monthly_spend,
        "annual_spending_total_inr": annual_spend,
        "monthly_points_earned": round(total_monthly_points, 2),
        "annual_points_earned": round(total_monthly_points * 12, 2),
        "annual_reward_monetary_value_inr": round(annual_reward_value, 2),
        "annual_fee_inr": annual_fee,
        "fee_waived": fee_waived,
        "effective_annual_fee_inr": effective_annual_fee,
        "net_annual_value_inr": round(net_annual_value, 2),
        "category_breakdown": category_breakdown
    }
