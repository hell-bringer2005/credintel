from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Dict, List
from app.db.session import get_db
from app.services.portfolio_optimizer import PortfolioOptimizerService

router = APIRouter()


class PortfolioOptimizeRequest(BaseModel):
    existing_card_slugs: List[str] = Field(..., json_schema_extra={"example": ["hdfc-infinia-metal", "sbi-cashback-card"]})
    monthly_spending: Dict[str, float] = Field(
        ...,
        json_schema_extra={
            "example": {"TRAVEL": 50000, "FOOD": 20000, "RENT": 30000, "GENERAL": 40000}
        }
    )


@router.post("/optimize", summary="Optimize Personal Multi-Card Portfolio & Spend Routing")
def optimize_portfolio(req: PortfolioOptimizeRequest = Body(...), db: Session = Depends(get_db)):
    service = PortfolioOptimizerService(db)
    result = service.optimize_portfolio(
        existing_card_slugs=req.existing_card_slugs,
        monthly_spending=req.monthly_spending
    )
    return result
