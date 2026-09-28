"""
ML Card Ranking API
Provides machine learning-enhanced card ranking with explainable results.
"""

from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from app.db.session import get_db
from app.services.ml_ranking import MLRankingService

router = APIRouter()


class MLRankingRequest(BaseModel):
    monthly_spending: Dict[str, float] = Field(
        ...,
        json_schema_extra={
            "example": {"TRAVEL": 50000, "FOOD": 20000, "SHOPPING": 30000, "GENERAL": 20000}
        }
    )
    monthly_income_inr: float = Field(150000, json_schema_extra={"example": 150000})
    annual_fee_tolerance_inr: float = Field(5000, json_schema_extra={"example": 5000})
    travel_frequency: str = Field("MODERATE", json_schema_extra={"example": "HIGH"})
    existing_card_slugs: Optional[List[str]] = Field(default=[], json_schema_extra={"example": ["sbi-cashback-card"]})
    algorithm: str = Field("auto", description="auto, rule, logistic, xgboost")


@router.post("/rank", summary="ML-Enhanced Card Ranking")
def rank_cards_ml(req: MLRankingRequest = Body(...), db: Session = Depends(get_db)):
    service = MLRankingService(db)
    results = service.rank_cards_ml(
        monthly_spending=req.monthly_spending,
        monthly_income_inr=req.monthly_income_inr,
        annual_fee_tolerance_inr=req.annual_fee_tolerance_inr,
        travel_frequency=req.travel_frequency,
        existing_card_slugs=req.existing_card_slugs,
        algorithm=req.algorithm,
    )
    return {
        "total_ranked": len(results),
        "algorithm_used": results[0]["algorithm_used"] if results else "none",
        "rankings": results,
    }
