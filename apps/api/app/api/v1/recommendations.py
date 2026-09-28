from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from app.db.session import get_db
from app.services.recommendation_engine import RecommendationEngine

router = APIRouter()


class RecommendationRequest(BaseModel):
    monthly_spending: Dict[str, float] = Field(
        ...,
        json_schema_extra={
            "example": {"TRAVEL": 40000, "DINING": 20000, "SHOPPING": 30000, "GENERAL": 20000}
        }
    )
    monthly_income_inr: float = Field(150000, json_schema_extra={"example": 150000})
    annual_fee_tolerance_inr: float = Field(5000, json_schema_extra={"example": 5000})
    travel_frequency: str = Field("MODERATE", json_schema_extra={"example": "HIGH"})
    existing_card_slugs: Optional[List[str]] = Field(default=[], json_schema_extra={"example": ["sbi-cashback-card"]})


@router.post("", summary="Get Personalized Explainable Card Recommendations")
def get_recommendations(req: RecommendationRequest = Body(...), db: Session = Depends(get_db)):
    engine = RecommendationEngine(db)
    results = engine.recommend_cards(
        monthly_spending=req.monthly_spending,
        monthly_income_inr=req.monthly_income_inr,
        annual_fee_tolerance_inr=req.annual_fee_tolerance_inr,
        travel_frequency=req.travel_frequency,
        existing_card_slugs=req.existing_card_slugs
    )
    return {
        "total_recommendations": len(results),
        "recommendations": results
    }
